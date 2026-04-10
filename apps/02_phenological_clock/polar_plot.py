"""Polar (circular) NDVI time-series renderer.

Produces a publication-quality polar scatter plot where:
  - Each ring = one calendar year.
  - Angular position = day-of-year (0 = Jan 1, 2π = Dec 31).
  - Color = mean NDVI for that observation.
  - Dark background for visual impact.

Requires matplotlib and numpy (both available via satview[mp4]).
"""

import math

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.colors as mcolors
    _MPL_AVAILABLE = True
except ImportError:
    _MPL_AVAILABLE = False


BG_COLOR = "#1a1a2e"
CMAP_NAME = "RdYlGn"
MIN_NDVI = -0.1
MAX_NDVI = 0.9


def _require_mpl():
    if not _MPL_AVAILABLE:
        raise ImportError(
            "matplotlib is required. Install: pip install matplotlib>=3.4.2"
        )


def render(
    records: list,
    title: str = "Phenological Clock",
    output_path: str = "phenoclock.png",
    dpi: int = 300,
    dot_size: float = 18.0,
):
    """Render a polar NDVI scatter plot.

    Parameters
    ----------
    records:
        List of dicts with keys ``"date"`` (datetime) and ``"ndvi"`` (float).
    title:
        Plot title.
    output_path:
        PNG file path to write.
    dpi:
        Output resolution.
    dot_size:
        Scatter dot size in points.
    """
    _require_mpl()

    if not records:
        raise ValueError("No records to plot.")

    # Sort by date
    records = sorted(records, key=lambda r: r["date"])

    years = sorted({r["date"].year for r in records})
    n_years = len(years)
    year_index = {y: i for i, y in enumerate(years)}

    # Convert to polar coordinates:
    # theta = day-of-year normalised to [0, 2π)
    # r     = year ring (innermost = oldest)
    r_inner = 1.0
    r_step = 1.0
    dot_radii = np.array([
        r_inner + year_index[r["date"].year] * r_step
        for r in records
    ])

    def _doy_to_theta(dt):
        import calendar
        days_in_year = 366 if calendar.isleap(dt.year) else 365
        doy = dt.timetuple().tm_yday
        return 2.0 * math.pi * (doy - 1) / days_in_year

    thetas = np.array([_doy_to_theta(r["date"]) for r in records])
    ndvi_values = np.array([r["ndvi"] for r in records])

    # Clamp NDVI to colormap range
    norm = mcolors.Normalize(vmin=MIN_NDVI, vmax=MAX_NDVI)
    cmap = plt.get_cmap(CMAP_NAME)

    fig = plt.figure(figsize=(12, 12), facecolor=BG_COLOR)
    ax = fig.add_subplot(111, projection="polar", facecolor=BG_COLOR)

    # Draw year ring grid lines
    for i, year in enumerate(years):
        r = r_inner + i * r_step
        ax.plot(
            np.linspace(0, 2 * math.pi, 360),
            np.full(360, r),
            color="#333355",
            linewidth=0.4,
            zorder=0,
        )
        # Year label at 12 o'clock (theta=π/2 in standard polar)
        ax.text(
            math.pi / 2,  # top of circle
            r + 0.35,
            str(year),
            ha="center", va="bottom",
            color="#8888aa",
            fontsize=7,
        )

    # Month markers
    month_starts = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    r_max = r_inner + (n_years + 0.5) * r_step
    for doy, name in zip(month_starts, month_names):
        theta = 2.0 * math.pi * (doy - 1) / 365
        ax.plot([theta, theta], [r_inner - 0.3, r_max], color="#44446a", linewidth=0.5, zorder=0)
        ax.text(
            theta, r_max + 0.3, name,
            ha="center", va="bottom",
            color="#aaaacc", fontsize=8, fontweight="bold",
        )

    # Scatter points
    sc = ax.scatter(
        thetas, dot_radii,
        c=ndvi_values, cmap=cmap, norm=norm,
        s=dot_size, alpha=0.85, zorder=3, linewidths=0,
    )

    # Colorbar
    cbar = fig.colorbar(sc, ax=ax, orientation="horizontal", pad=0.08,
                        fraction=0.035, shrink=0.6)
    cbar.set_label("Mean NDVI", color="white", fontsize=11)
    cbar.ax.xaxis.set_tick_params(color="white", labelcolor="white")
    for spine in cbar.ax.spines.values():
        spine.set_edgecolor("white")

    # Formatting
    ax.set_theta_zero_location("N")  # Jan 1 at top
    ax.set_theta_direction(-1)       # Clockwise
    ax.set_rlim(0, r_max + 0.6)
    ax.set_yticks([])
    ax.set_xticks([])
    ax.spines["polar"].set_visible(False)

    fig.suptitle(title, color="white", fontsize=16, fontweight="bold", y=0.97)
    ax.text(
        0, 0,
        f"{n_years}\nyears",
        ha="center", va="center",
        color="#8888aa", fontsize=10,
    )

    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight",
                facecolor=BG_COLOR, edgecolor=BG_COLOR)
    plt.close(fig)
    return output_path
