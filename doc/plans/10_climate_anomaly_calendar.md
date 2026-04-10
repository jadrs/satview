# Plan: Climate Anomaly Calendar

## Overview
A GitHub-contributions-style grid where each cell = 1 day, colored by how anomalous that day's temperature, precipitation, or vegetation was vs. the historical baseline. One glance captures the "personality" of a year — which months were scorchers, which had drought, when the landscape was unusually green. Auto-generated annually as a poster.

## Architecture

```
data/cache/{loc}/era5_land/       existing ERA5 GeoTIFFs
data/cache/{loc}/sentinel_2/      existing S2 GeoTIFFs (for NDVI)
    └── bin/anomaly_calendar.py   new: data extraction + rendering
          └── satview/baseline.py  (from plan #4) seasonal baseline
          └── satview/indices.py   (from plan #2) NDVI computation
```

## Existing Code to Reuse
- `era5land.py:ERA5LandIngestor` — ERA5 download (t2m, tp already configured)
- `overlays.py:find_era5_dir()` — find ERA5 dir for a given date
- `overlays.py:read_era5_raster()` — read individual ERA5 variables
- `animate.py:find_products()` — discover S2 products
- `satview/indices.py` (plan #2) — `ndvi()`, `compute_spatial_mean()`
- `satview/baseline.py` (plan #4) — `compute_seasonal_baseline()`, `ndvi_anomaly()`
- `satview/config.py:load_config()`

## New Code Required

### `satview/era5_timeseries.py`
Daily ERA5 spatial mean extraction:

```python
def daily_era5_means(loc_id: str, cache_path: str,
                     date_start: str, date_end: str,
                     variables: list[str] = None) -> pd.DataFrame:
    """
    Iterate ERA5-Land directories, read each variable, compute spatial mean.
    variables default: ["t2m", "tp", "relative_humidity", "wind_speed"]
    Returns DataFrame with columns: date, t2m, tp, relative_humidity, wind_speed

    Missing dates (ERA5 not downloaded) filled with NaN.
    """

def era5_anomaly_baseline(df: pd.DataFrame, variable: str,
                          doy_window: int = 15) -> pd.DataFrame:
    """
    Compute historical mean and std for a variable, per DOY ±window.
    Returns df with added columns: {var}_mean, {var}_std, {var}_z
    """
```

### `bin/anomaly_calendar.py`
Main calendar rendering script:

```
CLI args:
  --loc          location id (default: 25_anisacate_cordoba)
  --year         year to visualize (default: most recent complete year)
  --variable     t2m | tp | ndvi | relative_humidity (default: t2m)
  --style        github | heatmap | diverging (default: github)
  --output       PNG output path (default: data/calendar/{loc}_{year}_{var}.png)
  --dpi          (default: 200)
  --all-years    generate one calendar per available year (batch mode)
  --config

Steps:
1. Load ERA5 time series (or NDVI time series from S2)
2. Compute seasonal baseline
3. Compute per-day anomaly Z-score
4. Render calendar grid
5. Save PNG
```

### Calendar rendering engine

```python
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import calendar

def render_calendar(
    daily_data: pd.DataFrame,    # date, value, anomaly_z columns
    year: int,
    variable: str,
    style: str = "github",
    figsize: tuple = (20, 4),
    dpi: int = 200,
) -> plt.Figure:
    """
    Renders a GitHub-contributions-style calendar grid:
    - 53 columns (ISO weeks), 7 rows (Mon-Sun)
    - Each cell = 1 day
    - Color = anomaly Z-score
    - Missing data = light gray cell
    - Month labels above
    - Weekday labels on left (M W F only, like GitHub)
    """

    fig, ax = plt.subplots(figsize=figsize, facecolor="#0d1117")
    ax.set_aspect("equal")
    ax.axis("off")

    # Color maps per style:
    # github: single-hue (green for NDVI, blue for precip, red for temperature)
    # heatmap: sequential (white → deep color)
    # diverging: blue (below normal) → white (normal) → red (above normal)

    COLORMAPS = {
        "t2m": {"github": "#d73027", "diverging": "RdBu_r"},
        "tp": {"github": "#1a6faf", "diverging": "BrBG"},
        "ndvi": {"github": "#2ecc71", "diverging": "RdYlGn"},
        "relative_humidity": {"github": "#5b8db8", "diverging": "RdBu"},
    }

    # Render each day as a rounded rectangle
    for date, row in daily_data.iterrows():
        if date.year != year:
            continue
        week = date.isocalendar()[1]  # ISO week number
        weekday = date.weekday()     # 0=Mon, 6=Sun
        col = week - 1
        row_y = 6 - weekday          # invert so Mon is at top

        z = row.get("anomaly_z", np.nan)
        color = _z_to_color(z, style, variable)

        rect = mpatches.FancyBboxPatch(
            (col * 14, row_y * 14), 12, 12,
            boxstyle="round,pad=1",
            facecolor=color,
            edgecolor="none"
        )
        ax.add_patch(rect)

    # Month labels, legend, title...
    return fig
```

### Multi-variable poster layout
For a full-page poster, render 3-4 calendar rows (one per variable) stacked vertically:

```python
def render_annual_poster(year: int, loc_id: str, output: str, dpi: int = 300):
    """
    A2-sized poster with 4 calendar rows:
      Row 1: Temperature anomaly (t2m)
      Row 2: Precipitation anomaly (tp)
      Row 3: NDVI (vegetation, S2 only — sparse, filled with markers for acquisition dates)
      Row 4: Fire risk context (if available from FWI)
    Header: year + location name
    Footer: data sources
    """
```

## File Structure
```
satview/
  era5_timeseries.py      # new: daily ERA5 spatial mean extraction
bin/
  anomaly_calendar.py     # new: CLI + rendering
data/
  calendar/
    25_anisacate_2023_t2m.png
    25_anisacate_2023_tp.png
    25_anisacate_2023_poster.png
    25_anisacate_2024_poster.png
```

## New Dependencies
```
matplotlib>=3.7.0    # already available via [mp4] extra; ensure version supports FancyBboxPatch
pandas>=2.0.0
```

Note: `calplot` library exists but requires a pandas Series with DatetimeIndex — we'll use custom matplotlib for full design control.

## Data Requirements
- ERA5-Land: t2m and tp downloaded for all dates (currently config downloads both)
- ERA5 is downloaded daily-aligned to Sentinel dates by default; for a full calendar we need ERA5 for ALL days in the year, not just Sentinel dates
- **Action needed**: Modify `bin/download.py` to support `--era5-daily` flag that downloads ERA5 for all days in the range, not just Sentinel dates
- Alternatively: download ERA5 daily with a separate cron job independent of Sentinel
- ~365 ERA5 dirs × ~5 MB = ~1.8 GB for one year of daily ERA5

## Implementation Steps

### Phase 1: Daily ERA5 download (0.5 days)
1. Modify `era5land.py:ERA5LandIngestor.get()` to support downloading all days (not just Sentinel dates) when `sentinel_dates=None`
2. Add `--era5-daily` flag to `bin/download.py`
3. Download 1 year of daily ERA5 to test

### Phase 2: ERA5 time series extraction (0.5 days)
1. Implement `satview/era5_timeseries.py:daily_era5_means()`
2. Test: verify daily mean temperature looks sensible for Cordoba (hot summer Jan/Feb, cool winter Jun/Jul)
3. Implement `era5_anomaly_baseline()` for per-DOY z-score

### Phase 3: Calendar renderer (1 day)
1. Implement `render_calendar()` with GitHub-style grid
2. Test with temperature data: summer days should be red/orange, mild days light
3. Support missing days (ERA5 not downloaded): show gray cell
4. Add month labels and color legend

### Phase 4: Poster layout (0.5 days)
1. Implement `render_annual_poster()` stacking 4 calendar rows
2. Add header with year + location, footer with data sources
3. Export at 300 DPI for A2 print

### Phase 5: Automation (0.25 days)
1. Add `--all-years` batch mode
2. Set up cron for Jan 1 annual poster generation

## Testing Strategy
1. Known anomaly test: 2022 was a severe drought year in Cordoba — temperature calendar should show many red cells in summer; precip calendar should show many low-precip (white) cells
2. Verify Jan 1 = top-left and Dec 31 = bottom-right of the grid
3. NDVI calendar: green cells should cluster in Oct-Dec (southern hemisphere spring green-up)
4. Leap year test: 2024 has 366 days — verify Feb 29 renders correctly
5. Visual check: compare temperature calendar with known heatwave periods from news records

## Follow-up / Enhancements
- **Animated poster**: Cells "fill in" one day at a time, rendered as MP4
- **Interactive HTML**: D3.js calendar heatmap with hover tooltips showing actual values
- **Event annotations**: Auto-label extreme events (e.g., 42°C on Jan 3 = "Heatwave")
- **Comparative year view**: Two calendars side-by-side (current year vs. historical average year)
- **Print shop integration**: Auto-upload generated poster to a print service API
- **ERA5 variable explorer**: Swap between all 33 available ERA5 variables via CLI flag

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: Daily ERA5 download | 4 hours |
| Phase 2: ERA5 time series | 4 hours |
| Phase 3: Calendar renderer | 1 day |
| Phase 4: Poster layout | 4 hours |
| Phase 5: Automation | 2 hours |
| **Total** | **~3.5 days** |
