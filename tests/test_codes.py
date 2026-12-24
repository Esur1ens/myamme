import pytest

from screentranslator import codes


def test_morse_sos():
    assert codes.encode("morse", "SOS") == "... --- ..."
    assert codes.decode("morse", "... --- ...") == "SOS"


@pytest.mark.parametrize("code", list(codes.CODES))
def test_round_trip(code):
    text = "HELLO WORLD 42"
    assert codes.decode(code, codes.encode(code, text)) == text


@pytest.mark.parametrize("code", ["binary", "hex", "base64"])
def test_byte_codes_keep_any_alphabet(code):
    assert codes.decode(code, codes.encode(code, "Привет 你好")) == "Привет 你好"


def test_morse_accepts_typographic_dots_and_dashes():
    assert codes.decode("morse", "•••• •• / ·−·· —") == "HI LT"


def test_morse_treats_new_line_and_wide_gap_as_word_break():
    assert codes.decode("morse", ".... ..\n-- .") == "HI ME"
    assert codes.decode("morse", ".... ..   -- .") == "HI ME"


def test_morse_drops_accents():
    assert codes.encode("morse", "é") == "."


def test_morse_rejects_letters_it_does_not_have():
    with pytest.raises(ValueError, match="你"):
        codes.encode("morse", "你")
    with pytest.raises(ValueError):
        codes.decode("morse", "........-")


@pytest.mark.parametrize("code", ["morse", "binary", "hex", "base64"])
def test_detect(code):
    assert codes.detect(codes.encode(code, "Hello there")) == (
        code,
        "HELLO THERE" if code == "morse" else "Hello there",
    )


@pytest.mark.parametrize(
    "text",
    ["", "...", "--", "- - -", "Hello there", "password", "12345678", "20202020",
     "2026-12-23", "international", "deadbeef", "Hola amigo", "10101010", "username",
     "....", "---------"],
)
def test_ordinary_text_is_not_a_code(text):
    assert codes.detect(text) is None
