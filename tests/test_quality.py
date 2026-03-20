import os
import tempfile

import numpy as np
import rasterio as rio
from rasterio.transform import from_bounds

from satview.quality import scl_clear_fraction


def _write_scl(path, data):
    """Write a single-band GeoTIFF with SCL data."""
    h, w = data.shape
    transform = from_bounds(0, 0, 1, 1, w, h)
    with rio.open(path, "w", driver="GTiff", height=h, width=w,
                  count=1, dtype=data.dtype, transform=transform,
                  crs="EPSG:4326") as dst:
        dst.write(data, 1)


def test_all_clear():
    with tempfile.NamedTemporaryFile(suffix=".tif", delete=False) as f:
        path = f.name
    try:
        # SCL class 4 = vegetation (clear)
        data = np.full((10, 10), 4, dtype=np.uint8)
        _write_scl(path, data)
        assert scl_clear_fraction(path) == 1.0
    finally:
        os.unlink(path)


def test_all_cloud():
    with tempfile.NamedTemporaryFile(suffix=".tif", delete=False) as f:
        path = f.name
    try:
        # SCL class 9 = cloud high probability
        data = np.full((10, 10), 9, dtype=np.uint8)
        _write_scl(path, data)
        assert scl_clear_fraction(path) == 0.0
    finally:
        os.unlink(path)


def test_mixed():
    with tempfile.NamedTemporaryFile(suffix=".tif", delete=False) as f:
        path = f.name
    try:
        data = np.full((10, 10), 4, dtype=np.uint8)
        data[:5, :] = 9  # half cloud
        _write_scl(path, data)
        result = scl_clear_fraction(path)
        assert abs(result - 0.5) < 0.01
    finally:
        os.unlink(path)


def test_missing_file():
    assert scl_clear_fraction("/nonexistent/scl.tif") == 0.0


def test_all_nodata():
    with tempfile.NamedTemporaryFile(suffix=".tif", delete=False) as f:
        path = f.name
    try:
        data = np.full((10, 10), 0, dtype=np.uint8)
        _write_scl(path, data)
        assert scl_clear_fraction(path) == 0.0
    finally:
        os.unlink(path)
