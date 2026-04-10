# Plan: Historical Aerial Photo Animator

## Overview
Argentina's IGN (Instituto Geográfico Nacional) has scanned aerial photos from the 1940s onward. Georeference a selection of these photos, combine with Landsat (1984+) and Sentinel-2 (2015+), and create an 80-year landscape transformation animation for Paravachasca/Anisacate. The visual contrast between 1950 and 2024 captures half a century of settlement, deforestation, and fire history in one sweep.

## Architecture

```
Historical imagery timeline:
  1940s-1970s: IGN scanned aerial photos (manual acquisition + georeferencing)
  1984-2014:   Landsat Collection 2 (from plan #11)
  2015-present: Sentinel-2 (existing)

Tools:
  satview/georef.py           new: GDAL-based georeferencing helpers
  bin/georef_workflow.py      new: QGIS/gdal_translate workflow guide + automation
  bin/historical_timelapse.py new: cross-sensor timelapse compositor
```

## Existing Code to Reuse
- `animate.py:build_frames()` — frame assembly with equalization
- `animate.py:save_animation()` — GIF/MP4 output
- `animate.py:overlay_date()` — year label overlay
- `animate.py:raster_to_frame()` — raster → PIL Image
- `utils.py:p_normalize()` — cross-frame normalization
- `ingestor.py:_merge_and_crop()` — reproject + crop to AOI
- Landsat ingestor (from plan #11)

## Historical Aerial Photo Acquisition

### IGN Access Process
IGN provides scanned aerial photography through the Fototeca Nacional:
- URL: `www.ign.gob.ar/NuestrasActividades/Geodesia/Fototeca`
- Free download for academic/research use
- Coverage: national aerial surveys from 1940s-1980s
- Typical scale: 1:20,000 to 1:60,000
- Format: high-resolution JPG/TIF scans (~100-300 MB each)

Request process:
1. Identify flight lines covering the AOI in the Fototeca catalog (web search by coordinates)
2. Submit a download request via the IGN web form
3. Processing time: 1-7 business days
4. Recommend requesting: 3-5 target dates (1950, 1960, 1970, 1980) for temporal coverage

Target photo selection for Paravachasca AOI:
- 1950s survey: visible pre-settlement native woodland
- 1960s survey: early rural development
- 1970s/1980s: expansion of Anisacate township
- Select cloud-free photos with good overlap of both AOIs

## Georeferencing Workflow

### Manual georeferencing in QGIS (the bottleneck, ~2 days)
This is unavoidable for aerial photos — automated algorithms fail without ground control points.

**QGIS Georeferencer workflow:**
1. Load scanned aerial photo in QGIS Georeferencer plugin
2. Add ground control points (GCPs) by matching identifiable features:
   - Road intersections (visible in both historical and modern imagery)
   - Building corners or infrastructure that still exists
   - Stream junctions (relatively stable)
   - Rock outcrops (very stable)
   - Minimum 8-12 well-distributed GCPs per photo
3. Choose transformation type:
   - Polynomial 2 (for moderate distortion from scan/tilt)
   - Thin Plate Spline (for heavily distorted/oblique photos)
4. Set target CRS: EPSG:32720 (UTM 20S, same as existing data)
5. Export as GeoTIFF

**Accuracy targets:**
- RMSE < 50m for 1:60,000 scale photos
- RMSE < 25m for 1:20,000 scale photos

### `satview/georef.py`
Helper utilities for post-georeferencing processing:

```python
import rasterio as rio
from rasterio.warp import reproject, calculate_default_transform

def assess_georef_quality(tif_path: str, reference_tif: str) -> dict:
    """
    Compare a georeferenced aerial photo with a reference raster (modern S2).
    Returns:
      - overlap_fraction: what fraction of the AOI is covered
      - resolution_m: effective pixel size
      - histogram_stats: brightness distribution
    """

def normalize_aerial_photo(tif_path: str, output_path: str,
                             percentile: float = 2.0) -> None:
    """
    Normalize an aerial photo's histogram for consistent brightness
    across different acquisition dates and scan conditions.
    Applies CLAHE (Contrast Limited Adaptive Histogram Equalization)
    for local contrast enhancement without global clipping.
    """
    # Uses PIL/Pillow's ImageOps.equalize or OpenCV CLAHE if available
    # Fallback: p_normalize from utils.py

def convert_to_grayscale_rgb(tif_path: str, output_path: str) -> None:
    """
    Convert panchromatic (single-band) aerial photo to RGB for consistency
    with color Landsat/S2 frames in the timelapse.
    Applies a warm tint (sepia) to visually distinguish historical frames.
    """

def mosaic_aerial_photos(photo_paths: list[str], output_path: str,
                          ref_tif: str) -> None:
    """
    Merge multiple georeferenced aerial photos into a single mosaic.
    Handles overlap with feathered blending (gradient blend at edges).
    Crops to AOI bounding box.
    Reuses _merge_and_crop() from ingestor.py.
    """
```

### `bin/historical_timelapse.py`
Cross-sensor timelapse compositor:

```
CLI args:
  --loc          location id
  --output       output MP4 path
  --fps          frames per second (default: 2 — ~0.5s per frame)
  --equalize     equalize brightness across all frames
  --add-era5     overlay ERA5 temperature for post-1981 frames
  --style        default | sepia_aerial | full_color
  --config

Frame sequence:
  [aerial_1950.tif] → [aerial_1960.tif] → [landsat_1984.tif] → [landsat_1990.tif]
  → ... → [landsat_2014.tif] → [s2_2015.tif] → ... → [s2_2024.tif]

Style handling:
  - Aerial photos (pre-1984): panchromatic → sepia-tinted RGB
  - Landsat (1984-2014): RGB bands → true color at 30m
  - Sentinel-2 (2015+): RGB bands → true color at 10m
  All resampled to 10m output resolution using bilinear interpolation.
```

## Band and Resolution Harmonization

| Source | Years | Resolution | Bands | Output |
|--------|-------|------------|-------|--------|
| IGN aerials | 1940-1980 | 1-5m (varies) | Panchromatic | Sepia 10m |
| Landsat 4/5 TM | 1984-2013 | 30m | RGB (B3/B2/B1) | True color 10m |
| Landsat 7 ETM+ | 1999-2022 | 15m pan / 30m multi | RGB | True color 10m |
| Landsat 8/9 OLI | 2013-present | 30m | RGB (B4/B3/B2) | True color 10m |
| Sentinel-2 | 2015-present | 10m | RGB (B04/B03/B02) | True color 10m |

All resampled with bilinear interpolation to 10m.
Sepia tint for aerial frames: `R = gray * 1.10, G = gray * 0.90, B = gray * 0.70`

## File Structure
```
satview/
  georef.py                     # new: georeferencing helpers
bin/
  historical_timelapse.py       # new: cross-sensor compositor
  georef_workflow.py            # new: QGIS workflow documentation script
resources/
  aerial_photos/
    25_anisacate/
      1955_raw.tif               # original scanned photo (gitignored)
      1955_georef.tif            # georeferenced output
      1955_georef.points         # QGIS GCP file (committable)
    26_paravachasca/
      1960_raw.tif
      1960_georef.tif
data/
  historical_timelapse/
    25_anisacate_1950_2024.mp4
    26_paravachasca_1950_2024.mp4
    frames/
      frame_1955.png
      frame_1960.png
      ...
```

## New Dependencies
```
# For georeferencing automation / CLAHE:
opencv-python>=4.7.0   # optional, for CLAHE normalization
# OR Pillow (already installed) for basic histogram equalization

# From plan #11:
earthengine-api>=0.1.380  # Landsat via GEE

# No new geospatial deps needed — GDAL/rasterio already handles reprojection
```

## Implementation Steps

### Phase 1: IGN photo acquisition (0.5 days, mostly waiting)
1. Search IGN Fototeca catalog for flights covering the Paravachasca/Anisacate area
2. Submit download request for 3-5 target dates (1950, 1960, 1970, 1980)
3. Document requested flight lines and expected delivery time

### Phase 2: Georeferencing in QGIS (2 days)
1. Install QGIS with Georeferencer plugin
2. Load OpenStreetMap + modern S2 true-color as reference layer
3. Georeference each photo:
   - 8-12 GCPs per photo
   - Polynomial 2 transformation
   - Export to EPSG:32720 GeoTIFF at 2m resolution
4. Assess quality (RMSE), re-add GCPs if needed
5. Save `.points` GCP files (committable to git as reproducibility record)

### Phase 3: Aerial photo processing (0.5 days)
1. Implement `satview/georef.py:normalize_aerial_photo()` using CLAHE or p_normalize
2. Implement `convert_to_grayscale_rgb()` with sepia tint
3. Implement `mosaic_aerial_photos()` for multi-photo coverage
4. Test: verify aerial mosaic aligns with modern S2 true-color

### Phase 4: Landsat integration (1 day)
1. Use Landsat ingestor from plan #11 to download annual composites 1984-2014
2. Verify visual consistency of Landsat true-color at 10m (bilinear resample)

### Phase 5: Cross-sensor timelapse (1 day)
1. Write `bin/historical_timelapse.py` assembling all frame sources
2. Apply shared equalization across all frames
3. Handle sensor transition frames: add brief pause at 1984 (Landsat era) and 2015 (Sentinel era)
4. Export as MP4 with 2 fps (0.5s/frame)

## Testing Strategy
1. **Spatial alignment test**: Load aerial GeoTIFF and S2 true-color in QGIS — roads/streams should align within 1-2 pixels at 10m
2. **Visual consistency**: No jarring brightness jumps between sensors (equalization working)
3. **Sepia/color transition**: The transition from sepia aerials to Landsat color should feel natural
4. **Feature tracking**: Anisacate town center should be visible and growing across frames
5. **Year label**: Each frame should have the correct year label in the corner

## Follow-up / Enhancements
- **Pansharpening**: Use Landsat 7 panchromatic (15m) to sharpen multispectral (30m) for 1999-2022
- **NDVI through time**: Add a second timelapse showing NDVI change alongside true-color
- **Narrative captions**: Auto-generate descriptive captions per frame using Claude VLM (from plan #6)
- **Public exhibition**: Format as an A1 poster with 12 key frames annotated with historical context
- **Community story**: Share with local municipalities — Anisacate and Alta Gracia may have additional archival sources
- **Before/After slider**: Interactive web tool (similar to the NYT Pudding style) letting users slide between 1955 and 2024

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: IGN acquisition | 4 hours + waiting |
| Phase 2: QGIS georeferencing | 2 days |
| Phase 3: Aerial processing | 4 hours |
| Phase 4: Landsat integration | 1 day (from plan #11) |
| Phase 5: Cross-sensor timelapse | 1 day |
| **Total** | **~3-4 weeks** (georeferencing is bottleneck) |
