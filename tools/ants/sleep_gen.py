"""Sleep: everything the generator makes for the Zz bar, the Resting Room and comfy beds.
The names and colours are in sleep.py; the script side is scripts/sleep.js. Loaded by tools/make_ants.py.

    - the Leaf Bed block (the beds in the Resting Room; it shows a pillow at comfy level 1 and a blanket at 2)
    - the Firefly Jar block (the Resting Room's dim little lamp)
    - three pictures: rest_room and comfy_bed (the two rows in the Ant Shop) and sleep (the Ant Guide page)
    - scripts/sleep_table.js: the names again, for the scripts

The room itself is dug by scripts/sleep.js when the "Resting Room" upgrade is bought in the Ant Shop
(the prices are in shop.py).
"""
import json

from . import blocks, shop
from .sleep import ROOM_KEY, COMFY_KEY, BED, JAR, JAR_LIGHT, BEDS, COLORS
from .icons import grid
from .jobs_gen import speckled, _bones_geometry, NO_MINING, EMPTY_LOOT
from .model import hexc

C = COLORS


# ---------------------------------------------------------------- pictures
def _pic(rows, palette):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return lambda: grid(rows, {k: hexc(v) for k, v in palette.items()})


ICONS = {
    # a leaf bed with a pink pillow, and "Zz" floating up
    "rest_room": _pic([
        "................",
        "..........ZZZ...",
        "............Z...",
        "...........Z....",
        "......zz..ZZZ...",
        ".......z........",
        "......zz........",
        "................",
        "..pppp..........",
        ".pPPPPp.........",
        ".LLLLLLLLLLLLLL.",
        "LmmmmmmmmmmmmmmL",
        "LmMmmmMmmmMmmmmL",
        "LLLLLLLLLLLLLLLL",
        ".dd..........dd.",
        "................",
    ], {"Z": "ffffff", "z": "cfe3ff", "p": C["pillow_shade"], "P": C["pillow"], "L": C["leaf"], "m": C["moss"],
        "M": C["moss_light"], "d": C["leaf_dark"]}),
    # a fat pink pillow with a sparkle, lying on a blanket
    "comfy_bed": _pic([
        "................",
        "............s...",
        "...........sSs..",
        "............s...",
        "...pppppppp.....",
        "..pPPPPPPPPp....",
        ".pPPPPPPPPPPp...",
        ".pPPPPPPPPPPp...",
        ".pPPqPPPPqPPp...",
        "..pPPqqqqPPp....",
        "...pppppppp.....",
        ".bbbbbbbbbbbbbb.",
        "bBBBoBBBBBoBBBBb",
        "bBoBBBBoBBBBBoBb",
        ".bbbbbbbbbbbbbb.",
        "................",
    ], {"s": "fff3a0", "S": "ffffff", "p": C["pillow_shade"], "P": C["pillow"], "q": "d98fb0", "b": C["blanket_shade"],
        "B": C["blanket"], "o": C["blanket_dot"]}),
    # a yellow moon and "Zz" (the Sleep page of the Ant Guide)
    "sleep": _pic([
        "................",
        ".....yyyy.......",
        "...yyYYYy.......",
        "..yYYYy.....ZZZ.",
        "..yYYy........Z.",
        ".yYYYy.......Z..",
        ".yYYYy......ZZZ.",
        ".yYYYy..........",
        ".yYYYYy...zz....",
        "..yYYYYy...z....",
        "..yYYYYYyyyzz...",
        "...yYYYYYYYy....",
        "....yyYYYYy.....",
        "......yyyy......",
        "................",
        "................",
    ], {"y": "d9b83a", "Y": "f8e88a", "Z": "ffffff", "z": "cfe3ff"}),
}


# ---------------------------------------------------------------- the blocks
def bed_boxes():
    """A round-ish nest of curled leaves with a moss mattress. Bone "pillow" shows at comfy level 1 and up,
    bone "blanket" at level 2 (the block's ants:comfy state)."""
    leaf = speckled(C["leaf"], [(C["leaf_dark"], 0.22), (C["leaf_light"], 0.15)], "leaf_bed_rim", top_light=8)
    moss = speckled(C["moss"], [(C["moss_light"], 0.3), (C["leaf"], 0.1)], "leaf_bed_moss", top_light=6)
    pillow = speckled(C["pillow"], [(C["pillow_shade"], 0.18)], "leaf_bed_pillow", top_light=4)
    blanket = speckled(C["blanket"], [(C["blanket_shade"], 0.2), (C["blanket_dot"], 0.12)], "leaf_bed_blanket", top_light=6)
    return [
        {"origin": (-8, 0, -8), "size": (16, 3, 2), "paint": leaf, "bone": "block"},
        {"origin": (-8, 0, 6), "size": (16, 3, 2), "paint": leaf, "bone": "block"},
        {"origin": (-8, 0, -6), "size": (2, 3, 12), "paint": leaf, "bone": "block"},
        {"origin": (6, 0, -6), "size": (2, 3, 12), "paint": leaf, "bone": "block"},
        {"origin": (-6, 0, -6), "size": (12, 2, 12), "paint": moss, "bone": "block"},
        {"origin": (-4, 2, 2), "size": (8, 2, 4), "paint": pillow, "bone": "pillow"},
        {"origin": (-6, 2, -6), "size": (12, 1, 7), "paint": blanket, "bone": "blanket"},
    ]


def jar_boxes():
    """A little glass jar with a cork lid, full of glowing fireflies."""
    glass = speckled(C["glass"], [(C["glow"], 0.16), (C["glow_dim"], 0.1)], "firefly_jar", top_light=6)
    lid = speckled(C["lid"], [], "firefly_jar_lid", top_light=10)
    return [
        {"origin": (-3, 0, -3), "size": (6, 7, 6), "paint": glass, "bone": "block"},
        {"origin": (-2, 7, -2), "size": (4, 1, 4), "paint": lid, "bone": "block"},
    ]


def write(BP, RP, write_json, write_text):
    by_key = {up["key"]: up for up in shop.UPGRADES}
    assert ROOM_KEY in by_key and COMFY_KEY in by_key, f"shop.py UPGRADES needs rows called {ROOM_KEY} and {COMFY_KEY}"
    assert by_key[ROOM_KEY]["kind"] == "colony" and len(by_key[ROOM_KEY]["levels"]) == 1
    # (the comfy level is saved on the player, so it also counts in a village bed far from the nest)
    assert by_key[COMFY_KEY]["kind"] == "self"
    assert len(by_key[COMFY_KEY]["levels"]) == len(BEDS) - 1, "one name in sleep.py BEDS for every comfy level, plus the plain bed"
    assert all(level["value"] > 1 for level in by_key[COMFY_KEY]["levels"]), "value = how many times faster you rest"

    boxes = bed_boxes()
    top = len(BEDS) - 1
    short = blocks.add(
        BP, RP, write_json, BED, "Leaf Bed", boxes, sound="grass", category="items",
        collision={"origin": [-8, 0, -8], "size": [16, 2, 16]},
        selection={"origin": [-8, 0, -8], "size": [16, 4, 16]},
        states={"ants:comfy": list(range(top + 1))},
        components={**NO_MINING, "minecraft:loot": EMPTY_LOOT, "minecraft:geometry": {
            "identifier": "geometry.ants.block.leaf_bed",
            "bone_visibility": {"pillow": "q.block_state('ants:comfy') >= 1", "blanket": "q.block_state('ants:comfy') >= 2"}}})
    _, width, height = blocks.texture(boxes)
    write_json(RP / f"models/blocks/{short}.geo.json", _bones_geometry(short, boxes, width, height))

    blocks.add(BP, RP, write_json, JAR, "Firefly Jar", jar_boxes(), sound="glass", category="items", light=JAR_LIGHT,
               components={**NO_MINING, "minecraft:loot": EMPTY_LOOT})

    write_text(BP / "scripts/sleep_table.js",
               "// MADE BY tools/make_ants.py from tools/ants/sleep.py - change it there, not here.\n"
               f"export const BED = {json.dumps(BED)}; // the leaf bed in the Resting Room (state ants:comfy 0 to {top})\n"
               f"export const JAR = {json.dumps(JAR)}; // the Resting Room's dim lamp\n"
               f"export const BEDS = {json.dumps(BEDS, indent=2)}; // what a bed is called at each comfy level\n"
               f"export const ROOM_KEY = {json.dumps(ROOM_KEY)}; // the Ant Shop upgrade that digs the Resting Room (shop.py)\n"
               f"export const COMFY_KEY = {json.dumps(COMFY_KEY)}; // the Ant Shop upgrade that makes beds comfy (shop.py)\n")


# ---------------------------------------------------------------- pictures to look at (no game needed)
def _iso(boxes, hide=(), size=320, scale=11.0):
    """A slanted view of a block made of boxes, every texture pixel drawn (bones in `hide` are left out)."""
    import math
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), (196, 214, 190, 255))
    d = ImageDraw.Draw(img)
    c, s = math.cos(math.radians(30)), math.sin(math.radians(30))

    def at(x, y, z):
        return (size / 2 + (x - z) * c * scale, size * 0.62 - y * scale + (x + z) * s * scale)

    def quad(points, colour, light):
        d.polygon([at(*p) for p in points], fill=tuple(int(v * light) for v in colour[:3]) + (255,))

    # a 16 x 16 shadow of the block's own square on the ground
    d.polygon([at(-8, 0, -8), at(8, 0, -8), at(8, 0, 8), at(-8, 0, 8)], fill=(176, 196, 170, 255))
    for b in sorted((b for b in boxes if b.get("bone") not in hide), key=lambda b: b["origin"][1] + b["size"][1] + (b["origin"][0] + b["origin"][2]) / 100):
        (x0, y0, z0), (w, h, dd), paint = b["origin"], b["size"], b["paint"]
        x1, y1, z1 = x0 + w, y0 + h, z0 + dd
        for i in range(int(w)):
            for j in range(int(dd)):
                quad([(x0 + i, y1, z0 + j), (x0 + i + 1, y1, z0 + j), (x0 + i + 1, y1, z0 + j + 1), (x0 + i, y1, z0 + j + 1)], paint("top", i, j, int(w), int(dd)), 1.0)
        for i in range(int(w)):
            for k in range(int(h)):
                quad([(x0 + i, y1 - k, z1), (x0 + i + 1, y1 - k, z1), (x0 + i + 1, y1 - k - 1, z1), (x0 + i, y1 - k - 1, z1)], paint("front", i, k, int(w), int(h)), 0.82)
        for j in range(int(dd)):
            for k in range(int(h)):
                quad([(x1, y1 - k, z0 + j), (x1, y1 - k, z0 + j + 1), (x1, y1 - k - 1, z0 + j + 1), (x1, y1 - k - 1, z0 + j)], paint("side_b", j, k, int(dd), int(h)), 0.68)
    return img


def preview(out_dir):
    """sleep.png: the leaf bed at its three comfy levels, the firefly jar, the three pictures and a map of the room. -> list of files"""
    from pathlib import Path
    from PIL import Image, ImageDraw
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cell = 320
    sheet = Image.new("RGBA", (cell * 4, cell * 2), (255, 255, 255, 255))
    d = ImageDraw.Draw(sheet)
    views = [(BEDS[0]["name"], _iso(bed_boxes(), hide=("pillow", "blanket"))), (BEDS[1]["name"], _iso(bed_boxes(), hide=("blanket",))),
             (BEDS[2]["name"], _iso(bed_boxes())), ("Firefly Jar", _iso(jar_boxes()))]
    for n, (name, img) in enumerate(views):
        sheet.paste(img, (n * cell, 0))
        d.text((n * cell + 8, 6), name, fill=(20, 40, 20, 255))
    for n, (name, draw) in enumerate(ICONS.items()):
        big = draw().resize((192, 192), Image.NEAREST)
        d.rectangle([n * 220 + 10, cell + 36, n * 220 + 210, cell + 236], fill=(72, 74, 84, 255))   # (shop buttons are dark)
        sheet.paste(big, (n * 220 + 14, cell + 40), big)
        d.text((n * 220 + 14, cell + 14), f"picture: {name}", fill=(20, 20, 20, 255))
    # the room from above: M wall, . moss floor, B leaf bed, J firefly jar, D doorway (the nursery is below)
    plan = ["MMMMM", "MBJBM", "MB.BM", "M...M", "MMDMM"]
    colours = {"M": "8a6a4f", ".": C["moss"], "B": C["leaf"], "J": C["glow"], "D": "c9b8a0"}
    x0, y0, k = 3 * 220 + 40, cell + 40, 40
    d.text((x0, cell + 14), "Resting Room from above (door to the nursery at the bottom)", fill=(20, 20, 20, 255))
    for r, row in enumerate(plan):
        for col, ch in enumerate(row):
            d.rectangle([x0 + col * k, y0 + r * k, x0 + col * k + k - 2, y0 + r * k + k - 2], fill=hexc(colours[ch]))
            d.text((x0 + col * k + 15, y0 + r * k + 13), ch, fill=(0, 0, 0, 255))
    sheet.save(out_dir / "sleep.png")
    return [out_dir / "sleep.png"]
