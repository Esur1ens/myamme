"""Decides what to do with each new picture of the watched area."""

import time
from dataclasses import dataclass, replace

import numpy as np

from . import codes
from .morse_image import read_morse
from .translate import TranslateError


@dataclass(frozen=True)
class Update:
    original: str
    translated: str
    source: str
    error: str = ""
    note: str = ""


class Watcher:
    def __init__(self, reader, translator, my_language: str, clock=time.monotonic):
        self._reader = reader
        self._translator = translator
        self.my_language = my_language
        self._clock = clock
        self._wait = 0.0
        self._retry_at = float("-inf")
        self._generation = 0
        self._picture = None
        self._text = None
        self._revision = None

    def reset(self) -> None:
        """Forget everything seen. A read already running is thrown away."""
        self._generation += 1
        self._wait = 0.0
        self._retry_at = float("-inf")
        self._picture = None
        self._text = None

    def process(self, image: np.ndarray) -> Update | None:
        """Return what to show, or None when nothing changed."""
        if self._clock() < self._retry_at:
            return None
        generation = self._generation
        revision = self._reader.revision
        if (self._picture is not None and revision == self._revision
                and np.array_equal(image, self._picture)):
            return None
        morse = read_morse(image)
        text = morse or self._reader.read(image)
        note = "" if morse else self._reader.note
        if generation != self._generation:
            return None
        self._revision = revision
        if (text, note) == self._text:
            self._picture = image
            return None
        update = replace(self._understand(text), note=note)
        if generation != self._generation:
            return None
        # Wait longer after each failure in a row, up to a minute.
        self._wait = min(max(2.0, self._wait * 2), 60.0) if update.error else 0.0
        self._retry_at = self._clock() + self._wait if update.error else float("-inf")
        # After a failure remember nothing, so the same picture is tried again.
        self._picture = None if update.error else image
        self._text = None if update.error else (text, note)
        return update

    def _understand(self, text: str) -> Update:
        if not text.strip():
            return Update("", "", "")
        found = codes.detect(text)
        code, words = found if found else ("", text)
        try:
            result = self._translator.translate(words, self.my_language)
        except TranslateError as e:
            return Update(words, words if code else "", code, str(e))
        return Update(words, result.text, code or result.source)
