"""iNaturalist API client for observation and species count queries.

No authentication required for read-only access.
Rate limit: 100 requests/minute.

Docs: https://api.inaturalist.org/v1/docs/
"""

import time
from datetime import datetime

import requests

INAT_BASE = "https://api.inaturalist.org/v1"
PAGE_SIZE = 200
RATE_LIMIT_DELAY = 0.7  # seconds between requests to stay under 100 req/min


def fetch_observations(
    bbox,
    date_start: str = None,
    date_end: str = None,
    quality_grade: str = "research",
    max_results: int = 5000,
) -> list:
    """Fetch observations within a bounding box.

    Parameters
    ----------
    bbox:
        [west, south, east, north] in WGS84 decimal degrees.
    date_start / date_end:
        ISO date strings like ``"2020-01-01"``.
    quality_grade:
        ``"research"``, ``"needs_id"``, or ``"casual"``.
    max_results:
        Maximum total observations to fetch (paginated).

    Returns
    -------
    list of dict with keys: ``id``, ``lat``, ``lon``, ``taxon_name``,
    ``taxon_id``, ``iconic_taxon``, ``observed_on``, ``quality_grade``.
    """
    w, s, e, n = bbox
    observations = []
    page = 1

    while len(observations) < max_results:
        params = {
            "nelat": n, "nelng": e, "swlat": s, "swlng": w,
            "quality_grade": quality_grade,
            "per_page": PAGE_SIZE,
            "page": page,
            "order": "asc",
            "order_by": "observed_on",
        }
        if date_start:
            params["d1"] = date_start
        if date_end:
            params["d2"] = date_end

        resp = requests.get(f"{INAT_BASE}/observations", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results", [])

        if not results:
            break

        for obs in results:
            lat = obs.get("location", "").split(",")[0] if obs.get("location") else None
            lon = obs.get("location", "").split(",")[1] if obs.get("location") and "," in obs.get("location", "") else None
            if lat is None or lon is None:
                continue
            try:
                lat, lon = float(lat), float(lon)
            except ValueError:
                continue

            taxon = obs.get("taxon") or {}
            observations.append({
                "id": obs.get("id"),
                "lat": lat,
                "lon": lon,
                "taxon_name": taxon.get("name", "Unknown"),
                "taxon_id": taxon.get("id"),
                "iconic_taxon": taxon.get("iconic_taxon_name", ""),
                "observed_on": obs.get("observed_on", ""),
                "quality_grade": obs.get("quality_grade", ""),
            })

        if len(results) < PAGE_SIZE:
            break

        page += 1
        time.sleep(RATE_LIMIT_DELAY)

    return observations[:max_results]


def fetch_species_counts(
    bbox,
    date_start: str = None,
    date_end: str = None,
    quality_grade: str = "research",
) -> dict:
    """Fetch species richness count for a bounding box.

    Returns
    -------
    dict with keys ``total_species``, ``total_observations``.
    """
    w, s, e, n = bbox
    params = {
        "nelat": n, "nelng": e, "swlat": s, "swlng": w,
        "quality_grade": quality_grade,
        "per_page": 1,
    }
    if date_start:
        params["d1"] = date_start
    if date_end:
        params["d2"] = date_end

    # Species count endpoint
    resp_sp = requests.get(f"{INAT_BASE}/observations/species_counts", params=params, timeout=30)
    resp_sp.raise_for_status()
    sp_data = resp_sp.json()

    # Observation count
    resp_obs = requests.get(f"{INAT_BASE}/observations", params=params, timeout=30)
    resp_obs.raise_for_status()
    obs_data = resp_obs.json()

    return {
        "total_species": sp_data.get("total_results", 0),
        "total_observations": obs_data.get("total_results", 0),
    }
