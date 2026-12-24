# Android app: design

Status: approved in conversation. Items marked *(my call)* were not discussed.

## Why
The Windows translator's job, on an Android phone: read other languages (and
codes) in any app, and write back.

## What it does
- A floating button stays on top of other apps. Tap shows or hides the box;
  hold opens the reply window; drag moves the button.
- The box is moved by its tab and resized from edges and corners. Touches inside
  it reach the app underneath. The translation sits beside it and updates.
- Reply: type, see the translation, **Copy**, paste it yourself. The box's tab
  also has a Reply button, since a hold is easy to miss *(my call)*.
- Same languages and codes as Windows. Box position and languages are remembered.

## Limits
- Android asks for permission every time screen reading starts, and stops it
  when the phone locks on newer versions; the app then says so.
- Apps that block screen capture (banking, some video) appear blank.
- Android 8 and later. Not on the Play Store: installed from a file.

## Privacy
Pictures stay on the phone. Text that was read (decoded, if it was a code) and
typed replies go to the translator. Replies in a code stay on the phone.

## Approaches
1. **Native Kotlin app using the same recognition models (picked).** Covers every
   alphabet the Windows app does, and can be tested without a phone.
2. Native app with Google's ML Kit. Smaller, but no Russian, Arabic, Greek or Thai.
3. Porting the Python app. Overlays and screen capture still need native code.

## Structure (`android/`)
`core` package: no Android imports, tested on a plain JVM against the real models
(Codes, MorseReader, TextReader/Models, Translator, Watcher, Geometry). Around it:
MainActivity (setup), OverlayService (capture and loop), BoxOverlay, ReplyActivity.
CI builds the app and exercises it on an emulator.
