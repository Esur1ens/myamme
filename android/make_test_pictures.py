"""Draws the pictures the tests read, as width, height and gray levels. Run from the repository root after changing them."""

import gzip
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, ".")
from screentranslator.codes import encode

FOLDER = Path("android/app/src/test/resources")
PICTURES = {
    "spanish": (40, "Lucía: ¿Dónde están todos?\nMarco: Nos vemos en la puerta"),
    "mixed": (40, "Привет, как дела друзья\nHello there friend"),
    "greek": (40, "Γειά σου, πού είσαι"),
    "arabic": (40, "مرحبا كيف حالك"),
    "small": (15, "Buenos días, amigo"),
    "morse": (40, encode("morse", "HELLO YOU") + "\n" + encode("morse", "MEET ME")),
    "morse_small": (15, encode("morse", "HELLO THERE FRIEND")),
}
for name, (size, text) in PICTURES.items():
    lines = text.split("\n")
    font = ImageFont.truetype("DejaVuSans.ttf", size)
    width = int(max(font.getlength(line) for line in lines)) + 2 * size
    image = Image.new("RGB", (width, int(len(lines) * size * 1.6 + size)), "#202028")
    for i, line in enumerate(lines):
        ImageDraw.Draw(image).text((size * 0.7, size * (0.4 + 1.6 * i)), line, font=font, fill="white")
    gray = image.convert("L")
    (FOLDER / f"{name}.gz").write_bytes(gzip.compress(
        struct.pack(">HH", *gray.size) + gray.tobytes(), mtime=0))
