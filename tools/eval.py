#!/usr/bin/env python3
"""Evaluate the CLI on the bundled synthetic fixtures (offline smoke test)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "hemoglyph"

EXPECTED_PAGE = [
    "Hemoglyph OCR Benchmark 2026",
    "The quick brown fox jumps over the lazy dog.",
    "Printed text should be recognised accurately.",
    "தமிழ் எழுத்து அறிதல் சோதனை",
    "இது ஒரு எளிய தமிழ் வரி.",
    "கொடுக்கப்பட்ட படத்திலிருந்து உரை.",
]


def lev(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def rate(ref: str, hyp: str, unit: str) -> float:
    r = ref.split() if unit == "word" else list(ref)
    h = hyp.split() if unit == "word" else list(hyp)
    return lev(r, h) / max(1, len(r))


def main():
    if not BIN.exists():
        print("build first: blood build hemoglyph.main -o hemoglyph", file=sys.stderr)
        return 2
    ok = True
    # Page text: CER/WER over the whole page.
    out = subprocess.run(
        [str(BIN), "read", str(ROOT / "testdata/page.png"), "--lang", "ta,en", "--tables", "off", "--format", "text", "--quiet"],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        print("page read failed:", out.stderr)
        return 1
    hyp = " ".join(out.stdout.split())
    ref = " ".join(EXPECTED_PAGE)
    cer = rate(ref, hyp, "char")
    wer = rate(ref, hyp, "word")
    print(f"page.png  CER={cer:.4f}  WER={wer:.4f}")
    if cer > 0.01 or wer > 0.01:
        ok = False
        print("  got:", hyp)

    # Table CSV includes English and Tamil cells.
    out = subprocess.run(
        [str(BIN), "read", str(ROOT / "testdata/table.png"), "--lang", "ta,en", "--tables", "auto", "--format", "csv", "--quiet"],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        print("table read failed:", out.stderr)
        return 1
    csv = out.stdout
    print("table.png CSV:")
    print("\n".join("  " + line for line in csv.strip().splitlines()))
    for needle in ["Name,Tamil,Score", "Kumar,குமார்,91", "Meena,மீனா,87", "Total,,178"]:
        if needle not in csv:
            print("  missing:", needle)
            ok = False

    # JSON timings on a clean single-language run.
    out = subprocess.run(
        [str(BIN), "read", str(ROOT / "testdata/page.png"), "--lang", "en", "--tables", "off", "--format", "json", "--quiet"],
        capture_output=True, text=True,
    )
    if out.returncode == 0:
        d = json.loads(out.stdout)
        total = sum(t["ms"] for t in d["timings"])
        print("page.png (--lang en) stages:", ", ".join(f"{t['stage']}={t['ms']:.0f}ms" for t in d["timings"]), f"total={total/1000:.2f}s")

    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
