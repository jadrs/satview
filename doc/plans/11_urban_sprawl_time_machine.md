# Plan: Urban Sprawl Time Machine

## Overview
Combine Landsat (free, 30m, back to 1984) with the existing Sentinel-2 archive (2015+, 10m) to create a 40-year time-lapse showing how Anisacate, Alta Gracia, and Villa General Belgrano have expanded into the Sierras. Add GHSL (Global Human Settlement Layer) built-up rasters for quantitative impervious surface tracking.

## Architecture

```
New data sources:
  ├── Landsat Collection 2 (USGS EarthExplorer API or Google Earth Engine)
  │     └── satview/ingestors/landsat.py   new: Landsat ingestor
  ├── GHSL Built-up layers (JRC)
  │     └── satview/ingestors/ghsl.py      new: GHSL downloader
  └── Sentinel-2 archive (existing)
        └── satview/indices.py:ndvi()

All → bin/sprawl_timelapse.py  new: cross-sensor composite generator
      └── bin/animate.py (modified or wrapped) for final animation
```

## Existing Code to Reuse
- `animate.py:build_frames()` — core frame assembly pipeline
- `animate.py:save_animation()` — GIF/MP4 output
- `animate.py:raster_to_frame()` — raster → PIL Image
- `utils.py:p_normalize()` — normalization
- `ingestor.py:_merge_and_crop()` — reproject, merge, crop to AOI
- `ingestor.py:parse_decimation()` — time window parsing
- `satview/config.py:load_config()`

## New Code Required

### `satview/ingestors/landsat.py`
Landsat Collection 2 Level-2 ingestor.

Two integration options (order by complexity):

**Option A: Google Earth Engine (GEE) Python API** — recommended for ease
```python
import ee

class LandsatIngestor:
    """
    Downloads Landsat Collection 2 Surface Reflectance composites via GEE.
    Covers: Landsat 4 TM (1982-1993), 5 TM (1984-2013), 7 ETM+ (1999-2022),
            8 OLI (2013-present), 9 OLI-2 (2021-present).

    GEE approach:
      1. Authenticate via ee.Authenticate() (one-time, stores credentials)
      2. Filter ImageCollection by AOI bbox and date range
      3. Apply cloud masking (QA_PIXEL band, bits 3-4 for cloud/shadow)
      4. Compute per-sensor band mappings to canonical names (Blue/Green/Red/NIR/SWIR1/SWIR2)
      5. Export median annual composite as GeoTIFF to Google Drive or local
    """
    SENSOR_BANDS = {
        "LANDSAT/LT04/C02/T1_L2": {"Blue": "SR_B1", "Green": "SR_B2", "Red": "SR_B3",
                                    "NIR": "SR_B4", "SWIR1": "SR_B5", "SWIR2": "SR_B7"},
        "LANDSAT/LT05/C02/T1_L2": {"Blue": "SR_B1", "Green": "SR_B2", "Red": "SR_B3",
                                    "NIR": "SR_B4", "SWIR1": "SR_B5", "SWIR2": "SR_B7"},
        "LANDSAT/LE07/C02/T1_L2": {"Blue": "SR_B1", "Green": "SR_B2", "Red": "SR_B3",
                                    "NIR": "SR_B4", "SWIR1": "SR_B5", "SWIR2": "SR_B7"},
        "LANDSAT/LC08/C02/T1_L2": {"Blue": "SR_B2", "Green": "SR_B3", "Red": "SR_B4",
                                    "NIR": "SR_B5", "SWIR1": "SR_B6", "SWIR2": "SR_B7"},
        "LANDSAT/LC09/C02/T1_L2": {"Blue": "SR_B2", "Green": "SR_B3", "Red": "SR_B4",
                                    "NIR": "SR_B5", "SWIR1": "SR_B6", "SWIR2": "SR_B7"},
    }
```

**Option B: USGS EarthExplorer M2M API** — no GEE account needed, more complex
```python
# USGS Machine-to-Machine API: https://m2m.cr.usgs.gov/api/docs/reference/
# Endpoint: https://m2m.cr.usgs.gov/api/api/json/stable/
# Auth: apiKey from https://ers.cr.usgs.gov/register/
# Dataset: landsat_ot_c2_l2 (OLI), landsat_etm_c2_l2 (ETM+), landsat_tm_c2_l2 (TM)
```

**Recommended**: Use GEE for initial implementation due to built-in cloud masking, annual composite generation, and zero data download for server-side processing.

### `satview/ingestors/ghsl.py`
GHSL Built-up Surface downloader:

```python
class GHSLIngestor:
    """
    Downloads Global Human Settlement Layer GHS-BUILT-S products.
    Source: JRC Data Catalogue or data.jrc.ec.europa.eu

    Available epochs: 1975, 1980, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020
    Resolution: 10m (GHS-BUILT-S R2023A) or 100m (older products)
    Format: GeoTIFF (free download, no authentication needed)
    CRS: EPSG:54009 (Mollweide) → reproject to EPSG:32720

    URL pattern (100m, older):
    https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_LDS_GLOBE_R2018A/
    GHS_BUILT_LDS{year}_GLOBE_R2018A_54009_250/V2-0/
    """

    EPOCHS = [1975, 1980, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020]

    def get(self, location: str, epochs: list[int] = None) -> list[str]:
        """Download GHSL tiles covering the AOI for specified epochs."""

    def _download_tile(self, epoch: int, tile_id: str, dest_path: str):
        """Download a single GHSL tile. Handles ZIP extraction."""
```

### `bin/sprawl_timelapse.py`
Orchestrates the cross-sensor time-lapse:

```
CLI args:
  --loc          location id
  --date-start   YYYYMMDD (default: 19840101)
  --date-end     YYYYMMDD (default: today)
  --decimation   annual | 2y | 5y (default: annual — one frame per year)
  --preset       true_color | ndvi | built_up (default: true_color)
  --output       output MP4/GIF path
  --config

Steps:
1. For 1984-2014: use Landsat annual median composites (GEE)
2. For 2015-present: use Sentinel-2 median composites (existing pipeline)
3. Resample Landsat to 10m (bilinear) for smooth visual transition
4. Normalize across all frames with shared percentile bounds (equalize mode)
5. Add year label overlay (reuse animate.py:overlay_date())
6. Optionally overlay GHSL built-up extent as semi-transparent layer (contour line showing urban boundary)
7. Export as MP4
```

### GHSL overlay rendering
```python
def render_ghsl_overlay(image: PIL.Image.Image, ghsl_tif: str,
                         threshold: float = 0.5, alpha: int = 128,
                         color: tuple = (255, 200, 50)) -> PIL.Image.Image:
    """
    Overlay GHSL built-up fraction as semi-transparent yellow contour.
    Only show pixels where built-up fraction > threshold (urban boundary).
    """
```

## Band Harmonization (Landsat → Sentinel-2)
For visual consistency across sensors, map to canonical RGB:
| Output | Landsat 4/5/7 | Landsat 8/9 | Sentinel-2 |
|--------|---------------|-------------|------------|
| Red    | SR_B3         | SR_B4       | B04        |
| Green  | SR_B2         | SR_B3       | B03        |
| Blue   | SR_B1         | SR_B2       | B02        |
| NIR    | SR_B4         | SR_B5       | B08        |

Scale factors:
- Landsat Collection 2: multiply by 0.0000275, subtract 0.2 (SR_B? → reflectance [0,1])
- Sentinel-2: divide by 10000 (DN → reflectance [0,1])

## File Structure
```
satview/
  ingestors/
    landsat.py           # new: GEE-based Landsat ingestor
    ghsl.py              # new: GHSL downloader
bin/
  sprawl_timelapse.py    # new: cross-sensor timelapse generator
data/
  cache/
    {loc}/
      landsat/
        YYYYMMDD/
          Red.tif
          Green.tif
          Blue.tif
          NIR.tif
      ghsl/
        1975_built.tif
        1980_built.tif
        ...
        2020_built.tif
```

## New Dependencies
```
earthengine-api>=0.1.380    # Google Earth Engine Python API
# OR for USGS M2M:
requests (already in requirements.txt)

# GEE setup:
# 1. Create Google Cloud project
# 2. Enable Earth Engine API
# 3. Register project at code.earthengine.google.com
# 4. Run: earthengine authenticate
```

## Data Requirements
- Landsat: ~40 annual composites × 4 bands × AOI area
  - Anisacate AOI (~7×5.5km): ~50 MB per composite at 30m = ~2 GB total
- GHSL: 10 epoch tiles × ~500 MB per global tile → crop to AOI <1 MB
- Sentinel-2: existing archive (already downloaded)

## Implementation Steps

### Phase 1: GEE authentication and test (0.5 days)
1. Install `earthengine-api` and run `earthengine authenticate`
2. Test script: fetch one Landsat 8 cloud-free image for the Anisacate bbox, export as GeoTIFF
3. Verify spatial/spectral quality

### Phase 2: Landsat ingestor (2 days)
1. Implement `LandsatIngestor.get()` generating annual cloud-free composites per year
2. Handle all 5 sensor collections with band mapping
3. Apply Collection 2 scale factors
4. Reproject to EPSG:32720 and crop to AOI
5. Save as `Red.tif`, `Green.tif`, `Blue.tif`, `NIR.tif` per year

### Phase 3: GHSL downloader (0.5 days)
1. Implement `GHSLIngestor.get()` downloading tiles and reprojecting to AOI CRS
2. Test: verify 2020 GHSL shows urban pixels in Anisacate town center

### Phase 4: Cross-sensor time-lapse (1 day)
1. Write `bin/sprawl_timelapse.py` combining Landsat + S2 frames
2. Apply shared equalization (existing `--equalize` support in `animate.py`)
3. Add GHSL overlay for selected epochs
4. Render and inspect: 1984 → 2024 timelapse

## Testing Strategy
1. Visual test: Anisacate town should be small in 1984 and larger in 2024
2. Band harmonization: true-color appearance should be visually consistent across Landsat generations
3. GHSL overlay: yellow contour should align with visibly built-up areas in true-color
4. Temporal consistency: no sudden brightness jumps between frames (equalization working)

## Follow-up / Enhancements
- **NDVI trend**: Show how green cover has decreased as urban area expanded
- **Quantitative chart**: Plot GHSL built-up area in km² vs. year (bar chart alongside time-lapse)
- **Multi-city comparison**: Side-by-side Anisacate vs. Alta Gracia vs. VGB
- **Night lights overlay**: Add VIIRS night lights for the most recent years (from plan #12)
- **Informal settlement tracking**: Use texture analysis to distinguish formal vs. informal construction

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: GEE setup | 4 hours |
| Phase 2: Landsat ingestor | 2 days |
| Phase 3: GHSL downloader | 4 hours |
| Phase 4: Cross-sensor timelapse | 1 day |
| **Total** | **~2.5 weeks** (incl. GEE learning curve) |
