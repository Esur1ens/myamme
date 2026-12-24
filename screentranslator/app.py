"""Ties the windows, the watcher and Windows together."""

import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PySide6.QtCore import QAbstractNativeEventFilter, QObject, QRect, QStandardPaths, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QCursor, QGuiApplication, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QMessageBox, QSystemTrayIcon

from . import codes, geometry, settings as settings_file, win
from .ocr import Reader
from .translate import LANGUAGES, TranslateError, Translator, other
from .ui import AreaPicker, BoxFrame, Panel, ReplyBox, language_name, screen_of
from .watcher import Watcher

NAME = "Screen Translator"
LOOK_EVERY_MS = 500
log = logging.getLogger(__name__)


def to_array(image: QImage) -> np.ndarray:
    image = image.convertToFormat(QImage.Format.Format_RGB888)
    rows = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine())
    return rows[:, :image.width() * 3].reshape(image.height(), image.width(), 3).copy()


def grab(area: geometry.Rect) -> np.ndarray | None:
    screen = QGuiApplication.screenAt(QRect(*area).center())
    if screen is None:
        return None
    origin = screen.geometry().topLeft()
    x, y, w, h = area
    picture = screen.grabWindow(0, x - origin.x(), y - origin.y(), w, h)
    return None if picture.isNull() else to_array(picture.toImage())


class _Hotkeys(QAbstractNativeEventFilter):
    def __init__(self, actions):
        super().__init__()
        self._actions = actions

    def nativeEventFilter(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            number = win.hotkey_number(int(message))
            if number in self._actions:
                QTimer.singleShot(0, self._actions[number])
                return True, 0
        return False, 0


class App(QObject):
    _seen = Signal(object, object)
    _reply_ready = Signal(int, str, str)

    def __init__(self, path: Path, reader=None, translator=None):
        super().__init__()
        self._path = path
        self.settings = settings_file.load(path)
        self._translator = translator or Translator()
        self._watcher = Watcher(reader or Reader(extras={}), self._translator, self.settings.my_language or "en")
        self._look_pool = ThreadPoolExecutor(1)
        self._reply_pool = ThreadPoolExecutor(2)
        self._busy = False
        self.paused = False
        self._previous_window = 0

        self.picker, self.frame, self.panel, self.reply = AreaPicker(), BoxFrame(), Panel(), ReplyBox()
        self.picker.picked.connect(self.watch)
        self.frame.changed.connect(self._box_moving)
        self.frame.settled.connect(self.watch)
        self.frame.closed.connect(self.stop)
        self.reply.translate_requested.connect(self._translate_reply)
        self.reply.accepted.connect(self._paste)
        self.reply.language_changed.connect(self._set_reply_language)
        self._seen.connect(self._show)
        self._reply_ready.connect(self.reply.deliver)

        self._timer = QTimer(self, interval=LOOK_EVERY_MS)
        self._timer.timeout.connect(self._look)
        self._make_tray()

    # Tray icon and shortcuts

    def _make_tray(self):
        icon = QPixmap(64, 64)
        icon.fill(Qt.GlobalColor.transparent)
        painter = QPainter(icon)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#5b9dff"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(4, 4, 56, 56, 12, 12)
        painter.setPen(Qt.GlobalColor.white)
        font = painter.font()
        font.setPixelSize(36)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(icon.rect(), Qt.AlignmentFlag.AlignCenter, "T")
        painter.end()
        self.tray = QSystemTrayIcon(QIcon(icon), self)
        self.tray.setToolTip(NAME)
        self._menu = QMenu()
        self._pause_action = QAction("Pause\tCtrl+F10", self._menu)
        for item in (("Pick an area\tCtrl+F8", self.pick), ("Reply\tCtrl+F9", self.open_reply),
                     (self._pause_action, self.toggle_pause), None,
                     ("My language…", self.choose_language), ("Quit", self.quit)):
            if item is None:
                self._menu.addSeparator()
                continue
            action = item[0] if isinstance(item[0], QAction) else QAction(item[0], self._menu)
            action.triggered.connect(lambda _=False, run=item[1]: run())
            self._menu.addAction(action)
        self.tray.setContextMenu(self._menu)
        self.tray.show()

    def start(self):
        actions = {1: self.pick, 2: self.open_reply, 3: self.toggle_pause}
        self._hotkeys = _Hotkeys(actions)
        QApplication.instance().installNativeEventFilter(self._hotkeys)
        taken = [f"Ctrl+F{key}" for number, key in ((1, 8), (2, 9), (3, 10))
                 if win.WINDOWS and not win.register_hotkey(number, key)]
        if taken:
            self.tray.showMessage(NAME, f"Another program is using {', '.join(taken)}. "
                                        "Use this icon's menu instead.")
        if not self.settings.my_language:
            self.choose_language()
        if self.settings.box:
            box = self.settings.box
            self.watch(geometry.clamp(box, screen_of(box)))
        elif not taken:
            self.tray.showMessage(NAME, "Press Ctrl+F8 and drag around some text.")

    def quit(self):
        for number in (1, 2, 3):
            win.unregister_hotkey(number)
        self._timer.stop()
        self._look_pool.shutdown(wait=False, cancel_futures=True)
        self._reply_pool.shutdown(wait=False, cancel_futures=True)
        QApplication.quit()

    def choose_language(self):
        names = list(LANGUAGES.values())
        current = self.settings.my_language or "en"
        name, ok = QInputDialog.getItem(None, NAME, "Which language do you read?", names,
                                        names.index(LANGUAGES[current]), False)
        self.settings.my_language = next(c for c, n in LANGUAGES.items() if n == name) if ok else current
        self._watcher.my_language = self.settings.my_language
        self._watcher.reset()
        self._save()

    def _save(self):
        try:
            settings_file.save(self._path, self.settings)
        except OSError as e:
            log.warning("Could not save settings: %s", e)

    # Reading the screen

    def pick(self):
        self.picker.begin(QCursor.pos())

    def watch(self, area: geometry.Rect):
        self.settings.box = tuple(area)
        self._save()
        self._watcher.reset()
        self.frame.set_area(area)
        self.panel.follow(area)
        self.panel.show_text("Reading…")
        self.frame.show()
        self.panel.show()
        self._set_paused(False)

    def _box_moving(self, area):
        self._timer.stop()  # don't read half-way positions; settled restarts it
        self._watcher.reset()
        self.panel.follow(area)

    def stop(self):
        self._timer.stop()
        self._watcher.reset()
        self.frame.hide()
        self.panel.hide()
        self.settings.box = None
        self._save()

    def toggle_pause(self):
        if self.settings.box:
            self._set_paused(not self.paused)

    def _set_paused(self, paused: bool):
        self.paused = paused
        self._pause_action.setText(("Resume" if paused else "Pause") + "\tCtrl+F10")
        self.frame.set_paused(paused)
        self.panel.setVisible(not paused)
        if paused:
            self._timer.stop()
        else:
            self._timer.start()
            self._look()

    def _look(self):
        if self._busy or self.picker.isVisible() or not self.settings.box:
            return
        image = grab(self.settings.box)
        if image is None:
            return
        self._busy = True
        area = self.settings.box

        def work():
            try:
                update = self._watcher.process(image)
            except Exception:
                log.exception("Reading the screen failed")
                update = None
            self._seen.emit(update, area)

        self._look_pool.submit(work)

    def _show(self, update, area):
        self._busy = False
        if update is None or self.paused or area != self.settings.box:
            return
        if not update.original and not update.error:
            self.panel.show_text("", update.note or "No text here yet")
            return
        mine = update.source == self.settings.my_language
        if update.source and not mine and not (update.error and not update.translated):
            if self.settings.last_seen != update.source:
                self.settings.last_seen = update.source
                self._save()
        names = {"": "No German found", "de": "German", "en": "English"}
        note = update.error or ("" if mine else names.get(update.source) or language_name(update.source))
        note = " · ".join(part for part in (note, update.note) if part)
        self.panel.show_text(update.translated or update.original, note)

    # Replying

    def open_reply(self):
        if not self.reply.isVisible():
            self._previous_window = win.foreground_window()
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        self.reply.open(self.settings.reply_language, self._reply_default(), screen.geometry().center())

    def _reply_default(self) -> str:
        return self.settings.last_seen or other(self.settings.my_language or "en")

    def _set_reply_language(self, language: str):
        self.settings.reply_language = language
        self._save()

    def _translate_reply(self, ticket: int, text: str, language: str):
        def work():
            try:
                if language in codes.CODES:
                    result = codes.encode(language, text)
                else:
                    result = self._translator.translate(text, language, source=self.settings.my_language or "en").text
                self._reply_ready.emit(ticket, result, "")
            except (TranslateError, ValueError) as e:
                self._reply_ready.emit(ticket, "", str(e))

        self._reply_pool.submit(work)

    def _paste(self, text: str):
        clipboard = QGuiApplication.clipboard()
        before = clipboard.text()
        clipboard.setText(text)
        if win.paste_into(self._previous_window):
            # Give the other app time to paste, then put the old text back.
            QTimer.singleShot(800, lambda: clipboard.text() == text and before and clipboard.setText(before))
        else:
            self.tray.showMessage(NAME, "Your reply is copied. Press Ctrl+V to paste it.")


def self_test() -> int:
    """Check that a packaged copy has everything it needs. Used by the build."""
    QApplication.instance() or QApplication(sys.argv)
    image = QImage(500, 80, QImage.Format.Format_RGB888)
    image.fill(Qt.GlobalColor.white)
    painter = QPainter(image)
    font = painter.font()
    font.setPixelSize(32)
    painter.setFont(font)
    painter.drawText(20, 50, "Guten Morgen")
    painter.end()
    text = Reader(extras={}).read(to_array(image))
    if "Guten" not in text:
        return 1
    return 0 if "good morning" in Translator().translate(text, "en").text.lower() else 2


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    app = QApplication(sys.argv)
    app.setApplicationName("ScreenTranslator")
    app.setQuitOnLastWindowClosed(False)
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation))
    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.warning(None, NAME, "No system tray was found, so the menu may not be visible.")
    translator = App(folder / "settings.json")
    translator.start()
    return app.exec()
