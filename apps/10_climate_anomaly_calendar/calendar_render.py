"""Climate Anomaly Calendar renderer.

GitHub-contributions-style grid where each cell = one day,
colored by anomaly Z-score for the chosen variable.
"""

import calendar
import math
from datetime import datetime, date, timedelta

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    import matplotlib.colors as mcolors
    _MPL = True
except ImportError:
    _MPL = False

BG = "#0d1117"
SURFACE = "#161b22"
TEXT = "#c9d1d9"
MUTED = "#8b949e"

COLORMAPS = {
    "t2m":               "RdBu_r",      # cool=cold, warm=hot
    "tp":                "BrBG",         # brown=dry, green=wet
    "ndvi":              "RdYlGn",       # red=stressed, green=thriving
    "relative_humidity": "BrBG",
    "wind_speed":        "PuOr",
}

VARIABLE_LABELS = {
    "t2m": "Temperature anomaly",
    "tp": "Precipitation anomaly",
    "ndvi": "NDVI anomaly",
    "relative_humidity": "Relative humidity anomaly",
    "wind_speed": "Wind speed anomaly",
}


def _require_mpl():
    if not _MPL:
        raise ImportError("matplotlib required: pip install matplotlib>=3.4.2")


def _date_range(year):
    """Generate all dates in a year."""
    d = date(year, 1, 1)
    while d.year == year:
        yield d
        d += timedelta(days=1)


def render_year(
    anomaly_by_date: dict,
    year: int,
    variable: str = "t2m",
    output_path: str = None,
    dpi: int = 200,
    style: str = "github",
    vmin: float = -3.0,
    vmax: float = 3.0,
):
    """Render a single-year anomaly calendar.

    Parameters
    ----------
    anomaly_by_date:
        Dict mapping ``datetime.date`` → z-score float.  Missing dates are gray.
    year:
        Calendar year to render.
    variable:
        Variable name for title and colormap selection.
    output_path:
        PNG path (default: auto-named).
    dpi:
        Output resolution.
    style:
        ``"github"`` (dark, square cells), ``"heatmap"`` (no borders),
        ``"diverging"`` (diverging white-center).
    vmin, vmax:
        Z-score color range (clipped to this range).

    Returns
    -------
    str
        Output file path.
    """
    _require_mpl()

    cmap_name = COLORMAPS.get(variable, "RdYlGn")
    if style == "diverging":
        cmap_name = "RdBu_r"
    norm = mcolors.TwoSlopeNorm(vmin=vmin, vcenter=0, vmax=vmax) if style == "diverging" \
        else mcolors.Normalize(vmin=vmin, vmax=vmax)

    cmap = plt.get_cmap(cmap_name)

    # Layout: 53 ISO weeks × 7 days
    fig_w, fig_h = 16, 3.5
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor=BG)
    ax = fig.add_axes([0.05, 0.15, 0.88, 0.72])
    ax.set_facecolor(BG)

    cell_size = 1.0
    gap = 0.1

    all_dates = list(_date_range(year))

    for d in all_dates:
        iso = d.isocalendar()
        week = iso[1] - 1  # 0-indexed
        # Adjust week: if Jan 1 is in week 52/53 of previous year, shift forward
        if d.month == 1 and iso[1] > 50:
            week = 0
        elif d.month == 12 and iso[1] == 1:
            week = 52

        weekday = d.weekday()  # 0=Mon

        x = week * (cell_size + gap)
        y = (6 - weekday) * (cell_size + gap)  # flip so Mon at bottom

        z = anomaly_by_date.get(d)
        if z is None or math.isnan(z):
            color = SURFACE
            ec = "#30363d"
        else:
            z_clipped = max(vmin, min(vmax, z))
            color = cmap(norm(z_clipped))
            ec = "none" if style == "heatmap" else "#0d1117"

        rect = mpatches.FancyBboxPatch(
            (x, y), cell_size, cell_size,
            boxstyle="round,pad=0.05",
            facecolor=color,
            edgecolor=ec,
            linewidth=0.3,
        )
        ax.add_patch(rect)

    # Month labels
    prev_week = -1
    for d in all_dates:
        if d.day == 1:
            iso = d.isocalendar()
            week = iso[1] - 1
            if d.month == 1 and iso[1] > 50:
                week = 0
            if week != prev_week:
                x = week * (cell_size + gap) + cell_size / 2
                ax.text(x, 7.5, d.strftime("%b"), ha="center", va="bottom",
                        color=MUTED, fontsize=8)
                prev_week = week

    # Day-of-week labels
    days = ["Mon", "Wed", "Fri"]
    ys = [6, 4, 2]
    for day, y in zip(days, ys):
        ax.text(-0.8, y * (cell_size + gap) + cell_size / 2,
                day, ha="right", va="center", color=MUTED, fontsize=7)

    ax.set_xlim(-1, 54 * (cell_size + gap))
    ax.set_ylim(-0.5, 8.5)
    ax.axis("off")

    label = VARIABLE_LABELS.get(variable, variable)
    fig.suptitle(f"{year} — {label}", color=TEXT, fontsize=13, fontweight="bold", y=0.98)

    # Colorbar
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, orientation="horizontal", fraction=0.02,
                        pad=0.05, shrink=0.35, aspect=40)
    cbar.set_label("Z-score", color=MUTED, fontsize=8)
    cbar.ax.tick_params(colors=MUTED, labelsize=7)
    cbar.outline.set_edgecolor("#30363d")

    if output_path is None:
        output_path = f"calendar_{variable}_{year}.png"

    fig.savefig(output_path, dpi=dpi, bbox_inches="tight",
                facecolor=BG, edgecolor=BG)
    plt.close(fig)
    return output_path


def render_multi_year_poster(
    anomaly_by_date_by_var: dict,
    years: list,
    output_path: str = "calendar_poster.png",
    dpi: int = 200,
):
    """Render a multi-variable multi-year poster (stacked calendars)."""
    _require_mpl()
    import tempfile
    from PIL import Image as PILImage

    row_paths = []
    for variable, anomaly_by_date in anomaly_by_date_by_var.items():
        row_imgs = []
        for year in years:
            # Filter to this year
            year_data = {d: v for d, v in anomaly_by_date.items() if d.year == year}
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                p = render_year(year_data, year, variable=variable,
                                output_path=tmp.name, dpi=dpi)
                row_imgs.append(PILImage.open(p))

        # Stitch row
        total_w = sum(img.width for img in row_imgs)
        max_h = max(img.height for img in row_imgs)
        row = PILImage.new("RGB", (total_w, max_h), color=(13, 17, 23))
        x = 0
        for img in row_imgs:
            row.paste(img, (x, 0))
            x += img.width
        row_paths.append(row)

    # Stack rows vertically
    total_h = sum(r.height for r in row_paths)
    max_w = max(r.width for r in row_paths)
    poster = PILImage.new("RGB", (max_w, total_h), color=(13, 17, 23))
    y = 0
    for row in row_paths:
        poster.paste(row, (0, y))
        y += row.height

    poster.save(output_path, dpi=(dpi, dpi))
    return output_path
