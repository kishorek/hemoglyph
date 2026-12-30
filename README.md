# Hemoglyph

A Blood OCR library and command-line tool that turns page images into text and
tables in English and Tamil. It runs PaddleOCR's PP-OCRv5 mobile models on a
pure-Blood ONNX runtime (`onnxrt-blood`), with everything around the models
implemented in Blood. A WebAssembly build and single-file browser app are included.

**Browser app:** https://kishorek.github.io/hemoglyph/

## Status at a glance

- **Works end to end**: PNG/JPEG decode, skew correction, PP-OCRv5 text detection,
  Tamil/English recognition with script fallback, ruled-table extraction, multicolumn
  reading order, plain text / Markdown / HTML / CSV / JSON output, CLI, tests,
  WebAssembly build.
- **Bundled fixtures**: text CER 0.0000 / WER 0.0000 on `testdata/page.png`; all cells
  (including Tamil) read on `testdata/table.png`.
- **Phase 0 gate**: outputs match ONNX Runtime to `1e-6`, but the pure-Blood runtime is
  ~16–18× slower per model and SLANet's table-structure model fails in it. See
  [PHASE0.md](PHASE0.md). The runtime sits behind `src/infer.blood` so it can be
  replaced or tuned without touching the OCR pipeline.

## Requirements

- Blood 0.0.26 (`~/.blood/bin` on `PATH`)
- Clang 16+ (tested with Clang 18 on Linux arm64)
- For the WebAssembly build: `wasm-ld` (see below)

Runtime inference needs no Python, no C inference library, and no network.

## Build and test

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood test                         # 67 unit tests
blood check
blood lint
blood build hemoglyph.main -o hemoglyph
./hemoglyph --version
```

Evaluate the CLI on the bundled fixtures (needs the models in `models/`):

```sh
./hemoglyph models models         # verify all four model checksums
python3 tools/eval.py             # CER/WER + table output check
python3 tools/bench.py            # stage timings
```

## Usage

```sh
# Read a page as Markdown (default) to stdout
./hemoglyph read page.png

# Tamil + English, ruled tables auto-detected, HTML output
./hemoglyph read page.png --lang ta,en --tables auto --format html -o page.html

# English only, JSON with boxes and timings
./hemoglyph read page.png --lang en --format json -o page.json

# Verify a model pack
./hemoglyph models models
```

`read` options:

| Option | Meaning |
|---|---|
| `-o, --output PATH` | write output to a file instead of stdout |
| `--lang LIST` | `en`, `ta`, or `ta,en` (default `ta,en`) |
| `--tables MODE` | `auto` (default), `on`, or `off` |
| `--format FORMAT` | `markdown` (default), `text`, `html`, `csv`, `json` |
| `--models DIR` | model pack folder (default `models`) |
| `--no-deskew` | skip skew estimation/rotation |
| `--min-confidence N` | drop lines below `N` (default 0.5) |
| `--threads N` | reserved; the current build runs one CPU thread |
| `--quiet` | suppress the summary printed to stderr when writing a file |

CSV exports tables as dense grids (merged cells repeat with blanks); pages without
tables produce empty CSV. HTML preserves `rowspan`/`colspan` and escapes cell text;
CSV prefixes formula-leading cells with `'`.

## Model pack

`models/` is a model pack folder. `models/manifest.json` records model version,
licence, source, BLAKE3 checksum, input size and normalisation values, so no
model-specific constants live in code. Character dictionaries are stored as one
character per line (`en.chars.txt`, `ta.chars.txt`); the CTC blank and trailing space
are added at decode time.

Rebuild or re-fetch the pack with the development tools:

```sh
python3 tools/fetch_models.py     # downloads PP-OCRv5 mobile det/en/ta + SLANet, writes manifest.json
python3 tools/pack_models.py      # packs the browser bundle models/hemoglyph-ppocrv5-mobile.hgm
python3 tools/make_fixtures.py    # recreates testdata/page.png and testdata/table.png
python3 tools/record_reference.py # dev only: ONNX Runtime reference stats -> testdata/reference/phase0.json
```

The checksum of every loaded model is verified before the session is created.
Model files: 4.6 MB detection + 7.6 MB English + 7.6 MB Tamil + 7.5 MB SLANet
(27 MB total); the browser bundle omits SLANet (20.6 MB).

## Repository layout

Each design stage is a pure function in its own file under `src/`; only
`src/cli.blood`, `src/main.blood` and the model-loader functions in
`src/infer.blood` touch the filesystem.

| File | Design module | Main work |
|---|---|---|
| `src/core.blood` | `hemoglyph.core` | shared types, geometry, options, typed errors |
| `src/image.blood` | `hemoglyph.image` | decode, deskew, resize, perspective crop, model preprocessing |
| `src/infer.blood` | `hemoglyph.infer` | runtime interface, model pack manifest/checksums, char lists |
| `src/detect.blood` | `hemoglyph.detect` | DB text detection postprocess, connected components, unclip |
| `src/recognize.blood` | `hemoglyph.recognize` | width-bucketed batching, CTC decode, Tamil-first script fallback |
| `src/text.blood` | `hemoglyph.text` | Tamil NFC composition, validity flags, script classification |
| `src/table.blood` | `hemoglyph.table` | ruled-table grid, merged cells, validation and text assignment |
| `src/layout.blood` | `hemoglyph.layout` | same-row merge, columns/headings, paragraphs, reading order |
| `src/output.blood` | `hemoglyph.output` | text, Markdown, HTML, CSV, JSON |
| `src/pipeline.blood` | `hemoglyph.pipeline` | `open`/`open_bytes`/`read`, stage timings, warnings |
| `src/cli.blood`, `src/main.blood` | `hemoglyph.cli` | argument parsing, file I/O, exit codes |
| `src/wasm_api.blood`, `web/`, `webpack.blood` | `hemoglyph.wasm` | C ABI, browser bundle parser, single-file HTML app |
| `vendor/onnxrt/` | runtime dep | pinned pure-Blood ONNX runtime (see notices) |

**Decision:** the design proposes one Blood package per stage. Blood's package
boundary adds manifest/capability wiring for every stage, while the same guarantees
(pure functions, no host access in core, tests per stage) are enforced here with one
package and one file per stage. If the library is published for reuse, the files can
be lifted into packages with the same names without API changes.

## API sketch

```blood
let pack = load_pack("models")?
let engine = open(move pack, Options { lang: .Both, tables: .Auto })?
let page = read(engine, image_bytes)?
let md = to_markdown(page)
```

`Page` contains `width`, `height`, `blocks` (`Paragraph([Line])` or `Table(Table)`),
`warnings`, and per-stage `timings`. `Line` and `Cell` carry `Quad` boxes and
confidence; `Cell` carries `row`, `col`, `row_span`, `col_span`. Errors are typed as
`OcrError` (`BadImage`, `ImageTooLarge`, `ModelMissing`, `ModelInvalid`, `Inference`,
`Cancelled`). A bad line or table adds a warning; only a bad image or model fails the
page.

The runtime interface is deliberately small: `load(bytes) -> Session`,
`run(session, tensor) -> Tensor`, `run_all(...) -> [NamedTensor]`, `close(session)`.
`open_bytes` exists so the WebAssembly build can load verified models from memory with
no filesystem.

## Tamil and mixed-script handling

- Output is NFC for Tamil: `ெ + ா → ொ`, `ே + ா → ோ`, `ெ + ௗ → ௌ`.
- Character lists are checked for logical order (pre-base signs like `ெ` follow their
  consonant in the dictionary). A vowel sign or pulli without a consonant is flagged in
  `warnings`, never silently deleted.
- The Tamil model reads each line first. The English model runs when confidence is below
  0.75, or for Latin-looking/English-classified text when confidence is below 0.95; a
  high-confidence Latin line keeps the Tamil model's reading and skips the extra run.
  When both run, the stronger reading wins with a preference for English on Latin text.
  If only one language is enabled, only that model runs.
- Look-alikes (`ா`/`ர`, `௧`/`க`, `ௌ`/`ெள`) are kept distinct; tests cover them.
- The only context correction is a standalone `ா` token → `ர`. No dictionaries ship
  enabled, so names, places and numbers are not rewritten.
- Mixed lines are handled by per-line model choice; splitting a single line at wide gaps
  and re-reading each part is not implemented yet (known limitation).

## Tables

1. **Find:** Otsu binarisation, long dark-run extraction for horizontal and vertical
   rulings, connected components of intersecting rulings.
2. **Structure:** unique x/y coordinates form the grid; internal edges without a ruling
   merge adjacent cells into `colspan`/`rowspan`; every component must be a solid
   rectangle and every grid position covered exactly once.
3. **Match:** lines are assigned to the cell with the largest overlap; a line crossing
   several cells goes to its largest-overlap cell (full edge-splitting re-read is not
   implemented).
4. **Check:** an invalid grid or a table with no matched text is dropped with a warning
   and all lines are returned as text.
5. **Export:** HTML/JSON keep spans; Markdown/CSV repeat the grid with blanks.

Borderless tables need the SLANet structure model, which does not execute in the
Phase 0 runtime; `--tables auto/on` returns the text with a warning when no ruled table
is found.

## WebAssembly and browser app

`web/hemoglyph.html` is a self-contained page: the WebAssembly module is embedded
base64 (3.5 MB total). On GitHub Pages, **Load bundled model** downloads the 20.6 MB
`.hgm` pack once and runs it in the tab; locally you can instead pick a `.hgm` file
from the file picker. Nothing is uploaded and all inference stays on the device.

Rebuild after changing code:

```sh
export PATH="$HOME/.blood/bin:$PATH"
export BLOOD_WASM_LD="$(rustc --print sysroot)/lib/rustlib/$(rustc -vV | awk '/host:/{print $2}')/bin/gcc-ld/wasm-ld"
blood build hemoglyph.hg_root --target wasm32-unknown-unknown --emit cdylib -o web/hemoglyph.wasm
python3 tools/pack_models.py
blood run hemoglyph.webpack.main -- web/hemoglyph.wasm web/app.html web/hemoglyph.html
```

`web/hemoglyph.wasm` exports `hg_read(pack, image, opts, out) -> need`,
`hg_version`, `hg_root` and Blood's `blood_alloc`/`blood_free`/`memory`. It was smoke
tested under Node with the bundled page image and model bundle (Markdown output
matched the native CLI). `web/app.html` is the editable template with the
`__HEMOGLYPH_WASM_BASE64__` marker.

## Limitations and open items

- **Phase 0 speed gate failed**; see [PHASE0.md](PHASE0.md). Production speed needs
  runtime tuning or the Rust/C++ ncnn fallback described in the design.
- **Borderless tables** and **SLANet** do not run in onnxrt-blood.
- **Real-document evaluation** needs the design's 200-page test set; only synthetic
  fixtures are included. No 200-page corpus may be used for training.
- **Orientation:** small skew (about ±5°) is estimated and corrected; 90°/180°/270°
  page rotation and EXIF orientation are not detected.
- **Mixed-line splitting** inside one line is not implemented.
- **Threads:** `--threads` is accepted but the current runtime path is serial.
- **Vendored runtime licence:** onnxrt-blood has no upstream licence file; see
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) before redistributing.

## Testing levels

| Level | Where |
|---|---|
| Function | `src/*_tests.blood`: geometry, NFC, validity, CTC, preprocessing, layout, grid merging, output escaping, CLI parsing, manifest/checksum, wasm framing |
| Model parity | Phase 0: det/en/ta outputs vs ONNX Runtime within `1.7e-6`; recorded in `PHASE0.md` |
| Stage/page | `tools/eval.py` on fixtures: CER 0.0000, WER 0.0000, table CSV exact |
| Hostile input | invalid image bytes, oversized pixel budget, malformed model bytes, truncated bundle, bad checksums, formula CSV cells |
| Speed/size | `tools/bench.py`; binary 2.6 MB, wasm 2.6 MB, page timings in `PHASE0.md` |

## Licence

The Hemoglyph source code and documentation are MIT licensed; see [`LICENSE`](LICENSE).
Third-party models, Blood packages, and the unresolved onnxrt-blood licence are listed
in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). The MIT licence does not cover
third-party model weights or `vendor/onnxrt`; clarify the upstream onnxrt-blood licence
before redistributing binaries.
