# Screen Translator Implementation Plan

> **For agentic workers:** executed natively in the authoring session (superpowers:executing-plans). Steps use checkboxes.

**Goal:** A Windows app that translates a chosen screen area live and pastes replies in that language, with Morse and other text codes both ways.

**Architecture:** Pure logic (codes, Morse image reader, translator, text reader, watcher pipeline) has no Qt imports and is tested headless. Qt widgets (frame, panel, reply box) sit on top. Windows-only calls live in one module that is a no-op elsewhere.

**Tech Stack:** Python 3.11+, PySide6, RapidOCR (onnxruntime), requests, PyInstaller; GitHub Actions on `windows-latest` runs tests and builds the app.

**Spec:** `docs/superpowers/specs/2026-12-23-screen-translator-design.md`

## Global Constraints
- Images never leave the computer; codes never use the network.
- The app never presses send.
- Shortcuts: Ctrl+F8 pick area, Ctrl+F9 reply, Ctrl+F10 pause.
- Requests carry no user details; generic User-Agent.

## Review Focus
1. Internet drops mid-watch: panel says so and retries, no crash.
2. Box moved while a read is running: the old result is discarded.
3. Ordinary text ("...", "password", "12345678") is not mistaken for a code.
4. Enter pressed before the translation arrives: waits, then pastes the right text.
5. Box dragged past a screen edge or saved for a now-missing monitor: stays reachable.

## Tasks

### Task 1: Codes - `screentranslator/codes.py`, `tests/test_codes.py`
Produces: `CODES: dict[str, str]` (id to name: morse, binary, hex, base64, rot13), `encode(code, text) -> str`, `decode(code, text) -> str` (raises `ValueError`), `detect(text) -> tuple[str, str] | None` (id, decoded).
- [ ] Tests: SOS encodes to `... --- ...`; round trips for all; unicode dots/dashes decode; `É` encodes as E; unsupported letters raise; detect ignores Review Focus 3.
- [ ] Implement, pass, commit.

### Task 2: Morse from pixels - `screentranslator/morse_image.py`, `tests/test_morse_image.py`
Text readers are not trained on rows of dots. Produces: `read_morse(image: np.ndarray) -> str | None`, returning normalised Morse or None when the picture is not Morse.
- [ ] Tests: rendered Morse in light and dark themes, two lines, `/` separators; ordinary text and blank return None.
- [ ] Implement by connected shapes: classify by width/height, group by gap size. Commit.

### Task 3: Translation - `screentranslator/translate.py`, `tests/test_translate.py`
Produces: `LANGUAGES: dict[str, str]`, `Result(text, source)`, `Translator().translate(text, target, source="auto") -> Result`, `TranslateError`.
- [ ] Tests with a fake session: joins sentences, reports source, network failure and junk replies raise `TranslateError`, repeats are cached.

### Task 4: Reading text - `screentranslator/ocr.py`, `tests/test_ocr.py`
Produces: `Reader().read(image) -> str`. Tries the built-in pack first; if confidence is low, tries other scripts and keeps the best. A pack that cannot download is skipped and retried later.
- [ ] Tests: real rendered text; fake packs for choice and failure.

### Task 5: Watch pipeline - `screentranslator/watcher.py`, `tests/test_watcher.py`
Produces: `Update(original, translated, source, error)`, `Watcher(reader, translator, my_language)` with `process(image) -> Update | None` (None when unchanged) and `reset()`.
- [ ] Tests: unchanged picture does no work; Morse decoded then translated; failure retried; own language left alone; reset during a read drops the result.

### Task 6: Windows on screen - `geometry.py`, `ui.py`, `win.py`, `settings.py`, `app.py`, tests
Produces: `geometry.clamp/resize/panel_position`, `BoxFrame`, `Panel`, `ReplyBox`, `AreaPicker`, `App`.
- [ ] Tests: resize from each side, minimum size, clamping; dragging the real frame widget emits the new area; Enter-before-translation; settings survive a corrupt file.

### Task 7: Packaging - `README.md`, `requirements.txt`, `.github/workflows/build.yml`
- [ ] `--self-test` reads a rendered picture in the built app; workflow runs tests, builds, self-tests, uploads.
