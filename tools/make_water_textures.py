"""Draws the starter 16x16 texture for Glimmer Sand, the glowing sand around and under End lakes.
It's just a starting point -- repaint it in Blockbench!
Usage: python tools/make_water_textures.py EndAddon

(The teal colour of the water itself is not a picture. It's two numbers in
resource_pack/biomes/the_end.client_biome.json and resource_pack/fogs/the_end_fog_setting.json.)
"""
import random
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1])
out = root / "resource_pack/textures/blocks"
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(1116)  # same picture every time we run this

# Pale teal sand grains, most common first
SAND = [(150, 226, 210), (164, 234, 220), (138, 214, 200), (178, 240, 228)]
SHADOW = (104, 188, 178)     # little dips between the grains
SPARKLE = (236, 255, 250)    # bright glinting grains
GLOW = (96, 246, 226)        # strong teal grains, like the Voidwood leaves

img = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        r = rng.random()
        if r < 0.10:
            c = SHADOW
        elif r < 0.16:
            c = GLOW
        else:
            c = rng.choice(SAND[:2]) if rng.random() < 0.7 else rng.choice(SAND[2:])
        img.putpixel((x, y), (*c, 255))

# a few sparkles: one bright grain with a softer one next to it
for _ in range(5):
    x, y = rng.randrange(16), rng.randrange(16)
    img.putpixel((x, y), (*SPARKLE, 255))
    img.putpixel(((x + 1) % 16, y), (*SAND[3], 255))

img.save(out / "glimmer_sand.png")
print("glimmer sand texture done")
