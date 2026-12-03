"""Generate app-icon concepts for Activate English with the OpenAI Images API.

Usage:
    uv run --no-project python src/icon_gen/generate.py brainflag        # whole set
    uv run --no-project python src/icon_gen/generate.py brainflag 3 7    # concepts 3 and 7

Reads OPENAI_API_KEY from the environment or the repo's .env.
Writes PNGs and gallery.html to data/gen/icons/<set>/.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ICONS = ROOT / "data" / "gen" / "icons"
OUT = ICONS
MODEL = os.environ.get("ICON_MODEL", "gpt-image-2.6-flare")

STYLE = (
    "Mobile app icon for 'Activate English', an open-source app that teaches English "
    "words with spaced repetition and then moves them into active vocabulary through "
    "fill-in-the-blank sentences. Modern, light, minimal flat vector style, generous "
    "white space, one simple bold symbol centered, soft subtle gradient, at most two or "
    "three harmonious colors, crisp geometric shapes, no text, no letters unless "
    "described, no words, no watermark, no mockup, no device frame. Full-bleed square "
    "artwork filling the whole canvas (the OS applies the rounded mask), readable at "
    "small sizes."
)

V1: list[tuple[str, str]] = [
    ("Cloze gap", "A horizontal line of three short rounded bars like words in a sentence; "
     "the middle bar is an empty dashed slot with a bright glowing piece sliding into it. "
     "Light sky-blue background, deep blue bars, warm yellow piece."),
    ("Rising intervals", "Five dots on a gentle upward arc with growing gaps between them, "
     "suggesting spaced repetition intervals, the last dot larger and glowing. "
     "Pale mint background, teal dots, the last dot coral."),
    ("Flip card spark", "Two overlapping rounded flashcards slightly rotated, the front one "
     "with a small four-point spark in its corner. White and soft lavender on a "
     "violet-to-indigo gradient background."),
    ("Power-on A", "A bold geometric capital letter A whose crossbar is a power-on toggle "
     "switch in the on position. White A on a vivid blue-to-cyan gradient background, "
     "toggle knob lime green."),
    ("Memory rings", "Concentric thin rings expanding outward from a solid center dot, "
     "the rings spaced progressively further apart. Navy center, rings fading from "
     "indigo to light periwinkle on an off-white background."),
    ("Speech gap", "A rounded speech bubble containing a short line, a blank underline gap, "
     "and a short line; a blinking text cursor sits in the gap. White bubble on a "
     "warm orange-to-pink gradient background, cursor dark plum."),
    ("Sprout card", "A small green sprout with two leaves growing out of the top edge of a "
     "single rounded flashcard. Cream card, fresh green sprout, soft sage background."),
    ("Puzzle word", "A single puzzle piece clicking into a gap in a horizontal rounded "
     "strip, with a small motion line. Strip in slate blue, piece in sunny yellow, "
     "background very light grey-blue."),
    ("Spark bolt", "A minimal lightning bolt formed from two stacked rounded rectangles "
     "like word cards, offset into a zigzag, symbolizing activating words. "
     "Electric yellow bolt on a deep indigo background with a faint radial glow."),
    ("Staircase star", "Three ascending rounded steps with increasing step widths, a small "
     "star resting on the top step, representing growing review intervals leading to "
     "mastery. Steps in gradient from aqua to blue, star gold, white background."),
]

FLAG = ("the British Union Jack pattern (diagonal and straight crosses) in navy, red and white, "
        "simplified and flat")

BRAINFLAG: list[tuple[str, str]] = [
    ("Union Jack brain", f"A simplified brain silhouette, side view, filled with {FLAG}, "
     "clipped exactly to the brain outline. Plain off-white background."),
    ("Half and half", "A brain silhouette seen from above, split down the middle: the left "
     f"hemisphere is soft light grey, the right hemisphere is filled with {FLAG}. "
     "Very light warm background."),
    ("Cross lines brain", "A brain outline drawn with a single smooth navy line; inside it only "
     "the Union Jack crosses as thin red and white lines, lots of empty space. Light background."),
    ("Flag ribbon folds", "The brain's folds drawn as wavy ribbons in red, white and navy, "
     "like a flag rippling in the wind shaped into a brain silhouette. Pale sky background."),
    ("Brain on flag", "A clean white brain silhouette with soft shadow centered on a "
     f"full-bleed, softened and slightly desaturated background of {FLAG}."),
    ("Spark in flag brain", f"A rounded brain silhouette filled with {FLAG}, with one small "
     "glowing yellow spark at the point where the crosses meet, as if a word just lit up. "
     "Light background."),
    ("Geometric brain", "A brain built from a few flat geometric tiles (triangles and "
     "rectangles) colored navy, red and white so that together they read as a Union Jack. "
     "Very light grey background."),
    ("Navy brain red cross", "A solid navy brain silhouette with a single white-bordered red "
     "cross (St George cross) running through it. Light cream background. Extremely minimal."),
    ("Speech bubble brain", f"A speech bubble whose outline is shaped like a brain, filled "
     f"with {FLAG}. Soft light blue background."),
    ("Line icon duo", "Thin rounded line art: a brain outline in navy whose central fold "
     "curves into the diagonal of a Union Jack, red accent lines, everything else empty. "
     "White background, Apple-style minimal."),
]

HALF_BASE = (
    "A brain silhouette seen from above, split vertically down the middle into two "
    "hemispheres with a small gap. The right hemisphere is filled with a softened, PASTEL "
    "version of the British Union Jack pattern (diagonal and straight crosses), clipped to "
    "the hemisphere outline: {flag}. The left hemisphere is a solid brain shape with a few "
    "smooth white fold lines, colored {brain}. Background: {bg}. Flat, soft, calm, "
    "plenty of margin around the brain."
)

HALF: list[tuple[str, str]] = [
    (title, HALF_BASE.format(flag=flag, brain=brain, bg=bg))
    for title, flag, brain, bg in [
        ("Coral brain, dusty flag", "dusty blue instead of navy, muted rose instead of red, cream instead of white",
         "a warm saturated coral pink", "very light warm off-white"),
        ("Teal brain, powder flag", "powder blue and soft blush pink with white",
         "a fresh saturated teal", "very pale mint-white"),
        ("Indigo brain, pastel flag", "periwinkle blue and peach with white",
         "a rich medium indigo-violet", "very light lavender-white"),
        ("Sunny brain, misty flag", "misty grey-blue and soft salmon with ivory",
         "a bright warm sunflower yellow", "white"),
        ("Pink brain, sky flag", "light sky blue and pale pink with white",
         "a vivid but soft magenta-pink", "very light sky-blue tint"),
        ("Mint brain, sand flag", "slate blue and terracotta-blush with sand white",
         "a bright fresh mint green", "very light sand"),
        ("Blue brain gradient", "baby blue and pastel red with white",
         "a gradient from bright cornflower blue to azure", "white with a barely visible blue tint"),
        ("Orange brain, lilac flag", "lilac-blue and rose with white",
         "a bright apricot orange", "very light peach-white"),
    ]
]

HALF2_BASE = (
    "A brain silhouette seen from above, split vertically down the middle into two "
    "hemispheres with a small gap. The left hemisphere is a solid fresh saturated teal "
    "(#1BB5A8) brain shape with a few smooth white fold lines. The right hemisphere is "
    "filled with the British Union Jack pattern (wide diagonal and straight crosses, "
    "clearly readable), clipped to the hemisphere outline, recolored as a fresh, light, "
    "pastel palette that harmonizes with the teal: {flag}. Colors are clean and fresh, "
    "fully opaque, not washed out, not grey, not dusty. Background: {bg}. Flat, soft, calm, "
    "plenty of margin around the brain."
)

HALF2: list[tuple[str, str]] = [
    (title, HALF2_BASE.format(flag=flag, bg=bg))
    for title, flag, bg in [
        ("Sky + watermelon", "fields in clear pastel sky blue (#8EC5F0), crosses in soft "
         "watermelon pink (#FF8A9A), white borders", "very pale mint-white"),
        ("Cornflower + peach", "fields in pastel cornflower (#9DB4F5), crosses in fresh peach "
         "(#FFAD8A), cream borders (#FFF8EC)", "very pale mint-white"),
        ("Aqua + coral", "fields in light aqua blue (#7FD3F0), crosses in pastel coral "
         "(#FF7F7F), white borders", "white with a hint of mint"),
        ("Periwinkle + strawberry", "fields in periwinkle (#A5A8F5), crosses in strawberry "
         "milk pink (#FF9BB3), white borders", "very pale mint-white"),
        ("Denim + blush", "fields in light denim blue (#7FA8E0), crosses in blush rose "
         "(#F4A3B4), ivory borders (#FFFBF2)", "very light warm white"),
        ("Ice blue + tomato", "fields in icy blue (#B6DDF7), crosses in light tomato red "
         "(#FF7466), white borders", "very pale mint-white"),
        ("Lavender + apricot", "fields in soft lavender blue (#B3B9F2), crosses in apricot "
         "(#FFB48A), white borders", "very light cream"),
        ("Two blues + candy", "fields in two pastel blues alternating (#8FBFF2 and #A9D4F7), "
         "crosses in candy pink (#FF8FA8), white borders", "very pale mint-white"),
    ]
]

# Recolor sets edit a reference image instead of drawing from scratch.
HALF3_REF = "half2/08.png"
HALF3_BASE = (
    "Recolor only the Union Jack on the right hemisphere of this icon. Keep the exact same "
    "composition, brain shapes, teal left hemisphere, fold lines, flag layout and stripe "
    "positions, and background. Make the flag colors solid and more saturated, not "
    "translucent or washed out: the red crosses become {red}, the blue fields become {blue}, "
    "the thin borders stay {white}. Flat colors, no gradients, no new elements."
)

HALF3: list[tuple[str, str]] = [
    (title, HALF3_BASE.format(red=red, blue=blue, white=white))
    for title, red, blue, white in [
        ("Coral-orange + baby blue", "coral orange (#FF7A55)", "soft baby blue (#9FD3F5)", "white"),
        ("Tangerine + sky", "warm tangerine red-orange (#FF6B3D)", "gentle sky blue (#A6D8F7)", "white"),
        ("Persimmon + powder", "persimmon (#F9724A)", "powder blue (#B3DDF6)", "white"),
        ("Salmon-orange + ice", "bright salmon orange (#FF8A5C)", "light ice blue (#BCE3F8)", "white"),
        ("Vermilion + baby blue", "soft vermilion (#FF5F45)", "baby blue (#94CCF2)", "white"),
        ("Apricot-red + cloud", "apricot red (#FF8250)", "cloud blue (#AED6F5)", "cream (#FFF9EF)"),
    ]
]

CONCEPT_SETS: dict[str, list[tuple[str, str]]] = {
    "v1": V1, "brainflag": BRAINFLAG, "half": HALF, "half2": HALF2, "half3": HALF3,
}
REFERENCES: dict[str, str] = {"half3": HALF3_REF}
REF: Path | None = None
CONCEPTS = V1


def load_key() -> str:
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        return key
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "OPENAI_API_KEY":
                return value.strip().strip("'\"")
    sys.exit("OPENAI_API_KEY not found in environment or .env")


def generate(key: str, idx: int, title: str, prompt: str) -> str:
    body = json.dumps({
        "model": MODEL,
        "prompt": f"{STYLE}\n\nConcept: {prompt}",
        "size": "1024x1024",
        "quality": "medium",
        "n": 1,
    }).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as err:
        return f"{idx:02d} {title}: HTTP {err.code} {err.read().decode()[:300]}"
    b64 = data["data"][0]["b64_json"]
    (OUT / f"{idx:02d}.png").write_bytes(base64.b64decode(b64))
    return f"{idx:02d} {title}: ok"


def edit(key: str, idx: int, title: str, prompt: str) -> str:
    """Edit REF with prompt via /v1/images/edits (multipart form)."""
    assert REF is not None
    boundary = "----icongen" + os.urandom(8).hex()
    parts = []
    for name, value in (("model", MODEL), ("prompt", prompt), ("size", "1024x1024"),
                        ("quality", "medium"), ("n", "1")):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
                     f"{value}\r\n".encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="image[]"; '
                 f'filename="ref.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
                 + REF.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/edits",
        data=b"".join(parts),
        headers={"Authorization": f"Bearer {key}",
                 "Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as err:
        return f"{idx:02d} {title}: HTTP {err.code} {err.read().decode()[:300]}"
    (OUT / f"{idx:02d}.png").write_bytes(base64.b64decode(data["data"][0]["b64_json"]))
    return f"{idx:02d} {title}: ok"


def write_gallery() -> None:
    cards = []
    for idx, (title, prompt) in enumerate(CONCEPTS, 1):
        png = OUT / f"{idx:02d}.png"
        if not png.exists():
            continue
        cards.append(
            f'<figure><img src="{png.name}"><img class="small" src="{png.name}">'
            f"<figcaption><b>{idx}. {escape(title)}</b><br>{escape(prompt)}</figcaption></figure>"
        )
    (OUT / "gallery.html").write_text(
        "<!DOCTYPE html><meta charset=utf-8><title>Activate English icons</title><style>"
        "body{font:14px system-ui;background:#f4f4f6;margin:24px}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:20px}"
        "figure{margin:0;background:#fff;border-radius:16px;padding:14px}"
        "img{width:100%;border-radius:22%;display:block}"
        "img.small{width:48px;height:48px;margin:10px 0 0}"
        "figcaption{color:#555;font-size:12px;margin-top:8px}"
        "</style><h1>Activate English: icon concepts</h1><div class=grid>"
        + "".join(cards) + "</div>"
    )


def main() -> None:
    global OUT, CONCEPTS, REF
    args = sys.argv[1:]
    name = args.pop(0) if args and not args[0].isdigit() else "v1"
    CONCEPTS = CONCEPT_SETS[name]
    OUT = ICONS / name
    REF = ICONS / REFERENCES[name] if name in REFERENCES else None
    run = edit if REF else generate
    key = load_key()
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = {int(a) for a in args} or set(range(1, len(CONCEPTS) + 1))
    jobs = [(i, t, p) for i, (t, p) in enumerate(CONCEPTS, 1) if i in wanted]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for line in pool.map(lambda j: run(key, *j), jobs):
            print(line, flush=True)
    write_gallery()
    print(OUT / "gallery.html")


if __name__ == "__main__":
    main()
