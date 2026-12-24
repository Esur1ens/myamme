"""Downloads the reading models into the app and checks they are the expected files."""

import hashlib
import urllib.request
from pathlib import Path

BASE = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/"
FOLDER = Path(__file__).parent / "app/src/main/assets/models"
MODELS = {
    "PP-OCRv6/det/PP-OCRv6_det_small.onnx": "090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f",
    "PP-OCRv6/rec/PP-OCRv6_rec_small.onnx": "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884",
    "PP-OCRv5/rec/korean_PP-OCRv5_rec_mobile.onnx": "cd6e2ea50f6943ca7271eb8c56a877a5a90720b7047fe9c41a2e541a25773c9b",
    "PP-OCRv5/rec/cyrillic_PP-OCRv5_rec_mobile.onnx": "90f761b4bfcce0c8c561c0cb5c887b0971d3ec01c32164bdf7374a35b0982711",
    "PP-OCRv5/rec/arabic_PP-OCRv5_rec_mobile.onnx": "c1192e632d0baa9146ae5b756a0e635e3dc63c1733737ebfd1629e87144e9295",
    "PP-OCRv5/rec/th_PP-OCRv5_rec_mobile.onnx": "de541dd83161c241ff426f7ecfd602a0ba77d686cf3ab9a6c255ea82fd08006e",
    "PP-OCRv5/rec/el_PP-OCRv5_rec_mobile.onnx": "b4368bccd557123c702b7549fee6cd1e94b581337d1c9b65310f109131542b7f",
    "PP-OCRv5/rec/devanagari_PP-OCRv5_rec_mobile.onnx": "d6f0a906580e3fa6b324a318718f1f31f268b6ea8ef985f91c2012a37f52c91e",
    "PP-OCRv5/rec/ta_PP-OCRv5_rec_mobile.onnx": "a42448808b7dea87597336f12438935f40353f1949e8360acd9e06b4da21bfe1",
    "PP-OCRv5/rec/te_PP-OCRv5_rec_mobile.onnx": "a3690451b50028a09a3316a1274f7c05728151ea3f8fd392696397a7fefcbd92",
}

FOLDER.mkdir(parents=True, exist_ok=True)
for path, expected in MODELS.items():
    target = FOLDER / path.split("/")[-1]
    if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
        data = urllib.request.urlopen(BASE + path, timeout=120).read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise SystemExit(f"{target.name} is not the expected file")
        target.write_bytes(data)
    print("ready", target.name)
