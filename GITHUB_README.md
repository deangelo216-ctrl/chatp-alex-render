# CHATP Alex v3.5.1 — AI Voice Booking Agent

Premium airport ground transportation booking via AI voice + SMS confirmations.

## Features

- **Voice Booking** — ElevenLabs Rachel voice, SignalWire Agents SDK
- **SMS + Email Confirmations** — SignalWire SMS + Brevo email
- **Real-time Flight Tracking** — FlightAware AeroAPI v4 (gate, baggage carousel)
- **Auto-dispatch** — Intelligent driver assignment + trip tracking
- **Multi-zone Pricing** — CLE flat rates + nationwide distance-based
- **DeepSeek AI Brain** — Post-call sentiment analysis (optional)

## Stack

| Component | Service | Purpose |
|-----------|---------|---------|
| **Voice AI** | SignalWire Agents SDK | Voice answering, call handling |
| **SMS** | SignalWire + Brevo | Text confirmations (SMS primary, email fallback) |
| **Database** | Supabase (PostgreSQL + RLS) | Reservations, drivers, trips |
| **Dispatch** | 17 REST endpoints | ATC Command Center v3.8 integration |
| **Flight Intel** | FlightAware AeroAPI v4 | Real-time flight data + ETA |
| **Post-call AI** | DeepSeek (optional) | Sentiment, quality scoring |

## Deploy on Render

### 1. Create GitHub Repo

```bash
git init
git add .
git commit -m "CHATP Alex v3.5.1 - SMS enabled"
git push origin main
```

### 2. Connect to Render

1. Go to **render.com**
2. Click **New +** → **Web Service**
3. Select your GitHub repo
4. Configure:
   - **Name:** `chatp-alex`
   - **Runtime:** Python
   - **Build:** `pip install -r requirements.txt`
   - **Start:** `uvicorn alex_agent:app --host 0.0.0.0 --port $PORT`
   - **Region:** Ohio
   - **Plan:** Starter ($7/mo)

### 3. Add Environment Variables

In Render dashboard → **Environment**, add as **Secrets**:

```
SUPABASE_URL=https://ishlgalmjmdzmgrulqvs.supabase.co
SUPABASE_SERVICE_KEY=[your service role key]
SIGNALWIRE_PROJECT_ID=70aa2fb9-dd43-4ca5-80bc-a5f315910782
SIGNALWIRE_API_TOKEN=[your token]
SIGNALWIRE_SPACE=chatpairportrideshare-com
FLIGHTAWARE_API_KEY=[your key]
DEEPSEEK_API_KEY=[your key - optional]
DEANGELO_CELL=+12163213000
ALEX_NUMBER=+12162936500
CHATP_TENANT_ID=chatp-prod
```

### 4. Configure SignalWire Webhook

1. SignalWire Dashboard → **(216) 293-6500**
2. **Inbound Call Webhook:** `https://chatp-alex.onrender.com/swaig`
3. **Method:** POST

### 5. Deploy

Click **Create Web Service**. Render builds + deploys automatically.

## Endpoints

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Health check |
| `POST /swaig` | SignalWire voice webhook |
| `GET /v1/dispatch/board` | Dispatch dashboard |
| `POST /v1/dispatch/reservations/{id}/auto-assign` | Auto-assign driver |
| + 12 more dispatch endpoints | Full CRUD for reservations/drivers/trips |

## SMS Configuration

**Primary:** SignalWire (via API token)  
**Fallback:** Brevo (email alternative)  

SMS template: Confirmation #, pickup time, price, payment link

## Payment

Currently: **Deferred** (guest pays via SMS link)  
Phase 2: Stripe integration for auto-charging.

---

**CHATP Concierge — Premium Airport Ground Transportation**  
Phone: (216) 293-6500 | Founder: DeAngelo Lee
