# App 09: River Pulse Monitor

Tracks the Rio Anisacate's visible water width, water index (NDWI), and
riparian greenness over time using Sentinel-2 imagery.  Detects drought stress
and flood risk via seasonal Z-score anomaly detection.

## How It Works

```
River centerline (manual QGIS digitization)
  ↓
For each cloud-free S2 product:
  ├── NDWI_water = (B03-B08)/(B03+B08)  → water mask
  ├── Morphological cleanup (scipy)
  ├── Perpendicular transects along centerline → water width (px)
  ├── Riparian NDVI (buffer around water edge)
  └── Write to river_timeseries.csv

Anomaly detection (pandas + satview.baseline):
  ├── Seasonal baseline (per-DOY mean/std)
  └── Z-score: drought_stress (z < -2) | flood_risk (z > +2)
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

**Manual step required** — digitize the river centerline in QGIS:
1. Open QGIS, load a S2 true-color composite as background
2. Create a new GeoJSON layer (CRS: EPSG:4326)
3. Draw a LineString along the Rio Anisacate centerline
4. Save as `resources/anisacate_river_centerline.geojson`

A placeholder file exists with approximate coordinates; results will be
inaccurate until replaced with a properly digitized centerline.

## Install

```bash
cd apps/09_river_pulse_monitor
pip install -r requirements.txt
```

## Usage

```bash
# Build the time series (first run takes a while)
python main.py --build-timeseries --loc 25_anisacate_cordoba

# Check latest for anomalies
python main.py --monitor

# Plot
python main.py --plot

# All steps
python main.py --build-timeseries --monitor --plot
```

## Outputs

| File | Description |
|------|-------------|
| `output/river_timeseries.csv` | Per-date: width, NDWI, riparian NDVI |
| `output/river_timeseries.png` | Time-series plot |

## Interpreting Results

| Status | Meaning |
|--------|---------|
| `normal` | Water width within 2σ of seasonal baseline |
| `drought_stress` | Width more than 2σ below baseline |
| `flood_risk` | Width more than 2σ above baseline |

## Known Limitations

- Water width is measured in pixels, not meters (1 pixel ≈ 10m at Sentinel-2 resolution).
- The placeholder centerline must be replaced with a properly digitized one.
- B11 (20m) NDWI is more accurate for water detection; this uses B08+B03 (10m) instead.
