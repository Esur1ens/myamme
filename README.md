# Screen Translator

Translates text anywhere on your screen, and translates what you type back. There is an app for Windows and one for Android.

## Android

1. On your phone, sign in to GitHub in a browser, open **Actions**, pick the newest green **Build apps** run, and download **ScreenTranslator-Android** at the bottom.
2. Open the downloaded zip in your Files app, then open `app-release.apk`. Android will ask you to allow installing from that app.
3. Open Screen Translator, pick your language, allow it to appear on top, and press **Start**. When Android asks, share the **entire screen**.

Tap the blue **T** button to show or hide the box. Drag the box's tab to move it, or its edges and corners to resize it. Hold **T**, or tap **Reply** on the box, to write back; copy the result and paste it into your chat.

- Android asks again each time you start it, and may turn it off when the phone locks.
- Apps that block screen capture, such as banking apps, look blank to it.
- To install a newer version, uninstall the old one first.
- Needs Android 8 or later.

## Windows

1. On GitHub, open **Actions**, pick the newest green **Build apps** run, and download **ScreenTranslator** at the bottom.
2. Unzip it and run `ScreenTranslator.exe`. Windows may warn that the app is from an unknown publisher; choose **More info**, then **Run anyway**.
3. Pick the language you read.

### Use it

| Shortcut | What it does |
| --- | --- |
| **Ctrl+F8** | Drag a box around text to watch |
| **Ctrl+F9** | Write a reply; Enter pastes it, then you press send |
| **Ctrl+F10** | Pause or resume |

- **Adjust the box:** drag its **Move** tab to move it, or any edge or corner to resize it. **×** closes it. Clicks inside the box go to the app underneath.
- **Reply language:** follows whatever was last read, or pick one from the list.
- **Codes:** Morse, binary, hexadecimal and Base64 are recognised on screen and decoded. You can reply in any of them, and in ROT13.
- The blue **T** icon near the clock has the same actions, plus your language and Quit.

## Good to know

- Pictures of your screen never leave your device. The text that was read, and replies you type, go to Google Translate. Replies in a code stay on your device.
- It uses Google's free, unofficial address, which could change or limit heavy use.
- On Windows, games need windowed or borderless mode. Some anti-cheat systems object to overlays, so check your game's rules first.
- Very small or stylised text can be misread. Morse needs to be written as dots and dashes, not sound or light.
- The Windows app needs Windows 10 version 2004 or later.

## Run from source (Windows)

```
pip install -r requirements.txt
python run.py
```

Tests: `pip install pytest pillow`, then `python -m pytest tests`.
