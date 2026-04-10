"""H3 hexagonal grid spatial aggregation for biodiversity observations."""

import numpy as np


def aggregate_to_hex(observations: list, resolution: int = 7) -> list:
    """Aggregate observations into H3 hexagonal grid cells.

    Parameters
    ----------
    observations:
        List of dicts with ``lat``, ``lon``, ``taxon_id`` keys.
    resolution:
        H3 resolution level (7 ≈ 500m, 6 ≈ 1.2km).

    Returns
    -------
    list of dicts with keys:
        ``h3_index``, ``lat``, ``lon``, ``species_richness``,
        ``obs_count``, ``mean_ndvi`` (filled in by spatial join).
    """
    try:
        import h3
    except ImportError:
        # Fallback: square grid approximation
        return _aggregate_to_square_grid(observations)

    cells = {}
    for obs in observations:
        cell = h3.geo_to_h3(obs["lat"], obs["lon"], resolution)
        if cell not in cells:
            lat_c, lon_c = h3.h3_to_geo(cell)
            cells[cell] = {
                "h3_index": cell,
                "lat": lat_c,
                "lon": lon_c,
                "taxon_ids": set(),
                "obs_count": 0,
                "mean_ndvi": None,
            }
        cells[cell]["taxon_ids"].add(obs.get("taxon_id"))
        cells[cell]["obs_count"] += 1

    result = []
    for cell_data in cells.values():
        result.append({
            "h3_index": cell_data["h3_index"],
            "lat": cell_data["lat"],
            "lon": cell_data["lon"],
            "species_richness": len(cell_data["taxon_ids"]),
            "obs_count": cell_data["obs_count"],
            "mean_ndvi": cell_data["mean_ndvi"],
        })
    return result


def _aggregate_to_square_grid(observations: list, cell_size_deg: float = 0.005) -> list:
    """Fallback: aggregate to square grid cells when h3 not available."""
    cells = {}
    for obs in observations:
        # Snap to grid
        lat_cell = round(obs["lat"] / cell_size_deg) * cell_size_deg
        lon_cell = round(obs["lon"] / cell_size_deg) * cell_size_deg
        key = (lat_cell, lon_cell)
        if key not in cells:
            cells[key] = {"lat": lat_cell, "lon": lon_cell,
                          "taxon_ids": set(), "obs_count": 0, "mean_ndvi": None}
        cells[key]["taxon_ids"].add(obs.get("taxon_id"))
        cells[key]["obs_count"] += 1

    return [
        {
            "h3_index": f"{lat:.4f}_{lon:.4f}",
            "lat": lat, "lon": lon,
            "species_richness": len(data["taxon_ids"]),
            "obs_count": data["obs_count"],
            "mean_ndvi": data["mean_ndvi"],
        }
        for (lat, lon), data in cells.items()
    ]


def spatial_join_ndvi(grid: list, product_dir: str) -> list:
    """Add NDVI value at each hex cell centroid from a Sentinel-2 product.

    Modifies grid in-place and returns it.
    """
    import sys, os
    _REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if _REPO_ROOT not in sys.path:
        sys.path.insert(0, _REPO_ROOT)

    try:
        from satview.indices import read_band, read_band_resampled, ndvi
        import glob
        import rasterio as rio
        from rasterio.crs import CRS
        from rasterio.warp import transform as warp_transform

        nir_path = glob.glob(os.path.join(product_dir, "B08.tif"))
        if not nir_path:
            return grid
        nir_path = nir_path[0]

        with rio.open(nir_path) as src:
            nir_arr = src.read(1).astype(np.float32)
            red_path = glob.glob(os.path.join(product_dir, "B04.tif"))
            if not red_path:
                return grid
            with rio.open(red_path[0]) as rsrc:
                red_arr = rsrc.read(1, out_shape=(src.height, src.width)).astype(np.float32)

            ndvi_arr = ndvi(nir_arr, red_arr)

            for cell in grid:
                xs, ys = warp_transform(CRS.from_epsg(4326), src.crs,
                                        [cell["lon"]], [cell["lat"]])
                col, row = ~src.transform * (xs[0], ys[0])
                r_i, c_i = int(row), int(col)
                if 0 <= r_i < src.height and 0 <= c_i < src.width:
                    v = float(ndvi_arr[r_i, c_i])
                    cell["mean_ndvi"] = round(v, 4) if v != 0 else None

    except Exception:
        pass

    return grid
