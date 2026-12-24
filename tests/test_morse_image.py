import numpy as np
import pytest

from screentranslator.codes import decode, encode
from screentranslator.morse_image import read_morse


@pytest.mark.parametrize("colors", [("white", "#202028"), ("black", "white"), ("#ffdd55", "#113366")])
@pytest.mark.parametrize("size", [14, 20, 32])
def test_reads_rendered_morse(render, colors, size):
    image = render(encode("morse", "HELLO YOU"), size=size, fg=colors[0], bg=colors[1])
    assert decode("morse", read_morse(image)) == "HELLO YOU"


@pytest.mark.parametrize("dot,dash", [("•", "–"), ("·", "−"), (".", "—")])
def test_other_symbols(render, dot, dash):
    text = encode("morse", "MEET ME").replace("-", "\0").replace(".", dot).replace("\0", dash)
    assert decode("morse", read_morse(render(text))) == "MEET ME"


def test_two_lines(render):
    text = encode("morse", "HELLO") + "\n" + encode("morse", "THERE")
    assert decode("morse", read_morse(render(text))) == "HELLO THERE"


def test_sos(render):
    assert decode("morse", read_morse(render("... --- ..."))) == "SOS"


@pytest.mark.parametrize("text", ["", "Hello there friend", "Hola: que tal?", "...", "-----", "i - l", "12:30 - 14:00", "wait..."])
def test_everything_else_is_none(render, text):
    assert read_morse(render(text)) is None


def test_noise_is_none():
    noise = np.random.default_rng(1).integers(0, 255, (120, 300, 3), dtype=np.uint8)
    assert read_morse(noise) is None


@pytest.mark.parametrize("dot,dash,inside,between", [(3, 20, 0, 6), (7, 10, 1, 6), (3, 20, 2, 8)])
def test_dashes_that_touch(dot, dash, inside, between):
    """Windows' own font leaves no space between long dashes."""
    image = np.full((50, 700, 3), 30, np.uint8)
    x = 15
    for word in encode("morse", "MEET ME AT NOON").split(" / "):
        for letter in word.split():
            for mark in letter:
                width = dash if mark == "-" else dot
                height = 2 if mark == "-" else dot
                bottom = 24 if mark == "-" else 33  # dots sit on the baseline
                image[bottom - height:bottom, x:x + width] = 240
                x += width + (inside if mark == "-" else 2)
            x += between
        for i in range(16):
            image[32 - i, x + i // 3:x + i // 3 + 2] = 240
        x += 6 + between
    assert decode("morse", read_morse(image)) == "MEET ME AT NOON"
