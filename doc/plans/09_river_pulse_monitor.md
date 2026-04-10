# Plan: River Pulse Monitor

## Overview
Track Río Anisacate's visible water width, water index (NDWI), and riparian greenness over time. Correlate with ERA5-Land precipitation. Alert when the river is abnormally narrow (drought stress) or wide (flood risk). The river is the lifeline of the Paravachasca valley and a visible proxy for watershed health.

## Architecture

```
data/cache/25_anisacate_cordoba/sentinel_2/
    └── satview/indices.py:ndwi_water()     new: McFeeters NDWI (B03-B08)/(B03+B08)
          └── satview/river.py              new: centerline + width extraction
                └── bin/river_timeseries.py new: per-date width/NDWI computation
                      └── bin/river_monitor.py new: anomaly detection + alerting
                            └── web/river.py (optional) Streamlit dashboard
```

## Existing Code to Reuse
- `animate.py:find_products()` — discover S2 products
- `animate.py:read_bands()` — read B03, B08, B11, B04 bands
- `quality.py:scl_clear_fraction()` — cloud quality gate
- `satview/indices.py` (plan #2) — `ndwi_water()`, `ndvi()`, `compute_spatial_mean()`
- `overlays.py:read_era5_raster()` — ERA5 precipitation
- `satview/config.py:load_config()`

## New Code Required

### `satview/indices.py` additions
```python
def ndwi_water(b03: np.ndarray, b08: np.ndarray) -> np.ndarray:
    """(B03 - B08) / (B03 + B08). McFeeters 1996. Positive = open water."""

def mndwi(b03: np.ndarray, b11: np.ndarray) -> np.ndarray:
    """(B03 - B11) / (B03 + B11). Modified NDWI (Xu 2006). Better for turbid water."""
```

### `satview/river.py`
River centerline, mask extraction, and width measurement.

```python
import numpy as np
import rasterio as rio
from scipy import ndimage

# --- Centerline (static, manual digitization) ---
# The Río Anisacate centerline is manually digitized once as a GeoJSON LineString
# and stored in resources/locations/anisacate_river_centerline.geojson
# This is the most robust approach vs. algorithmic extraction from 10m S2 data

def load_river_centerline(resources_path: str) -> list[tuple[float, float]]:
    """Load manually-digitized river centerline as list of (lat, lon) points."""

def extract_water_mask(ndwi_raster: np.ndarray,
                       threshold: float = 0.05) -> np.ndarray:
    """
    Binary water mask from NDWI.
    threshold=0.05 is standard for open water (Feyisa et al. 2014).
    Apply morphological cleaning to remove noise.
    Returns bool array same shape as ndwi_raster.
    """
    mask = ndwi_raster > threshold
    # Remove isolated pixels (noise)
    mask = ndimage.binary_opening(mask, iterations=2)
    # Fill small holes
    mask = ndimage.binary_closing(mask, iterations=1)
    return mask

def measure_river_width(
    water_mask: np.ndarray,
    centerline_pixels: list[tuple[int, int]],
    tif_path: str,
    transect_spacing_m: float = 50.0,
    transect_length_m: float = 200.0
) -> list[dict]:
    """
    For each point along the centerline, measure the perpendicular transect
    width of the water mask.

    Returns list of:
      {"station_id": int, "lat": float, "lon": float,
       "width_m": float, "ndwi_mean": float}

    Algorithm:
      1. At each centerline point, compute perpendicular direction
      2. Cast rays left and right until water_mask becomes False
      3. Width = left_distance + right_distance in meters
      4. If centerline pixel is not in water mask: width = 0
    """

def mean_river_width(widths: list[dict]) -> float:
    """Median width across all transects (robust to outliers)."""

def riparian_ndvi(product_dir: str, centerline_pts: list,
                  buffer_m: float = 100.0) -> float:
    """Mean NDVI within buffer_m of the river centerline."""
```

### `bin/river_timeseries.py`
Build a time series of river state metrics for all available S2 dates:

```
CLI args:
  --loc          location id (default: 25_anisacate_cordoba)
  --date-start   YYYYMMDD
  --date-end     YYYYMMDD
  --min-clear    SCL clear fraction (default: 0.70)
  --config
  --output       CSV output path (default: data/river/river_timeseries.csv)

For each S2 date:
  1. Read B03, B08 → compute NDWI
  2. Extract water mask
  3. Read centerline
  4. Measure per-transect widths → compute mean width
  5. Compute mean NDWI of water pixels
  6. Read B08, B04 → compute riparian NDVI
  7. Read ERA5 tp (precipitation, 30-day rolling sum) if available
  8. Append row to CSV: date, width_m, ndwi_mean, riparian_ndvi, precip_30d, scl_clear

Output CSV saved to data/river/river_timeseries_{loc}.csv
```

### `bin/river_monitor.py`
Anomaly detection and alerting:

```python
def compute_baseline(df: pd.DataFrame, doy_window: int = 30) -> pd.DataFrame:
    """
    Seasonal baseline for river width and NDWI.
    Same approach as satview/baseline.py — mean ± std per DOY window.
    Returns: doy, width_mean, width_std, ndwi_mean, ndwi_std
    """

def detect_anomalies(df: pd.DataFrame, baseline: pd.DataFrame,
                     z_threshold: float = 2.0) -> pd.DataFrame:
    """
    Tag rows with:
      width_z: z-score of width vs seasonal baseline
      ndwi_z: z-score of NDWI vs baseline
      status: "normal" | "drought_stress" | "flood_risk"
        drought_stress: width_z < -z_threshold  (river narrowing)
        flood_risk: width_z > +z_threshold      (river widening)
    """
```

### River centerline digitization
**This is the bottleneck**: the river centerline must be manually traced once in QGIS (or geojson.io) using a cloud-free true-color Sentinel-2 image as reference.

The Río Anisacate is clearly visible at 10m resolution. The centerline should:
- Span the full AOI from north to south (~6 km)
- Be stored as a GeoJSON LineString in EPSG:4326
- Saved to `resources/locations/anisacate_river_centerline.geojson`
- Estimated effort: 30 minutes

## File Structure
```
satview/
  river.py                  # new: centerline, water mask, width measurement
bin/
  river_timeseries.py       # new: per-date metric extraction
  river_monitor.py          # new: anomaly detection + alerting
resources/
  locations/
    anisacate_river_centerline.geojson   # new: manual digitization
data/
  river/
    river_timeseries_25_anisacate.csv
    river_anomalies.csv
    river_width_latest.png   # optional visualization
```

## New Dependencies
```
scipy>=1.9.0     # ndimage for morphological operations (add to requirements.txt)
pandas>=2.0.0    # timeseries
```

## Data Requirements
- S2 L2A archive for `25_anisacate_cordoba` (the smaller AOI where the river is visible)
- Bands needed: B03.tif, B08.tif, B04.tif (10m), B11.tif (20m, needs resample)
- ERA5-Land: tp (total precipitation) for 30-day rolling sum
- Storage: river_timeseries CSV < 1 MB

## Implementation Steps

### Phase 1: Centerline digitization (0.5 days)
1. Open QGIS with a cloud-free S2 true-color composite for Anisacate AOI
2. Digitize the river centerline as a GeoJSON LineString
3. Save to `resources/locations/anisacate_river_centerline.geojson`
4. Verify in Python: load with `json.load()`, plot coordinates

### Phase 2: Water mask + index (0.5 days)
1. Implement `ndwi_water()` and `mndwi()` in `satview/indices.py`
2. Implement `extract_water_mask()` with morphological cleaning
3. Test on a cloud-free date: verify the river pixel class matches visual inspection

### Phase 3: Width measurement (1 day)
1. Implement `measure_river_width()` transect algorithm
2. Test: verify widths are in expected range (5-30m for Río Anisacate)
3. Implement `riparian_ndvi()`
4. Sanity check: dry season (Aug/Sep) widths should be smaller than wet season (Jan/Feb)

### Phase 4: Time series extraction (0.5 days)
1. Write `bin/river_timeseries.py`
2. Run on full S2 archive for Anisacate AOI
3. Plot width vs. ERA5 precipitation in a scatter plot to verify correlation

### Phase 5: Anomaly detection + alerting (0.5 days)
1. Implement `compute_baseline()` and `detect_anomalies()`
2. Run on full time series
3. Add Telegram alert: "⚠️ Río Anisacate: Caudal anómalo detectado (Z = -2.3)"
4. Cron job: `0 10 * * * python bin/river_monitor.py`

## Testing Strategy
1. **Water mask test**: On a cloud-free winter date, the river should be visible as a narrow NDWI > 0 corridor
2. **Width plausibility test**: Mean width should be in range 5-25m (Rio Anisacate is a small mountain river)
3. **Seasonal pattern**: Plot width over time — should show higher values in Jan-Mar (wet season) and lower in Jul-Sep (dry season)
4. **Precipitation correlation**: Pearson r between 30-day precipitation sum and river width should be positive (>0.4 expected)
5. **No-water test**: Test with a S2 product from a known drought period — width should be near 0 or flagged

## Follow-up / Enhancements
- **Flood early warning**: Compare width to historical baseline and classify flood risk levels
- **Water clarity**: Use B04/B03 ratio as turbidity proxy — higher ratio = more sediment (post-storm or post-fire)
- **Multi-river**: Extend to other rivers in the AOI (Río Los Molinos, Río San Marcos)
- **Streamlit dashboard**: Time series chart with interactive anomaly highlighting (similar to plan #5)
- **Groundwater proxy**: NDVI of riparian vegetation is a known groundwater depth proxy — track it as an indirect aquifer indicator
- **Downstream integration**: Correlate river state with San Roque reservoir level (if public gauge data is available)

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: Centerline digitization | 4 hours |
| Phase 2: Water mask + index | 4 hours |
| Phase 3: Width measurement | 1 day |
| Phase 4: Time series extraction | 4 hours |
| Phase 5: Anomaly detection | 4 hours |
| **Total** | **~2 weeks** (incl. polish) |
