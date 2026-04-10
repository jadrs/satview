#!/usr/bin/env python3
"""River Pulse Monitor — main entry point.

Tracks the Rio Anisacate water width, NDWI, and riparian NDVI over time.
Detects anomalies (drought stress / flood risk) and optionally sends Telegram alerts.

Usage
-----
    python main.py --build-timeseries   # scan all S2 products, write CSV
    python main.py --monitor            # check latest date for anomalies
    python main.py --plot               # generate time-series plot
    python main.py --help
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
from satview.quality import scl_clear_fraction
from satview.indices import ndwi_water, ndvi as compute_ndvi, read_band, read_band_resampled
from animate import find_products, extract_date, read_bands

from river import load_centerline, extract_water_mask, measure_river_width, compute_riparian_ndvi

CENTERLINE_PATH = os.path.join(os.path.dirname(__file__), "resources", "anisacate_river_centerline.geojson")
TIMESERIES_CSV = os.path.join(os.path.dirname(__file__), "output", "river_timeseries.csv")
ANOMALY_THRESHOLD_Z = 2.0


def _extract_river_metrics(product_dir, centerline_coords, cache_root, logger):
    """Extract river metrics from a single S2 product."""
    green = read_band(product_dir, "B03.tif")
    nir = read_band(product_dir, "B08.tif")
    if green is None or nir is None:
        return None

    if green.shape != nir.shape:
        green = read_band_resampled(product_dir, "B03.tif", nir.shape)
        if green is None:
            return None

    ndwi_arr = ndwi_water(green, nir)
    water_mask = extract_water_mask(ndwi_arr)

    # Pixel coords of centerline (approximate — needs rasterio for accuracy)
    h, w = nir.shape
    # Simple lat/lon → pixel mapping using AOI bounds (approximate)
    # For accurate results, use rasterio transform from product
    try:
        import rasterio as rio
        import glob as _glob
        nir_path = _glob.glob(os.path.join(product_dir, "B08.tif"))[0]
        with rio.open(nir_path) as src:
            from rasterio.crs import CRS
            from rasterio.warp import transform as warp_transform
            centerline_pixels = []
            for lat, lon in centerline_coords:
                xs, ys = warp_transform(CRS.from_epsg(4326), src.crs, [lon], [lat])
                col, row = ~src.transform * (xs[0], ys[0])
                row_i, col_i = int(row), int(col)
                if 0 <= row_i < src.height and 0 <= col_i < src.width:
                    centerline_pixels.append((row_i, col_i))
    except Exception:
        centerline_pixels = []

    width = measure_river_width(water_mask, centerline_pixels) if centerline_pixels else 0.0

    # NDWI spatial mean along river corridor
    mean_ndwi = float(ndwi_arr[water_mask].mean()) if water_mask.any() else float("nan")

    # NDVI for riparian zone
    red = read_band_resampled(product_dir, "B04.tif", nir.shape)
    if red is not None:
        ndvi_arr = compute_ndvi(nir, red)
        riparian_ndvi = compute_riparian_ndvi(ndvi_arr, water_mask)
    else:
        riparian_ndvi = float("nan")

    return {
        "water_width_px": round(width, 1),
        "mean_ndwi": round(mean_ndwi, 4) if not math.isnan(mean_ndwi) else None,
        "riparian_ndvi": round(riparian_ndvi, 4) if not math.isnan(riparian_ndvi) else None,
    }


def build_timeseries(cfg, loc_id, min_clear=0.60):
    logger = get_logger("river_monitor")
    cache_root = cfg["paths"]["cache"]
    os.makedirs(os.path.dirname(TIMESERIES_CSV), exist_ok=True)

    centerline = load_centerline(CENTERLINE_PATH)
    products = find_products(cache_root, "sentinel_2", (datetime(2015, 1, 1), datetime.utcnow()))

    records = []
    for product_dir in products:
        dt = extract_date(product_dir)
        if dt is None:
            continue

        for name in ("SCL.tif", "SCL_20m.tif"):
            scl = os.path.join(product_dir, name)
            if os.path.exists(scl):
                if scl_clear_fraction(scl) < min_clear:
                    logger.debug(f"Skipping {dt.date()}: cloudy")
                    break
        else:
            metrics = _extract_river_metrics(product_dir, centerline, cache_root, logger)
            if metrics:
                records.append({"date": dt.strftime("%Y-%m-%d"), **metrics})
                logger.info(f"{dt.date()}: width={metrics['water_width_px']} ndwi={metrics['mean_ndwi']}")

    with open(TIMESERIES_CSV, "w", newline="") as fh:
        if records:
            writer = csv.DictWriter(fh, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
    logger.info(f"Wrote {len(records)} records → {TIMESERIES_CSV}")


def monitor():
    """Check the latest observation for anomalies."""
    logger = get_logger("river_monitor")
    if not os.path.exists(TIMESERIES_CSV):
        logger.error("No timeseries CSV found. Run --build-timeseries first.")
        return

    try:
        import pandas as pd
        from satview.baseline import compute_seasonal_baseline, compute_anomaly

        df = pd.read_csv(TIMESERIES_CSV, parse_dates=["date"])
        df = df.dropna(subset=["water_width_px"])

        baseline = compute_seasonal_baseline(df, "water_width_px")
        latest = df.sort_values("date").iloc[-1]
        doy = latest["date"].day_of_year
        z = compute_anomaly(latest["water_width_px"], doy, baseline)

        if z < -ANOMALY_THRESHOLD_Z:
            status = "DROUGHT_STRESS"
            logger.warning(f"🚨 {status}: water_width={latest['water_width_px']:.1f}px, z={z:.2f}")
        elif z > ANOMALY_THRESHOLD_Z:
            status = "FLOOD_RISK"
            logger.warning(f"⚠️  {status}: water_width={latest['water_width_px']:.1f}px, z={z:.2f}")
        else:
            status = "normal"
            logger.info(f"✅ Normal: water_width={latest['water_width_px']:.1f}px, z={z:.2f}")

        return {"status": status, "z_score": z, "date": str(latest["date"].date())}

    except ImportError:
        logger.error("pandas required: pip install pandas>=2.0.0")


def plot_timeseries():
    """Generate a time-series plot."""
    try:
        import pandas as pd
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        if not os.path.exists(TIMESERIES_CSV):
            print("No timeseries CSV. Run --build-timeseries first.")
            return

        df = pd.read_csv(TIMESERIES_CSV, parse_dates=["date"])
        os.makedirs(os.path.join(os.path.dirname(__file__), "output"), exist_ok=True)

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), facecolor="#0d1117")
        for ax in (ax1, ax2):
            ax.set_facecolor("#161b22")
            ax.tick_params(colors="white")
            for spine in ax.spines.values():
                spine.set_edgecolor("#30363d")

        ax1.plot(df["date"], df["water_width_px"], color="#58a6ff", linewidth=1.5)
        ax1.set_ylabel("Water width (px)", color="white")
        ax1.set_title("Rio Anisacate — River Pulse Monitor", color="white", fontsize=14)

        if "riparian_ndvi" in df.columns:
            ax2.plot(df["date"], df["riparian_ndvi"], color="#22c55e", linewidth=1.5)
            ax2.set_ylabel("Riparian NDVI", color="white")

        out_path = os.path.join(os.path.dirname(__file__), "output", "river_timeseries.png")
        fig.tight_layout()
        fig.savefig(out_path, dpi=150, bbox_inches="tight",
                    facecolor="#0d1117", edgecolor="#0d1117")
        plt.close(fig)
        print(f"Saved: {out_path}")

    except ImportError as e:
        print(f"Missing dependency: {e}")


def main(args=None):
    parser = argparse.ArgumentParser(description="River Pulse Monitor for Rio Anisacate.")
    parser.add_argument("--loc", default="25_anisacate_cordoba")
    parser.add_argument("--build-timeseries", action="store_true")
    parser.add_argument("--monitor", action="store_true")
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--min-clear", type=float, default=0.60)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(args)

    load_dotenv()

    if args.build_timeseries:
        cfg = load_config(args.config)
        build_timeseries(cfg, args.loc, args.min_clear)
    if args.monitor:
        monitor()
    if args.plot:
        plot_timeseries()

    if not any([args.build_timeseries, args.monitor, args.plot]):
        parser.print_help()


if __name__ == "__main__":
    main()
