"""Downloads the German-English models and prepares them for the app.

They are OPUS-MT, by the Language Technology group at the University of Helsinki
(https://github.com/Helsinki-NLP/OPUS-MT-train), licensed CC BY 4.0.
"""

import hashlib
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from ctranslate2.converters import OpusMTConverter

BASE = "https://object.pouta.csc.fi/OPUS-MT-models/"
FOLDER = Path(__file__).parent / "screentranslator" / "models"
MODELS = {
    "de-en": ("opus-2020-02-26.zip", "62f7cbc9aaff7630b06db951d5d83251669c35a8fc9f07966e2c6a9bf68d74f3"),
    "en-de": ("opus-2020-02-26.zip", "acd747e3b1ec32e132bb0bdd7236dff2c632a070e77f514648f293202b843b50"),
}


def main():
    for pair, (name, expected) in MODELS.items():
        target = FOLDER / pair
        if (target / "target.spm").exists():
            print("ready", pair)
            continue
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "model.zip"
            with urllib.request.urlopen(f"{BASE}{pair}/{name}", timeout=120) as source, archive.open("wb") as out:
                shutil.copyfileobj(source, out)
            with archive.open("rb") as file:
                found = hashlib.file_digest(file, "sha256").hexdigest()
            if found != expected:
                raise SystemExit(f"{pair} is not the expected file: {found}")
            raw = Path(temporary) / "raw"
            zipfile.ZipFile(archive).extractall(raw)
            OpusMTConverter(str(raw)).convert(str(target), quantization="int8", force=True)
            for file in ("LICENSE", "source.spm", "target.spm"):  # copied last: marks the folder complete
                shutil.copy(raw / file, target / file)
        print("ready", pair)


if __name__ == "__main__":
    main()
