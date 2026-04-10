"""Assemble a multi-layer fire history GeoTIFF from detected burn events.

The output raster has 7 bands:
  Band 1: burn_count          — number of times this pixel has burned
  Band 2: years_since_last    — years since most recent fire (0 if never)
  Band 3: last_burn_year      — year of most recent fire (0 if never)
  Band 4: last_dnbr           — dNBR of most recent fire (0 if never)
  Band 5: max_dnbr            — maximum dNBR across all fires
  Band 6: inter_fire_interval — mean years between successive fires (0 if <2)
  Band 7: first_burn_year     — year of first recorded fire (0 if never)
"""

import os
from datetime import datetime

import numpy as np
import rasterio as rio
from rasterio.transform import from_bounds


REF_YEAR = datetime.utcnow().year

BAND_NAMES = [
    "burn_count",
    "years_since_last",
    "last_burn_year",
    "last_dnbr",
    "max_dnbr",
    "inter_fire_interval",
    "first_burn_year",
]


def build_fire_history_raster(events: list, output_path: str, template_raster: str = None):
    """Build a 7-band fire history GeoTIFF.

    Parameters
    ----------
    events:
        List of event dicts from ``burn_detect.detect_event()``.
        Each must have keys: ``year``, ``dnbr``, ``burn_mask``, ``nodata_mask``.
    output_path:
        Path for the output GeoTIFF.
    template_raster:
        Path to a reference GeoTIFF used for spatial extent and CRS.
        If ``None``, the first event's raster shape is used with a dummy transform.

    Returns
    -------
    str
        Path to the written file.
    """
    if not events:
        raise ValueError("No events provided.")

    # Determine raster shape and georeference
    ref_event = events[0]
    h, w = ref_event["dnbr"].shape

    if template_raster and os.path.exists(template_raster):
        with rio.open(template_raster) as src:
            transform = src.transform
            crs = src.crs
            h, w = src.height, src.width
    else:
        transform = from_bounds(0, 0, 1, 1, w, h)
        crs = "EPSG:32720"

    # Initialise output arrays
    burn_count = np.zeros((h, w), dtype=np.float32)
    last_burn_year = np.zeros((h, w), dtype=np.float32)
    last_dnbr = np.zeros((h, w), dtype=np.float32)
    max_dnbr = np.zeros((h, w), dtype=np.float32)
    first_burn_year = np.zeros((h, w), dtype=np.float32)
    # Store year stacks for interval computation
    fire_years = {(r, c): [] for r in range(h) for c in range(w)
                  if False}  # Lazy: build from events

    # Sort events chronologically
    sorted_events = sorted(events, key=lambda e: e["year"])

    pixel_fire_years = {}  # (r,c) → list of years

    for event in sorted_events:
        year = event["year"]
        dnbr_arr = event["dnbr"]
        burn_mask = event["burn_mask"]

        # Resize to target shape if needed
        if dnbr_arr.shape != (h, w):
            from PIL import Image as PILImage
            dnbr_arr = np.array(
                PILImage.fromarray(dnbr_arr).resize((w, h), PILImage.BILINEAR)
            )
            burn_mask = np.array(
                PILImage.fromarray(burn_mask.astype(np.uint8)).resize((w, h), PILImage.NEAREST)
            ).astype(bool)

        burned_pixels = np.argwhere(burn_mask)
        for r, c in burned_pixels:
            burn_count[r, c] += 1
            d = float(dnbr_arr[r, c])
            if last_burn_year[r, c] == 0 or year > last_burn_year[r, c]:
                last_burn_year[r, c] = year
                last_dnbr[r, c] = d
            if first_burn_year[r, c] == 0:
                first_burn_year[r, c] = year
            max_dnbr[r, c] = max(max_dnbr[r, c], d)
            key = (r, c)
            if key not in pixel_fire_years:
                pixel_fire_years[key] = []
            pixel_fire_years[key].append(year)

    # Compute years_since_last and inter_fire_interval
    years_since_last = np.where(
        last_burn_year > 0,
        REF_YEAR - last_burn_year,
        0.0,
    ).astype(np.float32)

    inter_fire_interval = np.zeros((h, w), dtype=np.float32)
    for (r, c), years in pixel_fire_years.items():
        if len(years) >= 2:
            years_sorted = sorted(years)
            diffs = [years_sorted[i + 1] - years_sorted[i] for i in range(len(years_sorted) - 1)]
            inter_fire_interval[r, c] = sum(diffs) / len(diffs)

    bands = np.stack([
        burn_count,
        years_since_last,
        last_burn_year,
        last_dnbr,
        max_dnbr,
        inter_fire_interval,
        first_burn_year,
    ], axis=0)

    with rio.open(
        output_path, "w",
        driver="GTiff",
        height=h, width=w,
        count=7,
        dtype=np.float32,
        crs=crs,
        transform=transform,
    ) as dst:
        for i, name in enumerate(BAND_NAMES):
            dst.write(bands[i], i + 1)
            dst.update_tags(i + 1, name=name)

    return output_path
