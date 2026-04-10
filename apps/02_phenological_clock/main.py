#!/usr/bin/env python3
"""Phenological Clock — main entry point.

Iterates the Sentinel-2 cache for a location, computes mean NDVI for each
cloud-free observation, and renders a polar scatter plot where angle = day-of-year
and radius = year, colored by NDVI.

Usage
-----
    python main.py --loc 26_paravachasca_cordoba
    python main.py --loc 26_paravachasca_cordoba --date-start 2018-01-01 --dpi 150
    python main.py --help
"""

import argparse
import os
import sys
from datetime import datetime

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)
_BIN = os.path.join(_REPO_ROOT, "bin")
if _BIN not in sys.path:
    sys.path.insert(0, _BIN)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger
from satview.quality import scl_clear_fraction
from satview.indices import compute_ndvi_mean

from animate import find_products, extract_date

from polar_plot import render


def collect_ndvi_records(cache_root, loc_id, date_start, date_end, min_clear, logger):
    """Build list of {date, ndvi} dicts for all qualifying S2 products."""
    products = find_products(cache_root, "sentinel_2", (date_start, date_end))
    logger.info(f"Found {len(products)} S2 products, filtering by cloud cover…")

    records = []
    for product_dir in products:
        dt = extract_date(product_dir)
        if dt is None:
            continue

        # Cloud quality check
        scl_path = None
        for name in ("SCL.tif", "SCL_20m.tif"):
            candidate = os.path.join(product_dir, name)
            if os.path.exists(candidate):
                scl_path = candidate
                break

        if scl_path:
            clear = scl_clear_fraction(scl_path)
            if clear < min_clear:
                logger.debug(f"Skipping {os.path.basename(product_dir)}: clear={clear:.2f}")
                continue

        ndvi_val = compute_ndvi_mean(product_dir)
        if not (ndvi_val != ndvi_val):  # not NaN
            records.append({"date": dt, "ndvi": ndvi_val})
            logger.debug(f"{dt.strftime('%Y-%m-%d')}: NDVI={ndvi_val:.3f}")

    logger.info(f"Collected {len(records)} valid NDVI observations.")
    return records


def main(args=None):
    parser = argparse.ArgumentParser(
        description="Render a circular NDVI phenology chart from Sentinel-2 data."
    )
    parser.add_argument("--loc", default="26_paravachasca_cordoba", help="Location ID")
    parser.add_argument("--date-start", default="2015-01-01", help="Start date YYYY-MM-DD")
    parser.add_argument("--date-end", default=None, help="End date YYYY-MM-DD (default: today)")
    parser.add_argument("--min-clear", type=float, default=0.70, help="Min cloud-free fraction (default: 0.70)")
    parser.add_argument("--dpi", type=int, default=300, help="Output DPI (default: 300)")
    parser.add_argument("--output", default=None, help="Output PNG path (default: auto)")
    parser.add_argument("--config", default=None, help="Path to satview config.json")
    args = parser.parse_args(args)

    load_dotenv()
    cfg = load_config(args.config)
    logger = get_logger("phenoclock")

    date_start = datetime.strptime(args.date_start, "%Y-%m-%d")
    date_end = datetime.strptime(args.date_end, "%Y-%m-%d") if args.date_end else datetime.utcnow()

    cache_root = cfg["paths"]["cache"]

    records = collect_ndvi_records(
        cache_root, args.loc, date_start, date_end,
        args.min_clear, logger,
    )

    if not records:
        logger.error(
            "No valid NDVI observations found. "
            "Make sure Sentinel-2 data is downloaded for this location."
        )
        sys.exit(1)

    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)

    if args.output:
        output_path = args.output
    else:
        output_path = os.path.join(
            output_dir,
            f"phenoclock_{args.loc}_{date_start.year}-{date_end.year}.png",
        )

    years = {r["date"].year for r in records}
    title = f"Phenological Clock — {args.loc.replace('_', ' ').title()}\n{min(years)}–{max(years)}"

    logger.info(f"Rendering {len(records)} observations → {output_path}")
    render(records, title=title, output_path=output_path, dpi=args.dpi)
    logger.info(f"Done. Output: {output_path}")


if __name__ == "__main__":
    main()
