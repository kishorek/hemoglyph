#!/usr/bin/env python3
"""Pack the browser model bundle (.hgm) from models/.

Layout: magic b"HGM1", then six parts in fixed order, each as
little-endian u64 length followed by bytes:
manifest.json, det.onnx, en.onnx, ta.onnx, en.chars.txt, ta.chars.txt.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
PARTS = ["manifest.json", "det.onnx", "en.onnx", "ta.onnx", "en.chars.txt", "ta.chars.txt"]


def main():
    out = MODELS / "hemoglyph-ppocrv5-mobile.hgm"
    with open(out, "wb") as f:
        f.write(b"HGM1")
        for name in PARTS:
            data = (MODELS / name).read_bytes()
            f.write(struct.pack("<Q", len(data)))
            f.write(data)
    print(f"wrote {out.name} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    sys.exit(main())
