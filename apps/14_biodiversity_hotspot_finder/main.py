#!/usr/bin/env python3
"""Biodiversity Hotspot Finder — main entry point.

Cross-references iNaturalist citizen science observations with NDVI/vegetation
health maps to identify biodiversity hotspots and silent losses (species decline
after fire events).

Usage
-----
    python main.py --fetch              # download iNaturalist observations
    python main.py --heatmap           # generate hex grid heatmap
    python main.py --correlation       # NDVI vs. species richness scatter
    python main.py --silent-losses     # detect post-fire species declines
    python main.py --help
"""

import argparse
import csv
import json
import math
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

from inaturalist import fetch_observations, fetch_species_counts
from hex_grid import aggregate_to_hex, spatial_join_ndvi

# Paravachasca valley bbox
BBOX = [-64.633, -31.895, -64.197, -31.505]
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
OBS_CSV = os.path.join(DATA_DIR, "observations.csv")
HEX_JSON = os.path.join(DATA_DIR, "hex_grid.json")


def fetch_and_save(date_start=None, date_end=None, max_results=5000):
    logger = get_logger("biodiversity")
    os.makedirs(DATA_DIR, exist_ok=True)
    logger.info("Fetching iNaturalist observations…")
    counts = fetch_species_counts(BBOX, date_start, date_end)
    logger.info(f"AOI totals: {counts['total_species']} species, {counts['total_observations']} obs")

    obs = fetch_observations(BBOX, date_start, date_end, max_results=max_results)
    logger.info(f"Downloaded {len(obs)} observations")

    with open(OBS_CSV, "w", newline="") as fh:
        if obs:
            writer = csv.DictWriter(fh, fieldnames=obs[0].keys())
            writer.writeheader()
            writer.writerows(obs)
    logger.info(f"Saved → {OBS_CSV}")


def build_heatmap(cfg):
    logger = get_logger("biodiversity")
    if not os.path.exists(OBS_CSV):
        logger.error("No observations found. Run --fetch first.")
        return

    import pandas as pd
    df = pd.read_csv(OBS_CSV)
    obs = df.to_dict("records")

    grid = aggregate_to_hex(obs)
    logger.info(f"Aggregated to {len(grid)} hex cells")

    # Add NDVI from most recent S2 product
    from animate import find_products, extract_date
    cache_root = cfg["paths"]["cache"]
    all_products = []
    for loc in os.listdir(cache_root):
        if os.path.isdir(os.path.join(cache_root, loc, "sentinel_2")):
            all_products.extend(find_products(os.path.join(cache_root, loc), "sentinel_2", (datetime(2023, 1, 1), datetime.utcnow())))
    if all_products:
        from satview.quality import scl_clear_fraction
        best = None; best_clear = 0.0
        for _, p in all_products:
            for name in ("SCL.tif", "SCL_20m.tif"):
                scl = os.path.join(p, name)
                if os.path.exists(scl):
                    c = scl_clear_fraction(scl)
                    if c > best_clear:
                        best_clear = c; best = p
                    break
        if best:
            grid = spatial_join_ndvi(grid, best)

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(HEX_JSON, "w") as fh:
        json.dump(grid, fh, indent=2)

    # Render matplotlib heatmap
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.colors as mcolors

        fig, ax = plt.subplots(figsize=(10, 8), facecolor="#0d1117")
        ax.set_facecolor("#0d1117")

        lats = [c["lat"] for c in grid]
        lons = [c["lon"] for c in grid]
        richness = [c["species_richness"] for c in grid]
        max_r = max(richness) if richness else 1

        sc = ax.scatter(lons, lats, c=richness, cmap="YlGn",
                        vmin=0, vmax=max_r, s=50, alpha=0.8, linewidths=0)
        ax.set_title("Biodiversity Heatmap — Paravachasca", color="white", fontsize=14)
        ax.tick_params(colors="#8b949e")
        for spine in ax.spines.values():
            spine.set_edgecolor("#30363d")
        cbar = fig.colorbar(sc, ax=ax, fraction=0.03)
        cbar.set_label("Species richness", color="white")
        cbar.ax.yaxis.set_tick_params(labelcolor="white")
        cbar.outline.set_edgecolor("#30363d")

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        out = os.path.join(OUTPUT_DIR, "biodiversity_heatmap.png")
        fig.tight_layout()
        fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="#0d1117")
        plt.close(fig)
        logger.info(f"Saved: {out}")
    except ImportError:
        logger.warning("matplotlib not available; skipping visualization")


def main(args=None):
    parser = argparse.ArgumentParser(description="Biodiversity Hotspot Finder.")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--date-start", default=None)
    parser.add_argument("--date-end", default=None)
    parser.add_argument("--max-results", type=int, default=5000)
    parser.add_argument("--heatmap", action="store_true")
    parser.add_argument("--config", default=None)
    args = parser.parse_args(args)

    load_dotenv()

    if args.fetch:
        fetch_and_save(args.date_start, args.date_end, args.max_results)

    if args.heatmap:
        cfg = load_config(args.config)
        build_heatmap(cfg)

    if not any([args.fetch, args.heatmap]):
        parser.print_help()


if __name__ == "__main__":
    main()
