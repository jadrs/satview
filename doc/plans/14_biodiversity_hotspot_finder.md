# Plan: Biodiversity Hotspot Finder

## Overview
Cross-reference iNaturalist species observations (free API) with NDVI/vegetation health maps to find where biodiversity clusters correlate with landscape condition. Identify "silent losses" — locations where species observation frequency drops off after fire or clearing events. Bridges citizen science with satellite remote sensing.

## Architecture

```
New data source:
  iNaturalist API (api.inaturalist.org/v1)
    └── satview/inaturalist.py        new: iNat API client + spatial join
          └── data/cache/{loc}/sentinel_2/  existing S2 NDVI rasters
                └── satview/indices.py      existing: NDVI, NDWI
                      └── bin/biodiversity_map.py  new: visualization
                            └── web/biodiversity.py  optional: interactive map
```

## Existing Code to Reuse
- `satview/indices.py` (plan #2) — `ndvi()`, `compute_spatial_mean()`
- `satview/pixel_lookup.py` (plan #8) — `latlon_to_pixel()`, `read_pixel_value()`
- `animate.py:find_products()` — discover S2 products
- `ingestor.py:_location_geom()` — load AOI polygon
- `satview/config.py:load_config()`

## New Code Required

### `satview/inaturalist.py`
iNaturalist API client and spatial analysis utilities.

```python
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

INAT_BASE = "https://api.inaturalist.org/v1"

class iNatClient:
    """
    Downloads species observations from iNaturalist within a bounding box.
    No authentication required for read-only access (rate limit: 100 req/min).
    """

    def get_observations(
        self,
        bbox: tuple[float, float, float, float],  # (west, south, east, north)
        date_start: str = "2010-01-01",
        date_end: str = None,
        quality_grade: str = "research",           # research | needs_id | casual
        per_page: int = 200,                       # max 200 per request
        taxon_ids: list[int] = None,               # filter by taxon (optional)
    ) -> pd.DataFrame:
        """
        Returns DataFrame with columns:
          obs_id, lat, lon, observed_on, taxon_id, taxon_name, iconic_taxon,
          quality_grade, num_identification_agreements
        Handles pagination automatically.
        """

    def get_species_counts(
        self,
        bbox: tuple,
        date_range: tuple[str, str] = None,
        place_id: int = None,
    ) -> pd.DataFrame:
        """
        Returns species richness counts per cell (using /v1/observations/species_counts).
        """

    def get_taxon(self, taxon_id: int) -> dict:
        """Fetch taxon metadata (name, rank, ancestry, photos)."""

def spatial_join_ndvi(
    observations: pd.DataFrame,
    ndvi_tif: str,
) -> pd.DataFrame:
    """
    Add NDVI value at each observation's lat/lon to the DataFrame.
    Uses satview/pixel_lookup.py:read_pixel_value().
    Returns observations with added 'ndvi' column.
    """

def compute_hex_grid(
    observations: pd.DataFrame,
    aoi_bbox: tuple,
    hex_size_m: float = 500.0
) -> pd.DataFrame:
    """
    Aggregate observations into a hexagonal grid.
    Returns DataFrame with hex_id, center_lat, center_lon,
    obs_count, species_richness, mean_ndvi.

    Uses H3 hexagonal indexing library (Uber H3) if available,
    otherwise falls back to regular square grid.
    """

def find_silent_losses(
    observations: pd.DataFrame,
    fire_events: list[dict],   # [{date, burn_mask_tif}, ...]
    buffer_m: float = 1000.0,
    lookback_years: int = 2,
    lookforward_years: int = 2,
) -> pd.DataFrame:
    """
    For each fire event, compare:
      - Species diversity in pixels that burned vs. didn't burn
      - Observation frequency: 2 years before vs. 2 years after fire

    Returns: grid cells with significant drops in obs_count or species richness
    post-fire. These are "silent losses" candidates.
    """
```

### `bin/biodiversity_map.py`
Visualization and analysis:

```
CLI args:
  --loc          location id
  --mode         heatmap | correlation | silent_losses | time_series
  --date-start   start of observation window
  --date-end     end of observation window
  --taxon        filter by iconic taxon: Plantae | Animalia | Aves | Reptilia | etc.
  --output       PNG or HTML path
  --config

Modes:
  heatmap:       Hex grid colored by species richness, NDVI as background
  correlation:   Scatter plot: per-hex NDVI vs. species richness
  silent_losses: Map of grid cells where obs_count dropped post-fire
  time_series:   Monthly obs_count vs. NDVI time series (dual-axis)
```

### Visualization details

**Heatmap mode**:
```python
def render_biodiversity_heatmap(
    hex_grid: pd.DataFrame,
    ndvi_tif: str,          # NDVI raster as background
    output: str,
    variable: str = "species_richness"  # or "obs_count"
):
    """
    Background: NDVI in greyscale or light green
    Hex overlay: colored by species richness (viridis colormap)
    Optional: filter by minimum obs_count to hide sparse cells
    """
```

**Correlation plot**:
```python
def render_ndvi_richness_correlation(hex_grid: pd.DataFrame, output: str):
    """
    Scatter plot: x=mean_ndvi, y=species_richness per hex
    Color = iconic_taxon (if filtered)
    Add trend line (numpy polyfit)
    Annotate: Pearson r, p-value
    """
```

**Silent losses map**:
```python
def render_silent_losses(
    observations_pre: pd.DataFrame,  # before fire
    observations_post: pd.DataFrame, # after fire
    burn_mask_tif: str,
    output: str
):
    """
    Background: true-color S2 composite
    Overlay: burn mask (red) + observation points (green = pre, gray = post)
    Annotate: cells with >50% drop in observations post-fire
    """
```

## Data Fetching Notes

iNaturalist API key points:
- `/v1/observations`: individual observations with coordinates
- `/v1/observations/species_counts`: species richness per area
- Query by bbox: `nelat={N}&nelng={E}&swlat={S}&swlng={W}`
- Date filter: `d1=YYYY-MM-DD&d2=YYYY-MM-DD`
- Quality filter: `quality_grade=research` (verified by community)
- Pagination: `page=N&per_page=200` (max per request)
- Research-grade observations for Paravachasca area: likely 500-5,000 total

Paravachasca AOI bbox (WGS84): SW: (-31.895, -64.633), NE: (-31.505, -64.197)

## File Structure
```
satview/
  inaturalist.py              # new: iNat client + spatial join
bin/
  biodiversity_map.py         # new: visualization + analysis
  download_inat.py            # new: one-time observation download + cache
data/
  inat/
    {loc}_observations.csv    # cached observation download
    {loc}_species_counts.csv
    {loc}_hex_grid.csv
  biodiversity/
    heatmap_{loc}.png
    correlation_{loc}.png
    silent_losses_2020_{loc}.png
```

## New Dependencies
```
pandas>=2.0.0      # data processing
requests           # already in requirements.txt
h3>=3.7.6          # hexagonal grid (Uber H3, optional)
matplotlib>=3.7.0  # visualization
scipy>=1.9.0       # correlation statistics
# No API key needed for iNaturalist read access
```

## Data Requirements
- iNaturalist observations: free, paginated API — Paravachasca likely has <5,000 research-grade obs
- NDVI rasters: existing S2 archive
- Storage: observation CSV <5 MB; hex grid CSV <1 MB

## Implementation Steps

### Phase 1: iNat API client (0.5 days)
1. Implement `iNatClient.get_observations()` with pagination
2. Download all research-grade observations for Paravachasca bbox
3. Cache to `data/inat/{loc}_observations.csv`
4. Quick EDA: how many observations? what taxa? what years?

### Phase 2: Spatial join with NDVI (0.5 days)
1. Implement `spatial_join_ndvi()` using `pixel_lookup.py:read_pixel_value()`
2. For each observation, look up the NDVI on the nearest cloud-free S2 date within ±30 days
3. Verify: forest/scrub observations should have higher NDVI than road/clearing observations

### Phase 3: Hex grid aggregation (0.5 days)
1. Implement `compute_hex_grid()` with 500m hexagons
2. Compute species_richness and obs_count per hex
3. Verify: hex cells in natural forest should have more species than hex cells in urban/farm areas

### Phase 4: Visualization (1 day)
1. Implement heatmap mode (hex grid over NDVI background)
2. Implement correlation scatter plot
3. Implement silent losses comparison (pre/post 2020 fire)

### Phase 5: Silent loss detection (1 day)
1. Integrate with burn history from plan #3 (burn_mask.tif)
2. Compare observations 2 years before vs. 2 years after each fire event
3. Identify cells with significant richness drop
4. Map and annotate candidates

## Testing Strategy
1. **Spatial test**: Plot observation points on a map — should cluster in natural areas, not roads
2. **NDVI correlation**: Pearson r between NDVI and species_richness should be positive for plants; relationship may be hump-shaped for animals
3. **Silent loss test**: Cells burned in 2020 should show fewer observations in 2021-2022 vs. 2018-2019
4. **Taxon filter**: Filter for Aves (birds) — should find birding hotspot clusters near water/forest edges
5. **API rate test**: Verify pagination handles >200 observations correctly without duplicates

## Follow-up / Enhancements
- **GBIF integration**: Pull GBIF occurrence data (more historical records pre-2010) as complement to iNaturalist
- **Threatened species overlay**: Highlight observation locations of IUCN Red List species
- **Phenology tracking**: When do specific species appear (first observation date vs. NDVI green-up)?
- **Ligustrum invasion indicator**: Post-fire Ligustrum invasion areas (from plan #3) should show lower native plant diversity — test this hypothesis
- **Community tool**: Web map showing your observations in context of satellite landscape condition
- **Longitudinal richness**: Compute species accumulation curve for each hex cell over time

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: iNat API client | 4 hours |
| Phase 2: Spatial join | 4 hours |
| Phase 3: Hex grid | 4 hours |
| Phase 4: Visualizations | 1 day |
| Phase 5: Silent loss detection | 1 day |
| **Total** | **~2 weeks** |
