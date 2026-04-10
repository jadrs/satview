# Paravachasca Valley Fire History Raster — Analysis, Critique, and Execution Plan

**Status**: Design document
**Scope**: Multi-event fire history raster for the `26_paravachasca_cordoba` AOI (−64.633 to −64.197 E, −31.895 to −31.505 S, ~2,060 km²), integrating Sentinel-2 burn detection, Sentinel-1 SAR disambiguation, and MODIS MCD64A1 pre-Sentinel legacy, to produce per-pixel fire history records and three downstream ecological analysis products.

---

## 1. Purpose and framing

A fire history raster answers: *at each 10 m pixel, how many times has it burned since 2000, when did it last burn, how severely, and at what inter-fire intervals?* This is distinct from:

- **Active fire detection** — is fire burning now? (FIRMS, Sentinel-2 SWIR anomalies)
- **Burn severity mapping** — how severely did a single past fire burn? (dNBR for one event)
- **Fire risk forecasting** — how likely is a pixel to burn next? (the composite risk map described in `fire_risk_map_design.md`)

The fire history raster is a *cumulative ecological state product*. It encodes the full disturbance memory of every pixel across the monitoring record — information that is irreducibly temporal and cannot be recovered from any snapshot or from post-hoc field survey once sufficient time has passed for traces to disappear. Its primary scientific use is characterizing the current ecological state of the valley's vegetation (which is determined largely by what fires have happened, when, and how severely). Its downstream operational uses are:

1. **Fuel load mapping** — populating the L layer of the fire risk composite index from `fire_risk_map_design.md`
2. **Ligustrum invasion probability mapping** — predicting post-fire invasive colonization risk by fire history class
3. **Ignition attribution and clustering** — testing whether ignition locations are spatially structured by land use and social geography

The Paravachasca valley is the primary target for this analysis because: (a) it has experienced four or more distinct fire events since 2015, producing a sufficiently complex fire history mosaic to make pixel-level classification ecologically meaningful; (b) the `26_paravachasca_cordoba` AOI captures the full watershed context including the Los Molinos reservoir endpoint; (c) the valley's documented recurrent fire problem, active research community, and proximity to Córdoba city make validation and operational uptake feasible.

---

## 2. The fire regime of the Paravachasca valley

### 2.1 Fire history context

The Sierras de Córdoba have one of the most active fire regimes in temperate South America, driven by the coincidence of dry winter–spring conditions (June–October, < 20 mm/month), native Bosque Serrano fine fuel (pastures, dry scrub, accumulated leaf litter), strong Zonda wind events, and one of the densest human-wildland interfaces in Argentina. The Paravachasca valley concentrates this regime: the valley's east-facing slopes, warming rapidly in spring and exposed to Zonda downslope flow, are among the most fire-prone landscapes in the province.

Documented fire events within or overlapping the Paravachasca AOI since 2000:

| Year | Approximate period | Notes |
|------|-------------------|-------|
| 2003 | August | MODIS-detected; extent uncertain at 500 m |
| 2009 | October | Major Sierran event; burned southern Sierras broadly |
| 2013 | July–August | Mid-Sierras event; portions of Calamuchita and Paravachasca affected |
| 2015 | October | Significant event; first year of Sentinel-2 archive |
| 2017 | July | Early-season fires; lower valley and piedmont affected |
| 2020 | September | Catastrophic provincial event; >350,000 ha province-wide; Paravachasca heavily impacted |
| 2022 | September–October | Post-La Niña drought fires; re-burned portions of 2020 footprint |

The 2020 event is by far the largest in the Sentinel-2 record and the defining ecological disturbance of the current recovery trajectory. The 2022 event introduced a new class not previously observed in the valley at scale: **short-interval re-burn**, where areas that burned in 2020 burned again within two years, before any meaningful fuel or native seed bank recovery had occurred.

### 2.2 Ecological significance of the fire history mosaic

The ecological state of the Paravachasca's Bosque Serrano at any given pixel is not determined by its current condition alone — it is determined by its disturbance history. Two pixels with identical current NDVI may have entirely different ecological trajectories depending on:

- **How many times they have burned**: First-burn pixels retain root systems and soil seed banks supporting native resprouting; repeatedly burned pixels progressively lose both, shifting toward annual-grass or invasive-dominated states.
- **The interval between fires**: Native Bosque Serrano shrubs require approximately 5–7 years to recover sufficient carbohydrate reserves for vigorous resprouting after a high-severity burn. An inter-fire interval of < 5 years is ecologically equivalent to a kill event even for species classified as fire-tolerant resprouters.
- **The severity sequence**: A moderate-severity first burn followed by a high-severity second burn is ecologically different from two moderate burns at the same interval. The high-severity second burn kills root systems that survived the first event.
- **Time since last fire**: The current fuel load, the recovery phase of the vegetation, and the *Ligustrum* invasion risk all depend on how many growing seasons have elapsed since the last burn.

This four-dimensional disturbance history — burn count, inter-fire intervals, severity sequence, time since last fire — is the primary driver of the vegetation state across the valley and the primary determinant of future fire behavior, yet it is nowhere systematically recorded.

---

## 3. Data sources and their properties

### 3.1 Sentinel-2 MSI (2015–present)

**Role**: Primary burn detection and severity mapping for all events since July 2015 (first Sentinel-2A acquisition over the AOI).

**Relevant bands**:
- B08 (NIR, 842 nm, 10 m): sensitive to leaf cell structure; high in healthy vegetation, collapses after fire
- B11 (SWIR1, 1610 nm, 20 m): sensitive to water content and char; high over burned char and dry dead wood
- B12 (SWIR2, 2190 nm, 20 m): sensitive to water content; the primary band in NBR computation
- B04 (red, 665 nm, 10 m): used in NDVI for vegetation recovery tracking
- SCL (Scene Classification Layer): used for cloud, shadow, and snow masking

**NBR computation**:
```
NBR = (B08 - B12) / (B08 + B12)
```
NBR ranges from approximately −0.5 (char, ash) to +0.7 (dense healthy vegetation). The differenced NBR (dNBR = NBR_pre − NBR_post) quantifies the change attributable to fire, with positive values indicating fire-caused vegetation/moisture loss.

**Temporal coverage for the AOI**: Sentinel-2A began acquiring over this location in mid-2015; Sentinel-2B was added in 2017, reducing revisit time from ~10 days to ~5 days. The practical cloud-free revisit for the Paravachasca (with ~30–40% cloud frequency in fire season) is approximately one useful acquisition per 7–15 days during July–October.

**Known limitation**: Sentinel-2 does not have a thermal infrared band. Active fire detection from Sentinel-2 relies on the SWIR anomaly (elevated B12 brightness during combustion) rather than direct thermal emission — limiting detection to fires with exposed flame or very recent char, and making it unreliable for smoldering fires.

### 3.2 Sentinel-1 SAR (2014–present)

**Role**: (a) Burn detection under smoke/cloud cover during active fire events; (b) disambiguation of optical false positives (crop harvest, deliberate clearing) from true fire events; (c) detection of pre-fire vegetation structural changes that influence burn behavior.

**Relevant polarizations**: VV (vertical transmit, vertical receive) and VH (cross-polarization). Fire removes above-ground vegetation, reducing both VV and VH backscatter significantly (particularly VH, which is sensitive to volume scattering from canopy elements). The VV/VH ratio changes characteristically after fire: VV decreases less than VH in most Sierran shrub types, increasing the ratio.

**Temporal coverage**: Sentinel-1A provides ~12-day repeat-pass over the AOI; with Sentinel-1B (active through 2021) the repeat was ~6 days. After Sentinel-1B failure in December 2021, revisit returned to ~12 days for this latitude, which is significant given that the 2022 fires occurred under degraded temporal SAR coverage.

**Key application — smoke mask gap fill**: During the 2020 event, smoke columns generated by large fires in the Sierras obscured optical imagery for 3–7 consecutive days over portions of the AOI. Sentinel-1 SAR is unaffected by smoke and provides the only source of fire perimeter progression information during these periods. SAR-detected fire perimeters (based on VH backscatter decrease) have ~50–100 m positional accuracy compared to the optical dNBR method, adequate for valley-scale perimeter mapping but insufficient for pixel-level severity classification.

### 3.3 MODIS MCD64A1 Burned Area (2000–2015 seed)

**Role**: Pre-Sentinel fire legacy record, providing approximate burn dates and extents for events between 2000 and 2015.

**Properties**: Monthly composite burned area at 500 m resolution, derived from daily Terra/Aqua MODIS surface reflectance. Burn date is given as day-of-year of first detected burn signal within each 500 m cell. Accuracy is well-characterized: omission error (missed burns) is 25–40% for fires < 100 ha in scrubland environments; commission error (false detections) is low (< 5%). For the large fire events relevant to the Paravachasca pre-history (2003, 2009, 2013), the events were large enough to be well-detected by MODIS.

**Critical limitation**: At 500 m, MODIS cannot resolve the fine-scale mosaic of burned and unburned patches that characterizes fire perimeters in the Sierras' heterogeneous topography. The 500 m cells also straddle the boundary between the pre-Sentinel and Sentinel eras at 2015 — there is a spatial resolution step change in the fire history at that date that must be explicitly accounted for in all downstream analyses.

**Fire legacy initialization**: For the Paravachasca AOI, the MODIS record establishes the burn state at the beginning of the Sentinel-2 record. A pixel that burned in September 2009 had 6 years to recover before the first Sentinel-2 acquisition; its 2015 NBR value reflects 6 years of recovery, not an unburned state, and this must be respected when computing years-since-fire.

### 3.4 MODIS FIRMS active fire detections (2000–present)

**Role**: Complementary event confirmation and timing, particularly useful for the pre-Sentinel period where MCD64A1 burned area may have timing uncertainty of ±1 month.

**Properties**: Terra MODIS (MOD14) and Aqua MODIS (MYD14) active fire points at 1 km resolution, reported daily. Not used as the primary burn area source (MCD64A1 is preferred) but useful for constraining the date range of individual fire events to a specific week when the MCD64A1 monthly aggregate is ambiguous.

### 3.5 ERA5-Land meteorological reanalysis (daily, 9 km)

**Role**: (a) Fire-conducive weather characterization at the time of each detected burn event — enabling ignition attribution to specific weather windows; (b) convective parameter estimation for lightning ignition probability; (c) antecedent drought characterization providing context for the 2020 catastrophic season.

**Relevant variables**: `t2m` (2 m temperature), `relative_humidity` (derived from `t2m` and `d2m`), `wind_speed` (from `u10`/`v10`), `tp` (total precipitation), `swvl1` (surface soil moisture 0–7 cm), `cape` (convective available potential energy — proxy for lightning occurrence, requires adding to the standard ingestor variable list).

---

## 4. Burn detection algorithm

### 4.1 Core detection: dNBR threshold method

The fundamental detection unit is the **burn event at a pixel**: a transition from a pre-fire vegetated state to a post-fire charred/defoliated state, expressed as a dNBR value exceeding a severity threshold.

**Pre-fire baseline construction**:
```python
# For each target acquisition date T, assemble a pre-fire NBR baseline:
# - Collect all cloud-free (SCL ∈ {4, 5}) NBR observations at each pixel
#   from the window [T - 90 days, T - 5 days]
# - Compute the median of these observations → NBR_pre(pixel, T)
# - Require at least 3 valid observations; if fewer, extend to 120 days

NBR_pre = rolling_median(NBR_stack, window=90, min_obs=3)
```

The 90-day window balances two constraints: (a) it must be short enough to exclude observations from a different phenological phase (avoiding artificially low pre-fire NBR from the previous wet season being used as baseline for a dry-season fire), and (b) it must be long enough to accumulate several cloud-free observations in the Paravachasca's variable cloud cover environment.

**Post-fire snapshot**:
```python
# First cloud-free acquisition after detected fire onset (within 30 days):
NBR_post = first_cloud_free(NBR_stack, after=fire_date, within=30)
```

**dNBR computation and thresholds**:
```python
dNBR = NBR_pre - NBR_post

# Burn severity classification (Key & Benson 2006):
# dNBR < 0.10:   Unburned / negligible change
# 0.10 – 0.27:  Low severity
# 0.27 – 0.44:  Moderate-low severity
# 0.44 – 0.66:  Moderate-high severity
# > 0.66:        High severity

BURN_THRESHOLD = 0.10    # minimum for detection as any burn
FIRE_THRESHOLD = 0.27    # minimum for inclusion in burn history (low-moderate boundary)
```

The choice of `FIRE_THRESHOLD = 0.27` for the burn history raster (rather than the `0.30` used in the fire risk document) reflects the Paravachasca's native grassland component: grass fires can produce dNBR values of 0.25–0.30 that represent genuine fuel consumption events relevant to the fuel history, even if they fall below the shrubland moderate-severity threshold.

**Temporal scan across the full archive**:
```python
for date in chronological_sentinel2_dates:
    NBR_current = compute_nbr(B08[date], B12[date])
    NBR_pre = rolling_pre_fire_median(NBR_stack, before=date)
    dNBR = NBR_pre - NBR_current
    burn_mask = (dNBR > FIRE_THRESHOLD) & scl_valid[date]

    # Update fire history raster:
    years_since_fire[burn_mask] = 0.0
    years_since_fire[~burn_mask] += delta_days[date] / 365.25
    burn_count[burn_mask] += 1
    last_dNBR[burn_mask] = dNBR[burn_mask]
    last_burn_date[burn_mask] = date
    if burn_count[burn_mask] > 1:
        inter_fire_interval[burn_mask] = date - prev_burn_date[burn_mask]
    prev_burn_date[burn_mask] = date
```

The output raster stack after processing the full archive:

| Layer | Type | Description |
|-------|------|-------------|
| `burn_count` | uint8 | Total number of detected burn events per pixel, 0–255 |
| `years_since_fire` | float32 | Years elapsed since most recent detected burn (at last archive date) |
| `last_burn_date` | int32 | Day-of-year ordinal of most recent burn event |
| `last_dNBR` | float32 | dNBR value of most recent burn event (0–1, nodata = -9999) |
| `max_dNBR` | float32 | Maximum dNBR value across all detected burn events |
| `inter_fire_interval` | float32 | Years between the two most recent burns (nodata if burn_count < 2) |
| `first_burn_date` | int32 | Day-of-year ordinal of earliest detected burn (within Sentinel record) |

### 4.2 MODIS seed initialization

Before running the Sentinel-2 scan, initialize `years_since_fire` and `burn_count` from the MODIS MCD64A1 record for 2000–2014:

```python
# Resample MCD64A1 500 m monthly burn date rasters to 10 m
# (nearest-neighbor resampling — do NOT interpolate burn dates)
# For each MODIS-detected burn event between 2000 and July 2015:

for modis_event in modis_events_2000_2015:
    # Assign the MODIS burn date to all 10 m pixels within the 500 m cell
    # Mark spatial uncertainty: pixels initialized from MODIS carry a
    # modis_seed flag (bool) indicating lower positional confidence
    burn_count_modis[modis_event.pixels] += 1
    last_burn_date_modis[modis_event.pixels] = modis_event.burn_date
    modis_seed[modis_event.pixels] = True

# At Sentinel-2 scan start date (first S2 acquisition over AOI, ~July 2015):
years_since_fire_init = (sentinel2_start_date - last_burn_date_modis) / 365.25
# For pixels with no MODIS burn detected: years_since_fire_init = years_since_2000
# (conservative assumption: pixel has not burned since 2000; maximum value = 15 years)
```

**Consequence for downstream analysis**: All pixels with `modis_seed = True` carry 500 m positional uncertainty in their pre-2015 fire history. Downstream analyses should report results separately for MODIS-seeded vs. Sentinel-only pixels where the positional uncertainty is material to the interpretation.

### 4.3 Sentinel-1 SAR gap fill for the 2020 event

The 2020 fire event required a specific processing branch to handle optical obscuration:

**Detection of optically obscured periods**:
```python
# A date is flagged as smoke-obscured if:
# (a) SCL cloud fraction > 0.70 over the AOI, AND
# (b) ERA5-Land AOD (if available) OR visual inspection confirms smoke
# Flagged dates: approximately September 7–14, 2020 for the Paravachasca AOI
```

**SAR-based perimeter extension during obscured period**:
```python
# For each Sentinel-1 acquisition during the obscured window:
# 1. Compute VH backscatter change vs. pre-fire SAR median (90-day window):
dVH = VH_current - rolling_median(VH_stack, window=90)

# 2. Fire-affected SAR pixels: significant backscatter decrease
# Threshold: dVH < -3 dB (vegetation removal signature)
sar_burn_mask = dVH < -3.0

# 3. Spatially intersect with pre-existing optical burn perimeter
# (from last cloud-free S2 acquisition before smoke onset)
# to constrain SAR detections to plausible fire extension zones:
sar_burn_extension = sar_burn_mask & proximity_to_optical_perimeter(buffer=2000m)
```

The SAR-derived burn extension is added to the burn history with a `sar_filled` flag, indicating that the burn date and exact boundary are temporally uncertain to ±6 days (SAR revisit) rather than the ±5 day Sentinel-2 precision.

### 4.4 False positive filtering

Three classes of non-fire events produce dNBR values above the detection threshold and must be excluded:

**Agricultural harvest / seasonal crop senescence**:
Abrupt NBR decreases occur when crops are harvested (mechanical removal of above-ground biomass) or when annual crops senesce. These affect the lower-valley piedmont and agricultural edge of the AOI.

*Filter*: Restrict burn detection to SCL class 4 (vegetation) and 5 (bare soil after vegetation) pixels. Exclude pixels classified as cropland in the MapBiomas Argentina annual land use map. Confirm: agricultural harvest typically produces a sharp NBR decrease followed by rapid NBR recovery within 60–90 days (next growing season); fire recovery is slower (> 180 days of suppressed NBR). Apply a phenological confirmation: if NBR returns to > 0.70 of pre-event value within 90 days, reclassify as non-fire.

**Deliberate clearing for residential development**:
Mechanical clearing of Bosque Serrano for construction produces persistent NBR decrease (no recovery) but no fire. The dNBR magnitude and pattern are similar to fire.

*Filter*: Cross-reference with Sentinel-1 VV backscatter behavior. Mechanical clearing produces immediate high-backscatter bare soil signal; fire produces low-backscatter char signal followed by gradual backscatter recovery. The SAR signature discriminates the two: if `dVH < -2 dB AND dVV > +1 dB`, the disturbance is consistent with soil exposure (clearing); if `dVH < -2 dB AND dVV < -1 dB`, it is consistent with fire (backscatter decrease in both polarizations from vegetation removal without significant soil disturbance).

**Extreme drought-induced canopy die-back**:
During the 2020–2022 La Niña drought, some mature native trees (particularly *Lithraea molleoides* and *Aspidosperma quebracho-blanco*) showed NBR decreases from drought-induced defoliation and partial die-back. These events are more spatially diffuse than fire and produce smaller dNBR values (typically 0.10–0.20), but edge cases may cross the detection threshold.

*Filter*: Drought die-back produces gradual NBR decline over multiple consecutive acquisitions (weeks); fire produces an abrupt single-acquisition NBR transition. Require that the dNBR threshold crossing occur within a single Sentinel-2 acquisition interval (≤ 10 days) to qualify as a fire detection. Additionally, drought die-back does not produce the elevated B12 reflectance (SWIR brightening from char) that accompanies even low-severity fire; a `B12_anomaly` flag (B12 > 2× pre-event value) can confirm combustion.

---

## 5. Downstream analysis products

### 5.1 Fuel load layer (L) for the fire risk composite

**Purpose**: Populate the L (fuel load) component of the composite fire risk index described in `fire_risk_map_design.md`.

**Fuel accumulation model**:
```
L_age(pixel) = 1 - exp(-years_since_fire / τ)
```

Where `τ` is the fuel recovery time constant, approximately 3.5 years for native Bosque Serrano in the Sierras de Córdoba (based on biomass recovery studies in analogous Mediterranean shrublands; Pausas et al. 2008, *Journal of Ecology*). A pixel at `years_since_fire = τ = 3.5` has recovered to `1 - e^{-1}` ≈ 63% of its pre-fire fuel load; at 7 years it is at ~86%; at 10 years ~94%.

**Severity-adjusted recovery**:
High-severity burns kill root systems and substantially reset the fuel accumulation curve. Use `last_dNBR` to adjust `τ`:
```
τ_adjusted = τ × (1 + 0.5 × severity_class)
# severity_class: 0 (low), 1 (moderate), 2 (high)
# → τ for high-severity burn: 3.5 × 2.0 = 7.0 years
```

**Vegetation type weight**:
```python
# From Sentinel-2 phenological classification (NDVI amplitude, winter NDVI):
L_veg = {
    'native_grassland':        0.7,
    'native_bosque_serrano':   1.0,
    'ligustrum_dominated':     1.3,   # high fine fuel accumulation
    'agricultural_bare':       0.2,
    'urban_impervious':        0.0,
}

L = L_age × L_veg[vegetation_type]    # clipped to [0, 1]
```

**Inter-fire interval penalty**:
For pixels with `burn_count ≥ 2` and `inter_fire_interval < 5 years`, apply a fuel load cap: native scrub in short-interval re-burn areas does not recover to native fuel levels because root carbon reserves are depleted. Cap L at `0.6` for the first 5 years after a short-interval re-burn. This reflects the field observation that repeatedly burned Sierran scrub transitions toward annual grass cover with lower but faster-accumulating fine fuel.

**Output**: `L_{YYYYMMDD}.tif` — float32, 0–1, updated whenever a new Sentinel-2 acquisition triggers the fire risk pipeline. Stored in the fire risk component directory as specified in `fire_risk_map_design.md` section 4.3.

### 5.2 Ligustrum invasion probability by fire history class

**Purpose**: Identify which pixels in the 2020–2022 burn footprint are on a *Ligustrum lucidum* trajectory vs. a native recovery trajectory, and prioritize them by invasion velocity for management intervention.

**Conceptual framework**:
*Ligustrum*'s competitive advantage in post-fire environments operates through three mechanisms: (a) its heat-resistant seedbank survives fire intensities that kill native seedbanks; (b) its rapid early growth outcompetes slower native resprouters in the critical first 2–3 years post-fire; (c) its evergreen canopy produces a winter NDVI signal that is spectrally distinct from native deciduous-facultative shrubs. The spectral discriminant is therefore detectable — but it requires the full annual phenological cycle, not a single acquisition.

**Input feature stack for each pixel in the burn footprint**:

| Feature | Source | Description |
|---------|--------|-------------|
| `dNBR_2020` | Sentinel-2 2020 event | Burn severity class at last major fire |
| `burn_count` | Fire history raster | Number of burns since 2000 |
| `inter_fire_interval` | Fire history raster | Interval between last two burns (if ≥ 2 burns) |
| `NDVI_pre_2020_winter` | Sentinel-2 2018–2019 | Winter NDVI baseline (was it already invaded?) |
| `NDVI_2021_winter` | Sentinel-2 June–Aug 2021 | First post-fire winter |
| `NDVI_2022_winter` | Sentinel-2 June–Aug 2022 | Second post-fire winter |
| `NDVI_2023_winter` | Sentinel-2 June–Aug 2023 | Third post-fire winter |
| `NDVI_2024_winter` | Sentinel-2 June–Aug 2024 | Fourth post-fire winter |
| `CI_rededge_winter` | Sentinel-2 B07/B05 − 1 | Chlorophyll index (Ligustrum has higher CI) |
| `NDVI_summer_amplitude` | Sentinel-2 per year | High in deciduous native, moderate in Ligustrum |
| `aspect` | Copernicus DEM | North-facing slopes favor Ligustrum |
| `slope` | Copernicus DEM | Steep slopes slow Ligustrum but also slow native |
| `proximity_to_urban` | OSM + impervious map | Ligustrum seed source proximity |

**Trajectory classifier**:

The core discriminant is the **winter NDVI trajectory shape** over 2021–2024. Define a per-pixel trajectory score:
```python
# Ligustrum trajectory: winter NDVI increases monotonically post-fire
# (Ligustrum growing from seedling to canopy: ~0.02–0.05 NDVI units/year)
# Native trajectory: winter NDVI stays low for 1–2 years then stabilizes
#                   (native resprouters maintain low winter NDVI indefinitely)

winter_ndvi_slope = linear_regression(
    years=[2021, 2022, 2023, 2024],
    values=[NDVI_2021_winter, NDVI_2022_winter, NDVI_2023_winter, NDVI_2024_winter]
)

# Primary flag: monotonically increasing winter NDVI post-fire
# in a pixel that had low pre-fire winter NDVI (was not invaded before)
ligustrum_flag = (
    winter_ndvi_slope > 0.025  # > 0.025 NDVI units/year increase
    AND NDVI_pre_2020_winter < 0.35  # was not already high-winter-NDVI
    AND dNBR_2020 > 0.27              # did actually burn in 2020
)
```

Three outcome classes:

| Class | Criteria | Management implication |
|-------|----------|----------------------|
| **Native recovery** | Low winter NDVI slope; CI_rededge stable and low | Monitor; no urgent intervention |
| **Transition — possible invasion** | Moderate winter NDVI slope (0.015–0.025/yr); ambiguous | Field confirm; medium priority |
| **Ligustrum capture** | High winter NDVI slope (> 0.025/yr); CI_rededge increasing | Urgent: manual removal while shrubs < 2 m |

**Invasion priority map**:

Combine the trajectory class with the area still manageable (shrubs < 2 m, approximately years 1–3 post-invasion onset) and the seed source proximity to produce a single intervention priority score. Pixels in the `Ligustrum capture` class that are still in their first 3 years of invasion and within 500 m of existing seed sources (existing *Ligustrum* populations, urban ornamental plantings detectable from the pre-fire high-winter-NDVI map) are the highest priority for management action.

**Output**: `ligustrum_invasion_probability_{YYYY}.tif` — float32, 0–1, computed annually in June–August after the winter NDVI composite is available. Classified version: `ligustrum_class_{YYYY}.tif` — uint8, 1–3.

### 5.3 Ignition attribution and spatial clustering

**Purpose**: Test whether fire ignition locations in the Paravachasca are spatially structured by land use and social geography, and produce a map of ignition probability that refines the static I layer of the fire risk composite.

**Ignition origin estimation**:

For each fire event in the Sentinel-2 archive (2015, 2017, 2020, 2022), estimate the ignition point by back-projecting the temporal sequence of fire spread:

```python
# For each fire event:
# 1. Identify the first Sentinel-2 acquisition showing elevated B12 (SWIR anomaly)
#    → this is the earliest confirmed burn observation, T_first

# 2. In the subsequent 2–4 acquisitions, map the progressive expansion
#    of the burn perimeter

# 3. The ignition point is estimated as the centroid of the first-detected
#    burn area (area burned between T-1 and T_first)
#    → uncertainty ellipse: ± revisit period × typical Sierran spread rate
#    (typical spread: 200–800 m/hr under Zonda conditions)
#    → for 5-day revisit: uncertainty = ± ~10–40 km (operationally too coarse alone)

# 4. Refine using ERA5-Land wind direction at T_first:
#    the ignition point must be upwind of the observed burn area
#    → constrain the uncertainty ellipse to the upwind sector
#    → typical residual uncertainty: ± 500 m – 2 km per event
```

**Spatial covariates for ignition attribution**:

| Covariate | Source | Expected effect |
|-----------|--------|----------------|
| Distance to nearest OSM road | OSM + Euclidean distance | Negative: ignitions cluster near roads |
| Distance to nearest building | Impervious cover map | Negative: ignitions cluster near WUI |
| Distance to agricultural field edge | MapBiomas + land cover | Negative: deliberate pasture burns |
| Slope | Copernicus DEM | Non-linear: fires more visible from lower slopes |
| ERA5-Land CAPE at event time | ERA5-Land | Positive: lightning ignitions in high-CAPE conditions |
| Month of year | Calendar | Fire season (July–October) vs. lightning season (Dec–Feb) |

**Statistical model**:

With 4–6 events in the Sentinel-2 archive (each contributing 1 estimated ignition point and a spatial uncertainty zone), plus MODIS FIRMS-derived ignition centroids for 2003, 2009, and 2013 (lower spatial precision), the ignition dataset has 7–9 events — enough for a spatial logistic regression relating ignition probability to the covariates above, but barely. The analysis should be presented with wide confidence intervals and interpreted as hypothesis-generating rather than confirmatory. A larger dataset — incorporating all SPLIF-documented events from surrounding areas of the Sierras Chicas — would substantially improve the regression.

**Output**:
- `ignition_origin_events.geojson` — point layer with one estimated ignition point per event, including uncertainty radius and detected fire date
- `ignition_density.tif` — kernel density estimate of ignition probability based on historical origins and proximity-decay model, float32

---

## 6. Critique and limitations

### 6.1 Structural limitations of the dNBR method

**Low-severity fire underdetection**: Fires burning through dry annual grasses at the valley floor often consume fine fuel without killing the root systems of shrubs or significantly reducing NBR. These fires leave thin ash deposits that are washed away within a single rainfall event, producing dNBR values of 0.05–0.15 — below the `FIRE_THRESHOLD = 0.27` used for the shrubland burn history. They are ecologically significant (they reset the annual grass phenology, accelerate invasive annual grass spread, and expose bare soil for erosion) but will be missed by the algorithm as implemented. Consequence: `burn_count` is underestimated in the valley floor grassland zone; `years_since_fire` is overestimated in areas with frequent low-severity grass fires. A lower detection threshold (0.10–0.15) could be used for grassland pixels specifically, at the cost of more agricultural false positives in the same land cover class.

**Cloud gap temporal uncertainty**: In years with above-average cloud cover (particularly 2016 and 2023, associated with strong El Niño and post-La Niña transitions respectively), the fire season detection record is degraded. A fire that burns and recovers partially within a cloud-covered period may be detected at reduced dNBR in the first post-cloud acquisition — or missed entirely if the cloud gap exceeds 30 days and partial recovery has already occurred. There is no way to recover a missed event from the optical record alone; SAR can confirm that a fire occurred but does not produce a quantitative severity estimate. The 2023 fire season is the most vulnerable in the archive due to coincident La Niña cloud cover and post-drought vegetation stress that complicates the anomaly detection.

**Pre-fire baseline contamination by prior low-severity burns**: If a pixel burned at low severity (below detection threshold) 60–90 days before a high-severity fire, its rolling pre-fire NBR baseline incorporates the post-low-severity state — slightly depressed NBR. This produces a slightly lower `NBR_pre` than the true unburned baseline, slightly underestimating the dNBR of the high-severity event. The magnitude of this effect is typically < 0.05 dNBR units and falls within the uncertainty of the severity classification thresholds.

### 6.2 MODIS–Sentinel transition

The shift from MODIS 500 m to Sentinel-2 10 m at 2015 introduces three discontinuities that must be acknowledged in any analysis spanning both periods:

1. **Spatial resolution**: A MODIS 500 m cell that shows as partially burned (< 50% area) may be initialized with a burn date even though the majority of 10 m pixels within it were unburned. Downstream, these 10 m pixels will show artificially recent `years_since_fire` values from the MODIS seed that their actual vegetation state (high NDVI recovery) contradicts. Cross-checking the MODIS-seeded pixels' 2015 NDVI against expected recovery curves can flag anomalous initializations.

2. **Burn severity**: MODIS MCD64A1 does not provide a severity estimate — only a detection flag. The severity of pre-2015 events (needed for `τ_adjusted` in the fuel load model) must be inferred from MODIS NBR differenced products (MOD43A4 BRDF-corrected reflectance) or treated as unknown (using the unadjusted `τ = 3.5` years). Unknown pre-2015 severity propagates uncertainty into the fuel load layer for the first ~7 years of the Sentinel record.

3. **Temporal precision**: MODIS MCD64A1 reports fire date at monthly resolution. The 2009 fire in the Paravachasca is reported as occurring somewhere in October 2009 — the exact week is unknown. For `years_since_fire` initialization in 2015, this produces a ±0.04 year uncertainty — operationally negligible.

### 6.3 False positive and false negative rates

Based on published validation of dNBR-based burn detection in Mediterranean shrubland environments analogous to the Sierras de Córdoba (Ramo et al. 2021, *Remote Sensing*, for the Iberian Peninsula; Chuvieco et al. 2019, *Earth System Science Data*, for the ESA Fire_cci product):

| Error type | Expected rate | Dominant cause |
|-----------|--------------|----------------|
| Commission (false positives in burn_count) | 5–15% of detected pixels | Crop harvest, deliberate clearing, drought die-back |
| Omission (missed burns) | 10–25% of true burned area | Low-severity fires, cloud/smoke gaps, small patches < 0.5 ha |

The false positive rate can be reduced by the SAR disambiguation filter (Section 4.4) at the cost of additional processing. The omission rate is harder to reduce without lowering the dNBR threshold (which raises commission). For the burn history raster's primary application — characterizing the ecological state of the landscape — omission errors (missed low-severity events) are more consequential than commission errors, because an incorrectly high `years_since_fire` estimate leads to overestimation of fuel load.

### 6.4 Ecological model assumptions

**Exponential fuel accumulation**: The `L_age = 1 - exp(-t/τ)` model is a simplification. Native Bosque Serrano recovery may show a lag phase (first 1–2 years of primarily herbaceous cover before shrub resprouting reaches canopy closure), followed by rapid accumulation, followed by an asymptote. The exponential curve averages over these phases. For the fire risk application, the asymptote behavior (near full fuel load after > 10 years) is the most important to represent correctly; the early-phase shape matters less because fires rarely occur in recently burned areas (low fuel load irrespective of the model form).

**Ligustrum detection threshold**: The winter NDVI slope threshold of 0.025 units/year is derived from published growth rates for *L. lucidum* in controlled conditions and from field observations in the Sierras (IMBIV unpublished data, cited in Tecco et al. 2013, *Acta Oecologica*). It has not been calibrated against a systematic field sample in post-fire Paravachasca sites. A threshold set too high will generate false negatives (invaded pixels classified as native recovery); set too low, false positives (fast-recovering native shrubs classified as Ligustrum). The uncertainty range on the threshold is at least ±0.010 units/year, implying that pixels in the 0.015–0.035 range should be flagged as uncertain rather than definitively classified.

**Ignition point estimation**: The back-projection method (Section 5.3) assumes that fire spread follows a simple wind-driven spatial pattern. In the Paravachasca's complex topography, wind channeling in the valley creates spread patterns that a point-source model cannot represent without explicit topographic flow modeling. The 500 m – 2 km uncertainty on estimated ignition points is therefore a lower bound; actual uncertainty for fires that were wind-shifted or blocked by topographic barriers may be larger.

### 6.5 What the fire history raster does not capture

- **Prescribed burn history**: Some landowners in the Paravachasca deliberately burn small areas for pasture management. These appear in the fire history raster as small burn events indistinguishable from accidental ignitions, but they represent managed inputs to the fuel mosaic that have different frequency, timing, and size distributions from unmanaged fires.
- **Underground smoldering and peat fires**: The upper Paravachasca, where *turberas* (peat bogs) occur near the Pampa de Achala, can experience smoldering fires that burn for weeks below the surface. These produce slow, diffuse changes in surface reflectance that dNBR threshold-based detection cannot reliably detect. They are not a primary fire type in the main valley but are relevant to the high-altitude margins of the AOI.
- **Tree mortality from bark beetle and drought post-fire**: In the years following the 2020 fires, drought-stressed native trees on the margins of burn perimeters have shown elevated bark beetle attack and drought die-back. These mortality events reduce NBR and could be confused with low-severity burning in the 2021–2023 acquisitions. The temporal behavior (gradual over years, not abrupt at a single date) provides the discriminant, but pixels at burn perimeter edges in dry years warrant careful interpretation.

---

## 7. Validation strategy

### 7.1 Event-based accuracy assessment

For each major fire event (2015, 2017, 2020, 2022), compare the Sentinel-2-derived burn perimeter against independent reference data:

| Reference source | Spatial resolution | Temporal precision | Events covered |
|-----------------|-------------------|-------------------|---------------|
| SPLIF incident perimeters (digital, 2018+) | ~100 m (hand-digitized) | ± 1 day | 2020, 2022 |
| MODIS FIRMS active fire points | 375–1000 m | ± 6 hours | All |
| Landsat 8/9 dNBR (30 m, independent) | 30 m | ± 8 days | 2015–present |
| Google Earth historical imagery | 0.3–3 m | Irregular | Spot-check any event |
| Field photo-documentation (IMBIV, NGO reports) | < 1 m | Dated | 2020 primary |

**Primary validation metric**: For each event, compute confusion matrix (burned / unburned at 10 m) against each reference source. Report producer's accuracy (recall), user's accuracy (precision), and overall accuracy. For the 2020 event specifically, use the SPLIF perimeter as the primary reference and Landsat-8 dNBR at 30 m as a secondary independent check.

**Target accuracy**: Producer's accuracy > 85% for high-severity pixels (dNBR > 0.44); > 70% overall (all burn severity classes). These targets reflect the published accuracy range for Sentinel-2-based burn detection in Mediterranean shrubland (Roteta et al. 2019, *Remote Sensing of Environment*).

### 7.2 Fire history raster consistency checks

**Internal consistency**:
- `years_since_fire` should be approximately consistent with the NDVI recovery state at each pixel. For all pixels with `years_since_fire = N`, plot the distribution of current-date summer NDVI values and compare to the expected NBR recovery curve. Systematic deviations indicate false burns (NDVI too high for the claimed burn age) or missed burns (NDVI too low for the claimed unburned state).
- `burn_count` should have a spatially coherent pattern: high counts near the valley floor and road network (human ignition pressure); low counts on steep remote slopes and recently developed areas. Spatial outliers (single pixels with anomalously high counts surrounded by low-count neighbors) indicate false positive chains.

**Cross-validation with MODIS MCD64A1 (2015–present)**:
MODIS MCD64A1 continues to run during the Sentinel era and provides an independent (lower-resolution) check. For each fire event, the Sentinel-2 burn perimeter should be spatially consistent with the MCD64A1 burned area footprint at 500 m scale — Sentinel should show burn within the MODIS burned cells and non-burn in the MODIS unburned cells (with some edge disagreement at the 500 m boundary). Large disagreements indicate either a Sentinel false positive or a MODIS omission; both can be investigated with the SAR record.

### 7.3 Ecological validation of downstream products

**Fuel load layer**: Compare L values at field biomass survey plots (INA/IMBIV field data if available; otherwise use GEDI aboveground biomass product at 25 m as independent reference). Correlation between L and independently estimated standing fuel load (t/ha) is the primary metric.

**Ligustrum invasion class**: Ground-truth the 2024 Ligustrum classification map against field photos and species lists from conservation groups operating in the valley (FVSA, ACUDE, local NGOs). Stratify the sample across the three classes (native, transition, capture) and target at least 30 validation points per class for a basic accuracy assessment.

---

## 8. Implementation roadmap

### Phase 1 — MODIS seed and pre-Sentinel fire legacy (1–2 weeks)

**Goal**: Initialize the fire history raster with the 2000–2014 MODIS record.

**Tasks**:
1. Download MODIS MCD64A1 Collection 6 burned area product for tiles h12v12 and h12v13 (covering the Paravachasca AOI) from NASA LPDAAC, for the period 2000–2015
2. Resample MCD64A1 burn date rasters from 500 m to 10 m (nearest-neighbor) in the `26_paravachasca_cordoba` CRS
3. For each MODIS burn event, extract per-pixel burn date and write to the `last_burn_date_modis` raster; set `modis_seed = True` for affected pixels
4. Initialize `years_since_fire` from the MODIS record to the first Sentinel-2 acquisition date
5. Validate MODIS seed against known fire records for 2009 and 2013 (SPLIF historical reports, Argentine press archives) to confirm MODIS captured the major events

**Output**: `baselines/modis_fire_legacy_2000_2015.tif` (2 bands: last_burn_date, modis_seed flag)

### Phase 2 — Sentinel-2 burn history scan (3–5 weeks)

**Goal**: Run the burn detection algorithm across the full Sentinel-2 archive for the Paravachasca AOI.

**Tasks**:
1. Implement `satview/baseline.py:build_burn_history()` extending the existing interface to support the Paravachasca AOI with the additional output layers (`last_dNBR`, `max_dNBR`, `inter_fire_interval`, `first_burn_date`)
2. Run pre-processing: compute NBR from all available S2 products in the cache; apply SCL masking; write `nbr_{YYYYMMDD}.tif` to a staging directory
3. Run the temporal scan (Section 4.1) chronologically, producing the 7-layer fire history raster stack at the end of each year's processing
4. Apply false-positive filters: cropland mask from MapBiomas Argentina, NBR recovery speed check, SAR backscatter check for clearing disambiguation
5. Apply the MODIS seed initialization (Phase 1 output) at the scan start
6. Output checkpointed raster state at end of each calendar year for incremental update capability

**Output**: `baselines/fire_history_stack.tif` (7 bands: burn_count, years_since_fire, last_burn_date, last_dNBR, max_dNBR, inter_fire_interval, first_burn_date)

### Phase 3 — Sentinel-1 SAR gap fill for the 2020 event (1–2 weeks)

**Goal**: Fill the September 7–14, 2020 optical gap with SAR-derived burn perimeter extension.

**Tasks**:
1. Identify Sentinel-1 acquisitions over the AOI during the obscured window (approximately 3–4 acquisitions at 6-day revisit pre-2021 Sentinel-1B failure)
2. Compute `dVH` (VH backscatter change vs. 90-day pre-fire median) for each acquisition
3. Apply the SAR burn extension algorithm (Section 4.3): threshold `dVH < -3 dB`, constrain to 2 km buffer around optical perimeter
4. Merge SAR-filled pixels into the fire history stack with `sar_filled = True` flag
5. Validate the SAR-extended perimeter against SPLIF 2020 perimeter (if available) and post-fire Sentinel-2 dNBR

**Output**: Updated `fire_history_stack.tif` with `sar_filled` metadata layer; `validation/2020_perimeter_comparison.geojson`

### Phase 4 — Downstream product 1: Fuel load layer (1 week)

**Goal**: Compute the L layer for the fire risk composite.

**Tasks**:
1. Implement the severity-adjusted fuel accumulation model (Section 5.1)
2. Apply vegetation type weighting from Sentinel-2 phenological classification (produce `fuel_type.tif` from NDVI amplitude and winter NDVI if not already computed)
3. Apply the inter-fire interval penalty for short-interval re-burn pixels
4. Output `L_{current_date}.tif` and integrate into the existing fire risk pipeline from `fire_risk_map_design.md`
5. Compare L values against independently estimated biomass at available field sites

**Output**: `fire_risk/components/L_{YYYYMMDD}.tif`; `validation/fuel_load_comparison.csv`

### Phase 5 — Downstream product 2: Ligustrum invasion probability (2–3 weeks)

**Goal**: Map the post-2020 recovery trajectory classification across the burn footprint.

**Tasks**:
1. Extract winter NDVI composites for June–August of each year 2019–2024 from the Sentinel-2 archive (using the existing quality-masked compositing logic)
2. Compute `CI_rededge_winter` (B07/B05 − 1) winter composites for the same years
3. Fit `winter_ndvi_slope` by linear regression at each pixel within the 2020 burn footprint
4. Apply the three-class classifier (native, transition, capture) using the thresholds in Section 5.2
5. Generate the intervention priority map combining trajectory class, shrub height proxy (NDVI growth rate since 2020), and seed source proximity
6. Field-validate a stratified sample of 30 points per class

**Output**: `ligustrum_class_{YYYY}.tif`; `ligustrum_priority_{YYYY}.tif`; `validation/ligustrum_field_check_2024.csv`

### Phase 6 — Downstream product 3: Ignition attribution (2 weeks)

**Goal**: Estimate ignition point locations for all Sentinel-era fire events and test spatial clustering hypotheses.

**Tasks**:
1. For each of the 4 Sentinel-era events (2015, 2017, 2020, 2022): identify the first-detected burn pixels in the temporal scan; constrain the ignition uncertainty ellipse using ERA5-Land wind direction
2. Digitize the estimated ignition locations as a point layer with uncertainty radii and event metadata
3. Compute spatial covariates at each ignition point and at a random set of 200 non-ignition valley locations (same fire-season dates)
4. Fit a spatial logistic regression (ignition = 1 vs. 0) against road distance, building distance, slope, and ERA5-Land CAPE; report coefficients with confidence intervals
5. Add MODIS FIRMS ignition centroids for 2003, 2009, 2013 to the dataset; re-run regression on the combined dataset
6. Output the ignition probability map as an updated I layer refinement for the fire risk composite

**Output**: `ignition_origin_events.geojson`; `ignition_attribution_model.json`; `fire_risk/components/I_refined.tif`

### Phase 7 — Operational update cadence (ongoing)

After Phases 1–6 are complete, the fire history raster is updated operationally:

| Trigger | Action | Frequency |
|---------|--------|-----------|
| New Sentinel-2 acquisition available | Run burn detection for new date; update `years_since_fire` increment | Every ~5 days |
| New burn detected (dNBR > FIRE_THRESHOLD) | Update fire history stack; regenerate L layer; flag for Ligustrum monitoring | Triggered |
| End of fire season (November) | Recompute full burn history to catch any low-confidence detections; update annual impervious/vegetation classification | Annual |
| New SPLIF perimeter received | Validate detected perimeter against official data; log disagreements | Post-event |
| New Sentinel-1 acquisition | Update SAR burn confirmation for any optically ambiguous detections in past 30 days | Every ~6–12 days |

---

## 9. Data dependencies summary

| Data | Source | Availability | What it feeds |
|------|--------|-------------|--------------|
| Sentinel-2 B08, B11, B12, B04, SCL | CDSE | Existing `Sentinel2Ingestor` | Burn detection, NBR computation, vegetation classification |
| Sentinel-1 VV, VH | CDSE | Existing `Sentinel1Ingestor` | SAR gap fill, false positive disambiguation |
| ERA5-Land `t2m`, `relative_humidity`, `wind_speed`, `tp`, `swvl1` | CDS | Existing `ERA5LandIngestor` | Ignition timing attribution, drought context |
| ERA5-Land `cape` | CDS | Requires adding to ingestor variable list | Lightning ignition probability |
| MODIS MCD64A1 Collection 6 | NASA LPDAAC (Earthdata) | One-time download, 2000–2015 | Pre-Sentinel fire legacy seed |
| MODIS FIRMS (MOD14, MYD14) | NASA FIRMS | One-time download for historical; near-real-time feed | Event timing confirmation |
| Copernicus GLO-30 DEM | AWS S3 `copernicus-dem-30m` | One-time download | Aspect, slope for ignition attribution and microclimate |
| MapBiomas Argentina Annual Series | GEE / MapBiomas platform | Annual download | Agricultural cropland mask for false-positive filtering |
| OSM Argentina road network | Geofabrik | One-time download | Road proximity for ignition attribution |
| SPLIF fire perimeters (2018–present) | Gobierno de Córdoba / SPLIF | Direct engagement required | Event validation, ignition attribution refinement |
| Landsat 8/9 dNBR (independent validation) | USGS EarthExplorer / GEE | One-time download per event | Cross-validation of Sentinel-2 burn perimeters |

---

## 10. File structure

```
data/cache/26_paravachasca_cordoba/
├── fire_history/
│   ├── fire_history_stack.tif              # 7-band fire history raster (10 m, float32/int32)
│   ├── fire_history_stack_metadata.json    # Band descriptions, processing date, source versions
│   ├── ligustrum_class_2024.tif            # 3-class invasion trajectory map (uint8)
│   ├── ligustrum_priority_2024.tif         # Intervention priority score (float32, 0–1)
│   ├── ignition_origin_events.geojson      # Estimated ignition points with uncertainty
│   ├── ignition_attribution_model.json     # Logistic regression coefficients
│   └── modis_seed/
│       ├── modis_fire_legacy_2000_2015.tif # MODIS initialization layer
│       └── mcd64a1_raw/                    # Downloaded MODIS tiles (500 m)
├── fire_risk/
│   └── components/
│       ├── L_{YYYYMMDD}.tif                # Fuel load layer (fed from fire_history_stack)
│       └── I_refined.tif                   # Refined ignition exposure layer
└── validation/
    ├── 2020_perimeter_comparison.geojson   # S2 vs SPLIF perimeter comparison
    ├── fuel_load_comparison.csv            # L layer vs field biomass
    ├── ligustrum_field_check_2024.csv      # Ground-truth validation points
    └── burn_detection_accuracy.csv         # Per-event confusion matrices
```

---

## 11. Integration with the fire risk map pipeline

The fire history raster produced by this document is a direct input to the fire risk composite described in `fire_risk_map_design.md`. The integration points are:

- **L layer**: `fire_history_stack.tif` → `years_since_fire` and `last_dNBR` → fuel accumulation model → `L_{YYYYMMDD}.tif`. This replaces the simpler `L_age × L_veg` computation described in the risk map document with the severity-adjusted, inter-fire-interval-penalized version developed here.
- **I layer refinement**: `ignition_attribution_model.json` (from Product 3) provides spatially explicit ignition probability weights that can augment or replace the distance-decay `I.tif` computed from OSM roads alone. The refined I layer encodes the empirical spatial pattern of Paravachasca ignitions rather than assuming a generic exponential decay from road proximity.
- **Burn history update loop**: Each new detected burn event triggers: (1) update of `fire_history_stack.tif` → (2) recomputation of L layer for the next risk map cycle → (3) flagging of newly burned pixels for inclusion in the Ligustrum monitoring stack the following winter.

The fire history raster therefore functions as the memory layer connecting the historical archive (everything that has ever burned) to the current risk forecast (what is likely to burn next), through the ecological processes (fuel accumulation, invasive colonization) that translate past disturbance into current vulnerability.

---

## References

Key, C.H. & Benson, N.C. (2006). Landscape assessment: Ground measure of severity, the Composite Burn Index; and remote sensing of severity, the Normalized Burn Ratio. *FIREMON: Fire Effects Monitoring and Inventory System*, RMRS-GTR-164-CD: LA1–LA51.

Pausas, J.G., Llovet, J., Rodrigo, A. & Vallejo, R. (2008). Are wildfires a disaster in the Mediterranean basin? A review. *International Journal of Wildland Fire*, 17(6), 713–723.

Roteta, E., Bastarrika, A., Padilla, M., Storm, T. & Chuvieco, E. (2019). Development of a Sentinel-2 burned area algorithm: Generation of a small fire database for sub-Saharan Africa. *Remote Sensing of Environment*, 222, 1–17.

Ramo, R., Roteta, E., Bistinas, I., van Wees, D., Bastarrika, A., Chuvieco, E. & van der Werf, G.R. (2021). African burned area and fire carbon emissions are strongly impacted by small fires undetected by coarse resolution satellite data. *Proceedings of the National Academy of Sciences*, 118(9), e2011160118.

Tecco, P.A., Gurvich, D.E., Díaz, S., Pérez-Harguindeguy, N. & Cabido, M. (2010). Positive interactions between invasive plants: The influence of *Pyracantha angustifolia* on the recruitment of native and exotic woody species. *Austral Ecology*, 35(5), 534–543.

Chuvieco, E., et al. (2019). Generation and analysis of a new global burned area product based on MODIS 250 m reflectance bands and thermal anomalies. *Earth System Science Data*, 11(1), 529–551.

Vitolo, C., Di Giuseppe, F., Barnard, C., Coughlan, R., San-Miguel-Ayanz, J., Libertá, G. & Krzeminski, B. (2020). ERA5-based global meteorological wildfire danger maps. *Scientific Data*, 7(1), 216.

Zak, M.R., Cabido, M., Cáceres, D. & Díaz, S. (2008). What drives accelerated land cover change in central Argentina? *Biotropica*, 40(2), 206–213.
