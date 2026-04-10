"""Rio Anisacate river pulse monitoring.

Extracts water width, NDWI, and riparian NDVI from Sentinel-2 imagery
using a manually digitized river centerline.
"""

import json
import math
import os

import numpy as np

try:
    from scipy.ndimage import binary_opening, binary_closing
    _SCIPY = True
except ImportError:
    _SCIPY = False


WATER_THRESHOLD = 0.05     # NDWI_water > threshold → water pixel
TRANSECT_HALF_WIDTH = 100  # search ±100 pixels perpendicular to centerline
RIPARIAN_BUFFER_PX = 30    # buffer around river for riparian NDVI


def load_centerline(geojson_path: str) -> list:
    """Load river centerline from a GeoJSON LineString.

    Returns list of (lat, lon) coordinate pairs.
    """
    if not os.path.exists(geojson_path):
        raise FileNotFoundError(
            f"River centerline not found: {geojson_path}\n"
            "Please digitize the river centerline in QGIS as a GeoJSON LineString.\n"
            "See README.md for instructions."
        )
    with open(geojson_path) as fh:
        gj = json.load(fh)

    if gj.get("type") == "FeatureCollection":
        features = gj["features"]
        if not features:
            raise ValueError("Empty GeoJSON FeatureCollection.")
        coords = features[0]["geometry"]["coordinates"]
    elif gj.get("type") == "Feature":
        coords = gj["geometry"]["coordinates"]
    else:
        coords = gj["coordinates"]

    # GeoJSON coords are [lon, lat]
    return [(c[1], c[0]) for c in coords]


def extract_water_mask(ndwi_arr: np.ndarray, threshold: float = WATER_THRESHOLD) -> np.ndarray:
    """Convert NDWI array to binary water mask with morphological cleanup."""
    water = ndwi_arr > threshold

    if _SCIPY:
        # Remove isolated noise pixels
        water = binary_opening(water, iterations=1)
        water = binary_closing(water, iterations=1)

    return water.astype(bool)


def _latlon_to_pixel(lat: float, lon: float, transform, crs_from="EPSG:4326"):
    """Convert lat/lon to pixel (row, col) using a rasterio transform."""
    try:
        from rasterio.crs import CRS
        from rasterio.warp import transform as warp_transform
        import rasterio as rio

        # We need the transform object and shape context; use affine directly
        from affine import Affine
        xs, ys = warp_transform(CRS.from_epsg(4326), CRS.from_wkt(crs_from) if hasattr(crs_from, 'to_wkt') else CRS.from_string(crs_from), [lon], [lat])
        col, row = ~transform * (xs[0], ys[0])
        return int(row), int(col)
    except Exception:
        return None


def measure_river_width(
    water_mask: np.ndarray,
    centerline_pixels: list,
    half_width: int = TRANSECT_HALF_WIDTH,
) -> float:
    """Measure river width as mean water-pixel count perpendicular to centerline.

    Parameters
    ----------
    water_mask:
        2D boolean array.
    centerline_pixels:
        List of (row, col) pixel coordinates along the centerline.
    half_width:
        Search distance in pixels perpendicular to centerline.

    Returns
    -------
    float
        Mean water width in pixels across all transects.
    """
    if not centerline_pixels or water_mask is None:
        return 0.0

    widths = []
    h, w = water_mask.shape

    for i in range(1, len(centerline_pixels)):
        r1, c1 = centerline_pixels[i - 1]
        r2, c2 = centerline_pixels[i]

        # Perpendicular direction
        dr = r2 - r1
        dc = c2 - c1
        length = math.hypot(dr, dc)
        if length < 1e-6:
            continue

        # Unit perpendicular (rotate 90°)
        perp_r = -dc / length
        perp_c = dr / length

        # Sample along perpendicular transect
        rc = (r1 + r2) / 2
        cc = (c1 + c2) / 2
        water_pixels = 0
        for k in range(-half_width, half_width + 1):
            pr = int(round(rc + k * perp_r))
            pc = int(round(cc + k * perp_c))
            if 0 <= pr < h and 0 <= pc < w:
                if water_mask[pr, pc]:
                    water_pixels += 1

        widths.append(water_pixels)

    if not widths:
        return 0.0
    return float(np.mean(widths))


def compute_riparian_ndvi(
    ndvi_arr: np.ndarray,
    water_mask: np.ndarray,
    buffer_px: int = RIPARIAN_BUFFER_PX,
) -> float:
    """Compute mean NDVI in the riparian zone (near but not in the river).

    The riparian zone is defined as pixels within *buffer_px* of the water
    edge that are not water themselves.
    """
    if ndvi_arr is None or water_mask is None:
        return float("nan")

    if _SCIPY:
        from scipy.ndimage import binary_dilation
        dilated = binary_dilation(water_mask, iterations=buffer_px)
        riparian = dilated & ~water_mask
    else:
        # Simple fallback: use all non-water pixels
        riparian = ~water_mask

    vals = ndvi_arr[riparian & (ndvi_arr != 0)]
    if vals.size == 0:
        return float("nan")
    return float(np.nanmean(vals))
