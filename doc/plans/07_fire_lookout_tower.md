# Plan: Fire Lookout Tower (Virtual)

## Overview
A web dashboard combining the satview fire risk composite (from `doc/fire_risk_map_design.md`) with NASA FIRMS near-real-time active fire data (375m VIIRS, ~3hr latency). Shows current fire danger level + any active detections on an interactive map. Alert via push notification when fire is detected within the AOI. Genuinely useful for the local community in a region with severe fire history.

## Architecture

```
data sources:
  ├── Sentinel-2 archive → fire risk composite (from fire_risk_map_design.md)
  ├── ERA5-Land → FWI weather component
  └── NASA FIRMS API → real-time active fire detections

bin/lookout_update.py   (run every 3-6 hours by cron)
    ├── firms_client.py     new: FIRMS API integration
    ├── satview/fire_risk.py  planned (fire_risk_map_design.md)
    └── data/lookout/
          └── web/lookout.py  new: Leaflet web map + alert system
```

## Existing Code to Reuse
- `era5land.py:ERA5LandIngestor` — ERA5 download for FWI computation
- `overlays.py:read_era5_raster()` — ERA5 variable reading
- `satview/config.py:load_config()`
- `satview/ingestors/ingestor.py:_location_geom()` — load AOI polygon for spatial filtering

## New Modules Required

### `satview/firms_client.py`
FIRMS (Fire Information for Resource Management System) API integration.

```python
import requests
import pandas as pd
from datetime import datetime, timedelta

FIRMS_BASE = "https://firms.modaps.eosdis.nasa.gov/api"

class FIRMSClient:
    def __init__(self, map_key: str):
        """map_key from https://firms.modaps.eosdis.nasa.gov/api/map_key/"""
        self.map_key = map_key

    def get_active_fires(
        self,
        bbox: tuple[float, float, float, float],  # (west, south, east, north)
        days_back: int = 1,                         # 1, 2, or 7
        source: str = "VIIRS_SNPP_NRT",             # or MODIS_NRT, VIIRS_NOAA20_NRT
    ) -> pd.DataFrame:
        """
        Returns DataFrame with columns:
          latitude, longitude, brightness, scan, track, acq_date, acq_time,
          satellite, confidence, version, bright_t31, frp, daynight

        Endpoint: {FIRMS_BASE}/area/csv/{map_key}/{source}/{bbox}/{days_back}
        bbox format: "west,south,east,north"
        """

    def is_fire_in_aoi(self, fires_df: pd.DataFrame, aoi_geom: dict,
                        min_confidence: str = "n") -> bool:
        """
        Filter fires to those intersecting the AOI polygon.
        min_confidence: "l" (low), "n" (nominal), "h" (high)
        """

    def get_fire_count_24h(self, bbox, source="VIIRS_SNPP_NRT") -> int:
        """Quick check: number of VIIRS detections in AOI in last 24 hours."""
```

### `satview/fwi.py`
Canadian Forest Fire Weather Index computation from ERA5-Land. This is a subset of the full fire risk model described in `doc/fire_risk_map_design.md`.

```python
# FWI is a stateful index — requires running from a "startup" date
# Uses: t2m (°C), relative_humidity (%), wind_speed (km/h), tp (mm)

class FWICalculator:
    """
    Implements the Canadian FWI system:
      FFMC (Fine Fuel Moisture Code) - surface litter moisture
      DMC  (Duff Moisture Code) - moderate-depth organic layer
      DC   (Drought Code) - deep organic layer moisture
      ISI  (Initial Spread Index) - fire spread rate
      BUI  (Build-Up Index) - total fuel available)
      FWI  (Fire Weather Index) - overall fire intensity potential
    """
    def __init__(self, ffmc0=85.0, dmc0=6.0, dc0=15.0):
        """Initialize with default startup values (Canadian standard)."""

    def update(self, temp_c: float, rh_pct: float,
               wind_kmh: float, precip_mm: float) -> dict:
        """
        Process one day's weather. Returns dict with all 6 FWI components.
        Must be called sequentially in date order.
        """

    def normalize(self, fwi: float, fwi_max: float = 80.0) -> float:
        """Normalize FWI to [0, 1] using historical max."""
```

### `bin/lookout_update.py`
Scheduled update script (run every 3-6 hours by cron):

```
1. Download/refresh ERA5-Land for today (if not cached)
2. Compute today's FWI from ERA5 variables
3. Fetch FIRMS active fire detections for AOI (last 24h)
4. Check if any fires in AOI at confidence >= "nominal"
5. Write data/lookout/state.json:
   {
     "updated_at": "...",
     "fwi": {"ffmc": .., "dmc": .., "dc": .., "isi": .., "bui": .., "fwi": .., "normalized": ..},
     "fire_danger_level": "Low" | "Moderate" | "High" | "Very High" | "Extreme",
     "active_fires_24h": int,
     "active_fires": [{lat, lon, frp, confidence, acq_time}, ...],
     "fire_detected_in_aoi": bool,
     "last_s2_date": "YYYY-MM-DD"
   }
6. If fire_detected_in_aoi and not already alerted today: send Telegram alert
```

### `web/lookout.py`
Leaflet-based web dashboard:

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI()

@app.get("/api/state")
async def get_state():
    return json.load(open("data/lookout/state.json"))

@app.get("/api/fires.geojson")
async def get_fires():
    """Return active fire detections as GeoJSON for Leaflet."""
    state = json.load(open("data/lookout/state.json"))
    features = [{
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [f["lon"], f["lat"]]},
        "properties": {"frp": f["frp"], "confidence": f["confidence"],
                        "time": f["acq_time"]}
    } for f in state["active_fires"]]
    return {"type": "FeatureCollection", "features": features}
```

`web/templates/lookout.html` — Leaflet map with:
- **Base layer**: OpenStreetMap or ESRI satellite
- **AOI polygon**: Paravachasca boundary overlay
- **Fire points**: FIRMS detections as red dots, scaled by FRP (fire radiative power)
- **Fire risk overlay**: Color-coded zones if fire risk composite is available
- **Status panel** (top-right): FWI components, danger level badge
- **Alert bar**: Red banner when fire detected in AOI
- **History chart**: FWI over the last 30 days (Chart.js)

## FWI Danger Classes
| FWI Range | Class | Color |
|-----------|-------|-------|
| 0-5 | Low | #2ecc71 green |
| 6-11 | Moderate | #f39c12 yellow |
| 12-17 | High | #e67e22 orange |
| 18-24 | Very High | #e74c3c red |
| ≥25 | Extreme | #8e44ad purple |

## Alert System
```python
# Telegram alert when fire detected in AOI
def send_fire_alert(state: dict):
    msg = f"🔥 *FUEGO DETECTADO - Paravachasca*\n\n"
    msg += f"Detecciones activas: {state['active_fires_24h']}\n"
    msg += f"FWI: {state['fwi']['fwi']:.1f} ({state['fire_danger_level']})\n"
    msg += f"Actualizado: {state['updated_at']}\n"
    msg += f"Fuente: NASA FIRMS VIIRS"
    httpx.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
               json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"})
```

## File Structure
```
satview/
  firms_client.py         # new: FIRMS API integration
  fwi.py                  # new: Canadian FWI calculator
bin/
  lookout_update.py       # new: scheduled update script
web/
  lookout.py              # new: FastAPI app
  templates/
    lookout.html           # Leaflet map + status panel
  static/
    lookout.js
    lookout.css
data/
  lookout/
    state.json
    fwi_history.csv        # FWI timeseries (append-only)
```

## New Dependencies
```
anthropic (not needed for this project)
requests   (already in requirements.txt)
pandas     (add to requirements.txt)
fastapi    (already in plan #4)
httpx      (Telegram alerts)
# FIRMS map key: free registration at https://firms.modaps.eosdis.nasa.gov/api/map_key/
```

## Data Requirements
- FIRMS API: free, requires map key registration (instant)
- VIIRS SNPP NRT: ~3hr latency, 375m spatial resolution
- ERA5-Land: t2m, relative_humidity, wind_speed, tp — already supported in config
- Storage: state.json <10KB, fwi_history.csv grows by 1 row/day

## Implementation Steps

### Phase 1: FIRMS client (0.5 days)
1. Register for FIRMS map key
2. Implement `FIRMSClient.get_active_fires()` — CSV download and parsing
3. Test: fetch last 24h fires for Cordoba province bounding box
4. Implement `is_fire_in_aoi()` using shapely point-in-polygon (or manual bbox check)

### Phase 2: FWI calculator (1 day)
1. Implement `FWICalculator` following the Van Wagner (1987) equations
2. Unit test against published FWI tables (Canadian Forestry Service reference values)
3. Implement `bin/fwi_backfill.py` to compute FWI history from ERA5 archive (need to spin up the state machine from the start of the ERA5 record)

### Phase 3: Update script (0.5 days)
1. Write `bin/lookout_update.py` orchestrating FIRMS + FWI + state.json write
2. Test: verify state.json contains correct values
3. Set up cron: `0 */3 * * * python bin/lookout_update.py` (every 3 hours)

### Phase 4: Leaflet web map (1 day)
1. Set up FastAPI with two API endpoints (state, fires.geojson)
2. Build Leaflet HTML with AOI polygon + fire point layer
3. Add status panel with FWI components
4. Add alert bar (conditionally visible)
5. Add 30-day FWI history chart (Chart.js)

### Phase 5: Telegram alerts (0.5 days)
1. Set up bot and chat ID in `.env`
2. Implement `send_fire_alert()` with rate limiting (max 1 alert per day)
3. Test: manually trigger alert by setting `fire_detected_in_aoi=True` in state.json

## Testing Strategy
1. FIRMS test: verify fetch works with known active fire date (e.g., Nov 2023 fire season in Cordoba)
2. FWI test: run calculator with published test input and verify output matches reference values within 1%
3. Alert deduplication: verify two consecutive `lookout_update.py` runs don't send two alerts
4. Web map: verify fire points render on correct coordinates (compare to FIRMS map.nasa.gov)
5. End-to-end: run full update, open browser, verify state panel shows current FWI

## Follow-up / Enhancements
- **Full fire risk composite**: Integrate M (fuel moisture anomaly) and L (fuel load) components from `fire_risk_map_design.md`
- **Ignition attribution**: When fire is detected, back-project ERA5 wind to estimate likely ignition source
- **Historical fire weather**: Show FWI percentile vs. historical distribution ("Today's FWI is in the 95th percentile for this time of year")
- **Community sharing**: Generate shareable map image and post to local Facebook/WhatsApp group
- **Multi-location**: Monitor Anisacate + Paravachasca + other Cordoba AOIs simultaneously
- **Fire perimeter tracking**: If a fire persists for >24h, track how the VIIRS detections spread

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: FIRMS client | 4 hours |
| Phase 2: FWI calculator | 1 day |
| Phase 3: Update script | 4 hours |
| Phase 4: Leaflet web map | 1 day |
| Phase 5: Telegram alerts | 4 hours |
| **Total** | **~1.5 weeks** |
