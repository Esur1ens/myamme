"""Where things go on screen. Rectangles are (x, y, width, height)."""

Rect = tuple[int, int, int, int]
MIN_WIDTH, MIN_HEIGHT = 80, 30


def clamp(rect: Rect, screen: Rect) -> Rect:
    """Fit a rectangle inside a screen, shrinking it only if it is too big."""
    x, y, w, h = rect
    sx, sy, sw, sh = screen
    w = min(max(w, MIN_WIDTH), sw)
    h = min(max(h, MIN_HEIGHT), sh)
    return min(max(x, sx), sx + sw - w), min(max(y, sy), sy + sh - h), w, h


def adjust(rect: Rect, edges: str, dx: int, dy: int, screen: Rect) -> Rect:
    """Move the named edges ('l', 'tr', ...) or the whole box when edges is 'move'."""
    x, y, w, h = rect
    if edges == "move":
        return clamp((x + dx, y + dy, w, h), screen)
    sx, sy, sw, sh = screen
    left, top, right, bottom = x, y, x + w, y + h
    if "l" in edges:
        left = max(sx, min(left + dx, right - MIN_WIDTH))
    if "r" in edges:
        right = min(sx + sw, max(right + dx, left + MIN_WIDTH))
    if "t" in edges:
        top = max(sy, min(top + dy, bottom - MIN_HEIGHT))
    if "b" in edges:
        bottom = min(sy + sh, max(bottom + dy, top + MIN_HEIGHT))
    return left, top, right - left, bottom - top


def panel_position(box: Rect, size: tuple[int, int], screen: Rect, gap: int = 34) -> tuple[int, int]:
    """Beside the box where there is room: right, left, below, above."""
    x, y, w, h = box
    pw, ph = size
    sx, sy, sw, sh = screen
    for px, py in ((x + w + gap, y), (x - gap - pw, y), (x, y + h + gap), (x, y - gap - ph)):
        if sx <= px and px + pw <= sx + sw and sy <= py and (py + ph <= sy + sh or py == y):
            return px, max(sy, min(py, sy + sh - ph))
    # The box fills the screen, so cover its bottom corner.
    return sx + sw - pw, sy + sh - ph
