# Screen Translator

Translates text on your screen, and translates what you type back.

- **Windows:** German and English, entirely on your computer. No Google, no internet needed.
- **Android:** many languages, through Google Translate.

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
3. Pick the language you read, English or German.

### Use it

| Shortcut | What it does |
| --- | --- |
| **Ctrl+F8** | Drag a box around text to watch |
| **Ctrl+F9** | Write a reply; Enter pastes it, then you press send |
| **Ctrl+F10** | Pause or resume |

- **Adjust the box:** drag its **Move** tab to move it, or any edge or corner to resize it. **×** closes it. Clicks inside the box go to the app underneath.
- **What it translates:** German lines. Lines already in your language, or in any other language, are left as they are.
- **Replies:** come out in German. Pick a code from the list to reply in that instead.
- **Codes:** Morse, binary, hexadecimal and Base64 are recognised on screen and decoded. You can reply in any of them, and in ROT13.
- The blue **T** icon near the clock has the same actions, plus your language and Quit.

## Good to know

- **Windows:** nothing you read or type leaves your computer.
- **Android:** pictures of your screen never leave your phone, but the text that was read and replies you type go to Google Translate's free, unofficial address, which can limit heavy use. Replies in a code stay on your phone.
- The German translator can be wrong, especially with slang. Common chat phrases live in `screentranslator/phrases.py` and are easy to add to.
- On Windows, games need windowed or borderless mode. Some anti-cheat systems object to overlays, so check your game's rules first.
- Very small or stylised text can be misread. Morse needs to be written as dots and dashes, not sound or light.
- The Windows app needs Windows 10 version 2004 or later.

## Run from source (Windows)

```
pip install -r requirements.txt pyyaml
python fetch_models.py
python run.py
```

Tests: `pip install pytest pillow`, then `python -m pytest tests`.

## Credits

The Windows app translates with [OPUS-MT](https://github.com/Helsinki-NLP/OPUS-MT-train) by the Language Technology group at the University of Helsinki, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), converted to a smaller format. The phrasebook and the German detector are our own.
