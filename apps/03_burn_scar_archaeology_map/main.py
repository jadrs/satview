#!/usr/bin/env python3
"""Burn Scar Archaeology Map — main entry point.

Detects burn scars for each known fire event in the Paravachasca valley using
dNBR analysis, assembles a multi-year fire history GeoTIFF, and renders
visualization maps.

Known fire events are embedded here based on doc/paravachasca_fire_history.md.
Edit FIRE_EVENTS to add or adjust events.

Usage
-----
    python main.py --loc 26_paravachasca_cordoba --mode strata
    python main.py --mode all  # render all four visualization modes
    python main.py --list-events  # show known fire events
    python main.py --help
"""

import argparse
import os
import sys
from datetime import datetime

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger

from burn_detect import detect_event
from burn_raster import build_fire_history_raster
from burn_map import render_strata, render_severity, render_count, render_years_since


# Known fire events in the Paravachasca valley
# Source: doc/paravachasca_fire_history.md
FIRE_EVENTS = [
    {
        "name": "Paravachasca_2015",
        "start": datetime(2015, 9, 1),
        "end": datetime(2015, 9, 30),
    },
    {
        "name": "Paravachasca_2017",
        "start": datetime(2017, 9, 1),
        "end": datetime(2017, 10, 15),
    },
    {
        "name": "Paravachasca_2018",
        "start": datetime(2018, 9, 1),
        "end": datetime(2018, 10, 15),
    },
    {
        "name": "Paravachasca_2019",
        "start": datetime(2019, 9, 1),
        "end": datetime(2019, 10, 31),
    },
    {
        "name": "Paravachasca_2020_catastrophic",
        "start": datetime(2020, 9, 6),
        "end": datetime(2020, 10, 15),
    },
    {
        "name": "Paravachasca_2022",
        "start": datetime(2022, 9, 1),
        "end": datetime(2022, 10, 15),
    },
]


def main(args=None):
    parser = argparse.ArgumentParser(
        description="Build and visualize the Paravachasca fire history from Sentinel-2 dNBR."
    )
    parser.add_argument("--loc", default="26_paravachasca_cordoba")
    parser.add_argument(
        "--mode", default="strata",
        choices=["strata", "severity", "count", "years_since", "all"],
        help="Visualization mode (default: strata)",
    )
    parser.add_argument("--dnbr-threshold", type=float, default=0.27,
                        help="Minimum dNBR for burn classification (default: 0.27)")
    parser.add_argument("--min-clear", type=float, default=0.60)
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--config", default=None)
    parser.add_argument("--list-events", action="store_true",
                        help="Print known fire events and exit")
    args = parser.parse_args(args)

    if args.list_events:
        print("Known fire events:")
        for e in FIRE_EVENTS:
            print(f"  {e['name']}: {e['start'].date()} – {e['end'].date()}")
        return

    load_dotenv()
    cfg = load_config(args.config)
    logger = get_logger("burn_map")

    output_dir = args.output_dir or os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)

    cache_root = cfg["paths"]["cache"]

    # Detect burn scars for each event
    logger.info(f"Processing {len(FIRE_EVENTS)} fire events…")
    detected_events = []
    for event in FIRE_EVENTS:
        logger.info(f"  Analyzing {event['name']}…")
        result = detect_event(
            fire_name=event["name"],
            fire_start=event["start"],
            fire_end=event["end"],
            cache_root=cache_root,
            loc_id=args.loc,
            dnbr_threshold=args.dnbr_threshold,
            min_clear=args.min_clear,
        )
        if result is None:
            logger.warning(f"  No suitable imagery found for {event['name']}, skipping.")
        else:
            detected_events.append(result)
            logger.info(
                f"  {event['name']}: burn_area={result['burn_area_fraction']:.1%}, "
                f"mean_dNBR={result['mean_dnbr']:.3f}"
            )

    if not detected_events:
        logger.error("No fire events could be processed. Download more Sentinel-2 data.")
        sys.exit(1)

    # Build fire history raster
    raster_path = os.path.join(output_dir, f"fire_history_{args.loc}.tif")
    logger.info(f"Building 7-band fire history raster → {raster_path}")
    build_fire_history_raster(detected_events, raster_path)

    # Render visualizations
    modes = ["strata", "severity", "count", "years_since"] if args.mode == "all" else [args.mode]

    for mode in modes:
        out_png = os.path.join(output_dir, f"burn_{mode}_{args.loc}.png")
        logger.info(f"Rendering {mode} → {out_png}")
        if mode == "strata":
            render_strata(detected_events, out_png, dpi=args.dpi)
        elif mode == "severity":
            render_severity(raster_path, out_png, dpi=args.dpi)
        elif mode == "count":
            render_count(raster_path, out_png, dpi=args.dpi)
        elif mode == "years_since":
            render_years_since(raster_path, out_png, dpi=args.dpi)
        logger.info(f"Saved {out_png}")

    logger.info("Done.")


if __name__ == "__main__":
    main()
