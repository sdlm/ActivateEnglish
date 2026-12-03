"""Shrink the Android splash PNGs that capacitor-assets wrote (≈2 MB → ≈0.2 MB), in place.

The icon is an AI-generated picture: its flat areas carry ±1 noise that PNG compresses badly. Pixels close to one of
the icon's colors (or the splash background) are snapped to it, then the image goes to a 64-color palette.
Anti-aliased edges keep their in-between colors. Run from the repository root after `npx capacitor-assets generate`.
"""
from pathlib import Path

import numpy as np
from PIL import Image

RES = Path("web/android/app/src/main/res")
PALETTE = np.array(
    [
        [237, 253, 246],  # mint background
        [21, 201, 189],  # teal
        [255, 255, 255],  # white (also the light splash)
        [254, 95, 61],  # vermilion
        [127, 209, 252],  # baby blue
        [0, 0, 0],  # the dark splash
    ],
    float,
)
SNAP = 12  # max RGB distance that counts as noise


def compress(path: Path) -> tuple[int, int]:
    before = path.stat().st_size
    im = Image.open(path)
    if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 255:
        raise SystemExit(f"{path}: has transparency, not a splash")
    a = np.asarray(im.convert("RGB")).astype(float)
    d = np.linalg.norm(a[:, :, None, :] - PALETTE[None, None], axis=3)
    near = d.min(axis=2) < SNAP
    a[near] = PALETTE[d.argmin(axis=2)[near]]
    q = Image.fromarray(a.astype(np.uint8)).quantize(64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q.save(path, optimize=True)
    return before, path.stat().st_size


total_before = total_after = 0
for p in sorted(RES.glob("drawable*/splash.png")):
    b, a = compress(p)
    total_before += b
    total_after += a
print(f"splash PNGs: {total_before / 1024:.0f} KB → {total_after / 1024:.0f} KB")
