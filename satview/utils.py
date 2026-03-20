import numpy as np

import psutil

import rasterio as rio

from rasterio.crs import CRS
from rasterio.mask import mask
from rasterio.warp import transform_geom, calculate_default_transform, reproject, Resampling

from PIL import Image

from affine import Affine


EPS = 1e-6


def available_memory() -> int:
    return psutil.virtual_memory().available / 1024**3  # in GB


def cpu_count() -> int:
    return psutil.cpu_count(logical=False)


_WGS84 = CRS.from_epsg(4326)


def reproject_inplace(path: str, crs=None, resolution=None) -> None:
    if crs is None:
        crs = _WGS84
    with rio.MemoryFile() as memfile:
        with rio.open(path) as src:
            if src.crs == crs and resolution is None:
                return

            cdt_kwargs = {}
            if resolution is not None:
                cdt_kwargs["resolution"] = resolution

            transform, width, height = calculate_default_transform(
                src.crs, crs, src.width, src.height, *src.bounds, **cdt_kwargs
            )

            # pixel alignment magic
            res = resolution if resolution is not None else (transform.a, -transform.e)
            new_transform = transform.to_gdal()
            new_transform = (
                round(new_transform[0] / res[0], 0) * res[0],
                new_transform[1],
                new_transform[2],
                round(new_transform[3] / res[1], 0) * res[1],
                new_transform[4],
                new_transform[5]
            )
            new_transform = Affine.from_gdal(*new_transform)

            meta = src.meta.copy()
            meta.update({
                "crs": crs,
                "transform": new_transform,
                "width": width,
                "height": height
            })

            reproject_kwargs = {}
            if resolution is not None:
                reproject_kwargs["dst_resolution"] = resolution

            with memfile.open(**meta) as m_dst:
                for i in range(1, src.count + 1):
                    reproject(
                        source=rio.band(src, i),
                        destination=rio.band(m_dst, i),
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=new_transform,
                        dst_crs=crs,
                        resampling=Resampling.bilinear,
                        num_threads=cpu_count(),
                        **reproject_kwargs
                    )
        with rio.open(path, 'w', **meta) as dst, memfile.open() as m_dst:
            dst.write(m_dst.read())


def mask_inplace(path: str, poly) -> None:
    with rio.MemoryFile() as memfile:
        with rio.open(path) as src:
            poly_ = transform_geom(CRS.from_epsg(4326), src.crs, poly)
            im, transform = mask(src, [poly_,], crop=True, filled=False)

            meta = src.meta.copy()
            meta.update({
                "transform": transform,
                "width": im.shape[2],
                "height": im.shape[1]
            })

            with memfile.open(**meta) as m_dst:
                m_dst.write(im)

        with rio.open(path, 'w', **meta) as dst, memfile.open() as m_dst:
            dst.write(m_dst.read())


def p_normalize(x, p=1, eps=EPS, clip=False, bounds=None, nodata_mask=None):
    """
    normalizes the (P, 100-P) percentile to the [0, 1] interval channelwise

    nodata_mask : (H, W) bool array where True = nodata pixel.
        When provided, percentiles are computed only from valid (non-nodata)
        pixels. Ignored when bounds is not None.
    """
    if x.ndim != 3:
        raise ValueError("array must have three dimensions")

    if bounds is not None:
        xmin, xmax = bounds
        x = (x - xmin) / (xmax - xmin + np.float32(eps))
        if clip:
            return np.clip(x, 0, 1)
        return x

    if nodata_mask is not None:
        valid = ~nodata_mask
        out = np.empty_like(x)
        for i, channel in enumerate(x):
            vals = channel[valid]
            if vals.size == 0:
                xmin_v, xmax_v = 0.0, 1.0
            else:
                xmin_v = np.percentile(vals, p)
                xmax_v = np.percentile(vals, 100 - p)
            out[i, ...] = (channel - xmin_v) / (xmax_v - xmin_v + np.float32(eps))
        x = out
        if clip:
            return np.clip(x, 0, 1)
        return x

    if (x.size / 1024**3) < 0.1:  # max size (in GB)
        xmin = np.percentile(x, p, axis=(1, 2)).reshape(-1, 1, 1)
        xmax = np.percentile(x, 100-p, axis=(1, 2)).reshape(-1, 1, 1)
        x = (x - xmin) / (xmax - xmin + np.float32(eps))
    else:
        # memory friendly — normalize one channel at a time but avoid
        # mutating the caller's array by writing into a fresh buffer.
        out = np.empty_like(x)
        for i, channel in enumerate(x):
            xmin = np.percentile(channel, p)
            xmax = np.percentile(channel, 100-p)
            out[i, ...] = (channel - xmin) / (xmax - xmin + np.float32(eps))
        x = out
    if clip:
        return np.clip(x, 0, 1)
    return x


def save_preview(raster, fname, logger=None):
    if raster.ndim == 2:
        raster = raster[None, ...]

    im = p_normalize(raster.astype(np.float32), clip=True)
    im = (255. * im).astype(np.uint8)

    if raster.shape[0] == 1:
        im = Image.fromarray(im[0], mode="L")
    elif raster.shape[0] == 3:
        im = np.moveaxis(im, 0, -1)
        im = Image.fromarray(im, mode="RGB")
    else:
        raise ValueError(
            f"save_preview supports 1 or 3 bands, got {raster.shape[0]}"
        )

    im.save(fname)  # compress_level=0)

    if logger is not None:
        logger.info(f"{fname} saved")
    return
