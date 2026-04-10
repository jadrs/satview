#!/usr/bin/env python3
"""Pre-render all panel PNGs for the Weather x Landscape Explorer.

For each available Sentinel-2 date, generates 4 panel images:
  1. true_color    — B04/B03/B02 natural-color composite
  2. temperature   — ERA5 t2m temperature overlay
  3. precipitation — ERA5 tp as blue gradient
  4. ndvi_anomaly  — NDVI Z-score (RdYlGn, clipped to [-3, +3])

Run once (or nightly) before starting the Streamlit app.
Output: panels/<YYYYMMDD>/{true_color,temperature,precipitation,ndvi_anomaly}.png
"""

import argparse
import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger
from satview.quality import scl_clear_fraction
from satview.indices import compute_ndvi_mean, read_band, read_band_resampled, ndvi
from satview.baseline import compute_seasonal_baseline, compute_anomaly
from satview.overlays import read_era5_raster, find_era5_dir, overlay_temperature
from animate import find_products, extract_date, read_bands, raster_to_frame

try:
    import pandas as pd
    from PIL import Image, ImageDraw
    _DEPS = True
except ImportError:
    _DEPS = False

PANEL_SIZE = 800


def _save_png(image, path, size=PANEL_SIZE):
    if image.width != size or image.height != size:
        image = image.resize((size, size), Image.LANCZOS)
    image.save(path)


def _render_temperature_panel(era5_dir, size):
    """ERA5 t2m as a blue→red heatmap, standalone (no satellite overlay)."""
    try:
        arr = read_era5_raster(era5_dir, "t2m", (size, size))
        if arr is None:
            return None

        # Clamp -10°C to 40°C → 0..255
        t = np.clip(arr, -10, 40)
        normalized = ((t - (-10)) / 50.0 * 255).astype(np.uint8)

        # Blue → white → red LUT (same as overlays.py)
        from satview.overlays import _TEMP_LUT
        rgb = _TEMP_LUT[normalized]
        return Image.fromarray(rgb)
    except Exception:
        return None


def _render_precipitation_panel(era5_dir, size):
    """ERA5 tp as a white→deep-blue intensity image."""
    try:
        arr = read_era5_raster(era5_dir, "tp", (size, size))
        if arr is None:
            return None

        # tp is in meters; typical range 0–0.05 m/day
        tp_mm = np.clip(arr * 1000, 0, 50)
        normalized = (tp_mm / 50.0 * 255).astype(np.uint8)

        # White (no rain) → deep blue (heavy rain)
        r = (255 - normalized).astype(np.uint8)
        g = (255 - (normalized * 0.6)).clip(0, 255).astype(np.uint8)
        b = np.full_like(normalized, 255, dtype=np.uint8)
        rgb = np.stack([r, g, b], axis=-1)
        return Image.fromarray(rgb)
    except Exception:
        return None


def _render_ndvi_anomaly_panel(product_dir, doy, baseline, size):
    """NDVI Z-score as RdYlGn diverging colormap."""
    try:
        nir = read_band(product_dir, "B08.tif")
        red = read_band_resampled(product_dir, "B04.tif", nir.shape) if nir is not None else None
        if nir is None or red is None:
            return None

        index = ndvi(nir, red)
        nodata = (nir == 0) & (red == 0)
        from satview.indices import compute_spatial_mean
        mean_ndvi = compute_spatial_mean(index, nodata_mask=nodata)
        if math.isnan(mean_ndvi):
            return None

        z = compute_anomaly(mean_ndvi, doy, baseline)
        if math.isnan(z):
            return None

        # Per-pixel z-score approximation (shift by mean z-score)
        pixel_z = np.where(nodata, 0.0, index - mean_ndvi + z)
        pixel_z_clipped = np.clip(pixel_z, -3, 3)
        normalized = ((pixel_z_clipped + 3) / 6.0 * 255).astype(np.uint8)

        # RdYlGn LUT: red(0)→yellow(128)→green(255)
        def _rdylgn(v):
            if v < 128:
                t = v / 127.0
                return (
                    int(215 - t * (215 - 255)),  # R: 215 → 255
                    int(25 + t * (255 - 25)),     # G: 25 → 255
                    int(28 * (1 - t)),             # B: 28 → 0
                )
            else:
                t = (v - 128) / 127.0
                return (
                    int(255 - t * (255 - 26)),    # R: 255 → 26
                    int(255 - t * (255 - 152)),   # G: 255 → 152
                    int(t * 80),                   # B: 0 → 80
                )

        lut = np.array([_rdylgn(i) for i in range(256)], dtype=np.uint8)
        h, w = normalized.shape
        small = normalized[::(max(1, h // size)), ::(max(1, w // size))]
        small = small[:size, :size]
        rgb = lut[small]
        return Image.fromarray(rgb)
    except Exception:
        return None


def render_all(cfg, loc_id, min_clear=0.60, force=False):
    logger = get_logger("render_panels")
    cache_root = cfg["paths"]["cache"]

    output_root = os.path.join(os.path.dirname(__file__), "panels")
    os.makedirs(output_root, exist_ok=True)

    products = find_products(cache_root, "sentinel_2", (datetime(2015, 1, 1), datetime.utcnow()))
    logger.info(f"Found {len(products)} S2 products to process.")

    # Build NDVI time series for baseline computation
    ndvi_records = []
    for p in products:
        dt = extract_date(p)
        if dt is None:
            continue
        v = compute_ndvi_mean(p)
        if not math.isnan(v):
            ndvi_records.append({"date": dt, "ndvi": v})

    if ndvi_records:
        df = pd.DataFrame(ndvi_records)
        df["date"] = pd.to_datetime(df["date"])
        baseline = compute_seasonal_baseline(df, "ndvi")
    else:
        baseline = None
        logger.warning("No NDVI records; anomaly panels will be skipped.")

    # Index for fast JSON lookup
    index = {}

    for product_dir in products:
        dt = extract_date(product_dir)
        if dt is None:
            continue

        date_str = dt.strftime("%Y%m%d")
        panel_dir = os.path.join(output_root, date_str)

        if not force and os.path.exists(os.path.join(panel_dir, "true_color.png")):
            logger.debug(f"Skipping {date_str} (already rendered)")
            # Still add to index
        else:
            # Cloud filter
            clear = 0.0
            for name in ("SCL.tif", "SCL_20m.tif"):
                scl = os.path.join(product_dir, name)
                if os.path.exists(scl):
                    clear = scl_clear_fraction(scl)
                    break
            if clear < min_clear:
                logger.debug(f"Skipping {date_str}: clear={clear:.2f}")
                continue

            os.makedirs(panel_dir, exist_ok=True)

            # 1. True color
            raster = read_bands(product_dir, ["B04.tif", "B03.tif", "B02.tif"])
            if raster is not None:
                img = raster_to_frame(raster, True)
                _save_png(img, os.path.join(panel_dir, "true_color.png"))
            else:
                logger.warning(f"  {date_str}: missing true-color bands")

            # 2. Temperature
            era5_dir = find_era5_dir(product_dir, cache_root)
            if era5_dir:
                img = _render_temperature_panel(era5_dir, PANEL_SIZE)
                if img:
                    _save_png(img, os.path.join(panel_dir, "temperature.png"))
                img = _render_precipitation_panel(era5_dir, PANEL_SIZE)
                if img:
                    _save_png(img, os.path.join(panel_dir, "precipitation.png"))

            # 4. NDVI anomaly
            if baseline is not None:
                doy = dt.timetuple().tm_yday
                img = _render_ndvi_anomaly_panel(product_dir, doy, baseline, PANEL_SIZE)
                if img:
                    _save_png(img, os.path.join(panel_dir, "ndvi_anomaly.png"))

        # Build index entry
        ndvi_val = compute_ndvi_mean(product_dir)
        index[date_str] = {
            "date": date_str,
            "panels": {
                "true_color": os.path.exists(os.path.join(panel_dir, "true_color.png")),
                "temperature": os.path.exists(os.path.join(panel_dir, "temperature.png")),
                "precipitation": os.path.exists(os.path.join(panel_dir, "precipitation.png")),
                "ndvi_anomaly": os.path.exists(os.path.join(panel_dir, "ndvi_anomaly.png")),
            },
            "ndvi": round(ndvi_val, 4) if not math.isnan(ndvi_val) else None,
        }

    index_path = os.path.join(output_root, "index.json")
    with open(index_path, "w") as fh:
        json.dump(sorted(index.values(), key=lambda x: x["date"]), fh, indent=2)
    logger.info(f"Wrote panel index: {index_path}")


def main():
    parser = argparse.ArgumentParser(description="Pre-render Weather x Landscape panels.")
    parser.add_argument("--loc", default="26_paravachasca_cordoba")
    parser.add_argument("--min-clear", type=float, default=0.60)
    parser.add_argument("--force", action="store_true", help="Re-render existing panels")
    parser.add_argument("--config", default=None)
    args = parser.parse_args()

    load_dotenv()
    cfg = load_config(args.config)
    render_all(cfg, args.loc, args.min_clear, args.force)


if __name__ == "__main__":
    main()
