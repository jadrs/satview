"""Burn scar visualization renderer.

Four visualization modes:
  strata      — translucent colored layers oldest→newest (geological strata)
  severity    — last fire dNBR severity class
  count       — number of fires per pixel
  years_since — years since last fire
"""

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.colors as mcolors
    import matplotlib.cm as cm
    _MPL = True
except ImportError:
    _MPL = False


BG_COLOR = "#0d1117"
DPI = 200

# dNBR severity bins (Key & Benson 2006)
SEVERITY_BINS = [0.10, 0.27, 0.66]
SEVERITY_LABELS = ["Low", "Moderate-Low", "Moderate-High", "High"]
SEVERITY_COLORS = ["#ffffb2", "#fecc5c", "#fd8d3c", "#e31a1c"]


def _require_mpl():
    if not _MPL:
        raise ImportError("matplotlib is required: pip install matplotlib>=3.4.2")


def _load_band(raster_path, band_index):
    """Read a single band from a multi-band GeoTIFF."""
    import rasterio as rio
    with rio.open(raster_path) as src:
        return src.read(band_index).astype(np.float32)


def render_strata(events, output_path, dpi=DPI):
    """Geological strata: overlay each fire as a translucent colored layer.

    Oldest fires = cool blue tones; newest fires = hot red/orange tones.
    """
    _require_mpl()
    if not events:
        raise ValueError("No events to render.")

    sorted_events = sorted(events, key=lambda e: e["year"])
    n = len(sorted_events)
    cmap = cm.get_cmap("cool_r", n) if n > 1 else cm.get_cmap("Reds", 1)

    h, w = sorted_events[0]["burn_mask"].shape
    fig, ax = plt.subplots(figsize=(12, 10), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    # Base layer: dark terrain
    base = np.zeros((h, w, 3))

    for i, event in enumerate(sorted_events):
        color_rgb = cmap(i / max(n - 1, 1))[:3]
        mask = event["burn_mask"]
        overlay = np.zeros((h, w, 4))
        overlay[mask, :3] = color_rgb
        overlay[mask, 3] = 0.6 + 0.3 * (i / max(n - 1, 1))  # newer = more opaque
        ax.imshow(overlay, aspect="equal", interpolation="nearest")

    ax.set_title(
        f"Burn Scar Archaeology — {n} Fire Events",
        color="white", fontsize=14, pad=12,
    )
    ax.axis("off")

    # Legend
    for i, event in enumerate(sorted_events):
        color_rgb = cmap(i / max(n - 1, 1))[:3]
        ax.add_patch(
            plt.Rectangle((0, 0), 1, 1,
                           facecolor=color_rgb, edgecolor="none",
                           label=f"{event['year']} ({event.get('name', 'Fire')})",
                           alpha=0.8)
        )
    ax.legend(loc="lower left", fontsize=8, facecolor="#1a1a2e", labelcolor="white",
              framealpha=0.8, title="Fire year", title_fontsize=9)

    fig.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight",
                facecolor=BG_COLOR, edgecolor=BG_COLOR)
    plt.close(fig)
    return output_path


def render_severity(raster_path, output_path, dpi=DPI):
    """Render last-fire dNBR as discrete severity classes."""
    _require_mpl()
    last_dnbr = _load_band(raster_path, 4)  # band 4 = last_dnbr
    burn_count = _load_band(raster_path, 1)

    severity = np.zeros_like(last_dnbr, dtype=np.int8)
    burned = burn_count > 0
    for i, thresh in enumerate(SEVERITY_BINS):
        severity[burned & (last_dnbr >= thresh)] = i + 1

    cmap = mcolors.ListedColormap(["#1a1a2e"] + SEVERITY_COLORS)
    bounds = [-0.5, 0.5, 1.5, 2.5, 3.5, 4.5]
    norm = mcolors.BoundaryNorm(bounds, cmap.N)

    fig, ax = plt.subplots(figsize=(12, 10), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    im = ax.imshow(severity, cmap=cmap, norm=norm, interpolation="nearest")
    ax.set_title("Last Fire Severity (dNBR)", color="white", fontsize=14)
    ax.axis("off")

    cbar = fig.colorbar(im, ax=ax, ticks=[0, 1, 2, 3, 4], fraction=0.03)
    cbar.ax.set_yticklabels(["Unburned"] + SEVERITY_LABELS, color="white")
    cbar.ax.yaxis.set_tick_params(color="white")
    cbar.outline.set_edgecolor("white")

    fig.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight",
                facecolor=BG_COLOR, edgecolor=BG_COLOR)
    plt.close(fig)
    return output_path


def render_count(raster_path, output_path, dpi=DPI):
    """Render burn count (number of times each pixel has burned)."""
    _require_mpl()
    burn_count = _load_band(raster_path, 1)

    max_count = int(burn_count.max())
    if max_count == 0:
        max_count = 1

    fig, ax = plt.subplots(figsize=(12, 10), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    im = ax.imshow(burn_count, cmap="YlOrRd", vmin=0, vmax=max_count,
                   interpolation="nearest")
    ax.set_title("Burn Count (2015–present)", color="white", fontsize=14)
    ax.axis("off")
    cbar = fig.colorbar(im, ax=ax, fraction=0.03)
    cbar.set_label("Number of fires", color="white")
    cbar.ax.yaxis.set_tick_params(labelcolor="white")
    cbar.outline.set_edgecolor("white")

    fig.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight",
                facecolor=BG_COLOR, edgecolor=BG_COLOR)
    plt.close(fig)
    return output_path


def render_years_since(raster_path, output_path, dpi=DPI):
    """Render years since last fire."""
    _require_mpl()
    years_since = _load_band(raster_path, 2)  # band 2 = years_since_last
    burn_count = _load_band(raster_path, 1)

    masked = np.where(burn_count > 0, years_since, np.nan)

    fig, ax = plt.subplots(figsize=(12, 10), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    im = ax.imshow(masked, cmap="RdYlGn", vmin=0, vmax=15, interpolation="nearest")
    ax.set_title("Years Since Last Fire", color="white", fontsize=14)
    ax.axis("off")
    cbar = fig.colorbar(im, ax=ax, fraction=0.03)
    cbar.set_label("Years", color="white")
    cbar.ax.yaxis.set_tick_params(labelcolor="white")
    cbar.outline.set_edgecolor("white")

    fig.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight",
                facecolor=BG_COLOR, edgecolor=BG_COLOR)
    plt.close(fig)
    return output_path
