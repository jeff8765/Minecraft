"""Draws the Celestial tool icons (16x16). Repaint them in Blockbench if you like!
Usage: python tools/make_celestial_tool_textures.py EndAddon
"""
import sys
from pathlib import Path
from PIL import Image

out = Path(sys.argv[1]) / "resource_pack/textures/items"
COL = {
    "K": (30, 20, 60, 255),     # outline
    "W": (255, 255, 255, 255),  # sparkle
    "C": (150, 220, 255, 255),  # cyan
    "P": (225, 170, 255, 255),  # pink-lavender
    "S": (120, 80, 45, 255),    # stick
    "s": (80, 52, 30, 255),     # stick shadow
}

SPRITES = {
    "celestial_sword": [
        ".............KK.",
        "............KWK.",
        "...........KWCK.",
        "..........KWCK..",
        ".........KWCK...",
        "........KWCK....",
        ".......KWPK.....",
        "......KWPK......",
        "..KK.KCPK.......",
        "..KCKCPK........",
        "...KCPK.........",
        "....KSK.........",
        "...KSKCK........",
        "..KSK.KCK.......",
        ".KSK...KK.......",
        ".KK.............",
    ],
    "celestial_pickaxe": [
        "................",
        "....KKKKKK......",
        "...KWCCCCPKK....",
        "....KKKKKCPPK...",
        "........KSKCPK..",
        ".......KSK.KCK..",
        "......KSK..KCK..",
        ".....KSK....KWK.",
        "....KSK.....KK..",
        "...KSK..........",
        "..KSK...........",
        ".KsK............",
        "KsK.............",
        "KK..............",
        "................",
        "................",
    ],
    "celestial_axe": [
        "................",
        "......KKKK......",
        ".....KWCCCK.KK..",
        "....KWCCCCPKSK..",
        "....KCCCCPPSK...",
        ".....KCCPPSK....",
        "......KKKSK.....",
        ".......KSK......",
        "......KSK.......",
        ".....KSK........",
        "....KSK.........",
        "...KSK..........",
        "..KsK...........",
        ".KsK............",
        ".KK.............",
        "................",
    ],
    "celestial_shovel": [
        "................",
        "..........KKK...",
        ".........KWCCK..",
        "........KWCCPK..",
        "........KCCPPK..",
        ".........KPPK...",
        "........KSKK....",
        ".......KSK......",
        "......KSK.......",
        ".....KSK........",
        "....KSK.........",
        "...KSK..........",
        "..KsK...........",
        ".KsK............",
        ".KK.............",
        "................",
    ],
}

for name, rows in SPRITES.items():
    img = Image.new("RGBA", (16, 16))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), COL[ch])
    img.save(out / f"{name}.png")
print("celestial tool textures done")
