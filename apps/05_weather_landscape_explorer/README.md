# App 05: Weather × Landscape Correlation Explorer

An interactive Streamlit app with a date slider and four synchronized panels:
- **True color** — Sentinel-2 B04/B03/B02
- **Temperature** — ERA5-Land t2m heatmap (blue→red)
- **Precipitation** — ERA5-Land tp (white=dry, blue=wet)
- **NDVI Anomaly** — vegetation Z-score (red=stressed, green=thriving)

Slide through time to watch a heatwave or drought propagate from the weather
signal into visible landscape browning.

## How It Works

```
render_panels.py  (run once or nightly)
  ├── For each cloud-free S2 date:
  │     ├── true_color:    read_bands B04/B03/B02 → PNG
  │     ├── temperature:   read_era5_raster t2m → heatmap PNG
  │     ├── precipitation: read_era5_raster tp  → blue-gradient PNG
  │     └── ndvi_anomaly:  NDVI Z-score         → RdYlGn PNG
  └── Write panels/<YYYYMMDD>/*.png + panels/index.json

app.py  (Streamlit — always running)
  └── date slider → load 4 PNGs from panels/ → display
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel,era5,analysis]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

Data download:
```bash
python bin/download.py 26_paravachasca_cordoba 20150101 20241231 --mission sentinel_2
python bin/download.py 26_paravachasca_cordoba 20150101 20241231 --mission era5_land
```

## Install

```bash
cd apps/05_weather_landscape_explorer
pip install -r requirements.txt
```

## Usage

### Step 1: Pre-render panels

```bash
python render_panels.py --loc 26_paravachasca_cordoba
# Re-render: python render_panels.py --force
```

This generates `panels/<YYYYMMDD>/*.png` (≈ 280 MB for a full 9-year archive).

### Step 2: Launch the Streamlit app

```bash
streamlit run app.py
# Opens in browser at http://localhost:8501
```

## Outputs

| Directory | Description |
|-----------|-------------|
| `panels/<YYYYMMDD>/true_color.png` | 800×800 natural-color composite |
| `panels/<YYYYMMDD>/temperature.png` | 800×800 ERA5 temperature heatmap |
| `panels/<YYYYMMDD>/precipitation.png` | 800×800 ERA5 precipitation |
| `panels/<YYYYMMDD>/ndvi_anomaly.png` | 800×800 NDVI Z-score map |
| `panels/index.json` | Panel metadata index |

## Known Limitations

- ERA5 panels require ERA5-Land data downloaded for the same dates as Sentinel-2.
  If no ERA5 data is available, those panels show "No data".
- Pre-rendering is memory-intensive (~8 GB RAM for full archive).
  Use `--min-clear 0.70` to skip cloudy dates and reduce the total.
