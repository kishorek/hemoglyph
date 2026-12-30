#!/usr/bin/env python3
"""Download the PP-OCRv5 mobile model pack into models/ and write manifest.json.

Development tool only. Uses Apache-2.0 models published by PaddlePaddle / RapidOCR.
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import blake3
import onnx

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"

RAPID = "https://huggingface.co/m92/rapidocr-pp-ocrv5-mobile-onnx/resolve/main/"
SLANET = "https://huggingface.co/PaddlePaddle/SLANet_onnx/resolve/main/inference.onnx"

FILES = {
    "det.onnx": RAPID + "ch_PP-OCRv5_det_mobile.onnx",
    "en.onnx": RAPID + "en_PP-OCRv5_rec_mobile.onnx",
    "ta.onnx": RAPID + "ta_PP-OCRv5_rec_mobile.onnx",
    "slanet.onnx": SLANET,
}


def download(name: str, url: str) -> Path:
    path = MODELS / name
    if path.exists() and path.stat().st_size > 0:
        return path
    print(f"downloading {name} ...", flush=True)
    tmp = path.with_suffix(path.suffix + ".part")
    with urllib.request.urlopen(url, timeout=300) as r, open(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    tmp.replace(path)
    return path


def blake3_hex(path: Path) -> str:
    h = blake3.blake3()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_chars(model_path: Path, out_name: str) -> int:
    m = onnx.load(str(model_path))
    meta = {p.key: p.value for p in m.metadata_props}
    chars = meta.get("character", "")
    parts = [c for c in chars.split("\n") if c != ""]
    (MODELS / out_name).write_text("\n".join(parts) + "\n", encoding="utf-8")
    return len(parts)


def spec(name, chars="", **kw):
    p = MODELS / name
    base = {
        "file": name,
        "blake3": blake3_hex(p),
        "chars": chars,
        "license": "Apache-2.0",
        "input_height": 0,
        "input_width": 0,
        "mean": [0.5, 0.5, 0.5],
        "std": [0.5, 0.5, 0.5],
        "scale": 1.0 / 255.0,
        "thresh": 0.3,
        "box_thresh": 0.6,
        "unclip_ratio": 1.5,
        "limit_side_len": 960,
    }
    base.update(kw)
    return base


def main():
    MODELS.mkdir(exist_ok=True)
    for name, url in FILES.items():
        download(name, url)
    n_en = write_chars(MODELS / "en.onnx", "en.chars.txt")
    n_ta = write_chars(MODELS / "ta.onnx", "ta.chars.txt")
    manifest = {
        "name": "hemoglyph-ppocrv5-mobile",
        "version": "1",
        "license": "Apache-2.0",
        "source": "PaddlePaddle PP-OCRv5 mobile + SLANet (RapidOCR mirror)",
        "det": spec(
            "det.onnx",
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225],
            thresh=0.3,
            box_thresh=0.6,
            unclip_ratio=1.5,
            limit_side_len=960,
        ),
        "rec_en": spec("en.onnx", "en.chars.txt", input_height=48, input_width=3200),
        "rec_ta": spec("ta.onnx", "ta.chars.txt", input_height=48, input_width=3200),
        "table": spec(
            "slanet.onnx",
            input_height=488,
            input_width=488,
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225],
        ),
    }
    (MODELS / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote manifest.json (en chars: {n_en}, ta chars: {n_ta})")


if __name__ == "__main__":
    sys.exit(main())
