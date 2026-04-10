"""Satellite postcard layout composition using Pillow.

Produces a styled 1200×900 PNG with:
  - Satellite composite (top 4/5 of card)
  - Caption strip
  - Location / date / weather stats row
  - Watermark

Three style variants:
  dark    — #0d1117 background, white text
  light   — #f5f0e8 background, dark serif-ish text
  vintage — sepia tones, "aged" look
"""

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter


WIDTH = 1200
HEIGHT = 900
IMAGE_HEIGHT = 680   # satellite image portion height
STRIP_HEIGHT = HEIGHT - IMAGE_HEIGHT


STYLES = {
    "dark": {
        "bg": (13, 17, 23),
        "text": (240, 240, 240),
        "caption_bg": (22, 27, 34),
        "meta_text": (139, 148, 158),
        "accent": (88, 166, 255),
    },
    "light": {
        "bg": (245, 240, 232),
        "text": (30, 30, 30),
        "caption_bg": (220, 215, 205),
        "meta_text": (100, 90, 80),
        "accent": (120, 80, 40),
    },
    "vintage": {
        "bg": (210, 190, 160),
        "text": (50, 35, 20),
        "caption_bg": (190, 170, 140),
        "meta_text": (100, 80, 60),
        "accent": (140, 80, 30),
    },
}


def _load_font(size: int, bold: bool = False):
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFPro-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    if bold:
        candidates = [
            "/System/Library/Fonts/SFPro-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ] + candidates
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _apply_vintage(image):
    """Apply a sepia tone to an image."""
    arr = np.array(image.convert("RGB")).astype(np.float32)
    r = arr[:, :, 0] * 0.393 + arr[:, :, 1] * 0.769 + arr[:, :, 2] * 0.189
    g = arr[:, :, 0] * 0.349 + arr[:, :, 1] * 0.686 + arr[:, :, 2] * 0.168
    b = arr[:, :, 0] * 0.272 + arr[:, :, 1] * 0.534 + arr[:, :, 2] * 0.131
    sepia = np.stack([r, g, b], axis=-1).clip(0, 255).astype(np.uint8)
    return Image.fromarray(sepia)


def compose_postcard(
    satellite_image: Image.Image,
    caption: str,
    location_name: str,
    date_str: str,
    weather_stats: dict = None,
    style: str = "dark",
    output_path: str = "postcard.png",
) -> str:
    """Compose a satellite postcard and save to *output_path*.

    Parameters
    ----------
    satellite_image:
        PIL Image of the satellite composite.
    caption:
        One-line poetic description (max ~140 chars).
    location_name:
        Human-readable location.
    date_str:
        Date string like "2024-03-15".
    weather_stats:
        Optional dict with keys: ``t2m`` (°C), ``tp`` (mm), ``wind_speed`` (m/s),
        ``relative_humidity`` (%).
    style:
        One of ``"dark"``, ``"light"``, ``"vintage"``.

    Returns
    -------
    str
        Path of the saved file.
    """
    colors = STYLES.get(style, STYLES["dark"])
    card = Image.new("RGB", (WIDTH, HEIGHT), colors["bg"])
    draw = ImageDraw.Draw(card)

    # ---- Satellite image (top area) ----
    sat = satellite_image.convert("RGB").resize((WIDTH, IMAGE_HEIGHT), Image.LANCZOS)
    if style == "vintage":
        sat = _apply_vintage(sat)
        sat = sat.filter(ImageFilter.SMOOTH)
    card.paste(sat, (0, 0))

    # Gradient fade at bottom of sat image
    fade_h = 60
    for y in range(fade_h):
        alpha = int(255 * (y / fade_h))
        row_color = tuple(
            int(colors["caption_bg"][i] * alpha / 255 + colors["bg"][i] * (1 - alpha / 255))
            for i in range(3)
        )
        draw.rectangle([(0, IMAGE_HEIGHT - fade_h + y), (WIDTH, IMAGE_HEIGHT - fade_h + y + 1)],
                        fill=row_color)

    # ---- Caption strip ----
    caption_y = IMAGE_HEIGHT
    draw.rectangle([(0, caption_y), (WIDTH, HEIGHT)], fill=colors["caption_bg"])

    font_caption = _load_font(24, bold=False)
    font_meta = _load_font(16)
    font_small = _load_font(13)

    # Caption text
    draw.text((40, caption_y + 20), f'"{caption}"', fill=colors["text"], font=font_caption)

    # Location + date row
    meta_y = caption_y + 65
    draw.text((40, meta_y), f"📍 {location_name}", fill=colors["meta_text"], font=font_meta)
    draw.text((40, meta_y + 24), f"🛰  {date_str}", fill=colors["meta_text"], font=font_meta)

    # Weather stats (right side)
    if weather_stats:
        parts = []
        if "t2m" in weather_stats and weather_stats["t2m"] is not None:
            parts.append(f"🌡 {weather_stats['t2m']:.1f}°C")
        if "tp" in weather_stats and weather_stats["tp"] is not None:
            parts.append(f"🌧 {weather_stats['tp']:.1f}mm")
        if "wind_speed" in weather_stats and weather_stats["wind_speed"] is not None:
            parts.append(f"💨 {weather_stats['wind_speed']:.1f}m/s")
        if parts:
            weather_str = "  ".join(parts)
            bbox = draw.textbbox((0, 0), weather_str, font=font_meta)
            w_w = bbox[2] - bbox[0]
            draw.text((WIDTH - w_w - 40, meta_y), weather_str,
                      fill=colors["meta_text"], font=font_meta)

    # Watermark
    wm = "satview · Sentinel-2 / ESA Copernicus"
    bbox = draw.textbbox((0, 0), wm, font=font_small)
    wm_w = bbox[2] - bbox[0]
    draw.text((WIDTH - wm_w - 20, HEIGHT - 20), wm,
              fill=colors["meta_text"], font=font_small)

    # Corner accent
    draw.rectangle([(0, caption_y), (4, HEIGHT)], fill=colors["accent"])

    card.save(output_path, quality=95)
    return output_path
