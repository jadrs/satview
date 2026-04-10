# App 08: Satellite-Ground Truth Photo Matcher

Upload a geotagged phone photo and the app will find what that exact location
looked like from space on the nearest cloud-free satellite pass.  Shows
true-color and NDVI chips centred on your GPS coordinates, plus ERA5 weather
at the time.  "Your selfie from 786 km up."

## How It Works

```
POST /match  ←  JPEG upload
  ├── photo.extract_gps()           EXIF GPS → lat, lon
  ├── photo.extract_datetime()      EXIF DateTimeOriginal → date
  ├── pixel_lookup.find_nearest_product()  ±14 day cloud-free search
  ├── pixel_lookup.extract_chip()   128×128 px chip around location
  ├── compute NDVI at pixel         B08, B04
  ├── overlays.read_era5_raster()   weather at date
  └── return JSON + chip PNGs

GET /result/{job_id}/*.png  ←  chip images
GET /                       ←  HTML upload interface
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel,era5]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

## Install

```bash
cd apps/08_satellite_photo_matcher
pip install -r requirements.txt
```

## Usage

```bash
uvicorn app:app --host 0.0.0.0 --port 8002
# Open http://localhost:8002
# Drag a geotagged JPEG onto the upload zone
```

## What You Need in Your Photo

The photo must have GPS EXIF data embedded.  On iPhone/Android, make sure
"Location" is enabled in your camera settings.

You can check with:
```bash
exiftool your_photo.jpg | grep GPS
```

## Outputs

| Path | Description |
|------|-------------|
| `results/<job_id>/upload.jpg` | Your uploaded photo |
| `results/<job_id>/true_color_chip.png` | 128×128 Sentinel-2 true-color chip |
| `results/<job_id>/ndvi_chip.png` | 128×128 NDVI chip (red=bare, green=veg) |
| `results/<job_id>/result.json` | Coordinates, dates, NDVI, weather |

## Edge Cases Handled

| Situation | Response |
|-----------|---------|
| No GPS in EXIF | Error: "No GPS data found" |
| No S2 product within 14 days | Error: "No Sentinel-2 product found" |
| Location outside any cached AOI | Empty chip |
| File > 20 MB | HTTP 400 |

## Known Limitations

- Only works for locations covered by the satview cache (Cordoba, Argentina).
- Sentinel-2 revisit is 5 days; the matched date may differ by up to 14 days.
- NDVI chip is approximate (single-pixel center value, not spatially averaged).
