#!/usr/bin/env python3
"""Create deterministic OCR test images (English, Tamil, mixed, ruled table)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "testdata"
OUT.mkdir(exist_ok=True)

LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
TAMIL = "/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf"


def page(lines, name, size=(1400, 900), gap=28):
    img = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(img)
    y = 80
    for text, font_path, pt in lines:
        f = ImageFont.truetype(font_path, pt)
        d.text((80, y), text, fill="black", font=f)
        y += pt + gap
    img.save(OUT / name)
    print("wrote", name, img.size)


def table(name="table.png"):
    img = Image.new("RGB", (1000, 520), "white")
    d = ImageDraw.Draw(img)
    xs = [80, 420, 700, 920]
    ys = [80, 180, 280, 380, 480]
    for y in ys:
        d.line([(xs[0], y), (xs[-1], y)], fill="black", width=3)
    for x in xs:
        d.line([(x, ys[0]), (x, ys[-1])], fill="black", width=3)
    f_en = ImageFont.truetype(LATIN, 34)
    f_ta = ImageFont.truetype(TAMIL, 38)
    data = [
        ["Name", "Tamil", "Score"],
        ["Kumar", "குமார்", "91"],
        ["Meena", "மீனா", "87"],
        ["Total", "", "178"],
    ]
    for r, row in enumerate(data):
        for c, text in enumerate(row):
            font = f_ta if text and "\u0b80" <= text[0] <= "\u0bff" else f_en
            d.text((xs[c] + 18, ys[r] + 24), text, fill="black", font=font)
    img.save(OUT / name)
    print("wrote", name, img.size)


if __name__ == "__main__":
    page(
        [
            ("Hemoglyph OCR Benchmark 2026", LATIN, 46),
            ("The quick brown fox jumps over the lazy dog.", LATIN, 34),
            ("Printed text should be recognised accurately.", LATIN, 34),
            ("தமிழ் எழுத்து அறிதல் சோதனை", TAMIL, 40),
            ("இது ஒரு எளிய தமிழ் வரி.", TAMIL, 38),
            ("கொடுக்கப்பட்ட படத்திலிருந்து உரை.", TAMIL, 38),
        ],
        "page.png",
    )
    table()
