# Creative Side-Project Ideas from satview

## What you already have

**satview** can fetch and process **Sentinel-2** (optical), **Sentinel-1** (SAR), and **ERA5-Land** (weather) data for two AOIs in Córdoba, Argentina. It produces animated time-lapses, composites, weather overlays, and has cloud/quality filtering.

---

## Tier 1 — Build with what you have today

### 1. Seasonal Wallpaper Engine
Generate looping desktop/phone wallpapers from false-color Sentinel-2 composites that cycle through real seasons. A cron job fetches the latest cloud-free image, renders it in your favorite band preset, and sets it as your wallpaper. Beautiful and zero-effort after setup.

**Effort:** ~1 day. Just a wrapper around `bin/animate.py` + `bin/download.py` + OS wallpaper API.

### 2. Phenological Clock
A circular (polar) visualization where each ring is one year, angle = day-of-year, and color = NDVI or false-color composite. Reveals how the green/brown cycle shifts year-to-year — drought years visually compress or delay the green arc. Makes a stunning print.

**Effort:** ~2-3 days. Needs NDVI computation (B08-B04)/(B08+B04) from existing bands + matplotlib polar plot.

### 3. Burn Scar Archaeology Map
Stack every fire event from 2015-present as translucent colored layers on a single canvas — older burns in cool tones, recent in hot. Creates a "geological strata" effect showing how fire repeatedly reshapes the same landscape. Great for a poster or interactive web map.

**Effort:** ~1 week. Uses the dNBR pipeline concept from `paravachasca_fire_history.md`.

### 4. "How Green Is My Valley?" Dashboard
A single-page web app showing the current NDVI anomaly for Paravachasca vs. the 9-year baseline. Green = thriving, brown = stressed. Add ERA5-Land temp and precip sparklines for context. Could send you a weekly Telegram/email digest.

**Effort:** ~3-4 days. Flask/FastAPI + existing pipeline + simple anomaly math.

### 5. Weather × Landscape Correlation Explorer
Interactive scrubber: slide through dates and see side-by-side panels of (a) Sentinel-2 true color, (b) ERA5 temperature heatmap, (c) ERA5 precipitation, (d) NDVI. Reveals how a heatwave or drought event propagates from weather into visible landscape change.

**Effort:** ~1 week. Streamlit or Panel app reading your existing processed GeoTIFFs.

---

## Tier 2 — Small additions to your pipeline

### 6. Satellite Postcard Generator
For any date + location, render a beautiful composite, overlay weather stats (temp, wind, humidity), and have a VLM write a poetic one-line description. Output: a shareable "postcard from space." Could be a Telegram bot.

**New:** VLM API call (Claude/GPT-4o), postcard template renderer.
**Effort:** ~1 week.

### 7. Fire Lookout Tower (Virtual)
A web dashboard that combines your fire risk composite with **NASA FIRMS** near-real-time active fire data (free API, 375m VIIRS, ~3hr latency). Shows current fire danger level + any active detections on an interactive map. Alert via push notification.

**New:** FIRMS API integration (`https://firms.modaps.eosdis.nasa.gov/api`), Leaflet/Mapbox web map.
**Effort:** ~1-2 weeks.

### 8. Satellite-Ground Truth Photo Matcher
Take a photo with your phone → upload → the app finds the exact Sentinel-2 pixel, shows you what your location looks like from space on the nearest cloud-free date, plus NDVI/weather at that point. "Your selfie from 786 km up."

**New:** GPS EXIF extraction, pixel lookup in existing rasters, simple web/mobile UI.
**Effort:** ~1 week.

### 9. River Pulse Monitor
Track Río Anisacate's visible width, water index (NDWI), and riparian greenness over time. Correlate with ERA5-Land precipitation. Alert when the river is abnormally narrow (drought) or wide (flood risk).

**New:** NDWI computation, river centerline extraction (or manual digitization), width measurement algorithm.
**Effort:** ~2 weeks.

### 10. Climate Anomaly Calendar
A GitHub-contributions-style grid where each cell = 1 day, colored by how anomalous that day's temperature/precip/vegetation was vs. historical baseline. One glance shows you the "personality" of a year. Could be auto-generated annually as a poster.

**New:** ERA5-Land daily anomaly computation, calendar heatmap renderer (calplot or custom matplotlib).
**Effort:** ~3-4 days.

---

## Tier 3 — Additional data sources unlock new possibilities

### 11. Urban Sprawl Time Machine
Combine **Landsat** (free, 30m, back to 1984) with your Sentinel-2 archive to create a 40-year time-lapse of how Anisacate/Alta Gracia/Villa General Belgrano have expanded into the Sierras. Add **GHSL** built-up layers for quantitative impervious surface tracking.

**New sources:** Landsat Collection 2 (via USGS EarthExplorer or Google Earth Engine), GHSL rasters.
**Effort:** ~2-3 weeks.

### 12. Night Light Economy Tracker
Use **VIIRS Day/Night Band** (monthly, 500m, free from EOG/NOAA) to track nighttime light intensity in the Paravachasca valley. Correlate with construction permits, tourism seasons, or power outages. Night lights are a surprisingly good proxy for economic activity.

**New sources:** VIIRS DNB monthly composites (`https://eogdata.mines.edu/products/vnl/`).
**Effort:** ~1 week for ingestion + visualization.

### 13. Air Quality Witness
Use **Sentinel-5P TROPOMI** (free, 2018+) to track NO2, CO, and aerosol index over Córdoba. Overlay with fire events to show smoke plume extent and duration. Could correlate with ERA5-Land wind to show where smoke travels.

**New sources:** Sentinel-5P via CDSE (same auth you already have), TROPOMI L2 products.
**Effort:** ~2 weeks.

### 14. Biodiversity Hotspot Finder
Cross-reference **iNaturalist** species observations (free API) with your NDVI/vegetation health maps to find where biodiversity clusters correlate with landscape condition. Identify "silent losses" where species observations drop off after fire or clearing events.

**New sources:** iNaturalist API (`api.inaturalist.org/v1`), GBIF occurrence data.
**Effort:** ~2 weeks.

### 15. Historical Aerial Photo Animator
Argentina's **IGN** has scanned aerial photos from the 1940s onward. Georeference a selection of these, combine with Landsat (1984+) and Sentinel-2 (2015+), and create an 80-year landscape transformation animation. The visual contrast between 1950s and today would be striking.

**New sources:** IGN historical aerials (request access), manual georeferencing.
**Effort:** ~3-4 weeks (georeferencing is the bottleneck).

---

## Data sources summary

| Source | Already integrated | Free | What it adds |
|---|---|---|---|
| Sentinel-2 | ✅ | ✅ | Optical imagery, vegetation indices |
| Sentinel-1 | ✅ | ✅ | All-weather SAR |
| ERA5-Land | ✅ | ✅ | Weather/climate variables |
| NASA FIRMS/VIIRS | ❌ | ✅ | Near-real-time active fire |
| VIIRS Night Lights | ❌ | ✅ | Nighttime economic activity |
| Sentinel-5P TROPOMI | ❌ | ✅ | Air quality, smoke plumes |
| Landsat Collection 2 | ❌ | ✅ | 40+ year optical history |
| GHSL Built-up | ❌ | ✅ | Multi-decade urbanization |
| iNaturalist / GBIF | ❌ | ✅ | Species occurrence points |
| MODIS MCD64A1 | ❌ | ✅ | Pre-2015 fire history |
| IGN Historical Aerials | ❌ | 🟡 | Pre-satellite landscape baseline |

---

## Top 3 picks for "fun + impactful + buildable"

1. **Phenological Clock** (#2) — visually stunning, publishable, builds directly on existing data
2. **Fire Lookout Tower** (#7) — genuinely useful for the local community, small new integration
3. **Climate Anomaly Calendar** (#10) — quick win, beautiful output, makes ERA5-Land tangible
