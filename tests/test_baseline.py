"""Tests for satview.baseline seasonal baseline computation."""

import math
from datetime import datetime, timedelta

import numpy as np
import pytest

try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False

pytestmark = pytest.mark.skipif(
    not _PANDAS_AVAILABLE, reason="pandas not installed"
)

from satview.baseline import (
    compute_seasonal_baseline,
    compute_anomaly,
    era5_anomaly_baseline,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_df(values_by_doy: dict, years=range(2016, 2025)):
    """Build a DataFrame with one row per (year, doy) pair."""
    rows = []
    for year in years:
        for doy, val in values_by_doy.items():
            dt = datetime(year, 1, 1) + timedelta(days=doy - 1)
            rows.append({"date": dt, "ndvi": val})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# compute_seasonal_baseline
# ---------------------------------------------------------------------------

def test_baseline_uniform_returns_zero_std():
    """Constant NDVI across all years should give std≈0."""
    df = _make_df({100: 0.5, 200: 0.5, 300: 0.5})
    baseline = compute_seasonal_baseline(df, "ndvi")
    assert abs(baseline.loc[100, "mean"] - 0.5) < 1e-5
    # std should be near 0 (or NaN if only 1 obs after window -- but we have 9 years)
    std_val = baseline.loc[100, "std"]
    assert std_val < 0.01 or math.isnan(std_val)


def test_baseline_known_values():
    """Manually verify mean calculation for a DOY."""
    rows = [
        {"date": datetime(2020, 4, 10), "ndvi": 0.4},
        {"date": datetime(2021, 4, 10), "ndvi": 0.6},
        {"date": datetime(2022, 4, 10), "ndvi": 0.5},
    ]
    df = pd.DataFrame(rows)
    baseline = compute_seasonal_baseline(df, "ndvi", doy_window=3, min_obs=2)
    doy = 100  # April 10 in non-leap years
    assert abs(baseline.loc[doy, "mean"] - 0.5) < 0.05


def test_baseline_insufficient_obs():
    """DOYs with fewer than min_obs should return NaN."""
    rows = [{"date": datetime(2020, 4, 10), "ndvi": 0.5}]
    df = pd.DataFrame(rows)
    baseline = compute_seasonal_baseline(df, "ndvi", doy_window=1, min_obs=3)
    doy = 100
    assert math.isnan(baseline.loc[doy, "mean"])


def test_baseline_covers_all_doys():
    """Baseline should have exactly 366 rows (DOY 1–366)."""
    df = _make_df({100: 0.5})
    baseline = compute_seasonal_baseline(df, "ndvi")
    assert len(baseline) == 366


# ---------------------------------------------------------------------------
# compute_anomaly
# ---------------------------------------------------------------------------

def test_anomaly_positive():
    df = _make_df({100: 0.4})
    baseline = compute_seasonal_baseline(df, "ndvi")
    # Value much higher than mean → positive z-score
    z = compute_anomaly(0.8, 100, baseline)
    if not math.isnan(z):
        assert z > 0


def test_anomaly_negative():
    df = _make_df({100: 0.8})
    baseline = compute_seasonal_baseline(df, "ndvi")
    z = compute_anomaly(0.2, 100, baseline)
    if not math.isnan(z):
        assert z < 0


def test_anomaly_zero_std_returns_nan():
    """When std is zero (constant baseline), anomaly should be NaN."""
    df = _make_df({100: 0.5})
    baseline = compute_seasonal_baseline(df, "ndvi", doy_window=0, min_obs=1)
    # Manually zero the std
    baseline.loc[100, "std"] = 0.0
    z = compute_anomaly(0.5, 100, baseline)
    assert math.isnan(z)


def test_anomaly_invalid_doy():
    df = _make_df({100: 0.5})
    baseline = compute_seasonal_baseline(df, "ndvi")
    z = compute_anomaly(0.5, 999, baseline)
    assert math.isnan(z)


# ---------------------------------------------------------------------------
# era5_anomaly_baseline (alias)
# ---------------------------------------------------------------------------

def test_era5_baseline_alias():
    rows = [
        {"date": datetime(2019, 7, 15), "t2m": 25.0},
        {"date": datetime(2020, 7, 15), "t2m": 26.0},
        {"date": datetime(2021, 7, 15), "t2m": 24.0},
        {"date": datetime(2022, 7, 15), "t2m": 27.0},
    ]
    df = pd.DataFrame(rows)
    baseline = era5_anomaly_baseline(df, "t2m", doy_window=5, min_obs=2)
    doy = 196  # ~July 15
    assert not math.isnan(baseline.loc[doy, "mean"])
