import numpy as np

from screentranslator.codes import encode
from screentranslator.translate import Result, TranslateError
from screentranslator.watcher import Watcher


class FakeReader:
    def __init__(self, text="hola"):
        self.text, self.calls, self.during = text, 0, None
        self.revision, self.note = 0, ""

    def read(self, image):
        self.calls += 1
        if self.during:
            self.during()
        return self.text


class FakeTranslator:
    def __init__(self, source="es"):
        self.source, self.fail, self.calls = source, False, []

    def translate(self, text, target, source="auto"):
        self.calls.append(text)
        if self.fail:
            raise TranslateError("Can't reach the translator")
        return Result(text if self.source == target else f"<{text}>", self.source)


def image(shade=0):
    picture = np.zeros((60, 200, 3), dtype=np.uint8)
    picture[20:40, 20:60 + shade] = 255
    return picture


def make(text="hola", source="es", clock=lambda: 0.0):
    reader, translator = FakeReader(text), FakeTranslator(source)
    return Watcher(reader, translator, "en", clock), reader, translator


def test_translates_and_names_source():
    watcher, *_ = make()
    update = watcher.process(image())
    assert (update.original, update.translated, update.source) == ("hola", "<hola>", "es")


def test_unchanged_picture_does_no_work():
    watcher, reader, _ = make()
    watcher.process(image())
    assert watcher.process(image()) is None
    assert reader.calls == 1


def test_changed_picture_with_same_text_is_not_translated_again():
    watcher, reader, translator = make()
    watcher.process(image())
    assert watcher.process(image(40)) is None
    assert reader.calls == 2 and len(translator.calls) == 1


def test_waits_for_a_scrolling_chat_to_settle():
    now = [0.0]
    watcher, reader, translator = make(clock=lambda: now[0])
    watcher.process(image())
    for step in range(1, 4):  # changes every half second
        now[0], reader.text = step * 0.5, f"hola {step}"
        assert watcher.process(image(step)) is None
    now[0] = 1.8
    assert watcher.process(image(3)) is None
    now[0] = 2.0
    assert watcher.process(image(3)).translated == "<hola 3>"
    assert translator.calls == ["hola", "hola 3"]


def test_chat_that_never_stops_is_still_translated():
    now = [0.0]
    watcher, reader, translator = make(clock=lambda: now[0])
    watcher.process(image())
    for step in range(1, 25):  # twelve seconds of constant change
        now[0], reader.text = step * 0.5, f"hola {step}"
        watcher.process(image(step))
    assert 5 <= len(translator.calls) <= 7


def test_text_disappearing_clears_the_panel():
    watcher, reader, _ = make()
    watcher.process(image())
    reader.text = ""
    assert watcher.process(image(40)).original == ""


def test_failure_is_shown_then_retried_with_growing_waits():
    now = [0.0]
    watcher, _, translator = make(clock=lambda: now[0])
    translator.fail = True
    assert "reach" in watcher.process(image()).error
    assert watcher.process(image()) is None
    now[0] = 2
    assert watcher.process(image()).error
    now[0] = 5
    assert watcher.process(image()) is None  # second wait is longer
    now[0] = 6
    translator.fail = False
    assert watcher.process(image()).translated == "<hola>"


def test_own_language_is_left_alone():
    watcher, *_ = make("hello", source="en")
    update = watcher.process(image())
    assert update.translated == "hello" and update.source == "en"


def test_morse_picture_is_decoded_then_translated(render):
    watcher, reader, translator = make(source="es")
    update = watcher.process(render(encode("morse", "HOLA AMIGO")))
    assert update.source == "morse"
    assert update.original == "HOLA AMIGO" and update.translated == "<HOLA AMIGO>"
    assert reader.calls == 0


def test_decoded_code_survives_no_internet(render):
    watcher, _, translator = make()
    translator.fail = True
    update = watcher.process(render("... --- ..."))
    assert update.translated == "SOS" and update.error


def test_text_codes_are_decoded():
    watcher, *_ = make(encode("binary", "hola"), source="es")
    update = watcher.process(image())
    assert (update.source, update.original) == ("binary", "hola")


def test_reset_during_a_read_drops_the_result():
    watcher, reader, _ = make()
    reader.during = watcher.reset
    assert watcher.process(image()) is None
    reader.during = None
    assert watcher.process(image()).translated == "<hola>"


def test_new_alphabet_causes_another_look_at_the_same_picture():
    watcher, reader, _ = make("")
    reader.note = "Fetching more alphabets…"
    assert watcher.process(image()).note == "Fetching more alphabets…"
    reader.text, reader.note, reader.revision = "привет", "", 1
    assert watcher.process(image()).original == "привет"
