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
