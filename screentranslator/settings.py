"""What the app remembers between runs."""

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from .codes import CODES
from .translate import LANGUAGES


@dataclass
class Settings:
    my_language: str = ""  # empty until chosen on first run
    reply_language: str = "auto"  # "auto" follows what was last read
    last_seen: str = ""
    box: tuple[int, int, int, int] | None = None


def _one_of(value, allowed) -> bool:
    return isinstance(value, str) and value in allowed


def load(path: Path) -> Settings:
    """Bad or missing values fall back to defaults, so a damaged file never stops the app."""
    settings = Settings()
    try:
        data = json.loads(path.read_text("utf-8"))
        if not isinstance(data, dict):
            return settings
    except (OSError, ValueError):
        return settings
    known = LANGUAGES.keys() | CODES.keys()
    if _one_of(data.get("my_language"), LANGUAGES.keys()):
        settings.my_language = data["my_language"]
    if _one_of(data.get("reply_language"), known):
        settings.reply_language = data["reply_language"]
    if _one_of(data.get("last_seen"), known):
        settings.last_seen = data["last_seen"]
    box = data.get("box")
    if isinstance(box, list) and len(box) == 4 and all(type(n) is int for n in box):
        settings.box = tuple(box)
    return settings


def save(path: Path, settings: Settings) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(asdict(settings)), "utf-8")
    os.replace(temporary, path)
