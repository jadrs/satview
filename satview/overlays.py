"""Weather overlay rendering for animation frames.

Provides temperature heatmap and wind direction arrow overlays using ERA5-Land
data aligned with Sentinel acquisition dates.
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import rasterio as rio
from rasterio.enums import Resampling as RioResampling
from rasterio.transform import from_bounds as _transform_from_bounds
from rasterio.warp import reproject as _warp_reproject


def _load_font(size):
    """Try to load a monospace TrueType font; fall back to PIL default."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFMono-Bold.otf",
        "/Library/Fonts/Courier New Bold.ttf",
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


# -----------------------------------------------------------------------
# Temperature colormap LUT (blue → white → red), built once at import time
# -----------------------------------------------------------------------

def _build_temperature_lut():
    """Build a (256, 3) uint8 LUT from anchor colors via linear interpolation."""
    anchors = [
        (0.00, (0,   0,   180)),
        (0.25, (100, 160, 255)),
        (0.50, (240, 240, 240)),
        (0.75, (255, 160,  80)),
        (1.00, (180,   0,   0)),
    ]
    lut = np.zeros((256, 3), dtype=np.float32)
    for i in range(256):
        t = i / 255.0
        # find the two bracketing anchors
        for j in range(len(anchors) - 1):
            t0, c0 = anchors[j]
            t1, c1 = anchors[j + 1]
            if t <= t1:
                frac = (t - t0) / (t1 - t0)
                lut[i] = [
                    c0[k] + frac * (c1[k] - c0[k]) for k in range(3)
                ]
                break
    return lut.astype(np.uint8)


_TEMP_LUT = _build_temperature_lut()


# -----------------------------------------------------------------------
# ERA5 directory resolution
# -----------------------------------------------------------------------

def find_era5_dir(sentinel_product_path, cache_path):
    """Return the ERA5-Land directory matching a Sentinel product date, or None.

    Parameters
    ----------
    sentinel_product_path : str
        Path to a Sentinel product directory whose name encodes YYYYMMDD.
    cache_path : str
        Root cache directory (same one used by animate.py).

    Returns
    -------
    str or None
        Full path to ``{cache_path}/era5_land/ERA5L_{YYYYMMDD}/`` if it
        exists, else ``None``.
    """
    dirname = os.path.basename(sentinel_product_path)
    parts = dirname.split("_")
    date_str = None
    for part in reversed(parts):
        cleaned = part[:8]
        if len(cleaned) == 8 and cleaned.isdigit():
            date_str = cleaned
            break
    if date_str is None:
        return None

    era5_path = os.path.join(cache_path, "era5_land", f"ERA5L_{date_str}")
    return era5_path if os.path.isdir(era5_path) else None


# -----------------------------------------------------------------------
# Raster reading
# -----------------------------------------------------------------------

def _find_reference_tif(sentinel_path):
    """Return a band TIF path from a Sentinel product directory, or None."""
    if sentinel_path is None or not os.path.isdir(sentinel_path):
        return None
    for fname in os.listdir(sentinel_path):
        if fname.endswith(".tif"):
            return os.path.join(sentinel_path, fname)
    return None


def _compute_warp_target(sentinel_path, w, h):
    """Return ``(dst_crs, dst_transform)`` for warping ERA5 to the Sentinel
    image extent, or ``None`` if no reference TIF can be found."""
    ref_tif = _find_reference_tif(sentinel_path)
    if ref_tif is None:
        return None
    with rio.open(ref_tif) as ref:
        dst_transform = _transform_from_bounds(
            ref.bounds.left, ref.bounds.bottom,
            ref.bounds.right, ref.bounds.top,
            w, h,
        )
        return ref.crs, dst_transform


def read_era5_raster(era5_dir, variable, target_size, sentinel_path=None, warp_target=None):
    """Read an ERA5-Land TIF resampled to *target_size*.

    When *sentinel_path* is provided the ERA5 data is reprojected to the exact
    spatial extent of the Sentinel product, so that the overlay aligns with the
    image regardless of the ERA5 TIF's download bounding box.  Without it the
    function falls back to a blind resize (only correct when the extents match).

    Parameters
    ----------
    era5_dir : str
        Directory containing ERA5 TIF files.
    variable : str
        Variable name without extension (e.g. ``"t2m"``).
    target_size : tuple[int, int]
        ``(width, height)`` of the target output array.
    sentinel_path : str or None
        Path to the Sentinel product directory used to derive spatial bounds.
        Ignored when *warp_target* is given.
    warp_target : tuple or None
        Pre-computed ``(dst_crs, dst_transform)`` from ``_compute_warp_target``.
        Pass this when calling for multiple variables with the same sentinel_path
        to avoid repeated directory scans and file opens.

    Returns
    -------
    numpy.ndarray or None
        ``(H, W)`` float32 array, or ``None`` if the file is missing.
    """
    tif_path = os.path.join(era5_dir, f"{variable}.tif")
    if not os.path.exists(tif_path):
        return None

    w, h = target_size

    if warp_target is None and sentinel_path is not None:
        warp_target = _compute_warp_target(sentinel_path, w, h)

    if warp_target is not None:
        dst_crs, dst_transform = warp_target
        dst_arr = np.empty((h, w), dtype=np.float32)
        with rio.open(tif_path) as src:
            _warp_reproject(
                source=rio.band(src, 1),
                destination=dst_arr,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=dst_transform,
                dst_crs=dst_crs,
                resampling=RioResampling.bilinear,
            )
            nodata = src.nodata
        if nodata is not None:
            dst_arr[dst_arr == nodata] = np.nan
        return dst_arr

    # Fallback: blind resize (correct only if ERA5 TIF covers the same extent)
    with rio.open(tif_path) as src:
        arr = src.read(
            1,
            out_shape=(h, w),
            resampling=RioResampling.bilinear,
        ).astype(np.float32)
        if src.nodata is not None:
            arr[arr == src.nodata] = np.nan
    return arr


# -----------------------------------------------------------------------
# Temperature heatmap overlay
# -----------------------------------------------------------------------

def overlay_temperature(image, era5_dir, alpha=0.4, vmin=-10.0, vmax=40.0, sentinel_path=None):
    """Composite a semi-transparent temperature heatmap onto *image*.

    Parameters
    ----------
    image : PIL.Image.Image
        Base RGB image (will be converted to RGBA internally).
    era5_dir : str
        Directory containing ``t2m.tif``.
    alpha : float
        Opacity of the heatmap layer (0 = invisible, 1 = opaque).
    vmin, vmax : float
        Temperature range in °C for colormap normalisation.

    Returns
    -------
    PIL.Image.Image
        Composited RGBA image.
    """
    w, h = image.size
    warp_target = _compute_warp_target(sentinel_path, w, h)
    t2m = read_era5_raster(era5_dir, "t2m", (w, h), warp_target=warp_target)
    if t2m is None:
        return image

    # Normalize to [0, 1] and map through LUT
    normed = np.clip((t2m - vmin) / (vmax - vmin), 0.0, 1.0)
    nodata_mask = np.isnan(normed)
    normed = np.where(nodata_mask, 0.0, normed)

    lut_indices = (normed * 255).astype(np.uint8)
    rgb_overlay = _TEMP_LUT[lut_indices]  # (H, W, 3)

    alpha_channel = np.where(nodata_mask, 0, int(alpha * 255)).astype(np.uint8)
    rgba_overlay = np.concatenate(
        [rgb_overlay, alpha_channel[:, :, np.newaxis]], axis=-1
    )

    overlay_img = Image.fromarray(rgba_overlay)
    base = image.convert("RGBA")
    composited = Image.alpha_composite(base, overlay_img)

    # Compute the mean temperature of valid pixels for the frame marker
    valid = t2m[~np.isnan(t2m)]
    frame_temp = float(np.mean(valid)) if valid.size > 0 else None

    # Draw colorbar legend
    composited = _draw_temperature_legend(composited, vmin, vmax, frame_temp)

    return composited


def _draw_text_with_shadow(draw, pos, text, font,
                           fill=(255, 255, 255, 220),
                           shadow=(0, 0, 0, 220)):
    """Draw text with a 1-pixel shadow in four directions for readability."""
    x, y = pos
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        draw.text((x + dx, y + dy), text, fill=shadow, font=font)
    draw.text(pos, text, fill=fill, font=font)


def _draw_temperature_legend(image, vmin, vmax, frame_temp=None):
    """Draw a small vertical colorbar in the bottom-left corner.

    Parameters
    ----------
    frame_temp : float or None
        If provided, a marker is drawn on the colorbar at this temperature.
    """
    w, h = image.size
    font_size = max(10, int(min(w, h) * 0.03))

    bar_w = max(12, int(w * 0.018))
    bar_h = max(60, int(h * 0.18))
    margin = max(8, int(min(w, h) * 0.012))

    # Position: bottom-left
    x0 = margin
    y0 = h - margin - bar_h
    x1 = x0 + bar_w
    y1 = y0 + bar_h

    draw = ImageDraw.Draw(image)

    # Draw the colorbar strip row by row
    for row in range(bar_h):
        t = 1.0 - row / (bar_h - 1)  # top = hot, bottom = cold
        idx = int(t * 255)
        color = tuple(_TEMP_LUT[idx])
        draw.line([(x0, y0 + row), (x1, y0 + row)], fill=color + (220,))

    # Border
    draw.rectangle([x0, y0, x1, y1], outline=(200, 200, 200, 200))

    # Labels
    try:
        font = _load_font(font_size)
    except Exception:
        font = None

    label_x = x1 + 3
    _draw_text_with_shadow(draw, (label_x, y0), f"{vmax:.0f}°C", font)
    _draw_text_with_shadow(draw, (label_x, y1 - font_size), f"{vmin:.0f}°C", font)

    # Frame temperature marker
    if frame_temp is not None:
        t = 1.0 - np.clip((frame_temp - vmin) / (vmax - vmin), 0.0, 1.0)
        marker_y = int(y0 + t * (bar_h - 1))

        # Horizontal tick extending left and right of the bar
        tick = max(4, bar_w // 2)
        draw.line([(x0 - tick, marker_y), (x1 + tick, marker_y)],
                  fill=(255, 255, 255, 255), width=max(2, bar_w // 6))
        draw.line([(x0 - tick, marker_y), (x1 + tick, marker_y)],
                  fill=(0, 0, 0, 180), width=1)

        _draw_text_with_shadow(draw, (label_x, marker_y - font_size // 2),
                               f"{frame_temp:.1f}°C", font,
                               fill=(255, 255, 255, 255))

    return image


# -----------------------------------------------------------------------
# Wind direction arrow overlay
# -----------------------------------------------------------------------

def overlay_wind(image, era5_dir, grid_spacing=40, arrow_scale=1.0, color="white", sentinel_path=None):
    """Draw wind direction arrows on a regular grid over *image*.

    Parameters
    ----------
    image : PIL.Image.Image
        Base image (RGB or RGBA).
    era5_dir : str
        Directory containing ``wind_direction.tif`` and ``wind_speed.tif``.
    grid_spacing : int
        Spacing in pixels between arrow sample points.
    arrow_scale : float
        Multiplier for arrow length.
    color : str or tuple
        Arrow fill color (shadow drawn in black first).

    Returns
    -------
    PIL.Image.Image
        Image with arrows drawn on it.
    """
    w, h = image.size
    warp_target = _compute_warp_target(sentinel_path, w, h)
    wind_dir = read_era5_raster(era5_dir, "wind_direction", (w, h), warp_target=warp_target)
    wind_spd = read_era5_raster(era5_dir, "wind_speed", (w, h), warp_target=warp_target)

    if wind_dir is None or wind_spd is None:
        return image

    result = image.convert("RGBA")
    draw = ImageDraw.Draw(result)

    # Arrow length range in pixels
    min_len = max(6, grid_spacing * 0.25)
    max_len = grid_spacing * 0.85

    for cy in range(grid_spacing // 2, h, grid_spacing):
        for cx in range(grid_spacing // 2, w, grid_spacing):
            direction = float(wind_dir[cy, cx])
            speed = float(wind_spd[cy, cx])
            if np.isnan(direction) or np.isnan(speed):
                continue

            # Normalize speed to [min_len, max_len]
            # Use a reasonable speed range (0–25 m/s)
            speed_norm = np.clip(speed / 25.0, 0.0, 1.0)
            length = (min_len + speed_norm * (max_len - min_len)) * arrow_scale

            # Meteorological direction: wind FROM → convert to display TO
            display_dir = (direction + 180.0) % 360.0

            # Shadow
            _draw_arrow(draw, cx, cy, display_dir, length, (0, 0, 0, 180))
            # Arrow
            _draw_arrow(draw, cx, cy, display_dir, length, color)

    return result


def _draw_arrow(draw, cx, cy, direction_deg, length, color):
    """Draw a single arrow at (cx, cy) pointing in *direction_deg*.

    Parameters
    ----------
    draw : PIL.ImageDraw.ImageDraw
    cx, cy : int
        Centre of the arrow shaft.
    direction_deg : float
        Arrow direction in degrees (0=North, 90=East).
    length : float
        Total arrow length in pixels.
    color : str or tuple
        Arrow color.
    """
    rad = math.radians(direction_deg)
    dx = math.sin(rad)
    dy = -math.cos(rad)  # PIL y-axis is flipped

    half = length / 2.0
    # Shaft endpoints
    x0 = cx - dx * half
    y0 = cy - dy * half
    x1 = cx + dx * half
    y1 = cy + dy * half

    draw.line([(x0, y0), (x1, y1)], fill=color, width=max(1, int(length * 0.08)))

    # Arrowhead as a small triangle at (x1, y1)
    head_len = length * 0.35
    head_w = length * 0.18
    # Perpendicular direction
    px, py = -dy, dx

    tip = (x1, y1)
    base_mid = (x1 - dx * head_len, y1 - dy * head_len)
    left  = (base_mid[0] + px * head_w, base_mid[1] + py * head_w)
    right = (base_mid[0] - px * head_w, base_mid[1] - py * head_w)

    draw.polygon([tip, left, right], fill=color)


# -----------------------------------------------------------------------
# Auto temperature range
# -----------------------------------------------------------------------

def auto_temp_range(products, cache_path):
    """Scan ERA5 temperature data across all products and return a suitable (vmin, vmax) range.

    Parameters
    ----------
    products : list[tuple[datetime, str]]
        Sorted list of ``(date, path)`` product pairs.
    cache_path : str
        Root cache directory.

    Returns
    -------
    tuple[float, float]
        ``(vmin, vmax)`` rounded to 5°C with padding, or ``(-10, 40)``
        as a safe fallback.
    """
    found_vals = []
    for dt, path in products:
        era5_dir = find_era5_dir(path, cache_path)
        if era5_dir is None:
            continue
        t2m = read_era5_raster(era5_dir, "t2m", (4, 4))
        if t2m is None:
            continue
        valid = t2m[~np.isnan(t2m)]
        if valid.size > 0:
            found_vals.extend([float(valid.min()), float(valid.max())])

    if not found_vals:
        return (-10.0, 40.0)

    raw_min = min(found_vals)
    raw_max = max(found_vals)

    # Round outward to nearest 5 with 5° padding
    vmin = math.floor((raw_min - 5) / 5) * 5
    vmax = math.ceil((raw_max + 5) / 5) * 5

    return (float(vmin), float(vmax))
