import os
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from satview.ingestors.ingestor import Ingestor
from satview.ingestors.sentinel import SentinelIngestor, Sentinel2Ingestor


class TestParseDecimation:
    def test_days(self):
        assert Ingestor.parse_decimation("7d") == timedelta(days=7)

    def test_weeks(self):
        assert Ingestor.parse_decimation("2w") == timedelta(weeks=2)

    def test_months(self):
        assert Ingestor.parse_decimation("1m") == timedelta(days=30)

    def test_none(self):
        assert Ingestor.parse_decimation(None) is None

    def test_empty(self):
        assert Ingestor.parse_decimation("") is None

    def test_invalid(self):
        with pytest.raises(ValueError, match="invalid decimation"):
            Ingestor.parse_decimation("abc")

    def test_whitespace(self):
        assert Ingestor.parse_decimation("  14d ") == timedelta(days=14)


class TestDecimateByDate:
    def test_basic(self):
        dates = [datetime(2023, 1, i) for i in range(1, 15)]
        items = list(range(14))
        interval = timedelta(days=7)
        result = Ingestor.decimate_by_date(items, dates, interval)
        assert len(result) == 2

    def test_empty(self):
        assert Ingestor.decimate_by_date([], [], timedelta(days=7)) == []

    def test_none_interval(self):
        items = [1, 2, 3]
        dates = [datetime(2023, 1, i) for i in range(1, 4)]
        result = Ingestor.decimate_by_date(items, dates, None)
        assert result == [1, 2, 3]

    def test_single_item(self):
        items = ["a"]
        dates = [datetime(2023, 6, 15)]
        result = Ingestor.decimate_by_date(items, dates, timedelta(days=7))
        assert result == ["a"]


class TestDecimateByQuality:
    def test_prefers_higher_quality(self):
        dates = [datetime(2023, 1, 1), datetime(2023, 1, 2), datetime(2023, 1, 3)]
        items = ["low", "high", "mid"]
        quality = [0.3, 0.9, 0.6]
        interval = timedelta(days=7)
        result = Ingestor.decimate_by_quality(items, dates, interval, quality)
        assert result == ["high"]

    def test_empty(self):
        result = Ingestor.decimate_by_quality([], [], timedelta(days=7), [])
        assert result == []


# ---------------------------------------------------------------------------
# Concrete stub for testing SentinelIngestor methods directly
# ---------------------------------------------------------------------------

class _StubSentinelIngestor(SentinelIngestor):
    """Minimal concrete subclass so we can test non-abstract helpers."""

    def _query_args(self, location, date, **kwargs):
        return ""

    def _parse_date(self, pr):
        # Expect titles like "PROD_20230101"
        return pr.split("_")[1][:8]

    def process(self, location, products):
        return [f"processed_{p}" for p in products]


def _make_ingestor(tmp_path):
    cfg = {
        "paths": {
            "downloads": str(tmp_path / "downloads"),
            "cache": str(tmp_path / "cache"),
            "locations": str(tmp_path / "locations"),
        },
        "ingestors": {"sentinel": {}},
    }
    ing = _StubSentinelIngestor(cfg)
    ing._mission_str = "test"
    return ing


class TestPaths:
    def test_downloads_is_shared_across_locations(self, tmp_path):
        """Downloads path must NOT include location so products are shared."""
        ing = _make_ingestor(tmp_path)
        dl1, cache1 = ing.paths("loc_a")
        dl2, cache2 = ing.paths("loc_b")

        # Downloads are identical for different locations
        assert dl1 == dl2
        # Cache is location-specific
        assert cache1 != cache2
        assert "loc_a" in cache1
        assert "loc_b" in cache2
        # Downloads must not contain the location string
        assert "loc_a" not in dl1
        assert "loc_b" not in dl2

    def test_downloads_contains_mission(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        dl, _ = ing.paths("any_loc")
        assert ing._mission_str in dl


class TestPendingProductsWithMarkers:
    def test_zip_exists(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        dl = tmp_path / "downloads" / "loc" / "test"
        dl.mkdir(parents=True)
        (dl / "PROD_20230101.zip").write_text("fake")

        prods = {"id1": {"title": "PROD_20230101"}}
        downloaded, to_download = ing._pending_products(str(dl), prods)
        assert downloaded == ["id1"]
        assert to_download == []

    def test_processed_marker(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        dl = tmp_path / "downloads" / "loc" / "test"
        dl.mkdir(parents=True)
        cache = tmp_path / "cache" / "loc" / "test"
        cache.mkdir(parents=True)
        (cache / "PROD_20230101.processed").write_text("")

        prods = {"id1": {"title": "PROD_20230101"}}
        downloaded, to_download = ing._pending_products(
            str(dl), prods, cache_path=str(cache),
        )
        assert downloaded == ["id1"]
        assert to_download == []

    def test_neither_zip_nor_marker(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        dl = tmp_path / "downloads" / "loc" / "test"
        dl.mkdir(parents=True)

        prods = {"id1": {"title": "PROD_20230101"}}
        downloaded, to_download = ing._pending_products(str(dl), prods)
        assert downloaded == []
        assert to_download == ["id1"]

    def test_marker_ignored_without_cache_path(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        dl = tmp_path / "downloads" / "loc" / "test"
        dl.mkdir(parents=True)
        cache = tmp_path / "cache" / "loc" / "test"
        cache.mkdir(parents=True)
        (cache / "PROD_20230101.processed").write_text("")

        prods = {"id1": {"title": "PROD_20230101"}}
        # Without cache_path, marker is not checked
        downloaded, to_download = ing._pending_products(str(dl), prods)
        assert downloaded == []
        assert to_download == ["id1"]


class TestCleanupZips:
    def test_deletes_existing_zips(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        dl = tmp_path / "downloads"
        dl.mkdir(parents=True)
        (dl / "PROD_A.zip").write_text("fake")
        (dl / "PROD_B.zip").write_text("fake")

        ing._cleanup_zips(str(dl), ["PROD_A", "PROD_B"])
        assert not (dl / "PROD_A.zip").exists()
        assert not (dl / "PROD_B.zip").exists()

    def test_no_error_for_missing_zips(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        dl = tmp_path / "downloads"
        dl.mkdir(parents=True)
        # Should not raise
        ing._cleanup_zips(str(dl), ["NONEXISTENT"])


class TestWriteProcessedMarkers:
    def test_creates_marker_files(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        cache = tmp_path / "cache"

        ing._write_processed_markers(str(cache), ["PROD_A", "PROD_B"])
        assert (cache / "PROD_A.processed").exists()
        assert (cache / "PROD_B.processed").exists()


class TestStreamProcess:
    def test_stream_downloads_processes_and_cleans(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        dl_path = str(tmp_path / "downloads" / "loc" / "test")
        cache_path = str(tmp_path / "cache" / "loc" / "test")
        os.makedirs(dl_path, exist_ok=True)
        os.makedirs(cache_path, exist_ok=True)

        products = {
            "id1": {
                "title": "PROD_20230101",
                "beginposition": datetime(2023, 1, 1),
            },
            "id2": {
                "title": "PROD_20230108",
                "beginposition": datetime(2023, 1, 8),
            },
        }

        # Mock download to create zip files, and mock paths
        def fake_download(loc, prods, retry_until_complete=None):
            for pr in prods.values():
                zf = os.path.join(dl_path, pr["title"] + ".zip")
                with open(zf, "w") as f:
                    f.write("fake")
            return prods

        with patch.object(ing, "download", side_effect=fake_download), \
             patch.object(ing, "paths", return_value=(dl_path, cache_path)):
            result = ing._stream_process(
                "loc", products, dl_path, cache_path,
            )

        # Both products should be processed
        assert len(result) == 2
        # Zips should be cleaned up
        assert not os.path.exists(os.path.join(dl_path, "PROD_20230101.zip"))
        assert not os.path.exists(os.path.join(dl_path, "PROD_20230108.zip"))
        # Markers should exist
        assert os.path.exists(os.path.join(cache_path, "PROD_20230101.processed"))
        assert os.path.exists(os.path.join(cache_path, "PROD_20230108.processed"))


# ---------------------------------------------------------------------------
# Clear-fraction hard rejection tests
# ---------------------------------------------------------------------------

class _StubSentinel2Ingestor(Sentinel2Ingestor):
    """Minimal concrete subclass for testing Sentinel2Ingestor methods."""

    def _query_args(self, location, date, **kwargs):
        return ""

    def _parse_date(self, pr):
        return pr.split("_")[1][:8]

    def process(self, location, products):
        return [f"processed_{p}" for p in products]


def _make_cv_ingestor(tmp_path, min_clear_fraction=0.80):
    """Create Sentinel2 ingestor with cloud_validation enabled."""
    cfg = {
        "paths": {
            "downloads": str(tmp_path / "downloads"),
            "cache": str(tmp_path / "cache"),
            "locations": str(tmp_path / "locations"),
        },
        "ingestors": {
            "sentinel": {
                "sentinel_2": {
                    "cloud_validation": {
                        "enabled": True,
                        "min_clear_fraction": min_clear_fraction,
                    },
                },
            },
        },
    }
    ing = _StubSentinel2Ingestor(cfg)
    ing._mission_str = "test"
    return ing


def _setup_cv_get(ing, tmp_path, products, scores):
    """Patch dependencies for cloud-validated get() and return patches."""
    dl_path = str(tmp_path / "downloads" / "loc" / "test")
    cache_path = str(tmp_path / "cache" / "loc" / "test")
    os.makedirs(dl_path, exist_ok=True)
    os.makedirs(cache_path, exist_ok=True)

    # Create fake zip files so cleanup can find them
    for pr in products.values():
        zf = os.path.join(dl_path, pr["title"] + ".zip")
        with open(zf, "w") as f:
            f.write("fake")

    score_iter = iter([scores[id_] for id_ in products])

    return (
        patch.object(ing, "connect"),
        patch.object(ing, "query", return_value=products),
        patch.object(ing, "download", return_value=products),
        patch.object(ing, "paths", return_value=(dl_path, cache_path)),
        patch.object(ing, "_extract_and_score_scl", side_effect=score_iter, create=True),
    )


class TestClearFractionHardReject:
    def test_below_threshold_rejected(self, tmp_path):
        """Products below min_clear_fraction are excluded from processing."""
        ing = _make_cv_ingestor(tmp_path, min_clear_fraction=0.80)
        products = {
            "id1": {"title": "PROD_20230101", "beginposition": datetime(2023, 1, 1)},
            "id2": {"title": "PROD_20230108", "beginposition": datetime(2023, 1, 8)},
        }
        scores = {"id1": 0.5, "id2": 0.9}
        patches = _setup_cv_get(ing, tmp_path, products, scores)

        with patches[0], patches[1], patches[2], patches[3], patches[4]:
            result = ing.get("loc", ("2023-01-01", "2023-01-31"))

        # Only the 0.9 product should be processed
        assert len(result) == 1
        assert "PROD_20230108" in result[0]

    def test_all_below_threshold_returns_empty(self, tmp_path):
        """When all products are below threshold, returns empty list."""
        ing = _make_cv_ingestor(tmp_path, min_clear_fraction=0.80)
        products = {
            "id1": {"title": "PROD_20230101", "beginposition": datetime(2023, 1, 1)},
            "id2": {"title": "PROD_20230108", "beginposition": datetime(2023, 1, 8)},
        }
        scores = {"id1": 0.3, "id2": 0.5}
        patches = _setup_cv_get(ing, tmp_path, products, scores)

        with patches[0], patches[1], patches[2], patches[3], patches[4]:
            result = ing.get("loc", ("2023-01-01", "2023-01-31"))

        assert result == []

    def test_zero_threshold_disables_filter(self, tmp_path):
        """Setting min_clear_fraction=0 disables the hard rejection filter."""
        ing = _make_cv_ingestor(tmp_path, min_clear_fraction=0)
        products = {
            "id1": {"title": "PROD_20230101", "beginposition": datetime(2023, 1, 1)},
            "id2": {"title": "PROD_20230108", "beginposition": datetime(2023, 1, 8)},
        }
        scores = {"id1": 0.3, "id2": 0.5}
        patches = _setup_cv_get(ing, tmp_path, products, scores)

        with patches[0], patches[1], patches[2], patches[3], patches[4]:
            result = ing.get("loc", ("2023-01-01", "2023-01-31"))

        # Both products should be processed (filter disabled)
        assert len(result) == 2

    def test_rejected_zips_cleaned_up(self, tmp_path):
        """With cleanup=True, rejected products' zips are deleted."""
        ing = _make_cv_ingestor(tmp_path, min_clear_fraction=0.80)
        products = {
            "id1": {"title": "PROD_20230101", "beginposition": datetime(2023, 1, 1)},
            "id2": {"title": "PROD_20230108", "beginposition": datetime(2023, 1, 8)},
        }
        scores = {"id1": 0.5, "id2": 0.9}
        patches = _setup_cv_get(ing, tmp_path, products, scores)
        dl_path = str(tmp_path / "downloads" / "loc" / "test")

        with patches[0], patches[1], patches[2], patches[3], patches[4]:
            with patch.object(ing, "_cleanup_zips") as mock_cleanup:
                result = ing.get("loc", ("2023-01-01", "2023-01-31"), cleanup=True)

        # _cleanup_zips should have been called with the rejected title
        cleanup_calls = mock_cleanup.call_args_list
        rejected_call = [c for c in cleanup_calls if "PROD_20230101" in c[0][1]]
        assert len(rejected_call) >= 1


# ---------------------------------------------------------------------------
# _output_covers_aoi tests
# ---------------------------------------------------------------------------

import numpy as np
import rasterio as rio
from rasterio.transform import from_bounds as rio_from_bounds
from rasterio.crs import CRS


def _write_tif(path, left, bottom, right, top, epsg=32720):
    """Write a minimal single-band GeoTIFF covering the given bounds."""
    width, height = 10, 10
    transform = rio_from_bounds(left, bottom, right, top, width, height)
    with rio.open(
        path, "w",
        driver="GTiff",
        height=height,
        width=width,
        count=1,
        dtype="uint8",
        crs=CRS.from_epsg(epsg),
        transform=transform,
    ) as dst:
        dst.write(np.zeros((1, height, width), dtype="uint8"))


# Small polygon in EPSG:4326 that maps into UTM zone 20S (EPSG:32720)
# Approx bounding box after projection: left~360000, bottom~6140000,
# right~400000, top~6180000  (rough order-of-magnitude values for tests)
_AOI_POLY = {
    "type": "Polygon",
    "coordinates": [[
        [-64.5, -34.5],
        [-64.0, -34.5],
        [-64.0, -34.0],
        [-64.5, -34.0],
        [-64.5, -34.5],
    ]],
}


def _proj_bounds(poly, epsg=32720):
    """Return projected bounds of the AOI polygon."""
    from rasterio.warp import transform_geom
    from rasterio.features import bounds
    proj = transform_geom(CRS.from_epsg(4326), CRS.from_epsg(epsg), poly)
    return bounds(proj)


class TestOutputCoversAoi:
    def test_covers_returns_true(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        b = _proj_bounds(_AOI_POLY)
        tif = str(tmp_path / "band.tif")
        # TIF exactly covers AOI
        _write_tif(tif, b[0], b[1], b[2], b[3])
        assert ing._output_covers_aoi(tif, "EPSG:32720", _AOI_POLY) is True

    def test_smaller_than_aoi_returns_false(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        b = _proj_bounds(_AOI_POLY)
        tif = str(tmp_path / "band.tif")
        # TIF covers only half of AOI
        mid_x = (b[0] + b[2]) / 2
        _write_tif(tif, b[0], b[1], mid_x, b[3])
        assert ing._output_covers_aoi(tif, "EPSG:32720", _AOI_POLY) is False

    def test_file_not_exists_returns_false(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        tif = str(tmp_path / "nonexistent.tif")
        assert ing._output_covers_aoi(tif, "EPSG:32720", _AOI_POLY) is False

    def test_within_tolerance_returns_true(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        b = _proj_bounds(_AOI_POLY)
        tif = str(tmp_path / "band.tif")
        # TIF undershoots by 0.5m (within default 1.0m tolerance)
        _write_tif(tif, b[0] + 0.5, b[1] + 0.5, b[2] - 0.5, b[3] - 0.5)
        assert ing._output_covers_aoi(tif, "EPSG:32720", _AOI_POLY) is True

    def test_crs_mismatch_returns_false(self, tmp_path):
        ing = _make_ingestor(tmp_path)
        b = _proj_bounds(_AOI_POLY)
        tif = str(tmp_path / "band.tif")
        # Write TIF in EPSG:32720 but check against EPSG:32719
        _write_tif(tif, b[0], b[1], b[2], b[3], epsg=32720)
        assert ing._output_covers_aoi(tif, "EPSG:32719", _AOI_POLY) is False


# ---------------------------------------------------------------------------
# _group_by_date ordering tests
# ---------------------------------------------------------------------------

class TestGroupByDateOrdering:
    def test_sorted_chronological_order(self):
        ing = _make_ingestor.__wrapped__ if hasattr(_make_ingestor, "__wrapped__") else None
        # Build ingestor without tmp_path fixture using a simple config
        import tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            cfg = {
                "paths": {
                    "downloads": os.path.join(tmp, "dl"),
                    "cache": os.path.join(tmp, "cache"),
                    "locations": os.path.join(tmp, "loc"),
                },
                "ingestors": {"sentinel": {}},
            }
            ing = _StubSentinelIngestor(cfg)
            ing._mission_str = "test"

            # Shuffle dates to verify sorting
            products = [
                "PROD_20230301",
                "PROD_20230101",
                "PROD_20230201",
                "PROD_20230102",
            ]
            date, product_idxs, product_groups = ing._group_by_date(products)

            group_dates = [date[idxs[0]] for idxs in product_idxs]
            assert group_dates == sorted(group_dates)

    def test_ordering_is_deterministic(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            cfg = {
                "paths": {
                    "downloads": os.path.join(tmp, "dl"),
                    "cache": os.path.join(tmp, "cache"),
                    "locations": os.path.join(tmp, "loc"),
                },
                "ingestors": {"sentinel": {}},
            }
            ing = _StubSentinelIngestor(cfg)
            ing._mission_str = "test"

            products = [f"PROD_2023{m:02d}01" for m in range(1, 13)]
            results = set()
            for _ in range(20):
                date, product_idxs, _ = ing._group_by_date(products)
                group_dates = tuple(date[idxs[0]] for idxs in product_idxs)
                results.add(group_dates)

            assert len(results) == 1, "ordering should be deterministic across runs"
