import os
import logging
import tempfile
from datetime import datetime
from unittest.mock import patch

import numpy as np
import rasterio as rio
from rasterio.transform import from_bounds
from PIL import Image

# animate.py lives under bin/ which isn't a package, so import via importlib
import importlib.util
_spec = importlib.util.spec_from_file_location(
    "animate", os.path.join(os.path.dirname(__file__), "..", "bin", "animate.py"))
animate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(animate)

valid_data_fraction = animate.valid_data_fraction
build_frames = animate.build_frames
compute_percentiles = animate.compute_percentiles
raster_to_frame = animate.raster_to_frame


def _write_band(path, data):
    """Write a single-band GeoTIFF."""
    h, w = data.shape
    transform = from_bounds(0, 0, 1, 1, w, h)
    with rio.open(path, "w", driver="GTiff", height=h, width=w,
                  count=1, dtype=data.dtype, transform=transform,
                  crs="EPSG:4326") as dst:
        dst.write(data, 1)


# -------------------------------------------------------------------
# valid_data_fraction
# -------------------------------------------------------------------

def test_vdf_all_zero():
    raster = np.zeros((3, 10, 10), dtype=np.float32)
    assert valid_data_fraction(raster) == 0.0


def test_vdf_all_valid():
    raster = np.ones((3, 10, 10), dtype=np.float32)
    assert valid_data_fraction(raster) == 1.0


def test_vdf_partial():
    raster = np.zeros((1, 10, 10), dtype=np.float32)
    raster[0, :5, :] = 1.0  # half the pixels are non-zero
    assert valid_data_fraction(raster) == 0.5


def test_vdf_any_band_nonzero():
    """A pixel is valid if ANY band is non-zero."""
    raster = np.zeros((2, 4, 4), dtype=np.float32)
    raster[1, 0, 0] = 1.0  # only second band nonzero
    assert valid_data_fraction(raster) == 1 / 16


# -------------------------------------------------------------------
# build_frames — coverage filtering
# -------------------------------------------------------------------

def test_build_frames_skips_low_coverage():
    logger = logging.getLogger("test")
    with tempfile.TemporaryDirectory() as tmpdir:
        frame_dir = os.path.join(tmpdir, "frames")
        os.makedirs(frame_dir)

        # Product 1: all valid
        p1 = os.path.join(tmpdir, "prod_20230101")
        os.makedirs(p1)
        _write_band(os.path.join(p1, "B04.tif"),
                     np.ones((10, 10), dtype=np.float32))

        # Product 2: all zeros (no coverage)
        p2 = os.path.join(tmpdir, "prod_20230201")
        os.makedirs(p2)
        _write_band(os.path.join(p2, "B04.tif"),
                     np.zeros((10, 10), dtype=np.float32))

        products = [
            (datetime(2023, 1, 1), p1),
            (datetime(2023, 2, 1), p2),
        ]
        frame_paths, dates = build_frames(products, ["B04.tif"], False, logger,
                                          min_coverage=0.5, frame_dir=frame_dir)
        assert len(frame_paths) == 1
        assert dates[0] == datetime(2023, 1, 1)


# -------------------------------------------------------------------
# build_frames — clarity filtering
# -------------------------------------------------------------------

def test_build_frames_skips_low_clarity():
    logger = logging.getLogger("test")
    with tempfile.TemporaryDirectory() as tmpdir:
        frame_dir = os.path.join(tmpdir, "frames")
        os.makedirs(frame_dir)

        # Product with valid band data but low clarity
        p1 = os.path.join(tmpdir, "prod_20230101")
        os.makedirs(p1)
        _write_band(os.path.join(p1, "B04.tif"),
                     np.ones((10, 10), dtype=np.float32))
        # Write SCL with all cloud (class 9)
        scl_data = np.full((10, 10), 9, dtype=np.uint8)
        _write_band(os.path.join(p1, "SCL.tif"), scl_data)

        # Product with good clarity
        p2 = os.path.join(tmpdir, "prod_20230201")
        os.makedirs(p2)
        _write_band(os.path.join(p2, "B04.tif"),
                     np.ones((10, 10), dtype=np.float32))
        # Write SCL with all vegetation (class 4 = clear)
        scl_clear = np.full((10, 10), 4, dtype=np.uint8)
        _write_band(os.path.join(p2, "SCL.tif"), scl_clear)

        products = [
            (datetime(2023, 1, 1), p1),
            (datetime(2023, 2, 1), p2),
        ]
        frame_paths, dates = build_frames(products, ["B04.tif"], False, logger,
                                          min_coverage=0.0, min_clear=0.5,
                                          frame_dir=frame_dir)
        assert len(frame_paths) == 1
        assert dates[0] == datetime(2023, 2, 1)


def test_build_frames_no_scl_skips_clarity_check():
    """When SCL.tif doesn't exist, clarity check is skipped even with min_clear set."""
    logger = logging.getLogger("test")
    with tempfile.TemporaryDirectory() as tmpdir:
        frame_dir = os.path.join(tmpdir, "frames")
        os.makedirs(frame_dir)

        p1 = os.path.join(tmpdir, "prod_20230101")
        os.makedirs(p1)
        _write_band(os.path.join(p1, "B04.tif"),
                     np.ones((10, 10), dtype=np.float32))

        products = [(datetime(2023, 1, 1), p1)]
        frame_paths, dates = build_frames(products, ["B04.tif"], False, logger,
                                          min_coverage=0.0, min_clear=0.99,
                                          frame_dir=frame_dir)
        assert len(frame_paths) == 1


# -------------------------------------------------------------------
# build_frames — equalization
# -------------------------------------------------------------------

def test_build_frames_equalize_consistent_brightness():
    """With equalize, a dim product should stay darker than with per-frame norm."""
    logger = logging.getLogger("test")
    with tempfile.TemporaryDirectory() as tmpdir:
        eq_frame_dir = os.path.join(tmpdir, "eq_frames")
        noeq_frame_dir = os.path.join(tmpdir, "noeq_frames")
        os.makedirs(eq_frame_dir)
        os.makedirs(noeq_frame_dir)

        # Product 1: bright (values 800-1200)
        p1 = os.path.join(tmpdir, "prod_20230101")
        os.makedirs(p1)
        rng = np.random.default_rng(42)
        bright = (rng.random((10, 10)) * 400 + 800).astype(np.float32)
        _write_band(os.path.join(p1, "B04.tif"), bright)

        # Product 2: dim (values 50-150, 10x darker)
        p2 = os.path.join(tmpdir, "prod_20230201")
        os.makedirs(p2)
        dim = (rng.random((10, 10)) * 100 + 50).astype(np.float32)
        _write_band(os.path.join(p2, "B04.tif"), dim)

        products = [
            (datetime(2023, 1, 1), p1),
            (datetime(2023, 2, 1), p2),
        ]

        # With equalize: dim frame should be darker
        eq_paths, _ = build_frames(products, ["B04.tif"], False, logger,
                                   min_coverage=0.0, equalize=True,
                                   frame_dir=eq_frame_dir)
        # Without equalize: each frame stretched independently to full range
        noeq_paths, _ = build_frames(products, ["B04.tif"], False, logger,
                                     min_coverage=0.0, equalize=False,
                                     frame_dir=noeq_frame_dir)

        assert len(eq_paths) == 2
        assert len(noeq_paths) == 2

        # Dim frame (index 1) with equalization should be darker than without
        eq_dim_mean = np.array(Image.open(eq_paths[1])).mean()
        noeq_dim_mean = np.array(Image.open(noeq_paths[1])).mean()
        assert eq_dim_mean < noeq_dim_mean


def test_build_frames_equalize_false_preserves_original():
    """equalize=False produces frames normally (single-pass)."""
    logger = logging.getLogger("test")
    with tempfile.TemporaryDirectory() as tmpdir:
        frame_dir = os.path.join(tmpdir, "frames")
        os.makedirs(frame_dir)

        p1 = os.path.join(tmpdir, "prod_20230101")
        os.makedirs(p1)
        _write_band(os.path.join(p1, "B04.tif"),
                     np.ones((10, 10), dtype=np.float32) * 500)

        products = [(datetime(2023, 1, 1), p1)]
        frame_paths, dates = build_frames(products, ["B04.tif"], False, logger,
                                          min_coverage=0.0, equalize=False,
                                          frame_dir=frame_dir)
        assert len(frame_paths) == 1
        assert dates[0] == datetime(2023, 1, 1)


def test_build_frames_equalize_filters_still_work():
    """Coverage filtering still works in equalize mode."""
    logger = logging.getLogger("test")
    with tempfile.TemporaryDirectory() as tmpdir:
        frame_dir = os.path.join(tmpdir, "frames")
        os.makedirs(frame_dir)

        # Product 1: all valid
        p1 = os.path.join(tmpdir, "prod_20230101")
        os.makedirs(p1)
        _write_band(os.path.join(p1, "B04.tif"),
                     np.ones((10, 10), dtype=np.float32))

        # Product 2: all zeros (no coverage)
        p2 = os.path.join(tmpdir, "prod_20230201")
        os.makedirs(p2)
        _write_band(os.path.join(p2, "B04.tif"),
                     np.zeros((10, 10), dtype=np.float32))

        products = [
            (datetime(2023, 1, 1), p1),
            (datetime(2023, 2, 1), p2),
        ]
        frame_paths, dates = build_frames(products, ["B04.tif"], False, logger,
                                          min_coverage=0.5, equalize=True,
                                          frame_dir=frame_dir)
        assert len(frame_paths) == 1
        assert dates[0] == datetime(2023, 1, 1)


# -------------------------------------------------------------------
# compute_percentiles — nodata masking
# -------------------------------------------------------------------

def test_compute_percentiles_masks_zeros():
    """pmin should reflect valid data min, not be pulled toward zero."""
    raster = np.zeros((1, 10, 10), dtype=np.float32)
    raster[0, :, 5:] = np.linspace(500, 1000, 10 * 5).reshape(10, 5)

    pmin, pmax = compute_percentiles(raster, p=0)
    # pmin should be near 500, not near 0
    assert pmin[0, 0, 0] >= 400.0
    assert pmax[0, 0, 0] >= 900.0


# -------------------------------------------------------------------
# raster_to_frame — nodata stays black
# -------------------------------------------------------------------

def test_raster_to_frame_nodata_stays_black():
    """Zero (nodata) pixels in the raster must map to black (0) in the output."""
    raster = np.zeros((1, 10, 20), dtype=np.float32)
    raster[0, :, 10:] = np.linspace(100, 1000, 10 * 10).reshape(10, 10)

    frame = raster_to_frame(raster, is_rgb=False)
    arr = np.array(frame)  # (H, W, 3) after .convert("RGB")

    # Left half (nodata) must be all-black
    assert arr[:, :10, :].max() == 0
    # Right half (valid) must have some non-zero pixels
    assert arr[:, 10:, :].max() > 0


# -------------------------------------------------------------------
# build_frames — fill_gaps compositing
# -------------------------------------------------------------------

def test_build_frames_fill_gaps_composites():
    """With fill_gaps=True, frame 2 should be fully filled using frame 1 data."""
    logger = logging.getLogger("test")
    with tempfile.TemporaryDirectory() as tmpdir:
        fg_dir = os.path.join(tmpdir, "fg_frames")
        nofg_dir = os.path.join(tmpdir, "nofg_frames")
        os.makedirs(fg_dir)
        os.makedirs(nofg_dir)

        # Use a large enough image so the date overlay doesn't reach the left half.
        # Product 1 (buffer) uses value 800 > product 2 value 500, so after
        # gap-fill the left half maps to the top of the normalized range (non-zero),
        # while the right half maps to the bottom (~0).
        H, W = 100, 200

        # Product 1: left half valid (800), right half zero
        p1 = os.path.join(tmpdir, "prod_20230101")
        os.makedirs(p1)
        band1 = np.zeros((H, W), dtype=np.float32)
        band1[:, :W // 2] = 800.0
        _write_band(os.path.join(p1, "B04.tif"), band1)

        # Product 2: right half valid (500), left half zero
        p2 = os.path.join(tmpdir, "prod_20230201")
        os.makedirs(p2)
        band2 = np.zeros((H, W), dtype=np.float32)
        band2[:, W // 2:] = 500.0
        _write_band(os.path.join(p2, "B04.tif"), band2)

        products = [
            (datetime(2023, 1, 1), p1),
            (datetime(2023, 2, 1), p2),
        ]

        # With fill_gaps: frame 2 should be fully filled
        fg_paths, _ = build_frames(products, ["B04.tif"], False, logger,
                                   min_coverage=0.0, fill_gaps=True,
                                   frame_dir=fg_dir)
        # Without fill_gaps: frame 2 has black left half
        nofg_paths, _ = build_frames(products, ["B04.tif"], False, logger,
                                     min_coverage=0.0, fill_gaps=False,
                                     frame_dir=nofg_dir)

        assert len(fg_paths) == 2
        assert len(nofg_paths) == 2

        # fill_gaps frame 2: left half (previously nodata) should be non-black.
        # Check only the top rows to avoid the date-label overlay at the bottom.
        fg_frame2 = np.array(Image.open(fg_paths[1]))
        assert fg_frame2[:H // 2, :W // 2, :].max() > 0, "fill_gaps: left half should be filled"

        # no fill_gaps frame 2: left half top region should be black
        nofg_frame2 = np.array(Image.open(nofg_paths[1]))
        assert nofg_frame2[:H // 2, :W // 2, :].max() == 0, "no fill_gaps: left half should be black"
