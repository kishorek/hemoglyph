#!/usr/bin/env python3
"""Print stage timings for the CLI on the bundled fixtures."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "hemoglyph"


def run(image, lang, tables):
    out = subprocess.run(
        [str(BIN), "read", str(ROOT / "testdata" / image), "--lang", lang,
         "--tables", tables, "--format", "json", "--quiet"],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        print(out.stderr, file=sys.stderr)
        return None
    d = json.loads(out.stdout)
    total = sum(t["ms"] for t in d["timings"]) / 1000.0
    stages = " ".join(f"{t['stage']}={t['ms']:.0f}ms" for t in d["timings"])
    print(f"{image:10} {lang:5} tables={tables:4} total={total:5.2f}s  {stages}")
    return d


def main():
    if not BIN.exists():
        print("build first: blood build hemoglyph.main -o hemoglyph", file=sys.stderr)
        return 2
    run("page.png", "en", "off")
    run("page.png", "ta", "off")
    run("page.png", "ta,en", "off")
    run("table.png", "ta,en", "auto")
    return 0


if __name__ == "__main__":
    sys.exit(main())
