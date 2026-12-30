# Phase 0 feasibility report

Date: 2026-12-30. Host: Linux arm64 (2× Neoverse-N1 cores, 11 GB RAM), Blood 0.0.26,
Clang 18.1.3, single-thread inference unless noted.

The design makes Phase 0 a go/no-go gate for a pure-Blood ONNX runtime. This report
records what was actually measured on the PaddleOCR models, including where the gate
was not met.

## Models tested

| Role | File | Size | Source | Licence |
| --- | --- | ---: | --- | --- |
| Detection (PP-OCRv5 mobile) | `det.onnx` | 4.6 MB | RapidOCR mirror of PaddleOCR | Apache-2.0 |
| English recognition | `en.onnx` | 7.6 MB | RapidOCR mirror of PaddleOCR | Apache-2.0 |
| Tamil recognition | `ta.onnx` | 7.6 MB | RapidOCR mirror of PaddleOCR | Apache-2.0 |
| Table structure (SLANet) | `slanet.onnx` | 7.5 MB | `PaddlePaddle/SLANet_onnx` | Apache-2.0 |

Outputs were compared against ONNX Runtime 1.32.0 (CPU, one thread) on the same
deterministic float32 input tensors.

## Runtime candidates

### onnxrt-blood 0.2.0 (commit `617656452e2e`)

| Model | Result | ONNX Runtime parity (max abs) | Time | ONNX Runtime time |
| --- | --- | ---: | ---: | ---: |
| Detection `[1,3,640,640]` | Runs | `1.30e-07` | 4.60 s | 0.261 s |
| English rec `[1,3,48,320]` | Runs | `1.61e-06` | 0.88 s | 0.056 s |
| Tamil rec `[1,3,48,320]` | Runs | `1.67e-06` | 0.88 s | 0.062 s |
| SLANet table structure | Fails | — | — | — |

Numerical parity is excellent. Speed is not: roughly 16–18× slower than ONNX Runtime
per model on this host.

SLANet fails inside the runtime's `Loop` operator. A local patch in
`vendor/onnxrt/src/control.blood` makes scalar loop iteration/condition tensors match
the rank expected by the body graph; that gets past `loop.iter.0` but the model then
fails at `p2o.pd_op.full.29.0` (`expects shape [-1,8], got []`). The PaddlePaddle
SLANet and SLANet-1M ONNX exports both hit this. SLANeXt wired ONNX exists but is
351 MB and was not adopted for a 10 MB-class model pack.

### bonnx 0.1.0

| Model | Result | Time |
| --- | --- | ---: |
| English rec `[1,3,48,320]` | Runs | 8.96 s |
| Tamil rec `[1,3,48,320]` | Runs | 8.91 s |
| SLANet table structure | Fails (`bonnx_engine.Error`) | — |

bonnx was ~10× slower than onnxrt-blood on the same recognition input and could not run
SLANet either.

### Other candidates

- `blood-onnx` was ruled out in the design: 1D convolution only.
- `streamblood`/`bloodstream` is a video application, not a general ONNX runtime.
- `onnx.blood` wraps native Microsoft ONNX Runtime and violates the pure-Blood goal.

## Decision

1. **Chosen runtime: onnxrt-blood**, behind `hemoglyph.infer` only. It is fast enough to
   use interactively for a page, matches ONNX Runtime numerically to `1e-6`, and is
   pure Blood with no C inference library at runtime.
2. **Phase 0 speed gate: FAILED.** The gate asked for ≤ 1.5× the fastest runtime. The
   pure-Blood runtime is ~16–18× slower per model and ~24× slower page-for-page than
   ONNX Runtime 1.32.0 on this host. Per the design's fallback clause, the production
   speed path is to optimise the chosen runtime's convolutions and/or implement the same
   pipeline in Rust or C++ on ncnn; the interface in `src/infer.blood` is the seam for
   that swap.
3. **SLANet gate: FAILED.** The structure model cannot execute in onnxrt-blood. Ruled
   tables are read geometrically from rulings, which is the design's first choice for
   ruled tables anyway. Borderless tables return their text with a warning and no table,
   so no data is lost.
4. **Tamil quality gate: PASSED on synthetic pages.** The Tamil model read all English
   and Tamil lines correctly on `testdata/page.png` (CER 0.0000, WER 0.0000). Real-document
   accuracy still needs the 200-page test set from the design; synthetic fixtures are not
   a substitute for that set.

## Page, size and browser results

- Binary without models (`hemoglyph`): **2.6 MB** on Linux arm64 (target ≤ 10 MB).
- WebAssembly module: **2.6 MB**; self-contained HTML app with embedded wasm: **3.5 MB**.
- Browser model bundle (manifest + det + en + ta + dictionaries): **20.6 MB** `.hgm`;
  the browser app loads it from a file picker, so no model bytes are embedded in the HTML.
- Full on-disk model pack with SLANet: 27 MB.
- Synthetic page (`page.png`, 1400×900, 6 lines, both languages): **26.0 s** total
  (detect 6.99 s, recognise 19.0 s). English-only: **19.9 s** (detect 6.65 s,
  recognise 13.2 s). Table fixture (`table.png`, 1000×520): **11.1 s**.
- Ruled table fixture: all 3×4 cells incl. Tamil read exactly; HTML/CSV grid matched.
- Peak RSS on the page fixture: ~176 MB.
- Repeatability: same input produces identical text and JSON ordering on one build.

The performance numbers are the main open gap against the design's quality targets.
