import json
import time

import numpy as np
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from screentranslator import app as app_module, geometry, settings
from screentranslator.translate import Result
from screentranslator.ui import BoxFrame, ReplyBox

SCREEN = (0, 0, 1920, 1080)


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.mark.parametrize("edges,expected", [
    ("move", (110, 120, 300, 200)), ("l", (110, 100, 290, 200)), ("r", (100, 100, 310, 200)),
    ("t", (100, 120, 300, 180)), ("b", (100, 100, 300, 220)), ("br", (100, 100, 310, 220)),
    ("tl", (110, 120, 290, 180)),
])
def test_adjust(edges, expected):
    assert geometry.adjust((100, 100, 300, 200), edges, 10, 20, SCREEN) == expected


def test_cannot_shrink_below_minimum_or_leave_screen():
    assert geometry.adjust((100, 100, 300, 200), "l", 999, 0, SCREEN) == (320, 100, 80, 200)
    assert geometry.adjust((100, 100, 300, 200), "move", 9999, -9999, SCREEN) == (1620, 0, 300, 200)
    assert geometry.adjust((100, 100, 300, 200), "br", 9999, 9999, SCREEN) == (100, 100, 1820, 980)


def test_box_from_a_missing_monitor_comes_back():
    assert geometry.clamp((5000, 300, 300, 200), SCREEN) == (1620, 300, 300, 200)


@pytest.mark.parametrize("box", [(100, 100, 300, 200), (1600, 100, 300, 200), (0, 0, 1920, 200)])
def test_panel_sits_beside_the_box(box):
    x, y = geometry.panel_position(box, (300, 100), SCREEN)
    assert x >= box[0] + box[2] or x + 300 <= box[0] or y >= box[1] + box[3]
    assert 0 <= x <= 1620 and 0 <= y <= 980


def test_settings_round_trip_and_damage(tmp_path):
    path = tmp_path / "a" / "settings.json"
    saved = settings.Settings("en", "morse", "es", (1, 2, 300, 200))
    settings.save(path, saved)
    assert settings.load(path) == saved
    for bad in ("{", "[]", json.dumps({"my_language": [], "box": [1, "x"], "reply_language": 3})):
        path.write_text(bad)
        try:
            assert settings.load(path) == settings.Settings()
        except TypeError:
            pytest.fail("damaged settings crashed")


def _drag(widget, start, by):
    QTest.mousePress(widget, Qt.MouseButton.LeftButton, pos=start)
    target = widget.mapToGlobal(start) + by
    QTest.mouseMove(widget, widget.mapFromGlobal(target))
    QTest.mouseRelease(widget, Qt.MouseButton.LeftButton, pos=widget.mapFromGlobal(target))


def test_dragging_the_frame(qapp):
    frame = BoxFrame()
    frame.set_area((200, 200, 300, 150))
    frame.show()
    settled = []
    frame.settled.connect(settled.append)
    _drag(frame, frame._tab.topLeft() + QPoint(10, 10), QPoint(40, 30))
    assert settled[-1] == (240, 230, 300, 150)
    _drag(frame, frame._outer.bottomRight() - QPoint(3, 3), QPoint(50, 20))
    assert settled[-1] == (240, 230, 350, 170)
    assert not frame.mask().contains(frame._inner.center())  # clicks inside pass through


def _reply(qapp):
    box = ReplyBox()
    asked, accepted = [], []
    box.translate_requested.connect(lambda *a: asked.append(a))
    box.accepted.connect(accepted.append)
    box.open("auto", "es", QPoint(400, 300))
    return box, asked, accepted


def test_enter_before_translation_waits_then_pastes(qapp):
    box, asked, accepted = _reply(qapp)
    QTest.keyClicks(box.input, "hello")
    QTest.keyClick(box.input, Qt.Key.Key_Return)
    assert asked[-1][1:] == ("hello", "es") and accepted == []
    box.deliver(asked[-1][0] - 1, "old", "")
    assert accepted == []
    box.deliver(asked[-1][0], "hola", "")
    assert accepted == ["hola"] and not box.isVisible()


def test_editing_after_enter_cancels_the_paste(qapp):
    box, asked, accepted = _reply(qapp)
    QTest.keyClicks(box.input, "hello")
    QTest.keyClick(box.input, Qt.Key.Key_Return)
    ticket = asked[-1][0]
    QTest.keyClicks(box.input, " you")
    box.deliver(ticket, "hola", "")
    assert accepted == []


def test_whole_app_reads_then_replies(qapp, tmp_path, render, monkeypatch):
    class Fake:
        def translate(self, text, target, source="auto"):
            return Result(f"{target}:{text}", "es")

    class FakeReader:
        revision, note = 0, ""

        def read(self, image):
            return "hola"

    picture = np.zeros((60, 200, 3), np.uint8)
    monkeypatch.setattr(app_module, "grab", lambda area: picture)
    (tmp_path / "s.json").write_text(json.dumps({"my_language": "en"}))
    app = app_module.App(tmp_path / "s.json", FakeReader(), Fake())

    def wait(condition):
        end = time.monotonic() + 5
        while not condition() and time.monotonic() < end:
            QTest.qWait(20)
        assert condition()

    app.watch((100, 100, 300, 150))
    wait(lambda: "en:hola" in app.panel.label.text())
    assert "Spanish" in app.panel.label.text()
    assert app.settings.last_seen == "es"

    app.open_reply()
    QTest.keyClicks(app.reply.input, "hello")
    wait(lambda: app.reply.preview.text() == "es:hello")
    app.reply.language.setCurrentIndex(app.reply.language.findData("morse"))
    wait(lambda: app.reply.preview.text().startswith("...."))
    pasted = []
    monkeypatch.setattr(app_module.win, "paste_into", lambda window: pasted.append(window) or True)
    QTest.keyClick(app.reply.input, Qt.Key.Key_Return)
    assert len(pasted) == 1
    assert qapp.clipboard().text() == ".... . .-.. .-.. ---"

    app.toggle_pause()
    assert not app.panel.isVisible() and not app._timer.isActive()
    app.stop()
    app.tray.hide()
