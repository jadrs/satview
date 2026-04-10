"""Cross-sensor frame normalization for historical timelapse.

Harmonizes aerial photos (panchromatic), Landsat (30m), and Sentinel-2 (10m)
frames into a consistent 10m RGB output suitable for a timelapse animation.

Each frame is:
  - Reprojected to EPSG:32720 (UTM 20S) at 10m
  - Normalized to shared percentile bounds (computed across all frames)
  - Converted to uint8 RGB PNG

Sensor-specific handling:
  - Aerial (pre-1984): panchromatic → sepia RGB via georef.convert_to_sepia_rgb
  - Landsat 4/5/7 TM: B3/B2/B1 (30m) → bilinear 10m
  - Landsat 8/9 OLI: B4/B3/B2 (30m) → bilinear 10m
  - Sentinel-2: B04/B03/B02 (10m, already correct resolution)
"""

import os
import numpy as np


# Sepia weights for panchromatic aerial frames
SEPIA_WEIGHTS = (1.10, 0.90, 0.70)  # R, G, B multipliers

# Landsat band names by sensor family
LANDSAT_BANDS_TM = ("B3.TIF", "B2.TIF", "B1.TIF")     # Landsat 4/5/7 TM
LANDSAT_BANDS_OLI = ("B4.TIF", "B3.TIF", "B2.TIF")    # Landsat 8/9 OLI
S2_BANDS = ("B04.tif", "B03.tif", "B02.tif")


def aerial_to_frame(
    tif_path: str,
    output_path: str,
    target_res_m: float = 10.0,
    percentile_lo: float = 2.0,
    percentile_hi: float = 98.0,
) -> str:
    """Convert a georeferenced panchromatic aerial photo to a 10m sepia PNG.

    Parameters
    ----------
    tif_path:
        Georeferenced panchromatic GeoTIFF.
    output_path:
        Output PNG path.
    target_res_m:
        Target resolution in metres (default 10m).
    percentile_lo / percentile_hi:
        Stretch percentiles.

    Returns
    -------
    output_path
    """
    import rasterio as rio
    from rasterio.enums import Resampling
    from rasterio.warp import calculate_default_transform, reproject
    from rasterio.crs import CRS

    target_crs = CRS.from_epsg(32720)

    with rio.open(tif_path) as src:
        transform, width, height = calculate_default_transform(
            src.crs, target_crs, src.width, src.height, *src.bounds,
            resolution=target_res_m,
        )
        gray = np.zeros((height, width), dtype=np.float32)
        reproject(
            source=rio.band(src, 1),
            destination=gray,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=transform,
            dst_crs=target_crs,
            resampling=Resampling.bilinear,
        )

    valid = gray[gray > 0]
    if valid.size == 0:
        return output_path
    lo = np.percentile(valid, percentile_lo)
    hi = np.percentile(valid, percentile_hi)
    norm = ((gray - lo) / (hi - lo + 1e-6)).clip(0, 1)

    r = (norm * SEPIA_WEIGHTS[0]).clip(0, 1)
    g = (norm * SEPIA_WEIGHTS[1]).clip(0, 1)
    b = (norm * SEPIA_WEIGHTS[2]).clip(0, 1)

    _save_rgb_png(r, g, b, output_path)
    return output_path


def landsat_to_frame(
    product_dir: str,
    output_path: str,
    sensor_family: str = "OLI",
    target_res_m: float = 10.0,
    percentile_lo: float = 2.0,
    percentile_hi: float = 98.0,
) -> str:
    """Convert a Landsat product directory to a normalised 10m RGB PNG.

    Parameters
    ----------
    product_dir:
        Directory containing the Landsat band GeoTIFFs.
    output_path:
        Output PNG path.
    sensor_family:
        ``"TM"`` (Landsat 4/5/7) or ``"OLI"`` (Landsat 8/9).
    target_res_m:
        Output resolution in metres.

    Returns
    -------
    output_path
    """
    import rasterio as rio
    from rasterio.enums import Resampling
    from rasterio.warp import calculate_default_transform, reproject
    from rasterio.crs import CRS

    band_names = LANDSAT_BANDS_OLI if sensor_family.upper() == "OLI" else LANDSAT_BANDS_TM
    band_paths = []
    for name in band_names:
        p = os.path.join(product_dir, name)
        if not os.path.exists(p):
            # Try case-insensitive
            for f in os.listdir(product_dir):
                if f.upper() == name.upper():
                    p = os.path.join(product_dir, f)
                    break
        band_paths.append(p)

    target_crs = CRS.from_epsg(32720)
    rgb = []
    for bp in band_paths:
        with rio.open(bp) as src:
            transform, width, height = calculate_default_transform(
                src.crs, target_crs, src.width, src.height, *src.bounds,
                resolution=target_res_m,
            )
            dest = np.zeros((height, width), dtype=np.float32)
            reproject(
                source=rio.band(src, 1),
                destination=dest,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=transform,
                dst_crs=target_crs,
                resampling=Resampling.bilinear,
            )
        rgb.append(dest)

    channels = []
    for arr in rgb:
        valid = arr[arr > 0]
        lo = np.percentile(valid, percentile_lo) if valid.size else 0
        hi = np.percentile(valid, percentile_hi) if valid.size else 1
        channels.append(((arr - lo) / (hi - lo + 1e-6)).clip(0, 1))

    _save_rgb_png(channels[0], channels[1], channels[2], output_path)
    return output_path


def sentinel2_to_frame(
    product_dir: str,
    output_path: str,
    target_res_m: float = 10.0,
    percentile_lo: float = 2.0,
    percentile_hi: float = 98.0,
) -> str:
    """Convert a Sentinel-2 product directory to a normalised 10m RGB PNG.

    Parameters
    ----------
    product_dir:
        Directory containing at minimum B04.tif, B03.tif, B02.tif.
    output_path:
        Output PNG path.

    Returns
    -------
    output_path
    """
    import rasterio as rio
    from rasterio.enums import Resampling
    from rasterio.warp import calculate_default_transform, reproject
    from rasterio.crs import CRS

    target_crs = CRS.from_epsg(32720)
    rgb = []
    for name in S2_BANDS:
        bp = os.path.join(product_dir, name)
        if not os.path.exists(bp):
            raise FileNotFoundError(f"Missing band {name} in {product_dir}")
        with rio.open(bp) as src:
            transform, width, height = calculate_default_transform(
                src.crs, target_crs, src.width, src.height, *src.bounds,
                resolution=target_res_m,
            )
            dest = np.zeros((height, width), dtype=np.float32)
            reproject(
                source=rio.band(src, 1),
                destination=dest,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=transform,
                dst_crs=target_crs,
                resampling=Resampling.bilinear,
            )
        rgb.append(dest)

    channels = []
    for arr in rgb:
        valid = arr[arr > 0]
        lo = np.percentile(valid, percentile_lo) if valid.size else 0
        hi = np.percentile(valid, percentile_hi) if valid.size else 1
        channels.append(((arr - lo) / (hi - lo + 1e-6)).clip(0, 1))

    _save_rgb_png(channels[0], channels[1], channels[2], output_path)
    return output_path


def equalize_frames(frame_paths: list, output_dir: str) -> list:
    """Re-normalize a set of frame PNGs to shared brightness bounds.

    Reads all frames, computes the global 2nd and 98th percentile across all
    pixels (excluding black borders), then re-saves each frame with that
    shared stretch applied. This prevents jarring brightness jumps between
    sensor eras in the final animation.

    Parameters
    ----------
    frame_paths:
        List of RGB PNG paths (already-rendered frames).
    output_dir:
        Directory to write equalized frames.

    Returns
    -------
    List of output paths in the same order as *frame_paths*.
    """
    from PIL import Image

    os.makedirs(output_dir, exist_ok=True)
    arrays = []
    for fp in frame_paths:
        img = Image.open(fp).convert("RGB")
        arrays.append(np.array(img).astype(np.float32) / 255.0)

    all_pixels = np.concatenate([a.reshape(-1, 3) for a in arrays], axis=0)
    valid_mask = all_pixels.sum(axis=1) > 0
    valid = all_pixels[valid_mask]
    lo = np.percentile(valid, 2, axis=0)
    hi = np.percentile(valid, 98, axis=0)

    output_paths = []
    for fp, arr in zip(frame_paths, arrays):
        eq = (arr - lo) / (hi - lo + 1e-6)
        eq = (eq.clip(0, 1) * 255).astype(np.uint8)
        out_path = os.path.join(output_dir, os.path.basename(fp))
        Image.fromarray(eq).save(out_path)
        output_paths.append(out_path)

    return output_paths


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _save_rgb_png(r: np.ndarray, g: np.ndarray, b: np.ndarray, output_path: str) -> None:
    """Save three 0–1 float arrays as a uint8 RGB PNG."""
    from PIL import Image
    rgb = np.stack([
        (r * 255).clip(0, 255).astype(np.uint8),
        (g * 255).clip(0, 255).astype(np.uint8),
        (b * 255).clip(0, 255).astype(np.uint8),
    ], axis=-1)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    Image.fromarray(rgb).save(output_path)
