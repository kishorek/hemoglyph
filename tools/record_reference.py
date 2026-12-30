#!/usr/bin/env python3
"""Record ONNX Runtime reference outputs for Phase 0 model parity checks.

Development tool only (requires onnxruntime + numpy). Writes
testdata/reference/phase0.json with deterministic input seeds, output shapes,
statistics and float32 checksums. Use `--save-npy` to also write full tensors.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
OUT = ROOT / "testdata" / "reference"

CASES = {
    "det": ("det.onnx", (1, 3, 640, 640), 1),
    "rec_en": ("en.onnx", (1, 3, 48, 320), 2),
    "rec_ta": ("ta.onnx", (1, 3, 48, 320), 3),
}


def digest(arr: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(arr, dtype=np.float32).tobytes()).hexdigest()[:16]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    save_npy = "--save-npy" in sys.argv
    report = {"onnxruntime": ort.__version__, "cases": {}}
    for name, (file, shape, seed) in CASES.items():
        so = ort.SessionOptions()
        so.intra_op_num_threads = 1
        sess = ort.InferenceSession(str(MODELS / file), so)
        inp_name = sess.get_inputs()[0].name
        x = (np.random.default_rng(seed).random(shape, dtype=np.float32) - 0.5)
        t0 = time.perf_counter()
        y = sess.run(None, {inp_name: x})[0]
        ms = (time.perf_counter() - t0) * 1000.0
        report["cases"][name] = {
            "model": file,
            "input_shape": list(shape),
            "seed": seed,
            "output_shape": list(y.shape),
            "dtype": str(y.dtype),
            "min": float(y.min()),
            "max": float(y.max()),
            "sum": float(y.sum()),
            "checksum": digest(y),
            "ort_ms_1thread": round(ms, 2),
        }
        if save_npy:
            np.save(OUT / f"{name}.npy", y)
        print(f"{name}: shape={y.shape} min={y.min():.4f} max={y.max():.4f} sum={y.sum():.2f} digest={digest(y)} {ms:.1f}ms")
    (OUT / "phase0.json").write_text(json.dumps(report, indent=2) + "\n")
    print("wrote", OUT / "phase0.json")


if __name__ == "__main__":
    sys.exit(main())
