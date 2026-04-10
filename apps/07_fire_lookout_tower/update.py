#!/usr/bin/env python3
"""Fire Lookout Tower — cron update script.

Runs every 3–6 hours:
  1. Reads latest ERA5-Land weather (or reuses cached)
  2. Computes Canadian FWI components
  3. Fetches NASA FIRMS active fire detections
  4. Writes state.json with current conditions
  5. Sends Telegram alert if fire detected in AOI (rate-limited)

Schedule:
    0 */3 * * *  SATVIEW_CONFIG=... python3 /path/to/update.py
"""

import json
import math
import os
import sys
from datetime import datetime, timedelta

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.logging import get_logger
from satview.overlays import read_era5_raster, find_era5_dir
from animate import find_products, extract_date

from fwi import FWICalculator, DANGER_COLORS
from firms_client import fetch_active_fires, fires_to_geojson

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
STATE_FILE = os.path.join(DATA_DIR, "state.json")
FIRES_FILE = os.path.join(DATA_DIR, "fires.geojson")
ALERT_LOG = os.path.join(DATA_DIR, "alert_log.json")

# Paravachasca AOI bounding box [W, S, E, N]
AOI_BBOX = [-64.633, -31.895, -64.197, -31.505]


def _load_json(path, default=None):
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return default or {}


def _save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(data, fh, indent=2, default=str)


def _get_era5_weather(cache_root, loc_id, target_date, logger):
    """Read ERA5 weather for the closest product to target_date."""
    products = find_products(os.path.join(cache_root, loc_id), "sentinel_2", (
        target_date - timedelta(days=5), target_date
    ))
    era5_dir = None
    for _, p in sorted(products, key=lambda x: abs((x[0] - target_date).days)):
        d = find_era5_dir(p, cache_root)
        if d:
            era5_dir = d
            break

    if era5_dir is None:
        # Try direct ERA5 cache
        era5_cache = os.path.join(cache_root, loc_id, "era5_land")
        import glob
        dirs = sorted(glob.glob(os.path.join(era5_cache, "*")))
        if dirs:
            era5_dir = dirs[-1]

    if era5_dir is None:
        logger.warning("No ERA5 data found; using default FWI inputs.")
        return None

    weather = {}
    for var, scale in [("t2m", 1.0), ("relative_humidity", 1.0),
                        ("wind_speed", 3.6), ("tp", 1000.0)]:  # tp: m→mm, wind: m/s→km/h
        arr = read_era5_raster(era5_dir, var, (10, 10))
        if arr is not None:
            weather[var] = float(arr.mean()) * scale

    return weather


def _send_telegram_alert(token, chat_id, message, logger):
    """Send a Telegram message. Returns True on success."""
    if not token or not chat_id:
        return False
    try:
        import requests
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        resp = requests.post(url, data={"chat_id": chat_id, "text": message}, timeout=10)
        return resp.status_code == 200
    except Exception as exc:
        logger.warning(f"Telegram alert failed: {exc}")
        return False


def _should_alert(fire_count, logger):
    """Rate-limit alerts to max 1 per day."""
    log = _load_json(ALERT_LOG, {"last_alert": None, "count": 0})
    if log.get("last_alert"):
        last = datetime.fromisoformat(log["last_alert"])
        if (datetime.utcnow() - last).total_seconds() < 86400:
            logger.info("Telegram alert suppressed (< 24h since last).")
            return False
    return fire_count > 0


def run(cfg, loc_id="26_paravachasca_cordoba"):
    logger = get_logger("lookout_update")
    now = datetime.utcnow()
    cache_root = cfg["paths"]["cache"]
    firms_key = os.environ.get("NASA_FIRMS_MAP_KEY")
    telegram_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    telegram_chat = os.environ.get("TELEGRAM_CHAT_ID")

    # ---- FWI computation ----
    logger.info("Computing FWI…")
    weather = _get_era5_weather(cache_root, loc_id, now.date(), logger)

    prev_state = _load_json(STATE_FILE, {})
    fwi_calc = FWICalculator(
        ffmc0=prev_state.get("ffmc", 85.0),
        dmc0=prev_state.get("dmc", 6.0),
        dc0=prev_state.get("dc", 15.0),
    )

    if weather:
        fwi_result = fwi_calc.update(
            temp=weather.get("t2m", 20.0),
            rh=weather.get("relative_humidity", 50.0),
            wind=weather.get("wind_speed", 10.0),
            rain=weather.get("tp", 0.0),
            month=now.month,
        )
    else:
        fwi_result = {"fwi": 0, "danger_class": 0, "danger_label": "Unknown"}

    # ---- FIRMS fire detections ----
    fires = []
    if firms_key:
        logger.info("Fetching FIRMS active fires…")
        try:
            fires = fetch_active_fires(AOI_BBOX, days=1, map_key=firms_key)
        except Exception as exc:
            logger.warning(f"FIRMS fetch failed: {exc}")
    else:
        logger.warning("NASA_FIRMS_MAP_KEY not set; skipping fire detection.")

    fire_geojson = fires_to_geojson(fires)
    _save_json(FIRES_FILE, fire_geojson)

    # ---- State update ----
    state = {
        "updated_at": now.isoformat(),
        "location": loc_id,
        "fwi": fwi_result,
        "weather": weather or {},
        "fire_count": len(fires),
        "fires_active": len(fires) > 0,
        "danger_color": DANGER_COLORS.get(fwi_result.get("danger_label", "Low"), "#22c55e"),
        "ffmc": fwi_calc.ffmc,
        "dmc": fwi_calc.dmc,
        "dc": fwi_calc.dc,
    }
    _save_json(STATE_FILE, state)

    # ---- Telegram alert ----
    if _should_alert(len(fires), logger):
        msg = (
            f"🔥 FIRE ALERT — {loc_id}\n"
            f"{len(fires)} active fire detection(s) detected by VIIRS.\n"
            f"FWI: {fwi_result.get('fwi', 0):.1f} ({fwi_result.get('danger_label', '?')})\n"
            f"Updated: {now.strftime('%Y-%m-%d %H:%M')} UTC"
        )
        if _send_telegram_alert(telegram_token, telegram_chat, msg, logger):
            _save_json(ALERT_LOG, {"last_alert": now.isoformat(), "count": 1})
            logger.info("Telegram fire alert sent.")

    logger.info(
        f"FWI={fwi_result.get('fwi', 0):.1f} ({fwi_result.get('danger_label')}), "
        f"fires={len(fires)}"
    )


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Update fire lookout state.")
    parser.add_argument("--loc", default="26_paravachasca_cordoba")
    parser.add_argument("--config", default=None)
    args = parser.parse_args()
    load_dotenv()
    cfg = load_config(args.config)
    run(cfg, args.loc)


if __name__ == "__main__":
    main()
