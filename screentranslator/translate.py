"""Online translation. Only text is ever sent, never pictures."""

import threading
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
    def __init__(self, session=None):
        self._session = session or requests.Session()
        self._cache: OrderedDict = OrderedDict()
        self._lock = threading.Lock()

    def translate(self, text: str, target: str, source: str = "auto") -> Result:
        text = text.strip()
        if not text:
            return Result("", source)
        key = (text, target, source)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
        try:
            response = self._session.post(
                _URL,
                params={"client": "gtx", "sl": source, "tl": target, "dt": "t"},
                data={"q": text[:4500]},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=8,
                allow_redirects=False,
            )
            if response.status_code in (302, 429):  # how Google says "too many requests"
                raise TranslateError("The translator is busy, trying again shortly")
            response.raise_for_status()
            reply = response.json()
            translated = "".join(part[0] for part in reply[0] if part and part[0])
            result = Result(translated, str(reply[2] or source))
        except requests.RequestException as e:
            raise TranslateError("Can't reach the translator") from e
        except (ValueError, TypeError, KeyError, IndexError) as e:
            raise TranslateError("The translator sent an unexpected reply") from e
        with self._lock:
            self._cache[key] = result
            if len(self._cache) > 500:
                self._cache.popitem(last=False)
        return result
