# Third-party notices

## PaddleOCR PP-OCRv5 mobile and SLANet models

`models/det.onnx`, `models/en.onnx`, `models/ta.onnx` and `models/slanet.onnx` are
unmodified ONNX exports of PaddleOCR models:

- Source: PaddlePaddle / PaddleOCR (`PP-OCRv5_mobile_det`, `en_PP-OCRv5_mobile_rec`,
  `ta_PP-OCRv5_mobile_rec`, `SLANet`), fetched through the RapidOCR / Hugging Face
  mirrors listed in `tools/fetch_models.py`.
- Licence: Apache License 2.0.
- `models/en.chars.txt` and `models/ta.chars.txt` are the character dictionaries
  embedded in those ONNX files, extracted by `tools/fetch_models.py`.

## Blood and its packages

- Blood compiler and standard library: MIT, Copyright (c) 2026 Anomaly.
  <https://github.com/anomalyco/blood> (v0.0.26).
- `image` package: from the Blood repository, MIT. Used for PNG/JPEG decoding only.
- `proto`, `blas`, `regex` packages: from the Blood repository, MIT. Pulled in by the
  vendored ONNX runtime.

## onnxrt-blood (vendored under `vendor/onnxrt`)

- Source: <https://github.com/spinualexandru/onnxrt-blood> at commit
  `617656452e2e664e6a98b25ef4d8dff95c1852b1`.
- **Licence status: no licence file is present in the upstream repository as of that
  commit.** The source is vendored here to keep the build reproducible and pinned;
  clarify the licence with the author before redistributing binaries. If a licence is not
  granted, replace this folder or swap the runtime behind `src/infer.blood`.
- Local changes: `src/control.blood` adjusts `Loop` iteration/condition tensor rank to
  match the body graph input; the upstream `main.blood` and `*_tests.blood` files were
  omitted from the vendored package; `vendor/onnxrt/package.blood` is new and declares
  only the library source and the capabilities its included files need.
- onnxrt-blood's own `THIRD_PARTY_NOTICES.md` credits Microsoft ONNX Runtime (MIT) for
  behavioural reference and OpenJPEG (BSD-2-Clause) for JPEG 2000 tables. Those notices
  are preserved in the upstream repository; no Microsoft ONNX Runtime code is linked
  into Hemoglyph.

## Python development tools

`tools/fetch_models.py`, `tools/pack_models.py` and the optional benchmark scripts use
Python packages (`onnx`, `blake3`, `onnxruntime`, `numpy`, `pillow`, `opencv`) only
during development and evaluation. They are not required at runtime.
