# App 07: Fire Lookout Tower (Virtual)

A real-time fire danger dashboard for the Paravachasca valley, combining:
- **Canadian Fire Weather Index (FWI)** computed from ERA5-Land weather
- **NASA FIRMS active fire detections** (VIIRS SNPP, 375m, ~3h latency)
- **Telegram alerts** when fire is detected in the AOI

This is genuinely useful for the local community given the valley's severe
fire history (2015, 2017, 2018, 2019, 2020 catastrophic, 2022).

## How It Works

```
update.py  (runs every 3-6 hours)
  ├── ERA5-Land weather (t2m, rh, wind, rain)
  ├── FWICalculator.update()  → FFMC, DMC, DC, ISI, BUI, FWI
  ├── NASA FIRMS API          → active fire GeoJSON
  ├── write data/state.json + data/fires.geojson
  └── Telegram alert (if fires detected, max 1/day)

app.py  (FastAPI — always running)
  ├── GET /               → Leaflet map + FWI panel
  ├── GET /api/state      → current FWI + weather JSON
  └── GET /api/fires.geojson → active fire detections
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel,era5]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

**Required API keys** (add to `.env`):
```
NASA_FIRMS_MAP_KEY=your_key_here   # free: https://firms.modaps.eosdis.nasa.gov/api/area/
TELEGRAM_BOT_TOKEN=bot_token       # optional: Telegram fire alerts
TELEGRAM_CHAT_ID=chat_id           # optional
```

## Install

```bash
cd apps/07_fire_lookout_tower
pip install -r requirements.txt
mkdir -p data
```

## Usage

### Update data (run manually or via cron)

```bash
python update.py --loc 26_paravachasca_cordoba
```

### Start the web server

```bash
uvicorn app:app --host 0.0.0.0 --port 8001
# Open http://localhost:8001
```

### Scheduling (cron — every 3 hours)

```cron
0 */3 * * *  SATVIEW_CONFIG=... python3 /path/to/update.py >> /tmp/lookout.log 2>&1
```

## FWI Danger Classes

| FWI | Class | Color |
|-----|-------|-------|
| 0–5 | Low | Green |
| 6–11 | Moderate | Yellow |
| 12–17 | High | Orange |
| 18–24 | Very High | Red |
| ≥25 | Extreme | Purple |

## Architecture

```
update.py
├── _get_era5_weather()    reads ERA5 from satview cache
├── FWICalculator.update() stateful daily FWI (Van Wagner 1987)
├── fetch_active_fires()   NASA FIRMS CSV API
└── _send_telegram_alert() httpx Telegram webhook

app.py                     FastAPI (serve-only)
templates/lookout.html     Leaflet.js map
static/lookout.js          client-side refresh loop
```

## Known Limitations

- ERA5-Land has ~5 day latency; FWI is based on recent weather, not real-time.
- NASA FIRMS requires free API key registration.
- VIIRS SNPP has ~3h latency; early morning fires may not appear until afternoon.
- FWI is stateful — accuracy improves after several consecutive daily updates.
