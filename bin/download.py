"""Download satellite imagery and crop/merge bands to location polygons.

Usage examples:

    # Download Sentinel-2 data for a location
    python bin/download.py LP 20230101 20231231 --mission sentinel_2

    # Download both missions with temporal decimation
    python bin/download.py LP 20230101 20231231 --mission sentinel_1 sentinel_2 --decimation 7d

    # Download with retry-until-complete for Sentinel products
    python bin/download.py LP 20230101 20231231 --mission sentinel_2 --retry-until-complete
"""

import argparse

import json

import os

import sys

import glob

from datetime import datetime

from satview.config import load_config, load_dotenv
from satview.logging import get_logger


def _parse_date(s, label):
    """Parse and validate a YYYYMMDD date string."""
    try:
        return datetime.strptime(s, "%Y%m%d")
    except ValueError:
        raise SystemExit(f"invalid {label} date '{s}': expected YYYYMMDD format")


def _dates_from_manifest(manifest_path: str):
    """Return (date_start, date_end, sentinel_dates) read from a manifest file.

    sentinel_dates is a sorted list of YYYYMMDD strings extracted from the
    product paths stored in the manifest.
    """
    with open(manifest_path) as fh:
        data = json.load(fh)

    sentinel_dates = []
    for pr in data.get("products", []):
        # product basename ends with the date, e.g. SENTINEL_L2A_20230115
        basename = os.path.splitext(os.path.basename(pr.rstrip("/")))[0]
        parts = basename.split("_")
        if parts:
            sentinel_dates.append(parts[-1][:8])

    sentinel_dates = sorted(set(sentinel_dates))
    return data.get("date_start"), data.get("date_end"), sentinel_dates


def main(args):
    load_dotenv()
    logger = get_logger("download")

    # Load manifest early so its dates can fill in missing CLI args
    manifest_sentinel_dates = None
    if getattr(args, "manifest", None):
        m_date_start, m_date_end, manifest_sentinel_dates = _dates_from_manifest(args.manifest)
        if not args.date_start:
            args.date_start = m_date_start
        if not args.date_end:
            args.date_end = m_date_end
        logger.info(
            "manifest: %s — %d sentinel dates loaded",
            args.manifest, len(manifest_sentinel_dates),
        )

    # validate dates
    if not args.date_start or not args.date_end:
        raise SystemExit("date_start and date_end are required (or provide a --manifest that contains them)")
    d_start = _parse_date(args.date_start, "start")
    d_end = _parse_date(args.date_end, "end")
    if d_start > d_end:
        raise SystemExit(
            f"start date {args.date_start} is after end date {args.date_end}"
        )

    # read config file
    cfg = load_config(getattr(args, 'config', None))

    loc_files = glob.glob(
        os.path.join(
            cfg["paths"]["locations"],
            args.loc_id + "*.geojson"
        )
    )
    if len(loc_files) != 1:
        raise RuntimeError(f"{args.loc_id} is not a valid location ID")

    location = os.path.splitext(os.path.basename(loc_files[0]))[0]

    logger.info("location: %s", location)

    # Build ingestors only for the requested missions.  Sentinel ingestors
    # require the sentinelsat package (pip install 'satview[sentinel]').
    from satview.ingestors import Sentinel1Ingestor, Sentinel2Ingestor, ERA5LandIngestor
    sentinel_ingestors = {}
    if "sentinel_1" in args.mission:
        sentinel_ingestors["sentinel_1"] = Sentinel1Ingestor(cfg)
    if "sentinel_2" in args.mission:
        sentinel_ingestors["sentinel_2"] = Sentinel2Ingestor(cfg)

    any_products = False
    retry = getattr(args, 'retry_until_complete', False)
    decimation = getattr(args, 'decimation', None)
    cleanup = getattr(args, 'cleanup', False)
    streaming = getattr(args, 'streaming', False)
    dry_run = getattr(args, 'dry_run', False)

    # Phase 1: run Sentinel ingestors and collect acquisition dates
    sentinel_dates = []
    for mission, ingestor in sentinel_ingestors.items():
        logger.info("%s - downloading data", location)

        products = ingestor.get(
            location, (args.date_start, args.date_end),
            retry_until_complete=retry,
            decimation=decimation,
            cleanup=cleanup,
            streaming=streaming,
            dry_run=dry_run,
        )

        if products == []:
            logger.warning(
                f"There are no {mission} products for {location} in the "
                f"range {args.date_start}-{args.date_end}.")
            continue

        any_products = True

        # collect dates for temporal alignment with ERA5-Land
        for pr in products:
            sentinel_dates.append(ingestor._parse_date(pr))

        # add full path
        _, cache_path = ingestor.paths(location)
        full_products = [os.path.join(cache_path, pr) for pr in products]

        logger.info(
            "%s - %d %s products downloaded and processed",
            location, len(full_products), mission,
        )

        # write manifest so animate.py can reproduce exactly this product list
        manifest_path = os.path.join(
            cache_path, f"manifest_{args.date_start}_{args.date_end}.json"
        )
        manifest = {
            "location": location,
            "mission": mission,
            "date_start": args.date_start,
            "date_end": args.date_end,
            "decimation": getattr(args, "decimation", None),
            "products": full_products,
        }
        with open(manifest_path, "w") as fh:
            json.dump(manifest, fh, indent=2)
        logger.info("manifest written: %s", manifest_path)

    # Phase 2: ERA5-Land — align with Sentinel acquisition dates when available
    if "era5_land" in args.mission:
        logger.info("%s - downloading ERA5-Land weather data", location)
        era5_ingestor = ERA5LandIngestor(cfg)

        # Priority: manifest dates > dates collected from phase-1 Sentinel run > daily
        if manifest_sentinel_dates is not None:
            aligned_dates = manifest_sentinel_dates
        elif sentinel_dates:
            aligned_dates = sorted(set(sentinel_dates))
        else:
            aligned_dates = None

        products = era5_ingestor.get(
            location,
            (args.date_start, args.date_end),
            sentinel_dates=aligned_dates,
        )

        if products == []:
            logger.warning(
                f"There are no era5_land products for {location} in the "
                f"range {args.date_start}-{args.date_end}.")
        else:
            any_products = True
            _, cache_path = era5_ingestor.paths(location)
            full_products = [os.path.join(cache_path, pr) for pr in products]

            logger.info(
                "%s - %d era5_land products processed",
                location, len(full_products),
            )

            manifest_path = os.path.join(
                cache_path, f"manifest_{args.date_start}_{args.date_end}.json"
            )
            manifest = {
                "location": location,
                "mission": "era5_land",
                "date_start": args.date_start,
                "date_end": args.date_end,
                "aligned_to": "sentinel" if aligned_dates else "daily",
                "products": full_products,
            }
            with open(manifest_path, "w") as fh:
                json.dump(manifest, fh, indent=2)
            logger.info("manifest written: %s", manifest_path)

    if not any_products:
        logger.error("no products found for any mission")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Download satellite imagery and crop/merge bands to location polygons.",
        add_help=True,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("loc_id", help="location ID (first chars of the .geojson file in resources/locations/)", type=str)
    parser.add_argument("date_start", help="start date (YYYYMMDD); inferred from --manifest when omitted", type=str, nargs="?", default=None)
    parser.add_argument("date_end", help="end date (YYYYMMDD); inferred from --manifest when omitted", type=str, nargs="?", default=None)
    parser.add_argument("--manifest", help="path to a Sentinel manifest JSON; ERA5-Land will be downloaded only for the dates recorded in it", type=str)
    parser.add_argument("--mission", help="satellite mission(s)", nargs="+", choices=["sentinel_1", "sentinel_2", "era5_land"], default=["sentinel_1", "sentinel_2"])
    parser.add_argument("--decimation", help="temporal decimation (e.g. '7d', '2w', '1m')", type=str)
    parser.add_argument("--retry-until-complete", help="keep retrying downloads until all available products are on disk", action="store_true")
    parser.add_argument("--cleanup", help="delete zip files after processing to free disk space", action="store_true")
    parser.add_argument("--streaming", help="download, process, and delete each date group before moving to the next (reduces peak disk usage)", action="store_true")
    parser.add_argument("--config", help="path to config.json (default: env SATVIEW_CONFIG or ./config.json)", type=str)
    parser.add_argument("--dry-run", action="store_true", default=False, dest="dry_run",
                        help="query catalogue and print what would be downloaded, without downloading")
    args = parser.parse_args()
    main(args)
