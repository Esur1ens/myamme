"""Read Morse straight from pixels.

Text recognition is trained on letters and mangles rows of dots and dashes, so
Morse is read by measuring shapes: small squarish ones are dots, wide flat ones
are dashes, and the spaces between them separate letters and words.
"""

import cv2
import numpy as np

from . import codes


def read_morse(image: np.ndarray) -> str | None:
    """Return Morse as text ('... --- ...'), or None if this is not Morse."""
    marks = _marks(_shapes(image))
    if marks is None:
        return None
    lines = _lines(marks, np.median([m[2] for m in marks if m[4] == "."]))
    return _best_reading(lines)


def _marks(shapes):
    """Label every shape, or None if any of them can't be part of Morse."""
    if not 3 <= len(shapes) <= 2000:
        return None
    dots = [s for s in shapes if 0.55 <= s[2] / s[3] <= 1.6 and s[4] >= 0.6 * s[2] * s[3]]
    if not dots:
        return None
    # The smallest solid blobs are the dots; letters are larger or hollow.
    size = np.median([max(s[2], s[3]) for s in dots])
    marks = []
    for x, y, w, h, area in shapes:
        solid = area >= 0.6 * w * h
        if solid and w >= h * 1.6 and h <= size * 1.5:
            marks.append((x, y, w, h, "-"))
        elif solid and 0.55 <= w / h <= 1.6 and 0.6 * size <= max(w, h) <= 1.4 * size:
            marks.append((x, y, w, h, "."))
        elif not solid and h >= size * 2 and h >= w * 1.5:  # slanted, unlike "l"
            marks.append((x, y, w, h, "/"))
        else:
            return None
    dashes = [m[2] for m in marks if m[4] == "-"]
    if not dashes or min(dashes) < 1.2 * size:
        return None
    return _split_joined(marks, min(dashes))


def _split_joined(marks, unit):
    """In some fonts neighbouring long dashes touch and look like one stroke."""
    out = []
    for x, y, w, h, kind in marks:
        count = max(1, round(w / unit)) if kind == "-" else 1
        if kind == "-" and (count > 5 or abs(w / count - unit) > 0.35 * unit):
            return None
        out += [(x + i * w / count, y, w / count, h, kind) for i in range(count)]
    return out


def _shapes(image: np.ndarray) -> list[tuple[int, int, int, int, int]]:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY) if image.ndim == 3 else image
    if int(gray.max()) - int(gray.min()) < 40:
        return []
    # Enlarging keeps neighbouring dots in small text from touching.
    gray = cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if np.count_nonzero(mask) > mask.size / 2:
        mask = 255 - mask
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    return [tuple(int(v) for v in s[:5]) for s in stats[1:] if s[4] >= 6]


def _lines(marks, dot):
    """Group by height on screen, allowing dots to sit lower than dashes."""
    lines = []
    for mark in sorted(marks, key=lambda m: m[1] + m[3] / 2):
        middle = mark[1] + mark[3] / 2
        if lines and middle - lines[-1][0] <= dot * 5:
            lines[-1][1].append(mark)
        else:
            lines.append((middle, [mark]))
    return [sorted(line) for _, line in lines]


def _best_reading(lines) -> str | None:
    """Find the spacing that splits the marks into real Morse letters.

    Fonts put different space around dots and dashes, so distances are measured
    between centres and compared with what that pair normally has.
    """
    pairs = [(a, b) for line in lines for a, b in zip(line, line[1:]) if "/" not in (a[4], b[4])]
    if not pairs:
        return None
    apart = {(a, b): (b[0] + b[2] / 2) - (a[0] + a[2] / 2) for a, b in pairs}
    edge = {(a, b): float(b[0] - a[0] - a[2]) for a, b in pairs}
    measures = [edge]
    closest = {kind: min((d for (a, b), d in apart.items() if a[4] + b[4] == kind), default=None)
               for kind in ("..", "--")}
    if None not in closest.values():
        normal = {"..": closest[".."], "--": closest["--"]}
        normal[".-"] = normal["-."] = (closest[".."] + closest["--"]) / 2
        measures.insert(0, {(a, b): d - normal[a[4] + b[4]] for (a, b), d in apart.items()})

    best, best_jump = None, 0.0
    dot = np.median([m[2] for line in lines for m in line if m[4] == "."])
    for gaps in measures:
        ordered = sorted(gaps.values())
        for low, high in zip(ordered, ordered[1:]):
            jump = high - low
            if jump < dot * 0.3 or jump <= best_jump:
                continue
            split = (low + high) / 2
            wide = 2.6 * float(np.median([g for g in ordered if g > split])) + dot
            text = "\n".join(filter(None, (_write(line, gaps, split, wide) for line in lines)))
            if codes.detect(text):
                best, best_jump = text, jump
    return best


def _write(line, gaps, split, wide) -> str:
    out = line[0][4]
    for a, b in zip(line, line[1:]):
        gap = gaps.get((a, b), 0.0)
        out += (" / " if gap > wide else " " if gap > split else "") + b[4]
    return " / ".join(filter(None, (" ".join(word.split()) for word in out.split("/"))))
