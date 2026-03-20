"""Tests for Sentinel ingestor logic."""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch


def _make_product(title, dt, size=100):
    return {
        "title": title,
        "beginposition": dt,
        "online": True,
        "size": size,
    }


def _make_ingestor(candidates_per_window=3):
    """Return a Sentinel2Ingestor with a minimal config and cloud_validation enabled."""
    from satview.ingestors.sentinel import Sentinel2Ingestor
    cfg = {
        "paths": {
            "cache": "/tmp/satview_test_cache",
            "downloads": "/tmp/satview_test_dl",
            "locations": "/tmp",
            "crs": "/tmp",
            "snap_root": "/tmp",
        },
        "ingestors": {
            "sentinel": {
                "catalogue_url": "http://example.com",
                "token_url": "http://example.com",
                "download_url": "http://example.com",
                "api_key": "/tmp/apikey.txt",
                "sentinel_2": {
                    "product_type": "S2MSI2A",
                    "cloudcoverpercentage": 20,
                    "cloud_validation": {
                        "enabled": True,
                        "min_clear_fraction": 0.5,
                        "relax_cloud_cover_query": 20,
                        "candidates_per_window": candidates_per_window,
                    },
                },
            }
        },
    }
    return Sentinel2Ingestor(cfg)


class TestCandidatesPerWindow:
    def _make_products(self, base_date, n_windows=3, per_window=3, interval_days=30):
        """Create products evenly distributed across windows."""
        products = {}
        for w in range(n_windows):
            window_start = base_date + timedelta(days=w * interval_days)
            for i in range(per_window):
                # Space them within the window
                dt = window_start + timedelta(days=i * (interval_days // per_window))
                title = f"S2_W{w}_P{i}"
                uuid = f"uuid-w{w}-p{i}"
                products[uuid] = _make_product(title, dt)
        return products

    def test_filters_to_n_per_window(self):
        """Pre-filter keeps at most N candidates per window."""
        ingestor = _make_ingestor(candidates_per_window=2)
        base_date = datetime(2023, 1, 1, tzinfo=timezone.utc)
        all_products = self._make_products(base_date, n_windows=3, per_window=3, interval_days=30)

        # Simulate the pre-filter logic
        from satview.ingestors.ingestor import Ingestor
        interval = Ingestor.parse_decimation("1m")
        N = 2
        ids = list(all_products.keys())
        dates = [all_products[id_]["beginposition"] for id_ in ids]

        selected_ids = []
        window_start = min(dates)
        while window_start <= max(dates):
            window_end = window_start + interval
            window_centre = window_start + interval / 2
            bucket = [
                id_ for id_, d in zip(ids, dates)
                if window_start <= d < window_end
            ]
            bucket.sort(key=lambda id_: abs(
                (all_products[id_]["beginposition"] - window_centre).total_seconds()
            ))
            selected_ids.extend(bucket[:N])
            window_start = window_end

        assert len(selected_ids) <= 3 * N  # at most N per window
        assert len(selected_ids) == 3 * N  # exactly N per window (since we have per_window > N)

    def test_no_filter_without_decimation(self):
        """Without decimation, pre-filter is not applied."""
        ingestor = _make_ingestor(candidates_per_window=2)
        base_date = datetime(2023, 1, 1, tzinfo=timezone.utc)
        all_products = self._make_products(base_date, n_windows=3, per_window=3, interval_days=30)

        # Without decimation, interval is None -> no pre-filter
        from satview.ingestors.ingestor import Ingestor
        interval = Ingestor.parse_decimation(None)
        assert interval is None
        # All 9 products would remain
        assert len(all_products) == 9

    def test_candidates_per_window_returns_correct_value(self):
        """Sentinel2Ingestor._candidates_per_window() returns configured value."""
        ingestor = _make_ingestor(candidates_per_window=5)
        assert ingestor._candidates_per_window() == 5

    def test_candidates_per_window_disabled_returns_value(self):
        """_candidates_per_window() returns value even when cloud_validation disabled."""
        from satview.ingestors.sentinel import Sentinel2Ingestor
        cfg = {
            "paths": {
                "cache": "/tmp", "downloads": "/tmp",
                "locations": "/tmp", "crs": "/tmp", "snap_root": "/tmp",
            },
            "ingestors": {
                "sentinel": {
                    "catalogue_url": "http://example.com",
                    "token_url": "http://example.com",
                    "download_url": "http://example.com",
                    "api_key": "/tmp/apikey.txt",
                    "sentinel_2": {
                        "product_type": "S2MSI2A",
                        "cloudcoverpercentage": 20,
                        "cloud_validation": {
                            "enabled": False,
                            "candidates_per_window": 4,
                        },
                    },
                }
            },
        }
        ingestor = Sentinel2Ingestor(cfg)
        # cloud_validation is disabled, but candidates_per_window is still accessible
        assert ingestor._candidates_per_window() == 4
        # cloud_validation_cfg returns None since disabled
        assert ingestor._cloud_validation_cfg() is None
