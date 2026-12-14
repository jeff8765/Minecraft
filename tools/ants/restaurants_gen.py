"""Fast-food restaurants: everything the generator makes for them. The table (the building plan, the
trays, how rare a restaurant is) is restaurants.py; the game side is scripts/restaurants.js.
Loaded by tools/make_ants.py.

There are several KINDS of restaurant (restaurants.py KINDS: the Burger Bar, Billy Bob's Normal-Sized
Shrimp...). Every function here that works on a plan takes a `kind` (a row of KINDS) and means the
Burger Bar when none is given. What another kind's trays, grill and cook look like comes from its own
module (the row's "art": shrimp_gen.py for Billy Bob's).

    - a tray block per meal (full, empty, or with the cook's lid on it), the soda machine, the
      kitchen grill (the cook belongs to it) and the tiny "restaurant spot" block
    - the cook: how it behaves, its model, painted skin and moves (it never walks and cannot be hurt;
      at night the script lays it in its bed upstairs and the "sleep" pose tips it over, hat off)
    - the turned blocks of the staff room (beds, ladder): which block state turns them (TURN_STATES)
    - world generation: the feature and feature rule that plant restaurant spots in new land
    - scripts/restaurants_table.js: the plan and the numbers again, for the script

Pictures of the cook without the game: python tools/preview_ant_cook.py <folder>
"""
import importlib
import json

from PIL import Image

from . import blocks, bosses_gen, entities, model
from .icons import grid
from .jobs_gen import EMPTY_LOOT, speckled
from .meals import MEALS
from .model import hexc, shade
from .restaurants import KINDS, TRAYS

# ---------------------------------------------------------------- things you can tune
TRAY_TICKS = (40, 80)       # a tray looks every 2 to 4 seconds whether it is time to fill up / take its lid off
GRILL_TICKS = (40, 80)      # the grill looks every 2 to 4 seconds whether its cook is still at its post
SEED_TICKS = (20, 60)       # a restaurant spot tries to become a restaurant this soon after a player comes near
COOK_LOOKS = 8              # blocks: how far away the cook turns its head to watch a player (looks only)
# ----------------------------------------------------------------------------------------

BLOCK_FORMAT = "1.21.90"    # (needed for blocks with a script component)
BURGER = KINDS[0]            # the first kind: what every function here means when it is not told a kind
SEED, GRILL, SODA, COOK = BURGER["seed"], BURGER["grill"], "ants:soda_machine", "ants:cook"
MEAL = {m["key"]: m for m in MEALS}                                  # every meal a tray can hold: the picnic meals...
for _kind in KINDS:
    for _m in _kind["meals"]:                                        # ...and the foods a kind brings with it
        assert _m["key"] not in MEAL, f"{_kind['key']}: there already is a food called {_m['key']}"
        MEAL[_m["key"]] = _m
TRAY_BLOCK = {t["meal"]: f"ants:tray_{t['meal']}" for t in TRAYS}     # the Burger Bar's trays (tools/test_ant_restaurants.py)
LETTER_TRAY = {t["letter"]: t for t in TRAYS}


def tray_block(meal):
    return f"ants:tray_{meal}"


def letter_tray(kind=BURGER):
    """A kind's tray letters in its plan: {letter: tray row}"""
    return {t["letter"]: t for t in kind["trays"]}


def art(kind):
    """The module that draws a kind's things (food_boxes, grill_boxes, seed_boxes, cook_colour, TRAY_COLOUR), or None."""
    return importlib.import_module(f".{kind['art']}", __package__) if kind.get("art") else None


def kind_of_meal(meal):
    """The first kind that has a tray of this meal."""
    return next(k for k in KINDS if any(t["meal"] == meal for t in k["trays"]))

NO_BREAK = {"minecraft:destructible_by_mining": False, "minecraft:destructible_by_explosion": False,
            "minecraft:loot": EMPTY_LOOT}
LANG = ["entity.ants:cook.name=Cook"]


# ================================================================ the plan, checked
def plan_size(kind=BURGER):
    plan = kind["plan"]
    return len(plan[0][0]), len(plan), len(plan[0])      # x, y (layers), z (rows)


def find(letter, kind=BURGER):
    """Every place a letter stands in the plan: [(x, layer, row), ...]"""
    return [(x, y, z) for y, layer in enumerate(kind["plan"]) for z, row in enumerate(layer) for x, ch in enumerate(row) if ch == letter]


def block_of(kind, ch):
    """The block a legend letter stands for (without its states)."""
    block = kind["legend"][ch]
    return block if isinstance(block, str) else block[0]


def sign_letters(kind):
    return [ch for ch in kind["legend"] if block_of(kind, ch).endswith("_wall_sign")]


def find_signs(kind):
    """Every sign in the plan, in reading order (layer by layer, row by row, left to right): [(x, layer, row), ...]"""
    letters = set(sign_letters(kind))
    return [(x, y, z) for y, layer in enumerate(kind["plan"]) for z, row in enumerate(layer) for x, ch in enumerate(row) if ch in letters]


def no_wall(kind):
    """Letters a sign cannot hang on: openings, trays, and legend letters that are not a whole block."""
    thin = ("minecraft:air", "minecraft:web", "minecraft:ladder", "minecraft:bed")
    return set(". ") | set(letter_tray(kind)) | {ch for ch in kind["legend"] if block_of(kind, ch) in thin
                                                 or block_of(kind, ch).endswith(("_carpet", "_wall_sign", "_fence", "_slab"))}


def check_plan(kind=BURGER):
    plan, legend, turned, who = kind["plan"], kind["legend"], kind["turned"], kind["key"]
    sx, sy, sz = plan_size(kind)
    trays = letter_tray(kind)
    assert not set(legend) & set(trays), f"{who}: a tray letter is also a letter of the legend: {set(legend) & set(trays)}"
    known = set(legend) | set(trays) | {".", " "}
    for y, layer in enumerate(plan):
        assert len(layer) == sz and all(len(row) == sx for row in layer), f"{who}: layer {y} is not {sx} wide and {sz} deep"
        for row in layer:
            assert set(row) <= known, f"{who}: layer {y}: unknown letter in {row!r}"
    assert len(find("X", kind)) == 1 and len(find("@", kind)) == 1 and len(find("S", kind)) <= 1, \
        f"{who}: the plan needs one grill, one cook, and one soda machine at most"
    for spot in (kind["door"], kind["hole"]):
        x, y, z = spot
        assert plan[y][z][x] == ".", f"{who}: {spot} should be an opening"
    assert all(t["meal"] in MEAL for t in kind["trays"]), f"{who}: a tray names a meal that is not in meals.py (or in its own meals)"
    assert all(find(ch, kind) for ch in trays), f"{who}: a tray is not in the plan"
    for ch, side in turned.items():
        assert block_of(kind, ch) in TURN_STATES, f"{who}: TURNED: the script does not know how to turn {block_of(kind, ch)}"
        assert side in SIDES, f"{who}: TURNED: {ch!r} points {side!r}; use one of {list(SIDES)}"
    assert turned.get("H") == "back" and turned.get("F") == "back", f"{who}: the beds must point to the back (pillow end first)"
    heads = find("H", kind)
    assert len(heads) > kind["night_bed"], f"{who}: the plan has no bed for the cook (NIGHT_BED)"
    for x, y, z in heads:
        assert z + 1 < sz and plan[y][z + 1][x] == "F", f"{who}: the bed at {(x, y, z)} needs its foot end (F) in the next row"
        assert y + 2 < sy and plan[y + 1][z][x] == "." and plan[y + 1][z + 1][x] == ".", f"{who}: no room to sleep in the bed at {(x, y, z)}"
    assert len(find("F", kind)) == len(heads), f"{who}: every bed needs one pillow end (H) and one foot end (F)"
    # signs: one text each, four short lines, and a wall to hang on (a sign faces away from its wall)
    signs = find_signs(kind)
    assert len(signs) == len(kind["signs"]), f"{who}: {len(signs)} signs in the plan, {len(kind['signs'])} texts in SIGNS"
    for (x, y, z), text in zip(signs, kind["signs"]):
        ch = plan[y][z][x]
        assert ch in turned, f"{who}: TURNED must say which way the sign {ch!r} faces"
        lines = text.split("\n")
        assert len(lines) <= 4 and all(len(line) <= 15 for line in lines), f"{who}: the sign {text!r} has too many or too long lines"
        dx, dz = {"front": (0, -1), "back": (0, 1), "minus_x": (1, 0), "plus_x": (-1, 0)}[turned[ch]]
        behind = plan[y][z + dz][x + dx] if 0 <= z + dz < sz and 0 <= x + dx < sx else " "
        assert behind not in no_wall(kind), f"{who}: the sign at {(x, y, z)} has no wall behind it"
    assert 0 <= kind["porch"] < sz, f"{who}: PORCH is more rows than the plan has"


# Blocks that point one way: the block state, and its value for pointing south, west, north, east
# (the same order as the restaurant's turns, so the script adds the turn: values[(side + r) % 4]).
TURN_STATES = {
    "minecraft:bed": ("direction", [0, 1, 2, 3]),                # tested in BDS: the pillow end is that way from the foot
    "minecraft:ladder": ("facing_direction", [3, 4, 2, 5]),      # the way the ladder faces (away from its wall)
    "minecraft:spruce_wall_sign": ("facing_direction", [3, 4, 2, 5]),     # the way the sign faces (away from its wall)
}
SIDES = {"front": 0, "minus_x": 1, "back": 2, "plus_x": 3}      # in an unturned plan: south, west, north, east
BED_TOP = 0.5625             # how high a bed is (blocks)


def sleep_spot(kind=BURGER):
    """Where the sleeping cook lies, as a point in the plan (x, layer, row; not whole blocks), and a point it
    faces. The cook lies on its back, head on the pillow; the model turns round its feet, so the cook stands
    at the foot end of the bed, looking away from the pillow, and the sleep pose tips it back onto the bed."""
    x, y, z = find("H", kind)[kind["night_bed"]]
    foot_edge = z + 2.0               # the front edge of the foot block
    return {"at": [x + 0.5, y + BED_TOP, foot_edge - 0.02], "face": [x + 0.5, y + BED_TOP, foot_edge + 4]}


# ================================================================ where restaurants may stand
def _scramble(a, b):
    """The same sum as in Molang below and in scripts/restaurants.js (whole numbers under 16 million only)."""
    t = (a * 311 + b * 127 + 29) % 509
    u = (t * t + a * 37 + b * 91) % 499
    return (u * u + t * 7 + 3) % 487


def spot_chunk(gx, gz, kind=BURGER):
    """The chunk (x, z) of square gx, gz where a restaurant of this kind may stand."""
    cell, edge, (sa, sb) = kind["cell"], kind["edge"], kind["salt"]
    v = _scramble((gx + sa) % 512, (gz + sb) % 512)
    n = cell - 2 * edge
    return gx * cell + edge + v % n, gz * cell + edge + (v // n) % n


def spot_here(kind=BURGER):
    """Molang: is this chunk its square's chosen chunk? (variable.worldx / worldz = a place in the chunk)"""
    size, edge = kind["cell"], kind["edge"]
    chunk = {k: f"math.floor(variable.world{k} / 16)" for k in "xz"}
    cell = {k: f"math.floor({chunk[k]} / {size})" for k in "xz"}
    inside = {k: f"({chunk[k]} - {cell[k]} * {size})" for k in "xz"}
    salted = {k: cell[k] if not salt else f"({cell[k]} + {salt})" for k, salt in zip("xz", kind["salt"])}
    a, b = (f"math.mod(math.mod({salted[k]}, 512) + 512, 512)" for k in "xz")
    t = f"math.mod({a} * 311 + {b} * 127 + 29, 509)"
    u = f"math.mod({t} * {t} + {a} * 37 + {b} * 91, 499)"
    v = f"math.mod({u} * {u} + {t} * 7 + 3, 487)"
    n = size - 2 * edge
    return (f"({inside['x']} == {edge} + math.mod({v}, {n}) && "
            f"{inside['z']} == {edge} + math.mod(math.floor({v} / {n}), {n}))")


def world_files(BP, write_json):
    for kind in KINDS:
        short = kind["seed"].split(":")[1]              # restaurant_seed, shrimp_seed, ...
        write_json(BP / f"features/{short}_feature.json", {"format_version": "1.21.10", "minecraft:single_block_feature": {
            "description": {"identifier": f"ants:{short}_feature"},
            "places_block": kind["seed"], "enforce_placement_rules": False, "enforce_survivability_rules": False,
            "may_attach_to": {"bottom": kind["seed_on"]},
            "may_replace": ["minecraft:air", "minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern", "minecraft:snow_layer"]}})
        write_json(BP / f"feature_rules/{short}_rule.json", {"format_version": "1.13.0", "minecraft:feature_rules": {
            "description": {"identifier": f"ants:{short}_rule", "places_feature": f"ants:{short}_feature"},
            "conditions": {"placement_pass": "surface_pass", "minecraft:biome_filter": [{"any_of": [
                {"test": "has_biome_tag", "operator": "==", "value": b} for b in kind["biomes"]]}]},
            # a few tries anywhere in the chunk; in every chunk but the chosen ones they are sent up into the sky, where they fail
            "distribution": {"iterations": kind["tries"], "coordinate_eval_order": "xzy",
                             "x": {"distribution": "uniform", "extent": [1, 14]}, "z": {"distribution": "uniform", "extent": [1, 14]},
                             "y": f"{spot_here(kind)} ? query.heightmap(variable.worldx, variable.worldz) : 300"}}})


# ================================================================ blocks
def flat(colour, top=10, bottom=-22):
    k = hexc(colour)
    return lambda face, x, y, w, h: shade(k, top if face == "top" else bottom if face == "bottom" else 0)


BUN, PATTY, LEAF, CHEESE = "d9993f", "5a2f17", "6cc24a", "ffd53d"


def food_boxes(meal):
    """The food on a tray, as little boxes: (origin, size, painter). (Another kind's foods: its own module draws them.)"""
    own = art(kind_of_meal(meal))
    if own:
        return own.food_boxes(meal)
    if meal == "hamburger":
        return [((-3, 1, -3), (6, 2, 6), flat(BUN)), ((-3, 3, -3), (6, 1, 6), flat(PATTY)),
                ((-3.5, 4, -3.5), (7, 1, 7), speckled(LEAF, [(CHEESE, 0.3), ("e2482f", 0.15)], "burger")),
                ((-3, 5, -3), (6, 2, 6), speckled(BUN, [("fff1c4", 0.12)], "bun"))]
    if meal == "french_fries":
        return [((-2, 1, -1.5), (4, 4, 3), flat("e23b2e"))] + [
            ((x, 5, z), (1, h, 1), flat("ffd84a", bottom=0)) for x, z, h in ((-2, -1.5, 2), (-1, 0.5, 3), (0, -1.5, 3), (1, 0.5, 2), (1, -1.5, 1))]
    if meal == "hot_dog":
        return [((-4, 1, -2), (8, 2, 4), flat(BUN)), ((-5, 2, -1), (10, 2, 2), speckled("d9573a", [(CHEESE, 0.25)], "sausage"))]
    if meal == "pizza_slice":
        return [((-4, 1, -4), (8, 1, 7), speckled(CHEESE, [("d8402c", 0.22), ("ffe98a", 0.2)], "pizza")),
                ((-4, 1, 3), (8, 2, 1), flat(BUN))]
    if meal == "salad":
        return [((-3, 1, -3), (6, 2, 6), flat("b9773a")),
                ((-2.5, 3, -2.5), (5, 2, 5), speckled(LEAF, [("e8412f", 0.15), ("ff9a1f", 0.12), ("a6e36a", 0.2)], "salad"))]
    if meal == "chicken_nuggets":
        gold = speckled("e3a13c", [("f6c868", 0.25), ("c27f24", 0.2)], "nugget")
        return [((-5, 1, -3), (3, 2, 3), gold), ((-1, 1, -4), (3, 2, 2), gold), ((-2, 1, 0), (3, 2, 3), gold),
                ((2, 1, 1), (2, 2, 2), flat("f4f1e8", top=0)), ((2, 2.5, 1), (2, 1, 2), flat("e23b2e"))]
    raise KeyError(meal)


def tray_boxes(meal):
    steel = speckled("c9ccd2", [("e4e6ea", 0.2), ("a9adb5", 0.15)], "lid")
    colour = getattr(art(kind_of_meal(meal)), "TRAY_COLOUR", "2a9d8f")
    out = [{"origin": (-6, 0, -5), "size": (12, 1, 10), "paint": flat(colour), "bone": "tray"}]
    out += [{"origin": o, "size": s, "paint": p, "bone": "food"} for o, s, p in food_boxes(meal)]
    out += [{"origin": (-5, 1, -4), "size": (10, 5, 8), "paint": steel, "bone": "lid"},          # the cook's lid
            {"origin": (-1, 6, -1), "size": (2, 1, 2), "paint": flat("6d7078"), "bone": "lid"}]
    return out


def _soda_side(face, x, y, w, h):
    if face in ("top", "bottom"):
        return shade(hexc("7b4fc9"), 12 if face == "top" else -25)
    if 1 <= y <= 4:                                   # the sign panel with three drink buttons
        dots = {2: "ff9a1f", 3: "ff9a1f", 5: "5a2f17", 6: "5a2f17", 8: "8bd43f", 9: "8bd43f"}
        if y in (2, 3) and x in dots:
            return hexc(dots[x])
        return hexc("f4f1e8") if 1 <= x <= w - 2 else hexc("7b4fc9")
    if 8 <= y <= 13 and 2 <= x <= w - 3:              # the dark gap where the cups stand, with three taps
        return hexc("9aa0a8") if y == 8 and x in (3, 6, 8) else hexc("2b2540")
    return shade(hexc("7b4fc9"), -12 if y >= 17 else 0)


def _cup(face, x, y, w, h):
    if face == "top":
        return hexc("5a2f17")                         # cola
    return hexc("2a9d8f") if y == 1 and face != "bottom" else hexc("f4f1e8")


def soda_boxes():
    out = [{"origin": (-6, 0, -6), "size": (12, 20, 12), "paint": _soda_side, "bone": "machine"},
           {"origin": (-8, 5, -8), "size": (16, 1, 16), "paint": flat("9aa0a8"), "bone": "machine"},      # the shelf round it
           {"origin": (-7, 20, -7), "size": (14, 2, 14), "paint": flat("f4f1e8"), "bone": "machine"},
           {"origin": (-2, 22, -2), "size": (4, 5, 4), "paint": _cup, "bone": "machine"},                 # a big cup on top...
           {"origin": (0, 27, 0), "size": (1, 2, 1), "paint": flat("e23b2e", top=0), "bone": "machine"}]  # ...with a straw
    # a full cup on each side, only there while the machine has soda ready
    out += [{"origin": o, "size": (2, 3, 2), "paint": _cup, "bone": "cups"} for o in ((-1, 6, -8), (-1, 6, 6), (-8, 6, -1), (6, 6, -1))]
    return out


def _grill_side(face, x, y, w, h):
    steel = speckled("b8bcc4", [("d3d6dc", 0.2), ("9a9ea8", 0.15)], "grill")(face, x, y, w, h)
    if face in ("top", "bottom"):
        return steel
    if y in (2, 3) and x in (3, 4, 7, 8, 11, 12):     # three knobs
        return hexc("2b2b2b")
    if 6 <= y <= 8 and 2 <= x <= w - 3:               # the glow of the fire
        return hexc("ffb347") if (x + y) % 3 == 0 else hexc("e2572b")
    return steel


def _plate(face, x, y, w, h):
    return hexc("4a4a4a") if face == "top" and y % 2 else hexc("333333")


def grill_boxes():
    return [{"origin": (-8, 0, -8), "size": (16, 12, 16), "paint": _grill_side},
            {"origin": (-7, 12, -7), "size": (14, 1, 14), "paint": _plate},
            {"origin": (-5, 13, -4), "size": (4, 1, 4), "paint": flat("6b3a1e", top=16)},     # two burgers sizzling
            {"origin": (1, 13, 0), "size": (4, 1, 4), "paint": flat("6b3a1e", top=16)}]


def _geometry(short, boxes, width, height, tall=2):
    """A block model with one bone per "bone" name, so parts can be hidden (bone_visibility)."""
    bones = {}
    for b in boxes:
        bones.setdefault(b["bone"], []).append(
            {"origin": [float(v) for v in b["origin"]], "size": [float(v) for v in b["size"]], "uv": b["uv"]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ants.block.{short}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": tall, "visible_bounds_offset": [0, tall / 2, 0]},
        "bones": [{"name": name, "pivot": [0, 0, 0], "cubes": cubes} for name, cubes in bones.items()]}]}


def write_blocks(BP, RP, write_json):
    write_json(BP / EMPTY_LOOT, {"pools": []})
    seen = set()
    for t in [t for kind in KINDS for t in kind["trays"]]:
        if t["meal"] in seen:              # (the same meal on a second tray, or at two kinds of restaurant: one block)
            continue
        seen.add(t["meal"])
        meal, block = MEAL[t["meal"]], tray_block(t["meal"])
        boxes = tray_boxes(t["meal"])
        short = blocks.add(
            BP, RP, write_json, block, f"{meal['name']} Tray", boxes, collision=False, sound="stone", fmt=BLOCK_FORMAT,
            category="items", states={"ants:food": [0, 1], "ants:lid": [0, 1]},
            components={**NO_BREAK,
                        "minecraft:geometry": {"identifier": f"geometry.ants.block.{block.split(':')[1]}", "bone_visibility": {
                            "food": "q.block_state('ants:food') == 1 && q.block_state('ants:lid') == 0",
                            "lid": "q.block_state('ants:lid') == 1"}},
                        "minecraft:tick": {"interval_range": list(TRAY_TICKS), "looping": True},
                        "ants:food_tray": {}})
        _, width, height = blocks.texture(boxes)
        write_json(RP / f"models/blocks/{short}.geo.json", _geometry(short, boxes, width, height))

    boxes = soda_boxes()
    short = blocks.add(
        BP, RP, write_json, SODA, "Soda Machine", boxes, sound="metal", fmt=BLOCK_FORMAT, category="items", light=7,
        states={"ants:full": [0, 1]},
        components={**NO_BREAK,
                    "minecraft:geometry": {"identifier": "geometry.ants.block.soda_machine",
                                           "bone_visibility": {"cups": "q.block_state('ants:full') == 1"}},
                    "minecraft:tick": {"interval_range": list(TRAY_TICKS), "looping": True},
                    "ants:soda_machine": {}})
    _, width, height = blocks.texture(boxes)
    write_json(RP / f"models/blocks/{short}.geo.json", _geometry(short, boxes, width, height, tall=3))

    for kind in KINDS:
        own = art(kind)
        # the grill (every kind has its own: a fryer...) remembers which way its restaurant faces
        # (ants:rot: 0 = door to the south, then quarter turns)
        blocks.add(BP, RP, write_json, kind["grill"], kind["grill_name"], own.grill_boxes() if own else grill_boxes(), sound="metal",
                   fmt=BLOCK_FORMAT, category="items", light=9, states={"ants:rot": [0, 1, 2, 3]},
                   components={**NO_BREAK, "minecraft:tick": {"interval_range": list(GRILL_TICKS), "looping": True},
                               "ants:kitchen_grill": {}})

        # the restaurant spot: a crumb on the ground that turns into a restaurant (or into nothing) when a player comes near
        blocks.add(BP, RP, write_json, kind["seed"], kind["seed_name"],
                   own.seed_boxes() if own else [{"origin": (-1, 0, -1), "size": (2, 1, 2), "paint": flat(BUN)}], collision=False,
                   sound="gravel", fmt=BLOCK_FORMAT, category="none",
                   components={"minecraft:destructible_by_mining": {"seconds_to_destroy": 0.2}, "minecraft:loot": EMPTY_LOOT,
                               "minecraft:tick": {"interval_range": list(SEED_TICKS), "looping": True},
                               "ants:restaurant_seed": {}})


# ================================================================ the cook
# Model space as for the ants and bosses: 16 pixels = 1 block, y is up, the cook faces -z.
def cook_bones():
    s, cube = bosses_gen.Shape(), bosses_gen.Shape.cube
    s.bone("cook", None, (0, 0, 0))
    s.bone("body", "cook", (0, 12, 0), cubes=[cube((-4, 12, -2), (8, 12, 4), "body")])
    s.bone("head", "body", (0, 24, 0), cubes=[
        cube((-4, 24, -4), (8, 8, 8), "head"), cube((-1, 26, -5), (2, 2, 1), "nose")])
    s.bone("hat", "head", (0, 32, 0), cubes=[                                                       # the tall white hat
        cube((-4.5, 32, -4.5), (9, 2, 9), "hat_band"), cube((-5, 34, -5), (10, 5, 10), "hat_top")])  # (off in bed)
    s.bone("arm_r", "body", (-6, 22, 0), cubes=[cube((-8, 12, -2), (4, 12, 4), "arm")])
    s.bone("arm_l", "body", (6, 22, 0), cubes=[cube((4, 12, -2), (4, 12, 4), "arm")])
    s.bone("leg_r", "cook", (-2, 12, 0), cubes=[cube((-4, 0, -2), (4, 12, 4), "leg")])
    s.bone("leg_l", "cook", (2, 12, 0), cubes=[cube((0, 0, -2), (4, 12, 4), "leg")])
    return s.bones


SKIN, HAIR, WHITE, TEAL = hexc("e8b48c"), hexc("5a3a22"), hexc("f6f4ee"), hexc("2a9d8f")


def cook_colour(part, face, x, y, z):
    ax = abs(x)
    grain = (bosses_gen.speck(x, y, z, 3) - 0.5) * 8
    if part == "hat_top":                               # puffy, with soft folds running up it
        fold = -10 if int(round(x * 2 + z * 2)) % 4 == 0 and face not in ("top", "bottom") else 0
        return shade(WHITE, fold + (6 if face == "top" else 0))
    if part == "hat_band":
        return shade(WHITE, -14)
    if part == "nose":
        return shade(SKIN, -14)
    if part == "head":
        if face == "top" or (face != "front" and y > 29.5) or (face == "back" and y > 26):
            return shade(HAIR, grain)
        if face == "front":
            if 28 < y < 29 and 1 < ax < 3:
                return hexc("2b2b2b") if ax > 2 else hexc("ffffff")                 # eyes
            if 29 < y < 30 and 1 < ax < 3.5:
                return shade(HAIR, -10)                                             # eyebrows
            if 25 < y < 26 and ax < 3:
                return shade(HAIR, grain)                                           # a fine moustache
            if 24 < y < 25 and ax < 1:
                return hexc("b5574a")
            if 26 < y < 27 and 2 < ax < 3.5:
                return hexc("f0a08c")                                               # rosy cheeks
        return shade(SKIN, grain * 0.5 - (12 if face == "bottom" else 0))
    if part == "body":
        if face == "front":
            if y > 22.5 and ax < 3:
                return shade(TEAL, grain)                                           # a neckerchief
            if ax in (1.5,) and int(y) % 3 == 1:
                return hexc("6d7078")                                               # two rows of buttons
        if y < 13 and face not in ("top", "bottom"):
            return shade(WHITE, -18)
        return shade(WHITE, grain * 0.6 - (20 if face == "bottom" else 0))
    if part == "arm":
        if y < 14.5:
            return shade(SKIN, grain * 0.5)                                         # hands
        if y < 15.5:
            return shade(WHITE, -18)                                                # cuffs
        return shade(WHITE, grain * 0.6)
    if part == "leg":
        if y < 2:
            return hexc("1f1f1f")                                                   # shoes
        check = (int(x * 1 + 8) + int(y)) % 2
        return shade(hexc("4a4f5a") if check else hexc("30343c"), grain * 0.4)      # checked trousers
    return (255, 0, 255, 255)


def cook_model(kind=BURGER):
    """-> (bones with their texture places, skin picture). Every kind's cook is the same model; a kind whose own
    module has a cook_colour gets its own clothes (Billy Bob's straw hat and beard)."""
    bones = cook_bones()
    height = model.layout(bones, 64)
    return bones, bosses_gen.paint(bones, 64, height, getattr(art(kind), "cook_colour", cook_colour))


def cook_skins():
    """Which picture each kind's cook wears: ["cook", "cook_shrimp", ...] (a kind with no clothes of its own: "cook")."""
    return ["cook" if not hasattr(art(kind), "cook_colour") else f"cook_{kind['key']}" for kind in KINDS]


def cook_behavior():
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": COOK, "is_spawnable": False, "is_summonable": True,
                        # ants:shoo = it is waving an ant away right now (script sets it; the model flaps its arms)
                        # ants:sleep = it is lying in its bed (script sets it at night; the model lies down)
                        # ants:look = which kind of restaurant it cooks at (script sets it; the model changes clothes)
                        "properties": {"ants:shoo": {"type": "bool", "default": False, "client_sync": True},
                                       "ants:sleep": {"type": "bool", "default": False, "client_sync": True},
                                       "ants:look": {"type": "int", "range": [0, max(1, len(KINDS) - 1)], "default": 0,
                                                     "client_sync": True}}},
        # looking round only while awake (a sleeping cook must not turn over and roll out of bed)
        "component_groups": {"ants:awake": {
            "minecraft:behavior.look_at_player": {"priority": 5, "look_distance": float(COOK_LOOKS), "probability": 0.08},
            "minecraft:behavior.random_look_around": {"priority": 8}}},
        "events": {"minecraft:entity_spawned": {"add": {"component_groups": ["ants:awake"]}},
                   "ants:sleep": {"remove": {"component_groups": ["ants:awake"]}},
                   "ants:wake": {"add": {"component_groups": ["ants:awake"]}}},
        "components": {
            "minecraft:type_family": {"family": ["cook", "mob"]},
            "minecraft:collision_box": {"width": 0.6, "height": 1.9},
            "minecraft:health": {"value": 20, "max": 20},
            # it stands at its grill: no speed, and nothing can push it or knock it away
            "minecraft:movement": {"value": 0.0},
            "minecraft:movement.basic": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:persistent": {},                                    # it never goes away by itself
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},   # nothing can hurt it
            "minecraft:nameable": {},
            "minecraft:conditional_bandwidth_optimization": {},
        },
    }}


def cook_animations():
    wave = "math.sin(q.life_time * 900)"
    return {"format_version": "1.8.0", "animations": {
        "animation.ants.cook.look": {"loop": True, "bones": {"head": {"rotation": [
            "math.clamp(q.target_x_rotation, -30, 30)", "math.clamp(q.target_y_rotation, -70, 70)", 0]}}},
        "animation.ants.cook.idle": {"loop": True, "bones": {
            "arm_r": {"rotation": ["math.sin(q.life_time * 60) * 3", 0, 2]},
            "arm_l": {"rotation": ["-math.sin(q.life_time * 60) * 3", 0, -2]}}},
        # "Shoo!": both arms up in front, flapping
        "animation.ants.cook.shoo": {"loop": True, "bones": {
            "arm_r": {"rotation": [f"-105 + {wave} * 28", 0, f"{wave} * 8"]},
            "arm_l": {"rotation": [f"-105 - {wave} * 28", 0, f"{wave} * 8"]},
            "body": {"rotation": [4, 0, 0]}}},
        # asleep: tipped over backwards round its feet (head toward its back, face up), hat off, slowly breathing.
        # The script stands it at the foot end of the bed looking away from the pillow, so it lies along the bed.
        "animation.ants.cook.sleep": {"loop": True, "bones": {
            "cook": {"rotation": [-90, 0, 0], "position": [0, SLEEP_LIFT, 0]},
            "hat": {"scale": 0},
            "body": {"scale": [1, 1, "1 + math.sin(q.life_time * 80) * 0.06"]},
            "arm_r": {"rotation": [0, 0, 6]}, "arm_l": {"rotation": [0, 0, -6]}}},
    }}


SLEEP_LIFT = 3               # model pixels: how far the sleeping cook is lifted (its head is 4 pixels thick below its middle)


def cook_controllers():
    awake = "!q.property('ants:sleep')"
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ants.cook": {
        "initial_state": "default", "states": {
            "default": {"animations": ["idle"], "transitions": [{"sleep": "q.property('ants:sleep')"}, {"shoo": "q.property('ants:shoo')"}],
                        "blend_transition": 0.15},
            "shoo": {"animations": ["shoo"], "transitions": [{"sleep": "q.property('ants:sleep')"}, {"default": "!q.property('ants:shoo')"}],
                     "blend_transition": 0.15},
            "sleep": {"animations": ["sleep"], "transitions": [{"default": awake}], "blend_transition": 0.3}}}}}


def write_cook(BP, RP, write_json):
    bones, skin = cook_model()
    write_json(BP / "entities/cook.json", cook_behavior())
    write_json(RP / "models/entity/cook.geo.json", bosses_gen.geometry("cook", bones, skin.width, skin.height, (2, 3)))
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    skin.save(RP / "textures/ants/cook.png")
    client = bosses_gen.client(
        "cook", {"look": "animation.ants.cook.look", "idle": "animation.ants.cook.idle", "shoo": "animation.ants.cook.shoo",
                 "sleep": "animation.ants.cook.sleep", "moves": "controller.animation.ants.cook"},
        [{"look": "!q.property('ants:sleep')"}, "moves"])
    # the other kinds' cooks: the same model in other clothes, picked by the ants:look property
    skins = cook_skins()
    for kind, name in zip(KINDS, skins):
        if name != "cook":
            cook_model(kind)[1].save(RP / f"textures/ants/{name}.png")
            client["minecraft:client_entity"]["description"]["textures"][name] = f"textures/ants/{name}"
    write_json(RP / "entity/cook.entity.json", client)
    write_json(RP / "animations/ants_cook.animation.json", cook_animations())
    write_json(RP / "animation_controllers/ants_cook.animation_controllers.json", cook_controllers())
    write_json(RP / "render_controllers/ants_cook.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.cook": {
            "arrays": {"textures": {"Array.skins": ["Texture.default" if name == "cook" else f"Texture.{name}" for name in skins]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.skins[math.clamp(q.property('ants:look'), 0, {len(skins) - 1})]"]}}})


def preview(out_dir):
    """Pictures of the cook (five views, the skin, and the "Shoo!" wave). -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bones, skin = cook_model()
    w, h = 360, 420
    views = list(bosses_gen.VIEWS)
    sheet = Image.new("RGBA", (w * 4, h * 2), (255, 255, 255, 255))
    for n, view in enumerate(views):
        sheet.paste(bosses_gen.render(bones, skin, view, (w, h), 8.0, ground=0.5 if view == "top" else 0.9), ((n % 4) * w, (n // 4) * h))
    shoo = {"arm_r": (-105, 0, 0), "arm_l": (-105, 0, 0), "body": (4, 0, 0)}
    sheet.paste(bosses_gen.render(bones, skin, "three_quarter", (w, h), 8.0, shoo, ground=0.9), (w, h))
    sheet.paste(bosses_gen.render(bones, skin, "side", (w, h), 8.0, shoo, ground=0.9), (2 * w, h))
    sheet.paste(skin.resize((skin.width * 4, skin.height * 4), Image.NEAREST), (3 * w + 20, h + 20))
    sheet.save(out_dir / "cook.png")
    # asleep (the hat is still on in these pictures: the game hides it)
    lying = {"cook": (-90, 0, 0)}
    sleep = Image.new("RGBA", (w * 2, h), (255, 255, 255, 255))
    sleep.paste(bosses_gen.render(bones, skin, "side", (w, h), 6.0, lying, ground=0.8), (0, 0))
    sleep.paste(bosses_gen.render(bones, skin, "three_quarter", (w, h), 6.0, lying, ground=0.8), (w, 0))
    sleep.save(out_dir / "cook_sleep.png")
    return [out_dir / "cook.png", out_dir / "cook_sleep.png"]


# ================================================================ the guide button's picture
ICONS = {"chef_hat": lambda: grid([
    "................",
    "....oooo.ooo....",
    "...oWWWWoWWWo...",
    "..oWWWWWWWWWWo..",
    ".oWWWWWWWWWWWWo.",
    ".oWWWWWWWWWWWWo.",
    ".oWWWsWWWWsWWWo.",
    "..oWWsWWWWsWWo..",
    "..oWWsWWWWsWWo..",
    "...oWsWWWWsWo...",
    "...oWWWWWWWWo...",
    "...ossssssso....",
    "...oWWWWWWWWo...",
    "...oWWWWWWWWo...",
    "....oooooooo....",
    "................",
], {"o": hexc("7d8088"), "W": hexc("f6f4ee"), "s": hexc("c9ccd2")})}


# ================================================================ the table for the script
def plan_js(kind):
    """A kind's plan the way scripts/restaurants.js wants it."""
    sx, sy, sz = plan_size(kind)
    turned, trays = kind["turned"], letter_tray(kind)
    legend = {}
    for ch, block in kind["legend"].items():
        legend[ch] = [block] if isinstance(block, str) else [block[0], block[1]]
        if ch in turned:              # [block, states, [state name, values for south/west/north/east, which way it points]]
            name, values = TURN_STATES[legend[ch][0]]
            legend[ch] = [legend[ch][0], legend[ch][1] if len(legend[ch]) > 1 else {}, [name, values, SIDES[turned[ch]]]]
    legend["."] = ["minecraft:air"]
    legend["S"] = [SODA, {"ants:full": 1}]
    for ch, t in trays.items():
        legend[ch] = [tray_block(t["meal"]), {"ants:food": 1, "ants:lid": 0}]
    soda = find("S", kind)
    plan = {"size": [sx, sy, sz], "layers": kind["plan"], "legend": legend, "cook": find("@", kind)[0], "grill": find("X", kind)[0],
            "soda": soda[0] if soda else None, "door": kind["door"], "hole": kind["hole"],
            "trays": [[x, y, z] for ch in trays for x, y, z in find(ch, kind)],
            "beds": find("H", kind), "bed": find("H", kind)[kind["night_bed"]], "sleep": sleep_spot(kind)}
    if kind is not BURGER:            # (the Burger Bar's plan is written out exactly as it always was)
        plan.update({"porch": kind["porch"], "prop": kind["prop"],
                     "signs": [[x, y, z, text] for (x, y, z), text in zip(find_signs(kind), kind["signs"])]})
    return plan


def trays_js(kind):
    return [{"block": tray_block(t["meal"]), "meal": f"ants:{t['meal']}", "name": MEAL[t["meal"]]["name"],
             "take": list(t["take"])} for t in kind["trays"]]


def kind_js(kind):
    """One row of KINDS for the script, as JavaScript text."""
    row = {"key": kind["key"], "name": kind["name"], "short": kind["short"], "cookName": kind["cook_name"] or "",
           "look": KINDS.index(kind), "seed": kind["seed"], "grill": kind["grill"], "first": kind["first"] or "",
           "spots": {"cell": kind["cell"], "edge": kind["edge"], "salt": list(kind["salt"])},
           "meals": [{"id": f"ants:{m['key']}", "name": m["name"], "food": m["food"], "villager": m.get("villager", 0), "say": m.get("say", ""),
                      "madeFrom": [n.split(":")[-1].replace("_", " ") for n in m.get("made_from", [])], "makes": m.get("makes", 1)}
                     for m in kind["meals"]],
           "trays": "@TRAYS@", "plan": "@PLAN@"}
    text = json.dumps(row)
    assert text.count('"@TRAYS@"') == 1 and text.count('"@PLAN@"') == 1
    return text.replace('"@TRAYS@"', "TRAYS" if kind is BURGER else json.dumps(trays_js(kind))).replace(
        '"@PLAN@"', "PLAN" if kind is BURGER else json.dumps(plan_js(kind)))


def table_js():
    check = sum(TRAY_TICKS) / 2 / 20
    every = {}
    for kind in KINDS:
        for t in trays_js(kind):
            every.setdefault(t["block"], t)
    return ("// MADE BY tools/make_ants.py from tools/ants/restaurants.py - change it there, not here.\n"
            f"export const NAME = {json.dumps(BURGER['name'])};\n"
            f"export const SEED = {json.dumps(SEED)};\nexport const GRILL = {json.dumps(GRILL)};\n"
            f"export const SODA = {json.dumps(SODA)};\nexport const COOK = {json.dumps(COOK)};\n"
            f"export const TRAYS = {json.dumps(trays_js(BURGER), indent=2)};\n"
            f"export const SPOTS = {json.dumps({'cell': BURGER['cell'], 'edge': BURGER['edge']})}; // chunks: see CELL and EDGE in restaurants.py\n"
            f"export const CHECK = {check}; // seconds between a tray's checks (restaurants_gen.py)\n"
            f"export const PLAN = {json.dumps(plan_js(BURGER))};\n"
            "// Every kind of restaurant (restaurants.py KINDS). The first is the Burger Bar: NAME, TRAYS and PLAN above.\n"
            "export const KINDS = [\n  " + ",\n  ".join(kind_js(kind) for kind in KINDS) + ",\n];\n"
            "// (for files that care about every restaurant: scripts/roaches.js)\n"
            f"export const GRILLS = {json.dumps([kind['grill'] for kind in KINDS])};\n"
            f"export const ALL_TRAYS = {json.dumps(list(every.values()))};\n")


def write(BP, RP, write_json, write_text):
    for kind in KINDS:
        check_plan(kind)
    assert len({kind["key"] for kind in KINDS}) == len(KINDS) and len({kind["seed"] for kind in KINDS}) == len(KINDS) \
        and len({kind["grill"] for kind in KINDS}) == len(KINDS), "two kinds of restaurant share a key, a spot block or a grill block"
    write_blocks(BP, RP, write_json)
    write_cook(BP, RP, write_json)
    world_files(BP, write_json)
    write_text(BP / "scripts/restaurants_table.js", table_js())
