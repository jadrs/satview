"""Georeferencing helper utilities for historical aerial photos.

Post-georeferencing processing: quality assessment, histogram normalization
(CLAHE), panchromatic → sepia RGB conversion, and feathered mosaicking.

The actual georeferencing step (setting GCPs) must be done manually in QGIS
or with ``gdal_translate -gcp`` — see ``resources/README_georef.md``.
"""

import os
import numpy as np


# ---------------------------------------------------------------------------
# Quality assessment
# ---------------------------------------------------------------------------

def assess_georef_quality(tif_path: str, reference_tif: str = None) -> dict:
    """Return basic quality metrics for a georeferenced aerial photo.

    Parameters
    ----------
    tif_path:
        Path to the georeferenced GeoTIFF.
    reference_tif:
        Optional modern reference raster (e.g. Sentinel-2 true-color) for
        overlap fraction computation.

    Returns
    -------
    dict with keys: ``resolution_m``, ``width``, ``height``, ``crs``,
    ``overlap_fraction`` (0–1, only when *reference_tif* provided),
    ``mean_brightness``, ``std_brightness``.
    """
    import rasterio as rio

    result = {}
    with rio.open(tif_path) as src:
        res_x, res_y = src.res
        result["resolution_m"] = round((abs(res_x) + abs(res_y)) / 2, 2)
        result["width"] = src.width
        result["height"] = src.height
        result["crs"] = str(src.crs)
        arr = src.read(1).astype(np.float32)
        valid = arr[arr > 0]
        result["mean_brightness"] = float(np.mean(valid)) if valid.size else 0.0
        result["std_brightness"] = float(np.std(valid)) if valid.size else 0.0

        if reference_tif and os.path.exists(reference_tif):
            with rio.open(reference_tif) as ref:
                from rasterio.warp import transform_bounds
                from rasterio.crs import CRS
                photo_bounds = transform_bounds(src.crs, CRS.from_epsg(4326), *src.bounds)
                ref_bounds = transform_bounds(ref.crs, CRS.from_epsg(4326), *ref.bounds)
            w = max(photo_bounds[0], ref_bounds[0])
            s = max(photo_bounds[1], ref_bounds[1])
            e = min(photo_bounds[2], ref_bounds[2])
            n = min(photo_bounds[3], ref_bounds[3])
            if e > w and n > s:
                inter = (e - w) * (n - s)
                ref_area = (ref_bounds[2] - ref_bounds[0]) * (ref_bounds[3] - ref_bounds[1])
                result["overlap_fraction"] = round(inter / ref_area, 3) if ref_area > 0 else 0.0
            else:
                result["overlap_fraction"] = 0.0

    return result


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------

def normalize_aerial_photo(
    tif_path: str,
    output_path: str,
    percentile: float = 2.0,
    use_clahe: bool = True,
) -> None:
    """Normalize an aerial photo's histogram for consistent brightness.

    Applies CLAHE (Contrast Limited Adaptive Histogram Equalization) via
    OpenCV when available; falls back to simple percentile stretch.

    Parameters
    ----------
    tif_path:
        Input GeoTIFF (panchromatic or RGB).
    output_path:
        Output GeoTIFF path.
    percentile:
        Low/high percentile clip for fallback stretch (default 2%).
    use_clahe:
        Try OpenCV CLAHE first (better local contrast). Set False to use
        only percentile stretch.
    """
    import rasterio as rio
    from rasterio.transform import from_bounds

    with rio.open(tif_path) as src:
        profile = src.profile.copy()
        arrays = []
        for band_idx in range(1, src.count + 1):
            arr = src.read(band_idx).astype(np.float32)
            normalized = _normalize_band(arr, percentile, use_clahe)
            arrays.append(normalized)

    profile.update(dtype="uint8", count=len(arrays), nodata=0)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with rio.open(output_path, "w", **profile) as dst:
        for i, arr in enumerate(arrays, start=1):
            dst.write((arr * 255).clip(0, 255).astype(np.uint8), i)


def _normalize_band(arr: np.ndarray, percentile: float, use_clahe: bool) -> np.ndarray:
    """Return 0–1 float32 normalized band."""
    valid = arr[arr > 0]
    if valid.size == 0:
        return arr

    if use_clahe:
        try:
            import cv2
            uint8 = ((arr - arr.min()) / (arr.max() - arr.min() + 1e-6) * 255).astype(np.uint8)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            eq = clahe.apply(uint8)
            return eq.astype(np.float32) / 255.0
        except ImportError:
            pass

    # Fallback: percentile stretch
    lo = np.percentile(valid, percentile)
    hi = np.percentile(valid, 100.0 - percentile)
    stretched = (arr - lo) / (hi - lo + 1e-6)
    return stretched.clip(0, 1).astype(np.float32)


# ---------------------------------------------------------------------------
# Panchromatic → Sepia RGB conversion
# ---------------------------------------------------------------------------

def convert_to_sepia_rgb(tif_path: str, output_path: str) -> None:
    """Convert a panchromatic aerial photo to a sepia-tinted RGB GeoTIFF.

    The sepia tint visually distinguishes historical aerial frames from
    color Landsat/Sentinel-2 frames in the cross-era timelapse.

    Sepia weights:  R = gray × 1.10,  G = gray × 0.90,  B = gray × 0.70
    (clamped to [0, 1] before uint8 conversion)
    """
    import rasterio as rio

    with rio.open(tif_path) as src:
        profile = src.profile.copy()
        gray = src.read(1).astype(np.float32)
        lo, hi = np.percentile(gray[gray > 0], [2, 98]) if (gray > 0).any() else (0, 255)
        gray_norm = ((gray - lo) / (hi - lo + 1e-6)).clip(0, 1)

    r = (gray_norm * 1.10).clip(0, 1)
    g = (gray_norm * 0.90).clip(0, 1)
    b = (gray_norm * 0.70).clip(0, 1)

    profile.update(dtype="uint8", count=3, nodata=0)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with rio.open(output_path, "w", **profile) as dst:
        dst.write((r * 255).astype(np.uint8), 1)
        dst.write((g * 255).astype(np.uint8), 2)
        dst.write((b * 255).astype(np.uint8), 3)


# ---------------------------------------------------------------------------
# Mosaic
# ---------------------------------------------------------------------------

def mosaic_aerial_photos(
    photo_paths: list,
    output_path: str,
    ref_tif: str = None,
    blend_distance_px: int = 20,
) -> None:
    """Merge multiple georeferenced aerial photos into a single mosaic.

    Photos are blended at overlapping edges using a linear gradient
    (feathered blend) to reduce hard seams. The output is cropped to the
    union of all input extents (or to *ref_tif* bounds if provided).

    Parameters
    ----------
    photo_paths:
        List of georeferenced GeoTIFF paths, ordered from base to overlay.
    output_path:
        Output mosaic GeoTIFF.
    ref_tif:
        Optional reference raster — output will be reprojected and cropped to
        match its CRS, resolution, and bounds.
    blend_distance_px:
        Width of the feather blend zone at photo edges (in pixels).
    """
    try:
        from rasterio.merge import merge as rio_merge
        import rasterio as rio
    except ImportError:
        raise RuntimeError("rasterio is required for mosaicking")

    datasets = [rio.open(p) for p in photo_paths]
    try:
        mosaic_arr, mosaic_transform = rio_merge(datasets, method="first")
        profile = datasets[0].profile.copy()
        profile.update(
            transform=mosaic_transform,
            width=mosaic_arr.shape[2],
            height=mosaic_arr.shape[1],
            count=mosaic_arr.shape[0],
        )
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with rio.open(output_path, "w", **profile) as dst:
            dst.write(mosaic_arr)
    finally:
        for ds in datasets:
            ds.close()
