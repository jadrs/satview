# VLM-Powered Application Ideas for the Paravachasca Region
# and Broader Córdoba / Argentina Extensions

**Status**: Design document
**Scope**: Applications where Vision Language Models (VLMs) add capabilities that pixel-level spectral index analysis cannot provide — scene-level reasoning, natural language output, zero-shot classification, visual change narration, and anomaly explanation — with primary focus on the Paravachasca valley (`26_paravachasca_cordoba` AOI, −64.633 to −64.197 E, −31.895 to −31.505 S) and secondary extensions across Córdoba province and Argentina.

---

## 1. What VLMs Add to Remote Sensing

Traditional analysis of Sentinel-2 data — computing NDVI, dNBR, NDWI, and their anomalies — operates at the pixel level. Each pixel is treated as an independent spectral measurement; the "scene" is assembled only in aggregate through spatial statistics. This approach is powerful for what it does, but it is structurally blind to several classes of information that require scene-level understanding.

**What VLMs enable that pixel analysis cannot:**

### 1.1 Scene-level visual reasoning

A VLM can look at a false-color Sentinel-2 composite and reason about spatial patterns — the relative positions of objects, the shape and texture of features, the contextual relationships between neighboring regions. It can notice that a dark patch is surrounded by recovering vegetation and therefore looks like a burn scar embedded in a re-greening matrix. Pixel classifiers can label each pixel but cannot reason about the scene as a coherent spatial narrative.

This matters when the question is inherently contextual: *Is the clearing at the edge of a building lot or in the interior of forest?* A pixel classifier answers whether NDVI dropped; a VLM can reason about whether the geometry and context are consistent with construction clearing vs. natural disturbance.

### 1.2 Natural language output and reporting

Every traditional remote sensing product ends with a raster: a grid of numbers. Translating those numbers into an operational report — a risk assessment, an enforcement notification, a restoration status summary — requires a human analyst. VLMs can close this gap: given a rendered satellite image and a structured prompt, they can produce a draft report in natural language describing what changed, where, and what it appears to mean. For organizations like SPLIF (Servicio de Prevención y Lucha contra Incendios Forestales) that consume fire risk information in human-readable form, this is a meaningful capability improvement.

### 1.3 Zero-shot classification from visual appearance

Pixel classifiers require labeled training data. VLMs do not — they can be prompted to classify scene features they have never been explicitly trained on, using their general visual knowledge. For rare or novel phenomena (an unusual algal bloom pattern, a new quarry face geometry, a combination of burn scar and clearing that has no labeled example in the training set), zero-shot VLM classification provides a first-pass estimate without the data collection overhead that training a new model requires.

### 1.4 Multi-image comparison and visual change narration

A VLM can accept two images simultaneously and reason about what changed between them — *"the left image shows a continuous green riparian corridor; the right image shows three gaps in the corridor corresponding to apparent cleared building pads"*. This kind of comparative reasoning, expressed in natural language, is fundamentally different from per-pixel dNBR computation: it produces an interpretive narrative, not a difference raster. The narrative is often the format that stakeholders actually need.

### 1.5 Anomaly description and explanation

When a pixel anomaly is detected (e.g., a sudden NDWI decrease in an unexpected location), a VLM can be given the surrounding scene and asked to reason about possible explanations — *"the anomaly is located at a drainage confluence; surrounding pixels show increased turbidity; the pattern is consistent with bank erosion or concentrated runoff rather than vegetation stress"*. This explanatory reasoning reduces false-alarm investigation time.

### 1.6 Heterogeneous input fusion — the most underexplored capability

All of sections 1.1–1.5 implicitly assume the input is a rendered Sentinel-2 composite. But VLMs can process *any* image — scanned aerial photographs from the 1960s, ground-level photos from iNaturalist, a SAR pseudo-RGB alongside an optical composite, a rendered DEM hillshade, a scanned hand-drawn perimeter map from SPLIF, a legal zoning overlay. They can accept several of these simultaneously and reason across them in a single inference.

This is the VLM capability most absent from traditional remote sensing workflows. A supervised classifier trained on Sentinel-2 cannot interpret a 1975 panchromatic aerial photograph. An object detector trained on SAR imagery cannot read a topographic map. A VLM can do all of these — not as well as a specialist model for each domain, but well enough for first-pass screening and cross-modal consistency checking. Applications in Section 3 that exploit this capability are marked **[multi-source]**.

---

## 2. Practical Considerations

### 2.1 Input preparation: rendering Sentinel data for VLM consumption

VLMs accept images in standard raster formats (JPEG, PNG, TIFF). They do not ingest raw multi-spectral arrays directly — all inputs must be rendered as RGB images, with the three displayed bands chosen to highlight the phenomenon of interest.

**Standard composites used in this document:**

| Composite | Bands | Primary use case |
|-----------|-------|-----------------|
| True color | B04 (R), B03 (G), B02 (B) | General scene description, construction detection, riparian assessment |
| False color vegetation | B08 (R), B04 (G), B03 (B) | Vegetation health, burn scar visibility, fire recovery stage |
| SWIR false color | B12 (R), B08 (G), B04 (B) | Active fire detection, burn severity, moisture content |
| Color infrared water | B08 (R), B11 (G), B04 (B) | Water body state, turbidity, algal bloom pattern |
| Agricultural / invasion | B11 (R), B08 (G), B04 (B) | Crop/native distinction, *Ligustrum* detection |
| SAR pseudo-RGB | VV (R), VH (G), VV/VH ratio (B) | Change detection, structure detection, burn discrimination |
| Phenological strip | winter vs. summer composites side-by-side | Evergreen vs. deciduous classification |

All composites are contrast-stretched to enhance visual discriminability before VLM submission. Stretch range is set per-scene based on the 2nd–98th percentile of pixel values, not globally fixed, since VLMs are sensitive to image contrast.

**Time-series strips**: A sequence of 4–8 thumbnail chips at the same location across dates — rendered as a horizontal strip — allows the VLM to reason about temporal change as a visual narrative rather than as a numeric time series.

### 2.2 Spatial resolution and chip size

Sentinel-2 at 10 m/pixel. A 256 × 256 pixel chip covers 2.56 × 2.56 km — a useful working scale for individual features like a specific reservoir inlet, a quarry face, or a WUI neighborhood. For larger landscape-scale questions (valley-scale fire recovery patterns, development frontier), 512 × 512 chips at 20 m effective resolution (2× spatially aggregated) provide broader context at the cost of fine-scale detail. The satview pipeline delivers all products at 10 m aligned to the AOI CRS.

### 2.3 Model selection considerations

- **General-purpose VLMs** (GPT-4o, Gemini 1.5 Pro/Flash, Claude Sonnet/Opus): Strong at scene description, change narration, and natural language reporting. Do not require fine-tuning for standard remote sensing composites since they have seen enough geospatial imagery in training. Adequate for most applications in this document.
- **Remote-sensing–specialized VLMs** (GeoChat, RSGPT, Falcon-40B remote sensing fine-tunes): Better at using domain-specific terminology correctly, recognizing specific land cover types, and interpreting standard false-color composites. Worth evaluating for production pipelines, but require more integration effort.
- **Open-weight models** (LLaVA-NeXT, Qwen-VL, InternVL, Llama 3.2 Vision): Suitable when data privacy, on-premise deployment, or cost constraints preclude cloud API calls. Performance lags frontier models on complex scene reasoning but is adequate for structured classification tasks with clear visual prompts.

For the Paravachasca applications, Claude Sonnet or Gemini Flash are the recommended starting points: they accept high-resolution images, handle multi-image inputs, and produce structured output (JSON + natural language) reliably without prompt engineering overhead.

### 2.4 Limitations and failure modes — be explicit about these

**VLMs work on rendered RGB images, not raw multi-spectral data.** The 13 Sentinel-2 bands contain information that no RGB rendering preserves — SWIR moisture, red-edge chlorophyll, atmospheric correction residuals. Anything that requires quantitative multi-band analysis (computing dNBR to the third decimal, calibrating a NDWI anomaly z-score) must be done with traditional pixel-level methods first, with VLMs providing interpretation of the output rather than replacing the computation.

**Spatial reasoning is approximate.** VLMs describe spatial relationships in language (e.g., "to the north of the reservoir"), not in coordinates. They cannot reliably estimate areas, distances, or pixel-counts from an image alone. Do not ask them to do so. All quantitative spatial outputs must come from traditional rasterio/numpy processing; the VLM provides the interpretation layer.

**Hallucination risk.** VLMs will confidently describe features that are not present if the prompt or image is ambiguous. Every VLM output that will be used operationally requires a validation step: either human review or cross-referencing against the quantitative spectral product. For enforcement or reporting contexts, treat VLM output as a draft requiring human sign-off, not as a final product.

**Temporal context is prompt-injected.** VLMs do not know when an image was acquired unless you tell them. The prompt must always include the acquisition date, the location name, and the relevant ecological or seasonal context (e.g., *"This is a mid-dry-season composite, June 2024, over the Paravachasca valley, Sierras de Córdoba, Argentina. Post-fire recovery from the September 2020 fires is ongoing."*). Without this context, the model's responses will be geographically and temporally naive.

**Cloud and shadow artifacts.** VLMs will describe clouds, shadows, and atmospheric artifacts as scene features if they are visible in the rendered image. SCL-masked composites that replace cloud-affected pixels with nodata should be used whenever possible; images with >15% cloud cover over the area of interest should not be submitted.

---

## 3. Paravachasca-Focused Applications (Primary)

### VLM Idea 1: Post-Fire Recovery Visual Assessment and Narrative Reporting

**Augments**: Córdoba Fire Ideas 1 and 2, Anisacate Idea 3

**The gap that VLMs fill**

Traditional dNBR and NDVI recovery time-series analysis produces numerical outputs: burn severity class maps, NDVI recovery rates by pixel, *Ligustrum* probability scores. These are correct and necessary, but they do not produce the operational narrative that fire managers and conservation organizations need to make decisions. SPLIF needs to know which zones require active intervention; NGOs operating in the valley (FVSA, ACUDE) need to communicate restoration priorities to donors and government. Converting a raster of *Ligustrum* probability scores into a usable report requires hours of analyst time per update cycle.

**VLM approach**

Input: a false-color vegetation composite (B08/B04/B03) or a phenological comparison strip (winter 2023 vs. winter 2024, side by side) of the burned area within the Paravachasca AOI.

Prompt structure:
```
These two images show the same burned area in the Paravachasca valley,
Sierras de Córdoba, Argentina. Left: winter 2023 (June–August, 3 years
post-fire). Right: winter 2024 (June–August, 4 years post-fire). The
2020 September fires burned this area. Bright green in winter (high winter
NDVI) indicates evergreen vegetation, probably Ligustrum lucidum invasion.
Dark reddish-brown indicates native deciduous shrubs in dry-season dormancy.
Gray/bare patches indicate slow or failed recovery.

Describe: (1) the approximate spatial distribution of recovery types
(native, possible Ligustrum, bare/failed), (2) any notable change between
the two years, (3) which zones appear to require urgent management attention,
and (4) any features that are ambiguous and require field verification.
Output as: [narrative paragraph], [JSON: {recovery_zones: {native, ligustrum_probable,
bare}, change_from_previous_year: str, urgent_zones_description: str,
ambiguous_features: str}]
```

**What this produces that pixel analysis cannot**

A structured report draft that a SPLIF or NGO staff member can review, edit, and share within 10 minutes of the satellite acquisition being processed — replacing what was previously either days of analyst work or no report at all. The VLM description of spatial patterns (e.g., *"the western slopes of the main valley show a band of bright green consistent with Ligustrum establishment progressing upslope; the eastern lower slopes retain the low winter NDVI pattern consistent with native recovery"*) provides landscape-scale orientation that a grid of probability scores does not.

**Limitations**: The VLM cannot quantify the area of each recovery class — that requires the NDVI/CI_rededge raster. It may confuse cloud shadow with bare ground in images with residual atmospheric artifacts. Its characterization of "urgent" zones reflects the visual contrast in the image, not a calibrated invasion probability model.

**Input data**: Sentinel-2 winter composites (June–August, SCL-masked, cloud-free), rendered as false-color TIFF chips at 256 × 256 pixels per zone.

---

### VLM Idea 2: Rural Lot Subdivision and Construction Detection via Scene Understanding

**Augments**: Anisacate Idea 1

**The gap that VLMs fill**

The traditional NDVI/NDBI change detection approach (Anisacate Idea 1) is excellent at flagging pixels where vegetation decreased and impervious cover increased. What it cannot do is reason about whether the detected change is *construction of a building lot* vs. a road widening, a temporary storage pad, or post-fire debris clearance. Making that distinction requires scene-level context: the shape of the clearing, the presence of a track leading to it, geometric regularity consistent with a human-planned boundary.

**VLM approach**

Input: A bi-temporal true-color (B04/B03/B02) chip pair, 128 × 128 pixels (1.28 × 1.28 km), centered on a NDVI change-detection alert flagged by the traditional pipeline.

Prompt structure:
```
These two images show the same location in the Paravachasca valley,
Sierras de Córdoba, Argentina. Left: [date before change], Right: [date
of first detected change]. The traditional satellite analysis flagged a
significant vegetation loss event at this location.

Describe: (1) what appears to have changed between the two images,
(2) whether the change looks like construction/clearing vs. fire vs.
natural drought stress vs. something else, (3) whether any access road,
building pad, or fencing lines are visible, (4) the approximate size
and shape of the changed area, and (5) whether the change appears
complete or in progress.
Output as: [interpretation], [JSON: {change_type: str,
construction_indicators: [list], confidence: low|medium|high,
field_inspection_recommended: bool}]
```

**What this produces**

Automated triage of change-detection alerts. The traditional pipeline generates hundreds of change alerts per year across the AOI; the VLM classifies each one as likely construction / likely fire / likely natural / uncertain within seconds, so that the inspector's attention is directed to the high-confidence construction detections. This is a precision improvement, not a recall improvement — the initial detection still comes from the pixel-level pipeline.

**Zero-shot value**: This workflow requires no training data labeling. The VLM uses its general understanding of what construction sites, access tracks, and building pads look like in aerial/satellite imagery to classify the alert.

**Limitations**: True-color at 10 m cannot resolve individual building foundations (typically 5–15 m footprint). The VLM will say "consistent with construction" when geometric regularity and track presence are visible, but cannot confirm structure type. Cloud-free image pairs are required; any cloud shadow in the "before" or "after" image will confuse the comparison.

**Input data**: Sentinel-2 B04/B03/B02 true color, acquired within ±30 days of the dNBR/NDVI change-point detection date.

---

### VLM Idea 3: Riparian Corridor Integrity Visual Assessment

**Augments**: Anisacate Idea 2

**The gap that VLMs fill**

The traditional approach to riparian corridor monitoring (Anisacate Idea 2) measures corridor width from the dry-season high-NDVI strip. This produces a number — corridor width in meters at each transect. What it does not produce is a characterization of corridor *condition*: whether the corridor is structurally intact (continuous native gallery woodland with a multi-layer canopy) or merely vegetated (a narrow strip of lawn and exotic ornamentals that meets the width criterion but provides no ecological function).

VLMs can reason about the visual texture, color heterogeneity, and structural appearance of vegetation in a way that approximates a field ecologist's visual assessment of corridor quality.

**VLM approach**

Input: A high-resolution false-color composite (B08/B04/B03) strip along the Río Anisacate corridor, clipped to a 100 m buffer on each side of the river centerline, rendered as a long narrow chip (512 × 128 pixels or similar). Can be augmented with a Sentinel-1 pseudo-RGB chip of the same corridor for SAR structural information.

Prompt structure:
```
This image shows a 100 m buffer on each side of the Río Anisacate,
a mountain river in the Paravachasca valley, Sierras de Córdoba,
Argentina. This is a false-color composite (NIR/Red/Green) from
[date, month/year]. Vegetation appears in shades of red/orange;
bare soil and impervious surfaces appear grey/blue; the river
channel appears dark.

Assess the riparian corridor: (1) estimate what fraction of the
corridor appears to be continuous native gallery woodland (rich
red texture) vs. degraded/exotic/lawn vegetation (paler, more
uniform), (2) describe any gaps or interruptions in the vegetation
strip, noting their approximate spacing and location relative to
visible structures, (3) identify any signs of active encroachment
(cleared lot edges at the river margin, bare pads near the bank),
(4) rate the overall corridor integrity as intact / partially
degraded / severely degraded.
Output as: [assessment narrative], [JSON: {integrity_class: str,
gap_locations: [str], encroachment_indicators: [str],
native_fraction_estimate: str}]
```

**What this produces**

A qualitative corridor condition report that goes beyond the quantitative width measurement. The VLM's description of whether gaps look like development encroachment, erosion damage, or fire damage directs field verification more efficiently than a width map alone. It also provides a communicable ecological narrative for conservation reporting.

**Limitations**: At 10 m resolution, the VLM cannot reliably distinguish native *Salix humboldtiana* from exotic poplars or mature garden trees — all appear as dense red canopy in false color. The assessment is most reliable for detecting structural gaps and bare-soil encroachment, less so for species composition. The dry-season composite is most discriminating because native gallery woodland retains high NIR while exotic ornamentals have more variable response.

**Input data**: Sentinel-2 B08/B04/B03 composite, July–August acquisition (peak dry season), for maximum contrast between water-access riparian vegetation and surrounding hillslope scrub.

---

### VLM Idea 4: *Ligustrum* Invasion Visual Classification from Phenological Composites

**Augments**: Córdoba Fire Idea 6, Paravachasca Idea 4

**The gap that VLMs fill**

The traditional *Ligustrum* detection approach (Fire Idea 6) uses winter NDVI slope and red-edge chlorophyll index trajectories computed per-pixel. This is the correct quantitative method — but it requires 3–4 years of winter composites and a threshold calibrated against field data. VLMs offer a complementary capability: given a side-by-side winter vs. summer composite for the same location, they can perform a zero-shot visual classification based on the phenological contrast that human experts use in the field.

This is not a replacement for the quantitative method — it is a rapid visual screening tool that can triage large areas before the quantitative pipeline is run.

**VLM approach**

Input: A paired composite chip — left panel shows a winter (June–August) B11/B08/B04 composite; right panel shows a summer (December–February) B11/B08/B04 composite of the same area. Both composites are from the same post-fire year.

Prompt structure:
```
These two images show the same post-fire recovery area in the
Paravachasca valley, Sierras de Córdoba, Argentina. Left: winter
composite (June–August [year]), Right: summer composite
(December–February [year/year+1]). Both show the same SWIR
false-color rendering (B11/B08/B04).

In this false-color: dense green canopy = evergreen vegetation
(possible Ligustrum lucidum invasion); orange/brown = deciduous
native scrub in dry-season dormancy; light grey/tan = bare ground
or very sparse vegetation; deep green = healthy dense summer growth.

Classify the recovery types visible: (1) identify areas that show
high winter greenness AND high summer greenness (consistent with
evergreen Ligustrum), (2) areas that show low winter greenness but
high summer greenness (consistent with native deciduous recovery),
(3) areas that show low greenness in both seasons (bare or failed
recovery), (4) describe the spatial pattern — is the invasion
patchy or forming continuous bands? Is it concentrated on specific
slopes?
Output as: [classification narrative], [JSON: {ligustrum_probable:
str description, native_recovery: str description, bare_failed:
str description, spatial_pattern: str}]
```

**What this produces**

A rapid visual screening of large burned areas that prioritizes zones for quantitative analysis and field verification. Zones where the VLM identifies a strong winter/summer green contrast consistent with *Ligustrum* can be submitted to the full NDVI slope computation pipeline first; zones where recovery looks uniformly deciduous native can be lower priority.

**Limitations**: *Ligustrum* at early invasion stages (years 1–2 post-fire, shrubs <1 m) produces relatively low winter NDVI — the visual phenological contrast is only reliable once the invasive canopy exceeds ~40% fractional cover, typically year 3–4 post-fire. In younger burns, the VLM will classify more areas as "ambiguous" or "native" even if *Ligustrum* is establishing. This is consistent with the ecological reality — early invasion is not yet optically separable.

**Input data**: Sentinel-2 B11/B08/B04 composites from winter and summer of the same post-fire year, cloud-free, SCL-masked, chip size 256 × 256 pixels.

---

### VLM Idea 5: Fire Damage Visual Severity Narration for SPLIF Reporting

**Augments**: Córdoba Fire Ideas 1 and 2

**The gap that VLMs fill**

SPLIF produces incident reports after each major fire event in Córdoba. These reports describe the affected area, the severity of damage, and the affected ecosystem types — but they currently rely on field inspections conducted days to weeks after the fire, which are spatially incomplete for large events. The 2020 fires burned >350,000 ha province-wide; field inspection of the full perimeter was never completed.

Sentinel-2 dNBR maps already provide quantitative burn severity at 10 m. VLMs can translate these rasters — and the underlying spectral composites — into draft report text that SPLIF can review and transmit within 48–72 hours of the event.

**VLM approach**

Input 1: Pre-fire SWIR false color (B12/B08/B04) composite — most recent cloud-free acquisition before the fire.
Input 2: Post-fire SWIR false color composite — first cloud-free acquisition after the fire.
Input 3 (optional): dNBR map rendered as a classified color raster (green = unburned, yellow = low severity, orange = moderate, red = high severity), passed as a third image.

Prompt structure:
```
These images show the same area in the Paravachasca valley /
Sierras de Córdoba, Argentina, before and after a fire event
that burned on or around [event date]. The third image (if
provided) is a burn severity map where red = high severity,
orange = moderate, yellow = low, green = unburned.

For a fire incident report: (1) describe the estimated extent
of the burned area (approximate shape and size in landscape
terms), (2) characterize the dominant severity class and any
spatial patterns in severity (e.g., high severity on ridges,
lower severity on valley floors), (3) describe the principal
vegetation and land use types affected (native scrub, grassland,
residential WUI, roads), (4) identify any buildings, roads, or
structures that appear to have been affected based on visual
evidence, (5) describe the probable ignition zone or direction
of spread if visible from the spatial pattern.
Output as: [draft incident report text, suitable for SPLIF use
after human review], [JSON: {estimated_area_description: str,
dominant_severity: str, severity_pattern: str, affected_ecosystems:
[list], infrastructure_affected: str, probable_ignition_zone: str}]
```

**What this produces**

A structured draft incident report generated within hours of the satellite acquisition, rather than days after field inspection. For SPLIF, which must report to provincial civil defense within tight timelines, this accelerates the reporting cycle and ensures that spatial coverage of the event is complete (field inspection may not reach all affected zones, but the satellite acquisition covers the full perimeter).

**Limitations**: The VLM cannot distinguish active-burning from recently charred areas without explicit temporal context. It may confuse cloud shadows at the fire perimeter with burned areas. Infrastructure damage assessment from 10 m imagery is approximate — a VLM may note that a building pad area appears burned but cannot confirm structural damage. All infrastructure damage statements should be flagged as requiring field verification in the final report.

**Input data**: Sentinel-2 B12/B08/B04 composites pre- and post-fire; dNBR classified raster optionally rendered as a third input. Acquisition within 10 days of the fire event preferred.

---

### VLM Idea 6: WUI Expansion Visual Monitoring and Risk Narration

**Augments**: Córdoba Fire Idea 5

**The gap that VLMs fill**

Traditional WUI monitoring (Fire Idea 5) tracks impervious cover expansion from NDBI time series and computes a per-pixel fire exposure index. This produces risk maps that require spatial analysis skill to interpret. The operational question for SPLIF and municipal civil defense is: *which neighborhoods and which specific properties are now in high-risk positions, and how does this differ from last year?* That question requires an interpretive narrative in addition to the risk map.

VLMs can generate this narrative from annual WUI composite comparisons, identifying where residential development has moved into fire-prone positions.

**VLM approach**

Input: Side-by-side annual false-color composites showing the same WUI zone in Year N−1 and Year N, rendered to highlight impervious (grey) vs. vegetation (red/green) vs. burned history (dark/post-fire). For maximum informativeness, overlay the fire risk class map as a semi-transparent layer on the Year N image before rendering.

Prompt structure:
```
These images show the Wildland-Urban Interface zone in the
[specific valley/town] area of the Paravachasca / Sierras de
Córdoba, Argentina. Left: [previous year]. Right: [current year].
The fire risk overlay (if present) uses: dark red = extreme risk,
red = very high, orange = high, yellow = moderate.

For municipal civil defense planning: (1) describe what new
development or construction appears to have occurred in the
past year, noting whether it is within high or extreme fire
risk zones, (2) identify any specific locations where new
structures now appear to be in direct contact with continuous
flammable scrub, (3) describe any existing fuel breaks (cleared
strips) and whether they appear maintained or overgrown, (4)
identify any road segments that could become evacuation bottlenecks
based on the development pattern.
Output as: [risk narration for civil defense briefing], [JSON:
{new_development_in_risk_zone: str, direct_scrub_contact_locations:
[str], fuel_break_status: str, evacuation_concern_locations: [str]}]
```

**What this produces**

An annual WUI risk briefing narrative that civil defense authorities can review and use for resource planning without requiring GIS expertise to interpret risk maps. The description of specific problematic development patterns — *"three new building pads visible at the eastern slope margin, directly adjacent to continuous unburned native scrub with no fuel break"* — is actionable in a way that a risk raster alone is not.

**Limitations**: At 10 m resolution, individual building footprints at the sub-pixel scale (structures <10 m wide) are not individually distinguishable. The VLM will note "development" in an area where multiple small structures exist but may not count them accurately. Fuel break maintenance assessment is visual and approximate — overgrown vs. maintained fuel breaks must be confirmed by field inspection.

**Input data**: Sentinel-2 annual composites (September–November, just before fire season); fire risk classified raster from the composite risk index pipeline (see `fire_risk_map_design.md`).

---

### VLM Idea 7: Reservoir Turbidity and Algal Bloom Visual Detection in Los Molinos

**Augments**: Córdoba Idea 7, Paravachasca Idea 1

**The gap that VLMs fill**

Los Molinos reservoir water quality monitoring from Sentinel-2 (Paravachasca Idea 1) uses B03/B04/B05 reflectance to compute turbidity and chlorophyll-a proxies per-pixel. What the pixel analysis does not capture is the *spatial distribution* of bloom and turbidity events within the reservoir, and how that distribution relates to the inflow sources and wind-driven mixing patterns — information that is visually interpretable in a water-color image but requires scene-level reasoning to extract.

**VLM approach**

Input: A true-color or water-optimized composite (B04/B03/B02 or B04/B03/B05) rendered over the full Los Molinos reservoir surface and its immediate upstream inlet zone. Include the Río Anisacate inlet and the main tributary channels in the chip.

Prompt structure:
```
This image shows Embalse Los Molinos (Los Molinos reservoir),
Paravachasca valley, Córdoba province, Argentina. Acquisition
date: [date]. The reservoir supplies drinking water to Alta Gracia
and portions of Córdoba city.

Describe the water surface appearance: (1) identify any areas
of discolored water (green, blue-green, brown/turbid) and
describe their location within the reservoir relative to
the inlets and dam, (2) assess whether any pattern is consistent
with cyanobacterial bloom (surface scum, streaks, or dense
green patches), turbid inflow (brown/grey plumes near inlet),
or clear water, (3) describe the spatial extent and intensity
of any anomalous water color, (4) note any context features
visible — upstream land use near inlets, wind-streak patterns
on the water surface if present.
Output as: [water quality visual assessment], [JSON: {anomaly_type:
none|turbidity|bloom_suspected|mixed, location_description: str,
approximate_extent: str, upstream_context: str,
operational_concern: low|moderate|high}]
```

**What this produces**

A visual water quality triage assessment that can flag reservoir states requiring immediate in-water sampling, without waiting for the full quantitative spectral analysis pipeline to run. For Alta Gracia water utility operations, an automated VLM screen that raises an alert when the reservoir shows visual bloom indicators provides an additional early-warning layer on top of the scheduled sampling program.

**Limitations**: Atmospheric correction over small water bodies is imperfect (see Córdoba Idea 7 limitations). The VLM may describe atmospheric artifacts (aerosol haze) as turbid water. It will not distinguish bloom genera (Microcystis vs. Dolichospermum) — that requires quantitative spectral indices and calibration against in-water taxonomy. False positives during post-fire turbidity events (when brown sediment-laden water enters the reservoir) may be classified as bloom if the visual color is ambiguous.

**Input data**: Sentinel-2 B04/B03/B02 or B04/B03/B05 water composites, cloud-free acquisitions only, chip covering the full reservoir + 2 km upstream of main inlets.

---

### VLM Idea 8: Quarry and Illegal Clearing Visual Detection

**Augments**: Córdoba Idea 14, Córdoba Idea 9

**The gap that VLMs fill**

Traditional quarry and clearing detection (Córdoba Ideas 9 and 14) uses NDVI change detection to flag new bare-soil areas. The challenge is discriminating between a quarry expansion, a new residential building pad, an agricultural clearing, and a naturally exposed rock outcrop — all of which produce similar spectral signatures. A VLM can reason about the *shape, geometry, and texture* of the detected change to classify it, without requiring labeled training data for each combination.

**VLM approach**

For quarry detection, input a true-color or SWIR false-color chip of the flagged change area, with the previous-year composite as a side panel. For illegal clearing, input a bi-temporal chip centered on the NDVI change alert.

Prompt structure (quarry variant):
```
This image shows an area in the Sierras de Córdoba, Argentina
flagged by automated change detection for new bare-soil exposure.
Left: [date before], Right: [current date]. The Sierras bedrock
is granite/gneiss — natural outcrops appear bright and angular;
quarry faces are typically angular, stepped benches with haul
road access.

Classify the new bare-soil feature: (1) does it look like a
quarry face or extraction pit (angular steps, exposed fresh
rock, access ramp or road), (2) a residential construction pad
(rectangular, flat, with potential track access), (3) agricultural
clearing (large irregular area, flat), (4) natural rock outcrop
newly visible due to vegetation loss (irregular, no access road),
or (5) other / ambiguous. Describe any access roads, mechanical
disturbance patterns, or equipment shapes visible. Estimate
whether the change is recent (months) or progressive (years).
Output as: [classification], [JSON: {feature_class: quarry|construction|
agriculture|natural|ambiguous, confidence: low|medium|high,
access_road_visible: bool, estimated_area: str,
inspection_priority: low|medium|high}]
```

**What this produces**

Automated classification of change-detection alerts that prioritizes the subset requiring field inspection by the Secretaría de Ambiente or Secretaría de Minería. Of 200 annual change alerts across the Sierras, perhaps 20–30 require urgent inspection; VLM triage can identify these with reasonable precision from the visual context alone, reducing the inspection backlog and improving enforcement response time.

**Limitations**: Quarry faces that are still small (first 1–2 years of extraction, <0.5 ha exposed) may be visually ambiguous at 10 m. The VLM will classify these as "ambiguous" or "natural outcrop" more often than mature quarry operations. The method performs best for operations that have been active long enough to develop visible bench geometry and haul road infrastructure.

**Input data**: Sentinel-2 B04/B03/B02 true color or B12/B08/B04 SWIR false color, bi-temporal chip centered on the change-detection alert location.

---

### VLM Idea 9: Historical Aerial Photograph and Topographic Map Interpretation [multi-source]

**No direct analogue in `application_ideas.md`** — extends the monitoring baseline to before the satellite era

**The gap that VLMs fill**

Every idea in `application_ideas.md` and in this document starts from digital satellite data — at best MODIS from 2000 or Sentinel-2 from 2015. Yet the ecologically critical questions about the Paravachasca require a much longer baseline: how much native Bosque Serrano existed before the 1990s residential development wave? Was *Ligustrum* already present in the 1980s? What was the valley's road network extent before the current subdivision era? These questions demand a baseline that predates any satellite record by decades.

IGN (Instituto Geográfico Nacional) and INTA hold systematic aerial photography of the Sierras de Córdoba from the 1940s onward. The 1960s–1980s coverage exists at scales of 1:10,000–1:20,000 — spatially detailed enough to distinguish continuous woodland from cleared land, identify individual quarry faces, read road networks, and see isolated farmsteads. These photos are scanned TIFFs or archival prints. No traditional spectral pipeline can process them: they have no known radiometric calibration, variable scan quality, different geometric projections, and no spectral bands beyond the visible. A VLM can look at a 1975 panchromatic aerial photograph and describe what it sees.

The same applies to **scanned IGN topographic maps** (1:50,000 series, 1960s–1980s), which carry detailed cartographic land cover information — forest hatching, grassland shading, building symbols, road classifications — that was never digitized at parcel scale.

**VLM approach**

Input: Two images side by side — left: scanned historical aerial photograph or topographic map tile, right: current Sentinel-2 true-color composite of the same area.

Prompt structure:
```
These two images show the same area in the Paravachasca valley /
Sierras de Córdoba, Argentina. Left: [scanned aerial photograph
from approximately YEAR / IGN topographic map from YEAR].
Right: current Sentinel-2 true-color composite from [date].

Describe: (1) what land cover types appear in the historical image
— note continuous woodland, open grassland, cultivated fields,
buildings, and roads, (2) what the same area shows in the current
satellite image, (3) the dominant changes you observe between the
two — what appears to have been lost, converted, or added,
(4) whether the changes appear gradual or suggest a distinct
conversion event, (5) any features visible in the historical image
that are no longer present (streams, forest patches, buildings,
field boundaries).
Output as: [historical baseline description], [current state
description], [change narrative], [JSON: {historical_dominant_cover:
str, current_dominant_cover: str, primary_changes: [list],
features_lost: [list], confidence: low|medium|high}]
```

For scanned topographic maps, add: *"Read any cartographic symbols: forest symbols (green hatching or shading), contour lines, road classifications (solid vs. dashed), building symbols, and place names. Treat these as land cover information."*

**What this produces**

A semi-quantitative baseline comparison extending the monitoring record by 40–50 years. Combined with Sentinel-2 (2015–present) and Landsat (1984–present), the VLM-derived historical description creates a three-period land cover narrative: pre-development state (aerial photo era) → Landsat era (1984–2015) → Sentinel era (2015–present). For corridor permeability analysis (Paravachasca Idea 3), this reveals how wide the permeable wildlife corridor was before the first subdivision roads were built — establishing the full baseline trajectory rather than starting the clock at 2015.

**Limitations**: Geometric registration between the historical photo and satellite composite will be approximate without manual georeferencing. The VLM will struggle with low-contrast panchromatic photos or damaged/faded scans. Cartographic symbol interpretation is reliable for standard IGN conventions but may fail for locally produced maps. This produces qualitative characterizations, not area measurements.

**Input data**: Scanned aerial photographs (IGN archives: `ign.gob.ar`; INTA and provincial archives); IGN 1:50,000 topographic maps (available via IGN WMS service). Sentinel-2 B04/B03/B02 true color as comparison panel.

---

### VLM Idea 10: Citizen-Science Photo Classification and Satellite Cross-Validation [multi-source]

**No direct analogue in `application_ideas.md`** — bridges ground observations and the satellite record

**The gap that VLMs fill**

iNaturalist has thousands of geotagged observations from the Sierras de Córdoba, and local environmental communities in the Paravachasca (Anisacate, Villa del Prado, Los Aromos) share photos of fires, flooding, invasive species, and construction activity via WhatsApp and social media in near real-time. These are ground-level RGB photographs — not satellite imagery. Traditional spectral pipelines cannot process them at all.

VLMs can process ground photos and satellite imagery simultaneously: they can classify the ground photo for ecological content, then compare it against the corresponding satellite chip to validate or flag discrepancies. This creates a **mutual calibration loop**: ground photos that show *Ligustrum* at 0.5 m height (below satellite detectability) mark the leading edge of invasion ahead of the satellite signal; satellite change alerts with no matching ground observation become higher-priority field verification targets.

**VLM approach**

Two-step workflow.

*Step 1 — classify the ground photo:*
```
This photo was uploaded to iNaturalist / shared by a community
observer in the Paravachasca valley, Sierras de Córdoba,
Argentina, on [date] at GPS coordinates [lat, lon].

Classify the ecological content: (1) identify the primary subject
— especially note if Ligustrum lucidum (glossy privet, an invasive
evergreen tree native to China) is visible; (2) note fire or smoke,
flooding, construction, erosion, or wildlife; (3) describe the
apparent ecological condition of the surrounding area visible in
the background; (4) estimate approximate vegetation height if
relevant.
Output as: [classification], [JSON: {primary_subject: str,
ligustrum_present: bool|uncertain, fire_evidence: bool,
construction_evidence: bool, ecological_condition: str}]
```

*Step 2 — cross-validate against satellite chip (when primary_subject is ecologically significant):*
```
The ground photo at [location] on [date] was classified as
showing [step 1 output]. The satellite image (right panel) is
a Sentinel-2 false-color composite from the nearest cloud-free
acquisition to that date ([satellite date]).

Are the ground observation and satellite image consistent?
Describe any discrepancy: for example, if the ground photo shows
Ligustrum establishment but the satellite shows no winter NDVI
anomaly, or if the satellite shows a change-detection alert but
the ground photo shows no disturbance at that location.
Output as: [consistency assessment], [JSON: {consistent: bool,
discrepancy_type: none|ground_shows_more|satellite_shows_more|
different_location, investigation_value: low|medium|high}]
```

**What this produces**

Ground photos that are inconsistent with the satellite record in the "ground shows more" direction (invasion or disturbance visible on the ground but not yet in the satellite) define the detection lag — how far ahead of the satellite signal real-world change is progressing. High-discrepancy events are the most algorithmically informative and should be flagged for field follow-up to calibrate the satellite algorithm's detection thresholds.

Operationally, photos shared in community WhatsApp groups can be auto-classified and cross-validated within minutes, with results forwarded to the relevant response channel: SPLIF for fires, Secretaría de Ambiente for construction, conservation NGOs for invasives.

**Limitations**: Species-level identification from a ground photo is probabilistic; *Ligustrum* vs. other evergreens is usually distinguishable but should be flagged as uncertain for expert review when image quality is low. GPS accuracy on consumer devices is 5–15 m — adequate for identifying the correct Sentinel-2 pixel but not sub-pixel position. Photos without GPS metadata (many WhatsApp shares) cannot be cross-validated against a specific satellite chip.

**Input data**: iNaturalist API (`api.inaturalist.org/v1`); community photos via opt-in data-sharing agreement with local groups; Sentinel-2 cloud-free composite for corresponding location and nearest acquisition date.

---

### VLM Idea 11: Legal Zoning Map vs. Satellite Reality Inconsistency Detection [multi-source]

**Augments**: Anisacate Idea 1, Paravachasca Idea 2 — adds the legal cross-reference step those ideas cannot perform

**The gap that VLMs fill**

The traditional spectral pipeline detects that a parcel has been cleared (NDVI decreased, NDBI increased). What it cannot do is reason about whether that clearing is *legally consistent with the parcel's declared protection status*. That determination requires simultaneously holding three inputs: (1) the satellite image showing current land cover, (2) the legal zoning layer showing what the parcel is classified as, and (3) contextual knowledge of what activities are prohibited under each protection category. This is a multi-modal legal reasoning task — image + spatial vector + text context — that pixel classifiers structurally cannot perform.

**VLM approach**

Input: Render the current Sentinel-2 true-color composite with Ley 9814 / Ley 26331 native forest zoning boundaries overlaid as colored outlines: Category I (red, no clearing) = red outline; Category II (yellow, restricted use) = yellow outline; Category III (green, clearing with permit) = green outline. Each chip covers one to a few adjacent parcels.

Prompt structure:
```
This image shows parcels in the Sierras de Córdoba, Argentina
with their legal native forest protection classification overlaid:
red outline = Category I (maximum protection, no clearing permitted
under Ley 9814 / Ley 26331), yellow = Category II (restricted use,
clearing requires authorization), green = Category III (clearing
permitted with permit).

Assess each outlined parcel: (1) describe the apparent current
land cover (continuous native scrub, partially cleared,
construction in progress, developed, or intact), (2) identify
any visual evidence of recent clearing or disturbance (bare soil,
access tracks, building pads, impervious surfaces), (3) for each
parcel showing disturbance, state whether the disturbance appears
consistent or inconsistent with its protection category — a
Category I parcel with fresh bare soil and a visible access track
is inconsistent, (4) assign an inspection priority.
Output as: [per-parcel assessment], [JSON: {parcels: [{parcel_id,
apparent_cover, disturbance_visible, zoning_consistent: bool,
inspection_priority: low|medium|high}]}]
```

**What this produces**

A triage list of parcels where satellite appearance is inconsistent with declared legal protection status. For the Secretaría de Ambiente de Córdoba, this is an enforcement prioritization tool: instead of inspecting all flagged NDVI change-detection alerts (the majority of which will be in Category III where clearing is permitted), inspectors focus on the subset flagged in Category I or II land. The VLM's contribution is the in-context legal reasoning — recognizing that fresh bare soil plus an access track is "clearing," and asserting the inconsistency with Category I protection — in a single inference pass over the image+overlay.

**Limitations**: The Ley 9814 zoning map has been revised multiple times; some revisions downgraded Category I land to II or III. The VLM should be prompted to flag cases where the boundary appears to have shifted or where the forest boundary and parcel boundary don't visually align. Category III clearing with a valid permit is indistinguishable from Category III clearing without a permit from satellite imagery — inconsistency flags for Category III should be suppressed unless the area of change is unusually large.

**Input data**: Sentinel-2 B04/B03/B02 true-color composite; Ley 9814 Córdoba native forest zoning shapefile (IDECOR / Secretaría de Ambiente de Córdoba); overlaid and rendered as a single image before submission.

---

### VLM Idea 12: DEM Hillshade + Burn Severity = Post-Fire Debris Flow and Erosion Hazard Screen

**Augments**: Córdoba Fire Idea 4 — extends the erosion risk assessment from per-pixel slope calculations to geomorphological scene reasoning

**The gap that VLMs fill**

Fire Idea 4 models post-fire erosion using RUSLE-based slope, soil erodibility, and cover-factor rasters — all computed from per-pixel operations. This produces an erosion susceptibility map but not a **terrain narrative**: it does not identify which hillslopes are likely debris-flow source areas, which channel reaches will concentrate the highest sediment loads, or which roads and infrastructure sit downstream of high-hazard terrain units. These are geomorphological judgments that require reading terrain morphology as a scene — concave hollows, convergent drainage, valley constrictions — not processing pixels independently.

Rendered DEM hillshades are visually legible to VLMs in a way that raw elevation arrays are not. A VLM given a hillshade approximates what a geomorphologist does when reading an aerial photograph: identifying concave source hollows, tracking drainage convergence, noting slope-break depositional zones.

**VLM approach**

Input: A DEM hillshade rendered with 2–3× vertical exaggeration (to accentuate terrain structure) covering the post-fire burn perimeter, with the dNBR burn severity classes overlaid semi-transparently: red = high severity, orange = moderate, uncolored = unburned or low severity. The hillshade is generated from the Copernicus GLO-30 DEM already in the satview pipeline.

Prompt structure:
```
This image shows a terrain hillshade of a burned area in the
Sierras de Córdoba, Argentina. Red and orange areas indicate
high and moderate-severity fire from the September 2020 fires.
The terrain is granite/gneiss hillslopes, typically 20–40°
gradient, with narrow stream channels cut into V-shaped valleys.
Post-fire, the first significant rainfall events (>20 mm/hour)
are expected to produce debris flows and erosion from burned
high-severity slopes.

Identify terrain features suggesting elevated post-fire erosion
or debris flow hazard: (1) concave hollows or bowl-shaped
depressions on steep slopes that would concentrate runoff —
note if they are also burned at high severity, (2) narrow valley
constrictions where channelized flow accelerates, (3) slope-break
points where a steep gradient flattens, suggesting deposition
zones — these are where debris would spread onto roads or into
stream channels, (4) any burned steep slopes draining directly
toward visible roads, buildings, or stream confluences.

Rate each identified zone as high/medium/low priority for
post-fire emergency monitoring.
Output as: [hazard assessment narrative], [JSON: {hazard_zones:
[{location_description, terrain_feature_type, burned: bool,
downstream_exposure: str, priority: high|medium|low}]}]
```

**What this produces**

A post-fire geomorphological hazard screen identifying which specific terrain units in the burn perimeter are most likely to generate debris flows during the first post-fire rain season. This is more targeted than the RUSLE-based raster because it identifies the terrain geometry — the specific hollows and channels that concentrate flow — rather than flagging all steep burned slopes uniformly. For emergency road maintenance crews and Los Molinos reservoir operations, knowing *which specific sub-catchments* are highest-hazard allows pre-positioning of equipment and sediment trapping infrastructure before the first rain event rather than after.

The DEM hillshade as primary visual input is the structural novelty: this application does not use satellite imagery at all — it uses a DEM-derived product already in the satview pipeline, processed in a way that is visually legible to VLMs but completely outside the spectral analysis workflow.

**Limitations**: The Copernicus GLO-30 DEM has ~30 m horizontal resolution; fine-scale features (individual gullies < 50 m wide) are not resolved. Hillshade illumination direction affects which features are visible — render with two illumination angles (NW and NE) and submit both chips. The VLM's hazard rating is qualitative and does not produce return-period estimates or debris-flow volumes.

**Input data**: Copernicus GLO-30 DEM hillshade rendered at 2–3× vertical exaggeration, two illumination angles; dNBR classified raster from post-fire burn severity analysis (Fire Idea 2); rendered as single overlay image before submission.

---

### VLM Idea 13: SAR + Optical Cross-Modal Synthesis During Cloud-Gap Periods [multi-source]

**Augments**: Córdoba Fire Ideas 1–3 and all monitoring applications requiring situational awareness during fire season

**The gap that VLMs fill**

All 12 prior VLM ideas use optical Sentinel-2 composites as primary input. But July–October fire season in the Sierras de Córdoba coincides with frontal cloud systems that can obscure optical imagery for 10–20 consecutive days — exactly the period when fire risk monitoring is most needed. During these gaps, Sentinel-1 SAR acquires every 6–12 days regardless of cloud cover.

No classifier trained on optical imagery can interpret SAR, and vice versa. A VLM holds both visual languages simultaneously: it can compare the last clear optical view against the latest SAR acquisition and reason about whether the SAR shows changes consistent with fire progression, flooding, or construction during the cloud gap. The value is not that SAR interpretation is as accurate as optical — it isn't — but that it maintains degraded-mode situational awareness during the exact monitoring blackouts that matter most operationally.

**VLM approach**

Input: Three panels side by side:
- Left: last cloud-free Sentinel-2 false-color composite (B08/B04/B03), date-labeled
- Center: most recent Sentinel-1 SAR pseudo-RGB from cloud-gap period (VV=R, VH=G, VV/VH ratio=B), date-labeled
- Right (optional): historical SAR baseline (median of same-season SAR from prior years) for comparison

Prompt structure:
```
These images show the same area in the Paravachasca valley /
Sierras de Córdoba, Argentina during a cloud-cover period
(optical data unavailable). Left: last clear optical view
([date], false-color NIR/R/G). Center: most recent SAR
acquisition ([date], VV/VH/ratio pseudo-RGB). Right (if
present): historical SAR baseline for same season.

In the SAR image: darker areas relative to the historical
baseline indicate backscatter decrease — in vegetated areas
this is consistent with fire, vegetation removal, or heavy
rain-down; brighter areas inconsistent with baseline may
indicate construction, flooding, or mechanical clearing.

Assess what may have changed since the last optical view:
(1) identify areas in the SAR showing significant backscatter
decrease relative to baseline, noting location and extent,
(2) assess whether changes are more consistent with fire
(vegetated areas darkening, possibly with bright char return),
flooding (smooth low backscatter in low-lying areas), or
construction (increased backscatter in previously vegetated
areas), (3) flag which areas should be prioritized for optical
verification at the next clear-sky acquisition.
Output as: [situation assessment narrative], [JSON: {cloud_gap_
duration_days: int, potential_changes: [{location, backscatter_
pattern, probable_cause: fire|flood|construction|seasonal|
unclear, verification_priority: high|medium|low}]}]
```

**What this produces**

Continuity of situational awareness during monitoring blackouts. For SPLIF, a cloud-gap SAR assessment identifying probable fire progression before the next clear optical acquisition allows pre-positioning of suppression resources rather than reacting once clouds clear. For Los Molinos reservoir, a SAR-flagged vegetation removal during a cloud gap triggers proactive turbidity monitoring. All cloud-gap assessments are marked provisional and require optical confirmation at the next clear acquisition — the VLM output is a hypothesis to verify, not a fact to act on.

**Limitations**: SAR interpretation is harder than optical, and VLM accuracy is lower. Wet soil after a heavy rain event produces backscatter decrease that resembles fire; distinguishing the two requires temporal context (was there a confirmed rain event in the ERA5-Land record during the gap?). The optional SAR baseline panel substantially improves discrimination. Never act on cloud-gap SAR assessments alone without optical confirmation.

**Input data**: Sentinel-2 last-cloud-free composite (B08/B04/B03); Sentinel-1 GRD IW VV/VH acquisition from cloud-gap period, processed to sigma naught and rendered as pseudo-RGB; optional SAR seasonal baseline median from same calendar weeks in prior years.

---

### VLM Idea 14: Planted Restoration Plot Visual Audit Against Stated Plan [multi-source]

**Augments**: Córdoba Fire Ideas 2 and 6, Anisacate Idea 3 — evaluates managed restoration against a known plan rather than natural recovery against an unknown baseline

**The gap that VLMs fill**

VLM Idea 1 monitors post-fire natural recovery: it observes what is happening without knowing what is supposed to happen. This idea monitors deliberate restoration — projects where NGOs or government programs planted specific native species at known locations with recorded planting dates, species mixes, and target canopy cover. The evaluation is not *"what is here?"* but *"does what is here match what was planned?"* — a plan-vs-reality reasoning task that requires the VLM to integrate text context (the restoration plan) with visual evidence (the satellite chip) simultaneously. No pixel classifier can do this.

Post-2020, multiple programs are actively restoring the Sierras: FVSA's *Bosques para el Futuro*, ACUDE's community restoration sites, municipal revegetation along roadsides, and CONICET/IMBIV native species plots. Each program has GPS-recorded plot boundaries, planting dates, and species targets — but annual field inspection covers only a fraction of plots given staff constraints.

**VLM approach**

Input: Current Sentinel-2 false-color vegetation composite (B08/B04/B03) of the restoration plot with its GPS boundary overlaid. The restoration plan details are passed as prompt text, not as an image.

Prompt structure:
```
This Sentinel-2 false-color image shows a restoration plot in
the Sierras de Córdoba, Argentina (outlined). Plot details:
- Location: [place name, slope aspect]
- Planting date: [month/year]
- Species planted: [e.g., Lithraea molleoides, Celtis ehrenbergiana,
  Condalia microphylla — native Bosque Serrano shrubs, deciduous]
- Target canopy cover at 2 years post-planting: ~30–40%
- Image date: [date, season]

In this false-color composite, successfully establishing native
deciduous shrubs appear as irregular reddish patches (reduced
intensity in winter, higher in summer). Ligustrum competition
appears as uniformly dense bright green. Bare soil or planting
failure appears grey/tan.

Assess: (1) what fraction of the outlined area appears established
(irregular reddish-green cover) vs. bare or failed? (2) is the
cover spatially uniform or are there distinct areas of success
and failure — describe the spatial pattern, (3) does any portion
show the dense uniform green texture consistent with Ligustrum
outcompeting the planted natives? (4) does apparent cover fraction
appear consistent with the stated 2-year target? (5) what
conditions are ambiguous and require field verification?
Output as: [restoration status assessment], [JSON: {apparent_
establishment_fraction: str, uniform_cover: bool, ligustrum_
competition_suspected: bool, on_track: bool|uncertain, field_
verification_needed: bool, primary_concern: str}]
```

**What this produces**

A remote monitoring capability for restoration programs that currently lack staff capacity to visit all plots annually. Plots flagged as potentially failing (low apparent establishment, suspected *Ligustrum* competition, significant bare areas) are prioritized for field inspection; plots appearing on-track are monitored by satellite until the next scheduled site visit. This is directly actionable for NGO project reporting to donors and for government-funded programs with compliance monitoring requirements.

The text-context integration is the structural novelty: the VLM evaluates the satellite image *against the stated plan*. A low-NDVI result in winter is interpreted differently for a plot planted 6 months ago (seedlings are small — this is expected) vs. one planted 3 years ago (low cover at 3 years is a failure signal). The planting date and target cover provided as text context shape the VLM's interpretation in a way that no image-only classifier can replicate.

**Limitations**: At 10 m resolution, individual seedlings in their first year are below the detection limit — plots less than 18 months post-planting will show little interpretable signal. Species-level discrimination (are these the planted *Lithraea* or volunteer *Ligustrum*?) is not reliable from Sentinel-2 alone; field verification remains essential for any compliance report. Results depend on the accuracy of the plan text in the prompt — incomplete or incorrect plan information degrades the quality of the plan-vs-reality assessment.

**Input data**: Sentinel-2 B08/B04/B03 false-color composite, current date; restoration plot boundary from project GPS records; project metadata (species, planting date, area, target cover) provided as prompt text.

---

## 4. Broader Córdoba / Argentina Extensions (Secondary)

### VLM Extension 1: Gran Chaco Illegal Clearing Scene Interpretation

**Augments**: Argentina Idea 1

Traditional Chaco clearing detection produces change alerts at 10 m. VLMs add the interpretive step: for each alert polygon, a bi-temporal chip pair with the clearing geometry highlighted allows the VLM to distinguish machinery clearing patterns (straight edges, systematic fill strips, internal access roads progressing from one edge) from fire clearing (irregular edges, char texture, no systematic internal roads). This distinction is legally critical — intentional mechanical clearing in Category I forest is a different offense than escaped agricultural fire, and the two produce different visual signatures.

Additionally, VLMs can scan multi-date Sentinel-2 composites of Chaco concession boundaries and narrate whether the clearing appears to have started before, during, or after the permitted window visible from the temporal sequence — a legally admissible characterization that traditional pixel methods can date but cannot narrate in the form enforcement officers need.

---

### VLM Extension 2: Post-Fire Vegetation Recovery Reporting Across the Full Sierras

**Augments**: Córdoba Fire Idea 2, statewide

At provincial scale, a VLM-assisted reporting pipeline can generate annual fire recovery bulletins for each of the major fire perimeters of 2020 and 2022. For each perimeter (~20–30 across Córdoba), a standardized chip set (pre-fire, 1-year-post, 2-year-post, current) is submitted to a VLM with a structured prompt requesting a recovery status summary. The outputs are compiled into an annual bulletin — replacing what would require a province-wide field survey program — for distribution to SPLIF, the Secretaría de Ambiente, and the conservation NGO network.

This is a workflow automation application: the VLM is doing the same interpretive work a trained analyst would do when reviewing image composites, at a fraction of the time and cost, with human review maintained at the bulletin compilation stage rather than the individual perimeter stage.

---

### VLM Extension 3: Patagonian Steppe Degradation State Rapid Classification

**Augments**: Argentina Idea 2

In the Patagonian steppe, the ecologically meaningful distinction is between bare interspace (degraded) and shrub crown cover (intact). At 10 m, this sub-shrub spatial structure is resolvable as texture — intact steppe shows a fine salt-and-pepper pattern (shrub crowns against soil); degraded steppe shows smooth, continuous bare soil. A VLM can classify this texture distinction from true-color composites, providing a rapid structural degradation score without requiring the multi-year Rain Use Efficiency analysis. This is a complementary tool to the quantitative RUE method — VLM texture classification can rapidly screen large Patagonian areas to identify the most severely degraded zones before the full time-series analysis is applied.

---

### VLM Extension 4: Paraná Delta Fire Attribution Narrative

**Augments**: Argentina Idea 3

The Delta fire analysis (Argentina Idea 3) requires distinguishing deliberate management burns (small, starting at island edges, propagating across recently dried vegetation) from accidental or escaped fires. A VLM given a time-series strip of SAR pseudo-RGB chips showing fire progression on a Delta island can reason about the spatial pattern of ignition and spread — *"the fire appears to have started along the island's eastern edge and progressed inward, consistent with a deliberate burn set from the levee, rather than a lightning ignition from the interior"* — in a way that no per-pixel analysis can replicate. This narrative evidence, if consistent with other indicators (season, weather, land tenure), contributes to the attribution case.

---

## 5. Recommended Models and Practical Pipeline

### 5.1 Recommended starting models

| Use case | Recommended model | Rationale |
|----------|------------------|-----------|
| General scene description, change narration | Claude Sonnet 4.x or Gemini 1.5 Flash | Strong multimodal reasoning, structured output, long context for multi-image strips |
| High-stakes reporting (SPLIF incident reports) | Claude Opus 4.x or Gemini 1.5 Pro | Higher accuracy on complex spatial reasoning; reduced hallucination rate |
| High-volume screening (triage of 100s of alerts) | Gemini 1.5 Flash or Qwen2-VL (open-weight) | Speed and cost; adequate accuracy for triage where human review follows |
| On-premise / air-gapped deployment | LLaVA-NeXT (34B) or InternVL2-26B | No API call required; acceptable performance for structured classification |

### 5.2 Pipeline integration with satview

The satview ingestor pipeline (`bin/download.py`, `satview/quality.py`) already produces per-date GeoTIFFs at the AOI CRS and 10 m resolution. Adding a VLM inference step requires three new components:

**`satview/vlm_prep.py`** — chip rendering:
```python
def render_chip(
    bands: list[str],         # e.g., ["B04", "B03", "B02"]
    location: str,
    date_str: str,
    center_xy: tuple,         # (lon, lat) in AOI CRS
    chip_size_px: int = 256,
    stretch: str = "p2_p98",  # percentile stretch per band
    output_format: str = "jpeg",
) -> str:
    """Render a false-color chip from the satview cache as a JPEG/PNG
    suitable for VLM input. Returns path to rendered chip."""

def render_bitemporal_pair(
    bands: list[str],
    location: str,
    date_before: str,
    date_after: str,
    center_xy: tuple,
    chip_size_px: int = 256,
) -> str:
    """Render side-by-side before/after chips as a single wide image."""

def render_phenological_strip(
    location: str,
    pixel_xy: tuple,
    years: list[int],
    winter_months: tuple = (6, 8),   # June–August
    summer_months: tuple = (12, 2),  # Dec–Feb
    chip_size_px: int = 128,
) -> str:
    """Render a horizontal strip of winter/summer chip pairs for VLM
    phenological analysis."""
```

**`satview/vlm_inference.py`** — model invocation:
```python
def query_vlm(
    images: list[str],        # paths to rendered chips
    prompt: str,
    model: str = "claude-sonnet-4-6",
    expected_json_keys: list[str] = None,  # validate output structure
    max_tokens: int = 1024,
) -> dict:
    """Submit image(s) + prompt to VLM API. Parse JSON output if
    expected_json_keys provided. Return raw text + parsed dict."""
```

**`bin/vlm_report.py`** — CLI entry point:
```
python bin/vlm_report.py LOCATION DATE REPORT_TYPE [OPTIONS]

REPORT_TYPE options:
  fire-recovery       Post-fire recovery visual assessment
  wui-expansion       WUI expansion and risk narration
  change-triage       Classify a batch of NDVI change alerts
  reservoir-water     Reservoir water quality visual triage
  riparian            Riparian corridor integrity assessment
  historical-baseline Compare historical aerial/map photo against current satellite
  photo-validate      Classify ground photo and cross-validate against satellite chip
  zoning-audit        Screen parcels for zoning-vs-reality inconsistencies
  debris-hazard       Post-fire geomorphological hazard screen from DEM hillshade
  cloud-gap-sar       Cross-modal SAR + optical synthesis during cloud-cover periods
  restoration-audit   Visual audit of restoration plots against stated plan

Options:
  --model MODEL       VLM model to use (default: claude-sonnet-4-6)
  --alert-file FILE   GeoJSON of change alerts for change-triage mode
  --output-dir DIR    Output directory for rendered chips and reports
  --format TEXT|JSON  Output format (default: both)
```

### 5.3 Cost and latency estimates

At current API pricing (approximate as of early 2026):

| Model | Per-image cost (API) | Latency per query |
|-------|---------------------|------------------|
| Claude Sonnet 4.x (multi-image) | ~$0.01–0.05 | 3–8 s |
| Gemini 1.5 Flash (multi-image) | ~$0.005–0.02 | 2–5 s |
| Claude Opus 4.x | ~$0.05–0.20 | 5–15 s |
| Local InternVL2-26B (A100 GPU) | ~$0 API cost + compute | 8–20 s |

For the Paravachasca applications, the annual volume is manageable: ~52 Sentinel-2 acquisitions/year × AOI × a few dozen chip queries per acquisition ≈ hundreds to low-thousands of API calls/year. At Sonnet pricing, annual API cost is in the range of $10–100 — negligible relative to the value of the reporting outputs.

### 5.4 Validation protocol

All VLM outputs in the satview pipeline should be logged with the following fields:
- `image_paths`: paths to the chips submitted
- `prompt_version`: semantic version string for the prompt template
- `model_id`: exact model version used
- `raw_response`: full text response from the model
- `parsed_json`: structured output if applicable
- `human_reviewed`: boolean, set to True after a human has reviewed and approved/corrected the output
- `correction_notes`: any corrections made by the reviewer

Periodic validation batches — reviewing 20–30 randomly sampled outputs per report type per quarter — provide an ongoing accuracy estimate that tracks model performance over time and catches prompt drift when new model versions change behavior.

---

## 6. How This Document Relates to `application_ideas.md`

The ideas in `application_ideas.md` are grounded in what multi-year spectral time series uniquely enable: anomaly detection against statistical baselines, trend decomposition, recovery dynamics, compound event attribution, and phenological fingerprinting. Those capabilities remain foundational — VLMs do not replace them.

The ideas in this document add a layer on top: the VLM takes the output of the spectral analysis (a classified raster, a change-detection alert, a composite image) and produces a human-legible interpretation. The two layers are complementary:

- **Spectral analysis answers**: *Where did NDVI decrease by how much, relative to what historical baseline?*
- **VLM answers**: *What does this decrease look like, what does it mean in context, and what should be done about it?*

Neither layer is sufficient alone. The spectral layer without interpretation produces maps that stakeholders cannot use. The VLM layer without the spectral analysis produces narratives that are not grounded in quantitative measurement. The combination produces operational, communicable, and scientifically grounded monitoring products.

---

## References

Kuckreja, K., Danish, M.S., Naseer, M., Khan, A., Khan, F.S. & Khan, M.H. (2024). GeoChat: Grounded Large Vision-Language Model for Remote Sensing. *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 27831–27840.

Zhang, Y., Gu, Y., Chen, Z., Yin, L., Wang, H. & others (2024). RSGPT: A remote sensing vision language model and benchmark. *arXiv preprint arXiv:2307.15266*.

Li, C., Li, C., Chen, Z., Wang, J., Pu, T., Qin, X., Zhu, J., Liu, X., Meng, H., Ai, B. & others (2023). LLaVA-Med: Training a large language-and-vision assistant for biomedicine in one day. *Advances in Neural Information Processing Systems*, 36.

Tecco, P.A., Gurvich, D.E., Diaz, S., Pérez-Harguindeguy, N. & Cabido, M. (2010). Positive interactions between invasive plants: The influence of *Pyracantha angustifolia* on the recruitment of native and exotic woody species. *Austral Ecology*, 35(5), 534–543.

Zak, M.R., Cabido, M., Cáceres, D. & Díaz, S. (2008). What drives accelerated land cover change in central Argentina? *Biotropica*, 40(2), 206–213.

All fire regime, vegetation, and hydrology references cited in `application_ideas.md`, `fire_risk_map_design.md`, and `paravachasca_fire_history.md` are incorporated by reference as the ecological and methodological grounding for the applications above.
