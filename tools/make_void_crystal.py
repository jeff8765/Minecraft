"""Draws the Void Crystal: an eight-sided (octagonal) glowing crystal that End Villagers use as money.

Usage: python tools/make_void_crystal.py EndAddon [--preview some_folder]

It writes two files into the resource pack:
  models/blocks/void_crystal.geo.json   the shape (our own model, nothing borrowed from the game)
  textures/blocks/void_crystal.png      the colours

THE SHAPE
Minecraft models are made of boxes, and a box has 4 sides. To get 8 sides we cross four flat
boxes like an asterisk (*): one pointing east-west, one north-south and two turned 45 degrees.
Only the two short ends of each box are painted, and those 8 ends are the 8 sides of the crystal.
The boxes are exactly as wide as one side, so the ends meet corner to corner with no gaps.

Change ACROSS (how fat) and TALL (how high) below, or repaint the PNG in Blockbench.
--preview saves a big picture of the texture and a drawing of the crystal seen from above.
"""
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ACROSS = 10   # how wide the crystal is from one flat side to the opposite one (a block is 16)
TALL = 14     # how tall it is
SIDE = ACROSS * math.tan(math.radians(22.5))   # how wide each of the 8 sides is (about 4.14)

# the texture is 32 x 16: five 4-wide strips for the sides (bright to dark), then a 10 x 10 top
TEX_W, TEX_H = 32, 16
STRIP_W = 4
TOP_X = 21    # where the top picture starts
# which strip each side uses: the east side is brightest and the west side darkest,
# so the crystal looks lit from one side even though it glows
SHADES = {"east": 0, "southeast": 1, "northeast": 1, "south": 2, "north": 2, "southwest": 3, "northwest": 3, "west": 4}


def side_uv(strip):
    return {"uv": [strip * STRIP_W, 0], "uv_size": [STRIP_W, TALL]}


def geometry():
    half, s = ACROSS / 2, SIDE / 2
    # where on the top picture each box's top sits (so the picture lines up across the boxes)
    top_ew = {"uv": [TOP_X, s + half - SIDE], "uv_size": [ACROSS, SIDE]}
    top_ns = {"uv": [TOP_X + half - s, 0], "uv_size": [SIDE, ACROSS]}
    corner = {"uv": [TOP_X + 4, 0.25], "uv_size": [1, 0.5]}   # the turned boxes only show a tiny corner of their top
    ew = {"origin": [-half, 0, -s], "size": [ACROSS, TALL, SIDE]}
    cubes = [
        # east-west box: its two ends are the east and west sides
        {**ew, "uv": {"east": side_uv(SHADES["east"]), "west": side_uv(SHADES["west"]), "up": top_ew, "down": top_ew}},
        # north-south box (a hair shorter, so the two tops never fight over the same spot)
        {"origin": [-s, 0.005, -half], "size": [SIDE, TALL - 0.01, ACROSS],
         "uv": {"north": side_uv(SHADES["north"]), "south": side_uv(SHADES["south"]), "up": top_ns, "down": top_ns}},
        # the two turned boxes: their ends are the four diagonal sides
        {"origin": [-half, 0.01, -s], "size": [ACROSS, TALL - 0.02, SIDE], "pivot": [0, 0, 0], "rotation": [0, 45, 0],
         "uv": {"east": side_uv(SHADES["northeast"]), "west": side_uv(SHADES["southwest"]), "up": corner, "down": corner}},
        {"origin": [-half, 0.01, -s], "size": [ACROSS, TALL - 0.02, SIDE], "pivot": [0, 0, 0], "rotation": [0, -45, 0],
         "uv": {"east": side_uv(SHADES["southeast"]), "west": side_uv(SHADES["northwest"]), "up": corner, "down": corner}},
    ]
    return {
        "format_version": "1.21.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.endx.void_crystal",
                "texture_width": TEX_W, "texture_height": TEX_H,
                "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0],
            },
            "bones": [{"name": "crystal", "pivot": [0, 0, 0], "cubes": cubes}],
        }],
    }


def side_corners(geo):
    """The 8 painted sides as lists of (x, z) corner pairs, seen from above (used by the test)."""
    sides = []
    for cube in geo["minecraft:geometry"][0]["bones"][0]["cubes"]:
        (ox, _, oz), (sx, _, sz) = cube["origin"], cube["size"]
        turn = math.radians(cube.get("rotation", [0, 0, 0])[1])
        ends = {"east": [(ox + sx, oz), (ox + sx, oz + sz)], "west": [(ox, oz), (ox, oz + sz)],
                "south": [(ox, oz + sz), (ox + sx, oz + sz)], "north": [(ox, oz), (ox + sx, oz)]}
        for face, pts in ends.items():
            if face in cube["uv"]:
                sides.append([(x * math.cos(turn) + z * math.sin(turn), -x * math.sin(turn) + z * math.cos(turn)) for x, z in pts])
    return sides


# ---- colours: End purple with teal glints ----
DEEP, DARK, MID, LIGHT, PALE = (58, 22, 110), (96, 40, 168), (140, 70, 222), (186, 126, 250), (226, 196, 255)
TEAL, TEAL_PALE = (84, 220, 198), (190, 255, 240)


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def texture():
    rng = random.Random(815)
    img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    # side strips: strip 0 is the brightest side, strip 4 the darkest
    for strip, (lo, hi) in enumerate([(MID, PALE), (MID, LIGHT), (DARK, LIGHT), (DARK, MID), (DEEP, MID)]):
        for y in range(TALL):
            up = 1 - y / (TALL - 1)   # 1 at the top of the crystal, 0 at the bottom
            for x in range(STRIP_W):
                c = mix(lo, hi, up ** 1.3)
                if x == 0:
                    c = mix(c, PALE, 0.25)     # a bright edge where two sides meet
                if x == STRIP_W - 1:
                    c = mix(c, DEEP, 0.25)
                if rng.random() < 0.12:
                    c = mix(c, PALE if rng.random() < 0.5 else DEEP, 0.2)   # tiny sparkles and flaws
                img.putpixel((strip * STRIP_W + x, y), (*c, 255))
        # a teal glint running down inside each side
        gx = strip * STRIP_W + 1 + strip % 2
        for y in range(2 + strip, 8 + strip):
            img.putpixel((gx, y), (*mix(TEAL, TEAL_PALE, 1 - (y - 2 - strip) / 6), 255))
        for y in (TALL - 2, TALL - 1):   # darker where it sits in the ground
            for x in range(STRIP_W):
                img.putpixel((strip * STRIP_W + x, y), (*mix(img.getpixel((strip * STRIP_W + x, y))[:3], DEEP, 0.45), 255))
    # the top: pale in the middle, with a teal ring
    for y in range(ACROSS):
        for x in range(ACROSS):
            r = math.hypot(x - 4.5, y - 4.5) / 5
            c = mix(PALE, LIGHT, min(1, r * 1.1))
            if 0.45 < r < 0.7:
                c = mix(c, TEAL, 0.55)
            img.putpixel((TOP_X + x, y), (*c, 255))
    return img


def preview(folder, geo, img):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    img.resize((TEX_W * 16, TEX_H * 16), Image.NEAREST).save(folder / "void_crystal_texture_big.png")
    plan = Image.new("RGB", (340, 340), (30, 26, 44))
    d = ImageDraw.Draw(plan)
    d.rectangle([10, 10, 330, 330], outline=(90, 80, 110))   # one whole block, seen from above
    to_px = lambda p: (170 + p[0] * 20, 170 + p[1] * 20)  # noqa: E731
    for a, b in side_corners(geo):
        d.line([to_px(a), to_px(b)], fill=(186, 126, 250), width=3)
    plan.save(folder / "void_crystal_from_above.png")
    print("saved pictures in", folder)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    rp = Path(sys.argv[1]) / "resource_pack"
    geo, img = geometry(), texture()
    (rp / "models/blocks").mkdir(parents=True, exist_ok=True)
    (rp / "models/blocks/void_crystal.geo.json").write_text(json.dumps(geo, indent=2) + "\n", encoding="utf-8")
    img.save(rp / "textures/blocks/void_crystal.png")
    print(f"void crystal done: 8 sides, each {SIDE:.2f} wide, {ACROSS} across, {TALL} tall")
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1], geo, img)
