# Plan: "How Green Is My Valley?" NDVI Anomaly Dashboard

## Overview
A single-page web app showing the current NDVI anomaly for the Paravachasca AOI versus the 9-year seasonal baseline. Green = thriving, brown = stressed. Adds ERA5-Land temperature and precipitation sparklines for context. Optionally sends a weekly digest via Telegram or email. Actionable at a glance — one number captures the state of the entire valley.

## Architecture

```
data/cache/           existing S2 + ERA5 archive
    └── satview/indices.py        NDVI computation
          └── satview/baseline.py seasonal baseline computation
                └── satview/anomaly.py current anomaly vs baseline
                      └── bin/dashboard_data.py  data prep script (run daily by cron)
                            └── data/dashboard/    JSON data cache
                                  └── web/app.py   FastAPI + Jinja2 web app
```

## Existing Code to Reuse
- `animate.py:find_products()` — discover all S2 products
- `animate.py:read_bands()` — read B08, B04 bands
- `quality.py:scl_clear_fraction()` — cloud quality gate
- `satview/indices.py` (from plan #2) — `ndvi()`, `compute_spatial_mean()`
- `era5land.py:ERA5LandIngestor` — ERA5 download for recent data
- `satview/config.py:load_config()`

## New Code Required

### `satview/baseline.py`
Seasonal baseline computation (mean and std NDVI per DOY window):

```python
def compute_seasonal_baseline(
    loc_id: str,
    cache_path: str,
    doy_window: int = 21,       # ±21 days around each DOY
    min_years: int = 3,
    min_clear: float = 0.70,
) -> pd.DataFrame:
    """
    For each DOY from 1-365, compute mean and std NDVI across all available
    years within doy_window. Returns DataFrame with columns:
      doy, mean_ndvi, std_ndvi, p10_ndvi, p90_ndvi, n_obs
    Saves to data/dashboard/{loc_id}_baseline.csv
    """

def ndvi_anomaly(current_ndvi: float, doy: int, baseline: pd.DataFrame) -> float:
    """
    Z-score: (current - mean_doy) / std_doy
    Returns float, positive = greener than usual, negative = browner.
    """
```

### `satview/anomaly.py`
Current state relative to baseline:

```python
def compute_current_state(loc_id: str, cache_path: str, baseline: pd.DataFrame) -> dict:
    """
    Find the most recent cloud-free S2 product (last 14 days).
    Compute spatial mean NDVI.
    Return:
      {
        "date": "YYYY-MM-DD",
        "ndvi_mean": float,
        "ndvi_anomaly_z": float,      # z-score vs baseline
        "ndvi_percentile": float,     # percentile in historical distribution
        "status": "thriving" | "normal" | "stressed" | "very_stressed",
        "days_stale": int,            # days since last cloud-free observation
      }
    """

def compute_timeseries(loc_id: str, cache_path: str, baseline: pd.DataFrame,
                       lookback_days: int = 365) -> list[dict]:
    """
    All available S2 dates in the last lookback_days with NDVI mean and anomaly.
    Used for the sparkline chart.
    """
```

### `bin/dashboard_data.py`
Data preparation script (run by cron daily):
```
1. Download latest S2 product (last 14 days) if not already cached
2. Download latest ERA5-Land (temperature, precipitation) for matching dates
3. Compute seasonal baseline (if not cached or >30 days old)
4. Compute current state
5. Compute NDVI time series (last 365 days)
6. Compute ERA5 sparkline data (temp + precip last 90 days)
7. Write data/dashboard/state.json and data/dashboard/timeseries.json
```

### `web/app.py`
FastAPI web application:

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()
app.mount("/static", StaticFiles(directory="web/static"), name="static")
templates = Jinja2Templates(directory="web/templates")

@app.get("/")
async def index(request: Request):
    state = json.load(open("data/dashboard/state.json"))
    return templates.TemplateResponse("index.html", {"request": request, "state": state})

@app.get("/api/state")
async def api_state():
    return json.load(open("data/dashboard/state.json"))

@app.get("/api/timeseries")
async def api_timeseries():
    return json.load(open("data/dashboard/timeseries.json"))
```

### `web/templates/index.html`
Single-page dashboard with:
- **Hero number**: current NDVI anomaly Z-score with color coding (green/yellow/orange/red)
- **Status badge**: "Thriving" / "Normal" / "Stressed" / "Very Stressed"
- **NDVI sparkline**: 12-month time series with anomaly band shading (Chart.js)
- **Weather sidebar**: ERA5 temperature and precipitation sparklines (last 90 days)
- **Data freshness**: "Last cloud-free observation: N days ago"
- **Location map**: small static map showing the AOI

## File Structure
```
satview/
  baseline.py           # new: seasonal baseline computation
  anomaly.py            # new: current state vs baseline
bin/
  dashboard_data.py     # new: data prep script (run by cron)
web/
  app.py                # new: FastAPI app
  templates/
    index.html          # new: single-page dashboard
  static/
    style.css
    chart_init.js
data/
  dashboard/
    state.json           # current state
    timeseries.json      # historical timeseries
    {loc}_baseline.csv   # seasonal baseline (cached)
```

## New Dependencies
```
fastapi>=0.100.0
uvicorn>=0.23.0
jinja2>=3.1.0
pandas>=2.0.0
httpx>=0.24.0     # for telegram webhook (optional)
```

## Data Requirements
- Complete S2 archive for baseline computation: 2015-present, ~70 cloud-free dates/year
- Fresh S2 product: ~500 MB download (can use `--cleanup` to delete zip after processing)
- Storage for dashboard data: <1 MB (JSON files only)
- Baseline recomputed monthly; timeseries updated daily

## Implementation Steps

### Phase 1: Index + baseline computation (1 day)
1. Create `satview/indices.py` with `ndvi()` and `compute_spatial_mean()` (if not done for plan #2)
2. Create `satview/baseline.py:compute_seasonal_baseline()` — iterate all S2 products, compute mean NDVI per DOY window, save CSV
3. Unit test: verify baseline shape, verify DOY window wraps correctly at year end (DOY 355-365 + 1-10)

### Phase 2: Anomaly computation (0.5 days)
1. Implement `satview/anomaly.py:compute_current_state()` and `compute_timeseries()`
2. Test: manually verify that the most recent S2 product yields a sensible NDVI anomaly

### Phase 3: Data prep script (0.5 days)
1. Write `bin/dashboard_data.py` orchestrating all steps
2. Run end-to-end: verify `data/dashboard/state.json` and `timeseries.json` are produced
3. Set up cron job: `0 8 * * * python bin/dashboard_data.py`

### Phase 4: Web app (1 day)
1. Scaffold FastAPI app with single route
2. Build `index.html` template:
   - Hero NDVI anomaly number (styled green/red)
   - Chart.js sparkline for NDVI over time with shaded baseline band
   - Temp + precip sparklines in sidebar
3. Run locally: `uvicorn web.app:app --reload`

### Phase 5: Notifications (0.5 days, optional)
Telegram bot weekly digest:
```python
import httpx
TELEGRAM_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def send_digest(state: dict):
    msg = f"*Valle de Paravachasca — Resumen Semanal*\n"
    msg += f"NDVI actual: {state['ndvi_mean']:.3f} (Z = {state['ndvi_anomaly_z']:+.2f})\n"
    msg += f"Estado: {state['status']}\n"
    httpx.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
               json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"})
```

## Testing Strategy
1. Run `bin/dashboard_data.py` and verify all output files are produced
2. Inspect `state.json` — confirm NDVI anomaly is within plausible range (-3 to +3 Z-score)
3. Launch web app and verify dashboard renders in browser
4. Test with old date forced as "current" to verify stressed/thriving status logic
5. Test Telegram digest manually before cron setup

## Follow-up / Enhancements
- **Multi-location comparison**: Side-by-side Anisacate vs. Paravachasca
- **Burn scar exclusion**: Mask recently burned pixels from NDVI anomaly computation
- **Fire risk integration**: Add fire risk indicator (from plan #7/fire_risk_map_design.md) as a second hero metric
- **Historical events**: Annotate 2020 fire event on the sparkline chart
- **Mobile-responsive**: Ensure layout works on phone for field use
- **iFrame embed**: Single-image API endpoint returning a status badge PNG (embed anywhere)

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: Baseline computation | 1 day |
| Phase 2: Anomaly computation | 4 hours |
| Phase 3: Data prep script | 4 hours |
| Phase 4: Web app | 1 day |
| Phase 5: Telegram notifications | 4 hours |
| **Total** | **~3.5 days** |
