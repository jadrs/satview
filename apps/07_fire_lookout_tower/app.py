"""Fire Lookout Tower — FastAPI web application.

Serves a Leaflet.js interactive fire lookout dashboard.

Run:
    uvicorn app:app --host 0.0.0.0 --port 8001
"""

import json
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

app = FastAPI(title="Fire Lookout Tower")

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


def _load(path, default=None):
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return default or {}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    state = _load(os.path.join(DATA_DIR, "state.json"), {})
    return templates.TemplateResponse("lookout.html", {"request": request, "state": state})


@app.get("/api/state")
async def api_state():
    return JSONResponse(_load(os.path.join(DATA_DIR, "state.json"), {}))


@app.get("/api/fires.geojson")
async def api_fires():
    return JSONResponse(_load(os.path.join(DATA_DIR, "fires.geojson"),
                               {"type": "FeatureCollection", "features": []}))
