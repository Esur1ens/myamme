import pytest
import requests

from screentranslator.translate import LANGUAGES, TranslateError, Translator


class FakeSession:
    status_code = 200

    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def post(self, url, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self

    def raise_for_status(self):
        pass

    def json(self):
        return self.reply


GOOD = [[["Hi, friend. ", "Hola amigo. "], ["How are you", "como estas"], [None, None]], None, "es"]


def test_joins_sentences_and_reports_source():
    result = Translator(FakeSession(GOOD)).translate("Hola amigo. como estas", "en")
    assert (result.text, result.source) == ("Hi, friend. How are you", "es")


def test_repeat_is_cached():
    session = FakeSession(GOOD)
    translator = Translator(session)
    translator.translate("a", "en")
    translator.translate("a", "en")
    assert len(session.calls) == 1


@pytest.mark.parametrize("reply", [requests.ConnectionError(), [], None, {"x": 1}, [None, None, "es"]])
def test_failures_are_one_error_type(reply):
    with pytest.raises(TranslateError):
        Translator(FakeSession(reply)).translate("hola", "en")


def test_blank_needs_no_network():
    session = FakeSession(GOOD)
    assert Translator(session).translate("  ", "en").text == ""
    assert not session.calls


def test_has_common_languages():
    assert {"en", "es", "ja", "ko", "ru", "ar", "zh-CN"} <= set(LANGUAGES)


class Echo(FakeSession):
    """Answers like Google: one translated line per line sent."""

    def __init__(self, source="es"):
        super().__init__(None)
        self.source = source

    def json(self):
        text = self.calls[-1]["data"]["q"]
        return [[[f"<{line}>\n"[:None if i < text.count("\n") else -1], line]
                 for i, line in enumerate(text.split("\n"))], None, self.source]

    def sent(self):
        return [call["data"]["q"] for call in self.calls]


def test_only_new_lines_are_sent():
    session = Echo()
    translator = Translator(session)
    assert translator.translate("hola\nbuenas", "en").text == "<hola>\n<buenas>"
    assert translator.translate("buenas\n12:30\nadios", "en").text == "<buenas>\n12:30\n<adios>"
    assert session.sent() == ["hola\nbuenas", "adios"]


def test_lines_without_letters_are_never_sent():
    session = Echo()
    assert Translator(session).translate("12:30\n+1 :)", "en").text == "12:30\n+1 :)"
    assert not session.calls


def test_reply_with_different_line_count_loses_nothing():
    session = FakeSession([[["all in one", "x"]], None, "es"])
    assert "all in one" in Translator(session).translate("uno\ndos", "en").text


def test_new_english_line_does_not_change_the_chat_language():
    session = Echo("es")
    translator = Translator(session)
    translator.translate("hola amigo\nbuenas noches", "en")
    session.source = "en"
    assert translator.translate("hola amigo\nbuenas noches\nok bye", "en").source == "es"


def test_long_text_is_sent_in_parts():
    session = Echo()
    text = "\n".join(f"linea {i} " + "x" * 90 for i in range(100))
    assert Translator(session).translate(text, "en").text.count("\n") == 99
    assert len(session.calls) == 3 and all(len(q) <= 4500 for q in session.sent())


@pytest.mark.parametrize("status", [302, 429])
def test_too_many_requests_stops_all_asking_for_a_while(status):
    now = [0.0]
    session = Echo()
    session.status_code = status
    translator = Translator(session, clock=lambda: now[0])
    with pytest.raises(TranslateError, match="limiting requests, next try in 30 s"):
        translator.translate("hola", "en")
    now[0] = 20
    with pytest.raises(TranslateError, match="next try in 10 s"):
        translator.translate("otra cosa", "en")
    assert len(session.calls) == 1
    now[0] = 31
    with pytest.raises(TranslateError, match="next try in 60 s"):  # still blocked: wait longer
        translator.translate("hola", "en")
    session.status_code = 200
    now[0] = 92
    assert translator.translate("hola", "en").text == "<hola>"
