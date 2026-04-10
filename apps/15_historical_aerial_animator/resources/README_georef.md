# Georeferencing Guide — Historical Aerial Photos

This guide walks through obtaining Argentine IGN aerial photographs and georeferencing them in QGIS so they can be included in the cross-era timelapse.

---

## 1. Acquiring Photos from IGN Fototeca Nacional

The Instituto Geográfico Nacional maintains digitised aerial surveys from the 1940s onward.

**Access URL**: `www.ign.gob.ar/NuestrasActividades/Geodesia/Fototeca`

Steps:
1. Navigate to the Fototeca catalog search.
2. Enter the approximate coordinates of the Paravachasca valley:
   - Latitude range: 31°30′S – 31°54′S
   - Longitude range: 64°11′W – 64°38′W
3. Identify photo strips from the following target campaigns:
   - ~1955 (pre-settlement native woodland baseline)
   - ~1965 (early rural development)
   - ~1975 (Anisacate township expansion)
   - ~1983 (pre-Landsat era endpoint)
4. Submit a download request via the IGN web form. Processing time: 1–7 business days.
5. Save scanned TIFFs to `resources/aerial_photos/<year>/` (these are gitignored due to size).

**Recommended number**: 3–5 photos covering the AOI per campaign date.
**Typical file size**: 100–300 MB each.

---

## 2. Georeferencing in QGIS

### Prerequisites

- QGIS ≥ 3.20 with the Georeferencer plugin (included by default)
- A modern reference layer — use OpenStreetMap or a Sentinel-2 true-color tile

### Step-by-step

1. **Open QGIS** and load a basemap:
   - Layer → Add Layer → Add XYZ Tile: `https://tile.openstreetmap.org/{z}/{x}/{y}.png`
   - Or load a nearby Sentinel-2 true-color GeoTIFF for sub-meter alignment.

2. **Open the Georeferencer**:
   - Raster → Georeferencer

3. **Load the aerial photo**:
   - Click the "Open raster" button and select the scanned TIF.

4. **Add Ground Control Points (GCPs)**:
   - Click "Add Point" in the Georeferencer toolbar.
   - Click on an identifiable feature in the aerial photo.
   - Click "From Map Canvas" and click the matching location on the basemap.
   - Repeat for **8–12 well-distributed points** across the image.
   
   **Good GCP features** (ordered by stability):
   - Rock outcrops / boulders (very stable)
   - Stream junctions (stable over decades)
   - Road intersections (stable post-1960)
   - Building corners (verify the building existed at the photo date)
   - Avoid: vegetation boundaries, field edges, sandy riverbanks

5. **Choose transformation type**:
   - Polynomial 2 — recommended for standard aerial survey strips
   - Thin Plate Spline — for oblique or heavily distorted photos
   
6. **Set output parameters**:
   - Target CRS: `EPSG:32720` (WGS 84 / UTM zone 20S — matches the satview cache)
   - Resampling method: Bilinear
   - Target resolution: 2m (the raw scans are typically 1–5m effective)
   - Compression: DEFLATE
   - Output filename: `<year>_georef.tif`

7. **Run georeferencing**:
   - Click "Start Georeferencing" (the green play button).
   - Inspect the RMSE reported in the GCP table:
     - RMSE < 50m for 1:60,000 scale → acceptable
     - RMSE < 25m for 1:20,000 scale → good
     - RMSE > 100m → add more GCPs or switch to Thin Plate Spline

8. **Save GCP file**:
   - File → Save GCP Points As → `<year>_georef.points`
   - Commit this file to git — it documents the georeferencing work and allows re-running.

### Expected output structure

```
resources/aerial_photos/
    1955/
        1955_raw.tif             # original scan (gitignored)
        1955_georef.tif          # georeferenced (gitignored)
        1955_georef.points       # QGIS GCP file (committed)
    1965/
        1965_raw.tif
        1965_georef.tif
        1965_georef.points
    1975/
        ...
```

The `.points` format is a plain-text CSV:
```
mapX,mapY,pixelX,pixelY,enable,dX,dY,residual
-64.5123,-31.7456,-4528.0,6821.0,1,0.0,0.0,0.0
...
```

---

## 3. Quality Verification

After georeferencing, verify alignment:

```bash
python main.py --assess resources/aerial_photos/1955/1955_georef.tif
```

Expected output:
```
  resolution_m: 2.0
  width: 8500
  height: 9200
  crs: EPSG:32720
  mean_brightness: 142.3
  std_brightness: 38.1
```

Visually verify in QGIS:
- Load `1955_georef.tif` and a modern Sentinel-2 true-color.
- Toggle visibility — roads and streams should align within 1–2 pixels at 10m.
- If misaligned, re-open the `.points` file in Georeferencer and adjust GCPs.

---

## 4. Multi-Photo Mosaic

If your AOI requires multiple overlapping photos to cover the full extent:

```python
from georef import mosaic_aerial_photos

mosaic_aerial_photos(
    photo_paths=[
        "resources/aerial_photos/1955/1955_north_georef.tif",
        "resources/aerial_photos/1955/1955_south_georef.tif",
    ],
    output_path="resources/aerial_photos/1955/1955_mosaic.tif",
)
```

The mosaicker uses rasterio's `merge` with "first" method, which gives priority
to the first photo at overlapping pixels. For feathered blending, ensure photos
are listed from least-to-most cloud-free (the best photo goes last and takes
precedence at seams due to how rasterio's default `first` method works).

---

## 5. Troubleshooting

| Problem | Solution |
|---------|----------|
| High RMSE (>100m) | Add more GCPs; ensure good spatial distribution |
| Black border around output | Expected — filled with NoData (0) after reprojection |
| Photo slightly tilted/skewed | Use Polynomial 2 with ≥8 GCPs instead of Linear |
| Seams visible in mosaic | Add more overlap GCPs; feathering is approximate |
| `_georef.tif` wrong CRS | Re-run with CRS explicitly set to EPSG:32720 |

---

## 6. Notes on IGN Photo Coverage

The Paravachasca valley (Córdoba province, Argentina) was surveyed by IGN during:
- **Vuelo 1956**: 1:40,000 scale, good coverage of Anisacate and Paravachasca
- **Vuelo 1969**: 1:50,000 scale, national survey
- **Vuelo 1983**: 1:20,000 scale for Córdoba province

Older photos may show only dirt tracks where today's Ruta Provincial 5 runs. The Anisacate township boundary in 1955 is approximately 10% of its 2024 size, making it ideal for demonstrating urban growth.
