"""German and English translation that runs entirely on this computer."""

import re
import threading
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

from .german import language_of
from .phrases import look_up, standard

LANGUAGES = {"de": "German", "en": "English"}
MODELS = Path(__file__).parent / "models"

# "Name: message", as chats show it. Names must not be translated.
_SPEAKER = re.compile(r"^(\S+(?: \S+)?: +)(?=\S)")
_FORMAL = re.compile(r"\b(?:Sie|Ihnen|Ihr(?:e[mnrs]?)?)\b")
_SENTENCES = re.compile(r"(?<=[.!?…]) +(?=\S)")


class TranslateError(Exception):
    pass


@dataclass(frozen=True)
class Result:
    text: str
    source: str  # "de", "en", or "" when it is neither


def other(language: str) -> str:
    return "en" if language == "de" else "de"


class Translator:
    """Remembers every line it has translated, so only new lines take any work."""

    def __init__(self, load=None):
        self._load = load or Model
        self._models: dict[str, object] = {}
        self._cache: OrderedDict = OrderedDict()
        self._lock = threading.Lock()

    def translate(self, text: str, target: str, source: str = "auto") -> Result:
        """Lines already in the target language, or in neither, are left alone."""
        lines = [" ".join(line.split()) for line in text.strip().splitlines()]
        foreign = other(target)
        languages = [language_of(_SPEAKER.sub("", line)) if source == "auto" else source for line in lines]
        new = [line for line, language in dict(zip(lines, languages)).items()
               if language == foreign and not self._known(line, target)]
        if new:
            self._translate_new(new, target)
        with self._lock:
            shown = [self._cache.get((line, target), line) if language == foreign else line
                     for line, language in zip(lines, languages)]
        found = foreign if foreign in languages else target if target in languages else ""
        return Result("\n".join(shown), found)

    def _known(self, line: str, target: str) -> bool:
        with self._lock:
            if (line, target) not in self._cache:
                return False
            self._cache.move_to_end((line, target))
            return True

    def _translate_new(self, lines: list[str], target: str) -> None:
        # The model works one sentence at a time.
        jobs = []
        for line in lines:
            speaker = _SPEAKER.match(line)
            start = speaker.group(1) if speaker else ""
            jobs.append((line, start, _SENTENCES.split(line[len(start):])))
        source = other(target)
        every = list(dict.fromkeys(s for _, _, sentences in jobs for s in sentences))
        answers = {s: found for s in every if (found := look_up(s, source)) is not None}
        rest = [s for s in every if s not in answers]
        try:
            for s, answer in zip(rest, self._model(target)([standard(s, source) for s in rest]) if rest else []):
                # Only keep the full stop if the writer used one.
                answers[s] = answer if s.endswith(".") else answer.removesuffix(".")
        except Exception as e:  # a missing or damaged model must not stop the app
            raise TranslateError("The German translator couldn't start") from e
        with self._lock:
            for line, start, sentences in jobs:
                self._cache[line, target] = start + " ".join(answers[s] for s in sentences)
            while len(self._cache) > 2000:
                self._cache.popitem(last=False)

    def _model(self, target: str):
        with self._lock:
            if target not in self._models:
                self._models[target] = self._load(MODELS / f"{other(target)}-{target}")
            return self._models[target]


class Model:
    """One direction of the OPUS-MT model from the University of Helsinki."""

    def __init__(self, folder: Path):
        import ctranslate2
        import sentencepiece

        self._translator = ctranslate2.Translator(str(folder), device="cpu", compute_type="int8")
        self._split = sentencepiece.SentencePieceProcessor(model_file=str(folder / "source.spm"))
        self._join = sentencepiece.SentencePieceProcessor(model_file=str(folder / "target.spm"))

    def __call__(self, sentences: list[str]) -> list[str]:
        pieces = [self._split.encode(s, out_type=str)[:400] for s in sentences]
        results = self._translator.translate_batch(
            pieces, beam_size=4, num_hypotheses=4, max_decoding_length=400, no_repeat_ngram_size=4)
        return [informal([self._join.decode(h) for h in r.hypotheses]) for r in results]


def informal(choices: list[str]) -> str:
    """The best translation, preferring the friendly "du" when the runners-up have it."""
    if _FORMAL.search(choices[0]):
        for choice in choices[1:]:
            if re.search(r"\b(?:du|dich|dir|dein\w*|ihr|euch)\b", choice, re.IGNORECASE) and not _FORMAL.search(choice):
                return choice
    return choices[0]
