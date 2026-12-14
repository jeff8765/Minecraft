"""Draws the Endurn armor: 4 item icons (16x16) and the 2 armor layers you see when it's worn (64x32).
Usage: python tools/make_endurn_armor_textures.py EndAddon
Repaint them in Blockbench if you like!

The worn textures use the vanilla armor layout:
- endurn_1.png: helmet (head), chestplate (body + arms) and boots (bottom of the legs)
- endurn_2.png: leggings (waist + legs)
"""
import random
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1] if len(sys.argv) > 1 else "EndAddon")
items = root / "resource_pack/textures/items"
armor = root / "resource_pack/textures/models/armor"
armor.mkdir(parents=True, exist_ok=True)
rng = random.Random(11)  # same picture every time

# Endurn colors (same blues as tools/make_village_textures.py) plus an End-teal accent.
OUTLINE = (10, 25, 80)
BLUE_DARK = (18, 52, 150)
BLUE = (40, 110, 235)
BLUE_LIGHT = (95, 175, 255)
BLUE_SHINE = (200, 238, 255)
TEAL = (45, 225, 200)
TEAL_DARK = (20, 150, 145)

COL = {
    "K": OUTLINE, "D": BLUE_DARK, "B": BLUE, "L": BLUE_LIGHT, "W": BLUE_SHINE,
    "T": TEAL, "t": TEAL_DARK,
}

# ---------------------------------------------------------------- item icons
ICONS = {
    "endurn_helmet": [
        "................",
        "................",
        "................",
        "....KKKKKKKK....",
        "...KWLLLLLLBK...",
        "..KWLBBBBBBBDK..",
        "..KLBBBBBBBBDK..",
        "..KTTTTWTTTTtK..",
        "..KBBDKKKKKBDK..",
        "..KLBDK...KBDK..",
        "..KLBDK...KBDK..",
        "..KBDDK...KDDK..",
        "..KKKKK...KKKK..",
        "................",
        "................",
        "................",
    ],
    "endurn_chestplate": [
        "................",
        "..KKKK....KKKK..",
        ".KWLBKKKKKKBBDK.",
        ".KLBBBLLLLBBBDK.",
        ".KBBBBBBBBBBBDK.",
        ".KKKBBBTTBBBKKK.",
        "...KBBTWTtBDK...",
        "...KLBBttBBDK...",
        "...KLBBBBBBDK...",
        "...KLBBBBBBDK...",
        "...KBBBBBBBDK...",
        "...KTTTTTTTtK...",
        "...KBBBBBBDDK...",
        "...KKKKKKKKKK...",
        "................",
        "................",
    ],
    "endurn_leggings": [
        "................",
        "................",
        "...KKKKKKKKKK...",
        "...KTTTTWTTTK...",
        "...KWBBBBBBDK...",
        "...KLBBKKBBDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KTtDKKTtDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KBDDKKBDDK...",
        "...KKKKKKKKKK...",
        "................",
        "................",
    ],
    "endurn_boots": [
        "................",
        "................",
        "................",
        "...KKKKKKKKKK...",
        "...KTTTKKTTTK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "KKKKLBDKKLBDKKKK",
        "KWLLBBDKKLBBBBDK",
        "KLBBBBDKKLBBBBDK",
        "KDDDDDDKKDDDDDDK",
        "KKKKKKKKKKKKKKKK",
        "................",
        "................",
        "................",
    ],
}

for name, rows in ICONS.items():
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), COL[ch] + (255,))
    img.save(items / f"{name}.png")


# ---------------------------------------------------------------- worn armor
# Each box on the 64x32 sheet: (u, v, width, height, depth), laid out like vanilla:
#   top face, bottom face along the top; right, front, left, back faces below.
HEAD = (0, 0, 8, 8, 8)
BODY = (16, 16, 8, 12, 4)
ARM = (40, 16, 4, 12, 4)
LEG = (0, 16, 4, 12, 4)


def faces(box):
    u, v, w, h, d = box
    return {
        "top": (u + d, v, w, d),
        "bottom": (u + d + w, v, w, d),
        "right": (u, v + d, d, h),
        "front": (u + d, v + d, w, h),
        "left": (u + d + w, v + d, d, h),
        "back": (u + 2 * d + w, v + d, w, h),
    }


def metal():
    """Blue metal with a little speckle so it doesn't look flat."""
    r = rng.random()
    return BLUE_LIGHT if r < 0.12 else BLUE_DARK if r < 0.2 else BLUE


def put(img, x, y, c):
    img.putpixel((x, y), c + (255,))


def plate(img, box, face, rows=None, cols=None):
    """Fill part of one face with shaded metal. rows/cols are (start, end) inside the face."""
    fx, fy, fw, fh = faces(box)[face]
    r0, r1 = rows or (0, fh)
    c0, c1 = cols or (0, fw)
    for y in range(fy + r0, fy + r1):
        for x in range(fx + c0, fx + c1):
            c = metal()
            if x == fx or x == fx + fw - 1:
                c = BLUE_DARK            # darker corner edges
            if y == fy + r0 and face not in ("top", "bottom"):
                c = BLUE_LIGHT           # shine along the top of each plate
            if y == fy + r1 - 1 and face not in ("top", "bottom"):
                c = OUTLINE              # dark rim along the bottom
            put(img, x, y, c)


def stripe(img, box, face, row, color=TEAL, cols=None):
    fx, fy, fw, fh = faces(box)[face]
    c0, c1 = cols or (0, fw)
    for x in range(fx + c0, fx + c1):
        put(img, x, fy + row, TEAL_DARK if x in (fx, fx + fw - 1) else color)


SIDES = ("right", "front", "left", "back")

# ----- Layer 1: helmet, chestplate, boots
layer1 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))

# Helmet: solid cap, teal brow band with a shiny gem, open face with cheek guards.
plate(layer1, HEAD, "top")
for f in ("right", "left", "back"):
    plate(layer1, HEAD, f, rows=(0, 7))
plate(layer1, HEAD, "front", rows=(0, 3))
plate(layer1, HEAD, "front", rows=(3, 6), cols=(0, 1))
plate(layer1, HEAD, "front", rows=(3, 6), cols=(7, 8))
for f in SIDES:
    stripe(layer1, HEAD, f, 2)
fx, fy, _, _ = faces(HEAD)["front"]
put(layer1, fx + 3, fy + 1, TEAL)
put(layer1, fx + 4, fy + 1, TEAL)
put(layer1, fx + 3, fy + 2, BLUE_SHINE)   # gem sparkle
put(layer1, fx + 4, fy + 2, TEAL)

# Chestplate: full body plate with a teal gem on the chest and a teal belt line,
# plus shoulder pads on the upper arms.
plate(layer1, BODY, "top")
plate(layer1, BODY, "bottom")
for f in SIDES:
    plate(layer1, BODY, f)
    stripe(layer1, BODY, f, 9)
fx, fy, _, _ = faces(BODY)["front"]
for (dx, dy, c) in [(3, 2, TEAL), (4, 2, TEAL), (3, 3, BLUE_SHINE), (4, 3, TEAL),
                    (2, 3, TEAL_DARK), (5, 3, TEAL_DARK), (3, 4, TEAL_DARK), (4, 4, TEAL_DARK)]:
    put(layer1, fx + dx, fy + dy, c)
for y in range(fy + 1, fy + 8):          # shiny streak on the chest
    if y not in (fy + 2, fy + 3, fy + 4):
        put(layer1, fx + 1, y, BLUE_LIGHT)
plate(layer1, ARM, "top")
for f in SIDES:
    plate(layer1, ARM, f, rows=(0, 6))
    stripe(layer1, ARM, f, 4)

# Boots: bottom of the legs with a teal cuff.
plate(layer1, LEG, "bottom")
for f in SIDES:
    plate(layer1, LEG, f, rows=(7, 12))
    stripe(layer1, LEG, f, 7)
layer1.save(armor / "endurn_1.png")

# ----- Layer 2: leggings
layer2 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
plate(layer2, BODY, "bottom")
for f in SIDES:
    plate(layer2, BODY, f, rows=(7, 12))     # waist
    stripe(layer2, BODY, f, 8)               # teal belt
fx, fy, _, _ = faces(BODY)["front"]
put(layer2, fx + 3, fy + 8, BLUE_SHINE)       # belt buckle
put(layer2, fx + 4, fy + 8, BLUE_SHINE)
for f in SIDES:
    plate(layer2, LEG, f, rows=(0, 10))      # legs, down to where the boots start
fx, fy, fw, _ = faces(LEG)["front"]
for x in range(fx, fx + fw):                 # teal knee guard
    put(layer2, x, fy + 5, TEAL)
    put(layer2, x, fy + 6, TEAL_DARK)
layer2.save(armor / "endurn_2.png")

print("Drew Endurn armor icons + worn textures.")
