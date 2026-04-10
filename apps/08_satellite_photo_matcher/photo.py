"""EXIF GPS and datetime extraction from JPEG/TIFF photos.

Extracts GPS coordinates and capture time from photo metadata using Pillow.
Handles both hemispheres and common EXIF GPS tag layouts.
"""

from datetime import datetime


def _dms_to_decimal(dms, ref: str) -> float:
    """Convert DMS (degrees/minutes/seconds) to decimal degrees."""
    degrees, minutes, seconds = dms
    # IFDRational or tuple/float
    d = float(degrees) if not hasattr(degrees, 'numerator') else degrees.numerator / degrees.denominator
    m = float(minutes) if not hasattr(minutes, 'numerator') else minutes.numerator / minutes.denominator
    s = float(seconds) if not hasattr(seconds, 'numerator') else seconds.numerator / seconds.denominator
    decimal = d + m / 60.0 + s / 3600.0
    if ref in ("S", "W"):
        decimal = -decimal
    return decimal


def extract_gps(image_path: str):
    """Extract GPS coordinates from a JPEG/TIFF EXIF.

    Parameters
    ----------
    image_path:
        Path to the image file.

    Returns
    -------
    tuple of (float, float) — (latitude, longitude) in WGS84 decimal degrees,
    or ``None`` if no GPS data is found.
    """
    try:
        from PIL import Image, ExifTags
    except ImportError:
        raise ImportError("Pillow required: pip install Pillow>=9.1.1")

    try:
        img = Image.open(image_path)
        exif_data = img._getexif()
        if exif_data is None:
            return None

        # Map tag IDs to names
        tag_map = {v: k for k, v in ExifTags.TAGS.items()}
        gps_tag_id = tag_map.get("GPSInfo")
        if gps_tag_id is None or gps_tag_id not in exif_data:
            return None

        gps_info = exif_data[gps_tag_id]
        gps_tags = {ExifTags.GPSTAGS.get(k, k): v for k, v in gps_info.items()}

        lat_dms = gps_tags.get("GPSLatitude")
        lat_ref = gps_tags.get("GPSLatitudeRef", "N")
        lon_dms = gps_tags.get("GPSLongitude")
        lon_ref = gps_tags.get("GPSLongitudeRef", "E")

        if lat_dms is None or lon_dms is None:
            return None

        lat = _dms_to_decimal(lat_dms, lat_ref)
        lon = _dms_to_decimal(lon_dms, lon_ref)
        return lat, lon

    except Exception:
        return None


def extract_datetime(image_path: str):
    """Extract the capture datetime from EXIF DateTimeOriginal.

    Returns
    -------
    datetime or None
    """
    try:
        from PIL import Image, ExifTags
        img = Image.open(image_path)
        exif_data = img._getexif()
        if exif_data is None:
            return None

        for tag_id, value in exif_data.items():
            tag = ExifTags.TAGS.get(tag_id, "")
            if tag == "DateTimeOriginal":
                try:
                    return datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
                except ValueError:
                    return None
        return None
    except Exception:
        return None
