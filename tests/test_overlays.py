"""Unit tests for satview/overlays.py."""

import os
import math
import tempfile

import numpy as np
import pytest
from PIL import Image, ImageDraw

import rasterio as rio
from rasterio.transform import from_bounds
from rasterio.crs import CRS


# ---------------------------------------------------------------------------
# Helpers to create synthetic GeoTIFFs
# ---------------------------------------------------------------------------

def _write_tif(path, data, nodata=None):
    """Write a (H, W) float32 array as a single-band GeoTIFF."""
    h, w = data.shape
    transform = from_bounds(0, 0, 1, 1, w, h)
    with rio.open(
        path, "w",
        driver="GTiff",
        height=h, width=w,
        count=1,
        dtype="float32",
        crs=CRS.from_epsg(4326),
        transform=transform,
        nodata=nodata,
    ) as dst:
        dst.write(data.astype(np.float32), 1)


def _make_era5_dir(tmp_dir, date_str="20230601", t2m=None, wind_dir=None, wind_spd=None):
    """Create a minimal ERA5 directory with synthetic TIFs."""
    era5_root = os.path.join(tmp_dir, "era5_land", f"ERA5L_{date_str}")
    os.makedirs(era5_root, exist_ok=True)

    shape = (4, 4)
    if t2m is not None:
        _write_tif(os.path.join(era5_root, "t2m.tif"), t2m)
    if wind_dir is not None:
        _write_tif(os.path.join(era5_root, "wind_direction.tif"), wind_dir)
    if wind_spd is not None:
        _write_tif(os.path.join(era5_root, "wind_speed.tif"), wind_spd)

    return era5_root


def _make_sentinel_dir(tmp_dir, date_str="20230601"):
    """Create a fake Sentinel product directory."""
    name = f"S2A_MSIL2A_{date_str}T100000_N0400_R042_T32UPB"
    path = os.path.join(tmp_dir, name)
    os.makedirs(path, exist_ok=True)
    return path


# ---------------------------------------------------------------------------
# find_era5_dir
# ---------------------------------------------------------------------------

def test_find_era5_dir_found():
    from satview.overlays import find_era5_dir

    with tempfile.TemporaryDirectory() as tmp:
        sentinel_path = _make_sentinel_dir(tmp, "20230601")
        _make_era5_dir(tmp, "20230601")  # creates cache/era5_land/ERA5L_20230601/

        result = find_era5_dir(sentinel_path, tmp)
        assert result is not None
        assert result.endswith("ERA5L_20230601")
        assert os.path.isdir(result)


def test_find_era5_dir_missing():
    from satview.overlays import find_era5_dir

    with tempfile.TemporaryDirectory() as tmp:
        sentinel_path = _make_sentinel_dir(tmp, "20230601")
        # No ERA5 directory created

        result = find_era5_dir(sentinel_path, tmp)
        assert result is None


def test_find_era5_dir_no_date_in_name():
    from satview.overlays import find_era5_dir

    with tempfile.TemporaryDirectory() as tmp:
        bad_path = os.path.join(tmp, "no_date_here")
        os.makedirs(bad_path, exist_ok=True)

        result = find_era5_dir(bad_path, tmp)
        assert result is None


# ---------------------------------------------------------------------------
# read_era5_raster
# ---------------------------------------------------------------------------

def test_read_era5_raster_upsamples():
    from satview.overlays import read_era5_raster

    with tempfile.TemporaryDirectory() as tmp:
        data = np.array([[1, 2], [3, 4]], dtype=np.float32)
        _write_tif(os.path.join(tmp, "t2m.tif"), data)

        result = read_era5_raster(tmp, "t2m", (8, 8))
        assert result is not None
        assert result.shape == (8, 8)
        assert result.dtype == np.float32


def test_read_era5_raster_missing_file():
    from satview.overlays import read_era5_raster

    with tempfile.TemporaryDirectory() as tmp:
        result = read_era5_raster(tmp, "t2m", (10, 10))
        assert result is None


def test_read_era5_raster_preserves_values():
    from satview.overlays import read_era5_raster

    with tempfile.TemporaryDirectory() as tmp:
        # Uniform field — upsampling should preserve value
        data = np.full((3, 3), 25.0, dtype=np.float32)
        _write_tif(os.path.join(tmp, "t2m.tif"), data)

        result = read_era5_raster(tmp, "t2m", (9, 9))
        assert result is not None
        np.testing.assert_allclose(result, 25.0, atol=0.1)


# ---------------------------------------------------------------------------
# overlay_temperature
# ---------------------------------------------------------------------------

def test_overlay_temperature_blends():
    from satview.overlays import overlay_temperature

    with tempfile.TemporaryDirectory() as tmp:
        t2m = np.full((4, 4), 20.0, dtype=np.float32)
        era5_dir = _make_era5_dir(tmp, t2m=t2m)

        base = Image.new("RGB", (64, 64), color=(100, 150, 200))
        result = overlay_temperature(base, era5_dir, alpha=0.5, vmin=-10, vmax=40)

        # Output should differ from input (heatmap was blended in)
        assert np.array(result.convert("RGB")).mean() != np.array(base).mean()


def test_overlay_temperature_respects_alpha():
    from satview.overlays import overlay_temperature

    with tempfile.TemporaryDirectory() as tmp:
        t2m = np.full((4, 4), 20.0, dtype=np.float32)
        era5_dir = _make_era5_dir(tmp, t2m=t2m)

        base = Image.new("RGB", (64, 64), color=(0, 0, 0))

        result_lo = overlay_temperature(base.copy(), era5_dir, alpha=0.1, vmin=-10, vmax=40)
        result_hi = overlay_temperature(base.copy(), era5_dir, alpha=0.9, vmin=-10, vmax=40)

        # Higher alpha → more tinting → brighter for a warm temperature
        arr_lo = np.array(result_lo.convert("RGB")).mean()
        arr_hi = np.array(result_hi.convert("RGB")).mean()
        assert arr_hi > arr_lo


def test_overlay_temperature_no_era5_returns_unchanged():
    from satview.overlays import overlay_temperature

    with tempfile.TemporaryDirectory() as tmp:
        # era5_dir exists but has no t2m.tif
        era5_dir = os.path.join(tmp, "era5_land", "ERA5L_20230601")
        os.makedirs(era5_dir, exist_ok=True)

        base = Image.new("RGB", (64, 64), color=(100, 150, 200))
        result = overlay_temperature(base, era5_dir, alpha=0.5)

        # Should return the original image unchanged
        np.testing.assert_array_equal(np.array(result), np.array(base))


def test_overlay_temperature_nodata_transparent():
    from satview.overlays import overlay_temperature

    with tempfile.TemporaryDirectory() as tmp:
        # Create t2m with NaN nodata in top half
        t2m = np.full((8, 8), 20.0, dtype=np.float32)
        t2m[:4, :] = np.nan
        _write_tif(os.path.join(tmp, "t2m.tif"), t2m, nodata=float("nan"))

        base = Image.new("RGB", (32, 32), color=(50, 50, 50))
        result = overlay_temperature(base, tmp, alpha=0.8, vmin=-10, vmax=40)

        # The top half (nodata) should be closer to original; bottom half should be tinted
        arr = np.array(result.convert("RGB"))
        # nodata region: alpha=0, so composited value == base (50)
        # valid region: alpha=0.8, so composited value != 50
        top_mean = arr[:16, :].mean()
        bottom_mean = arr[16:, :].mean()
        # They should differ because bottom is tinted
        assert abs(top_mean - bottom_mean) > 1.0


# ---------------------------------------------------------------------------
# overlay_wind
# ---------------------------------------------------------------------------

def test_overlay_wind_draws_arrows():
    from satview.overlays import overlay_wind

    with tempfile.TemporaryDirectory() as tmp:
        wind_d = np.full((4, 4), 180.0, dtype=np.float32)  # wind FROM south
        wind_s = np.full((4, 4), 10.0, dtype=np.float32)   # 10 m/s
        era5_dir = _make_era5_dir(tmp, wind_dir=wind_d, wind_spd=wind_s)

        base = Image.new("RGB", (100, 100), color=(0, 0, 0))
        result = overlay_wind(base, era5_dir, grid_spacing=30, arrow_scale=1.0)

        arr_in  = np.array(base)
        arr_out = np.array(result.convert("RGB"))
        # Arrows should have changed some pixels from black
        assert not np.array_equal(arr_in, arr_out)


def test_overlay_wind_missing_era5():
    from satview.overlays import overlay_wind

    with tempfile.TemporaryDirectory() as tmp:
        era5_dir = os.path.join(tmp, "era5_land", "ERA5L_20230601")
        os.makedirs(era5_dir, exist_ok=True)
        # No wind TIFs

        base = Image.new("RGB", (64, 64), color=(120, 120, 120))
        result = overlay_wind(base, era5_dir)

        np.testing.assert_array_equal(np.array(result.convert("RGB")), np.array(base))


def test_overlay_wind_missing_one_component():
    from satview.overlays import overlay_wind

    with tempfile.TemporaryDirectory() as tmp:
        wind_d = np.full((4, 4), 90.0, dtype=np.float32)
        era5_dir = _make_era5_dir(tmp, wind_dir=wind_d)  # speed missing

        base = Image.new("RGB", (64, 64), color=(100, 100, 100))
        result = overlay_wind(base, era5_dir)

        np.testing.assert_array_equal(np.array(result.convert("RGB")), np.array(base))


# ---------------------------------------------------------------------------
# _draw_arrow geometry
# ---------------------------------------------------------------------------

def test_draw_arrow_geometry():
    from satview.overlays import _draw_arrow

    # Draw an arrow pointing North (0°) on a blank canvas
    img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    draw_obj = ImageDraw.Draw(img)

    cx, cy = 100, 100
    length = 40
    _draw_arrow(draw_obj, cx, cy, 0.0, length, (255, 255, 255, 255))

    arr = np.array(img)
    # Some pixels should be white (arrow drawn)
    white_pixels = np.all(arr[:, :, :3] > 200, axis=-1).sum()
    assert white_pixels > 0

    # Arrow should be mostly vertical — more white pixels near cx than far from it
    col_center = arr[:, cx - 5:cx + 5, 3].sum()
    col_edge   = arr[:, :10, 3].sum()
    assert col_center > col_edge


def test_draw_arrow_direction_east():
    from satview.overlays import _draw_arrow

    img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    draw_obj = ImageDraw.Draw(img)
    cx, cy = 100, 100
    _draw_arrow(draw_obj, cx, cy, 90.0, 40, (255, 255, 255, 255))

    arr = np.array(img)
    # Arrow pointing East — more pixels to the right of center than above
    right_of_center = arr[cy - 5:cy + 5, cx:, 3].sum()
    above_center    = arr[:cy, cx - 5:cx + 5, 3].sum()
    assert right_of_center > above_center


# ---------------------------------------------------------------------------
# _build_temperature_lut
# ---------------------------------------------------------------------------

def test_temperature_lut_shape_and_dtype():
    from satview.overlays import _TEMP_LUT
    assert _TEMP_LUT.shape == (256, 3)
    assert _TEMP_LUT.dtype == np.uint8


def test_temperature_lut_anchor_colors():
    from satview.overlays import _TEMP_LUT
    # Index 0 → deep blue (0, 0, 180)
    np.testing.assert_array_equal(_TEMP_LUT[0], [0, 0, 180])
    # Index 255 → deep red (180, 0, 0)
    np.testing.assert_array_equal(_TEMP_LUT[255], [180, 0, 0])
    # Index 127 ≈ 0.5 → light gray (240, 240, 240)
    mid = _TEMP_LUT[127]
    assert mid[0] > 200 and mid[1] > 200 and mid[2] > 200


# ---------------------------------------------------------------------------
# auto_temp_range
# ---------------------------------------------------------------------------

def test_auto_temp_range_with_data():
    from satview.overlays import auto_temp_range

    with tempfile.TemporaryDirectory() as tmp:
        # Create two sentinel products with matching ERA5 data
        s1 = _make_sentinel_dir(tmp, "20230101")
        s2 = _make_sentinel_dir(tmp, "20230601")
        from datetime import datetime
        products = [
            (datetime(2023, 1, 1), s1),
            (datetime(2023, 6, 1), s2),
        ]

        t2m_cold = np.full((4, 4), 2.0, dtype=np.float32)   # 2°C
        t2m_warm = np.full((4, 4), 28.0, dtype=np.float32)  # 28°C
        _make_era5_dir(tmp, "20230101", t2m=t2m_cold)
        _make_era5_dir(tmp, "20230601", t2m=t2m_warm)

        vmin, vmax = auto_temp_range(products, tmp)
        # Should be rounded outward with 5° padding
        assert vmin <= 2.0
        assert vmax >= 28.0
        # Values should be multiples of 5
        assert vmin % 5 == 0
        assert vmax % 5 == 0


def test_auto_temp_range_fallback():
    from satview.overlays import auto_temp_range

    with tempfile.TemporaryDirectory() as tmp:
        from datetime import datetime
        # Products with no ERA5 data
        s1 = _make_sentinel_dir(tmp, "20230101")
        products = [(datetime(2023, 1, 1), s1)]

        vmin, vmax = auto_temp_range(products, tmp)
        assert vmin == -10.0
        assert vmax == 40.0


def test_auto_temp_range_empty_products():
    from satview.overlays import auto_temp_range

    with tempfile.TemporaryDirectory() as tmp:
        vmin, vmax = auto_temp_range([], tmp)
        assert vmin == -10.0
        assert vmax == 40.0
