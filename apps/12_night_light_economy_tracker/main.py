#!/usr/bin/env python3
"""Night Light Economy Tracker — main entry point.

Downloads VIIRS VNL monthly composites and visualizes nighttime radiance
trends for the Paravachasca valley.

Usage
-----
    python main.py --download --year 2023  # download 2023 monthly tiles
    python main.py --timeseries            # extract spatial mean time series
    python main.py --map --year 2023 --month 9   # single month map
    python main.py --timelapse 2015 2023   # animated timelapse
    python main.py --delta 2015 2023       # growth delta map
"""

import argparse
import csv
import math
import os
import sys
from datetime import datetime

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger

from vnl_ingestor import download_monthly_composite

AOI_BBOX = [-64.633, -31.895, -64.197, -31.505]
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


def _vnl_path(year, month):
    return os.path.join(DATA_DIR, f"vnl_{year}_{month:02d}.tif")


def download_year(year, months=range(1, 13)):
    logger = get_logger("nightlights")
    os.makedirs(DATA_DIR, exist_ok=True)
    for month in months:
        path = _vnl_path(year, month)
        if os.path.exists(path):
            logger.info(f"  {year}-{month:02d}: already downloaded")
            continue
        logger.info(f"  Downloading {year}-{month:02d}…")
        try:
            download_monthly_composite(year, month, path, crop_bbox=AOI_BBOX)
        except Exception as exc:
            logger.warning(f"  {year}-{month:02d}: {exc}")


def extract_timeseries():
    """Extract monthly spatial mean radiance to CSV."""
    logger = get_logger("nightlights")
    import glob
    import numpy as np
    import rasterio as rio

    tifs = sorted(glob.glob(os.path.join(DATA_DIR, "vnl_*.tif")))
    records = []
    for tif in tifs:
        base = os.path.basename(tif)
        parts = base.replace(".tif", "").split("_")
        year, month = int(parts[1]), int(parts[2])
        with rio.open(tif) as src:
            arr = src.read(1).astype(np.float32)
            nodata = src.nodata
            valid = arr[(arr > 0)] if nodata is None else arr[(arr != nodata) & (arr > 0)]
            mean_rad = float(np.mean(valid)) if valid.size > 0 else float("nan")
            p90 = float(np.percentile(valid, 90)) if valid.size > 0 else float("nan")
            urban_px = int((arr > 5).sum())  # >5 nW/cm²/sr = urban threshold

        records.append({"year": year, "month": month, "mean_radiance": round(mean_rad, 4),
                         "p90_radiance": round(p90, 4), "urban_pixels": urban_px})
        logger.info(f"{year}-{month:02d}: mean={mean_rad:.3f} nW/cm²/sr, urban_px={urban_px}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    csv_path = os.path.join(OUTPUT_DIR, "nightlights_timeseries.csv")
    with open(csv_path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    logger.info(f"Wrote {len(records)} records → {csv_path}")


def render_map(year, month):
    """Render a single-month false-color radiance map."""
    import numpy as np
    import rasterio as rio
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.colors import LogNorm
    except ImportError:
        print("matplotlib required")
        return

    path = _vnl_path(year, month)
    if not os.path.exists(path):
        print(f"Not found: {path}. Run --download first.")
        return

    with rio.open(path) as src:
        arr = src.read(1).astype(np.float32)

    arr = np.where(arr <= 0, np.nan, arr)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 8), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")
    im = ax.imshow(arr, cmap="hot", norm=LogNorm(vmin=0.1, vmax=100), interpolation="nearest")
    ax.set_title(f"Night Lights — {year}-{month:02d}", color="white", fontsize=14)
    ax.axis("off")
    cbar = fig.colorbar(im, ax=ax, fraction=0.03)
    cbar.set_label("Radiance (nW/cm²/sr)", color="white")
    cbar.ax.yaxis.set_tick_params(labelcolor="white")
    cbar.outline.set_edgecolor("white")
    out = os.path.join(OUTPUT_DIR, f"nightlights_{year}_{month:02d}.png")
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="#0d1117")
    plt.close(fig)
    print(f"Saved: {out}")


def main(args=None):
    parser = argparse.ArgumentParser(description="Track nighttime lights for Paravachasca.")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--year", type=int, default=datetime.utcnow().year)
    parser.add_argument("--timeseries", action="store_true")
    parser.add_argument("--map", action="store_true")
    parser.add_argument("--month", type=int, default=None)
    args = parser.parse_args(args)

    load_dotenv()

    if args.download:
        download_year(args.year)
    if args.timeseries:
        extract_timeseries()
    if args.map:
        month = args.month or datetime.utcnow().month
        render_map(args.year, month)

    if not any([args.download, args.timeseries, args.map]):
        parser.print_help()


if __name__ == "__main__":
    main()
