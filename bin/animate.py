"""Generate an animated time-lapse from a sequence of satellite images.

Usage examples:

    # Sentinel-2 true-color GIF, one frame per product
    python bin/animate.py LP 20230101 20231231 --mission sentinel_2

    # Sentinel-1 animation at 2 fps, decimated to one image per week
    python bin/animate.py LP 20230101 20231231 --mission sentinel_1 --fps 2 --decimation 1w

    # Sentinel-2 false-color (NIR-Red-Green), saved as MP4
    python bin/animate.py LP 20230101 20231231 --mission sentinel_2 --bands 4,2,1 --format mp4
"""

import argparse

import json

import os

import glob

import tempfile

import numpy as np

import rasterio as rio
from rasterio.enums import Resampling as RioResampling

from datetime import datetime

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from satview.config import load_config
from satview.logging import get_logger
from satview.quality import scl_clear_fraction
from satview.utils import p_normalize
from satview.ingestors.ingestor import Ingestor
from satview.overlays import find_era5_dir, overlay_temperature, overlay_wind, auto_temp_range


# -----------------------------------------------------------------------
# Band presets per mission.  Each entry maps a readable name to a tuple of
# (band_files, is_rgb).  band_files are the TIF filenames inside the
# processed product directory; is_rgb indicates colour vs. greyscale.
# -----------------------------------------------------------------------

BAND_PRESETS = {
    "sentinel_2": {
        "true_color": (["B04.tif", "B03.tif", "B02.tif"], True),
        "false_color": (["B08.tif", "B04.tif", "B03.tif"], True),
        "ndvi_color":  (["B08.tif", "B11.tif", "B04.tif"], True),
        "default": "true_color",
    },
    "sentinel_1": {
        "vv": (["VV.tif"], False),
        "vh": (["VH.tif"], False),
        "default": "vv",
    },
}


# -----------------------------------------------------------------------
# Reading helpers
# -----------------------------------------------------------------------

def read_bands(product_dir, band_files):
    """Read the requested band TIFs from *product_dir* and stack them.

    Returns a (C, H, W) float32 array where C == len(band_files), or
    ``None`` if any band file is missing.
    """
    band_paths = []
    for bf in band_files:
        matches = glob.glob(os.path.join(product_dir, bf))
        if not matches:
            return None
        band_paths.append(matches[0])

    # All bands might not have the same resolution (e.g. 10m vs 20m).
    # Determine the target shape from the highest-resolution band.
    max_h, max_w = 0, 0
    for path in band_paths:
        with rio.open(path) as src:
            max_h = max(max_h, src.height)
            max_w = max(max_w, src.width)

    arrays = []
    for path in band_paths:
        with rio.open(path) as src:
            arr = src.read(
                1, out_shape=(max_h, max_w), resampling=RioResampling.bilinear,
            ).astype(np.float32)
            if src.nodata is not None and src.nodata != 0:
                arr[arr == src.nodata] = 0.0
        arrays.append(arr)

    return np.stack(arrays, axis=0)


def valid_data_fraction(raster):
    """Fraction of pixels where at least one band is non-zero."""
    # raster shape: (C, H, W)
    any_nonzero = np.any(raster != 0, axis=0)  # (H, W)
    total = any_nonzero.size
    return np.count_nonzero(any_nonzero) / total if total > 0 else 0.0


def compute_percentiles(raster, p=1):
    """Per-channel (pmin, pmax) arrays shaped (C, 1, 1), ignoring nodata (all-zero) pixels."""
    C = raster.shape[0]
    nodata = np.all(raster == 0, axis=0)  # (H, W)
    valid = ~nodata
    pmin = np.empty((C, 1, 1), dtype=np.float32)
    pmax = np.empty((C, 1, 1), dtype=np.float32)
    for i in range(C):
        vals = raster[i][valid]
        if vals.size == 0:
            pmin[i, 0, 0], pmax[i, 0, 0] = 0.0, 1.0
        else:
            pmin[i, 0, 0] = np.percentile(vals, p)
            pmax[i, 0, 0] = np.percentile(vals, 100 - p)
    return pmin, pmax


def raster_to_frame(raster, is_rgb, bounds=None):
    """Convert a (C, H, W) raster to an 8-bit PIL Image."""
    x = raster if raster.dtype == np.float32 else raster.astype(np.float32)
    nodata = np.all(x == 0, axis=0)  # (H, W)
    im = p_normalize(x, clip=True, bounds=bounds, nodata_mask=nodata)
    im[:, nodata] = 0.0
    im = (255.0 * im).astype(np.uint8)

    if is_rgb and im.shape[0] == 3:
        im = np.moveaxis(im, 0, -1)  # (3,H,W) → (H,W,3)
        return Image.fromarray(im)
    else:
        return Image.fromarray(im[0]).convert("RGB")


# -----------------------------------------------------------------------
# Date extraction from product directory names
# -----------------------------------------------------------------------

def extract_date(dirname):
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


def format_date(dt):
    """Format as DD-MM-YYYY."""
    return dt.strftime("%d-%m-%Y")


# -----------------------------------------------------------------------
# Text overlay
# -----------------------------------------------------------------------

@lru_cache(maxsize=8)
def _get_font(size):
    """Try to load a monospace TrueType font; fall back to default."""
    candidates = [
        # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        # macOS
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFMono-Bold.otf",
        "/Library/Fonts/Courier New Bold.ttf",
        # Windows
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/cour.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except (OSError, IOError):
                continue
    return ImageFont.load_default()


def overlay_date(image, date_str, font_scale=1.0):
    """Draw the date string in the bottom-right corner with a shadow."""
    draw = ImageDraw.Draw(image)
    w, h = image.size

    font_size = max(12, int(min(w, h) * 0.04 * font_scale))
    font = _get_font(font_size)
    bbox = draw.textbbox((0, 0), date_str, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

    margin = int(font_size * 0.5)
    x = w - tw - margin
    y = h - th - margin

    # dark shadow for readability
    for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1), (0, 0)]:
        if dx or dy:
            draw.text((x + dx, y + dy), date_str, fill="black", font=font)
    draw.text((x, y), date_str, fill="white", font=font)

    return image


# -----------------------------------------------------------------------
# Product discovery
# -----------------------------------------------------------------------

def find_products(cache_path, mission, date_range):
    """Find processed product directories and return sorted (date, path) pairs."""
    mission_cache = os.path.join(cache_path, mission)
    if not os.path.isdir(mission_cache):
        return []

    products = []
    for entry in os.listdir(mission_cache):
        full = os.path.join(mission_cache, entry)
        if not os.path.isdir(full):
            continue
        dt = extract_date(entry)
        if dt is None:
            continue
        if date_range[0] <= dt <= date_range[1]:
            products.append((dt, full))

    products.sort(key=lambda p: p[0])
    return products


# -----------------------------------------------------------------------
# Animation assembly
# -----------------------------------------------------------------------

def _filter_product(path, band_files, min_coverage, min_clear, logger):
    """Read and filter a single product. Returns raster or None."""
    raster = read_bands(path, band_files)
    if raster is None:
        logger.warning("missing bands in %s, skipping", path)
        return None

    coverage = valid_data_fraction(raster)
    if coverage < min_coverage:
        logger.warning("low coverage %.0f%% in %s, skipping",
                       coverage * 100, path)
        return None

    if min_clear > 0:
        scl_path = os.path.join(path, "SCL.tif")
        if os.path.exists(scl_path):
            clear = scl_clear_fraction(scl_path)
            if clear < min_clear:
                logger.warning("low clarity %.0f%% in %s, skipping",
                               clear * 100, path)
                return None

    return raster


def _save_frame(frame, dt, frame_dir, frame_count, logger, path,
                overlay_cfg=None, cache_path=None):
    """Save a PIL frame to disk and return (frame_path, dt)."""
    fname = os.path.join(frame_dir, f"frame_{frame_count:05d}.png")

    if overlay_cfg and cache_path:
        era5_dir = find_era5_dir(path, cache_path)
        if era5_dir:
            if overlay_cfg.get("temperature"):
                frame = overlay_temperature(
                    frame, era5_dir,
                    alpha=overlay_cfg.get("alpha", 0.4),
                    vmin=overlay_cfg.get("vmin", -10.0),
                    vmax=overlay_cfg.get("vmax", 40.0),
                    sentinel_path=path,
                )
            if overlay_cfg.get("wind"):
                frame = overlay_wind(frame, era5_dir, sentinel_path=path)

    frame = overlay_date(frame.convert("RGB"), format_date(dt))
    frame.save(fname)
    logger.info("frame %d: %s (%s)", frame_count, format_date(dt),
                os.path.basename(path))
    return fname, dt


def build_frames(products, band_files, is_rgb, logger,
                 min_coverage=0.9, min_clear=0.0, equalize=False,
                 fill_gaps=False, frame_dir=None,
                 overlay_cfg=None, cache_path=None):
    """Build frames from a sorted list of (date, path) products.

    Frames are saved as PNG files in *frame_dir* to avoid holding them all
    in memory.  Returns ``(frame_paths, dates)`` where *frame_paths* is a
    list of file paths.

    Parameters
    ----------
    min_coverage : float
        Minimum fraction of non-zero pixels required (filters half-black frames).
    min_clear : float
        Minimum SCL clear fraction required (filters cloudy frames).
        Only checked when SCL.tif exists. 0 disables the check.
    equalize : bool
        When True, compute global percentile bounds across all valid frames
        and normalize every frame with those shared bounds. This prevents
        brightness jumps between frames with different atmospheric conditions.
    fill_gaps : bool
        When True, fill nodata (all-zero) pixels bidirectionally using the
        nearest valid pixel in time. Automatically lowers the effective
        coverage threshold to 0.1 so partial frames aren't rejected.
    frame_dir : str
        Directory to write intermediate frame PNGs into.
    """
    effective_coverage = min(min_coverage, 0.1) if fill_gaps else min_coverage
    needs_prepass = equalize

    # ------------------------------------------------------------------
    # Fast single-pass (no equalize, no histogram_match, no fill_gaps)
    # ------------------------------------------------------------------
    if not needs_prepass and not fill_gaps:
        frame_paths = []
        dates = []
        for dt, path in products:
            raster = _filter_product(path, band_files, effective_coverage,
                                     min_clear, logger)
            if raster is None:
                continue
            frame = raster_to_frame(raster, is_rgb)
            del raster
            fname, _ = _save_frame(frame, dt, frame_dir,
                                   len(frame_paths) + 1, logger, path,
                                   overlay_cfg=overlay_cfg, cache_path=cache_path)
            del frame
            frame_paths.append(fname)
            dates.append(dt)
        return frame_paths, dates

    # ------------------------------------------------------------------
    # Two-pass path
    # Pass 1: filter products and collect per-frame percentile bounds.
    # ------------------------------------------------------------------
    valid_products = []
    all_pmins = []
    all_pmaxs = []

    for dt, path in products:
        raster = _filter_product(path, band_files, effective_coverage,
                                 min_clear, logger)
        if raster is None:
            continue
        pmin, pmax = compute_percentiles(raster)
        all_pmins.append(pmin)
        all_pmaxs.append(pmax)
        valid_products.append((dt, path))
        del raster

    if not valid_products:
        return [], []

    # Global percentile bounds (used when equalize=True)
    global_min = np.median(np.stack(all_pmins), axis=0).astype(np.float32)
    global_max = np.median(np.stack(all_pmaxs), axis=0).astype(np.float32)
    render_bounds = (global_min, global_max) if equalize else None

    if equalize:
        logger.info("equalization: global bounds from %d frames", len(valid_products))

    # ------------------------------------------------------------------
    # Pass 2: re-read rasters, apply optional gap-fill, then render frames.
    # ------------------------------------------------------------------
    if not fill_gaps:
        frame_paths = []
        dates = []
        for dt, path in valid_products:
            raster = read_bands(path, band_files)
            if raster is None:
                logger.warning("failed to re-read bands in %s, skipping", path)
                continue
            frame = raster_to_frame(raster, is_rgb, bounds=render_bounds)
            del raster
            fname, _ = _save_frame(frame, dt, frame_dir,
                                   len(frame_paths) + 1, logger, path,
                                   overlay_cfg=overlay_cfg, cache_path=cache_path)
            del frame
            frame_paths.append(fname)
            dates.append(dt)
        return frame_paths, dates

    # fill_gaps=True: bidirectional fill then render.
    # Rasters are spilled to temp .npy files so peak RAM is bounded to
    # O(2 rasters) regardless of how many frames are in the animation.
    npy_dir = os.path.join(frame_dir, "_rasters")
    os.makedirs(npy_dir, exist_ok=True)

    # Forward pass: fill nodata from the most-recent valid pixel.
    filled = []   # list of (dt, path, npy_file)
    good_buffer = None
    for dt, path in valid_products:
        raster = read_bands(path, band_files)
        if raster is None:
            logger.warning("failed to re-read bands in %s, skipping", path)
            continue
        nodata = np.all(raster == 0, axis=0)
        if good_buffer is None:
            good_buffer = raster.copy()
        elif good_buffer.shape == raster.shape:
            good_buffer[:, ~nodata] = raster[:, ~nodata]
            raster[:, nodata] = good_buffer[:, nodata]
        else:
            good_buffer = raster.copy()
        npy_file = os.path.join(npy_dir, f"raster_{len(filled):05d}.npy")
        np.save(npy_file, raster)
        filled.append((dt, path, npy_file))
        del raster

    # Backward pass: fill any remaining nodata from the nearest future pixel.
    back_buffer = None
    for i in range(len(filled) - 1, -1, -1):
        dt, path, npy_file = filled[i]
        raster = np.load(npy_file)
        nodata = np.all(raster == 0, axis=0)
        if back_buffer is None:
            back_buffer = raster.copy()
        elif back_buffer.shape == raster.shape:
            if np.any(nodata):
                raster[:, nodata] = back_buffer[:, nodata]
            back_buffer[:, ~nodata] = raster[:, ~nodata]
        else:
            back_buffer = raster.copy()
        np.save(npy_file, raster)
        del raster

    # Render pass.
    frame_paths = []
    dates = []
    for dt, path, npy_file in filled:
        raster = np.load(npy_file)
        frame = raster_to_frame(raster, is_rgb, bounds=render_bounds)
        del raster
        fname, _ = _save_frame(frame, dt, frame_dir,
                               len(frame_paths) + 1, logger, path,
                               overlay_cfg=overlay_cfg, cache_path=cache_path)
        del frame
        frame_paths.append(fname)
        dates.append(dt)

    return frame_paths, dates


def _conform_frame(frame, target_size, index, logger):
    """Resize *frame* to *target_size* if needed."""
    if frame.size != target_size:
        logger.warning("resizing frame %d from %s to %s",
                       index, frame.size, target_size)
        return frame.resize(target_size, Image.BILINEAR)
    return frame


def save_animation(frame_paths, output_file, fps, fmt, logger):
    """Save frames as animated GIF or MP4.

    *frame_paths* is a list of file paths to PNG frame images on disk.
    Frames are loaded one at a time to avoid holding them all in memory.
    """
    if not frame_paths:
        logger.error("no frames to save")
        return

    n_frames = len(frame_paths)
    duration_ms = int(1000 / fps)

    # Determine target size from the first frame
    first = Image.open(frame_paths[0])
    target_size = first.size

    if fmt == "gif":
        first = _conform_frame(first, target_size, 0, logger)
        first.save(
            output_file,
            save_all=True,
            append_images=_gif_frame_iter(frame_paths[1:], target_size, logger),
            duration=duration_ms,
            loop=0,
            optimize=False,
        )
        first.close()
    elif fmt == "mp4":
        first.close()
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import matplotlib.animation as animation
        except ImportError:
            logger.error("matplotlib is required for MP4 output")
            return

        fig, ax = plt.subplots()
        fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
        ax.axis("off")

        img0 = Image.open(frame_paths[0])
        img0 = _conform_frame(img0, target_size, 0, logger)
        im_display = ax.imshow(np.array(img0))
        img0.close()

        def update(i):
            img = Image.open(frame_paths[i])
            img = _conform_frame(img, target_size, i, logger)
            im_display.set_data(np.array(img))
            img.close()
            return [im_display]

        anim = animation.FuncAnimation(
            fig, update, frames=n_frames, interval=duration_ms, blit=True,
        )
        try:
            anim.save(output_file, writer="ffmpeg", fps=fps)
        except (FileNotFoundError, RuntimeError, ValueError) as e:
            logger.error("ffmpeg not found, cannot save MP4: %s", e)
            gif_fallback = output_file.rsplit(".", 1)[0] + ".gif"
            logger.info("falling back to GIF: %s", gif_fallback)
            save_animation(frame_paths, gif_fallback, fps, "gif", logger)
            return
        plt.close(fig)
    else:
        raise ValueError(f"unsupported format: {fmt}")

    logger.info("%s saved (%d frames, %d fps)", output_file, n_frames, fps)


def _gif_frame_iter(paths, target_size, logger):
    """Yield PIL Images one at a time for GIF append (lazy, O(1) memory)."""
    for i, p in enumerate(paths, start=1):
        img = Image.open(p)
        img = _conform_frame(img, target_size, i, logger)
        yield img
        img.close()


# -----------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------

def resolve_bands(mission, bands_arg, preset_arg):
    """Determine (band_files, is_rgb) from CLI arguments."""
    presets = BAND_PRESETS.get(mission)
    if presets is None:
        raise ValueError(f"unknown mission: {mission}")

    # Explicit band indices (e.g. --bands 2,1,0)
    if bands_arg:
        band_names = [b.strip() for b in bands_arg.split(",")]
        # Convert to filenames: accept "B04", "VV", "B04.tif", or index
        files = []
        for b in band_names:
            if b.endswith(".tif"):
                files.append(b)
            else:
                files.append(b + ".tif")
        is_rgb = len(files) == 3
        return files, is_rgb

    # Named preset
    name = preset_arg or presets["default"]
    if name not in presets:
        available = [k for k in presets if k != "default"]
        raise ValueError(
            f"unknown preset '{name}' for {mission}. Available: {available}"
        )
    return presets[name]


def _parse_date(s, label):
    """Parse and validate a YYYYMMDD date string."""
    try:
        return datetime.strptime(s, "%Y%m%d")
    except ValueError:
        raise SystemExit(f"invalid {label} date '{s}': expected YYYYMMDD format")


def main(args):
    logger = get_logger("animate")

    cfg = load_config(getattr(args, "config", None))

    # load manifest early; use it to fill any unspecified args
    manifest_data = None
    if args.manifest:
        with open(args.manifest) as fh:
            manifest_data = json.load(fh)
        args.date_start = args.date_start or manifest_data["date_start"]
        args.date_end   = args.date_end   or manifest_data["date_end"]
        args.mission    = args.mission    or manifest_data["mission"]
    else:
        if not (args.loc_id and args.date_start and args.date_end):
            raise SystemExit(
                "loc_id, date_start, and date_end are required when --manifest is not given"
            )
        args.mission = args.mission or "sentinel_2"

    # validate dates
    d_start = _parse_date(args.date_start, "start")
    d_end = _parse_date(args.date_end, "end")
    if d_start > d_end:
        raise SystemExit(
            f"start date {args.date_start} is after end date {args.date_end}"
        )

    # resolve location
    if manifest_data is not None:
        location = manifest_data["location"]
    else:
        loc_files = glob.glob(
            os.path.join(cfg["paths"]["locations"], args.loc_id + "_*.geojson")
        )
        if not loc_files:
            exact = os.path.join(cfg["paths"]["locations"], args.loc_id + ".geojson")
            if os.path.exists(exact):
                loc_files = [exact]
        if len(loc_files) != 1:
            raise RuntimeError(
                f"'{args.loc_id}' matched {len(loc_files)} location(s), expected 1"
            )
        location = os.path.splitext(os.path.basename(loc_files[0]))[0]

    cache_path = os.path.join(cfg["paths"]["cache"], location)
    date_range = (d_start, d_end)

    # find products
    if manifest_data is not None:
        products = []
        for path in manifest_data["products"]:
            dt = extract_date(path)
            if dt is not None and date_range[0] <= dt <= date_range[1]:
                products.append((dt, path))
        products.sort(key=lambda p: p[0])
        logger.info(
            "%d %s products loaded from manifest %s",
            len(products), args.mission, args.manifest,
        )
    else:
        products = find_products(cache_path, args.mission, date_range)
        logger.info(
            "%d %s products found for %s in %s–%s",
            len(products), args.mission, location,
            args.date_start, args.date_end,
        )

        # apply temporal decimation
        if args.decimation:
            interval = Ingestor.parse_decimation(args.decimation)
            dates = [dt for dt, _ in products]
            paths = [p for _, p in products]
            selected_paths = Ingestor.decimate_by_date(paths, dates, interval)
            selected_set = set(selected_paths)
            before = len(products)
            products = [(dt, p) for dt, p in products if p in selected_set]
            logger.info("decimation (%s): %d → %d products", args.decimation, before, len(products))

    if not products:
        logger.warning("no products found, nothing to animate")
        return

    # resolve bands
    band_files, is_rgb = resolve_bands(args.mission, args.bands, args.preset)
    logger.info("bands: %s (%s)", band_files, "RGB" if is_rgb else "grayscale")

    # output path
    fmt = args.format
    if args.output:
        output_file = args.output
    else:
        output_dir = os.path.join(
            cfg["paths"]["cache"], location,
            f"{args.date_start}_{args.date_end}",
        )
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(
            output_dir, f"{args.mission}_timelapse.{fmt}"
        )

    # composite mode: produce a single median image from all valid frames
    if getattr(args, "composite", False):
        rasters = []
        for dt, path in products:
            raster = _filter_product(
                path, band_files,
                args.min_coverage,
                args.min_clear,
                logger,
            )
            if raster is not None:
                rasters.append(raster)

        if not rasters:
            logger.error("no valid frames for composite")
            return

        stack = np.stack(rasters, axis=0)  # (N, C, H, W)
        composite_arr = np.median(stack, axis=0).astype(np.float32)  # (C, H, W)
        frame = raster_to_frame(composite_arr, is_rgb)
        composite_path = output_file.rsplit(".", 1)[0] + "_composite.png"
        frame.save(composite_path)
        logger.info(
            "composite saved: %s (%d frames merged)", composite_path, len(rasters)
        )
        return

    # build overlay configuration
    overlay_cfg = None
    want_temp = getattr(args, "overlay_temperature", False)
    want_wind = getattr(args, "overlay_wind", False)
    if want_temp or want_wind:
        vmin, vmax = -10.0, 40.0
        temp_range_arg = getattr(args, "overlay_temp_range", None)
        if temp_range_arg:
            try:
                parts = temp_range_arg.split(",")
                vmin, vmax = float(parts[0]), float(parts[1])
            except (ValueError, IndexError):
                raise SystemExit(
                    f"invalid --overlay-temp-range '{temp_range_arg}': expected 'MIN,MAX'"
                )
        elif want_temp:
            vmin, vmax = auto_temp_range(products, cache_path)
            logger.info("auto temperature range: %.0f°C – %.0f°C", vmin, vmax)

        overlay_cfg = {
            "temperature": want_temp,
            "wind": want_wind,
            "alpha": getattr(args, "overlay_alpha", 0.4),
            "vmin": vmin,
            "vmax": vmax,
        }

    # build frames into a temp directory (auto-cleaned after animation is saved)
    with tempfile.TemporaryDirectory(prefix="satview_frames_") as frame_dir:
        frame_paths, dates = build_frames(
            products, band_files, is_rgb, logger,
            min_coverage=args.min_coverage,
            min_clear=args.min_clear,
            equalize=args.equalize,
            fill_gaps=args.fill_gaps,
            frame_dir=frame_dir,
            overlay_cfg=overlay_cfg,
            cache_path=cache_path,
        )

        if not frame_paths:
            logger.error("no valid frames could be generated")
            return

        save_animation(frame_paths, output_file, args.fps, fmt, logger)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a time-lapse animation from satellite imagery.",
        add_help=True,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "loc_id", nargs="?",
        help="location ID (first chars of the .geojson file in resources/locations/); "
             "not required when --manifest is given",
    )
    parser.add_argument("date_start", nargs="?", help="start date (YYYYMMDD); not required when --manifest is given")
    parser.add_argument("date_end", nargs="?", help="end date (YYYYMMDD); not required when --manifest is given")
    parser.add_argument(
        "--mission",
        help="satellite mission (default: from --manifest, or sentinel_2)",
        choices=["sentinel_1", "sentinel_2"],
        default=None,
    )
    parser.add_argument(
        "--preset",
        help="band preset name (e.g. true_color, false_color, vv, hh)",
    )
    parser.add_argument(
        "--bands",
        help="explicit band names, comma-separated (e.g. 'B04,B03,B02' or 'VV')",
    )
    parser.add_argument(
        "--decimation",
        help="temporal decimation (e.g. '7d', '2w', '1m')",
    )
    parser.add_argument(
        "--fps",
        help="frames per second",
        type=float,
        default=1.0,
    )
    parser.add_argument(
        "--format",
        help="output format",
        choices=["gif", "mp4"],
        default="gif",
    )
    parser.add_argument(
        "-o", "--output",
        help="output file path (default: auto-generated in cache dir)",
    )
    parser.add_argument(
        "--min-coverage",
        help="minimum fraction of non-zero pixels (filters half-black frames)",
        type=float,
        default=0.9,
    )
    parser.add_argument(
        "--min-clear",
        help="minimum SCL clear fraction; 0 disables (filters cloudy frames)",
        type=float,
        default=0.80,
    )
    parser.add_argument(
        "--equalize",
        action="store_true", default=False,
        help="enable cross-frame color equalization",
    )
    parser.add_argument(
        "--fill-gaps",
        action="store_true", default=False,
        dest="fill_gaps",
        help="fill nodata pixels using the nearest valid pixel in time (bidirectional)",
    )
    parser.add_argument(
        "--composite",
        action="store_true", default=False,
        help="produce a single median composite image instead of an animation",
    )
    parser.add_argument(
        "--manifest",
        help="path to manifest JSON written by download.py; "
             "uses exactly the products from that download run instead of re-discovering",
    )
    parser.add_argument(
        "--config",
        help="path to config.json (default: env SATVIEW_CONFIG or ./config.json)",
    )
    parser.add_argument(
        "--overlay-temperature",
        action="store_true", default=False,
        dest="overlay_temperature",
        help="overlay ERA5-Land temperature heatmap on each frame",
    )
    parser.add_argument(
        "--overlay-wind",
        action="store_true", default=False,
        dest="overlay_wind",
        help="overlay ERA5-Land wind direction arrows on each frame",
    )
    parser.add_argument(
        "--overlay-alpha",
        type=float, default=0.4,
        dest="overlay_alpha",
        metavar="ALPHA",
        help="temperature heatmap opacity 0-1 (default: 0.4)",
    )
    parser.add_argument(
        "--overlay-temp-range",
        default=None,
        dest="overlay_temp_range",
        metavar="MIN,MAX",
        help="temperature colormap range in °C, e.g. '-10,40' (default: auto from data)",
    )
    args = parser.parse_args()
    main(args)
