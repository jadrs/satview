# App 06: Satellite Postcard Generator

Renders a beautiful 1200×900 satellite postcard for any date and location:
a styled composite image overlaid with weather stats and a Claude-generated
poetic caption.  Perfect for sharing on Telegram or social media.

## Example Output

```
┌──────────────────────────────────────────┐
│                                          │
│     [Sentinel-2 true-color composite]    │
│         800 × 680 px satellite image     │
│                                          │
├──────────────────────────────────────────┤
│ "The valley breathes green after         │
│  the summer rains, brown sierras         │
│  wrapped in cloud-shadow."               │
│                                          │
│ 📍 Paravachasca Valley  🌡 22°C 🌧 8mm  │
└──────────────────────────────────────────┘
```

## Prerequisites

```bash
pip install -e "/path/to/satview[sentinel,era5]"
export SATVIEW_CONFIG=/path/to/satview/config.json
```

For captions, add to `.env`:
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Install

```bash
cd apps/06_satellite_postcard_generator
pip install -r requirements.txt
```

## Usage

```bash
# Most recent cloud-free image, dark style with Claude caption
python main.py --loc 26_paravachasca_cordoba

# Specific date, vintage style, no caption
python main.py --date 2024-03-15 --style vintage --no-caption

# NDVI colormap, light style, scientific caption
python main.py --preset ndvi_color --style light --caption-style scientific

# Custom output path
python main.py --output /tmp/postcard.png
```

## Style Variants

| Style | Background | Feel |
|-------|-----------|------|
| `dark` | `#0d1117` dark blue | Sleek, modern |
| `light` | `#f5f0e8` cream | Print-ready |
| `vintage` | Sepia tones | Aged aerial photo |

## Caption Styles

| Style | Example |
|-------|---------|
| `poetic` | "The valley breathes green after summer rains…" |
| `scientific` | "Moderate NDVI (0.51) suggests seasonal vegetation recovery." |
| `whimsical` | "A tiny green blanket tucked between golden ridges!" |

## Architecture

```
main.py
├── find best S2 product
├── read_bands + raster_to_frame  → satellite image
├── read_era5_raster              → weather stats
├── caption.generate_caption()   → Claude API → poetic text
└── postcard.compose_postcard()  → Pillow layout → PNG
```

## Known Limitations

- Caption generation requires an Anthropic API key and internet access.
- Without a key, use `--no-caption` (location + date are used as caption).
- ERA5 weather stats require ERA5-Land data for the same date.
