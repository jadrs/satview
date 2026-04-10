#!/usr/bin/env python3
"""Historical Aerial Photo Animator — main entry point.

Assembles an 80-year landscape transformation timelapse by combining:
  - IGN georeferenced aerial photos (1940s–1980s)
  - Landsat annual composites (1984–2014, via Google Earth Engine)
  - Sentinel-2 best annual scenes (2015–present)

Usage
-----
    python main.py --list-sources                        # show available frames
    python main.py --render-aerials                      # convert aerial TIFFs → sepia PNGs
    python main.py --render-landsat                      # convert Landsat dirs → PNGs
    python main.py --render-sentinel                     # convert S2 products → PNGs
    python main.py --assemble                            # build final timelapse
    python main.py --assemble --equalize --fps 2         # with shared brightness
    python main.py --assess  PATH_TO_TIFF                # QA a georeferenced aerial
    python main.py --help
"""

import argparse
import json
import os
import sys
from datetime import datetime, date

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger

from cross_sensor import (
    aerial_to_frame,
    landsat_to_frame,
    sentinel2_to_frame,
    equalize_frames,
)
from georef import assess_georef_quality

# ---------------------------------------------------------------------------
# Directories
# ---------------------------------------------------------------------------
APP_DIR = os.path.dirname(__file__)
FRAMES_DIR = os.path.join(APP_DIR, "output", "frames")
EQUALIZED_DIR = os.path.join(APP_DIR, "output", "frames_eq")
OUTPUT_DIR = os.path.join(APP_DIR, "output")

# Aerial photos live here (gitignored large TIFFs; .points files are committed)
AERIALS_DIR = os.path.join(APP_DIR, "resources", "aerial_photos")

# Paravachasca AOI (same BBOX as all other apps)
BBOX = [-64.633, -31.895, -64.197, -31.505]


# ---------------------------------------------------------------------------
# Source discovery
# ---------------------------------------------------------------------------

def discover_sources(cfg: dict) -> list:
    """Build an ordered list of frame source descriptors.

    Each descriptor is a dict:
        ``{"year": int, "label": str, "type": "aerial"|"landsat"|"sentinel2",
           "path": str}``

    Sources are sorted by year. Missing paths are omitted with a warning.
    """
    logger = get_logger("timelapse")
    sources = []

    # --- Aerial photos --------------------------------------------------
    if os.path.isdir(AERIALS_DIR):
        for root, _dirs, files in os.walk(AERIALS_DIR):
            for f in files:
                if f.endswith("_georef.tif") or (f.endswith(".tif") and "raw" not in f):
                    year = _extract_year_from_filename(f)
                    if year:
                        sources.append({
                            "year": year,
                            "label": str(year),
                            "type": "aerial",
                            "path": os.path.join(root, f),
                        })

    # --- Landsat (expect pre-rendered annual dirs in cache) ---------------
    cache_root = cfg.get("paths", {}).get("cache", "")
    landsat_dir = os.path.join(cache_root, "landsat")
    if os.path.isdir(landsat_dir):
        for entry in sorted(os.listdir(landsat_dir)):
            year = _extract_year_from_filename(entry)
            if year and 1984 <= year <= 2014:
                path = os.path.join(landsat_dir, entry)
                if os.path.isdir(path):
                    sources.append({
                        "year": year,
                        "label": str(year),
                        "type": "landsat",
                        "path": path,
                    })

    # --- Sentinel-2 (find best annual product) ---------------------------
    try:
        from animate import find_products, extract_date
        from satview.quality import scl_clear_fraction

        s2_products = []
        for loc in os.listdir(cache_root):
            if os.path.isdir(os.path.join(cache_root, loc, "sentinel_2")):
                s2_products.extend(find_products(os.path.join(cache_root, loc), "sentinel_2",
                                                  (datetime(2015, 1, 1), datetime.utcnow())))
        # Group by year, keep clearest product
        best_per_year: dict[int, tuple[float, str]] = {}
        for dt, p in s2_products:
            if dt is None:
                continue
            year = dt.year
            clear = 0.0
            for scl_name in ("SCL.tif", "SCL_20m.tif"):
                scl_path = os.path.join(p, scl_name)
                if os.path.exists(scl_path):
                    clear = scl_clear_fraction(scl_path)
                    break
            if year not in best_per_year or clear > best_per_year[year][0]:
                best_per_year[year] = (clear, p)

        for year in sorted(best_per_year):
            _, path = best_per_year[year]
            sources.append({
                "year": year,
                "label": str(year),
                "type": "sentinel2",
                "path": path,
            })
    except Exception as exc:
        logger.warning(f"Could not discover Sentinel-2 products: {exc}")

    sources.sort(key=lambda x: x["year"])
    logger.info(f"Discovered {len(sources)} frame sources")
    return sources


def _extract_year_from_filename(name: str) -> int | None:
    """Extract a 4-digit year from a filename string."""
    import re
    m = re.search(r"\b(19[4-9]\d|20[0-2]\d)\b", name)
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------------------
# Per-source rendering
# ---------------------------------------------------------------------------

def render_aerials(sources: list) -> list:
    """Convert aerial TIF sources to sepia PNG frames."""
    logger = get_logger("timelapse")
    os.makedirs(FRAMES_DIR, exist_ok=True)
    rendered = []
    for src in sources:
        if src["type"] != "aerial":
            continue
        out = os.path.join(FRAMES_DIR, f"frame_{src['year']:04d}_aerial.png")
        try:
            aerial_to_frame(src["path"], out)
            src["frame_path"] = out
            rendered.append(out)
            logger.info(f"Rendered aerial {src['year']} → {out}")
        except Exception as exc:
            logger.error(f"Failed to render aerial {src['year']}: {exc}")
    return rendered


def render_landsat(sources: list) -> list:
    """Convert Landsat product directories to PNG frames."""
    logger = get_logger("timelapse")
    os.makedirs(FRAMES_DIR, exist_ok=True)
    rendered = []
    for src in sources:
        if src["type"] != "landsat":
            continue
        year = src["year"]
        sensor = "OLI" if year >= 2013 else "TM"
        out = os.path.join(FRAMES_DIR, f"frame_{year:04d}_landsat.png")
        try:
            landsat_to_frame(src["path"], out, sensor_family=sensor)
            src["frame_path"] = out
            rendered.append(out)
            logger.info(f"Rendered Landsat {year} ({sensor}) → {out}")
        except Exception as exc:
            logger.error(f"Failed to render Landsat {year}: {exc}")
    return rendered


def render_sentinel(sources: list) -> list:
    """Convert Sentinel-2 product directories to PNG frames."""
    logger = get_logger("timelapse")
    os.makedirs(FRAMES_DIR, exist_ok=True)
    rendered = []
    for src in sources:
        if src["type"] != "sentinel2":
            continue
        out = os.path.join(FRAMES_DIR, f"frame_{src['year']:04d}_s2.png")
        try:
            sentinel2_to_frame(src["path"], out)
            src["frame_path"] = out
            rendered.append(out)
            logger.info(f"Rendered Sentinel-2 {src['year']} → {out}")
        except Exception as exc:
            logger.error(f"Failed to render S2 {src['year']}: {exc}")
    return rendered


# ---------------------------------------------------------------------------
# Timelapse assembly
# ---------------------------------------------------------------------------

def add_year_label(frame_path: str, label: str, output_path: str = None) -> str:
    """Overlay a year label in the bottom-left corner of a frame."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.open(frame_path).convert("RGB")
    draw = ImageDraw.Draw(img)
    font_size = max(24, img.height // 20)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", font_size)
    except Exception:
        font = ImageFont.load_default()

    x, y = 20, img.height - font_size - 20
    draw.text((x + 2, y + 2), label, fill=(0, 0, 0, 180), font=font)
    draw.text((x, y), label, fill=(255, 255, 255, 230), font=font)

    out = output_path or frame_path
    img.save(out)
    return out


def assemble_timelapse(
    sources: list,
    fps: float = 2.0,
    equalize: bool = False,
    fmt: str = "mp4",
) -> str:
    """Assemble all rendered frames into a timelapse video or GIF.

    Parameters
    ----------
    sources:
        Source descriptors (must have ``frame_path`` key set by render_*).
    fps:
        Frames per second (default 2 → 0.5s per frame).
    equalize:
        Re-normalize brightness across all frames before encoding.
    fmt:
        ``"mp4"`` or ``"gif"``.

    Returns
    -------
    Path to the output animation file.
    """
    logger = get_logger("timelapse")

    # Collect frames with paths
    frame_entries = [(s["year"], s["label"], s["frame_path"])
                     for s in sources if s.get("frame_path")]
    frame_entries.sort(key=lambda x: x[0])

    if not frame_entries:
        logger.error("No rendered frames found. Run --render-* modes first.")
        return ""

    frame_paths = [fp for _, _, fp in frame_entries]

    if equalize:
        logger.info("Equalizing frame brightness across all sensors…")
        frame_paths = equalize_frames(frame_paths, EQUALIZED_DIR)

    # Add year labels
    labeled_paths = []
    for (year, label, _), fp in zip(frame_entries, frame_paths):
        labeled = os.path.join(OUTPUT_DIR, f"labeled_{year:04d}.png")
        labeled_paths.append(add_year_label(fp, label, labeled))

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    try:
        from animate import save_animation
        out = os.path.join(OUTPUT_DIR, f"timelapse_1950_2024.{fmt}")
        save_animation(labeled_paths, out, fps=fps, fmt=fmt)
        logger.info(f"Animation saved: {out}")
        return out
    except Exception as exc:
        logger.error(f"save_animation failed: {exc}. Saving frame list instead.")
        manifest = os.path.join(OUTPUT_DIR, "frame_manifest.json")
        with open(manifest, "w") as fh:
            json.dump([{"path": p, "year": y, "label": l}
                       for p, (y, l, _) in zip(labeled_paths, frame_entries)], fh, indent=2)
        logger.info(f"Frame manifest saved: {manifest}")
        return manifest


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(args=None):
    parser = argparse.ArgumentParser(description="Historical Aerial Photo Animator")
    parser.add_argument("--list-sources", action="store_true",
                        help="List all discovered frame sources")
    parser.add_argument("--render-aerials", action="store_true",
                        help="Convert georeferenced aerial TIFFs to sepia PNGs")
    parser.add_argument("--render-landsat", action="store_true",
                        help="Convert Landsat product dirs to PNG frames")
    parser.add_argument("--render-sentinel", action="store_true",
                        help="Convert Sentinel-2 products to PNG frames")
    parser.add_argument("--assemble", action="store_true",
                        help="Assemble all rendered frames into a timelapse")
    parser.add_argument("--equalize", action="store_true",
                        help="Equalize brightness across all frames (use with --assemble)")
    parser.add_argument("--fps", type=float, default=2.0,
                        help="Frames per second (default: 2)")
    parser.add_argument("--fmt", choices=["mp4", "gif"], default="mp4",
                        help="Output format (default: mp4)")
    parser.add_argument("--assess", metavar="TIF_PATH",
                        help="Quality-assess a georeferenced aerial GeoTIFF")
    parser.add_argument("--config", default=None)
    args = parser.parse_args(args)

    load_dotenv()
    cfg = load_config(args.config)
    logger = get_logger("timelapse")

    if args.assess:
        result = assess_georef_quality(args.assess)
        for k, v in result.items():
            print(f"  {k}: {v}")
        return

    sources = discover_sources(cfg)

    if args.list_sources:
        print(f"{'Year':<6} {'Type':<12} {'Path'}")
        print("-" * 70)
        for s in sources:
            print(f"{s['year']:<6} {s['type']:<12} {s['path']}")
        return

    if args.render_aerials:
        render_aerials(sources)

    if args.render_landsat:
        render_landsat(sources)

    if args.render_sentinel:
        render_sentinel(sources)

    if args.assemble:
        # Reload frame_path from already-rendered files
        for s in sources:
            patterns = {
                "aerial": f"frame_{s['year']:04d}_aerial.png",
                "landsat": f"frame_{s['year']:04d}_landsat.png",
                "sentinel2": f"frame_{s['year']:04d}_s2.png",
            }
            candidate = os.path.join(FRAMES_DIR, patterns[s["type"]])
            if os.path.exists(candidate):
                s["frame_path"] = candidate

        out = assemble_timelapse(sources, fps=args.fps, equalize=args.equalize, fmt=args.fmt)
        if out:
            logger.info(f"Done: {out}")

    if not any([args.list_sources, args.render_aerials, args.render_landsat,
                args.render_sentinel, args.assemble, args.assess]):
        parser.print_help()


if __name__ == "__main__":
    main()
