# Plan: Air Quality Witness

## Overview
Use Sentinel-5P TROPOMI (free, 2018+) to track NO2, CO, and aerosol index over the Córdoba region. Overlay with fire events to show smoke plume extent and duration. Correlate with ERA5-Land wind direction to show where smoke travels after the large Paravachasca fires. Same Copernicus authentication already configured.

## Architecture

```
New data source:
  Sentinel-5P via CDSE (same auth as Sentinel-1/2)
    └── satview/ingestors/sentinel5p.py   new: S5P TROPOMI ingestor
          └── bin/airquality_ts.py        new: daily AQ time series
                └── bin/airquality_map.py new: visualization + plume tracking
```

## Existing Code to Reuse
- `sentinel.py:SentinelIngestor` — CDSE OAuth2 auth, query, download (base class to extend)
- `sentinel.py:SentinelIngestor.connect()` — reuse auth token management
- `sentinel.py:SentinelIngestor._retry()` — exponential backoff
- `ingestor.py:_merge_and_crop()` — reproject and crop rasters
- `animate.py:save_animation()` — for plume time-lapses
- `overlays.py:overlay_wind()` — wind arrows on top of AQ raster
- `overlays.py:read_era5_raster()` — ERA5 wind data
- `satview/config.py:load_config()`

## New Code Required

### `satview/ingestors/sentinel5p.py`
Sentinel-5P TROPOMI ingestor extending the existing CDSE client:

```python
from satview.ingestors.sentinel import SentinelIngestor
import h5py  # for reading TROPOMI HDF5/NetCDF4 files

# TROPOMI products (L2):
# S5P_OFFL_L2__NO2____  - NO2 tropospheric column density (mol/m²)
# S5P_OFFL_L2__CO_____  - CO column-averaged mixing ratio (ppbv)
# S5P_OFFL_L2__AER_AI_  - UV Aerosol Index (dimensionless, smoke proxy)
# S5P_OFFL_L2__CH4____  - Methane (XCH4, ppbv)
# S5P_OFFL_L2__HCHO___  - Formaldehyde (HCHO column, mol/m²)

# Spatial: 5.5×3.5 km (NO2/AER) or 7×7 km (CO)
# Temporal: 1-2 overpasses per day for any given location
# Latency: OFFL (offline) product ~3 days; NRT (near-real-time) product ~3 hours

TROPOMI_PRODUCTS = {
    "no2": "S5P_OFFL_L2__NO2____",
    "co": "S5P_OFFL_L2__CO_____",
    "aer_ai": "S5P_OFFL_L2__AER_AI_",
    "ch4": "S5P_OFFL_L2__CH4____",
    "hcho": "S5P_OFFL_L2__HCHO___",
}

class Sentinel5PIngestor(SentinelIngestor):
    """
    Downloads and processes Sentinel-5P TROPOMI L2 products.
    Inherits CDSE authentication from SentinelIngestor.
    """

    def _query_args(self, location: str, date: str,
                     product: str = "no2") -> dict:
        """
        OData filter for SENTINEL-5P TROPOMI L2 products.
        Note: S5P has a different swath width (~2600km) so bounding box
        intersection is the key filter (not cloud cover).
        """
        collection = TROPOMI_PRODUCTS[product]
        return {
            "collection": "SENTINEL-5P",
            "productType": collection,
            # S5P bounding box: expand to ~5° around AOI for swath coverage
        }

    def process(self, location: str, nc4_path: str,
                product: str, out_dir: str) -> str:
        """
        Read TROPOMI L2 NetCDF4 file, extract the relevant variable,
        apply quality flag filtering (qa_value >= 0.75 recommended),
        reproject swath data to regular grid (lat/lon → UTM), crop to AOI.

        TROPOMI data structure (HDF5/NetCDF4):
          /PRODUCT/SUPPORT_DATA/...
          /PRODUCT/latitude  (scanline, ground_pixel)
          /PRODUCT/longitude (scanline, ground_pixel)
          /PRODUCT/qa_value  (0-1, quality flag)
          /PRODUCT/{variable_name}  (2D swath, mol/m²)

        Key challenge: TROPOMI data is in swath projection (not regular grid).
        Must use scipy.interpolate.griddata or rasterio warping to resample
        to a regular UTM or lat/lon grid.
        """
```

### Swath-to-grid reprojection
This is the core algorithmic challenge for TROPOMI data:

```python
from scipy.interpolate import griddata

def swath_to_grid(lat: np.ndarray, lon: np.ndarray, values: np.ndarray,
                   qa: np.ndarray, target_crs: str, target_bbox: tuple,
                   resolution_m: float = 5500.0) -> tuple[np.ndarray, dict]:
    """
    Resample TROPOMI swath data to a regular grid.

    Steps:
    1. Filter pixels by qa_value >= 0.75
    2. Transform (lat, lon) → target_crs using pyproj
    3. Create regular target grid with given resolution
    4. Interpolate scattered swath points onto regular grid (scipy griddata, method='linear')
    5. Return (gridded_values, rasterio_profile)

    Note: ~5km resolution; Cordoba AOI is ~43×39km → ~8×7 = ~56 pixels.
    This is coarse but sufficient for regional smoke tracking.
    """
```

### `bin/airquality_ts.py`
Daily time series extraction:

```python
"""
For each S5P product in cache:
  1. Read gridded variable raster
  2. Compute spatial mean over AOI (excluding nodata)
  3. Compute p90 (peak pollution days)
  Append to CSV: date, product, mean_value, p90_value, qa_fraction

CLI args:
  --loc       location id
  --product   no2 | co | aer_ai (default: aer_ai for smoke)
  --config
  --output    CSV path
"""
```

### `bin/airquality_map.py`
Visualizations:

```
CLI args:
  --loc       location id
  --date      YYYYMMDD
  --product   no2 | co | aer_ai
  --mode      map | timelapse | smoke_event
  --config

Modes:
  map: single-date AQ map with wind arrows overlay
  timelapse: animated sequence of AQ for a date range
  smoke_event: focus on a specific fire event — show AQ before/during/after
               with ERA5 wind arrows to trace smoke transport
```

### Fire event smoke overlay
For the 2020 catastrophic fire event, render a sequence showing:
1. Pre-fire baseline AQ (Sep 1-5, 2020)
2. Active fire AQ (Sep 6-20, 2020) — peak smoke
3. Recovery AQ (Sep 21 - Oct 15, 2020)

With ERA5 wind arrows to show smoke transport direction.

## Color Schemes

### NO2 (mol/m²)
- Background: dark blue
- Low: light blue (< 5×10⁻⁵ mol/m²)
- Medium: yellow (5-15×10⁻⁵)
- High: orange/red (>15×10⁻⁵)
- Units annotation: µmol/m²

### CO (ppbv)  
- Sequential purple-white
- Background: typical ~100-150 ppbv

### Aerosol Index (smoke proxy)
- 0: white (clean air)
- 1-2: light gray (minor haze)
- 2-5: orange (moderate smoke)
- >5: deep red (heavy smoke)
- Negative AI: absorbing aerosol

## File Structure
```
satview/
  ingestors/
    sentinel5p.py             # new: S5P TROPOMI ingestor
bin/
  airquality_ts.py            # new: daily AQ time series
  airquality_map.py           # new: visualization
data/
  downloads/sentinel_5p/
    S5P_OFFL_L2__AER_AI_*.nc  # raw TROPOMI products
  cache/
    {loc}/
      sentinel_5p/
        S5P_{product}_{YYYYMMDD}/
          aer_ai.tif          # gridded, AOI-cropped
          no2.tif
  airquality/
    {loc}_aer_ai_timeseries.csv
    smoke_event_2020_timelapse.mp4
```

## New Dependencies
```
h5py>=3.8.0           # HDF5/NetCDF4 reading for TROPOMI files
scipy>=1.9.0          # griddata for swath interpolation
pyproj>=3.5.0         # CRS transformations (for swath-to-grid)
netCDF4               # already in requirements.txt
```

## Data Requirements
- TROPOMI L2 AER_AI: ~100-200 MB per granule (global swath)
- Files covering Cordoba: typically 1 granule per day intersects
- Full archive 2018-present: ~6 years × 365 days = ~2,190 granules
- After AOI crop: ~50 KB per product (very small)
- **Smart download**: Only download granules where swath intersects AOI bbox (filter via OData)

## Implementation Steps

### Phase 1: CDSE query for S5P products (0.5 days)
1. Extend `SentinelIngestor._query_args()` in `Sentinel5PIngestor`
2. Test: query OData for S5P AER_AI products over Cordoba bbox
3. Verify products are returned in expected format

### Phase 2: TROPOMI file reader + swath-to-grid (1.5 days)
1. Inspect a downloaded TROPOMI NetCDF4 with `h5py` to identify correct variable paths
2. Implement `swath_to_grid()` using scipy griddata
3. Test: verify reprojected raster covers AOI at ~5km resolution
4. Handle edge cases: partial swath coverage, all pixels masked

### Phase 3: Ingestor integration (1 day)
1. Complete `Sentinel5PIngestor.process()` pipeline
2. Test full download + process for one date

### Phase 4: Time series + visualization (1 day)
1. Write `bin/airquality_ts.py`
2. Write `bin/airquality_map.py` for single-date maps with wind overlays
3. Build smoke event time-lapse for 2020 fire

## Testing Strategy
1. Verify reprojection: overlay AER_AI map on true-color S2 image — smoke should appear over burnt areas
2. Test wind overlay: ERA5 wind arrows should point roughly in the direction smoke spread
3. 2020 fire test: Sept 15-20, 2020 should show elevated AER_AI over the Paravachasca region
4. Baseline test: Dec 2018 (pre-fire season) should show near-zero AER_AI
5. Quality flag test: compare unfiltered vs. qa>=0.75 filtered output — should remove cloudy pixels

## Follow-up / Enhancements
- **CH4 monitoring**: Track methane emissions during cattle grazing seasons
- **NO2 urban**: Track Córdoba city NO2 (traffic/industry) vs. rural valley
- **Health alert**: Alert when AER_AI > 3 (heavy smoke affecting air quality)
- **HCHO**: Formaldehyde from fire combustion — complementary to AER_AI
- **Cross-product validation**: Compare TROPOMI fire detections with FIRMS from plan #7
- **Annual pollution report**: Auto-generate a yearly AQ summary document

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: CDSE S5P query | 4 hours |
| Phase 2: Swath-to-grid reprojection | 1.5 days |
| Phase 3: Ingestor integration | 1 day |
| Phase 4: Time series + viz | 1 day |
| **Total** | **~2 weeks** |
