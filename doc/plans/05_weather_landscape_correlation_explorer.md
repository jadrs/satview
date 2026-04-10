# Plan: Weather × Landscape Correlation Explorer

## Overview
An interactive scrubber showing side-by-side synchronized panels: (a) Sentinel-2 true-color, (b) ERA5-Land temperature heatmap, (c) ERA5 precipitation, (d) NDVI anomaly. Slide through time to watch a heatwave or drought event propagate from weather signal into visible landscape browning. Educational and analytically powerful.

## Architecture

```
data/cache/{loc}/sentinel_2/    existing S2 GeoTIFFs
data/cache/{loc}/era5_land/     existing ERA5 GeoTIFFs
    └── satview/indices.py      NDVI computation
          └── satview/baseline.py  seasonal anomaly baseline
                └── bin/explorer_data.py  pre-render all panels as PNG
                      └── data/explorer/{loc}/
                            └── web/explorer.py  Streamlit app
```

## Existing Code to Reuse
- `animate.py:find_products()` — discover S2 products by date
- `animate.py:read_bands()` — read RGB / NDVI bands
- `animate.py:raster_to_frame()` — render raster → 8-bit PIL Image
- `overlays.py:overlay_temperature()` — temperature heatmap rendering
- `overlays.py:read_era5_raster()` — spatial alignment of ERA5 to S2 extent
- `overlays.py:_build_temperature_lut()` — temperature colormap
- `utils.py:p_normalize()` — percentile normalization
- `satview/indices.py` (plan #2) — `ndvi()`, `compute_spatial_mean()`
- `satview/baseline.py` (plan #4) — `ndvi_anomaly()`

## Design Decisions
**Streamlit** is chosen over Panel for:
- Simpler state management via `st.session_state`
- Better support for date sliders and image display
- Faster iteration during development
- No reactive graph complexity

**Pre-rendered panels**: Rather than computing on-the-fly in the browser, all panels are pre-rendered as PNG files by `bin/explorer_data.py`. The Streamlit app just loads and displays them. This keeps the app fast and avoids blocking the server on rasterio operations.

## New Code Required

### `bin/explorer_data.py`
Pre-render all panels for all available dates:

```
CLI args:
  --loc          location id
  --date-start   YYYYMMDD
  --date-end     YYYYMMDD
  --min-clear    SCL clear fraction threshold (default: 0.70)
  --config

For each S2 date with a matching ERA5-Land product:
  1. Render true-color panel: read B04, B03, B02 → p_normalize → PNG
  2. Render ERA5 temperature panel: read t2m → temperature colormap → PNG
  3. Render ERA5 precipitation panel: read tp → blue colormap → PNG
  4. Render NDVI anomaly panel: compute NDVI → compare to baseline → RdYlGn colormap → PNG
  5. Save metadata JSON: {date, ndvi_mean, temp_mean, precip_total, ndvi_anomaly_z}

Output structure:
  data/explorer/{loc}/
    {YYYYMMDD}/
      true_color.png      (same spatial extent, 800×800 px)
      temperature.png
      precipitation.png
      ndvi_anomaly.png
    index.json            [{date, ndvi_mean, temp_mean, precip_total, anomaly_z}, ...]
```

### `web/explorer.py`
Streamlit app:

```python
import streamlit as st
from pathlib import Path
import json
from PIL import Image

# Load index
index = json.load(open("data/explorer/{loc}/index.json"))
dates = [e["date"] for e in index]

st.title("Weather × Landscape Correlation Explorer")
st.caption("Valle de Paravachasca, Córdoba, Argentina")

# Date slider
selected_idx = st.slider("Date", 0, len(dates)-1, len(dates)-1,
                          format="YYYY-MM-DD",
                          key="date_slider")
selected_date = dates[selected_idx]
meta = index[selected_idx]

# Metrics row
col1, col2, col3, col4 = st.columns(4)
col1.metric("NDVI", f"{meta['ndvi_mean']:.3f}", f"{meta['anomaly_z']:+.2f} σ")
col2.metric("Temperature", f"{meta['temp_mean']:.1f}°C")
col3.metric("Precipitation", f"{meta['precip_total']:.1f} mm")
col4.metric("Data age", f"{meta['days_stale']} days")

# Four-panel image grid
base = Path(f"data/explorer/{loc}/{selected_date}")
panels = {
    "True Color": base / "true_color.png",
    "Temperature (ERA5)": base / "temperature.png",
    "Precipitation (ERA5)": base / "precipitation.png",
    "NDVI Anomaly": base / "ndvi_anomaly.png",
}
cols = st.columns(4)
for col, (label, path) in zip(cols, panels.items()):
    col.image(str(path), caption=label, use_column_width=True)

# Time series chart (Chart.js via st.components or st.line_chart)
st.subheader("Time Series")
df = pd.DataFrame(index)
df["date"] = pd.to_datetime(df["date"])
st.line_chart(df.set_index("date")[["ndvi_mean", "temp_mean"]])
```

### Panel rendering details

**Temperature panel** (reusing `overlays.py`):
```python
# Read t2m, normalize to vmin/vmax (auto-range from all dates)
# Apply _build_temperature_lut() colormap
# No base image — pure temperature heatmap
# Same resolution as true-color panel (resample to 800×800)
```

**Precipitation panel** (new):
```python
# Read tp (total precipitation in mm/day)
# Colormap: white (0 mm) → light blue → dark blue (>50 mm)
# Normalize to [0, max_precip_across_all_dates]
```

**NDVI anomaly panel** (new):
```python
# Compute per-pixel NDVI → subtract baseline mean → divide by std
# Colormap: RdYlGn (-3σ=red, 0=yellow, +3σ=green)
# Clip to [-3, +3] Z-score range
```

## File Structure
```
satview/
  indices.py          # (from plan #2)
  baseline.py         # (from plan #4)
bin/
  explorer_data.py    # new: pre-render all panels
web/
  explorer.py         # new: Streamlit app
data/
  explorer/
    25_anisacate_cordoba/
      index.json
      YYYYMMDD/
        true_color.png
        temperature.png
        precipitation.png
        ndvi_anomaly.png
```

## New Dependencies
```
streamlit>=1.28.0
pandas>=2.0.0
```

## Data Requirements
- All S2 products with ERA5 date matches (download pipeline handles alignment already)
- Pre-rendering: ~350 dates × 4 panels × 800px PNG ≈ ~280 MB
- Runtime: ~5 min to pre-render all panels from existing GeoTIFFs

## Implementation Steps

### Phase 1: Panel renderers (1 day)
1. Implement `_render_true_color(product_dir) -> PIL.Image`
2. Implement `_render_temperature(era5_dir, target_size, sentinel_path) -> PIL.Image`
   - Reuse `overlays.py:read_era5_raster()` for reprojection
   - Apply temperature LUT from `overlays.py:_build_temperature_lut()`
3. Implement `_render_precipitation(era5_dir, target_size) -> PIL.Image`
4. Implement `_render_ndvi_anomaly(product_dir, baseline_df) -> PIL.Image`

### Phase 2: Pre-render script (0.5 days)
1. Write `bin/explorer_data.py` iterating all dates, calling 4 renderers, saving PNGs + index.json
2. Run on test subset (3 months) and verify output

### Phase 3: Streamlit app (1 day)
1. Build basic Streamlit app with date slider and 4-panel image display
2. Add metrics row (NDVI anomaly Z, temp, precip)
3. Add time series line chart at bottom
4. Style with custom CSS (dark theme)

### Phase 4: Correlation highlighting (0.5 days)
1. Add "key events" annotations on the time series (2020 fire, known drought periods)
2. Add "sync scroll" — clicking on a spike in the chart jumps the slider to that date

## Testing Strategy
1. Verify panel spatial alignment: all 4 panels should show the same AOI at the same scale
2. Verify temporal alignment: temperature panel date should match S2 acquisition date
3. Drag slider across known drought period (Jan-Feb 2020) — NDVI should go brown
4. Drag slider to post-fire period (Oct 2020) — burn scar should be visible in true-color
5. Verify precipitation panel shows blue signal during winter wet periods

## Follow-up / Enhancements
- **Video export**: Export the 4-panel sequence as MP4 (using existing animate.py infrastructure)
- **Correlation scatter plot**: Click two dates to compare; show scatter plot of pixel-wise NDVI vs. temperature
- **Sentinel-1 SAR panel**: Add 5th panel showing VV backscatter (soil moisture proxy)
- **Mobile layout**: 2×2 grid instead of 1×4 for small screens
- **Share link**: URL encodes selected date so a specific "moment" can be shared
- **Weather event detection**: Auto-annotate extreme heat events (ERA5 temp > 40°C) on the timeline

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: Panel renderers | 1 day |
| Phase 2: Pre-render script | 4 hours |
| Phase 3: Streamlit app | 1 day |
| Phase 4: Annotations | 4 hours |
| **Total** | **~3.5 days** |
