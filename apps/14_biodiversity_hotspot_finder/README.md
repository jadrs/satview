# App 14: Biodiversity Hotspot Finder

Cross-references iNaturalist citizen science observations with Sentinel-2 NDVI to identify biodiversity hotspots in the Paravachasca valley and detect "silent losses" — species diversity declines following wildfire events.

## How It Works

```
iNaturalist API (/v1/observations, paginated, no auth)
  → fetch_observations()      bbox + date filter → flat list of obs
  → aggregate_to_hex()        H3 hex grid (resolution 7, ~500m cells)
                              species_richness + obs_count per cell
  → spatial_join_ndvi()       sample NDVI at each hex centroid
                              from best available Sentinel-2 product
  → build_heatmap()           matplotlib scatter: species richness map
```

## Prerequisites

```bash
pip install -e "/path/to/satview"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

## Install

```bash
cd apps/14_biodiversity_hotspot_finder
pip install -r requirements.txt
```

## Usage

```bash
# Download observations (all time)
python main.py --fetch

# Download for a specific date range
python main.py --fetch --date-start 2020-01-01 --date-end 2023-12-31

# Limit number of observations (default: 5000)
python main.py --fetch --max-results 2000

# Generate biodiversity heatmap PNG
python main.py --heatmap

# Full pipeline
python main.py --fetch --heatmap
```

## Outputs

| File | Description |
|------|-------------|
| `data/observations.csv` | Raw iNaturalist observations (lat, lon, taxon, date) |
| `data/hex_grid.json` | Aggregated hex cells (species richness, obs count, NDVI) |
| `output/biodiversity_heatmap.png` | Species richness scatter map (dark background) |

## Data Sources

### iNaturalist
- **API**: `https://api.inaturalist.org/v1/`
- **Auth**: None required for read-only access
- **Rate limit**: 100 req/min (enforced with 0.7s delay between pages)
- **Quality grades**: `research` (default), `needs_id`, `casual`
- **Coverage**: 2008–present; Paravachasca valley has active naturalist community

### Sentinel-2 NDVI
- Uses existing S2 data from the satview cache (downloaded via other apps)
- Selects the product with highest SCL clear-sky fraction
- Samples NDVI at each hex centroid using rasterio

## Spatial Resolution

H3 resolution 7 ≈ 500m average edge length (~0.47 km² per cell). This matches the effective spatial uncertainty of many iNaturalist observations (GPS in dense forest degrades to ~100–500m).

To change resolution, edit `aggregate_to_hex(obs, resolution=7)` in `main.py:build_heatmap()`.

| H3 Resolution | Edge Length | Cell Area |
|---------------|-------------|-----------|
| 6 | ~1.2 km | ~3.6 km² |
| 7 | ~500 m | ~0.47 km² |
| 8 | ~200 m | ~0.08 km² |

## Silent Losses Analysis

After a fire, observation diversity typically drops as:
1. Specialists vanish (habitat obligate species)
2. Generalists persist or increase (disturbance adapted)
3. Recovery varies by taxon (insects < birds < plants)

To detect silent losses, compare species richness per hex cell between a pre-fire and post-fire date window:

```bash
# Fetch pre-fire baseline (2018-2019, before major 2020 fires)
python main.py --fetch --date-start 2018-01-01 --date-end 2019-12-31
cp data/hex_grid.json data/hex_grid_prefire.json

# Fetch post-fire (2021-2022, recovery period)
python main.py --fetch --date-start 2021-01-01 --date-end 2022-12-31
python main.py --heatmap

# Compare hex_grid_prefire.json vs hex_grid.json:
# hex cells where species_richness dropped > 20% → silent loss candidates
```

## NDVI vs. Species Richness Correlation

The hex grid JSON contains both `species_richness` and `mean_ndvi` per cell.
Load into pandas for correlation analysis:

```python
import json, pandas as pd
with open("data/hex_grid.json") as f:
    grid = json.load(f)
df = pd.DataFrame(grid).dropna(subset=["mean_ndvi"])
print(df[["species_richness", "mean_ndvi"]].corr())
```

Expected: positive correlation (r ~ 0.3–0.6) reflecting the habitat quality–biodiversity link.

## Known Limitations

- **Observer bias**: iNaturalist records cluster near roads, trails, and populated areas. Raw observation density ≠ actual biodiversity.
- **Temporal bias**: Peak observation seasons (spring/summer) dominate time-unfiltered queries.
- **H3 fallback**: If `h3` package is unavailable, falls back to 0.005° square grid (~500m cells at this latitude). Results are compatible but labeled `{lat}_{lon}` instead of H3 index strings.
- **NDVI sampling**: Point-sampled at cell centroid only; no spatial aggregation within the cell.
- **Quality grade**: `research`-grade observations are community-verified but still contain errors. Use `needs_id` for higher volume at lower accuracy.
