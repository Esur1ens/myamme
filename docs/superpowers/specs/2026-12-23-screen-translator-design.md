# Screen translator: design

Status: approved in conversation. Items marked *(my call)* were not discussed.

## Why
Read text in another language anywhere on screen, and write back in that
language, without copying things into a translator.

## Goals
- Windows desktop app that works over any program, including windowed and
  borderless games.
- **Reading:** a shortcut, then drag a box around an area. The app watches the
  box and shows the translation in a see-through panel beside it, updating when
  the text changes. The source language is detected.
- **Adjustable box:** after drawing, the box can be moved by dragging its frame
  and resized from its edges and corners. The panel follows, and the new area is
  read straight away. Position is remembered between runs *(my call)*.
- **Writing:** a second shortcut opens a small box with a live translation.
  Enter pastes the result into the previous app. The app never presses send.
- **Languages:** the user's own language is set once. Replies default to the
  language last seen on screen and can be changed by hand.
- **Codes:** Morse is treated like a language, both ways. On screen it is
  recognised and decoded, then translated if the decoded text is foreign.
  "Things like Morse" is read as text codes: also binary, hexadecimal, Base64
  and ROT13 *(my call)*. ROT13 cannot be detected reliably, so it is a manual
  choice.
- A shortcut pauses watching.

## Non-goals
- Morse as sound or flashing light; exclusive-fullscreen games; phones.

## Anti-goals
- Sending a screenshot anywhere, or looking outside the chosen box.
- Sending a message on the user's behalf.
- Flicker, or the app reading its own panel.

## Constraints
- Text recognition runs on the computer. Only recognised or typed text goes to
  the online translator. Codes are handled entirely offline.
- Built on Linux, so Windows behaviour needs a check on a real PC.

## Approaches
1. **Desktop app that reads the screen (picked).** Works over everything; about
   a second late, and stylised fonts can be misread.
2. Browser extension. Cleaner in-place text, but web pages only.
3. Phone app. A different kind of app altogether.

## Left to the builder
Language, libraries, translation service, shortcut keys and visual styling.
