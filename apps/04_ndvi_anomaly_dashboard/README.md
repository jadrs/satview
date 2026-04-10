# App 04: NDVI Anomaly Dashboard

A single-page web app showing the current vegetation status of the Paravachasca
valley as a Z-score anomaly versus a 9-year seasonal baseline.  Green = thriving,
yellow = stressed, red = very stressed.  Temperature and precipitation sparklines
provide the weather context.

## How It Works

```
data_prep.py (run daily via cron)
  ├── scan Sentinel-2 cache → NDVI per date
  ├── compute_seasonal_baseline()  per-DOY mean/std over 9 years
  ├── compute_anomaly()            current z-score
  ├── daily_era5_means()           temperature + precipitation
  └── write data/state.json + data/timeseries.json

app.py (FastAPI web server — always running)
  ├── GET /            → Jinja2 dashboard HTML
  ├── GET /api/state   → current anomaly JSON
  └── GET /api/timeseries → 12-month time series JSON

Browser (Chart.js)
  └── fetches /api/* and renders sparklines
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel,era5,analysis]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

Download data for the past 9+ years:
```bash
python bin/download.py 26_paravachasca_cordoba 20150101 20241231 --mission sentinel_2
python bin/download.py 26_paravachasca_cordoba 20150101 20241231 --mission era5_land
```

## Install

```bash
cd apps/04_ndvi_anomaly_dashboard
pip install -r requirements.txt
mkdir -p data
```

## Usage

### Step 1: Generate data

```bash
python data_prep.py --loc 26_paravachasca_cordoba
```

### Step 2: Start the web server

```bash
uvicorn app:app --host 0.0.0.0 --port 8000
# Open http://localhost:8000
```

### Scheduling data refresh (cron)

```cron
0 9 * * *  SATVIEW_CONFIG=/path/to/config.json python3 /path/to/apps/04_ndvi_anomaly_dashboard/data_prep.py >> /tmp/dashboard.log 2>&1
```

## Status Labels

| Label | Z-score | Meaning |
|-------|---------|---------|
| Thriving | ≥ 1.5 | Significantly above seasonal average |
| Normal | 0.5 – 1.5 | Within expected range |
| Stressed | −1.0 – 0.5 | Below average |
| Very Stressed | < −1.0 | Significantly below average (drought / fire) |

## Outputs

| File | Description |
|------|-------------|
| `data/state.json` | Current anomaly, z-score, status label |
| `data/timeseries.json` | 12-month NDVI + ERA5 time series |

## Architecture

```
app.py           ← FastAPI server (serve-only, never touches rasterio)
data_prep.py     ← cron-driven pipeline (rasterio, pandas, baseline)
templates/       ← Jinja2 HTML
static/          ← Chart.js-based sparklines
data/            ← JSON files written by data_prep.py
```

## Known Limitations

- The baseline requires at least 3 years of data per DOY window; earlier
  years may show NaN z-scores.
- Data freshness depends on cron frequency and satellite availability.
- No authentication — expose only on a local network or behind a reverse proxy.
