# Plan: Satellite Postcard Generator

## Overview
For any date + location, render a beautiful satellite composite, overlay weather stats (temp, wind, humidity), and have a VLM write a poetic one-line description of the scene. Output: a shareable "postcard from space" — a styled image you can send via Telegram, email, or post to social media. Could also be a Telegram bot responding to `/postcard` commands.

## Architecture

```
bin/postcard.py
    ├── satview download pipeline  (existing)
    ├── animate.py composite renderer  (existing)
    ├── overlays.py weather overlays  (existing)
    ├── satview/postcard.py
    │     ├── _render_postcard_layout()  new: layout composer
    │     ├── _generate_caption()        new: VLM API call
    │     └── _compose_final_image()     new: final assembly
    └── Telegram bot (optional)
```

## Existing Code to Reuse
- `animate.py:BAND_PRESETS` — true_color, false_color, ndvi_color
- `animate.py:read_bands()` — read band GeoTIFFs
- `animate.py:raster_to_frame()` — render raster → 8-bit PIL Image
- `animate.py:build_frames()` in composite mode — get best cloud-free frame near date
- `overlays.py:overlay_temperature()` — temperature heatmap
- `overlays.py:overlay_wind()` — wind arrows
- `overlays.py:find_era5_dir()` — match S2 date to ERA5 directory
- `overlays.py:read_era5_raster()` — read/reproject ERA5 variables
- `satview/config.py:load_config()`
- Pillow (PIL) — full image composition, text drawing, fonts

## New Code Required

### `satview/postcard.py`

#### VLM caption generation
```python
import anthropic

def generate_caption(image_path: str, date_str: str, location_name: str,
                     weather: dict, ndvi_mean: float) -> str:
    """
    Send the rendered satellite image to Claude and request a poetic one-line
    description. Include weather context in the prompt.

    weather keys: temp_c, wind_speed_ms, wind_dir_deg, humidity_pct, precip_mm
    """
    client = anthropic.Anthropic()

    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()

    prompt = f"""This is a satellite image of {location_name} taken on {date_str}.
Weather conditions: {weather['temp_c']:.1f}°C, wind {weather['wind_speed_ms']:.1f} m/s,
humidity {weather['humidity_pct']:.0f}%, precipitation {weather['precip_mm']:.1f} mm.
Mean vegetation index (NDVI): {ndvi_mean:.3f}.

Write a single poetic sentence (max 120 characters) describing this landscape from space.
Focus on what is visually striking or seasonally notable. Do not mention satellite or sensor."""

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=100,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64",
                 "media_type": "image/png", "data": img_b64}},
                {"type": "text", "text": prompt}
            ]
        }]
    )
    return response.content[0].text.strip()
```

#### Layout composition
```python
def compose_postcard(
    satellite_image: PIL.Image.Image,   # rendered satellite composite
    caption: str,                        # VLM-generated one-liner
    date_str: str,                       # "January 15, 2025"
    location_name: str,                  # "Valle de Paravachasca, Córdoba"
    weather: dict,
    preset_name: str,
    output_path: str,
    style: str = "dark"                  # "dark" | "light" | "vintage"
) -> None:
    """
    Postcard layout:
    ┌─────────────────────────────────────┐
    │  [Satellite image — 4:3 aspect]     │
    │                                     │
    ├─────────────────────────────────────┤
    │  "Poetic one-line caption here"     │
    │                                     │
    │  Valle de Paravachasca, Córdoba     │
    │  15 January 2025  |  27.3°C  💨 NW │
    │  satview • Sentinel-2               │
    └─────────────────────────────────────┘
    Output: 1200×900 px PNG (4:3, shareable)
    """
```

#### Weather stats extraction
```python
def read_weather_stats(era5_dir: str, sentinel_path: str) -> dict:
    """
    Read t2m, wind_speed, wind_direction, relative_humidity, tp from ERA5 dir.
    Return spatial mean values as a dict.
    """
```

### `bin/postcard.py`
```
CLI args:
  --loc          location id
  --date         YYYYMMDD (default: most recent cloud-free date)
  --preset       band preset (default: false_color)
  --style        postcard style: dark | light | vintage (default: dark)
  --output       output PNG path (default: data/postcards/{loc}_{date}.png)
  --no-caption   skip VLM caption generation (faster, offline)
  --telegram     send to Telegram bot after generation
  --config

Steps:
1. Download S2 + ERA5 for --date ±7 days (find best cloud-free image)
2. Render satellite composite at 1200×900 px
3. Read weather stats from matching ERA5 dir
4. Compute mean NDVI for context
5. Generate VLM caption (unless --no-caption)
6. Compose final postcard image
7. Save to output path
8. Optionally send to Telegram
```

### Telegram Bot (`bin/postcard_bot.py`)
```python
import telebot   # pyTelegramBotAPI

bot = telebot.TeleBot(os.environ["TELEGRAM_BOT_TOKEN"])

@bot.message_handler(commands=['postcard'])
def handle_postcard(message):
    # Parse: /postcard 25_anisacate 20250115 false_color
    args = message.text.split()[1:]
    bot.reply_to(message, "Generating your postcard from space...")
    # Run postcard pipeline
    # bot.send_photo(message.chat.id, open(output_path, 'rb'), caption=caption)
```

## Postcard Style Variants
```
dark:    #0d1117 background, white text, subtle vignette on image
light:   #f5f0e8 background, dark serif text, thin border
vintage: sepia tone on image, aged paper texture background, stamp-style border
```

## File Structure
```
satview/
  postcard.py           # new: layout composition + VLM caption
bin/
  postcard.py           # new: CLI entry point
  postcard_bot.py       # new: Telegram bot (optional)
data/
  postcards/
    25_anisacate_cordoba_20250115_false_color.png
    ...
```

## New Dependencies
```
anthropic>=0.40.0          # Claude API (add to setup.py [vlm] extra)
pytelegrambotapi>=4.18.0   # Telegram bot (optional, add to [telegram] extra)
```

## Data Requirements
- One S2 product download per postcard (~500 MB zip, deletable after processing)
- ERA5-Land data for matching date (~5 MB processed)
- VLM API: ~1K input tokens + image ≈ negligible cost

## Implementation Steps

### Phase 1: Weather stats reader (0.5 days)
1. Implement `read_weather_stats()` using `overlays.py:read_era5_raster()` pattern
2. Test: verify values are in reasonable range for Cordoba

### Phase 2: Postcard layout compositor (1 day)
1. Design dark style template in Pillow
2. Implement `compose_postcard()` with:
   - Image crop/resize to 1200×900
   - Caption strip with gradient background
   - Location/date/weather row with icon placeholders
   - Watermark line (satview • Sentinel-2)
3. Test with dummy caption string (no API call)

### Phase 3: VLM caption generation (0.5 days)
1. Implement `generate_caption()` with Claude API
2. Test with a few real images; iterate on prompt until captions feel right
3. Add fallback: if API fails or `--no-caption`, use "{Location} from space, {date}"

### Phase 4: CLI script (0.5 days)
1. Write `bin/postcard.py` tying all pieces together
2. Test end-to-end: `python bin/postcard.py --loc 25_anisacate_cordoba --no-caption`

### Phase 5: Telegram bot (0.5 days, optional)
1. Set up bot via BotFather
2. Implement `/postcard [loc] [date] [preset]` command handler
3. Test with real Telegram conversation

## Testing Strategy
1. `--no-caption` run: verify image renders correctly without API
2. Inspect postcard PNG dimensions: should be exactly 1200×900
3. Test `--style light` and `--style vintage` for visual correctness
4. VLM test: verify caption is ≤120 chars and makes sense for the visible scene
5. Telegram test: send postcard and verify it arrives in chat with proper dimensions

## Follow-up / Enhancements
- **Weekly digest bot**: Auto-post postcard every Sunday with the week's best cloud-free image
- **Multi-date comparison**: Side-by-side two postcards (same location, different dates)
- **Print-ready export**: A6 postcard size at 300 DPI with bleed margins
- **Custom captions**: User can override the VLM with their own caption via bot reply
- **Instagram format**: Square 1080×1080 crop variant
- **Batch generation**: Generate postcards for every month in the archive

## Estimated Effort
| Phase | Effort |
|-------|--------|
| Phase 1: Weather stats reader | 4 hours |
| Phase 2: Postcard layout | 1 day |
| Phase 3: VLM caption | 4 hours |
| Phase 4: CLI script | 4 hours |
| Phase 5: Telegram bot | 4 hours |
| **Total** | **~1 week** |
