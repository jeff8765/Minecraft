"""Draws starter pixel-art textures. Kids can repaint these later in Blockbench."""
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1])

# 16x16 sword, drawn as a grid. Each letter is a color.
SWORD = [
    "..............KK",
    ".............KPK",
    "............KPLK",
    "...........KPLK.",
    "..........KPLK..",
    ".........KPLK...",
    "........KPLK....",
    ".KK....KPLK.....",
    ".KGK..KPLK......",
    "..KGKKPLK.......",
    "...KGGLK........",
    "....KHGK........",
    "...KHKKGK.......",
    "..KHK..KGK......",
    "KKHK....KK......",
    "KEK.............",
]
COLORS = {
    ".": (0, 0, 0, 0),
    "K": (20, 10, 30, 255),     # outline
    "P": (150, 70, 210, 255),   # purple blade
    "L": (225, 190, 255, 255),  # blade shine
    "G": (60, 200, 170, 255),   # ender-green guard
    "H": (70, 45, 35, 255),     # handle
    "E": (30, 230, 150, 255),   # ender-eye pommel
}

def draw(grid, path):
    img = Image.new("RGBA", (16, 16))
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            img.putpixel((x, y), COLORS[ch])
    img.save(path)

draw(SWORD, root / "resource_pack/textures/items/ender_sword.png")

# Pack icon: end stone speckles with the sword on top, scaled up 4x.
icon = Image.new("RGBA", (16, 16), (219, 222, 158, 255))
for x, y in [(2, 3), (7, 1), (12, 5), (4, 11), (10, 13), (14, 10), (1, 8)]:
    icon.putpixel((x, y), (190, 190, 130, 255))
sword = Image.open(root / "resource_pack/textures/items/ender_sword.png")
icon.alpha_composite(sword)
icon = icon.resize((64, 64), Image.NEAREST)
icon.save(root / "behavior_pack/pack_icon.png")
icon.save(root / "resource_pack/pack_icon.png")
print("textures done")
