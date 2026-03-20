"""ERA5-Land weather raster ingestor.

Downloads all non-snow ERA5-Land variables from the Copernicus Climate Data
Store (CDS) and reprojects them to match Sentinel imagery spatial reference.

Output per date:
    data/cache/{location}/era5_land/ERA5L_{YYYYMMDD}/
        -- atmospheric --
        t2m.tif        2 m temperature (°C)
        d2m.tif        2 m dewpoint temperature (°C)
        skt.tif        skin temperature (°C)
        sp.tif         surface pressure (kPa)
        u10.tif        10 m U wind component (m/s)
        v10.tif        10 m V wind component (m/s)
        i10fg.tif      10 m wind gust (m/s)
        -- radiation & heat fluxes --
        ssrd.tif       surface solar radiation downwards (W/m²)
        ssr.tif        surface net solar radiation (W/m²)
        strd.tif       surface thermal radiation downwards (W/m²)
        str.tif        surface net thermal radiation (W/m²)
        slhf.tif       surface latent heat flux (W/m²)
        sshf.tif       surface sensible heat flux (W/m²)
        fal.tif        forecast albedo (0–1)
        -- water cycle --
        tp.tif         total precipitation (mm)
        e.tif          total evaporation (mm)
        pev.tif        potential evaporation (mm)
        ro.tif         total runoff (mm)
        sro.tif        surface runoff (mm)
        ssro.tif       sub-surface runoff (mm)
        src.tif        skin reservoir content (mm)
        -- soil --
        swvl1.tif      volumetric soil water layer 1, 0–7 cm (m³/m³)
        swvl2.tif      volumetric soil water layer 2, 7–28 cm (m³/m³)
        swvl3.tif      volumetric soil water layer 3, 28–100 cm (m³/m³)
        swvl4.tif      volumetric soil water layer 4, 100–289 cm (m³/m³)
        stl1.tif       soil temperature layer 1, 0–7 cm (°C)
        stl2.tif       soil temperature layer 2, 7–28 cm (°C)
        stl3.tif       soil temperature layer 3, 28–100 cm (°C)
        stl4.tif       soil temperature layer 4, 100–289 cm (°C)
        -- vegetation --
        lai_hv.tif     leaf area index, high vegetation (m²/m²)
        lai_lv.tif     leaf area index, low vegetation (m²/m²)
        -- derived --
        wind_speed.tif, wind_direction.tif, relative_humidity.tif
"""

import os
import math
import tempfile
import shutil

from datetime import datetime, timedelta
from typing import List, Optional, Tuple

import numpy as np
import rasterio as rio
from rasterio.crs import CRS
from rasterio.transform import from_bounds
from rasterio.warp import transform_geom
from rasterio.features import bounds

from .ingestor import Ingestor
from ..utils import reproject_inplace


# CDS variable name → short name used as output filename stem
_RAW_VARIABLES = {
    # atmospheric
    "2m_temperature":                               "t2m",
    "2m_dewpoint_temperature":                      "d2m",
    "skin_temperature":                             "skt",
    "surface_pressure":                             "sp",
    "10m_u_component_of_wind":                      "u10",
    "10m_v_component_of_wind":                      "v10",
    "10m_wind_gust_since_previous_post_processing": "i10fg",
    # radiation & heat fluxes
    "surface_solar_radiation_downwards":            "ssrd",
    "surface_net_solar_radiation":                  "ssr",
    "surface_thermal_radiation_downwards":          "strd",
    "surface_net_thermal_radiation":                "str",
    "surface_latent_heat_flux":                     "slhf",
    "surface_sensible_heat_flux":                   "sshf",
    "forecast_albedo":                              "fal",
    # water cycle
    "total_precipitation":                          "tp",
    "total_evaporation":                            "e",
    "potential_evaporation":                        "pev",
    "runoff":                                       "ro",
    "surface_runoff":                               "sro",
    "sub_surface_runoff":                           "ssro",
    "skin_reservoir_content":                       "src",
    # soil
    "volumetric_soil_water_layer_1":                "swvl1",
    "volumetric_soil_water_layer_2":                "swvl2",
    "volumetric_soil_water_layer_3":                "swvl3",
    "volumetric_soil_water_layer_4":                "swvl4",
    "soil_temperature_level_1":                     "stl1",
    "soil_temperature_level_2":                     "stl2",
    "soil_temperature_level_3":                     "stl3",
    "soil_temperature_level_4":                     "stl4",
    # vegetation
    "leaf_area_index_high_vegetation":              "lai_hv",
    "leaf_area_index_low_vegetation":               "lai_lv",
}

_DERIVED_VARIABLES = ["wind_speed", "wind_direction", "relative_humidity"]

_J_PER_M2_TO_W_PER_M2 = 1.0 / 3600.0   # hourly accumulation → mean flux

# Unit conversions applied after extraction: output = data * scale + offset
# Variables not listed are kept as-is.
_UNIT_CONVERSIONS = {
    # temperatures: K → °C
    "t2m":   (1.0, -273.15),
    "d2m":   (1.0, -273.15),
    "skt":   (1.0, -273.15),
    "stl1":  (1.0, -273.15),
    "stl2":  (1.0, -273.15),
    "stl3":  (1.0, -273.15),
    "stl4":  (1.0, -273.15),
    # pressure: Pa → kPa
    "sp":    (0.001, 0.0),
    # water depths: m → mm
    "tp":    (1000.0, 0.0),
    "e":     (1000.0, 0.0),
    "pev":   (1000.0, 0.0),
    "ro":    (1000.0, 0.0),
    "sro":   (1000.0, 0.0),
    "ssro":  (1000.0, 0.0),
    "src":   (1000.0, 0.0),
    # radiation & heat fluxes: J/m² → W/m²
    "ssrd":  (_J_PER_M2_TO_W_PER_M2, 0.0),
    "ssr":   (_J_PER_M2_TO_W_PER_M2, 0.0),
    "strd":  (_J_PER_M2_TO_W_PER_M2, 0.0),
    "str":   (_J_PER_M2_TO_W_PER_M2, 0.0),
    "slhf":  (_J_PER_M2_TO_W_PER_M2, 0.0),
    "sshf":  (_J_PER_M2_TO_W_PER_M2, 0.0),
    # u10, v10, i10fg: m/s — no conversion
    # swvl1-4: m³/m³ — no conversion
    # fal: 0–1 — no conversion
    # lai_hv, lai_lv: m²/m² — no conversion
}

# ~0.5° buffer for safe reprojection coverage
_BBOX_BUFFER_DEG = 0.5


class ERA5LandIngestor(Ingestor):
    """Ingest ERA5-Land weather data from the Copernicus CDS."""

    def __init__(self, cfg: dict) -> None:
        super().__init__(cfg)
        self._mission_str = "era5_land"
        self._cds_client = None  # lazy init

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(
        self,
        location: str,
        date_range: Tuple[str, str],
        sentinel_dates: Optional[List[str]] = None,
    ) -> List[str]:
        """Download and process ERA5-Land data.

        Parameters
        ----------
        location:
            Location identifier (matches a .geojson file in resources/locations/).
        date_range:
            (date_start, date_end) strings in YYYYMMDD format.
        sentinel_dates:
            If provided, only fetch data for these specific dates (YYYYMMDD
            strings). Useful for temporal alignment with Sentinel acquisitions.
            If None, fetches every day in date_range.

        Returns
        -------
        List of product directory names (e.g. ["ERA5L_20260101", ...]).
        """
        ref_crs, poly = self._location_geom(location)
        downloads_path, cache_path = self.paths(location)
        os.makedirs(downloads_path, exist_ok=True)
        os.makedirs(cache_path, exist_ok=True)

        dates = self._resolve_dates(date_range, sentinel_dates)
        if not dates:
            self.logger.warning("No dates to process for ERA5-Land")
            return []

        bbox = self._bbox_from_poly(poly)
        era5_cfg = self.cfg.get("ingestors", {}).get("era5_land", {})
        hour = era5_cfg.get("default_hour", "12:00")

        products = []
        for date_str in dates:
            out_dir = os.path.join(cache_path, f"ERA5L_{date_str}")
            if self._date_output_complete(out_dir, ref_crs, poly):
                self.logger.info("ERA5-Land %s: skipping (outputs exist)", date_str)
                products.append(f"ERA5L_{date_str}")
                continue

            self.logger.info("ERA5-Land %s: downloading", date_str)
            nc_path = self._request_era5(date_str, hour, bbox, downloads_path)
            if nc_path is None:
                self.logger.warning("ERA5-Land %s: download failed, skipping", date_str)
                continue

            self.logger.info("ERA5-Land %s: converting to GeoTIFFs", date_str)
            self._netcdf_to_geotiffs(nc_path, ref_crs, poly, out_dir)
            self._compute_derived(out_dir)
            products.append(f"ERA5L_{date_str}")

        return products

    # ------------------------------------------------------------------
    # CDS connectivity
    # ------------------------------------------------------------------

    def _connect_cds(self):
        """Create and return a cdsapi.Client, caching it for reuse."""
        if self._cds_client is not None:
            return self._cds_client

        import cdsapi  # noqa: import-outside-toplevel

        era5_cfg = self.cfg.get("ingestors", {}).get("era5_land", {})

        url = (
            os.environ.get("CDSAPI_URL")
            or era5_cfg.get("cdsapi_url")
        )
        key = (
            os.environ.get("CDSAPI_KEY")
            or era5_cfg.get("cdsapi_key")
        )

        if url and key:
            self._cds_client = cdsapi.Client(url=url, key=key)
        else:
            # Fall back to ~/.cdsapirc
            self._cds_client = cdsapi.Client()

        return self._cds_client

    # ------------------------------------------------------------------
    # Download
    # ------------------------------------------------------------------

    def _request_era5(
        self, date_str: str, hour: str, bbox: List[float], downloads_path: str
    ) -> Optional[str]:
        """Download a single-day ERA5-Land NetCDF from the CDS.

        Parameters
        ----------
        date_str:
            Date in YYYYMMDD format.
        hour:
            UTC hour string, e.g. "12:00".
        bbox:
            [north, west, south, east] bounding box in degrees.
        downloads_path:
            Directory where the .nc file will be saved.

        Returns
        -------
        Path to the downloaded .nc file, or None on failure.
        """
        hour_tag = hour.replace(":", "")
        nc_fname = f"ERA5L_{date_str}_{hour_tag}.nc"
        nc_path = os.path.join(downloads_path, nc_fname)

        if os.path.exists(nc_path):
            if self._is_valid_netcdf(nc_path):
                self.logger.info("ERA5-Land %s: NetCDF already on disk, reusing", date_str)
                return nc_path
            else:
                self.logger.warning(
                    "ERA5-Land %s: cached NetCDF is corrupt, deleting and re-downloading",
                    date_str,
                )
                os.remove(nc_path)

        # Parse date
        dt = datetime.strptime(date_str, "%Y%m%d")
        year = str(dt.year)
        month = f"{dt.month:02d}"
        day = f"{dt.day:02d}"

        era5_cfg = self.cfg.get("ingestors", {}).get("era5_land", {})
        variables = era5_cfg.get("variables", list(_RAW_VARIABLES.keys()))
        # Map short names back to long names if needed
        long_var_names = []
        short_to_long = {v: k for k, v in _RAW_VARIABLES.items()}
        for v in variables:
            long_var_names.append(short_to_long.get(v, v))

        request = {
            "variable": long_var_names,
            "year": year,
            "month": month,
            "day": day,
            "time": hour,
            "area": bbox,  # [north, west, south, east]
            "data_format": "netcdf",       # new CDS API (2024+)
            "download_format": "unarchived",  # prevent ZIP wrapping
            "format": "netcdf",            # old CDS API compat
        }

        try:
            client = self._connect_cds()
            nc_path_part = nc_path + ".part"
            client.retrieve("reanalysis-era5-land", request, nc_path_part)
            # New CDS API may still return a ZIP even with download_format=unarchived
            # when the dataset has multiple files; extract if needed.
            nc_path_part = self._extract_if_zip(nc_path_part, downloads_path)
            os.replace(nc_path_part, nc_path)
        except Exception as exc:
            self.logger.error("ERA5-Land %s: CDS download failed: %s", date_str, exc)
            # Clean up partial files
            for p in [nc_path + ".part", nc_path + ".part.extracted"]:
                if os.path.exists(p):
                    os.remove(p)
            return None

        return nc_path

    # ------------------------------------------------------------------
    # NetCDF → GeoTIFF conversion
    # ------------------------------------------------------------------

    def _netcdf_to_geotiffs(
        self, nc_path: str, ref_crs: str, poly, out_dir: str
    ) -> None:
        """Convert ERA5-Land NetCDF to individual GeoTIFFs per variable.

        Reprojects each variable to ``ref_crs`` and crops to the AOI polygon.

        Parameters
        ----------
        nc_path:
            Path to the downloaded ERA5-Land .nc file.
        ref_crs:
            Target CRS (e.g. "EPSG:32720").
        poly:
            GeoJSON geometry (WGS84) of the area of interest.
        out_dir:
            Output directory for the GeoTIFFs.
        """
        import netCDF4 as nc  # noqa: import-outside-toplevel

        os.makedirs(out_dir, exist_ok=True)

        ds = nc.Dataset(nc_path, "r")
        try:
            lats = ds.variables["latitude"][:]
            lons = ds.variables["longitude"][:]

            # ERA5 latitudes may be ordered north→south; ensure ascending for
            # rasterio (transform assumes top-left origin with negative y-step).
            lat_step = float(lats[1] - lats[0]) if len(lats) > 1 else -0.1
            lon_step = float(lons[1] - lons[0]) if len(lons) > 1 else 0.1

            # Build affine transform for EPSG:4326 grid
            # rasterio convention: transform maps pixel (col, row) → (x, y)
            # We write data with lat from top (max) to bottom (min).
            if lat_step > 0:
                # ascending → flip to get top-to-bottom
                lats_ordered = lats[::-1]
                flip_lat = True
            else:
                lats_ordered = lats
                flip_lat = False

            west = float(lons[0]) - abs(lon_step) / 2.0
            north = float(lats_ordered[0]) + abs(lat_step) / 2.0
            east = float(lons[-1]) + abs(lon_step) / 2.0
            south = float(lats_ordered[-1]) - abs(lat_step) / 2.0

            n_rows = len(lats)
            n_cols = len(lons)

            transform_4326 = from_bounds(west, south, east, north, n_cols, n_rows)
            src_crs = CRS.from_epsg(4326)

            era5_cfg = self.cfg.get("ingestors", {}).get("era5_land", {})
            short_vars = era5_cfg.get("variables", list(_RAW_VARIABLES.values()))

            for short_name in short_vars:
                if short_name not in ds.variables:
                    self.logger.warning(
                        "Variable %s not found in NetCDF, skipping", short_name
                    )
                    continue

                raw = ds.variables[short_name][:]

                # Handle time dimension: pick first time step
                if raw.ndim == 3:
                    raw = raw[0, :, :]
                elif raw.ndim == 2:
                    pass
                else:
                    self.logger.warning(
                        "Unexpected shape %s for %s, skipping", raw.shape, short_name
                    )
                    continue

                # Extract the mask BEFORE np.array() strips it.
                # netCDF4 masked arrays carry a fill_value (e.g. 9.97e+36) that
                # np.array() silently drops, leaving huge sentinel values in the
                # array that look like valid data and corrupt bilinear resampling.
                fill_val = -9999.0
                mask = np.ma.getmaskarray(raw)  # always a bool array
                data = np.where(mask, fill_val, np.array(raw, dtype=np.float32)).astype(np.float32)

                if flip_lat:
                    data = data[::-1, :]

                # Apply unit conversion (valid pixels only)
                if short_name in _UNIT_CONVERSIONS:
                    scale, offset = _UNIT_CONVERSIONS[short_name]
                    valid = data != fill_val
                    data = np.where(valid, data * scale + offset, fill_val)

                out_fname = os.path.join(out_dir, f"{short_name}.tif")
                out_fname_part = out_fname + ".part"

                with tempfile.TemporaryDirectory(prefix="satview_era5_") as tmpdir:
                    tmp_tif = os.path.join(tmpdir, f"{short_name}_4326.tif")

                    # Write raw GeoTIFF in EPSG:4326
                    meta = {
                        "driver": "GTiff",
                        "dtype": "float32",
                        "width": n_cols,
                        "height": n_rows,
                        "count": 1,
                        "crs": src_crs,
                        "transform": transform_4326,
                        "nodata": fill_val,
                    }
                    with rio.open(tmp_tif, "w", **meta) as dst:
                        dst.write(data[np.newaxis, :, :])

                    # Reproject to target CRS (in-place)
                    reproject_inplace(tmp_tif, crs=CRS.from_user_input(ref_crs))

                    # Crop to AOI bounds
                    with rio.open(tmp_tif) as src_tif:
                        tif_crs = src_tif.crs
                        poly_in_crs = transform_geom(src_crs, tif_crs, poly)
                        aoi_bounds = bounds(poly_in_crs)

                        # Read the whole reprojected image
                        reprojected_data = src_tif.read(1)
                        reprojected_transform = src_tif.transform
                        reprojected_meta = src_tif.meta.copy()

                    # Write final output atomically
                    reprojected_meta["driver"] = "GTiff"
                    with rio.open(out_fname_part, "w", **reprojected_meta) as dst:
                        dst.write(reprojected_data[np.newaxis, :, :])

                os.replace(out_fname_part, out_fname)
                self.logger.info("ERA5-Land: wrote %s", out_fname)

        finally:
            ds.close()

    # ------------------------------------------------------------------
    # Derived variable computation
    # ------------------------------------------------------------------

    def _compute_derived(self, out_dir: str) -> None:
        """Compute wind speed, wind direction, and relative humidity TIFs.

        Reads raw u10/v10/t2m/d2m TIFs from out_dir and writes derived TIFs
        to the same directory, preserving spatial metadata.
        """
        u10_path = os.path.join(out_dir, "u10.tif")
        v10_path = os.path.join(out_dir, "v10.tif")
        t2m_path = os.path.join(out_dir, "t2m.tif")
        d2m_path = os.path.join(out_dir, "d2m.tif")

        # Wind speed and direction require u10 and v10
        if os.path.exists(u10_path) and os.path.exists(v10_path):
            with rio.open(u10_path) as u_src, rio.open(v10_path) as v_src:
                u10 = u_src.read(1).astype(np.float32)
                v10 = v_src.read(1).astype(np.float32)
                meta = u_src.meta.copy()
                nodata = u_src.nodata

            # Wind speed: sqrt(u² + v²)
            speed = np.sqrt(u10 ** 2 + v10 ** 2)
            if nodata is not None:
                invalid = (u10 == nodata) | (v10 == nodata)
                speed = np.where(invalid, nodata, speed)

            self._write_derived_tif(
                os.path.join(out_dir, "wind_speed.tif"), speed, meta
            )

            # Wind direction (meteorological: direction FROM which wind blows)
            # atan2(-u, -v) gives direction in radians, convert to degrees [0, 360)
            direction = np.degrees(np.arctan2(-u10, -v10))
            direction = np.where(direction < 0, direction + 360.0, direction)
            if nodata is not None:
                direction = np.where(invalid, nodata, direction)

            self._write_derived_tif(
                os.path.join(out_dir, "wind_direction.tif"), direction, meta
            )
        else:
            self.logger.warning(
                "ERA5-Land: u10 or v10 missing in %s, skipping wind derived", out_dir
            )

        # Relative humidity requires t2m and d2m
        if os.path.exists(t2m_path) and os.path.exists(d2m_path):
            with rio.open(t2m_path) as t_src, rio.open(d2m_path) as d_src:
                t2m = t_src.read(1).astype(np.float32)
                d2m = d_src.read(1).astype(np.float32)
                meta = t_src.meta.copy()
                nodata = t_src.nodata

            # Magnus formula — t2m and d2m are already in °C
            es = 6.1078 * np.exp(17.27 * t2m / (t2m + 237.3))
            e = 6.1078 * np.exp(17.27 * d2m / (d2m + 237.3))
            rh = np.clip((e / np.where(es > 0, es, np.nan)) * 100.0, 0.0, 100.0)

            if nodata is not None:
                invalid = (t2m == nodata) | (d2m == nodata)
                rh = np.where(invalid, nodata, rh)

            self._write_derived_tif(
                os.path.join(out_dir, "relative_humidity.tif"), rh, meta
            )
        else:
            self.logger.warning(
                "ERA5-Land: t2m or d2m missing in %s, skipping RH", out_dir
            )

    @staticmethod
    def _write_derived_tif(path: str, data: np.ndarray, meta: dict) -> None:
        """Write a 2-D float32 array as a GeoTIFF using atomic rename."""
        meta = meta.copy()
        meta.update({"count": 1, "dtype": "float32"})
        path_part = path + ".part"
        with rio.open(path_part, "w", **meta) as dst:
            dst.write(data[np.newaxis, :, :])
        os.replace(path_part, path)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _is_valid_netcdf(path: str) -> bool:
        """Return True if *path* can be opened as a NetCDF4 dataset."""
        try:
            import netCDF4 as nc  # noqa: import-outside-toplevel
            ds = nc.Dataset(path, "r")
            ds.close()
            return True
        except Exception:
            return False

    @staticmethod
    def _extract_if_zip(path: str, dest_dir: str) -> str:
        """If *path* is a ZIP archive, extract the first .nc inside and return its path.

        The new CDS API (2024+) wraps NetCDF files in a ZIP archive.
        Returns *path* unchanged if it is already a valid NetCDF.
        """
        import zipfile  # noqa: import-outside-toplevel

        if not zipfile.is_zipfile(path):
            return path

        with zipfile.ZipFile(path, "r") as zf:
            nc_members = [m for m in zf.namelist() if m.endswith(".nc")]
            if not nc_members:
                raise OSError(
                    f"ZIP archive {path!r} contains no .nc files: {zf.namelist()}"
                )
            # Extract to a sibling .extracted file so we can rename atomically
            member = nc_members[0]
            extracted_path = path + ".extracted"
            with zf.open(member) as src, open(extracted_path, "wb") as dst:
                dst.write(src.read())

        os.remove(path)
        return extracted_path

    def _parse_date(self, pr: str) -> str:
        """Extract YYYYMMDD string from a product name like 'ERA5L_YYYYMMDD'."""
        # pr may be "ERA5L_20260101" or full path ending in that
        basename = os.path.basename(pr.rstrip("/"))
        # Expected format: ERA5L_YYYYMMDD
        parts = basename.split("_")
        if len(parts) >= 2:
            return parts[1][:8]
        raise ValueError(f"Cannot parse date from ERA5-Land product name: {pr!r}")

    def _bbox_from_poly(self, poly) -> List[float]:
        """Return [north, west, south, east] bbox with a buffer for CDS request.

        Assumes poly is in WGS84 (EPSG:4326).
        """
        # geojson bounds returns (west, south, east, north) in WGS84
        aoi_bounds = bounds(poly)
        west, south, east, north = aoi_bounds

        buf = _BBOX_BUFFER_DEG
        north_buf = min(north + buf, 90.0)
        south_buf = max(south - buf, -90.0)
        west_buf = max(west - buf, -180.0)
        east_buf = min(east + buf, 180.0)

        return [north_buf, west_buf, south_buf, east_buf]

    def _resolve_dates(
        self,
        date_range: Tuple[str, str],
        sentinel_dates: Optional[List[str]],
    ) -> List[str]:
        """Return sorted list of YYYYMMDD strings to process."""
        if sentinel_dates is not None:
            return sorted(set(sentinel_dates))

        d_start = datetime.strptime(date_range[0], "%Y%m%d")
        d_end = datetime.strptime(date_range[1], "%Y%m%d")
        dates = []
        current = d_start
        while current <= d_end:
            dates.append(current.strftime("%Y%m%d"))
            current += timedelta(days=1)
        return dates

    def _date_output_complete(self, out_dir: str, ref_crs: str, poly) -> bool:
        """Return True if all 9 expected TIF outputs exist and cover the AOI."""
        all_vars = list(_RAW_VARIABLES.values()) + _DERIVED_VARIABLES
        for var in all_vars:
            tif_path = os.path.join(out_dir, f"{var}.tif")
            if not self._output_covers_aoi(tif_path, ref_crs, poly):
                return False
        return True
