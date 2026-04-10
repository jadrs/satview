"""NDVI Anomaly Dashboard — FastAPI web application.

Serves a single-page dashboard showing the current NDVI anomaly for the
Paravachasca AOI versus a 9-year seasonal baseline.

Run:
    uvicorn app:app --host 0.0.0.0 --port 8000

Or (development):
    uvicorn app:app --reload
"""

import json
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
STATE_FILE = os.path.join(DATA_DIR, "state.json")
TIMESERIES_FILE = os.path.join(DATA_DIR, "timeseries.json")

app = FastAPI(title="NDVI Anomaly Dashboard")

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


def _load_json(path: str, default=None):
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return default


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    state = _load_json(STATE_FILE, {})
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "state": state},
    )


@app.get("/api/state")
async def api_state():
    state = _load_json(STATE_FILE, {"status": "No data", "z_score": None})
    return JSONResponse(state)


@app.get("/api/timeseries")
async def api_timeseries():
    ts = _load_json(TIMESERIES_FILE, {"ndvi": [], "era5": []})
    return JSONResponse(ts)
