"""The windows the user sees."""

from html import escape

from PySide6.QtCore import QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPen, QRegion
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from . import geometry, win
from .codes import CODES
from .translate import LANGUAGES

ACCENT = QColor("#5b9dff")
PAUSED = QColor("#8a8f98")
BORDER = 8  # thickness of the grabbable frame, outside the watched area
TAB = 24
_FLOATING = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
             | Qt.WindowType.Tool)
_CARD = "background: #1d1f26; color: #f2f3f5; border: 1px solid #3a3e4a; border-radius: 8px;"


def screen_of(rect) -> geometry.Rect:
    center = QRect(*rect).center()
    screen = QGuiApplication.screenAt(center) or QGuiApplication.primaryScreen()
    return screen.geometry().getRect()


def language_name(code: str) -> str:
    return LANGUAGES.get(code) or CODES.get(code) or code


class AreaPicker(QWidget):
    """Dims the screen under the mouse while the user drags out an area."""

    picked = Signal(tuple)

    def __init__(self):
        super().__init__(None, _FLOATING)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self._start = self._end = None

    def begin(self, pos: QPoint):
        screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        self._start = self._end = None
        self.setGeometry(screen.geometry())
        self.show()
        self.raise_()
        self.activateWindow()

    def _area(self) -> QRect:
        return QRect(self._start, self._end).normalized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._start = self._end = event.position().toPoint()
        else:
            self.hide()

    def mouseMoveEvent(self, event):
        if self._start is not None:
            self._end = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if self._start is None:
            return
        self._end = event.position().toPoint()
        area = self._area().translated(self.geometry().topLeft())
        self._start = None
        self.hide()
        if area.width() > 8 and area.height() > 8:  # ignore a plain click
            self.picked.emit(geometry.clamp(area.getRect(), self.geometry().getRect()))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 110))
        if self._start is not None:
            area = self._area()
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.fillRect(area, QColor(0, 0, 0, 1))
            painter.setPen(QPen(ACCENT, 2))
            painter.drawRect(area)
        else:
            painter.setPen(Qt.GlobalColor.white)
            painter.setFont(QFont(self.font().family(), 16))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Drag around the text to translate\nEsc to cancel")


class BoxFrame(QWidget):
    """Outline of the watched area. Drag the tab to move, the outline to resize.

    Only the outline and tab exist as a window; clicks inside reach the app below.
    """

    changed = Signal(tuple)  # while dragging
    settled = Signal(tuple)  # when let go
    closed = Signal()

    def __init__(self):
        super().__init__(None, _FLOATING | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.area: geometry.Rect = (0, 0, 200, 100)
        self._color = ACCENT
        self._drag = None
        self._tab = QRect()

    def showEvent(self, event):
        win.hide_from_capture(self.winId())

    def set_paused(self, paused: bool):
        self._color = PAUSED if paused else ACCENT
        self.update()

    def set_area(self, area: geometry.Rect):
        self.area = area
        x, y, w, h = area
        _, sy, _, sh = screen_of(area)
        outer = QRect(x, y, w, h).adjusted(-BORDER, -BORDER, BORDER, BORDER)
        tab_width = min(110, outer.width())
        if y - BORDER - TAB >= sy:
            tab = QRect(outer.left(), outer.top() - TAB, tab_width, TAB)
        elif y + h + BORDER + TAB <= sy + sh:
            tab = QRect(outer.left(), outer.bottom() + 1, tab_width, TAB)
        else:
            tab = QRect(x, y, tab_width, TAB)  # full-height box: tab goes inside
        whole = outer.united(tab)
        self.setGeometry(whole)
        origin = whole.topLeft()
        self._tab = tab.translated(-origin)
        self._outer = outer.translated(-origin)
        self._inner = QRect(x, y, w, h).translated(-origin)
        self.setMask(QRegion(self._outer).subtracted(QRegion(self._inner)).united(self._tab))
        self.update()

    def _close_button(self) -> QRect:
        return QRect(self._tab.right() - TAB + 1, self._tab.top(), TAB, TAB)

    def edges_at(self, pos: QPoint) -> str:
        if self._tab.contains(pos):
            return "close" if self._close_button().contains(pos) else "move"
        corner = 18  # corners are easier to catch than the thin outline
        o = self._outer
        vertical = "t" if pos.y() < o.top() + corner else "b" if pos.y() > o.bottom() - corner else ""
        horizontal = "l" if pos.x() < o.left() + corner else "r" if pos.x() > o.right() - corner else ""
        return vertical + horizontal

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        edges = self.edges_at(event.position().toPoint())
        if edges == "close":
            self.closed.emit()
        elif edges:
            self._drag = (edges, event.globalPosition().toPoint(), self.area)

    def mouseMoveEvent(self, event):
        if self._drag is None:
            shapes = {"move": Qt.CursorShape.SizeAllCursor, "close": Qt.CursorShape.PointingHandCursor,
                      "t": Qt.CursorShape.SizeVerCursor, "b": Qt.CursorShape.SizeVerCursor,
                      "l": Qt.CursorShape.SizeHorCursor, "r": Qt.CursorShape.SizeHorCursor,
                      "tl": Qt.CursorShape.SizeFDiagCursor, "br": Qt.CursorShape.SizeFDiagCursor,
                      "tr": Qt.CursorShape.SizeBDiagCursor, "bl": Qt.CursorShape.SizeBDiagCursor}
            self.setCursor(shapes.get(self.edges_at(event.position().toPoint()),
                                      Qt.CursorShape.ArrowCursor))
            return
        edges, start, area = self._drag
        mouse = event.globalPosition().toPoint()
        delta = mouse - start
        # Moving can cross to another monitor; resizing stays on the current one.
        screen = screen_of((mouse.x(), mouse.y(), 1, 1) if edges == "move" else area)
        self.set_area(geometry.adjust(area, edges, delta.x(), delta.y(), screen))
        self.changed.emit(self.area)

    def mouseReleaseEvent(self, event):
        if self._drag is not None:
            self._drag = None
            self.settled.emit(self.area)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), self._color)
        painter.setPen(Qt.GlobalColor.white)
        painter.drawText(self._tab.adjusted(8, 0, -TAB, 0), Qt.AlignmentFlag.AlignVCenter, "Move")
        painter.drawText(self._close_button(), Qt.AlignmentFlag.AlignCenter, "×")


class Panel(QWidget):
    """See-through panel that shows the translation. Clicks pass through it."""

    def __init__(self):
        super().__init__(None, _FLOATING | Qt.WindowType.WindowDoesNotAcceptFocus
                         | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.label = QLabel(self)
        self.label.setWordWrap(True)
        self.label.setTextFormat(Qt.TextFormat.RichText)
        self.label.setStyleSheet("color: #f2f3f5; font-size: 15px; padding: 10px;")
        self._box = None

    def showEvent(self, event):
        win.hide_from_capture(self.winId())

    def show_text(self, text: str, note: str = ""):
        body = escape(text).replace("\n", "<br>")
        if note:
            body += f'<div style="color:#aab0bd; font-size:12px">{escape(note)}</div>'
        self.label.setText(body)
        self._place()

    def follow(self, box: geometry.Rect):
        self._box = box
        self._place()

    def _place(self):
        if self._box is None:
            return
        screen = screen_of(self._box)
        width = min(max(self._box[2], 260), 460)
        self.label.setFixedWidth(width)
        height = min(max(self.label.heightForWidth(width), 40), screen[3])
        self.label.setFixedHeight(height)
        x, y = geometry.panel_position(self._box, (width, height), screen)
        self.setGeometry(x, y, width, height)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(18, 20, 26, 215))
        painter.drawRoundedRect(self.rect(), 8, 8)


class ReplyBox(QWidget):
    """Type in your language, see the translation, press Enter to paste it."""

    translate_requested = Signal(int, str, str)  # ticket, text, language
    accepted = Signal(str)
    language_changed = Signal(str)

    def __init__(self):
        super().__init__(None, _FLOATING)
        self.setWindowTitle("Reply")
        self.setStyleSheet(
            f"ReplyBox {{ {_CARD} }} QLabel {{ color: #f2f3f5; }}"
            "QLineEdit, QComboBox { background: #2a2d37; color: #f2f3f5; border: 1px solid #454a58;"
            " border-radius: 5px; padding: 6px; font-size: 15px; }"
            "QComboBox QAbstractItemView { background: #2a2d37; color: #f2f3f5; }")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.input = QLineEdit(placeholderText="Type your reply…")
        self.input.setAccessibleName("Your reply")
        self.language = QComboBox()
        self.language.setAccessibleName("Reply language")
        self.preview = QLabel()
        self.preview.setWordWrap(True)
        self.preview.setTextFormat(Qt.TextFormat.PlainText)
        self.preview.setStyleSheet("font-size: 15px;")
        self.preview.setMinimumHeight(28)
        self.hint = QLabel("Enter pastes it, you press send. Esc closes.")
        self.hint.setStyleSheet("color: #aab0bd; font-size: 12px;")
        top = QHBoxLayout()
        top.addWidget(self.input, 1)
        top.addWidget(self.language)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.addLayout(top)
        layout.addWidget(self.preview)
        layout.addWidget(self.hint)
        self.setFixedWidth(560)

        self._ticket = 0
        self._result = ""
        self._paste_when_ready = False
        self._last_seen = ""
        self._timer = QTimer(self, singleShot=True, interval=600)
        self._timer.timeout.connect(self._request)
        self.input.textChanged.connect(self._edited)
        self.input.returnPressed.connect(self._enter)
        self.language.currentIndexChanged.connect(self._language_picked)

    def open(self, reply_language: str, last_seen: str, center: QPoint):
        self._last_seen = last_seen
        self.language.blockSignals(True)
        self.language.clear()
        auto = f"Same as screen ({language_name(last_seen)})" if last_seen else "Same as screen"
        self.language.addItem(auto, "auto")
        for code, name in {**CODES, **LANGUAGES}.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(max(0, self.language.findData(reply_language)))
        self.language.blockSignals(False)
        self.input.clear()
        self._edited()
        self.adjustSize()
        self.move(center - self.rect().center())
        self.show()
        self.raise_()
        self.activateWindow()
        self.input.setFocus()

    def target(self) -> str:
        chosen = self.language.currentData()
        return self._last_seen if chosen == "auto" else chosen

    def _language_picked(self):
        self.language_changed.emit(self.language.currentData())
        self._edited()

    def _edited(self):
        self._ticket += 1  # anything still on its way is now out of date
        self._result = ""
        self._paste_when_ready = False
        self._timer.stop()
        self.preview.setText("")
        if not self.input.text().strip():
            return
        if not self.target():
            self.preview.setText("Choose a language on the right.")
            return
        self.preview.setText("Translating…")
        self._timer.start()

    def _request(self):
        self.translate_requested.emit(self._ticket, self.input.text(), self.target())

    def _enter(self):
        if self._result:
            self._finish()
        elif self.input.text().strip() and self.target():
            self._paste_when_ready = True
            self._timer.stop()
            self._ticket += 1
            self.preview.setText("Translating…")
            self._request()

    def deliver(self, ticket: int, text: str, error: str):
        if ticket != self._ticket or not self.isVisible():
            return
        if error:
            self._paste_when_ready = False
            self.preview.setText(error + ". Press Enter to try again.")
            return
        self._result = text
        self.preview.setText(text)
        self.adjustSize()
        if self._paste_when_ready:
            self._finish()

    def _finish(self):
        text = self._result
        self.hide()
        self._edited()
        self.accepted.emit(text)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)
