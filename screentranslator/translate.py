"""Online translation. Only text is ever sent, never pictures."""

import threading
import time
from collections import OrderedDict
from dataclasses import dataclass

import requests

# Google's keyless endpoint: free, but unofficial, so it could change or rate-limit.
_URL = "https://translate.googleapis.com/translate_a/single"

LANGUAGES = {
    "af": "Afrikaans", "sq": "Albanian", "ar": "Arabic", "be": "Belarusian",
    "bg": "Bulgarian", "ca": "Catalan", "zh-CN": "Chinese (Simplified)",
    "zh-TW": "Chinese (Traditional)", "hr": "Croatian", "cs": "Czech",
    "da": "Danish", "nl": "Dutch", "en": "English", "et": "Estonian",
    "tl": "Filipino", "fi": "Finnish", "fr": "French", "de": "German",
    "el": "Greek", "he": "Hebrew", "hi": "Hindi", "hu": "Hungarian",
    "is": "Icelandic", "id": "Indonesian", "ga": "Irish", "it": "Italian",
    "ja": "Japanese", "ko": "Korean", "la": "Latin", "lv": "Latvian",
    "lt": "Lithuanian", "ms": "Malay", "mr": "Marathi", "no": "Norwegian",
    "fa": "Persian", "pl": "Polish", "pt": "Portuguese", "ro": "Romanian",
    "ru": "Russian", "sr": "Serbian", "sk": "Slovak", "sl": "Slovenian",
    "es": "Spanish", "sw": "Swahili", "sv": "Swedish", "ta": "Tamil",
    "te": "Telugu", "th": "Thai", "tr": "Turkish", "uk": "Ukrainian",
    "ur": "Urdu", "vi": "Vietnamese", "cy": "Welsh",
}


class TranslateError(Exception):
    pass


@dataclass(frozen=True)
class Result:
    text: str
    source: str


class Translator:
    """Remembers every line it has translated, so only new lines are sent."""

    def __init__(self, session=None, clock=time.monotonic):
        self._session = session or requests.Session()
        self._clock = clock
        self._cache: OrderedDict = OrderedDict()
        self._lock = threading.Lock()
        self._blocked_until = float("-inf")
        self._block = 0.0

    def translate(self, text: str, target: str, source: str = "auto") -> Result:
        lines = [" ".join(line.split()) for line in text.strip().splitlines()]
        # Times, scores and emoji have nothing to translate.
        wanted = list(dict.fromkeys(line for line in lines if any(c.isalpha() for c in line)))
        done: dict[str, Result] = {}
        with self._lock:
            for line in wanted:
                if (line, target, source) in self._cache:
                    self._cache.move_to_end((line, target, source))
                    done[line] = self._cache[line, target, source]
        for batch in _batches([line for line in wanted if line not in done]):
            done.update(self._translate_new(batch, target, source))
        shown = "\n".join(done[line].text if line in done else line for line in lines)
        return Result(shown, _main_source(done, target) if done else source)

    def _translate_new(self, lines: list[str], target: str, source: str) -> dict[str, Result]:
        reply = self._ask("\n".join(lines), target, source)
        translated = reply.text.split("\n")
        if len(translated) != len(lines):
            # Can't tell which line is which: show it all in the first one's place.
            translated = [reply.text] + [""] * (len(lines) - 1)
        results = {line: Result(words.strip(), reply.source) for line, words in zip(lines, translated)}
        with self._lock:
            for line, result in results.items():
                self._cache[line, target, source] = result
            while len(self._cache) > 2000:
                self._cache.popitem(last=False)
        return results

    def _ask(self, text: str, target: str, source: str) -> Result:
        with self._lock:
            left = self._blocked_until - self._clock()
        if left > 0:  # asking again now would only make the block last longer
            raise TranslateError(_busy(left))
        try:
            response = self._session.post(
                _URL,
                params={"client": "gtx", "sl": source, "tl": target, "dt": "t"},
                data={"q": text},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=8,
                allow_redirects=False,
            )
            if response.status_code in (302, 429):  # how Google says "too many requests"
                with self._lock:
                    self._block = min(max(30.0, self._block * 2), 600.0)
                    self._blocked_until = self._clock() + self._block
                    raise TranslateError(_busy(self._block))
            response.raise_for_status()
            reply = response.json()
            result = Result("".join(part[0] for part in reply[0] if part and part[0]), str(reply[2] or source))
        except requests.RequestException as e:
            raise TranslateError("Can't reach the translator") from e
        except (ValueError, TypeError, KeyError, IndexError) as e:
            raise TranslateError("The translator sent an unexpected reply") from e
        with self._lock:
            self._block = 0.0
        return result


def _busy(seconds: float) -> str:
    wait = f"{round(seconds / 60)} min" if seconds >= 90 else f"{max(1, round(seconds))} s"
    return f"Google is limiting requests, next try in {wait}"


def _batches(lines: list[str], limit: int = 4500):
    batch, size = [], 0
    for line in lines:
        line_size = len(line) + 1
        if batch and size + line_size > limit:
            yield batch
            batch, size = [], 0
        batch.append(line)
        size += line_size
    if batch:
        yield batch


def _main_source(done: dict[str, Result], target: str) -> str:
    """The language most of the text is in, preferring ones that needed translating."""
    sizes: dict[str, int] = {}
    for line, result in done.items():
        sizes[result.source] = sizes.get(result.source, 0) + len(line)
    foreign = {source: size for source, size in sizes.items() if source != target}
    return max(foreign or sizes, key=(foreign or sizes).get)
