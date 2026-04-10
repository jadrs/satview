# App 01: Seasonal Wallpaper Engine

Automatically updates your desktop wallpaper with the most recent cloud-free
Sentinel-2 satellite composite of the Sierras de Córdoba.  Run it once to try
it, or schedule it weekly so your desktop reflects the current season of the
Paravachasca valley.

## How It Works

```
Sentinel-2 cache  →  find newest cloud-free product
                  →  read band preset (true-color / NDVI / false-color)
                  →  render 1920×px PNG
                  →  set as desktop wallpaper via OS API
                  →  log to wallpaper_history.json
```

The rendered image is saved permanently under `output/` so you can browse past
wallpapers.

## Prerequisites

1. **satview installed** (editable):
   ```bash
   cd /path/to/satview
   pip install -e ".[sentinel]"
   ```

2. **Satellite data downloaded** — at least one Sentinel-2 L2A product in the
   cache for your chosen location:
   ```bash
   python bin/download.py 26_paravachasca_cordoba 20240101 20241231 --mission sentinel_2
   ```

3. **Platform tools** (only one needed):
   - **macOS** — `osascript` ships with the OS. No extra setup.
   - **Linux GNOME** — `gsettings` (part of `glib2` / `gsettings-desktop-schemas`).
   - **Linux KDE** — `plasma-apply-wallpaperimage` (in `plasma-workspace`).
   - **Linux minimal** — `feh` (`sudo apt install feh`).
   - **Windows** — no extra tools needed (uses `ctypes`).

## Install

```bash
cd apps/01_seasonal_wallpaper_engine
# No extra pip packages required.
```

## Configuration

The app reads the root `config.json` and `.env`.  Either run from the repo root,
or set the `SATVIEW_CONFIG` environment variable:

```bash
export SATVIEW_CONFIG=/path/to/satview/config.json
```

## Usage

```bash
# Basic — true-color composite, search last 45 days
python main.py --loc 26_paravachasca_cordoba

# NDVI colormap, wider search window
python main.py --loc 26_paravachasca_cordoba --preset ndvi_color --days-back 90

# False color, lower cloud threshold
python main.py --loc 25_anisacate_cordoba --preset false_color --min-clear 0.50

# Preview without changing wallpaper
python main.py --dry-run

# Explicit output path
python main.py --output /tmp/sat_wallpaper.png
```

### Band Presets

| Preset | Bands | What you see |
|--------|-------|-------------|
| `true_color` | B04/B03/B02 | Natural colors — what the eye sees |
| `false_color` | B08/B04/B03 | NIR composite — healthy vegetation glows red |
| `ndvi_color` | B08/B11/B04 | Vegetation stress visible in cyan/red contrast |

## Scheduling

### macOS (launchd)

Create `~/Library/LaunchAgents/com.satview.wallpaper.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
    "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.satview.wallpaper</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/path/to/satview/apps/01_seasonal_wallpaper_engine/main.py</string>
        <string>--loc</string>
        <string>26_paravachasca_cordoba</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Weekday</key><integer>0</integer>
        <key>Hour</key><integer>8</integer>
        <key>Minute</key><integer>0</integer>
    </dict>
    <key>EnvironmentVariables</key>
    <dict>
        <key>SATVIEW_CONFIG</key>
        <string>/path/to/satview/config.json</string>
    </dict>
</dict>
</plist>
```

```bash
launchctl load ~/Library/LaunchAgents/com.satview.wallpaper.plist
```

### Linux (crontab)

```cron
0 8 * * 0  SATVIEW_CONFIG=/path/to/satview/config.json python3 /path/to/satview/apps/01_seasonal_wallpaper_engine/main.py --loc 26_paravachasca_cordoba >> /tmp/wallpaper.log 2>&1
```

## Outputs

| File | Description |
|------|-------------|
| `output/wallpaper_<loc>_<date>_<preset>.png` | Rendered satellite composite |
| `wallpaper_history.json` | Log of every wallpaper change |

## Architecture

```
main.py
├── find_best_product()     uses satview cache + quality.scl_clear_fraction
├── render_wallpaper()      uses bin/animate.read_bands + raster_to_frame
└── set_wallpaper()  ←─── wallpaper.py  (macOS / Linux / Windows)
```

## Known Limitations

- Requires at least one downloaded Sentinel-2 product in the cache.
- Sentinel-2 revisit is 5 days; in persistent cloudy seasons you may need
  `--days-back 90` to find a clear image.
- On multi-monitor macOS setups the wallpaper is set on the primary display only.
