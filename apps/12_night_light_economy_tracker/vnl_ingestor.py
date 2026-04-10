"""VIIRS Nighttime Lights (VNL) V2 downloader.

Downloads monthly VNL composites from the Colorado School of Mines
Earth Observation Group (EOG / NOAA).

Product: VNL V2 vcm-orm-ntl (cloud-free monthly composites)
Variable: average_rade9h (nW/cm²/sr radiance)
Tile: 75S060W covers Córdoba, Argentina

Authentication: JWT via OAuth2 at eogdata.mines.edu
Environment:
    EOG_USER     — registered email
    EOG_PASSWORD — password
"""

import gzip
import io
import os
import shutil
import tempfile
from datetime import datetime

import requests

EOG_TOKEN_URL = "https://eogauth.mines.edu/auth/realms/master/protocol/openid-connect/token"
EOG_BASE = "https://eogdata.mines.edu/nighttime_light/monthly/v10"
VNL_TILE = "75S060W"
VNL_VARIABLE = "average_rade9h"


def _get_token(user: str, password: str) -> str:
    """Obtain JWT access token from EOG."""
    data = {
        "client_id": "web-app",
        "username": user,
        "password": password,
        "grant_type": "password",
    }
    resp = requests.post(EOG_TOKEN_URL, data=data, timeout=30)
    resp.raise_for_status()
    return resp.json()["access_token"]


def list_available_months(token: str, year: int) -> list:
    """List available VNL monthly products for a year."""
    url = f"{EOG_BASE}/{year}/"
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(url, headers=headers, timeout=30)
    if resp.status_code == 404:
        return []
    resp.raise_for_status()
    # Parse directory listing for .tif.gz files matching VNL_TILE
    import re
    links = re.findall(r'href="([^"]*75S060W[^"]*\.tif\.gz)"', resp.text)
    return links


def download_monthly_composite(
    year: int,
    month: int,
    output_path: str,
    user: str = None,
    password: str = None,
    crop_bbox=None,
) -> str:
    """Download a single VNL monthly composite tile.

    Parameters
    ----------
    year, month:
        Target year and month.
    output_path:
        Destination .tif path (decompressed, optionally cropped).
    user, password:
        EOG credentials (read from env if None).
    crop_bbox:
        Optional [west, south, east, north] to crop after download.

    Returns
    -------
    str
        Path to the downloaded and optionally cropped GeoTIFF.
    """
    user = user or os.environ.get("EOG_USER")
    password = password or os.environ.get("EOG_PASSWORD")
    if not user or not password:
        raise ValueError(
            "EOG_USER and EOG_PASSWORD not set. "
            "Register at https://eogdata.mines.edu/"
        )

    token = _get_token(user, password)
    headers = {"Authorization": f"Bearer {token}"}

    month_str = f"{month:02d}"
    date_str = f"{year}{month_str}"

    # Build URL — EOG structure: /v10/<year>/<YYYYMM>/<tile>/<file>.tif.gz
    filename = f"SVDNB_npp_d{date_str}_{VNL_TILE}_vcmcfg_v10_c20240305164038.cf_cvg.tif.gz"
    url = f"{EOG_BASE}/{year}/{date_str}/{VNL_TILE}/{filename}"

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # Download to temp file
    with tempfile.NamedTemporaryFile(suffix=".tif.gz", delete=False) as tmp:
        tmp_gz = tmp.name

    try:
        with requests.get(url, headers=headers, stream=True, timeout=120) as resp:
            if resp.status_code == 404:
                # Try alternative filename patterns
                raise FileNotFoundError(f"VNL tile not found at {url}")
            resp.raise_for_status()
            with open(tmp_gz, "wb") as fh:
                for chunk in resp.iter_content(chunk_size=65536):
                    fh.write(chunk)

        # Decompress
        tmp_tif = tmp_gz.replace(".tif.gz", ".tif")
        with gzip.open(tmp_gz, "rb") as gz_in:
            with open(tmp_tif, "wb") as tif_out:
                shutil.copyfileobj(gz_in, tif_out)

        # Optionally crop
        if crop_bbox:
            import rasterio as rio
            from rasterio.mask import mask as rio_mask
            import json
            geom = {
                "type": "Polygon",
                "coordinates": [[
                    [crop_bbox[0], crop_bbox[1]],
                    [crop_bbox[2], crop_bbox[1]],
                    [crop_bbox[2], crop_bbox[3]],
                    [crop_bbox[0], crop_bbox[3]],
                    [crop_bbox[0], crop_bbox[1]],
                ]],
            }
            with rio.open(tmp_tif) as src:
                from rasterio.warp import transform_geom
                from rasterio.crs import CRS
                geom_native = transform_geom(CRS.from_epsg(4326), src.crs, geom)
                arr, transform = rio_mask(src, [geom_native], crop=True)
                meta = src.meta.copy()
            meta.update(height=arr.shape[1], width=arr.shape[2], transform=transform)
            with rio.open(output_path, "w", **meta) as dst:
                dst.write(arr)
        else:
            shutil.move(tmp_tif, output_path)

    finally:
        for p in [tmp_gz]:
            if os.path.exists(p):
                os.unlink(p)

    return output_path
