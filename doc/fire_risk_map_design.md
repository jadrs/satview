# Fire Risk Indicator Map — Design and Implementation Guide
# Sierras de Córdoba (and generalizable to any satview location)

**Status**: Design document
**Scope**: Multi-source composite fire risk index at 10 m spatial resolution, updated at Sentinel revisit cadence (~5 days), integrating Sentinel-1 SAR, Sentinel-2 multispectral, and ERA5-Land meteorological rasters as produced by the satview ingestor pipeline.

---

## 1. Purpose and framing

A fire risk indicator map answers: *at each 10 m pixel, on a given date, how likely is that pixel to ignite and sustain fire if an ignition source is present?* This is distinct from:

- **Active fire detection** (is fire burning now? — addressed by FIRMS/Sentinel-2 SWIR anomalies)
- **Burn severity mapping** (how severely did a past fire burn? — dNBR post-event)
- **Fire spread modeling** (given ignition at point X, where will fire go? — physics-based spread models)

The risk map is a *pre-ignition situational awareness product*. Its primary operational use is resource pre-positioning (where to stage suppression units), preventive patrol routing, and public alert issuance before fire season peaks. Its scientific use is attributing ignition probability to specific environmental drivers across time.

The Sierras de Córdoba are the primary target because: (a) all six fire ideas in the application ideas document converge here, (b) the fire regime is well-documented and provides validation data, (c) the satview location `25_anisacate_cordoba` already has defined geometry and CRS. The design is location-agnostic and applies to any area with downloaded Sentinel and ERA5-Land products.

### 1.1 Design constraints from the satview architecture

- All inputs must be available as GeoTIFFs in `data/cache/{location}/` reprojected to the location CRS and cropped to the AOI
- The ERA5-Land ingestor delivers one raster per variable per date, co-registered with Sentinel products
- Sentinel-2 revisit is ~5 days; ERA5-Land is daily; Sentinel-1 is ~6 days. The risk map is computed on each Sentinel-2 acquisition date, with ERA5-Land interpolated to the same date
- The output is a single-band float32 GeoTIFF (`fire_risk_YYYYMMDD.tif`, values 0–1) plus optional classified version (Low / Moderate / High / Extreme as uint8)
- All intermediate rasters are float32, nodata = -9999.0, consistent with existing ERA5-Land output conventions

---

## 2. Physical basis: what makes a pixel fire-prone

Fire ignition and spread require the simultaneous coincidence of three necessary conditions (the "fire triangle" in landscape ecology terms):

1. **Ignition source**: a spark, flame, or enough heat to bring fuel above its ignition temperature (~250–350 °C for dry cellulose). Sources include lightning, human activity (roads, buildings), and escaping burns.
2. **Available fuel**: sufficient dry organic matter above ground (fine fuels: grass, leaf litter, dry shrub twigs <6 mm diameter carry initial fire spread; heavy fuels: branches and trunks sustain it).
3. **Fire weather**: atmospheric conditions that desiccate fuel, accelerate spread, and inhibit self-extinguishment — primarily low relative humidity, high temperature, and wind.

In the Sierras de Córdoba, the ignition source is nearly always present (human density at WUI, road network, lightning in summer). The operational constraint is therefore the joint state of fuel availability (controlled by phenology, drought history, and time since last fire) and fire weather (controlled by synoptic atmospheric patterns). A risk map must capture both.

### 2.1 Component hierarchy

The composite risk index R is decomposed into four separable components:

```
R = f(W, M, L, I)
```

Where:
- **W** — Weather danger: the atmospheric forcing that drives desiccation and spread potential (ERA5-Land)
- **M** — Fuel moisture anomaly: current vegetation water content relative to the historical phenological baseline (Sentinel-2, cross-calibrated with ERA5-Land soil moisture)
- **L** — Fuel load: the accumulated combustible biomass, which depends on time since last fire, vegetation type, and recovery trajectory (Sentinel-2 multi-year time series)
- **I** — Ignition exposure: proximity to human infrastructure and land use patterns that determine the probability of an ignition source being present (static GIS layer, updated annually from Sentinel-2 change detection)

These four components operate at different temporal scales: W changes daily, M changes weekly, L changes over seasons to years, and I changes over years to decades. The update cadence of the composite map is governed by the fastest-changing component with spatial detail — in practice, Sentinel-2 acquisition dates (~5 days) for M, with W interpolated from daily ERA5-Land.

---

## 3. Component layer definitions

### 3.1 Layer W — Weather danger index (ERA5-Land → FWI)

**Physical basis**: The Canadian Forest Fire Weather Index (FWI) is the internationally standard metric for fire weather danger. It uses four input variables observed at solar noon: temperature (°C), relative humidity (%), 10 m wind speed (km/h), and 24-hour cumulative precipitation (mm). It produces a chain of sub-codes (FFMC, DMC, DC, ISI, BUI) that eventually yield the FWI scalar. Crucially, the FWI is a *stateful* index: it carries moisture memory from previous days through exponential decay functions, meaning that a single day's inputs are insufficient — the calculation must be run continuously from an initialization date.

**Era5-Land inputs**: ERA5-Land provides all four FWI inputs directly:
- `t2m` — 2 m temperature (°C, converted on ingest)
- `relative_humidity` — derived from `t2m` and `d2m` via the Magnus formula (already computed by the ERA5-Land ingestor as `relative_humidity.tif`)
- `wind_speed` — derived from `u10`/`v10` (already computed as `wind_speed.tif`); convert m/s → km/h (× 3.6) before FWI input
- `tp` — total precipitation (mm, converted on ingest)

**Important**: ERA5-Land FWI is spatially distributed (9 km grid) but temporally continuous (daily). This is the critical advantage over point-based FWI from SPLIF stations — the spatial pattern across the Sierras is captured, including Zonda-prone ridges and sheltered valleys.

**FWI computation**:

The FWI system (Van Wagner 1987, *Forestry Technical Report 35*, Canadian Forestry Service) consists of six sequential calculations:

```
# Inputs at noon:
T  = t2m [°C]
H  = relative_humidity [%]
W  = wind_speed [km/h]     # ERA5-Land wind_speed.tif × 3.6
ro = tp [mm]               # ERA5-Land tp.tif

# Sub-codes (recur daily — must carry previous day's state):
FFMC_t = FFMC(FFMC_{t-1}, T, H, W, ro)   # Fine Fuel Moisture Code (0–101)
DMC_t  = DMC(DMC_{t-1}, T, H, ro, month)  # Duff Moisture Code (0–∞)
DC_t   = DC(DC_{t-1}, T, ro, month)       # Drought Code (0–∞)

# Spread and buildup:
ISI = ISI(FFMC_t, W)                       # Initial Spread Index
BUI = BUI(DMC_t, DC_t)                     # Build-up Index

# Combined fire danger:
FWI = FWI(ISI, BUI)                        # Fire Weather Index (0–∞, >50 = extreme)
```

The full formulas are given in Van Wagner (1987). A validated Python implementation exists in the `cffdrs` package (or can be reimplemented from the original paper; the equations are explicit and self-contained). The ERA5-Land daily time series provides the continuous input stream; initialization values (FFMC₀=85, DMC₀=6, DC₀=15 — standard Canadian defaults for spring startup) are applied at the start of the fire season (July 1 for the Sierras dry season) and the model runs forward from there.

**Output**: `fwi_YYYYMMDD.tif` — spatially distributed FWI at ERA5-Land 9 km resolution, resampled to 10 m for fusion using bilinear interpolation. Normalize to W = FWI / FWI_99pct (99th percentile of all FWI values in the historical ERA5-Land record for the location, computed once) → values 0–1, clipped at 1.

**Key parameters**:
| FWI value | Danger class | Operational meaning |
|---|---|---|
| < 5 | Low | Newly lit fires unlikely to spread |
| 5–17 | Moderate | Fire spread possible; initial attack feasible |
| 17–30 | High | Rapid spread; initial attack difficult |
| 30–50 | Very high | Extreme spread; suppression very difficult |
| > 50 | Extreme | Uncontrollable fire behavior likely |

---

### 3.2 Layer M — Fuel moisture anomaly (Sentinel-2)

**Physical basis**: Live Fuel Moisture Content (LFMC) is the water content of actively growing vegetation relative to its dry weight, expressed as a percentage. LFMC > 120% — typical during the growing season — inhibits ignition. Below ~80–100%, ignition becomes possible; below ~60%, explosive fire behavior occurs in fine fuels. The dominant control on LFMC in the Sierras' native scrub (*Lithraea*, *Celtis*, native grasses) is the antecedent soil moisture deficit accumulated over weeks to months.

Sentinel-2 does not measure LFMC directly, but several spectral indices are empirically correlated with it:

**Primary index — NDWI (Gao 1996)**:
```
NDWI = (B08 - B11) / (B08 + B11)
```
B08 (NIR, 842 nm) is sensitive to leaf internal structure; B11 (SWIR, 1610 nm) is sensitive to liquid water absorption. NDWI decreases as canopy water content decreases. Validated LFMC ↔ NDWI relationships for Mediterranean-type shrublands (which are ecologically analogous to the Bosque Serrano) show r² of 0.60–0.75 in calibration datasets (Yebra et al. 2013, *Remote Sensing of Environment*).

**Secondary index — NBR (Key & Benson 2006)**:
```
NBR = (B08 - B12) / (B08 + B12)
```
B12 (SWIR2, 2190 nm) is sensitive to both water content and exposed char/soil. NBR is the standard burn severity index and also an effective pre-fire fuel condition indicator. Very dry vegetation approaches the spectral signature of post-fire char; monitoring pre-fire NBR against the seasonal baseline detects this approach.

**Why raw indices are insufficient — the anomaly requirement**:

NDWI and NBR vary enormously across vegetation types, seasons, and topographic positions. A north-facing slope in August shows lower NDWI than a south-facing slope in the same image — not because it is drier in an anomalous sense, but because it is normally drier in that direction and season. Using raw NDWI as a risk indicator would systematically flag north-facing slopes as high-risk year-round.

The correct quantity is the *deviation from the pixel's own seasonal norm* — the z-score of the current observation relative to the distribution of same-season observations in the historical archive:

```
NDWI_z(pixel, date) = [NDWI(pixel, date) - μ_NDWI(pixel, DOY±21days)]
                       / σ_NDWI(pixel, DOY±21days)
```

Where `μ` and `σ` are computed from all cloud-free observations in the ±21-day window around the current day-of-year across all years in the archive. A z-score of −2.0 means the pixel is drier than 97.7% of same-season observations in the record.

The ±21-day window is a tradeoff: too narrow reduces sample size (5-day revisit × 9 years × ±21 days ≈ 75 observations in ideal conditions, reduced by cloud); too wide blurs the seasonal cycle, mixing observations from adjacent phenological phases. For the Sierras, ±21 days (±3 weeks) tracks within a single phenological phase (dry-season dormancy, spring green-up, or summer photosynthetic peak) without artificial mixing.

**Composite moisture layer**:
```
M = clip(−NDWI_z / 2.5, 0, 1) × 0.7 + clip(−NBR_z / 2.5, 0, 1) × 0.3
```
The sign is negated because negative z-scores (below-normal moisture) represent elevated risk. The 2.5 divisor maps z = −2.5 to M = 1.0 (extreme anomaly = maximum fuel moisture risk). Weights 0.7/0.3 reflect NDWI's stronger correlation with LFMC at the 1610 nm band vs. the 2190 nm band for shrubland species.

**Data requirements**: A minimum of 4–5 years of Sentinel-2 acquisitions per location to build a robust µ/σ estimate. With the archive starting in 2015/2017, this condition is satisfied for any Córdoba location.

**Cloud contamination handling**: Only SCL-valid pixels (classes 4, 5, 6 — vegetation, bare soil, water) enter the baseline statistics. The existing `quality.py:scl_clear_fraction()` function provides the machinery; extension to per-pixel SCL masking is straightforward.

**ERA5-Land cross-calibration**: At ERA5-Land pixel scale (9 km), the spatial mean of NDWI_z and ERA5-Land `swvl1` anomaly (also z-scored) should correlate. Low `swvl1` anomaly combined with low NDWI_z confirms the moisture deficit is real (drought-driven); if NDWI_z is anomalously low but `swvl1` is normal, the signal may reflect a phenological shift or senescence rather than genuine drought stress. A consistency check flag — `M_consistent` = 1 if both agree, 0 if they diverge — can be included as a metadata layer.

---

### 3.3 Layer L — Fuel load and accumulation age (Sentinel-2 time series)

**Physical basis**: After a fire, recovering vegetation accumulates fine fuel progressively. Native Bosque Serrano scrub in Córdoba reaches pre-fire fine fuel loads (6–10 t/ha) within approximately 5–7 years under normal rainfall, based on biomass recovery studies in analogous Mediterranean shrublands. The fuel accumulation curve is approximately:

```
Fuel_fraction(t) = 1 - exp(-t / τ)
```

Where `t` is years since last fire and `τ` ≈ 3.5 years (calibration parameter — to be estimated from Sierras field data or from the NDVI recovery rate in the Sentinel-2 archive itself). A pixel that burned 1 year ago has ~25% of its maximum fuel load; at 5 years it has ~76%; at 10 years it is essentially fully recharged.

Post-fire char and *Ligustrum* establishment complicate this picture. Areas invaded by *Ligustrum* may reach pre-fire NDVI values faster than native recovery (2–3 years) but accumulate higher LFMC-independent fuel loads (leaf litter from evergreen canopy, higher density of fine branches). A Ligustrum-colonized pixel at 4 years post-fire may have lower NDWI than a natively recovering pixel (NDWI difference of ~0.05–0.10 based on the seasonal phenological contrast described in Fire Idea 6) but higher fuel load. This complication is flagged in the limitations section.

**Burn history construction**:

From the Sentinel-2 archive, construct a burn history raster with two layers:
- `years_since_fire.tif`: integer, years since the last fire event at each pixel
- `burn_count.tif`: integer, total number of fire events since 2015

Fire event detection per pixel:
```python
# For each pixel, across the time-ordered archive:
# A burn is detected when dNBR at the pixel crosses a threshold:
dNBR = NBR_pre - NBR_post > 0.3   # Threshold: moderate severity (Key & Benson 2006)
# where NBR_pre = median NBR in the 90-day window before the potential fire date
#       NBR_post = NBR in the first cloud-free acquisition ≤ 30 days after
```

This operation is the most computationally intensive in the pipeline (requires comparing each acquisition to a rolling pre-fire baseline across the full archive). Process once for the full archive and cache the result; update incrementally as new acquisitions arrive.

**Fuel load index**:
```
L_age = 1 - exp(-years_since_fire / 3.5)   # 0 (just burned) → 1 (long unburned)
```

Fuel accumulation is further modulated by vegetation type. Assign vegetation type weights `L_veg` from a static fuel type classification (derived from the Sentinel-2 phenological signature: NDVI amplitude, winter NDVI, red-edge index):

| Vegetation type | `L_veg` weight |
|---|---|
| Native grassland (low, fine fuel) | 0.7 |
| Native Bosque Serrano shrub | 1.0 |
| *Ligustrum* monoculture | 1.3 |
| Agricultural / bare | 0.2 |
| Urban impervious | 0.0 |

The combined fuel load layer:
```
L = L_age × L_veg   (clipped to 0–1)
```

**Data requirements**: Full Sentinel-2 archive for the location (2015/2017–present). The burn history raster can be initialized using MODIS MCD64A1 (500 m, monthly, 2000–present) for pre-Sentinel fire events, which gives a longer baseline for computing `years_since_fire` (important for areas last burned in 2005–2014).

---

### 3.4 Layer I — Ignition exposure (static + annual update)

**Physical basis**: In the Sierras de Córdoba, >80% of fire ignitions are human-caused. Proximity to roads, buildings, and agricultural interfaces is the strongest spatial predictor of ignition probability. Field surveys of fire origins in analogous Argentine landscapes (SPLIF records and the Sentinel-2 back-projection method described in Fire Idea 1) consistently find that ignition probability decreases exponentially with distance from the nearest road or building, with the vast majority of ignitions occurring within 500 m of a road.

**Construction**:

```
d_road   = Euclidean distance to nearest OSM road segment (m)
d_build  = Euclidean distance to nearest Sentinel-2 or GHSL-derived building footprint (m)

I_road   = exp(-d_road / 500)     # scale = 500 m (half-life distance)
I_build  = exp(-d_build / 300)    # scale = 300 m (shorter range for buildings)

I = max(I_road, I_build)           # max because either source is sufficient
```

The distance scales (500 m for roads, 300 m for buildings) are based on published values for Mediterranean landscape fire ignition modeling (Rodrigues et al. 2014, *Forest Ecology and Management*) and should be recalibrated against SPLIF incident records once those are digitized.

**Update cadence**: I is updated annually using Sentinel-2-derived impervious cover change (new roads and buildings detected via NDVI decrease + SAR backscatter increase). The OSM layer provides the base road network; Sentinel-2 detects new unpaved tracks and building clusters that post-date OSM coverage.

**Note on lightning**: Lightning ignitions are spatially random at the landscape scale but temporally concentrated (afternoon convective storms, December–February). The ERA5-Land `cape` (convective available potential energy) and `tp` convective fraction can proxy lightning probability. However, since lightning is not detectable from the current satview ERA5-Land variable list without adding `cape`, this term is omitted from the first-generation index. It can be added as a separate layer when the ERA5-Land ingestor is extended to include convective variables.

---

### 3.5 Topographic modifiers (DEM-derived, static)

Topography affects fire behavior independent of the four primary components above. Two modifiers are incorporated:

**Slope (Φ_slope)**:
Fire spread rate increases exponentially with upslope gradient (Rothermel 1972). The modification factor:
```
Φ_slope = 1 + 0.3 × tan(slope_deg × π/180)   # additive multiplier to R
```
For the Sierras, slopes up to ~35° are common on Precambrian basement ridges; tan(35°) ≈ 0.70, giving Φ_slope ≈ 1.21 (21% increase in spread rate).

**Wind channeling / topographic exposure (Φ_topo)**:
Ridges and valleys locally accelerate or shelter wind relative to the ERA5-Land 9 km background. A Topographic Position Index (TPI) computed from the Copernicus GLO-30 DEM at 500 m search radius indicates exposure:
```
TPI = elevation_pixel - mean_elevation_500m_window
TPI > +30 m → exposed ridge → Φ_topo = 1.2
TPI within ±30 m → mid-slope → Φ_topo = 1.0
TPI < -30 m → sheltered valley → Φ_topo = 0.8
```

**Aspect correction (already embedded in M)**:
North-facing aspects (equatorward in the Southern Hemisphere) are intrinsically drier; south-facing aspects are more moist. This is captured by the pixel-level NDWI baseline in Layer M — north-facing pixels have a lower µ_NDWI baseline, so the same raw NDWI value produces a less extreme z-score there. No additional aspect factor is needed in the composite.

The topographic factors are combined into a single modifier:
```
Φ = Φ_slope × Φ_topo    (typically 0.8 – 1.4)
```

---

## 4. Composite index assembly

### 4.1 Multiplicative structure

The four component layers and the topographic modifier are combined as:

```
R_raw = W^α × M^β × L^γ × I^δ × Φ
```

Where α, β, γ, δ are exponent weights controlling the relative influence of each component. The multiplicative structure enforces the logical AND property: if any component is near zero (e.g., M ≈ 0 because vegetation is very moist, or L ≈ 0 because the area burned last month), the composite risk drops regardless of the other components. This is physically correct: no amount of fire weather danger will produce a significant fire in a recently burned or rain-saturated landscape.

**Default weights (initial calibration)**:

| Component | Exponent | Rationale |
|---|---|---|
| W (FWI) | α = 1.0 | Primary driver of fire behavior at sub-weekly timescales |
| M (moisture anomaly) | β = 1.2 | Highest physical importance: fuel moisture is the single strongest predictor of ignition success |
| L (fuel load) | γ = 0.8 | Important but smoother signal; modulates M and W rather than dominating independently |
| I (ignition proximity) | δ = 0.5 | Softer influence — reduces risk in truly isolated areas but does not dominate where other factors are extreme |

These weights should be calibrated against the historical fire record once burn perimeters from SPLIF (2018–present digital records) and MODIS FIRMS (2000–present) are assembled. Maximum likelihood estimation of α,β,γ,δ using logistic regression on fire occurrence vs. non-occurrence pixels is the standard approach.

**Normalization**:
```
R = clip(R_raw / R_raw_99pct, 0, 1)
```
Where `R_raw_99pct` is the 99th percentile of R_raw across all pixels and dates in the historical record. This ensures the output is bounded [0, 1] and that the classification thresholds below are consistently interpretable across seasons.

### 4.2 Classification scheme

For operational communication to SPLIF, the continuous 0–1 index is classified:

| R value | Class | Color | Operational meaning |
|---|---|---|---|
| 0.00 – 0.25 | Low | Green | No pre-positioning warranted |
| 0.25 – 0.50 | Moderate | Yellow | Heightened awareness; patrol at normal frequency |
| 0.50 – 0.70 | High | Orange | Pre-position initial attack; public alert consideration |
| 0.70 – 0.85 | Very High | Red | Pre-position regional resources; WUI evacuation readiness |
| 0.85 – 1.00 | Extreme | Dark red | Maximum resource pre-position; activate emergency protocols |

The thresholds (0.25, 0.50, 0.70, 0.85) are initially set at equal probability intervals, then adjusted once validation against historical events shows the actual distribution of R values during past fire events.

### 4.3 Output products per date

```
data/cache/{location}/fire_risk/
├── fire_risk_{YYYYMMDD}.tif         # float32, 0–1, 10 m resolution
├── fire_risk_class_{YYYYMMDD}.tif   # uint8, 1–5 = Low/Moderate/High/Very High/Extreme
├── components/
│   ├── W_{YYYYMMDD}.tif             # FWI normalized (0–1)
│   ├── M_{YYYYMMDD}.tif             # Fuel moisture anomaly (0–1)
│   ├── L_{YYYYMMDD}.tif             # Fuel load (0–1)
│   └── I.tif                        # Ignition exposure (0–1, static until annual update)
└── baselines/
    ├── ndwi_mean_DOY{ddd}.tif       # Seasonal mean NDWI by DOY window
    ├── ndwi_std_DOY{ddd}.tif        # Seasonal std NDWI by DOY window
    ├── nbr_mean_DOY{ddd}.tif
    ├── nbr_std_DOY{ddd}.tif
    ├── years_since_fire.tif          # Burn history layer
    └── burn_count.tif
```

---

## 5. Historical baseline construction

The baseline (µ and σ for Layer M, and the burn history for Layer L) must be computed once over the full archive before any per-date risk maps can be generated. This is the most data-intensive step and should be run as a separate preprocessing job.

### 5.1 Sentinel-2 seasonal baselines (Layer M)

**Algorithm**:
```
for each DOY window W = [doy-21, doy+21] in steps of 7 days:
    for each pixel (i, j):
        collect all cloud-free NDWI and NBR values at (i, j)
        where acquisition DOY falls within W
        compute mean and std
        write to ndwi_mean_DOY{W}.tif, ndwi_std_DOY{W}.tif, etc.
```

The DOY step of 7 days produces 52 baseline pairs per index per pixel. At 10 m resolution over a 100 km² AOI (Córdoba Sierras sub-scene), each raster is ~1000 × 1000 pixels = 4 MB. Total baseline storage for NDWI and NBR: 52 × 4 × 4 MB ≈ 800 MB. This is acceptable and should be precomputed once.

**Minimum sample requirement**: Do not compute µ/σ for pixels with fewer than 8 valid observations in the DOY window across all years. Mark such pixels as `nodata` in the baseline rasters (effectively excluding them from M computation). For the Córdoba Sierras, with ~5-day Sentinel-2 revisit and ~40% cloud cover in the relevant seasons, the 8-observation minimum is met at virtually all pixels by year 4 of the archive.

**Implementation note**: This computation can be parallelized by DOY window. Each window is independent. With rasterio reading full-archive stacks and numpy percentile operations, a single-machine computation over a 100 km² AOI should complete in under 2 hours.

### 5.2 Burn history construction (Layer L)

**Algorithm**:
```
Initialize: years_since_fire[pixel] = years_since_2000 (using MODIS MCD64A1 seed)
for each Sentinel-2 date in chronological order:
    compute NBR_current from B08, B12
    compute NBR_pre = rolling median of NBR over prior 90 days (cloud-free obs only)
    dNBR = NBR_pre - NBR_current
    burn_mask = (dNBR > 0.30) & (SCL valid)
    years_since_fire[burn_mask] = 0
    years_since_fire[~burn_mask] += Δdays / 365.0
    burn_count[burn_mask] += 1
```

The pre-fire baseline (90-day rolling median) handles seasonality: a pixel that normally has low summer NBR will not trigger false burn detections in summer; the relevant dNBR is measured against its own recent history. The threshold 0.30 corresponds to "low to moderate severity" in the Key & Benson classification and is appropriate for detecting fires that significantly reduce fuel load.

**Known false-positive sources**:
- Harvested cropland (abrupt NDVI/NBR decrease). Filter by land use: restrict burn detection to pixels classified as vegetation (SCL = 4 or 5) and outside agricultural zones (mask using MapBiomas Argentina).
- Clearing events (forest to bare soil). These are real vegetation removal events but not fire; they should NOT increment burn_count. Distinguish using Sentinel-1 SAR: a burning pixel shows no immediate SAR backscatter increase (fire removes vegetation), while a mechanical clearing shows continued high SAR during and after the event (soil disturbance, machinery).

### 5.3 ERA5-Land FWI initialization

Compute a continuous daily ERA5-Land FWI time series starting from July 1 of the first available year (or the start of the ERA5-Land download), using the standard spring startup values. Cache the daily FWI rasters for the full archive so that:
- Historical percentile (FWI_99pct) can be computed for normalization
- The last day's FFMC/DMC/DC state is available to initialize the next day's computation

---

## 6. Implementation roadmap

### 6.1 New modules required in satview

The existing satview architecture needs four new Python files:

#### `satview/indices.py`
Spectral index computation and FWI calculation.

```python
# Interface (not full implementation)

def ndwi(b08: np.ndarray, b11: np.ndarray, nodata: float = -9999.0) -> np.ndarray:
    """NDWI = (B08 - B11) / (B08 + B11). Returns nodata where either input is nodata."""

def nbr(b08: np.ndarray, b12: np.ndarray, nodata: float = -9999.0) -> np.ndarray:
    """NBR = (B08 - B12) / (B08 + B12)."""

def ndvi(b08: np.ndarray, b04: np.ndarray, nodata: float = -9999.0) -> np.ndarray:
    """NDVI = (B08 - B04) / (B08 + B04). Needed for fuel type classification."""

def fwi_daily(
    t2m: np.ndarray,          # °C, shape (H, W)
    rh: np.ndarray,           # %, shape (H, W)
    wind_kmh: np.ndarray,     # km/h, shape (H, W)
    rain_mm: np.ndarray,      # mm, shape (H, W)
    ffmc_prev: np.ndarray,    # previous day's FFMC, shape (H, W) or scalar
    dmc_prev: np.ndarray,     # previous day's DMC
    dc_prev: np.ndarray,      # previous day's DC
    month: int,               # 1–12 (needed for DMC/DC latitude correction)
) -> dict:
    """
    Compute one day of the Canadian FWI system over a raster grid.
    Returns dict with keys: ffmc, dmc, dc, isi, bui, fwi — all shape (H, W).
    Implements Van Wagner 1987 equations exactly.
    """
```

FWI formula reference: Van Wagner, C.E. (1987). "Development and structure of the Canadian forest fire weather index system." Forestry Technical Report 35. Canadian Forestry Service.

All operations are element-wise numpy; no spatial dependencies in the FWI calculation (each pixel is independent).

#### `satview/baseline.py`
Historical baseline construction and anomaly scoring.

```python
def build_seasonal_baseline(
    location: str,
    index: str,                 # "ndwi" or "nbr"
    archive_dir: str,           # path to S2 cache dir
    doy_half_window: int = 21,  # ±days around each DOY
    doy_step: int = 7,          # DOY stride for output files
    min_obs: int = 8,           # minimum valid observations per pixel
    out_dir: str = None,
) -> None:
    """
    Read all cloud-free index rasters from the archive, group by DOY window,
    compute per-pixel mean and std, write to out_dir as
    {index}_mean_DOY{ddd}.tif and {index}_std_DOY{ddd}.tif.
    Uses streaming (one DOY window at a time) to avoid loading full archive into RAM.
    """

def compute_zscore(
    index_tif: str,             # current-date index raster
    mean_tif: str,              # seasonal mean for this DOY window
    std_tif: str,               # seasonal std for this DOY window
    nodata: float = -9999.0,
) -> np.ndarray:
    """
    z = (x - mu) / (sigma + eps). Returns (H, W) float32 array.
    Pixels where sigma < 0.01 or either input is nodata return nodata.
    """

def build_burn_history(
    location: str,
    archive_dir: str,
    modis_seed_tif: str = None,  # optional pre-2015 burn date from MCD64A1
    dNBR_threshold: float = 0.30,
    land_mask_tif: str = None,   # 0=non-vegetation, 1=vegetation (from MapBiomas)
    out_dir: str = None,
) -> None:
    """
    Iterate chronologically through Sentinel-2 archive, compute rolling NBR
    pre-fire median, detect burn events, write years_since_fire.tif and
    burn_count.tif.
    """
```

#### `satview/fire_risk.py`
Composite risk map assembly.

```python
def compute_risk_map(
    location: str,
    date_str: str,              # YYYYMMDD
    sentinel2_dir: str,         # path to S2_{date} cache dir
    era5_dir: str,              # path to ERA5L_{date} cache dir
    baseline_dir: str,          # precomputed seasonal baselines
    burn_history_dir: str,      # years_since_fire.tif, burn_count.tif
    ignition_tif: str,          # I layer (static)
    dem_modifiers_tif: str,     # Phi_slope and Phi_topo (static)
    fwi_state: dict,            # {ffmc, dmc, dc} from previous day (mutable — updated in-place)
    weights: dict = None,       # alpha, beta, gamma, delta (defaults if None)
    out_dir: str = None,
) -> str:
    """
    Assemble the full composite R for one date. Updates fwi_state in-place
    so that the FWI memory is carried correctly across consecutive calls.
    Returns path to fire_risk_{date}.tif.
    """

def run_historical(
    location: str,
    date_start: str,
    date_end: str,
    config: dict,
) -> None:
    """
    Run compute_risk_map for all Sentinel-2 dates in the archive in
    chronological order, maintaining FWI state continuity.
    """
```

#### `bin/fire_risk.py`
CLI entry point.

```
python bin/fire_risk.py LOCATION [DATE_START] [DATE_END] [OPTIONS]

Options:
  --build-baselines         Run baseline construction before risk computation
  --historical              Run over full archive (default: latest available date only)
  --no-ignition-layer       Omit I layer (for exploratory analysis without OSM data)
  --weights W,M,L,I         Alpha,beta,gamma,delta exponents (comma-separated floats)
  --output-dir DIR          Override default output directory
  --config PATH             Config file
```

### 6.2 Static layers: one-time setup

Before computing any date's risk map, the following static/semi-static layers must be generated. These are computed once and cached indefinitely (updated annually):

**Step 1 — Topographic modifiers** (`Phi.tif`):
```
Input:  Copernicus GLO-30 DEM (download from AWS S3 copernicus-dem-30m or GEE)
Steps:  Reproject to location CRS (reproject_inplace already exists in utils.py)
        Compute slope_deg from DEM using GDAL DEMProcessing or scipy gradient
        Compute TPI at 500 m search radius (rolling mean of elevation)
        Compute Phi_slope = 1 + 0.3 × tan(slope_deg × π/180)
        Compute Phi_topo: TPI > 30 → 1.2; TPI < -30 → 0.8; else 1.0
        Output: Phi.tif (2 bands: Phi_slope, Phi_topo)
```

**Step 2 — Ignition exposure layer** (`I.tif`):
```
Input:  OSM road network (download from Geofabrik Argentina extract)
        GHSL GHS-BUILT-S 10 m (or Sentinel-2-derived impervious cover)
Steps:  Rasterize roads to line raster at 10 m
        Compute Euclidean distance transform (scipy.ndimage.distance_transform_edt)
        I_road = exp(-d_road / 500)
        Rasterize building footprints
        I_build = exp(-d_build / 300)
        I = max(I_road, I_build)
        Output: I.tif (float32, 0–1)
```

**Step 3 — Seasonal baselines** (computed from full Sentinel-2 archive):
```
Input:  All S2 products in data/cache/{location}/sentinel_2/
Calls:  baseline.build_seasonal_baseline(index="ndwi", ...)
        baseline.build_seasonal_baseline(index="nbr", ...)
Output: baselines/ndwi_mean_DOY{ddd}.tif  × 52
        baselines/ndwi_std_DOY{ddd}.tif   × 52
        baselines/nbr_mean_DOY{ddd}.tif   × 52
        baselines/nbr_std_DOY{ddd}.tif    × 52
```

**Step 4 — Burn history** (computed from full Sentinel-2 archive, seeded with MODIS MCD64A1):
```
Input:  MODIS MCD64A1 fire date rasters 2000–2015 (download from GEE or LPDAAC)
        All S2 products in data/cache/{location}/sentinel_2/
Calls:  baseline.build_burn_history(modis_seed_tif=...)
Output: baselines/years_since_fire.tif
        baselines/burn_count.tif
```

### 6.3 Per-date computation pipeline

Once static layers are ready, each new Sentinel-2 acquisition triggers:

```
1. Check that ERA5L_{date}/ exists (if not, run ERA5LandIngestor for that date)
2. Load B08.tif, B11.tif, B12.tif from S2_{date}/
3. Compute ndwi, nbr arrays using indices.ndwi(), indices.nbr()
4. Load seasonal baselines for the date's DOY window
5. Compute NDWI_z = baseline.compute_zscore(ndwi, mean_tif, std_tif)
6. Compute NBR_z = baseline.compute_zscore(nbr, mean_tif, std_tif)
7. M = clip(-NDWI_z / 2.5, 0, 1) × 0.7 + clip(-NBR_z / 2.5, 0, 1) × 0.3
8. Load wind_speed.tif, t2m.tif, relative_humidity.tif, tp.tif from ERA5L_{date}/
9. Compute fwi_output = indices.fwi_daily(t2m, rh, wind×3.6, tp, ffmc_prev, dmc_prev, dc_prev, month)
10. Update fwi_state ← fwi_output['ffmc'], ['dmc'], ['dc']
11. W = clip(fwi_output['fwi'] / FWI_99pct, 0, 1)   # FWI_99pct from historical record
12. Resample W from ERA5-Land 9 km to 10 m (bilinear)
13. Load years_since_fire.tif → L_age = 1 - exp(-yrs / 3.5)
14. Load fuel_type.tif → L_veg weights
15. L = L_age × L_veg
16. Load I.tif (ignition exposure, static)
17. Load Phi.tif → Phi = Phi_slope × Phi_topo
18. R_raw = W^1.0 × M^1.2 × L^0.8 × I^0.5 × Phi
19. R = clip(R_raw / R_raw_99pct, 0, 1)
20. Write fire_risk_{date}.tif, fire_risk_class_{date}.tif
21. Write component layers W, M, L to components/
```

Total compute time per date (estimated, single CPU, 100 km² AOI at 10 m = ~10M pixels): 5–15 seconds, dominated by rasterio I/O.

---

## 7. Validation strategy

### 7.1 Event-based validation

For each major fire event in the archive (2015, 2017, 2020, 2022 Sierras de Córdoba), compare the risk map from the last pre-fire Sentinel-2 acquisition to the FIRMS active fire detection points or the post-fire burn perimeter:

**Metric 1 — Area Under ROC Curve (AUC)**:
Treat fire occurrence (burned vs. unburned pixels within the eventual fire perimeter) as a binary label. The risk map R at the pre-fire date is the classifier score. AUC > 0.75 indicates the risk map correctly ranks the eventual fire area as higher-risk before the fire.

**Metric 2 — Extreme-class recall**:
Of all pixels that ultimately burned, what fraction were classified as High or Extreme (R > 0.50) in the last pre-fire map? A defensible operational threshold is 70% recall at a High-or-above classification.

**Metric 3 — False positive rate**:
Of all pixels classified as Extreme (R > 0.85), what fraction burned? This is the precision of the top class. Low precision at Extreme class indicates over-triggering, which degrades operational credibility.

### 7.2 Component-level validation

Each component layer should be independently validated before being incorporated into the composite:

| Component | Validation data | Validation method |
|---|---|---|
| W (FWI) | SPLIF/SMN historical FWI at point stations | Correlation of ERA5-Land FWI vs. station FWI on same date |
| M (moisture) | LFMC field samples from IMBIV/CONICET fire ecology plots | Regression of NDWI_z vs. LFMC at matched locations and dates |
| L (fuel load) | Post-fire biomass surveys; GEDI aboveground biomass product | Correlation of L_age × L_veg vs. independently estimated fuel load |
| I (ignition) | SPLIF incident records (fire origin coordinates, 2018–present) | Spatial ROC: do fire origins have higher I values than random landscape points? |

### 7.3 False positive / false negative diagnostics

For each misclassified event (missed fire OR false alarm), diagnose which component layer was responsible:
- Was W correctly elevated? (check ERA5-Land FWI against station records)
- Was M correctly low? (check NDWI_z — was there a cloud gap that prevented M from updating before the fire?)
- Was L correctly high? (check burn history — was the area actually recently burned in a way the algorithm missed?)

This structured diagnostics process allows targeted improvement of individual components rather than tuning composite weights blindly.

---

## 8. Operational deployment

### 8.1 Update schedule

| Event | Action |
|---|---|
| New Sentinel-2 acquisition available in CDSE | Trigger risk map update for that date within 2 hours of product availability (CDSE near-real-time latency is ~3 h for L2A) |
| New ERA5-Land data available | If corresponding Sentinel-2 product already cached, recompute FWI accumulation |
| Daily (even without Sentinel) | Compute FWI-only update using ERA5-Land, for dashboard purposes. No M update (M only updates with Sentinel) |
| Annual (each April, end of fire season) | Update burn history, update I layer from Sentinel-2 building/road change detection, recompute seasonal baselines to include the new year's observations |

### 8.2 Alert thresholds and communication

The risk map is a continuous product. Operationally useful alerts are triggered at the tile level (not pixel level) to avoid flooding the SPLIF dispatch system:

- **High alert area**: A contiguous zone of ≥100 ha where mean R > 0.70 in the current map and R increased by >0.15 since the previous map (3–5 days ago)
- **Watch area**: Any zone where R > 0.50, reported as a list of administrative units (municipio polygons) with area statistics

The classified raster can be published as a WMS endpoint (served via GeoServer or similar) that SPLIF can overlay on their existing GIS dispatch system.

### 8.3 Integration with download.py

The risk computation should be callable from `download.py` via a `--fire-risk` flag that runs the full risk pipeline after downloading:

```
python bin/download.py cordoba --mission sentinel_2 era5_land --fire-risk
```

This ensures that risk maps are always computed from the freshest available data and that the FWI state continuity is maintained across all downloads.

---

## 9. Limitations and known failure modes

### 9.1 Structural limitations

**Temporal resolution gap in M**: Sentinel-2 revisit is ~5 days at best, and cloud cover in the Sierras during fire season (July–October) can cause 10–20 day gaps. M is frozen between acquisitions; a sudden Zonda event that desiccates vegetation over 2–3 days is not captured in M until the next cloud-free Sentinel-2 image. Mitigation: use ERA5-Land `swvl1` as a short-term M surrogate between Sentinel-2 acquisitions, applying an exponential decay from the last NDWI_z value guided by the ERA5-Land water deficit trajectory.

**FWI spatial resolution mismatch**: ERA5-Land FWI at 9 km cannot resolve within-valley weather contrasts. During Zonda events, a ridge at 1500 m may have 20% lower RH than the valley floor 5 km away. The bilinear resampling of W from 9 km to 10 m does not create this structure — it smooths it. This is a fundamental constraint of ERA5-Land resolution, not addressable within the current architecture. AROME or WRF dynamically downscaled wind fields would be needed for sub-km accuracy.

**Ligustrum fuel load underestimation**: Sentinel-2 NDWI may be elevated in *Ligustrum*-invaded areas (evergreen high-canopy water content) even when the fine fuel load (leaf litter, grass understory) is high. The M layer will rate such areas as lower risk than their actual fuel state warrants. Mitigation: add a Ligustrum fraction raster (derived from winter NDVI phenological analysis, as described in Fire Idea 6) that locally increases L_veg to 1.3 for detected Ligustrum pixels, compensating for the M underestimate.

**No subcanopy fuel state**: Remote sensing indices measure canopy moisture, not the dead fine fuels (dry grass, leaf litter) under the canopy that carry initial fire spread. ERA5-Land `swvl1` (0–7 cm) provides a soil signal; neither source directly measures fine dead fuel moisture. This is a general limitation of the satellite fire danger approach and is not specific to the satview implementation.

### 9.2 Calibration uncertainty

**FWI spring startup**: The FWI memory persists from the previous fire season through winter. The standard spring startup values (FFMC₀=85, DMC₀=6, DC₀=15) are calibrated for Canadian boreal conditions; the Sierras de Córdoba are evergreen-Mediterranean with a different antecedent moisture state. Incorrect initialization affects FWI accuracy for the first 2–3 weeks of each season. Using the actual FWI values from the end of the preceding fire season (i.e., carrying the state over winter rather than resetting) is preferable if ERA5-Land data is available continuously.

**Exponent weight uncertainty**: The default weights (α=1.0, β=1.2, γ=0.8, δ=0.5) are based on domain knowledge, not statistical fitting. The available fire event record for the Sierras (2015–2024: roughly 8 major events with FIRMS/perimeter data) is too small for robust regression of four exponents. Weights should be treated as expert judgments until a longer validation record is available, and sensitivity analysis should quantify how composite R changes with ±50% perturbation in each weight.

**Ignition proximity scale**: The 500 m road half-life distance is derived from Mediterranean Spain; the Sierras may differ due to different ignition behavior (deliberate burns from ranching are spatially broader than roadside cigarettes). Recalibration against SPLIF records is essential once those are digitized.

### 9.3 What the map does not capture

- **Probability of ignition source being present**: I encodes proximity to infrastructure but not whether anyone is present. Weekend-effect (higher ignition probability on weekends when recreation is peak) and cattle-burning-season timing are not included.
- **Fire behavior**: The map indicates where ignition is more likely and where initial fire spread will be faster, but it does not simulate fire trajectories. Coupling to a spread model (FARSITE, Phoenix) would require the risk map as input, not replace it.
- **Secondary effects**: Smoke coverage, aircraft flight restrictions, suppression resource availability — none of these affect the risk map, but they affect the operational response to high-risk alerts.

---

## 10. Prioritized implementation sequence

Given satview's existing architecture, the following sequence delivers value incrementally:

### Phase 1 — ERA5-Land FWI only (1–2 weeks)
Implement `satview/indices.py:fwi_daily()` and `bin/fire_risk.py` running FWI-only maps (W component only) using already-downloaded ERA5-Land data. This immediately provides spatially distributed fire weather danger maps that are a direct improvement over point-based SPLIF station FWI.

**Output**: `W_{YYYYMMDD}.tif` — distributed FWI normalized to 0–1 for all locations with ERA5-Land downloaded.

### Phase 2 — Sentinel-2 moisture anomaly (3–5 weeks)
Implement `satview/baseline.py:build_seasonal_baseline()` and `compute_zscore()`. Run baseline construction over the full Sentinel-2 archive (one-time job). Add M computation to `fire_risk.py`.

**Output**: `W × M` composite, already capturing the two highest-information components.

### Phase 3 — Burn history and fuel load (3–4 weeks)
Implement `baseline.build_burn_history()`. Seed with MODIS MCD64A1. Add L computation and static Phi layer from Copernicus DEM.

**Output**: Full `W × M × L × Phi` risk map, excluding ignition proximity.

### Phase 4 — Ignition proximity and full composite (2–3 weeks)
Add OSM road network distance transform for I layer. Integrate all components.

**Output**: Full composite R. Run historical validation against 2020 Sierras fire event.

### Phase 5 — Calibration and validation (ongoing)
Calibrate weights against historical SPLIF/FIRMS fire record. Tune classification thresholds for operational use. Engage SPLIF for field validation feedback.

---

## 11. Data dependencies summary

| Data | Source | Download mechanism | What it feeds |
|---|---|---|---|
| Sentinel-2 B08, B11, B12, SCL | CDSE | Existing `Sentinel2Ingestor` | M layer, burn history |
| Sentinel-1 VV/VH | CDSE | Existing `Sentinel1Ingestor` | Burn detection disambiguation (SAR vs. optical) |
| ERA5-Land: t2m, d2m, wind_speed, tp, swvl1, pev | CDS | Existing `ERA5LandIngestor` | W layer (FWI), M cross-validation |
| Copernicus GLO-30 DEM | AWS S3 / GEE | One-time download | Phi (slope, TPI) |
| OSM Argentina road network | Geofabrik | One-time download | I layer |
| GHSL GHS-BUILT-S | JRC | One-time download | I layer |
| MODIS MCD64A1 burned area | NASA LPDAAC / GEE | One-time download (2000–2015) | Burn history seed |
| MapBiomas Argentina | GEE | One-time download | Land mask for burn detection |

All Sentinel and ERA5-Land downloads are handled by existing satview ingestors. The remaining items are one-time static downloads that do not require CDS or CDSE authentication.

---

## References

Van Wagner, C.E. (1987). *Development and structure of the Canadian forest fire weather index system*. Forestry Technical Report 35. Canadian Forestry Service, Ottawa.

Gao, B.-C. (1996). NDWI — A normalized difference water index for remote sensing of vegetation liquid water from space. *Remote Sensing of Environment*, 58(3), 257–266.

Key, C.H. & Benson, N.C. (2006). Landscape assessment: Ground measure of severity, the Composite Burn Index; and remote sensing of severity, the Normalized Burn Ratio. *FIREMON: Fire Effects Monitoring and Inventory System*, RMRS-GTR-164-CD: LA1–LA51.

Yebra, M., Dennison, P.E., Chuvieco, E., Riaño, D., Zylstra, P., Hunt, E.R., Danson, F.M., Qi, Y. & Jurdao, S. (2013). A global review of remote sensing of live fuel moisture content for fire danger assessment: Moving towards operational products. *Remote Sensing of Environment*, 136, 455–468.

Rodrigues, M., Jimenez, A. & de la Riva, J. (2016). Analysis of recent spatial–temporal evolution of human driving factors of wildfires in Spain. *Natural Hazards*, 84(3), 2049–2070.

Rothermel, R.C. (1972). *A mathematical model for predicting fire spread in wildland fuels*. USDA Forest Service Research Paper INT-115.

Vitolo, C., Di Giuseppe, F., Barnard, C., Coughlan, R., San-Miguel-Ayanz, J., Libertá, G. & Krzeminski, B. (2020). ERA5-based global meteorological wildfire danger maps. *Scientific Data*, 7(1), 216. [The ERA5-FWI global product described here is the direct methodological precedent for computing FWI from ERA5-Land variables as described in this document.]
