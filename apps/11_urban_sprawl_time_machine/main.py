#!/usr/bin/env python3
"""Urban Sprawl Time Machine — main entry point.

Creates a 40-year land-cover timelapse:
  - 1984–2014: Landsat (30m, from Google Earth Engine)
  - 2015+:     Sentinel-2 (10m, from satview cache)

Usage
-----
    # Initialize GEE and authenticate (once)
    python main.py --init-gee

    # Download Landsat composites for 1984-2014
    python main.py --download-landsat --years 1990 1995 2000 2005 2010

    # Build timelapse from cached data
    python main.py --timelapse

    python main.py --help
"""

import argparse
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
from animate import find_products, extract_date, read_bands, raster_to_frame, save_animation

LANDSAT_DIR = os.path.join(os.path.dirname(__file__), "landsat_composites")

# Paravachasca + Anisacate AOI GeoJSON
AOI_GEOJSON = {
    "type": "Polygon",
    "coordinates": [[
        [-64.633, -31.895],
        [-64.197, -31.895],
        [-64.197, -31.505],
        [-64.633, -31.505],
        [-64.633, -31.895],
    ]],
}


def init_gee():
    """Initialize and authenticate Google Earth Engine."""
    try:
        import ee
    except ImportError:
        print("Install earthengine-api: pip install earthengine-api>=0.1.370")
        sys.exit(1)
    print("Authenticating with Google Earth Engine…")
    ee.Authenticate()
    ee.Initialize()
    print("GEE initialized successfully.")


def download_landsat(years, logger):
    """Download Landsat annual composites for specified years."""
    from landsat_gee import download_annual_composite
    os.makedirs(LANDSAT_DIR, exist_ok=True)

    try:
        import ee
        ee.Initialize()
    except Exception as exc:
        logger.error(f"GEE not initialized: {exc}. Run --init-gee first.")
        return

    for year in years:
        out_path = os.path.join(LANDSAT_DIR, f"landsat_{year}.tif")
        if os.path.exists(out_path):
            logger.info(f"Skipping {year} (already downloaded)")
            continue
        logger.info(f"Downloading Landsat composite for {year}…")
        try:
            download_annual_composite(year, AOI_GEOJSON, out_path, scale=10)
        except Exception as exc:
            logger.warning(f"  Failed: {exc}")


def build_timelapse(cfg, loc_id, fps=2, output="sprawl_timelapse.gif"):
    """Build a cross-sensor timelapse: Landsat → Sentinel-2."""
    import tempfile
    import glob
    import numpy as np
    from PIL import Image

    logger = get_logger("sprawl")
    cache_root = cfg["paths"]["cache"]
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)

    frame_paths = []
    with tempfile.TemporaryDirectory() as tmpdir:
        # --- Landsat frames (1984–2014) ---
        landsat_files = sorted(glob.glob(os.path.join(LANDSAT_DIR, "landsat_*.tif")))
        for lf in landsat_files:
            year = int(os.path.basename(lf).split("_")[1].split(".")[0])
            import rasterio as rio
            with rio.open(lf) as src:
                r = src.read([1, 2, 3]).astype(np.float32)  # Red, Green, Blue
            img = raster_to_frame(r, True)
            from PIL import ImageDraw, ImageFont
            draw = ImageDraw.Draw(img)
            draw.text((10, 10), str(year), fill=(255, 255, 255))
            frame_path = os.path.join(tmpdir, f"frame_{year:04d}.png")
            img.save(frame_path)
            frame_paths.append(frame_path)

        # --- Sentinel-2 frames (2015+) ---
        products = find_products(cache_root, "sentinel_2",
                                  (datetime(2015, 1, 1), datetime.utcnow()))
        # One frame per year (most cloud-free)
        from satview.quality import scl_clear_fraction
        by_year = {}
        for p in products:
            dt = extract_date(p)
            if dt is None:
                continue
            for name in ("SCL.tif", "SCL_20m.tif"):
                scl = os.path.join(p, name)
                if os.path.exists(scl):
                    clear = scl_clear_fraction(scl)
                    if by_year.get(dt.year, (None, -1))[1] < clear:
                        by_year[dt.year] = (p, clear)
                    break

        for year in sorted(by_year):
            product_dir, _ = by_year[year]
            raster = read_bands(product_dir, ["B04.tif", "B03.tif", "B02.tif"])
            if raster is None:
                continue
            img = raster_to_frame(raster, True)
            from PIL import ImageDraw
            draw = ImageDraw.Draw(img)
            draw.text((10, 10), str(year), fill=(255, 255, 255))
            frame_path = os.path.join(tmpdir, f"frame_s2_{year:04d}.png")
            img.save(frame_path)
            frame_paths.append(frame_path)

        if not frame_paths:
            logger.error("No frames generated. Download Landsat composites first.")
            return

        out_path = os.path.join(output_dir, output)
        logger.info(f"Building timelapse from {len(frame_paths)} frames → {out_path}")
        save_animation(frame_paths, out_path, fps=fps, fmt="gif", logger=logger)
        logger.info(f"Saved: {out_path}")


def main(args=None):
    parser = argparse.ArgumentParser(
        description="Build a 40-year urban sprawl timelapse using Landsat + Sentinel-2."
    )
    parser.add_argument("--init-gee", action="store_true", help="Authenticate Google Earth Engine")
    parser.add_argument("--download-landsat", action="store_true")
    parser.add_argument("--years", nargs="+", type=int,
                        default=list(range(1984, 2015, 5)),
                        help="Landsat years to download (default: every 5th year)")
    parser.add_argument("--timelapse", action="store_true")
    parser.add_argument("--fps", type=int, default=2)
    parser.add_argument("--loc", default="26_paravachasca_cordoba")
    parser.add_argument("--output", default="sprawl_timelapse.gif")
    parser.add_argument("--config", default=None)
    args = parser.parse_args(args)

    if args.init_gee:
        init_gee()
        return

    load_dotenv()
    logger = get_logger("sprawl")

    if args.download_landsat:
        download_landsat(args.years, logger)

    if args.timelapse:
        cfg = load_config(args.config)
        build_timelapse(cfg, args.loc, fps=args.fps, output=args.output)

    if not any([args.init_gee, args.download_landsat, args.timelapse]):
        parser.print_help()


if __name__ == "__main__":
    main()
