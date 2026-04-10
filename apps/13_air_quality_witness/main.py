#!/usr/bin/env python3
"""Air Quality Witness — main entry point.

Downloads Sentinel-5P TROPOMI L2 products from CDSE and visualizes
NO2, CO, and aerosol index for the Córdoba region.

Usage
-----
    python main.py --download --product NO2 --date-start 2020-09-01 --date-end 2020-09-30
    python main.py --visualize --product AER_AI --date 2020-09-15
    python main.py --smoke-event 2020-09-06 2020-10-15
    python main.py --help
"""

import argparse
import math
import os
import sys
import glob
import csv
from datetime import datetime, timedelta

import numpy as np

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger

AOI_BBOX = [-65.0, -32.5, -63.5, -30.5]  # wider bbox for Córdoba region
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")

PRODUCT_COLORMAPS = {
    "NO2":    ("Blues", 0, 2e-4),    # mol/m²
    "CO":     ("Purples", 0, 0.1),   # mol/m²
    "AER_AI": ("Reds", -1, 5),       # unitless; >5 = heavy smoke
    "CH4":    ("YlOrRd", 1800, 1950), # ppbv
}


def _get_token(cfg):
    """Get CDSE access token using satview sentinel credentials."""
    from satview.ingestors.sentinel import SentinelIngestor
    ingestor = SentinelIngestor.__new__(SentinelIngestor)
    ingestor.cfg = cfg
    ingestor.logger = get_logger("s5p")
    return ingestor._get_access_token()


def download(cfg, product_type, date_start, date_end):
    from sentinel5p import query_cdse, download_product
    logger = get_logger("s5p_download")
    os.makedirs(DATA_DIR, exist_ok=True)

    token = _get_token(cfg)
    products = query_cdse(product_type, AOI_BBOX, date_start, date_end, token)
    logger.info(f"Found {len(products)} {product_type} products")

    for p in products:
        logger.info(f"  Downloading {p['name']}…")
        try:
            download_product(p, os.path.join(DATA_DIR, product_type), token)
        except Exception as exc:
            logger.warning(f"  Failed: {exc}")


def visualize_date(product_type, target_date):
    from swath_to_grid import read_tropomi_variable, reproject_swath
    logger = get_logger("s5p_viz")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        logger.error("matplotlib required")
        return

    # Find NC4 file for this date
    nc_files = glob.glob(
        os.path.join(DATA_DIR, product_type, f"*{target_date.strftime('%Y%m%d')}*.nc")
    )
    if not nc_files:
        logger.error(f"No {product_type} file found for {target_date.date()}")
        return

    cmap_name, vmin, vmax = PRODUCT_COLORMAPS.get(product_type, ("viridis", 0, 1))

    for nc_path in nc_files[:1]:  # first matching file
        try:
            lat, lon, values, qa = read_tropomi_variable(nc_path, product_type, product_type)
        except Exception as exc:
            logger.error(f"Read failed: {exc}")
            return

        grid, grid_lats, grid_lons = reproject_swath(lat, lon, values, qa, AOI_BBOX)
        if grid is None:
            logger.warning("No valid data in AOI for this date.")
            return

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        fig, ax = plt.subplots(figsize=(10, 8), facecolor="#0d1117")
        ax.set_facecolor("#0d1117")
        im = ax.imshow(
            np.flipud(grid), cmap=cmap_name,
            vmin=vmin, vmax=vmax,
            extent=[AOI_BBOX[0], AOI_BBOX[2], AOI_BBOX[1], AOI_BBOX[3]],
            aspect="auto",
        )
        ax.set_title(f"Sentinel-5P {product_type} — {target_date.date()}", color="white")
        ax.tick_params(colors="#8b949e")
        cbar = fig.colorbar(im, ax=ax, fraction=0.03)
        cbar.ax.yaxis.set_tick_params(labelcolor="white")
        cbar.outline.set_edgecolor("#30363d")
        out = os.path.join(OUTPUT_DIR, f"s5p_{product_type}_{target_date.strftime('%Y%m%d')}.png")
        fig.tight_layout()
        fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="#0d1117")
        plt.close(fig)
        logger.info(f"Saved: {out}")


def main(args=None):
    parser = argparse.ArgumentParser(description="Air Quality Witness — Sentinel-5P TROPOMI.")
    parser.add_argument("--product", choices=["NO2", "CO", "AER_AI", "CH4", "HCHO"],
                        default="AER_AI")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--date-start", default=None)
    parser.add_argument("--date-end", default=None)
    parser.add_argument("--visualize", action="store_true")
    parser.add_argument("--date", default=None)
    parser.add_argument("--smoke-event", nargs=2, metavar=("START", "END"))
    parser.add_argument("--config", default=None)
    args = parser.parse_args(args)

    load_dotenv()

    if args.download:
        cfg = load_config(args.config)
        d_start = datetime.strptime(args.date_start, "%Y-%m-%d") if args.date_start else datetime.utcnow() - timedelta(days=7)
        d_end = datetime.strptime(args.date_end, "%Y-%m-%d") if args.date_end else datetime.utcnow()
        download(cfg, args.product, d_start, d_end)

    if args.visualize:
        d = datetime.strptime(args.date, "%Y-%m-%d") if args.date else datetime.utcnow() - timedelta(days=1)
        visualize_date(args.product, d)

    if args.smoke_event:
        d_start = datetime.strptime(args.smoke_event[0], "%Y-%m-%d")
        d_end = datetime.strptime(args.smoke_event[1], "%Y-%m-%d")
        d = d_start
        while d <= d_end:
            visualize_date("AER_AI", d)
            d += timedelta(days=5)

    if not any([args.download, args.visualize, args.smoke_event]):
        parser.print_help()


if __name__ == "__main__":
    main()
