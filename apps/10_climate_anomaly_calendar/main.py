#!/usr/bin/env python3
"""Climate Anomaly Calendar — main entry point.

Extracts daily ERA5-Land anomalies and renders a GitHub-contributions-style
calendar grid for each year.

Usage
-----
    python main.py --year 2023 --variable t2m
    python main.py --all-years --variable tp
    python main.py --year 2022 --variable ndvi  # uses Sentinel-2 NDVI
    python main.py --poster 2020 2021 2022 2023  # multi-year poster
    python main.py --help
"""

import argparse
import math
import os
import sys
from datetime import date, datetime, timedelta

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger
from satview.era5_timeseries import daily_era5_means
from satview.baseline import compute_seasonal_baseline, compute_anomaly, era5_anomaly_baseline
from satview.indices import compute_ndvi_mean
from satview.quality import scl_clear_fraction
from animate import find_products, extract_date

from calendar_render import render_year, render_multi_year_poster

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False


def _build_era5_anomaly_dict(cfg, loc_id, variable, years, logger):
    """Build {date → z-score} for an ERA5 variable over multiple years."""
    cache_root = cfg["paths"]["cache"]
    d_start = datetime(min(years) - 9, 1, 1)
    d_end = datetime(max(years), 12, 31)

    logger.info(f"Loading ERA5 {variable} daily means…")
    df = daily_era5_means(cache_root, loc_id, d_start, d_end, variables=[variable])

    if df.empty:
        logger.error(f"No ERA5 data found for {variable}.")
        return {}

    baseline = era5_anomaly_baseline(df, variable)
    result = {}
    for _, row in df.iterrows():
        d = row["date"].date() if hasattr(row["date"], "date") else row["date"]
        val = row[variable]
        if not math.isnan(val):
            doy = d.timetuple().tm_yday
            z = compute_anomaly(val, doy, baseline)
            result[d] = z

    return result


def _build_ndvi_anomaly_dict(cfg, loc_id, years, logger):
    """Build {date → z-score} from Sentinel-2 NDVI for multiple years."""
    cache_root = cfg["paths"]["cache"]
    d_start = datetime(min(years) - 9, 1, 1)
    d_end = datetime(max(years), 12, 31)

    products = find_products(cache_root, "sentinel_2", (d_start, d_end))
    records = []
    for p in products:
        dt = extract_date(p)
        if dt is None:
            continue
        v = compute_ndvi_mean(p)
        if not math.isnan(v):
            records.append({"date": dt, "ndvi": v})

    if not records:
        logger.error("No NDVI records found.")
        return {}

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    baseline = compute_seasonal_baseline(df, "ndvi")

    result = {}
    for _, row in df.iterrows():
        d = row["date"].date()
        doy = d.timetuple().tm_yday
        z = compute_anomaly(row["ndvi"], doy, baseline)
        result[d] = z

    return result


def main(args=None):
    parser = argparse.ArgumentParser(
        description="Render a climate anomaly calendar for the Paravachasca valley."
    )
    parser.add_argument("--loc", default="26_paravachasca_cordoba")
    parser.add_argument(
        "--variable", default="t2m",
        choices=["t2m", "tp", "ndvi", "relative_humidity", "wind_speed"],
    )
    parser.add_argument("--year", type=int, default=None)
    parser.add_argument("--all-years", action="store_true")
    parser.add_argument("--poster", nargs="+", type=int, metavar="YEAR",
                        help="Multi-variable poster for specified years")
    parser.add_argument(
        "--style", default="github",
        choices=["github", "heatmap", "diverging"],
    )
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(args)

    if not _PANDAS:
        print("pandas required: pip install pandas>=2.0.0")
        sys.exit(1)

    load_dotenv()
    cfg = load_config(args.config)
    logger = get_logger("anomaly_calendar")

    output_dir = args.output_dir or os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)

    # Determine years to process
    if args.poster:
        years = args.poster
    elif args.year:
        years = [args.year]
    elif args.all_years:
        years = list(range(2015, datetime.utcnow().year + 1))
    else:
        years = [datetime.utcnow().year - 1]

    # Build anomaly dict
    if args.variable == "ndvi":
        anomaly_dict = _build_ndvi_anomaly_dict(cfg, args.loc, years, logger)
    else:
        anomaly_dict = _build_era5_anomaly_dict(cfg, args.loc, args.variable, years, logger)

    if not anomaly_dict:
        logger.error("No anomaly data computed.")
        sys.exit(1)

    if args.poster:
        # Multi-variable poster
        all_vars = ["t2m", "tp", "ndvi", "relative_humidity"]
        logger.info(f"Rendering multi-variable poster for years {years}…")
        all_dicts = {}
        for var in all_vars:
            if var == "ndvi":
                all_dicts[var] = _build_ndvi_anomaly_dict(cfg, args.loc, years, logger)
            else:
                all_dicts[var] = _build_era5_anomaly_dict(cfg, args.loc, var, years, logger)

        out = os.path.join(output_dir, f"poster_{'_'.join(str(y) for y in years)}.png")
        render_multi_year_poster(all_dicts, years, output_path=out, dpi=args.dpi)
        logger.info(f"Saved poster: {out}")
    else:
        for year in years:
            year_data = {d: v for d, v in anomaly_dict.items() if d.year == year}
            if not year_data:
                logger.warning(f"No data for {year}, skipping.")
                continue
            out = os.path.join(output_dir, f"calendar_{args.variable}_{year}.png")
            logger.info(f"Rendering {year} {args.variable} → {out}")
            render_year(year_data, year, variable=args.variable,
                        output_path=out, dpi=args.dpi, style=args.style)
            logger.info(f"Saved: {out}")


if __name__ == "__main__":
    main()
