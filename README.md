# Screen Translator

Translates text anywhere on your Windows screen, and translates what you type back.

## Get it

1. On GitHub, open **Actions**, pick the newest green **Build Windows app** run, and download **ScreenTranslator** at the bottom.
2. Unzip it and run `ScreenTranslator.exe`. Windows may warn that the app is from an unknown publisher; choose **More info**, then **Run anyway**.
3. Pick the language you read.

## Use it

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

- Pictures of your screen never leave your computer. The text that was read, and replies you type, go to Google Translate. Replies in a code stay on your computer.
- It uses Google's free, unofficial address, which could change or limit heavy use.
- Games need windowed or borderless mode. Some anti-cheat systems object to overlays, so check your game's rules first.
- Very small or stylised text can be misread. Morse needs to be written as dots and dashes, not sound or light.
- Needs Windows 10 version 2004 or later.

## Run from source

```
pip install -r requirements.txt
python run.py
```

Tests: `pip install pytest pillow`, then `python -m pytest`.
