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


@pytest.mark.parametrize("status", [302, 429])
def test_too_many_requests_is_explained(status):
    session = FakeSession(GOOD)
    session.status_code = status
    with pytest.raises(TranslateError, match="busy"):
        Translator(session).translate("hola", "en")
