from setuptools import setup, find_packages

setup(
    name="satview",
    version="0.1.0",
    description="Satellite image download and visualization toolkit",
    packages=find_packages(exclude=["tests", "tests.*"]),
    python_requires=">=3.8",
    install_requires=[
        "affine>=2.3.0",
        "geojson>=2.5.0",
        "numpy>=1.21.0",
        "Pillow>=9.1.1",
        "psutil>=5.9.0",
        "rasterio>=1.2.10",
    ],
    extras_require={
        "sentinel": ["requests>=2.28.0", "tqdm>=4.60.0"],
        "mp4": ["matplotlib>=3.4.2"],
        "era5": ["cdsapi>=0.7.0", "netCDF4>=1.6.0"],
        "analysis": ["pandas>=2.0.0"],
    },
    scripts=[
        "bin/download.py",
        "bin/animate.py",
        "bin/status.py",
    ],
    entry_points={
        "console_scripts": [
            "satview-download=bin.download:main",
            "satview-animate=bin.animate:main",
            "satview-status=bin.status:main",
        ],
    },
)
