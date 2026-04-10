# App 11: Urban Sprawl Time Machine

Creates a 40-year timelapse (1984–present) showing urban expansion of Anisacate,
Alta Gracia, and Villa General Belgrano into the Sierras.  Combines Landsat
(30m, 1984–2014) with Sentinel-2 (10m, 2015+) for a seamless cross-sensor
animation.

## How It Works

```
Landsat (1984–2014)              Sentinel-2 (2015+)
  via Google Earth Engine          from satview cache
  ↓                                ↓
Annual cloud-free composites     Best cloud-free per year
  ↓                                ↓
Resize to 10m output             read_bands B04/B03/B02
  └────────── stitch frames ──────┘
             ↓
        GIF / MP4 timelapse
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel,mp4]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

**Google Earth Engine account** required:
1. Sign up at https://code.earthengine.google.com/
2. Register a Cloud Project at https://console.cloud.google.com/
3. Enable the Earth Engine API on that project

## Install

```bash
cd apps/11_urban_sprawl_time_machine
pip install -r requirements.txt
```

## Usage

### Step 1: Authenticate GEE (once)

```bash
python main.py --init-gee
# Follow the browser auth flow
```

### Step 2: Download Landsat composites

```bash
# Every 5 years from 1984–2014
python main.py --download-landsat

# Custom years
python main.py --download-landsat --years 1984 1990 1995 2000 2005 2010 2013
```

GEE exports to your Google Drive under `satview_landsat/`.
Download them manually and place in `landsat_composites/`:
```
landsat_composites/
  landsat_1984.tif
  landsat_1990.tif
  …
```

### Step 3: Build timelapse

```bash
python main.py --timelapse --output sprawl_timelapse.gif
```

## Outputs

| File | Description |
|------|-------------|
| `landsat_composites/landsat_YYYY.tif` | Landsat annual composite (Red/Green/Blue/NIR) |
| `output/sprawl_timelapse.gif` | Animated timelapse |

## Known Limitations

- Requires a Google Earth Engine account and Cloud Project.
- GEE exports go to Google Drive; manual download required.
- Landsat 7 (1999–2013) has scan-line corrector failure artifacts after 2003.
  Use Landsat 8 (2013+) where possible.
- 30m Landsat resampled to 10m is upsampled (no new detail below 30m).
