#!/usr/bin/env python3
"""Satellite Postcard Generator — main entry point.

Renders a styled 1200×900 satellite postcard for a given location and date,
optionally adding a Claude-generated poetic caption and weather statistics.

Usage
-----
    python main.py --loc 26_paravachasca_cordoba --date 2024-03-15
    python main.py --date 2023-09-20 --style vintage --no-caption
    python main.py --style dark --days-back 30  # use most recent cloud-free image
    python main.py --help
"""

import argparse
import math
import os
import sys
import tempfile
from datetime import datetime, timedelta

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger
from satview.quality import scl_clear_fraction
from satview.overlays import find_era5_dir, read_era5_raster

from animate import find_products, extract_date, read_bands, raster_to_frame

from postcard import compose_postcard


LOCATION_NAMES = {
    "26_paravachasca_cordoba": "Paravachasca Valley, Córdoba, Argentina",
    "25_anisacate_cordoba": "Anisacate, Córdoba, Argentina",
}


def _find_product_near_date(cache_root, loc_id, target_date, window_days=14, min_clear=0.55):
    """Find the best cloud-free S2 product near *target_date*."""
    d_start = target_date - timedelta(days=window_days)
    d_end = target_date + timedelta(days=window_days)
    products = find_products(os.path.join(cache_root, loc_id), "sentinel_2", (d_start, d_end))

    best = None
    best_dt = None
    best_clear = -1.0
    for dt, p in products:
        for name in ("SCL.tif", "SCL_20m.tif"):
            scl = os.path.join(p, name)
            if os.path.exists(scl):
                clear = scl_clear_fraction(scl)
                if clear > best_clear:
                    best_clear = clear
                    best = p
                    best_dt = dt
                break

    if best_clear >= min_clear:
        return best, best_dt, best_clear
    return None, None, 0.0


def _read_weather(era5_dir, size=1):
    """Read mean ERA5 weather stats from era5_dir."""
    stats = {}
    for var, unit_scale in [("t2m", 1.0), ("tp", 1000.0), ("wind_speed", 1.0),
                             ("relative_humidity", 1.0)]:
        arr = read_era5_raster(era5_dir, var, (size, size))
        if arr is not None:
            stats[var] = float(arr.mean()) * unit_scale
    return stats


def main(args=None):
    parser = argparse.ArgumentParser(
        description="Generate a satellite postcard from Sentinel-2 imagery."
    )
    parser.add_argument("--loc", default="26_paravachasca_cordoba")
    parser.add_argument("--date", default=None, help="Target date YYYY-MM-DD")
    parser.add_argument("--days-back", type=int, default=30,
                        help="Search window days (used when --date omitted)")
    parser.add_argument("--preset", choices=["true_color", "false_color", "ndvi_color"],
                        default="true_color")
    parser.add_argument("--style", choices=["dark", "light", "vintage"], default="dark")
    parser.add_argument("--no-caption", action="store_true",
                        help="Skip Claude caption generation")
    parser.add_argument("--caption-style", choices=["poetic", "scientific", "whimsical"],
                        default="poetic")
    parser.add_argument("--output", default=None)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(args)

    load_dotenv()
    cfg = load_config(args.config)
    logger = get_logger("postcard")

    cache_root = cfg["paths"]["cache"]
    loc_name = LOCATION_NAMES.get(args.loc, args.loc.replace("_", " ").title())

    if args.date:
        target_date = datetime.strptime(args.date, "%Y-%m-%d")
    else:
        target_date = datetime.utcnow() - timedelta(days=1)

    logger.info(f"Searching for best S2 product near {target_date.date()}…")
    product_dir, product_date, clear = _find_product_near_date(
        cache_root, args.loc, target_date
    )

    if product_dir is None:
        logger.error("No suitable Sentinel-2 product found. Download more data.")
        sys.exit(1)

    date_str = product_date.strftime("%Y-%m-%d")
    logger.info(f"Using product from {date_str} (clear={clear:.0%})")

    # Load bands
    band_presets = {
        "true_color":  ["B04.tif", "B03.tif", "B02.tif"],
        "false_color": ["B08.tif", "B04.tif", "B03.tif"],
        "ndvi_color":  ["B08.tif", "B11.tif", "B04.tif"],
    }
    raster = read_bands(product_dir, band_presets[args.preset])
    if raster is None:
        logger.error("Could not read satellite bands.")
        sys.exit(1)

    sat_image = raster_to_frame(raster, True)

    # Weather stats
    era5_dir = find_era5_dir(product_dir, cache_root)
    weather_stats = _read_weather(era5_dir) if era5_dir else None

    # Caption
    caption = ""
    if not args.no_caption:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            sat_image.save(tmp_path)
            logger.info("Generating caption via Claude API…")
            from caption import generate_caption
            caption = generate_caption(
                tmp_path,
                location_name=loc_name,
                date_str=date_str,
                style=args.caption_style,
            )
            logger.info(f"Caption: {caption}")
        except Exception as exc:
            logger.warning(f"Caption generation failed: {exc}")
            caption = f"{loc_name} — {date_str}"
        finally:
            os.unlink(tmp_path)
    else:
        caption = f"{loc_name} — {date_str}"

    # Output path
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)
    output_path = args.output or os.path.join(
        output_dir, f"postcard_{args.loc}_{date_str}_{args.style}.png"
    )

    logger.info(f"Composing postcard → {output_path}")
    compose_postcard(
        satellite_image=sat_image,
        caption=caption,
        location_name=loc_name,
        date_str=date_str,
        weather_stats=weather_stats,
        style=args.style,
        output_path=output_path,
    )
    logger.info(f"Saved: {output_path}")


if __name__ == "__main__":
    main()
