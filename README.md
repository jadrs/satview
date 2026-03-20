# satview

Satellite image download and visualization toolkit. Downloads Sentinel-1 and Sentinel-2 imagery from the Copernicus Data Space Ecosystem, extracts and crops bands to location polygons, and generates animated time-lapses.

## Install

```bash
pip install -e .

# For Sentinel downloads:
pip install -e '.[sentinel]'

# For ERA5-Land weather data:
pip install -e '.[era5]'

# For MP4 animation output:
pip install -e '.[mp4]'

# Everything:
pip install -e '.[sentinel,era5,mp4]'
```

**External dependencies:**
- **SNAP GPT** — required for Sentinel-1 processing. Install [ESA SNAP](https://step.esa.int/main/download/snap-download/) and set `paths.snap_root` in `config.json`.
- **ffmpeg** — required for `--format mp4`. Optional; falls back to GIF if missing.

## Credentials

All credentials are stored in a `.env` file in the project root. This file is never committed (it is listed in `.gitignore`).

Copy the template and fill in your values:

```bash
# Copernicus / Sentinel credentials (https://dataspace.copernicus.eu)
COPERNICUS_USER="your@email.com"
COPERNICUS_PASSWORD="your_password"

# ERA5-Land / CDS credentials (https://cds.climate.copernicus.eu → your profile)
CDSAPI_URL="https://cds.climate.copernicus.eu/api"
CDSAPI_KEY="your-cds-api-key"
```

`download.py` loads `.env` automatically on startup — no `source` step needed. Values already present in the environment always take priority over the file, so CI/CD secrets passed as env vars work without modification.

## Configuration

Copy or create `config.json` in your working directory, or point to it via the `SATVIEW_CONFIG` environment variable.

```json
{
  "paths": {
    "cache":     "data/cache",
    "downloads": "data/downloads",
    "snap_root": "third-party/snap",
    "locations": "resources/locations",
    "crs":       "resources/crs"
  },
  "ingestors": {
    "era5_land": {
      "cdsapi_url":  "https://cds.climate.copernicus.eu/api",
      "cdsapi_key":  null,
      "variables":   ["t2m", "d2m", "skt", "sp", "u10", "v10", "i10fg",
                      "ssrd", "ssr", "strd", "str", "slhf", "sshf", "fal",
                      "tp", "e", "pev", "ro", "sro", "ssro", "src",
                      "swvl1", "swvl2", "swvl3", "swvl4",
                      "stl1", "stl2", "stl3", "stl4",
                      "lai_hv", "lai_lv"],
      "derive":      ["wind_speed", "wind_direction", "relative_humidity"],
      "default_hour": "12:00",
      "request_timeout": 600
    },
    "sentinel": {
      "sentinel_1": {
        "product_type": "GRD",
        "graph_file":   "resources/sentinel/s1_grd_preprocessing.xml"
      },
      "sentinel_2": {
        "product_type":        "S2MSI2A",
        "cloudcoverpercentage": 5,
        "cloud_validation": {
          "enabled":                 true,
          "min_clear_fraction":      0.50,
          "relax_cloud_cover_query": 20,
          "candidates_per_window":   5
        }
      }
    }
  }
}
```

### Config keys

| Key | Description |
|-----|-------------|
| `paths.cache` | Processed band GeoTIFFs — keep long-term |
| `paths.downloads` | Raw downloaded zips — shared across locations, may be deleted after processing |
| `paths.snap_root` | Root of the SNAP installation (Sentinel-1 only) |
| `paths.locations` | Directory with `*.geojson` location files and `crs.json` |
| `paths.crs` | Directory with EPSG WKT `.crs` definition files |
| `era5_land.cdsapi_url` | CDS API endpoint. If `null`, falls back to `~/.cdsapirc` or the `CDSAPI_URL` env var. |
| `era5_land.cdsapi_key` | CDS API key. If `null`, falls back to `~/.cdsapirc` or the `CDSAPI_KEY` env var. |
| `era5_land.variables` | Short names of ERA5-Land variables to download (see [ERA5-Land variables](#era5-land-1)). Omit to download all non-snow variables. |
| `era5_land.derive` | Derived variables to compute from raw outputs |
| `era5_land.default_hour` | UTC hour for daily ERA5-Land snapshots (default `"12:00"`) |
| `sentinel_1.product_type` | Always `"GRD"` |
| `sentinel_1.graph_file` | SNAP preprocessing graph for Sentinel-1 |
| `sentinel_2.product_type` | `"S2MSI2A"` (L2A, atmospherically corrected) or `"S2MSI1C"` (L1C) |
| `sentinel_2.cloudcoverpercentage` | Maximum cloud cover % for the API query |
| `cloud_validation.enabled` | Enable SCL-based post-download cloud filtering |
| `cloud_validation.min_clear_fraction` | Hard-reject products below this clear-pixel fraction |
| `cloud_validation.relax_cloud_cover_query` | Relaxed cloud cover % used when `cloud_validation` is on, to get more candidates before SCL scoring |
| `cloud_validation.candidates_per_window` | When decimation is active, maximum number of candidates to download per time window before SCL scoring. Higher values increase the chance of finding a clear image but download more data. Default: `5` |

Advanced download tuning can be added under `ingestors.sentinel.download`:

| Key | Default | Description |
|-----|---------|-------------|
| `http_timeout` | `300` | Seconds per HTTP request |
| `max_retries` | `10` | Retries per API call with exponential backoff |
| `base_delay` | `10` | Initial backoff delay (seconds) |
| `max_delay` | `600` | Backoff cap (seconds) |
| `retry_until_complete` | `false` | Default for `--retry-until-complete` flag |
| `max_download_rounds` | `10` | Outer retry rounds |
| `round_wait` | `600` | Seconds between download rounds |

## Resources

### Locations

Create one `.geojson` file per location in `resources/locations/`. The filename stem is the location ID.

```json
{
  "type": "FeatureCollection",
  "features": [{
    "type": "Feature",
    "properties": { "name": "My Area" },
    "geometry": {
      "type": "Polygon",
      "coordinates": [[
        [-64.45, -31.69],
        [-64.45, -31.74],
        [-64.37, -31.74],
        [-64.37, -31.69],
        [-64.45, -31.69]
      ]]
    }
  }]
}
```

The first feature is used for API queries and band cropping. Coordinates are `[longitude, latitude]` in WGS84, with the ring closed (first = last point).

Also create `resources/locations/crs.json` mapping each location ID to its processing CRS (typically the local UTM zone):

```json
{
  "my_area": "EPSG:32720"
}
```

Place the corresponding WKT definition in `resources/crs/32720.crs` (obtainable via `gdalsrsinfo -o wkt EPSG:32720`).

## Usage

### Download imagery

```bash
python bin/download.py <loc_id> <date_start> <date_end> [OPTIONS]
```

```bash
# Sentinel-2 only
python bin/download.py my_area 20230101 20231231 --mission sentinel_2

# Sentinel-2 + ERA5-Land weather (weather dates aligned to Sentinel acquisitions)
python bin/download.py my_area 20230101 20231231 --mission sentinel_2 era5_land

# ERA5-Land only (downloads one snapshot per day in range)
python bin/download.py my_area 20230101 20231231 --mission era5_land

# ERA5-Land aligned to an existing Sentinel manifest (no Sentinel re-download)
python bin/download.py my_area --mission era5_land \
    --manifest data/cache/my_area/sentinel_2/manifest_20230101_20231231.json

# Both Sentinel missions, weekly decimation, low disk usage
python bin/download.py my_area 20230101 20231231 \
    --mission sentinel_1 sentinel_2 \
    --decimation 1w --streaming --cleanup

# Retry until all LTA (archive) products are retrieved
python bin/download.py my_area 20230101 20231231 \
    --mission sentinel_2 --retry-until-complete
```

After each run a manifest file is written to `data/cache/{location}/{mission}/manifest_{start}_{end}.json` listing the exact product paths that were downloaded and processed. Pass it to `animate.py` with `--manifest` to animate exactly those products.

> **Downloading old data (Long-Term Archive)**
>
> Products older than ~1 year are often offline in the Copernicus Long-Term Archive (LTA). Requesting them queues a retrieval that can take minutes to hours. Use `--retry-until-complete` to keep polling until they come online. To avoid hitting the simultaneous-request quota, combine it with `--decimation`:
>
> ```bash
> python bin/download.py my_area 20140101 20141231 \
>     --mission sentinel_2 --retry-until-complete --decimation 1w
> ```
>
> The default config waits up to ~100 minutes (`max_download_rounds: 10`, `round_wait: 600s`). For slower retrievals, increase these in `config.json`:
>
> ```json
> "download": {
>   "max_download_rounds": 30,
>   "round_wait": 1800
> }
> ```

| Argument | Default | Description |
|----------|---------|-------------|
| `loc_id` | — | Location ID (prefix of the `.geojson` filename) |
| `date_start` | — | Start date (YYYYMMDD) |
| `date_end` | — | End date (YYYYMMDD) |
| `--mission` | `sentinel_1 sentinel_2` | Mission(s) to download; one or more of `sentinel_1`, `sentinel_2`, `era5_land` |
| `--decimation` | — | Keep one product per time window: `7d`, `2w`, `1m`, etc. |
| `--retry-until-complete` | false | Keep retrying until all products (including offline/LTA) are on disk |
| `--cleanup` | false | Delete zip files after processing |
| `--streaming` | false | Download, process, and delete each date-group before starting the next (reduces peak disk usage) |
| `--manifest` | — | Path to a Sentinel manifest JSON. ERA5-Land will be downloaded only for the dates in that manifest; `date_start`/`date_end` are inferred from it when omitted. |
| `--dry-run` | false | Print what would be downloaded without downloading anything |
| `--config` | `SATVIEW_CONFIG` or `./config.json` | Path to config file |

### Generate time-lapse

```bash
# Using a manifest from download.py (recommended — animates exactly what was downloaded)
python bin/animate.py --manifest data/cache/my_area/sentinel_2/manifest_20230101_20231231.json \
    --preset false_color --equalize --fps 2

# Classic mode — discover products from the cache directory
python bin/animate.py my_area 20230101 20231231 --mission sentinel_2

# False-color, equalized, 2 fps
python bin/animate.py my_area 20230101 20231231 \
    --mission sentinel_2 --preset false_color --equalize --fps 2

# Sentinel-1 VV, weekly decimation, MP4
python bin/animate.py my_area 20230101 20231231 \
    --mission sentinel_1 --preset vv --decimation 1w --format mp4

# Fill black areas from tile boundary gaps
python bin/animate.py my_area 20230101 20231231 \
    --mission sentinel_2 --fill-gaps

# Consistent color, excluding hazy/atmospheric outlier frames from the shared scale
python bin/animate.py my_area 20230101 20231231 \
    --mission sentinel_2 --equalize --min-clear 0.90
```

`loc_id`, `date_start`, `date_end`, and `--mission` are not required when `--manifest` is given — they are read from the manifest file. They can still be supplied to override individual values (e.g. a narrower date range to subset the manifest).

| Argument | Default | Description |
|----------|---------|-------------|
| `loc_id` | from manifest | Location ID |
| `date_start` | from manifest | Start date (YYYYMMDD) |
| `date_end` | from manifest | End date (YYYYMMDD) |
| `--mission` | from manifest or `sentinel_2` | `sentinel_1` or `sentinel_2` |
| `--manifest` | — | Path to a manifest JSON written by `download.py`. When given, animates exactly the products from that download run — no re-discovery, no re-decimation. |
| `--preset` | mission default | Named band preset (see [Band presets](#band-presets)) |
| `--bands` | — | Explicit comma-separated band names, e.g. `B04,B03,B02`. Overrides `--preset`. |
| `--decimation` | — | Thin frames before animation: `7d`, `2w`, `1m`, etc. Ignored when `--manifest` is given. |
| `--fps` | `1.0` | Playback speed (frames per second) |
| `--format` | `gif` | `gif` or `mp4` (MP4 requires ffmpeg) |
| `-o / --output` | auto | Output file path. Default: `data/cache/{location}/{start}_{end}/{mission}_timelapse.{fmt}` |
| `--min-coverage` | `0.9` | Reject frames where the fraction of non-zero pixels is below this threshold |
| `--min-clear` | `0.80` | Reject frames where the SCL clear-pixel fraction is below this threshold (Sentinel-2 only; 0 disables) |
| `--equalize` | false | Normalize all frames to a shared global brightness range computed across all valid frames |
| `--fill-gaps` | false | Fill nodata (black) pixels in each frame using the most recent valid pixel from a prior frame |
| `--composite` | false | Produce a single median composite image instead of an animation |
| `--config` | `SATVIEW_CONFIG` or `./config.json` | Path to config file |

### Band presets

**Sentinel-2**

| Preset | Bands (R, G, B) | Use case |
|--------|-----------------|----------|
| `true_color` *(default)* | B04, B03, B02 | Natural color |
| `false_color` | B08, B04, B03 | Vegetation (NIR → red) |
| `ndvi_color` | B08, B11, B04 | Vegetation health (NIR-SWIR-Red) |

**Sentinel-1**

| Preset | Channel | Use case |
|--------|---------|----------|
| `vv` *(default)* | VV | Co-polarization, standard SAR backscatter |
| `vh` | VH | Cross-polarization (water, rough terrain) |

## Data flow

### Download

**1. Query**
The Copernicus catalogue is queried with the location polygon (converted to WKT), date range, and cloud cover threshold. When `cloud_validation` is enabled the query uses the relaxed `relax_cloud_cover_query` threshold instead of `cloudcoverpercentage`, so more candidates come back for SCL scoring in step 3. The result is a list of product UUIDs with metadata (date, size, online/offline status).

**2. Pre-filter** *(only when `--decimation` and `cloud_validation` are both active)*
The date range is divided into windows of the decimation size. Within each window only the `candidates_per_window` products closest to the window centre are kept. Everything else is dropped before any downloading occurs. This is what prevents 1000+ downloads when using a large decimation window like `12m`.

**3. Download**
Products are downloaded in parallel (up to 4 workers) as zip files into `downloads/{mission}/`. Offline (LTA) products return a `202 Accepted` response — they are skipped and retried in the next round. With `--retry-until-complete` this loop continues until all products are on disk or `max_download_rounds` is exhausted.

**4. SCL scoring** *(Sentinel-2 with `cloud_validation` only)*
The SCL (Scene Classification) band is extracted from each zip without fully unpacking it, cropped to the AOI, and scored for clear-pixel fraction. Clouds, cloud shadows, and cirrus are counted as non-clear. This score is used in the next step instead of the provider's tile-level metadata, which is often inaccurate for small AOIs straddling tile boundaries.

**5. Quality decimation** *(only when `--decimation` is active)*
Within each time window, one product is selected:
- With `cloud_validation`: the product with the **highest SCL clear fraction**
- Without `cloud_validation`: the product whose date is **closest to the window centre**

Ties in quality are broken by date proximity to the window centre.

**6. Hard rejection** *(Sentinel-2 with `cloud_validation` only)*
Products below `min_clear_fraction` are discarded even if they are the best in their window. Their zips are deleted if `--cleanup` or `--streaming` is set.

**7. Process**
Each surviving product is extracted, reprojected to the location CRS, the relevant tiles are merged (Sentinel-2 AOIs often straddle two MGRS tiles), and the result is cropped to the location polygon. Each band is saved as a GeoTIFF under `cache/{location}/{mission}/{product_name}/`.

**8. Cleanup** *(optional)*
With `--cleanup` or `--streaming`, zip files are deleted after processing. In streaming mode this happens after each date-group so peak disk usage stays low.

---

### Animate

**1. Product discovery**
With `--manifest`: the exact product paths from a prior `download.py` run are loaded directly from the manifest JSON — no filesystem scan, no re-decimation. Without `--manifest`: all subdirectories of `cache/{location}/{mission}/` are listed, the acquisition date is extracted from each directory name, and the list is filtered to the requested date range.

**2. Temporal decimation** *(optional, no-manifest mode only)*
Same window-based algorithm as download step 5, but applied to the already-processed products in the cache. Useful to reduce the frame count of a long time series without re-downloading. Skipped when `--manifest` is given.

**3. Band reading**
For each product the requested band TIFFs are read and stacked into a `(C, H, W)` array. If bands have different resolutions (e.g. mixing 10 m and 20 m Sentinel-2 bands) the lower-resolution ones are resampled up to match the highest resolution.

**4. Coverage filter**
Frames where the fraction of non-zero pixels is below `--min-coverage` are rejected. This filters out acquisitions where the satellite only covered part of the AOI (e.g. a single Sentinel-2 tile when the AOI spans two).

**5. Cloud filter** *(Sentinel-2 only)*
If `SCL.tif` exists in the product directory, the clear-pixel fraction over the AOI is computed. Frames below `--min-clear` are rejected. Set `--min-clear 0` to disable.

**6. Equalization** *(optional, `--equalize`)*
Without equalization each frame is independently stretched to its own brightness range, which causes tonality jumps between acquisitions with different atmospheric conditions. With `--equalize` a two-pass approach is used: pass 1 collects the per-channel percentile bounds from all valid frames (ignoring nodata pixels); pass 2 renders every frame using those shared global bounds, so the brightness scale is fixed across the whole animation.

**7. Gap filling** *(optional, `--fill-gaps`)*
When the AOI straddles a satellite tile boundary, some frames have black (nodata) regions where no data was acquired. With `--fill-gaps` a rolling buffer of the most recent valid pixel is maintained. For each new frame, nodata pixels are filled from the buffer before rendering. The first frame may still have gaps if no prior data exists. This flag also lowers the effective `--min-coverage` threshold to 0.1 so partial frames are not discarded before they can be filled.

**8. Normalization and rendering**
Each frame is normalized channel-wise to the `[0, 1]` range using the 1st–99th percentile of valid (non-nodata) pixels, then scaled to 8-bit. A date label is drawn in the bottom-right corner with a drop shadow for readability.

**9. Encoding**
Frames are written as temporary PNGs and then assembled into a GIF (via Pillow) or MP4 (via matplotlib + ffmpeg). For MP4, if ffmpeg is not available the output falls back to GIF automatically.

## Directory structure

```
.env                                    # Credentials (never committed)

data/
├── cache/                              # Processed outputs (keep)
│   └── {location}/
│       ├── sentinel_1/
│       │   ├── manifest_{start}_{end}.json
│       │   └── S1A_IW_GRDH_{date}/
│       │       ├── VV.tif
│       │       └── VH.tif
│       ├── sentinel_2/
│       │   ├── manifest_{start}_{end}.json
│       │   └── S2B_MSIL2A_{date}/
│       │       ├── B02.tif … B12.tif
│       │       ├── SCL.tif
│       │       └── TCI.tif
│       └── era5_land/
│           ├── manifest_{start}_{end}.json
│           └── ERA5L_{YYYYMMDD}/
│               ├── t2m.tif, d2m.tif, skt.tif, sp.tif
│               ├── u10.tif, v10.tif, i10fg.tif
│               ├── ssrd.tif, ssr.tif, strd.tif, str.tif
│               ├── slhf.tif, sshf.tif, fal.tif
│               ├── tp.tif, e.tif, pev.tif, ro.tif, sro.tif, ssro.tif, src.tif
│               ├── swvl1.tif … swvl4.tif, stl1.tif … stl4.tif
│               ├── lai_hv.tif, lai_lv.tif
│               └── wind_speed.tif, wind_direction.tif, relative_humidity.tif
└── downloads/                          # Raw files (shared, deletable)
    ├── sentinel_1/
    │   └── S1A_IW_GRDH_*.zip
    ├── sentinel_2/
    │   └── S2B_MSIL2A_*.zip
    └── era5_land/
        └── ERA5L_{YYYYMMDD}_{HH}.nc

resources/
├── locations/
│   ├── {loc_id}.geojson
│   └── crs.json
├── crs/
│   └── {epsg}.crs
└── sentinel/
    └── s1_grd_preprocessing.xml
```

Downloads are stored in a single shared folder per mission (not per location), so the same zip is never downloaded twice even when multiple overlapping locations are in use.

## Available outputs

### Sentinel-2 (L2A) — spectral bands

| Band | Name | Resolution |
|------|------|-----------|
| B01 | Coastal Aerosol | 60 m |
| B02 | Blue | 10 m |
| B03 | Green | 10 m |
| B04 | Red | 10 m |
| B05–B07 | Red Edge | 20 m |
| B08 | NIR | 10 m |
| B8A | Red Edge 4 | 20 m |
| B09 | Water Vapor | 60 m |
| B11–B12 | SWIR | 20 m |
| SCL | Scene Classification | 20 m |
| TCI | True Color Image | 10 m |
| AOT | Aerosol Optical Thickness | 10 m |
| WVP | Water Vapor Pressure | 10 m |

### Sentinel-1 (GRD) — polarization channels

| Channel | Description | Resolution |
|---------|-------------|-----------|
| VV | Vertical transmit, Vertical receive | 10 m |
| VH | Vertical transmit, Horizontal receive | 10 m |

### ERA5-Land

Native resolution ~9 km. Reprojected to the location CRS and stored as GeoTIFFs under `ERA5L_{YYYYMMDD}/`. All non-snow variables are downloaded by default. Restrict via `era5_land.variables` in `config.json` using the short names below.

**Atmospheric**

| File | Variable | Units |
|------|----------|-------|
| `t2m.tif` | 2 m temperature | °C |
| `d2m.tif` | 2 m dewpoint temperature | °C |
| `skt.tif` | Skin temperature | °C |
| `sp.tif` | Surface pressure | kPa |
| `u10.tif` | 10 m U wind component | m/s |
| `v10.tif` | 10 m V wind component | m/s |
| `i10fg.tif` | 10 m wind gust | m/s |

**Radiation & heat fluxes**

| File | Variable | Units |
|------|----------|-------|
| `ssrd.tif` | Surface solar radiation downwards | W/m² |
| `ssr.tif` | Surface net solar radiation | W/m² |
| `strd.tif` | Surface thermal radiation downwards | W/m² |
| `str.tif` | Surface net thermal radiation | W/m² |
| `slhf.tif` | Surface latent heat flux | W/m² |
| `sshf.tif` | Surface sensible heat flux | W/m² |
| `fal.tif` | Forecast albedo | 0–1 |

**Water cycle**

| File | Variable | Units |
|------|----------|-------|
| `tp.tif` | Total precipitation | mm |
| `e.tif` | Total evaporation | mm |
| `pev.tif` | Potential evaporation | mm |
| `ro.tif` | Total runoff | mm |
| `sro.tif` | Surface runoff | mm |
| `ssro.tif` | Sub-surface runoff | mm |
| `src.tif` | Skin reservoir content | mm |

**Soil**

| File | Variable | Units |
|------|----------|-------|
| `swvl1.tif` | Volumetric soil water, 0–7 cm | m³/m³ |
| `swvl2.tif` | Volumetric soil water, 7–28 cm | m³/m³ |
| `swvl3.tif` | Volumetric soil water, 28–100 cm | m³/m³ |
| `swvl4.tif` | Volumetric soil water, 100–289 cm | m³/m³ |
| `stl1.tif` | Soil temperature, 0–7 cm | °C |
| `stl2.tif` | Soil temperature, 7–28 cm | °C |
| `stl3.tif` | Soil temperature, 28–100 cm | °C |
| `stl4.tif` | Soil temperature, 100–289 cm | °C |

**Vegetation**

| File | Variable | Units |
|------|----------|-------|
| `lai_hv.tif` | Leaf area index, high vegetation | m²/m² |
| `lai_lv.tif` | Leaf area index, low vegetation | m²/m² |

**Derived** (computed from raw variables, always produced when inputs are present)

| File | Description |
|------|-------------|
| `wind_speed.tif` | `√(u10² + v10²)` — m/s |
| `wind_direction.tif` | Meteorological direction wind blows FROM — degrees [0, 360) |
| `relative_humidity.tif` | Magnus formula from t2m and d2m — % |
