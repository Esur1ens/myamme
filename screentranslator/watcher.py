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


# New text has to stay the same this long before it is translated, so that a chat
# that is still scrolling isn't translated half-finished. A chat that never stops is
# translated every MAX_WAIT.
SETTLE = 0.5
MAX_WAIT = 2.0


class Watcher:
    def __init__(self, reader, translator, my_language: str, clock=time.monotonic):
        self._reader = reader
        self._translator = translator
        self.my_language = my_language
        self._clock = clock
        self._generation = 0
        self._forget()

    def _forget(self) -> None:
        self._picture = None
        self._revision = None
        self._seen = None  # (text, note) in the newest picture
        self._shown = None  # (text, note) last translated
        self._changed_at = 0.0
        self._waiting_since = None
        self._wait = 0.0
        self._retry_at = float("-inf")

    def reset(self) -> None:
        """Forget everything seen. A read already running is thrown away."""
        self._generation += 1
        self._forget()

    def process(self, image: np.ndarray) -> Update | None:
        """Return what to show, or None when there is nothing new to show yet."""
        generation = self._generation
        seen = self._read(image, generation)
        if seen is None:
            return None
        now = self._clock()
        if seen != self._seen:
            self._seen, self._changed_at = seen, now
        if seen == self._shown:
            self._waiting_since = None
            return None
        if self._waiting_since is None:
            self._waiting_since = now
        if now < self._retry_at or not self._settled(now):
            return None

        text, note = seen
        update = replace(self._understand(text), note=note)
        if generation != self._generation:
            return None
        if update.error:  # wait longer after each failure in a row
            self._wait = min(max(2.0, self._wait * 2), 30.0)
            self._retry_at = self._clock() + self._wait
        else:
            self._wait, self._retry_at = 0.0, float("-inf")
            self._shown, self._waiting_since = seen, None
        return update

    def _read(self, image: np.ndarray, generation: int):
        revision = self._reader.revision
        if (self._picture is not None and revision == self._revision
                and np.array_equal(image, self._picture)):
            return self._seen
        morse = read_morse(image)
        text = morse or self._reader.read(image)
        note = "" if morse else self._reader.note
        if generation != self._generation:
            return None
        self._picture, self._revision = image, revision
        return text, note

    def _settled(self, now: float) -> bool:
        if not self._seen[0].strip() or self._shown is None or not self._shown[0].strip():
            return True  # clearing the panel, or the first text in the box: no need to wait
        return now - self._changed_at >= SETTLE or now - self._waiting_since >= MAX_WAIT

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
