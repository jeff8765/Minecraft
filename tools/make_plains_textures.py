"""Draws starter 16x16 textures for the End Plains: End Grass and its little plants.
These are just a starting point -- repaint any of them in Blockbench!
Usage: python tools/make_plains_textures.py EndAddon [--preview some_folder]
(--preview also saves one big picture of all of them side by side, to look at without the game.)
"""
import random
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1])
out = root / "resource_pack/textures/blocks"
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(1115)  # same picture every time we run this

# End Grass is blue-violet (End Moss is teal, Voidwood bark is pink-purple, so it stands apart).
GRASS = [(112, 88, 190), (126, 100, 204), (98, 76, 172), (140, 116, 216)]
GRASS_DARK = (78, 58, 146)       # shadows between the blades
GRASS_LIGHT = (176, 156, 238)    # blade tips catching the light
TEAL = (84, 220, 198)            # tiny glowing flecks, like the Voidwood leaves
TEAL_LIGHT = (190, 255, 240)
CLEAR = (0, 0, 0, 0)
made = {}


def save(img, name):
    img.save(out / f"{name}.png")
    made[name] = img


def px(img, x, y, color):
    if 0 <= x < 16 and 0 <= y < 16:
        img.putpixel((x, y), (*color, 255))


# --- End Grass top: short violet blades with a few teal sparkles ---
img = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        r = rng.random()
        c = rng.choice(GRASS)
        if r < 0.10:
            c = GRASS_DARK
        elif r < 0.20:
            c = GRASS_LIGHT
        px(img, x, y, c)
for x, y in ((2, 3), (11, 1), (6, 9), (13, 12), (4, 14)):
    px(img, x, y, TEAL)
save(img, "end_grass_top")

# --- End Grass side: End stone with grass hanging over the top edge ---
# (uses the End stone picture the moss block already has, so the two match)
img = Image.open(out / "end_stone.png").convert("RGBA")
for x in range(16):
    drip = rng.choice([2, 2, 3, 3, 4])
    for y in range(drip):
        px(img, x, y, rng.choice(GRASS))
    px(img, x, 0, GRASS_LIGHT if rng.random() < 0.4 else rng.choice(GRASS))
    px(img, x, drip, GRASS_DARK)  # a dark fringe so the grass edge is easy to see
save(img, "end_grass_side")


def blades(img, spec, tip):
    """Draws grass blades. spec = list of (x at the bottom, height, lean): lean -1 left, 0 straight, 1 right."""
    for x0, h, lean in spec:
        for i in range(h):
            x = x0 + (lean if i >= h * 0.55 else 0) + (lean if i >= h - 1 and h > 6 else 0)
            y = 15 - i
            c = GRASS_DARK if i < 2 else rng.choice(GRASS)
            if i >= h - 2:
                c = tip if i == h - 1 else GRASS_LIGHT
            px(img, x, y, c)


# --- End Grass Tuft: a short clump of blades (drawn on a cross, like normal grass) ---
img = Image.new("RGBA", (16, 16), CLEAR)
blades(img, [(3, 5, -1), (5, 8, 0), (7, 6, 1), (8, 9, 0), (10, 7, -1), (12, 5, 1), (6, 4, -1), (11, 4, 0)], GRASS_LIGHT)
save(img, "end_grass_tuft")

# --- Tall End Grass: long blades with glowing teal tips ---
img = Image.new("RGBA", (16, 16), CLEAR)
blades(img, [(2, 9, -1), (4, 13, 0), (6, 11, 1), (8, 15, 0), (9, 10, -1), (11, 14, 1), (13, 9, 0), (5, 6, -1), (12, 6, 1)], TEAL)
save(img, "tall_end_grass")

# --- Starbloom: a little teal star flower on a violet stem ---
img = Image.new("RGBA", (16, 16), CLEAR)
for y in range(8, 16):                       # stem
    px(img, 8 if y > 10 else 7, y, GRASS_DARK if y > 13 else GRASS[2])
for x, y in ((6, 12), (5, 11), (9, 13), (10, 12), (11, 12)):   # two small leaves
    px(img, x, y, rng.choice(GRASS))
STAR = [
    "...t...",
    "...T...",
    ".t.T.t.",
    "tTTWTTt",
    ".t.T.t.",
    "...T...",
    "...t...",
]
cols = {"t": (40, 170, 160), "T": TEAL, "W": TEAL_LIGHT}
for dy, row in enumerate(STAR):
    for dx, ch in enumerate(row):
        if ch in cols:
            px(img, 4 + dx, 1 + dy, cols[ch])
save(img, "starbloom")

print("plains textures done")

if "--preview" in sys.argv:
    folder = Path(sys.argv[sys.argv.index("--preview") + 1])
    folder.mkdir(parents=True, exist_ok=True)
    names = ["end_grass_top", "end_grass_side", "end_grass_tuft", "tall_end_grass", "starbloom"]
    scale = 12
    sheet = Image.new("RGBA", ((16 * scale + 8) * (len(names) + 1), 16 * scale + 8), (40, 30, 60, 255))
    moss = Image.open(out / "end_moss_top.png").convert("RGBA")   # the moss, to compare colors
    for i, pic in enumerate([made[n] for n in names] + [moss]):
        big = pic.resize((16 * scale, 16 * scale), Image.NEAREST)
        sheet.paste(big, (4 + i * (16 * scale + 8), 4), big)
    sheet.save(folder / "plains_textures_preview.png")
    print("preview:", folder / "plains_textures_preview.png")
