"""Unit tests for ERA5LandIngestor."""

import math
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
import rasterio as rio
from rasterio.crs import CRS
from rasterio.transform import from_bounds

from satview.ingestors.era5land import ERA5LandIngestor


# ---------------------------------------------------------------------------
# Minimal config fixture
# ---------------------------------------------------------------------------

def _make_cfg(**era5_overrides):
    era5 = {
        "cdsapi_url": "https://cds.climate.copernicus.eu/api",
        "cdsapi_key": None,
        "variables": ["u10", "v10", "t2m", "tp", "d2m", "sp"],
        "derive": ["wind_speed", "wind_direction", "relative_humidity"],
        "default_hour": "12:00",
        "request_timeout": 600,
        **era5_overrides,
    }
    return {
        "paths": {
            "cache": "/tmp/satview_test_cache",
            "downloads": "/tmp/satview_test_downloads",
            "locations": "resources/locations",
            "crs": "resources/crs",
        },
        "ingestors": {
            "era5_land": era5,
        },
    }


# ---------------------------------------------------------------------------
# Helpers: small in-memory GeoTIFFs
# ---------------------------------------------------------------------------

def _write_float32_tif(path, data, crs="EPSG:32720", nodata=-9999.0):
    """Write a (H, W) float32 array as a GeoTIFF."""
    h, w = data.shape
    transform = from_bounds(0, 0, w * 1000, h * 1000, w, h)
    meta = {
        "driver": "GTiff",
        "dtype": "float32",
        "width": w,
        "height": h,
        "count": 1,
        "crs": CRS.from_user_input(crs),
        "transform": transform,
        "nodata": nodata,
    }
    with rio.open(path, "w", **meta) as dst:
        dst.write(data[np.newaxis, :, :])


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestParseDate(unittest.TestCase):
    def setUp(self):
        self.ing = ERA5LandIngestor(_make_cfg())

    def test_standard_product_name(self):
        assert self.ing._parse_date("ERA5L_20260101") == "20260101"

    def test_full_path(self):
        assert self.ing._parse_date("/some/path/ERA5L_20260315") == "20260315"

    def test_trailing_slash(self):
        assert self.ing._parse_date("ERA5L_20260630/") == "20260630"


class TestBboxFromPoly(unittest.TestCase):
    def setUp(self):
        self.ing = ERA5LandIngestor(_make_cfg())
        # Simple square polygon in WGS84
        self.poly = {
            "type": "Polygon",
            "coordinates": [[
                [-64.5, -31.5],
                [-63.5, -31.5],
                [-63.5, -30.5],
                [-64.5, -30.5],
                [-64.5, -31.5],
            ]],
        }

    def test_buffer_applied(self):
        north, west, south, east = self.ing._bbox_from_poly(self.poly)
        # Original bbox: west=-64.5, south=-31.5, east=-63.5, north=-30.5
        assert north == pytest.approx(-30.5 + 0.5, abs=1e-6)
        assert south == pytest.approx(-31.5 - 0.5, abs=1e-6)
        assert west == pytest.approx(-64.5 - 0.5, abs=1e-6)
        assert east == pytest.approx(-63.5 + 0.5, abs=1e-6)

    def test_clamped_to_globe(self):
        # Polar polygon
        polar_poly = {
            "type": "Polygon",
            "coordinates": [[
                [-179.0, 89.0],
                [179.0, 89.0],
                [179.0, 89.8],
                [-179.0, 89.8],
                [-179.0, 89.0],
            ]],
        }
        north, west, south, east = self.ing._bbox_from_poly(polar_poly)
        assert north <= 90.0
        assert west >= -180.0
        assert east <= 180.0


class TestComputeWindSpeed(unittest.TestCase):
    def _run(self, u10_data, v10_data):
        ing = ERA5LandIngestor(_make_cfg())
        with tempfile.TemporaryDirectory() as tmpdir:
            _write_float32_tif(os.path.join(tmpdir, "u10.tif"), u10_data)
            _write_float32_tif(os.path.join(tmpdir, "v10.tif"), v10_data)
            _write_float32_tif(os.path.join(tmpdir, "t2m.tif"),
                               np.full_like(u10_data, 20.0))
            _write_float32_tif(os.path.join(tmpdir, "d2m.tif"),
                               np.full_like(u10_data, 10.0))
            ing._compute_derived(tmpdir)
            with rio.open(os.path.join(tmpdir, "wind_speed.tif")) as src:
                return src.read(1)

    def test_zero_wind(self):
        u = np.zeros((3, 3), dtype=np.float32)
        v = np.zeros((3, 3), dtype=np.float32)
        speed = self._run(u, v)
        np.testing.assert_allclose(speed, 0.0, atol=1e-5)

    def test_pure_eastward(self):
        # u = 5 m/s eastward, v = 0 → speed = 5
        u = np.full((3, 3), 5.0, dtype=np.float32)
        v = np.zeros((3, 3), dtype=np.float32)
        speed = self._run(u, v)
        np.testing.assert_allclose(speed, 5.0, atol=1e-4)

    def test_pythagorean(self):
        u = np.full((3, 3), 3.0, dtype=np.float32)
        v = np.full((3, 3), 4.0, dtype=np.float32)
        speed = self._run(u, v)
        np.testing.assert_allclose(speed, 5.0, atol=1e-4)


class TestComputeWindDirection(unittest.TestCase):
    def _run(self, u10_data, v10_data):
        ing = ERA5LandIngestor(_make_cfg())
        with tempfile.TemporaryDirectory() as tmpdir:
            _write_float32_tif(os.path.join(tmpdir, "u10.tif"), u10_data)
            _write_float32_tif(os.path.join(tmpdir, "v10.tif"), v10_data)
            _write_float32_tif(os.path.join(tmpdir, "t2m.tif"),
                               np.full_like(u10_data, 20.0))
            _write_float32_tif(os.path.join(tmpdir, "d2m.tif"),
                               np.full_like(u10_data, 10.0))
            ing._compute_derived(tmpdir)
            with rio.open(os.path.join(tmpdir, "wind_direction.tif")) as src:
                return src.read(1)

    def test_northerly_wind(self):
        # Wind blowing FROM north: u=0, v=-1 (southward flow)
        # Meteorological direction: atan2(-0, -(-1)) = atan2(0, 1) = 0° → 0 (N)
        u = np.zeros((3, 3), dtype=np.float32)
        v = np.full((3, 3), -1.0, dtype=np.float32)
        direction = self._run(u, v)
        np.testing.assert_allclose(direction, 0.0, atol=0.1)

    def test_westerly_wind(self):
        # Wind blowing FROM west: u=1 (eastward flow), v=0
        # Meteorological direction: atan2(-1, 0) = -90° → 270°
        u = np.full((3, 3), 1.0, dtype=np.float32)
        v = np.zeros((3, 3), dtype=np.float32)
        direction = self._run(u, v)
        np.testing.assert_allclose(direction, 270.0, atol=0.1)

    def test_direction_in_range(self):
        # All directions should be in [0, 360)
        rng = np.random.default_rng(42)
        u = rng.uniform(-10, 10, (5, 5)).astype(np.float32)
        v = rng.uniform(-10, 10, (5, 5)).astype(np.float32)
        direction = self._run(u, v)
        assert np.all(direction >= 0.0)
        assert np.all(direction < 360.0)


class TestComputeRelativeHumidity(unittest.TestCase):
    def _run(self, t2m_k, d2m_k):
        ing = ERA5LandIngestor(_make_cfg())
        with tempfile.TemporaryDirectory() as tmpdir:
            _write_float32_tif(os.path.join(tmpdir, "u10.tif"),
                               np.zeros((3, 3), dtype=np.float32))
            _write_float32_tif(os.path.join(tmpdir, "v10.tif"),
                               np.zeros((3, 3), dtype=np.float32))
            _write_float32_tif(os.path.join(tmpdir, "t2m.tif"),
                               np.full((3, 3), t2m_k, dtype=np.float32))
            _write_float32_tif(os.path.join(tmpdir, "d2m.tif"),
                               np.full((3, 3), d2m_k, dtype=np.float32))
            ing._compute_derived(tmpdir)
            with rio.open(os.path.join(tmpdir, "relative_humidity.tif")) as src:
                return src.read(1)

    def test_saturated_air(self):
        # When dewpoint == temperature, RH should be ~100%
        rh = self._run(20.0, 20.0)  # 20 °C, 20 °C
        np.testing.assert_allclose(rh, 100.0, atol=0.1)

    def test_dry_air(self):
        # t2m = 30 °C, d2m = -10 °C → very dry
        rh = self._run(30.0, -10.0)
        assert np.all(rh < 20.0)

    def test_rh_in_range(self):
        # RH should always be in [0, 100]
        rh = self._run(12.0, 5.0)  # mild air, moderate humidity
        assert np.all(rh >= 0.0)
        assert np.all(rh <= 100.0)


class TestSkipExisting(unittest.TestCase):
    """Verify that get() skips dates when all outputs already exist."""

    def _make_complete_output(self, out_dir, ref_crs="EPSG:4326"):
        """Write stub TIF files that cover a tiny bounding box."""
        os.makedirs(out_dir, exist_ok=True)
        all_vars = ["u10", "v10", "t2m", "tp", "d2m", "sp",
                    "wind_speed", "wind_direction", "relative_humidity"]
        for var in all_vars:
            _write_float32_tif(
                os.path.join(out_dir, f"{var}.tif"),
                np.ones((3, 3), dtype=np.float32),
                crs=ref_crs,
            )

    @patch("satview.ingestors.era5land.ERA5LandIngestor._request_era5")
    @patch("satview.ingestors.era5land.ERA5LandIngestor._location_geom")
    def test_skips_complete_dates(self, mock_geom, mock_request):
        poly = {
            "type": "Polygon",
            "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]],
        }
        mock_geom.return_value = ("EPSG:4326", poly)

        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = _make_cfg()
            cfg["paths"]["cache"] = tmpdir
            cfg["paths"]["downloads"] = tmpdir

            ing = ERA5LandIngestor(cfg)

            # Pre-create complete output for 20260101
            cache_dir = os.path.join(tmpdir, "test_loc", "era5_land", "ERA5L_20260101")
            self._make_complete_output(cache_dir, ref_crs="EPSG:4326")

            products = ing.get("test_loc", ("20260101", "20260101"),
                               sentinel_dates=["20260101"])

            # _request_era5 should NOT have been called
            mock_request.assert_not_called()
            assert products == ["ERA5L_20260101"]


class TestSentinelDatesAlignment(unittest.TestCase):
    """Verify that only sentinel dates are fetched when provided."""

    @patch("satview.ingestors.era5land.ERA5LandIngestor._netcdf_to_geotiffs")
    @patch("satview.ingestors.era5land.ERA5LandIngestor._compute_derived")
    @patch("satview.ingestors.era5land.ERA5LandIngestor._request_era5")
    @patch("satview.ingestors.era5land.ERA5LandIngestor._location_geom")
    def test_only_sentinel_dates_fetched(
        self, mock_geom, mock_request, mock_derived, mock_nc2tif
    ):
        poly = {
            "type": "Polygon",
            "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]],
        }
        mock_geom.return_value = ("EPSG:4326", poly)
        mock_request.return_value = "/fake/ERA5L_20260105.nc"
        mock_nc2tif.return_value = None
        mock_derived.return_value = None

        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = _make_cfg()
            cfg["paths"]["cache"] = tmpdir
            cfg["paths"]["downloads"] = tmpdir

            ing = ERA5LandIngestor(cfg)

            sentinel_dates = ["20260105", "20260110"]
            products = ing.get(
                "test_loc",
                ("20260101", "20260131"),
                sentinel_dates=sentinel_dates,
            )

        # Only 2 dates should have been requested (the sentinel dates)
        assert mock_request.call_count == 2
        called_dates = {call.args[0] for call in mock_request.call_args_list}
        assert called_dates == {"20260105", "20260110"}

    @patch("satview.ingestors.era5land.ERA5LandIngestor._netcdf_to_geotiffs")
    @patch("satview.ingestors.era5land.ERA5LandIngestor._compute_derived")
    @patch("satview.ingestors.era5land.ERA5LandIngestor._request_era5")
    @patch("satview.ingestors.era5land.ERA5LandIngestor._location_geom")
    def test_daily_fallback_without_sentinel_dates(
        self, mock_geom, mock_request, mock_derived, mock_nc2tif
    ):
        poly = {
            "type": "Polygon",
            "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]],
        }
        mock_geom.return_value = ("EPSG:4326", poly)
        mock_request.return_value = "/fake/ERA5L.nc"
        mock_nc2tif.return_value = None
        mock_derived.return_value = None

        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = _make_cfg()
            cfg["paths"]["cache"] = tmpdir
            cfg["paths"]["downloads"] = tmpdir

            ing = ERA5LandIngestor(cfg)
            ing.get("test_loc", ("20260101", "20260103"))

        # Should request 3 days (Jan 1, 2, 3)
        assert mock_request.call_count == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
