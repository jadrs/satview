from .ingestor import Ingestor


def __getattr__(name):
    # Lazy-import Sentinel ingestors so that requests + geojson are only
    # pulled in when these classes are actually used.
    if name in ("Sentinel1Ingestor", "Sentinel2Ingestor"):
        from .sentinel import Sentinel1Ingestor, Sentinel2Ingestor
        return {"Sentinel1Ingestor": Sentinel1Ingestor,
                "Sentinel2Ingestor": Sentinel2Ingestor}[name]
    if name == "ERA5LandIngestor":
        from .era5land import ERA5LandIngestor
        return ERA5LandIngestor
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
