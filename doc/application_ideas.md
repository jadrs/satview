# Challenging Applications of Long-Interval Sentinel Time Series — Argentina

**A literature-informed survey of problems where persistent, high-cadence Earth observation records are not just useful — but the only viable path to a solution.**

Argentina spans 3.7 million km², from subtropical cloud forests in the Yungas to Patagonian cold desert and Andean glaciers. It is home to one of the world's most intensively farmed plains (the Pampas), one of the world's fastest-deforesting dry forests (the Gran Chaco), a hyperactive volcanic arc, and some of South America's most rapidly degrading drylands. Each of these environments poses monitoring challenges that are structurally unsolvable without persistent satellite time series.

---

## Framing: What makes a long time series irreplaceable?

A single satellite image captures a state. A time series captures a *process*. The scientific value of a long Sentinel archive arises from several properties that cannot be replicated by field campaigns, aerial surveys, or short observation windows:

1. **Anomaly detection against statistical baselines** — distinguishing genuine change from natural variability requires years of normal behavior to define "normal."
2. **Trend decomposition** — slow secular trends (millimeters of subsidence per year, 0.1 NDVI units per decade) are only recoverable when the time series is long relative to the signal period.
3. **Recovery dynamics** — understanding how fast an ecosystem returns to baseline after disturbance requires tracking it through multiple recovery cycles.
4. **Compound event attribution** — separating the effects of two stressors (e.g., drought + overgrazing, flood + fire) requires independent temporal signatures.
5. **Phenological fingerprinting** — the annual cycle of vegetation, water, and soil is a high-dimensional signature; anomalies become detectable only when the expected cycle is well characterized.

Sentinel-2 (10 m optical, 13 bands, ~5-day revisit since 2015/2017) and Sentinel-1 (C-band SAR, ~6-day revisit, all-weather/night capable) together provide a globally consistent record now spanning a decade. The ideas below are chosen specifically for Argentina's territory and its most pressing environmental and social challenges.

---

## Idea 1: Detecting Illegal Native Forest Clearing Under Law 26331 (Gran Chaco and Yungas)

### The problem
Argentina's Law 26331 (Ley de Bosques Nativos, 2007) mandated that each province produce a forest zoning map classifying native forest into three protection categories: Category I (red, no clearing), Category II (yellow, sustainable use only), Category III (green, clearing permitted with authorization). In practice, illegal clearing in Category I and II land has continued. Between 2007 and 2022, Argentina lost over 3 million hectares of native forest, a large share of it in legally protected categories (UMSEF/MAyDS monitoring reports). The Gran Chaco — Argentina's share of the world's second-largest dry tropical forest — is being converted to soybean, corn, and cattle at rates comparable to the Brazilian Amazon relative to its size.

### Why a time series is irreplaceable
Illegal clearing events are discrete in time but their legality depends on which zoning category they occur in — information that requires cross-referencing the clearing date against the provincial zoning maps that have themselves been revised and sometimes downgraded under political pressure. A long Sentinel-2 time series enables: (a) dating each clearing event to within ~5 days using change-point detection on NDVI/EVI/SWIR stacks, (b) tracking re-clearing of areas where secondary vegetation had recovered, exposing repeated violations, (c) detecting the preparatory phase — boundary burning, fence installation visible in SAR — before the bulk clearing, giving enforcement an early warning window.

The critical distinction from a single-image analysis is that legal clearing in Category III requires a permit with a specific date range. A time series can confirm whether clearing commenced before, during, or after the permitted window — evidence that cannot be fabricated. A snapshot cannot.

### Why other means fail
CONAE (Argentina's space agency) operates SAOCOM (L-band SAR) and has access to MODIS/Landsat data, and UMSEF produces annual deforestation statistics. But annual statistics are not enforcement tools: they arrive 12–18 months after the clearing event, too late for legal prosecution in most provincial jurisdictions. Near-real-time monitoring at 10 m resolution that generates dated, georeferenced evidence usable in provincial courts requires the Sentinel-2 archive. Commercial Planet imagery fills the gap temporally but is not freely available to underfunded provincial environmental agencies (UFEMAs).

### Key open challenges
- **Phenological confusion with seasonal dry forest**: Chaco dry forest sheds leaves in the dry season, causing NDVI drops that mimic clearing. A time series that has characterised the full annual cycle at each pixel can distinguish clearing (abrupt, permanent) from senescence (gradual, reversible). A single-season image cannot.
- **Progressive degradation vs. outright clearing**: Many violations do not involve complete clearing — selective logging, high-grading (removing large trees), and wood charcoal extraction degrade forest without eliminating it. These produce partial NDVI reduction and SAR backscatter decrease that require time-series analysis to detect against the phenological baseline.
- **Re-zoning as legalization**: Some provinces have downgraded Category I land to II or III after the fact. Cross-referencing the Sentinel time series with a historical record of provincial zoning shapefiles (timestamped) is necessary to identify whether a clearing was legal at the time it occurred.

### Sentinel data involved
Sentinel-2 B08/B11/B04 (false color, SWIR-NIR), EVI time series for phenology; Sentinel-1 VV/VH for detection under haze and for pre-clearing infrastructure.

---

## Idea 2: Patagonian Steppe Desertification Dynamics and Grazing Pressure Attribution

### The problem
Patagonia is one of the world's largest ongoing dryland degradation events. Introduced sheep, brought from the late 19th century, have reduced native perennial grass and shrub cover over ~55 million hectares. The degradation is patchy — some areas are severely denudated, others maintain cover — creating a mosaic that coarse-resolution satellites cannot resolve. The resulting dust emission from degraded surfaces exports tens of millions of tonnes of mineral aerosol annually toward the South Atlantic (Gassó & Stein 2007, *JGR Atmospheres*). More critically, the degradation is largely invisible to national policy: Argentina lacks a national-scale, consistently updated desertification map below MODIS resolution.

### Why a time series is irreplaceable
The Patagonian steppe is genuinely difficult: precipitation is low, interannual variability is high (ENSO and SAM drive 30–50% rainfall anomalies between years), and the vegetation response to rainfall — the Rain Use Efficiency (RUE) baseline — must be estimated from multi-year data before deviations from it can be attributed to grazing. With fewer than 5 years of data, a drought year is indistinguishable from degradation. With 9+ years of Sentinel-2 data, the rainfall-NDVI relationship at each 10 m pixel can be parameterized, and pixels whose NDVI is chronically below the rainfall-predicted expectation can be identified as degraded.

At 10 m, Sentinel-2 resolves individual shrubs and the bare soil interspace between them. The ratio of shrub crown area to bare soil at sub-hectare scale is the most ecologically meaningful measure of Patagonian degradation (León & Aguiar 1985, *Vegetatio*) — but it is invisible at 30 m (Landsat) or 250 m (MODIS). The Sentinel-2 time series is therefore the first dataset capable of implementing this ecological indicator at Patagonian scale.

### Why other means fail
Field-based degradation assessments (LADA methodology, ERosion monitoring) require trained surveyors at sample points. The density of points required to map the full Patagonian steppe with adequate spatial precision exceeds the capacity of any national program. The existing SAGyP desertification map (1990s) has not been updated at equivalent resolution. Landsat provides temporal depth (back to 1984) but not the 10 m spatial resolution needed to resolve shrub/interspace structure.

### Key open challenges
- **Wind erosion vs. grazing as causes**: Both overgrazing and aeolian erosion produce similar bare-soil expansion. SAR (sensitive to surface roughness) combined with Sentinel-2 can partially discriminate: aeolian deflation produces smooth, sorted surfaces; trampling produces rougher, compacted surfaces. Multi-temporal Sentinel-1 backscatter anisotropy may encode this difference.
- **Shrub encroachment as a degradation indicator**: In degraded Patagonian grasslands, palatable perennial grasses are replaced by unpalatable shrubs — a process that does not necessarily reduce total NDVI but does reduce productivity for livestock and wildlife. Sentinel-2 red-edge bands (B05, B06, B07) provide canopy structural information that may distinguish grass-dominated from shrub-dominated cover even at equivalent NDVI values.
- **Attribution to ENSO cycles vs. permanent loss**: A severe drought can produce a NDVI deficit that persists 2–3 years before vegetation recovers. The time series must be long enough to observe post-drought recovery trajectories and identify areas that do not recover — those are the truly degraded pixels.

---

## Idea 3: Paraná River Delta — Fire, Flooding, and Ranching Pressure on a Megafloodplain

### The problem
The Paraná Delta (~1.7 million ha in Entre Ríos, Buenos Aires, and Santa Fe) is one of South America's most ecologically significant wetlands. Its fire regime has been transformed by large-scale cattle ranching: during the 2020 drought (driven by La Niña), fires burned over 800,000 hectares of delta islands — the worst fire season on record — emitting enough smoke to blanket Buenos Aires and Montevideo for weeks. The fires are directly linked to ranching practices: cattle are grazed on delta islands, vegetation is deliberately burned to stimulate fresh grass growth, and the artificial drainage of islands reduces fuel moisture. The 2020 event prompted national legislation (Ley del Humedales debate), but without a persistent monitoring system, neither enforcement nor ecological recovery can be tracked.

### Why a time series is irreplaceable
The Delta is a dynamic landscape: water levels oscillate seasonally with the Paraná's discharge (itself driven by rainfall 3,000 km upstream in Brazil), and the vegetation responds to this flooding cycle with a predictable phenological signature. Fire detection in this context requires knowing whether a fire occurred during a normal dry period vs. an anomalously dry drought — a distinction that requires at least 5 years of baseline hydrology. Similarly, post-fire recovery trajectories determine when a burned island has re-accumulated enough fine fuel to be fire-prone again — typically 3–5 years. A single image cannot tell you whether an island was burned 6 months or 4 years ago.

Sentinel-1 SAR is critical here: the Delta is cloud-covered or haze-obscured frequently during fire season, rendering optical imagery useless precisely when conditions are most dangerous. SAR backscatter over flooded vegetation (double-bounce from water beneath plant canopy) is a sensitive indicator of inundation depth and vegetation structure simultaneously.

### Why other means fail
CONAE's SEQUIA and SAOCOM provide SAR data but at coarser resolution (25 m) and without the temporal density of Sentinel-1. MODIS fire detection (FIRMS) identifies active fires but cannot map burn perimeters below 500 m resolution or quantify vegetation recovery. Ground-level monitoring on delta islands requires boat access during flooding and is simply not sustained at the spatial density needed. The combination of 10 m optical + 10 m SAR at weekly cadence is unique to the Sentinel constellation.

### Key open challenges
- **Distinguishing fire from flood-driven vegetation collapse**: An island that floods deeply may show the same SAR backscatter signature as a recently burned one. Multi-temporal analysis combining the pre-event optical state (NDVI, moisture) with the temporal pattern of SAR change can discriminate fire from flood.
- **Illegal burning attribution**: Fires deliberately set for ranching purposes are typically smaller, start at island edges, and propagate across vegetation that has not been recently flooded. A time series that encodes the fire frequency per pixel (number of burn events since 2015) can identify the most persistently burned areas, consistent with sustained anthropogenic ignition rather than accidental or natural fire.
- **Hydrological regime change tracking**: The Paraná's discharge regime is changing as Brazilian agriculture (soy, sugarcane) expands across the upstream basin, altering evapotranspiration and runoff. Long-term Sentinel data combined with Paraná gauge records could attribute changes in Delta flooding frequency to upstream land use change — a problem currently studied only with hydrological models, not satellite observations.

---

## Idea 4: Andean Volcanic Unrest Monitoring — Copahue, Domuyo, and the Southern Volcanic Zone

### The problem
The Southern Volcanic Zone (SVZ) of the Andes spans ~1,400 km along Argentina's western border and contains at least 70 potentially active volcanoes, of which only ~15 have any permanent seismic or deformation monitoring (OVDAS/Chile; OVARN/Argentina). Recent unrest events include: Copahue (ongoing since 2012, erupted 2012–2016), Domuyo (caldera system with documented geothermal unrest 2017–2019, measured by InSAR; Walter et al. 2021, *JGR Solid Earth*), Planchón-Peteroa (erupted 2010–2011), Tromen (unknown state), and Peteroa/Azufre. Populations in Neuquén, Río Negro, and Mendoza provinces live within hazard zones of multiple unmonitored volcanoes.

### Why a time series is irreplaceable
InSAR (Interferometric SAR) detects surface deformation at millimeter precision by comparing the phase of two SAR acquisitions. A single interferogram captures the deformation between two dates; a time series of hundreds of interferograms, processed with PS-InSAR or SBAS methods, separates magmatic inflation/deflation from seasonal thermal effects, atmospheric phase delays, and snow loading. Detecting precursory unrest — deformation beginning 6–24 months before an eruption — is impossible without a long, dense time series against which acceleration can be measured.

The Sentinel-1 archive now contains ~9 years of 12-day repeat-pass C-band data over the entire SVZ. Multiple published studies have identified previously unknown deformation at SVZ volcanoes using exactly this approach (Euillades et al. 2017, *JGR*; Vitale et al. 2021, *Remote Sensing*), demonstrating that the data is sufficient for detection but that systematic monitoring has not been implemented.

### Why other means fail
Installing and maintaining a GPS/tiltmeter/seismic network on a remote Andean stratovolcano at 2,000–4,000 m elevation involves helicopter logistics, battery/solar systems in extreme cold, and telemetry costs that run $200,000–$500,000 per station. For the ~55 unmonitored SVZ volcanoes on the Argentine side, this is structurally infeasible within existing SEGEMAR/INPRES budgets. InSAR using free Sentinel-1 data provides sub-centimeter deformation sensitivity at no marginal cost per volcano.

### Key open challenges
- **Vegetated flank decorrelation**: The Valdivian temperate rainforest that covers the lower flanks of SVZ volcanoes (Lanín, Copahue, Tromen) causes rapid temporal decorrelation of SAR phase, reducing InSAR coherence and limiting PS density precisely on the flanks most critical for monitoring. Distributed Scatterer InSAR (DS-InSAR) methods that exploit non-coherent pixels can partially recover signal in vegetated areas but require processing stacks of 50+ interferograms.
- **Snow and ice phase contributions**: Seasonal snowpack on Andean summits adds and removes load, causing elastic deformation that is indistinguishable from shallow magmatic inflation without a long time series to characterize the annual cycle. Only after 3–4 annual cycles is the seasonal elastic component well enough characterized to detect a superimposed magmatic trend.
- **Cross-border data sharing**: Many SVZ volcanic systems straddle the Argentina–Chile border. OVDAS (Chile) has more developed monitoring capacity for the Chilean flanks. A Sentinel-based system could provide Argentina with independent monitoring that complements, rather than competes with, Chilean infrastructure — but requires interoperability protocols between SEGEMAR and OVDAS.

---

## Idea 5: Pampas Soil Organic Carbon Dynamics Under Agricultural Transition

### The problem
The Argentine Pampas (~54 million ha) is one of the world's three most productive agricultural regions, alongside the US Corn Belt and the North China Plain. Since the 1990s, Argentine agriculture has undergone a radical transformation: the adoption of no-till (siembra directa) expanded from 5% of area in 1990 to ~80% today — initially celebrated as a soil health revolution. However, the simultaneous shift to soybean monoculture (which produces low-residue biomass) has worked against soil organic carbon (SOC) accumulation in many areas. Multiple long-term field trials show diverging SOC trajectories depending on rotation complexity and residue management, but these results come from a handful of experimental sites (INTA Marcos Juárez, Pergamino, Rafaela) that are not representative of the Pampas as a whole.

Determining whether Argentine agriculture is net building or net depleting SOC at Pampas scale — a question with large implications for Argentina's NDC (Nationally Determined Contribution) commitments and nascent agricultural carbon markets — requires a monitoring approach that can reach every field.

### Why a time series is irreplaceable
Soil organic carbon is spectrally active in the visible-NIR-SWIR range only when exposed at the surface — during the window between harvest and sowing, or during fallow periods. In the Pampas, this window ranges from 2 weeks to 3 months depending on rotation and zone. A single Sentinel-2 acquisition per year has a low probability of catching the correct phenological window at every field. A 9-year Sentinel-2 archive at ~5-day revisit generates dozens to hundreds of bare-soil observations per field, enabling robust spectral compositing that is statistically independent of the specific acquisition dates.

The temporal change in these composites — comparing bare-soil reflectance from 2015–2018 against 2021–2024 at per-field scale — encodes SOC dynamics. Fields that have adopted diverse rotations or cover crops should show measurable spectral darkening (higher organic matter); fields in continuous soy monoculture may show lightening. No other dataset provides this combination of 10 m spatial resolution, consistent spectral calibration, and temporal depth over the full Pampas.

### Why other means fail
Direct soil sampling: at $200–$500 per composite sample, mapping all 54 million ha at 1-sample-per-500-ha resolution would cost $50–$200 million per measurement cycle — economically infeasible. INTA's national soil monitoring network (Red de Sitios de Referencia) has ~200 permanent sites — sufficient to validate but not map. Airborne soil survey campaigns exist for specific regions but are not repeated at the frequency needed to detect decade-scale trends.

### Key open challenges
- **Separating SOC from moisture and roughness**: Soil reflectance at any given moment encodes moisture content, surface roughness (tillage state), residue cover, and SOC simultaneously. Multi-temporal compositing addresses moisture and roughness by averaging over many observations at different soil conditions, but requires that the archive contains observations under both wet and dry conditions — now feasible with 9 years of data.
- **Crop rotation mapping as prerequisite**: The SOC signal depends on what has been grown. Fields in continuous soy have a different mean bare-soil exposure window than wheat/soy double-crop or corn/soy rotations. Accurate crop-type mapping from the Sentinel-2 phenological time series (NDVI seasonal shape discriminates crop types) is necessary to stratify the SOC retrieval model.
- **Carbon credit MRV**: Argentina's REDD+-equivalent framework for agricultural soils (Sistema Nacional de Verificación de Reducción de Emisiones) is under development. A Sentinel-based SOC monitoring system could provide the MRV infrastructure for field-scale carbon credits — but requires calibration against INTA's soil survey network and independent validation before it would be acceptable to voluntary carbon markets.

---

## Idea 6: Andean Glacier Retreat and Water Security for Cuyo and NOA

### The problem
Glaciers and periglacial formations (rock glaciers, permafrost) in the Argentine Andes provide the dry-season freshwater supply for Mendoza, San Juan, La Rioja, and parts of Jujuy and Salta — cities and agricultural regions that would have no reliable summer water without glacial melt. Argentina's Ley de Glaciares (26639, 2010) mandates a national glacier inventory and prohibits activities that affect glacial and periglacial zones, but implementation has been uneven. More critically, the inventory (ING, administered by IANIGLA/CONICET) was last comprehensively updated from satellite data in 2018 and cannot keep pace with the rate of glacial change, which has accelerated markedly in the 21st century.

### Why a time series is irreplaceable
Glacier mass balance — the difference between accumulation (snowfall) and ablation (melt) — cannot be directly measured by a single image. The equilibrium line altitude (ELA), the snowline at end-of-summer, is the most accessible proxy: it separates the accumulation zone (where snow survives summer) from the ablation zone (where all snow melts, exposing bare ice or rock). A time series of Sentinel-2 end-of-summer acquisitions (March–April for the Argentine Andes) tracks the ELA year by year, enabling mass balance estimation through the AAR (Accumulation Area Ratio) method.

More critically, the *interannual variability* of ELA correlates with ENSO and PDO cycles. A long time series is essential to separate a single anomalous melt year from a long-term ELA trend. With only 3–4 years of data, any trend estimate has large uncertainty; with 9 years, the ENSO-forced variance can be removed, leaving the climate-forced secular trend visible.

Sentinel-1 SAR detects wet snow (which absorbs microwave radiation, reducing backscatter) and dry snow (which is partially transparent to C-band), enabling snowline mapping even through cloud cover — critical in the west-facing Andes where cloud frequency peaks in August–September (the pre-summer period most important for accumulation assessment).

### Why other means fail
Mass balance field campaigns on Argentine glaciers (Zongo-style glaciological mass balance measurements) exist at only 3–4 sites nationally (Echaurren Norte being the best-maintained). Extrapolating from these to the ~8,500 glaciers in the ING inventory is not scientifically defensible given the known variability in aspect, elevation, and precipitation across the Andes. Airborne or ground-penetrating radar surveys provide ice thickness data but are not repeated routinely. Only satellite time series can provide annual mass balance proxies across all inventoried glaciers.

### Key open challenges
- **Rock glacier discrimination**: Rock glaciers — debris-covered ice bodies — are hydrologically significant and legally protected under the Ley de Glaciares, but are spectrally similar to normal talus slopes. Multi-temporal InSAR (Sentinel-1) detecting creep velocities of 0.1–1 m/yr distinguishes active rock glaciers (moving) from inactive debris slopes, but requires high phase coherence over decades. The combination of Sentinel-1 InSAR velocity and Sentinel-2 thermal anomalies (periglacial areas are slightly cooler) may enable Argentina's first nationally consistent rock glacier activity map.
- **Proglacial lake growth and outburst risk**: As glaciers retreat, they leave moraine-dammed lakes that can fail catastrophically (GLOFs). Sentinel-2 time series can track the growth of proglacial lakes year by year, and Sentinel-1 can detect moraine instability through InSAR. Several proglacial lakes in Mendoza and Neuquén provinces are growing rapidly and have received no risk assessment.
- **Mining activity in periglacial zones**: The Ley de Glaciares prohibits mining in periglacial zones, but the definition of "periglacial" is contested. A time series of Sentinel-1 permafrost-sensitive backscatter anomalies and Sentinel-2 surface disturbance could provide objective evidence for enforcement proceedings — a use case already tested in the San Juan province disputes over Pascua-Lama and Veladero.

---

## Idea 7: Informal Settlement Expansion in Greater Buenos Aires and Flood Risk Exposure

### The problem
Greater Buenos Aires (AMBA) has approximately 4.5 million residents living in villas miseria and asentamientos informales — informal settlements that house roughly 22% of the metropolitan population and are disproportionately located on low-lying land along the Reconquista, Matanza-Riachuelo, and Luján river floodplains. These areas flood regularly (2013, 2016, 2018, 2023 were all major events in the AMBA). The problem compounds itself: as formal housing costs rise, settlement expands further into flood-prone zones, increasing exposure faster than infrastructure investment can respond.

The national urban planning framework (Plan Belgrano, RENABAP registry) attempts to map informal settlements, but the RENABAP data is static — it describes the settlement as it existed at a point in time — and is not updated at the cadence of actual expansion, which can be months. Infrastructure planning (water lines, sewage, roads, flood drainage) that is based on stale settlement maps systematically underserves the newest, most vulnerable residents.

### Why a time series is irreplaceable
The built signature of informal settlements in Sentinel data is distinctive: high SAR backscatter (dense zinc/zinc-aluminum roofing at random orientations produces strong double-bounce return), low NDVI, and characteristic 10 m texture patterns. But detecting *new* construction requires comparing against a prior state. The Sentinel-2 + Sentinel-1 archive since 2015–2017 now provides a 9-year record of AMBA's informal periphery — enough to date the onset of each new settlement cluster, map its expansion trajectory, and project its growth rate.

Critically, the same time series encodes flood exposure: Sentinel-1 SAR maps flood inundation extent during flood events regardless of cloud cover, and the temporal record of inundation events at each pixel (how many times, how deeply, for how long) provides an objective flood exposure score at 10 m resolution. Overlaying this with settlement expansion trajectories reveals which newly settled areas are accumulating flood risk — actionable information for municipal disaster risk reduction planning.

### Why other means fail
INDEC census data is collected every 10 years. RENABAP surveys are conducted intermittently. Municipal urbanization offices in the 40+ municipalities of the AMBA have neither the capacity nor the budget to conduct routine aerial surveys. High-resolution commercial imagery (DigitalGlobe, Airbus) is available but not freely accessible to cash-constrained municipal governments. The Sentinel archive, freely available and globally consistent, is the only data source from which a continuously updated informal settlement monitoring system for AMBA could be built without ongoing acquisition costs.

### Key open challenges
- **Distinguishing informal from formal densification**: New formal construction and informal construction both increase built-up area. At 10 m resolution, Sentinel-2 cannot always distinguish concrete apartment blocks from metal-roofed informal housing. Sentinel-1 SAR backscatter intensity and polarization ratio (VV/VH) partially encodes roof material type, and multi-temporal texture analysis (variance of backscatter over 6 months) differentiates construction-site dynamics from permanent building.
- **Population estimation for service dimensioning**: Infrastructure planning requires population counts, not just area. The number of people per built-up hectare varies enormously by settlement type and densification stage. Machine learning models trained on population-building density relationships (validated against RENABAP survey data) applied to Sentinel-derived building footprint time series could provide annual population estimates at neighborhood scale.
- **Ethical deployment**: Settlement monitoring data can be misused for enforcement (eviction), discriminatory service allocation, or political targeting. Responsible deployment requires open data publication, community consultation, and governance frameworks that ensure the data serves residents rather than being used against them.

---

## Idea 8: Gran Chaco Water Stress and Aquifer Depletion Under Agricultural Expansion

### The problem
The Gran Chaco dryland ecosystem in Salta, Jujuy, Santiago del Estero, Chaco, and Formosa provinces overlies the Chaco-Pampas aquifer system — one of South America's largest groundwater reserves. As soybean and corn cultivation expands into the Chaco (requiring irrigation in the dry season), groundwater extraction has accelerated. The upper aquifer (phreatic, 5–50 m depth) is recharged by rainfall and can be depleted; the lower aquifer (confined, 50–500 m) has recharge times of centuries to millennia. Over-extraction of confined aquifer water is functionally permanent on human timescales.

There is currently no systematic monitoring of Chaco aquifer water table levels at landscape scale. Provincial water agencies have well networks with 10–50 measurement points across provinces of millions of hectares. The spatial interpolation of these point measurements is unreliable in the heterogeneous alluvial fan topography of the Chaco.

### Why a time series is irreplaceable
Groundwater depletion manifests at the surface through three mechanisms detectable by Sentinel: (1) vegetation stress — crops and native vegetation transpire less when water tables drop below root zone, causing NDVI and EVI anomalies detectable against multi-year baselines; (2) surface subsidence — compaction of alluvial sediments as water is removed, detectable by Sentinel-1 InSAR at mm/year scale; (3) shifts in agricultural land use as shallow wells fail, causing fields to transition from irrigated to rainfed practices, visible as changing crop type signatures in the Sentinel-2 phenological time series.

None of these signals is interpretable from a single image or a short time series: vegetation stress must be assessed against years of normal NDVI cycles, subsidence trends require multi-year InSAR stacks, and land use transitions require tracking the evolution of planting calendars over years. The combination of all three provides a triangulated, spatially complete picture of aquifer health — something no ground network can achieve.

### Why other means fail
GRACE/GRACE-FO satellite gravimetry detects groundwater storage changes at basin scale (~100,000 km²) — far too coarse to map the spatial structure of depletion within the Chaco basin or to attribute it to specific agricultural operations. Ground well networks are too sparse and not consistently maintained. Airborne electromagnetic surveys exist for some areas but are expensive and not repeated.

### Key open challenges
- **Separating drought-driven from extraction-driven vegetation stress**: Multi-year droughts (La Niña events) reduce vegetation water availability independently of water table depth. A robust attribution requires co-registration of Sentinel-2 NDVI anomalies with CHIRPS rainfall anomalies — pixels that are stressed relative to rainfall expectations are candidates for groundwater depletion, while uniformly stressed regions are consistent with drought.
- **Alluvial fan InSAR coherence**: The Chaco's active alluvial surface, seasonally flooded and covered by rapidly growing annual crops, has low InSAR coherence compared to urban or bare soil environments. PS-InSAR requires permanent scatterers (buildings, metal irrigation infrastructure) which are present but sparse. SBAS using distributed scatterers may provide adequate coverage.
- **Legal framework**: Argentina lacks federal legislation requiring groundwater extraction metering or reporting in the Chaco. Satellite-derived depletion evidence could support the case for such legislation — but only if the observational approach is scientifically defensible, which requires validation against available well data.

---

## Idea 9: Yungas Corridor Fragmentation and Connectivity for Large Mammals

### The problem
The Yungas — Argentina's subtropical montane cloud forests stretching from Jujuy through Salta, Tucumán, and Catamarca — are one of the country's most biodiverse ecosystems and the southern end of the Andean biodiversity hotspot. They are also one of the most threatened: sugarcane, avocado, blueberry, and citrus agriculture is expanding up valley slopes from below, while cattle ranching and logging press in from above. The corridor connecting the Yungas to the Chaco lowland forests is being progressively narrowed by these pressures, threatening the movement of tapirs, pumas, jaguars (Panthera onca at its southern range limit), and peccaries.

The jaguar population in the Argentine Yungas is estimated at fewer than 50–100 individuals (Paviolo et al. 2016, *Oryx*) — too small to persist without connectivity to the larger Bolivian and Paraguayan populations. Whether that connectivity currently exists, and whether it is degrading or holding, is unknown at the resolution needed for corridor management.

### Why a time series is irreplaceable
The temporal dimension is crucial for two reasons. First, corridor width at a single date may still exceed minimum viable thresholds (typically 5–20 km for jaguars; Rabinowitz & Zeller 2010, *Biological Conservation*), but whether it is narrowing toward the threshold at 500 m/year vs. 2 km/year has entirely different management implications. Only a time series can quantify this trajectory. Second, agricultural expansion in the Yungas foothills is highly seasonal: the same field that appears as "natural" vegetation in January (fallow, covered with weeds) is actively cultivated in June. Animals attempting to cross during the agricultural season face a fundamentally different landscape than indicated by an annual land-cover product. Multi-temporal Sentinel-2 data resolves this seasonality.

At 10 m, Sentinel-2 can resolve individual trees at the forest-agriculture edge — critical because the last 20–50 m of forest at an agricultural edge have very different habitat quality than intact forest interior. Edge effects operate at scales that 30 m resolution confounds.

### Why other means fail
Camera trap grids provide jaguar presence/absence data but do not map corridor habitat structure. Telemetry of collared animals provides movement corridors for a few individuals at great cost. Neither can provide the multi-year, landscape-scale habitat tracking needed to detect gradual corridor narrowing. Hansen Global Forest Change (Landsat 30 m) detects bulk deforestation but misses partial degradation and does not resolve edge-effect zones.

### Key open challenges
- **Distinguishing crop fallow from natural regrowth**: Fields left fallow in the Yungas foothills can develop a dense herbaceous cover that is spectrally similar to natural vegetation within a single season. Multi-year phenological tracking — comparing the seasonal cycle shape year after year — reveals fields that are systematically cultivated in alternate years vs. genuinely recovering secondary forest (which shows a progressively enriching spectral signature year over year as woody biomass increases).
- **Night-time movement behavior**: Sentinel data captures daytime surface conditions but jaguars are crepuscular/nocturnal. The satellite-derived landscape permeability must be validated against jaguar GPS telemetry (which a few individuals in the Argentine Yungas carry) to confirm that spectrally measured barriers correspond to behaviorally relevant ones.
- **Microhabitat features invisible to Sentinel**: Stream crossings, road underpasses, and dense shrub thickets that provide movement cover are at sub-10 m scale. Sentinel-derived corridor maps provide the landscape context; fine-scale field surveys concentrated on the satellite-identified bottleneck locations can fill in the critical micro-scale detail.

---

## Idea 10: Puna Bofedal Degradation and High-Altitude Water Security

### The problem
Bofedales (also called vegas or turberas) are high-altitude peatland wetlands in Argentina's Puna (Jujuy, Salta, Catamarca), found at 3,500–5,000 m elevation. They form in wet topographic depressions fed by glacial meltwater and snowmelt, and store water that sustains downstream communities, pastoralists (llama and sheep herders), and flamingo breeding colonies in adjacent salt lakes. They are among the most carbon-dense ecosystems per unit area on the continent. Bofedales are being degraded by a combination of increasing cattle and llama stocking, drainage associated with mining activity (lithium, silver, and copper mining is expanding rapidly in the Argentine Puna), and decreasing recharge as Andean glaciers retreat.

Once a bofedal is drained or overgrazed beyond a threshold, its peat structure collapses, water storage capacity drops, and recovery timescales are decades to centuries. The process is difficult to detect early: a bofedal can appear intact in a single dry-season image while undergoing progressive hydrological decline detectable only in its multi-year phenological amplitude.

### Why a time series is irreplaceable
Bofedal health is encoded in the amplitude of the annual vegetation cycle, not its mean state. A healthy bofedal shows a large seasonal NDVI swing between the dry season (low) and wet season peak (high), driven by the pulsed influx of meltwater in spring-summer. A degrading bofedal shows a progressively reduced wet-season peak as the water table declines and soil moisture decreases — even if the dry-season baseline looks similar (dry peat and dry degraded peat are spectrally comparable).

Detecting this amplitude reduction requires characterizing the full annual cycle at each bofedal pixel — which requires at minimum 3–4 years of data — and then tracking interannual changes in cycle amplitude over 9 years. This is the kind of signal that is fundamentally invisible to any field-based or single-date monitoring approach.

Sentinel-2 at 10 m resolves individual bofedales, many of which are <1 ha in area and would be mixed with surrounding dry peat and rock at 30 m Landsat resolution. Sentinel-1 SAR provides wet-season inundation mapping even when cloud cover (which is intense during the Altiplanic summer, December–February) prevents optical observation.

### Why other means fail
Field monitoring of Puna bofedales requires high-altitude expedition logistics. IANIGLA and CONICET have research programs on selected sites but coverage is a handful of bofedales across a region with thousands. The closest operational monitoring tool — Bolivia's national peatland monitoring system — does not extend to the Argentine side and uses coarser Landsat data. Mining company environmental impact assessments are typically single-date surveys with no temporal follow-up, incapable of detecting progressive degradation.

### Key open challenges
- **Cloud contamination in the Altiplanic wet season**: The same period when bofedales are at their most productive (December–February) coincides with the South American Monsoon, when cloud cover over the Puna can exceed 70%. Temporal gap-filling using Sentinel-1 inundation extent as a proxy for wet-season bofedal extent, combined with cloud-free dry-season Sentinel-2 images, can partially reconstruct the full annual cycle despite optical cloud gaps.
- **Separating climate-forced from anthropogenic decline**: Declining bofedal productivity could be caused by reduced glacial recharge (climate), overgrazing (anthropogenic), or mining drainage (anthropogenic). Distinguishing these requires integrating the Sentinel time series with spatial information on mining concession boundaries and livestock density, which is not systematically available in the Puna. Where mining operations can be dated from Sentinel-2 (infrastructure appearance), a before/after comparison provides the cleanest attribution test.
- **Legal protection vacuum**: Unlike forests (Ley de Bosques) or glaciers (Ley de Glaciares), bofedales have no dedicated national legal protection in Argentina. A satellite-based monitoring system that documents degradation at sites affected by mining expansion could provide the evidentiary basis for legal action under the existing water resources and environmental impact frameworks — but only if the observational methodology withstands technical scrutiny.

---

## Cross-cutting technical challenges

Several gaps are common across these Argentina-specific applications:

1. **Tropical and subtropical cloud contamination** — Sentinel-2 optical data over the Chaco, Yungas, and Delta are heavily cloud-affected from October to April. SAR-optical data fusion (Sentinel-1 + Sentinel-2) and temporal compositing are necessary to maintain continuous monitoring across wet seasons.

2. **Spanish-language scientific output gap** — Most operational remote sensing monitoring systems in Argentina (CONAE SEQUIA, UMSEF, INTA NDVI portal) publish results in Spanish in grey literature. Connecting these systems to international methods literature (BFAST, CCDC, PS-InSAR) requires both technical translation and institutional partnerships.

3. **Validation data access** — INTA's experimental station network, IANIGLA's glacier boreholes, SEGEMAR's geological surveys, and INA's hydrological records are all potential validation sources, but they are not yet systematically linked to satellite-derived products. Building these linkages is a prerequisite for converting satellite observations into operationally credible monitoring products.

4. **Legal evidentiary standards** — Several of the most compelling applications (forest law enforcement, mining in glacial zones, informal settlement flood risk) have direct legal implications. For satellite evidence to be admissible in Argentine courts or regulatory proceedings, the observational and analytical methodology must meet standards that have not yet been established in Argentine environmental law.

---

---

# Córdoba Province

Córdoba (~165,000 km²) concentrates in one province many of Argentina's most pressing environmental tensions: one of the world's most intensively farmed Pampas sectors, a geologically ancient mountain range (Sierras de Córdoba) with exceptional biodiversity that has been reduced to 3% of its original native forest cover, South America's largest continental saline lake (Mar Chiquita) whose water level oscillates by meters in response to distant climate forcing, and a network of reservoirs that supply water to 1.7 million people while experiencing worsening cyanobacteria crises. Several of the following ideas are globally unique to Córdoba's geography.

---

## Córdoba Idea 1: Mar Chiquita Ecosystem State Transitions and ENSO-Driven Hydrology

### The problem
Laguna Mar Chiquita (also known as Mar de Ansenuza) is South America's largest continental saline lake (~6,000 km² at high stand) and one of the world's largest Ramsar wetlands, supporting 3–4 million flamingos and shorebirds during peak cycles. Its water level is driven by the balance of inflow from three rivers (Primero/Suquía, Segundo/Xanaes, Tercero/Carcarañá) and evaporation, making it an integrator of rainfall across a basin of ~280,000 km². The lake rose ~6 m between 1977 and 1987 (inundating the town of Miramar), partially receded, rose again in the mid-2000s, and has been declining since 2009 — a multi-meter drop that has exposed vast salt flats, contracted flamingo habitat, and increased dust emission from dried lake beds. The 2020 La Niña accelerated the decline sharply.

This is not just a spectacle — the lake's salinity and surface area are tightly coupled to shorebird breeding success. When the lake drops below a threshold salinity, brine shrimp (*Artemia* sp.) populations collapse, removing the food base for hundreds of thousands of flamingos and other birds. When salinity is too low (high stand), the same collapse occurs. The lake occupies a narrow ecological window, and whether it is currently approaching either threshold from its current declining trajectory cannot be determined from any ground-based monitoring.

### Why a time series is irreplaceable
Lake surface area at each point in time can be mapped from a single image; but the *rate of change*, the seasonal vs. secular components of that change, and the spatial progression of desiccation across different arms and bays of the lake require a dense time series. The lake's shoreline is shallow and irregular — a 10 cm change in water level can shift the shoreline by 100–500 m. Sentinel-2 at 10 m resolves this shoreline displacement precisely. A 9-year Sentinel-2 record now encompasses a full phase of decline, providing the empirical shoreline-volume relationship needed to convert area to water volume — a relationship that varies non-linearly as the lake contracts into its deepest basins.

Sentinel-1 SAR provides lake extent measurements through the cloud cover that accompanies inflow events (wet-season rainfall), exactly when the lake is dynamically changing most rapidly. The seasonal inflow pulse from the Suquía and Xanaes rivers is detectable as a turbidity plume visible in Sentinel-2 SWIR-NIR bands, allowing estimation of inflow volume without in-river gauges.

### Why other means fail
The lake has no permanent water level gauge on the open saline body (salinity corrodes standard instrumentation). INA river gauges on the inflowing rivers provide discharge data but not lake volume. Annual Landsat composites capture mean state but miss within-season dynamics. MODIS provides daily observations at 250–500 m — coarser than the shallow gradient shoreline requires. The flamingo colony locations are only determinable from imagery with <10 m resolution, as colonies occupy specific sections of shallow shore that may shift year to year.

### Key open challenges
- **Salinity estimation from satellite**: Spectral reflectance in shallow saline water encodes suspended sediment and dissolved salt concentrations, but the relationship is nonlinear and requires calibration against field measurements. Long time series allow construction of empirical models linking Sentinel-2 spectral ratios (e.g., coastal aerosol band B01, SWIR) to conductivity from the few available field campaigns.
- **Flamingo colony mapping**: Flamingo aggregations are spectrally distinctive (pink bodies against white salt, visible in true-color Sentinel-2 at 10 m) but colonies move. Multi-year tracking of colony position against simultaneously mapped water depth and shoreline distance could reveal whether the birds are tracking the ecological optimum — or losing the ability to do so as the lake contracts beyond some critical configuration.
- **Dust emission from dried lake beds**: The exposed salt flats produce alkaline dust plumes visible in Sentinel-2 AOT (aerosol optical thickness) and true color imagery. Mapping the expansion of exposed playa and correlating it with regional PM10 records and wind direction — feasible with the Sentinel time series — would quantify an emerging public health risk for surrounding towns that has not been studied at sub-km resolution.

---

---

# Córdoba: Fire as a Persistent and Systemic Threat

The Sierras de Córdoba are one of Argentina's most fire-prone landscapes. The combination of a dry winter season (June–September, < 20 mm/month), strong Zonda and Pampero winds, highly flammable fine fuel (native serrano pastures and dry scrub), a century of fire suppression that has increased fuel loads, and growing human pressure at the wildland-urban interface produces repeated, large fire events. The 2020 season (>350,000 ha burned) was exceptional in scale but not in kind — fires of 10,000–80,000 ha have occurred in 2009, 2013, 2015, 2017, and 2022.

Fire in the Sierras is not a single problem but a system: ignition patterns reflect human behavior; fire behavior reflects accumulated fuel and meteorological conditions; burn severity determines whether recovering vegetation returns to native composition or is captured by invasives; post-fire bare slopes deliver sediment to reservoirs that supply drinking water; and the growing wildland-urban interface means each fire cycle exposes more built infrastructure. Understanding this system requires a persistent, landscape-scale observational record that did not exist before the Sentinel era.

The six ideas below treat fire as a connected system, from pre-fire preconditions through ignition, burn severity, ecological recovery, downstream effects, and infrastructure exposure. Each idea is analytically distinct and addresses a question that is structurally unsolvable without a long time series.

---

## Córdoba Fire Idea 1: Fire Regime Reconstruction and Human Ignition Attribution

### The problem
The spatial and temporal pattern of fire ignitions in the Sierras de Córdoba is not random. The majority of fires are human-caused: intentional burns by cattle ranchers clearing pasture, escaped agricultural fires at the Pampas-Sierras ecotone, campfires in tourist areas, and power line arcing. A smaller fraction are lightning-ignited, typically concentrated in the eastern slopes during summer convective events. The spatial distribution of ignition points encodes the social geography of fire risk — which communities, land uses, and tenure types generate fires — yet no systematic ignition attribution study has been conducted for the Sierras because fire perimeters and origins are not routinely recorded by provincial civil defense.

### Why a time series is irreplaceable
Each fire event in the Sentinel-2 archive is detectable through its SWIR signature (active fire produces extreme B12 brightness) and its aftermath (post-fire char has very low NDVI and a distinctive high B12 / low B08 ratio, the basis of the Normalized Burn Ratio, NBR). A 9-year Sentinel-2 archive enables: (a) constructing a complete fire history map for the Sierras — every burn perimeter since 2015 with its date range, area, and spatial extent; (b) identifying the point of ignition within each perimeter by finding the earliest SWIR anomaly and using fire spread direction to back-project to the origin location; (c) overlaying ignition locations with land tenure, land use, and road network proximity to test whether ignitions cluster at specific social-geographical features.

The temporal dimension adds a second layer: ignition timing (day of year, time since last significant rainfall, wind conditions at the time of detection) can be reconstructed for each event and correlated with meteorological records (CHIRPS, ERA5) to separate opportunistic ignitions (fires set when conditions are flammable) from planned burns (fires set at culturally or economically scheduled times regardless of meteorological conditions). This separation is critical for designing prevention policy.

Sentinel-1 SAR plays a supporting role: active fire perimeters remain detectable in SAR even through the smoke plumes that saturate optical sensors during large events, providing more accurate perimeter mapping during multi-day fires than optical imagery alone.

### Why other means fail
The Servicio de Prevención y Lucha contra Incendios Forestales (SPLIF) of Córdoba maintains incident records but these are incomplete, spatially imprecise (hand-drawn perimeters on printed maps), and not digitally archived systematically before 2018. MODIS FIRMS detects active fires but at 375–1000 m resolution — too coarse to map individual ignition points in the mosaic landscape of the Sierras where fires can start at a single ranch building or a roadside. Sentinel-2 at 10 m resolves individual field boundaries, roads, and structures, making ignition attribution to specific land parcels technically feasible for the first time.

### Key open challenges
- **Back-projecting ignition point from burned perimeter**: Fire spread is driven by wind direction and topography; the earliest-burned pixel is not always the ignition point when wind shifts occur during multi-day events. Combining the Sentinel-2 time series of fire progression with hourly ERA5 wind fields allows simulation of possible fire origins given observed spread, reducing the ignition uncertainty ellipse from ~km to ~100 m in most cases.
- **Cloud and smoke masking during fire season**: The 2020 fires generated smoke columns that obscured Sentinel-2 optical imagery for days at a time. The temporal gap-filling problem — determining fire progression during obscured periods — requires integrating Sentinel-1 SAR (smoke-transparent) with the optical record, using SAR-detected fire front positions to interpolate between clear optical acquisitions.
- **Attribution uncertainty and legal implications**: Ignition attribution near private property implies legal liability. A satellite-based system that assigns probabilistic ignition locations to specific land parcels must be explicit about its uncertainty estimates to avoid being misused as sole evidence in criminal proceedings. Framing this as a risk screening tool that guides investigation (rather than evidence) is both technically appropriate and legally defensible.

---

## Córdoba Fire Idea 2: Burn Severity Mapping and the Divergence of Post-Fire Recovery Trajectories

### The problem
Not all fires burn equally. Within a single fire perimeter, burn severity — the degree to which organic matter above and below ground has been consumed — varies enormously depending on fuel load, wind speed, moisture conditions at the time of burning, and topographic position. High-severity burns kill root systems and soil seed banks, triggering a different and much slower recovery process than low-severity burns that leave root systems intact. In the Sierras de Córdoba, the distinction matters acutely because high-severity patches are the primary establishment sites for *Ligustrum lucidum* and other invasives: native species with deep-root resprouting capacity recover rapidly from low-severity fire but not from crown fire that destroys the entire above-ground and shallow-root biomass.

Despite the ecological and management importance of burn severity mapping, no systematic severity map has been produced for any major Córdoba fire event using high-resolution data. The 2020 fires consumed an area comparable to the entire remaining native forest of Córdoba — a landscape-level event that will play out ecologically for decades — without a spatially explicit characterization of where the most severe burning occurred.

### Why a time series is irreplaceable
Burn severity is quantified using the differenced Normalized Burn Ratio (dNBR = NBR_pre − NBR_post), where NBR = (B08 − B12) / (B08 + B12) in Sentinel-2 bands. Pre-fire NBR requires a baseline image from before the fire — which exists in the Sentinel-2 archive. Post-fire NBR requires a post-fire image acquired shortly after the fire — also in the archive. The dNBR at 10 m resolution maps burn severity across the full perimeter at a spatial detail that MODIS (500 m) cannot approach.

But the time series goes further than a single dNBR snapshot. Recovery trajectories — the rate and trajectory of post-fire NDVI, EVI, and NBR recovery — differ systematically by burn severity class. A pixel that burned at high severity in 2020 and shows low NDVI in 2021 could be: (a) slow native resprouting recovery, (b) *Ligustrum* establishment in its first year (which would show acceleration of NDVI in years 2–4 driven by fast invasive growth), or (c) persistent bare ground indicating soil damage so severe that no vegetation is establishing. Only a multi-year recovery trajectory distinguishes these three outcomes, and management responses to each are entirely different. The Sentinel-2 archive now has 4 full post-fire years for the 2020 event — long enough to begin observing trajectory divergence but not yet long enough to see the full 5–10 year recovery arc.

### Why other means fail
Airborne or drone surveys can map burn severity and early recovery at individual sites but cannot sustain the temporal density and spatial coverage needed to characterize 350,000 ha continuously over years. Field plots exist at IMBIV/CONICET research sites but cover fewer than 100 locations — not enough to build a statistical model of trajectory divergence by burn severity, aspect, slope, and pre-fire invasion state without the satellite data to spatially generalize.

### Key open challenges
- **Relative vs. absolute burn severity**: dNBR captures the change from pre-fire state, but pre-fire NBR values vary by vegetation type, season, and condition. A forest with low pre-fire NBR (stressed, sparse canopy) shows a smaller dNBR even if burned at high severity than a dense healthy forest with high pre-fire NBR. Relativized burn severity indices (RdNBR, RBR) that account for pre-fire conditions reduce this bias but require accurate pre-fire baseline selection — ideally the same phenological phase in a prior year, drawn from the multi-year Sentinel-2 archive.
- **The trajectory divergence timing problem**: The moment at which a recovering patch "decides" between native recovery and *Ligustrum* capture may not be detectable spectrally until the invasive has achieved canopy closure (typically year 2–3). Early-warning detection before canopy closure — using the red-edge chlorophyll index signature of dense evergreen establishment against the sparse, deciduous native recovery phenology — requires careful calibration on known invaded vs. recovering plots.
- **Interaction with subsequent fire events**: Several of the areas burned in 2020 had previously burned in 2009 or 2013. Repeated fire events at short intervals (<10 years) have fundamentally different ecological trajectories than first-fire events, because the soil seed bank and root carbon reserves are progressively depleted with each fire cycle. Mapping fire recurrence from the full Sentinel archive — and flagging pixels with multiple burns — adds a critical ecological state variable to the recovery prediction model.

---

## Córdoba Fire Idea 3: Pre-Fire Fuel Moisture Monitoring and Spatially-Explicit Fire Danger Forecasting

### The problem
Current fire danger assessment in Argentina uses the Canadian Forest Fire Weather Index (FWI), a meteorological model that produces a single daily index value per weather station location. The FWI captures atmospheric dryness (temperature, humidity, wind, precipitation) but not the actual moisture state of the vegetation — which depends on plant species composition, root depth, antecedent drought history, and phenological stage. In the Sierras de Córdoba, where the landscape is highly heterogeneous (south-facing slopes retain moisture far longer than north-facing slopes; riparian corridors remain green while surrounding hillsides are desiccated), the FWI from a valley-floor weather station may be a poor predictor of fire risk on the dry ridges where many fires actually start.

Satellite-derived vegetation moisture indices — NDWI (Normalized Difference Water Index = (B08-B12)/(B08+B12)), NDII (Normalized Difference Infrared Index), and NBR — provide spatially distributed estimates of canopy and fine fuel moisture. A multi-year Sentinel-2 archive defines the historical range of moisture conditions at each pixel; departures below the 10th percentile of historical values for a given week of year indicate anomalously dry conditions that are likely associated with elevated fire risk, independent of current meteorological conditions.

### Why a time series is irreplaceable
A single-date moisture index image captures current conditions but provides no context for whether they are normal or anomalous for the season. The fire risk is elevated when conditions are anomalously dry relative to historical norms — a concept that requires at minimum 5–7 years of same-season observations to define the distribution from which an anomaly is assessed. A single dry October image might reflect normal senescence; a dry October image that is 3 standard deviations below the mean of October images from the past 9 years indicates conditions that have not previously occurred and for which fire risk is genuinely elevated beyond anything the historical ignition record captures.

The time series also enables ex-post calibration: given the 9-year archive of fire perimeters (from Fire Idea 1) and the concurrent NDWI/NBR time series, a model can be trained to predict fire occurrence probability as a function of moisture anomaly severity, persistence (how many consecutive weeks below the 10th percentile), and spatial extent (are entire hillsides dry or only exposed ridges?). Calibrated on the 2020 event — which was preceded by an exceptionally prolonged multi-year drought visible in the NDWI record from 2018 onward — such a model would have issued elevated risk warnings months before the fire season.

### Why other means fail
Dense weather station networks could in principle provide spatially distributed FWI estimates, but the Sierras de Córdoba have fewer than 15 official meteorological stations above 600 m elevation across 20,000 km² of complex terrain — far too sparse to resolve topographic moisture gradients. Field-based vegetation moisture surveys (live fuel moisture content measurements by sample collection and oven-drying) require weekly visits to fixed sites, are limited to accessible locations, and cover only the sampled species. Neither approach scales to the full spatial complexity of the Sierran landscape.

### Key open challenges
- **Cloud contamination in pre-fire periods**: The winter-early spring fire season (July–October) coincides with frontal precipitation events that generate cloud cover for days to weeks. Gap-filling the NDWI/NBR time series during cloudy periods — using Sentinel-1 SAR soil moisture proxies and temporal interpolation — is necessary to maintain continuous spatial coverage of the moisture monitoring product.
- **Fine fuel vs. live fuel moisture**: Remote sensing indices primarily capture canopy moisture (live fuel). The fine dead fuel (dry grass, leaf litter) that carries initial fire spread has a moisture content that decouples from live canopy moisture during drought: the canopy stays green longer than the grass understory. The most dangerous fire conditions occur when dead fine fuel is dry (low, not detectable from canopy indices) while the living canopy is still green enough to show moderate NDWI values. Combining Sentinel-2 canopy moisture with Sentinel-1 soil moisture (proxy for near-surface dead fuel moisture) may provide a better composite danger index than either alone.
- **Lead time vs. spatial resolution trade-off**: The practical value of a satellite-based fire danger product depends on how far in advance it provides meaningful warning. NDWI anomaly persistence over 3–4 weeks is detectable in the Sentinel-2 time series and is consistent with the meteorological memory of drought — suggesting that operationally useful warnings with ~2–4 week lead time are achievable. Whether this is sufficient lead time for logistical pre-positioning of fire suppression resources is a question that requires engagement with SPLIF operational planning.

---

## Córdoba Fire Idea 4: Post-Fire Erosion Pulse and Sediment Delivery to San Roque Reservoir

### The problem
San Roque reservoir, built in 1890 and repeatedly raised, is the primary water supply for Córdoba city (~1.7 million people) and the cultural centerpiece of the Punilla valley. Its catchment — the Suquía watershed above the dam — is almost entirely within the fire-prone Sierras. Post-fire slopes lose their vegetative cover and soil biotic crust simultaneously, and the resulting hydrophobic soil surface (produced by heat-volatilized organic compounds that condense at depth) dramatically increases overland flow and erosion during the first rainfall events after a fire. In chaparral and montane shrubland systems globally, the first post-fire rain season produces erosion rates 10–50× higher than pre-fire conditions (Shakesby & Doerr 2006, *Earth-Science Reviews*), with the effect persisting for 2–5 years until re-vegetation stabilizes the soil.

In the Sierras de Córdoba, fires regularly burn within the San Roque catchment. The 2020 fires burned substantial portions of the watersheds of the Suquía and its tributaries. Within months of the fires, turbidity events in San Roque reached levels that forced temporary shutdowns of the water intake. Yet the causal chain — from burn severity map to erosion rate to sediment delivery to reservoir turbidity — has never been quantified for any Córdoba event because the necessary data (spatially explicit burn severity, catchment-specific sediment measurements, concurrent reservoir turbidity) have not been integrated.

### Why a time series is irreplaceable
Sentinel-2 contributes to this problem at three temporal stages:

**Pre-fire baseline**: Multi-year Sentinel-2 imagery provides vegetation cover fraction and soil exposure estimates for each sub-catchment before any fire, from which the baseline erosion susceptibility (C-factor in the RUSLE erosion model) can be mapped.

**Burn severity**: dNBR maps from the fire event (Fire Idea 2) provide the input for erosion risk modeling: high-severity burned slopes with hydrophobic soil are erosion source areas; low-severity patches with surviving root systems are not.

**Turbidity monitoring in the reservoir**: Sentinel-2 B03 (green) and B04 (red) reflectance over the reservoir water surface is sensitive to suspended sediment concentration. A time series of reservoir turbidity — constructed from every cloud-free Sentinel-2 acquisition over San Roque since 2015 — provides both the baseline seasonal turbidity cycle and the anomalies produced by post-fire sediment pulses. Matching turbidity spikes to specific rainfall events after specific fires, mapped against the upstream burn severity, enables quantitative estimation of the fire-erosion-reservoir linkage at the catchment scale.

### Why other means fail
Reservoir turbidity is measured at the water intake in San Roque but only at a single point and not systematically archived in publicly accessible form. Sediment budget studies require continuous turbidity monitoring across tributary streams — which would need dozens of sensors across the full catchment. Erosion modeling (RUSLE, WEPP) can estimate post-fire erosion rates but requires spatially distributed inputs (slope, soil erodibility, cover fraction, rainfall intensity) and cannot be validated without concurrent sediment delivery measurements. Only the combination of spatially continuous satellite-derived burn severity, spatially continuous satellite-derived vegetation recovery, and satellite-derived reservoir turbidity time series closes the observational gap between the hillslope-scale process and the reservoir-scale consequence.

### Key open challenges
- **Distinguishing fire-driven from rainfall-driven turbidity**: Reservoir turbidity increases after any large rainfall event, whether or not the catchment has recently burned. Attributing a specific turbidity spike to fire-enhanced erosion requires comparing the turbidity response to a given rainfall event against the pre-fire turbidity-rainfall relationship (the historical Sentinel-2 record provides this baseline) and showing that the post-fire response is anomalous.
- **Lag between burning and erosion peak**: The highest erosion rates typically occur during the first rainfall event of ≥20 mm after a high-severity fire — which in the Sierras may occur weeks to months after the fire itself. Monitoring the post-fire catchment state (vegetation recovery progress, measured by Sentinel-2 NDVI recovery rate) through the first post-fire rainfall season allows dynamic updating of the erosion risk — the risk declines as vegetation recovers.
- **Sedimentation and long-term reservoir capacity**: San Roque's storage capacity has been declining since its construction due to sedimentation. Quantifying the incremental sedimentation from post-fire erosion events — relative to background sedimentation — would inform whether fire management (pre-fire fuel reduction, post-fire emergency revegetation) is cost-effective relative to the avoided water treatment and reservoir dredging costs. This cost-benefit analysis has never been performed for any Argentine reservoir.

---

## Córdoba Fire Idea 5: Wildland-Urban Interface Dynamics — Tracking the Accumulation of Fire Exposure

### The problem
The Punilla valley (Villa Carlos Paz, Cosquín, La Falda, La Cumbre), the Calamuchita valley (Villa General Belgrano, Santa Rosa de Calamuchita), and Traslasierra (Mina Clavero, Nono) have experienced rapid tourism-driven residential and commercial development since the 1990s. This development has advanced up the Sierran slopes into or directly adjacent to the native Bosque Serrano — creating a Wildland-Urban Interface (WUI) where built structures are immediately exposed to fire risk. The 2020 fires destroyed over 100 structures in the Punilla valley and forced the emergency evacuation of tens of thousands of residents.

The WUI is not static. Each year, new houses are built at the forest edge; old clearings regenerate and reconnect to the flammable scrub matrix; and the fire history of adjacent wildland accumulates, producing areas where the scrub has burned twice in 10 years (with less fuel accumulation) next to areas that haven't burned in 30+ years (with extreme fuel loads). The actual fire exposure risk of any specific building depends not just on its current proximity to burnable vegetation, but on the full history of vegetation state in its surrounding landscape — a concept that requires years of satellite data to operationalize.

### Why a time series is irreplaceable
Building fire exposure requires three co-registered time series:

1. **Urban expansion**: Sentinel-2 annual impervious cover mapping (Bosque Serrano Idea C5) tracks the WUI boundary year by year, dating when each new structure entered the fire exposure zone.

2. **Fuel accumulation**: Post-fire vegetation recovery, mapped from the NBR time series (Fire Idea 2), estimates the time since last fire and recovery completeness at each wildland pixel. In the Sierras, native scrub accumulates fine fuels for approximately 3–5 years before reaching pre-fire levels; areas unburned for >15 years accumulate ladder fuels that carry fire into canopies. The Sentinel-2 archive — with multiple fire cycles visible since 2015 — allows mapping this fuel age mosaic.

3. **Historical fire perimeters**: The fire history from Fire Idea 1 provides the record of which pixels have burned, when, and at what severity — enabling calculation of inter-fire intervals and fuel age at the WUI boundary.

Combining these three time series produces a dynamic fire exposure index for each building — updated annually — that is fundamentally different from static hazard maps based on vegetation type alone. A house that was built in a cleared area in 2018, which has since been surrounded by recovering scrub that last burned in 2013, has a very different exposure trajectory in 2025 than it did in 2018. Only a time series captures this.

### Why other means fail
Static fire hazard maps (e.g., those produced by SPLIF for insurance purposes) classify the permanent vegetation type surrounding a structure but do not account for fire history, recovery stage, or urban encroachment dynamics. They are typically updated every 5–10 years — too infrequently to capture the WUI dynamics of a rapidly developing tourist corridor. Building permit records in Sierran municipalities are incomplete and not spatially referenced. The Sentinel time series provides both the urban expansion and the wildland fuel state in a single, consistent, annually updateable framework.

### Key open challenges
- **Structure identification at Sentinel resolution**: Individual buildings are 50–200 m² in footprint — smaller than a Sentinel-2 pixel at 10 m, but detectable as sub-pixel impervious contributions. Very High Resolution (VHR) imagery (drone, Google Maps) dated to specific years is needed to validate the Sentinel-derived WUI boundary and to count individual buildings. An approach that uses Sentinel-2 for annual WUI boundary mapping and VHR snapshots for building-level validation at specific years is technically feasible and already employed in US WUI monitoring (National Land Cover Database WUI product).
- **Evacuation route capacity as a fire risk multiplier**: The narrow, single-road-in topography of Punilla and Calamuchita valleys means that evacuation capacity is a critical determinant of casualty risk during a fast-moving fire, independent of building proximity to flames. Mapping road network chokepoints against the WUI extent and residential population (from the settlement expansion time series) could identify bottlenecks where a fire event would trap residents — an analysis that has direct emergency planning value and that is spatially grounded in the satellite record.
- **Preventive fuel break effectiveness**: Several municipalities have invested in fuel breaks (cortafuegos) — strips of cleared vegetation intended to stop fire spread. The effectiveness of these fuel breaks depends on their width, maintenance state (regular clearing vs. regrown), and position relative to probable fire spread direction. Multi-temporal Sentinel-2 monitoring can track fuel break vegetation regrowth year by year, flagging ones that have been colonized by native or invasive scrub to the point of losing their effectiveness — an operational monitoring product that municipalities currently assess only through infrequent field inspection.

---

## Córdoba Fire Idea 6: Post-Fire Invasive Species Colonization and the Invasion–Fire Feedback

### The problem
*Ligustrum lucidum* (glossy privet, ligustro) is the most ecologically damaging invasive plant in the Sierras de Córdoba. Introduced from China as an ornamental street tree in the early 20th century, it has spread across large areas of the Bosque Serrano through bird dispersal, forming near-monocultures that exclude native species, alter soil chemistry, and reduce the structural diversity needed by native fauna. Critically, *Ligustrum* interacts with fire in a self-reinforcing loop: areas invaded by *Ligustrum* burn more intensely (its denser canopy accumulates more fine fuel than native open scrub, and its volatile leaf oils increase fire intensity); high-intensity fires kill the native resprouting shrubs while *Ligustrum* regenerates explosively from its heat-resistant seedbank; the post-fire *Ligustrum* monoculture then accumulates fuel for the next fire cycle more quickly than native scrub would.

The 2020 fires constituted the largest single perturbation to the Bosque Serrano in recorded history — and set the stage for the largest *Ligustrum* expansion event in the province's history. Whether the recovery of the 350,000 ha burned area proceeds toward native Bosque Serrano or toward a *Ligustrum*-dominated landscape will determine the ecological character of the Sierras for the next 50–100 years. This trajectory is currently being decided, at every burned hillside across the Sierras, right now — with no monitoring at landscape scale.

### Why a time series is irreplaceable
Detecting *Ligustrum* establishment in post-fire recovering vegetation requires exploiting a phenological window that no single-date image can provide. Native Bosque Serrano species — primarily *Lithraea molleoides* (molle de beber), *Celtis ehrenbergiana* (tala), *Condalia microphylla*, and native grasses — are drought-deciduous: they reduce leaf area in winter (June–August) in response to cold and low humidity. *Ligustrum* is evergreen: it maintains full green leaf area throughout winter. This phenological difference produces a measurable spectral divergence in winter: invaded pixels have high winter NDVI; native-recovering pixels have low winter NDVI. But this contrast is only interpretable in the context of the pixel's pre-fire state — was it already invaded before the 2020 fire? — which requires the 2015–2019 portion of the archive as baseline.

The multi-year post-fire time series (2021–2025) reveals the velocity of invasion: pixels where winter NDVI increases by 0.05 NDVI units per year in the 4 years after the fire are on the *Ligustrum* trajectory; pixels where the winter-to-summer NDVI ratio stays similar to pre-fire values are recovering natively. At landscape scale, mapping the fraction of burned area on each trajectory provides the single most important input to post-fire conservation planning in the Sierras.

### Why other means fail
Field surveys of *Ligustrum* cover at landscape scale require thousands of observation points spread across inaccessible slopes. Aerial photography interpretation requires expensive manual classification and cannot be routinely repeated at the temporal frequency needed to track year-to-year invasion progress. The UMSEF native forest monitoring algorithm detects canopy loss but is blind to canopy replacement by a different species — *Ligustrum*-invaded areas and native Bosque Serrano have indistinguishable NDVI values in summer; the diagnostic difference appears only in winter, and only in the context of the annual phenological cycle.

### Key open challenges
- **Red-edge as the critical discriminator**: Beyond NDVI, Sentinel-2's red-edge bands (B05: 705 nm, B06: 740 nm, B07: 783 nm) encode canopy chlorophyll content and leaf structure. *Ligustrum* leaves have higher chlorophyll concentration and a more continuous canopy than native scrub at equivalent fractional cover — producing elevated red-edge chlorophyll indices (CI_red-edge = B07/B05 − 1) that persist through winter. Training a classifier on the full 13-band, 12-month phenological time series per pixel — rather than on single-date or single-index features — represents the most theoretically grounded approach and has not yet been systematically tested in the Sierras de Córdoba context.
- **Secondary invasives in the fire scar**: *Ligustrum* is not the only invasive to exploit post-fire disturbance. *Gleditsia triacanthos* (honey locust), *Pyracantha* spp., and several invasive annual grasses also colonize burns. Each has a distinct phenological signature. A comprehensive post-fire monitoring system for the Sierras should be designed to detect all major invasive colonizers, not only *Ligustrum*, from the outset — since the relative abundance of each type will determine the required management response.
- **Spatial prioritization for intervention**: The total area that needs *Ligustrum* management after the 2020 fires is far larger than current management capacity. A satellite-derived map of invasion velocity — identifying the pixels transitioning fastest toward the *Ligustrum* trajectory — would allow scarce management resources to be concentrated at the leading edge of invasion, where intervention is still possible, rather than in the interior of already-established monocultures where it is not. This is the most direct management application of the Sentinel time series in the Sierras and the one with the clearest operational pathway.

---

## Córdoba Idea 7: Reservoir Cyanobacteria Bloom Dynamics and Water Security (San Roque, Los Molinos, Embalse)

### The problem
The reservoirs of the Sierras de Córdoba — San Roque (Córdoba city water supply, ~1.7 million people), Los Molinos, Embalse Río Tercero, La Viña, and Cruz del Eje — experience recurrent cyanobacteria blooms that produce hepatotoxic (microcystin) and neurotoxic (cylindrospermopsin) compounds. San Roque has been under bloom-related water alerts in multiple consecutive years, and ABSA/Aguas Cordobesas incurs substantial treatment costs when bloom biomass forces system shutdowns or requires emergency treatment. The blooms are driven by the interaction of nutrient loading (phosphorus and nitrogen from agricultural runoff and urban wastewater in the upstream basin), water temperature, stratification, and light availability — a complex, dynamic interplay that current monitoring cannot resolve at the spatial and temporal resolution needed for operational management.

DINACYT and CONICET teams have studied individual bloom events, but there is no operational near-real-time bloom monitoring system for any of the Córdoba reservoirs. Bloom alerts are currently generated by in-water sampling 1–2 times per week at fixed stations — a cadence too slow to capture the onset of toxin-producing conditions, and a spatial coverage too sparse to map the within-reservoir distribution of bloom biomass.

### Why a time series is irreplaceable
Cyanobacteria blooms have a spectral signature distinct from other phytoplankton: the phycocyanin pigment absorbs in the red (~620 nm) and has a reflectance peak in the red-edge (~700 nm) that Sentinel-2's B05 and B06 bands are specifically positioned to detect. But the practical challenge is that blooms appear, move under wind forcing, dissipate, and re-form on timescales of hours to days. Individual Sentinel-2 acquisitions (one pass every ~5 days) capture snapshots; the value of a long archive is constructing a climatology of bloom probability — by week of year, by location within the reservoir — that enables water utilities to anticipate high-risk periods rather than react to them.

A 9-year time series also enables attribution: years with intense blooms can be compared to years with mild blooms to identify the meteorological and hydrological precursors (warm winter, low rainfall flushing, high prior-year nutrient loading) that make a bloom year likely. This kind of statistical precursor analysis is only feasible with many years of bloom observations.

### Why other means fail
In-situ monitoring with buoy sensors provides high temporal resolution at a point but cannot map the spatial heterogeneity within a reservoir (blooms can be orders of magnitude more concentrated at downwind shores). Airborne hyperspectral surveys could map bloom biomass at high resolution but are too expensive for weekly operational use. MODIS provides daily observations but at 250 m resolution — too coarse for reservoirs of 13–30 km² like San Roque. Sentinel-2 at 10 m provides the resolution needed to resolve within-reservoir spatial patterns, with a 5-day revisit adequate for bloom climatology construction.

### Key open challenges
- **Atmospheric correction over small water bodies**: Standard Sentinel-2 atmospheric correction algorithms (Sen2Cor) are designed for land surfaces and perform poorly over small, turbid, or optically complex inland water. The adjacency effect (reflected light from surrounding land entering the water signal) is severe for small Sierran reservoirs surrounded by steep, bright hillsides. Dedicated inland water atmospheric correction (ACOLITE, POLYMER, iCOR) must be applied, but these require tuning and validation against in-water measurements.
- **Mixing bloom types**: Cyanobacteria genera with different toxin profiles (Microcystis, Anabaena/Dolichospermum, Cylindrospermopsis) may be partly discriminable from Sentinel-2 spectral ratios (phycocyanin vs. chlorophyll-a intensity), but robust separation requires calibration against taxonomic field data — which is sparse in the Córdoba reservoir record.
- **Sub-surface vs. surface accumulation**: Wind-driven mixing determines whether bloom biomass accumulates at the surface (detectable by satellite) or is distributed through the water column (essentially invisible to optical sensors). Time-series analysis that correlates Sentinel-2 bloom surface maps with local wind data could identify the wind speed threshold below which surface accumulation occurs — actionable information for intake management decisions.

---

## Córdoba Idea 8: Eastern Pampas Dryland Salinization — Rising Water Tables Under Continuous Cropping

### The problem
In the eastern Pampas of Córdoba (Marcos Juárez, Unión, San Justo departments), the replacement of native perennial vegetation with annual crops (soy, corn, wheat) has altered the water balance profoundly. Native grasslands and woodland transpired nearly all rainfall throughout the year; annual crops transpire only during the growing season, leaving the rest of the year as a recharge window. Over decades, this excess recharge has raised the water table across large areas. When the phreatic water table rises into the capillary fringe (typically < 1.5 m depth), evaporation draws dissolved salts to the surface — a process called "dryland salinization" — creating salt-affected soils that are unproductive and expand progressively.

Salinization in this form has been observed since at least the 1990s (Jobbágy & Jackson 2004, *Global Change Biology*), but its current spatial extent, rate of expansion, and relationship to specific management practices (irrigation vs. rainfed, rotation vs. monoculture) are not known at field scale across the full affected region. INTA has soil survey data but it is sparse and not updated at the cadence of salinization dynamics (which can advance significantly within a decade of water table rise).

### Why a time series is irreplaceable
Salt-affected soils have a characteristic spectral signature: high SWIR and shortwave reflectance (salt efflorescence appears white), reduced NDVI during the growing season (stressed crops), and an NDVI-rainfall decoupling (good rainfall years produce poor crops in salinized areas, while adjacent non-salinized fields respond normally). The multi-year Sentinel-2 record enables: (a) mapping fields whose NDVI is systematically below the regional rainfall-response expectation in multiple consecutive years — the signature of progressive soil degradation, (b) detecting the expansion trajectory of salt patches within fields by tracking the growth of high-SWIR areas year over year, and (c) distinguishing recently salinized areas (where crop stress appears suddenly) from long-salinized areas (where low NDVI has been stable for years).

The 10 m resolution is essential: salinization within a field often begins as scattered patches at topographic depressions (where water tables are shallowest) before spreading. These patches are typically 10–100 m across — resolvable at 10 m but not 30 m.

### Why other means fail
Water table depth maps for the eastern Pampas are constructed from a sparse network of observation wells (INA and provincial agencies), typically with 1 well per 5,000–50,000 ha — far too coarse to map the spatial structure of the water table relevant to salinization onset. Soil salinity measurements require EC surveys (electromagnetic induction devices towed behind a vehicle), which are conducted only on research farms and client sites. No landscape-scale, regularly updated salinization map exists for eastern Córdoba.

### Key open challenges
- **Separating salinization from drought stress**: In dry years, all crops show reduced NDVI regardless of salinization. Attributing NDVI depression specifically to salinity requires either co-registered rainfall data (to compute the residual after expected rainfall response) or the SWIR brightness anomaly (salt efflorescence produces a distinct SWIR signature that drought stress alone does not). The Sentinel-2 time series contains both.
- **Upward vs. lateral salinization dynamics**: In some areas, salts arrive from rising water tables (upward capillary flow); in others, lateral flow from irrigation or flooded fields imports salts from elsewhere in the landscape. These have different spatial patterns: upward salinization starts in topographic lows; lateral inflow creates salinization gradients perpendicular to the slope. The spatial-temporal expansion pattern in the Sentinel-2 time series can in principle discriminate these mechanisms.
- **Management intervention detection**: Some farmers have adopted strategies to lower the water table (deep-rooted perennial pastures, tree windbreaks) or manage salt at the surface (gypsum application, leaching). A time series that tracks NDVI recovery trajectories at the field scale could identify which interventions are working at landscape scale — a question currently answerable only at individual research sites.

---

## Córdoba Idea 9: Bosque Serrano Fragmentation from Periurban Expansion in the Sierras

### The problem
The Bosque Serrano — the native montane scrub-woodland of the Sierras de Córdoba — covers approximately 150,000 ha and represents one of Argentina's most endemic-rich but smallest ecosystems by remaining extent. Córdoba province had already lost 95% of its native forest by 2009 (Zak et al. 2008, *Biotropica*); the remaining 5% is concentrated almost entirely in the Sierras. Despite protection under Ley 26331 and provincial Ley 9814, clearing and degradation continue through: (a) residential and tourist development in the Punilla and Calamuchita valleys, (b) road construction and utility line clearing through serrano corridors, (c) illegal quarrying, and (d) the invasion-fire-invasion cycle described in Fire Ideas 2 and 6.

Critically, Córdoba's periurban expansion is not a gradual process — it occurs as discrete pulses tied to real estate development waves, often in areas zoned for protection. Detecting these events near-real-time requires a monitoring cadence that no existing system provides.

### Why a time series is irreplaceable
The Bosque Serrano occurs on steep terrain with high cloud frequency — conditions that make any individual image unreliable for change detection. A long time series with many cloud-free acquisitions enables: (a) stable multi-temporal composites against which new clearings are detectable regardless of cloud state at any individual date, (b) detection of progressive degradation (partial cover reduction before outright clearing) by tracking per-pixel NDVI trend across years, (c) dating clearing events to within days by change-point detection in the dense Sentinel-2 time series, enabling legal prosecution within statutes of limitations.

The 10 m resolution is the minimum needed to detect building footprints, access roads, and small clearings (0.1–1 ha) typical of individual residential developments — the most common form of clearing in the Sierras today, and the most politically difficult to regulate. UMSEF's annual forest monitoring reports Sierras deforestation at provincial scale but does not provide sub-hectare parcel-level evidence usable in enforcement.

### Why other means fail
The provincial inspection authority (Secretaría de Ambiente de Córdoba) conducts field inspections reactively — after complaints are filed. By the time a complaint reaches an inspector, trees are often already cleared and a foundation poured. Near-real-time alert generation from Sentinel-2 would allow inspection before the clearing is complete. Commercial imagery could fill this role but is not freely available to provincial agencies. Existing national alert systems (SAF/CONAE) are calibrated for the Gran Chaco scale (~100 ha minimum mapping unit) and miss the sub-hectare events dominant in the Sierras.

### Key open challenges
- **Mountain shadow and terrain effects**: The steep topography of the Sierras de Córdoba creates deep shadows that mask surface reflectance in optical imagery, particularly on east-facing slopes in afternoon acquisitions and on west-facing slopes in morning passes. Topographic normalization (using a DEM to correct for illumination angle) is necessary but introduces its own uncertainties. SAR (Sentinel-1), which is not affected by illumination angle, provides complementary clearing detection in shadowed areas.
- **Distinguishing residential construction from agricultural clearings**: Small residential clearings and agricultural land parcels have similar spectral signatures when both result in bare soil. Multi-temporal context — tracking the subsequent signature over 6–24 months — discriminates them: a residential clearing progresses to mixed impervious/vegetation cover; an agricultural clearing progresses through the crop phenological cycle.
- **Jurisdictional complexity**: The Sierras de Córdoba fall under a patchwork of jurisdictions — provincial reserves, municipal natural areas, private lands with provincial zoning, and federal routes. Clearing events in different zones trigger different enforcement pathways. A monitoring system that automatically cross-references detected clearing events with a zoning GIS layer and flags them to the relevant authority would dramatically reduce the response time compared to current processes.

---

## Córdoba Idea 10: Suquía River Basin Impervious Cover Expansion and Urban Flood Risk

### The problem
The Suquía (Primero) River flows from the San Roque reservoir through the City of Córdoba and across the eastern Pampas to Mar Chiquita. The city of Córdoba is one of Argentina's fastest-urbanizing metropolitan areas: the periurban fringe (Villa Rivera Indarte, Malvinas Argentinas, Rodríguez del Busto, and the southern corridor toward Alta Gracia) is expanding at rates of 200–400 ha/year, primarily through low-income housing developments — both formal social housing (Procrear) and informal asentamientos. This expansion increases impervious cover (roofs, pavement, compacted soil), which reduces infiltration and increases stormwater runoff volumes and peak flows.

Flooding in lower Córdoba city and in riverside villas (Villa Urquiza, Villa El Libertador) is a recurrent disaster, with events in 2015, 2017, and 2022 producing significant damage and displacement. The stormwater drainage infrastructure was designed for the urbanization density of the 1980s; the impervious cover fraction of sub-catchments has changed substantially since then, but no operational dataset tracks this change at the spatial resolution needed for hydraulic model updating.

### Why a time series is irreplaceable
Impervious cover fraction at sub-catchment scale requires 10 m resolution to resolve individual rooftops and parking surfaces — the granularity at which drainage engineers define hydrological response units. The Sentinel-2 archive provides a record of how impervious fraction has changed in each ~1 ha model grid cell since 2015, enabling hydraulic model calibration that reflects current (not 1980s) watershed conditions. More importantly, the time series reveals which sub-catchments are urbanizing most rapidly, enabling proactive infrastructure planning rather than reactive post-flood upgrades.

Sentinel-1 SAR maps flood inundation extent during flood events — through the cloud cover that accompanies most flood-producing storms — at 10 m resolution. A multi-year archive of SAR-derived flood extents from past Suquía flood events provides ground-truth for hydraulic models and identifies which areas flood repeatedly vs. exceptionally.

### Why other means fail
Municipal cadastral data tracks lot ownership but not actual surface condition (a large lot can be entirely paved or entirely green, and the cadastral record will not distinguish them). AySA/municipal engineering departments update hydraulic models infrequently, typically after major disasters. INDEC census data on housing density is available at census tract (~5 ha) resolution but does not capture intra-tract impervious distribution. CONAE SPOT/SAOCOM products exist but do not provide the 10 m optical detail needed for impervious fraction mapping at individual parcel scale.

### Key open challenges
- **Impervious vs. bare soil discrimination**: Both impervious surfaces and bare agricultural soil have low NDVI and similar visible/NIR reflectance. Spectral indices designed for urban impervious mapping (NDBI, UI, MNDWI) perform well in high-impervious-fraction areas but struggle in the intermediate range (30–60% cover) typical of periurban fringes where the flood risk change is occurring. Multi-temporal Sentinel-2 data — incorporating the temporal behavior (bare soil has seasonal NDVI fluctuations; impervious does not) — substantially improves discrimination.
- **Sub-pixel impervious fraction vs. binary mapping**: Hydraulic models need continuous impervious fraction estimates, not binary classifications. Spectral unmixing of Sentinel-2 10 m pixels into fractions of green vegetation, impervious surface, and bare soil is feasible using physically based or ML unmixing models, but requires validation against higher-resolution reference data (e.g., drone surveys or city-provided aerial photography from specific years).
- **Coupling to real-time flood warning**: The long time series product (impervious cover evolution) feeds into hydraulic model updating; the near-real-time product (SAR flood inundation) feeds into emergency management. Integrating both — running updated hydraulic models initialized with current impervious conditions and current soil moisture from Sentinel-1 — could support a real-time flood early warning system for the Suquía basin, a capability that does not currently exist for Córdoba.

---

## Córdoba Idea 11: Sierras Chicas Groundwater Recharge Zone and Periurban Water Security

### The problem
The Sierras Chicas — the lower eastern range running from La Calera to Río Ceballos, Salsipuedes, and Villa Allende — function as the primary fractured-rock aquifer recharge zone for a periurban corridor of approximately 350,000 residents who depend on groundwater wells as their only or primary water source. Unlike the City of Córdoba proper, which is served by the San Roque surface water system, this eastern fringe has no interconnected municipal network; each municipality operates autonomous well fields that draw from the same shallow regolith aquifer recharged by infiltration on the Sierras Chicas slopes. Rapid residential densification along the RP5 corridor (La Calera–Río Ceballos) since 2010 is replacing the permeable native scrub and shallow soils of the recharge zone with rooftops, paved roads, compacted fill, and suburban lawn — dramatically reducing the infiltration fraction of the same rainfall that historically recharged the aquifer. Simultaneously, population-driven pumping demand has increased. The recharge-demand balance is approaching or may have already crossed a deficit threshold in drought years, but no instrument currently tracks it at the spatial resolution needed to guide land-use planning.

### Why a time series is irreplaceable
Land cover change in the Sierras Chicas recharge zone unfolds house by house, road segment by road segment. Individual residential plots (500–2,000 m²) reduce local infiltration by 60–80% when fully developed. Detecting this incremental but cumulative process requires annual or better mapping at 10 m — the minimum resolution to resolve individual buildings and their associated impervious surfaces in a periurban mosaic. A 9-year Sentinel-2 record now encompasses most of the accelerated development phase of the RP5 corridor, making it possible to: (a) construct an annual impervious fraction map for the full recharge zone from 2015 to present, (b) identify sub-zones where impervious fraction has crossed hydraulically critical thresholds (typically 20–30% at sub-catchment scale, above which infiltration-dominated to runoff-dominated transition occurs), (c) project the recharge deficit under current development trajectories by combining the impervious expansion trend with historical rainfall variability from ERA5-Land.

The temporal dimension is also essential for connecting surface changes to groundwater response. The characteristic time scale for aquifer response to multi-year recharge reduction in shallow fractured-rock aquifers of the Sierras Chicas is 3–10 years — meaning that impervious cover expansion occurring today will affect well yields during the droughts of 2030–2040. The Sentinel-2 record provides the causal history that will be needed to explain future groundwater declines when they occur, and the current trajectory information needed to prevent the worst outcomes through planning intervention now.

### Why other means fail
Municipal building permit databases in Sierras Chicas municipalities (Río Ceballos, Salsipuedes, Unquillo, Mendiolaza) are incompletely digitized and not georeferenced at parcel scale. The provincial remote sensing cadaster is updated irregularly and at provincial scale is calibrated for agricultural, not periurban, change detection. Hydrogeological studies of the Sierras Chicas aquifer exist (INA-CIRSA and UNC theses) but use point observations from a handful of wells — insufficient to map spatial recharge heterogeneity. No systematic, annually updated impervious fraction product exists below the scale of the full Suquía catchment. CONAE and UMSEF products do not include this domain.

### Key open challenges
- **Permeable pavement and green roofs**: Some new construction in the RP5 corridor uses permeable materials. The spectral signature of permeable vs. impermeable paving is not reliably distinguishable from Sentinel-2, and the infiltration-reduction factor of permeable pavement varies widely. This introduces uncertainty in the impervious-to-recharge-loss conversion that can only be resolved by ground-truth sampling across a representative set of parcels.
- **Vegetation cover as a proxy for infiltration**: Dense native scrub and herbaceous cover on unpaved lots — a common state in partially developed periurban areas — maintains infiltration rates comparable to undisturbed forest. Sentinel-2 NDVI provides a continuous cover fraction estimate; combining NDVI-based cover fraction with impervious fraction gives a more complete infiltration potential map than impervious fraction alone.
- **Drought amplification and tipping points**: In severe drought years (La Niña 2020–2022), rainfall over the Sierras Chicas was 30–40% below average, compressing recharge to near-zero regardless of cover state. The long-term risk is not in a single drought year but in the interaction between structural recharge decline (from urbanization) and episodic drought reduction — their combined effect may be non-linear. Detecting whether the aquifer is showing a trend of declining base-flow in perennial streams (using SAR-detectable surface water extent as a proxy for baseflow contribution) would provide an independent indicator that the recharge-demand balance has shifted.

### Sentinel data involved
Sentinel-2 B04/B08 (NDVI for vegetation cover), NDBI and B11/B08 ratios (impervious detection), multi-temporal composites for annual change detection; Sentinel-1 VV (surface water mapping in Sierras Chicas streams for baseflow trend proxy).

---

## Córdoba Idea 12: Espinal and Chaco Serrano Remnant Detection at the Pampas–Sierras Ecotone

### The problem
The transition zone between the eastern Pampas and the Sierras de Córdoba supports two endemic and critically diminished vegetation formations: the **Espinal** (a dry open woodland dominated by *Prosopis* spp. — algarrobo blanco and algarrobo negro — *Acacia caven* — espinillo — and *Geoffroea decorticans* — chañar) and the **Chaco Serrano** (a thorn-shrub transition with *Lithraea*, *Celtis*, *Aspidosperma*, and *Ziziphus*). Both formations have been reduced to remnant patches by a century of soy, corn, and pasture expansion; current estimates (Zak et al. 2008 and updates) suggest that <5% of the original Espinal extent in Córdoba remains as non-degraded woodland. These remnants are scattered across the departments of Río Cuarto, Juárez Celman, Presidente Roque Sáenz Peña, and Marcos Juárez as isolated woodlots, field margins, road reserves, and creek gallery strips. They are the last habitat for dependent fauna (Seriema, Boa constrictor occidentalis, Tolypeutes matacus — three-banded armadillo) and the last in-situ seed source for restoration of the formation. They are not monitored at landscape scale by any institution.

### Why a time series is irreplaceable
Individual *Prosopis* trees and Espinal clumps are 5–30 m in crown diameter — detectable at Sentinel-2's 10 m resolution. A single image can detect large Espinal patches (>0.5 ha) but confounds them with planted shelterbelts (*Eucalyptus*, *Pinus*), *Ligustrum* stands, and irrigated orchards that produce similar NDVI values. The diagnostic power lies in the phenological time series: *Prosopis* is drought-deciduous, losing leaf area in winter (June–August) and responding rapidly to spring warmth (September–October); planted exotic trees either remain evergreen or follow a different phenological timing. The full annual cycle across 9 years creates a phenological fingerprint that separates native Espinal from all planted alternatives with high confidence, at individual patch scale, across the full Córdoba ecotone zone.

The temporal record is also essential for detecting loss: remnant patches that are cleared appear as abrupt NDVI drops that persist (unlike phenological winter minima, which recover). The Sentinel-2 archive can retrospectively date every Espinal clearing event back to 2015 — producing the first systematic record of remnant loss for this formation. Against that record, a change alert system can provide near-real-time notification when new clearings begin, within the ~5-day Sentinel-2 revisit.

### Why other means fail
UMSEF forest monitoring targets native forest above a minimum canopy cover and area threshold calibrated for the Chaco and Yungas; isolated Espinal woodlots of 0.5–5 ha fall below the minimum mapping unit of UMSEF provincial reports. At Landsat 30 m, individual *Prosopis* trees and small clumps are unresolvable; the formation appears as heterogeneous low-NDVI Pampas. CONAE does not maintain a dedicated Espinal monitoring product. INTA Marcos Juárez monitors agricultural production in this zone but not native remnants. Provincial wildlife agencies lack a spatial inventory of the remaining native woodland patches, meaning that even the starting point for monitoring is unknown.

### Key open challenges
- **Discrimination from planted shelterbelts**: The most common confounding class is *Eucalyptus* shelterbelts planted between fields. *Eucalyptus* is evergreen with stable high NDVI year-round; *Prosopis* shows strong summer-winter NDVI contrast. Classification using the ratio of winter-to-summer NDVI and the seasonal amplitude of the red-edge chlorophyll index (B07/B05 − 1) reliably separates these two classes in training data from validated locations in Córdoba, but has not been applied at full provincial scale.
- **Degraded Espinal vs. intact Espinal**: Many remaining woodlots are heavily degraded — thinned by charcoal production, grazed to bare soil under the canopy, or invaded by *Gleditsia triacanthos* (honey locust). Degraded Espinal has lower NDVI amplitude, reduced canopy cover fraction, and a weaker phenological signature. A classification that captures only intact Espinal will underestimate the total area and miss high-priority restoration candidates (degraded but not yet cleared patches where intervention is still feasible).
- **Road and creek reserves as remnant corridors**: Provincial road reserves and creek margins contain a disproportionate share of remaining Espinal in the agricultural landscape. These linear remnants are 5–30 m wide — at or below Sentinel-2 resolution. Sub-pixel mixture analysis (estimating fractional cover of native woodland per pixel) may be more appropriate than binary classification for these linear features, and connectivity metrics derived from the resulting map would reveal whether these corridors form a functional landscape network or are too fragmented to support fauna movement.

### Sentinel data involved
Sentinel-2 B04/B08 (NDVI seasonal amplitude), B05/B07 (red-edge chlorophyll index), winter vs. summer composites for phenological fingerprinting; Sentinel-1 VV/VH (texture for canopy structure discrimination).

---

## Córdoba Idea 13: High-Altitude Snowpack and Transient Water Storage in the Sierras de Córdoba

### The problem
The Sierras de Córdoba reach 2,884 m at Cerro Champaquí (the high block of the Sierra de Comechingones) and exceed 2,000 m across the Pampa de Achala plateau. At these elevations, winter precipitation (June–September) frequently falls as snow, and snow cover can persist from days to several weeks. Snowmelt contributes a distinct streamflow pulse to the rivers originating on the high plateau — the Conlara, the Mina Clavero, and the headwaters of the Cuarto — that arrives in spring when agricultural and municipal water demand is rising. This snowmelt contribution is not quantified. Argentina's national snow monitoring network (DGA/Nieve) covers the Andean Precordillera but has no stations on the Sierras de Córdoba; the maximum snow extent on any given winter day in the Sierras is unknown, and trends in snow cover duration over the last decade — a potentially sensitive indicator of warming in this mid-latitude montane system — have never been studied.

The ecological and hydrological significance of this gap is non-trivial. The Pampa de Achala is a unique high-altitude grassland (*Pastos de Achala*) that supports peat-forming bogs (*mallines* or *turberas*) at ~2,100–2,500 m — the most southern peatlands in the Americas outside Tierra del Fuego. These peatlands act as slow-release water stores that sustain low-flow conditions in the Mina Clavero and Conlara rivers through the dry summer. Their water balance depends on snow-season recharge. Whether this system is becoming more or less recharged as snowfall patterns change is unknown.

### Why a time series is irreplaceable
Snow mapping from a single image is trivial — the Normalized Difference Snow Index (NDSI = (B03 − B11) / (B03 + B11)) cleanly separates snow from other bright surfaces. But the value of the Sentinel-2 record lies in the statistics of snow: on how many days of the year does each pixel on Champaquí carry snow? What is the maximum snow-covered area in each winter? Is the snow season shortening? How quickly does snow melt from the Pampa de Achala, and does it melt to soil (yielding slow infiltration) or to frozen ground (yielding rapid runoff)? Answering any of these questions requires observations across multiple winters — ideally spanning the 2015–2025 period, which includes strong La Niña winters (reduced snowfall) and El Niño winters (enhanced) and thus captures a representative range of interannual variability.

Sentinel-1 SAR provides complementary snow information under cloud cover: wet snow has low C-band backscatter because liquid water increases dielectric loss, producing a detectable signature distinct from dry snow or bare rock. Combining optical NDSI (when cloud-free) with SAR backscatter (all-weather) produces continuous snow state monitoring that optical alone cannot achieve in the Sierras' cloud-prone winter climate.

### Why other means fail
There are no automatic weather stations above 1,800 m in the Sierras de Córdoba reporting snow depth or snow cover to any national network. The nearest SMN stations to Champaquí are at La Punta (863 m, 120 km away) and Río Cuarto (421 m). Webcams operated by ski clubs at La Cumbrecita (1,800 m) provide occasional visual confirmation of snow but no systematic record. MODIS provides daily snow-cover observations at 500 m resolution; while this is sufficient to confirm snow occurrence on the high block, it does not resolve the Pampa de Achala plateau's internal topographic heterogeneity (south-facing vs. north-facing aspects, wind-scoured ridges vs. sheltered basins) that determines how long snow persists and where the *turbera* bogs receive snowmelt recharge.

### Key open challenges
- **Cloud masking in winter**: Winter frontal systems that deposit snow also generate multi-day cloud cover over the Sierras. NDSI-based snow mapping is only possible in the cloud-free periods between storms. Gap-filling between cloud-free acquisitions using Sentinel-1 SAR wet-snow detection partially extends coverage, but dry snow (already melted or frozen below detection) is invisible to SAR. A probabilistic snow-cover product that propagates uncertainty from cloudy-period gaps is more scientifically honest than naive interpolation.
- **Discrimination of snow from salt flats**: In the western Pampas below the Sierras (Salinas Grandes), salt surfaces produce high NDSI values similar to snow. The temporal behavior clearly discriminates them — snow appears and disappears over days; salt is persistent — but the discriminator must be embedded in the time-series algorithm explicitly rather than treating each acquisition independently.
- **Peatland (*turbera*) water storage and carbon feedback**: The Pampa de Achala peatlands are largely unmapped even in terms of their spatial extent. Sentinel-1 SAR double-bounce from saturated peat (water-filled sphagnum) combined with Sentinel-2 NDWI provides a basis for the first systematic extent map of these ecosystems. Tracking their saturation state through time — dry seasons vs. wet seasons, La Niña vs. El Niño years — could quantify whether they are gaining or losing stored water under the current climate trajectory.

### Sentinel data involved
Sentinel-2 B03/B11 (NDSI snow mapping), B08/B11 (NDWI for peatland saturation); Sentinel-1 VV backscatter (wet snow and saturated soil detection, cloud-penetrating); ERA5-Land `t2m`, `tp`, `sd` (snow depth, as a calibration reference for snowfall events).

---

## Córdoba Idea 14: Granite Quarrying and Aggregate Extraction Footprint Expansion in the Sierras

### The problem
The Sierras de Córdoba rest on Precambrian crystalline basement rocks — granites, migmatites, and gneisses — that are among the highest-quality aggregate materials in central Argentina. Quarrying of granite for road base, construction aggregate, and dimension stone has been ongoing for over a century, but the pace has accelerated sharply since 2000 as Córdoba's construction sector expanded and national infrastructure programs (Rutas Nacionales, Procrear) generated sustained demand. The quarry district is concentrated in the eastern Sierras Chicas (Unquillo, La Calera, Villa Allende sub-ranges) and the southern Sierras Grandes (near Río Cuarto). Hundreds of active and abandoned quarry pits are scattered across slopes that are also native Bosque Serrano habitat, municipal watershed protection zones, and tourism landscapes.

No provincial government agency maintains a current, spatially complete inventory of quarry footprints. The Secretaría de Minería de Córdoba holds concession records but these are tabular (coordinates and area of concession polygon) rather than mapped to actual current extraction extent. The concession polygon is typically larger than the active extraction face; conversely, illegal extraction outside the concession boundary is not reflected in any official record. The actual quarry footprint — the total area of exposed bedrock, processing yards, haul roads, and spoil dumps — is unknown at provincial scale.

### Why a time series is irreplaceable
An active quarry is among the most spectrally distinctive land cover types in the Sierras landscape: fresh granite exposure has high reflectance across all Sentinel-2 bands, very low NDVI (no vegetation), and a distinctive SAR backscatter signature from the rough, faceted quarry face. These properties allow reliable detection from a single image once a quarry is established. But the time series adds three dimensions absent from any snapshot:

1. **Expansion rate**: Comparing annual maps of quarry footprint produces the extraction rate in hectares per year — a metric that determines whether a concession is operating within its permitted extraction volume and whether the cumulative footprint of the provincial quarry sector is growing faster than environmental review processes can keep pace with.

2. **Illegal extraction detection**: Concession boundaries are fixed polygons. Any quarry expansion outside the concession boundary is visible as new bright, low-NDVI area appearing in the Sentinel-2 time series at a location that does not correspond to any registered concession — a detection capability that no current regulatory mechanism provides.

3. **Post-closure revegetation monitoring**: Provincial mining law requires operators to post a rehabilitation bond and revegetate quarry faces upon closure. In practice, many closed quarries in the Sierras have not been revegetated. A time series that tracks NDVI recovery in closed quarry footprints — comparing the trajectory to the permit's rehabilitation timeline — provides the first objective assessment of rehabilitation compliance at provincial scale.

The time dimension is also critical for distinguishing active quarries from abandoned ones: an abandoned quarry face shows slow NDVI recovery over years (pioneer vegetation establishing in cracks and benches); an active face maintains near-zero NDVI and the footprint grows. This behavioral distinction requires multiple years of observation.

### Why other means fail
Provincial concession records are not spatially accurate at extraction-face scale — they are administrative polygons drawn at 1:50,000 or coarser. Aerial photography from INTA and IGN exists for some sub-regions but is not systematically updated; some available orthofotos over the Sierras Chicas quarry district are from 2005–2010, predating the post-2015 expansion phase. Google Earth provides an intermittent record but with irregular acquisition cadence (often one image per 1–3 years for the Sierras) that cannot support annual footprint tracking. SAGyP mining statistics are aggregated at provincial or commodity level with no spatial disaggregation. An enforcement authority attempting to verify whether a specific operator is complying with their rehabilitation obligations has no remotely sensed tool available to them — inspections are by field visit, which can only cover a handful of sites per inspector per year.

### Key open challenges
- **Confusion with road construction and fire scars**: New road construction (particularly for RP20 improvements and wind farm access in the Sierras) produces similar spectral signatures to quarry openings — bright, low-NDVI linear or areal features. Discrimination requires contextual analysis: quarry faces have characteristic geometric shapes (angular benches, radial haul roads), persist indefinitely, and grow over multiple years; road cuts are linear, progress continuously, and do not expand laterally. Multi-temporal shape analysis rather than single-date spectral classification is the appropriate discriminant.
- **Spoil dump mapping**: The largest environmental footprint of quarrying is often not the extraction face but the spoil dump — the accumulated overburden and waste rock deposited on adjacent slopes. Spoil dumps have lower reflectance than fresh quarry faces (weathered rock and dust accumulation) and may partially revegetate within years, making them harder to detect spectrally. SAR backscatter (sensitive to surface roughness and volume scattering from loose rock piles) provides a complementary signal to optical NDVI for mapping spoil extent and tracking its compaction-and-revegetation trajectory over time.
- **Underground and dimension stone operations**: Some operations in the Sierras quarry underground (black granite dimension stone from tunnels) or work from existing cliff exposures with minimal new surface disturbance. These are essentially invisible to remote sensing. The satellite-based monitoring system should explicitly document this detection limit — underground operations are not monitorable from space, and their exclusion from the footprint inventory should be flagged to the regulatory user.

### Sentinel data involved
Sentinel-2 B02/B11/B04 composite (bright bare rock detection), NDVI time series (vegetation absence and recovery), SCL bare-soil class; Sentinel-1 VV (surface roughness for spoil dump mapping, quarry face backscatter intensity).

---

## Córdoba Idea 15: Seasonal Wetland and Laguna Dynamics in the Central Córdoba Pampas

### The problem
Scattered across the central Córdoba Pampas — from the departments of Tercero Arriba and Río Cuarto northward through General San Martín and Marcos Juárez — are hundreds of shallow, seasonally inundated playas, *bañados*, and *lagunas* ranging from a few hectares to several thousand hectares. These ephemeral and semi-permanent wetlands function as focal points for waterbird breeding (including Coscoroba swans, Rosy-billed pochards, and the threatened Yellow cardinal), as local flood attenuation buffers that temporarily store overflow from the agricultural drainage network, and as visible indicators of the water table state in the underlying Pampas aquifer. In wet cycles (El Niño years, 2015–2016 and 2021–2022), they can expand enormously and flood roads and crop fields; in La Niña years they contract or dry entirely.

Despite their ecological and hydrological importance, no province-wide inventory of these wetlands exists that is consistently updated. The national RAMSAR monitoring is limited to a handful of designated sites. The Ministerio de Agua de Córdoba tracks major flooding events in populated areas but does not systematically map seasonal wetland area. Agricultural drainage works — constructed by growers to evacuate excess water from fields into adjacent low spots or watercourses — are progressively altering the hydrological connectivity between these wetlands and the broader drainage network, but the cumulative effect of these individual works at landscape scale has never been quantified.

### Why a time series is irreplaceable
The diagnostic challenge for Pampas wetlands is that their extent varies by an order of magnitude between wet and dry years. A single image during a drought year misses the full ecological footprint; a single image during a flood year includes temporary inundation of areas that are not functionally wetland habitat. The *statistical* wetland — the area that is inundated in a given fraction of observations — requires the full time series to define. Specifically: mapping hydroperiod (the fraction of Sentinel-2 acquisitions on which each pixel is water-covered) over the 9-year archive produces a hydroperiod frequency raster that is the most ecologically meaningful characterization of these systems. Pixels with hydroperiod > 70% are permanent water; 30–70% are semi-permanent wetland; 5–30% are seasonal; < 5% are ephemerally flooded agricultural land. This four-class distinction determines which land has ecological wetland function, which has flood-buffer function, and which is purely agricultural with occasional wet-season overflow.

The time series also provides the ENSO-correlated hydrological signal: comparing wetland area time series against the ERA5-Land `tp` (precipitation) monthly anomaly at each location reveals whether individual wetlands are responding normally to rainfall forcing or are being suppressed (drained faster than expected) — indicating that a drainage works installation has altered their hydrological behavior. Detecting this anthropogenic suppression in a specific wetland requires knowing its pre-intervention behavior, which only the time series can provide.

### Why other means fail
MODIS provides daily observations of surface water at 250 m — sufficient to detect the largest lagunas (> 1 km²) but blind to the majority of Pampas wetlands that are 5–200 ha. Landsat at 30 m provides better spatial resolution but the temporal density needed to construct a robust hydroperiod estimate (requiring dozens of cloud-free observations per pixel per year) is not achievable with Landsat's 16-day revisit alone. The JRC Global Surface Water product (derived from Landsat) underestimates these wetlands for this reason. The INA (National Water Institute) runs hydrological models for the major basins but does not resolve sub-field-scale wetland dynamics. No provincial agency produces an operational map of ephemeral wetland extent.

### Key open challenges
- **Distinguishing water from wet soil in shallow wetlands**: Many Pampas wetlands are extremely shallow (< 20 cm), and the water surface is mixed with emergent *Scirpus* and *Spartina* vegetation, producing a signal that is neither pure open water nor dry vegetation. The MNDWI (Modified NDWI = (B03 − B11) / (B03 + B11)) and NDWI perform well for deeper water but underestimate extent in vegetated shallow margins. A classification that uses multiple indices simultaneously — MNDWI, NDVI, B11 absolute reflectance — captures the full wetland extent including shallow vegetated margins.
- **Drainage works as confounders**: Agricultural drainage channels and pumped drainage installations can evacuate water from a wetland in days — fast enough to remove the water signal between two Sentinel-2 acquisitions even in a wet season. Wetlands subject to active pumped drainage appear to have shorter hydroperiods than their rainfall inputs would predict. Detecting this discrepancy requires coupling the hydroperiod raster with the ERA5-Land rainfall record at each wetland location.
- **Connectivity and fragmentation**: The ecological value of a wetland network depends not only on individual wetland area but on hydrological and movement connectivity between them. A set of 50 lagunas that are hydrologically connected via overflow channels and within dispersal range of waterbirds functions as a meta-wetland; the same 50 isolated by drainage works and with gaps too large for bird movement does not. Mapping connectivity from the Sentinel time series — identifying which wetlands show correlated hydroperiod fluctuations (indicating shared hydrological forcing vs. isolated dynamics) — is a spatial analysis that has not been attempted for the Córdoba Pampas.

### Sentinel data involved
Sentinel-2 B03/B08/B11 (MNDWI, NDWI, NDVI for water and vegetation state); Sentinel-1 VV (water detection under cloud cover and for shallow flooded vegetation via double-bounce); ERA5-Land `tp`, `swvl1` (rainfall and soil moisture for hydroperiod attribution).

---

## Córdoba Idea 16: Suquía River Water Quality Corridor — From Reservoir to Mar Chiquita

### The problem
The Suquía (Primero) River drains the largest city in the Argentine interior — over 1.6 million people in the Córdoba metropolitan area — and then traverses 350 km of intensively farmed eastern Pampas before terminating in Laguna Mar Chiquita. Along this corridor it receives inputs from every major anthropogenic pollution source in the province: treated and untreated municipal sewage from Córdoba city (EDEN/Aguas Cordobesas discharge points), industrial effluent from the Route 9 industrial corridor and tannery complex, diffuse agricultural runoff (nitrates, phosphorus, agrichemicals from the Marcos Juárez soy belt), and irrigation return flows with elevated suspended sediment and fertilizer load. By the time the Suquía reaches Mar Chiquita, its chemical signature has been transformed multiple times by dilution, in-stream processing, evaporation, and sequential pollutant addition.

The water quality along this 500 km corridor is managed by fragments — INA monitors a handful of gauge-and-quality stations, CONICET groups have studied individual reaches, and Aguas Cordobesas monitors at the intake for San Roque. No system integrates the full corridor's water quality state in near-real-time, despite the fact that Córdoba's drinking water, Mar Chiquita's ecological state, and the downstream flamingo population all depend on what happens along this chain. The connection between land-use intensification upstream and water quality degradation downstream remains qualitative rather than quantified.

### Why a time series is irreplaceable
Sentinel-2 provides optically detectable water quality proxies along the full river corridor at 10 m resolution on every clear-sky pass. The relevant signals are:

- **Turbidity / suspended sediment**: B03 (green) and B04 (red) reflectance over the river surface are well-calibrated proxies for suspended particulate matter. Turbidity spikes after rainfall events, post-fire erosion pulses (Fire Idea 4), and irrigation return flows are detectable as departures from the baseline seasonal turbidity cycle, which the time series defines.
- **Algae and phytoplankton load**: B05 (red-edge, 705 nm) / B04 (red, 665 nm) ratio is sensitive to chlorophyll-a concentration in river water. Downstream reaches with high nutrient inputs show elevated chlorophyll-a in warm, low-flow seasons — a eutrophication signal that can be tracked year over year to assess whether the nutrient load is increasing.
- **Colored dissolved organic matter (CDOM)**: B02 (blue) / B03 (green) ratio is an empirical proxy for dissolved organic carbon, elevated by industrial effluent and wetland drainage. Anomalously high B02/B03 values downstream of the industrial corridor relative to upstream indicate effluent contribution.
- **Inundated riparian area**: SAR flood mapping from Sentinel-1 captures the lateral extent of the river floodplain during high-flow events, enabling estimation of which agricultural fields are repeatedly inundated — and therefore which are receiving nutrient-rich floodwaters that may accelerate salinization (Idea 8).

No single-date image can establish whether turbidity or chlorophyll-a at a given point is anomalous — that judgment requires knowing the seasonal baseline. Across the 9-year record, the full seasonal cycle of Suquía water quality is characterizable at each accessible reach, and departures from it become interpretable as pollution events, climatic anomalies, or secular degradation trends.

### Why other means fail
INA water quality monitoring on the Suquía consists of samples collected at approximately 8–12 stations along the corridor, typically monthly. Monthly sampling cannot resolve the sharp turbidity spikes that follow individual rainfall events (which may last 2–5 days), the week-scale algae blooms that develop during summer low-flow, or the correlation between specific upstream events (fire, industrial discharge) and downstream water quality changes. Grab samples are also spatially point-limited — the lateral heterogeneity within the river (bank-to-bank gradients, tributary mixing zones) is invisible to point monitoring. Sentinel-2 provides synoptic spatial coverage of the entire river surface in a single pass, at a temporal cadence (5 days at best) that resolves event-scale dynamics.

### Key open challenges
- **Pixel-by-pixel atmospheric correction over a narrow river**: The Suquía is 10–80 m wide along most of its length. At Sentinel-2's 10 m resolution, only reaches wider than ~30 m provide enough pure-water pixels for reliable water-leaving reflectance retrieval after atmospheric correction. The adjacency effect from riparian vegetation and adjacent agricultural soil contaminates the water reflectance signal in narrow reaches. This limits full water quality retrieval to the lower 200 km of the corridor (below Córdoba city, where the river widens), with narrower upstream reaches providing only binary water/no-water information.
- **Separating point-source from diffuse pollution signals**: Industrial discharge and sewage outfalls produce point-source plumes that mix into the river over hundreds of meters downstream. Detecting these requires coincidence of a satellite acquisition with an active discharge event and sufficient width for spatial resolution. A time series approach that compares many acquisitions can identify reach segments with systematically elevated turbidity or chlorophyll-a relative to expectations — a spatial anomaly that points to nearby inputs even if no single acquisition catches the discharge event in the act.
- **Photochemical transformations between sampling points**: Water quality parameters change along the river corridor through settling, photodegradation, in-stream metabolism, and dilution. A satellite that measures at a point in time along the corridor cannot distinguish "high turbidity at point X" from "material transported from upstream point Y." Coupling the Sentinel-2 transect maps with ERA5-Land streamflow estimates (using `ro` — surface runoff — as a discharge proxy) and travel-time calculations allows converting the spatial pattern of water quality into an approximate source attribution.

### Sentinel data involved
Sentinel-2 B02/B03/B04/B05/B11 (turbidity, chlorophyll-a, CDOM, MNDWI water masking); Sentinel-1 VV (floodplain inundation extent); ERA5-Land `tp`, `ro` (rainfall and runoff for event attribution, streamflow proxy).

---

## Córdoba Idea 17: Informal Settlement Expansion and Flood Exposure in the Córdoba Metropolitan Area

### The problem
Córdoba's metropolitan area is home to approximately 1.9 million people, of whom an estimated 15–20% live in informal settlements (*asentamientos*, *villas*, and *loteos* without formal services). These settlements grow at the urban fringe and along river corridors precisely in the locations that formal housing avoids: low-lying riparian margins of the Suquía and its tributaries, topographic depressions that collect stormwater, former quarry pits, and land under high-voltage transmission lines or adjacent to industrial facilities where formal title is impossible. These are also, systematically, the locations of highest flood risk in the metropolitan area.

The problem has two compounding dimensions. First, informal settlements expand faster than any census or administrative record can track: a new asentamiento can go from bare ground to hundreds of structures within months, entirely bypassing the planning system. Second, the urban drainage infrastructure is calibrated to a 1980s land-use map; each new informal settlement in a flood plain or stormwater catchment adds impervious area and reduces infiltration in locations that were assumed to be open when the drainage system was designed — incrementally worsening flood outcomes for all downstream residents, informal and formal alike. The 2015 and 2017 Suquía floods killed residents and displaced thousands from exactly these riparian informal settlements, yet no operational system monitors their growth or their accumulating flood exposure.

### Why a time series is irreplaceable
The growth of informal settlements is a change-detection problem that requires both fine spatial resolution (to resolve individual rooftops and access paths at the 10–100 m² scale) and high temporal cadence (to date the establishment of new settlement clusters to within weeks). The Sentinel-2 archive at 10 m resolution with ~5-day revisit provides both, and the 9-year record encompasses the full recent growth cycle — including the expansion driven by the 2020–2021 economic crisis, when informal settlement growth in Córdoba's periphery accelerated sharply.

Three temporally separated analyses are enabled by the time series:

1. **Settlement detection and dating**: New impervious areas in currently non-urban zones (detected by NDVI decrease + NDBI increase + Sentinel-1 backscatter increase) that are not associated with formal construction permits (cross-referenced against municipal records) can be classified as informal. The date of first detection in the time series dates the settlement establishment.

2. **Flood exposure accumulation**: Using the SAR-derived historical flood extent maps from Sentinel-1 (building on Idea 10's Suquía flood records), each detected informal settlement cluster can be classified by its observed flood exposure — how many times has it appeared within the inundated extent in the historical record? New settlements can be assessed at establishment date against the pre-existing flood frequency map.

3. **Settlement density and infrastructure gap proxy**: The progression of a new settlement from sparse initial structures to dense urban fabric — trackable via increasing NDBI and impervious fraction over successive years — proxies the growing population density and the widening gap between service infrastructure (whose coverage does not change) and population served.

### Why other means fail
Municipal planning offices in Córdoba issue building permits for formal construction, providing a partial record of authorized development that explicitly excludes informal growth. INDEC census data at census tract resolution captures informal housing at decadal snapshots (2001, 2010, 2022) — too infrequent to track the rapid expansion events and too spatially aggregated (census tracts can be 5–50 ha) to map the precise flood exposure of individual settlement clusters. NGOs and advocacy groups (Techo, CIPPEC, SEHAS) maintain databases of known asentamientos but these are survey-based and updated irregularly. The only approach capable of detecting new settlement establishment within weeks of its occurrence, across the full metropolitan periphery of 1,200 km², without fieldwork, is remote sensing at Sentinel-2 / Sentinel-1 resolution.

### Key open challenges
- **Formal vs. informal construction disambiguation**: New formal housing developments (Procrear, provincial housing programs) also appear as new impervious areas with Sentinel-detectable signatures. Separating informal from formal construction requires contextual information: formal developments typically have regular grid geometry, appear near existing road networks, and may be pre-visible as cleared/graded land before construction. Informal settlements grow more organically, often on riverbanks or topographic irregularities, and may appear without prior grading. Shape metrics (regularity, circularity of building cluster boundaries) extracted from the Sentinel-2 impervious change map can discriminate the two classes with moderate accuracy; ground-truth labeling from a sample of known formal and informal sites calibrates the classifier.
- **Flood risk communication without exacerbating displacement**: Quantifying the flood exposure of informal settlements raises a governance tension: the information could be used to justify forced evictions rather than to prioritize flood protection investment. The monitoring product should be designed with explicit policy framing — its primary use case is identifying where flood protection infrastructure investment is most urgently needed, not providing grounds for removal. This requires engaging the Secretaría de Planificación Urbana de Córdoba and SEHAS from the design stage, not as post-hoc users.
- **Stormwater drainage network incompleteness**: Formal stormwater network shapefiles for Córdoba city exist but are incomplete, outdated, and not fully georeferenced at parcel scale. Hydraulic modeling that uses the Sentinel-derived impervious cover evolution to update modeled flood extents requires this network as input. Inferring the drainage network from a combination of DEM-derived flow accumulation and Sentinel-2-detectable paved surface linear features is a necessary pre-processing step that has not been systematically attempted for Córdoba.

### Sentinel data involved
Sentinel-2 B04/B08 NDVI, NDBI (B11/B08), B11 (impervious change detection and settlement density); Sentinel-1 VV/VH (flood extent historical record, new impervious backscatter change); ERA5-Land `tp`, `ro` (flood-producing rainfall events for coincident flood mapping).

---

## Córdoba Idea 18: Urban Tree Canopy Loss and Heat Stress Inequality Across Córdoba City

### The problem
Córdoba city is one of the hottest major urban centers in interior Argentina. Its location on the Pampas plain with minimal natural water bodies, combined with its dense built fabric and low urban albedo, produces a pronounced urban heat island (UHI) that elevates summer afternoon temperatures 4–8 °C above surrounding rural areas. Within the city, the distribution of this thermal burden is deeply unequal: central and northern neighborhoods (Nueva Córdoba, General Paz, Villa Belgrano) have high tree canopy cover from historic planting of large street trees (*Jacarandas*, *Tipas*, *Plátanos*); peripheral and informal neighborhoods (Villa El Libertador, Bajo Pueyrredón, Parque Liceo) have sparse or absent tree canopy. This disparity directly maps onto socioeconomic geography — the neighborhoods with least canopy cover are also those with lowest income, least access to air conditioning, and highest proportion of elderly residents — the population most vulnerable to heat-related illness and mortality.

The city's urban forest is under compounding stress. Successive droughts — particularly the 2020–2022 La Niña sequence, which brought multi-year rainfall deficits across the Suquía basin — killed large numbers of mature street trees. Construction projects in high-density neighborhoods routinely remove trees without replacement. The *Complejo Hospitalario San Roque* and several major road-widening projects in the 2018–2024 period have removed canopy in exactly the inner-city neighborhoods where it was densest. No operational monitoring tracks the city's tree canopy at a temporal density that would allow early detection of canopy decline, event-driven losses, or assessment of replanting program effectiveness.

### Why a time series is irreplaceable
Urban tree canopy at city scale can be detected from Sentinel-2 NDVI: a pixel with a large tree crown has high NDVI year-round (most Córdoba street trees are semi-evergreen or deciduous with a short winter leafless period); a pixel without trees has low summer NDVI (bare pavement) or mid-range NDVI (grass and low vegetation). At 10 m, a single large tree with a 12 m crown covers slightly more than one pixel — detectable as a local NDVI maximum within a generally low-NDVI urban fabric. However, the value of the time series is not tree detection at a single date but tracking the change: tree death appears as a progressive NDVI decline over one or two growing seasons before the dead tree is removed (maintaining above-average NDVI briefly as dry crown biomass reflects differently from live), or as an abrupt NDVI drop when a live tree is removed for construction.

The 9-year time series enables: (a) constructing a full canopy-cover change map of the entire city between 2015 and present at 10 m — quantifying total canopy loss and gain by neighborhood and year; (b) detecting the drought-induced die-off signal as a spatial cluster of declining NDVI pixels correlated with the ERA5-Land soil moisture deficit during the 2020–2022 drought; (c) evaluating the spatial effectiveness of replanting programs (Ciudad Verde and municipal tree-planting initiatives) by identifying neighborhoods where NDVI is recovering versus continuing to decline.

The UHI dimension adds a second layer: Sentinel-2 shortwave reflectance at 10 m encodes the surface energy balance imperfectly but usably. The land surface temperature (LST) product from Landsat 8/9 TIR at 100 m provides the thermal signal; combining Landsat-derived LST with Sentinel-2-derived canopy fraction at sub-Landsat-pixel scale produces a downscaled LST product at ~10 m resolution — enabling mapping of the block-scale temperature variation within Córdoba's urban fabric and quantifying the correlation between canopy fraction loss and local temperature increase.

### Why other means fail
Municipal arboriculture surveys in Córdoba (DGA — Dirección de Gestión Ambiental) are conducted on a rotating basis by neighborhood, updating each area every 5–7 years — far too slow to capture the drought-driven die-off or construction-related removal events that operated at annual or sub-annual timescales in 2020–2023. The city does not maintain a spatially complete, currently dated tree inventory at street-tree level. CONAE products do not include an urban tree canopy monitoring application. National heat health surveillance (MSN Alerta de Calor) operates at city-wide scale without neighborhood-level resolution. A canopy loss event in a low-income peripheral neighborhood is effectively invisible to city management until a citizen complaint is filed — by which time dead trees have already been removed, eliminating the signal.

### Key open challenges
- **Tree canopy vs. grass and shrub NDVI in urban fabric**: Not all urban NDVI represents tree canopy. Plazas, parks, and grass lawns have NDVI values similar to sparse tree cover in summer. The discriminant is seasonal temporal behavior: grass has low winter NDVI (dormant) and high summer NDVI (growing); deciduous trees have a shorter leafless period and higher peak NDVI; large evergreen trees maintain high NDVI year-round. The annual NDVI amplitude and the timing of the spring green-up (which is slightly later for large trees than grass) provide the time-series discriminants needed to build a tree-vs-grass layer from Sentinel-2.
- **Sub-pixel tree detection in high-density blocks**: In central Córdoba's dense grid neighborhoods, street trees are one tree per 10–15 m of frontage — one per Sentinel-2 pixel at most. At this density, the 10 m pixel integrates tree crown, adjacent pavement, and building facade reflectance. Per-pixel NDVI is reduced relative to a rural canopy pixel of the same crown fraction. The relationship between detected NDVI and actual canopy fraction in urban contexts requires calibration from higher-resolution data (drone or VHR satellite) at a sample of locations.
- **Heat vulnerability index integration**: The scientific value of the canopy loss mapping is multiplied if it is combined with census-derived vulnerability indicators (proportion of elderly, absence of air conditioning, housing density) to produce a neighborhood-level heat vulnerability index. This requires integrating INDEC census data, health statistics, and the Sentinel-derived canopy loss map — a spatial data linkage problem that has institutional rather than technical barriers, requiring coordination between the university (UNC-FAMAF or UNC-FCEFyN), the municipal government, and the provincial health ministry.

### Sentinel data involved
Sentinel-2 B04/B08 (NDVI seasonal time series for canopy detection and change), B02/B03/B11 (urban surface reflectance for albedo proxy); Landsat 8/9 Band 10 TIR (land surface temperature at 100 m, downscaled using Sentinel-2 NDVI fractional cover); ERA5-Land `t2m`, `swvl1` (drought forcing for canopy die-off attribution).

---

## Córdoba cross-cutting notes

The nineteen Córdoba ideas share several compounding factors that make the province a uniquely challenging but tractable monitoring domain:

- **Altitude gradient from plains to peaks**: The province spans from 130 m (eastern Pampas) to 2,900 m (Cerro Champaquí), producing simultaneous monitoring of agricultural, peri-urban, montane, and high-altitude ecosystems within a single Sentinel-2 tile (T20HNH / T20HNJ cover most of the province). Ideas 13 (snowpack) and 14 (quarrying) are only tractable because of the full altitudinal range visible in that tile.
- **Water as the connective thread across all scales**: Mar Chiquita (Idea 1), the reservoirs (Ideas 7 and 4), the Pampas water table (Idea 8), the Suquía River corridor (Ideas 10 and 16), the Sierras Chicas aquifer (Idea 11), snowmelt from the Pampa de Achala (Idea 13), and the seasonal wetlands (Idea 15) are all nodes in a single provincial water system — from headwater snowfield to terminal saline lake. The satellite record makes it possible to monitor all nodes simultaneously and to detect how stresses propagate through the chain: drought reduces snowpack (13) → reduces recharge (11) → reduces reservoir inflow (7) → raises reservoir algae risk (7) → river quality declines (16) → Mar Chiquita ecology shifts (1).
- **Urban–environmental coupling**: Four of the new ideas (11, 17, 18, and to a lesser extent 10) address the environmental consequences of urban growth specifically, and they are analytically linked: informal settlements (17) reduce infiltration and worsen flood risk, which is also worsened by formal periurban expansion (10) and by recharge zone urbanization (11); the urban heat island (18) intensifies drought stress on the Sierras Chicas vegetation that provides the recharge. These couplings are invisible to sectoral monitoring but visible in a satellite time series that observes all land cover types simultaneously.
- **Ecotone specificity**: Several ideas are only possible because of Córdoba's unique position straddling multiple biome boundaries simultaneously — Pampas/Espinal/Chaco Serrano/Bosque Serrano/Pampa de Achala. Idea 12 (Espinal remnant detection) and the fire ideas exploit phenological differences that arise specifically from this ecotone structure. The province is a natural experiment in multi-biome remote sensing at moderate scale.
- **Regulatory gap as an opportunity**: Ideas 11, 12, 14, 15, 17, and several fire ideas exist precisely because no existing regulatory monitoring system covers them at the spatial and temporal resolution needed. This gap makes Córdoba an unusual case where satellite data can move directly from research to being the primary (not supplementary) monitoring tool, rather than validating or refining an existing ground-based system.
- **UNC and CONICET presence**: Córdoba has a dense concentration of environmental science research groups (IMBIV, CIECS, INA-CIRSA, CONICET Córdoba, INTA Manfredi/Marcos Juárez, FCEFyN-UNC hydraulics group) capable of providing validation data, field calibration, and institutional uptake — a collaborative infrastructure that makes Córdoba a favorable site for translating satellite monitoring into operational science.

---

---

---

# Anisacate and the Paravachasca Valley — Focus Area

The satview location `25_anisacate_cordoba` covers a 7 × 5.5 km window (−64.445 to −64.375 E, −31.745 to −31.695 S) straddling the town of Anisacate and the middle reach of the Paravachasca valley, on the eastern flank of the southern Sierras Chicas. This sub-region sits at the intersection of almost every environmental tension described in the province-wide Córdoba section, compressed into a spatial scale where 10 m Sentinel-2 analysis transitions from a mapping exercise into something closer to parcel-level monitoring. The Paravachasca was one of the first rural areas outside the Córdoba metropolitan fringe to experience systematic residential conversion — beginning in the late 1990s with golf-linked country clubs and accelerating sharply after 2010 into dense networks of barrios cerrados, rural lots, and informal quintas across the Bosque Serrano slopes. By 2020 the valley had accumulated sufficient impervious cover, road network, and WUI interface to suffer serious structural losses during the September fires. At the same time, it retains significant Bosque Serrano remnants on steeper slopes and along the Río Anisacate riparian corridor, making it a live laboratory where degradation and remnant native vegetation coexist at fine spatial scale.

The ideas below are not scaled-down versions of the provincial ideas — they exploit the small AOI to pursue questions that require spatial resolution, temporal density, and ground-truth accessibility that a province-scale analysis cannot provide. The Anisacate AOI is the highest-priority location for satview's core Sentinel-2 archive, and these ideas are designed to extract maximum scientific and management value from that archive.

---

## Anisacate Idea 1: Rural Lot Subdivision as the Primary Land-Change Driver at the Bosque Serrano Edge

### The problem
The dominant form of land-cover change in the Paravachasca valley is not large-scale clearing — it is the incremental subdivision of former cattle estancias (200–2,000 ha properties) into small rural lots (0.5–5 ha quintas, chacras, and barrio cerrado plots) and the subsequent construction of dwellings, access roads, perimeter fences, and managed garden vegetation across formerly continuous Bosque Serrano. Each individual conversion event is small — a single house, a 30 m access track, a cleared 1,500 m² building pad — but the aggregate effect of hundreds of such events over a decade produces a qualitatively different landscape: fragmented, road-crossed, fire-ignition-dense, and with dramatically altered hydrology.

This mode of change is structurally different from the agricultural clearing that UMSEF and national forest monitoring systems are calibrated to detect. There is no single clearing event with a 10+ ha footprint; there is no abrupt NDVI collapse of a large canopy block. Instead, there is a gradual, spatially dispersed conversion that each individual year falls below the detection threshold of coarse-resolution systems and below the priority threshold of provincial inspection — yet aggregates over 5–10 years into a landscape transformation of equivalent ecological impact to an outright clearing of the same area.

### Why a time series is irreplaceable
Detecting this type of conversion requires both the spatial resolution to see individual building footprints and access tracks (10 m) and the temporal depth to distinguish the slow-accumulation signal from natural phenological variation. A single Sentinel-2 acquisition cannot distinguish a newly built access track from a dry seasonal gully or a rocky outcrop. But a time series that shows a persistent linear NDVI minimum — appearing as a step change in a pixel's time series that does not reverse with the wet season — unmistakably marks a road or cleared strip. Similarly, a new building pad appears as a permanent transition from vegetated to mixed bare/impervious, identifiable in the NDVI and NDBI time series as a step down in the former coinciding with a step up in the latter, persisting across all subsequent acquisitions.

Within the 7 × 5.5 km Anisacate AOI, the number of individual conversion events detectable since 2015 is in the hundreds. Mapping each event — its location, date of first detection in the Sentinel-2 archive, approximate area, and distance to the nearest existing road or building — produces a conversion history that no other data source provides. This history enables: (a) measuring the annual conversion rate and its trajectory (accelerating? plateauing?), (b) testing whether conversions cluster in space and time (suggesting coordinated subdivision waves rather than random individual decisions), (c) identifying the remaining contiguous Bosque Serrano patches that have not yet been penetrated by access roads and are therefore still candidates for protection before subdivision reaches them.

### Why other means fail
Aerial photography and cadastral records for the Paravachasca are irregularly dated and not systematically georeferenced at the individual lot level. Municipal environmental permits in Santa María department are required for rural construction but are not consistently issued or archived digitally. The provincial satellite monitoring program (UMSEF) does not apply to plots below 1 ha, and individual lot developments remain below its minimum mapping unit indefinitely. Google Earth provides an intermittent record but with gaps of 1–3 years at this location that miss entire construction cycles. The Sentinel-2 archive is the only consistently dense, multispectral, openly accessible record covering the full 2015–present conversion period.

### Key open challenges
- **Separating managed garden vegetation from native Bosque Serrano**: Many new developments plant exotic ornamental trees and lawn grass that produce NDVI values similar to native scrub at seasonal peaks but with very different phenological trajectories. The native Bosque Serrano has a pronounced winter minimum and a drought-sensitive summer maximum; exotic ornamental vegetation in watered gardens maintains higher, more stable NDVI. The annual NDVI amplitude and the temporal stability of the vegetation signal discriminates these classes — but the discrimination requires at least 3–4 years of time series per pixel to be reliable.
- **Legality assessment from satellite**: Not all rural construction in the Paravachasca is illegal — many lots are properly subdivided and permitted. A satellite monitoring product cannot determine legality from the image alone; legality depends on the municipal zoning map, the provincial forest zoning (Ley 9814 categories), and the permit status of the specific parcel. The monitoring system should be designed as an alert-generation tool that flags new conversions and cross-references them against available GIS layers of protected zones, leaving legality assessment to inspectors with access to permit records.
- **Cumulative fragmentation metrics**: Individual conversion events are analytically tractable; the cumulative effect on landscape connectivity is harder to quantify. Patch area, edge density, and corridor width metrics computed from the annual converted-area maps describe the fragmentation trajectory and allow comparison to habitat connectivity thresholds for the fauna known to use the valley (puma, maned wolf, Geoffroy's cat).

### Sentinel data involved
Sentinel-2 B04/B08 (NDVI time series for vegetation loss detection), B11/B08 (NDBI for impervious addition), B02/B04/B08 false color composites; Sentinel-1 VV (road and building backscatter confirmation in cloud-obscured acquisitions).

---

## Anisacate Idea 2: Río Anisacate Riparian Corridor — Ecological Spine and Sediment Filter

### The problem
The Río Anisacate runs roughly north-south through the center of the AOI, fed by headwater streams draining the Sierras Chicas to the west and by lateral sub-catchments carrying runoff from the increasingly developed valley slopes. Downstream, it joins the Río Los Molinos system and ultimately contributes to the Los Molinos reservoir, the secondary drinking water supply for Córdoba city and the primary supply for Alta Gracia (~80,000 people). The riparian corridor of the Río Anisacate — the strip of gallery woodland, bank vegetation, and wetland margin along the river — serves two essential functions simultaneously: it is the primary ecological movement corridor for native fauna moving through an increasingly fragmented landscape, and it is the last line of sediment and nutrient filtration before runoff from the developed slopes reaches the reservoir catchment.

Both functions are under sustained threat. Development lots along the river bank — some of the most commercially desirable real estate in the valley because of river frontage — have progressively encroached on the riparian strip. The native gallery woodland (*Salix humboldtiana*, *Tessaria integrifolia*, native ferns and reeds) is being replaced by lawn, exotic ornamentals, and riprap stabilization. Post-fire erosion from the 2020 burns delivered pulses of sediment to the channel that locally destabilized banks and triggered informal stabilization works (dumped rock, concrete blocks) that further degrade riparian habitat. The width and continuity of the native riparian strip — the key metrics of its ecological and filtration function — are unknown and not monitored by any agency.

### Why a time series is irreplaceable
Riparian vegetation is distinct in the Sentinel-2 time series precisely because of its water access: the gallery woodland maintains high NDVI through the dry season (July–October) when surrounding native scrub is at its lowest phenological point. This phenological contrast — an NDVI value that is 0.15–0.30 higher than surrounding hillslope vegetation at the same date — produces a clear spectral signature that makes the riparian corridor detectable at 10 m resolution even within the generally vegetated landscape. A single mid-dry-season Sentinel-2 acquisition maps the corridor; the time series tracks its width year by year.

The time series also enables direct detection of riparian loss events: a lot-by-lot encroachment on the river bank appears as a shrinkage of the high-dry-season-NDVI strip — the corridor becomes narrower and more interrupted — at the specific location of the encroachment. Correlating the detected narrowing events with the rural lot conversion detections from Idea 1 reveals which development events most directly impact the riparian buffer. Post-fire bank destabilization appears as an abrupt NDVI decrease along the bank that persists through the first one or two post-fire years before recovering or being permanently replaced by engineered stabilization.

The filtration function can be partially assessed through the Sentinel-2 water reflectance in the river channel itself: turbidity in the river immediately downstream of developed sub-catchments, compared to turbidity immediately upstream, quantifies the net sediment and particulate contribution of each tributary reach. This longitudinal turbidity profiling along the Río Anisacate is feasible at 10 m because the river is ~10–25 m wide through the AOI — narrow but resolvable on at least some acquisitions.

### Why other means fail
No agency monitors the riparian corridor width or continuity of the Río Anisacate systematically. INA's nearest water quality station is at the Los Molinos gauge, several km downstream of the AOI — it captures the integrated effect of the entire catchment, not the Paravachasca valley's specific contribution. Field surveys of riparian width require walking the full river length — feasible for a research project but not at the annual cadence needed for trend detection. Aerial photos from INTA exist for some years but lack the temporal density to track year-by-year encroachment at individual lot scale.

### Key open challenges
- **River width variability and pixel purity**: At 10–25 m river width, only 1–2 Sentinel-2 pixels span the channel. In drier periods, the river narrows further. Mixed-pixel effects from the bank vegetation contaminate the in-water reflectance signal. Turbidity profiling along the channel is only feasible during high-flow conditions (November–March) when the channel is consistently wider than one pixel. A seasonal analysis that only uses high-flow acquisitions for turbidity and low-flow acquisitions for riparian width mapping resolves this ambiguity.
- **Distinguishing native riparian vegetation from garden trees at river frontage**: Exotic ornamentals planted at river-fronting development lots may have similar dry-season NDVI to native gallery woodland. Detailed phenological comparison — native gallery woodland typically shows a sharp spring green-up in August–September associated with riparian soil moisture, while exotic garden trees may green up slightly later — can discriminate the two. This phenological timing difference has been validated in analogous Andean foothill riparian systems (Villavicencio, Colombia; Chilean río valleys) but not yet for the Sierras de Córdoba specifically.
- **SAR double-bounce in riparian zone as structural indicator**: Sentinel-1 C-band SAR shows elevated backscatter (double-bounce) over flooded forest and riparian vegetation with standing water beneath the canopy — a signature that indicates both water presence and multi-layer vertical structure, which is the structural attribute of high-quality riparian habitat. Tracking the spatial extent of double-bounce signal along the Río Anisacate corridor across wet seasons provides a structural integrity metric complementary to the NDVI-based width measurement.

### Sentinel data involved
Sentinel-2 B04/B08 (dry-season NDVI for corridor delineation and width tracking), B03/B04/B05 (river water turbidity in channel pixels during high flow), false-color composite for visual validation; Sentinel-1 VV/VH (riparian structural integrity via double-bounce signal, SAR-detectable channel width).

---

## Anisacate Idea 3: Four-Year Post-2020 Fire Recovery — Native Resprouting vs. Ligustrum Capture at Parcel Scale

### The problem
The September 2020 fires burned extensively through the Paravachasca valley, including areas within and immediately surrounding the Anisacate AOI. By now — 2026, five and a half growing seasons post-fire — the burned landscapes are deep into their recovery trajectories. In the Sierras de Córdoba, five years is the period over which the divergence between native resprouting recovery and *Ligustrum lucidum* invasion becomes definitively legible in the spectral record: native shrubs have resprouted from surviving root systems, their canopy cover has partially closed, and their phenological signal has re-established; *Ligustrum* invaders have grown from seedlings to 2–4 m shrubs, their dense evergreen canopy producing a persistently high winter NDVI that contrasts sharply with native deciduous recovery. The Anisacate AOI provides an opportunity to apply the Ligustrum invasion detection framework described in Fire Idea 6 at maximum spatial resolution and with the ground-truth accessibility that a well-studied, accessible valley near Córdoba city enables.

The land management context adds an additional dimension absent from the province-wide analysis. Within the 38 km² AOI, recovery is occurring on at least four distinct management regimes: (a) undeveloped Bosque Serrano reserve areas on steep slopes where no post-fire intervention has occurred, (b) residential lot interiors where landowners have actively cleared post-fire vegetation (sometimes removing native resprouters and inadvertently favoring *Ligustrum*), (c) roadsides and access tracks where disturbance from post-fire traffic and grading has created bare-ground colonization windows, and (d) riparian areas where fire interacted with the pre-existing gallery woodland. Each of these management contexts produces a different recovery trajectory and a different *Ligustrum* invasion probability, which the time series can distinguish at parcel scale.

### Why a time series is irreplaceable
The diagnostic window for distinguishing native vs. *Ligustrum* recovery is winter NDVI, as described in Fire Idea 6. But at the Anisacate AOI scale, the analysis can be pushed further: the full 5-year post-fire trajectory at each pixel encodes not just the current state but the velocity of transition. Pixels that started in 2021 with low post-fire NDVI (bare ground / char) and progressed through a slow NDVI recovery curve consistent with native resprouting rates are on a fundamentally different trajectory than pixels that showed a fast, smooth NDVI rise — the *Ligustrum* growth curve — even if both reach similar summer NDVI values by 2025. The temporal shape of the recovery curve, not just its current value, is the classifier. This shape analysis requires the full 5-year Sentinel-2 record at sub-annual sampling density.

The pre-fire baseline — archived in the Sentinel-2 record from 2015–2019 for this AOI — establishes which pixels were already *Ligustrum*-invaded before the 2020 fire (high winter NDVI pre-fire), which were native (low winter NDVI pre-fire), and which were already mixed. Post-fire pixels that were native pre-fire but now show a *Ligustrum* winter NDVI trajectory represent genuine post-fire invasions — the most management-relevant class, where intervention can still prevent permanent state change.

### Why other means fail
Field surveys by IMBIV and conservation groups have documented *Ligustrum* invasion in the Paravachasca post-2020 at specific sites. But the 38 km² of the AOI includes hundreds of individual slopes, aspects, and burn severity classes, and field surveys cover at most 20–50 fixed plots — representing perhaps 0.1% of the area. Extrapolating from these plots requires a spatial model; the Sentinel-2 time series provides the spatial predictor variables (burn severity, pre-fire invasion state, aspect, slope position) and the outcome variable (post-fire NDVI trajectory) simultaneously across the full area, enabling a trained classifier to extend the field results to full spatial coverage.

### Key open challenges
- **Burn severity heterogeneity within the AOI**: The 2020 fires did not burn uniformly across the Paravachasca. Some areas experienced crown fires killing root systems; others experienced low-severity surface burns leaving root systems intact. A *Ligustrum* invasion prediction model that ignores burn severity will misclassify areas where native resprouting is slow not because of invasion but because of severe root-zone damage. The dNBR burn severity map from the 2020 event (Fire Idea 2) must be included as an explanatory variable in the trajectory classifier.
- **Human-managed clearing confounding invasion signal**: Some property owners within the AOI have actively cleared post-fire vegetation, creating persistent low-NDVI pixels that look spectrally like persistent bare ground — potentially masking *Ligustrum* establishment beneath. Distinguishing managed clearing from bare-ground natural recovery requires detecting the characteristic geometric pattern of managed clearings (regular, lot-bounded edges coinciding with property boundaries visible in cadastral data) vs. naturally recovering bare ground (irregular, topographically controlled).
- **The 5-year mark as a management decision point**: Conservation organizations operating in the Paravachasca (FVSA, local environmental NGOs) have limited restoration budgets. A *Ligustrum* priority intervention map — identifying the 5–10% of the burned area that is transitioning fastest toward *Ligustrum* domination and where intervention is still feasible — has immediate operational value. Producing this map, with uncertainty estimates, by 2026 places the analysis directly at the decision window when most of the remaining manageable transition sites will either be treated or permanently lost.

### Sentinel data involved
Sentinel-2 B04/B08 (NDVI time series 2015–2026, full phenological cycle), B05/B07 (red-edge chlorophyll index for *Ligustrum* canopy discrimination), winter composites (June–August 2021–2025); dNBR from 2020 event (B08/B12 pre-post comparison) as explanatory variable.

---

## Anisacate Idea 4: Slope Microclimate Asymmetry and Its Amplification of Fire and Drought Risk

### The problem
Within the 7 × 5.5 km Anisacate AOI, north-facing and south-facing slopes separated by a single ridgeline experience fundamentally different microclimates. In the Southern Hemisphere, north-facing slopes receive direct solar radiation throughout the year, experience higher daytime temperatures, lower relative humidity, shallower soils, and retain water for shorter periods than south-facing slopes at equivalent elevation. In the Sierras de Córdoba, this aspect-driven difference is amplified by the Zonda — the warm, dry foehn wind that descends the eastern Andean slopes and locally desiccates north-facing and exposed surfaces to an extreme degree within hours. The combined effect is that two slopes 200 m apart, in the same watershed, on the same day, may have soil moisture differences of 30–50% and live fuel moisture content differences of 40+ percentage points — a difference that makes one slope essentially fireproof and the other ignition-ready under the same meteorological conditions.

This within-AOI microclimate heterogeneity is not captured by any operational fire danger product. The ERA5-Land FWI grid resolves the entire AOI as a single pixel; the nearest SMN weather station is in Alta Gracia, in the Pampas piedmont below the valley. The result is that fire risk pre-positioning for the Paravachasca is based on a single index value that represents some average of the valley conditions — not the exposed north-facing scrub ridge where fires actually start.

### Why a time series is irreplaceable
The Sentinel-2 time series at 10 m encodes the microclimate signal through vegetation response. North-facing slopes within the AOI systematically show: (a) lower NDVI at phenological peaks due to shallower soil water holding capacity, (b) earlier onset of dry-season NDVI decline (2–3 weeks earlier than south-facing slopes in the same valley), (c) stronger interannual NDVI variability because their shallow soils amplify the effect of rainfall anomalies, and (d) lower NDWI (canopy water content) for equivalent NDVI because their vegetation has smaller, more xerophytic leaves. South-facing slopes show the inverse pattern. These differences are detectable in the 9-year time series as systematic pixel-level behaviors — in effect, each pixel's multi-year NDVI and NDWI time series encodes its microclimate.

From these pixel-level behaviors, a **topoclimate sensitivity map** can be derived: for each pixel in the AOI, the slope of NDVI vs. ERA5-Land accumulated water deficit characterizes how sensitively that pixel's vegetation responds to drought. Pixels on exposed north-facing ridges show steep NDVI-drought relationships (high sensitivity); pixels in riparian positions show flat relationships (buffered by groundwater). This map, combined with the real-time NDWI anomaly (Fire Idea 3 applied at AOI scale), produces a spatially explicit drought stress surface for the Paravachasca that has no precedent in the operational monitoring toolkit.

The practical fire management application: on a day with elevated FWI conditions, the topoclimate sensitivity map identifies which specific ridgelines and aspects within the AOI are likely to be in extreme fuel moisture deficit — even if the valley-floor FWI appears moderate — and therefore where fire ignition is most likely to produce rapid spread toward the WUI. This is the spatial granularity that resource pre-positioning in a complex-terrain WUI requires and currently lacks.

### Why other means fail
The only way to characterize microclimate heterogeneity at 10 m resolution across a full valley is through vegetation response to that microclimate — which requires the multi-year Sentinel-2 record. Installing microclimate sensors at the density needed to capture the full within-AOI heterogeneity would require hundreds of stations across the 38 km² area — a logistical and financial impossibility. ERA5-Land at 9 km resolves the entire AOI as a single pixel; even a 1 km dynamically downscaled meteorological product would miss the ridge-to-valley microclimate contrasts that control fire behavior at the operational scale. The topoclimate sensitivity map derived from Sentinel-2 is therefore not just a convenience but the only technically feasible instrument for characterizing sub-kilometer fire danger heterogeneity.

### Key open challenges
- **Separating aspect-driven from soil-depth-driven microclimate signals**: Within the AOI, both hillslope aspect and shallow-to-deep soil gradients controlled by bedrock outcrops and colluvial fills drive vegetation moisture variability. Aspect is deterministic from the DEM; soil depth is partially inferable from the Copernicus GLO-30 DEM curvature (concavities accumulate colluvium and tend to deeper soils; convexities and ridges tend to be rocky and shallow). Combining DEM-derived curvature and aspect with the Sentinel-2-derived microclimate sensitivity index allows partial attribution of the drought sensitivity signal to its physical drivers.
- **Zonda event detection at sub-ERA5 scale**: Zonda events — the primary trigger of extreme fire conditions in the Paravachasca — typically last 6–48 hours and may affect exposed ridges while leaving sheltered valleys at moderate conditions. ERA5-Land at 9 km and daily temporal resolution smooths these events spatially and temporally. Hourly ERA5 (parent product) provides the timing; the topoclimate sensitivity map provides the spatial amplification pattern. Combining these two produces an event-scale fire danger product that specifically identifies the highest-sensitivity pixels at the moment of each Zonda event.
- **Operational communication to SPLIF and municipal civil defense**: The scientific output — a topoclimate sensitivity raster and event-scale fire danger maps — has no direct pathway into current SPLIF dispatch protocols, which operate on a single regional FWI value. Translating the raster product into operationally usable outputs (e.g., named zones with thresholds: "Loma del Escorial sector: extreme danger when ERA5 FWI > 25") requires engagement with SPLIF and the Santa María civil defense to co-design an alert protocol grounded in the spatial product.

### Sentinel data involved
Sentinel-2 B04/B08 (NDVI time series for topoclimate sensitivity derivation), B08/B11 (NDWI time series for real-time moisture anomaly); Copernicus GLO-30 DEM (aspect, curvature, slope for topoclimate physical drivers); ERA5-Land `t2m`, `relative_humidity`, `tp`, `swvl1` (drought forcing at 9 km for NDVI-drought regression calibration).

---

## Anisacate cross-cutting notes

The four Anisacate / Paravachasca ideas are analytically linked in ways that make combined analysis substantially more powerful than each idea run independently:

- **Ideas 1 and 2 share the same detection machinery**: Rural lot conversion (Idea 1) and riparian encroachment (Idea 2) are both detected from NDVI change detection in the time series. The same change detection algorithm that flags new building pads also flags riparian strip narrowing; a unified change detection product for the AOI feeds both analyses.
- **Ideas 3 and 4 share a burn severity input**: The 2020 dNBR map is both the entry point for post-fire recovery trajectory analysis (Idea 3) and a control variable for identifying where fire severity amplified the normal microclimate signal (Idea 4). Pixels that burned severely on already-sensitive north-facing slopes (the intersection of high dNBR and high topoclimate sensitivity) should show the most extreme divergence between native and *Ligustrum* recovery trajectories — a prediction that can be tested with the time series.
- **All four ideas are grounded in the same 10 m Sentinel-2 pixel grid**: The satview pipeline for `25_anisacate_cordoba` already downloads, reprojects, and caches Sentinel-2 products for this AOI. Running all four analyses on the same cached archive — sharing the NDVI, NDWI, and false-color stacks — means that the marginal computational cost of adding Ideas 2, 3, and 4 once Idea 1 is implemented is low.
- **The AOI's accessibility enables ground-truth that provincial-scale ideas cannot achieve**: Anisacate is 30 minutes from Córdoba city by car. Field validation of Sentinel-2-detected change events, *Ligustrum* invasion patches, riparian corridor widths, and slope microclimate measurements is achievable within a single field day. This ground-truth accessibility is a comparative advantage that makes the Paravachasca ideas worth prioritizing: calibration datasets that would require multi-day expeditions for provincial-scale analysis can be collected on demand here.

---

---

---

# Valle de Paravachasca — Valley-Scale Focus Area

The satview location `26_paravachasca_cordoba` covers the full extent of the Paravachasca valley system: −64.633 to −64.197 E, −31.895 to −31.505 S — approximately 48 km east-west by 43 km north-south, enclosing ~2,060 km². This is 54 times the area of the Anisacate AOI and spans the full environmental gradient of the valley: from the Sierra crest at ~1,800–2,000 m in the northwest, through the mid-valley Bosque Serrano slopes and the main north-south development corridor, to the piedmont interface with the Pampas in the east and the Los Molinos reservoir basin in the south. The towns of Villa del Prado, Falda del Carmen, Los Aromos, La Bolsa, El Manzano, La Serranita, Anisacate, San Clemente, Villa Ciudad Parque, and Alta Gracia all fall within or immediately adjacent to the boundary, as does the Los Molinos dam and its upstream impoundment.

At this scale the Paravachasca stops being a single valley and becomes an integrated socioecological system. The development gradient that is a local observation in the Anisacate AOI becomes a quantifiable spatial phenomenon — where exactly is the urbanization front, at what rate is it advancing upslope, and what does the pace of advance imply for the still-intact upper valley? The Los Molinos reservoir is no longer an external endpoint; its entire contributing catchment is within the frame, making it possible to connect land-use change, fire history, and vegetation dynamics to reservoir inputs without relying on extrapolation from a sub-catchment sample. The wildlife corridor that is a single pinch point in the Anisacate AOI becomes a 43 km landscape corridor with multiple bottlenecks whose relative severity can be ranked. And the fire mosaic that shaped the valley since 2015 — and since 2000, using MODIS as a seed — is visible in its full spatial complexity.

The ideas below are designed for the valley-scale AOI specifically. None of them would be analytically meaningful if the spatial extent were clipped to the Anisacate sub-area; all of them become tractable only because the full valley is within a single coherent raster frame.

---

## Paravachasca Idea 1: Los Molinos Reservoir Watershed Integration — Land Use, Fire, and Water Quality at Catchment Scale

### The problem
The Los Molinos reservoir (Embalse Los Molinos, also called Embalse del Río Segundo or Embalse Piedras Moras in some records — but commonly known as Los Molinos) holds ~330 Mm³ at full capacity and supplies drinking water to Alta Gracia and portions of the Córdoba metropolitan system serving an estimated 250,000–300,000 people. Its catchment is almost entirely the Paravachasca valley: the Río Anisacate and its western tributaries drain the full mid- and upper-valley into the reservoir. The quality and quantity of water arriving at the reservoir dam is therefore the integrated downstream consequence of everything happening in the 2,060 km² upstream — development, agriculture, fire, vegetation dynamics, and climate variability simultaneously.

These upstream stressors are individually documented in the Anisacate-scale and province-scale ideas: rural lot conversion (Anisacate Idea 1), riparian encroachment (Anisacate Idea 2), post-fire erosion (Fire Idea 4), and eutrophication from residential and agricultural nutrient runoff (Córdoba Idea 7) all contribute to the reservoir's water quality trajectory. But they have never been integrated at the catchment scale into a single budget: what fraction of total suspended sediment arriving at Los Molinos comes from post-fire slopes vs. from the active construction sites of new residential developments vs. from agricultural fields in the lower valley? What fraction of the phosphorus load is from residential septic systems in the mid-valley vs. from fertilizer runoff at the piedmont agricultural fringe? These budget questions require a spatially complete accounting of all contributing processes across the full catchment simultaneously.

### Why a time series is irreplaceable
Three temporally separated components define the catchment's water quality budget, and each requires multi-year data to characterize:

**Impervious fraction trajectory** (Sentinel-2 NDBI annual composites): The progressive conversion of Bosque Serrano and agricultural land to impervious surfaces reduces infiltration, increases runoff volumes, and concentrates surface pollutants. Mapping the annual impervious fraction at 10 m for the full catchment from 2015 to present produces a sediment and nutrient load trend — the secular increase in runoff-generated inputs independent of fire or rainfall variability. This annual increment is small in any single year but cumulative over a decade; only the time series captures the accumulation.

**Fire event sediment pulse timing** (Sentinel-2 dNBR + reservoir turbidity): Each major fire event in the catchment — 2015, 2017, 2020, 2022 in the Paravachasca — is followed by a turbidity pulse in the reservoir during the first post-fire rainfall season. Sentinel-2 B03/B04 reflectance over the reservoir surface maps the spatial extent and intensity of each turbidity pulse; comparing successive post-fire pulses against the pre-fire turbidity baseline (the 9-year Sentinel-2 reservoir record) reveals whether the catchment's fire-driven sediment delivery is increasing over time as burned area and fire recurrence accumulate.

**Nutrient load proxy from upstream land use** (Sentinel-2 vegetation productivity anomaly): In sub-catchments with high septic system density (detectable from the impervious cover map combined with census data on sewage network coverage), elevated aquatic productivity in receiving streams and in the near-inlet zone of the reservoir indicates nutrient enrichment. Tracking the spatial pattern of elevated chlorophyll-a and turbidity within the reservoir across years shows whether the nutrient load is intensifying and which tributary sub-catchments are the dominant contributors.

### Why other means fail
INA operates a stream gauge at the Anisacate river mouth, providing discharge data but not water quality. Los Molinos is sampled for drinking water treatment purposes at the intake — one point, capturing the integrated catchment signal without spatial decomposition. No monitoring program tracks the separate contributions of the valley's multiple sub-catchments, burning events, and development zones to the reservoir. A catchment-scale satellite monitoring product is the only instrument capable of attributing reservoir water quality change to its spatial sources without a dense network of in-stream sensors that does not exist and will not be funded.

### Key open challenges
- **Sub-catchment delineation at 10 m**: The Paravachasca's tributaries drain sub-catchments of 5–200 km². Delineating these from the Copernicus GLO-30 DEM at 10 m output resolution, using standard D8 flow accumulation, produces the spatial unit for aggregating the Sentinel-2-derived land use and turbidity inputs into sub-catchment budgets. The DEM quality in the Sierran terrain (moderate relief, some vegetation artifacts) requires hydrological conditioning (depression filling, stream burning from OSM river network) before flow accumulation is reliable.
- **Reservoir mixing and stratification as a confound**: The spatial distribution of turbidity within the reservoir integrates not only the upstream inputs but also the reservoir's own mixing dynamics — wind-driven circulation, thermal stratification in summer, density underflows from turbid inflow plumes. High-turbidity water entering from the Anisacate River mouth does not immediately mix; it may hug the bottom of the reservoir as a density current for days before appearing at the surface as an elevated-reflectance zone. Interpreting the satellite-derived reservoir turbidity pattern as a source attribution requires a basic reservoir mixing model (at minimum, current wind direction from ERA5-Land and inlet/outlet geometry from the DEM).
- **Separating storm-event turbidity from fire-erosion turbidity**: Both intense rainfall events and post-fire erosion produce turbidity spikes in the reservoir. Attribution requires pairing the satellite turbidity observation with ERA5-Land `tp` and the upstream burn state map: a turbidity spike after a large rainfall event in an unburned catchment is storm-driven; the same spike after a moderate rainfall event in a recently burned sub-catchment is fire-enhanced. The time series of both the turbidity record and the burn state enables this attribution retrospectively for every event in the 9-year archive.

### Sentinel data involved
Sentinel-2 B03/B04/B05/B11 (reservoir turbidity and chlorophyll-a proxy, sub-catchment impervious NDBI, vegetation productivity anomaly); Sentinel-1 VV (flood inundation for inlet dynamics, SAR-based soil moisture for runoff estimation); ERA5-Land `tp`, `ro`, `swvl1`, `t2m` (rainfall event forcing, evapotranspiration demand); Copernicus GLO-30 DEM (sub-catchment delineation, slope-driven erosion susceptibility).

---

## Paravachasca Idea 2: Valley-Scale Urbanization Gradient and Development Frontier Progression

### The problem
The Paravachasca valley displays one of the clearest urbanization gradients in the Argentine Sierran landscape: heavily developed in the south and east (the Alta Gracia periurban fringe, the lower Anisacate road corridor), progressively more intact as one moves north and west toward higher elevations and greater distance from Córdoba city. This gradient is not static — the development frontier is advancing. Every year, rural properties in the middle and upper valley that were intact Bosque Serrano five years earlier are subdivided and converted. The rate at which this frontier advances upslope and up-valley — and the physical, legal, and social factors that determine where it advances fastest — are unknown because no monitoring system has ever tracked it at the spatial and temporal resolution needed to characterize the gradient rather than just its current state.

Understanding the gradient dynamics has direct planning implications: if the frontier advances ~200 m in elevation per decade, then the remaining intact Bosque Serrano above the current frontier has a calculable remaining lifespan under business-as-usual development pressure. This projection informs whether current provincial protection zones (Ley 9814 Category I/II forest) are adequate to halt the advance, or whether they are being progressively penetrated. The valley-scale AOI is necessary for this analysis because measuring an advancement rate requires observing both the currently developed zone and the frontier zone simultaneously, across the full north-south length of the valley.

### Why a time series is irreplaceable
The urbanization gradient is a spatial pattern, but its dynamics are a temporal signal. At any given year, a map of impervious cover across the valley shows the current state of the gradient — where development is dense, where it is sparse, where it is absent. Only the time series — annual impervious fraction maps from 2015 to present — reveals how the gradient has shifted: specifically, where impervious cover that was zero in 2015 has become non-zero since, and at what rate and in what spatial direction. Tracking the 5th percentile of impervious fraction in the north-northwest quadrant of the AOI year over year quantifies the frontier advance in the previously intact upper valley. Correlating frontier advance rate with proximity to new road extensions, with rainfall-driven agricultural land abandonment, and with ERA5-Land growing-season water availability reveals the drivers of differential advance speed.

The time series also captures the development mode: in the lower valley, the dominant change is infill — already-subdivided lots being built on within existing road networks. In the middle valley, the dominant change is new subdivision events — access road construction precedes building by 1–3 years, detectable as new linear NDVI minima before building pads appear. In the upper valley, the few conversion events are isolated, typically associated with a single large property subdivision. These three modes have different ecological impacts, different regulatory pathways, and require different monitoring responses. Only the time series — showing the sequence of road appearance, followed by pad clearing, followed by structure completion — identifies the mode of development as well as its location.

### Why other means fail
Municipal land use planning in the Paravachasca valley is fragmented across multiple jurisdictions: Anisacate, Villa del Prado, Los Aromos, La Bolsa, San Clemente, Falda del Carmen, and Alta Gracia each have separate planning authorities. No cross-municipal spatial database of development permits or rural subdivision approvals exists at the valley scale. Provincial spatial planning operates at 1:50,000 cartographic scale and is updated irregularly. UMSEF deforestation statistics cover the valley within the broader Sierras de Córdoba region but at annual cadence and without the spatial resolution to map the frontier. No instrument currently enables a valley manager, a conservation planner, or a provincial regulator to answer the question: *how much of the Paravachasca's intact Bosque Serrano was converted last year, where specifically did it happen, and how does that compare to the previous five years?*

### Key open challenges
- **Distinguishing temporary land disturbance from permanent conversion**: Post-fire cleared areas, temporary agricultural operations, and road maintenance activities all produce NDVI decreases that might be misclassified as new development. Permanence — a pixel that remains low-NDVI and high-NDBI across multiple growing seasons — is the discriminating criterion for permanent conversion. The time series threshold for declaring a change permanent (e.g., two consecutive growing seasons with NDVI below the pre-change value) must be calibrated against a ground-truth sample of known permanent conversions and known temporary disturbances.
- **Relating frontier advance rate to road network extension**: New road segments — detectable in the Sentinel-2 time series as persistent linear NDVI minima — typically precede development by 1–3 years in the Paravachasca, as they are built to provide access to newly subdivided properties before construction begins. Mapping the road network extension rate (from Sentinel-2 linear change detection) and correlating it with subsequent building density in the following 1–3 year window produces a leading indicator of where the frontier will advance next — a predictive element that pure impervious mapping cannot provide.
- **Legal zoning cross-reference**: The provincial Bosque Nativo zoning map (Ley 9814, updated periodically by the Secretaría de Ambiente) assigns Category I (red, no clearing), Category II (yellow, restricted use), or Category III (green, clearing permitted) to each parcel in the valley. Converting detected development events to legality assessments requires cross-referencing with this zoning layer — and tracking where zoning has been downgraded (re-zoning from I/II to III) to identify cases where legal protection has been administratively removed rather than violated.

### Sentinel data involved
Sentinel-2 B04/B08 (NDVI for vegetation loss), B11/B08 (NDBI for impervious gain), B02/B04/B11 false-color annual composites; Sentinel-1 VV/VH (road surface backscatter for road extension mapping); ERA5-Land `tp`, `swvl1` (rainfall conditions contextualizing agricultural vs. development disturbance events).

---

## Paravachasca Idea 3: Wildlife Movement Corridor — Permeability and Pinch Points Across the Full Valley

### The problem
The Paravachasca valley is one of a small number of remaining landscape corridors connecting the southern Sierra Grande (Sierra de los Comechingones, extending to ~2,800 m) with the northern Sierras Chicas system and ultimately with the remaining wildland blocks to the north and east of Córdoba. Large and medium-sized native vertebrates documented in the valley — including puma (*Puma concolor*), maned wolf (*Chrysocyon brachyurus*), Geoffroy's cat (*Leopardus geoffroyi*), coatí (*Nasua nasua*), and grey fox (*Lycalopex griseus*) — require movement space that extends well beyond the Anisacate AOI. Pumas in the Sierran system are known to have home ranges of 100–400 km², necessarily crossing the developed valley floor. Maned wolves, though at low density, have been photographed in the mid-valley and require grassland-shrubland matrix habitat not available in a single property.

Progressive development is converting the valley's permeable matrix — the mosaic of Bosque Serrano, native grassland, and low-intensity agricultural land through which these animals can move between the Sierra remnants — into an impermeable surface of fenced residential lots, paved roads, and night-lit development. The result is a series of corridor pinch points where the remaining permeable habitat narrows to a fraction of its former width. When these pinch points close — when fencing, roads, and buildings become continuous across the valley floor — the populations north and south of the barrier become functionally isolated, with consequences for long-term genetic diversity and local extinction risk that play out over decades.

The spatial location, current width, and rate of narrowing of these pinch points is unknown at any useful mapping resolution. Connectivity planning for the Paravachasca fauna depends on identifying them — but no monitoring instrument has produced a temporally current, spatially complete permeability map for the valley.

### Why a time series is irreplaceable
Wildlife corridor permeability is a function of land cover, where the relevant categories are not simply native vegetation vs. human-modified, but a finer classification that distinguishes: (a) intact native Bosque Serrano (maximum permeability), (b) degraded Bosque Serrano with human presence (moderate permeability, depends on species), (c) native grassland and open scrub (high permeability for terrestrial mammals), (d) low-density rural development with vegetated lots (moderate permeability — fences reduce movement but canopy cover provides cover), (e) high-density residential development with impervious surfaces (near-zero permeability for large carnivores), and (f) paved multi-lane roads (hard barrier).

A single Sentinel-2 image can classify land cover into these categories at 10 m resolution across the full valley. But the time series adds a critical dimension: permeability class (a) through (c) are dynamically stable; classes (d) and (e) have been expanding for years. The time series tracks the annual conversion of permeable classes to impermeable ones, which enables a least-cost path analysis (the standard GIS method for corridor identification) to be run annually, revealing whether the minimum-cost path connecting the southern Sierra to the northern Sierras Chicas is becoming longer, narrower, or more fragmented each year. When the least-cost path crosses below a species-specific threshold width — typically 2–5 km for pumas in Sierran systems — the corridor is functionally severed.

The temporal aspect also enables a specific detection: are the current pinch points stable, narrowing slowly, or undergoing rapid conversion? A pinch point where the permeable corridor is 3 km wide but narrowing at 150 m/year will close in 20 years; one that is 1.5 km wide but narrowing at 30 m/year may persist a century. Prioritizing conservation action requires knowing the rate, not just the current width.

### Why other means fail
Wildlife corridor mapping using static land cover products (UMSEF forest map, Argentina's national land cover product) provides a snapshot at the resolution and classification of those products — typically 30 m or coarser, with classification systems not designed to capture the fine-scale development mosaic that determines Sierran corridor permeability. Camera trap data from research groups (IMBIV, UNC wildlife ecology) documents the presence of corridor-dependent species at specific points but cannot map the corridor geometry across the full valley. Genetic sampling of isolated populations — the ultimate indicator of functional connectivity loss — lags behind the landscape change by decades, providing an irreversible outcome signal rather than an early-warning one.

### Key open challenges
- **Permeability function calibration for Sierras species**: The conversion from land cover to movement cost (the permeability function) must be calibrated for the specific focal species. Published resistance values for puma in Andean foothill systems (Zeller et al. 2012, *Landscape Ecology*; Diniz et al. 2020 for Brazilian Cerrado puma) provide initial estimates; Patagonian-specific calibration from camera trap arrays combined with GPS collar data (if available from any Sierras puma study) would be preferable. Using multiple permeability functions for different species and reporting the sensitivity of corridor geometry to these choices is the scientifically defensible approach given the current calibration uncertainty.
- **Night-lighting as a barrier independent of physical permeability**: Large carnivores, particularly pumas, show strong avoidance of artificially lit areas even when vegetated cover is present. Development in the Paravachasca has introduced LED street lighting and residential lighting across the mid-valley in patterns that are not captured by any daytime remote sensing product. VIIRS day/night band (500 m, monthly composites from Suomi NPP) provides a proxy for artificial night light across the valley; combining this with the Sentinel-2 land cover permeability map produces a nighttime-corrected permeability surface that more accurately represents the actual movement barrier for light-sensitive species.
- **River crossings as structural pinch points**: The Río Anisacate itself, where it runs across the valley floor, constitutes a movement barrier during high-flow periods. Road bridges across the river are the primary crossing points for both wildlife and humans; the distribution of bridges and their associated traffic levels determines whether the corridor remains functionally connected east-west across the river. Mapping all bridges in the AOI from Sentinel-2 and SAR (bridge structures produce distinctive SAR double-bounce signatures) and cross-referencing with traffic proxy data (road hierarchy from OSM) identifies which crossings are wildlife-permeable vs. heavily trafficked barriers.

### Sentinel data involved
Sentinel-2 B04/B08/B11 (annual land cover classification: vegetation density, impervious fraction, bare ground — inputs to permeability classification); Sentinel-1 VV (bridge and road surface backscatter, development structure mapping); VIIRS DNB monthly composites (artificial light at night as secondary permeability modifier).

---

## Paravachasca Idea 4: Multi-Event Fire History and the Cumulative Ecological Legacy Across the Valley

### The problem
The Paravachasca valley has experienced multiple significant fire events since the beginning of the Sentinel-2 record: fires in 2015, 2017, 2020, and 2022 each burned portions of the valley at varying severity and spatial extent. The 2020 event was dominant in area and severity, but the earlier events are ecologically significant because they determined the fuel state that made 2020 so destructive: areas that had burned in 2015 or 2017 entered 2020 with 3–5 years of fuel accumulation, often already transitioning toward *Ligustrum* dominance; areas that had burned in 2009 or earlier (visible in MODIS FIRMS) entered 2020 with maximum fuel loads. The cumulative fire legacy — which pixels have burned once, twice, three or more times; with what intervals; at what severity each time — is the single most important ecological state variable for understanding the current and future vegetation trajectory across the valley.

This fire history mosaic is spatially complex at the valley scale and invisible to any monitoring system that does not maintain a continuous multi-year archive. It cannot be inferred from the current vegetation state alone: a pixel with moderate NDVI in 2026 could represent (a) native Bosque Serrano that has never burned, (b) native scrub recovering from the 2020 fire, (c) *Ligustrum* monoculture established after the 2015 fire, or (d) agricultural land converted from native vegetation before the Sentinel record began. Only the full time series of spectral change events — burn detections and recovery trajectories — distinguishes these four histories, and each has a different management implication.

### Why a time series is irreplaceable
The fire history raster construction follows the burn history algorithm described in Fire Idea 1 and the baseline section of the fire risk map design document: for each pixel across the chronological archive, dNBR threshold crossings mark burn events, and a running counter tracks time since last fire, number of burns, and burn severity at each event. At the Anisacate AOI scale, this produces a local fire history; at the full valley scale, it produces a fire mosaic that spans the full range of fire histories present in the Paravachasca system — from pixels that have burned three times in 10 years (repeatedly burned high-risk zones, likely in areas of persistent human ignition pressure at the WUI) to pixels that have not burned once in 10 years of Sentinel record and may not have burned since before 2000.

The ecological legacy encoded in this mosaic is the input to three distinct downstream analyses:

**Fuel load mapping** (feeding the fire risk framework from the fire risk design document): Areas with longer time-since-fire carry higher fuel loads and therefore higher future fire risk. The fire history raster directly populates the L (fuel load) layer of the composite fire risk index at valley scale.

**Ligustrum invasion probability by fire history class**: Pixels that burned at high severity in 2020 after having already burned in 2015–2017 (short inter-fire interval, double burn) are the highest-risk *Ligustrum* colonization sites: the two fire cycles have depleted the native seed bank and root carbon reserves that would support native resprouting, while *Ligustrum*'s heat-resistant seedbank survives and dominates. Pixels that burned only once in 2020 from a high-fuel pre-fire state may have enough root reserve for native recovery. The fire history raster discriminates these classes at 10 m across the full 2,060 km².

**Ignition attribution at valley scale**: Mapping the spatial distribution of first-detected burn pixels across all fire events since 2015 — the ignition origin estimate for each event — reveals whether ignition locations cluster near specific roads, properties, or valley sections. At the Anisacate AOI scale, a few dozen events are visible; at full valley scale, the ignition database is large enough for statistical spatial clustering analysis, testing whether human-caused ignitions (road and WUI margin origins) and lightning ignitions (upper slope, associated with high ERA5-Land CAPE) are separable in space, and whether specific road segments or property boundaries are recurrent ignition sources.

### Why other means fail
SPLIF incident records for the Paravachasca, while more complete than for some other Sierran zones because of the valley's proximity to Alta Gracia and its SPLIF station, are still spatially imprecise (hand-drawn perimeters) and not digitally archived before 2018. MODIS FIRMS provides active fire detections at 375 m–1 km resolution — adequate to confirm a large fire event but not to map burn perimeters at the spatial precision needed to distinguish which specific slopes and WUI lots burned in each event. The Sentinel-2 archive at 10 m is the only instrument that can produce a complete, spatially precise fire history for all events since 2015, and when seeded with MODIS MCD64A1 burned area for 2000–2014, the full ecological memory of the valley's fire regime since the modern development era began becomes accessible.

### Key open challenges
- **Cloud and smoke masking during the 2020 fire**: The September 2020 fires were accompanied by dense smoke columns that obscured Sentinel-2 optical imagery for several days during the active burning phase. The progressive mapping of the fire perimeter during the event depends on Sentinel-1 SAR (smoke-transparent) for the obscured periods and Sentinel-2 optical for clear periods before and after. Integrating the two sensors to reconstruct the temporal progression of the 2020 burn perimeter across the valley — identifying which areas burned first and which burned last — provides the spatial-temporal fire spread pattern that can be back-projected to multiple ignition points.
- **Pre-Sentinel fire legacy from MODIS**: Several of the largest fires in the Paravachasca occurred before 2015: major events in 2009 (burned large areas of the southern Sierras) and 2013 are documented by MODIS FIRMS and in the scientific literature. Seeding the Sentinel-2-based burn history with MODIS MCD64A1 burned area product (500 m, monthly, 2000–present) provides the pre-Sentinel fire legacy, but the 500 m MODIS resolution loses the spatial precision that Sentinel-2 provides post-2015. The combined fire history raster should propagate the resolution of its source: 500 m spatial uncertainty for pre-2015 events, 10 m spatial uncertainty for post-2015 events.
- **Incorporating the 2022 post-drought fires**: The 2022 fire season in the Sierras de Córdoba, driven by the La Niña drought, burned additional areas of the Paravachasca at a time when the 2020 burns were only 2 years into recovery. Areas burned twice within 2 years — 2020 and 2022 — represent a new stress class not present in the 2015–2020 period. Updating the fire history raster to include 2022 and flagging the double-short-interval pixels as a distinct ecological class is essential for any post-2022 management application.

### Sentinel data involved
Sentinel-2 B08/B12 (NBR for dNBR burn detection and severity mapping), B04/B08 (NDVI recovery trajectory post-fire); Sentinel-1 VV/VH (fire perimeter mapping under smoke, SAR backscatter change at burn event); MODIS MCD64A1 burned area (pre-2015 fire legacy seed); ERA5-Land `tp`, `cape` (fire-conducive weather attribution for ignition timing analysis).

---

## Paravachasca valley cross-cutting notes

The four valley-scale ideas are more tightly integrated than their individual framings suggest:

- **Idea 1 depends on Ideas 2 and 4 as inputs**: The watershed water quality budget (Idea 1) requires annual impervious cover maps (Idea 2) to characterize the structural anthropogenic runoff trend, and the fire history raster (Idea 4) to account for the episodic post-fire sediment pulse contributions. Running Idea 1 without these inputs produces a budget with two uncharacterized terms.
- **Ideas 3 and 4 share a land cover classification**: The permeability map for corridor analysis (Idea 3) and the vegetation state map used to interpret fire recovery trajectories (Idea 4) both require a consistent annual land cover classification of the full valley. Producing one classification for both analyses — rather than separate products — reduces computational cost and ensures consistency.
- **Idea 2 is the spatial backbone for all four**: The annual impervious fraction and development frontier maps (Idea 2) provide the human footprint layer that contextualizes the watershed budget (Idea 1), determines the development-driven corridor narrowing rate (Idea 3), and identifies the WUI zone where fire ignition pressure is highest (Idea 4). Computing it once and reusing it across all four analyses is the most efficient implementation strategy.
- **Scale complementarity with the Anisacate AOI**: The Anisacate AOI (38 km²) sits at the center of the Paravachasca valley AOI (2,060 km²). Analyses calibrated on ground truth collected at Anisacate scale — where field visits are logistically easy — can be validated and extended to the full valley using the valley AOI. Conversely, valley-scale pattern detection (e.g., the development frontier gradient, the corridor pinch point locations) identifies which specific sub-zones within the Anisacate AOI are at the most critical ecological junctures, informing where field effort should be concentrated. The two AOIs form a nested sampling design, not redundant coverage.
- **The Los Molinos reservoir as the integrative endpoint**: All four ideas converge on the Los Molinos reservoir as their downstream consequence — development affects its catchment water balance (Idea 1), the urbanization gradient determines future catchment impervious fraction (Idea 2), corridor loss affects the riparian zone vegetation that filters catchment runoff (Idea 3), and fire history determines the episodic sediment pulse load (Idea 4). A joint product that translates the outputs of all four ideas into a reservoir impact index — synthesizing the structural, episodic, and ecological pathways — would be the most operationally useful output of the full valley monitoring program.

---

---

---

# ERA5-Land × Sentinel Fusion: New Avenues

The satview ERA5-Land ingestor provides co-registered, reprojected weather rasters alongside every Sentinel acquisition. This co-location — daily atmospheric state at 9 km paired with daily-to-weekly surface state at 10 m — enables a class of analyses that are structurally impossible with either dataset alone. The three ideas below are not extensions of existing ideas; they are new problem formulations that the ERA5-Land layer uniquely opens.

---

## Fusion Idea 1: Field-Scale Crop Water Stress Index Across the Pampas

### The problem
Argentina's Pampas (~54 million ha) produces around 55% of the country's export earnings. Crop yield variability is dominated by in-season water stress — the degree to which actual evapotranspiration (AET) falls below potential evapotranspiration (PET) during sensitive crop growth stages. At present, water stress is assessed either by point-based SMN weather station indices (FAO-56 Kc × ET₀, requiring dense networks) or by post-hoc yield anomaly mapping (NDVI residuals, which detect stress after it has already reduced biomass). Neither approach provides a spatially continuous, leading-indicator stress signal at the field scale.

### The ERA5-Land × Sentinel fusion
ERA5-Land delivers `pev` (potential evaporation) at 9 km on every date — the atmospheric demand that vegetation must meet to avoid stress. Sentinel-2 delivers NDVI and related indices at 10 m — a proxy for actual vegetation activity and AET. The ratio of Sentinel-2-estimated AET (via NDVI-based crop coefficient models: AET ≈ Kc(NDVI) × PET) to ERA5-Land `pev` is a field-scale Crop Water Stress Index (CWSI). Fields where the ratio falls below 0.7 during July–December are experiencing significant stress; fields where it falls below 0.5 are at risk of yield loss.

The ERA5-Land layer adds a second diagnostic: when `swvl1` (0–7 cm) is near field capacity but CWSI is still low, the bottleneck is atmospheric (high VPD rather than soil drought); when `swvl1` is low but VPD is moderate, the bottleneck is soil water supply. These two stress pathways have different management responses (irrigation timing vs. variety selection) and different recovery trajectories.

### Why neither dataset alone is sufficient
ERA5-Land `pev` is spatially smooth (9 km) and blind to the crop type, growth stage, and surface heterogeneity that determine actual ET at field scale. Sentinel-2 NDVI is spatially sharp (10 m) but encodes the integrated outcome of water availability and crop condition without distinguishing demand from supply. Fusing the two — atmospheric demand from ERA5-Land, spatial pattern of response from Sentinel-2 — produces a disaggregated stress signal with independent physical components.

### Key open challenges
- **Kc(NDVI) calibration by crop type**: The conversion from NDVI to crop coefficient depends on the crop, its growth stage, and its canopy architecture. Accurate CWSI estimation requires co-registration with a Sentinel-2-derived crop type map (itself derivable from the phenological time series) to apply crop-type-specific Kc curves rather than a single generic relationship.
- **Sub-daily stress peaks**: ERA5-Land `pev` is a daily accumulation; actual crop stress peaks during the hottest midday hours. Days with high maximum VPD can cause stomatal closure and permanent yield reduction even when the daily mean conditions appear moderate. Combining ERA5-Land hourly variables (available from the parent ERA5) with Sentinel-2 daily composites partially bridges this gap.
- **Application to carbon markets**: Argentina's emerging agricultural carbon credit market (under RENARE) requires a Measurement, Reporting and Verification (MRV) framework for soil-carbon claims. Fields with chronic CWSI below 1.0 are not accumulating biomass at the rate their rotation would suggest — a fact that invalidates naive NDVI-based carbon estimates and needs explicit CWSI correction.

### Sentinel and ERA5-Land variables
Sentinel-2 NDVI (B08/B04), EVI, red-edge vegetation index; ERA5-Land `pev`, `e`, `swvl1`–`swvl2`, `t2m`, `d2m` (→ VPD), `ssrd`.

---

## Fusion Idea 2: Spatially Distributed Fire Weather Index for the Sierras de Córdoba

### The problem
The Canadian Forest Fire Weather Index (FWI) — the operational fire danger standard in Argentina — is computed from temperature, relative humidity, wind speed, and precipitation at a single meteorological station and assigned to a broad region. In the Sierras de Córdoba, where north-facing dry slopes and south-facing moist slopes are separated by meters and where Zonda wind events can locally dry a hillside to ignition-ready conditions while adjacent valleys remain cool and humid, a single-station FWI is ecologically meaningless for fire risk mapping at the scale of individual parcels and hillslopes.

The consequence is that pre-positioning of suppression resources and evacuation pre-staging are based on index values that carry no spatial information — a structural failure that contributed to the speed at which the 2020 fires overwhelmed containment.

### The ERA5-Land × Sentinel fusion
ERA5-Land provides all four FWI input variables as gridded fields at 9 km resolution: `t2m`, `relative_humidity`, `wind_speed`, and `tp`. Computing a gridded FWI from these fields — a long-established method (Van Wagner 1987; Vitolo et al. 2020, *Nature Scientific Data*) — produces a distributed fire danger field across the Sierras at spatial resolution far finer than the existing station network. This ERA5-Land FWI is then further refined using the Sentinel-2 canopy moisture anomaly layer (NDWI z-score from Fire Idea 3) to correct for the actual vegetation dryness state at 10 m, producing a two-component product: (a) atmospheric fire weather potential from ERA5-Land, (b) vegetation fuel readiness from Sentinel-2.

The fusion is physically grounded: ERA5-Land FWI encodes atmospheric forcing; the Sentinel-2 moisture anomaly encodes the accumulated drought in the vegetation itself. The highest-risk zones are those where both components are simultaneously elevated — a logical AND that produces a risk surface far more spatially specific than either product alone.

### Why this is structurally new
Existing approaches either use the FWI (atmospheric, spatially coarse) or remote sensing moisture indices (vegetation, spatially fine but atmospherically naive). No operational product for Argentina integrates both. A fire that starts under extreme FWI but in vegetation that is near-normal moisture will behave differently than one where both are extreme — and only the fusion layer encodes this distinction.

### Key open challenges
- **ERA5-Land wind underestimation in complex terrain**: ERA5-Land at 9 km smooths out the Zonda foehn acceleration and channeling effects in Sierran valleys that drive the most dangerous fire runs. Statistical downscaling of ERA5-Land wind fields using terrain amplification factors (derived from topographic exposure indices from the Copernicus DEM) can partially recover the sub-grid wind structure.
- **FWI temporal dynamics from hourly ERA5-Land**: The standard FWI uses 12:00 UTC observations; ERA5-Land provides hourly data, enabling FWI computation at any hour. Afternoon observations (18:00–21:00 UTC = 15:00–18:00 local) correspond to peak fire danger and produce higher, more operationally relevant FWI values than the standard noon computation.
- **Integration with SPLIF operational protocols**: The fire weather product has actionable value only if it is integrated into the Córdoba SPLIF dispatch system. This requires agreeing on decision thresholds, uncertainty communication, and update cadence — a technical translation problem as much as a scientific one.

### Sentinel and ERA5-Land variables
Sentinel-2 NDWI (B08/B11), NBR (B08/B12) z-scores; ERA5-Land `t2m`, `relative_humidity`, `wind_speed`, `i10fg`, `tp`, `swvl1`.

---

## Fusion Idea 3: Root-Zone Water Deficit Mapping — ERA5-Land Soil Moisture Profiles × Sentinel-1 SAR

### The problem
Surface soil moisture is detectable from Sentinel-1 C-band SAR backscatter — but only in the top 3–5 cm of soil, which decouples from the root-zone water content (0–100 cm) within hours after rainfall. For crop stress assessment, fire danger, and groundwater depletion monitoring, root-zone moisture is the physically relevant quantity; surface moisture is a noisy, rapidly time-varying proxy for it. Converting surface soil moisture observations to root-zone estimates requires an exponential filter (Stroud 1960; Wagner et al. 1999, *Remote Sensing of Environment*) that depends on a characteristic time constant (T*) calibrated against deeper soil moisture measurements — which, in Argentina, essentially do not exist at landscape scale.

### The ERA5-Land × Sentinel fusion
ERA5-Land provides `swvl1` (0–7 cm) and `swvl2`–`swvl4` (7–289 cm) as spatially distributed, physically model-derived root-zone estimates. Sentinel-1 SAR provides the independent surface moisture observation at 10 m. The fusion approach:
1. Use ERA5-Land `swvl1` as the physically modelled expectation for surface moisture — calibrating the Sentinel-1 SAR-to-soil-moisture retrieval at 9 km scale, then disaggregating to 10 m using the spatial variability pattern encoded in Sentinel-1 backscatter.
2. Use the ERA5-Land `swvl1`/`swvl2` ratio (surface-to-profile moisture partitioning) as a dynamic T* estimator for the exponential filter, allowing root-zone estimates that vary with antecedent rainfall patterns rather than using a single climatological constant.
3. Validate the fused root-zone product against any available in-situ moisture measurements from INTA experimental stations.

The output is a 10 m resolution root-zone water availability (RZWA) product, updated every 6–12 days with Sentinel-1 revisit, physically anchored to ERA5-Land model physics, and spatially disaggregated by Sentinel-1's sensitivity to surface conditions.

### Applications
- **Chaco aquifer monitoring** (Argentina Idea 8): When RZWA is low but ERA5-Land `swvl2`–`swvl4` remain partially recharged, vegetation stress is surface-limited and potentially reversible with rain. When RZWA is low and ERA5-Land `swvl3`–`swvl4` are also depleted, the root zone itself is exhausted — a signature consistent with water table drawdown below root depth from extraction.
- **Post-fire erosion timing** (Fire Idea 4): In the immediate post-fire period, surface hydrophobicity decouples Sentinel-1 surface moisture from subsurface infiltration. ERA5-Land `sro` provides the expected surface runoff fraction; the Sentinel-1 × ERA5-Land RZWA product identifies whether post-fire rain events generate shallow overland flow (erosion risk, turbidity) or are absorbed by dry sub-surface (low erosion risk).
- **Pampas dryland salinization** (Córdoba Idea 8): Rising water tables that drive salinization manifest as anomalously high `swvl3`–`swvl4` relative to the long-term ERA5-Land baseline — because recharge is exceeding drainage. Pixels where ERA5-Land deep moisture is persistently above the historical 90th percentile while Sentinel-2 NDVI shows progressive stress may be experiencing salinization-driven crop failure rather than drought.

### Key open challenges
- **ERA5-Land `swvl` calibration against Argentine soils**: ERA5-Land uses the ECMWF HTESSEL land surface scheme, which has a global soil texture map that may not accurately represent Argentine vertisols (heavy clay, swelling behavior) in the eastern Pampas or the sandy soils of the Chaco. Systematic bias in ERA5-Land soil moisture relative to INTA field observations needs to be characterized and corrected before the product is used for decision-making.
- **Sentinel-1 orbital geometry consistency**: Ascending and descending Sentinel-1 passes have different sensitivity to surface moisture due to incidence angle differences. The fusion must use consistent orbital geometry tracks to avoid introducing systematic artifacts in the RZWA time series.
- **Validation data scarcity**: INTA's soil moisture monitoring network in Argentina has fewer than 30 automated stations. Sparse as it is, this network provides the only independent validation for the fused RZWA product; designing the validation experiment to maximize the information extracted from this small sample size requires careful spatial stratification across soil types and land covers.

### Sentinel and ERA5-Land variables
Sentinel-1 VV/VH backscatter (IW mode); ERA5-Land `swvl1`–`swvl4`, `tp`, `sro`, `ssro`, `src`.

---

---

# Complementary Free Data Sources

Sentinel-1 and Sentinel-2 are the core observational layer, but most of the applications above require additional data to close the causal chain — attributing a satellite-observed change to a specific driver, validating spectral proxies against ground measurements, or providing the physical context (topography, rainfall, soil type) that governs how the landscape responds. The following sources are all freely accessible, globally or nationally consistent, and georeferenced at resolutions that are useful alongside 10 m Sentinel data.

Each entry notes: spatial resolution, temporal coverage, what it contributes, and its primary access point.

---

## Terrain and Topography

### Copernicus DEM (GLO-30)
**Resolution**: 30 m | **Coverage**: Global | **Epoch**: 2011–2015 (TanDEM-X derived)

The best freely available global DEM. Copernicus DEM has lower void frequency and better accuracy in steep terrain than SRTM, and is recommended over SRTM for all Andean and Sierran applications. Used in: topographic illumination correction for Sierras imagery, slope/aspect maps for erosion modeling (Fire Idea 4), hillshade-corrected reflectance composites.

Access: `opentopography.org`, Copernicus Land Service, or directly via AWS S3 (`copernicus-dem-30m`). Also pre-processed in Google Earth Engine as `COPERNICUS/DEM/GLO30`.

### SRTM 30m (NASA/USGS)
**Resolution**: 30 m | **Coverage**: ±60° latitude | **Epoch**: February 2000

Older than Copernicus DEM but has a longer track record in published workflows. Useful as a second source for cross-validation. Particularly relevant for the RUSLE erosion model inputs (Fire Idea 4) since many published calibration studies used SRTM.

Access: USGS EarthExplorer, NASA Earthdata, GEE as `USGS/SRTMGL1_003`.

### HydroSHEDS / HydroBASINS
**Resolution**: 90 m (conditioned DEM), 15 arc-sec (~500 m) drainage network | **Coverage**: Global

Hydrologically conditioned terrain derivatives: flow direction, flow accumulation, sub-catchment boundaries, river network. Essential for delineating the San Roque catchment (Fire Idea 4), sub-catchments of the Suquía basin (Córdoba Idea 10), and drainage basins feeding Mar Chiquita (Córdoba Idea 1). HydroBASINS provides pre-computed nested catchment polygons at multiple scales.

Access: `hydrosheds.org` (free registration).

---

## Meteorology and Climate

### CHIRPS v2.0 (Climate Hazards Group InfraRed Precipitation with Station data)
**Resolution**: 0.05° (~5 km) | **Temporal**: Daily, 1981–present | **Latency**: ~3 weeks

The standard precipitation product for South America. Merges satellite IR estimates with rain gauge records. Provides daily rainfall at sub-provincial scale — the core input for Rain Use Efficiency (RUE) calculations (Patagonian desertification, Arg. Idea 2), attribution of NDVI anomalies to drought vs. land degradation, and the rainfall-turbidity baseline for San Roque (Fire Idea 4). Resolution is 5 km — useful at landscape scale but not individual field scale.

Access: `chc.ucsb.edu/data/chirps`, GEE as `UCSB-CHG/CHIRPS/DAILY`.

### ERA5-Land (ECMWF Copernicus via CDS)
**Resolution**: 0.1° (~9 km) | **Temporal**: Hourly, 1950–present (~5-day latency) | **Parent reanalysis**: ERA5 at 0.25° (~28 km)

ERA5-Land is the land-surface component of ECMWF's ERA5 reanalysis, reprocessed at finer resolution by running the land model forced by ERA5 atmospheric fields. It is the most comprehensive freely available gridded land-surface climate dataset globally. The satview ERA5-Land ingestor downloads and reprojects all non-snow variables to match the Sentinel spatial reference system, providing the following variable groups per date:

**Atmospheric** (surface and near-surface): 2 m temperature (`t2m`, °C), 2 m dewpoint (`d2m`, °C), skin temperature (`skt`, °C), surface pressure (`sp`, kPa), 10 m U/V wind components (`u10`, `v10`, m/s), 10 m wind gust (`i10fg`, m/s). Derived on ingest: `wind_speed`, `wind_direction`, `relative_humidity`.

**Radiation and heat fluxes** (daily accumulations converted to W/m²): surface solar radiation downwelling (`ssrd`), net solar radiation (`ssr`), thermal radiation downwelling (`strd`), net thermal radiation (`str`), latent heat flux (`slhf`), sensible heat flux (`sshf`), forecast albedo (`fal`).

**Water cycle** (daily accumulations, mm): total precipitation (`tp`), total evaporation (`e`), potential evaporation (`pev`), total runoff (`ro`), surface runoff (`sro`), sub-surface runoff (`ssro`), skin reservoir content (`src`).

**Soil** (volumetric water content m³/m³ and temperature °C at four depth layers): `swvl1`/`stl1` (0–7 cm), `swvl2`/`stl2` (7–28 cm), `swvl3`/`stl3` (28–100 cm), `swvl4`/`stl4` (100–289 cm).

**Vegetation**: leaf area index for high vegetation (`lai_hv`) and low vegetation (`lai_lv`), m²/m².

**Cross-application integration within this document:**

- *Fire ignition back-projection* (Fire Idea 1): hourly `wind_speed` and `wind_direction` at the time of each fire detection allow probabilistic back-projection of the ignition origin within the observed burn perimeter. ERA5-Land at 9 km provides spatially distributed wind fields across the full Sierras rather than interpolating from a handful of valley-floor stations.
- *Spatially distributed fire danger* (Fire Idea 3): `swvl1` (0–7 cm soil moisture), `relative_humidity`, `t2m`, and `pev` provide a physically grounded fuel moisture state independent of sparse in-situ weather stations. The ratio `pev / tp` (atmospheric demand vs. supply) at ERA5-Land resolution captures topographic moisture gradients across the Sierras far better than a single-station FWI value.
- *Post-fire erosion and reservoir turbidity* (Fire Idea 4): `sro` (surface runoff) and `tp` identify the rainfall events that trigger sediment pulses to San Roque after high-severity burns. `src` (skin reservoir content) is the first-order control on Hortonian overland flow — when `src` reaches saturation over burned, hydrophobic soils, surface runoff onset can be anticipated hours before a rain event produces detectable SAR signal change.
- *Chaco aquifer depletion attribution* (Argentina Idea 8): `swvl1`–`swvl4` multi-layer soil moisture distinguishes drought-driven vegetation stress (deficit uniform across all four depth layers) from extraction-driven stress (deficit concentrated in `swvl1`–`swvl2` while deeper layers retain partial recharge). This disambiguation is impossible from Sentinel-2 NDVI anomalies alone.
- *Patagonian Rain Use Efficiency* (Argentina Idea 2): `tp` provides an alternative to or cross-validation of CHIRPS for RUE computation; `pev` enables direct aridity index calculation per ERA5-Land pixel, without deriving VPD from secondary sources.
- *Mar Chiquita lake inflow estimation* (Córdoba Idea 1): `ro` summed across the 280,000 km² upstream basin provides inflow estimates for dates when INA gauges are offline, sparse, or inaccessible. The `sro`/`ssro` split also allows separating fast surface response from slow groundwater-mediated inflow, which matters for salinity dynamics.
- *Bofedal hydrology* (Argentina Idea 10): `swvl1` and `tp` disambiguate whether declining wet-season NDVI amplitude reflects reduced precipitation (climate) or declining water table support (extraction- or glacier-melt-driven). `pev` exceeding `tp` persistently over multiple seasons is a leading indicator of bofedal water deficit before spectral signatures appear.
- *Glacier mass balance and ablation* (Argentina Idea 6): `skt` and `strd` provide the longwave energy balance components driving ice and snow melt; `tp` distinguishes snowfall from rain at glacial elevations (rain-on-snow events accelerate ablation disproportionately). `ssrd` combined with `fal` enables albedo-feedback tracking as firn is exposed.

Access: Copernicus Climate Data Store (CDS), `cds.climate.copernicus.eu`, free with registration. Also available in GEE as `ECMWF/ERA5_LAND/HOURLY`. The satview ingestor handles CDS authentication, variable selection, reprojection to the Sentinel CRS, and unit conversion (K → °C, Pa → kPa, m → mm, J/m² → W/m²).

### TerraClimate
**Resolution**: ~4 km | **Temporal**: Monthly, 1958–present

Long monthly climate time series (temperature, precipitation, VPD, PDSI drought index, actual evapotranspiration, soil water content). Better temporal depth than ERA5 at moderate spatial resolution. Useful for long-term drought climatology (identifying the 2018–2020 multi-year drought that preceded the 2020 Sierras fires in a century-long context) and for RUE baseline construction.

Access: GEE as `IDAHO_EPSCOR/TERRACLIMATE`, or `climatologylab.org`.

### MODIS MOD11A1 / MYD11A1 — Land Surface Temperature
**Resolution**: 1 km | **Temporal**: Daily (Terra + Aqua), 2000–present

Daily land surface temperature (LST) at 1 km. Used in: reservoir thermal stratification assessment (cyanobacteria bloom precondition, Córdoba Idea 7), urban heat island mapping, fumarole/geothermal anomaly detection (Andean volcanic ideas). The long MODIS record (2000–present) provides thermal baselines extending before the Sentinel era.

Access: NASA Earthdata / LPDAAC, GEE as `MODIS/061/MOD11A1`.

---

## Fire

### MODIS FIRMS — Active Fire Detections (VIIRS 375m + MODIS 1km)
**Resolution**: 375 m (VIIRS S-NPP/NOAA-20), 1 km (MODIS) | **Temporal**: Near real-time (3 h latency), 2000–present (MODIS), 2012–present (VIIRS)

The standard active fire product. Provides point detections with confidence level, fire radiative power (FRP), and acquisition time. Used in: constructing the historical fire record for the Sierras (Fire Idea 1), validating Sentinel-2 fire perimeters during smoke-obscured periods, estimating fire intensity as a proxy for burn severity. VIIRS at 375 m is much better than MODIS at 1 km for resolving fire spread in the patchy Sierran landscape.

Access: `firms.modaps.eosdis.nasa.gov` (bulk download or API), also in GEE as `FIRMS`.

### Global Fire Emissions Database (GFED4s)
**Resolution**: 0.25° | **Temporal**: Monthly, 1997–present; daily, 2003–present

Gridded estimates of burned area, fire emissions (CO₂, CO, CH₄, NOx, PM2.5), and fractional contributions by ecosystem type (savanna, forest, peat). Provides the regional-scale context for Córdoba fire carbon flux estimates. The 0.25° resolution is too coarse for local attribution but useful for situating Sierras fires within the Argentine national fire emissions budget.

Access: `globalfiredata.org`.

### MCD64A1 — MODIS Burned Area
**Resolution**: 500 m | **Temporal**: Monthly, 2000–present

Monthly burned area maps derived from MODIS. The only freely available burned area product with a 25-year record — essential for reconstructing the fire history of the Sierras before the Sentinel era (2000–2015). At 500 m it misses smaller fires (<50 ha) but captures the major fire years and enables comparison of 2020 against the full 2000–2019 baseline.

Access: NASA LPDAAC, GEE as `MODIS/061/MCD64A1`.

---

## Vegetation and Land Cover

### MapBiomas Argentina
**Resolution**: 30 m | **Temporal**: Annual, 1985–present

Annual land use / land cover maps for Argentina built from Landsat and Sentinel-2 time series using the MapBiomas platform (originally developed for Brazil). Covers native forest, agriculture, urban, water, and other classes. Critical for: establishing land cover baselines before the Sentinel era, defining training areas for change detection algorithms, and cross-referencing detected clearings against expected land use. MapBiomas Argentina is the single most useful national land cover product for the Chaco deforestation monitoring idea and for the Pampas SOC stratification.

Access: `brasil.mapbiomas.org/en` (Argentina collection), Google Earth Engine.

### ESA CCI Land Cover
**Resolution**: 300 m | **Temporal**: Annual, 1992–2020

A 28-year annual global land cover time series. Too coarse to replace Sentinel-2 for any site-specific analysis but invaluable for long-term trend context and for initializing change-detection algorithms where pre-Sentinel baselines are needed. The 1992–2014 record is the only globally consistent dataset that extends far enough back to characterize land use before many of the changes described in this document began.

Access: ESA CCI LC website (free registration), GEE as `ESA/CCI/FireCCI/5_1`.

### Hansen Global Forest Change (GFC) v1.11
**Resolution**: 30 m | **Temporal**: Annual forest loss, 2000–2023; canopy cover, 2000

The reference product for tropical deforestation monitoring globally. Annual tree cover loss flags and cumulative canopy cover map. Used for: Chaco deforestation attribution (Argentina Idea 1), Yungas corridor fragmentation (Argentina Idea 9), cross-validation of Sentinel-2-derived clearing detections. The 30 m resolution misses sub-hectare clearings (Sierras residential development) and mis-classifies fire-driven canopy loss as deforestation, but is useful for establishing the long pre-Sentinel forest loss record.

Access: `globalforestwatch.org`, GEE as `UMD/hansen/global_forest_change_2023_v1_11`.

### GEDI Level 2/4 — Canopy Height and Aboveground Biomass
**Resolution**: 25 m circular footprints (~60 m along-track spacing) | **Temporal**: 2019–present (on ISS)

GEDI (Global Ecosystem Dynamics Investigation) is a space lidar that measures vegetation vertical structure. Its aboveground biomass density (AGBD) product provides the only free, globally consistent canopy height and biomass estimates. For Córdoba: validating Sentinel-2-derived vegetation structure inferences (Bosque Serrano condition), estimating aboveground carbon lost in the 2020 fires, and quantifying *Ligustrum* canopy height anomalies (the invasive forms a taller, denser canopy than native scrub). GEDI's point-cloud sampling is sparse (~60 m between footprints) but covers the full Sierras repeatedly.

Access: NASA Earthdata (LPDAAC), GEE as `LARSE/GEDI/GEDI02_A_002_MONTHLY`.

---

## Soil

### SoilGrids 2.0 (ISRIC)
**Resolution**: 250 m | **Coverage**: Global | **Depth layers**: 0–5, 5–15, 15–30, 30–60, 60–100, 100–200 cm

Machine-learning-predicted soil properties at 6 depth layers: organic carbon, bulk density, clay/sand/silt fractions, pH, CEC, and nitrogen. The primary free source for soil physical and chemical properties at landscape scale. For Córdoba: SOC baseline for the Pampas (Arg. Idea 5), soil erodibility K-factor input for RUSLE post-fire erosion modeling (Fire Idea 4), soil water-holding capacity for hydrological modeling.

SoilGrids comes with per-pixel uncertainty estimates (5th/95th percentile predictions) — important for propagating model uncertainty in any application that uses it as an input.

Access: `soilgrids.org` (WCS/WMS), Zenodo for bulk download.

### OpenLandMap Soil Data
**Resolution**: 250 m | **Coverage**: Global

A set of independently derived global soil maps at 250 m, including SOC, texture, pH, and bulk density, compiled and harmonized by OpenGeoHub. Useful as a cross-validation source against SoilGrids and for Argentina-specific studies where the two products disagree.

Access: `openlandmap.org`, Zenodo datasets.

---

## Hydrology and Surface Water

### JRC Global Surface Water Explorer (Pekel et al.)
**Resolution**: 30 m | **Temporal**: Monthly, 1984–present

Maps permanent and seasonal water presence, water occurrence frequency, seasonality, recurrence, and change from 38 years of Landsat. The most important complementary source for Mar Chiquita (Córdoba Idea 1): the 38-year water extent record contextualizes the Sentinel era within the full post-1977 lake level cycle. Also used for Paraná Delta inundation history (Argentina Idea 3), reservoir surface area change over decades.

Access: GEE as `JRC/GSW1_4/GlobalSurfaceWater`, or `global-surface-water.appspot.com` for visualization.

### SWOT (Surface Water and Ocean Topography)
**Resolution**: ~100 m (rivers ≥50 m wide), ~250 m (lakes ≥6.25 km²) | **Temporal**: 21-day repeat, 2022–present

Brand-new satellite (launched December 2022) measuring water surface elevation and extent. For Argentina: Paraná River water levels relevant to Delta flood regime (Argentina Idea 3), Mar Chiquita lake surface elevation (Córdoba Idea 1). SWOT provides water surface slope, which can be used to estimate river discharge without in-stream gauges — a major capability for basins like the Paraná tributaries where gauge coverage is sparse.

Access: NASA PO.DAAC (`podaac.jpl.nasa.gov`), free with Earthdata registration.

### INA — Red de Alerta Hidrológica (Argentina-specific)
**Resolution**: Point (gauge stations) | **Temporal**: Real-time and historical, varies by station

Argentina's national hydrological network operated by INA (Instituto Nacional del Agua). Provides river level and discharge at major monitoring stations across the country, including the Suquía at Córdoba city, the Paraná at multiple points, and the rivers feeding Mar Chiquita. Essential for validating satellite-derived inundation and turbidity products. Data accessibility is uneven — some records require institutional data-sharing agreements; others are on the SIyAH portal.

Access: `ina.gob.ar`, SIyAH (Sistema de Información y Alerta Hidrológico).

---

## Atmosphere and Air Quality

### Sentinel-5P TROPOMI
**Resolution**: 3.5 × 5.5 km | **Temporal**: Daily, 2018–present

ESA's atmospheric chemistry mission. Measures NO₂, CO, SO₂, CH₄, O₃, aerosol index, and UV. For fire applications: CO and aerosol optical depth during the 2020 Sierras fires quantify smoke transport and exposure; SO₂ detects volcanic degassing at Copahue and other SVZ volcanoes (Argentina Idea 4). Free and open, same data policy as Sentinel-1/2.

Access: Copernicus Data Space Ecosystem (same as Sentinel-1/2), GEE as `COPERNICUS/S5P/OFFL/L3_CO`.

### MODIS MOD04 / MYD04 — Aerosol Optical Depth
**Resolution**: 3 km (Dark Target + Deep Blue), 10 km | **Temporal**: Daily, 2000–present

Daily aerosol optical depth. For fire applications: mapping smoke plume extent and intensity during the 2020 fires. For Mar Chiquita: dust emissions from desiccating lake beds are detectable as elevated AOD events correlating with high wind days and exposed playa extent (Córdoba Idea 1).

Access: NASA LAADS DAAC, GEE as `MODIS/061/MOD04_3K`.

---

## Human Geography and Infrastructure

### Global Human Settlement Layer (GHSL) — JRC/EU
**Resolution**: 10 m built-up (GHS-BUILT-S), 100 m population (GHS-POP) | **Temporal**: 1975, 1990, 2000, 2005, 2010, 2015, 2020 epochs

EU Joint Research Centre product mapping global built-up area and population density at multi-decadal epochs. The 10 m GHS-BUILT-S product (from Sentinel-2) is the most relevant: it provides a validated starting point for WUI analysis (Fire Idea 5) and informal settlement monitoring (Argentina Idea 7, Córdoba Idea 10), and it allows cross-validation of Sentinel-2-derived impervious cover estimates.

Access: `ghsl.jrc.ec.europa.eu` (free download).

### OpenStreetMap (OSM)
**Resolution**: Vector (varies by contributor density) | **Temporal**: Continuously updated

Crowd-sourced road network, building footprints, land use polygons, and points of interest. For Córdoba: road network for fire ignition attribution (Fire Idea 1 — roads are a primary ignition-proximity factor), fuel break locations, evacuation route analysis (Fire Idea 5). OSM coverage in the Sierras is good for major roads and towns; sparse for rural tracks and buildings.

Access: `download.geofabrik.de` (Argentina extract), Overpass API for custom queries.

### IDECOR — Infraestructura de Datos Espaciales de Córdoba
**Resolution**: Varies | **Coverage**: Córdoba province

The provincial spatial data infrastructure for Córdoba. Hosts official GIS layers including: provincial and departmental boundaries, protected area boundaries and zoning, cadastral parcels (catastro), hydrological network, road network, and provincial native forest zoning maps (critical for the Bosque Serrano monitoring ideas). Some layers are freely downloadable; others are accessible via WMS/WFS services.

Access: `idecor.gob.ar`.

### IDERA — Infraestructura de Datos Espaciales de la República Argentina
**Resolution**: Varies | **Coverage**: National

The national spatial data infrastructure. Central access point for IGN (Instituto Geográfico Nacional) layers including: topographic maps, administrative boundaries, place names, and infrastructure. Key layer: IGN's national native forest zoning maps produced under Ley 26331 — the legal baseline required for all deforestation monitoring applications.

Access: `idera.gob.ar`.

---

## Biodiversity and Species Occurrence

### GBIF — Global Biodiversity Information Facility
**Resolution**: Point occurrences (coordinate + uncertainty radius) | **Temporal**: Historical to present

Aggregates species occurrence records from natural history collections, citizen science (iNaturalist), and research surveys globally. For Córdoba: field-validated *Ligustrum* occurrence records for training the invasive detection classifier (Fire Idea 6); native Bosque Serrano species occurrence records for defining reference spectral signatures; wildlife occurrence data for corridor analysis (Argentina Idea 9).

Access: `gbif.org` (free, DOI-citable downloads).

### iNaturalist
**Resolution**: Point occurrences | **Temporal**: 2008–present (accelerating)

Citizen science species observations with photos, georeferenced to GPS coordinates. Particularly dense in Argentina's Sierras de Córdoba region due to active local naturalist communities. Provides recent, photo-validated *Ligustrum* and native shrub occurrence points that are more temporally current than GBIF (which lags by months to years due to data publishing pipelines). Accessible via API.

Access: `inaturalist.org/observations` (API or bulk export).

---

## Argentina-Specific National Sources

### MapBiomas Argentina Alerta
**Resolution**: 30 m | **Temporal**: Biweekly alerts, 2019–present

Near-real-time deforestation alerts for Argentina derived from Landsat and Sentinel-2, specifically calibrated for Argentine ecosystems (Chaco, Espinal, Yungas). Provides polygon alerts with date range and area. The most operationally relevant deforestation alert product for Argentine enforcement agencies.

Access: `alerta.mapbiomas.org`.

### CONAE — SAOCOM Products
**Resolution**: 10–100 m | **Temporal**: ~8-day repeat, 2018/2019–present

Argentina's own L-band (23 cm wavelength) SAR constellation (SAOCOM-1A and 1B). L-band penetrates vegetation more deeply than Sentinel-1's C-band, providing better sensitivity to soil moisture under canopy cover. Relevant for: soil moisture under Bosque Serrano canopy (fire danger, Fire Idea 3), soil moisture in the Pampas (salinization dynamics, Córdoba Idea 8), vegetation structure in dense forests. Free for Argentine registered users via CONAE's data portal.

Access: `catalogos.conae.gov.ar`.

### GEOINTA
**Resolution**: Varies (mostly national/provincial scale) | **Coverage**: Argentina

INTA's geospatial data portal. Hosts: national soil map (Carta de Suelos de la República Argentina), agro-ecological zone maps, crop calendar information, research station locations, and field-validated land cover data for the Pampas. The soil map is at 1:50,000 to 1:500,000 scale — coarser than SoilGrids spatially but field-validated and authoritative for Argentine soil taxonomy.

Access: `geointa.inta.gob.ar`.

### INDEC — Censo Nacional Agropecuario (CNA) 2018
**Resolution**: Departmental (partido) level | **Temporal**: 2018 (most recent)

Argentina's agricultural census. Provides: irrigated vs. rainfed area by department, crop type planted areas, livestock head counts, land tenure statistics. Used to stratify Sentinel-2 derived crop type maps (Pampas SOC, Argentina Idea 5) and to cross-reference satellite-derived farming intensity with official production data. Not spatially georeferenced below departmental level but mappable onto administrative boundaries.

Access: `indec.gob.ar/indec/web/Nivel4-Tema-3-8-87`.

---

## Long-Record Optical (Pre-Sentinel)

### Landsat Collection 2 (USGS)
**Resolution**: 30 m | **Temporal**: 1972–present (Landsat 1–9)

The only freely available multi-decadal optical archive with global coverage. Essential for any application requiring baselines before 2015 (the start of the usable Sentinel-2 record). Landsat 8/9 OLI overlap with Sentinel-2 in band design, making inter-mission compositing feasible for time series extending back to 2013. Landsat 5 TM and 7 ETM+ extend coverage to 1984 at 30 m. For the Sierras: the full Landsat record documents fire history, forest loss, and land use change from 1984 onward, preceding the Sentinel era by 30 years.

Access: USGS EarthExplorer, GEE as `LANDSAT/LC09/C02/T1_L2`.

---

## Summary Table

| Source | Resolution | Temporal depth | Primary uses in this document |
|--------|-----------|---------------|-------------------------------|
| Copernicus DEM GLO-30 | 30 m | Static (2011–15) | Terrain correction, slope/aspect, catchment delineation |
| HydroSHEDS | 90 m | Static | Sub-catchment boundaries, river networks |
| CHIRPS | 5 km | 1981–present | Rainfall attribution, RUE baselines, erosion modeling |
| ERA5-Land | 9 km | 1940–present | Wind (fire spread), soil moisture, VPD, InSAR correction |
| TerraClimate | 4 km | 1958–present | Long-term drought climatology, PDSI |
| MODIS LST | 1 km | 2000–present | Reservoir stratification, volcanic thermal anomalies |
| MODIS FIRMS / VIIRS | 375 m–1 km | 2000–present | Active fire history, burn perimeters pre-Sentinel |
| MCD64A1 burned area | 500 m | 2000–present | Fire regime reconstruction 2000–2014 |
| MapBiomas Argentina | 30 m | 1985–present | Land cover baselines, training data |
| Hansen GFC | 30 m | 2000–present | Deforestation baselines, Yungas corridors |
| GEDI | 25 m footprints | 2019–present | Canopy height, aboveground biomass, post-fire structure |
| SoilGrids 2.0 | 250 m | Static | SOC baseline, RUSLE K-factor, soil hydraulic properties |
| JRC Surface Water | 30 m | 1984–present | Mar Chiquita 38-year extent, Delta inundation history |
| SWOT | ~100–250 m | 2022–present | Water surface elevation, river discharge estimation |
| Sentinel-5P TROPOMI | 3.5 × 5.5 km | 2018–present | Fire smoke, volcanic SO₂, atmospheric context |
| GHSL built-up | 10 m | 1975–2020 epochs | WUI baselines, informal settlement reference |
| OpenStreetMap | Vector | Ongoing | Roads, buildings, fuel breaks |
| IDECOR | Vector | Ongoing | Provincial zoning, cadastre, native forest categories |
| IDERA / IGN | Vector | Ongoing | Administrative boundaries, Ley 26331 forest zoning |
| GBIF / iNaturalist | Point | Historical–present | Species validation, invasive plant training points |
| MapBiomas Alerta | 30 m | 2019–present | Near-real-time deforestation alerts |
| CONAE SAOCOM | 10–100 m | 2018–present | L-band soil moisture, vegetation structure |
| Landsat Collection 2 | 30 m | 1972–present | Pre-Sentinel baselines, 50-year land use history |

---

## References (selected)

- Bucci, S.J. et al. (2018). Drought and fire effects on the hydrology of the Paraná Delta. *Wetlands*.
- Euillades, L.D. et al. (2017). Time series InSAR analysis for Andean volcanic deformation. *JGR Solid Earth*.
- Gassó, S. & Stein, A. (2007). Does dust from Patagonia affect the Southern Hemisphere? *JGR Atmospheres*, 112.
- Jobbagy, E.G. & Jackson, R.B. (2004). Groundwater use and salinization with grassland afforestation. *Global Change Biology*.
- León, R.J.C. & Aguiar, M.R. (1985). El deterioro por uso pastoril en estepas herbáceas patagónicas. *Phytocoenologia*.
- Paviolo, A. et al. (2016). A biodiversity hotspot losing its top predator: the challenge of jaguar conservation in the Atlantic Forest of South America. *Scientific Reports*.
- Prince, S.D. et al. (2009). Detecting and mapping tropical dryland forest degradation using time series analysis of satellite data. *Global Environmental Change*.
- Rabinowitz, A. & Zeller, K.A. (2010). A range-wide model of landscape connectivity and conservation for the jaguar. *Biological Conservation*, 143.
- Rogge, D. et al. (2018). Building an exposed soil composite processor and exploring SWIR-based soil organic carbon prediction. *Remote Sensing of Environment*.
- SEGEMAR/IANIGLA (2018). Inventario Nacional de Glaciares. CONICET/MAyDS, Buenos Aires.
- UMSEF/MAyDS (2022). Monitoreo de la Superficie de Bosque Nativo de Argentina. Ministerio de Ambiente y Desarrollo Sostenible.
- Vitale, S. et al. (2021). InSAR monitoring of volcanic unrest in the Southern Volcanic Zone of the Andes. *Remote Sensing*.
- Walter, T.R. et al. (2021). Domuyo volcano (Argentina): evidence for a large geothermal system. *JGR Solid Earth*.
- Wessels, K.J. et al. (2012). Limits to detectability of land degradation by remote sensing in semi-arid environments. *Remote Sensing of Environment*, 125.
- Shakesby, R.A. & Doerr, S.H. (2006). Wildfire as a hydrological and geomorphological agent. *Earth-Science Reviews*, 74.
- Key, C.H. & Benson, N.C. (2006). Landscape assessment: ground measure of severity; remote sensing of severity. FIREMON: Fire Effects Monitoring and Inventory System. USDA Forest Service.
- Miller, J.D. & Thode, A.E. (2007). Quantifying burn severity in a heterogeneous landscape with a relative version of the delta Normalized Burn Ratio. *Remote Sensing of Environment*, 109.
- Bar Massada, A. et al. (2013). Wildfire ignition-distribution modelling: a comparative study in the Huron–Manistee National Forests, Michigan, USA. *International Journal of Wildland Fire*.
- Kreye, J.K. et al. (2014). Toward a mechanism for eastern North American forest mesophication. *PLOS ONE*.
- Fuentes, N.R. et al. (2014). Ligustrum lucidum W.T. Aiton (broad-leaved privet): a widely naturalized invasive tree. *Biological Invasions*, 16.
- Zak, M.R. et al. (2008). What drives accelerated land cover change in central Argentina? *Biotropica*, 40(2).
- Jobbágy, E.G. & Jackson, R.B. (2004). Groundwater use and salinization with grassland afforestation. *Global Change Biology*, 10(8).
- Fuentes, N.R. et al. (2014). Ligustrum lucidum W.T. Aiton (broad-leaved privet): a widely naturalized invasive tree. *Biological Invasions*, 16.
- Ombrello, T. et al. (2021). Cyanobacteria blooms in Córdoba reservoirs: drivers and management implications. *Limnetica*.
- Díaz, S. et al. (1999). Plant functional types and ecosystem function in relation to global change in a dry scrubland of Argentina (Sierras de Córdoba). *Journal of Vegetation Science*.
