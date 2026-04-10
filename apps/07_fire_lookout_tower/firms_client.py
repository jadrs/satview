"""NASA FIRMS active fire API client.

Downloads near-real-time VIIRS SNPP active fire detections (375m, ~3h latency)
from the FIRMS CSV API and filters them to an area of interest.

API key registration: https://firms.modaps.eosdis.nasa.gov/api/area/

Environment variables:
    NASA_FIRMS_MAP_KEY — required (free registration)
"""

import csv
import io
import math
import os

import requests

FIRMS_BASE = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
DEFAULT_SOURCE = "VIIRS_SNPP_NRT"
DEFAULT_DAYS = 1


def _point_in_bbox(lat, lon, bbox):
    """Check if (lat, lon) is inside bounding box [west, south, east, north]."""
    w, s, e, n = bbox
    return s <= lat <= n and w <= lon <= e


def fetch_active_fires(
    bbox,
    days: int = DEFAULT_DAYS,
    source: str = DEFAULT_SOURCE,
    map_key: str = None,
) -> list:
    """Fetch active fire detections from NASA FIRMS for a bounding box.

    Parameters
    ----------
    bbox:
        [west_lon, south_lat, east_lon, north_lat] in WGS84 degrees.
    days:
        Number of past days to fetch (1–10).
    source:
        FIRMS product: ``"VIIRS_SNPP_NRT"``, ``"VIIRS_NOAA20_NRT"``, etc.
    map_key:
        FIRMS map key.  If ``None``, reads from ``NASA_FIRMS_MAP_KEY``.

    Returns
    -------
    list of dict
        Each dict has keys: ``latitude``, ``longitude``, ``bright_ti4``,
        ``frp``, ``acq_date``, ``acq_time``, ``confidence``, ``daynight``.
        Returns an empty list if no fires are detected.
    """
    key = map_key or os.environ.get("NASA_FIRMS_MAP_KEY")
    if not key:
        raise ValueError(
            "NASA_FIRMS_MAP_KEY not set. Register at "
            "https://firms.modaps.eosdis.nasa.gov/api/area/"
        )

    w, s, e, n = bbox
    area_coords = f"{w},{s},{e},{n}"

    url = f"{FIRMS_BASE}/{key}/{source}/{area_coords}/{days}"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()

    reader = csv.DictReader(io.StringIO(resp.text))
    fires = []
    for row in reader:
        try:
            lat = float(row.get("latitude", row.get("lat", 0)))
            lon = float(row.get("longitude", row.get("lon", 0)))
            frp = float(row.get("frp", 0) or 0)
            fires.append({
                "latitude": lat,
                "longitude": lon,
                "bright_ti4": float(row.get("bright_ti4", 0) or 0),
                "frp": frp,
                "acq_date": row.get("acq_date", ""),
                "acq_time": row.get("acq_time", ""),
                "confidence": row.get("confidence", ""),
                "daynight": row.get("daynight", ""),
            })
        except (ValueError, KeyError):
            continue

    return fires


def fires_to_geojson(fires: list) -> dict:
    """Convert a list of fire detections to a GeoJSON FeatureCollection."""
    features = []
    for f in fires:
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [f["longitude"], f["latitude"]],
            },
            "properties": {
                "frp": f["frp"],
                "bright_ti4": f["bright_ti4"],
                "acq_date": f["acq_date"],
                "acq_time": f["acq_time"],
                "confidence": f["confidence"],
                "daynight": f["daynight"],
            },
        })
    return {
        "type": "FeatureCollection",
        "features": features,
    }
