# App 15: Historical Aerial Photo Animator

Assembles an 80-year landscape transformation timelapse for the Paravachasca valley by combining three image eras:

- **1940s–1980s**: IGN (Instituto Geográfico Nacional) scanned aerial photographs, georeferenced in QGIS
- **1984–2014**: Landsat annual composites (Landsat 4/5/7/8 TM/OLI, from App 11)
- **2015–present**: Sentinel-2 best annual scenes (10m, from existing satview cache)

The result is a single MP4 (or GIF) that shows 80 years of settlement expansion, deforestation, and fire recovery in under a minute.

## How It Works

```
IGN aerial TIFFs (manually georeferenced in QGIS)
  → aerial_to_frame()          panchromatic → sepia-tinted RGB PNG at 10m
Landsat product dirs (GEE download from App 11)
  → landsat_to_frame()         B3/B2/B1 or B4/B3/B2 → RGB PNG at 10m
Sentinel-2 product dirs (existing cache)
  → sentinel2_to_frame()       B04/B03/B02 → RGB PNG at 10m
  → [optional] equalize_frames()  shared brightness bounds across all sensors
  → add_year_label()           year text overlay bottom-left
  → save_animation()           MP4 / GIF via bin/animate.py
```

All three sensor types are reprojected to EPSG:32720 (UTM 20S) at 10m resolution using bilinear resampling.

## Prerequisites

```bash
pip install -e "/path/to/satview"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

Aerial photo georeferencing requires QGIS — see `resources/README_georef.md`.

## Install

```bash
cd apps/15_historical_aerial_animator
pip install -r requirements.txt
```

`opencv-python` is optional (used for CLAHE normalization of aerial photos). If unavailable, falls back to percentile stretch.

## Quick Start (Sentinel-2 only)

If you have existing Sentinel-2 data in the satview cache, you can generate a partial timelapse immediately without any aerial photos or Landsat data:

```bash
# Render S2 frames (2015–present)
python main.py --render-sentinel

# Assemble with brightness equalization
python main.py --assemble --equalize --fps 2

# Output: output/timelapse_1950_2024.mp4
```

## Full Pipeline

### Step 1: Acquire and georeference aerial photos

Follow the detailed guide in `resources/README_georef.md`:
1. Request photos from IGN Fototeca Nacional (`www.ign.gob.ar/NuestrasActividades/Geodesia/Fototeca`)
2. Georeference in QGIS (8–12 GCPs per photo, Polynomial 2 transform)
3. Export to `resources/aerial_photos/<year>/<year>_georef.tif`
4. Commit the `.points` GCP files for reproducibility

```bash
# Quality-assess a georeferenced photo
python main.py --assess resources/aerial_photos/1955/1955_georef.tif
```

### Step 2: Download Landsat annual composites

Use App 11 (Urban Sprawl Time Machine) to download Landsat via Google Earth Engine:

```bash
cd ../11_urban_sprawl_time_machine
python main.py --init-gee
python main.py --download-landsat --year-start 1984 --year-end 2014
```

The Landsat composites land in `<cache>/landsat/<year>/`.

### Step 3: Render all frames

```bash
python main.py --render-aerials    # IGN photos → sepia PNGs
python main.py --render-landsat    # Landsat dirs → true-color PNGs
python main.py --render-sentinel   # S2 products → true-color PNGs
```

### Step 4: Assemble timelapse

```bash
# 2 fps (0.5s per frame), equalized brightness, MP4
python main.py --assemble --equalize --fps 2 --fmt mp4
```

## Output Files

| File | Description |
|------|-------------|
| `output/frames/frame_<year>_aerial.png` | Sepia aerial frame |
| `output/frames/frame_<year>_landsat.png` | Landsat true-color frame |
| `output/frames/frame_<year>_s2.png` | Sentinel-2 true-color frame |
| `output/frames_eq/` | Brightness-equalized versions (with `--equalize`) |
| `output/timelapse_1950_2024.mp4` | Final animation |

## Sensor Timeline

| Years | Sensor | Resolution | Colour treatment |
|-------|--------|------------|-----------------|
| 1940–1983 | IGN aerial (panchromatic) | 1–5m raw → 10m output | Sepia tint: R×1.10, G×0.90, B×0.70 |
| 1984–2012 | Landsat 4/5/7 TM | 30m → 10m bilinear | True colour (B3/B2/B1) |
| 2013–2014 | Landsat 8/9 OLI | 30m → 10m bilinear | True colour (B4/B3/B2) |
| 2015–present | Sentinel-2 MSI | 10m native | True colour (B04/B03/B02) |

## Brightness Equalization

Without `--equalize`, each frame is independently normalised (2nd–98th percentile per frame). This can produce jarring brightness jumps between sensor eras.

With `--equalize`, a shared 2nd–98th percentile is computed across **all frames** and applied uniformly. This produces visually consistent brightness at the cost of some per-frame contrast.

## Visual Transitions

The timelapse marks three eras with the sepia-to-colour and Landsat-to-Sentinel transitions:
- **Pre-1984**: Warm sepia tone → feels archival
- **1984–2014**: Landsat blue-cast true colour at 30m (resampled)
- **2015+**: Full 10m Sentinel-2 true colour with vivid vegetation

The transition frames (1984 and 2015) create natural breakpoints that viewers can orient around.

## Known Limitations

- **Georeferencing is manual** — allow 1–2 days for 3–5 aerial photos (QGIS + GCP placement). See `resources/README_georef.md`.
- **IGN availability** — photo requests take 1–7 business days; pre-1960 coverage may be incomplete.
- **Landsat requires Google Earth Engine** — free account needed; data volumes are substantial.
- **Sepia tint is approximate** — the single-band-to-RGB conversion loses colour information from the original scene.
- **CLAHE requires `opencv-python`** — falls back gracefully to percentile stretch without it.
- **Mosaic seams** — if multiple aerial photos are needed per year, mosaic seams may be visible at photo boundaries. Manual inspection recommended.

## File Layout

```
apps/15_historical_aerial_animator/
    main.py                   # CLI entry point
    georef.py                 # Aerial photo processing helpers
    cross_sensor.py           # Sensor-specific frame renderers
    requirements.txt
    README.md
    resources/
        README_georef.md      # QGIS georeferencing walkthrough
        aerial_photos/        # Place georeferenced TIFFs here (gitignored)
            <year>/
                <year>_georef.tif     (gitignored — large raster)
                <year>_georef.points  (committed — GCP reproducibility)
    output/
        frames/               # Per-frame PNGs (generated)
        frames_eq/            # Equalized PNGs (generated with --equalize)
        timelapse_1950_2024.mp4
```
