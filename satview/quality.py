import numpy as np
import rasterio as rio

from .logging import get_logger

_log = get_logger(__name__)

# SCL classes considered "bad": NoData, Saturated/Defective, Cloud Shadow,
# Cloud Medium Probability, Cloud High Probability, Thin Cirrus
_BAD_SCL_CLASSES = {0, 1, 3, 8, 9, 10}


def scl_clear_fraction(scl_path: str) -> float:
    """Return the fraction of clear pixels in a cropped SCL GeoTIFF.

    Pixels with class 0 (NoData) are excluded from the denominator.
    Returns 0.0 if the file is missing or contains only NoData.
    """
    try:
        with rio.open(scl_path) as src:
            scl = src.read(1)
    except (OSError, rio.errors.RasterioIOError) as exc:
        _log.warning("cannot read SCL file %s: %s", scl_path, exc)
        return 0.0

    valid = scl != 0
    total_valid = int(np.count_nonzero(valid))
    if total_valid == 0:
        return 0.0

    bad = np.isin(scl, list(_BAD_SCL_CLASSES - {0})) & valid
    clear = total_valid - int(np.count_nonzero(bad))
    return clear / total_valid
