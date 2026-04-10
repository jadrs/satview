#!/usr/bin/env python3
"""Data preparation script for the NDVI Anomaly Dashboard.

Run this script daily (or on demand) to refresh the dashboard data files.
It scans the satview cache, computes the seasonal NDVI baseline, and writes
two JSON files consumed by the web app:

  data/state.json      — current anomaly status
  data/timeseries.json — 12-month NDVI + ERA5 time series
"""

import json
import math
import os
import sys
from datetime import datetime, timedelta

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger
from satview.indices import compute_ndvi_mean
from satview.quality import scl_clear_fraction
from satview.baseline import compute_seasonal_baseline, compute_anomaly
from satview.era5_timeseries import daily_era5_means

from animate import find_products, extract_date

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False


DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
STATE_FILE = os.path.join(DATA_DIR, "state.json")
TIMESERIES_FILE = os.path.join(DATA_DIR, "timeseries.json")


def _scan_ndvi_timeseries(cache_root, loc_id, date_start, date_end, min_clear, logger):
    """Build list of {date, ndvi} dicts from the S2 cache."""
    products = find_products(cache_root, "sentinel_2", (date_start, date_end))
    records = []
    for product_dir in products:
        dt = extract_date(product_dir)
        if dt is None:
            continue
        for name in ("SCL.tif", "SCL_20m.tif"):
            scl = os.path.join(product_dir, name)
            if os.path.exists(scl):
                if scl_clear_fraction(scl) < min_clear:
                    break
        else:
            # No SCL found — proceed anyway
            pass

        ndvi_val = compute_ndvi_mean(product_dir)
        if not math.isnan(ndvi_val):
            records.append({"date": dt, "ndvi": ndvi_val})
    records.sort(key=lambda r: r["date"])
    return records


def _anomaly_label(z: float) -> str:
    if math.isnan(z):
        return "Unknown"
    if z >= 1.5:
        return "Thriving"
    if z >= 0.5:
        return "Normal"
    if z >= -1.0:
        return "Stressed"
    return "Very Stressed"


def _anomaly_color(label: str) -> str:
    return {
        "Thriving": "#22c55e",
        "Normal": "#86efac",
        "Stressed": "#f59e0b",
        "Very Stressed": "#ef4444",
    }.get(label, "#9ca3af")


def prepare(cfg, loc_id, min_clear=0.65):
    logger = get_logger("dashboard_data")
    os.makedirs(DATA_DIR, exist_ok=True)

    cache_root = cfg["paths"]["cache"]
    now = datetime.utcnow()
    baseline_start = datetime(now.year - 9, 1, 1)
    recent_start = now - timedelta(days=365)

    logger.info("Scanning NDVI time series…")
    all_records = _scan_ndvi_timeseries(cache_root, loc_id, baseline_start, now, min_clear, logger)

    if not all_records:
        logger.error("No NDVI records found.")
        return

    if not _PANDAS:
        logger.error("pandas required. pip install pandas>=2.0.0")
        return

    df_ndvi = pd.DataFrame(all_records)
    df_ndvi["date"] = pd.to_datetime(df_ndvi["date"])

    logger.info(f"Computing seasonal baseline from {len(df_ndvi)} observations…")
    baseline = compute_seasonal_baseline(df_ndvi, "ndvi", doy_window=21, min_obs=3)

    # Current anomaly: most recent observation
    latest = df_ndvi.sort_values("date").iloc[-1]
    latest_ndvi = float(latest["ndvi"])
    latest_doy = latest["date"].day_of_year
    latest_date = latest["date"].strftime("%Y-%m-%d")
    z_score = compute_anomaly(latest_ndvi, latest_doy, baseline)

    label = _anomaly_label(z_score)
    color = _anomaly_color(label)

    state = {
        "updated_at": now.isoformat(),
        "latest_date": latest_date,
        "latest_ndvi": round(latest_ndvi, 4),
        "z_score": round(z_score, 3) if not math.isnan(z_score) else None,
        "status": label,
        "status_color": color,
        "location": loc_id,
    }

    # 12-month time series for sparkline
    recent_df = df_ndvi[df_ndvi["date"] >= pd.Timestamp(recent_start)].copy()
    recent_df["doy"] = recent_df["date"].dt.day_of_year
    recent_df["z_score"] = recent_df.apply(
        lambda row: compute_anomaly(row["ndvi"], int(row["doy"]), baseline), axis=1
    )
    recent_df["baseline_mean"] = recent_df["doy"].map(
        lambda d: baseline.loc[d, "mean"] if d in baseline.index else float("nan")
    )

    ndvi_ts = [
        {
            "date": row["date"].strftime("%Y-%m-%d"),
            "ndvi": round(row["ndvi"], 4),
            "z_score": round(row["z_score"], 3) if not math.isnan(row["z_score"]) else None,
            "baseline": round(row["baseline_mean"], 4) if not math.isnan(row["baseline_mean"]) else None,
        }
        for _, row in recent_df.iterrows()
    ]

    # ERA5 weather for same period
    era5_df = daily_era5_means(
        cache_root, loc_id,
        date_start=recent_start,
        date_end=now,
        variables=["t2m", "tp"],
    )

    era5_ts = [
        {
            "date": row["date"].strftime("%Y-%m-%d"),
            "t2m": round(row["t2m"], 2) if not math.isnan(row["t2m"]) else None,
            "tp": round(row["tp"], 4) if not math.isnan(row["tp"]) else None,
        }
        for _, row in era5_df.iterrows()
    ]

    timeseries = {"ndvi": ndvi_ts, "era5": era5_ts}

    with open(STATE_FILE, "w") as fh:
        json.dump(state, fh, indent=2)
    with open(TIMESERIES_FILE, "w") as fh:
        json.dump(timeseries, fh, indent=2)

    logger.info(f"State: {label} (z={z_score:.2f}), NDVI={latest_ndvi:.3f}")
    logger.info(f"Written: {STATE_FILE}, {TIMESERIES_FILE}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Prepare NDVI dashboard data.")
    parser.add_argument("--loc", default="26_paravachasca_cordoba")
    parser.add_argument("--min-clear", type=float, default=0.65)
    parser.add_argument("--config", default=None)
    args = parser.parse_args()

    load_dotenv()
    cfg = load_config(args.config)
    prepare(cfg, args.loc, args.min_clear)


if __name__ == "__main__":
    main()
