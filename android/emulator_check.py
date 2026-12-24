"""Taps through the real app on an emulator, saving screenshots along the way."""

import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

APP = "io.github.esur1ens.screentranslator"
SHOTS = Path("shots")
SHOTS.mkdir(exist_ok=True)


def adb(*args, check=True):
    done = subprocess.run(["adb", *args], capture_output=True, timeout=120)
    if check and done.returncode:
        raise RuntimeError(f"adb {args}: {done.stderr.decode()}")
    return done.stdout


def shell(command, check=True):
    return adb("shell", command, check=check).decode(errors="replace")


def shot(name):
    (SHOTS / f"{name}.png").write_bytes(adb("exec-out", "screencap", "-p"))


def nodes():
    """Everything on screen, including floating windows."""
    shell("rm -f /sdcard/ui.xml; uiautomator dump --windows /sdcard/ui.xml", check=False)
    text = shell("cat /sdcard/ui.xml", check=False)
    try:
        return [n.attrib for n in ET.fromstring(text).iter("node")]
    except ET.ParseError:
        return []


def find(pattern, seconds=25):
    end = time.time() + seconds
    while time.time() < end:
        for n in nodes():
            if re.search(pattern, n.get("text", "")) or re.search(pattern, n.get("content-desc", "")):
                left, top, right, bottom = map(int, re.findall(r"-?\d+", n["bounds"]))
                return (left + right) // 2, (top + bottom) // 2
        time.sleep(1)
    raise AssertionError(f"Never saw {pattern!r}")


def edges():
    """The box's edges and corners as (left, top, right, bottom)."""
    return sorted(tuple(map(int, re.findall(r"-?\d+", n["bounds"])))
                  for n in nodes() if "resize the box" in n.get("content-desc", ""))


def tap(pattern):
    x, y = find(pattern)
    shell(f"input tap {x} {y}")


def log():
    return adb("logcat", "-d", "-s", "ScreenTranslator:*", "AndroidRuntime:E").decode(errors="replace")


def wait_log(pattern, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        if re.search(pattern, log()):
            return
        time.sleep(1)
    raise AssertionError(f"Log never showed {pattern!r}")


def sample(text):
    adb("logcat", "-c")
    adb("shell", f"am start -W -n {APP}/screentranslator.SampleActivity --es text '{text}'")


def main():
    # A busy emulator's own apps can freeze and cover ours with a message.
    shell("settings put global hide_error_dialogs 1")
    adb("install", "-r", sys.argv[1])
    shell(f"appops set {APP} SYSTEM_ALERT_WINDOW allow")
    shell(f"appops set {APP} PROJECT_MEDIA allow")  # stands in for tapping Android's own prompt
    shell(f"pm grant {APP} android.permission.POST_NOTIFICATIONS", check=False)
    shell(f"am start -W -n {APP}/screentranslator.MainActivity")
    find("^Start$")
    shot("1-setup")
    tap("^Start$")
    find("^Stop$")

    sample("¿Dónde están todos?|Nos vemos en la puerta")
    button = find("Tap for the box")
    shell(f"input tap {button[0]} {button[1]}")
    move = find("Drag to move the box")
    started = min(e[1] for e in edges())
    # Bring the box over the middle of the screen, where the text is.
    width, height = map(int, re.findall(r"(\d+)x(\d+)", shell("wm size"))[-1])
    grip = move[1]
    shell(f"input swipe {move[0]} {grip} {move[0]} {grip + int(height * 0.19)} 600")
    moved = min(e[1] for e in edges()) - started
    assert abs(moved - int(height * 0.19)) <= 3, f"Dragging the tab moved it by {moved}"
    print("Dragging the tab moves the box")
    wait_log(r"original=[^,]*D[oó]nde est[aá]n todos")
    time.sleep(1)
    shot("2-reading")

    adb("logcat", "-c")
    shell(f"input tap {width // 2} {height // 2}")
    wait_log("Sample tapped", 10)
    print("Touches inside the box reach the app below")

    before = edges()
    assert len(before) == 8, before
    right, bottom = max(e[2] for e in before), max(e[3] for e in before)
    shell(f"input swipe {right - 30} {bottom - 30} {right - 130} {bottom + 90} 600")
    time.sleep(1)
    after = edges()
    moved = max(e[2] for e in after) - right, max(e[3] for e in after) - bottom
    assert abs(moved[0] + 100) <= 3 and abs(moved[1] - 120) <= 3, f"Corner drag moved it by {moved}"
    print("Dragging a corner resizes the box")
    wait_log("source=es", 40)

    sample(".... . .-.. .-.. ---|- .... . .-. .")
    wait_log("original=HELLO THERE.*source=morse")
    shot("3-morse")
    sample("Привет, как дела")
    wait_log("original=Привет, как дела")
    shot("4-russian")

    tap("^Reply$")
    find("Type your reply|Reply language")
    shell("input text 'hello%sthere'")
    time.sleep(3)
    shot("5-reply")
    assert not edges(), "The box is in the way of the keyboard"
    x, y = find("Reply language|Same as screen")
    shell(f"input tap {x} {y}")
    tap("^Morse code$")
    find(r"^\.\.\.\. \. \.-")
    shot("6-reply-morse")
    tap("^Copy$")
    time.sleep(2)
    assert edges() == after, "The box did not come back after replying"

    adb("logcat", "-c")
    shell("settings put system accelerometer_rotation 0; settings put system user_rotation 1")
    time.sleep(3)
    placed = edges()
    find("Drag to move the box")
    wait_log("Update:", 30)
    shot("7-turned")
    height = int(re.search(r"(\d+)x\d+", shell("wm size")).group(1))
    assert max(e[1] for e in placed) < height, f"An edge is off screen: {placed}"
    shell("settings put system user_rotation 0")
    time.sleep(3)
    assert edges() == after, "The box did not go back to its place"
    find("Drag to move the box")
    tap("Close the box")
    time.sleep(1)
    assert not any("Drag to move" in n.get("content-desc", "") for n in nodes()), "The box did not close"
    if re.search(rf"Process: {re.escape(APP)}", log()):
        raise AssertionError("The app crashed")
    if f"ANR in {APP}" in adb("logcat", "-d", "-s", "ActivityManager:E").decode(errors="replace"):
        raise AssertionError("The app froze")
    print("All good")


try:
    main()
except BaseException:
    shot("failure")
    print(adb("logcat", "-d", "-t", "400", "*:W", "ScreenTranslator:*").decode(errors="replace"))
    print([(n.get("text"), n.get("content-desc"), n.get("bounds")) for n in nodes()])
    raise
finally:
    print(log()[-5000:])
