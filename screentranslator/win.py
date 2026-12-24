"""Windows-only calls. On other systems these do nothing."""

import ctypes
import sys
import time

WINDOWS = sys.platform == "win32"
WM_HOTKEY = 0x0312

if WINDOWS:
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _user32.IsWindow.argtypes = [wintypes.HWND]
    _user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
    _user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    _user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]

    class _Keyboard(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class _Mouse(ctypes.Structure):  # only here so the union has its real size
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.c_size_t)]

    class _Union(ctypes.Union):
        _fields_ = [("ki", _Keyboard), ("mi", _Mouse)]

    class _Input(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _Union)]

    _user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int]
    _user32.SendInput.restype = wintypes.UINT


def hide_from_capture(window_id: int) -> bool:
    """Keep a window visible to the user but absent from screen pictures."""
    # 0x11 is WDA_EXCLUDEFROMCAPTURE: Windows 10 version 2004 and later.
    return WINDOWS and bool(_user32.SetWindowDisplayAffinity(int(window_id), 0x11))


def register_hotkey(number: int, function_key: int) -> bool:
    """Ctrl + F<function_key>. False when another program already has it."""
    no_repeat, control = 0x4000, 0x0002
    return WINDOWS and bool(
        _user32.RegisterHotKey(None, number, control | no_repeat, 0x6F + function_key))


def unregister_hotkey(number: int) -> None:
    if WINDOWS:
        _user32.UnregisterHotKey(None, number)


def hotkey_number(message: int) -> int | None:
    """Pull the shortcut number out of a native message pointer."""
    if not WINDOWS:
        return None
    msg = wintypes.MSG.from_address(message)
    return int(msg.wParam) if msg.message == WM_HOTKEY else None


def foreground_window() -> int:
    return int(_user32.GetForegroundWindow() or 0) if WINDOWS else 0


def paste_into(window: int) -> bool:
    """Return to a window and press Ctrl+V. False if it could not be reached."""
    if not WINDOWS or not window or not _user32.IsWindow(window):
        return False
    _user32.SetForegroundWindow(window)
    deadline = time.monotonic() + 0.5
    while foreground_window() != window:
        if time.monotonic() > deadline:
            return False
        time.sleep(0.02)
    time.sleep(0.05)
    control, v, up = 0x11, 0x56, 0x0002
    keys = [(control, 0), (v, 0), (v, up), (control, up)]
    events = (_Input * len(keys))()
    for event, (key, flags) in zip(events, keys):
        event.type = 1
        event.u.ki = _Keyboard(key, 0, flags, 0, 0)
    return _user32.SendInput(len(events), events, ctypes.sizeof(_Input)) == len(events)
