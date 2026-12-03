"""Numbered contact sheet of a generated icon set, with the rounded app-icon mask.

Usage:
    uv run --no-project --with pillow python src/icon_gen/contact.py brainflag
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

ICONS = Path(__file__).resolve().parents[2] / "data" / "gen" / "icons"


def main() -> None:
    folder = ICONS / sys.argv[1]
    pngs = sorted(p for p in folder.glob("[0-9][0-9].png"))
    cols, size, pad = 5, 300, 20
    rows = (len(pngs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (size + pad) + pad, rows * (size + pad) + pad), "white")
    draw = ImageDraw.Draw(sheet)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size, size), 66, fill=255)
    for i, png in enumerate(pngs):
        tile = Image.open(png).convert("RGB").resize((size, size))
        x, y = pad + (i % cols) * (size + pad), pad + (i // cols) * (size + pad)
        sheet.paste(tile, (x, y), mask)
        draw.rectangle((x + 4, y + 4, x + 40, y + 34), fill="black")
        draw.text((x + 10, y + 10), png.stem.lstrip("0"), fill="white", font_size=22)
    sheet.save(folder / "contact.png")
    print(folder / "contact.png")


if __name__ == "__main__":
    main()
