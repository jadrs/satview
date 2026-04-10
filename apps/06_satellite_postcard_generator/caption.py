"""Claude API VLM caption generation for satellite postcards.

Sends the satellite composite image (base64-encoded) to Claude and
requests a short, poetic one-line description of the landscape.
"""

import base64
import os


def generate_caption(
    image_path: str,
    location_name: str = "Paravachasca valley, Córdoba, Argentina",
    date_str: str = None,
    style: str = "poetic",
    api_key: str = None,
) -> str:
    """Generate a poetic caption for a satellite image using Claude.

    Parameters
    ----------
    image_path:
        Path to the satellite composite image (PNG or JPEG).
    location_name:
        Human-readable location name to include in the prompt.
    date_str:
        Date string like "2024-03-15" to include in context.
    style:
        Caption style: ``"poetic"`` (default), ``"scientific"``, or ``"whimsical"``.
    api_key:
        Anthropic API key.  If ``None``, reads from ``ANTHROPIC_API_KEY``
        environment variable.

    Returns
    -------
    str
        One-line caption (< 160 characters).
    """
    try:
        import anthropic
    except ImportError:
        raise ImportError("anthropic SDK required: pip install anthropic>=0.25.0")

    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError(
            "ANTHROPIC_API_KEY not set. Add it to .env or pass api_key=."
        )

    with open(image_path, "rb") as fh:
        image_data = base64.standard_b64encode(fh.read()).decode("utf-8")

    ext = os.path.splitext(image_path)[1].lower()
    media_type = "image/png" if ext == ".png" else "image/jpeg"

    date_context = f" on {date_str}" if date_str else ""
    style_instructions = {
        "poetic": "Write a lyrical, atmospheric one-line description. Evoke light, texture, season, or emotion.",
        "scientific": "Write a concise scientific observation in one sentence. Note vegetation state, land use, or seasonal indicators.",
        "whimsical": "Write a playful, imaginative one-line description as if seen by a curious traveler from space.",
    }.get(style, "Write a lyrical, atmospheric one-line description.")

    prompt = (
        f"This is a satellite image of {location_name}{date_context}. "
        f"{style_instructions} "
        f"Maximum 140 characters. Reply with only the caption text, no quotes."
    )

    client = anthropic.Anthropic(api_key=key)
    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=100,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": image_data,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    )

    caption = message.content[0].text.strip().strip('"').strip("'")
    # Ensure single line
    caption = caption.replace("\n", " ").strip()
    return caption[:160]
