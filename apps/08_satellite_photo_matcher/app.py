"""Satellite-Ground Truth Photo Matcher — FastAPI web application.

Upload a JPEG photo with GPS EXIF data, and the app will:
  1. Extract GPS coordinates + capture date from EXIF
  2. Find the nearest cloud-free Sentinel-2 product
  3. Extract a 128×128 pixel chip at your location
  4. Show true-color, false-color, and NDVI chips
  5. Display ERA5 weather for that date

Run:
    uvicorn app:app --host 0.0.0.0 --port 8002
"""

import io
import json
import math
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_BIN = os.path.join(_REPO_ROOT, "bin")
for p in [_REPO_ROOT, _BIN]:
    if p not in sys.path:
        sys.path.insert(0, p)

from satview.config import load_config, load_dotenv
from satview.indices import ndvi as compute_ndvi, read_band_resampled
from satview.overlays import read_era5_raster, find_era5_dir
from animate import read_bands, raster_to_frame, extract_date
from photo import extract_gps, extract_datetime
from pixel_lookup import find_nearest_product, extract_chip

from PIL import Image
import numpy as np

load_dotenv()
_CFG = None

def get_cfg():
    global _CFG
    if _CFG is None:
        _CFG = load_config()
    return _CFG


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

app = FastAPI(title="Satellite Photo Matcher")
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
app.mount("/results", StaticFiles(directory=RESULTS_DIR), name="results")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

MAX_UPLOAD_MB = 20


def _chip_to_png(chip: np.ndarray, path: str, cmap="gray"):
    """Save a 2D chip as PNG."""
    if chip is None:
        return
    valid = chip[chip != 0]
    if valid.size == 0:
        return
    lo, hi = np.percentile(valid, 1), np.percentile(valid, 99)
    if hi <= lo:
        hi = lo + 1
    normalized = ((chip - lo) / (hi - lo) * 255).clip(0, 255).astype(np.uint8)
    Image.fromarray(normalized).convert("RGB").save(path)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/match")
async def match(request: Request, file: UploadFile = File(...)):
    cfg = get_cfg()
    cache_root = cfg["paths"]["cache"]

    # File size check
    content = await file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        return JSONResponse({"error": f"File too large (max {MAX_UPLOAD_MB} MB)"}, status_code=400)

    # Save upload temporarily
    job_id = str(uuid.uuid4())
    job_dir = os.path.join(RESULTS_DIR, job_id)
    os.makedirs(job_dir, exist_ok=True)
    upload_path = os.path.join(job_dir, "upload.jpg")
    with open(upload_path, "wb") as fh:
        fh.write(content)

    # Extract GPS
    gps = extract_gps(upload_path)
    if gps is None:
        return JSONResponse({"error": "No GPS data found in the photo EXIF. "
                             "Make sure location services were enabled when the photo was taken."})

    lat, lon = gps
    photo_dt = extract_datetime(upload_path) or datetime.utcnow()

    # Find nearest S2 product
    product_dir = find_nearest_product(cache_root, photo_dt)
    if product_dir is None:
        return JSONResponse({"error": "No Sentinel-2 product found near photo date. "
                             "Download more satellite data for this time period."})

    product_date = extract_date(product_dir)

    # Extract chips
    true_color_chip = None
    ndvi_chip = None

    # True color chip (composite)
    raster = read_bands(product_dir, ["B04.tif", "B03.tif", "B02.tif"])
    if raster is not None:
        img = raster_to_frame(raster, True)
        # Find pixel location
        from pixel_lookup import latlon_to_pixel
        b04_path = None
        import glob as _glob
        matches = _glob.glob(os.path.join(product_dir, "B04.tif"))
        if matches:
            b04_path = matches[0]
            pixel = latlon_to_pixel(lat, lon, b04_path)
            if pixel:
                row, col = pixel
                # Crop chip in image space
                r_frac = row / raster.shape[1]
                c_frac = col / raster.shape[2]
                px = int(c_frac * img.width)
                py = int(r_frac * img.height)
                r = 64
                box = (max(0, px - r), max(0, py - r),
                       min(img.width, px + r), min(img.height, py + r))
                chip_img = img.crop(box)
                chip_img.save(os.path.join(job_dir, "true_color_chip.png"))

    # NDVI chip
    nir_chip = extract_chip(lat, lon, product_dir, "B08.tif", radius_px=64)
    red_chip = extract_chip(lat, lon, product_dir, "B04.tif", radius_px=64)
    if nir_chip is not None and red_chip is not None:
        if nir_chip.shape == red_chip.shape:
            ndvi_arr = compute_ndvi(nir_chip, red_chip)
            # NDVI as RdYlGn: -1=red, 0=yellow, +1=green
            norm = ((ndvi_arr + 1) / 2.0 * 255).clip(0, 255).astype(np.uint8)
            ndvi_rgb = np.stack([255 - norm, norm, np.zeros_like(norm)], axis=-1).astype(np.uint8)
            Image.fromarray(ndvi_rgb).save(os.path.join(job_dir, "ndvi_chip.png"))

    # Point NDVI value
    ndvi_val = None
    if nir_chip is not None and red_chip is not None:
        center = (nir_chip.shape[0] // 2, nir_chip.shape[1] // 2)
        nr = float(nir_chip[center]) if nir_chip[center] != 0 else None
        rd = float(red_chip[center]) if red_chip[center] != 0 else None
        if nr is not None and rd is not None and (nr + rd) > 0:
            ndvi_val = round((nr - rd) / (nr + rd), 4)

    # ERA5 weather
    weather = {}
    era5_dir = find_era5_dir(product_dir, cache_root)
    if era5_dir:
        for var, scale in [("t2m", 1.0), ("tp", 1000.0), ("wind_speed", 1.0)]:
            arr = read_era5_raster(era5_dir, var, (4, 4))
            if arr is not None:
                weather[var] = round(float(arr.mean()) * scale, 2)

    result = {
        "job_id": job_id,
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "photo_date": photo_dt.strftime("%Y-%m-%d"),
        "satellite_date": product_date.strftime("%Y-%m-%d") if product_date else None,
        "ndvi": ndvi_val,
        "weather": weather,
        "chips": {
            "true_color": os.path.exists(os.path.join(job_dir, "true_color_chip.png")),
            "ndvi": os.path.exists(os.path.join(job_dir, "ndvi_chip.png")),
        },
    }

    with open(os.path.join(job_dir, "result.json"), "w") as fh:
        json.dump(result, fh, indent=2)

    return JSONResponse(result)


@app.get("/result/{job_id}/{filename}")
async def get_result_file(job_id: str, filename: str):
    path = os.path.join(RESULTS_DIR, job_id, filename)
    if not os.path.exists(path):
        return JSONResponse({"error": "Not found"}, status_code=404)
    return FileResponse(path)
