"""
CHATP Dispatch Service — Diego's Brain
Auto-assign, rotation, manual dispatch, reassign logic.
Works with Supabase tables: reservations, drivers, trips
"""

import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from supabase_client import query

logger = logging.getLogger("chatp.dispatch")

# =============================================================================
# HELPERS
# =============================================================================

def get_tenant_settings(tenant_id: str) -> Dict[str, Any]:
    """Get tenant config including dispatch settings."""
    r = query("tenants").select("*").eq("id", tenant_id).single().execute()
    return r.data or {}

def get_available_drivers(tenant_id: str) -> List[Dict[str, Any]]:
    """Get drivers who are active/online for this tenant."""
    r = (query("drivers")
         .select("*")
         .eq("tenant_id", tenant_id)
         .eq("status", "active")
         .execute())
    return r.data or []

def get_pending_reservations(tenant_id: str) -> List[Dict[str, Any]]:
    """Get reservations waiting for dispatch."""
    r = (query("reservations")
         .select("*")
         .eq("tenant_id", tenant_id)
         .in_("status", ["confirmed", "quoted"])
         .order("pickup_datetime")
         .execute())
    return r.data or []

def create_trip(tenant_id: str, reservation: Dict, driver: Dict, method: str = "auto") -> Dict:
    """Create a trip record (the 'flight strip')."""
    trip_data = {
        "tenant_id": tenant_id,
        "reservation_id": reservation["id"],
        "driver_id": driver["id"],
        "vehicle_id": driver.get("default_vehicle_id"),
        "status": "assigned",
        "dispatch_method": method,
        "dispatch_reason": f"Auto-assigned to {driver['first_name']} {driver['last_name']}",
    }
    r = query("trips").insert(trip_data).execute()
    return r.data[0] if r.data else {}

# =============================================================================
# AUTO-ASSIGN SINGLE RESERVATION
# =============================================================================

def auto_assign_reservation(tenant_id: str, reservation_id: str) -> Dict[str, Any]:
    """Auto-assign a single reservation to the best available driver."""
    # Get reservation
    res = (query("reservations")
           .select("*")
           .eq("tenant_id", tenant_id)
           .eq("id", reservation_id)
           .single()
           .execute()).data

    if not res:
        return {"ok": False, "error": "Reservation not found"}
    if res.get("status") not in ("confirmed", "quoted"):
        return {"ok": False, "error": f"Reservation status is {res.get('status')}, not dispatchable"}

    drivers = get_available_drivers(tenant_id)
    if not drivers:
        return {"ok": False, "error": "No available drivers"}

    # Simple assignment: first available driver
    # Future: sort by proximity, rating, rotation index
    driver = drivers[0]

    # Update reservation
    query("reservations").update({
        "status": "dispatched",
        "assigned_driver_id": driver["id"],
    }).eq("id", reservation_id).execute()

    # Create trip
    trip = create_trip(tenant_id, res, driver, "auto")

    logger.info(f"Auto-assigned {res.get('confirmation_code')} → {driver['first_name']} {driver['last_name']}")

    return {
        "ok": True,
        "reservation_id": reservation_id,
        "confirmation_code": res.get("confirmation_code"),
        "driver_id": driver["id"],
        "driver_name": f"{driver['first_name']} {driver['last_name']}",
        "trip_id": trip.get("id"),
    }

# =============================================================================
# AUTO-ASSIGN ALL PENDING
# =============================================================================

def auto_assign_all(tenant_id: str) -> Dict[str, Any]:
    """Auto-assign all pending reservations."""
    pending = get_pending_reservations(tenant_id)
    drivers = get_available_drivers(tenant_id)

    if not pending:
        return {"ok": True, "assigned": 0, "reason": "No pending reservations"}
    if not drivers:
        return {"ok": False, "assigned": 0, "error": "No available drivers"}

    assigned = 0
    for i, res in enumerate(pending):
        driver = drivers[i % len(drivers)]  # Round-robin
        try:
            result = auto_assign_reservation(tenant_id, res["id"])
            if result.get("ok"):
                assigned += 1
        except Exception as e:
            logger.error(f"Failed to assign {res['id']}: {e}")

    return {
        "ok": True,
        "assigned": assigned,
        "total_pending": len(pending),
        "drivers_used": min(len(drivers), len(pending)),
    }

# =============================================================================
# MANUAL DISPATCH
# =============================================================================

def manual_dispatch(tenant_id: str, reservation_id: str, driver_id: str) -> Dict[str, Any]:
    """Manually assign a specific driver to a reservation."""
    res = (query("reservations")
           .select("*")
           .eq("tenant_id", tenant_id)
           .eq("id", reservation_id)
           .single()
           .execute()).data

    driver = (query("drivers")
              .select("*")
              .eq("tenant_id", tenant_id)
              .eq("id", driver_id)
              .single()
              .execute()).data

    if not res:
        return {"ok": False, "error": "Reservation not found"}
    if not driver:
        return {"ok": False, "error": "Driver not found"}

    query("reservations").update({
        "status": "dispatched",
        "assigned_driver_id": driver_id,
    }).eq("id", reservation_id).execute()

    trip = create_trip(tenant_id, res, driver, "manual")

    logger.info(f"Manual dispatch {res.get('confirmation_code')} → {driver['first_name']} {driver['last_name']}")

    return {
        "ok": True,
        "reservation_id": reservation_id,
        "driver_id": driver_id,
        "driver_name": f"{driver['first_name']} {driver['last_name']}",
        "trip_id": trip.get("id"),
    }

# =============================================================================
# REASSIGN TRIP
# =============================================================================

def reassign_trip(tenant_id: str, trip_id: str, new_driver_id: str) -> Dict[str, Any]:
    """Reassign an active trip to a different driver."""
    trip = (query("trips")
            .select("*")
            .eq("tenant_id", tenant_id)
            .eq("id", trip_id)
            .single()
            .execute()).data

    if not trip:
        return {"ok": False, "error": "Trip not found"}

    old_driver_id = trip.get("driver_id")

    query("trips").update({
        "driver_id": new_driver_id,
        "previous_driver_id": old_driver_id,
        "dispatch_method": "reassign",
        "status": "assigned",
    }).eq("id", trip_id).execute()

    # Update reservation too
    query("reservations").update({
        "assigned_driver_id": new_driver_id,
    }).eq("id", trip.get("reservation_id")).execute()

    logger.info(f"Reassigned trip {trip_id}: {old_driver_id} → {new_driver_id}")

    return {
        "ok": True,
        "trip_id": trip_id,
        "old_driver_id": old_driver_id,
        "new_driver_id": new_driver_id,
    }

# =============================================================================
# TRIP STATUS UPDATES
# =============================================================================

def update_trip_status(tenant_id: str, trip_id: str, status: str) -> Dict[str, Any]:
    """Update trip status through its lifecycle."""
    valid = ["assigned", "driver_enroute", "on_location", "passenger_onboard", "completed", "cancelled"]
    if status not in valid:
        return {"ok": False, "error": f"Invalid status. Must be: {', '.join(valid)}"}

    ts_map = {
        "driver_enroute": "enroute_at",
        "on_location": "on_location_at",
        "passenger_onboard": "passenger_at",
        "completed": "completed_at",
        "cancelled": "cancelled_at",
    }

    update_data = {"status": status}
    if status in ts_map:
        update_data[ts_map[status]] = datetime.now(timezone.utc).isoformat()

    query("trips").update(update_data).eq("tenant_id", tenant_id).eq("id", trip_id).execute()

    # If completed or cancelled, update reservation too
    if status in ("completed", "cancelled"):
        trip = (query("trips").select("reservation_id").eq("id", trip_id).single().execute()).data
        if trip:
            query("reservations").update({"status": status}).eq("id", trip["reservation_id"]).execute()

    logger.info(f"Trip {trip_id} → {status}")
    return {"ok": True, "trip_id": trip_id, "status": status}
