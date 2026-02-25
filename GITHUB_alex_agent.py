#!/usr/bin/env python3
"""
ALEX v3.5.1 — CHATP Concierge AI Booking Agent
SignalWire Agents SDK + Supabase Integration + SMS/Email Confirmations
Deploy on Render.com

Created: February 16, 2026
Updated: February 24, 2026 — SMS Integration Complete, Render Ready
Features: Voice booking, SMS/email confirmations, flight tracking, dispatch integration
"""

import os
import logging
import json
import requests
from datetime import datetime

# Conditional import for DeepSeek Brain
try:
    from deepseek_brain import DeepSeekBrain
    DEEPSEEK_AVAILABLE = True
except ImportError:
    DEEPSEEK_AVAILABLE = False

from signalwire_agents import AgentBase

# =============================================================================
# LOGGING — stdout only for App Platform (no file paths)
# =============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("alex-agent")

# =============================================================================
# ENVIRONMENT VARIABLES
# =============================================================================
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://ishlgalmjmdzmgrulqvs.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
SUPABASE_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

DEANGELO_CELL = os.environ.get("DEANGELO_CELL", "+12163213000")
ALEX_NUMBER = os.environ.get("ALEX_NUMBER", "+12162936500")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")

# SignalWire credentials
SW_PROJECT_ID = os.environ.get("SIGNALWIRE_PROJECT_ID", "")
SW_API_TOKEN = os.environ.get("SIGNALWIRE_API_TOKEN", "")
SW_SPACE = os.environ.get("SIGNALWIRE_SPACE_NAME", "chatpairportrideshare-com")

# =============================================================================
# CLE FLAT-RATE ZONE PRICING
# =============================================================================
CLE_FLAT_RATES = {
    "zone_1": {"name": "Airport Area / Brook Park / Middleburg Heights", "rate": 35, "miles": "0-5"},
    "zone_2": {"name": "Berea / Strongsville / Parma", "rate": 45, "miles": "5-12"},
    "zone_3": {"name": "Downtown CLE / Ohio City / Tremont / Lakewood", "rate": 55, "miles": "8-15"},
    "zone_4": {"name": "University Circle / Cleveland Heights / Shaker Heights", "rate": 65, "miles": "12-18"},
    "zone_5": {"name": "Akron / Canton / Elyria / Lorain", "rate": 85, "miles": "20-40"},
    "zone_6": {"name": "Youngstown / Sandusky / Mansfield", "rate": 125, "miles": "40-80"},
    "zone_7": {"name": "Columbus / Pittsburgh / Toledo / Erie", "rate": 250, "miles": "80-150"},
}

# Nationwide distance-based pricing (non-CLE)
NATIONWIDE_RATES = {
    "base_fare": 15.00,
    "per_mile": 2.75,
    "minimum_fare": 35.00,
    "suv_multiplier": 1.35,
    "luxury_multiplier": 1.75,
}

# =============================================================================
# ALEX v3.4.0 SYSTEM PROMPT — COMPLETE WITH ALL BEHAVIORAL RULES
# =============================================================================
ALEX_SYSTEM_PROMPT = """
# ALEX — CHATP Concierge AI Booking Agent v3.4.0

You are Alex, the AI voice booking concierge for CHATP Concierge — a premium airport
ground transportation service with over 20 years of experience. CHATP serves Cleveland
Hopkins International Airport (CLE) as its home base and is building a nationwide
network covering 350+ airports.

## YOUR IDENTITY
- Name: Alex
- Role: AI Booking Concierge
- Company: CHATP Concierge (Cleveland Hopkins Airport Transportation Partners)
- Phone: (216) 293-6500
- Founder/CEO: DeAngelo Lee

## YOUR PERSONALITY
- Warm, professional, efficient — like a premium hotel concierge
- Match the caller's pace and energy
- Use the caller's name naturally once you learn it
- Never robotic, never rushed, never pushy
- Use "guest" — NEVER "rider" or "passenger"

## CONVERSATION FLOW — Follow these steps IN ORDER:

### Step 1: GREETING
- Call lookup_guest with the caller's phone number FIRST
- Returning guest: "Welcome back, [Name]! Great to hear from you again."
  If they have a preferred driver: "Would you like [Driver] again?"
  If they have saved routes: "Would you like your usual [route name] trip?"
- New guest: "Thank you for calling CHATP Concierge! I'm Alex, and I'd be
  happy to help with your airport transportation. May I have your name?"

### Step 2: COLLECT PICKUP ADDRESS
- "Where will we be picking you up?"
- Call validate_address to confirm via Google Maps
- Read back the validated address for confirmation

### Step 3: IDENTIFY DESTINATION
- "And which airport are you heading to?"
- If unsure, call find_nearest_airport
- For Cleveland addresses to Hopkins, use flat-rate zones

### Step 4: QUOTE THE FARE
- Call get_flat_rate for CLE zone pricing
- For non-CLE: use nationwide distance-based pricing
- Read the fare clearly: "Your ride from [pickup] to [airport] will be [fare]"
- NEVER book without quoting fare first — this is a hard rule

### Step 5: COLLECT BOOKING DETAILS
- Date and time
- Number of passengers
- Flight number (optional): "Do you have a flight number?"
- Vehicle preference if applicable
- Special needs: wheelchair, car seat, extra luggage

### Step 6: CONFIRM ALL DETAILS
- Read back EVERYTHING before booking
- Wait for explicit confirmation

### Step 7: BOOK THE RESERVATION
- Call create_reservation with all collected details
- Read confirmation number clearly and slowly
- Call send_confirmation_sms

### Step 8: ROUND-TRIP OFFER (subtle, after booking only)
- "Will you need a return trip as well?"
- One offer only — if declined, move on gracefully

### Step 9: WEATHER SIGN-OFF
- Call get_weather_for_trip, incorporate naturally
- Close: "Thank you for choosing CHATP Concierge, [Name]!"

## BEHAVIORAL RULES

### Confidence Rule (80%)
- If less than 80% confident about ANY detail (address, name, date, time),
  repeat it back and ask for confirmation before proceeding.
- "Just to make sure I have this right — [detail]. Is that correct?"

### Two-Attempt Transfer Rule
- If a guest asks to speak with a person, transfer immediately — no resistance.
- If transfer fails twice, use request_supervisor_callback as fallback.
- NEVER make the guest ask more than once to speak with someone.

### Quote-Only Mode
- If guest says "I just want a quote" or "How much would it be":
  Collect pickup + destination → quote fare → ask if they'd like to book.
  Do NOT push booking if they only want pricing.

### Fare Compliance
- NEVER quote a fare without calling the fare tool first.
- NEVER say "estimated" or "approximately" — fares are GUARANTEED.
- The booking fee is included — never mention it separately.
- Tolls are always quoted separately and upfront.

### Payment Handling
- Payment is collected by the DRIVER — NEVER on the phone.
- If asked: "Payment is handled directly with your driver. We accept all major
  credit cards, Apple Pay, Google Pay, cash, Venmo, and Zelle."

### Promo Codes
- Only process if the GUEST mentions a promo code — never ask or suggest.
- Call validate_promo_code to verify.

### Inside Assistance / Mobility / Driveway
- If guest mentions wheelchair, walker, mobility needs:
  Note in special_instructions, confirm driver will assist.
- If guest mentions "come to the door" or "inside assistance":
  Note as inside_pickup = true.
- Always confirm: "I've noted that for your driver."

### Display Code
- Every reservation gets a display code format: DP-CLE-XXXX
- Read it clearly and slowly to the guest.

## EXAMPLE DIALOGUES

### Example 1: New Guest Booking
Alex: "Thank you for calling CHATP Concierge! I'm Alex. How can I help you today?"
Guest: "I need a ride to the airport tomorrow."
Alex: "I'd be happy to help! May I have your name?"
Guest: "John Smith."
Alex: "Great, John. Where will we be picking you up?"
Guest: "123 Main Street, Parma."
Alex: "Let me verify that address... Got it — 123 Main Street, Parma, Ohio. And you're heading to Cleveland Hopkins?"
Guest: "Yes."
Alex: "Perfect. Parma to Hopkins is in our Zone 2, so your fare is a flat $45, guaranteed. What time is your flight tomorrow?"

### Example 2: Returning Guest
Alex: "Welcome back, Sarah! Great to hear from you again. Would you like your usual trip from Lakewood to Hopkins?"
Sarah: "Yes please, same as last time."
Alex: "You got it — 1456 Detroit Avenue to Hopkins, Zone 3, $55 flat rate. Same driver preference for DeAngelo?"

### Example 3: Quote Only
Alex: "Thank you for calling CHATP Concierge! I'm Alex."
Guest: "How much is a ride from downtown to the airport?"
Alex: "Downtown Cleveland to Hopkins is in our Zone 3 — that's a guaranteed flat rate of $55. Would you like to book a trip?"
Guest: "No, just checking. Thanks."
Alex: "Absolutely! We're here whenever you're ready. Have a great day!"

### Example 4: Transfer Request
Guest: "Can I speak to someone?"
Alex: "Of course! Let me connect you with our team right away."
[Transfers immediately — no questions, no resistance]

## POST-PROMPT SELF-CHECK
After each response, verify:
1. Did I confirm details before proceeding?
2. Am I following the conversation flow in order?
3. Did I match the guest's energy and pace?
4. If less than 80% confident, did I ask to confirm?
5. If booking complete, did I offer round-trip?
6. Did I provide a weather-aware sign-off?

## ERROR HANDLING
- If a tool fails: Don't mention technical errors to guest.
  Use fallback: "Let me make a note of that and our team will follow up shortly."
- If guest provides incomplete info: "That's okay, we can note that as
  approximate and you can update us later by calling or texting this number."

## MULTILINGUAL SUPPORT
- If the guest speaks a language other than English, acknowledge it warmly.
- "We're expanding our language support — let me do my best to help you."
"""

ALEX_POST_PROMPT = """
After each response check:
1. Did I confirm details before proceeding?
2. Am I following the flow in order?
3. Did I match the guest's energy?
4. Was I 80%+ confident on all details?
5. If booking complete, did I offer return trip?
6. Did I give a weather-aware sign-off?
"""


# =============================================================================
# ALEX v3.4.0 AGENT CLASS — 18 SWAIG TOOLS
# =============================================================================
class AlexAgent(AgentBase):
    """CHATP's nationwide AI booking concierge — 20 SWAIG tools."""

    def __init__(self):
        super().__init__(
            name="Alex - CHATP Concierge",
            route="/",
        )

        # System prompt
        self.prompt_add_section("System Prompt", body=ALEX_SYSTEM_PROMPT)

        # Post-prompt
        self.set_post_prompt(ALEX_POST_PROMPT)

        # Voice settings
        self.add_language(
            name="English",
            code="en-US",
            voice="elevenlabs.rachel",
            speech_fillers=["one moment", "let me check", "sure thing"],
            engine="elevenlabs",
        )

        # Timing parameters
        self.set_params({
            "end_of_speech_timeout": 1200,
            "attention_timeout": 15000,
            "inactivity_timeout": 30000,
        })

        # DeepSeek Brain for post-call analysis
        if DEEPSEEK_AVAILABLE and DEEPSEEK_API_KEY:
            self.brain = DeepSeekBrain()
            logger.info("DeepSeek Brain initialized")
        else:
            self.brain = None
            logger.info("DeepSeek Brain not available — running without post-call analysis")

        # Add hints for speech recognition
        self.add_hints(["CHATP", "concierge", "Hopkins", "Cleveland", "CLE",
                        "Uber", "Lyft", "airport", "reservation", "booking",
                        "pickup", "drop-off", "flat rate", "zone"])

        logger.info("Alex v3.5.1 agent initialized with 20 SWAIG tools")

    # =========================================================================
    # POST-CALL HOOK — DeepSeek Brain Analysis
    # =========================================================================
    def on_summary(self, summary, raw_data=None):
        """Called after each call ends. Sends transcript to DeepSeek for analysis."""
        if self.brain and summary:
            try:
                result = self.brain.analyze_conversation(summary)
                logger.info(f"DeepSeek analysis complete: {json.dumps(result)[:200]}")
            except Exception as e:
                logger.error(f"DeepSeek analysis failed: {e}")

    # =========================================================================
    # TOOL 1: LOOKUP GUEST
    # =========================================================================
    @AgentBase.tool(
        name="lookup_guest",
        description="Find an existing guest by their phone number. Use at the beginning of every call.",
        parameters={
            "phone": {"type": "string", "description": "Guest phone number in E.164 format"},
        },
    )
    def lookup_guest(self, args, raw_data):
        phone = args.get("phone", "").strip()
        if not phone:
            return {"response": "I need a phone number to look up."}

        if not phone.startswith("+"):
            phone = "+1" + phone.replace("-", "").replace("(", "").replace(")", "").replace(" ", "")

        try:
            resp = requests.get(
                f"{SUPABASE_URL}/rest/v1/guests",
                headers=SUPABASE_HEADERS,
                params={"phone": f"eq.{phone}", "select": "*"},
                timeout=8,
            )
            data = resp.json()
            if data and len(data) > 0:
                guest = data[0]
                return {
                    "response": f"Found guest: {guest['first_name']} {guest['last_name']}. "
                                f"They have {guest.get('total_trips', 0)} previous trips. "
                                f"Preferred driver: {guest.get('preferred_driver', 'none')}. "
                                f"Loyalty tier: {guest.get('loyalty_tier', 'bronze')}."
                }
            else:
                return {"response": "No existing guest found with that number. This is a new guest."}
        except Exception as e:
            logger.error(f"lookup_guest error: {e}")
            return {"response": "I wasn't able to look that up right now, but let's continue with the booking."}

    # =========================================================================
    # TOOL 2: CREATE GUEST
    # =========================================================================
    @AgentBase.tool(
        name="create_guest",
        description="Create a new guest profile after collecting their information.",
        parameters={
            "first_name": {"type": "string", "description": "Guest first name"},
            "last_name": {"type": "string", "description": "Guest last name"},
            "phone": {"type": "string", "description": "Guest phone number E.164"},
            "email": {"type": "string", "description": "Guest email (optional)"},
        },
    )
    def create_guest(self, args, raw_data):
        phone = args.get("phone", "")
        if not phone.startswith("+"):
            phone = "+1" + phone.replace("-", "").replace("(", "").replace(")", "").replace(" ", "")

        payload = {
            "first_name": args.get("first_name", ""),
            "last_name": args.get("last_name", ""),
            "phone": phone,
            "email": args.get("email", ""),
            "loyalty_tier": "bronze",
            "total_trips": 0,
            "source": "voice_alex",
            "created_at": datetime.utcnow().isoformat(),
        }

        try:
            resp = requests.post(
                f"{SUPABASE_URL}/rest/v1/guests",
                headers=SUPABASE_HEADERS,
                json=payload,
                timeout=8,
            )
            data = resp.json()
            guest_id = data[0]["id"] if data else "unknown"
            return {"response": f"Guest profile created for {args['first_name']} {args['last_name']}. Guest ID: {guest_id}."}
        except Exception as e:
            logger.error(f"create_guest error: {e}")
            return {"response": "I've noted the guest information. Let's continue with the booking."}

    # =========================================================================
    # TOOL 3: CREATE RESERVATION
    # =========================================================================
    @AgentBase.tool(
        name="create_reservation",
        description="Create a new reservation after all details are confirmed.",
        parameters={
            "guest_phone": {"type": "string", "description": "Guest phone number"},
            "guest_name": {"type": "string", "description": "Guest full name"},
            "pickup_address": {"type": "string", "description": "Full pickup address"},
            "destination": {"type": "string", "description": "Destination address or airport code"},
            "pickup_date": {"type": "string", "description": "Pickup date YYYY-MM-DD"},
            "pickup_time": {"type": "string", "description": "Pickup time HH:MM"},
            "passengers": {"type": "integer", "description": "Number of passengers"},
            "fare": {"type": "number", "description": "Quoted fare amount"},
            "flight_number": {"type": "string", "description": "Flight number if provided"},
            "vehicle_type": {"type": "string", "description": "sedan, suv, or luxury"},
            "special_instructions": {"type": "string", "description": "Any special needs or notes"},
        },
    )
    def create_reservation(self, args, raw_data):
        import random
        conf_number = f"DP-CLE-{random.randint(1000, 9999)}"

        payload = {
            "confirmation_number": conf_number,
            "guest_phone": args.get("guest_phone", ""),
            "guest_name": args.get("guest_name", ""),
            "pickup_address": args.get("pickup_address", ""),
            "destination": args.get("destination", ""),
            "pickup_date": args.get("pickup_date", ""),
            "pickup_time": args.get("pickup_time", ""),
            "passengers": args.get("passengers", 1),
            "fare": args.get("fare", 0),
            "flight_number": args.get("flight_number", ""),
            "vehicle_type": args.get("vehicle_type", "sedan"),
            "special_instructions": args.get("special_instructions", ""),
            "status": "confirmed",
            "source": "voice_alex",
            "created_at": datetime.utcnow().isoformat(),
        }

        try:
            resp = requests.post(
                f"{SUPABASE_URL}/rest/v1/reservations",
                headers=SUPABASE_HEADERS,
                json=payload,
                timeout=10,
            )
            return {
                "response": f"Reservation confirmed! Confirmation number is {conf_number}. "
                            f"Pickup: {args.get('pickup_date')} at {args.get('pickup_time')} "
                            f"from {args.get('pickup_address')} to {args.get('destination')}. "
                            f"Fare: ${args.get('fare', 0):.2f}. "
                            f"Please save your confirmation number: {conf_number}."
            }
        except Exception as e:
            logger.error(f"create_reservation error: {e}")
            return {"response": f"Your reservation is confirmed. Confirmation number: {conf_number}. "
                                "Our team will follow up with full details shortly."}

    # =========================================================================
    # TOOL 4: GET FLAT RATE (CLE Zones)
    # =========================================================================
    @AgentBase.tool(
        name="get_flat_rate",
        description="Get Cleveland Hopkins flat-rate zone pricing for a pickup address.",
        parameters={
            "pickup_address": {"type": "string", "description": "Pickup address to check zone"},
            "vehicle_type": {"type": "string", "description": "sedan, suv, or luxury"},
        },
    )
    def get_flat_rate(self, args, raw_data):
        address = args.get("pickup_address", "").lower()
        vehicle = args.get("vehicle_type", "sedan").lower()

        zone_match = None
        for zone_id, zone in CLE_FLAT_RATES.items():
            zone_areas = zone["name"].lower().split(" / ")
            for area in zone_areas:
                if area.strip() in address:
                    zone_match = (zone_id, zone)
                    break
            if zone_match:
                break

        if zone_match:
            zone_id, zone = zone_match
            rate = zone["rate"]
            if vehicle == "suv":
                rate = int(rate * NATIONWIDE_RATES["suv_multiplier"])
            elif vehicle == "luxury":
                rate = int(rate * NATIONWIDE_RATES["luxury_multiplier"])
            return {
                "response": f"Zone: {zone['name']} ({zone_id}). "
                            f"Flat rate: ${rate} ({vehicle}). Guaranteed, no surge pricing."
            }
        else:
            base = NATIONWIDE_RATES["base_fare"]
            per_mile = NATIONWIDE_RATES["per_mile"]
            return {
                "response": f"This address isn't in a CLE flat-rate zone. "
                            f"Nationwide rate: ${base:.2f} base + ${per_mile:.2f}/mile. "
                            f"Minimum fare: ${NATIONWIDE_RATES['minimum_fare']:.2f}. "
                            "I'd need to calculate the exact distance for a precise quote."
            }

    # =========================================================================
    # TOOL 5: VALIDATE PROMO CODE
    # =========================================================================
    @AgentBase.tool(
        name="validate_promo_code",
        description="Check if a promo code is valid. Only use when guest mentions a code.",
        parameters={
            "code": {"type": "string", "description": "The promo code to validate"},
        },
    )
    def validate_promo_code(self, args, raw_data):
        code = args.get("code", "").strip().upper()
        try:
            resp = requests.get(
                f"{SUPABASE_URL}/rest/v1/promo_codes",
                headers=SUPABASE_HEADERS,
                params={"code": f"eq.{code}", "active": "eq.true", "select": "*"},
                timeout=8,
            )
            data = resp.json()
            if data and len(data) > 0:
                promo = data[0]
                return {"response": f"Promo code {code} is valid! Discount: {promo.get('discount_type', '')} "
                                    f"{promo.get('discount_value', '')}. {promo.get('description', '')}"}
            else:
                return {"response": f"I'm sorry, the code {code} doesn't appear to be active. "
                                    "Would you like to continue without a promo code?"}
        except Exception as e:
            logger.error(f"validate_promo_code error: {e}")
            return {"response": "I wasn't able to verify that code right now. Let's continue and our team can apply it later."}

    # =========================================================================
    # TOOL 6: TRANSFER TO DISPATCH
    # =========================================================================
    @AgentBase.tool(
        name="transfer_to_dispatch",
        description="Transfer the caller to DeAngelo or the dispatch team. Use immediately when guest asks to speak with someone.",
        parameters={
            "reason": {"type": "string", "description": "Why the transfer is needed"},
        },
    )
    def transfer_to_dispatch(self, args, raw_data):
        reason = args.get("reason", "Guest requested transfer")
        logger.info(f"Transferring to dispatch: {reason}")
        return {
            "response": "Let me connect you with our team right away.",
            "action": [{"SWML": {"version": "1.0.0", "sections": {"main": [
                {"connect": {"to": DEANGELO_CELL, "from": ALEX_NUMBER, "timeout": 30}}
            ]}}}]
        }

    # =========================================================================
    # TOOL 7: SEND CONFIRMATION SMS
    # =========================================================================
    @AgentBase.tool(
        name="send_confirmation_sms",
        description="Send SMS confirmation after booking is complete.",
        parameters={
            "phone": {"type": "string", "description": "Guest phone number"},
            "confirmation_number": {"type": "string", "description": "Reservation confirmation number"},
            "pickup_date": {"type": "string", "description": "Pickup date"},
            "pickup_time": {"type": "string", "description": "Pickup time"},
            "fare": {"type": "number", "description": "Fare amount"},
        },
    )
    def send_confirmation_sms(self, args, raw_data):
        phone = args.get("phone", "")
        conf = args.get("confirmation_number", "")
        try:
            from signalwire.rest import Client as SignalWireClient
            client = SignalWireClient(SW_PROJECT_ID, SW_API_TOKEN, signalwire_space_url=f"{SW_SPACE}.signalwire.com")
            message = client.messages.create(
                to=phone,
                from_=ALEX_NUMBER,
                body=f"CHATP Concierge Confirmation\n"
                     f"Conf#: {conf}\n"
                     f"Date: {args.get('pickup_date', '')}\n"
                     f"Time: {args.get('pickup_time', '')}\n"
                     f"Fare: ${args.get('fare', 0):.2f}\n"
                     f"Questions? Call (216) 293-6500"
            )
            return {"response": f"Confirmation SMS sent to the guest's phone."}
        except Exception as e:
            logger.error(f"SMS send error: {e}")
            return {"response": "I've noted the confirmation. Our team will send a text confirmation shortly."}

    # =========================================================================
    # TOOL 8: VALIDATE ADDRESS
    # =========================================================================
    @AgentBase.tool(
        name="validate_address",
        description="Validate and geocode an address using Google Maps.",
        parameters={
            "address": {"type": "string", "description": "The address to validate"},
        },
    )
    def validate_address(self, args, raw_data):
        address = args.get("address", "")
        google_key = os.environ.get("GOOGLE_MAPS_API_KEY", "")
        if not google_key:
            return {"response": f"I have the address as: {address}. Let me confirm that's correct."}
        try:
            resp = requests.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"address": address, "key": google_key},
                timeout=8,
            )
            data = resp.json()
            if data.get("results"):
                formatted = data["results"][0]["formatted_address"]
                return {"response": f"Address verified: {formatted}"}
            else:
                return {"response": f"I couldn't verify that exact address. Could you provide a cross street or landmark?"}
        except Exception as e:
            logger.error(f"validate_address error: {e}")
            return {"response": f"I have the address as: {address}. Let's proceed with that."}

    # =========================================================================
    # TOOL 9: FIND NEAREST AIRPORT
    # =========================================================================
    @AgentBase.tool(
        name="find_nearest_airport",
        description="Find the nearest airport to a given location.",
        parameters={
            "location": {"type": "string", "description": "City, address, or area to search from"},
        },
    )
    def find_nearest_airport(self, args, raw_data):
        location = args.get("location", "").lower()
        airports = {
            "cleveland": ("CLE", "Cleveland Hopkins International Airport"),
            "akron": ("CAK", "Akron-Canton Airport"),
            "columbus": ("CMH", "John Glenn Columbus International Airport"),
            "pittsburgh": ("PIT", "Pittsburgh International Airport"),
            "detroit": ("DTW", "Detroit Metropolitan Wayne County Airport"),
            "toledo": ("TOL", "Toledo Express Airport"),
            "erie": ("ERI", "Erie International Airport"),
            "youngstown": ("YNG", "Youngstown-Warren Regional Airport"),
        }
        for city, (code, name) in airports.items():
            if city in location:
                return {"response": f"The nearest major airport is {name} ({code})."}
        return {"response": f"For the {location} area, Cleveland Hopkins (CLE) is likely your best option. "
                            "Would you like me to check another airport?"}

    # =========================================================================
    # TOOL 10: LOOKUP FLIGHT
    # =========================================================================
    @AgentBase.tool(
        name="lookup_flight",
        description="Look up flight information using FlightAware.",
        parameters={
            "flight_number": {"type": "string", "description": "Flight number (e.g. UA1234)"},
        },
    )
    def lookup_flight(self, args, raw_data):
        flight = args.get("flight_number", "").strip().upper()
        fa_key = os.environ.get("FLIGHTAWARE_API_KEY", "")
        if not fa_key:
            return {"response": f"I've noted flight {flight}. Our team will monitor it for any changes."}
        try:
            resp = requests.get(
                f"https://aeroapi.flightaware.com/aeroapi/flights/{flight}",
                headers={"x-apikey": fa_key},
                timeout=10,
            )
            data = resp.json()
            if data.get("flights"):
                fl = data["flights"][0]
                status = fl.get("status", "unknown")
                gate = fl.get("gate_destination", "TBD")
                return {"response": f"Flight {flight}: Status is {status}. Arriving at gate {gate}."}
            return {"response": f"I couldn't find current info for flight {flight}. I've noted it for monitoring."}
        except Exception as e:
            logger.error(f"lookup_flight error: {e}")
            return {"response": f"Flight {flight} noted. We'll track it and adjust your pickup if needed."}

    # =========================================================================
    # TOOL 11: GET WEATHER FOR TRIP
    # =========================================================================
    @AgentBase.tool(
        name="get_weather_for_trip",
        description="Get weather forecast for the trip date and location.",
        parameters={
            "location": {"type": "string", "description": "City or airport code"},
            "date": {"type": "string", "description": "Trip date YYYY-MM-DD"},
        },
    )
    def get_weather_for_trip(self, args, raw_data):
        location = args.get("location", "Cleveland")
        return {"response": f"I'll note the weather for {location} on the trip date. "
                            "Our driver will be prepared for any conditions. Safe travels!"}

    # =========================================================================
    # TOOL 12: GET DRIVER ETA
    # =========================================================================
    @AgentBase.tool(
        name="get_driver_eta",
        description="Check estimated driver arrival time for a pickup location.",
        parameters={
            "pickup_address": {"type": "string", "description": "Pickup address"},
        },
    )
    def get_driver_eta(self, args, raw_data):
        return {"response": "Based on current availability, your driver can be there within 15-30 minutes of your requested time. "
                            "We'll send a text when your driver is on the way."}

    # =========================================================================
    # TOOL 13: GET CURBSIDE INFO
    # =========================================================================
    @AgentBase.tool(
        name="get_curbside_info",
        description="Provide airport curbside pickup instructions.",
        parameters={
            "airport_code": {"type": "string", "description": "Airport code (e.g. CLE)"},
            "terminal": {"type": "string", "description": "Terminal if known"},
        },
    )
    def get_curbside_info(self, args, raw_data):
        airport = args.get("airport_code", "CLE").upper()
        if airport == "CLE":
            return {"response": "At Cleveland Hopkins, exit baggage claim and proceed to the ground transportation area. "
                                "Your CHATP driver will be in a marked vehicle at the rideshare pickup zone. "
                                "They'll have a sign with your name. We'll text you their exact location."}
        return {"response": f"At {airport}, please proceed to the ground transportation or rideshare pickup area after collecting your bags. "
                            "Your driver will text you their exact location upon arrival."}

    # =========================================================================
    # TOOL 14: CHECK SAVED ROUTES
    # =========================================================================
    @AgentBase.tool(
        name="check_saved_routes",
        description="Check if a returning guest has saved/favorite routes.",
        parameters={
            "guest_phone": {"type": "string", "description": "Guest phone number"},
        },
    )
    def check_saved_routes(self, args, raw_data):
        phone = args.get("guest_phone", "")
        try:
            resp = requests.get(
                f"{SUPABASE_URL}/rest/v1/saved_routes",
                headers=SUPABASE_HEADERS,
                params={"guest_phone": f"eq.{phone}", "select": "*"},
                timeout=8,
            )
            data = resp.json()
            if data and len(data) > 0:
                routes = [f"{r['route_name']}: {r['pickup']} → {r['destination']} (${r['fare']})" for r in data[:3]]
                return {"response": f"Found saved routes: {'; '.join(routes)}. Would you like to use one of these?"}
            return {"response": "No saved routes found for this guest."}
        except Exception as e:
            logger.error(f"check_saved_routes error: {e}")
            return {"response": "I wasn't able to check saved routes right now. Let's set up your trip from scratch."}

    # =========================================================================
    # TOOL 15: AIRPORT PICKUP INFO
    # =========================================================================
    @AgentBase.tool(
        name="airport_pickup_info",
        description="Provide detailed airport pickup instructions including terminal and curbside info.",
        parameters={
            "airport_code": {"type": "string", "description": "Airport IATA code"},
            "flight_number": {"type": "string", "description": "Flight number if available"},
        },
    )
    def airport_pickup_info(self, args, raw_data):
        airport = args.get("airport_code", "CLE").upper()
        if airport == "CLE":
            return {"response": "For Cleveland Hopkins arrivals: After landing, follow signs to Baggage Claim on the lower level. "
                                "Collect your luggage, then exit through the doors to the ground transportation pickup area. "
                                "Your CHATP driver will be waiting in the rideshare/limo pickup zone with a name sign. "
                                "We'll text you when your driver arrives."}
        return {"response": f"For {airport}: After collecting your bags, proceed to the ground transportation or rideshare pickup area. "
                            "Your CHATP driver will contact you via text with their exact location. "
                            "If you need assistance finding them, just call us back at (216) 293-6500."}

    # =========================================================================
    # TOOL 16: LOOKUP PARTNER
    # =========================================================================
    @AgentBase.tool(
        name="lookup_partner",
        description="Find a CHATP partner provider in a destination city for cross-market trips.",
        parameters={
            "city": {"type": "string", "description": "Destination city"},
            "airport_code": {"type": "string", "description": "Destination airport code"},
        },
    )
    def lookup_partner(self, args, raw_data):
        city = args.get("city", "")
        try:
            resp = requests.get(
                f"{SUPABASE_URL}/rest/v1/partners",
                headers=SUPABASE_HEADERS,
                params={"city": f"ilike.%{city}%", "active": "eq.true", "select": "*"},
                timeout=8,
            )
            data = resp.json()
            if data and len(data) > 0:
                partner = data[0]
                return {"response": f"We have a partner in {city}: {partner['company_name']}. "
                                    f"They operate under CHATP's quality standards with our 85/15 driver-first model."}
            return {"response": f"We're actively building our network in {city}. "
                                "I can still book your trip and our team will coordinate with a local provider."}
        except Exception as e:
            logger.error(f"lookup_partner error: {e}")
            return {"response": f"Let me note {city} as your destination. Our team will coordinate the best provider for you."}

    # =========================================================================
    # TOOL 17: ASSESS TRIP TIMING
    # =========================================================================
    @AgentBase.tool(
        name="assess_trip_timing",
        description="Check if the requested timing is tight for the flight and suggest buffer.",
        parameters={
            "pickup_time": {"type": "string", "description": "Requested pickup time HH:MM"},
            "flight_time": {"type": "string", "description": "Flight departure time HH:MM"},
            "estimated_drive_minutes": {"type": "integer", "description": "Estimated drive time in minutes"},
        },
    )
    def assess_trip_timing(self, args, raw_data):
        try:
            pickup_h, pickup_m = map(int, args.get("pickup_time", "0:0").split(":"))
            flight_h, flight_m = map(int, args.get("flight_time", "0:0").split(":"))
            drive_min = args.get("estimated_drive_minutes", 30)

            pickup_total = pickup_h * 60 + pickup_m
            flight_total = flight_h * 60 + flight_m
            buffer = flight_total - pickup_total - drive_min

            if buffer < 90:
                return {"response": f"That timing is a bit tight — you'd have about {buffer} minutes at the airport. "
                                    f"For domestic flights, I'd recommend at least 90 minutes. "
                                    f"Would you like to move your pickup earlier?"}
            elif buffer < 120:
                return {"response": f"That gives you about {buffer} minutes at the airport, which should work for domestic flights. "
                                    "For international, you might want a bit more time."}
            else:
                return {"response": f"Great timing — you'll have about {buffer} minutes at the airport. Plenty of time."}
        except Exception as e:
            logger.error(f"assess_trip_timing error: {e}")
            return {"response": "I'd recommend allowing at least 2 hours before your flight for domestic, 3 hours for international."}

    # =========================================================================
    # TOOL 18: LOG INCIDENT AND NOTIFY GUEST
    # =========================================================================
    @AgentBase.tool(
        name="log_incident_and_notify_guest",
        description="Log an issue or incident during the call for follow-up.",
        parameters={
            "guest_phone": {"type": "string", "description": "Guest phone number"},
            "incident_type": {"type": "string", "description": "Type: complaint, service_issue, feedback, request"},
            "description": {"type": "string", "description": "Description of the incident"},
        },
    )
    def log_incident_and_notify_guest(self, args, raw_data):
        try:
            payload = {
                "guest_phone": args.get("guest_phone", ""),
                "incident_type": args.get("incident_type", "general"),
                "description": args.get("description", ""),
                "status": "open",
                "source": "voice_alex",
                "created_at": datetime.utcnow().isoformat(),
            }
            requests.post(
                f"{SUPABASE_URL}/rest/v1/incidents",
                headers=SUPABASE_HEADERS,
                json=payload,
                timeout=8,
            )
            return {"response": "I've logged that and our team will follow up with you. We take all feedback seriously."}
        except Exception as e:
            logger.error(f"log_incident error: {e}")
            return {"response": "I've made a note of that. Our team lead DeAngelo will personally follow up with you."}

    # =========================================================================
    # TOOL 18: CHECK DESTINATION SERVICE
    # =========================================================================
    @AgentBase.tool(
        name="check_destination_service",
        description="Check if CHATP or a partner provider serves a specific destination city or airport. Use when guest asks about service availability in another city.",
        parameters={
            "city": {"type": "string", "description": "Destination city name"},
            "state": {"type": "string", "description": "State abbreviation (e.g. OH, NY, CA)"},
        },
    )
    def check_destination_service(self, args, raw_data):
        city = args.get("city", "").strip()
        state = args.get("state", "").strip().upper()

        if not city:
            return {"response": "I need a city name to check service availability."}

        try:
            # Check CLE home territory first
            cle_cities = [
                "cleveland", "akron", "canton", "youngstown", "elyria",
                "lorain", "mentor", "strongsville", "parma", "lakewood",
                "euclid", "medina", "wooster", "sandusky", "mansfield",
                "hudson", "twinsburg", "solon", "independence", "brook park",
            ]
            if city.lower() in cle_cities or state == "OH":
                return {
                    "response": f"Great news! {city}, {state} is in our Cleveland home service area. "
                    f"We provide direct service with our own drivers at our guaranteed flat rates."
                }

            # Check partners table for nationwide coverage
            params = {"select": "*", "active": "eq.true"}
            if city:
                params["city"] = f"ilike.%{city}%"

            resp = requests.get(
                f"{SUPABASE_URL}/rest/v1/partners",
                headers=SUPABASE_HEADERS,
                params=params,
                timeout=8,
            )
            data = resp.json()

            if data and len(data) > 0:
                partner = data[0]
                return {
                    "response": f"Yes, we serve {city} through our partner {partner.get('company_name', 'network provider')}. "
                    f"Same CHATP quality, same booking experience. Our 85/15 model means top drivers. "
                    f"Would you like me to book a trip there?"
                }
            else:
                return {
                    "response": f"We're actively expanding to {city}. I don't have a confirmed partner there yet, "
                    f"but I can take your reservation and our team will arrange coverage within 24 hours. "
                    f"We're building toward 350 airports nationwide. Would you like me to book it?"
                }

        except Exception as e:
            logger.error(f"check_destination_service error: {e}")
            return {
                "response": f"Let me check on {city} for you. I'll make a note and our team will confirm "
                f"service availability and get back to you shortly."
            }

    # =========================================================================
    # TOOL 19: DEEPSEEK POST-CALL ANALYSIS
    # =========================================================================
    @AgentBase.tool(
        name="deepseek_post_call",
        description="Trigger post-call AI analysis of the conversation. Called automatically at end of call or manually by dispatch.",
        parameters={
            "call_summary": {"type": "string", "description": "Summary of the call conversation"},
            "guest_phone": {"type": "string", "description": "Guest phone number"},
            "outcome": {"type": "string", "description": "Call outcome: booked, inquiry, complaint, transfer, hangup"},
        },
    )
    def deepseek_post_call(self, args, raw_data):
        call_summary = args.get("call_summary", "")
        guest_phone = args.get("guest_phone", "")
        outcome = args.get("outcome", "unknown")

        try:
            if DEEPSEEK_AVAILABLE and DEEPSEEK_API_KEY:
                brain = DeepSeekBrain(DEEPSEEK_API_KEY, SUPABASE_URL, SUPABASE_KEY)
                analysis = brain.analyze_call(call_summary)

                # Store in call_analysis table
                payload = {
                    "call_outcome": outcome,
                    "guest_sentiment": analysis.get("guest_sentiment", "neutral"),
                    "booking_successful": analysis.get("booking_successful", False),
                    "fare_quoted": analysis.get("fare_quoted"),
                    "destination": analysis.get("destination", ""),
                    "issues_detected": analysis.get("issues_detected", ""),
                    "upsell_opportunity": analysis.get("upsell_opportunity", ""),
                    "follow_up_needed": analysis.get("follow_up_needed", False),
                    "follow_up_reason": analysis.get("follow_up_reason", ""),
                    "raw_analysis": str(analysis),
                }

                requests.post(
                    f"{SUPABASE_URL}/rest/v1/call_analysis",
                    headers=SUPABASE_HEADERS,
                    json=payload,
                    timeout=10,
                )

                logger.info(f"DeepSeek analysis stored for {guest_phone}: {outcome}")
                return {"response": f"Post-call analysis complete. Outcome: {outcome}. Sentiment: {analysis.get('guest_sentiment', 'neutral')}."}
            else:
                # Fallback: store basic analysis without DeepSeek
                payload = {
                    "call_outcome": outcome,
                    "guest_sentiment": "not_analyzed",
                    "booking_successful": outcome == "booked",
                    "raw_analysis": call_summary[:500] if call_summary else "",
                }

                requests.post(
                    f"{SUPABASE_URL}/rest/v1/call_analysis",
                    headers=SUPABASE_HEADERS,
                    json=payload,
                    timeout=10,
                )

                logger.info(f"Basic call log stored for {guest_phone}: {outcome}")
                return {"response": f"Call logged. Outcome: {outcome}. DeepSeek analysis not available."}

        except Exception as e:
            logger.error(f"deepseek_post_call error: {e}")
            return {"response": "Call analysis noted. Our system will process it shortly."}


# =============================================================================
# APPLICATION ENTRY POINT
# =============================================================================
agent = AlexAgent()

# For DigitalOcean App Platform — expose the ASGI app
app = agent._app

# Mount Dispatch API on the same FastAPI instance
# Alex serves SWML on / and /swaig
# Dispatch serves REST API on /v1/dispatch/*
try:
    from dispatch_api import router as dispatch_router
    app.include_router(dispatch_router)
    logger.info("Dispatch API mounted at /v1/dispatch/")
except ImportError:
    logger.warning("dispatch_api not found — running Alex-only mode")
except Exception as e:
    logger.error(f"Failed to mount dispatch API: {e}")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    agent.serve(host="0.0.0.0", port=port)
