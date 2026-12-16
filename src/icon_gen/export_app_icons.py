"""Make web/assets sources (capacitor-assets) and web/static PNG icons from data/gen/icons/chosen.png."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

root = Path(sys.argv[1])
src = Image.open(root / "data/gen/icons/chosen.png").convert("RGB")
a = np.asarray(src).astype(float)
BG = np.median(np.concatenate([a[:20, :20].reshape(-1, 3), a[-20:, -20:].reshape(-1, 3)]), axis=0)
bg_hex = "#%02X%02X%02X" % tuple(int(round(v)) for v in BG)
print("background", bg_hex)

# Brain on transparency: unmix every pixel from the flat background.
d = np.abs(a - BG).max(axis=2)
alpha = np.clip(d / 24.0, 0, 1)
safe = np.where(alpha > 0, alpha, 1)[..., None]
rgb = np.clip((a - (1 - alpha[..., None]) * BG) / safe, 0, 255)
brain = Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA")
ys, xs = np.where(alpha > 0.02)
brain = brain.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
bg_rgb = tuple(int(round(v)) for v in BG)


def centered(size, height_frac, background):
    canvas = Image.new("RGBA", (size, size), background)
    h = round(size * height_frac)
    w = round(brain.width * h / brain.height)
    b = brain.resize((w, h), Image.LANCZOS)
    canvas.alpha_composite(b, ((size - w) // 2, (size - h) // 2))
    return canvas


def rounded(img, radius_frac):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), round(img.width * radius_frac), fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


assets = root / "web/assets"
static = root / "web/static"
full = src.convert("RGBA")  # brain ≈ 71 % of the tile

# Launcher icon: the brain ≈ 80 % of the tile (≈ 30 % less margin than chosen.png), scaled about its own centre.
ICON_SCALE = 1.127
BRAIN_CENTER = (511.5, 503.5)  # of the brain's box in chosen.png
big = src.resize((round(1024 * ICON_SCALE),) * 2, Image.LANCZOS)
cx, cy = (round(c * ICON_SCALE) - 512 for c in BRAIN_CENTER)
big.crop((cx, cy, cx + 1024, cy + 1024)).convert("RGBA").save(assets / "icon-only.png")
Image.new("RGBA", (1024, 1024), bg_rgb + (255,)).save(assets / "icon-background.png")
# Adaptive-icon foreground: the brain inside the 66/108 safe circle, ≈ 30 % less margin to the 72/108 visible edge.
centered(1024, 0.616, (0, 0, 0, 0)).save(assets / "icon-foreground.png")

tile = rounded(full.resize((560, 560), Image.LANCZOS), 0.225)
for name, color in (("splash.png", (255, 255, 255, 255)), ("splash-dark.png", (0, 0, 0, 255))):
    s = Image.new("RGBA", (2732, 2732), color)
    s.alpha_composite(tile, ((2732 - 560) // 2, (2732 - 560) // 2))
    s.save(assets / name)

for size in (192, 512):
    full.resize((size, size), Image.LANCZOS).save(static / f"icon-{size}.png")
centered(512, 0.62, bg_rgb + (255,)).save(static / "icon-maskable-512.png")
full.convert("RGB").resize((180, 180), Image.LANCZOS).save(static / "apple-touch-icon.png")
# Favicon: tighter crop so the brain reads at 16–32 px.
rounded(centered(256, 0.86, bg_rgb + (255,)), 0.2).resize((64, 64), Image.LANCZOS).save(static / "favicon.png")
