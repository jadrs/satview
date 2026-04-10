"""Satellite pixel lookup for a ground photo location.

Given GPS coordinates and a satview product directory, extracts:
- The satellite pixel value at the location
- A spatial chip (square crop) around the location
- The nearest cloud-free product to a given date
"""

import glob
import os
from datetime import datetime, timedelta

import numpy as np
import rasterio as rio
from rasterio.crs import CRS
from rasterio.warp import transform


def latlon_to_pixel(lat: float, lon: float, tif_path: str):
    """Convert WGS84 lat/lon to pixel coordinates in a GeoTIFF.

    Returns
    -------
    tuple (row, col) or None if point is outside the raster bounds.
    """
    with rio.open(tif_path) as src:
        # Transform lon/lat to the raster CRS
        xs, ys = transform(CRS.from_epsg(4326), src.crs, [lon], [lat])
        x, y = xs[0], ys[0]

        # Check bounds
        bounds = src.bounds
        if not (bounds.left <= x <= bounds.right and bounds.bottom <= y <= bounds.top):
            return None

        col, row = ~src.transform * (x, y)
        return int(row), int(col)


def read_pixel_value(lat: float, lon: float, tif_path: str):
    """Read the raster value at a WGS84 lat/lon point.

    Returns float or None.
    """
    pixel = latlon_to_pixel(lat, lon, tif_path)
    if pixel is None:
        return None
    row, col = pixel
    with rio.open(tif_path) as src:
        if 0 <= row < src.height and 0 <= col < src.width:
            return float(src.read(1)[row, col])
    return None


def find_nearest_product(
    cache_root: str,
    target_date: datetime,
    window_days: int = 14,
):
    """Find the best Sentinel-2 product within *window_days* of *target_date*.

    Returns
    -------
    str or None
        Path to the best product directory.
    """
    import sys
    _REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    _BIN = os.path.join(_REPO_ROOT, "bin")
    for p in [_REPO_ROOT, _BIN]:
        if p not in sys.path:
            sys.path.insert(0, p)

    from satview.quality import scl_clear_fraction
    from animate import find_products, extract_date

    d_start = target_date - timedelta(days=window_days)
    d_end = target_date + timedelta(days=window_days)
    # Scan all loc subdirs in the cache root
    products = []
    for loc in os.listdir(cache_root):
        if os.path.isdir(os.path.join(cache_root, loc, "sentinel_2")):
            products.extend(find_products(os.path.join(cache_root, loc), "sentinel_2", (d_start, d_end)))

    best = None
    best_score = float("inf")
    for dt, p in products:
        if dt is None:
            continue
        days_diff = abs((dt - target_date).days)

        # Cloud quality
        clear = 0.0
        for name in ("SCL.tif", "SCL_20m.tif"):
            scl = os.path.join(p, name)
            if os.path.exists(scl):
                clear = scl_clear_fraction(scl)
                break

        # Score = days_diff penalized by cloudiness
        score = days_diff + (1 - clear) * 30
        if score < best_score:
            best_score = score
            best = p

    return best


def extract_chip(
    lat: float,
    lon: float,
    product_dir: str,
    band_file: str = "B04.tif",
    radius_px: int = 64,
) -> np.ndarray:
    """Extract a square chip of *2*radius_px × 2*radius_px* pixels centred on lat/lon.

    Returns
    -------
    numpy.ndarray (H, W) or None if the point is outside the raster.
    """
    tif_path = os.path.join(product_dir, band_file)
    if not os.path.exists(tif_path):
        # Try glob
        matches = glob.glob(os.path.join(product_dir, band_file))
        if not matches:
            return None
        tif_path = matches[0]

    pixel = latlon_to_pixel(lat, lon, tif_path)
    if pixel is None:
        return None
    row, col = pixel

    with rio.open(tif_path) as src:
        r0 = max(row - radius_px, 0)
        r1 = min(row + radius_px, src.height)
        c0 = max(col - radius_px, 0)
        c1 = min(col + radius_px, src.width)
        chip = src.read(1, window=rio.windows.Window(c0, r0, c1 - c0, r1 - r0))

    return chip.astype(np.float32)
