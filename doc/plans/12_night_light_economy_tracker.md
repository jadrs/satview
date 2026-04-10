# Plan: Night Light Economy Tracker

## Overview
Use VIIRS Day/Night Band (monthly, 500m, free from EOG/NOAA) to track nighttime light intensity in the Paravachasca valley and surrounding towns. Correlate with construction permits, tourism seasons, or power outages. Night lights are a surprisingly good proxy for economic activity, energy poverty, and seasonal population change.

## Architecture

```
New data source:
  EOG/NOAA VNL (VIIRS Nighttime Lights) monthly composites
    └── satview/ingestors/vnl.py       new: VNL downloader
          └── bin/nightlights_ts.py   new: per-month radiance extraction
                └── bin/nightlights_map.py  new: visualization
```

## Existing Code to Reuse
- `ingestor.py:_merge_and_crop()` — reproject and crop to AOI
- `utils.py:p_normalize()` — normalization for visualization
- `satview/config.py:load_config()`
- `animate.py:save_animation()` — for time-lapse output
- `animate.py:overlay_date()` — date label on frames

## New Code Required

### `satview/ingestors/vnl.py`
VNL (VIIRS Nighttime Lights) monthly composite downloader.

```python
import requests
import gzip
import shutil
from pathlib import Path

VNL_BASE = "https://eogdata.mines.edu/nighttime_light/monthly/v10"

# Product structure: monthly VC2 (cloud-free composites) or Annual VNL v2.2
# Monthly URL pattern:
# https://eogdata.mines.edu/nighttime_light/monthly/v10/{YYYY}/{YYYYMM}/
# Files: SVDNB_npp_{YYYYMM}01-{YYYYMM}DD_00N060E_vcm-orm-ntl_v10_c{timestamp}.avg_rade9h.tif.gz
# (Note: actual filenames are complex — HTML scraping needed to find exact names)

class VNLIngestor:
    """
    Downloads VIIRS Nighttime Lights monthly composites from Colorado School of Mines EOG.
    - Product: VNL V2 monthly cloud-free composites (vcm-orm-ntl)
    - Resolution: 15 arc-seconds (~500m at equator)
    - Coverage: global, monthly from 2012-present
    - Variable: average_rade9h (radiance in nanoWatts/cm²/sr)
    - Authentication: free registration at eogdata.mines.edu required
    """

    def __init__(self, access_token: str):
        """access_token from EOG login (JWT from eogdata.mines.edu)."""
        self.token = access_token

    def list_available_months(self, year_start: int = 2012,
                               year_end: int = None) -> list[str]:
        """Returns list of YYYYMM strings for available monthly composites."""

    def download_monthly(self, yyyymm: str, downloads_path: str,
                         tile: str = "75S060W") -> str:
        """
        Download the monthly VNL tile covering the Cordoba AOI.
        Cordoba (~-31.7°S, -64.4°W) is in tile: 75S060W (0-75S, 60W-0W)
        Returns path to downloaded .tif file.

        Note: files are served as .tif.gz — decompress after download.
        Auth: Bearer token in Authorization header.
        """

    def process(self, location: str, tif_path: str, ref_crs: str,
                poly: dict, out_dir: str) -> str:
        """
        Reproject and crop a VNL tile to the AOI.
        Returns path to output GeoTIFF.
        Reuses _merge_and_crop() logic from ingestor.py.
        """

    def get(self, location: str, date_start: str, date_end: str) -> list[str]:
        """Download and process all monthly VNL products in date range."""
```

### `bin/nightlights_ts.py`
Extract per-month spatial mean radiance for each AOI:

```python
"""
For each VNL monthly product in the cache:
  1. Read radiance raster (nW/cm²/sr)
  2. Compute spatial mean (excluding nodata = 0 and masked = -1.5)
  3. Compute spatial std
  4. Compute p90 (top 10% brightest pixels — urban cores)
  5. Count pixels above urban threshold (e.g., >5 nW/cm²/sr)
  Append to CSV: yyyymm, mean_rad, std_rad, p90_rad, urban_pixel_count

CLI args:
  --loc          location id
  --config
  --output       CSV path (default: data/nightlights/{loc}_timeseries.csv)
"""
```

### `bin/nightlights_map.py`
Multi-purpose visualizer:

```
CLI args:
  --loc          location id
  --yyyymm       specific month (default: most recent)
  --mode         map | timelapse | growth_delta
  --config

Modes:
  map: single-month false-color night lights map (dark background, yellow/white lights)
  timelapse: animated time-lapse 2012-present (GIF or MP4)
  growth_delta: difference map between two dates (red=growth, blue=decline)
```

### Visualization details

**Single-month map** (`map` mode):
```python
def render_night_lights(radiance: np.ndarray, output: str, dpi: int = 200):
    """
    Dark background (navy/black), lights colored by intensity:
      0 - very low: dark navy background
      low (<1 nW): invisible
      medium (1-10 nW): amber/yellow glow
      high (>10 nW): white/bright yellow
    Colormap: black → deep red → orange → yellow → white
    """
    cmap = plt.cm.get_cmap("hot")
    # Log normalization (radiance varies over several orders of magnitude)
    norm = matplotlib.colors.LogNorm(vmin=0.1, vmax=100)
```

**Growth delta map** (`growth_delta` mode):
```python
def render_growth_delta(rad_before: np.ndarray, rad_after: np.ndarray, output: str):
    """
    delta = log(rad_after + 1) - log(rad_before + 1)
    Colormap: blue (decline) → white (no change) → red (growth)
    """
```

**Time-lapse** (`timelapse` mode):
- One frame per month (or per year for annual summary)
- Reuse `animate.py:save_animation()`
- Overlay month label with `animate.py:overlay_date()`

## File Structure
```
satview/
  ingestors/
    vnl.py                  # new: VNL downloader
bin/
  nightlights_ts.py         # new: time series extraction
  nightlights_map.py        # new: visualization
data/
  cache/
    {loc}/
      viirs_dnb/
        VNL_{YYYYMM}/
          radiance.tif       # cropped to AOI, EPSG:32720
  nightlights/
    {loc}_timeseries.csv
    {loc}_202401.png
    {loc}_timelapse_2012_2024.mp4
```

## New Dependencies
```
requests   # already in requirements.txt
# EOG account: free registration at https://eogdata.mines.edu
# Token: obtained via OAuth2 from https://eogdata.mines.edu/eog/auth/login
```

## Data Requirements
- Monthly VNL tiles: 1 tile covers entire Cordoba province
- Tile size (15 arc-sec, 75°×60° coverage): ~300 MB compressed per tile
- Cropped to AOI: ~1 MB per month
- Full archive (2012-present): ~14 years × 12 months × 1 MB = ~168 MB

## Authentication
EOG requires registration and JWT token authentication:
```bash
# Get token (run once, token valid for 1 hour; refresh as needed)
curl -d "client_id=eogdata_oidc" -d "username=USER" -d "password=PASS" \
     -d "grant_type=password" \
     "https://eogdata.mines.edu/eog/auth/realms/master/protocol/openid-connect/token"
```
Store credentials in `.env`: `EOG_USER`, `EOG_PASSWORD`.

## Implementation Steps

### Phase 1: EOG authentication + download test (0.5 days)
1. Register at eogdata.mines.edu
2. Implement token refresh in `VNLIngestor`
3. Download one monthly tile (test with recent month)
4. Verify file decompression and basic rasterio read

### Phase 2: Full VNL ingestor (1 day)
1. Implement tile-to-AOI processing (reproject + crop)
2. Handle nodata values (0 = background, -1.5 = masked)
3. Implement `get()` for date range download
4. Download full archive 2012-present

### Phase 3: Time series extraction (0.5 days)
1. Write `bin/nightlights_ts.py`
2. Verify: Anisacate should show seasonal signal (brighter Dec-Jan = summer/tourism)
3. Check for 2020 anomaly (COVID lockdowns should reduce light in March-June 2020)

### Phase 4: Visualizations (0.5 days)
1. Implement single-month map with log-scale hot colormap
2. Implement growth delta map
3. Build time-lapse using existing `animate.py:save_animation()`

## Testing Strategy
1. Spatial test: plot radiance map and overlay with OpenStreetMap — lights should align with Anisacate/Villa General Belgrano town centers
2. Temporal test: Dec/Jan should be brighter than Jun/Jul (summer tourism in Cordoba hills)
3. COVID test: March-April 2020 should show a detectable dip vs. 2019 and 2021
4. Growth test: compare 2012 vs. 2024 — new development should show increased radiance

## Follow-up / Enhancements
- **Economic proxy**: Correlate with provincial GDP or hotel occupancy data
- **Power outage detection**: Sudden sharp drops in radiance = power grid failure
- **Wildfire detection**: VNL detects large fires at night (complement to FIRMS from plan #7)
- **Light pollution assessment**: Compute sky brightness contours for astrophotography site quality
- **Annual poster**: Overlay mean annual radiance for 5 reference years (2015, 2018, 2020, 2022, 2024) as a small-multiple poster

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: EOG auth + download test | 4 hours |
| Phase 2: VNL ingestor | 1 day |
| Phase 3: Time series extraction | 4 hours |
| Phase 4: Visualizations | 4 hours |
| **Total** | **~1 week** |
