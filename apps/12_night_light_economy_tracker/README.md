# App 12: Night Light Economy Tracker

Uses VIIRS Day/Night Band monthly composites (~500m) to track nighttime light
intensity in the Paravachasca valley.  Night lights serve as a proxy for
economic activity, energy poverty, seasonal population, and tourism.

## How It Works

```
EOG/NOAA (eogdata.mines.edu)
  → JWT authentication
  → Download VIIRS VNL V2 monthly tiles (tile 75S060W, .tif.gz)
  → Decompress + crop to AOI
  → Extract spatial mean radiance per month → CSV time series
  → Visualize: monthly map, timelapse, growth delta
```

## Prerequisites

**EOG account** — free registration at https://eogdata.mines.edu/

Add to `.env`:
```
EOG_USER=your@email.com
EOG_PASSWORD=yourpassword
```

```bash
pip install -e "/path/to/satview"
```

## Install

```bash
cd apps/12_night_light_economy_tracker
pip install -r requirements.txt
```

## Usage

```bash
# Download all months for 2022
python main.py --download --year 2022

# Extract radiance time series
python main.py --timeseries

# Single month map
python main.py --map --year 2022 --month 12
```

## Outputs

| File | Description |
|------|-------------|
| `data/vnl_YYYY_MM.tif` | Monthly VNL composite (cropped to AOI) |
| `output/nightlights_timeseries.csv` | Monthly mean, p90, urban pixel count |
| `output/nightlights_YYYY_MM.png` | False-color radiance map |

## Validation

**Expected patterns:**
- December/January brighter than June/July (summer tourism season)
- COVID lockdowns (March–June 2020) should show a detectable dip
- 2020 catastrophic fire: reduced agriculture activity → possible dimming

## Known Limitations

- Requires free EOG account registration.
- VNL tile filenames change with each data release; URL may need updating.
- Radiance in the Paravachasca valley is low (rural area) — very sensitive
  to the URL tile naming convention.
