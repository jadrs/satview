"""Tests for satview.indices spectral index computations."""

import os
import tempfile

import numpy as np
import pytest
import rasterio as rio
from rasterio.transform import from_bounds

from satview.indices import (
    read_band,
    read_band_resampled,
    ndvi,
    ndwi,
    ndwi_water,
    mndwi,
    nbr,
    dnbr,
    compute_spatial_mean,
    compute_ndvi_mean,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_tif(path, data, nodata=None):
    """Write a 2-D numpy array as a single-band GeoTIFF."""
    h, w = data.shape
    transform = from_bounds(0, 0, 1, 1, w, h)
    kwargs = dict(driver="GTiff", height=h, width=w, count=1,
                  dtype=data.dtype, transform=transform, crs="EPSG:4326")
    if nodata is not None:
        kwargs["nodata"] = nodata
    with rio.open(path, "w", **kwargs) as dst:
        dst.write(data, 1)


# ---------------------------------------------------------------------------
# ndvi
# ---------------------------------------------------------------------------

def test_ndvi_known_value():
    nir = np.array([[0.8]], dtype=np.float32)
    red = np.array([[0.2]], dtype=np.float32)
    result = ndvi(nir, red)
    expected = (0.8 - 0.2) / (0.8 + 0.2)
    assert abs(result[0, 0] - expected) < 1e-5


def test_ndvi_zero_denominator():
    nir = np.zeros((2, 2), dtype=np.float32)
    red = np.zeros((2, 2), dtype=np.float32)
    result = ndvi(nir, red)
    assert np.all(result == 0.0)


def test_ndvi_range():
    rng = np.random.default_rng(42)
    nir = rng.random((10, 10)).astype(np.float32)
    red = rng.random((10, 10)).astype(np.float32)
    result = ndvi(nir, red)
    assert np.all(result >= -1.0) and np.all(result <= 1.0)


# ---------------------------------------------------------------------------
# ndwi / mndwi
# ---------------------------------------------------------------------------

def test_ndwi_water_positive_for_water():
    green = np.array([[0.9]], dtype=np.float32)
    nir = np.array([[0.1]], dtype=np.float32)
    result = ndwi_water(green, nir)
    assert result[0, 0] > 0.0


def test_mndwi_returns_float32():
    green = np.ones((4, 4), dtype=np.float32) * 0.5
    swir = np.ones((4, 4), dtype=np.float32) * 0.3
    result = mndwi(green, swir)
    assert result.dtype == np.float32


# ---------------------------------------------------------------------------
# nbr / dnbr
# ---------------------------------------------------------------------------

def test_nbr_healthy_vegetation():
    nir = np.array([[0.8]], dtype=np.float32)
    swir2 = np.array([[0.1]], dtype=np.float32)
    result = nbr(nir, swir2)
    assert result[0, 0] > 0.5


def test_dnbr_fire_detection():
    pre = np.array([[0.4]], dtype=np.float32)
    post = np.array([[0.1]], dtype=np.float32)
    result = dnbr(pre, post)
    assert result[0, 0] > 0.0  # positive = burn


def test_dnbr_negative_regrowth():
    pre = np.array([[0.1]], dtype=np.float32)
    post = np.array([[0.4]], dtype=np.float32)
    result = dnbr(pre, post)
    assert result[0, 0] < 0.0


# ---------------------------------------------------------------------------
# compute_spatial_mean
# ---------------------------------------------------------------------------

def test_spatial_mean_uniform():
    arr = np.ones((5, 5), dtype=np.float32) * 0.6
    assert abs(compute_spatial_mean(arr) - 0.6) < 1e-5


def test_spatial_mean_with_nodata_mask():
    arr = np.ones((4, 4), dtype=np.float32) * 0.5
    mask = np.zeros((4, 4), dtype=bool)
    mask[0, 0] = True  # mark one pixel invalid
    arr[0, 0] = 999.0
    result = compute_spatial_mean(arr, nodata_mask=mask)
    assert abs(result - 0.5) < 1e-5


def test_spatial_mean_all_nodata():
    arr = np.zeros((3, 3), dtype=np.float32)
    result = compute_spatial_mean(arr)
    assert np.isnan(result)


# ---------------------------------------------------------------------------
# read_band / compute_ndvi_mean
# ---------------------------------------------------------------------------

def test_read_band_returns_array():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "B08.tif")
        data = np.full((10, 10), 0.7, dtype=np.float32)
        _write_tif(path, data)
        result = read_band(tmpdir, "B08.tif")
        assert result is not None
        assert result.shape == (10, 10)
        assert abs(result[0, 0] - 0.7) < 1e-5


def test_read_band_missing():
    with tempfile.TemporaryDirectory() as tmpdir:
        result = read_band(tmpdir, "B08.tif")
        assert result is None


def test_compute_ndvi_mean():
    with tempfile.TemporaryDirectory() as tmpdir:
        nir = np.full((8, 8), 0.8, dtype=np.float32)
        red = np.full((8, 8), 0.2, dtype=np.float32)
        _write_tif(os.path.join(tmpdir, "B08.tif"), nir)
        _write_tif(os.path.join(tmpdir, "B04.tif"), red)
        result = compute_ndvi_mean(tmpdir)
        expected = (0.8 - 0.2) / (0.8 + 0.2)
        assert abs(result - expected) < 1e-3


def test_compute_ndvi_mean_missing_band():
    with tempfile.TemporaryDirectory() as tmpdir:
        result = compute_ndvi_mean(tmpdir)
        assert np.isnan(result)
