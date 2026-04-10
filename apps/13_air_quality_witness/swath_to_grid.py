"""Sentinel-5P swath-to-regular-grid reprojection.

TROPOMI data is in swath projection (irregular scattered points).
This module reprojects it onto a regular UTM grid using scipy interpolation.
"""

import numpy as np

try:
    from scipy.interpolate import griddata
    _SCIPY = True
except ImportError:
    _SCIPY = False


def reproject_swath(
    lat_swath: np.ndarray,
    lon_swath: np.ndarray,
    values: np.ndarray,
    qa_values: np.ndarray,
    bbox,
    resolution_deg: float = 0.05,
    qa_threshold: float = 0.75,
    method: str = "linear",
) -> tuple:
    """Reproject TROPOMI swath data onto a regular lat/lon grid.

    Parameters
    ----------
    lat_swath, lon_swath:
        2-D arrays of pixel center coordinates.
    values:
        2-D array of the variable to reproject.
    qa_values:
        2-D QA flag array; only pixels with qa >= qa_threshold are used.
    bbox:
        [west, south, east, north] output extent.
    resolution_deg:
        Output grid cell size in degrees (~5.5km at this latitude).
    qa_threshold:
        Minimum QA value to include.
    method:
        scipy griddata method: ``"linear"``, ``"nearest"``, ``"cubic"``.

    Returns
    -------
    (grid_values, grid_lats, grid_lons)
        grid_values: 2-D float32 array (NaN where no data)
        grid_lats, grid_lons: 1-D arrays of grid coordinates
    """
    if not _SCIPY:
        raise ImportError("scipy required: pip install scipy>=1.9.0")

    w, s, e, n = bbox

    # Apply QA filter
    valid = (qa_values >= qa_threshold) & np.isfinite(values)
    pts_lat = lat_swath[valid].ravel()
    pts_lon = lon_swath[valid].ravel()
    pts_val = values[valid].ravel()

    # Clip to bbox
    in_bbox = (pts_lat >= s) & (pts_lat <= n) & (pts_lon >= w) & (pts_lon <= e)
    if in_bbox.sum() < 10:
        return None, None, None

    pts_lat = pts_lat[in_bbox]
    pts_lon = pts_lon[in_bbox]
    pts_val = pts_val[in_bbox]

    # Build regular grid
    grid_lons = np.arange(w, e, resolution_deg)
    grid_lats = np.arange(s, n, resolution_deg)
    grid_lon_2d, grid_lat_2d = np.meshgrid(grid_lons, grid_lats)

    grid_vals = griddata(
        np.column_stack([pts_lon, pts_lat]),
        pts_val,
        (grid_lon_2d, grid_lat_2d),
        method=method,
        fill_value=np.nan,
    ).astype(np.float32)

    return grid_vals, grid_lats, grid_lons


def read_tropomi_variable(nc_path: str, variable: str, product_type: str):
    """Read a TROPOMI L2 variable from an HDF5/NetCDF4 product.

    Returns (lat, lon, values, qa_values) as 2-D arrays.
    """
    try:
        import h5py
    except ImportError:
        raise ImportError("h5py required: pip install h5py>=3.8.0")

    with h5py.File(nc_path, "r") as f:
        lat = f["/PRODUCT/latitude"][0].astype(np.float32)
        lon = f["/PRODUCT/longitude"][0].astype(np.float32)
        qa = f["/PRODUCT/qa_value"][0].astype(np.float32)

        # Variable path differs by product
        from sentinel5p import VARIABLE_MAP
        var_path = VARIABLE_MAP.get(product_type, variable)
        values = f[var_path][0].astype(np.float32)

        # Apply fill value
        try:
            fill = f[var_path].attrs.get("_FillValue", 9.96921e+36)
            values[values >= fill * 0.9] = np.nan
        except Exception:
            pass

    return lat, lon, values, qa
