#!/usr/bin/env python3
"""Seasonal Wallpaper Engine — main entry point.

Fetches the most recent cloud-free Sentinel-2 composite for a Cordoba AOI,
renders it in a chosen band preset, and sets it as the desktop wallpaper.

Usage
-----
    python main.py --loc 26_paravachasca_cordoba --preset true_color
    python main.py --loc 25_anisacate_cordoba --preset ndvi_color --days-back 60
    python main.py --dry-run  # Show what would be set, do not change wallpaper

Schedule (macOS launchd example — runs weekly on Sunday at 08:00):
    See README.md for the full plist.
"""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta

# Allow running from the app directory without installing satview
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger

# Import animate helpers
_BIN = os.path.join(_REPO_ROOT, "bin")
if _BIN not in sys.path:
    sys.path.insert(0, _BIN)
from animate import find_products, read_bands, raster_to_frame, extract_date

from wallpaper import set_wallpaper


BAND_PRESETS = {
    "true_color":  ["B04.tif", "B03.tif", "B02.tif"],
    "false_color": ["B08.tif", "B04.tif", "B03.tif"],
    "ndvi_color":  ["B08.tif", "B11.tif", "B04.tif"],
}

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "wallpaper_history.json")


def _load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE) as fh:
            return json.load(fh)
    return []


def _save_history(entry: dict):
    history = _load_history()
    history.append(entry)
    with open(HISTORY_FILE, "w") as fh:
        json.dump(history[-200:], fh, indent=2, default=str)


def find_best_product(cache_path, loc_id, days_back, preset_bands, min_clear, logger):
    """Find the most recent cloud-free S2 product within *days_back* days."""
    from satview.quality import scl_clear_fraction

    date_end = datetime.utcnow()
    date_start = date_end - timedelta(days=days_back)
    # find_products returns (dt, path) tuples sorted oldest-first
    products = find_products(os.path.join(cache_path, loc_id), "sentinel_2", (date_start, date_end))
    dated = sorted(products, key=lambda x: x[0], reverse=True)

    for dt, product_dir in dated:
        # Check cloud cover
        scl_paths = [
            os.path.join(product_dir, "SCL.tif"),
            os.path.join(product_dir, "SCL_20m.tif"),
        ]
        for scl_path in scl_paths:
            if os.path.exists(scl_path):
                clear = scl_clear_fraction(scl_path)
                if clear >= min_clear:
                    logger.info(f"Selected product {os.path.basename(product_dir)} (clear={clear:.2f})")
                    return dt, product_dir
                else:
                    logger.debug(f"Skipping {os.path.basename(product_dir)}: clear={clear:.2f} < {min_clear}")
                break

    return None, None


def render_wallpaper(product_dir, preset_bands, output_path, logger):
    """Render a satellite composite and save to *output_path*."""
    raster = read_bands(product_dir, preset_bands)
    if raster is None:
        logger.error(f"Could not read bands {preset_bands} from {product_dir}")
        return False

    is_rgb = len(preset_bands) == 3
    image = raster_to_frame(raster, is_rgb)

    # Crop to valid-data bounding box (remove black NoData borders)
    import numpy as np
    from PIL import Image as PILImage
    arr = np.array(image)
    valid_rows = np.any(arr > 0, axis=(1, 2))
    valid_cols = np.any(arr > 0, axis=(0, 2))
    if valid_rows.any() and valid_cols.any():
        r0, r1 = np.where(valid_rows)[0][[0, -1]]
        c0, c1 = np.where(valid_cols)[0][[0, -1]]
        image = image.crop((c0, r0, c1 + 1, r1 + 1))

    # Upscale to a reasonable wallpaper resolution if needed
    if image.width < 1920:
        scale = max(1.0, 1920.0 / image.width)
        new_w = int(image.width * scale)
        new_h = int(image.height * scale)
        image = image.resize((new_w, new_h), PILImage.LANCZOS)

    image.save(output_path)
    logger.info(f"Saved wallpaper to {output_path} ({image.width}x{image.height})")
    return True


def main(args=None):
    parser = argparse.ArgumentParser(
        description="Set desktop wallpaper from the latest Sentinel-2 imagery."
    )
    parser.add_argument(
        "--loc", default="26_paravachasca_cordoba",
        help="Location ID (default: 26_paravachasca_cordoba)",
    )
    parser.add_argument(
        "--preset", choices=list(BAND_PRESETS), default="true_color",
        help="Band preset (default: true_color)",
    )
    parser.add_argument(
        "--days-back", type=int, default=45,
        help="Search window in days (default: 45)",
    )
    parser.add_argument(
        "--min-clear", type=float, default=0.70,
        help="Minimum cloud-free fraction (0–1, default: 0.70)",
    )
    parser.add_argument(
        "--output", default=None,
        help="Save rendered image to this path (default: temp file)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Show what would be set without actually changing the wallpaper",
    )
    parser.add_argument(
        "--config", default=None,
        help="Path to satview config.json (default: auto-detect)",
    )
    args = parser.parse_args(args)

    load_dotenv()
    cfg = load_config(args.config)
    logger = get_logger("wallpaper")

    cache_path = os.path.join(cfg["paths"]["cache"], args.loc, "sentinel_2")
    # find_products expects the parent of sentinel_2 dir
    cache_parent = cfg["paths"]["cache"]

    preset_bands = BAND_PRESETS[args.preset]

    logger.info(f"Searching for best S2 product for {args.loc} (last {args.days_back} days)…")
    dt, product_dir = find_best_product(
        cache_parent, args.loc, args.days_back, preset_bands,
        args.min_clear, logger,
    )

    if product_dir is None:
        logger.error(
            f"No cloud-free S2 product found for {args.loc} in the last {args.days_back} days. "
            "Try --days-back 90 or download more data."
        )
        sys.exit(1)

    # Determine output path
    if args.output:
        output_path = args.output
    else:
        output_dir = os.path.join(os.path.dirname(__file__), "output")
        os.makedirs(output_dir, exist_ok=True)
        date_str = dt.strftime("%Y%m%d")
        output_path = os.path.join(output_dir, f"wallpaper_{args.loc}_{date_str}_{args.preset}.png")

    if args.dry_run:
        logger.info(
            f"[dry-run] Would render {args.preset} from {os.path.basename(product_dir)} "
            f"(date: {dt.strftime('%Y-%m-%d')}) → {output_path}"
        )
        return

    success = render_wallpaper(product_dir, preset_bands, output_path, logger)
    if not success:
        sys.exit(1)

    ok = set_wallpaper(output_path)
    if ok:
        logger.info("Desktop wallpaper updated successfully.")
        _save_history({
            "timestamp": datetime.utcnow().isoformat(),
            "location": args.loc,
            "preset": args.preset,
            "product_date": dt.strftime("%Y-%m-%d"),
            "product_dir": product_dir,
            "wallpaper_path": output_path,
        })
    else:
        logger.error("Failed to set wallpaper (see above for details).")
        sys.exit(1)


if __name__ == "__main__":
    main()
