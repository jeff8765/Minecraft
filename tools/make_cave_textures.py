"""Draws textures for the End Caves ores and their items.
Usage: python tools/make_cave_textures.py EndAddon
"""
import random
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1])
blocks = root / "resource_pack/textures/blocks"
items = root / "resource_pack/textures/items"
rng = random.Random(99)
end_stone = Image.open(blocks / "end_stone.png").convert("RGBA")


def ore(name, colors, spots):
    """End stone with clumps of ore pixels."""
    img = end_stone.copy()
    for cx, cy in spots:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if rng.random() < 0.75:
                    img.putpixel(((cx + dx) % 16, (cy + dy) % 16), rng.choice(colors))
        img.putpixel((cx, cy), colors[-1])  # bright center
    img.save(blocks / f"{name}.png")


ENDERITE = [(45, 15, 60, 255), (70, 25, 90, 255), (95, 35, 120, 255), (230, 80, 220, 255)]
CELESTIAL = [(150, 220, 255, 255), (255, 180, 240, 255), (200, 170, 255, 255), (255, 255, 255, 255)]
ore("enderite_ore", ENDERITE, [(3, 4), (11, 3), (7, 10), (13, 12)])
ore("celestial_gem_ore", CELESTIAL, [(4, 3), (12, 6), (5, 12), (11, 13)])

# Storage blocks
blk = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        edge = x in (0, 15) or y in (0, 15)
        c = (30, 10, 40) if edge else rng.choice([(60, 22, 80), (70, 25, 92), (55, 20, 72)])
        if not edge and (x + y) % 7 == 0:
            c = (170, 60, 170)
        blk.putpixel((x, y), (*c, 255))
blk.save(blocks / "enderite_block.png")

blk = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        edge = x in (0, 15) or y in (0, 15)
        c = (140, 120, 220) if edge else rng.choice([(200, 225, 255), (240, 200, 250), (215, 195, 255)])
        if not edge and rng.random() < 0.08:
            c = (255, 255, 255)
        blk.putpixel((x, y), (*c, 255))
blk.save(blocks / "celestial_gem_block.png")


def sprite(rows, colors, path):
    img = Image.new("RGBA", (16, 16))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), colors[ch])
    img.save(path)


INGOT = [
    "................",
    "................",
    "................",
    "................",
    "................",
    ".......KKKKKK...",
    ".....KKLLLLLMK..",
    "...KKLLMMMMMDK..",
    "..KLLMMMMMMDDK..",
    "..KMMMMMMMDDK...",
    "..KDDDDDDDDK....",
    "...KKKKKKKK.....",
    "................",
    "................",
    "................",
    "................",
]
sprite(INGOT, {"K": (20, 5, 28, 255), "L": (240, 100, 230, 255), "M": (90, 32, 115, 255),
               "D": (55, 18, 72, 255)}, items / "enderite_ingot.png")

GEM = [
    "................",
    "................",
    ".......W........",
    "......WCW.......",
    ".....WCPCW......",
    "....WCPPPCW.....",
    "...WCPPWPPCW....",
    "..WCPPWWWPPCW...",
    "...WCPPWPPCW....",
    "....WCPPPCW.....",
    ".....WCPCW......",
    "......WCW.......",
    ".......W........",
    "................",
    "................",
    "................",
]
sprite(GEM, {"W": (255, 255, 255, 255), "C": (150, 220, 255, 255), "P": (230, 170, 255, 255)},
       items / "celestial_gem.png")
print("cave textures done")
