"""Draws starter 16x16 textures for the Voidwood jungle blocks.
These are just a starting point -- repaint any of them in Blockbench!
Usage: python tools/make_block_textures.py EndAddon
"""
import random
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1])
out = root / "resource_pack/textures/blocks"
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(42)  # same picture every time we run this


def pick(colors):
    return rng.choice(colors)


def save(img, name):
    img.save(out / f"{name}.png")


# --- Voidwood log side: bright purple bark with vertical grooves ---
BARK = [(150, 60, 210), (170, 80, 230), (135, 50, 190), (185, 100, 240)]
GROOVE = (95, 30, 140)
img = Image.new("RGBA", (16, 16))
groove_cols = {1, 5, 9, 13}
for x in range(16):
    for y in range(16):
        c = pick(BARK)
        if x in groove_cols and rng.random() < 0.8:
            c = GROOVE
        img.putpixel((x, y), (*c, 255))
save(img, "voidwood_log_side")

# --- Voidwood log top: rings of lavender wood inside a purple bark edge ---
img = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        edge = min(x, y, 15 - x, 15 - y)
        if edge == 0:
            c = pick(BARK)
        else:
            ring = edge % 2
            c = (215, 160, 245) if ring else (190, 125, 230)
            if rng.random() < 0.1:
                c = (200, 140, 238)
        img.putpixel((x, y), (*c, 255))
save(img, "voidwood_log_top")

# --- Voidwood leaves: teal with see-through gaps and glowy speckles ---
LEAF = [(30, 190, 175), (40, 210, 190), (20, 160, 150), (60, 225, 205)]
img = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        r = rng.random()
        if r < 0.12:
            img.putpixel((x, y), (0, 0, 0, 0))
        elif r < 0.17:
            img.putpixel((x, y), (150, 255, 235, 255))  # glow speckle
        else:
            img.putpixel((x, y), (*pick(LEAF), 255))
save(img, "voidwood_leaves")

# --- Voidwood planks: 4 rows of lavender boards ---
PLANK = [(180, 115, 225), (190, 125, 232), (170, 105, 215)]
img = Image.new("RGBA", (16, 16))
for y in range(16):
    for x in range(16):
        c = pick(PLANK)
        if y % 4 == 3:
            c = (120, 60, 165)  # gap between boards
        elif (y // 4) % 2 == 0 and x == 7 or (y // 4) % 2 == 1 and x == 15:
            c = (135, 75, 180)  # board ends
        img.putpixel((x, y), (*c, 255))
save(img, "voidwood_planks")

# --- End stone (bottom of the moss block) ---
STONE = [(219, 222, 158), (205, 208, 145), (228, 230, 170), (196, 198, 136)]
stone = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        stone.putpixel((x, y), (*pick(STONE), 255))
save(stone, "end_stone")

# --- End moss top: soft teal moss ---
MOSS = [(50, 170, 140), (60, 185, 150), (40, 150, 125), (75, 200, 165)]
img = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        img.putpixel((x, y), (*pick(MOSS), 255))
save(img, "end_moss_top")

# --- End moss side: end stone with moss drooping over the top edge ---
img = stone.copy()
for x in range(16):
    drip = rng.choice([2, 3, 3, 4, 5])
    for y in range(drip):
        img.putpixel((x, y), (*pick(MOSS), 255))
save(img, "end_moss_side")

print("block textures done")
