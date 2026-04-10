# Plan: Burn Scar Archaeology Map

## Overview
Stack every fire event in the Paravachasca valley from 2015-present as translucent colored layers on a single canvas — older burns in cool tones (blue/teal), recent burns in hot tones (orange/red). Creates a "geological strata" visual showing how fire repeatedly reshapes the same landscape over time. Detailed implementation is already partially designed in `doc/paravachasca_fire_history.md`.

## Architecture

```
Sentinel-2 archive (B08, B12 per date)
    └── satview/indices.py:nbr()          new: normalized burn ratio
          └── bin/burn_history.py          new: dNBR detection per event
                └── satview/burn_raster.py new: multi-layer fire history raster
                      └── bin/burn_map.py  new: visualization / export
```

## Existing Code to Reuse
- `animate.py:read_bands()` — reads B08, B12, B11 GeoTIFFs
- `animate.py:find_products()` — discovers product directories
- `quality.py:scl_clear_fraction()` — cloud quality gate
- `ingestor.py:_merge_and_crop()` — raster merge/reproject utilities
- `utils.py:p_normalize()` — for final rendering
- `satview/indices.py` (from plan #2) — `nbr()` function

## New Code Required

### `satview/indices.py` additions
(If not already created for plan #2)
```python
def nbr(b08, b12):
    """(B08 - B12) / (B08 + B12). High = healthy veg, low = bare/burnt."""

def dnbr(pre_nbr, post_nbr):
    """pre_nbr - post_nbr. Positive = burn. FIRE_THRESHOLD ≈ 0.27."""
```

### `bin/burn_history.py`
Fire detection pipeline following the design in `doc/paravachasca_fire_history.md`:

```
CLI args:
  --loc            location id (default: 26_paravachasca_cordoba)
  --date-start     YYYYMMDD
  --date-end       YYYYMMDD
  --threshold      dNBR threshold for burn detection (default: 0.27)
  --window-pre     days before event for pre-fire baseline (default: 90)
  --output-dir     where to save per-event burn masks
  --config

Algorithm:
For each candidate post-fire date (S2 product):
  1. Find pre-fire composite: median of products within window-pre days before
  2. Compute NBR for both pre and post (read B08, B12)
  3. dNBR = pre_NBR - post_NBR
  4. Binary burn mask: dNBR > threshold AND not cloud
  5. Filter false positives (see below)
  6. Save binary mask as {date}_burn_mask.tif
  7. Save dNBR raster as {date}_dnbr.tif

False positive filtering (from paravachasca_fire_history.md):
  - Phenological recovery check: re-run NBR 30 days later; if recovered, flag as crop harvest
  - SAR disambiguation: if VH backscatter also drops, confirm burn (not drought die-back)
```

### `satview/burn_raster.py`
Assemble multi-date burn masks into a 7-layer fire history GeoTIFF stack:

```python
LAYERS = [
    "burn_count",          # int: number of times burned
    "years_since_fire",    # float: fractional years since last burn
    "last_burn_date",      # int: YYYYMMDD of most recent burn
    "last_dnbr",           # float: dNBR severity of most recent burn
    "max_dnbr",            # float: highest dNBR across all burns
    "inter_fire_interval", # float: years between first and most recent burn
    "first_burn_date",     # int: YYYYMMDD of earliest detected burn
]

def build_fire_history(burn_masks: list[tuple[str, str]],  # (date, mask_path)
                       dnbr_rasters: list[tuple[str, str]],
                       output_path: str,
                       ref_tif: str) -> None:
    """Aggregate per-event masks into a 7-band fire history raster."""
```

### `bin/burn_map.py`
Visualization: one composite image showing burn history strata.

```
CLI args:
  --fire-history    path to 7-band fire history GeoTIFF
  --style           strata | severity | count | years_since (default: strata)
  --output          output PNG path
  --alpha           transparency of each layer (default: 0.6)
  --dpi             (default: 300)
  --annotate        add year labels to each burn event

Rendering modes:
  strata: color by last_burn_date using a cool-to-hot colormap
          older burns = blue/teal, recent burns = orange/red
          unburned = dark green background
  severity: color by max_dnbr, green=low, red=high severity
  count: color by burn_count, yellow=once, red=3+
  years_since: green (recently burned) to brown (long unburned)
```

## Colormap Design (strata mode)
```python
# Time-mapped colormap: year → hue
# 2015: deep blue (#1a4a8a)
# 2017: teal (#2a8a7a)
# 2019: olive (#8a8a2a)
# 2020: orange (#e08020)  ← catastrophic event
# 2022: red (#c02020)     ← re-burn event
# Unburned: dark green (#1a3a1a)
# Each layer rendered at 60% alpha, stacked chronologically (oldest first)
```

## File Structure
```
satview/
  indices.py              # new or extended from plan #2
  burn_raster.py          # new: multi-layer fire history assembly
bin/
  burn_history.py         # new: per-event dNBR detection
  burn_map.py             # new: visualization
data/
  burn_history/
    {loc}/
      {date}_burn_mask.tif
      {date}_dnbr.tif
      fire_history.tif     # 7-band output
      burn_map_strata.png
      burn_map_severity.png
```

## New Dependencies
- `pandas` — event list management
- `scipy.ndimage` — connected-component labeling for burn patch extraction (optional)
- `matplotlib` — colormaps and final rendering

## Data Requirements
- Full Sentinel-2 archive for `26_paravachasca_cordoba` from 2015-present
- At minimum need: B08.tif, B12.tif per date (B11.tif optional for NDWI confirmation)
- ~350 products × 2 bands × ~20 MB = ~14 GB processed data
- Identified fire events from `doc/paravachasca_fire_history.md`: 2015, 2017, 2018, 2019, 2020 (catastrophic), 2022
- MODIS MCD64A1 seed data for 2000-2014 pre-history (optional enhancement)

## Implementation Steps

### Phase 1: Core index computation (0.5 days)
1. Implement `nbr()` and `dnbr()` in `satview/indices.py`
2. Unit tests with synthetic data (known pre/post NBR → expected dNBR)

### Phase 2: Per-event burn detection (2 days)
1. Write `bin/burn_history.py` with the pre/post NBR algorithm
2. Process known fire year (e.g., 2020) as validation case
3. Compare against reference fire perimeters from SPLIF (if available) or visual inspection
4. Tune `--threshold` to minimize commission/omission errors
5. Add false-positive filtering (phenological recovery check)

### Phase 3: Fire history raster (1 day)
1. Implement `burn_raster.py:build_fire_history()`
2. Test on 2-3 detected events: verify `burn_count` increments correctly for re-burned pixels
3. Verify `years_since_fire` computation is correct in 2022 re-burn area

### Phase 4: Visualization (1 day)
1. Implement `bin/burn_map.py` strata mode renderer
2. Design colormap anchored to actual event years
3. Add burn year labels (optional `--annotate` flag)
4. Export at 300 DPI for print quality

### Phase 5: MODIS seed (optional, 1 week)
1. Download MODIS MCD64A1 monthly burn area product for 2000-2015
2. Resample from 500m to 10m (nearest neighbor, per design doc)
3. Initialize `first_burn_date` and `years_since_fire` from MODIS seed
4. Flag MODIS-seeded pixels with `modis_seed` uncertainty band

## Testing Strategy
1. **Synthetic test**: Create fake pre/post NBR arrays with known burn patches; verify dNBR threshold detects exactly those patches
2. **Historical event test**: The 2020 fire event was massive (>350,000 ha province-wide); run detection on Sept-Oct 2020 and verify large burn area detected in AOI
3. **False positive test**: Agricultural fields near Anisacate — verify crop harvest events don't get flagged as fire after phenological recovery check
4. **Stacking test**: Known re-burned pixel (2019 + 2022 in same location) should have `burn_count=2`
5. **Visual check**: Overlay on true-color composite — burnt areas should appear as dark/brown patches

## Follow-up / Enhancements
- **SAR gap fill**: Use Sentinel-1 VH backscatter change during smoke-obscured periods (Sep 7-14, 2020 case from design doc)
- **Ligustrum invasion mapping**: Track winter NDVI trajectory slope after fire events; >0.025 units/year = Ligustrum capture (from design doc)
- **Interactive web map**: Leaflet/MapboxGL showing each burn event as a separate toggleable layer
- **Fire weather context**: Overlay ERA5-Land FWI at the time of each detected fire event
- **Poster design**: Lay out burn strata map alongside NDVI time series, fire weather data, and species notes

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: Index computation | 0.5 day |
| Phase 2: Burn detection | 2 days |
| Phase 3: Fire history raster | 1 day |
| Phase 4: Visualization | 1 day |
| Phase 5: MODIS seed (optional) | 1 week |
| **Total MVP** | **~5 days** |
| **Total with MODIS** | **~2 weeks** |
