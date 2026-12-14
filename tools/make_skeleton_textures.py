"""Draws the End Skeleton skin, the End Bow icon and the Void Vine texture.
The skeleton skin is a recolor of Minecraft's own skeleton layout, so it fits
the vanilla skeleton model. Repaint any of these in Blockbench!
Usage: python tools/make_skeleton_textures.py EndAddon <vanilla skeleton.png>
"""
import random
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1])
vanilla = Image.open(sys.argv[2]).convert("RGBA")
rng = random.Random(7)

# --- End Skeleton: dark purple bones, glowing teal eyes ---
skin = Image.new("RGBA", vanilla.size)
for x in range(vanilla.width):
    for y in range(vanilla.height):
        r, g, b, a = vanilla.getpixel((x, y))
        if a == 0:
            continue
        light = (r + g + b) / 3 / 255  # 0 = dark, 1 = bright bone
        # bright bone -> lavender, dark cracks -> deep void purple
        pr = int(40 + light * 150)
        pg = int(15 + light * 95)
        pb = int(70 + light * 160)
        skin.putpixel((x, y), (pr, pg, pb, a))
# Eye sockets on the face (front of head is x 8-15, y 8-15): paint the darkest pixels teal.
for x in range(8, 16):
    for y in range(8, 16):
        r, g, b, a = vanilla.getpixel((x, y))
        if a and (r + g + b) / 3 < 100 and y == 12:  # the eye row
            skin.putpixel((x, y), (70, 255, 225, 255))
out = root / "resource_pack/textures/entity"
out.mkdir(parents=True, exist_ok=True)
skin.save(out / "end_skeleton.png")

# --- End Bow icon (16x16): purple limbs, teal string, ender-eye grip ---
BOW = [
    "..........PPP...",
    "........PPL..S..",
    "......PPL...S...",
    ".....PL....S....",
    "....PL....S.....",
    "....P....S......",
    "...PL...S.......",
    "...PE..S........",
    "...PE.S.........",
    "...PLS..........",
    "...PS...........",
    "....S...........",
    "...SL...........",
    "..S.P...........",
    ".S..P...........",
    "S..P............",
]
COL = {".": (0, 0, 0, 0), "P": (120, 50, 180, 255), "L": (200, 140, 250, 255),
       "S": (90, 240, 215, 255), "E": (40, 220, 140, 255)}
bow = Image.new("RGBA", (16, 16))
for y, row in enumerate(BOW):
    for x, ch in enumerate(row):
        bow.putpixel((x, y), COL[ch])
(root / "resource_pack/textures/items").mkdir(parents=True, exist_ok=True)
bow.save(root / "resource_pack/textures/items/end_bow.png")

# --- Void Vine (16x16 cross plant): dangling teal strands with glowing buds ---
vine = Image.new("RGBA", (16, 16))
for sx in (3, 7, 12):
    x = sx
    for y in range(16):
        if rng.random() < 0.3:
            x = max(1, min(14, x + rng.choice([-1, 1])))
        vine.putpixel((x, y), (40, 200, 180, 255))
        if rng.random() < 0.35:
            vine.putpixel((min(15, x + 1), y), (30, 160, 150, 255))
        if rng.random() < 0.12:
            vine.putpixel((x, y), (170, 255, 240, 255))  # glowing bud
(root / "resource_pack/textures/blocks").mkdir(parents=True, exist_ok=True)
vine.save(root / "resource_pack/textures/blocks/void_vine.png")
print("skeleton textures done")
