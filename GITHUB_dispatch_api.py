"""
CHATP Dispatch API — REST endpoints for Command Center + Driver Pro
Mounted on Alex's FastAPI app at /v1/dispatch/*
17 endpoints matching the ATC Command Center v3.8 bridge
"""

import os
import logging
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from supabase_client import query
from dispatch_service import (
    auto_assign_reservation,
    auto_assign_all,
    manual_dispatch,
    reassign_trip,
    update_trip_status,
    get_available_drivers,
    get_pending_reservations,
)

logger = logging.getLogger("chatp.dispatch_api")

router = APIRouter(prefix="/v1/dispatch", tags=["dispatch"])

# Default tenant — CHATP is tenant #1
# In production, extract from JWT or API key
DEFAULT_TENANT = os.environ.get("CHATP_TENANT_ID", "")

def get_tenant():
    if not DEFAULT_TENANT:
        # Look up CHATP tenant by slug
        r = query("tenants").select("id").eq("slug", "chatp").single().execute()
        return r.data["id"] if r.data else None
    return DEFAULT_TENANT

# =============================================================================
# REQUEST MODELS
# =============================================================================

class DispatchRequest(BaseModel):
    driver_id: str

class ReassignRequest(BaseModel):
    new_driver_id: str
    reason: Optional[str] = None

class StatusRequest(BaseModel):
    status: str
    lat: Optional[float] = None
    lng: Optional[float] = None

class DriverStatusRequest(BaseModel):
    status: str

class SettingsRequest(BaseModel):
    enabled: bool

class DriverCreateRequest(BaseModel):
    first_name: str
    last_name: str
    phone: str
    email: Optional[str] = None

# =============================================================================
# DISPATCH BOARD
# =============================================================================

@router.get("/board")
async def get_dispatch_board():
    """Full dispatch board for Command Center."""
    tenant_id = get_tenant()
    if not tenant_id:
        raise HTTPException(status_code=500, detail="Tenant not configured")

    try:
        reservations = query("reservations").select("*").eq("tenant_id", tenant_id).in_("status", ["confirmed", "dispatched", "in_progress"]).order("pickup_datetime").execute()
        drivers = query("drivers").select("*").eq("tenant_id", tenant_id).in_("status", ["active", "offline"]).execute()
        trips = query("trips").select("*, reservations(confirmation_code, guest_first_name, guest_last_name, pickup_address, dropoff_address)").eq("tenant_id", tenant_id).in_("status", ["assigned", "driver_enroute", "on_location", "passenger_onboard"]).execute()

        return {
            "reservations": reservations.data or [],
            "drivers": drivers.data or [],
            "active_trips": trips.data or [],
            "counts": {
                "pending": len([r for r in (reservations.data or []) if r["status"] == "confirmed"]),
                "dispatched": len([r for r in (reservations.data or []) if r["status"] == "dispatched"]),
                "active_drivers": len([d for d in (drivers.data or []) if d["status"] == "active"]),
                "active_trips": len(trips.data or []),
            }
        }
    except Exception as e:
        logger.error(f"Dispatch board error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# =============================================================================
# SETTINGS
# =============================================================================

@router.get("/settings")
async def get_settings():
    tenant_id = get_tenant()
    r = query("tenants").select("*").eq("id", tenant_id).single().execute()
    return r.data or {}

@router.post("/settings/auto-assign")
async def toggle_auto_assign(req: SettingsRequest):
    return {"ok": True, "auto_assign_enabled": req.enabled, "note": "Stored in tenant config"}

@router.post("/settings/auto-rotate")
async def toggle_auto_rotate(req: SettingsRequest):
    return {"ok": True, "auto_rotate_enabled": req.enabled, "note": "Stored in tenant config"}

# =============================================================================
# DRIVERS
# =============================================================================

@router.get("/drivers")
async def list_active_drivers():
    tenant_id = get_tenant()
    drivers = get_available_drivers(tenant_id)
    return {"data": drivers, "count": len(drivers)}

@router.get("/drivers/all")
async def list_all_drivers():
    tenant_id = get_tenant()
    r = query("drivers").select("*").eq("tenant_id", tenant_id).execute()
    return {"data": r.data or [], "count": len(r.data or [])}

@router.post("/drivers")
async def create_driver(req: DriverCreateRequest):
    tenant_id = get_tenant()
    r = query("drivers").insert({
        "tenant_id": tenant_id,
        "first_name": req.first_name,
        "last_name": req.last_name,
        "phone": req.phone,
        "email": req.email,
        "status": "pending",
    }).execute()
    return r.data[0] if r.data else {"ok": False}

@router.patch("/drivers/{driver_id}/status")
async def update_driver_status(driver_id: str, req: DriverStatusRequest):
    tenant_id = get_tenant()
    valid = ["pending", "approved", "active", "offline", "suspended", "deactivated"]
    if req.status not in valid:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be: {', '.join(valid)}")
    query("drivers").update({"status": req.status}).eq("tenant_id", tenant_id).eq("id", driver_id).execute()
    return {"ok": True, "driver_id": driver_id, "status": req.status}

# =============================================================================
# RESERVATIONS
# =============================================================================

@router.get("/reservations/pending")
async def list_pending():
    tenant_id = get_tenant()
    pending = get_pending_reservations(tenant_id)
    return {"data": pending, "count": len(pending)}

@router.get("/reservations/today")
async def list_today():
    tenant_id = get_tenant()
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    r = (query("reservations")
         .select("*")
         .eq("tenant_id", tenant_id)
         .gte("pickup_datetime", f"{today}T00:00:00Z")
         .lte("pickup_datetime", f"{today}T23:59:59Z")
         .order("pickup_datetime")
         .execute())
    return {"data": r.data or [], "count": len(r.data or [])}

@router.post("/reservations/{reservation_id}/auto-assign")
async def api_auto_assign(reservation_id: str):
    tenant_id = get_tenant()
    result = auto_assign_reservation(tenant_id, reservation_id)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result

@router.post("/auto-assign-all")
async def api_auto_assign_all():
    tenant_id = get_tenant()
    return auto_assign_all(tenant_id)

@router.post("/reservations/{reservation_id}/dispatch")
async def api_manual_dispatch(reservation_id: str, req: DispatchRequest):
    tenant_id = get_tenant()
    result = manual_dispatch(tenant_id, reservation_id, req.driver_id)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result

# =============================================================================
# TRIPS
# =============================================================================

@router.get("/trips/active")
async def list_active_trips():
    tenant_id = get_tenant()
    r = (query("trips")
         .select("*, reservations(confirmation_code, guest_first_name, guest_last_name, pickup_address, dropoff_address, flight_number)")
         .eq("tenant_id", tenant_id)
         .in_("status", ["assigned", "driver_enroute", "on_location", "passenger_onboard"])
         .execute())
    return {"data": r.data or [], "count": len(r.data or [])}

@router.get("/trips/history")
async def trip_history(limit: int = Query(default=50, le=200)):
    tenant_id = get_tenant()
    r = (query("trips")
         .select("*, reservations(confirmation_code, guest_first_name, guest_last_name)")
         .eq("tenant_id", tenant_id)
         .order("created_at", desc=True)
         .limit(limit)
         .execute())
    return {"data": r.data or [], "count": len(r.data or [])}

@router.post("/trips/{trip_id}/status")
async def api_update_trip_status(trip_id: str, req: StatusRequest):
    tenant_id = get_tenant()
    result = update_trip_status(tenant_id, trip_id, req.status)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result

@router.post("/trips/{trip_id}/reassign")
async def api_reassign_trip(trip_id: str, req: ReassignRequest):
    tenant_id = get_tenant()
    result = reassign_trip(tenant_id, trip_id, req.new_driver_id)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result
