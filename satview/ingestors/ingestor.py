from abc import ABC, abstractmethod

import os

import glob

import json

import shutil

import tempfile

import geojson

import re

from datetime import datetime, timedelta

from typing import Tuple, List

from collections import Counter

import rasterio as rio

from rasterio.crs import CRS
from rasterio.warp import transform_geom, calculate_default_transform, reproject
from rasterio.coords import disjoint_bounds
from rasterio.features import bounds
from rasterio.enums import Resampling
from rasterio.merge import merge

from ..logging import get_logger
from ..utils import reproject_inplace, mask_inplace


class Ingestor(ABC):
    def __init__(self, cfg: dict) -> None:
        super().__init__()
        self.cfg = cfg
        self.logger = get_logger(self.__class__.__name__)
        self._mission_str = ""

    def paths(self, loc: str):
        paths = self.cfg["paths"]
        cache = os.path.join(paths["cache"], loc, self._mission_str)
        downloads = os.path.join(paths["downloads"], self._mission_str)
        return downloads, cache

    def _location_geom(self, loc: str) -> geojson:
        loc_file = os.path.join(
            self.cfg["paths"]["locations"], loc + ".geojson"
        )
        if not os.path.exists(loc_file):
            available = glob.glob(os.path.join(self.cfg["paths"]["locations"], "*.geojson"))
            names = [os.path.splitext(os.path.basename(f))[0] for f in available]
            raise FileNotFoundError(
                f"Location file not found: {loc_file}. Available: {names}"
            )

        # first feature must be one corresponing to the location under study
        with open(loc_file) as fh:
            geom = geojson.load(fh)[0]["geometry"]

        crs_file = os.path.join(
            self.cfg["paths"]["locations"], "crs.json"
        )
        if not os.path.exists(crs_file):
            raise FileNotFoundError(
                f"CRS mapping file not found: {crs_file}"
            )

        with open(crs_file, "r") as fh:
            crs_map = json.load(fh)

        if loc not in crs_map:
            raise KeyError(
                f"Location '{loc}' not found in {crs_file}. "
                f"Available: {list(crs_map.keys())}"
            )

        return crs_map[loc], geom

    @property
    def cfg(self) -> dict:
        return self._cfg

    @cfg.setter
    def cfg(self, cfg: dict) -> None:
        if "ingestors" not in cfg:
            raise RuntimeError("config file is corrupted")
        self._cfg = cfg

    @abstractmethod
    def get(self, location: str, date_range: Tuple[str], **kwargs) -> dict:
        pass

    @abstractmethod
    def _parse_date(self, pr: str) -> str:
        pass

    def _group_by_date(self, products: List[str]) -> List:
        # group products by date
        date = [self._parse_date(pr) for pr in products]
        product_idxs = [[i for i, d in enumerate(date) if d == dref] for dref in sorted(set(date))]
        product_groups = [[products[i] for i in idxs] for idxs in product_idxs]
        return date, product_idxs, product_groups

    @staticmethod
    def parse_decimation(spec):
        """Parse a decimation spec string into a timedelta.

        Supported formats:
            '<N>d'  — every N days   (e.g. '7d', '14d')
            '<N>w'  — every N weeks  (e.g. '1w', '2w')
            '<N>m'  — every N months (approximated as N*30 days)

        Returns None if *spec* is None or empty.
        """
        if not spec:
            return None
        m = re.fullmatch(r'(\d+)\s*([dwm])', spec.strip().lower())
        if not m:
            raise ValueError(
                f"invalid decimation spec '{spec}'. "
                "Expected <N>d (days), <N>w (weeks), or <N>m (months), e.g. '7d', '1w', '1m'"
            )
        n, unit = int(m.group(1)), m.group(2)
        if unit == 'd':
            return timedelta(days=n)
        if unit == 'w':
            return timedelta(weeks=n)
        # 'm' — approximate months as 30 days
        return timedelta(days=30 * n)

    @staticmethod
    def decimate_by_date(items, dates, interval):
        """Keep at most one item per time window of length *interval*.

        *items* and *dates* must be parallel sequences.  *dates* are
        ``datetime`` objects.  *interval* is a ``timedelta``.

        Within each window the item whose date is closest to the window
        centre is selected, so we get the most representative sample.

        Returns the decimated list of items.
        """
        if not items or interval is None:
            return list(items)

        paired = sorted(zip(dates, items), key=lambda p: p[0])
        selected = []
        window_start = paired[0][0]

        while window_start <= paired[-1][0]:
            window_end = window_start + interval
            window_centre = window_start + interval / 2
            candidates = [
                (d, item) for d, item in paired
                if window_start <= d < window_end
            ]
            if candidates:
                best = min(candidates, key=lambda p: abs(p[0] - window_centre))
                selected.append(best[1])
            window_start = window_end

        return selected

    @staticmethod
    def decimate_by_quality(items, dates, interval, quality_scores):
        """Keep one item per time window, preferring the highest quality score.

        *items*, *dates*, and *quality_scores* must be parallel sequences.
        *dates* are ``datetime`` objects, *quality_scores* are floats.
        *interval* is a ``timedelta``.

        Within each window the item with the highest quality score is selected.
        Ties are broken by proximity to the window centre (same logic as
        ``decimate_by_date``).

        Returns the decimated list of items.
        """
        if not items or interval is None:
            return list(items)

        paired = sorted(
            zip(dates, items, quality_scores), key=lambda p: p[0]
        )
        selected = []
        window_start = paired[0][0]

        while window_start <= paired[-1][0]:
            window_end = window_start + interval
            window_centre = window_start + interval / 2
            candidates = [
                (d, item, q) for d, item, q in paired
                if window_start <= d < window_end
            ]
            if candidates:
                best = max(
                    candidates,
                    key=lambda p: (p[2], -abs((p[0] - window_centre).total_seconds())),
                )
                selected.append(best[1])
            window_start = window_end

        return selected

    def _merge_and_crop(self, ref_crs: str, poly: geojson, fnames: list, band: str, out_dirname: str) -> None:
        with tempfile.TemporaryDirectory(prefix="satview_reproject_") as tmpdir:
            tmp_fnames = []
            for f in fnames:
                tmp_f = os.path.join(tmpdir, os.path.basename(f))
                shutil.copy2(f, tmp_f)
                reproject_inplace(tmp_f, crs=ref_crs, resolution=None)
                tmp_fnames.append(tmp_f)

            src = []
            try:
                src = [rio.open(f) for f in tmp_fnames]
                crs = [s.crs for s in src]

                if len(set(crs)) != 1:
                    raise NotImplementedError("can't mosaic images with different crs")
                else:
                    crs = crs[0]

                poly_ = transform_geom(CRS.from_epsg(4326), crs, poly)

                im, src_transform = merge(
                    src,
                    bounds=bounds(poly_),
                    target_aligned_pixels=True
                )
                self.logger.info(
                    "Band: %s, shape: %s, dtype: %s", band, im.shape, im.dtype
                )

                meta = src[0].meta.copy()
                meta.update({
                    "driver": "GTiff",
                    "height": im.shape[1],
                    "width": im.shape[2],
                    "transform": src_transform,
                })

                out_fname = os.path.join(out_dirname, f"{band}.tif")
                out_fname_part = out_fname + ".part"
                os.makedirs(os.path.dirname(out_fname), exist_ok=True)
                with rio.open(out_fname_part, "w", **meta) as dst:
                    dst.write(im)
                os.replace(out_fname_part, out_fname)
            finally:
                for s in src:
                    s.close()

    def _output_covers_aoi(self, out_fname, ref_crs, poly, tol=1.0):
        """Check whether an existing output TIF fully covers the current AOI.

        tol: tolerance in CRS units (meters for projected CRS).
        """
        if not os.path.exists(out_fname):
            return False
        try:
            with rio.open(out_fname) as src:
                tif_bounds = src.bounds
                tif_crs = src.crs
        except Exception:
            return False

        # CRS change → must reprocess
        if tif_crs != CRS.from_user_input(ref_crs):
            return False

        poly_in_crs = transform_geom(CRS.from_epsg(4326), tif_crs, poly)
        aoi_bounds = bounds(poly_in_crs)

        return (
            tif_bounds.left   <= aoi_bounds[0] + tol and
            tif_bounds.bottom <= aoi_bounds[1] + tol and
            tif_bounds.right  >= aoi_bounds[2] - tol and
            tif_bounds.top    >= aoi_bounds[3] - tol
        )
