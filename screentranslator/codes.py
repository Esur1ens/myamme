"""Text codes that behave like languages. Everything here works offline."""

import base64
import binascii
import codecs
import re
import unicodedata

CODES = {
    "morse": "Morse code",
    "binary": "Binary",
    "hex": "Hexadecimal",
    "base64": "Base64",
    "rot13": "ROT13",
}

_MORSE = dict(zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. "
    "... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... "
    "-.... --... ---.. ----.".split(),
))
_MORSE.update({
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "'": ".----.", "!": "-.-.--",
    "/": "-..-.", "(": "-.--.", ")": "-.--.-", "&": ".-...", ":": "---...",
    ";": "-.-.-.", "=": "-...-", "+": ".-.-.", "-": "-....-", "_": "..--.-",
    '"': ".-..-.", "$": "...-..-", "@": ".--.-.",
})
_FROM_MORSE = {v: k for k, v in _MORSE.items()}
_SYMBOLS = str.maketrans({
    **dict.fromkeys("•·∙⋅●・*", "."),
    **dict.fromkeys("−–—―‐‑_ー", "-"),
    "…": "...", "|": "/",
})


def encode(code: str, text: str) -> str:
    if code == "morse":
        return _encode_morse(text)
    if code == "rot13":
        return codecs.encode(text, "rot13")
    data = text.encode("utf-8")
    if code == "binary":
        return " ".join(f"{b:08b}" for b in data)
    if code == "hex":
        return data.hex(" ")
    if code == "base64":
        return base64.b64encode(data).decode()
    raise ValueError(f"Unknown code: {code}")


def decode(code: str, text: str) -> str:
    """Raises ValueError when the text is not valid in that code."""
    if code == "morse":
        return _decode_morse(text)
    if code == "rot13":
        return codecs.decode(text, "rot13")
    compact = re.sub(r"\s+", "", text)
    if code == "binary":
        if not compact or len(compact) % 8 or set(compact) - {"0", "1"}:
            raise ValueError("Not binary")
        data = bytes(int(compact[i:i + 8], 2) for i in range(0, len(compact), 8))
    elif code == "hex":
        data = bytes.fromhex(compact)
    elif code == "base64":
        try:
            data = base64.b64decode(compact, validate=True)
        except binascii.Error as e:
            raise ValueError("Not Base64") from e
    else:
        raise ValueError(f"Unknown code: {code}")
    return data.decode("utf-8")  # UnicodeDecodeError is a ValueError


def detect(text: str) -> tuple[str, str] | None:
    """Recognise a code and return (code, decoded text), else None."""
    text = text.strip()
    marks = text.translate(_SYMBOLS)
    if marks and not set(marks) - set(".-/ \t\r\n"):
        # A lone run of dots or dashes is an ellipsis or a divider.
        if "." in marks and "-" in marks and len(marks.split()) >= 2:
            try:
                return "morse", _decode_morse(text)
            except ValueError:
                return None
        return None
    compact = re.sub(r"\s+", "", text)
    if len(compact) < 8:
        return None
    if not set(compact) - {"0", "1"}:
        candidates = ["binary"]
    elif re.fullmatch(r"[0-9a-fA-F]+", compact):
        candidates = ["hex"]
    elif re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", compact) and " " not in text:
        candidates = ["base64"]
    else:
        return None
    for code in candidates:
        try:
            decoded = decode(code, text)
        except ValueError:
            continue
        if _looks_like_words(decoded):
            return code, decoded
    return None


def _looks_like_words(text: str) -> bool:
    if len(text) < 2 or not all(c.isprintable() or c in "\n\t" for c in text):
        return False
    return sum(c.isalpha() or c == " " for c in text) >= 0.6 * len(text) and any(
        c.isalpha() for c in text)


def _encode_morse(text: str) -> str:
    words = []
    for word in text.upper().split():
        letters = []
        for char in word:
            plain = "".join(c for c in unicodedata.normalize("NFKD", char)
                            if not unicodedata.combining(c)).upper()
            plain = {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"}.get(plain, plain)
            for c in plain:
                if c not in _MORSE:
                    raise ValueError(f"Morse has no symbol for “{char}”")
                letters.append(_MORSE[c])
        words.append(" ".join(letters))
    return " / ".join(words)


def _decode_morse(text: str) -> str:
    marks = text.strip().translate(_SYMBOLS)
    words = []
    for word in re.split(r"\s*/\s*|\s*\n\s*|\s{2,}", marks):
        try:
            letters = "".join(_FROM_MORSE[s] for s in word.split())
        except KeyError as e:
            raise ValueError(f"Not Morse: {e.args[0]}") from e
        if letters:
            words.append(letters)
    if not words:
        raise ValueError("Not Morse")
    return " ".join(words)
