"""Sentinel-5P TROPOMI ingestor.

Downloads TROPOMI L2 products from CDSE (Copernicus Data Space Ecosystem)
using the same OAuth2 authentication as Sentinel-1/2.

Supported products:
  NO2  — Nitrogen Dioxide (5.5×3.5km)
  CO   — Carbon Monoxide (7×7km)
  AER_AI — Aerosol Index (5.5×3.5km)
  CH4  — Methane (7×7km)
  HCHO — Formaldehyde (3.5×5.5km)
"""

import os
import sys
import glob

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)


PRODUCT_TYPE_MAP = {
    "NO2":    "S5P_OFFL_L2__NO2____",
    "CO":     "S5P_OFFL_L2__CO_____",
    "AER_AI": "S5P_OFFL_L2__AER_AI_",
    "CH4":    "S5P_OFFL_L2__CH4____",
    "HCHO":   "S5P_OFFL_L2__HCHO___",
}

VARIABLE_MAP = {
    "NO2":    "/PRODUCT/nitrogendioxide_tropospheric_column",
    "CO":     "/PRODUCT/carbonmonoxide_total_column",
    "AER_AI": "/PRODUCT/aerosol_index_354_388",
    "CH4":    "/PRODUCT/methane_mixing_ratio_bias_corrected",
    "HCHO":   "/PRODUCT/formaldehyde_tropospheric_vertical_column",
}

QA_THRESHOLD = 0.75  # minimum qa_value to use


def query_cdse(
    product_type: str,
    bbox,
    date_start,
    date_end,
    access_token: str,
    max_results: int = 10,
) -> list:
    """Query CDSE OData API for S5P products.

    Parameters
    ----------
    product_type:
        One of ``"NO2"``, ``"CO"``, ``"AER_AI"``, etc.
    bbox:
        [west, south, east, north] in WGS84.
    date_start / date_end:
        datetime objects.
    access_token:
        CDSE OAuth2 token.
    max_results:
        Maximum number of results to return.

    Returns
    -------
    list of dict with keys ``id``, ``name``, ``download_url``, ``date``.
    """
    import requests
    from datetime import datetime

    type_str = PRODUCT_TYPE_MAP.get(product_type, product_type)
    w, s, e, n = bbox
    aoi_wkt = f"POLYGON(({w} {s},{e} {s},{e} {n},{w} {n},{w} {s}))"
    start_str = date_start.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    end_str = date_end.strftime("%Y-%m-%dT%H:%M:%S.000Z")

    url = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
    params = {
        "$filter": (
            f"ContentDate/Start gt {start_str} and ContentDate/Start lt {end_str}"
            f" and Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType'"
            f" and att/OData.CSC.StringAttribute/Value eq '{type_str}')"
            f" and OData.CSC.Intersects(area=geography'SRID=4326;{aoi_wkt}')"
        ),
        "$top": max_results,
        "$orderby": "ContentDate/Start desc",
    }
    headers = {"Authorization": f"Bearer {access_token}"}
    resp = requests.get(url, params=params, headers=headers, timeout=30)
    resp.raise_for_status()
    products = resp.json().get("value", [])
    return [
        {
            "id": p["Id"],
            "name": p["Name"],
            "date": p["ContentDate"]["Start"][:10],
            "download_url": f"https://download.dataspace.copernicus.eu/odata/v1/Products({p['Id']})/$value",
        }
        for p in products
    ]


def download_product(product: dict, output_dir: str, access_token: str) -> str:
    """Download a TROPOMI product zip to output_dir."""
    import requests
    import zipfile

    os.makedirs(output_dir, exist_ok=True)
    zip_path = os.path.join(output_dir, product["name"] + ".zip")

    if os.path.exists(zip_path.replace(".zip", "")):
        return zip_path.replace(".zip", "")

    headers = {"Authorization": f"Bearer {access_token}"}
    with requests.get(product["download_url"], headers=headers, stream=True, timeout=300) as resp:
        resp.raise_for_status()
        with open(zip_path, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=65536):
                fh.write(chunk)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(output_dir)
    os.unlink(zip_path)

    return os.path.join(output_dir, product["name"])
