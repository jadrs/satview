"""Per-event burn scar detection using differenced NBR (dNBR).

For each fire event, selects pre-fire and post-fire Sentinel-2 products and
computes dNBR to map burn extent and severity.
"""

import os
import sys
from datetime import datetime, timedelta

import numpy as np

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.indices import read_band, read_band_resampled, nbr, dnbr, compute_spatial_mean
from satview.quality import scl_clear_fraction
from animate import find_products, extract_date


# dNBR severity thresholds (Key & Benson 2006)
DNBR_LOW = 0.10
DNBR_MODERATE = 0.27
DNBR_HIGH = 0.66

# Default search windows
PRE_FIRE_WINDOW_DAYS = 30   # look back this many days before fire start
POST_FIRE_WINDOW_DAYS = 45  # look forward this many days after fire end


def _read_nbr(product_dir):
    """Read NBR for a product directory. Returns (nbr_array, nodata_mask) or (None, None)."""
    nir = read_band(product_dir, "B08.tif")
    if nir is None:
        return None, None
    swir2 = read_band_resampled(product_dir, "B12.tif", nir.shape)
    if swir2 is None:
        return None, None
    nodata = (nir == 0) & (swir2 == 0)
    return nbr(nir, swir2), nodata


def _best_product(products, cache_root, min_clear=0.65):
    """Return the product with best cloud-free fraction from a list."""
    best = None
    best_clear = -1.0
    for _, p in products:
        for name in ("SCL.tif", "SCL_20m.tif"):
            scl_path = os.path.join(p, name)
            if os.path.exists(scl_path):
                clear = scl_clear_fraction(scl_path)
                if clear > best_clear:
                    best_clear = clear
                    best = p
                break
    if best_clear >= min_clear:
        return best, best_clear
    return None, 0.0


def detect_event(
    fire_name: str,
    fire_start: datetime,
    fire_end: datetime,
    cache_root: str,
    loc_id: str,
    pre_window: int = PRE_FIRE_WINDOW_DAYS,
    post_window: int = POST_FIRE_WINDOW_DAYS,
    dnbr_threshold: float = DNBR_MODERATE,
    min_clear: float = 0.65,
):
    """Detect burn scar for a single fire event.

    Parameters
    ----------
    fire_name:
        Human-readable event name, e.g. ``"Paravachasca_2020"``.
    fire_start / fire_end:
        Approximate fire dates.
    cache_root:
        satview cache root (``cfg["paths"]["cache"]``).
    loc_id:
        Location identifier.
    pre_window / post_window:
        Days before/after fire to search for reference imagery.
    dnbr_threshold:
        Minimum dNBR to classify a pixel as burned.
    min_clear:
        Minimum cloud-free fraction for reference products.

    Returns
    -------
    dict or None
        ``{"name", "year", "pre_date", "post_date", "dnbr", "burn_mask",
           "mean_dnbr", "burn_area_fraction"}``
        Returns ``None`` if no suitable pre/post products are found.
    """
    pre_start = fire_start - timedelta(days=pre_window)
    pre_end = fire_start - timedelta(days=1)
    post_start = fire_end + timedelta(days=1)
    post_end = fire_end + timedelta(days=post_window)

    pre_products = find_products(os.path.join(cache_root, loc_id), "sentinel_2", (pre_start, pre_end))
    post_products = find_products(os.path.join(cache_root, loc_id), "sentinel_2", (post_start, post_end))

    pre_dir, pre_clear = _best_product(pre_products, cache_root, min_clear)
    post_dir, post_clear = _best_product(post_products, cache_root, min_clear)

    if pre_dir is None or post_dir is None:
        return None

    pre_nbr, pre_nodata = _read_nbr(pre_dir)
    post_nbr, post_nodata = _read_nbr(post_dir)

    if pre_nbr is None or post_nbr is None:
        return None

    # Resample post to pre shape if needed
    if pre_nbr.shape != post_nbr.shape:
        from rasterio.enums import Resampling as RioResampling
        import rasterio as rio
        from rasterio.transform import from_bounds
        # Simple nearest-neighbor resize via PIL
        from PIL import Image as PILImage
        import numpy as np
        h, w = pre_nbr.shape
        post_img = PILImage.fromarray(post_nbr)
        post_nbr = np.array(post_img.resize((w, h), PILImage.BILINEAR))
        post_nodata = np.array(
            PILImage.fromarray(post_nodata.astype(np.uint8)).resize((w, h), PILImage.NEAREST)
        ).astype(bool)

    delta = dnbr(pre_nbr, post_nbr)
    combined_nodata = pre_nodata | post_nodata
    delta[combined_nodata] = 0.0

    burn_mask = (delta >= dnbr_threshold) & ~combined_nodata

    valid_pixels = np.count_nonzero(~combined_nodata)
    burn_pixels = np.count_nonzero(burn_mask)
    burn_area_fraction = burn_pixels / max(valid_pixels, 1)

    mean_dnbr = compute_spatial_mean(delta, nodata_mask=combined_nodata | ~burn_mask)

    return {
        "name": fire_name,
        "year": fire_start.year,
        "fire_start": fire_start,
        "fire_end": fire_end,
        "pre_date": extract_date(pre_dir),
        "post_date": extract_date(post_dir),
        "pre_dir": pre_dir,
        "post_dir": post_dir,
        "dnbr": delta,
        "burn_mask": burn_mask,
        "nodata_mask": combined_nodata,
        "mean_dnbr": mean_dnbr,
        "burn_area_fraction": burn_area_fraction,
    }
