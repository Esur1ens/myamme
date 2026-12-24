import pytest

from screentranslator.german import language_of
from screentranslator.phrases import standard
from screentranslator.translate import MODELS, TranslateError, Translator


class FakeModel:
    def __init__(self):
        self.asked = []

    def __call__(self, sentences):
        self.asked.append(list(sentences))
        return [f"<{s}>" for s in sentences]


@pytest.fixture
def fake():
    model = FakeModel()
    return Translator(lambda folder: model), model


def test_only_german_is_translated(fake):
    translator, model = fake
    result = translator.translate("Wo ist dein Auto?\nI am at home\n12:30\n¿Qué pasa, amigo?", "en")
    assert result.text == "<Wo ist dein Auto?>\nI am at home\n12:30\n¿Qué pasa, amigo?"
    assert result.source == "de" and model.asked == [["Wo ist dein Auto?"]]


def test_each_line_is_translated_once(fake):
    translator, model = fake
    translator.translate("Wo ist er?\nIch komme heute", "en")
    assert translator.translate("Ich komme heute\nIch gehe jetzt", "en").text.count("<") == 2
    assert model.asked == [["Wo ist er?", "Ich komme heute."], ["Ich gehe jetzt."]]


def test_names_are_kept_and_sentences_are_separate(fake):
    translator, _ = fake
    assert translator.translate("Jolly Uki: Hallo! Ist er da?", "en").text == "Jolly Uki: hello! <Ist er da?>"


def test_reading_german_works_the_other_way(fake):
    translator, _ = fake
    result = translator.translate("Where is the car?\nIch bin hier", "de")
    assert result.text == "<Where is the car?>\nIch bin hier" and result.source == "en"


def test_reply_language_can_be_forced(fake):
    translator, _ = fake
    assert translator.translate("banana!", "de", source="en").text == "<Banana!>"


def test_text_in_neither_language(fake):
    translator, model = fake
    assert translator.translate("Привет\n12:30", "en").source == ""
    assert translator.translate("  ", "en").text == "" and not model.asked


def test_broken_model_is_explained():
    def broken(folder):
        raise RuntimeError("missing")

    with pytest.raises(TranslateError, match="couldn't start"):
        Translator(broken).translate("Wo ist er?", "en")


@pytest.mark.parametrize("text, meaning", [
    ("nein", "no"), ("Nein!", "no!"), ("Ja klar...", "sure..."), ("geil", "awesome"), ("Alles gut?", "you good?"),
])
def test_phrasebook(text, meaning, fake):
    translator, model = fake
    assert translator.translate(text, "en").text == meaning and not model.asked


@pytest.mark.parametrize("text, source, plain", [
    ("hast du bock zu zocken", "de", "Hast du Lust zu spielen?"),
    ("ich hab keinen bock mehr", "de", "Ich habe keine Lust mehr."),
    ("bist du dumm", "de", "Bist du dumm?"), ("kann ich mitspielen", "de", "Kann ich mitspielen?"), ("wir haben gewonnen!", "de", "Wir haben gewonnen!"),
    ("where r u rn", "en", "Where are you right now?"), ("i cant come", "en", "I can't come."),
])
def test_chat_style_is_made_standard(text, source, plain):
    assert standard(text, source) == plain


@pytest.mark.parametrize("line", [
    "was machst du", "wo bist du", "bin gleich da", "keine ahnung", "ja klar", "digga was los", "komm mal rein",
    "Hast du das gesehen?", "ich auch", "nein", "gute nacht", "alles gut", "Bis später!", "Das war so gut",
    "Schmetterling", "was ist das", "geil", "kannst du mir helfen", "so ein mist", "Entschuldigung", "war das gut?",
    "Rilert ist im Spiel", "danke dir bro", "warum nicht", "hab ich doch gesagt", "Wir sehen uns morgen",
])
def test_recognises_german(line):
    assert language_of(line) == "de"


@pytest.mark.parametrize("line", [
    "what are you doing", "wtf", "I beat it already", "Watchu doing", "Kitty right next to me eating", "But you!",
    "I will die", "was that good?", "man that was bad", "impressed", "gg", "ok", "lol", "xd", "brb", "12:30",
    "hola que tal", "où est la gare", "come on", "it was so warm", "sure", "the kind man", "Valorant", "Discord",
    "no way", "am I late", "his name is Max", "1 image", "Add Friends", "Messages",
])
def test_leaves_everything_else_alone(line):
    assert language_of(line) != "de"


@pytest.mark.skipif(not (MODELS / "de-en" / "target.spm").exists(), reason="run fetch_models.py first")
def test_real_models():
    translator = Translator()
    english = translator.translate("Marco: Wo bist du?\nIch komme in fünf Minuten.", "en").text.lower()
    assert "marco: where are you?" in english and "five minutes" in english
    german = translator.translate("I am on my way, wait for me.", "de", source="en").text.lower()
    assert "weg" in german and "wart" in german
