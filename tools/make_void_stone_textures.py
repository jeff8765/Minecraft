"""Draws textures for the Void Stone Fields blocks.
Usage: python tools/make_void_stone_textures.py EndAddon
"""
import random
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1])
blocks = root / "resource_pack/textures/blocks"
rng = random.Random(1031)

# dark purple-black stone colors, darkest first
STONE = [(22, 12, 30), (30, 17, 40), (36, 21, 48), (42, 25, 56), (50, 30, 66)]
SPECKS = [(110, 70, 150), (150, 90, 200), (95, 60, 130)]  # faint violet speckles
GLINT = (200, 140, 255)


def new():
    return Image.new("RGBA", (16, 16))


def noise_stone(img, x0=0, y0=0, w=16, h=16, specks=0.06, palette=STONE):
    for x in range(x0, x0 + w):
        for y in range(y0, y0 + h):
            c = rng.choice(palette[1:4]) if rng.random() < 0.8 else rng.choice((palette[0], palette[-1]))
            if rng.random() < specks:
                c = rng.choice(SPECKS)
            img.putpixel((x, y), (*c, 255))


# Void Stone: rough, mottled, with faint speckles and a couple of glints
img = new()
noise_stone(img)
for _ in range(10):  # darker cracks/blotches
    x, y = rng.randrange(16), rng.randrange(16)
    for dx, dy in ((0, 0), (1, 0), (0, 1)):
        if rng.random() < 0.7:
            img.putpixel(((x + dx) % 16, (y + dy) % 16), (*STONE[0], 255))
for x, y in ((3, 4), (12, 10)):
    img.putpixel((x, y), (*GLINT, 255))
img.save(blocks / "void_stone.png")

# Polished Void Stone: smooth, lighter edge on top-left, dark edge bottom-right
img = new()
SMOOTH = [(30, 18, 42), (38, 23, 52), (40, 24, 55), (42, 25, 57), (52, 32, 70)]
noise_stone(img, specks=0.02, palette=SMOOTH)
for i in range(16):
    img.putpixel((i, 0), (70, 45, 95, 255))
    img.putpixel((0, i), (70, 45, 95, 255))
    img.putpixel((i, 15), (18, 10, 25, 255))
    img.putpixel((15, i), (18, 10, 25, 255))
img.save(blocks / "polished_void_stone.png")


def bricks(img):
    """Four bricks (two rows, offset) with dark mortar lines."""
    noise_stone(img, specks=0.03, palette=SMOOTH)
    mortar = (14, 8, 20, 255)
    hi = (66, 42, 90, 255)
    for x in range(16):
        img.putpixel((x, 7), mortar)
        img.putpixel((x, 15), mortar)
    for y in range(0, 7):
        img.putpixel((7, y), mortar)
        img.putpixel((15, y), mortar)
    for y in range(8, 15):
        img.putpixel((3, y), mortar)
        img.putpixel((11, y), mortar)
    # highlight on the top edge of each brick
    for x in range(16):
        if x not in (7, 15):
            img.putpixel((x, 0), hi)
        if x not in (3, 11):
            img.putpixel((x, 8), hi)


img = new()
bricks(img)
img.save(blocks / "void_stone_bricks.png")

# Chiseled Void Stone Bricks: framed tile with a small glowing rune in the middle
img = new()
noise_stone(img, specks=0.02, palette=SMOOTH)
frame_dark, frame_hi = (14, 8, 20, 255), (66, 42, 90, 255)
for i in range(16):
    for p in ((i, 0), (0, i)):
        img.putpixel(p, frame_hi)
    for p in ((i, 15), (15, i)):
        img.putpixel(p, frame_dark)
for i in range(3, 13):
    for p in ((i, 3), (3, i), (i, 12), (12, i)):
        img.putpixel(p, frame_dark)
RUNE = [
    "...P...",
    "..PGP..",
    ".P.G.P.",
    "PGGWGGP",
    ".P.G.P.",
    "..PGP..",
    "...P...",
]
cols = {"P": (120, 60, 180, 255), "G": (180, 110, 245, 255), "W": (235, 200, 255, 255)}
for y, row in enumerate(RUNE):
    for x, ch in enumerate(row):
        if ch in cols:
            img.putpixel((x + 4, y + 4), cols[ch])
img.save(blocks / "chiseled_void_stone_bricks.png")

# (The Void Crystal has its own script now: tools/make_void_crystal.py draws its eight-sided model and texture.)
print("void stone textures done")
