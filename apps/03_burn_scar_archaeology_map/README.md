# App 03: Burn Scar Archaeology Map

Stacks every fire event in the Paravachasca valley from 2015 to present as
translucent colored layers on a single canvas.  Older burns appear in cool
tones (blue/teal), recent burns in hot tones (orange/red).  The result is a
"geological strata" map showing how fire repeatedly reshapes the same landscape.

## How It Works

```
Known fire events (embedded in main.py)
  ├── For each event: find pre- and post-fire Sentinel-2 products
  ├── Compute dNBR = pre_NBR − post_NBR  (NBR uses B08 + B12)
  ├── Apply threshold (0.27) to classify burned pixels
  └── Assemble 7-band fire history GeoTIFF

Fire history GeoTIFF (7 bands):
  Band 1: burn_count           — how many fires hit each pixel
  Band 2: years_since_last     — time since most recent burn
  Band 3: last_burn_year       — year of most recent burn
  Band 4: last_dnbr            — severity of most recent burn
  Band 5: max_dnbr             — worst severity ever recorded
  Band 6: inter_fire_interval  — mean years between successive fires
  Band 7: first_burn_year      — year of first recorded burn

Visualizations (4 modes):
  strata      — translucent layered overlay, newest on top
  severity    — discrete dNBR severity classes
  count       — burn count per pixel
  years_since — years since last fire
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

Download Sentinel-2 data covering September–October for each fire year:
```bash
python bin/download.py 26_paravachasca_cordoba 20150801 20221231 --mission sentinel_2
```

## Install

```bash
cd apps/03_burn_scar_archaeology_map
pip install -r requirements.txt
```

## Usage

```bash
# Default: strata mode
python main.py --loc 26_paravachasca_cordoba

# All four visualizations at once
python main.py --mode all

# Lower severity threshold (more pixels classified as burned)
python main.py --dnbr-threshold 0.10 --mode severity

# List the known fire events
python main.py --list-events
```

## Outputs

| File | Description |
|------|-------------|
| `output/fire_history_<loc>.tif` | 7-band fire history GeoTIFF |
| `output/burn_strata_<loc>.png` | Geological strata visualization |
| `output/burn_severity_<loc>.png` | dNBR severity class map |
| `output/burn_count_<loc>.png` | Burn count map |
| `output/burn_years_since_<loc>.png` | Years-since-fire map |

## dNBR Severity Classes

| dNBR range | Class |
|-----------|-------|
| < 0.10 | Unburned / regrowth |
| 0.10–0.27 | Low severity |
| 0.27–0.66 | Moderate severity |
| > 0.66 | High severity |

## Known Limitations

- Requires Sentinel-2 imagery from both before and after each fire.
- Fire events before 2015 are not covered (Sentinel-2 launched June 2015).
- Phenological differences between pre/post seasons can introduce false positives
  — the dNBR threshold of 0.27 is conservative to reduce these.
- MODIS data (2000–2014) could extend the history but is not yet implemented.
