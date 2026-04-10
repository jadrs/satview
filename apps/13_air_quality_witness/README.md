# App 13: Air Quality Witness

Uses Sentinel-5P TROPOMI (free from CDSE, 2018+) to track NO2, CO, and aerosol
index over the Córdoba region.  Traces smoke plume extent and duration after
large Paravachasca fires.  Correlates with ERA5-Land wind direction to show
smoke transport.

## How It Works

```
CDSE (same auth as Sentinel-1/2)
  → query TROPOMI L2 products by bbox + date range
  → download .nc4 HDF5 files
  → read_tropomi_variable()  lat/lon/value/qa from HDF5
  → reproject_swath()         scattered swath → regular grid (scipy.griddata)
  → visualize_date()          matplotlib false-color map
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

Requires CDSE credentials in `.env` (same as for Sentinel-2):
```
CDSE_USER=your@email.com
CDSE_PASSWORD=yourpassword
```

## Install

```bash
cd apps/13_air_quality_witness
pip install -r requirements.txt
```

## Usage

```bash
# Download NO2 data for September 2020 (catastrophic fire)
python main.py --download --product NO2 --date-start 2020-09-01 --date-end 2020-09-30

# Download aerosol index for the fire period
python main.py --download --product AER_AI --date-start 2020-09-06 --date-end 2020-10-15

# Visualize a single date
python main.py --visualize --product AER_AI --date 2020-09-15

# Generate smoke event animation frames (every 5 days)
python main.py --smoke-event 2020-09-06 2020-10-15
```

## Products

| Product | Variable | Resolution | Meaning |
|---------|---------|------------|---------|
| NO2 | tropospheric column | 5.5×3.5km | Combustion indicator |
| CO | total column | 7×7km | Smoke tracer |
| AER_AI | 354/388nm index | 5.5×3.5km | Smoke/dust aerosol |
| CH4 | mixing ratio | 7×7km | Methane from fires |

## Aerosol Index Interpretation

| AER_AI | Meaning |
|--------|---------|
| < 0 | Clear air |
| 0–2 | Moderate haze |
| 2–5 | Heavy smoke |
| > 5 | Extreme smoke event |

## Known Limitations

- TROPOMI spatial resolution (3.5–7km) is much coarser than Sentinel-2 (10m).
- Cloud-contaminated pixels have qa_value < 0.75 and are excluded.
- Swath-to-grid reprojection introduces some spatial smoothing.
- Daily revisit: only 1 overpass per day per location.
