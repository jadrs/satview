"""Show what satellite data is available in the local cache.

Usage:
    python bin/status.py                     # all locations and missions
    python bin/status.py LP                  # specific location
    python bin/status.py LP --mission sentinel_2
"""

import argparse
import glob
import os
from datetime import datetime

from satview.config import load_config
from satview.logging import get_logger


def _count_bands(product_dir):
    """Count .tif files in a product directory."""
    return len(glob.glob(os.path.join(product_dir, "*.tif")))


def _extract_date(dirname):
    """Extract YYYYMMDD from the last underscore-delimited segment."""
    parts = os.path.basename(dirname).split("_")
    for part in reversed(parts):
        cleaned = part[:8]
        if len(cleaned) == 8 and cleaned.isdigit():
            try:
                return datetime.strptime(cleaned, "%Y%m%d")
            except ValueError:
                continue
    return None


def show_status(cfg, loc_filter=None, mission_filter=None, logger=None):
    cache_root = cfg["paths"]["cache"]
    if not os.path.isdir(cache_root):
        print(f"Cache directory not found: {cache_root}")
        return

    locations = sorted(os.listdir(cache_root))
    if loc_filter:
        locations = [l for l in locations if l.startswith(loc_filter)]

    for loc in locations:
        loc_path = os.path.join(cache_root, loc)
        if not os.path.isdir(loc_path):
            continue
        missions = sorted(os.listdir(loc_path))
        if mission_filter:
            missions = [m for m in missions if m == mission_filter]
        for mission in missions:
            mission_path = os.path.join(loc_path, mission)
            if not os.path.isdir(mission_path):
                continue
            products = sorted([
                d for d in os.listdir(mission_path)
                if os.path.isdir(os.path.join(mission_path, d))
            ])
            if not products:
                continue
            dates = []
            for p in products:
                dt = _extract_date(p)
                if dt:
                    dates.append(dt)
            n = len(products)
            if dates:
                first, last = min(dates), max(dates)
                print(f"{loc}/{mission}: {n} products  [{first.strftime('%Y-%m-%d')} - {last.strftime('%Y-%m-%d')}]")
            else:
                print(f"{loc}/{mission}: {n} products")


def main(args):
    cfg = load_config(getattr(args, "config", None))
    show_status(cfg, loc_filter=args.loc_id, mission_filter=getattr(args, "mission", None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Show satellite data available in the local cache.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "loc_id",
        nargs="?",
        default=None,
        help="location ID prefix to filter (optional)",
    )
    parser.add_argument(
        "--mission",
        choices=["sentinel_1", "sentinel_2"],
        default=None,
        help="filter by mission",
    )
    parser.add_argument(
        "--config",
        help="path to config.json (default: env SATVIEW_CONFIG or ./config.json)",
    )
    args = parser.parse_args()
    main(args)
