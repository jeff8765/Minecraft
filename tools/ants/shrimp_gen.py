"""Billy Bob's Normal-Sized Shrimp: the pictures and the food. The table (the meals, the trays, the shack,
where it turns up) is shrimp.py; the building, the tray blocks and the world files are made by
restaurants_gen.py, which asks THIS file what a shrimp restaurant's things look like; the game side is
scripts/restaurants.js. Loaded by tools/make_ants.py.

    - one item per shrimp meal (you can eat it, it stacks to 64) with a hand-drawn 16x16 picture
    - a crafting recipe per meal that has a made_from (behavior_pack/recipes/meal_<key>.json)
    - what is on each tray (food_boxes), the fryer and the shack spot (grill_boxes, seed_boxes)
    - Billy Bob's clothes (cook_colour): the cook's model with another skin

The numbers are in shrimp.py. The pictures are the grids below: one letter = one pixel, "." = see-through.
Pictures without the game: python tools/preview_ant_shrimp.py <folder>
"""
from . import bosses_gen, entities
from .icons import grid
from .jobs_gen import speckled
from .model import hexc, shade
from .shrimp import MEALS

RECIPE_FORMAT = "1.20.10"
RECIPES_ALWAYS_KNOWN = True      # in the recipe book from the start (like the picnic meals)
TRAY_COLOUR = "3f8fd0"           # Billy Bob's trays are sea blue (the Burger Bar's are teal)


# ---------------------------------------------------------------- item pictures
def _pic(rows, palette):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return lambda: grid(rows, {k: hexc(v) for k, v in palette.items()})


# a cooked shrimp: O outline, p shell, P the light rings, t tail, e eye, a feelers and legs
PINK = {"O": "a8402c", "p": "f58a72", "P": "ffc2ae", "t": "e2482f", "T": "ff8a72", "e": "1b1b1b", "a": "ff9a1f"}
# fried in crumbs: n crumb, h light crumb, d dark crumb, K outline
GOLD = {"K": "8f5a14", "n": "e3a13c", "h": "f6c868", "d": "c27f24"}
BUN = {"B": "8a4f1c", "b": "d9993f", "c": "eab860", "s": "fff1c4", "u": "b87428"}

ICONS = {
    # one shrimp, curled up: head and feelers top right, the tail fan bottom left
    "shrimp": _pic([
        "................",
        "............a..a",
        ".....OOOOO...aa.",
        "...OOpPpPpOO.a..",
        "..OpPpPpPpPpOa..",
        ".OpPpOOOOpPpeO..",
        ".OPpO....OppppO.",
        ".OpPO.....OOOO..",
        ".OPpO....a.a....",
        ".OpPpO....a.a...",
        "..OpPpOO........",
        "..OOpPpPO.......",
        ".Ot.OOpPO.......",
        "OtTtO.OO........",
        "OttO............",
        ".OO.............",
    ], PINK),
    # two shrimp in golden crumbs, their pink tails left bare
    "fried_shrimp": _pic([
        "................",
        "....KKKKK.......",
        "..KKhnhnhKK.....",
        ".KhnhnndnhnK....",
        ".KnhKKKKKnhK....",
        ".KhnK...KnnK....",
        ".KndK....KK.....",
        "..KnhK....KKKK..",
        ".OtKnK..KKhnhnK.",
        "OtTtK..KhnhndnhK",
        "OttO...KnhKKKnnK",
        ".OO....KhnK..KK.",
        ".......KndK.....",
        "......OtKnhK....",
        ".....OtTtKK.....",
        ".....OttO.......",
    ], {**PINK, **GOLD}),
    # three shrimp on a wooden stick
    "shrimp_skewer": _pic([
        "..............ww",
        ".............ww.",
        "..........OOOw..",
        ".........OpPpO..",
        ".........OPwPO..",
        "......OOOwpPO...",
        ".....OpPpwOO....",
        ".....OPpwPO.....",
        "..OOOOpwPpO.....",
        ".OpPpOwOOO......",
        ".OPpPwPO........",
        ".OpPwPpO........",
        "..OwOOO.........",
        "..ww............",
        ".ww.............",
        "ww..............",
    ], {**PINK, "w": "c9963f"}),
    # a striped paper tub heaped with little golden shrimp
    "popcorn_shrimp": _pic([
        "................",
        "....KK...KK.....",
        "...KhnK.KhnKKK..",
        "..KKnnKKKnnKhnK.",
        ".KhnKKhnhKKKndK.",
        ".KndKhnnndKhnK..",
        "..KKKKnddKKnnK..",
        "..RRWWRRWWRRWW..",
        "..RrWwRrWwRrWw..",
        "..RrWwRrWwRrWw..",
        "...rWwRrWwRrW...",
        "...rWwRrWwRrW...",
        "...rWwRrWwRrW...",
        "....WwRrWwRr....",
        "....RRWWRRWW....",
        "................",
    ], {**GOLD, "R": "b92a20", "r": "e23b2e", "W": "c9c4b8", "w": "f4f1e8"}),
    # a burger with a crispy shrimp in it: the pink tail pokes out of the side
    "shrimp_burger": _pic([
        "................",
        "....BBBBBBBB....",
        "..BBccsccccBBB..",
        ".BccccccsccbbbB.",
        ".BcsccccccbsbbB.",
        "BbccccsccbbbbbbB",
        "BbbbbbbbbbbbbbuB",
        "GgGGgGgGGgGgGGgG",
        ".KhnhnhnhnhnhKOO",
        ".KnhndnhnhdnhOtT",
        ".WwwwwwwwwwwwWOt",
        ".BBBBBBBBBBBBBBO",
        ".BbbbbbbbbbbbuB.",
        "..BuuuuuuuuuuB..",
        "...BBBBBBBBBB...",
        "................",
    ], {**BUN, **GOLD, "g": "7fd051", "G": "3f9a2e", "W": "c9c4b8", "w": "f4f1e8", "O": "a8402c", "t": "e2482f", "T": "ff8a72"}),
    # a blue bowl of orange soup, a shrimp tail sticking out, steam curling up
    "shrimp_soup": _pic([
        "....s....s......",
        ".....s....s.....",
        "....s....s......",
        "..........OO....",
        ".........OtTO...",
        "..DDDDDDDOttODD.",
        ".DooooooOpPpOooD",
        "DooyooGooOpOoyoD",
        "DoGooooyooooGooD",
        "DDooyoooooGoooDD",
        "DhDDDDDDDDDDDDlD",
        ".DhbbbbbbbbbblD.",
        ".DbbbbbbbbbbllD.",
        "..DbbbbbbbbllD..",
        "...DDllllllDD...",
        ".....DDDDDD.....",
    ], {**PINK, "D": "2a5682", "b": "5b9bd5", "h": "9cc8f0", "l": "3f7cb8", "o": "f08a3c", "y": "ffc04a", "G": "7fd051", "s": "dfe4ea"}),
    # a white bowl heaped with golden rice, peas and carrot, and a shrimp on top
    "shrimp_fried_rice": _pic([
        "................",
        "......OOOO......",
        ".....OpPpPOa....",
        "....OPpOOpeOa...",
        "...iOpOiyOOOi...",
        "..iyiOOyicyigi..",
        ".iygiyiiyiiyiyi.",
        ".yiiyicyigiyiiy.",
        "WWWWWWWWWWWWWWWW",
        "WhwwwwwwwwwwwwuW",
        ".WhwwwwwwwwwwuW.",
        ".WwwwwwwwwwwuuW.",
        "..WwwwwwwwwuuW..",
        "...WWuuuuuuWW...",
        ".....WWWWWW.....",
        "................",
    ], {**PINK, "i": "fbf3d0", "y": "f2cf6a", "g": "5fb84a", "c": "ff8a1f", "W": "8d9199", "w": "f4f4f0", "h": "ffffff", "u": "c9ccd2"}),
    # the platter: a big plate with ONE whole shrimp on it, a slice of lemon and a leaf
    "shrimp_platter": _pic([
        "................",
        "................",
        "..........a...a.",
        "....OOOOOO.a.a..",
        "..OOpPpPpPOOa...",
        ".OpPpPpPpPpPeO..",
        ".OPpOOOOOOpppO..",
        ".OpPO.gg..OOO.L.",
        ".OPpPOgGg...LyL.",
        "OtOpPpOO...LyYyL",
        "tTtOOOOO....LLL.",
        "WWWWWWWWWWWWWWWW",
        "WhwwwwwwwwwwwwuW",
        ".WWwwwwwwwwwwWW.",
        "...WWWWWWWWWW...",
        "................",
    ], {**PINK, "g": "5fb84a", "G": "2f8a2a", "L": "c9a21c", "y": "ffe45a", "Y": "fff3a8", "W": "8d9199", "w": "f4f4f0", "h": "ffffff", "u": "c9ccd2"}),
}

LANG = [f"item.ants:{m['key']}={m['name']}" for m in MEALS]


# ---------------------------------------------------------------- what is on the trays
def flat(colour, top=10, bottom=-22):
    k = hexc(colour)
    return lambda face, x, y, w, h: shade(k, top if face == "top" else bottom if face == "bottom" else 0)


SHELL, TAIL, CRUMB = "f58a72", "e2482f", "e3a13c"


def _shell(seed="shell"):
    """Shrimp pink, with the pale rings of its shell."""
    return speckled(SHELL, [("ffc2ae", 0.3), ("e87560", 0.12)], seed)


def _crumb(seed="crumb"):
    return speckled(CRUMB, [("f6c868", 0.25), ("c27f24", 0.2)], seed)


def _stripes(face, x, y, w, h):
    """A red and white paper tub."""
    if face in ("top", "bottom"):
        return hexc("f4f1e8") if face == "top" else hexc("b92a20")
    return hexc("e23b2e") if x % 2 == 0 else hexc("f4f1e8")


def food_boxes(meal):
    """The food on a tray, as little boxes: (origin, size, painter). To an ant every one of these is a mountain of
    food: the things stand taller than the Burger Bar's (the cook's lid hides the food, so it may stick out)."""
    pink, gold, tail = _shell(), _crumb(), flat(TAIL)
    if meal == "shrimp":          # a blue bucket with shrimp heaped in it
        return [((-3, 1, -3), (6, 5, 6), flat("4a90d9")), ((-3.5, 6, -3.5), (7, 1, 7), flat("9cc8f0")),
                ((-2, 7, -2), (2, 3, 2), pink), ((1, 7, 0), (2, 2, 2), pink), ((-1, 7, 1), (2, 2, 2), _shell("shell2")),
                ((-2, 10, -2), (1, 1, 1), tail), ((2, 9, 1), (1, 1, 1), tail)]
    if meal == "fried_shrimp":    # three golden curls on a paper mat, tails left pink
        return [((-4, 1, -3), (8, 0.5, 6), flat("f4f1e8")),
                ((-3, 1.5, -2), (3, 2, 2), gold), ((0, 1.5, 0), (3, 2, 2), gold), ((-3, 1.5, 1), (3, 2, 2), _crumb("crumb2")),
                ((-4, 1.5, -2), (1, 1, 1), tail), ((3, 1.5, 0), (1, 1, 1), tail), ((-4, 1.5, 1), (1, 1, 1), tail)]
    if meal == "shrimp_skewer":   # two sticks with three shrimp on each
        out = []
        for z in (-2.5, 1.5):
            out.append(((-5.5, 2, z + 0.5), (11, 0.5, 0.5), flat("c9963f")))
            out += [((x, 1, z), (2, 2.5, 1.5), _shell(f"skewer{x}{z}")) for x in (-4, -1, 2)]
        return out
    if meal == "popcorn_shrimp":  # a striped tub, heaped
        return [((-2.5, 1, -2.5), (5, 4, 5), _stripes),
                ((-2, 5, -2), (2, 1.5, 2), gold), ((0, 5, 0), (2, 2, 2), gold), ((-2, 5, 0.5), (1.5, 1, 1.5), _crumb("crumb2")),
                ((0.5, 5, -2), (1.5, 1, 1.5), _crumb("crumb3")), ((-1, 6.5, -1), (1.5, 1, 1.5), gold),
                ((3.5, 1, 1), (1.5, 1, 1.5), gold), ((-4.5, 1, -1), (1.5, 1, 1.5), _crumb("crumb2"))]     # two that fell out
    if meal == "shrimp_burger":   # bun, lettuce, a crispy shrimp (its tail pokes out), bun
        bun = "d9993f"
        return [((-3, 1, -3), (6, 2, 6), flat(bun)), ((-3.5, 3, -3.5), (7, 1, 7), speckled("6cc24a", [("a6e36a", 0.25)], "leaf")),
                ((-3, 4, -3), (6, 1.5, 6), gold), ((3, 4, -1), (2, 1, 2), tail),
                ((-3, 5.5, -3), (6, 2, 6), speckled(bun, [("fff1c4", 0.12)], "bun"))]
    if meal == "shrimp_soup":     # a blue bowl, orange soup, one tail sticking out
        return [((-3, 1, -3), (6, 3, 6), flat("5b9bd5")), ((-3.5, 4, -3.5), (7, 0.5, 7), flat("2a5682")),
                ((-2.5, 4, -2.5), (5, 0.6, 5), speckled("f08a3c", [("ffc04a", 0.15), ("7fd051", 0.08)], "soup", top_light=0)),
                ((0, 4.5, -1), (1.5, 2, 1.5), pink), ((0.25, 6.5, -0.75), (1, 1, 1), tail)]
    if meal == "shrimp_fried_rice":   # a white bowl, a heap of rice, a shrimp on top
        rice = speckled("fbf3d0", [("f2cf6a", 0.3), ("5fb84a", 0.08), ("ff8a1f", 0.08)], "rice")
        return [((-3, 1, -3), (6, 3, 6), flat("f4f4f0")), ((-2.5, 4, -2.5), (5, 1.5, 5), rice), ((-1.5, 5.5, -1.5), (3, 1, 3), rice),
                ((-1, 6.5, -1), (2, 1, 2), pink), ((1, 6.5, -0.5), (1, 1, 1), tail)]
    if meal == "shrimp_platter":  # ONE shrimp, as long as the whole plate
        return [((-5.5, 1, -4.5), (11, 0.5, 9), flat("f4f4f0")),
                ((-4, 1.5, -3), (8, 3, 3), pink), ((-4, 1.5, 0), (3, 3, 2), _shell("curl")), ((-1, 1.5, 0.5), (2, 2, 1.5), _shell("curl2")),
                ((3.5, 2, -2.5), (1.5, 2, 2), _shell("head")), ((4.5, 4, -2), (0.5, 2, 0.5), flat("ff9a1f")), ((4.5, 4, -1), (0.5, 2, 0.5), flat("ff9a1f")),
                ((1, 1.5, 1.5), (2, 1.5, 1.5), tail),
                ((2.5, 1.5, 2), (2, 1, 2), flat("ffe45a"))]                                     # a slice of lemon
    raise KeyError(meal)


# ---------------------------------------------------------------- the fryer and the shack spot
def _fryer_side(face, x, y, w, h):
    steel = speckled("b8bcc4", [("d3d6dc", 0.2), ("9a9ea8", 0.15)], "fryer")(face, x, y, w, h)
    if face in ("top", "bottom"):
        return steel
    if y in (2, 3) and x in (3, 4, 11, 12):           # two knobs
        return hexc("2b2b2b")
    if y in (2, 3) and x in (7, 8):                   # a little pink light: the oil is hot
        return hexc("ff7a66")
    if 6 <= y <= 9 and 2 <= x <= w - 3:               # a blue panel with a wave on it
        return hexc("9cc8f0") if (x + (1 if y in (7, 8) else 0)) % 4 < 2 and y in (7, 8) else hexc("3f8fd0")
    return steel


def grill_boxes():
    """Billy Bob's fryer: two tubs of bubbling oil with a basket of shrimp in each."""
    oil = speckled("c9912c", [("e8b84a", 0.25), ("a8741c", 0.2)], "oil", top_light=0)
    wire = flat("6d7078", top=0)
    return [{"origin": (-8, 0, -8), "size": (16, 12, 16), "paint": _fryer_side},
            {"origin": (-7, 12, -7), "size": (14, 1, 14), "paint": flat("8d9199")},
            {"origin": (-6, 12.5, -6), "size": (5, 1, 12), "paint": oil}, {"origin": (1, 12.5, -6), "size": (5, 1, 12), "paint": oil},
            {"origin": (-5, 13.5, -3), "size": (3, 1, 3), "paint": _crumb("fry1")}, {"origin": (2, 13.5, 0), "size": (3, 1, 3), "paint": _crumb("fry2")},
            {"origin": (-4, 13.5, 2), "size": (2, 1, 2), "paint": _crumb("fry3")},
            {"origin": (-4, 13.5, 6), "size": (1, 3, 1), "paint": wire}, {"origin": (3, 13.5, 6), "size": (1, 3, 1), "paint": wire}]   # basket handles


def seed_boxes():
    """The shack spot: a pink crumb on the ground that turns into a shrimp shack (or into nothing)."""
    return [{"origin": (-1, 0, -1), "size": (2, 1, 2), "paint": flat(SHELL)}]


# ---------------------------------------------------------------- Billy Bob
# The cook's model (restaurants_gen.cook_bones) in other clothes: a straw hat with a red band, a ginger beard,
# a sailor's striped shirt under a white apron with a pink shrimp on it, and yellow rubber boots.
SKIN, GINGER, STRAW, NAVY, WHITE = hexc("dc9c70"), hexc("c8642a"), hexc("e3c36a"), hexc("2c4a7c"), hexc("f6f4ee")
APRON_SHRIMP = {(-1, 19), (0, 19), (1, 18), (1, 17), (0, 16), (-1, 16), (-2, 17)}     # (x, y) on the chest: a little curled shrimp


def cook_colour(part, face, x, y, z):
    ax = abs(x)
    grain = (bosses_gen.speck(x, y, z, 5) - 0.5) * 8
    if part == "hat_top":                               # woven straw
        weave = -12 if (int(round(x * 2)) + int(round(y * 2)) + int(round(z * 2))) % 3 == 0 else 0
        return shade(STRAW, weave + (8 if face == "top" else 0))
    if part == "hat_band":
        return hexc("c8332b")
    if part == "nose":
        return hexc("e08a6c")                           # a sunburnt nose
    if part == "head":
        if face == "top" or (face != "front" and y > 29.5) or (face == "back" and y > 26):
            return shade(GINGER, grain)
        if face == "front":
            if 28 < y < 29 and 1 < ax < 3:
                return hexc("2b2b2b") if ax > 2 else hexc("ffffff")                 # eyes
            if 29 < y < 30 and 1 < ax < 3.5:
                return shade(GINGER, -14)                                           # bushy eyebrows
            if 25 < y < 26 and ax < 1:
                return hexc("7a2f22")                                               # a grin in the beard
            if y < 27 and not (y > 26 and ax < 1.5):
                return shade(GINGER, grain)                                         # the big ginger beard
        elif y < 26.5 and face == "side":
            return shade(GINGER, grain)                                             # ...goes round to the ears
        return shade(SKIN, grain * 0.5 - (12 if face == "bottom" else 0))
    if part == "body":
        if face == "front" and ax < 3 and y < 22:                                   # the apron
            if (int(round(x - 0.5)), int(y)) in APRON_SHRIMP:
                return hexc("f58a72")
            return shade(WHITE, grain * 0.5 - (18 if y < 13 else 0))
        if face == "front" and y >= 22 and ax < 1:
            return shade(WHITE, -10)                                                # the apron's neck strap
        stripe = NAVY if int(y) % 2 else WHITE                                      # a sailor's shirt
        return shade(stripe, grain * 0.5 - (20 if face == "bottom" else 0))
    if part == "arm":
        if y < 19:
            return shade(SKIN, grain * 0.5)                                         # sleeves rolled up
        return shade(NAVY if int(y) % 2 else WHITE, grain * 0.5)
    if part == "leg":
        if y < 5:
            return shade(hexc("f0c21e"), -14 if y < 1 else grain * 0.4)             # yellow rubber boots
        return shade(NAVY, grain * 0.5 - 8)
    return (255, 0, 255, 255)


# ---------------------------------------------------------------- recipes, items
def _thing(name):
    return name if ":" in name else "minecraft:" + name


def recipe(meal):
    things = [{"item": _thing(name)} for name in meal["made_from"]]
    return {"format_version": RECIPE_FORMAT, "minecraft:recipe_shapeless": {
        "description": {"identifier": f"ants:meal_{meal['key']}"},
        "tags": ["crafting_table"],
        "ingredients": things,
        "unlock": {"context": "AlwaysUnlocked"} if RECIPES_ALWAYS_KNOWN else things,
        "result": {"item": f"ants:{meal['key']}", "count": meal["makes"]}}}


def write(BP, RP, write_json, write_text):
    for m in MEALS:
        assert m["key"] in ICONS, f"no picture for {m['key']}"
        write_json(BP / f"items/{m['key']}.json", entities.food_item(
            f"ants:{m['key']}", m["name"], f"ants_{m['key']}", m["hunger"], m["filling"], m["seconds"]))
        if m.get("made_from"):
            write_json(BP / f"recipes/meal_{m['key']}.json", recipe(m))
