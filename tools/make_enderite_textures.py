"""Draws the Enderite gear: 6 item icons (16x16) and the 2 armor layers you see when it's worn (64x32).
Usage: python tools/make_enderite_textures.py EndAddon [--preview some_folder]
Repaint them in Blockbench if you like!

Enderite is the dark purple "ender" metal, so everything is deep purple with glowing
magenta trim (the colour of an enderman's eyes). The tools have pale End Rod handles.

The worn textures use the vanilla armor layout (same as tools/make_endurn_armor_textures.py):
- enderite_1.png: helmet (head), chestplate (body + arms) and boots (bottom of the legs)
- enderite_2.png: leggings (waist + legs)

--preview writes big pictures of everything into a folder, so you can check them without the game.
"""
import random
import sys
from pathlib import Path
from PIL import Image

args = [a for a in sys.argv[1:] if not a.startswith("--")]
root = Path(args[0] if args else "EndAddon")
preview = Path(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
items = root / "resource_pack/textures/items"
armor = root / "resource_pack/textures/models/armor"
armor.mkdir(parents=True, exist_ok=True)
rng = random.Random(23)  # same picture every time

# Enderite colors (same purples as the ore, ingot and block in tools/make_cave_textures.py).
OUTLINE = (20, 5, 28)
PURPLE_DARK = (55, 18, 72)
PURPLE = (92, 34, 118)
PURPLE_LIGHT = (140, 62, 172)
SHINE = (226, 188, 255)
MAGENTA = (240, 100, 230)       # enderman-eye glow
MAGENTA_DARK = (150, 40, 150)
ROD = (240, 232, 222)           # End Rod handle
ROD_DARK = (176, 156, 168)
PEARL = (52, 170, 140)          # ender pearl green
PEARL_DARK = (20, 96, 84)

COL = {
    "K": OUTLINE, "D": PURPLE_DARK, "B": PURPLE, "L": PURPLE_LIGHT, "W": SHINE,
    "M": MAGENTA, "m": MAGENTA_DARK, "H": ROD, "h": ROD_DARK, "G": PEARL, "g": PEARL_DARK,
}

# ---------------------------------------------------------------- item icons
ICONS = {
    # Blade of dark Enderite with a shiny edge, magenta guard, End Rod grip, ender pearl pommel.
    "enderite_sword": [
        "..............KK",
        ".............KWK",
        "............KWLK",
        "...........KWLBK",
        "..........KWLBK.",
        ".........KWLBK..",
        "........KWLBK...",
        ".KK....KWLBK....",
        ".KMK..KWLBK.....",
        "..KMKKLLBK......",
        "...KMMDBK.......",
        "....KMMK........",
        "...KHKMMK.......",
        "..KHK.KMMK......",
        ".KGgK..KKK......",
        ".KKKK...........",
    ],
    # Enderite head with glowing magenta tips on an End Rod handle.
    "enderite_pickaxe": [
        "................",
        "...KKKKKKK......",
        "..KMWLLLLBKK....",
        "...KKKKKLBBDK...",
        "........KHKBBDK.",
        ".......KHK.KBDK.",
        "......KHK..KBDK.",
        ".....KHK...KLMK.",
        "....KHK.....KMK.",
        "...KHK.......K..",
        "..KHK...........",
        ".KhK............",
        "KhK.............",
        "KK..............",
        "................",
        "................",
    ],
    # A full mask with two glowing eyes, like an enderman.
    "enderite_helmet": [
        "................",
        "................",
        "...KKKKKKKKKK...",
        "..KWLLLLLLLBDK..",
        "..KLBBBBBBBBDK..",
        "..KLBBBBBBBBDK..",
        "..KBBBBBBBBBDK..",
        "..KBMWMBBMWMDK..",
        "..KBBBBBBBBBDK..",
        "..KLBDKKKKKBDK..",
        "..KLBDK...KBDK..",
        "..KBDDK...KDDK..",
        "..KKKKK...KKKK..",
        "................",
        "................",
        "................",
    ],
    "enderite_chestplate": [
        "................",
        "..KKKK....KKKK..",
        ".KWLBKKKKKKBBDK.",
        ".KLBBBLLLLBBBDK.",
        ".KBBBBBBBBBBBDK.",
        ".KKKBBBMMBBBKKK.",
        "...KBBMWMmBDK...",
        "...KLBBmmBBDK...",
        "...KLBBBBBBDK...",
        "...KLBBBBBBDK...",
        "...KBBBBBBBDK...",
        "...KMMMMMMMmK...",
        "...KBBBBBBDDK...",
        "...KKKKKKKKKK...",
        "................",
        "................",
    ],
    "enderite_leggings": [
        "................",
        "................",
        "...KKKKKKKKKK...",
        "...KMMMMWMMMK...",
        "...KWBBBBBBDK...",
        "...KLBBKKBBDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KMmDKKMmDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KBDDKKBDDK...",
        "...KKKKKKKKKK...",
        "................",
        "................",
    ],
    # Magenta soles: these are the boots that pull you out of the void.
    "enderite_boots": [
        "................",
        "................",
        "................",
        "...KKKKKKKKKK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "...KLBDKKLBDK...",
        "KKKKLBDKKLBDKKKK",
        "KWLLBBDKKLBBBBDK",
        "KLBBBBDKKLBBBBDK",
        "KMMMMMmKKMMMMMmK",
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
    """Purple metal with a little speckle so it doesn't look flat."""
    r = rng.random()
    return PURPLE_LIGHT if r < 0.1 else PURPLE_DARK if r < 0.22 else PURPLE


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
                c = PURPLE_DARK          # darker corner edges
            if y == fy + r0 and face not in ("top", "bottom"):
                c = PURPLE_LIGHT         # shine along the top of each plate
            if y == fy + r1 - 1 and face not in ("top", "bottom"):
                c = OUTLINE              # dark rim along the bottom
            put(img, x, y, c)


def stripe(img, box, face, row, color=MAGENTA, cols=None):
    fx, fy, fw, fh = faces(box)[face]
    c0, c1 = cols or (0, fw)
    for x in range(fx + c0, fx + c1):
        put(img, x, fy + row, MAGENTA_DARK if x in (fx, fx + fw - 1) else color)


SIDES = ("right", "front", "left", "back")

# ----- Layer 1: helmet, chestplate, boots
layer1 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))

# Helmet: a full mask with two glowing magenta eyes, like an enderman's face.
plate(layer1, HEAD, "top")
for f in SIDES:
    plate(layer1, HEAD, f, rows=(0, 7))
fx, fy, _, _ = faces(HEAD)["front"]
for x in range(fx + 1, fx + 7):                 # a dark brow so the eyes stand out
    put(layer1, x, fy + 3, PURPLE_DARK)
    put(layer1, x, fy + 4, PURPLE_DARK)
for dx, c in [(1, MAGENTA), (2, SHINE), (5, SHINE), (6, MAGENTA)]:
    put(layer1, fx + dx, fy + 4, c)             # the eyes

# Chestplate: full body plate with a glowing magenta gem and belt line,
# plus shoulder pads on the upper arms.
plate(layer1, BODY, "top")
plate(layer1, BODY, "bottom")
for f in SIDES:
    plate(layer1, BODY, f)
    stripe(layer1, BODY, f, 9)
fx, fy, _, _ = faces(BODY)["front"]
for (dx, dy, c) in [(3, 2, MAGENTA), (4, 2, MAGENTA), (3, 3, SHINE), (4, 3, MAGENTA),
                    (2, 3, MAGENTA_DARK), (5, 3, MAGENTA_DARK), (3, 4, MAGENTA_DARK), (4, 4, MAGENTA_DARK)]:
    put(layer1, fx + dx, fy + dy, c)
for y in range(fy + 1, fy + 8):                 # shiny streak on the chest
    if y not in (fy + 2, fy + 3, fy + 4):
        put(layer1, fx + 1, y, PURPLE_LIGHT)
plate(layer1, ARM, "top")
for f in SIDES:
    plate(layer1, ARM, f, rows=(0, 6))
    stripe(layer1, ARM, f, 4)

# Boots: bottom of the legs, with glowing magenta soles.
plate(layer1, LEG, "bottom")
for f in SIDES:
    plate(layer1, LEG, f, rows=(7, 12))
    stripe(layer1, LEG, f, 11)
fx, fy, fw, fh = faces(LEG)["bottom"]
for y in range(fy, fy + fh):
    for x in range(fx, fx + fw):
        put(layer1, x, y, MAGENTA_DARK if (x + y) % 2 else MAGENTA)
layer1.save(armor / "enderite_1.png")

# ----- Layer 2: leggings
layer2 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
plate(layer2, BODY, "bottom")
for f in SIDES:
    plate(layer2, BODY, f, rows=(7, 12))        # waist
    stripe(layer2, BODY, f, 8)                  # magenta belt
fx, fy, _, _ = faces(BODY)["front"]
put(layer2, fx + 3, fy + 8, SHINE)              # belt buckle
put(layer2, fx + 4, fy + 8, SHINE)
for f in SIDES:
    plate(layer2, LEG, f, rows=(0, 10))         # legs, down to where the boots start
fx, fy, fw, _ = faces(LEG)["front"]
for x in range(fx, fx + fw):                    # magenta knee guard
    put(layer2, x, fy + 5, MAGENTA)
    put(layer2, x, fy + 6, MAGENTA_DARK)
layer2.save(armor / "enderite_2.png")

print("Drew Enderite icons + worn armor textures.")


# ---------------------------------------------------------------- preview (optional)
def big(img, scale, background):
    out = Image.new("RGBA", img.size, background + (255,))
    out.alpha_composite(img)
    return out.resize((img.width * scale, img.height * scale), Image.NEAREST)


def doll(l1, l2):
    """A rough front view of someone wearing the whole suit (grey = the player underneath)."""
    skin = (150, 150, 150, 255)
    pic = Image.new("RGBA", (16, 32), (40, 40, 48, 255))
    parts = [  # (box, where it goes on the doll, flipped?)
        (HEAD, (4, 0), False), (BODY, (4, 8), False), (ARM, (0, 8), False), (ARM, (12, 8), True),
        (LEG, (4, 20), False), (LEG, (8, 20), True),
    ]
    for box, (px, py), flip in parts:
        fx, fy, fw, fh = faces(box)["front"]
        pic.paste(skin, (px, py, px + fw, py + fh))
        for layer in ((l2, l1) if box in (BODY, LEG) else (l1,)):
            piece = layer.crop((fx, fy, fx + fw, fy + fh))
            if flip:
                piece = piece.transpose(Image.FLIP_LEFT_RIGHT)
            pic.alpha_composite(piece, (px, py))
    return pic


if preview:
    preview.mkdir(parents=True, exist_ok=True)
    names = list(ICONS)
    # Icons twice: on the light grey of an inventory slot, and on a dark background.
    sheet = Image.new("RGBA", (len(names) * 18 + 2, 38), (60, 60, 60, 255))
    for i, name in enumerate(names):
        icon = Image.open(items / f"{name}.png").convert("RGBA")
        for row, bg in enumerate([(139, 139, 139), (24, 20, 36)]):
            tile = Image.new("RGBA", (16, 16), bg + (255,))
            tile.alpha_composite(icon)
            sheet.paste(tile, (2 + i * 18, 2 + row * 18))
    sheet.resize((sheet.width * 10, sheet.height * 10), Image.NEAREST).save(preview / "enderite_icons.png")
    big(layer1, 10, (70, 70, 70)).save(preview / "enderite_1_big.png")
    big(layer2, 10, (70, 70, 70)).save(preview / "enderite_2_big.png")
    doll(layer1, layer2).resize((16 * 14, 32 * 14), Image.NEAREST).save(preview / "enderite_worn_front.png")
    print(f"Previews are in {preview}")
