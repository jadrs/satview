# Plan: Satellite–Ground Truth Photo Matcher

## Overview
Take a photo with your phone → upload → the app finds the exact Sentinel-2 pixel, shows you what your location looks like from space on the nearest cloud-free date, plus NDVI/weather at that point. "Your selfie from 786 km up." Bridges the gap between field observation and satellite data — useful for validating what you see in the satellite imagery.

## Architecture

```
User uploads photo (JPEG with GPS EXIF)
    └── web/matcher.py (FastAPI)
          ├── satview/photo.py    new: EXIF GPS extraction
          ├── satview/pixel_lookup.py  new: lat/lon → GeoTIFF pixel value
          ├── bin/download.py    existing: download S2 product for location/date
          └── satview/indices.py  existing: NDVI computation
```

## Existing Code to Reuse
- `satview/ingestors/ingestor.py:_location_geom()` — load AOI polygon for containment check
- `animate.py:read_bands()` — read band GeoTIFFs
- `animate.py:raster_to_frame()` — render raster → PIL Image
- `animate.py:find_products()` — discover products by date
- `satview/indices.py` (plan #2) — `ndvi()`
- `overlays.py:find_era5_dir()` — find ERA5 data for a date
- `overlays.py:read_era5_raster()` — read ERA5 variables
- `satview/config.py:load_config()`

## New Code Required

### `satview/photo.py`
GPS and EXIF extraction from uploaded photos.

```python
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from datetime import datetime

def extract_gps(image_path: str) -> tuple[float, float] | None:
    """
    Parse GPS EXIF data from JPEG.
    Returns (latitude, longitude) in decimal degrees or None if not found.
    Handles both N/S and E/W hemispheres.
    """
    img = Image.open(image_path)
    exif = img._getexif()
    if not exif:
        return None

    gps_data = {}
    for tag, value in exif.items():
        tag_name = TAGS.get(tag)
        if tag_name == "GPSInfo":
            for gps_tag, gps_value in value.items():
                gps_data[GPSTAGS.get(gps_tag)] = gps_value

    # Convert DMS to decimal degrees
    lat = _dms_to_decimal(gps_data.get("GPSLatitude"), gps_data.get("GPSLatitudeRef"))
    lon = _dms_to_decimal(gps_data.get("GPSLongitude"), gps_data.get("GPSLongitudeRef"))
    return (lat, lon) if lat and lon else None

def extract_datetime(image_path: str) -> datetime | None:
    """Extract capture datetime from EXIF DateTimeOriginal."""

def _dms_to_decimal(dms, ref) -> float | None:
    """Convert degrees/minutes/seconds tuple to decimal degrees."""
```

### `satview/pixel_lookup.py`
Find the satellite data at a specific lat/lon coordinate.

```python
import rasterio as rio
from rasterio.warp import transform

def latlon_to_pixel(lat: float, lon: float, tif_path: str) -> tuple[int, int] | None:
    """
    Convert WGS84 lat/lon to pixel row/col in a GeoTIFF.
    Returns (row, col) or None if coordinate is outside the raster extent.
    """
    with rio.open(tif_path) as src:
        # Transform lat/lon to raster CRS
        xs, ys = transform("EPSG:4326", src.crs, [lon], [lat])
        row, col = src.index(xs[0], ys[0])
        if 0 <= row < src.height and 0 <= col < src.width:
            return (row, col)
        return None

def read_pixel_value(lat: float, lon: float, tif_path: str) -> float | None:
    """Read the value of the pixel at the given lat/lon from a GeoTIFF."""

def find_nearest_product(lat: float, lon: float, photo_date: datetime,
                         cache_path: str, mission: str = "sentinel_2",
                         max_days: int = 14) -> str | None:
    """
    Find the nearest cloud-free S2 product to photo_date that contains the
    given lat/lon. Returns product directory path or None.
    Searches within ±max_days of the photo date.
    """

def extract_chip(lat: float, lon: float, product_dir: str,
                 radius_m: int = 500, band_files: list[str] = None) -> np.ndarray | None:
    """
    Extract a spatial chip (radius_m × radius_m square) centered on lat/lon.
    Resamples all bands to the same resolution.
    Returns (C, H, W) array.
    """
```

### `web/matcher.py`
FastAPI web app:

```python
from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import tempfile, shutil

app = FastAPI()

@app.post("/match")
async def match_photo(file: UploadFile = File(...)):
    """
    1. Save uploaded file to temp dir
    2. Extract GPS and datetime from EXIF
    3. Find nearest cloud-free S2 product
    4. Extract 1km² chip centered on photo location
    5. Render true-color, false-color, NDVI chips
    6. Read pixel-level NDVI value
    7. Read ERA5 weather for that date/location
    8. Return JSON with all results + image URLs
    """

@app.get("/result/{result_id}")
async def show_result(result_id: str, request: Request):
    """Render result page with side-by-side: user photo | satellite chips"""
```

### `web/templates/matcher.html`
Single-page UI:
```
┌──────────────────────────────────────────────────────┐
│          📍 Your selfie from 786 km up               │
│                                                      │
│  [Drop zone / file upload button]                    │
│                                                      │
│  ────────────── RESULTS ─────────────────            │
│  📷 Your photo    🛰️ True color   🌿 NDVI chip       │
│  [user_photo]     [sat_chip]      [ndvi_chip]        │
│                                                      │
│  📍 Location: -31.72°S, -64.41°E                    │
│  📅 Photo: Jan 15, 2025 | Satellite: Jan 14, 2025   │
│  🌿 NDVI at your pixel: 0.432 (healthy vegetation)  │
│  🌡️ Temperature: 28.4°C | 💧 Humidity: 52%          │
│  🌬️ Wind: 12 km/h NW                                │
└──────────────────────────────────────────────────────┘
```

## File Structure
```
satview/
  photo.py              # new: EXIF GPS extraction
  pixel_lookup.py       # new: lat/lon → pixel/chip extraction
bin/
  match_photo.py        # new: CLI version of the matcher
web/
  matcher.py            # new: FastAPI app
  templates/
    matcher.html         # new: upload + result UI
  static/
    matcher.js
data/
  matcher_results/
    {uuid}/
      upload.jpg
      true_color_chip.png
      false_color_chip.png
      ndvi_chip.png
      result.json
```

## New Dependencies
```
python-multipart>=0.0.6   # FastAPI file upload support
Pillow                    # already in requirements.txt (EXIF reading)
# No new geospatial libs needed — rasterio already handles reprojection
```

## Edge Cases to Handle
1. **No GPS in EXIF**: Show error "No GPS data found in photo. Please enable location on your camera."
2. **Location outside AOI**: "Your photo was taken outside our covered area (Paravachasca / Anisacate)." Show which AOI is closest.
3. **No cloud-free product near date**: "No clear satellite image within 14 days of your photo. Showing nearest available: {date}."
4. **Old photo**: Photo from 2010 (before Sentinel-2 era). Show MODIS or note "before Sentinel-2."
5. **Large file**: Cap upload at 20 MB; strip EXIF before displaying to user (privacy).

## Implementation Steps

### Phase 1: GPS extraction (0.5 days)
1. Implement `satview/photo.py:extract_gps()` and `extract_datetime()`
2. Test with real iPhone and Android photos (different EXIF formats)
3. Test with photo without GPS data

### Phase 2: Pixel lookup + chip extraction (0.5 days)
1. Implement `pixel_lookup.py:latlon_to_pixel()` and `read_pixel_value()`
2. Implement `extract_chip()` — crop a radius_m × radius_m area from GeoTIFF
3. Implement `find_nearest_product()` — search for cloud-free product near date

### Phase 3: CLI version (0.5 days)
1. Write `bin/match_photo.py` — same logic as web app but for terminal use
2. Output: print NDVI/weather values, save chip PNGs to disk
3. Test with a real field photo

### Phase 4: Web app (1 day)
1. Build FastAPI upload endpoint with EXIF extraction
2. Build result page with side-by-side layout
3. Add drag-and-drop upload zone (HTML5)
4. Ensure uploaded images are displayed at reasonable size

### Phase 5: Mobile UI polish (0.5 days)
1. Responsive layout — works on phone browser
2. Add "Share result" button generating a URL to the result page
3. Privacy: strip GPS from displayed thumbnail (show only coordinates as text)

## Testing Strategy
1. Upload iPhone photo with GPS — verify coordinates extracted correctly
2. Verify chip is centered exactly on the extracted coordinates (draw cross-hair on chip)
3. Test date proximity: upload photo from a date with a known fire; verify NDVI is low at that pixel
4. Test out-of-AOI rejection with a photo from outside Cordoba
5. Test with a JPEG with no EXIF data — verify graceful error message

## Follow-up / Enhancements
- **Multi-date comparison**: Show the same chip across 4 seasons (spring/summer/fall/winter)
- **Field notes**: User can add a text note to the match result and save it
- **Species observations**: If the pixel has an iNaturalist observation nearby (from plan #14), show it
- **Fire history**: Show whether the pixel was ever burned (from plan #3 burn history raster)
- **Repeat visit**: "Your previous visit to this spot was 6 months ago — here's how it's changed"
- **Offline mode**: Download the relevant GeoTIFF for your location before the hike

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: GPS extraction | 4 hours |
| Phase 2: Pixel lookup | 4 hours |
| Phase 3: CLI version | 4 hours |
| Phase 4: Web app | 1 day |
| Phase 5: Mobile polish | 4 hours |
| **Total** | **~1 week** |
