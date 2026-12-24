"""Turn a picture into text, on this computer.

Lines of text are located once, then read one by one. The built-in pack reads
Chinese, Japanese and Latin alphabets. Lines it cannot account for are tried
with extra packs, which are fetched in the background the first time one is needed.
"""

import logging
import threading
import time
from typing import Callable

import cv2
import numpy as np

log = logging.getLogger(__name__)

EXTRA_PACKS = ("korean", "cyrillic", "arabic", "th", "el", "devanagari", "ta", "te")
SURE = 0.85
READABLE = 0.45
RETRY_SECONDS = 300

Box = tuple[int, int, int, int]  # left, top, right, bottom
Finder = Callable[[np.ndarray], list[Box]]
Pack = Callable[[np.ndarray], tuple[str, float]]


class Reader:
    def __init__(self, find: Finder | None = None, main: Pack | None = None,
                 extras: dict[str, Callable[[], Pack]] | None = None,
                 clock=time.monotonic, background: bool = True):
        self._find = find
        self._main = main
        self._loaders = extras if extras is not None else {
            name: (lambda n=name: _load_pack(n)) for name in EXTRA_PACKS}
        self._packs: dict[str, Pack] = {}
        self._clock = clock
        self._background = background
        self._fetching = False
        self._retry_at = float("-inf")
        self.revision = 0  # goes up when a new pack makes another look worthwhile
        self.note = ""  # why some text may be missing

    def read(self, image: np.ndarray) -> str:
        if self._main is None:
            self._find, self._main = _load_main()
        lines, stuck = [], False
        for box in self._find(image):
            left, top, right, bottom = box
            crop = image[top:bottom, left:right]
            text, score = self._read_line(crop)
            stuck |= score < SURE
            if text and score >= READABLE:
                lines.append((box, text))
        self.note = ""
        if stuck and len(self._packs) < len(self._loaders):
            self._fetch()
            if len(self._packs) < len(self._loaders):
                self.note = ("Fetching more alphabets…" if self._fetching
                             else "Some alphabets couldn't be downloaded")
        return "\n".join(_rows(lines))

    def _read_line(self, crop: np.ndarray) -> tuple[str, float]:
        text, score = self._main(crop)
        best = text, quality(text, score, crop, main=True)
        if best[1] < SURE:
            for pack in list(self._packs.values()):
                text, score = pack(crop)
                score = quality(text, score, crop)
                if score > best[1]:
                    best = text, score
        return best

    def _fetch(self) -> None:
        if self._fetching or self._clock() < self._retry_at:
            return
        self._fetching = True
        if self._background:
            threading.Thread(target=self._fetch_all, daemon=True).start()
        else:
            self._fetch_all()

    def _fetch_all(self) -> None:
        failed = False
        for name, load in self._loaders.items():
            if name in self._packs:
                continue
            try:
                self._packs[name] = load()
                self.revision += 1
            except Exception as e:  # any download or load failure means "do without"
                log.warning("Alphabet pack %s unavailable: %s", name, e)
                failed = True
        if failed:
            self._retry_at = self._clock() + RETRY_SECONDS
        self._fetching = False
        self.revision += 1  # so the note is refreshed


def quality(text: str, score: float, crop: np.ndarray, main: bool = False) -> float:
    """Confidence, lowered when the text can't account for the width it covers.

    Faced with an unknown alphabet a pack often returns a stray comma and is
    very confident about it.
    """
    letters = sum(c.isalnum() for c in text)
    expected = max(1.0, 0.7 * crop.shape[1] / crop.shape[0])
    result = score * min(1.0, letters / expected)
    if main and any("\u0370" <= c <= "\u052f" for c in text):
        result *= 0.6  # the built-in pack knows only some Greek and Cyrillic letters
    return result


def _params() -> dict:
    return {"Global.log_level": "error", "Global.use_cls": False, "Global.text_score": 0.0}


def _recognizer(engine) -> Pack:
    def read(crop: np.ndarray) -> tuple[str, float]:
        result = engine(crop[:, :, ::-1], use_det=False, use_cls=False, use_rec=True)
        if not result.txts:
            return "", 0.0
        return result.txts[0].strip(), float(result.scores[0])

    read(np.zeros((48, 160, 3), np.uint8))  # loads now, so a failure shows up here
    return read


def _load_main() -> tuple[Finder, Pack]:
    from rapidocr import RapidOCR

    engine = RapidOCR(params=_params() | {"Det.limit_type": "max", "Det.limit_side_len": 1600})

    def find(image: np.ndarray) -> list[Box]:
        height, width = image.shape[:2]
        scale = 2 if max(height, width) <= 800 else 1  # small text is easier to find enlarged
        big = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        result = engine(big[:, :, ::-1], use_det=True, use_cls=False, use_rec=False)
        if result.boxes is None:
            return []
        found = []
        for corners in np.asarray(result.boxes) / scale:
            left, top = np.floor(corners.min(axis=0)).astype(int)
            right, bottom = np.ceil(corners.max(axis=0)).astype(int)
            left, top, right, bottom = max(left, 0), max(top, 0), min(right, width), min(bottom, height)
            if right - left > 3 and bottom - top > 3:
                found.append((int(left), int(top), int(right), int(bottom)))
        return found

    return find, _recognizer(engine)


def _load_pack(name: str) -> Pack:
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

    return _recognizer(RapidOCR(params=_params() | {
        "Rec.lang_type": LangRec(name),
        "Rec.ocr_version": OCRVersion.PPOCRV5,
        "Rec.model_type": ModelType.MOBILE,
    }))


def _rows(lines: list[tuple[Box, str]]) -> list[str]:
    """Join pieces that sit on the same line, left to right."""
    rows: list[list] = []
    for piece in sorted(lines, key=lambda p: p[0][1] + p[0][3]):
        (_, top, _, bottom), _ = piece
        middle = (top + bottom) / 2
        if rows and middle - rows[-1][0] < (bottom - top) * 0.4:
            rows[-1][1].append(piece)
        else:
            rows.append([middle, [piece]])
    return [" ".join(text for _, text in sorted(row, key=lambda p: p[0][0])) for _, row in rows]
