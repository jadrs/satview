"""Spectral index computation for satellite imagery.

Provides common vegetation, water, and fire indices derived from
multi-spectral Sentinel-2 bands, plus helpers for reading individual
band GeoTIFFs from processed product directories.
"""

import glob
import os

import numpy as np
import rasterio as rio
from rasterio.enums import Resampling as RioResampling


EPS = 1e-6


def read_band(product_dir: str, band_name: str) -> np.ndarray:
    """Read a single GeoTIFF band from a product directory.

    Parameters
    ----------
    product_dir:
        Path to a processed Sentinel-2 product directory.
    band_name:
        Filename to search for, e.g. ``"B08.tif"`` or ``"B04.tif"``.
        Glob patterns are supported.

    Returns
    -------
    numpy.ndarray
        2-D float32 array (H, W).  Returns ``None`` if the file is not found.
    """
    matches = glob.glob(os.path.join(product_dir, band_name))
    if not matches:
        return None
    with rio.open(matches[0]) as src:
        arr = src.read(1).astype(np.float32)
        if src.nodata is not None and src.nodata != 0:
            arr[arr == src.nodata] = 0.0
    return arr


def read_band_resampled(product_dir: str, band_name: str, target_shape) -> np.ndarray:
    """Read a band resampled to *target_shape* (H, W)."""
    matches = glob.glob(os.path.join(product_dir, band_name))
    if not matches:
        return None
    h, w = target_shape
    with rio.open(matches[0]) as src:
        arr = src.read(
            1, out_shape=(h, w), resampling=RioResampling.bilinear,
        ).astype(np.float32)
        if src.nodata is not None and src.nodata != 0:
            arr[arr == src.nodata] = 0.0
    return arr


# ---------------------------------------------------------------------------
# Normalised ratio helper
# ---------------------------------------------------------------------------

def _ratio(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Compute (a - b) / (a + b), guarding against division by zero."""
    denom = a + b
    with np.errstate(invalid="ignore", divide="ignore"):
        result = np.where(np.abs(denom) > EPS, (a - b) / denom, 0.0)
    return result.astype(np.float32)


# ---------------------------------------------------------------------------
# Vegetation indices
# ---------------------------------------------------------------------------

def ndvi(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    """Normalised Difference Vegetation Index.

    NDVI = (NIR - Red) / (NIR + Red)

    For Sentinel-2: nir = B08, red = B04.
    Range [-1, 1]; healthy vegetation ≈ 0.2–0.9.
    """
    return _ratio(nir, red)


# ---------------------------------------------------------------------------
# Water indices
# ---------------------------------------------------------------------------

def ndwi(nir: np.ndarray, swir: np.ndarray) -> np.ndarray:
    """Normalised Difference Water Index (fuel moisture, Gao 1996).

    NDWI = (NIR - SWIR) / (NIR + SWIR)

    For Sentinel-2: nir = B08, swir = B11.
    Sensitive to leaf water content / fuel moisture.
    """
    return _ratio(nir, swir)


def ndwi_water(green: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """McFeeters (1996) NDWI for open water detection.

    NDWI = (Green - NIR) / (Green + NIR)

    For Sentinel-2: green = B03, nir = B08.
    Positive values indicate open water.
    """
    return _ratio(green, nir)


def mndwi(green: np.ndarray, swir: np.ndarray) -> np.ndarray:
    """Modified NDWI (Xu 2006) — suppresses built-up noise.

    MNDWI = (Green - SWIR) / (Green + SWIR)

    For Sentinel-2: green = B03, swir = B11.
    """
    return _ratio(green, swir)


# ---------------------------------------------------------------------------
# Fire / burn indices
# ---------------------------------------------------------------------------

def nbr(nir: np.ndarray, swir2: np.ndarray) -> np.ndarray:
    """Normalised Burn Ratio (Key & Benson 2006).

    NBR = (NIR - SWIR2) / (NIR + SWIR2)

    For Sentinel-2: nir = B08, swir2 = B12.
    Healthy vegetation high positive; recent burns strongly negative.
    """
    return _ratio(nir, swir2)


def dnbr(pre_nbr: np.ndarray, post_nbr: np.ndarray) -> np.ndarray:
    """Differenced Normalised Burn Ratio.

    dNBR = pre_fire_NBR - post_fire_NBR

    Positive values indicate burn severity.
    Severity thresholds (Key & Benson):
      < 0.10  → unburned / enhanced regrowth
      0.10–0.27 → low severity
      0.27–0.66 → moderate severity
      > 0.66  → high severity
    """
    return (pre_nbr - post_nbr).astype(np.float32)


# ---------------------------------------------------------------------------
# Spatial aggregation
# ---------------------------------------------------------------------------

def compute_spatial_mean(
    raster: np.ndarray,
    nodata_mask: np.ndarray = None,
    nodata_value: float = 0.0,
) -> float:
    """Compute the mean of valid pixels in *raster*.

    Parameters
    ----------
    raster:
        2-D (H, W) array.
    nodata_mask:
        Boolean array (H, W); ``True`` where pixels are invalid.
        If ``None``, pixels equal to *nodata_value* are treated as invalid.
    nodata_value:
        Value used to detect no-data when *nodata_mask* is ``None``.

    Returns
    -------
    float
        Mean of valid pixels, or ``float('nan')`` if no valid pixels exist.
    """
    if nodata_mask is None:
        nodata_mask = raster == nodata_value
    valid = raster[~nodata_mask]
    if valid.size == 0:
        return float("nan")
    return float(np.nanmean(valid))


def compute_ndvi_mean(
    product_dir: str,
    min_clear: float = 0.0,
) -> float:
    """Convenience: read B08 + B04 from *product_dir* and return mean NDVI.

    Returns ``float('nan')`` if bands are missing or spatial coverage is too low.
    """
    nir = read_band(product_dir, "B08.tif")
    red = read_band(product_dir, "B04.tif")
    if nir is None or red is None:
        return float("nan")

    # Use B08 target shape; resample red if needed
    if nir.shape != red.shape:
        red = read_band_resampled(product_dir, "B04.tif", nir.shape)
        if red is None:
            return float("nan")

    index = ndvi(nir, red)
    nodata = (nir == 0) & (red == 0)
    return compute_spatial_mean(index, nodata_mask=nodata)
