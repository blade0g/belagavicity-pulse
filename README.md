Civic intelligence platform for **Belagavi, Karnataka** — water supply
intelligence (hero module), traffic management, risk zones, and cross-system
city metabolism. All AI reasoning powered by **Google Gemma 4** with a
rule-based offline fallback.

## Architecture

```
belagavi-city/
├── backend/          FastAPI + SQLite/PostgreSQL + Gemma 4
├── frontend/         Next.js + Mapbox GL + Recharts
└── docker-compose.yml
```

### Modules

| Module | Route | Description |
|--------|-------|-------------|
| Water Distribution | `/water` | KUWS&DB/BCC scheduling, 24x7 vs intermittent supply modes, tanker dispatch suggestions, leakage detection, demand forecasting |
| Trust Score | `/trust-score` | NWKRTC bus route reliability scoring |
| Risk Zones | `/risk-zones` | Driver behavior accident prediction + reported Belagavi black spots |
| Traffic Mood | `/traffic-mood` | Event-based congestion prediction + car simulation |
| Traffic Management | `/traffic` | Signal timing, ambulance green corridor, junction grid |
| City Metabolism | `/metabolism` | Cross-system cascade + Belagavi stress tests (monsoon nallah flood, summer water stress, Ganesh/Dasara) |

<img width="1273" height="805" alt="Screenshot 2026-12-07 201701" src="https://github.com/user-attachments/assets/6a4376d7-2f94-4ad8-95ee-6e5a67242a17" />




<img width="1415" height="852" alt="Screenshot 2026-12-07 201722" src="https://github.com/user-attachments/assets/22d9f3e8-8a44-43cb-9ea1-1c3102ffc19e" />




<img width="1401" height="812" alt="image" src="https://github.com/user-attachments/assets/ae642951-7567-4065-aac3-08c175742288" />




<img width="1407" height="757" alt="Screenshot 2026-12-07 201756" src="https://github.com/user-attachments/assets/11bf834a-b98d-4e21-b77b-0d05a752b4f6" />





<img width="1401" height="812" alt="Screenshot 2026-12-07 201815" src="https://github.com/user-attachments/assets/a8e3e4f5-fb6c-4751-9e56-46bf521a50ca" />





## Quick Start

### Prerequisites

- Node.js 18+
- Python 3.12+
- Mapbox access token
- (Optional) Google API key for live Gemma 4, or Ollama with `gemma4:12b-it`

### 1. Start Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env

uvicorn app.main:app --reload --port 4010
```

The backend uses **SQLite by default** (`belagavi_citypulse.db`). For
PostgreSQL, use Docker:

```bash
docker compose up -d db
# Set DATABASE_URL=postgresql+psycopg://... in backend/.env
```

### 2. Start Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Frontend runs on port **3010**, backend on **4010**.

### AI Configuration

Gemma 4 integration supports three modes (tried in order):

1. **Google AI API** — set `GOOGLE_API_KEY` in `backend/.env`
2. **Ollama local** — run `ollama pull gemma4:12b-it` and set `OLLAMA_BASE_URL`
3. **Rule-based fallback** — works offline for demos without any API key

### Data Provider Keys

Add to `backend/.env` / `frontend/.env.local`:

- `OPENWEATHER_API_KEY` — live weather by ward lat/lng
- `TOMTOM_API_KEY` — live road congestion (coverage in Belagavi is sparse;
  the app falls back to a labeled "limited live data" baseline)
- `NOMINATIM_EMAIL` — contact field for compliant OSM geocoding
- `JINA_API_KEY` — water-news scraping (frontend)
- `DATA_GOV_IN_API_KEY` — reservoir levels (frontend)

## City configuration

Central config lives in `backend/app/config.py` (settings) and
`frontend/src/lib/city.ts`. City: **Belagavi** (alias **Belgaum**),
center `15.8573, 74.5069` (Nominatim-verified), timezone `Asia/Kolkata`.
Authorities: BCC / KUWS&DB / L&T (water), NWKRTC (buses), Belagavi City
Traffic Police North/South.

`DEMO_CITY_NAME=Belagavi` is tried first for Overpass, then `CITY_ALIAS=Belgaum`.

## Real vs Simulated data

| Data | Status | Source |
|------|--------|--------|
| City center, locality coordinates | Real | Nominatim / Photon (OSM), cached in `backend/app/data/geocode_cache.json` |
| BCC ward count (58) | Real | Public record |
| Ward ↔ locality mapping | **Simulated/approximate** | Spatial grouping only — official BCC map unavailable; every ward marked `approximate: true` |
| Ward populations | **Simulated** | ~600k estimate distributed across wards; no official ward-level data |
| Water supply modes | Partially real | 24x7 confirmed only for Rani Channamma Nagar & Kanabargi; other assignments marked `simulated` |
| Twice-weekly intermittent supply | Reported | KUWS&DB/BCC news reporting |
| Black spots (College Road, Gogte Circle, ABV Marg, Bemco Cross, Khadarawadi Cross, Third Gate ROB) | Reported | 2019 South Traffic Police study + reports |
| Junction anchors | Real (OSM) | Geocoded via Nominatim; unresolved anchors omitted |
| Bus routes | **Simulated** | NWKRTC route table unavailable; routes pair real localities, labeled simulated |
| Traffic signals / junction grid | Simulated | Behavior model, no live feeds in Belagavi |
| Live cameras | **Stand-in** | Public Caltrans I-10 feeds (California) used only to demo the vision pipeline; labeled "STAND-IN FEED" |
| TomTom congestion | Conditional | Real API; Belagavi coverage sparse → labeled "limited live data" fallback |
| Weather / AQI / reservoir levels | Real or cached | Open-Meteo / OpenWeatherMap / data.gov.in-CWC |
| Metabolism stress events | Simulated | Belagavi-realistic scenarios (nallah flood, summer shortage, Ganesh/Dasara) |
| Complaint/schedule baselines | Simulated | Plausible synthetic values, labeled in UI |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/water/wards` | GET | List all wards (with `supply_mode`) |
| `/api/water/schedule` | GET | Today's supply schedule |
| `/api/water/schedule/generate` | POST | Regenerate schedule |
| `/api/water/tanker-dispatch` | GET | Tanker suggestions for intermittent wards in outage |
| `/api/water/leakage/detect` | POST | Image leakage detection |
| `/api/water/ai/ask` | POST | Citizen water Q&A |
| `/api/trust-score/routes` | GET | Bus route trust scores |
| `/api/risk-zones/black-spots` | GET | Reported accident-prone anchors |
| `/api/metabolism/stress-test/{event}` | POST | Cross-system cascade |
| `/api/integrations/locations?city=` | GET | OSM ward/road geometry |
| `/api/integrations/traffic?lat=&lng=` | GET | TomTom congestion snapshot |
| `/api/chat/` | POST | "Ask Belagavi" chat |

## Tech Stack

- **Frontend:** Next.js, React, TypeScript, Tailwind CSS, Mapbox GL JS, Recharts
- **Backend:** FastAPI, SQLAlchemy, SQLite/PostgreSQL
- **AI:** Google Gemma 4 (multimodal), rule-based offline fallbacks
- **Geodata:** OpenStreetMap via Nominatim / Photon / Overpass (cached)

## Demo Tips

1. **Water** — open `/water`, check the 24x7 vs intermittent badges per ward,
   then hit `/api/water/tanker-dispatch` or the municipality view for tanker suggestions
2. **Traffic Mood** — trigger an event to watch congestion propagate
3. **Risk Zones** — play the timeline; reported black spots are the sourced Belagavi anchors
4. **Metabolism** — run "Monsoon Nallah Flood" or "Summer Water Stress"
5. **Ask Belagavi** — bottom-right chat on any page
