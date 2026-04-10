# Plan: Phenological Clock

## Overview
A polar (circular) visualization where each ring is one calendar year, the angular position = day-of-year, and the color = NDVI or false-color composite value for that day. Reveals year-to-year shifts in the green/brown cycle of the Paravachasca valley — drought years visibly compress or delay the green arc. Makes a stunning publication-quality print at A2 or larger.

## Architecture

```
data/cache/{loc}/sentinel_2/          existing S2 archive
    └── bin/ndvi_timeseries.py         new: extract per-date spatial mean NDVI
          └── satview/indices.py       new: NDVI, NDWI, NBR computation
                └── bin/phenoclock.py  new: polar plot generator
```

## Existing Code to Reuse
- `animate.py:read_bands()` — reads B08, B04 GeoTIFFs from product dirs
- `animate.py:find_products()` — discovers all product dirs by date range
- `animate.py:_filter_product()` — cloud/coverage quality gate
- `quality.py:scl_clear_fraction()` — cloud fraction check
- `utils.py:p_normalize()` — normalization utilities
- `satview/config.py:load_config()` — config and paths

## New Code Required

### `satview/indices.py` (new module)
Core spectral index functions. This module is also needed by projects #3, #4, #7, #9.

```python
import numpy as np
import rasterio as rio

def read_band(product_dir: str, band_file: str) -> np.ndarray | None:
    """Read a single band GeoTIFF from a product directory. Returns (H, W) float32 or None."""

def ndvi(b08: np.ndarray, b04: np.ndarray) -> np.ndarray:
    """(B08 - B04) / (B08 + B04), safe division, output in [-1, 1]."""

def ndwi(b08: np.ndarray, b11: np.ndarray) -> np.ndarray:
    """(B08 - B11) / (B08 + B11), fuel moisture proxy."""

def nbr(b08: np.ndarray, b12: np.ndarray) -> np.ndarray:
    """(B08 - B12) / (B08 + B12), burn severity proxy."""

def ndwi_water(b03: np.ndarray, b08: np.ndarray) -> np.ndarray:
    """(B03 - B08) / (B03 + B08), open water detection (McFeeters)."""

def compute_spatial_mean(index: np.ndarray, scl_path: str | None = None) -> float:
    """Mean of valid (non-nodata, non-cloud) pixels in an index raster."""
```

### `bin/phenoclock.py`
```
CLI args:
  --loc          location id
  --date-start   YYYYMMDD (default: 2015-01-01, start of Sentinel-2 archive)
  --date-end     YYYYMMDD (default: today)
  --index        ndvi | false_color | true_color (default: ndvi)
  --min-clear    minimum SCL clear fraction (default: 0.70)
  --output       output PNG path (default: data/phenoclock_{loc}_{index}.png)
  --dpi          output resolution (default: 300)
  --config       path to config.json

Steps:
1. discover all S2 products in date range via find_products()
2. for each product: read B08 + B04 (or RGB bands), filter by cloud, compute spatial mean NDVI
3. collect (date, value) pairs into a DataFrame
4. render polar plot (matplotlib)
5. save as high-resolution PNG
```

## Polar Plot Rendering Details

```python
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import numpy as np
import pandas as pd

def render_phenoclock(df: pd.DataFrame, index_name: str, output: str, dpi: int = 300):
    """
    df columns: date (datetime), value (float)
    - One ring per year
    - Ring radius = year index (innermost = earliest year)
    - Angle = day-of-year mapped to [0, 2*pi] (0 = Jan 1, top = Jan 1)
    - Color = NDVI value mapped through RdYlGn colormap
    - Gaps (missing/cloudy dates) left blank (no marker)
    - Add year labels at radius, month tick marks on outer ring
    """
    fig, ax = plt.subplots(figsize=(14, 14), subplot_kw=dict(projection='polar'))

    years = sorted(df['date'].dt.year.unique())
    colormap = cm.RdYlGn  # red (bare/stressed) -> yellow -> green (vegetated)

    for ring_idx, year in enumerate(years):
        year_data = df[df['date'].dt.year == year].copy()
        doy = year_data['date'].dt.dayofyear
        theta = (doy / 365.25) * 2 * np.pi - np.pi/2  # offset so Jan 1 = top
        r = np.full(len(doy), ring_idx + 1)

        # scatter plot: each valid observation is a dot
        sc = ax.scatter(theta, r, c=year_data['value'],
                        cmap=colormap, vmin=-0.1, vmax=0.8,
                        s=8, alpha=0.85, linewidths=0)

    # month tick marks, year labels, colorbar ...
    plt.colorbar(sc, ax=ax, shrink=0.6, label=index_name.upper())
    fig.savefig(output, dpi=dpi, bbox_inches='tight', facecolor='#1a1a2e')
    plt.close(fig)
```

## File Structure
```
satview/
  indices.py            # new: spectral index functions
bin/
  phenoclock.py         # new: CLI for polar visualization
data/
  phenoclock/
    phenoclock_25_anisacate_ndvi.png
    phenoclock_26_paravachasca_ndvi.png
```

## New Dependencies
- `pandas` — date/value DataFrame handling (add to requirements.txt and setup.py)
- `matplotlib` — already available via `[mp4]` extra; ensure it's in core requirements

## Data Requirements
- Complete S2 archive for AOI from 2015-present
- ~5-7 years × ~70 cloud-free dates/year = ~350-500 product directories
- Only B08 and B04 bands needed for NDVI (10m resolution, ~5 MB each)
- Time to process: ~1 min for all products (reading mean values only)

## Implementation Steps

### Phase 1: `satview/indices.py` (0.5 days)
1. Create module with `ndvi()`, `ndwi()`, `nbr()`, `ndwi_water()`, `compute_spatial_mean()`
2. Unit test: synthetic arrays where expected NDVI = known value

### Phase 2: Data extraction script (0.5 days)
1. Write a helper script (or add to `phenoclock.py`) that iterates products, reads B08+B04, calls `ndvi()`, calls `compute_spatial_mean()`, builds a CSV: `date, ndvi_mean, ndvi_p25, ndvi_p75, ndvi_std, scl_clear_frac`
2. Save to `data/phenoclock/ndvi_timeseries_{loc}.csv`

### Phase 3: Polar plot rendering (1 day)
1. Implement `render_phenoclock()` with proper polar axes setup
2. Color dots by NDVI value using RdYlGn colormap
3. Add month labels (J F M A M J J A S O N D) as tick marks on outer ring
4. Add year labels near each ring radius
5. Add colorbar legend
6. Use dark background for maximum visual impact

### Phase 4: Polish (0.5 days)
1. Support `--index false_color` mode — use B08 mean as proxy for false-color intensity
2. Add drought year annotation: automatically label years with annual mean NDVI > 1 std below mean
3. Export at 300 DPI, A2 print size (16.5" × 23.4")

## Testing Strategy
1. Run with a 1-year subset to verify angle/ring math: Jan products should cluster near theta=0
2. Check color scale: bare soil dates (austral winter July/Aug) should be red/yellow; spring dates should be green
3. Verify gap handling: cloudy dates should produce no dots (no interpolation)
4. Visual inspection: the annual green arc should peak around Oct-Dec (southern hemisphere spring)

## Follow-up / Enhancements
- **Animated version**: yearly rings appear one at a time with fade-in, rendered as MP4
- **Comparison plot**: two clocks side-by-side for Anisacate vs. Paravachasca
- **ERA5-Land overlay**: radial lines showing monthly precipitation, tied to the angular position
- **Interactive HTML**: use Plotly polar scatter for web sharing with hover tooltips
- **Print-ready**: add title, subtitle, data source attribution, scale bar
- **NDWI variant**: swap to fuel moisture index to show fire risk seasonality

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: indices.py | 4 hours |
| Phase 2: Data extraction | 4 hours |
| Phase 3: Polar plot rendering | 8 hours |
| Phase 4: Polish | 4 hours |
| **Total** | **~2.5 days** |
