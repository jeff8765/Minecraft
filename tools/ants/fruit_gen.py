"""Fruit: everything the generator makes for it. The table of fruit is fruit.py; the script side is
scripts/fruit.js. Loaded by tools/make_ants.py.

    - one item per fruit (you can eat it, carry it home, or plant it) and its picture
    - one plant block per fruit, with and without fruit on it
    - what a plant drops when it is bitten off
    - wild plants in new parts of the world (features and feature rules)
    - scripts/fruit_table.js: the table again, for the scripts
"""
import json

from . import blocks, entities
from .fruit import FRUITS, SOIL
from .icons import grid
from .jobs_gen import speckled
from .model import hexc, shade

# ---------------------------------------------------------------- things you can tune
GROW_CHECK_TICKS = (200, 400)   # a plant without fruit looks every 10 to 20 seconds whether it is time to grow some
BITE_SECONDS = {"low": 0.4, "mat": 0.4, "bush": 0.6, "melon": 0.8, "palm": 1.0, "tree": 1.2}    # how long it takes to bite a plant off
# ----------------------------------------------------------------------------------------

BARK = "7a5230"
BLOCK_FORMAT = "1.21.90"        # (needed for the script component that makes fruit grow back)


# ---------------------------------------------------------------- how the plants look
def _spots(shape):
    """(always there, only when ripe): lists of (origin, size, what) - what is leaf, bark, flower or fruit."""
    if shape == "low":      # strawberry: a low rosette of leaves, berries peeping out round the edge
        return ([((-6, 0, -6), (12, 2, 12), "leaf"), ((-4, 2, -4), (8, 2, 8), "leaf"), ((-1, 4, -1), (2, 1, 2), "flower")],
                [((5, 0, -2), (3, 3, 3), "fruit"), ((-8, 0, 1), (3, 3, 3), "fruit"),
                 ((-1, 0, 5), (3, 3, 3), "fruit"), ((0, 0, -8), (3, 3, 3), "fruit")])
    if shape == "mat":      # cranberry: a low mat with lots of little berries on top
        return ([((-7, 0, -7), (14, 3, 14), "leaf"), ((-5, 3, -5), (10, 2, 10), "leaf")],
                [((x, y, z), (2, 2, 2), "fruit") for x, y, z in (
                    (-6, 2, -6), (4, 2, -6), (-6, 2, 3), (4, 2, 4), (-1, 4, -1), (2, 4, 2), (-4, 4, 1), (6, 1, -1), (-8, 1, 0))])
    if shape == "bush":     # blueberry: a round bush on a short stem
        return ([((-1, 0, -1), (2, 3, 2), "bark"), ((-6, 2, -6), (12, 8, 12), "leaf"), ((-4, 10, -4), (8, 3, 8), "leaf")],
                [((x, y, z), (2, 2, 2), "fruit") for x, y, z in (
                    (5, 6, -3), (5, 4, 2), (-7, 5, -1), (-7, 7, 3), (-2, 5, 5), (2, 7, 5), (-3, 6, -7), (1, 4, -7),
                    (-1, 12, 1), (2, 12, -3))])
    if shape == "melon":    # honeydew, watermelon: a flat vine with a few leaves, and ONE big melon lying on it
        return ([((-7, 0, -7), (14, 1, 14), "leaf"), ((-7, 1, 2), (5, 2, 5), "leaf"), ((3, 1, -7), (4, 2, 4), "leaf"),
                 ((4, 1, 4), (3, 1, 3), "leaf"), ((-6, 1, -6), (2, 1, 2), "flower")],
                [((-4, 1, -4), (8, 7, 8), "fruit"), ((-1, 8, -1), (2, 1, 2), "bark")])
    if shape == "palm":     # banana: a tall green stem, big floppy leaves on top, a bunch of bananas hanging under them
        return ([((-1, 0, -1), (2, 15, 2), "bark"), ((-2, 14, -2), (4, 2, 4), "leaf"),
                 ((-8, 15, -1), (7, 1, 2), "leaf"), ((1, 15, -1), (7, 1, 2), "leaf"),
                 ((-1, 15, -8), (2, 1, 7), "leaf"), ((-1, 15, 1), (2, 1, 7), "leaf"),
                 ((-9, 13, -1), (2, 2, 2), "leaf"), ((7, 13, -1), (2, 2, 2), "leaf"),
                 ((-1, 13, -9), (2, 2, 2), "leaf"), ((-1, 13, 7), (2, 2, 2), "leaf")],
                [((x, y, z), (1, 4, 2), "fruit") for x, y, z in ((1, 9, -1), (2, 10, -1), (3, 11, 0), (1, 10, 1), (2, 11, 1))]
                + [((1, 13, -1), (2, 1, 2), "bark")])
    # a little tree (taller than one block; you can walk under and through it)
    return ([((-1, 0, -1), (2, 9, 2), "bark"), ((-7, 8, -7), (14, 9, 14), "leaf"), ((-5, 17, -5), (10, 4, 10), "leaf")],
            [((x, y, z), (3, 3, 3), "fruit") for x, y, z in (
                (3, 6, 2), (-5, 6, -4), (-3, 6, 4), (5, 10, -2), (-8, 12, 1), (-1, 11, 5), (1, 13, -8))])


def plant_boxes(f):
    leaf = speckled(f["leaf"], [(_darker(f["leaf"]), 0.25), (_lighter(f["leaf"]), 0.15)], f["key"] + "leaf")
    paints = {
        "leaf": leaf,
        "bark": speckled(BARK, [("5c3b1e", 0.25)], f["key"] + "bark", top_light=4),
        "flower": speckled("f7f7f2", [("f4d35e", 0.3)], f["key"] + "flower", top_light=0),
        "fruit": (_striped(f["fruit"], f["fruit_dots"]) if f.get("stripes")
                  else speckled(f["fruit"], [(f["fruit_dots"], 0.2)], f["key"] + "fruit", top_light=10)),
    }
    always, ripe = _spots(f["shape"])
    out = [{"origin": o, "size": s, "paint": paints[what], "bone": "plant"} for o, s, what in always]
    out += [{"origin": o, "size": s, "paint": paints[what], "bone": "fruit"} for o, s, what in ripe]
    return out


def _striped(colour, dark):
    """Painter: a watermelon's skin - dark stripes from top to bottom, a little wobbly."""
    def paint(face, x, y, w, h):
        stripe = (x + (1 if face in ("top", "bottom") and y % 4 == 1 else 0)) % 3 == 0
        k = hexc(dark if stripe else colour)
        if face == "top":
            k = shade(k, 10)
        elif face == "bottom" or y == h - 1:
            k = shade(k, -16)
        return k[:3] + (255,)
    return paint


def _mix(colour, other, part):
    a, b = hexc(colour), hexc(other)
    return "%02x%02x%02x" % tuple(round(a[i] * (1 - part) + b[i] * part) for i in range(3))


def _darker(colour):
    return _mix(colour, "000000", 0.25)


def _lighter(colour):
    return _mix(colour, "ffffff", 0.2)


def _geometry(short, boxes, width, height):
    bones = {}
    for b in boxes:
        bones.setdefault(b["bone"], []).append(
            {"origin": [float(v) for v in b["origin"]], "size": [float(v) for v in b["size"]], "uv": b["uv"]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ants.block.{short}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": 3, "visible_bounds_offset": [0, 0.75, 0]},
        "bones": [{"name": name, "pivot": [0, 0, 0], "cubes": cubes} for name, cubes in bones.items()]}]}


# ---------------------------------------------------------------- pictures for the items
def _pic(rows, palette):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return lambda: grid(rows, {k: hexc(v) for k, v in palette.items()})


GREEN = {"g": "2f6b24", "G": "55a83a", "t": "6b4a2b"}
ICONS = {
    "strawberry": _pic([
        "................",
        "......g..g......",
        "....gGgGGgGg....",
        ".....gGGGGg.....",
        "....rRgGGgRr....",
        "...rRRRRRRRRr...",
        "...RRyRRRyRRR...",
        "...RRRRyRRRRd...",
        "...RyRRRRRyRd...",
        "....RRRyRRRd....",
        "....RRRRRRRd....",
        ".....RyRRRd.....",
        ".....RRRRdd.....",
        "......RRdd......",
        ".......dd.......",
        "................",
    ], {**GREEN, "r": "b3151f", "R": "e02a35", "d": "8f0f18", "y": "f6dc6a"}),
    "blueberries": _pic([
        "................",
        "..........gg....",
        ".........gGGg...",
        "........gGGg....",
        ".....bbbbgg.....",
        "....bBBBBb......",
        "....bBkBBbbbb...",
        "....bBBBBbBBBb..",
        "..bbbbBBbBBkBb..",
        ".bBBBBbbbBBBBb..",
        ".bBkBBBb.bBBb...",
        ".bBBBBBb..bb....",
        ".bBBBBBb........",
        "..bBBBb.........",
        "...bbb..........",
        "................",
    ], {**GREEN, "b": "27357f", "B": "4560d0", "k": "1b2456"}),
    "lemon": _pic([
        "................",
        "...........gg...",
        "..........gGg...",
        "......yyyygg....",
        "....yyYYYYyy....",
        "...yYYYYYYYYy...",
        "..yYYwYYYYYYYy..",
        "..yYwYYYYYYYYy..",
        ".yyYYYYYYYYYYo..",
        "..yYYYYYYYYYYo..",
        "..yYYYYYYYYYoo..",
        "...yYYYYYYYoo...",
        "....yyYYYooo....",
        "......oooo......",
        "................",
        "................",
    ], {**GREEN, "y": "e0c020", "Y": "f8e64a", "w": "fff8b8", "o": "c79a12"}),
    "cranberry": _pic([
        "................",
        ".......t........",
        "......tt..gg....",
        ".....t.t.gGg....",
        "....t..t.gg.....",
        "...rr...t.......",
        "..rRRr..t.......",
        "..rRwRr.rr......",
        "..rRRRrrRRr.....",
        "...rrr.rRwRr....",
        "....rr.rRRRr....",
        "...rRRr.rrr.....",
        "...rRwRr........",
        "...rRRRr........",
        "....rrr.........",
        "................",
    ], {**GREEN, "r": "7d0f22", "R": "b81c38", "w": "e8798c"}),
    "clementine": _pic([
        "................",
        "........gg......",
        ".......tGGg.....",
        ".......t.gg.....",
        ".....ooooooo....",
        "....oOOOOOOOo...",
        "...oOOwOOOOOOo..",
        "...oOwOOOOOOOd..",
        "...oOOOOOOOOOd..",
        "...oOOOOOOOOOd..",
        "...oOOOOOOOOdd..",
        "...oOOOOOOOOdd..",
        "....oOOOOOOdd...",
        ".....oddddd.....",
        "................",
        "................",
    ], {**GREEN, "o": "d9731a", "O": "f79a2e", "w": "ffd08a", "d": "b85a10"}),
    # orange with a crease down the middle and a rosy cheek
    "apricot": _pic([
        "................",
        ".........gg.....",
        "........tGGg....",
        "........t.gg....",
        ".....oooooo.....",
        "....oAAAdAAAo...",
        "...oAAwAdAAAAo..",
        "...oAwAAdAAArd..",
        "...oAAAAdAArrd..",
        "...oAAAAdAArrd..",
        "...oAAAAAdArrd..",
        "...oAAAAAdArdd..",
        "....oAAAAAAdd...",
        ".....oddddd.....",
        "................",
        "................",
    ], {**GREEN, "o": "c9701a", "A": "f7a640", "w": "ffd9a0", "d": "b85f14", "r": "ee6a3a"}),
    # a whole green guava, and in front of it half of one: pink inside, with pale seeds
    "guava": _pic([
        "................",
        "......t.........",
        ".....ggg........",
        "...ggGGGgg......",
        "..gGGwGGGGg.....",
        "..gGwGGGGGg.....",
        ".gGGGGGGGGGg....",
        ".gGGGGGccccccc..",
        ".gGGGGcPPPPPPPc.",
        "..gGGcPPsPPsPPPc",
        "..gGGcPPPppPPPPc",
        "...ggcPsPppPsPPc",
        ".....cPPPPPPPPPc",
        "......cPPsPPPPc.",
        ".......ccccccc..",
        "................",
    ], {"t": "6b4a2b", "g": "6f9a2e", "G": "a9cf52", "w": "dff09a", "c": "8fb53e", "P": "f28a9a", "p": "f7b3bd", "s": "f6e3b0"}),
    # red at the stalk end, through orange, to yellow
    "mango": _pic([
        "................",
        "..........tgg...",
        ".........tgGGg..",
        "......rrrr.gg...",
        "....rrRRRRrr....",
        "...rRRRROOOOr...",
        "..rRRwROOOOOOo..",
        "..rRwROOOOYYYo..",
        "..rRROOOOYYYYo..",
        "..rROOOOYYYYYo..",
        "...oOOOYYYYYYo..",
        "...oOOYYYYYYo...",
        "....oYYYYYYo....",
        ".....oooooo.....",
        "................",
        "................",
    ], {**GREEN, "r": "a82a1c", "R": "e2482f", "O": "f58a1f", "Y": "f8c93a", "o": "c98a12", "w": "ffb8a0"}),
    # a bunch of three yellow bananas
    "banana": _pic([
        "................",
        "............tt..",
        "...........tt...",
        "..........ty....",
        ".........yYy....",
        "........yYYyd...",
        ".......yYYyYd...",
        "......yYYyYYd...",
        "....yyYYyYYd....",
        "..yyYYYyYYYd....",
        ".yYYYYyYYYd.....",
        "yYYYYyYYYdd.....",
        "kYYYyYYddd......",
        ".kddyddd........",
        "..kdddd.........",
        "................",
    ], {"t": "6b4a2b", "y": "e0b81f", "Y": "f6dc4a", "d": "c79a1a", "k": "4a3a12"}),
    # a round, pale green melon
    "honeydew": _pic([
        "................",
        ".......tt.......",
        "......tt........",
        "....hhhhhhh.....",
        "...hHHHHHHHhh...",
        "..hHHwwHHHHHHh..",
        "..hHwwHHHnHHHd..",
        ".hHHwHHHHHHHHHd.",
        ".hHHHHnHHHHHnHd.",
        ".hHHHHHHHHHHHHd.",
        ".hHnHHHHHnHHHdd.",
        "..hHHHHHHHHHHd..",
        "..hHHHnHHHHddd..",
        "...hhHHHHHddd...",
        ".....ddddddd....",
        "................",
    ], {"t": "6b4a2b", "h": "a9c47a", "H": "d6e8a6", "w": "f4fadc", "n": "c2d890", "d": "8fae62"}),
    # a big dark green melon with stripes
    "watermelon": _pic([
        "................",
        "................",
        ".........tt.....",
        "....gggggtgg....",
        "..ggGdGGdGGdgg..",
        ".gGGdGGdGGGdGGg.",
        ".gGwdGGdGGGdGGg.",
        "gGwGdGGdGGGdGGGg",
        "gGGGdGGdGGGdGGGg",
        "gGGGdGGdGGGdGGGg",
        ".gGGdGGdGGGdGGg.",
        ".gGGdGGdGGGdGGg.",
        "..ggGdGGdGGdgg..",
        "....gggggggg....",
        "................",
        "................",
    ], {"t": "6b4a2b", "g": "174a1e", "G": "3f9a3a", "d": "1f6a2a", "w": "8fd08a"}),
}


# ---------------------------------------------------------------- writing files
def _loot(item, low, high):
    return {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": item, "weight": 1, "functions": [
        {"function": "set_count", "count": {"min": low, "max": high}}]}]}]}


def _wild(BP, write_json, f):
    """A little patch of this plant in new chunks of the right biomes (already-explored land does not change).
    "patch" in fruit.py is about how many plants: twice that many tries, and tries on bad ground fail."""
    key, plant = f["key"], "ants:" + f["plant"]
    write_json(BP / f"features/fruit_{key}_single.json", {"format_version": "1.21.10", "minecraft:single_block_feature": {
        "description": {"identifier": f"ants:fruit_{key}_single"},
        "places_block": {"name": plant, "states": {"ants:ripe": 1}},
        "enforce_placement_rules": False, "enforce_survivability_rules": False,
        "may_attach_to": {"bottom": SOIL}, "may_replace": ["minecraft:air", "minecraft:short_grass", "minecraft:fern"]}})
    write_json(BP / f"feature_rules/fruit_{key}_rule.json", {"format_version": "1.13.0", "minecraft:feature_rules": {
        "description": {"identifier": f"ants:fruit_{key}_rule", "places_feature": f"ants:fruit_{key}_single"},
        "conditions": {"placement_pass": "surface_pass", "minecraft:biome_filter": [{"any_of": [
            {"test": "has_biome_tag", "operator": "==", "value": b} for b in f["biomes"]]}]},
        # (all the tries of one chunk land close together, so the plants stand in a little patch)
        "distribution": {"iterations": f["patch"] * 2, "scatter_chance": round(100.0 / f["chunks"], 2), "coordinate_eval_order": "xzy",
                         "x": {"distribution": "uniform", "extent": [5, 11]}, "z": {"distribution": "uniform", "extent": [5, 11]},
                         "y": "query.heightmap(variable.worldx, variable.worldz)"}}})


def write(BP, RP, write_json, write_text):
    rows = []
    for f in FRUITS:
        key, item, plant = f["key"], "ants:" + f["key"], "ants:" + f["plant"]
        low, high = f["pick"]

        # the fruit
        write_json(BP / f"items/{key}.json", entities.food_item(
            item, f["name"], f"ants_{key}", f["hunger"], saturation=0.3, seconds=f["eat_seconds"],
            extra={"minecraft:block_placer": {"block": plant, "use_on": SOIL}}))

        # the plant: bitten off, it drops its fruit (and always at least one, so you can plant it again)
        write_json(BP / f"loot_tables/ants/fruit/{key}_bare.json", _loot(item, 1, 1))
        write_json(BP / f"loot_tables/ants/fruit/{key}_ripe.json", _loot(item, low, high))
        boxes = plant_boxes(f)
        short = blocks.add(
            BP, RP, write_json, plant, f["plant_name"], boxes, collision=False, sound="grass", fmt=BLOCK_FORMAT,
            states={"ants:ripe": [0, 1]},
            components={
                "minecraft:geometry": {"identifier": f"geometry.ants.block.{f['plant']}",
                                       "bone_visibility": {"fruit": "q.block_state('ants:ripe') == 1"}},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": BITE_SECONDS[f["shape"]]},
                "minecraft:loot": f"loot_tables/ants/fruit/{key}_bare.json",
                "minecraft:placement_filter": {"conditions": [{"allowed_faces": ["up"], "block_filter": SOIL}]},
                "minecraft:tick": {"interval_range": list(GROW_CHECK_TICKS), "looping": True},
                "ants:fruit_plant": {},
            },
            permutations=[{"condition": "q.block_state('ants:ripe') == 1", "components": {
                "minecraft:loot": f"loot_tables/ants/fruit/{key}_ripe.json"}}])
        # (blocks.add wrote a one-bone model; the fruit needs a bone of its own so it can be hidden)
        _, width, height = blocks.texture(boxes)
        write_json(RP / f"models/blocks/{short}.geo.json", _geometry(short, boxes, width, height))

        _wild(BP, write_json, f)
        rows.append({"key": key, "item": item, "plant": plant, "name": f["name"], "many": f["many"],
                     "plantName": f["plant_name"], "food": f["food"], "pick": [low, high], "sour": bool(f.get("sour"))})

    check = sum(GROW_CHECK_TICKS) / 2 / 20
    write_text(BP / "scripts/fruit_table.js",
               "// MADE BY tools/make_ants.py from tools/ants/fruit.py - change it there, not here.\n"
               f"export const FRUITS = {json.dumps(rows, indent=2)};\n"
               f"export const SOIL = {json.dumps(SOIL)};\n"
               f"export const GROW_CHECK = {check}; // seconds between a plant's growth checks (fruit_gen.py)\n")
