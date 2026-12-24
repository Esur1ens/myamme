import numpy as np
import pytest

from screentranslator.ocr import Reader

IMAGE = np.zeros((40, 200, 3), dtype=np.uint8)


def reader(main, extras=None, clock=lambda: 0.0, boxes=((0, 0, 100, 20),)):
    return Reader(lambda image: list(boxes), lambda crop: main,
                  {k: v for k, v in (extras or {}).items()}, clock, background=False)


def pack(text, score, calls=None):
    def load():
        if calls is not None:
            calls.append(text)
        return lambda crop: (text, score)
    return load


def test_sure_line_needs_no_extra_alphabets():
    calls = []
    r = reader(("hola amigo", 0.95), {"korean": pack("x", 0.99, calls)})
    assert r.read(IMAGE) == "hola amigo" and calls == [] and r.note == ""


@pytest.mark.parametrize("main", [("", 0.0), (",   ", 0.99), ("сnp", 0.99)])
def test_unknown_alphabet_is_noticed_even_when_reader_sounds_confident(main):
    r = reader(main, {"cyrillic": pack("Привет друг", 0.96)})
    r.read(IMAGE)
    assert r.revision > 0
    assert r.read(IMAGE) == "Привет друг"


def test_failed_download_keeps_working_says_so_and_retries_later():
    attempts, now = [], [0.0]

    def broken():
        attempts.append(1)
        raise OSError("offline")

    r = reader((",", 0.99), {"cyrillic": broken}, lambda: now[0])
    assert r.read(IMAGE) == ""
    assert "couldn't be downloaded" in r.note
    r.read(IMAGE)
    assert len(attempts) == 1
    now[0] = 1000
    r.read(IMAGE)
    assert len(attempts) == 2


def test_empty_area_fetches_nothing():
    calls = []
    r = reader(("", 0.0), {"korean": pack("x", 0.9, calls)}, boxes=())
    assert r.read(IMAGE) == "" and calls == []


def test_pieces_on_one_line_are_joined_left_to_right():
    r = reader(("word", 0.95), boxes=((100, 1, 140, 21), (0, 0, 40, 20), (0, 30, 40, 50)))
    assert r.read(np.zeros((60, 200, 3), np.uint8)) == "word word\nword"


@pytest.mark.parametrize("size", [14, 20, 28])
def test_reads_real_text(render, size):
    r = Reader(extras={})
    text = r.read(render("Lucía: ¿Dónde están?\nBuenos días, amigo", size=size))
    first, second = text.split("\n")
    assert "Dónde están" in first and "Buenos días" in second
