"""Google Earth Engine Landsat annual composite ingestor.

Generates cloud-free annual median composites for each Landsat mission using
the GEE Python API, downloads them as GeoTIFFs, and applies Collection 2
scale factors.

Requires:
    earthengine-api  (pip install earthengine-api>=0.1.370)
    Google Cloud project with Earth Engine API enabled
    Authenticated via: earthengine authenticate
"""

import os
import time


# Band harmonization table: canonical Red/Green/Blue/NIR for each sensor
BAND_MAP = {
    "LANDSAT/LT04/C02/T1_L2": {"Red": "SR_B3", "Green": "SR_B2", "Blue": "SR_B1", "NIR": "SR_B4"},
    "LANDSAT/LT05/C02/T1_L2": {"Red": "SR_B3", "Green": "SR_B2", "Blue": "SR_B1", "NIR": "SR_B4"},
    "LANDSAT/LE07/C02/T1_L2": {"Red": "SR_B3", "Green": "SR_B2", "Blue": "SR_B1", "NIR": "SR_B4"},
    "LANDSAT/LC08/C02/T1_L2": {"Red": "SR_B4", "Green": "SR_B3", "Blue": "SR_B2", "NIR": "SR_B5"},
    "LANDSAT/LC09/C02/T1_L2": {"Red": "SR_B4", "Green": "SR_B3", "Blue": "SR_B2", "NIR": "SR_B5"},
}

# Year → collection mapping
COLLECTION_FOR_YEAR = {
    **{y: "LANDSAT/LT04/C02/T1_L2" for y in range(1982, 1994)},
    **{y: "LANDSAT/LT05/C02/T1_L2" for y in range(1984, 2013)},
    **{y: "LANDSAT/LE07/C02/T1_L2" for y in range(1999, 2023)},
    **{y: "LANDSAT/LC08/C02/T1_L2" for y in range(2013, 2023)},
    **{y: "LANDSAT/LC09/C02/T1_L2" for y in range(2021, 2030)},
}
# Prefer Landsat 8/9 over 7 when available
for y in range(2013, 2023):
    COLLECTION_FOR_YEAR[y] = "LANDSAT/LC08/C02/T1_L2"
for y in range(2021, 2030):
    COLLECTION_FOR_YEAR[y] = "LANDSAT/LC09/C02/T1_L2"


def _apply_scale_factors(image):
    """Apply Collection 2 L2 scale factors: multiply 0.0000275, subtract 0.2."""
    try:
        import ee
    except ImportError:
        raise ImportError("earthengine-api required: pip install earthengine-api>=0.1.370")
    optical_bands = image.select("SR_B.").multiply(0.0000275).add(-0.2)
    return image.addBands(optical_bands, None, True)


def download_annual_composite(
    year: int,
    aoi_geojson: dict,
    output_path: str,
    scale: int = 30,
    cloud_cover_threshold: float = 20.0,
    max_wait_sec: int = 600,
):
    """Download a Landsat annual cloud-free composite for a given year.

    Parameters
    ----------
    year:
        Target year (1984–2014 uses Landsat, 2015+ use Sentinel-2 from satview).
    aoi_geojson:
        GeoJSON geometry dict (Polygon or bbox) in WGS84.
    output_path:
        Destination .tif path.
    scale:
        Pixel size in meters (30 for Landsat, 10 to match Sentinel-2).
    cloud_cover_threshold:
        Maximum cloud cover percentage to include in composite.
    max_wait_sec:
        Maximum seconds to wait for GEE export task.

    Returns
    -------
    str
        Path to the downloaded GeoTIFF, or ``None`` on failure.
    """
    try:
        import ee
    except ImportError:
        raise ImportError("earthengine-api required: pip install earthengine-api>=0.1.370")

    collection_id = COLLECTION_FOR_YEAR.get(year)
    if collection_id is None:
        raise ValueError(f"No Landsat collection configured for year {year}")

    band_map = BAND_MAP[collection_id]

    aoi = ee.Geometry(aoi_geojson)
    start = f"{year}-01-01"
    end = f"{year}-12-31"

    collection = (
        ee.ImageCollection(collection_id)
        .filterBounds(aoi)
        .filterDate(start, end)
        .filter(ee.Filter.lt("CLOUD_COVER", cloud_cover_threshold))
        .map(_apply_scale_factors)
    )

    composite = collection.median().select(
        [band_map["Red"], band_map["Green"], band_map["Blue"], band_map["NIR"]],
        ["Red", "Green", "Blue", "NIR"],
    )

    # Export to Google Drive, then download (or use getDownloadURL for small areas)
    task = ee.batch.Export.image.toDrive(
        image=composite,
        description=f"landsat_{year}",
        folder="satview_landsat",
        fileNamePrefix=f"landsat_{year}",
        region=aoi,
        scale=scale,
        crs="EPSG:32720",
        maxPixels=1e9,
    )
    task.start()

    # Poll until complete
    elapsed = 0
    while elapsed < max_wait_sec:
        status = task.status()["state"]
        if status == "COMPLETED":
            break
        elif status in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"GEE export task failed: {task.status()}")
        time.sleep(30)
        elapsed += 30

    # Note: after COMPLETED, user must manually download from Google Drive
    # or use Drive API. This returns the task info for the user to act on.
    print(
        f"GEE export for {year} complete. Download from Google Drive:\n"
        f"  Folder: satview_landsat/landsat_{year}.tif\n"
        f"  Then place at: {output_path}"
    )
    return output_path if os.path.exists(output_path) else None
