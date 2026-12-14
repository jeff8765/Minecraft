"""The Big Picnic: everything the generator makes for it. The table (the plan, the seats, how rare a
Big Picnic is) is bigpicnic.py; the foods are the three tables in meals.py; the game side is
scripts/bigpicnic.js. Loaded by tools/make_ants.py (after meals_gen: it uses the food pictures).

    - the Picnic Plate (ants:picnic_plate): a place mat, a plate and - standing on it like a flower - the
      picture of the food it holds. Which food: two block states, ants:meal (0 breakfast, 1 lunch,
      2 dinner) and ants:dish (0 = empty, 1 = the first food of that meal's table in meals.py, ...)
    - the Picnic Basket (ants:picnic_basket): the picnic belongs to it
    - the Picnic Seat (ants:picnic_seat): an invisible thing a villager rides, so it sits still for ever
    - scripts/bigpicnic_table.js: the plan and the numbers again, for the script

A picture of the plan and of every plate without the game: python tools/preview_ant_bigpicnic.py <folder>
"""
import json

from PIL import Image

from . import blocks, entities, meals_gen
from .bigpicnic import CELL, CHANCE, CHILD_EVENT, CHILDREN, EDGE, GUESTS, LEGEND, NAME, PLAN, PLAY, SEATS
from .icons import grid
from .jobs_gen import EMPTY_LOOT
from .meals import BREAKFAST, DINNER, MEALS
from .model import hexc, shade

# ---------------------------------------------------------------- things you can tune
PLATE_TICKS = (40, 80)      # a plate looks every 2 to 4 seconds whether the meal has changed / it is time to fill up
BASKET_TICKS = (40, 80)     # the basket looks every 2 to 4 seconds whether its villagers are all still sitting
# ----------------------------------------------------------------------------------------

BLOCK_FORMAT = "1.21.90"    # (needed for blocks with a script component)
PLATE, BASKET, SEAT = "ants:picnic_plate", "ants:picnic_basket", "ants:picnic_seat"
# the meals in the order of the ants:meal block state, each with its table from meals.py
MEAL_TABLES = [("breakfast", BREAKFAST), ("lunch", MEALS), ("dinner", DINNER)]
MOST_DISHES = max(len(table) for _, table in MEAL_TABLES)
NO_BREAK = {"minecraft:destructible_by_mining": False, "minecraft:destructible_by_explosion": False,
            "minecraft:loot": EMPTY_LOOT}
LANG = [f"entity.{SEAT}.name=Picnic Seat"]


# ================================================================ the plan, checked
def plan_size():
    return len(PLAN[0][0]), len(PLAN), len(PLAN[0])      # x, y (layers), z (rows)


def find(letter):
    """Every place a letter stands in the plan: [(x, layer, row), ...]"""
    return [(x, y, z) for y, layer in enumerate(PLAN) for z, row in enumerate(layer) for x, ch in enumerate(row) if ch == letter]


def check_plan():
    sx, sy, sz = plan_size()
    known = set(LEGEND) | {".", " "}
    for y, layer in enumerate(PLAN):
        assert len(layer) == sz and all(len(row) == sx for row in layer), f"layer {y} is not {sx} wide and {sz} deep"
        for row in layer:
            assert set(row) <= known, f"layer {y}: unknown letter in {row!r}"
    assert len(find("K")) == 1 and find("K")[0][1] == 0, "the plan needs one basket (K), on the grass"
    assert find("P"), "the plan needs at least one plate (P)"
    assert MOST_DISHES <= 15, "a meal has more than 15 foods: too many for one block state"
    assert SEATS, "the plan needs at least one seat"
    for seat in SEATS:
        x, z = seat["at"]
        assert 0 <= x < sx and 0 <= z < sz, f"the seat at {seat['at']} is outside the plan"
        assert PLAN[0][z][x] not in "KPf" and all(PLAN[y][z][x] in ". " for y in (1, 2)), f"no room to sit at {seat['at']}"
    x, z = PLAY
    assert PLAN[0][z][x] == ".", "PLAY should be open grass"


# ================================================================ where picnics may be
def _scramble(a, b, salt):
    """The same sum as in scripts/bigpicnic.js (whole numbers under 16 million only)."""
    t = (a * 373 + b * 139 + salt * 59 + 23) % 523
    u = (t * t + a * 41 + b * 89) % 509
    return (u * u + t * 13 + 7) % 499


def spot_of_cell(gx, gz):
    """The picnic spot (x, z: the middle of the picnic) of square gx, gz, or None: this square has none."""
    a, b = gx % 1024, gz % 1024
    if _scramble(a, b, 1) % 100 >= CHANCE * 100:
        return None
    n = CELL - 2 * EDGE
    return gx * CELL + EDGE + _scramble(a, b, 2) % n, gz * CELL + EDGE + _scramble(a, b, 3) % n


# ================================================================ blocks
def _mat(face, x, y, w, h):
    """A white place mat with a checked red border (it lies on a blanket or on the table)."""
    if face not in ("top", "bottom"):
        return hexc("d8342c")
    edge = min(x, y, w - 1 - x, h - 1 - y)
    k = hexc("f6f1e4") if edge >= 2 else hexc(("f6f1e4", "d8342c")[(x + y) % 2]) if edge == 1 else hexc("d8342c")
    return shade(k, -22) if face == "bottom" else k


def _plate(face, x, y, w, h):
    if face == "bottom":
        return hexc("c9c4b8")
    if face == "top":
        edge = min(x, y, w - 1 - x, h - 1 - y)
        return hexc("d9d4c8") if edge == 0 else hexc("ffffff") if edge == 1 else hexc("f4f1e8")
    return hexc("d9d4c8")


def _sprite(icon):
    """Painter for the two crossed planes: the food's own item picture (or nothing at all: an empty plate)."""
    if icon is None:
        return (0, 0, 0, 0)
    px = icon.convert("RGBA").load()
    return lambda face, x, y, w, h: px[x, y] if w == 16 and h == 16 else (0, 0, 0, 0)


def plate_boxes(icon=None):
    """icon: the 16 x 16 picture of the food on the plate (None = the plate is empty)."""
    food = _sprite(icon)
    return [
        {"origin": (-8, 0, -8), "size": (16, 0.5, 16), "paint": _mat},
        {"origin": (-5, 0.5, -5), "size": (10, 1, 10), "paint": _plate},
        # the food: its picture standing up on the plate, twice, crossed like a flower so it shows from every side
        {"origin": (-8, 1.5, 0), "size": (16, 16, 0), "paint": food, "rotation": [0, 45, 0], "pivot": [0, 0, 0]},
        {"origin": (-8, 1.5, 0), "size": (16, 16, 0), "paint": food, "rotation": [0, -45, 0], "pivot": [0, 0, 0]},
    ]


def dish_texture(key):
    return f"picnic_plate_{key}"


def _cloth(face, x, y, w, h):
    """The checked cloth that peeps out of the basket."""
    k = hexc(("f6f1e4", "e2584e", "d8342c")[(x // 2) % 2 + (y // 2) % 2])
    return shade(k, -20) if face == "bottom" else k


def _bread(face, x, y, w, h):
    k = hexc("d9993f")
    if face == "top":
        return shade(k, 16)
    return shade(k, -14) if (y % 3 == 1 and face != "bottom") else k      # the cuts across a long loaf


def _bottle(face, x, y, w, h):
    if face == "top":
        return hexc("c9963f")                 # the cork
    return hexc("f4f1e8") if 2 <= y <= 3 else hexc("3f9a2e")          # green glass with a white label


def basket_boxes():
    wicker, handle = meals_gen._wicker, hexc("8a5a2b")
    return [
        {"origin": (-7, 0, -5), "size": (14, 7, 10), "paint": wicker},           # the basket...
        {"origin": (-6, 7, -4), "size": (12, 1, 8), "paint": _cloth},            # ...a checked cloth over the food...
        {"origin": (-7, 7, -0.5), "size": (1, 6, 1), "paint": handle},           # ...and its handle
        {"origin": (6, 7, -0.5), "size": (1, 6, 1), "paint": handle},
        {"origin": (-7, 13, -0.5), "size": (14, 1, 1), "paint": handle},
        {"origin": (-5, 8, 1), "size": (3, 2, 3), "paint": _bread},              # a loaf
        {"origin": (2, 8, -3), "size": (2, 6, 2), "paint": _bottle},             # a bottle of lemonade
        {"origin": (2.5, 14, -2.5), "size": (1, 1, 1), "paint": hexc("c9963f")},
    ]


def write_blocks(BP, RP, write_json):
    write_json(BP / EMPTY_LOOT, {"pools": []})
    # one texture for every food (the same boxes, only the picture on the two planes differs)
    perms = []
    for mi, (_, table) in enumerate(MEAL_TABLES):
        for di, food in enumerate(table, start=1):
            image, _, _ = blocks.texture(plate_boxes(meals_gen.ICONS[food["key"]]()))
            terrain = blocks.extra_texture(RP, dish_texture(food["key"]), image)
            perms.append({"condition": f"q.block_state('ants:meal') == {mi} && q.block_state('ants:dish') == {di}",
                          "components": {"minecraft:material_instances": {"*": {"texture": terrain, "render_method": "alpha_test"}}}})
    low = {"origin": [-8.0, 0.0, -8.0], "size": [16.0, 6.0, 16.0]}
    blocks.add(BP, RP, write_json, PLATE, "Picnic Plate", plate_boxes(), collision=False, selection=low, sound="stone",
               fmt=BLOCK_FORMAT, category="items", permutations=perms,
               states={"ants:meal": [0, 1, 2], "ants:dish": list(range(MOST_DISHES + 1))},
               components={**NO_BREAK, "minecraft:tick": {"interval_range": list(PLATE_TICKS), "looping": True},
                           "ants:picnic_plate": {}})
    blocks.add(BP, RP, write_json, BASKET, "Picnic Basket", basket_boxes(), sound="wood", fmt=BLOCK_FORMAT, category="items",
               components={**NO_BREAK, "minecraft:tick": {"interval_range": list(BASKET_TICKS), "looping": True},
                           "ants:picnic_basket": {}})


# ================================================================ the seat
def seat_behavior():
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": SEAT, "is_spawnable": False, "is_summonable": True},
        "components": {
            "minecraft:type_family": {"family": ["picnic_seat", "inanimate"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 1, "max": 1},
            # one villager rides it; the script puts the seat where the villager should be (it has no weight and
            # no legs: it stays exactly where it is put, even inside a block)
            "minecraft:rideable": {"seat_count": 1, "family_types": ["villager"], "pull_in_entities": False,
                                   "seats": [{"position": [0.0, 0.0, 0.0]}]},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:persistent": {},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_solids": True},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:conditional_bandwidth_optimization": {},
        },
    }}


def write_seat(BP, RP, write_json):
    write_json(BP / "entities/picnic_seat.json", seat_behavior())
    # nothing to see: a model with no boxes in it
    write_json(RP / "models/entity/picnic_seat.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.ants.picnic_seat", "texture_width": 16, "texture_height": 16,
                        "visible_bounds_width": 1, "visible_bounds_height": 1, "visible_bounds_offset": [0, 0, 0]},
        "bones": [{"name": "seat", "pivot": [0, 0, 0]}]}]})
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(RP / "textures/ants/picnic_seat.png")
    write_json(RP / "entity/picnic_seat.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": SEAT, "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/ants/picnic_seat"}, "geometry": {"default": "geometry.ants.picnic_seat"},
        "render_controllers": ["controller.render.ants.picnic_seat"]}}})
    write_json(RP / "render_controllers/ants_picnic_seat.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.picnic_seat": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                               "textures": ["Texture.default"]}}})


# ================================================================ the guide button's picture
ICONS = {"picnic_basket": lambda: grid([
    "................",
    "....HHHHHHHH....",
    "...H........H...",
    "..H..........H..",
    "..H..........H..",
    ".rRwRrwRrwRrwRr.",
    ".wRrwRrwRrwRrwR.",
    "OOOOOOOOOOOOOOOO",
    "OaBaBaBaBaBaBaBO",
    "ObAbAbAbAbAbAbAO",
    ".OBaBaBaBaBaBaO.",
    ".OAbAbAbAbAbAbO.",
    ".OaBaBaBaBaBaBO.",
    "..ObAbAbAbAbAO..",
    "..OOOOOOOOOOOO..",
    "................",
], {"H": hexc("8a5a2b"), "O": hexc("6b4420"), "a": hexc("c9963f"), "A": hexc("dcae58"), "b": hexc("a87428"), "B": hexc("b9853a"),
    "r": hexc("d8342c"), "R": hexc("e2584e"), "w": hexc("f6f1e4")})}


# ================================================================ the table for the script
def table_js():
    sx, sy, sz = plan_size()
    legend = {ch: [block] if isinstance(block, str) else [block[0], block[1]] for ch, block in LEGEND.items()}
    legend["."] = ["minecraft:air"]
    plan = {"size": [sx, sy, sz], "layers": PLAN, "legend": legend, "basket": find("K")[0], "plates": find("P"),
            "seats": [{"at": [s["at"][0] + 0.5, s["height"], s["at"][1] + 0.5], "faces": [s["faces"][0] + 0.5, s["faces"][1] + 0.5]}
                      for s in SEATS],
            "play": [PLAY[0] + 0.5, PLAY[1] + 0.5]}
    check = sum(PLATE_TICKS) / 2 / 20
    return ("// MADE BY tools/make_ants.py from tools/ants/bigpicnic.py - change it there, not here.\n"
            f"export const NAME = {json.dumps(NAME)};\n"
            f"export const PLATE = {json.dumps(PLATE)};\nexport const BASKET = {json.dumps(BASKET)};\n"
            f"export const SEAT = {json.dumps(SEAT)};\n"
            f"export const MEAL_ORDER = {json.dumps([name for name, _ in MEAL_TABLES])}; // the ants:meal block state: 0, 1, 2\n"
            f"export const SPOTS = {json.dumps({'cell': CELL, 'edge': EDGE, 'chance': CHANCE})}; // blocks: see CELL, EDGE and CHANCE in bigpicnic.py\n"
            f"export const CHECK = {check}; // seconds between a plate's checks (bigpicnic_gen.py)\n"
            f"export const GUESTS = {json.dumps(GUESTS)};\n"
            f"export const CHILDREN = {json.dumps(CHILDREN)};\nexport const CHILD_EVENT = {json.dumps(CHILD_EVENT)};\n"
            f"export const PLAN = {json.dumps(plan)};\n")


# ================================================================ pictures without the game
COLOURS = {"r": "c22d26", "w": "f0ede4", "c": "5fb4e8", "y": "f7d038", "l": "7fcc33", "o": "f58a25", "t": "b8945a", "s": "9c7a48",
           "f": "7a5a30", "L": "ffd86b", "R": "c22d26", "Y": "f7d038", "K": "c9963f", "P": "ffffff", ".": "6fae4a", " ": "6fae4a"}


def preview(out_dir):
    """The plan seen from above (one picture per layer, the seats marked) and every plate's texture. -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sx, sy, sz = plan_size()
    Z = 24
    sheet = Image.new("RGBA", ((sx * Z + Z) * sy + Z, sz * Z + 2 * Z), (255, 255, 255, 255))
    for ly, layer in enumerate(PLAN):
        for lz, row in enumerate(layer):
            for lx, ch in enumerate(row):
                k = hexc(COLOURS[ch]) if ly == 0 or ch != " " else (230, 230, 230, 255)
                tile = Image.new("RGBA", (Z - 1, Z - 1), k)
                sheet.paste(tile, (Z + ly * (sx * Z + Z) + lx * Z, Z + lz * Z))
        if ly == 0:
            for seat in SEATS:
                x, z = seat["at"]
                dot = Image.new("RGBA", (Z // 2, Z // 2), (90, 60, 160, 255))
                sheet.paste(dot, (Z + x * Z + Z // 4, Z + z * Z + Z // 4))
            dot = Image.new("RGBA", (Z // 3, Z // 3), (255, 120, 200, 255))
            sheet.paste(dot, (Z + PLAY[0] * Z + Z // 3, Z + PLAY[1] * Z + Z // 3))
    sheet.save(out_dir / "bigpicnic_plan.png")
    foods = [f for _, table in MEAL_TABLES for f in table]
    icons = Image.new("RGBA", (len(foods) * 136 + 8, 280), (111, 174, 74, 255))
    for i, food in enumerate(foods):
        image, _, _ = blocks.texture(plate_boxes(meals_gen.ICONS[food["key"]]()))
        big = image.resize((image.width * 2, image.height * 2), Image.NEAREST)
        icons.paste(big, (8 + i * 136, 8), big)
        pic = meals_gen.ICONS[food["key"]]().resize((128, 128), Image.NEAREST)
        icons.paste(pic, (8 + i * 136, 144), pic)
    icons.save(out_dir / "bigpicnic_plates.png")
    basket, _, _ = blocks.texture(basket_boxes())
    basket.resize((basket.width * 6, basket.height * 6), Image.NEAREST).save(out_dir / "bigpicnic_basket_texture.png")
    return [out_dir / "bigpicnic_plan.png", out_dir / "bigpicnic_plates.png", out_dir / "bigpicnic_basket_texture.png"]


def write(BP, RP, write_json, write_text):
    check_plan()
    write_blocks(BP, RP, write_json)
    write_seat(BP, RP, write_json)
    write_text(BP / "scripts/bigpicnic_table.js", table_js())
