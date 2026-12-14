"""Picnic food: what the generator makes for the six meals in meals.py, the breakfast foods, the
dinner foods and the picnic. Loaded by tools/make_ants.py; the script side is scripts/meals.js.

    - one item per meal (you can eat it, it stacks to 64) with a hand-drawn 16x16 picture
    - a crafting recipe per meal (behavior_pack/recipes/meal_<key>.json); a breakfast food that is
      cooked instead gets furnace recipes (recipes/cook_<key>*.json: furnace, smoker and campfire)
    - the Picnic block (ants:picnic): a checked blanket with a basket, a burger on a plate and a drink
    - scripts/meals_table.js (what each meal is worth, how often a picnic has it) and the names

The numbers are in meals.py. The pictures are the grids below: one letter = one pixel, "." = see-through.
"""
import json

from . import blocks, entities
from .model import hexc, shade
from .icons import grid
from .meals import MEALS, BREAKFAST, DINNER, RECIPES_ALWAYS_KNOWN

PICNIC = "ants:picnic"
EMPTY_LOOT = "loot_tables/ants/empty.json"
RECIPE_FORMAT = "1.20.10"


# ---------------------------------------------------------------- item pictures
def _pic(rows, palette):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return lambda: grid(rows, {k: hexc(v) for k, v in palette.items()})


BUN = {"O": "8a4f1c", "b": "d9993f", "B": "eab860", "s": "fff1c4", "u": "b87428"}

ICONS = {
    # from the side: bun with seeds, lettuce, tomato, cheese, the patty, bun
    "hamburger": _pic([
        "................",
        "....OOOOOOOO....",
        "..OOBBsBBBBBOO..",
        ".OBBBBBBsBBbbbO.",
        ".OBsBBBBBBbsbbO.",
        "ObBBBBsBBbbbbbbO",
        "ObbbbbbbbbbbbbuO",
        "GgGGgGgGGgGgGGgG",
        ".gRrRRrRRrRRrRg.",
        ".YyyyyyyyyyyyyY.",
        "PppqppppqpppYppP",
        "PpqpppqppppqpppP",
        ".OPPPPPPPPPPPPO.",
        ".ObbbbbbbbbbbuO.",
        "..OuuuuuuuuuuO..",
        "...OOOOOOOOOO...",
    ], {**BUN, "g": "7fd051", "G": "3f9a2e", "r": "ef5a48", "R": "c4281f", "y": "ffd53d", "Y": "e8a41c",
        "p": "6e3c1f", "q": "8a5230", "P": "45230f"}),
    # a sausage in a bun with a wiggle of mustard
    "hot_dog": _pic([
        "................",
        "................",
        "................",
        "................",
        "...OOOOOOOOOO...",
        "..OBBBBBBBBBBO..",
        ".OBbbbbbbbbbbbO.",
        "SSssssssssssssSS",
        "SsmmssmmssmmsstS",
        "SsssmmssmmssmmtS",
        "SSttttttttttttSS",
        ".ObbbbbbbbbbbuO.",
        "..ObbbbbbbbuuO..",
        "...OOOOOOOOOO...",
        "................",
        "................",
    ], {**BUN, "s": "d9573a", "t": "b03c26", "S": "7d2415", "m": "ffd53d"}),
    # three crispy nuggets and a little pot of red dip
    "chicken_nuggets": _pic([
        "................",
        "....OOOOO.......",
        "...OhhnnnO......",
        "..OhnnnnnnO.....",
        "..OnnndnndO.OOO.",
        "..OnnnnndO.OhhnO",
        "...OddddO.OhnnnO",
        "....OOOO..OnnndO",
        ".OOOO.....OndnnO",
        "OhhnnO.....OddO.",
        "OhnnnnO.WWWWOO..",
        "OnndnndOWrrrrW..",
        "OnnnnddOWrRrrW..",
        ".OddddO.WwwwwW..",
        "..OOOO...WWWW...",
        "................",
    ], {"O": "8f5a14", "n": "e3a13c", "h": "f6c868", "d": "c27f24", "W": "c9c4b8", "w": "f4f1e8", "r": "e23b2e", "R": "ff7a66"}),
    # a slice, point down: crust on top, melted cheese, three slices of pepperoni
    "pizza_slice": _pic([
        "................",
        ".OOOOOOOOOOOOOO.",
        "OBBBBBBBBBBBBBbO",
        "ObbbbbbbbbbbbbuO",
        ".OTttttttttttTO.",
        ".EyyyRRyyyyyyyE.",
        "..EyRrrRyyYyyE..",
        "..EyRrrRyyyRRE..",
        "...EyRRyyyRrrE..",
        "...EyyyyYyRrE...",
        "....EyRRyyyRE...",
        "....EyRrRyyE....",
        ".....EyRRyE.....",
        ".....EyyyyE.....",
        "......EyyE......",
        ".......EE.......",
    ], {**BUN, "t": "e2482f", "T": "b53220", "y": "ffd53d", "Y": "ffe98a", "E": "d88a18", "r": "d8402c", "R": "9c2318"}),
    # a wooden bowl heaped with leaves, tomato and carrot
    "salad": _pic([
        "................",
        "................",
        "......gg..G.....",
        "...Gg.gLgGgg....",
        "..GgLGggrrgLgG..",
        ".GgggcgGrRgggLG.",
        ".gLgccggGggcgGg.",
        "GgrrGgLggGccggLG",
        "WWWWWWWWWWWWWWWW",
        "WvwwwwwwwwwwwwuW",
        ".WvwwwwwwwwwwuW.",
        ".WwwwwwwwwwwuuW.",
        "..WwwwwwwwwuuW..",
        "...WWuuuuuuWW...",
        ".....WWWWWW.....",
        "................",
    ], {"g": "62bd3f", "G": "2f8a2a", "L": "a6e36a", "r": "e8412f", "R": "ff8a72", "c": "ff9a1f",
        "W": "5e3a17", "w": "a8733a", "v": "c79556", "u": "865626"}),
    # a red carton stuffed with golden chips
    "french_fries": _pic([
        "................",
        "....f..f.f..f...",
        "...ff.ffFf.ff...",
        "...fFffFFffFf.f.",
        "..ffFfFfFfFFfff.",
        "..fFfFfFfFfFfFf.",
        "..fFfFfFfFfFfFf.",
        "..RRfFfFfFfFfRR.",
        "..RrRRRfFfRRRrR.",
        "..RrrrrRRRrrrtR.",
        "..RrrwwwwwrrrtR.",
        "...RrrwwwwrrtR..",
        "...RrrrrrrrrtR..",
        "...RrrrrrrrttR..",
        "....RRRRRRRRR...",
        "................",
    ], {"f": "ffd84a", "F": "e9a820", "R": "8f1a12", "r": "e23b2e", "t": "b92a20", "w": "fff1c4"}),
}

TOAST = {"O": "6b3d17", "C": "9a5a24", "t": "e0a552", "h": "f0c27a", "T": "b8732f", "y": "ffe066", "Y": "fff6b8"}
EGG = {"o": "c9c2b0", "W": "fbfaf3", "w": "ebe7da", "e": "d9b77c", "y": "f5a81c", "Y": "ffe07a", "d": "d98a10"}
MEAT = {"D": "5e1a12", "r": "b8402e", "R": "d9654a", "f": "f6dcc0", "F": "fff1e2", "b": "8a3a1c"}
LINK = {"O": "4a2410", "s": "a8552a", "S": "c97a44", "h": "e8a87a", "d": "7a3a18"}


def _bacon_rows():
    """Two wavy rashers of bacon: dark edge, red meat, a cream stripe of fat, meat, dark edge."""
    import math
    rows = [["."] * 16 for _ in range(16)]
    band = "DrfRD"
    for top, phase in ((1, 0.0), (8, 1.6)):
        for x in range(1, 15):
            y0 = top + round(1.3 * math.sin(x * 0.75 + phase))
            for i, ch in enumerate(band):
                if 0 <= y0 + i < 16:
                    rows[y0 + i][x] = ch
            if x % 4 == 2:          # a few crispy brown spots
                rows[y0 + 1][x] = "b"
    return ["".join(r) for r in rows]


def _sausage_rows():
    """Two plump sausages on a slant, joined by a little twist: shiny on top, darker underneath."""
    import math
    rows = [["."] * 16 for _ in range(16)]
    links = [((3.6, 12.4), (5.8, 10.2)), ((10.2, 5.8), (12.4, 3.6))]
    radius = 3.1
    for y in range(16):
        for x in range(16):
            px, py = x + 0.5, y + 0.5
            for (ax, ay), (bx, by) in links:
                dx, dy = bx - ax, by - ay
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
                cx, cy = ax + t * dx, ay + t * dy
                d = math.hypot(px - cx, py - cy)
                if d > radius:
                    continue
                side = ((px - cx) + (py - cy)) / max(d, 0.01)     # < 0: upper left (the light), > 0: lower right
                if d > radius - 0.9:
                    ch = "O"
                elif side < -0.5 and d > radius * 0.35:
                    ch = "h"
                elif side > 0.4 and d > radius * 0.3:
                    ch = "d"
                else:
                    ch = "s"
                if rows[y][x] == ".":      # (where the two links touch, the first one drawn wins: that is the twist)
                    rows[y][x] = ch
    return ["".join(r) for r in rows]


BREAKFAST_ICONS = {
    # a slice of golden toast with a pat of melting butter
    "toast": _pic([
        "................",
        "...OOOO..OOOO...",
        "..OCCCCOOCCCCO..",
        ".OChhhhCChhhhCO.",
        ".OChttttttttTCO.",
        ".OChttyyttttTCO.",
        ".OChtyYYytttTCO.",
        ".OChttyyttTttCO.",
        ".OChtttttttttCO.",
        ".OCtTtttttttTCO.",
        ".OCtttttTtttTCO.",
        ".OCttttttttttCO.",
        ".OCTtttTtttTTCO.",
        ".OCCCCCCCCCCCCO.",
        "..OOOOOOOOOOOO..",
        "................",
    ], TOAST),
    # a fried egg seen from above: wobbly white with a shiny yolk and a crispy edge
    "fried_egg": _pic([
        "................",
        "................",
        ".....ooooo......",
        "...ooWWWWWoo....",
        "..oWWWWWWWWWo...",
        "..oWWWWWWWWWWoo.",
        ".oeWWWdddWWWWWo.",
        ".oWWWdYYydWWWWo.",
        ".oWWWdYyyydWWo..",
        ".oWWWdyyyydWWo..",
        "..oWWWdddWWWWWo.",
        "..oeWWWWWWWWWWo.",
        "...owWWWWWWWeo..",
        ".....ooooooo....",
        "................",
        "................",
    ], EGG),
    "bacon": _pic(_bacon_rows(), MEAT),
    "sausage": _pic(_sausage_rows(), LINK),
    # a golden waffle from above: little square dents, a pat of butter and a run of syrup
    "waffle": _pic([
        "................",
        ".OOOOOOOOOOOOOO.",
        "OWWWWWWWWWWWWWWO",
        "OWddWddWddWddWWO",
        "OWddWddWddWddWWO",
        "OWWWWWyyyyWWWWWO",
        "OWddWdyYYyWddWWO",
        "OWddWdyYYyWddWWO",
        "OWWWWWyyyyWWWWWO",
        "OWddWddWddWssWWO",
        "OWddWddWddssdWWO",
        "OWWWWWWWWssWWWWO",
        "OWddWddWsdWddWWO",
        "OWWWWWWWWWWWWWWO",
        ".OOOOOOOOOOOOOO.",
        "................",
    ], {"O": "8a4f1c", "W": "eab860", "d": "c98a2e", "y": "ffe066", "Y": "fff6b8", "s": "8a3a12"}),
    # a golden, curved croissant cut open, with fried egg and bacon peeping out
    "breakfast_croissant": _pic([
        "................",
        "................",
        ".....OOOOOO.....",
        "...OOCCcCCcOO...",
        "..OCcCCcCCcCCO..",
        ".OCCcCCcCCcCCCO.",
        ".OcCCcCCcCCcCCO.",
        "OCWWyyWWWbbrbbCO",
        "OCWyYYyWbrrbrrCO",
        "OCbbrbrbbWWWbrCO",
        "OCCcCCcCCcCCcCCO",
        "OcCO.OCcCCO.OCcO",
        "OCO...OOOO...OCO",
        ".O............O.",
        "................",
        "................",
    ], {"O": "8a4f1c", "C": "e8a84a", "c": "c47a24", "W": "fbf6ea", "y": "f2b82a", "Y": "ffe066",
        "b": "b8462e", "r": "f0b8a0"}),
}
ICONS.update(BREAKFAST_ICONS)

DINNER_ICONS = {
    # a white plate heaped with noodles, red sauce on top and a green leaf
    "spaghetti": _pic([
        "................",
        "................",
        "......rRrg......",
        "....ooRrRRGgo...",
        "...onNrRrrRnNo..",
        "..onNnnrRRnNnno.",
        "..oNnnNNnrnNnNo.",
        ".onnNnnNnNNnnNno",
        ".WoNnNNnnNnnNoW.",
        "WwwooNnnNNnoowwW",
        "WwwwwoooooowwwwW",
        ".WwwwwwwwwwwwwW.",
        "..WWwwwwwwwwWW..",
        "....WWWWWWWW....",
        "................",
        "................",
    ], {"n": "f8dc7c", "N": "dba63a", "o": "a8741c", "r": "e2482f", "R": "a8281c", "g": "6cc24a", "G": "3f9a2e", "W": "b9b4a8", "w": "f4f1e8"}),
    # a plump golden chicken on a platter, two drumsticks in the air, carrots and greens round it
    "roast_chicken": _pic([
        "................",
        "...bb.....bb....",
        "...bB.....Bb....",
        "....O.....O.....",
        "...OcO.OOOcO....",
        "..OchcOhhhccOO..",
        ".OchhhhHHhccccO.",
        ".OchhHHhhccccdO.",
        ".OcchhhcccccddO.",
        ".OccccccccccddO.",
        "..OccccccccddO..",
        "gGgOOddddddOOoO.",
        "WgGgwOOOOOOwoOwW",
        ".WwwwwwwwwwwwwW.",
        "..WWWWWWWWWWWW..",
        "................",
    ], {"c": "dd8f2f", "h": "f2b25a", "H": "ffd9a0", "d": "a8601c", "O": "6b3a12", "b": "fbf6ea", "B": "d9d2c0",
        "g": "6cc24a", "G": "3f9a2e", "o": "ff9a1f", "W": "b9b4a8", "w": "f4f1e8"}),
    # a blue bowl of orange soup with bits of carrot, potato and peas, steaming
    "vegetable_soup": _pic([
        "................",
        "....s....s......",
        ".....s....s.....",
        "....s....s......",
        "................",
        "..BBBBBBBBBBBB..",
        ".BooooooooooooB.",
        "BooCCoopoGooCooB",
        "BoGoooCCoopoGooB",
        "BBoopooooGoCCoBB",
        "BhBBBBBBBBBBBBlB",
        ".BhbbbbbbbbbblB.",
        ".BbbbbbbbbbbllB.",
        "..BbbbbbbbbllB..",
        "...BBllllllBB...",
        ".....BBBBBB.....",
    ], {"B": "2a5682", "b": "5b9bd5", "h": "9cc8f0", "l": "3f7cb8", "o": "ee7b2c", "C": "ffc04a", "p": "fbeebf",
        "G": "7fd051", "s": "dfe4ea"}),
    # a red bowl with a creamy swirl of mash, a pat of butter melting on top and a sprinkle of green
    "mashed_potatoes": _pic([
        "................",
        "................",
        ".......yy.......",
        "......yYYy......",
        ".....mmyyMm.....",
        "....mMmmmmmMg...",
        "...mmmgMMmmmmm..",
        "..mMmmmmmmMMgm..",
        "..mmmMMmmmmmmm..",
        ".WWWWWWWWWWWWWW.",
        "WhwwwwwwwwwwwwuW",
        ".WhwwwwwwwwwwuW.",
        "..WwwwwwwwwwuW..",
        "...WWuuuuuuWW...",
        ".....WWWWWW.....",
        "................",
    ], {"m": "fdf6d8", "M": "e3d3a0", "y": "ffd53d", "Y": "fff3a8", "g": "5fb84a", "W": "8f1a12", "w": "e23b2e",
        "h": "ff8a72", "u": "b92a20"}),
    # a whole pie in its tin: golden criss-cross crust with red apple peeping through
    "apple_pie": _pic([
        "................",
        "................",
        "....OOOOOOOO....",
        "..OOCcCcCcCcOO..",
        ".OCcLLaLLaLLcCO.",
        ".OcLaLLaLLaLLcO.",
        "OCLLaLLaLLaLLaCO",
        "OcLaLLaLLaLLaLcO",
        "OCaLLaLLaLLaLLCO",
        ".OcLLaLLaLLaLcO.",
        ".OCcaLLaLLaLcCO.",
        "..OOCcCcCcCcOO..",
        "..TtOOOOOOOOtT..",
        "...TttttttttT...",
        "....TTTTTTTT....",
        "................",
    ], {"O": "8a4f1c", "C": "eab860", "c": "c98a2e", "L": "f2c872", "a": "c8401f", "T": "7d8088", "t": "c9ccd2"}),
}
ICONS.update(DINNER_ICONS)

LANG = [f"item.ants:{m['key']}={m['name']}" for m in MEALS + BREAKFAST + DINNER]


# ---------------------------------------------------------------- the picnic block
def _gingham(face, x, y, w, h):
    """Red and white checks, two pixels wide, the way a picnic blanket is woven."""
    if face not in ("top", "bottom"):
        return hexc("c22d26")
    tone = (x // 2) % 2 + (y // 2) % 2
    k = hexc(("f6f1e4", "ec8f86", "d8342c")[tone])
    return shade(k, -22) if face == "bottom" else k


def _wicker(face, x, y, w, h):
    k = hexc("c9963f") if (x + y) % 2 else hexc("a87428")
    if face == "top":      # the lid: two flaps with a dark line between them
        k = hexc("dcae58") if (x + y) % 2 else hexc("c9963f")
        if x == w // 2:
            k = hexc("8a5a2b")
    elif face == "bottom":
        k = shade(k, -25)
    elif y == 0:
        k = hexc("8a5a2b")  # the rim
    return k


def _burger(face, x, y, w, h):
    bun, seed, patty, leaf = hexc("d9993f"), hexc("fff1c4"), hexc("5a2f17"), hexc("7fd051")
    if face == "top":
        return seed if (x, y) in ((0, 1), (2, 0), (1, 2)) else shade(bun, 14)
    if face == "bottom":
        return shade(bun, -25)
    return (shade(bun, 8), leaf if x % 2 else patty, shade(bun, -10))[min(y, 2)]


def _cup(face, x, y, w, h):
    if face == "top":
        return hexc("ff9a1f")      # orange juice
    if face == "bottom":
        return hexc("c9c4b8")
    return hexc("e23b2e") if y == 1 else hexc("f4f1e8")


def picnic_boxes():
    plate = lambda face, x, y, w, h: hexc("c9c4b8") if face == "bottom" else hexc("f4f1e8")  # noqa: E731
    handle = hexc("8a5a2b")
    return [
        {"origin": (-8, 0, -8), "size": (16, 0.5, 16), "paint": _gingham},
        {"origin": (-6, 0.5, -6), "size": (7, 5, 5), "paint": _wicker},          # the basket...
        {"origin": (-6, 5.5, -4), "size": (1, 2, 1), "paint": handle},           # ...and its handle
        {"origin": (0, 5.5, -4), "size": (1, 2, 1), "paint": handle},
        {"origin": (-6, 7.5, -4), "size": (7, 1, 1), "paint": handle},
        {"origin": (1, 0.5, 1), "size": (6, 0.5, 6), "paint": plate},            # a plate with a burger on it
        {"origin": (2.5, 1, 2.5), "size": (3, 3, 3), "paint": _burger},
        {"origin": (-5, 0.5, 3), "size": (2, 3, 2), "paint": _cup},              # a cup of juice with a straw
        {"origin": (-4, 3.5, 4), "size": (0.5, 2, 0.5), "paint": hexc("3d8bd9")},
    ]


# ---------------------------------------------------------------- recipes and the script table
def recipe(meal):
    things = [{"item": "minecraft:" + name} for name in meal["made_from"]]
    return {"format_version": RECIPE_FORMAT, "minecraft:recipe_shapeless": {
        "description": {"identifier": f"ants:meal_{meal['key']}"},
        "tags": ["crafting_table"],
        "ingredients": things,
        "unlock": {"context": "AlwaysUnlocked"} if RECIPES_ALWAYS_KNOWN else things,
        "result": {"item": f"ants:{meal['key']}", "count": meal["makes"]}}}


COOK_TAGS = ["furnace", "smoker", "campfire", "soul_campfire"]


def cook_recipes(food):
    """One furnace recipe per thing it can be cooked from (furnace, smoker and campfire all use it)."""
    out = []
    for thing in food["cook"]:
        name = f"ants:cook_{food['key']}" + ("" if thing == food["cook"][0] else f"_from_{thing}")
        out.append((name, {"format_version": RECIPE_FORMAT, "minecraft:recipe_furnace": {
            "description": {"identifier": name}, "tags": COOK_TAGS,
            "input": "minecraft:" + thing, "output": f"ants:{food['key']}"}}))
    return out


def _row(m):
    return {"id": f"ants:{m['key']}", "key": m["key"], "name": m["name"], "food": m["food"], "hunger": m["hunger"],
            "picnic": m["picnic"], "madeFrom": [n.replace("_", " ") for n in m.get("made_from", [])], "makes": m.get("makes", 1)}


def table_js():
    rows = [_row(m) for m in MEALS]
    morning = [{**_row(m), "villager": m["villager"], "cook": [n.replace("_", " ") for n in m.get("cook", [])]} for m in BREAKFAST]
    return ("// MADE BY tools/make_ants.py from tools/ants/meals.py - change it there, not here.\n"
            f"export const MEALS = {json.dumps(rows, indent=2)};\n"
            f"export const BREAKFAST = {json.dumps(morning, indent=2)};\n"
            f"export const DINNER = {json.dumps([_row(m) for m in DINNER], indent=2)};\n"
            f"export const PICNIC_BLOCK = {json.dumps(PICNIC)};\n")


def write(BP, RP, write_json, write_text):
    for m in MEALS:
        assert m["key"] in ICONS, f"no picture for {m['key']}"
        write_json(BP / f"items/{m['key']}.json", entities.food_item(
            f"ants:{m['key']}", m["name"], f"ants_{m['key']}", m["hunger"], m["filling"], m["seconds"]))
        write_json(BP / f"recipes/meal_{m['key']}.json", recipe(m))
    keys = {m["key"] for m in MEALS}
    for m in BREAKFAST:
        assert m["key"] in ICONS and m["key"] not in keys, f"breakfast {m['key']}: no picture, or the same key as a meal"
        assert ("cook" in m) != ("made_from" in m), f"breakfast {m['key']}: give it cook OR made_from"
        write_json(BP / f"items/{m['key']}.json", entities.food_item(
            f"ants:{m['key']}", m["name"], f"ants_{m['key']}", m["hunger"], m["filling"], m["seconds"]))
        if "cook" in m:
            for name, data in cook_recipes(m):
                write_json(BP / f"recipes/{name.split(':')[1]}.json", data)
        else:
            write_json(BP / f"recipes/meal_{m['key']}.json", recipe(m))
    keys |= {m["key"] for m in BREAKFAST}
    for m in DINNER:
        assert m["key"] in ICONS and m["key"] not in keys, f"dinner {m['key']}: no picture, or the same key as another food"
        write_json(BP / f"items/{m['key']}.json", entities.food_item(
            f"ants:{m['key']}", m["name"], f"ants_{m['key']}", m["hunger"], m["filling"], m["seconds"]))
        write_json(BP / f"recipes/meal_{m['key']}.json", recipe(m))
    write_json(BP / EMPTY_LOOT, {"pools": []})
    blocks.add(BP, RP, write_json, PICNIC, "Picnic", picnic_boxes(), collision=False, sound="cloth",
               components={"minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6},
                           "minecraft:destructible_by_explosion": False, "minecraft:loot": EMPTY_LOOT})
    write_text(BP / "scripts/meals_table.js", table_js())
