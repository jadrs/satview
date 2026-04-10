"""Seasonal baseline computation and anomaly detection.

Provides per-DOY (day-of-year) statistics for any numeric variable
and converts observations to Z-score anomalies relative to the historical
seasonal mean.
"""

import math

import numpy as np

try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False


def _require_pandas():
    if not _PANDAS_AVAILABLE:
        raise ImportError(
            "pandas is required for baseline computation. "
            "Install it with: pip install pandas>=2.0.0"
        )


def compute_seasonal_baseline(
    timeseries_df,
    variable: str,
    doy_window: int = 21,
    min_obs: int = 3,
):
    """Compute per-DOY mean and standard deviation from a time series.

    Parameters
    ----------
    timeseries_df:
        ``pandas.DataFrame`` with a ``"date"`` column (datetime-like) and a
        column named *variable* containing the observations.
    variable:
        Name of the column to compute the baseline for.
    doy_window:
        Half-window size in days.  For each DOY, observations within
        ±*doy_window* days (wrapping at year boundaries) are pooled.
    min_obs:
        Minimum number of observations required to produce a valid baseline
        entry for a given DOY.

    Returns
    -------
    pandas.DataFrame
        Indexed by DOY (1–366) with columns ``mean`` and ``std``.
        DOYs with fewer than *min_obs* observations have NaN in both columns.
    """
    _require_pandas()

    df = timeseries_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.dropna(subset=[variable])
    df["doy"] = df["date"].dt.day_of_year

    baseline = {}
    for doy in range(1, 367):
        # Collect observations within ±doy_window (wrapping)
        lo = doy - doy_window
        hi = doy + doy_window
        if lo < 1:
            mask = (df["doy"] >= lo + 366) | (df["doy"] <= hi)
        elif hi > 366:
            mask = (df["doy"] >= lo) | (df["doy"] <= hi - 366)
        else:
            mask = (df["doy"] >= lo) & (df["doy"] <= hi)

        vals = df.loc[mask, variable].dropna()
        if len(vals) >= min_obs:
            baseline[doy] = {"mean": float(vals.mean()), "std": float(vals.std(ddof=1))}
        else:
            baseline[doy] = {"mean": float("nan"), "std": float("nan")}

    result = pd.DataFrame.from_dict(baseline, orient="index")
    result.index.name = "doy"
    return result


def compute_anomaly(value: float, doy: int, baseline) -> float:
    """Compute Z-score anomaly of *value* relative to *baseline*.

    Parameters
    ----------
    value:
        Observed value.
    doy:
        Day-of-year (1–366).
    baseline:
        ``pandas.DataFrame`` as returned by :func:`compute_seasonal_baseline`,
        or any object with ``loc[doy]`` returning a row with ``mean`` and ``std``.

    Returns
    -------
    float
        Z-score ``(value - mean) / std``.  Returns ``float('nan')`` if the
        baseline row has NaN mean/std or std is zero.
    """
    try:
        row = baseline.loc[doy]
        mean = float(row["mean"])
        std = float(row["std"])
    except (KeyError, TypeError):
        return float("nan")

    if math.isnan(mean) or math.isnan(std) or std < 1e-9:
        return float("nan")

    return (value - mean) / std


def era5_anomaly_baseline(
    df,
    variable: str,
    doy_window: int = 15,
    min_obs: int = 3,
):
    """Thin wrapper around :func:`compute_seasonal_baseline` for ERA5 variables.

    Identical semantics; provided as a convenience alias used by apps that
    separately import ERA5 and vegetation baselines.
    """
    return compute_seasonal_baseline(df, variable, doy_window=doy_window, min_obs=min_obs)
