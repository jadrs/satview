# App 02: Phenological Clock

A publication-quality polar chart showing the vegetation phenology of the
Paravachasca valley from 2015 to present.  Each ring is one calendar year;
angular position is day-of-year; color is mean NDVI — green in the wet summer,
brown in the dry winter.  Drought years show a compressed or delayed green arc.

## Example Output

```
         Jan
     ·  ·  ·  ·
  Dec        ·  Feb
     ●  2023
       ●  2022
        ● 2021
     …   (inner rings = older years)
```

Each dot is one cloud-free Sentinel-2 observation.  Gaps indicate persistent
cloud cover (no dot ≠ no vegetation; it means the satellite couldn't see through
the clouds that day).

## How It Works

```
Sentinel-2 cache
  → find_products()        list all S2 products for the location
  → scl_clear_fraction()   filter cloudy observations
  → compute_ndvi_mean()    mean NDVI per observation (B08, B04)
  → polar_plot.render()    matplotlib polar scatter
  → PNG file
```

## Prerequisites

1. **satview installed**:
   ```bash
   pip install -e "/path/to/satview[sentinel,mp4,analysis]"
   ```

2. **Sentinel-2 data in the cache** — the more years the better:
   ```bash
   python bin/download.py 26_paravachasca_cordoba 20150101 20241231 --mission sentinel_2
   ```

3. **Set SATVIEW_CONFIG** (if running from outside the repo root):
   ```bash
   export SATVIEW_CONFIG=/path/to/satview/config.json
   ```

## Install

```bash
cd apps/02_phenological_clock
pip install -r requirements.txt
```

## Usage

```bash
# Default: Paravachasca valley, 2015–present, 300 DPI
python main.py

# Anisacate, lower DPI for quick preview
python main.py --loc 25_anisacate_cordoba --dpi 100

# Custom date range
python main.py --date-start 2018-01-01 --date-end 2023-12-31

# Lower cloud filter (more dots but noisier)
python main.py --min-clear 0.50

# Explicit output path
python main.py --output /tmp/phenoclock.png
```

## Output

| File | Description |
|------|-------------|
| `output/phenoclock_<loc>_<years>.png` | Polar chart PNG (300 DPI by default) |

At 300 DPI the chart is suitable for printing at A3 (29.7×42 cm) or smaller.

## Architecture

```
main.py
├── collect_ndvi_records()
│     ├── animate.find_products()        list cached S2 product dirs
│     ├── quality.scl_clear_fraction()   cloud filter
│     └── indices.compute_ndvi_mean()    per-image NDVI mean
└── polar_plot.render()                  matplotlib polar scatter
```

## Interpreting the Chart

| Color | Meaning |
|-------|---------|
| Deep green | Vigorous vegetation (NDVI ≈ 0.7–0.9) |
| Yellow-green | Moderate vegetation (NDVI ≈ 0.4–0.6) |
| Yellow | Low vegetation / dry grass (NDVI ≈ 0.2–0.4) |
| Orange-red | Bare soil / severe drought (NDVI < 0.2) |

**What to look for:**
- The green arc shifts earlier/later in different years → changing seasons
- 2020 may show a longer brown arc (catastrophic fire year)
- La Niña years typically show a compressed green arc (drier)

## Known Limitations

- Requires locally downloaded Sentinel-2 products; does not download on demand.
- Only B08 and B04 bands are needed — B11 is not required.
- Spatial mean NDVI includes all non-nodata pixels; persistent cloud shadows
  can bias values slightly downward.
