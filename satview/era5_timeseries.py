"""ERA5-Land daily spatial mean extraction.

Scans the satview cache for ERA5-Land processed GeoTIFF directories and
extracts per-day spatial means for one or more variables, returning a tidy
``pandas.DataFrame`` suitable for baseline computation and plotting.
"""

import os
import glob
from datetime import datetime

import numpy as np
import rasterio as rio

try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False


# ERA5-Land variable file name mapping (as written by ERA5LandIngestor)
_DEFAULT_VARIABLES = [
    "t2m",
    "tp",
    "relative_humidity",
    "wind_speed",
]


def _require_pandas():
    if not _PANDAS_AVAILABLE:
        raise ImportError(
            "pandas is required for ERA5 time series extraction. "
            "Install it with: pip install pandas>=2.0.0"
        )


def _extract_date_from_dir(dirname: str):
    """Extract a datetime from an ERA5 product directory name."""
    base = os.path.basename(dirname)
    # Expected pattern: era5land_YYYYMMDD  (or era5_YYYYMMDD, etc.)
    for part in base.replace("-", "_").split("_"):
        if len(part) == 8 and part.isdigit():
            try:
                return datetime.strptime(part, "%Y%m%d")
            except ValueError:
                continue
    return None


def _read_spatial_mean(tif_path: str) -> float:
    """Read a GeoTIFF and return the mean of non-zero / non-nodata pixels."""
    if not os.path.exists(tif_path):
        return float("nan")
    try:
        with rio.open(tif_path) as src:
            arr = src.read(1).astype(np.float32)
            nodata = src.nodata
            if nodata is not None:
                valid_mask = arr != nodata
            else:
                valid_mask = arr != 0
            valid = arr[valid_mask]
            if valid.size == 0:
                return float("nan")
            return float(np.nanmean(valid))
    except Exception:
        return float("nan")


def daily_era5_means(
    cache_path: str,
    loc_id: str,
    date_start=None,
    date_end=None,
    variables=None,
) -> "pd.DataFrame":
    """Extract daily spatial means for ERA5-Land variables.

    Walks the satview cache directory for the given location and collects
    one row per ERA5-Land product directory, with the spatial mean of each
    requested variable.

    Parameters
    ----------
    cache_path:
        Root cache directory (``cfg["paths"]["cache"]``).
    loc_id:
        Location identifier, e.g. ``"26_paravachasca_cordoba"``.
    date_start:
        Inclusive start date (``datetime`` or ``"YYYY-MM-DD"`` string).
        If ``None``, all available dates are included.
    date_end:
        Inclusive end date.  If ``None``, all available dates are included.
    variables:
        List of ERA5 variable names to extract.  Each must correspond to a
        ``<variable>.tif`` file inside the ERA5 product directory.
        Defaults to ``["t2m", "tp", "relative_humidity", "wind_speed"]``.

    Returns
    -------
    pandas.DataFrame
        Columns: ``date``, plus one column per variable.  Rows are sorted
        by date.  Missing files produce ``NaN`` for that variable.
    """
    _require_pandas()

    if variables is None:
        variables = _DEFAULT_VARIABLES

    if isinstance(date_start, str):
        date_start = datetime.strptime(date_start, "%Y-%m-%d")
    if isinstance(date_end, str):
        date_end = datetime.strptime(date_end, "%Y-%m-%d")

    era5_cache = os.path.join(cache_path, loc_id, "era5_land")
    if not os.path.isdir(era5_cache):
        return pd.DataFrame(columns=["date"] + list(variables))

    product_dirs = sorted(glob.glob(os.path.join(era5_cache, "*")))

    rows = []
    for product_dir in product_dirs:
        if not os.path.isdir(product_dir):
            continue
        dt = _extract_date_from_dir(product_dir)
        if dt is None:
            continue
        if date_start is not None and dt < date_start:
            continue
        if date_end is not None and dt > date_end:
            continue

        row = {"date": dt}
        for var in variables:
            tif_path = os.path.join(product_dir, f"{var}.tif")
            row[var] = _read_spatial_mean(tif_path)
        rows.append(row)

    if not rows:
        return pd.DataFrame(columns=["date"] + list(variables))

    df = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    return df
