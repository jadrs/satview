import os

import glob

import subprocess

import random

import tempfile

from abc import abstractmethod

from concurrent.futures import ThreadPoolExecutor, as_completed

import threading

from typing import Tuple

import geojson

import zipfile

import shutil

import time

from datetime import datetime, timezone

import requests

from .ingestor import Ingestor

from ..quality import scl_clear_fraction

from ..utils import available_memory, cpu_count


# CDSE API endpoints
_CATALOGUE_URL = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
_TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
_DOWNLOAD_URL = "https://download.dataspace.copernicus.eu/odata/v1/Products({uuid})/$value"

# Transient exceptions that are safe to retry
_TRANSIENT_EXCEPTIONS = (requests.ConnectionError, requests.Timeout, requests.HTTPError, OSError)

# Default download configuration. Override in config.json under
# ingestors.sentinel.download
_DOWNLOAD_DEFAULTS = {
    "http_timeout": 300,          # seconds per HTTP request
    "max_retries": 10,            # retries per individual API call
    "base_delay": 10,             # initial backoff delay (seconds)
    "max_delay": 600,             # backoff cap (seconds)
    "lta_poll_interval": 10,      # minutes between online-status polls
    "lta_max_wait": 90,           # minutes to wait for offline products
    "retry_until_complete": False, # keep retrying until all products are on disk
    "max_download_rounds": 10,    # max outer retry rounds (retry_until_complete)
    "round_wait": 600,            # seconds to wait between download rounds
}


def _normalize_date(d):
    """Ensure a date string is in ISO 8601 (YYYY-MM-DD) format.

    Accepts YYYYMMDD or YYYY-MM-DD.
    """
    d = d.strip()
    if len(d) == 8 and "-" not in d:
        return f"{d[:4]}-{d[4:6]}-{d[6:8]}"
    return d


def _geojson_to_wkt(gj):
    """Convert a GeoJSON object to a WKT POLYGON string.

    Accepts a FeatureCollection (uses first feature) or a single
    Feature/Polygon geometry.
    """
    if gj.get("type") == "FeatureCollection":
        geom = gj["features"][0]["geometry"]
    elif gj.get("type") == "Feature":
        geom = gj["geometry"]
    else:
        geom = gj

    coords = geom["coordinates"][0]  # outer ring
    pairs = ", ".join(f"{lon} {lat}" for lon, lat in coords)
    return f"POLYGON(({pairs}))"


class SentinelIngestor(Ingestor):
    """
    Ingestor class for Sentinel data
    """
    def __init__(self, cfg: dict) -> None:
        super().__init__(cfg)
        self._session = None
        self._access_token = None
        self._token_expiry = None
        self._band_files = None

    # ------------------------------------------------------------------
    # Configuration helpers
    # ------------------------------------------------------------------

    def _dl_cfg(self):
        """Merge user config (ingestors.sentinel.download) over defaults."""
        cfg = _DOWNLOAD_DEFAULTS.copy()
        user = (
            self.cfg
            .get("ingestors", {})
            .get("sentinel", {})
            .get("download", {})
        )
        cfg.update(user)
        return cfg

    # ------------------------------------------------------------------
    # Retry helper with exponential backoff + jitter
    # ------------------------------------------------------------------

    def _retry(self, fn, description="operation", max_retries=None,
               base_delay=None, max_delay=None,
               exceptions=_TRANSIENT_EXCEPTIONS):
        dl = self._dl_cfg()
        max_retries = max_retries if max_retries is not None else dl["max_retries"]
        base_delay = base_delay if base_delay is not None else dl["base_delay"]
        max_delay = max_delay if max_delay is not None else dl["max_delay"]

        for attempt in range(max_retries):
            try:
                return fn()
            except exceptions as exc:
                if attempt == max_retries - 1:
                    self.logger.error(
                        "%s failed after %d attempts: %s",
                        description, max_retries, exc,
                    )
                    raise
                delay = min(base_delay * (2 ** attempt), max_delay)
                delay *= 0.5 + random.random()  # jitter
                self.logger.warning(
                    "%s (attempt %d/%d): %s — retrying in %.0fs",
                    description, attempt + 1, max_retries, exc, delay,
                )
                time.sleep(delay)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def _cleanup_zips(self, downloads_path, titles):
        """Delete zip files for the given product titles."""
        for title in titles:
            zf = os.path.join(downloads_path, title + ".zip")
            if os.path.exists(zf):
                os.remove(zf)
                self.logger.info("cleaned up %s", os.path.basename(zf))

    def _candidates_per_window(self):
        """Return the candidates-per-window pre-filter value, or None to skip.

        Override in subclasses to enable the pre-filter for a specific mission.
        """
        return None

    def _apply_window_prefilter(self, products, interval, n_candidates):
        """Keep at most *n_candidates* products closest to each window centre.

        Returns a filtered products dict and logs the result.
        """
        ids = list(products.keys())
        dates = [products[id_]["beginposition"] for id_ in ids]
        before = len(ids)
        selected_ids = []
        window_start = min(dates)
        while window_start <= max(dates):
            window_end = window_start + interval
            window_centre = window_start + interval / 2
            bucket = [
                id_ for id_, d in zip(ids, dates)
                if window_start <= d < window_end
            ]
            bucket.sort(key=lambda id_: abs(
                (products[id_]["beginposition"] - window_centre).total_seconds()
            ))
            selected_ids.extend(bucket[:n_candidates])
            window_start = window_end
        filtered = {id_: products[id_] for id_ in selected_ids}
        self.logger.info(
            "pre-filter (%d candidates/window): %d → %d products before download",
            n_candidates, before, len(filtered),
        )
        return filtered

    def _write_processed_markers(self, cache_path, titles):
        """Write .processed marker files so streaming can skip re-downloads."""
        os.makedirs(cache_path, exist_ok=True)
        for title in titles:
            marker = os.path.join(cache_path, title + ".processed")
            with open(marker, "w") as fh:
                fh.write("")

    def get(self, location: str, date: Tuple[str],
            retry_until_complete: bool = None,
            decimation: str = None,
            cleanup: bool = False,
            streaming: bool = False,
            dry_run: bool = False, **kwargs) -> list:
        self.logger.info("connecting to CDSE ...")
        self.connect()

        self.logger.info("querying for available data ...")
        products = self._retry(
            lambda: self.query(location, date),
            description="query",
        )

        if len(products) == 0:
            return []

        # temporal decimation: keep at most one product per time window
        interval = self.parse_decimation(decimation)
        if interval is not None:
            ids = list(products.keys())
            dates = [products[id_]["beginposition"] for id_ in ids]
            selected_ids = self.decimate_by_date(ids, dates, interval)
            before = len(products)
            products = {id_: products[id_] for id_ in selected_ids}
            self.logger.info(
                "decimation (%s): %d → %d products",
                decimation, before, len(products),
            )

        # candidates_per_window pre-filter
        n_candidates = self._candidates_per_window()
        if n_candidates is not None and interval is not None and products:
            products = self._apply_window_prefilter(products, interval, n_candidates)

        if dry_run:
            self.logger.info("dry-run: %d products would be downloaded:", len(products))
            for id_, pr in products.items():
                self.logger.info(
                    "  %s  (%s)", pr["title"], pr.get("beginposition", "?")
                )
            return [pr["title"] for pr in products.values()]

        downloads_path, cache_path = self.paths(location)

        if streaming:
            return self._stream_process(
                location, products, downloads_path, cache_path,
                retry_until_complete=retry_until_complete,
            )

        self.logger.info("downloading ...")
        products = self.download(
            location, products,
            retry_until_complete=retry_until_complete,
        )

        # id -> product basename
        product_titles = [pr["title"] for pr in products.values()]

        self.logger.info("processing products ...")
        processed = self.process(location, product_titles)

        if cleanup:
            self._cleanup_zips(downloads_path, product_titles)

        return processed

    def _stream_process(self, location, products, downloads_path, cache_path,
                        retry_until_complete=None):
        """Download, process, and delete zips one date-group at a time."""
        # Build title→(id, product) mapping
        title_to_entry = {pr["title"]: (id_, pr) for id_, pr in products.items()}
        all_titles = [pr["title"] for pr in products.values()]

        # Group titles by date (reuses existing _group_by_date)
        _, _, product_groups = self._group_by_date(all_titles)

        all_processed = []
        for group_titles in product_groups:
            # Build the products subset for this date group
            group_prods = {}
            for title in group_titles:
                id_, pr = title_to_entry[title]
                group_prods[id_] = pr

            self.logger.info(
                "streaming: downloading %d products for date group ...",
                len(group_prods),
            )
            group_prods = self.download(
                location, group_prods,
                retry_until_complete=retry_until_complete,
            )

            downloaded_titles = [pr["title"] for pr in group_prods.values()]
            if not downloaded_titles:
                continue

            self.logger.info("streaming: processing date group ...")
            processed = self.process(location, downloaded_titles)
            all_processed.extend(processed)

            # Clean up zips and write markers
            self._cleanup_zips(downloads_path, downloaded_titles)
            self._write_processed_markers(cache_path, downloaded_titles)

        return all_processed

    # ------------------------------------------------------------------
    # Connection / OAuth2
    # ------------------------------------------------------------------

    def close(self):
        """Close the HTTP session."""
        if self._session is not None:
            self._session.close()
            self._session = None

    def connect(self):
        user = os.environ.get("COPERNICUS_USER")
        passwd = os.environ.get("COPERNICUS_PASSWORD")
        if not (user and passwd):
            sentinel = self.cfg["ingestors"]["sentinel"]
            api_key_path = sentinel["api_key"]
            if not os.path.exists(api_key_path):
                raise FileNotFoundError(
                    f"Sentinel API key file not found: {api_key_path}. "
                    "Set COPERNICUS_USER and COPERNICUS_PASSWORD env vars instead."
                )
            with open(api_key_path) as fh:
                lines = fh.read().strip().splitlines()
                # Support shell export format: export VAR="value"
                env = {}
                for line in lines:
                    line = line.strip()
                    if line.startswith("export "):
                        line = line[len("export "):]
                    if "=" in line:
                        k, v = line.split("=", 1)
                        env[k.strip()] = v.strip().strip('"').strip("'")
                if "COPERNICUS_USER" in env and "COPERNICUS_PASSWORD" in env:
                    user = env["COPERNICUS_USER"]
                    passwd = env["COPERNICUS_PASSWORD"]
                elif len(lines) >= 2:
                    user, passwd = lines[0].strip(), lines[1].strip()
                else:
                    user, passwd = lines[0].strip().split(maxsplit=1)

        self._username = user
        self._password = passwd

        timeout = self._dl_cfg()["http_timeout"]
        self._session = requests.Session()
        self._session.timeout = timeout

        self._refresh_token()

    def _refresh_token(self):
        """Obtain (or refresh) an OAuth2 access token from CDSE."""
        token_url = self.cfg.get("ingestors", {}).get("sentinel", {}).get(
            "token_url", _TOKEN_URL
        )
        resp = requests.post(token_url, data={
            "grant_type": "password",
            "client_id": "cdse-public",
            "username": self._username,
            "password": self._password,
        }, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        self._access_token = data["access_token"]
        expires_in = data.get("expires_in", 600)
        self._token_expiry = time.time() + expires_in - 30  # 30s margin

    def _get_auth_header(self):
        """Return Authorization header, refreshing the token if needed."""
        if self._access_token is None or time.time() >= self._token_expiry:
            self._refresh_token()
        return {"Authorization": f"Bearer {self._access_token}"}

    # ------------------------------------------------------------------
    # Online-status helpers
    # ------------------------------------------------------------------

    def _is_online(self, id_, prods=None):
        """Check if a product is online from the cached query results."""
        if prods and id_ in prods:
            return prods[id_].get("online", True)
        return True

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    @abstractmethod
    def _query_args(self, location: str, date: Tuple[str], **kwargs) -> str:
        pass

    def query(self, location: str, date: Tuple[str], **kwargs) -> dict:
        filter_str = self._query_args(location, date, **kwargs)
        catalogue_url = self.cfg.get("ingestors", {}).get("sentinel", {}).get(
            "catalogue_url", _CATALOGUE_URL
        )
        self.logger.debug("query filter: %s", filter_str)

        products = {}
        params = {
            "$filter": filter_str,
            "$orderby": "ContentDate/Start asc",
            "$top": 1000,
        }
        url = catalogue_url

        while True:
            resp = self._session.get(url, params=params, timeout=60)
            resp.raise_for_status()
            data = resp.json()

            for item in data.get("value", []):
                uuid = item["Id"]
                name = item["Name"]
                # Strip .SAFE or .zip suffix to match what process() expects
                title = name
                for suffix in (".SAFE", ".zip", ".ZIP"):
                    if title.endswith(suffix):
                        title = title[:-len(suffix)]
                        break

                # Parse ContentDate/Start into datetime
                start_str = item.get("ContentDate", {}).get("Start", "")
                if start_str:
                    # Handle ISO format with or without Z
                    start_str = start_str.replace("Z", "+00:00")
                    beginposition = datetime.fromisoformat(start_str)
                else:
                    beginposition = None

                products[uuid] = {
                    "title": title,
                    "beginposition": beginposition,
                    "online": item.get("Online", True),
                    "size": item.get("ContentLength", 0),
                }

            # Pagination
            next_link = data.get("@odata.nextLink")
            if next_link:
                url = next_link
                params = {}  # params are embedded in nextLink
            else:
                break

        self.logger.info("%d products listed", len(products))
        return products

    # ------------------------------------------------------------------
    # Download (with retry-until-complete support)
    # ------------------------------------------------------------------

    def _pending_products(self, downloads_path, prods, cache_path=None):
        """Partition products into (already_downloaded_ids, to_download_ids).

        A product is considered done if its .zip exists on disk **or** if a
        `<title>.processed` marker file exists in *cache_path* (written by
        streaming mode after a zip has been processed and deleted).
        """
        downloaded, to_download = [], []
        for id_ in prods:
            title = prods[id_]["title"]
            zf = os.path.join(downloads_path, title + ".zip")
            if os.path.exists(zf):
                downloaded.append(id_)
            elif cache_path and os.path.exists(
                os.path.join(cache_path, title + ".processed")
            ):
                downloaded.append(id_)
            else:
                to_download.append(id_)
        return downloaded, to_download

    _bar_lock = threading.Lock()

    def _download_single(self, uuid, dest_path, title, progress_bar=None):
        """Download a single product zip. Returns True on success,
        False if the product is offline (202 accepted).

        If *progress_bar* (a tqdm instance) is given, it is updated with
        downloaded bytes.
        """
        download_url_base = self.cfg.get("ingestors", {}).get("sentinel", {}).get(
            "download_url", _DOWNLOAD_URL.rsplit("(", 1)[0]
        )
        url = f"{download_url_base}({uuid})/$value"

        headers = self._get_auth_header()
        resp = self._session.get(url, headers=headers, stream=True, timeout=300)

        if resp.status_code == 202:
            self.logger.info(
                "%s is offline, retrieval queued (202 Accepted)", title
            )
            return False

        resp.raise_for_status()

        total = int(resp.headers.get("Content-Length", 0))
        out_file = os.path.join(dest_path, title + ".zip")
        tmp_file = out_file + ".part"

        if progress_bar is not None and total:
            with self._bar_lock:
                progress_bar.total = (progress_bar.total or 0) + total
            progress_bar.refresh()

        with open(tmp_file, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=8192):
                fh.write(chunk)
                if progress_bar is not None:
                    progress_bar.update(len(chunk))

        os.rename(tmp_file, out_file)
        self.logger.info("downloaded %s", title)
        return True

    def _download_one_with_retry(self, id_, downloads_path, title,
                                  progress_bar=None):
        """Download a single product with retry. Returns (id_, success)."""
        try:
            self._retry(
                lambda id_=id_, title=title: self._download_single(
                    id_, downloads_path, title, progress_bar=progress_bar
                ),
                description=f"download({title})",
            )
            return id_, True
        except _TRANSIENT_EXCEPTIONS:
            self.logger.warning("download failed for %s, will retry later", title)
            return id_, False

    def _download_online(self, downloads_path, prods, to_download):
        """Download products in parallel. Products that return 202 are marked as pending."""
        if not to_download:
            self.logger.info("no products to download in this round")
            return

        try:
            from tqdm import tqdm
        except ImportError:
            tqdm = None

        bar = None
        if tqdm is not None:
            # Total bytes unknown upfront; each _download_single will add to it.
            bar = tqdm(
                total=0, unit="B", unit_scale=True, unit_divisor=1024,
                desc=f"downloading ({len(to_download)} products)",
                leave=True,
            )

        try:
            max_workers = min(4, len(to_download))
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                futures = {
                    pool.submit(
                        self._download_one_with_retry,
                        id_, downloads_path, prods[id_]["title"],
                        progress_bar=bar,
                    ): id_
                    for id_ in to_download
                }
                for future in as_completed(futures):
                    future.result()  # propagate unexpected exceptions
        finally:
            if bar is not None:
                bar.close()

    def download(self, loc: str, prods: dict,
                 retry_until_complete: bool = None) -> dict:
        dl = self._dl_cfg()
        if retry_until_complete is None:
            retry_until_complete = dl["retry_until_complete"]
        max_rounds = dl["max_download_rounds"]

        downloads_path, cache_path = self.paths(loc)
        os.makedirs(downloads_path, exist_ok=True)

        for round_num in range(1, max_rounds + 1):
            downloaded, to_download = self._pending_products(
                downloads_path, prods, cache_path=cache_path,
            )

            self.logger.info(
                "download round %d: %d products, %d on disk, %d remaining",
                round_num, len(prods), len(downloaded), len(to_download),
            )

            if not to_download:
                break

            # download everything (offline products will return 202 and be retried)
            self._download_online(downloads_path, prods, to_download)

            if not retry_until_complete:
                break

            # check progress
            _, still_pending = self._pending_products(
                downloads_path, prods, cache_path=cache_path,
            )
            if not still_pending:
                self.logger.info("all products downloaded successfully")
                break

            if len(still_pending) == len(to_download):
                self.logger.warning(
                    "no progress in round %d (%d products still pending). "
                    "Waiting %ds before next round …",
                    round_num, len(still_pending), dl["round_wait"],
                )
            else:
                self.logger.info(
                    "round %d: %d products still pending, retrying …",
                    round_num, len(still_pending),
                )
            time.sleep(dl["round_wait"])

        # final result: only products whose .zip actually exists on disk
        n_requested = len(prods)
        prods = {
            k: v
            for k, v in prods.items()
            if os.path.exists(os.path.join(downloads_path, v["title"] + ".zip"))
        }

        n_got = len(prods)
        if n_got < n_requested:
            self.logger.warning(
                "%d/%d products could not be downloaded",
                n_requested - n_got, n_requested,
            )

        return prods

    def _run_snap_gpt(self, graph_file, input_file, output_file, ref_crs,
                       resolution=10, mem_gb=4, extra_params=None):
        """Run SNAP GPT with a processing graph. Captures output on failure."""
        snap_root = self.cfg["paths"]["snap_root"]
        gpt_bin = os.path.join(snap_root, "bin", "gpt")
        if not os.path.exists(gpt_bin):
            raise FileNotFoundError(
                f"SNAP GPT not found at {gpt_bin}. "
                f"Install SNAP or update paths.snap_root in config.json."
            )

        crs_file = os.path.join(
            self.cfg["paths"]["crs"], ref_crs.split(":")[1] + ".crs"
        )
        with open(crs_file, "r") as fh:
            crs = fh.read()

        cpu = cpu_count()
        cmd = [
            gpt_bin, os.path.abspath(graph_file),
            "-c", f"{mem_gb}G", "-q", str(cpu),
            f"-Presolution={resolution}",
            "-Porigin=5",
            "-Pdem=SRTM 3Sec",
            f"-Pcrs={crs}",
            f"-Pinput={os.path.abspath(input_file)}",
            f"-Poutput={os.path.abspath(output_file)}",
        ]
        if extra_params:
            cmd.extend(extra_params)

        self.logger.debug("running: %s", " ".join(cmd))
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            self.logger.error("SNAP GPT failed:\nstdout: %s\nstderr: %s",
                              result.stdout[-2000:] if result.stdout else "",
                              result.stderr[-2000:] if result.stderr else "")
            result.check_returncode()  # raises CalledProcessError

    @abstractmethod
    def _parse_date(self, pr: str) -> str:
        pass

    @abstractmethod
    def process(self, location: str, products: dict) -> list:
        pass


class Sentinel1Ingestor(SentinelIngestor):
    """
    Sentinel-1 Ingestor
    """
    def __init__(self, cfg: dict) -> None:
        super().__init__(cfg)
        self._band_files = {
            "GRD": {
                "VV": "Sigma0_VV.img",
                "VH": "Sigma0_VH.img"
            }
        }
        self._mission_str = "sentinel_1"

    def _query_args(self, location: str, date: Tuple[str], **kwargs) -> str:
        with open(os.path.join(
            self.cfg["paths"]["locations"], location + ".geojson"
        )) as fh:
            gj = geojson.load(fh)

        cfg = self.cfg["ingestors"]["sentinel"]["sentinel_1"]
        wkt = _geojson_to_wkt(gj)

        parts = [
            "Collection/Name eq 'SENTINEL-1'",
            f"Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/OData.CSC.StringAttribute/Value eq '{cfg['product_type']}')",
            f"OData.CSC.Intersects(area=geography'SRID=4326;{wkt}')",
            f"ContentDate/Start ge {_normalize_date(date[0])}T00:00:00.000Z",
            f"ContentDate/Start le {_normalize_date(date[1])}T23:59:59.999Z",
        ]

        return " and ".join(parts)

    def _prepare_s1_product(self, ref_crs: str, input_path: str, output_path: str,
                            product_name: str) -> None:
        input_file = os.path.join(input_path, product_name) + ".zip"
        output_file = os.path.join(output_path, product_name) + ".dim"
        if os.path.exists(output_file):
            return

        cfg = self.cfg["ingestors"]["sentinel"]["sentinel_1"]
        self._run_snap_gpt(
            cfg["graph_file"], input_file, output_file, ref_crs,
            extra_params=["-Pfilter=Refined Lee"],
        )

    def _parse_date(self, product: str) -> str:
        parts = os.path.split(os.path.splitext(product)[0])[1].split("_")
        return parts[-1][:8]  # last segment is always YYYYMMDD

    def process(self, loc: str, products: dict) -> list:
        downloads_path, cache_path = self.paths(loc)
        os.makedirs(cache_path, exist_ok=True)
        ref_crs, loc_poly = self._location_geom(loc)

        date, product_idxs, product_groups = self._group_by_date(products)

        product_type = self.cfg["ingestors"]["sentinel"]["sentinel_1"]["product_type"]

        processed_products = []

        def datadir(pr):  # get the dir name of he uncompress product
            return os.path.join(cache_path, pr) + ".data"

        for i, pgroup in enumerate(product_groups):
            mission, mode, prodres, proc, _, _, _, _, _ = pgroup[0].split("_")

            date_ = date[product_idxs[i][0]]
            pgroupname = f"{mission}_{mode}_{prodres}_{proc}_{date_}"

            out_dirname = os.path.join(cache_path, pgroupname)

            # merge bands of all products
            for band, file_pattern in self._band_files[product_type].items():

                out_fname = os.path.join(out_dirname, f"{band}.tif")
                if self._output_covers_aoi(out_fname, ref_crs, loc_poly):
                    continue

                # pre-process if necessary
                for pr in pgroup:
                    if os.path.exists(datadir(pr)):
                        continue
                    self._prepare_s1_product(ref_crs, downloads_path, cache_path, pr)

                # get files for current band
                fnames = sum([glob.glob(os.path.join(
                    datadir(pr), file_pattern
                )) for pr in pgroup], [])

                if fnames == []:
                    self.logger.info("no files for band %s", band)
                    continue

                self._merge_and_crop(ref_crs, loc_poly, fnames, band, out_dirname)

            # remove .dim and .data dirs
            for pr in pgroup:
                basename = os.path.join(cache_path, pr)
                if os.path.exists(basename + ".dim"):
                    os.remove(basename + ".dim")
                if os.path.exists(basename + ".data"):
                    shutil.rmtree(basename + ".data")

            processed_products.append(pgroupname)

            self.logger.info("%s processed", pgroupname)

            # save .log with same name as the merged products dir
            if os.path.exists(out_dirname):
                logfile = os.path.abspath(out_dirname) + ".log"
                with open(logfile, "w") as f:
                    f.write("\n".join(pgroup) + "\n")

        return processed_products


class Sentinel2Ingestor(SentinelIngestor):
    """
    Sentinel-2 Ingestor
    """
    def __init__(self, cfg: dict) -> None:
        super().__init__(cfg)
        self._band_files = {
            "S2MSI1C": {
                "B01": "B01.jp2",  # 60m
                "B02": "B02.jp2",  # 10m
                "B03": "B03.jp2",  # 10m
                "B04": "B04.jp2",  # 10m
                "B05": "B05.jp2",  # 20m
                "B06": "B06.jp2",  # 20m
                "B07": "B07.jp2",  # 20m
                "B08": "B08.jp2",  # 10m
                "B8A": "B8A.jp2",  # 20m
                "B09": "B09.jp2",  # 60m
                "B10": "B10.jp2",  # 60m
                "B11": "B11.jp2",  # 20m
                "B12": "B12.jp2",  # 20m
                "TCI": "TCI.jp2",  # 10m
            },
            "S2MSI2A": {
                "B01": "*/*_B01_60m.jp2",
                "B02": "*/*_B02_10m.jp2",
                "B03": "*/*_B03_10m.jp2",
                "B04": "*/*_B04_10m.jp2",
                "B05": "*/*_B05_20m.jp2",
                "B06": "*/*_B06_20m.jp2",
                "B07": "*/*_B07_20m.jp2",
                "B08": "*/*_B08_10m.jp2",
                "B8A": "*/*_B8A_20m.jp2",
                "B09": "*/*_B09_60m.jp2",
                "B11": "*/*_B11_20m.jp2",
                "B12": "*/*_B12_20m.jp2",
                "AOT": "*/*_AOT_10m.jp2",
                "SCL": "*/*_SCL_20m.jp2",
                "TCI": "*/*_TCI_10m.jp2",
                "WVP": "*/*_WVP_10m.jp2"
            }
        }
        self._mission_str = "sentinel_2"

    def _cloud_validation_cfg(self):
        """Return cloud_validation config, or None if disabled."""
        cv = (
            self.cfg
            .get("ingestors", {})
            .get("sentinel", {})
            .get("sentinel_2", {})
            .get("cloud_validation", {})
        )
        if cv.get("enabled", False):
            return cv
        return None

    def _candidates_per_window(self):
        """Return candidates_per_window from cloud_validation config, or None."""
        return (
            self.cfg
            .get("ingestors", {})
            .get("sentinel", {})
            .get("sentinel_2", {})
            .get("cloud_validation", {})
            .get("candidates_per_window")
        )

    def _query_args(self, location: str, date: Tuple[str],
                    cloud_cover_override: float = None) -> str:
        with open(os.path.join(
                self.cfg["paths"]["locations"], location + ".geojson"
        )) as fh:
            gj = geojson.load(fh)

        cfg = self.cfg["ingestors"]["sentinel"]["sentinel_2"]
        wkt = _geojson_to_wkt(gj)

        cloud_pct = cloud_cover_override if cloud_cover_override is not None else cfg["cloudcoverpercentage"]

        parts = [
            "Collection/Name eq 'SENTINEL-2'",
            f"Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/OData.CSC.StringAttribute/Value eq '{cfg['product_type']}')",
            f"OData.CSC.Intersects(area=geography'SRID=4326;{wkt}')",
            f"ContentDate/Start ge {_normalize_date(date[0])}T00:00:00.000Z",
            f"ContentDate/Start le {_normalize_date(date[1])}T23:59:59.999Z",
            f"Attributes/OData.CSC.DoubleAttribute/any(att:att/Name eq 'cloudCover' and att/OData.CSC.DoubleAttribute/Value le {cloud_pct:.1f})",
        ]

        return " and ".join(parts)

    def _extract_and_score_scl(self, loc: str, product_title: str) -> float:
        """Extract only the SCL band from a downloaded zip, crop it, and score."""
        downloads_path, cache_path = self.paths(loc)

        # Check for cached score.  The cache file stores "<zip_size> <score>"
        # so it is automatically invalidated when the zip is replaced.
        zip_path = os.path.join(downloads_path, product_title + ".zip")
        score_cache = os.path.join(downloads_path, product_title + ".scl_score")
        if os.path.exists(score_cache):
            try:
                with open(score_cache) as fh:
                    parts = fh.read().strip().split()
                cached_size = int(parts[0])
                cached_score = float(parts[1])
                if os.path.exists(zip_path) and os.path.getsize(zip_path) == cached_size:
                    return cached_score
            except (ValueError, OSError, IndexError):
                pass

        ref_crs, loc_poly = self._location_geom(loc)
        product_type = self.cfg["ingestors"]["sentinel"]["sentinel_2"]["product_type"]
        scl_pattern = self._band_files[product_type].get("SCL")

        if scl_pattern is None:
            self.logger.warning("no SCL band pattern for product type %s", product_type)
            return 0.0

        if not os.path.exists(zip_path):
            return 0.0

        tmp_dir = tempfile.mkdtemp(prefix="scl_")
        try:
            # extract only SCL files from the zip
            with zipfile.ZipFile(zip_path) as zf:
                scl_members = [
                    m for m in zf.namelist()
                    if "_SCL_" in m and m.endswith(".jp2")
                ]
                if not scl_members:
                    return 0.0
                for m in scl_members:
                    zf.extract(m, tmp_dir)

            # find extracted SCL files using the band pattern
            safe_dir = os.path.join(tmp_dir, product_title + ".SAFE")
            fnames = glob.glob(os.path.join(
                safe_dir, "GRANULE", "*", "IMG_DATA", scl_pattern
            ))
            if not fnames:
                return 0.0

            # merge and crop SCL to AOI
            scl_out_dir = os.path.join(tmp_dir, "scl_cropped")
            self._merge_and_crop(ref_crs, loc_poly, fnames, "SCL", scl_out_dir)

            scl_tif = os.path.join(scl_out_dir, "SCL.tif")
            score = scl_clear_fraction(scl_tif)
        except (OSError, zipfile.BadZipFile, ValueError) as exc:
            self.logger.warning("SCL scoring failed for %s: %s", product_title, exc)
            return 0.0
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

        # Cache the score for future runs, keyed by zip size for invalidation.
        try:
            zip_size = os.path.getsize(zip_path)
            with open(score_cache, "w") as fh:
                fh.write(f"{zip_size} {score}")
        except OSError:
            pass
        return score

    def get(self, location: str, date: Tuple[str],
            retry_until_complete: bool = None,
            decimation: str = None,
            cleanup: bool = False,
            streaming: bool = False,
            dry_run: bool = False, **kwargs) -> list:
        cv_cfg = self._cloud_validation_cfg()

        if cv_cfg is None:
            return super().get(
                location, date,
                retry_until_complete=retry_until_complete,
                decimation=decimation,
                cleanup=cleanup,
                streaming=streaming,
                dry_run=dry_run, **kwargs,
            )

        # --- Cloud-validated flow ---
        self.logger.info("connecting to CDSE ...")
        self.connect()

        relaxed_cloud = cv_cfg.get("relax_cloud_cover_query", 20)
        self.logger.info(
            "querying with relaxed cloud cover (%d%%) for SCL validation ...",
            relaxed_cloud,
        )
        products = self._retry(
            lambda: self.query(location, date, cloud_cover_override=relaxed_cloud),
            description="query",
        )

        if not products:
            return []

        # Pre-filter: with a large decimation window there may be many more
        # candidates than needed. Keep at most N_CANDIDATES_PER_WINDOW per
        # window before downloading, so we only fetch what can plausibly be
        # selected after SCL scoring.
        interval = self.parse_decimation(decimation)
        if interval is not None:
            n_candidates = cv_cfg.get("candidates_per_window", 5)
            products = self._apply_window_prefilter(products, interval, n_candidates)

        if dry_run:
            self.logger.info("dry-run: %d products would be downloaded:", len(products))
            for id_, pr in products.items():
                self.logger.info(
                    "  %s  (%s)", pr["title"], pr.get("beginposition", "?")
                )
            return [pr["title"] for pr in products.values()]

        self.logger.info("downloading %d candidates ...", len(products))
        products = self.download(
            location, products,
            retry_until_complete=retry_until_complete,
        )

        if not products:
            return []

        downloads_path, cache_path = self.paths(location)

        # score each downloaded product via SCL
        self.logger.info("scoring SCL clear fraction for %d products ...", len(products))
        scores = {}
        for id_, pr in products.items():
            score = self._extract_and_score_scl(location, pr["title"])
            scores[id_] = score
            self.logger.info(
                "  %s: clear_fraction=%.2f", pr["title"], score,
            )

        # decimate by quality
        interval = self.parse_decimation(decimation)
        rejected_titles = []
        if interval is not None:
            ids = list(products.keys())
            dates = [products[id_]["beginposition"] for id_ in ids]
            quality = [scores[id_] for id_ in ids]
            selected_ids = self.decimate_by_quality(ids, dates, interval, quality)
            before = len(products)
            rejected_ids = set(products.keys()) - set(selected_ids)
            rejected_titles = [products[id_]["title"] for id_ in rejected_ids]
            products = {id_: products[id_] for id_ in selected_ids}
            self.logger.info(
                "quality decimation (%s): %d → %d products",
                decimation, before, len(products),
            )

        # Clean up rejected products' zips immediately
        if cleanup or streaming:
            self._cleanup_zips(downloads_path, rejected_titles)

        # hard-reject products below min_clear_fraction
        min_clear = cv_cfg.get("min_clear_fraction", 0.80)
        if min_clear > 0:
            below = {id_: pr for id_, pr in products.items()
                     if scores[id_] < min_clear}
            if below:
                below_titles = [pr["title"] for pr in below.values()]
                for id_, pr in below.items():
                    self.logger.info(
                        "rejecting %s: clear_fraction=%.2f < threshold %.2f",
                        pr["title"], scores[id_], min_clear,
                    )
                products = {id_: pr for id_, pr in products.items()
                            if id_ not in below}
                rejected_titles.extend(below_titles)
                if cleanup or streaming:
                    self._cleanup_zips(downloads_path, below_titles)
            self.logger.info(
                "clear-fraction filter (>=%.2f): %d remain, %d rejected",
                min_clear, len(products), len(below) if below else 0,
            )

        if not products:
            self.logger.warning(
                "all products rejected by clear-fraction filter (threshold=%.2f)",
                min_clear,
            )
            return []

        # log selected products
        for id_, pr in products.items():
            self.logger.info(
                "selected: %s (clear_fraction=%.2f)", pr["title"], scores[id_],
            )

        # process only selected products
        selected_titles = [pr["title"] for pr in products.values()]

        if streaming:
            # Stream-process selected products per date group
            _, _, product_groups = self._group_by_date(selected_titles)
            processed = []
            for group_titles in product_groups:
                self.logger.info("streaming: processing date group ...")
                group_processed = self.process(location, group_titles)
                processed.extend(group_processed)
                self._cleanup_zips(downloads_path, group_titles)
                self._write_processed_markers(cache_path, group_titles)
            return processed

        self.logger.info("processing %d selected products ...", len(selected_titles))
        processed = self.process(location, selected_titles)

        if cleanup:
            self._cleanup_zips(downloads_path, selected_titles)

        return processed

    def _parse_date(self, product: str) -> str:
        parts = os.path.split(os.path.splitext(product)[0])[1].split("_")
        return parts[-1][:8]  # last segment is always YYYYMMDD

    def process(self, loc: str, products: dict) -> list:
        downloads_path, cache_path = self.paths(loc)
        os.makedirs(cache_path, exist_ok=True)
        ref_crs, loc_poly = self._location_geom(loc)

        date, product_idxs, product_groups = self._group_by_date(products)

        # allow Sentinel-2 1C and 2A products
        product_type = self.cfg["ingestors"]["sentinel"]["sentinel_2"]["product_type"]

        processed_products = []

        def safedir(pr):  # get the dir name of he uncompress product
            return os.path.join(cache_path, pr) + ".SAFE"

        for i, pgroup in enumerate(product_groups):
            mission, prodlevel, _, _, _, _, _ = pgroup[0].split("_")

            date_ = date[product_idxs[i][0]]
            pgroupname = f"{mission}_{prodlevel}_{date_}"

            out_dirname = os.path.join(cache_path, pgroupname)

            for band, file_pattern in self._band_files[product_type].items():

                out_fname = os.path.join(out_dirname, f"{band}.tif")
                if self._output_covers_aoi(out_fname, ref_crs, loc_poly):
                    continue

                # decompress .zip files if necessary
                for pr in pgroup:
                    if os.path.exists(safedir(pr)):
                        continue
                    fname = os.path.join(downloads_path, pr) + ".zip"
                    extract_tmp = tempfile.mkdtemp(prefix="s2extract_", dir=cache_path)
                    try:
                        with zipfile.ZipFile(fname) as fh:
                            fh.extractall(extract_tmp)
                        extracted = os.path.join(extract_tmp, pr + ".SAFE")
                        os.rename(extracted, safedir(pr))
                    finally:
                        shutil.rmtree(extract_tmp, ignore_errors=True)

                # get files for current band
                fnames = sum([glob.glob(os.path.join(
                    safedir(pr), "GRANULE", "*", "IMG_DATA", file_pattern
                )) for pr in pgroup], [])

                if fnames == []:
                    self.logger.info("no files for band %s", band)
                    continue

                self._merge_and_crop(ref_crs, loc_poly, fnames, band, out_dirname)

            # remove .SAFE dirs
            for pr in pgroup:
                if os.path.exists(safedir(pr)):
                    shutil.rmtree(safedir(pr))

            processed_products.append(pgroupname)

            self.logger.info("%s processed", pgroupname)

            # save .log with same name as the merged products dir
            if os.path.exists(out_dirname):
                logfile = os.path.abspath(out_dirname) + ".log"
                with open(logfile, "w") as f:
                    f.write("\n".join(pgroup) + "\n")

        return processed_products
