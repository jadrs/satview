# App 10: Climate Anomaly Calendar

A GitHub-contributions-style visualization where each cell is one day of the
year, colored by how anomalous that day's temperature, precipitation, or NDVI
was versus the historical seasonal baseline.  Instantly reveals drought years,
unusually wet seasons, and post-fire recovery patterns.

## Example

```
      Jan  Feb  Mar  Apr  May  Jun  Jul  Aug  Sep  Oct  Nov  Dec
Mon  ▓▓░░  ░░░░  …  (each square = 1 day, color = Z-score)
Tue  …
…
Sun  …
```

## How It Works

```
ERA5-Land cache → daily_era5_means() → per-DOY baseline → z-score per day
Sentinel-2 cache → NDVI per product → per-DOY baseline → z-score per observation

calendar_render.render_year()
  → 53 columns × 7 rows (ISO week × weekday)
  → each cell = FancyBboxPatch colored by z-score
  → colormap: RdBu_r (temp), BrBG (precip), RdYlGn (NDVI)
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel,era5,analysis]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

Data:
```bash
python bin/download.py 26_paravachasca_cordoba 20150101 20241231 --mission era5_land
python bin/download.py 26_paravachasca_cordoba 20150101 20241231 --mission sentinel_2
```

## Install

```bash
cd apps/10_climate_anomaly_calendar
pip install -r requirements.txt
```

## Usage

```bash
# Single year, temperature anomaly
python main.py --year 2022 --variable t2m

# All years, precipitation
python main.py --all-years --variable tp

# NDVI anomaly for 2020 (fire year)
python main.py --year 2020 --variable ndvi

# Multi-variable A2 poster for 2020-2023
python main.py --poster 2020 2021 2022 2023

# Different styles
python main.py --year 2022 --variable t2m --style diverging
```

## Variables

| Variable | Colormap | Meaning |
|----------|---------|---------|
| `t2m` | RdBu_r | Temperature (blue=cold, red=hot) |
| `tp` | BrBG | Precipitation (brown=dry, green=wet) |
| `ndvi` | RdYlGn | Vegetation (red=stressed, green=thriving) |
| `relative_humidity` | BrBG | Humidity |
| `wind_speed` | PuOr | Wind |

## Outputs

| File | Description |
|------|-------------|
| `output/calendar_<var>_<year>.png` | Single-year calendar |
| `output/poster_<years>.png` | Multi-variable multi-year poster |

At 200 DPI, each calendar fits on A4; the 4-variable poster fits A2.

## Known Limitations

- NDVI anomaly is based on discrete satellite overpass dates (5-day revisit),
  not daily — most days will show gray (no observation).
- ERA5-Land has ~5-day latency; recent weeks may be missing.
- Baseline requires at least 3 years of historical data per DOY window.
