import os
import sys

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont


def _font(size):
    for name in ("DejaVuSans.ttf", "segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


@pytest.fixture
def render():
    """Draw text the way it might look on screen, as an RGB array."""
    def draw(text, size=20, fg="white", bg="#202028", wide=600):
        height = int((text.count("\n") + 1) * size * 1.6 + 30)
        image = Image.new("RGB", (wide, height), bg)
        ImageDraw.Draw(image).text((15, 12), text, font=_font(size), fill=fg, spacing=size // 2)
        return np.array(image)
    return draw
