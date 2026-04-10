# Plan: Seasonal Wallpaper Engine

## Overview
A cron-driven system that fetches the latest cloud-free Sentinel-2 composite for one of the Cordoba AOIs, renders it in a chosen band preset, and sets it as the desktop/phone wallpaper. Zero-effort after setup — the landscape on your screen matches what's happening in the Sierras right now.

## Architecture

```
cron / launchd
    └── bin/wallpaper.py
          ├── bin/download.py (subprocess or direct import)
          ├── bin/animate.py logic (composite mode)
          └── OS wallpaper API (osascript / gsettings / sips)
```

Data flow:
1. Cron fires `bin/wallpaper.py --loc 25_anisacate_cordoba --preset false_color`
2. Script downloads the most recent cloud-free Sentinel-2 product (last 30 days, `--decimation 7d`)
3. Renders a single median composite PNG via the existing `--composite` path in `animate.py`
4. Sets the PNG as the desktop wallpaper via OS API
5. Logs date and product name to `data/wallpaper_history.json`

## Existing Code to Reuse
- `bin/download.py` — full download pipeline; call as subprocess or import `main()`
- `bin/animate.py:main()` with `--composite` flag — produces a single PNG from the best cloud-free frame
- `bin/animate.py:BAND_PRESETS` — `true_color`, `false_color`, `ndvi_color`
- `satview/config.py:load_config()` — config loading
- `satview/quality.py:scl_clear_fraction()` — cloud quality gate
- `satview/ingestors/sentinel.py:Sentinel2Ingestor` — download + process

## New Code Required

### `bin/wallpaper.py`
```
CLI args:
  --loc          location id (default: 25_anisacate_cordoba)
  --preset       band preset (default: false_color)
  --days-back    how far to search for cloud-free images (default: 30)
  --decimation   time window for best-of selection (default: 7d)
  --config       path to config.json
  --dry-run      skip wallpaper set, just show what would be used

Steps:
1. Compute date_end=today, date_start=today-days_back
2. Call download pipeline (sentinel_2 + era5_land for that range)
3. Call animate pipeline in --composite mode, output to data/wallpaper/latest.png
4. Set wallpaper via _set_wallpaper(path)
5. Append entry to data/wallpaper_history.json
```

### `satview/wallpaper.py`
OS-level wallpaper setter, one function per platform:
```python
def set_wallpaper(image_path: str) -> None:
    """Set desktop wallpaper. Supports macOS, Linux (GNOME/KDE), Windows."""
    # macOS: osascript -e 'tell application "Finder" to set desktop picture to POSIX file "..."'
    # Linux GNOME: gsettings set org.gnome.desktop.background picture-uri file://...
    # Linux KDE: plasma-apply-wallpaperimage ...
    # Windows: ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 3)
    ...
```

## File Structure
```
bin/
  wallpaper.py          # new CLI entry point
satview/
  wallpaper.py          # new OS wallpaper setter
data/
  wallpaper/
    latest.png          # current wallpaper (overwritten each run)
    YYYYMMDD_preset.png # optional archive copies
  wallpaper_history.json
```

## New Dependencies
None beyond what's already installed. `osascript` is a macOS system tool.

## Data Requirements
- One fresh Sentinel-2 L2A product per run (~500 MB download, ~100 MB processed per date)
- After processing, zip can be deleted (`--cleanup` flag already supported)
- Net disk usage: ~10 MB/wallpaper PNG

## Implementation Steps

### Phase 1: Core wallpaper setter (0.5 days)
1. Create `satview/wallpaper.py` with `set_wallpaper(path)` — macOS first, with stubs for other platforms
2. Test manually: `python -c "from satview.wallpaper import set_wallpaper; set_wallpaper('/path/to/img.png')"`

### Phase 2: CLI script (0.5 days)
1. Write `bin/wallpaper.py`:
   - Compute date range
   - Import and call `download.main()` with `--mission sentinel_2 --cleanup`
   - Import and call `animate.main()` with `--composite --output data/wallpaper/latest.png`
   - Call `set_wallpaper()`
   - Append to history JSON

### Phase 3: Cron setup (0.25 days)
macOS launchd plist at `~/Library/LaunchAgents/com.satview.wallpaper.plist`:
```xml
<key>StartCalendarInterval</key>
<dict>
  <key>Hour</key><integer>7</integer>
  <key>Minute</key><integer>30</integer>
</dict>
```
Or a simple crontab entry: `30 7 * * * /path/to/venv/bin/python /path/to/satview/bin/wallpaper.py`

### Phase 4: Polish (0.25 days)
1. Add `--archive` flag to keep dated copies alongside `latest.png`
2. Add date/location text overlay (reuse `animate.py:overlay_date()`)
3. Write brief README in `doc/plans/01_seasonal_wallpaper_engine.md`

## Testing Strategy
1. Run `bin/wallpaper.py --dry-run` — verify it selects a product and renders PNG without setting wallpaper
2. Inspect `data/wallpaper/latest.png` — confirm it looks like a valid composite
3. Run without `--dry-run` — verify wallpaper changes on desktop
4. Check `data/wallpaper_history.json` — confirm entry was appended
5. Test with `--preset ndvi_color` — green/brown color ramp visible

## Follow-up / Enhancements
- **Phone wallpaper**: Crop to portrait aspect ratio; upload via AirDrop or iCloud shortcut
- **Dual-monitor**: Different preset per monitor (e.g., true_color on left, NDVI on right)
- **Seasonal presets**: Auto-switch preset based on month (false_color in summer, true_color in winter)
- **Notification**: macOS banner notification with product date and cloud cover %
- **Web gallery**: Serve `data/wallpaper/` as a static site showing the last N wallpapers

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: OS wallpaper setter | 2 hours |
| Phase 2: CLI script | 3 hours |
| Phase 3: Cron/launchd setup | 1 hour |
| Phase 4: Polish | 1 hour |
| **Total** | **~1 day** |
