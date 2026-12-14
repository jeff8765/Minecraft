"""Drinks and the Drink Room: everything the generator makes for them. The table of drinks is
drinks.py; the script side is scripts/drinks.js. Loaded by tools/make_ants.py.

    - one item per drink (you can drink it any time, or carry it home as food) and its picture
    - a crafting recipe for a drink with made_from in drinks.py (the juices, lemonade: recipes/drink_<key>.json)
    - the Drink Cooler block that stands in the Drink Room (it shows 0 to 4 drinks in the ice)
    - scripts/drinks_table.js: the table again, for the scripts

The room itself is dug by scripts/drinks.js when the "Drink Room" upgrade is bought in the Ant Shop
(the price is in shop.py).
"""
import json

from . import blocks, entities, shop
from .drinks import DRINKS, DRINK_SECONDS, STACK, COOLER_SHOWS, UPGRADE_KEY
from .icons import grid
from .jobs_gen import speckled, _bones_geometry, NO_MINING, EMPTY_LOOT
from .model import hexc
from .fruit import FRUITS

COOLER = "ants:drink_cooler"
RECIPE_FORMAT = "1.20.10"
DRINK_TAG = "ants:drink"        # every drink item has this tag (other scripts can ask item.hasTag)


# ---------------------------------------------------------------- pictures for the items
def _pic(rows, palette):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return lambda: grid(rows, {k: hexc(v) for k, v in palette.items()})


GLASS = {"g": "8fa9b8"}     # the outline of a glass
ICONS = {
    # a glass of fizzy brown cola with a blue straw (a plain glass: no brand, no logo)
    "drink_cola": _pic([
        "................",
        "...........sS...",
        "..........sS....",
        "..gggggggsSggg..",
        "..gFFFFFFsFFFg..",
        "..gcCCCCsCCCCg..",
        "..gcbCCCCCCbCg..",
        "..gcCCCCbCCCCg..",
        "...gcCbCCCCCg...",
        "...gcCCCCbCCg...",
        "...gcbCCCCCCg...",
        "...gcCCCbCCCg...",
        "....gCCCCCCg....",
        "....gggggggg....",
        "................",
        "................",
    ], {**GLASS, "F": "f3e6c8", "C": "4a2412", "c": "6e3b1f", "b": "c79a6a", "s": "2f6fd0", "S": "9cc8ff"}),
    # a glass of orange juice with a slice of orange on the rim
    "drink_orange_juice": _pic([
        "................",
        "...........oo...",
        "..........oOOo..",
        "..ggggggggoOOo..",
        "..gJJJJJJJJoog..",
        "..gjJJJJJJJJJg..",
        "..gjJJJJJJJJJg..",
        "..gjJJJJJJJJJg..",
        "...gjJJJJJJJg...",
        "...gjJJJJJJJg...",
        "...gjJJJJJJJg...",
        "...gjJJJJJJJg...",
        "....gJJJJJJg....",
        "....gggggggg....",
        "................",
        "................",
    ], {**GLASS, "J": "f79a2e", "j": "ffc978", "o": "d9731a", "O": "ffd08a"}),
    # a green juice box with a straw and a red apple on the front
    "drink_apple_juice": _pic([
        "................",
        ".........s......",
        "........s.......",
        "........s.......",
        "...GGGGGsGGGG...",
        "...GgggggggggD..",
        "...GggggtggggD..",
        "...GgggrrrgggD..",
        "...GggrRRRrggD..",
        "...GggrRRRrggD..",
        "...GgggrrrgggD..",
        "...GgggggggggD..",
        "...GwwwwwwwwwD..",
        "...GgggggggggD..",
        "...DDDDDDDDDDD..",
        "................",
    ], {"G": "2f6b24", "g": "6cc04a", "D": "24551c", "r": "b3151f", "R": "e8404a", "t": "6b4a2b", "w": "f4f7ee", "s": "e8c13a"}),
    # a glass of pale lemonade with ice cubes, a green straw and a slice of lemon
    "drink_lemonade": _pic([
        "................",
        "....Ss..........",
        ".....Ss...yyy...",
        "..ggggSsggyYYy..",
        "..gLLLLSsLyYYy..",
        "..gLiiLLSLLyyg..",
        "..gLiiLLLLLLLg..",
        "..gLLLLLLiiLLg..",
        "...gLLLLLiiLg...",
        "...gLLiiLLLLg...",
        "...gLLiiLLLLg...",
        "...gLLLLLLLLg...",
        "....gLLLLLLg....",
        "....gggggggg....",
        "................",
        "................",
    ], {**GLASS, "L": "f6e97a", "i": "fffdf0", "y": "d9b81a", "Y": "fff29a", "S": "2f8f3f", "s": "8fd49a"}),
    # a cup of purple smoothie with pink cream and a strawberry on top
    "drink_berry_smoothie": _pic([
        "................",
        ".......rl.......",
        "......rRRr......",
        ".....pprRpp.....",
        "....pPPPPPPp....",
        "...pPPwPPPPPp...",
        "..cccccccccccc..",
        "...cMMMMMMMMc...",
        "...cmMMMMMMMc...",
        "...cmMMbMMMMc...",
        "....cmMMMMbc....",
        "....cmMMMMMc....",
        "....cMMbMMMc....",
        ".....cccccc.....",
        "................",
        "................",
    ], {"P": "f9c4dc", "p": "e58ab5", "w": "ffffff", "M": "a8388a", "m": "cf6bb2", "b": "3b55c4", "c": "8fa9b8",
        "r": "b3151f", "R": "e8404a", "l": "55a83a"}),
    # a little carton of chocolate milk
    "drink_chocolate_milk": _pic([
        "................",
        "......WWWW......",
        "......wwww......",
        ".....WwwwwW.....",
        "....WwwwwwwW....",
        "...BBBBBBBBBB...",
        "...BbbbbbbbbD...",
        "...BbbbbbbbbD...",
        "...BccccccccD...",
        "...BcckkkkccD...",
        "...BccccccccD...",
        "...BbbbbbbbbD...",
        "...BbbbbbbbbD...",
        "...BbbbbbbbbD...",
        "...DDDDDDDDDD...",
        "................",
    ], {"B": "5c3a22", "b": "8f5f3a", "D": "3e2615", "c": "f3e6c8", "k": "5c3a22", "W": "b9bfc4", "w": "f7f7f2"}),
    # a glass of deep red cranberry juice with two cranberries on the rim
    "drink_cranberry_juice": _pic([
        "................",
        "...........rr...",
        "..........rRRr..",
        "..ggggggggrRRr..",
        "..gJJJJJJJJrrg..",
        "..gjJJJJJJJJJg..",
        "..gjJJJJJJJJJg..",
        "..gjJJJJbJJJJg..",
        "...gjJJJJJJJg...",
        "...gjJJbJJJJg...",
        "...gjJJJJJbJg...",
        "...gjJJJJJJJg...",
        "....gJJJJJJg....",
        "....gggggggg....",
        "................",
        "................",
    ], {**GLASS, "J": "a3122b", "j": "d4405a", "b": "6b0a18", "r": "7a0d1f", "R": "e0405a"}),
    # a cream carton of soy milk with a green top and a soybean pod on the front
    "drink_soy_milk": _pic([
        "................",
        "......WWWW......",
        "......wwww......",
        ".....WwwwwW.....",
        "....WwwwwwwW....",
        "...GGGGGGGGGG...",
        "...GggggggggH...",
        "...BbbbbbbbbD...",
        "...BbbbbbbbbD...",
        "...BbllllllbD...",
        "...BlPpPpPPlD...",
        "...BbllllllbD...",
        "...BbbbbbbbbD...",
        "...BbbbbbbbbD...",
        "...DDDDDDDDDD...",
        "................",
    ], {"B": "c9bd94", "b": "f6efd8", "D": "a89a70", "G": "3f7a22", "g": "7fbf4a", "H": "2d5a18",
        "l": "3f7a22", "P": "8fc95a", "p": "c8e89a", "W": "b9bfc4", "w": "f7f7f2"}),
    # a light blue carton of almond milk with an almond on the front
    "drink_almond_milk": _pic([
        "................",
        "......WWWW......",
        "......wwww......",
        ".....WwwwwW.....",
        "....WwwwwwwW....",
        "...BBBBBBBBBB...",
        "...BbbbbbbbbD...",
        "...BbbbbaabbD...",
        "...BbbbaAAabD...",
        "...BbbaAAAabD...",
        "...BbbaAAAabD...",
        "...BbbaAAabbD...",
        "...BbbbaabbbD...",
        "...BbbbbbbbbD...",
        "...DDDDDDDDDD...",
        "................",
    ], {"B": "3f78a8", "b": "9ccdee", "D": "2c5a80", "a": "6e3f1c", "A": "c48a52", "W": "b9bfc4", "w": "f7f7f2"}),
    # a glass of bright orange clementine juice with a little clementine on the rim
    "drink_clementine_juice": _pic([
        "................",
        "...........tl...",
        "..........oOOo..",
        "..ggggggggoOOo..",
        "..gJJJJJJJJoog..",
        "..gjJJJJJJJJJg..",
        "..gjJJJpJJJJJg..",
        "..gjJJJJJJJJJg..",
        "...gjJJJJJpJg...",
        "...gjJpJJJJJg...",
        "...gjJJJJJJJg...",
        "...gjJJJJpJJg...",
        "....gJJJJJJg....",
        "....gggggggg....",
        "................",
        "................",
    ], {**GLASS, "J": "ff8a1a", "j": "ffb85a", "p": "ffd08a", "o": "e0661a", "O": "ffa040", "t": "6b4a2b", "l": "3f8f2f"}),
    # a glass of red strawberry juice with a strawberry on the rim
    "drink_strawberry_juice": _pic([
        "................",
        "...........gg...",
        "..........rRRr..",
        "..ggggggggRyRr..",
        "..gJJJJJJJJrrg..",
        "..gjJJJJJJJJJg..",
        "..gjJJJJJJJJJg..",
        "..gjJJbJJJJJJg..",
        "...gjJJJJJbJg...",
        "...gjJJJJJJJg...",
        "...gjJbJJJJJg...",
        "...gjJJJJJJJg...",
        "....gJJJJJJg....",
        "....gggggggg....",
        "................",
        "................",
    ], {"g": "8fa9b8", "J": "d8232f", "j": "f05a64", "b": "a3121e", "r": "b3151f", "R": "e8404a", "y": "f6dc6a"}),
    # a pink carton of strawberry milk with a strawberry on the front
    "drink_strawberry_milk": _pic([
        "................",
        "......WWWW......",
        "......wwww......",
        ".....WwwwwW.....",
        "....WwwwwwwW....",
        "...BBBBBBBBBB...",
        "...BbbbbbbbbD...",
        "...BbbbllbbbD...",
        "...BbbrRRrbbD...",
        "...BbbRyRRbbD...",
        "...BbbRRyRbbD...",
        "...BbbbRRbbbD...",
        "...BbbbbbbbbD...",
        "...BbbbbbbbbD...",
        "...DDDDDDDDDD...",
        "................",
    ], {"B": "d86a98", "b": "f9c4dc", "D": "b04a78", "l": "3f8f2f", "r": "b3151f", "R": "e8404a", "y": "f6dc6a",
        "W": "b9bfc4", "w": "f7f7f2"}),
}
assert set(ICONS) == {"drink_" + d["key"] for d in DRINKS}, "every drink needs a picture called drink_<key>"


# ---------------------------------------------------------------- the Drink Cooler block
def cooler_boxes():
    """A blue cooler box full of ice. Bones drink1..drink4 are the drinks standing in the ice:
    the script shows as many as are kept, up to four (block state ants:drinks)."""
    blue = speckled("2f7fc4", [("2a6fae", 0.2), ("4a97d8", 0.12)], "cooler", top_light=10)
    rim = speckled("e9f1f6", [("cfdde6", 0.25)], "cooler_rim", top_light=4)
    ice = speckled("dff1ff", [("b9e0fa", 0.3), ("ffffff", 0.25)], "cooler_ice", top_light=6)
    grip = speckled("c8ced4", [("a9b1b8", 0.3)], "cooler_grip", top_light=6)
    out = [
        {"origin": (-7, 0, -6), "size": (14, 7, 12), "paint": blue, "bone": "block"},
        {"origin": (-7, 7, -6), "size": (14, 1, 12), "paint": rim, "bone": "block"},
        {"origin": (-6, 8, -5), "size": (12, 1, 10), "paint": ice, "bone": "block"},
        {"origin": (-8, 3, -2), "size": (1, 2, 4), "paint": grip, "bone": "block"},
        {"origin": (7, 3, -2), "size": (1, 2, 4), "paint": grip, "bone": "block"},
    ]
    spots = [(-5, 9, -4), (2, 9, 1), (2, 9, -4), (-5, 9, 1)]
    for i, (spot, drink) in enumerate(zip(spots, DRINKS), start=1):
        can = speckled(drink["can"], [], f"cooler_can{i}", top_light=30)
        out.append({"origin": spot, "size": (3, 4, 3), "paint": can, "bone": f"drink{i}"})
    return out


# ---------------------------------------------------------------- writing files
def drink_item(d):
    return entities.food_item(
        "ants:" + d["key"], d["name"], "ants_drink_" + d["key"], d["hunger"], saturation=0.3, seconds=DRINK_SECONDS,
        extra={
            "minecraft:max_stack_size": STACK,
            # (you can drink with a full tummy, and honeypot ants are never hungry)
            "minecraft:food": {"nutrition": d["hunger"], "saturation_modifier": 0.3, "can_always_eat": True},
            "minecraft:use_animation": "drink",
            "minecraft:tags": {"tags": ["minecraft:is_food", DRINK_TAG]},
        })


def _thing_name(thing):
    """ "ants:cranberry" -> "cranberry" (for the Ant Guide). """
    return thing.split(":")[-1].replace("_", " ")


def drink_recipe(d):
    known = {"ants:" + f["key"] for f in FRUITS}
    for thing in d["made_from"]:
        assert thing.startswith("minecraft:") or thing in known, f"{d['key']}: no such thing to make it from: {thing}"
    things = [{"item": thing} for thing in d["made_from"]]
    return {"format_version": RECIPE_FORMAT, "minecraft:recipe_shapeless": {
        "description": {"identifier": f"ants:drink_{d['key']}"},
        "tags": ["crafting_table"],
        "ingredients": things,
        "unlock": {"context": "AlwaysUnlocked"},
        "result": {"item": "ants:" + d["key"], "count": 1}}}


def write(BP, RP, write_json, write_text):
    assert any(up["key"] == UPGRADE_KEY for up in shop.UPGRADES), f"shop.py UPGRADES needs a row called {UPGRADE_KEY}"
    assert len(DRINKS) >= COOLER_SHOWS
    rows = []
    for d in DRINKS:
        assert d["level"] >= 1 and d["weight"] > 0, d["key"]
        write_json(BP / f"items/{d['key']}.json", drink_item(d))
        if d.get("made_from"):
            write_json(BP / f"recipes/drink_{d['key']}.json", drink_recipe(d))
        rows.append({"key": d["key"], "item": "ants:" + d["key"], "name": d["name"], "food": d["food"], "weight": d["weight"],
                     "effect": d["effect"], "level": d["level"], "seconds": d["seconds"], "say": d["say"], "about": d["about"],
                     "icon": f"textures/ants/items/drink_{d['key']}",
                     "madeFrom": [_thing_name(t) for t in d.get("made_from", [])]})

    boxes = cooler_boxes()
    short = blocks.add(
        BP, RP, write_json, COOLER, "Drink Cooler", boxes, sound="stone", category="items",
        collision={"origin": [-7, 0, -6], "size": [14, 9, 12]},
        states={"ants:drinks": list(range(COOLER_SHOWS + 1))},
        components={**NO_MINING, "minecraft:loot": EMPTY_LOOT, "minecraft:geometry": {
            "identifier": "geometry.ants.block.drink_cooler",
            "bone_visibility": {f"drink{i}": f"q.block_state('ants:drinks') >= {i}" for i in range(1, COOLER_SHOWS + 1)}}})
    # (blocks.add wrote a one-bone model; every drink needs a bone of its own so it can be hidden)
    _, width, height = blocks.texture(boxes)
    write_json(RP / f"models/blocks/{short}.geo.json", _bones_geometry(short, boxes, width, height))

    write_text(BP / "scripts/drinks_table.js",
               "// MADE BY tools/make_ants.py from tools/ants/drinks.py - change it there, not here.\n"
               f"export const DRINKS = {json.dumps(rows, indent=2)};\n"
               f"export const COOLER = {json.dumps(COOLER)}; // the block in the Drink Room\n"
               f"export const COOLER_SHOWS = {COOLER_SHOWS}; // most drinks the block can show (its ants:drinks state)\n"
               f"export const DRINK_TAG = {json.dumps(DRINK_TAG)}; // every drink item has this tag\n"
               f"export const UPGRADE_KEY = {json.dumps(UPGRADE_KEY)}; // the Ant Shop upgrade that unlocks drinks (shop.py)\n")
