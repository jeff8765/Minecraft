"""Santa's Workshop: everything the generator makes for it. The table (how rare, how big, who lives there,
the toys and treats, the prizes) is santa.py; the game side is scripts/santa.js. Loaded by tools/make_ants.py.

    - THE PLAN of the building: the snowy yard, the red-and-white house with its two floors and pointed roof,
      the rooms and everything in them, worked out here from the sizes in santa.py and written to
      scripts/santa_table.js as a short list of boxes ("fill this box with that block"). The plan is checked
      here, without the game: can you walk from the front door to every room and up the stairs? Is any
      place inside dark? Does every stocking, shelf and chest have a place to stand next to it?
    - the mobs: ants:santa (the boss), ants:elf, and ants:santa_goal (a thing nobody sees: the place Santa
      is walking to)
    - the blocks: ants:stocking (state ants:full, ants:colour), ants:toy_shelf (state ants:toy: 0 = empty,
      1.. = that toy of santa.py), ants:present (ants:colour) and the prize ants:nest_stocking (ants:full)
    - the items: six toys, six treats, the Santa Hat, the Big Gift Sack, the Lump of Coal - and the Santa
      Hat on every ant model
    - scripts/santa_table.js: all of it again, for the script

Pictures without the game: python tools/preview_ant_santa.py <folder>

Words used for places in the plan: x runs from west to east, z from north (the back of the house) to south
(the front door), y from the ground floor's floor blocks (0) up. The HOUSE's north-west corner is x 0, z 0;
the yard round it has smaller (negative) and bigger numbers.
"""
import json
import math

from PIL import Image, ImageDraw

from . import blocks, bosses_gen, entities, model, shop
from .bosses_gen import Shape, speck
from .jobs_gen import EMPTY_LOOT, NO_MINING
from .model import hexc, shade
from .santa import (BOSS, CELL, CHANCE, COAL_NAME, CONVEYOR, DEEP, EDGE, ELF, ELVES, FAIRY_LIGHTS, FLOOR_HEIGHT, HAT_NAME, LOOK, LOOT,
                    NAME, NEST_STOCKING_NAME, PRESENTS, SACK, SACK_NAME, SANTA, STOCKINGS, TOY_STACK, TOYS, TREATS, WIDE, YARD)

W, D, FH = WIDE, DEEP, FLOOR_HEIGHT
FLOORS = 2
TOP = FLOORS * FH                 # the level of the ceiling over the top floor
X0, X1 = -YARD["west"], W - 1 + YARD["east"]      # the whole plan, yard and all
Z0, Z1 = -YARD["north"], D - 1 + YARD["south"]
DIV = 13                          # the inside wall that runs from west to east (the fireplace is in it)
CROSS = 24                        # the inside wall that runs from north to south, downstairs
CROSS_UP = 18                     # ...and upstairs, between Santa's office and the elves' bunk room
DOOR_X = (17, 19)                 # the front door
CHIMNEY_X, CHIMNEY_Z = (9, 11), (DIV - 1, DIV)
ROOF = 7                          # layers of roof over the ceiling
Y1 = TOP + ROOF + 3               # the smoke comes out up here
SX, SY, SZ = X1 - X0 + 1, Y1 + 1, Z1 - Z0 + 1
STAIR_X, STAIR_Z = (1, 2), 22     # the stairs: two wide along the west wall; the first step is at z 22 and they climb north
TREE = (21, 19)                   # the big tree in the stocking hall (it grows up through a hole in the upper floor)
SANTA_MOB, ELF_MOB, GOAL_MOB = "ants:santa", "ants:elf", "ants:santa_goal"
STOCKING, SHELF, PRESENT, NEST_STOCKING = "ants:stocking", "ants:toy_shelf", "ants:present", "ants:nest_stocking"
HAT_ITEM, SACK_ITEM, COAL_ITEM = "ants:santa_hat", "ants:gift_sack", "ants:lump_of_coal"

assert W % 4 == 1 and D % 4 == 1, "WIDE and DEEP must be a multiple of 4, plus 1 (the beams stand every 4 blocks)"
assert W >= 37 and D >= 25 and FH == 5, "the rooms are laid out for a house at least 37 x 25 with floors 5 apart"
assert len(TOYS) == 6, "the toy workshop has six toy shelves: santa.py TOYS needs six rows"
assert ELVES == 6, "the plan has six places for elves"
# the first time the baby ants get each kind of toy pays a little prize (the points are in shop.py)
for _t in TOYS:
    shop.FIRSTS.setdefault(f"toy_{_t['key']}", {"points": shop.TOY_FIRST_POINTS, "say": f"The baby ants got their first {_t['name']}!"})


# ================================================================ the blocks of the plan
# name -> (block, states, kind, late)   kind: "solid" (a whole block), "pass" (you can walk through it), "low" (furniture),
#                                             "stairs"; late things need the block they hang from or stand on first
def _b(block, kind="solid", late=False, **states):
    return (block, states, kind, late)


def _named(entry, kind="solid", late=False):
    if isinstance(entry, str):
        return (entry, {}, kind, late)
    return (entry[0], dict(entry[1]), kind, late)


def _stairs(block, toward):
    # (measured in the game: weirdo_direction 0 = the high side is east, 1 = west, 2 = south, 3 = north)
    return (block, {"weirdo_direction": "ewsn".index(toward), "upside_down_bit": False}, "stairs", False)


BLOCKS = {
    "floor": _named(LOOK["floor"]), "wall": _named(LOOK["wall"]), "trim": _named(LOOK["trim"]), "pillar": _named(LOOK["pillar"]),
    "window": _named(LOOK["window"]), "inner_wall": _named(LOOK["inner_wall"]), "skirting": _named(LOOK["skirting"]),
    "roof": _named(LOOK["roof"]), "chimney": _named(LOOK["chimney"]), "yard": _named(LOOK["yard"]), "path": _named(LOOK["path"]),
    "rail": _named(LOOK["rail"], "low"), "lamp": _named(LOOK["lamp"], "pass", late=True),
    "cane_red": _named(LOOK["cane_red"]), "cane_white": _named(LOOK["cane_white"]),
    "sleigh": _named(LOOK["sleigh"]), "sleigh_trim": _named(LOOK["sleigh_trim"]),
    **{f"stairs_{t}": _stairs(LOOK["stairs"], t) for t in "ewsn"},
    **{f"light_{n}": _b(b) for n, b in enumerate(FAIRY_LIGHTS)},
    **{f"belt_{n}": _b(b, "pass", late=True) for n, b in enumerate(sorted(set(CONVEYOR)))},
    "log": _b("minecraft:spruce_log"), "leaves": _b("minecraft:spruce_leaves", persistent_bit=True), "star": _b("minecraft:glowstone"),
    "fire": _b("minecraft:campfire", "low", late=True),
    "mantle": _b("minecraft:spruce_slab", "low", **{"minecraft:vertical_half": "bottom"}),
    "table": _b("minecraft:spruce_slab", "low", **{"minecraft:vertical_half": "top"}),
    "bench_0": _b("minecraft:crafting_table"), "bench_1": _b("minecraft:fletching_table"), "bench_2": _b("minecraft:smithing_table"),
    "loom": _b("minecraft:loom"), "barrel": _b("minecraft:barrel", facing_direction=1), "shelf": _b("minecraft:bookshelf"),
    "map_table": _b("minecraft:cartography_table"), "hay": _b("minecraft:hay_block"),
    "cauldron": _b("minecraft:cauldron", "low", fill_level=6, cauldron_liquid="water"),
    "cake": _b("minecraft:cake", "low", late=True), "candle": _b("minecraft:candle", "pass", late=True, candles=2, lit=True),
    "gingerbread": _b("minecraft:brown_terracotta"), "sack": _b("minecraft:brown_wool"),
    **{f"smoker_{t}": _b("minecraft:smoker", **{"minecraft:cardinal_direction": t}) for t in ("south",)},
    **{f"furnace_{t}": _b("minecraft:furnace", **{"minecraft:cardinal_direction": t}) for t in ("south",)},
    **{f"chest_{t}": _b("minecraft:chest", "low", **{"minecraft:cardinal_direction": t}) for t in ("north", "south", "west")},
    "lectern": _b("minecraft:lectern", "low", **{"minecraft:cardinal_direction": "south"}),
    # (measured in the game: a bed's direction 2 = its pillow end is north of its foot end)
    **{f"bed_{part}": _b("minecraft:bed", "low", late=True, direction=2, head_piece_bit=part == "head") for part in ("head", "foot")},
    **{f"carpet_{c}": _b(f"minecraft:{c}_carpet", "pass", late=True) for c in ("red", "white", "green")},
    **{f"wool_{c}": _b(f"minecraft:{c}_wool") for c in ("red", "green", "light_blue")},
    "chair": _stairs("minecraft:red_nether_brick_stairs", "n"),
    **{f"stocking_{n}": _b(STOCKING, "pass", **{"ants:full": True, "ants:colour": n}) for n in range(len(STOCKINGS))},
    **{f"shelf_{n}": _b(SHELF, "low", **{"ants:toy": n}) for n in range(1, len(TOYS) + 1)},
    **{f"present_{n}": _b(PRESENT, "low", **{"ants:colour": n}) for n in range(len(PRESENTS))},
}
# Blocks that are put down one at a time, never as a box of several (see mansion_gen.py: beds)
ONE_BY_ONE = {k for k, b in BLOCKS.items() if b[0] == "minecraft:bed"}
BELT = sorted(set(CONVEYOR))


# ================================================================ the plan
class Plan:
    """The building as one big grid of block names (None = air)."""

    def __init__(self):
        self.cells = {}            # (x, y, z) -> block name
        self.chests = []           # (x, y, z, kind of loot)
        self.rooms = []            # (name, a free place inside it) for the checks
        self.elves = []            # (x, y, z, the way it looks: 0 = south, 180 = north)
        self.stockings = []        # (x, y, z, colour)
        self.shelves = []          # (x, y, z, toy: 1 = the first toy of santa.py)
        self.presents = []         # (x, y, z)
        self.belt = []             # (x, y, z) of the conveyor's carpets, from west to east

    def put(self, x, y, z, name):
        assert X0 <= x <= X1 and 0 <= y <= Y1 and Z0 <= z <= Z1, (x, y, z, name)
        if name is None:
            self.cells.pop((x, y, z), None)
        else:
            assert name in BLOCKS, name
            self.cells[(x, y, z)] = name

    def box(self, x0, y0, z0, x1, y1, z1, name):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.put(x, y, z, name)

    def get(self, x, y, z):
        return self.cells.get((x, y, z))

    def kind(self, x, y, z):
        name = self.cells.get((x, y, z))
        return "air" if name is None else BLOCKS[name][2]


# where Santa stands and walks to: the toy workshop (where he starts and where the battle is), the stocking hall, his office
POSTS = {"workshop": (12, 1, 8), "hall": (14, 1, 19), "office": (9, FH + 1, 6)}
ROUND = ["workshop", "hall", "office", "hall"]          # the order he visits them in, again and again
FRONT = (18, 1, Z1 - 1)                                # out on the path: where a caught ant is put down
DOOR = (18, 1, D - 1)
LECTERN = (13, FH + 1, 4)                              # the Naughty & Nice List


# Santa's way from one floor to the other: the place at the bottom of the stairs, and the place at their top
STAIRS_FOOT = (STAIR_X[0], 1, STAIR_Z + 1)
STAIRS_HEAD = (STAIR_X[0], FH + 1, STAIR_Z - FH - 1)


def stair_cells():
    """[(z, y)] of the steps from the bottom one up (they are STAIR_X wide and climb north)."""
    return [(STAIR_Z - i, 1 + i) for i in range(FH)]


def _tree(p, cx, cz, height, lights=True):
    """A spruce tree with its lowest branches two blocks up: trunk, rings of needles, fairy lights, a star on top."""
    top = height
    p.box(cx, 1, cz, cx, top - 1, cz, "log")
    n = 0
    for y in range(3, top + 1):
        wide = 2 if y - 3 < (top - 3) * 0.45 else 1
        if y == top:
            wide = 0
        for dx in range(-wide, wide + 1):
            for dz in range(-wide, wide + 1):
                if abs(dx) + abs(dz) > wide + (1 if wide == 2 else 0) or (dx == 0 and dz == 0 and y < top):
                    continue
                name = "leaves"
                if lights and wide and abs(dx) + abs(dz) == wide and (dx == 0 or dz == 0):
                    name = f"light_{n % len(FAIRY_LIGHTS)}" if (n + y) % 2 == 0 else "leaves"
                    n += 1
                p.put(cx + dx, y, cz + dz, name)
    p.put(cx, top + 1, cz, "star")


def build_plan():
    p = Plan()
    # ---- the yard: Santa's magic snow, and the path to the door
    p.box(X0, 0, Z0, X1, 0, Z1, "yard")
    p.box(DOOR_X[0], 0, D, DOOR_X[1], 0, Z1, "path")
    # ---- floors, the outside walls, the beams and the windows
    for k in range(FLOORS + 1):
        p.box(0, k * FH, 0, W - 1, k * FH, D - 1, "floor")
    for y in range(TOP + 1):
        level = y % FH
        for x in range(W):
            for z in range(D):
                if x not in (0, W - 1) and z not in (0, D - 1):
                    continue
                beam = (x % 4 == 0) if z in (0, D - 1) else (z % 4 == 0)
                if beam:
                    name = "pillar"
                elif level == 0:
                    name = "wall" if y == 0 else "trim"
                elif level in (2, 3):
                    name = "window"
                else:
                    name = "wall"
                p.put(x, y, z, name)
    # fairy lights along the front and the back of the house, under the roof
    for z in (0, D - 1):
        for n, x in enumerate(range(2, W - 1, 2)):
            if x % 4:
                p.put(x, TOP, z, f"light_{n % len(FAIRY_LIGHTS)}")
    p.box(DOOR_X[0], 1, D - 1, DOOR_X[1], 3, D - 1, None)                 # the front door
    # ---- the candy-cane posts by the door, a fairy light on each
    for x in (DOOR_X[0] - 1, DOOR_X[1] + 1):
        for y in range(1, 5):
            p.put(x, y, D, "cane_red" if y % 2 else "cane_white")
        p.put(x, 5, D, "light_0")
    # ---- the walls inside
    def wall(x0, z0, x1, z1, floor):
        y0 = floor * FH
        p.box(x0, y0 + 1, z0, x1, y0 + 1, z1, "skirting")
        p.box(x0, y0 + 2, z0, x1, y0 + FH - 1, z1, "inner_wall")

    def door(x0, z0, x1, z1, floor, high=3):
        p.box(x0, floor * FH + 1, z0, x1, floor * FH + high, z1, None)

    for floor in range(FLOORS):
        wall(1, DIV, W - 2, DIV, floor)
    wall(CROSS, 1, CROSS, D - 2, 0)
    wall(CROSS_UP, 1, CROSS_UP, DIV - 1, 1)
    wall(CROSS, DIV + 1, CROSS, D - 2, 1)
    door(18, DIV, 20, DIV, 0)                    # stocking hall <-> toy workshop
    door(CROSS, 5, CROSS, 6, 0)                  # toy workshop <-> kitchen
    door(CROSS, 14, CROSS, 15, 0)                # stocking hall <-> wrapping room
    door(30, DIV, 31, DIV, 0)                    # kitchen <-> wrapping room
    door(4, DIV, 5, DIV, 1)                      # landing <-> Santa's office
    door(20, DIV, 21, DIV, 1)                    # landing <-> bunk room
    door(CROSS, 14, CROSS, 15, 1)                # landing <-> storeroom
    # ---- the great fireplace (in the wall between the hall and the workshop) and its chimney
    cx0, cx1 = CHIMNEY_X
    p.box(cx0 - 1, 1, DIV - 1, cx1 + 1, FH - 1, DIV, "chimney")
    p.box(cx0, 1, DIV, cx1, 2, DIV, None)                                  # the fire's hole, open to the hall
    p.put((cx0 + cx1) // 2, 1, DIV, "fire")
    p.box(cx0, FH, CHIMNEY_Z[0], cx1, TOP + ROOF + 2, CHIMNEY_Z[1], "chimney")
    # the long mantle and the row of stockings under it
    p.box(3, 3, DIV + 1, 17, 3, DIV + 1, "mantle")
    n = 0
    for x in list(range(4, cx0 - 1)) + list(range(cx1 + 2, 17)):
        p.put(x, 2, DIV + 1, f"stocking_{n % len(STOCKINGS)}")
        p.stockings.append((x, 2, DIV + 1, n % len(STOCKINGS)))
        n += 1
    # ---- the stairs (stocking hall, along the west wall) and the hole they come up through
    for i, (z, y) in enumerate(stair_cells()):
        for x in range(STAIR_X[0], STAIR_X[1] + 1):
            if i:
                p.box(x, 1, z, x, y - 1, z, "floor")                       # solid under every step
            p.put(x, y, z, "stairs_n")
            if 0 < i < FH - 1:
                p.put(x, FH, z, None)
                p.put(x, FH + 1, z, None)
    for z in range(STAIR_Z - FH + 1, STAIR_Z + 1):                          # a rail round the hole, upstairs
        p.put(STAIR_X[1] + 1, FH + 1, z, "rail")
    p.box(STAIR_X[0], FH + 1, STAIR_Z, STAIR_X[1], FH + 1, STAIR_Z, "rail")
    # ---- the big tree in the stocking hall, growing up through the upper floor, with presents under it
    tx, tz = TREE
    p.box(tx - 2, FH, tz - 2, tx + 2, FH, tz + 2, None)
    _tree(p, tx, tz, FH + 2)
    for x in range(tx - 3, tx + 3):
        p.put(x, FH + 1, tz - 3, "rail")
        p.put(x, FH + 1, tz + 3, "rail")
    for z in range(tz - 3, tz + 4):
        p.put(tx - 3, FH + 1, z, "rail")
    for n, (dx, dz) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1), (0, 2), (2, 0)]):
        p.put(tx + dx, 1, tz + dz, f"present_{n % len(PRESENTS)}")
        p.presents.append((tx + dx, 1, tz + dz))
    # ---- the toy workshop (north-west, the biggest room: the battle is here)
    for n, x in enumerate((4, 8, 12, 16)):
        p.put(x, 1, 1, f"bench_{n % 3}")
        p.elves.append((x, 1, 2, 180))
    p.put(20, 1, 1, "loom")
    p.put(21, 1, 1, "barrel")
    for n, x in enumerate(range(3, 22)):                                    # the conveyor: a line of carpet on the floor
        p.put(x, 1, 4, f"belt_{BELT.index(CONVEYOR[n % len(CONVEYOR)])}")
        p.belt.append((x, 1, 4))
    for n in range(len(TOYS)):                                              # the toy shelves, along the west wall
        p.put(1, 1, 1 + 2 * n, f"shelf_{n + 1}")
        p.shelves.append((1, 1, 1 + 2 * n, n + 1))
    for x, z in ((6, 7), (12, 3), (18, 7), (12, 10), (3, 11), (22, 11), (22, 2)):
        p.put(x, FH - 1, z, "lamp")
    p.rooms.append(("toy workshop", POSTS["workshop"]))
    # ---- the kitchen (north-east): smokers and furnaces, the cookie table with a gingerbread house on it
    for x, name in zip(range(26, 33), ("smoker_south", "furnace_south", "smoker_south", "bench_0", "cauldron", "barrel", "barrel")):
        p.put(x, 1, 1, name)
    p.put(32, 2, 1, "barrel")
    p.box(28, 1, 7, 32, 1, 8, "table")
    p.put(29, 2, 7, "cake")
    p.put(31, 2, 7, "gingerbread")
    p.put(31, 3, 7, "carpet_white")                                         # (the icing on its roof)
    p.put(30, 2, 8, "candle")
    p.put(32, 2, 8, "cake")
    p.elves.append((30, 1, 6, 0))
    for x, z in ((27, 4), (33, 4), (27, 10), (33, 10)):
        p.put(x, FH - 1, z, "lamp")
    p.rooms.append(("kitchen", (30, 1, 4)))
    # ---- the stocking hall (south-west): a rug and two chairs in front of the fire
    p.box(8, 1, DIV + 2, 12, 1, DIV + 4, "carpet_red")
    for x in (8, 12):
        p.put(x, 1, DIV + 6, "stairs_s")
    p.box(18, 1, D - 4, 18, 1, D - 2, "carpet_red")                          # from the front door in
    for x, z in ((5, 16), (12, 21), (16, 16), (5, 21), (21, 15), (21, 23), (17, 21)):
        if p.get(x, FH, z) == "floor":
            p.put(x, FH - 1, z, "lamp")
    p.rooms.append(("stocking hall", POSTS["hall"]))
    # ---- the wrapping room (south-east): a table, and stacks of presents
    p.box(29, 1, 19, 31, 1, 20, "table")
    p.put(30, 2, 19, "present_0")
    p.presents.append((30, 2, 19))
    p.put(29, 1, 22, "loom")
    n = 0
    for z in range(15, D - 1):
        tall = 2 if z % 3 == 0 else 1
        for y in range(1, tall + 1):
            p.put(W - 2, y, z, f"present_{n % len(PRESENTS)}")
            p.presents.append((W - 2, y, z))
            n += 1
    for x in range(26, 33, 2):
        p.put(x, 1, D - 2, f"present_{n % len(PRESENTS)}")
        p.presents.append((x, 1, D - 2))
        n += 1
    p.elves.append((30, 1, 18, 0))
    for x, z in ((27, 16), (33, 16), (27, 21), (33, 21)):
        p.put(x, FH - 1, z, "lamp")
    p.rooms.append(("wrapping room", (27, 1, 17)))
    # ---- upstairs: Santa's office (north-west)
    y = FH + 1
    p.box(8, y, 1, 10, y + 1, 1, "wool_red")                                 # the big red chair: its back...
    p.put(8, y, 2, "wool_red")                                              # ...its arms...
    p.put(10, y, 2, "wool_red")
    p.put(9, y, 2, "chair")                                                 # ...and the seat
    p.box(7, y, 4, 11, y, 4, "table")                                       # his desk
    p.put(8, y + 1, 4, "candle")
    p.put(LECTERN[0], LECTERN[1], LECTERN[2], "lectern")                    # the Naughty & Nice List
    p.put(4, y, 1, "map_table")                                             # a map of the world: sea and land
    for x in range(3, 7):
        for yy in (y + 1, y + 2):
            p.put(x, yy, 1, "wool_green" if (x * 3 + yy) % 4 < 2 else "wool_light_blue")
    p.box(15, y, 1, 16, y + 1, 1, "shelf")
    p.box(6, y, 6, 12, y, 7, "carpet_red")
    for x, z in ((4, 4), (13, 8), (5, 10), (14, 2)):
        p.put(x, TOP - 1, z, "lamp")
    p.rooms.append(("Santa's office", POSTS["office"]))
    # ---- the elves' bunk room (north-east)
    for x in range(21, 32, 2):
        p.put(x, y, 1, "bed_head")
        p.put(x, y, 2, "bed_foot")
    p.put(34, y, 1, "chest_south")
    p.chests.append((34, y, 1, "bunk"))
    p.box(22, y, 6, 30, y, 7, "carpet_green")
    for x, z in ((22, 5), (31, 5), (22, 10), (31, 10)):
        p.put(x, TOP - 1, z, "lamp")
    p.rooms.append(("bunk room", (26, y, 8)))
    # ---- the storeroom (south-east): chests and barrels
    for z in (17, 19, 21):
        p.put(W - 2, y, z, "chest_west")
        p.chests.append((W - 2, y, z, "store"))
    p.put(30, y, D - 2, "chest_north")
    p.chests.append((30, y, D - 2, "store"))
    for x in (26, 27, 33):
        p.put(x, y, D - 2, "barrel")
    p.put(26, y + 1, D - 2, "barrel")
    p.put(28, y, D - 2, "hay")
    for x, z in ((27, 16), (32, 16), (27, 21), (32, 21)):
        p.put(x, TOP - 1, z, "lamp")
    p.rooms.append(("storeroom", (29, y, 18)))
    # ---- the landing (south-west): where the stairs come up, looking down on the tree
    p.box(5, y, 16, 14, y, 17, "carpet_red")
    for x, z in ((5, 15), (12, 20), (16, 15), (6, 22), (16, 23), (21, 14)):
        p.put(x, TOP - 1, z, "lamp")
    p.rooms.append(("landing", (10, y, 20)))
    # ---- the roof: thick snow, with white gable ends; the chimney sticks out of it and smokes
    for j in range(1, ROOF + 1):
        z0, z1 = 2 * j - 3, D - 1 - (2 * j - 3)
        for z in range(z0, z1 + 1):
            for x in range(W):
                if CHIMNEY_X[0] <= x <= CHIMNEY_X[1] and CHIMNEY_Z[0] <= z <= CHIMNEY_Z[1]:
                    continue
                covered = j < ROOF and z0 + 2 <= z <= z1 - 2
                p.put(x, TOP + j, z, "trim" if x in (0, W - 1) and covered else "roof")
    for z in range(CHIMNEY_Z[0], CHIMNEY_Z[1] + 1):
        p.put((CHIMNEY_X[0] + CHIMNEY_X[1]) // 2, TOP + ROOF + 3, z, "fire")
    # ---- outside: trees with fairy lights, the sleigh, snowbanks by the path
    _tree(p, 8, D + 3, 6)
    _tree(p, 28, D + 3, 6)
    _tree(p, W + 5, D - 2, 6)
    _sleigh(p, W + 3, 9)
    for x in (DOOR_X[0] - 2, DOOR_X[1] + 2):
        p.box(x, 1, Z1 - 2, x, 1, Z1 - 1, "yard")
    return p


def _sleigh(p, x, z):
    """Santa's sleigh: three wide, pointing south. x, z = its north-west corner."""
    for xx in (x, x + 2):
        p.box(xx, 1, z, xx, 1, z + 5, "sleigh_trim")                        # the runners...
        p.put(xx, 2, z + 6, "sleigh_trim")                                  # ...curling up at the front
        p.put(xx, 1, z + 6, "sleigh_trim")
    p.box(x, 2, z, x + 2, 2, z + 4, "sleigh")                               # the floor
    p.box(x, 3, z, x + 2, 4, z, "sleigh")                                   # the high back
    p.box(x, 3, z + 1, x, 3, z + 3, "sleigh")                               # the sides
    p.box(x + 2, 3, z + 1, x + 2, 3, z + 3, "sleigh")
    p.box(x, 3, z + 4, x + 2, 3, z + 4, "sleigh")                           # the front board, with a golden middle
    p.put(x + 1, 3, z + 4, "sleigh_trim")
    p.put(x + 1, 3, z + 1, "sack")                                          # the sack of presents behind the seat
    p.put(x + 1, 4, z + 1, "sack")
    p.put(x + 1, 3, z + 2, "stairs_n")                                      # the seat


def walk_route():
    """The way a visitor walks from the path to Santa's office, as places to head for one after the other
    (the middle of a block; y = where the feet are). The test walks a player along it."""
    steps = stair_cells()
    foot, head = steps[0][0] + 1, steps[-1][0] - 2
    up = FH + 1
    assert foot == D - 2
    return [FRONT, (18, 1, foot), (STAIR_X[0], 1, foot), (STAIR_X[0], up, head), (4, up, head),
            (4, up, DIV - 2), (POSTS["office"][0], up, DIV - 2), POSTS["office"]]


# ---------------------------------------------------------------- checking it (no game needed)
def _free(p, x, y, z):
    return p.kind(x, y, z) in ("air", "pass")


def _stand(p, x, y, z):
    """Can you stand here: something to stand on, and two blocks of room?"""
    if not (X0 <= x <= X1 and Z0 <= z <= Z1 and 0 < y < Y1 - 1):
        return False
    return _free(p, x, y, z) and _free(p, x, y + 1, z) and p.kind(x, y - 1, z) in ("solid", "stairs")


def reachable(p, start=FRONT):
    """Every place you can walk to from the path. You only get UP by a stair block (no jumping), and never
    drop more than one block: so this is what Santa, or a careful visitor, can reach."""
    seen, todo = {start}, [start]
    assert _stand(p, *start), "nobody can stand on the path in front of the house"
    while todo:
        x, y, z = todo.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            for ny in (y, y + 1, y - 1):
                if (nx, ny, nz) in seen or not _stand(p, nx, ny, nz):
                    continue
                if ny == y + 1 and p.kind(nx, y, nz) != "stairs":
                    continue
                if ny == y - 1 and p.kind(x, y - 1, z) != "stairs":
                    continue
                seen.add((nx, ny, nz))
                todo.append((nx, ny, nz))
                break
    return seen


# how bright the plan's own lights are (the game's numbers; a lit candle block here holds two candles)
LIGHTS = {"minecraft:lantern": 15, "minecraft:campfire": 15, "minecraft:glowstone": 15, "minecraft:candle": 6,
          **{b: 15 for b in FAIRY_LIGHTS}}


def light_map(p):
    """How bright every open place is by the plan's own lamps alone: light spreads from block to block and loses
    one each step, and does not go through walls and floors. -> {(x, y, z): 1..15}"""
    light, todo = {}, []
    for pos, name in p.cells.items():
        glow = LIGHTS.get(BLOCKS[name][0], 0)
        if glow:
            light[pos] = glow
            todo.append(pos)
    while todo:
        nxt = []
        for x, y, z in todo:
            here = light[(x, y, z)]
            if here <= 1:
                continue
            for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if not (X0 <= q[0] <= X1 and 0 <= q[1] <= Y1 and Z0 <= q[2] <= Z1):
                    continue
                if p.kind(*q) in ("solid", "stairs"):
                    continue
                if light.get(q, 0) < here - 1:
                    light[q] = here - 1
                    nxt.append(q)
        todo = nxt
    return light


def inside(x, z):
    return 0 < x < W - 1 and 0 < z < D - 1


def add_snow(p):
    """Snowdrifts on the yard: a block of snow here and there. (Measured in the game: LOOSE snow - snow layers - slowly
    melts away in a warm place, a few heaps every minute. Whole snow blocks stay.) Never on the path, right by the
    walls or where a caught ant is put down."""
    keep_clear = {(x, z) for x in range(DOOR_X[0] - 2, DOOR_X[1] + 3) for z in range(D, Z1 + 1)}
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            if (-2 <= x < W + 2 and -2 <= z < D + 2) or (x, z) in keep_clear:
                continue
            if p.get(x, 0, z) != "yard" or any(p.get(x + dx, y, z + dz) is not None for dx in (-1, 0, 1) for dz in (-1, 0, 1) for y in (1, 2)):
                continue
            if speck(x, 7, z, 121) < 0.15:
                p.put(x, 1, z, "yard")


def check_plan(p):
    ok = reachable(p)
    light = light_map(p)
    dark = sorted(q for q in ok if inside(q[0], q[2]) and light.get(q, 0) < 2)
    assert not dark, f"{len(dark)} places in the house are dark (monsters would turn up there), e.g. {dark[:6]}"
    for name, place in p.rooms:
        assert place in ok, f"the {name} cannot be reached from the front door (at {place})"
    for name, post in POSTS.items():
        assert post in ok, f"Santa's place in the {name} cannot be reached: {post}"
    assert STAIRS_FOOT in ok and STAIRS_HEAD in ok, "the two ends of the stairs must be places to stand"
    assert len(p.elves) == ELVES, len(p.elves)
    for x, y, z, _ in p.elves:
        assert (x, y, z) in ok, f"an elf would stand where nobody can walk: {(x, y, z)}"
    near = lambda x, y, z, yy=None: any((x + dx, y if yy is None else yy, z + dz) in ok for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))  # noqa: E731
    for x, y, z, kind in p.chests:
        assert kind in LOOT, kind
        assert near(x, y, z), f"nobody can get to the chest at {(x, y, z)}"
    for x, y, z, _ in p.shelves:
        assert near(x, y, z), f"nobody can get to the toy shelf at {(x, y, z)}"
    for x, y, z, _ in p.stockings:
        assert (x, y - 1, z) in ok or near(x, y, z, y - 1), f"nobody can get to the stocking at {(x, y, z)}"
        assert p.get(x, y + 1, z) == "mantle", "a stocking hangs under the mantle"
    assert sorted(t for *_, t in p.shelves) == list(range(1, len(TOYS) + 1)), "one shelf for every toy"
    assert near(*LECTERN) and p.get(*LECTERN) == "lectern"
    route = walk_route()
    for a, b in zip(route, route[1:]):
        assert a in ok and b in ok, f"the walk goes through a wall near {a} -> {b}"
        assert a[0] == b[0] or a[2] == b[2], f"the walk must go straight from {a} to {b}"
        n = max(abs(a[0] - b[0]), abs(a[2] - b[2]))
        for i in range(n + 1):                          # ...and nothing stands in the way of a straight walk
            x, z = a[0] + (b[0] - a[0]) * i // max(1, n), a[2] + (b[2] - a[2]) * i // max(1, n)
            assert any((x, y, z) in ok for y in range(min(a[1], b[1]), max(a[1], b[1]) + 1)), f"something is in the way at {(x, z)} between {a} and {b}"
    for (x, y, z), name in p.cells.items():
        if BLOCKS[name][3] and name != "lamp":                              # late things stand on something
            assert p.kind(x, y - 1, z) in ("solid", "low", "stairs"), f"{name} at {(x, y, z)} has nothing under it"
        if name == "lamp":
            assert p.kind(x, y + 1, z) == "solid", f"the lamp at {(x, y, z)} has nothing to hang from"
    return ok


# ---------------------------------------------------------------- the plan as a list of boxes
def boxes_of(p, wanted):
    """Cut the cells whose block passes `wanted` into as few boxes as an easy rule finds:
    [(block name, x0, y0, z0, x1, y1, z1), ...]"""
    left = {pos for pos, name in p.cells.items() if wanted(name)}
    out = []
    for pos in sorted(left, key=lambda t: (t[1], t[2], t[0])):
        if pos not in left:
            continue
        x, y, z = pos
        name = p.cells[pos]

        def same(a, b, c):
            return name not in ONE_BY_ONE and (a, b, c) in left and p.cells[(a, b, c)] == name
        x1 = x
        while same(x1 + 1, y, z):
            x1 += 1
        z1 = z
        while all(same(a, y, z1 + 1) for a in range(x, x1 + 1)):
            z1 += 1
        y1 = y
        while all(same(a, y1 + 1, c) for a in range(x, x1 + 1) for c in range(z, z1 + 1)):
            y1 += 1
        for a in range(x, x1 + 1):
            for b in range(y, y1 + 1):
                for c in range(z, z1 + 1):
                    left.discard((a, b, c))
        out.append((name, x, y, z, x1, y1, z1))
    return out


_made = {}


def plan():
    """-> (the checked Plan, every place you can walk to)"""
    if not _made:
        p = build_plan()
        add_snow(p)
        _made["plan"], _made["ok"] = p, check_plan(p)
    return _made["plan"], _made["ok"]


def plan_table():
    p, _ = plan()
    used = sorted({name for name in p.cells.values()})
    index = {name: i for i, name in enumerate(used)}

    def flat(wanted):
        out = []
        for name, *box in boxes_of(p, wanted):
            out += [index[name], *box]
        return out
    return {
        "box": [X0, 0, Z0, X1, Y1, Z1], "house": [W, TOP, D], "floor_height": FH,
        "palette": [[BLOCKS[n][0], BLOCKS[n][1]] for n in used],
        "first": flat(lambda n: not BLOCKS[n][3]), "late": flat(lambda n: BLOCKS[n][3]),
        "chests": [list(c) for c in p.chests], "elves": [list(e) for e in p.elves],
        "stockings": [list(s) for s in p.stockings], "shelves": [list(s) for s in p.shelves],
        "belt": {"cells": [list(c) for c in p.belt], "blocks": CONVEYOR},
        "posts": {k: list(v) for k, v in POSTS.items()}, "round": ROUND,
        "stairs": {"foot": list(STAIRS_FOOT), "head": list(STAIRS_HEAD)},
        "lectern": list(LECTERN), "front": list(FRONT), "door": list(DOOR), "walk": [list(w) for w in walk_route()],
    }


# ================================================================ where workshops may be
def _scramble(a, b, salt):
    """The same sum as in scripts/santa.js (whole numbers under 16 million only)."""
    t = (a * 223 + b * 449 + salt * 89 + 37) % 547
    u = (t * t + a * 61 + b * 101) % 523
    return (u * u + t * 19 + 13) % 509


def spot_of_cell(gx, gz):
    """The workshop spot (x, z: the middle of the house) of square gx, gz, or None: this square has none."""
    a, b = gx % 1024, gz % 1024
    if _scramble(a, b, 1) % 100 >= CHANCE * 100:
        return None
    n = CELL - 2 * EDGE
    return gx * CELL + EDGE + (_scramble(a, b, 2) * 7 + _scramble(a, b, 4)) % n, gz * CELL + EDGE + (_scramble(a, b, 3) * 7 + _scramble(a, b, 5)) % n


# ================================================================ the mobs: what they do
def _family(name):
    return {"test": "is_family", "subject": "other", "value": name}


NO_HURT = [{"cause": c, "deals_damage": "no"} for c in ("fall", "fire", "fire_tick", "campfire", "suffocation", "drowning", "freezing")]


def santa_behavior():
    sees = SANTA["sees"]
    calm = {
        "minecraft:type_family": {"family": ["santa", "workshop", "mob"]},
        # (while he is not cross, colony ants cannot hurt him: only a bite from a player starts the battle)
        "minecraft:damage_sensor": {"triggers": [{"on_damage": {"filters": _family("ant_colony")}, "deals_damage": "no"}] + NO_HURT},
        # he walks to wherever the script puts his "goal" (a thing nobody sees): from room to room, or to a naughty ant
        "minecraft:behavior.nearest_attackable_target": {
            "priority": 2, "must_see": False, "reselect_targets": True, "within_radius": 64.0,
            "entity_types": [{"filters": _family("santa_goal"), "max_dist": 64}]},
        # (measured in the game: behavior.move_towards_target only walks straight at the goal and stops at the first wall;
        #  a mob that is "after" something finds its way round walls. The goal cannot be hurt, so his bumps do nothing.)
        "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": 0.9, "track_target": True, "require_complete_path": False,
                                                "horizontal_reach": 0.6, "cooldown_time": 3.0},
        "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.6, "xz_dist": 4, "y_dist": 1},
    }
    cross = {
        "minecraft:type_family": {"family": ["santa", "workshop", "monster", "mob"]},
        "minecraft:damage_sensor": {"triggers": NO_HURT},
        "minecraft:boss": {"hud_range": 28, "should_darken_sky": False, "name": BOSS},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.nearest_attackable_target": {
            "priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(sees),
            "entity_types": [{"filters": {"any_of": [_family("player"), _family("ant_colony")]}, "max_dist": sees}]},
        # the belly bump: he leans back, then BUMP (it lands halfway through)
        "minecraft:behavior.delayed_attack": {"priority": 3, "reach_multiplier": 1.8, "speed_multiplier": 1.0,
                                              "attack_duration": SANTA["bump_every"] / 2, "hit_delay_pct": 0.5,
                                              "track_target": True, "require_complete_path": False},
        "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.7, "xz_dist": 5, "y_dist": 1},
    }
    comps = {
        "minecraft:collision_box": {"width": 0.8, "height": 1.95},
        "minecraft:health": {"value": SANTA["health"], "max": SANTA["health"]},
        "minecraft:attack": {"damage": SANTA["bump"]},
        "minecraft:movement": {"value": SANTA["speed"]},
        "minecraft:follow_range": {"value": 64},
        "minecraft:knockback_resistance": {"value": 0.8},
        "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:movement.basic": {}, "minecraft:jump.static": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "avoid_damage_blocks": True},
        "minecraft:persistent": {}, "minecraft:nameable": {},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
        "minecraft:loot": {"table": EMPTY_LOOT},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 8.0, "probability": 0.05},
        "minecraft:behavior.random_look_around": {"priority": 8},
    }
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": SANTA_MOB, "spawn_category": "creature", "is_spawnable": False, "is_summonable": True,
                        "properties": {"ants:throw": {"type": "bool", "default": False, "client_sync": True}}},
        "component_groups": {"ants:calm": calm, "ants:cross": cross}, "components": comps,
        "events": {
            "minecraft:entity_spawned": {"add": {"component_groups": ["ants:calm"]}},
            "ants:get_cross": {"sequence": [{"remove": {"component_groups": ["ants:calm"]}}, {"add": {"component_groups": ["ants:cross"]}},
                                            {"reset_target": {}}]},
            "ants:calm_down": {"sequence": [{"remove": {"component_groups": ["ants:cross"]}}, {"add": {"component_groups": ["ants:calm"]}},
                                            {"reset_target": {}}]},
        }}}


def elf_behavior():
    comps = {
        "minecraft:type_family": {"family": ["elf", "workshop", "mob"]},
        "minecraft:collision_box": {"width": 0.45, "height": 1.1},
        "minecraft:health": {"value": 10, "max": 10},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
        "minecraft:persistent": {}, "minecraft:nameable": {},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
        # nobody can hurt an elf, ever
        "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
        "minecraft:loot": {"table": EMPTY_LOOT},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 6.0, "probability": 0.03},
        "minecraft:behavior.random_look_around": {"priority": 8},
    }
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": ELF_MOB, "spawn_category": "creature", "is_spawnable": False, "is_summonable": True,
                        # 0 = at work, 1 = "SANTAAA!", 2 = throwing snowballs
                        "properties": {"ants:mood": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}}},
        "component_groups": {}, "components": comps, "events": {}}}


def goal_behavior():
    """The place Santa is walking to. Nobody sees it, nothing can touch it, it does not fall."""
    comps = {
        "minecraft:type_family": {"family": ["santa_goal"]},
        "minecraft:collision_box": {"width": 0.2, "height": 0.2},
        "minecraft:health": {"value": 1, "max": 1},
        "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:persistent": {},
    }
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": GOAL_MOB, "spawn_category": "misc", "is_spawnable": False, "is_summonable": True},
        "component_groups": {}, "components": comps, "events": {}}}


# ================================================================ the mobs: how they look
# Model space as in bosses_gen.py: 16 pixels = 1 block, y is up, the mob faces -z, its RIGHT side is at -x.
def santa_bones():
    """A big round man in a red suit with white fur, a black belt with a golden buckle, a white beard,
    a red hat with a white bobble, green mittens, black boots, and a sack on his back."""
    s, cube = Shape(), Shape.cube
    s.bone("santa", None, (0, 0, 0))
    s.bone("body", "santa", (0, 11, 0), cubes=[
        cube((-6, 11, -4), (12, 12, 8), "coat"),
        cube((-5, 12, -6), (10, 8, 2), "belly"),
        cube((-6.5, 9.5, -4.5), (13, 2, 9), "hem")])
    s.bone("belt", "body", (0, 13, 0), cubes=[cube((-6.5, 13, -6.5), (13, 2, 11), "belt")])
    s.bone("sack", "body", (0, 18, 4), (12, 0, 0), cubes=[cube((-4, 12, 4), (8, 11, 5), "sack")])
    s.bone("head", "body", (0, 23, 0), cubes=[cube((-4, 23, -4), (8, 8, 8), "head")])
    s.bone("beard", "head", (0, 25, -4), cubes=[cube((-4, 20, -5), (8, 5, 1), "beard"), cube((-3, 18, -5), (6, 2, 1), "beard"),
                                                 cube((-3, 24.5, -5), (6, 1, 1), "moustache")])
    s.bone("hat", "head", (0, 31, 0), cubes=[cube((-4.5, 30, -4.5), (9, 2, 9), "fur"), cube((-3.5, 32, -3.5), (7, 3, 7), "hat")])
    s.bone("hat_tip", "hat", (0, 35, 0), (-25, 0, 0), cubes=[cube((-2, 35, -2), (4, 3, 4), "hat"), cube((-1.5, 38, -1.5), (3, 3, 3), "fur")])
    s.bone("arm_r", "body", (-8, 22, 0), cubes=[cube((-10, 11, -2), (4, 12, 4), "arm")])
    s.bone("arm_l", "body", (8, 22, 0), cubes=[cube((6, 11, -2), (4, 12, 4), "arm")])
    s.bone("leg_r", "santa", (-3, 11, 0), cubes=[cube((-5, 0, -2), (4, 11, 4), "leg")])
    s.bone("leg_l", "santa", (3, 11, 0), cubes=[cube((1, 0, -2), (4, 11, 4), "leg")])
    return s.bones


def elf_bones():
    """A little helper in a green coat: a red-and-white striped hat with a bell, pointy ears, a hammer."""
    s, cube = Shape(), Shape.cube
    s.bone("elf", None, (0, 0, 0))
    s.bone("body", "elf", (0, 5, 0), cubes=[cube((-3, 5, -2), (6, 6, 4), "coat")])
    s.bone("head", "body", (0, 11, 0), cubes=[cube((-3, 11, -3), (6, 6, 6), "head")])
    s.bone("ear_r", "head", (-3, 14, 0), (0, 0, -20), cubes=[cube((-4, 13, -0.5), (1, 3, 1), "ear")])
    s.bone("ear_l", "head", (3, 14, 0), (0, 0, 20), cubes=[cube((3, 13, -0.5), (1, 3, 1), "ear")])
    s.bone("hat", "head", (0, 17, 0), cubes=[cube((-3.5, 16.5, -3.5), (7, 1, 7), "hat_brim"), cube((-2.5, 17.5, -2.5), (5, 2, 5), "hat")])
    s.bone("hat_tip", "hat", (0, 19.5, 0), (-30, 0, 0), cubes=[cube((-1.5, 19.5, -1.5), (3, 3, 3), "hat"), cube((-0.5, 22.5, -0.5), (1, 1, 1), "bell")])
    s.bone("arm_r", "body", (-4, 10.5, 0), cubes=[cube((-5, 5, -1), (2, 6, 2), "arm")])
    s.bone("hammer", "arm_r", (-4, 5.5, 0), cubes=[cube((-4.5, 5, -5), (1, 1, 4), "handle"), cube((-5, 4, -7), (2, 3, 2), "hammer")])
    s.bone("arm_l", "body", (4, 10.5, 0), cubes=[cube((3, 5, -1), (2, 6, 2), "arm")])
    s.bone("leg_r", "elf", (-1.5, 5, 0), cubes=[cube((-2.5, 0, -1), (2, 5, 2), "leg")])
    s.bone("leg_l", "elf", (1.5, 5, 0), cubes=[cube((0.5, 0, -1), (2, 5, 2), "leg")])
    return s.bones


SKIN, GOLD, WHITE_C, RED_C = hexc("efc09a"), hexc("f2c230"), hexc("f6f6f2"), hexc("c62828")


def santa_colour(part, face, x, y, z):
    grain = (speck(abs(x), y, z, 131) - 0.5) * 10
    fluff = shade(WHITE_C, (speck(x, y, z, 132) - 0.5) * 14 - (10 if face == "bottom" else 0))
    if part == "head":
        if face == "front":
            ax = abs(x)
            if 28 < y < 29 and 1 < ax < 3:
                return hexc("2b2118")                      # eyes
            if 29 < y < 30 and 0.8 < ax < 3.2:
                return WHITE_C                             # bushy white eyebrows
            if 26 < y < 28 and ax < 1:
                return hexc("d9705f")                      # a red nose
            if 26 < y < 28 and 2 < ax < 3.6:
                return hexc("f0a08c")                      # rosy cheeks
            return shade(SKIN, grain * 0.6)
        if face in ("side", "back") and y < 27:
            return fluff                                   # white hair round the back
        return shade(SKIN, grain * 0.6 - (14 if face == "bottom" else 0))
    if part in ("beard", "moustache", "fur", "hem"):
        return fluff
    if part == "hat":
        return shade(RED_C, grain + (10 if face == "top" else 0))
    if part == "belt":
        if face == "front" and abs(x) < 2:
            return GOLD if (abs(x) > 1 or abs(y - 14) > 0.6) else hexc("1a1a1e")      # the golden buckle
        return shade(hexc("1a1a1e"), grain * 0.5)
    if part in ("coat", "belly"):
        if face == "front" and abs(x) < 1:
            return fluff                                   # the white fur down the front
        return shade(RED_C, grain + (8 if face == "top" else -12 if face == "bottom" else 0))
    if part == "arm":
        if y < 13:
            return shade(hexc("2e7d32"), grain)            # green mittens
        if y < 15:
            return fluff                                   # fur cuffs
        return shade(RED_C, grain)
    if part == "leg":
        if y < 4 or face == "bottom":
            return shade(hexc("17171a"), 14 if face == "top" else grain * 0.4)       # black boots
        if y < 5:
            return fluff
        return shade(RED_C, grain - 6)
    if part == "sack":
        k = hexc("8a6238")
        if int(x + 20) % 5 == 0 and int(y) % 4 == 0:
            return shade(k, -30)                           # stitches
        return shade(k, grain * 1.4 + (10 if face == "top" else 0))
    return hexc("ff00ff")


def elf_colour(part, face, x, y, z):
    grain = (speck(abs(x), y, z, 133) - 0.5) * 10
    green = hexc("2e8b3d")
    if part == "head":
        if face == "front":
            ax = abs(x)
            if 13.5 < y < 15 and 0.8 < ax < 2.2:
                return hexc("2b2118")                      # big eyes
            if 12 < y < 13 and ax < 1.2:
                return hexc("a5584c")                      # a smile
            if 12.5 < y < 14 and 2 < ax < 3:
                return hexc("f0a08c")                      # rosy cheeks
            return shade(SKIN, grain * 0.6)
        return shade(SKIN, grain * 0.6 - (14 if face == "bottom" else 0))
    if part == "ear":
        return shade(SKIN, grain * 0.6 - 6)
    if part == "hat_brim":
        return shade(WHITE_C, grain * 0.6)
    if part == "hat":
        return shade(RED_C if int(y * 1.0 + 0.5) % 2 else WHITE_C, grain * 0.6)       # red and white stripes
    if part == "bell":
        return shade(GOLD, grain + (14 if face == "top" else 0))
    if part == "coat":
        if face == "front" and abs(x) < 0.6 and int(y) % 2 == 0:
            return GOLD                                    # golden buttons
        if y > 10:
            return shade(RED_C, grain)                     # a red collar
        if y < 6:
            return shade(hexc("17171a"), grain * 0.4)      # a black belt
        return shade(green, grain + (8 if face == "top" else 0))
    if part == "arm":
        return shade(SKIN if y < 6.5 else green, grain * 0.7)
    if part == "leg":
        if y < 1.5 or face == "bottom":
            return shade(hexc("5a3d1c"), grain)            # brown shoes
        return shade(RED_C if int(y) % 2 else WHITE_C, grain * 0.5)                   # striped tights
    if part == "handle":
        return shade(hexc("8a6238"), grain)
    if part == "hammer":
        return shade(hexc("8f959e"), grain + (12 if face == "top" else 0))
    return hexc("ff00ff")


MOB_SKIN_WIDTH = 64
MOBS = {"santa": (santa_bones, santa_colour, (3, 3)), "elf": (elf_bones, elf_colour, (2, 2))}


def make_mob(key):
    """-> (bones with their texture places, skin picture)"""
    builder, colour, _ = MOBS[key]
    bones = builder()
    height = model.layout(bones, MOB_SKIN_WIDTH)
    return bones, bosses_gen.paint(bones, MOB_SKIN_WIDTH, height, colour)


def mob_clients():
    def desc(key, anims, animate):
        return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"ants:{key}", "materials": {"default": "entity_alphatest"}, "textures": {"default": f"textures/ants/{key}"},
            "geometry": {"default": f"geometry.ants.{key}"}, "animations": anims, "scripts": {"animate": animate},
            "render_controllers": [f"controller.render.ants.{key}"]}}}
    a = "animation.ants.santa."
    return {
        "santa": desc("santa", {"walk": a + "walk", "look": a + "look", "idle": a + "idle", "bump": a + "bump", "throw": a + "throw",
                                "moves": "controller.animation.ants.santa"}, ["look", "moves"]),
        "elf": desc("elf", {"look": a + "look", "work": a + "elf_work", "alarm": a + "elf_alarm", "toss": a + "elf_throw",
                            "moves": "controller.animation.ants.elf"}, ["look", "moves"]),
        # (the goal is never drawn: a model with no boxes)
        "santa_goal": desc("santa_goal", {}, []),
    }


def mob_render_controllers():
    plain = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
    return {"format_version": "1.8.0", "render_controllers": {f"controller.render.ants.{k}": dict(plain) for k in ("santa", "elf", "santa_goal")}}


def mob_animations():
    swing = "math.cos(q.anim_time * 38.17) * 30"
    takes = SANTA["bump_every"] / 2
    keys = bosses_gen._keys
    return {"format_version": "1.8.0", "animations": {
        "animation.ants.santa.walk": {"loop": True, "anim_time_update": "q.modified_distance_moved", "bones": {
            "leg_r": {"rotation": [swing, 0, 0]}, "leg_l": {"rotation": [f"-({swing})", 0, 0]},
            "arm_r": {"rotation": [f"-({swing}) * 0.6", 0, 0]}, "arm_l": {"rotation": [f"({swing}) * 0.6", 0, 0]}}},
        "animation.ants.santa.look": {"loop": True, "bones": {"head": {"rotation": [
            "math.clamp(q.target_x_rotation, -30, 30)", "math.clamp(q.target_y_rotation, -60, 60)", 0]}}},
        # his belly goes in and out (a bowl full of jelly)
        "animation.ants.santa.idle": {"loop": True, "bones": {
            "body": {"scale": ["1 + math.sin(q.life_time * 80) * 0.02", 1, "1 + math.sin(q.life_time * 80) * 0.04"]},
            "arm_l": {"rotation": [0, 0, "-5 + math.sin(q.life_time * 80) * 2"]},
            "arm_r": {"rotation": [0, 0, "5 - math.sin(q.life_time * 80) * 2"]}}},
        # the belly bump: he leans back, then throws his belly forward just as it lands (halfway)
        "animation.ants.santa.bump": {"loop": True, "animation_length": takes, "bones": {
            "body": {"rotation": keys(takes, {0: [0, 0, 0], 0.35: [-16, 0, 0], 0.5: [18, 0, 0], 0.75: [6, 0, 0], 1: [0, 0, 0]}),
                     "position": keys(takes, {0: [0, 0, 0], 0.35: [0, 0, 1.5], 0.5: [0, 0, -4], 1: [0, 0, 0]})},
            "arm_r": {"rotation": keys(takes, {0: [0, 0, 0], 0.5: [30, 0, 25], 1: [0, 0, 0]})},
            "arm_l": {"rotation": keys(takes, {0: [0, 0, 0], 0.5: [30, 0, -25], 1: [0, 0, 0]})}}},
        # a throw: the right arm goes up and comes down hard
        "animation.ants.santa.throw": {"loop": True, "animation_length": 0.6, "bones": {
            "arm_r": {"rotation": keys(0.6, {0: [0, 0, 0], 0.3: [-170, 0, 10], 0.6: [-50, 0, 0], 1: [0, 0, 0]})},
            "body": {"rotation": keys(0.6, {0: [0, 0, 0], 0.3: [-6, 0, 0], 0.6: [8, 0, 0], 1: [0, 0, 0]})}}},
        # the elves: hammering at the bench...
        "animation.ants.santa.elf_work": {"loop": True, "bones": {
            "arm_r": {"rotation": ["-70 + math.sin(q.life_time * 560) * 38", 0, 0]},
            "arm_l": {"rotation": [-35, 0, 0]},
            "body": {"rotation": ["4 + math.sin(q.life_time * 560) * 2", 0, 0]}}},
        # ..."SANTAAA!": both arms up, hopping, the bell on the hat swinging...
        "animation.ants.santa.elf_alarm": {"loop": True, "bones": {
            "arm_r": {"rotation": ["-160 + math.sin(q.life_time * 900) * 20", 0, 10]},
            "arm_l": {"rotation": ["-160 - math.sin(q.life_time * 900) * 20", 0, -10]},
            "elf": {"position": [0, "math.abs(math.sin(q.life_time * 500)) * 2", 0]},
            "hat_tip": {"rotation": ["math.sin(q.life_time * 900) * 25", 0, 0]}}},
        # ...and throwing snowballs
        "animation.ants.santa.elf_throw": {"loop": True, "animation_length": 0.5, "bones": {
            "arm_l": {"rotation": keys(0.5, {0: [0, 0, 0], 0.4: [-170, 0, -10], 0.7: [-40, 0, 0], 1: [0, 0, 0]})},
            "arm_r": {"rotation": [-30, 0, 0]}}},
    }}


def mob_animation_controllers():
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.ants.santa": {"initial_state": "default", "states": {
            "default": {"animations": ["idle", {"walk": "q.modified_move_speed"}],
                        "transitions": [{"bump": "q.is_delayed_attacking"}, {"throw": "q.property('ants:throw')"}], "blend_transition": 0.1},
            "bump": {"animations": ["bump"], "transitions": [{"default": "!q.is_delayed_attacking"}], "blend_transition": 0.1},
            "throw": {"animations": ["throw", {"walk": "q.modified_move_speed"}],
                      "transitions": [{"default": "!q.property('ants:throw')"}], "blend_transition": 0.1}}},
        "controller.animation.ants.elf": {"initial_state": "work", "states": {
            "work": {"animations": ["work"], "transitions": [{"alarm": "q.property('ants:mood') == 1"}, {"toss": "q.property('ants:mood') == 2"}],
                     "blend_transition": 0.15},
            "alarm": {"animations": ["alarm"], "transitions": [{"work": "q.property('ants:mood') == 0"}, {"toss": "q.property('ants:mood') == 2"}],
                      "blend_transition": 0.15},
            "toss": {"animations": ["toss"], "transitions": [{"work": "q.property('ants:mood') == 0"}, {"alarm": "q.property('ants:mood') == 1"}],
                     "blend_transition": 0.15}}}}}


# ================================================================ the Santa Hat on every ant
# (four little boxes on the head; only a PLAYER who put the Santa Hat on shows them: the player's ants:santa_hat.
#  An ant wears one hat at a time: with the Santa Hat on, the mansion's Top Hat is not drawn.)
model.EXTRA_PARTS["santa_hat_red"] = "c62828"
model.EXTRA_PARTS["santa_hat_fur"] = "f6f6f2"


def extra_bones(sp, bone, cube, d):
    cy = d["h_bottom"] + d["hh"]
    cz = d["h_front"] + d["hd"] / 2
    bone("santa_hat", "ant_head", (0, cy, cz), (-6, 0, 0), cubes=[
        cube((-2.5, cy, cz - 2.5), (5, 1, 5), "santa_hat_fur"),
        cube((-1.5, cy + 1, cz - 1.5), (3, 2, 3), "santa_hat_red"),
        cube((-0.5, cy + 3, cz - 0.5), (2, 1, 2), "santa_hat_red"),
        cube((0.5, cy + 4, cz + 0.5), (1, 1, 1), "santa_hat_fur")])


def extend_player(ent):
    ent["description"]["properties"]["ants:santa_hat"] = {"type": "bool", "default": False, "client_sync": True}


def extend_render_controllers(controllers):
    for name, rc in controllers.items():
        if "part_visibility" not in rc or name.endswith("player_arm"):
            continue
        player = name.endswith(".player")
        rc["part_visibility"].append({"santa_hat": "q.property('ants:santa_hat')" if player else False})
        if player:
            for row in rc["part_visibility"]:
                if "top_hat" in row and isinstance(row["top_hat"], str) and "santa_hat" not in row["top_hat"]:
                    row["top_hat"] = f"{row['top_hat']} && !q.property('ants:santa_hat')"


# ================================================================ pictures (16 x 16), drawn with a few little tools
class Pic:
    def __init__(self):
        self.img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        self.px = self.img.load()

    def dot(self, x, y, col):
        if 0 <= x < 16 and 0 <= y < 16:
            self.px[x, y] = hexc(col) if isinstance(col, str) else col
        return self

    def box(self, x0, y0, x1, y1, col):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                self.dot(x, y, col)
        return self

    def disc(self, cx, cy, r, col, ring=None):
        """A filled circle round the point cx, cy (which may lie between pixels: 7.5 = between 7 and 8)."""
        for x in range(16):
            for y in range(16):
                far = math.hypot(x - cx, y - cy)
                if far <= r:
                    self.dot(x, y, ring if ring and far > r - 1.2 else col)
        return self

    def dots(self, col, *places):
        for x, y in places:
            self.dot(x, y, col)
        return self


def _toy_soldier():
    p = Pic()
    p.box(6, 0, 9, 3, "17171a").box(6, 3, 9, 3, "f2c230")                    # a tall black hat with a golden band
    p.box(6, 4, 9, 6, "efc09a").dots("2b2118", (7, 5), (9, 5)).dots("d9705f", (6, 6), (9, 6))
    p.box(5, 7, 10, 11, "c62828").box(4, 7, 4, 10, "c62828").box(11, 7, 11, 10, "c62828")
    p.dots("f6f6f2", (5, 7), (6, 8), (7, 9), (8, 10), (9, 11), (10, 7), (9, 8), (8, 9), (7, 10), (6, 11))   # white cross belts
    p.dots("efc09a", (4, 11), (11, 11)).box(6, 12, 7, 14, "2f4fa0").box(8, 12, 9, 14, "2f4fa0")
    p.box(5, 15, 7, 15, "17171a").box(8, 15, 10, 15, "17171a")
    return p.img


def _toy_teddy():
    p, fur, light, dark = Pic(), "a8703c", "d9a86a", "5a3a1c"
    p.box(4, 1, 5, 2, fur).box(10, 1, 11, 2, fur).box(5, 2, 10, 7, fur).box(6, 5, 9, 7, light)
    p.dots("17171a", (6, 4), (9, 4)).dots(dark, (7, 5), (8, 5), (7, 6), (8, 7))
    p.box(4, 8, 11, 13, fur).box(6, 9, 9, 12, light).box(2, 8, 3, 11, fur).box(12, 8, 13, 11, fur)
    p.box(3, 13, 6, 15, fur).box(9, 13, 12, 15, fur).dots(light, (4, 14), (5, 14), (10, 14), (11, 14))
    p.box(6, 8, 9, 8, "c62828").dots("c62828", (5, 7), (10, 7))               # a red bow
    return p.img


def _toy_train():
    p = Pic()
    p.box(1, 7, 10, 11, "c62828").box(1, 9, 10, 9, "f2c230").box(9, 3, 13, 11, "2e8b3d").box(10, 4, 12, 7, "9fd8f0")
    p.box(9, 2, 14, 2, "1d5e28").box(3, 4, 4, 6, "17171a").box(2, 3, 5, 3, "17171a")
    p.dots("e8e8e8", (4, 1), (5, 0), (6, 1), (7, 0))                           # puffs of smoke
    p.disc(3.5, 12.5, 2, "17171a").disc(8.5, 12.5, 2, "17171a").disc(12.5, 12.5, 2, "17171a")
    p.dots("8f959e", (3, 12), (4, 13), (8, 12), (9, 13), (12, 12), (13, 13)).box(0, 11, 0, 12, "f2c230")
    return p.img


def _toy_yoyo():
    p = Pic()
    p.dots("f6f6f2", (8, 0), (7, 1), (8, 1), (9, 1), (8, 2), (8, 3), (8, 4))    # the string and its loop
    p.disc(7.5, 9.5, 5.3, "2f6fd0", ring="1f4a8f").disc(7.5, 9.5, 2.2, "f2c230").dots("fff27a", (7, 9), (5, 6), (6, 6))
    return p.img


def _toy_top():
    p = Pic()
    p.box(7, 1, 8, 3, "8a6238")
    for y, (x0, x1, col) in enumerate([(6, 9, "c62828"), (4, 11, "c62828"), (3, 12, "f2c230"), (3, 12, "f2c230"), (4, 11, "2f6fd0"),
                                       (5, 10, "2f6fd0"), (6, 9, "2e8b3d"), (7, 8, "2e8b3d"), (7, 8, "8f959e")], start=4):
        p.box(x0, y, x1, y, col)
    p.dots("ffffff", (5, 5), (4, 6), (4, 7)).dots("b0b0b0", (3, 14), (4, 14), (5, 14), (10, 14), (11, 14), (12, 14))   # a shine, and the swirl it spins on
    return p.img


def _toy_duck():
    p, y, dark = Pic(), "f7d130", "d9a521"
    p.disc(7, 10.5, 4.6, y).box(2, 9, 3, 11, y).dot(1, 8, y).disc(10.5, 5.5, 3.2, y)
    p.box(13, 5, 15, 6, "f08a24").dot(11, 4, "17171a").box(5, 10, 8, 11, dark).dots(dark, (6, 12), (7, 12))
    p.dots("9fd8f0", (1, 14), (2, 15), (4, 15), (6, 15), (8, 15), (10, 15), (12, 15), (13, 14))     # a ripple of bath water
    return p.img


def _candy_cane():
    p = Pic()
    cells = [(8, y) for y in range(5, 15)] + [(9, y) for y in range(5, 15)]
    cells += [(x, y) for x, y in ((8, 4), (9, 4), (8, 3), (9, 3), (7, 2), (8, 2), (6, 1), (7, 1), (5, 1), (4, 2), (5, 2), (3, 3), (4, 3), (3, 4), (4, 4),
                                   (3, 5), (4, 5), (4, 6), (5, 6))]
    for x, y in cells:
        p.dot(x, y, "c62828" if (x + y) % 4 < 2 else "f6f6f2")
    return p.img


def _gingerbread_ant():
    p, g, dark, ice = Pic(), "b5713a", "7d4a22", "f6f6f2"
    p.disc(7.5, 3, 2.3, g).disc(7.5, 7.2, 2.0, g).disc(7.5, 11.8, 3.2, g)
    p.dots(dark, (5, 0), (4, 1), (10, 0), (11, 1))                              # feelers
    for y in (6, 8, 10):                                                        # six legs
        p.dots(dark, (4, y), (3, y + 1), (11, y), (12, y + 1))
    p.dots(ice, (6, 3), (9, 3), (7, 4), (8, 4))                                 # icing: eyes and a smile
    p.dots(ice, (6, 10), (7, 11), (8, 10), (9, 11), (6, 13), (7, 12), (8, 13), (9, 12)).dots("c62828", (7, 7), (8, 7))
    return p.img


def _christmas_cookie():
    p = Pic()
    p.disc(7.5, 7.5, 6.6, "e3b872", ring="b98a46")
    for y, (x0, x1) in enumerate([(7, 8), (6, 9), (7, 8), (5, 10), (6, 9), (4, 11), (7, 8), (7, 8)], start=3):
        p.box(x0, y, x1, y, "2e8b3d" if y < 9 else "7d4a22")                    # a green icing tree
    p.dots("c62828", (6, 4), (9, 6), (5, 8), (8, 7)).dot(7, 2, "f2c230").dot(8, 2, "f2c230")
    return p.img


def _chocolate_coin():
    p = Pic()
    p.disc(7.5, 7.5, 6.6, "f2c230", ring="b8861b").disc(7.5, 7.5, 3.6, "fff27a", ring="d9a521")
    for x in range(9, 16):                                                      # the foil is peeled back: chocolate
        for y in range(0, 7):
            if math.hypot(x - 7.5, y - 7.5) <= 6.6 and x - y >= 5:
                p.dot(x, y, "5a3418" if (x + y) % 3 else "7a4a26")
    p.dots("ffffff", (4, 4), (5, 3))
    return p.img


def _peppermint():
    p = Pic()
    for x in range(16):
        for y in range(16):
            dx, dy = x - 7.5, y - 7.5
            far = math.hypot(dx, dy)
            if far <= 5.4:
                turn = (math.degrees(math.atan2(dy, dx)) + far * 14) % 90
                p.dot(x, y, "c62828" if turn < 45 else "f6f6f2")
    p.dots("e8f4ff", (0, 6), (0, 9), (1, 7), (1, 8), (15, 6), (15, 9), (14, 7), (14, 8), (0, 7), (0, 8), (15, 7), (15, 8))   # the wrapper's twisted ends
    return p.img


def _hot_cocoa():
    p = Pic()
    p.box(3, 6, 11, 14, "c62828").box(4, 15, 10, 15, "8e1b1b").box(12, 8, 13, 8, "c62828").box(12, 12, 13, 12, "c62828").box(14, 9, 14, 11, "c62828")
    p.box(4, 6, 10, 7, "5a3418").dots("f6f6f2", (5, 6), (6, 6), (8, 7), (9, 6), (9, 7)).box(3, 10, 11, 10, "f6f6f2")
    p.dots("d8d8d8", (5, 3), (6, 2), (5, 1), (8, 4), (9, 3), (8, 2), (9, 1))    # steam
    return p.img


def _lump_of_coal():
    p = Pic()
    for x in range(16):
        for y in range(16):
            far = math.hypot((x - 7.5) * 0.85, (y - 8.5) * 1.1) + (speck(x, y, 3, 141) - 0.5) * 2.4
            if far <= 5.4:
                p.dot(x, y, shade(hexc("26262b"), (speck(x, y, 5, 142) - 0.5) * 22))
    p.dots("6a6a74", (5, 6), (6, 5), (9, 9), (10, 8), (6, 10)).dots("9a9aa6", (6, 6), (10, 9))
    return p.img


def _gift_sack():
    p, s, dark = Pic(), "8a6238", "5e411f"
    p.box(5, 0, 7, 3, "c62828").box(6, 0, 6, 3, "f2c230").box(9, 1, 11, 3, "2e8b3d").box(10, 1, 10, 3, "f6f6f2")   # presents peeping out
    p.box(4, 4, 11, 5, s).box(5, 5, 10, 5, "c62828")                             # the neck, tied with a red ribbon
    p.disc(7.5, 10.2, 5.4, s, ring=dark).box(3, 13, 12, 15, s).box(3, 15, 12, 15, dark)
    p.box(9, 9, 11, 11, "a87c4c").dots(dark, (9, 9), (11, 11), (9, 11), (11, 9))  # a patch
    return p.img


def _santa_hat():
    p = Pic()
    for y, (x0, x1) in enumerate([(10, 12), (9, 12), (8, 12), (7, 12), (6, 12), (5, 12), (4, 12), (4, 12)], start=3):
        p.box(x0, y, x1, y, "c62828")
    for y, x in enumerate((12, 12, 12, 12, 12, 12, 12, 12), start=3):
        p.dot(x, y, "8e1b1b")
    p.box(2, 11, 13, 13, "f6f6f2").box(2, 13, 13, 13, "d0d0cc").disc(12.5, 2.5, 1.8, "f6f6f2")
    return p.img


def _santa_face():
    p = Pic()
    p.box(4, 1, 11, 4, "c62828").box(5, 0, 10, 0, "c62828").disc(12.5, 1.5, 1.6, "f6f6f2").box(3, 5, 12, 6, "f6f6f2")
    p.box(4, 7, 11, 9, "efc09a").dots("2b2118", (6, 7), (9, 7)).dots("d9705f", (7, 8), (8, 8)).dots("f0a08c", (5, 8), (10, 8))
    p.box(3, 9, 12, 12, "f6f6f2").box(4, 13, 11, 14, "f6f6f2").box(6, 15, 9, 15, "f6f6f2").box(6, 9, 9, 9, "f6f6f2").dots("a5584c", (7, 10), (8, 10))
    return p.img


TOY_ICONS = {"soldier": _toy_soldier, "teddy": _toy_teddy, "train": _toy_train, "yoyo": _toy_yoyo, "top": _toy_top, "duck": _toy_duck}
TREAT_ICONS = {"candy_cane": _candy_cane, "gingerbread_ant": _gingerbread_ant, "christmas_cookie": _christmas_cookie,
               "chocolate_coin": _chocolate_coin, "peppermint": _peppermint, "hot_cocoa": _hot_cocoa}
assert set(TOY_ICONS) == {t["key"] for t in TOYS}, "every toy in santa.py needs a picture in santa_gen.TOY_ICONS"
assert set(TREAT_ICONS) == {t["key"] for t in TREATS}, "every treat in santa.py needs a picture in santa_gen.TREAT_ICONS"
ICONS = {
    **{f"toy_{k}": fn for k, fn in TOY_ICONS.items()},
    **TREAT_ICONS,
    "santa_hat": _santa_hat, "gift_sack": _gift_sack, "lump_of_coal": _lump_of_coal, "santa": _santa_face,
}


# ================================================================ the blocks
def _flat(col, salt, top_light=14):
    k = hexc(col)

    def paint(face, x, y, w, h):
        return shade(k, (speck(x, y, w + h, salt) - 0.5) * 12 + (top_light if face == "top" else -12 if face == "bottom" else 0))
    return paint


def stocking_boxes(row):
    """A stocking hanging by its loop from whatever is over it. The first four boxes are the stocking itself;
    the rest are the things peeping out of a FULL one (a little present and a candy cane)."""
    main, white = _flat(row["main"], 151), _flat("f6f6f2", 152)

    def leg(face, x, y, w, h):
        if face in ("front", "back", "side_a", "side_b") and y in (2, 5):
            return shade(hexc(row["dark"]), 0)                              # two darker rings
        return main(face, x, y, w, h)

    def cane(face, x, y, w, h):
        return hexc("c62828") if (x + y) % 2 else hexc("f6f6f2")
    return [
        {"origin": (-3, 11, -2), "size": (6, 3, 4), "paint": white},        # the fluffy cuff
        {"origin": (-2, 4, -1), "size": (4, 7, 3), "paint": leg},
        {"origin": (-2, 1, -1), "size": (7, 3, 3), "paint": main},          # the foot
        {"origin": (-1, 14, 0), "size": (1, 2, 1), "paint": white},         # the loop it hangs by
        {"origin": (-2, 14, -1), "size": (2, 2, 2), "paint": _flat("f2c230", 153)},
        {"origin": (1, 14, 0), "size": (1, 2, 1), "paint": cane},
    ]


def _wood(face, x, y, w, h):
    return shade(hexc("7a5a34"), (speck(x, y // 2, w, 154) - 0.5) * 16 + (10 if face == "top" else -10 if face == "bottom" else 0))


def shelf_boxes(icon=None):
    """A low wooden stand with the toy on it: the toy's picture stands in the middle, twice, crossed, so it shows
    from every side (None = the shelf is empty)."""
    if icon is None:
        face = (0, 0, 0, 0)
    else:
        px = icon.convert("RGBA").load()
        face = lambda f, x, y, w, h: px[x, y] if w == 16 and h == 16 else (0, 0, 0, 0)  # noqa: E731
    return [
        {"origin": (-7, 0, -7), "size": (14, 2, 14), "paint": _wood},
        {"origin": (-8, 2, 0), "size": (16, 16, 0), "paint": face, "rotation": [0, 45, 0], "pivot": [0, 0, 0]},
        {"origin": (-8, 2, 0), "size": (16, 16, 0), "paint": face, "rotation": [0, -45, 0], "pivot": [0, 0, 0]},
    ]


def present_boxes(row):
    paper, ribbon = hexc(row["paper"]), hexc(row["ribbon"])

    def wrap(face, x, y, w, h):
        if abs(x - (w - 1) / 2) < 1.1 or (face in ("top", "bottom") and abs(y - (h - 1) / 2) < 1.1):
            return ribbon
        return shade(paper, (speck(x, y, w, 155) - 0.5) * 10 + (12 if face == "top" else -12 if face == "bottom" else 0) + (8 if (x + y) % 4 == 0 else 0))
    return [
        {"origin": (-6, 0, -6), "size": (12, 10, 12), "paint": wrap},
        {"origin": (-3, 10, -1), "size": (6, 2, 2), "paint": lambda *a: ribbon},     # the bow
        {"origin": (-1, 10, -3), "size": (2, 2, 6), "paint": lambda *a: shade(ribbon, -14)},
    ]


def write_blocks(BP, RP, write_json):
    never = {**NO_MINING, "minecraft:loot": EMPTY_LOOT}
    # ---- the stockings over the fireplace
    perms = [{"condition": "q.block_state('ants:full')", "components": {"minecraft:geometry": "geometry.ants.block.stocking_full"}}]
    first = None
    for n, row in enumerate(STOCKINGS):
        full = stocking_boxes(row)
        image, width, height = blocks.texture(full)
        if n == 0:
            first = (full, image, width, height)
        else:
            terrain = blocks.extra_texture(RP, f"stocking_{row['key']}", image)
            perms.append({"condition": f"q.block_state('ants:colour') == {n}",
                          "components": {"minecraft:material_instances": {"*": {"texture": terrain, "render_method": "alpha_test"}}}})
    full, image, width, height = first
    hang = {"origin": [-3.0, 1.0, -2.0], "size": [8.0, 15.0, 4.0]}
    blocks.add(BP, RP, write_json, STOCKING, "Stocking", full[:4], image=image, collision=False, selection=hang, sound="cloth",
               category="items", permutations=perms, states={"ants:full": [False, True], "ants:colour": list(range(len(STOCKINGS)))},
               components=never)
    write_json(RP / "models/blocks/stocking_full.geo.json", blocks.geometry("geometry.ants.block.stocking_full", full, width, height))
    # ---- the prize: a stocking for your own nest (you can dig it out and hang it somewhere else)
    blocks.add(BP, RP, write_json, NEST_STOCKING, NEST_STOCKING_NAME, full[:4], image=image, collision=False, selection=hang, sound="cloth",
               category="items", texture_name="stocking",
               permutations=[{"condition": "q.block_state('ants:full')", "components": {"minecraft:geometry": "geometry.ants.block.stocking_full"}}],
               states={"ants:full": [False, True]})
    # ---- the toy shelves: one look for every toy
    perms = []
    for n, toy in enumerate(TOYS, start=1):
        image, _, _ = blocks.texture(shelf_boxes(TOY_ICONS[toy["key"]]()))
        terrain = blocks.extra_texture(RP, f"toy_shelf_{toy['key']}", image)
        perms.append({"condition": f"q.block_state('ants:toy') == {n}",
                      "components": {"minecraft:material_instances": {"*": {"texture": terrain, "render_method": "alpha_test"}}}})
    low = {"origin": [-7.0, 0.0, -7.0], "size": [14.0, 2.0, 14.0]}
    blocks.add(BP, RP, write_json, SHELF, "Toy Shelf", shelf_boxes(), collision=low, selection={"origin": [-7.0, 0.0, -7.0], "size": [14.0, 14.0, 14.0]},
               sound="wood", category="items", permutations=perms, states={"ants:toy": list(range(len(TOYS) + 1))}, components=never)
    # ---- the wrapped presents
    perms = []
    for n, row in enumerate(PRESENTS):
        if n:
            image, _, _ = blocks.texture(present_boxes(row))
            terrain = blocks.extra_texture(RP, f"present_{row['key']}", image)
            perms.append({"condition": f"q.block_state('ants:colour') == {n}",
                          "components": {"minecraft:material_instances": {"*": {"texture": terrain, "render_method": "alpha_test"}}}})
    box = {"origin": [-6.0, 0.0, -6.0], "size": [12.0, 10.0, 12.0]}
    blocks.add(BP, RP, write_json, PRESENT, "Wrapped Present", present_boxes(PRESENTS[0]), collision=box, selection=box, sound="cloth",
               category="items", permutations=perms, states={"ants:colour": list(range(len(PRESENTS)))}, components=never)


# ================================================================ names + the table for the script
LANG = [f"entity.{SANTA_MOB}.name={BOSS}", f"entity.{ELF_MOB}.name=Elf", f"entity.{GOAL_MOB}.name=Santa's goal"]


def toy_rows():
    return [{"key": t["key"], "name": t["name"], "id": f"ants:toy_{t['key']}", "first": f"toy_{t['key']}"} for t in TOYS]


def treat_rows():
    rows = []
    for t in TREATS:
        row = {"key": t["key"], "name": t["name"], "id": f"ants:{t['key']}", "food": t["food"]}
        if t.get("drink"):
            row.update({"drink": True, "effect": t["effect"], "level": t["level"], "seconds": t["seconds_on"], "say": t["say"]})
        rows.append(row)
    return rows


def table_js():
    loot = {kind: {"rolls": list(t["rolls"]), "items": [list(i) for i in t["items"]]} for kind, t in LOOT.items()}
    dump = lambda v: json.dumps(v, separators=(",", ":"))  # noqa: E731
    pretty = lambda v: json.dumps(v, indent=2)  # noqa: E731
    return ("// MADE BY tools/make_ants.py from tools/ants/santa.py - change it there, not here.\n"
            f"export const NAME = {json.dumps(NAME)};\n"
            f"export const BOSS = {json.dumps(BOSS)};\n"
            f"export const SANTA = {json.dumps(SANTA_MOB)}; // the boss (events ants:get_cross / ants:calm_down)\n"
            f"export const ELF = {json.dumps(ELF_MOB)}; // (property ants:mood: 0 at work, 1 calling Santa, 2 throwing snowballs)\n"
            f"export const GOAL = {json.dumps(GOAL_MOB)}; // the place Santa is walking to (nobody sees it)\n"
            f"export const STOCKING = {json.dumps(STOCKING)}; // states ants:full, ants:colour\n"
            f"export const SHELF = {json.dumps(SHELF)}; // state ants:toy: 0 = empty, 1 to {len(TOYS)} = that toy of TOYS\n"
            f"export const PRESENT = {json.dumps(PRESENT)};\n"
            f"export const NEST_STOCKING = {json.dumps(NEST_STOCKING)}; // the prize for your nest (state ants:full)\n"
            f"export const ITEMS = {json.dumps({'hat': HAT_ITEM, 'sack': SACK_ITEM, 'coal': COAL_ITEM})};\n"
            f"export const NAMES = {json.dumps({'hat': HAT_NAME, 'sack': SACK_NAME, 'coal': COAL_NAME, 'stocking': NEST_STOCKING_NAME})};\n"
            f"export const SPOTS = {json.dumps({'cell': CELL, 'edge': EDGE, 'chance': CHANCE})};\n"
            f"export const MOBS = {pretty({'santa': SANTA, 'elf': ELF})};\n"
            f"export const TOYS = {pretty(toy_rows())};\n"
            f"export const TREATS = {pretty(treat_rows())};\n"
            f"export const SACK = {json.dumps({k: list(v) for k, v in SACK.items()})};\n"
            f"export const LOOT = {dump(loot)};\n"
            "// The building. first / late are lists of boxes, seven numbers each: block (a place in palette), then\n"
            "// x, y, z of one corner and x, y, z of the other. first = walls and floors, late = things that hang or\n"
            "// stand on them. x 0, z 0 is the HOUSE's north-west corner; box = the whole plan, yard and all.\n"
            f"export const PLAN = {dump(plan_table())};\n")


def write(BP, RP, write_json, write_text):
    earn, firsts = shop.EARN, shop.FIRSTS
    assert "santa_won" in earn and earn["santa_won"].get("first") == "santa" and "santa" in firsts, \
        "shop.py needs the EARN row santa_won (first: santa) and the FIRSTS row santa"
    assert "toy_given" in earn and "sack_opened" in earn, "shop.py needs the EARN rows toy_given and sack_opened"
    for t in TOYS:
        assert f"toy_{t['key']}" in firsts, f"shop.py needs the FIRSTS row toy_{t['key']}"
    write_blocks(BP, RP, write_json)
    # ---- the mobs
    write_json(BP / "entities/santa.json", santa_behavior())
    write_json(BP / "entities/elf.json", elf_behavior())
    write_json(BP / "entities/santa_goal.json", goal_behavior())
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    for key, (_, _, bounds) in MOBS.items():
        bones, skin = make_mob(key)
        skin.save(RP / f"textures/ants/{key}.png")
        write_json(RP / f"models/entity/{key}.geo.json", bosses_gen.geometry(key, bones, skin.width, skin.height, bounds))
        write_json(RP / f"entity/{key}.entity.json", mob_clients()[key])
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(RP / "textures/ants/santa_goal.png")
    write_json(RP / "models/entity/santa_goal.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.ants.santa_goal", "texture_width": 16, "texture_height": 16,
                        "visible_bounds_width": 1, "visible_bounds_height": 1, "visible_bounds_offset": [0, 0, 0]},
        "bones": [{"name": "goal", "pivot": [0, 0, 0]}]}]})
    write_json(RP / "entity/santa_goal.entity.json", mob_clients()["santa_goal"])
    write_json(RP / "animations/ants_santa.animation.json", mob_animations())
    write_json(RP / "animation_controllers/ants_santa.animation_controllers.json", mob_animation_controllers())
    write_json(RP / "render_controllers/ants_santa.render_controllers.json", mob_render_controllers())
    # ---- toys, treats and the prizes
    for row in toy_rows():
        write_json(BP / f"items/toy_{row['key']}.json", entities.item(row["id"], row["name"], f"ants_toy_{row['key']}",
                                                                       extra={"minecraft:max_stack_size": TOY_STACK}))
    for t in TREATS:
        extra = {}
        if t.get("drink"):
            extra = {"minecraft:max_stack_size": 16, "minecraft:use_animation": "drink",
                     "minecraft:food": {"nutrition": t["hunger"], "saturation_modifier": t["filling"], "can_always_eat": True}}
        write_json(BP / f"items/{t['key']}.json", entities.food_item(f"ants:{t['key']}", t["name"], f"ants_{t['key']}", t["hunger"],
                                                                      saturation=t["filling"], seconds=t["seconds"], extra=extra))
    write_json(BP / "items/santa_hat.json", entities.item(HAT_ITEM, HAT_NAME, "ants_santa_hat", category="equipment"))
    write_json(BP / "items/gift_sack.json", entities.item(SACK_ITEM, SACK_NAME, "ants_gift_sack", extra={"minecraft:max_stack_size": 16}))
    write_json(BP / "items/lump_of_coal.json", entities.item(COAL_ITEM, COAL_NAME, "ants_lump_of_coal", extra={"minecraft:max_stack_size": 64}))
    write_text(BP / "scripts/santa_table.js", table_js())


# ================================================================ pictures to look at (no game needed)
_COLOURS = {"solid": (96, 60, 44), "low": (176, 138, 84), "stairs": (224, 172, 60), "pass": (200, 80, 80)}
_SPECIAL = {"yard": (240, 244, 250), "roof": (225, 232, 245), "path": (150, 150, 150), "window": (120, 190, 230), "leaves": (40, 110, 60),
            "log": (90, 60, 30), "wall": (176, 60, 50), "trim": (250, 250, 250), "pillar": (110, 75, 40), "chimney": (150, 80, 60),
            "sleigh": (200, 30, 30), "sleigh_trim": (240, 200, 40), "sack": (120, 85, 50), "star": (255, 230, 90), "lamp": (255, 200, 60)}


def _colour(name):
    if name is None:
        return None
    if name in _SPECIAL:
        return _SPECIAL[name]
    if name.startswith("light_"):
        return [(250, 200, 80), (120, 230, 120), (240, 150, 230)][int(name[6:]) % 3]
    if name.startswith("stocking_"):
        return hexc(STOCKINGS[int(name[9:])]["main"])[:3]
    if name.startswith("present_"):
        return hexc(PRESENTS[int(name[8:])]["paper"])[:3]
    if name.startswith("shelf_"):
        return (250, 120, 20)
    if name.startswith("cane_"):
        return (220, 40, 40) if name == "cane_red" else (250, 250, 250)
    if name.startswith("belt_"):
        return (110, 110, 120)
    if name.startswith("wool_") or name.startswith("carpet_"):
        return {"red": (200, 50, 50), "green": (60, 150, 70), "white": (240, 240, 240), "light": (120, 180, 240)}[name.split("_")[1]]
    return _COLOURS[BLOCKS[name][2]]


def floor_picture(p, ok, k, scale=14):
    """One floor from above (the yard too): where you can walk is pale green; elves green dots, Santa's places red."""
    img = Image.new("RGB", (SX * scale, SZ * scale), (235, 235, 228))
    d = ImageDraw.Draw(img)
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            col = None
            for y in (k * FH + 3, k * FH + 2, k * FH + 1, k * FH):
                name = p.get(x, y, z)
                if name is not None:
                    col = _colour(name)
                    if y == k * FH and (x, y + 1, z) in ok:
                        col = (206, 232, 196) if name not in ("yard", "path") else col
                    break
            if col:
                d.rectangle([(x - X0) * scale, (z - Z0) * scale, (x - X0 + 1) * scale - 1, (z - Z0 + 1) * scale - 1], fill=col)

    def dot(x, z, col, r=3):
        d.ellipse([(x - X0) * scale + r, (z - Z0) * scale + r, (x - X0 + 1) * scale - r - 1, (z - Z0 + 1) * scale - r - 1], fill=col)
    for x, y, z, _ in p.elves:
        if y == k * FH + 1:
            dot(x, z, (20, 120, 40))
    for post in POSTS.values():
        if post[1] == k * FH + 1:
            dot(post[0], post[2], (200, 20, 20), 2)
    for x, y, z, _ in p.chests:
        if y == k * FH + 1:
            dot(x, z, (240, 120, 20), 4)
    return img


def side_picture(p, z=None, x=None, scale=14):
    """A cut through the plan: from west to east at row z, or from north to south at column x."""
    wide = SX if x is None else SZ
    img = Image.new("RGB", (wide * scale, SY * scale), (200, 222, 240))
    d = ImageDraw.Draw(img)
    for a in range(wide):
        for y in range(SY):
            name = p.get(a + X0, y, z) if x is None else p.get(x, y, a + Z0)
            col = _colour(name)
            if col:
                d.rectangle([a * scale, (SY - 1 - y) * scale, (a + 1) * scale - 1, (SY - y) * scale - 1], fill=col)
    return img


def outside_picture(p, scale=14):
    """The house from the south (the front), as flat colours: what you see first from each column."""
    img = Image.new("RGB", (SX * scale, SY * scale), (200, 222, 240))
    d = ImageDraw.Draw(img)
    for x in range(X0, X1 + 1):
        for y in range(SY):
            for z in range(Z1, Z0 - 1, -1):
                col = _colour(p.get(x, y, z))
                if col:
                    d.rectangle([(x - X0) * scale, (SY - 1 - y) * scale, (x - X0 + 1) * scale - 1, (SY - y) * scale - 1], fill=col)
                    break
    return img


def preview(out_dir):
    """Writes santa_floor_<n>.png, santa_front.png, santa_side_*.png, santa.png, elf.png, santa_items.png, santa_blocks.png,
    santa_hat_ant.png. -> list of files"""
    from pathlib import Path
    from .species import SPECIES
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    p, ok = plan()
    files = []

    def save(img, name):
        f = out_dir / name
        img.save(f)
        files.append(f)
    for k in range(FLOORS):
        save(floor_picture(p, ok, k), f"santa_floor_{k + 1}.png")
    save(outside_picture(p), "santa_front.png")
    save(side_picture(p, z=DIV + 1), "santa_side_hall.png")
    save(side_picture(p, x=STAIR_X[0]), "santa_side_stairs.png")
    save(side_picture(p, x=W + 4), "santa_side_sleigh.png")
    poses = {"santa": [{"arm_r": (-170, 0, 10)}, {"body": (18, 0, 0)}],
             "elf": [{"arm_r": (-100, 0, 0), "arm_l": (-35, 0, 0)}, {"arm_r": (-160, 0, 10), "arm_l": (-160, 0, -10)}]}
    for key in MOBS:
        bones, skin = make_mob(key)
        views = ["three_quarter", "front", "side", "back_quarter"]
        w, h = (300, 440) if key == "santa" else (240, 300)
        zoom = 9.0 if key == "santa" else 11.0
        sheet = Image.new("RGBA", (w * (len(views) + len(poses[key])), h), (255, 255, 255, 255))
        for n, view in enumerate(views):
            sheet.paste(bosses_gen.render(bones, skin, view, (w, h), zoom, ground=0.92), (n * w, 0))
        for n, pose in enumerate(poses[key]):
            sheet.paste(bosses_gen.render(bones, skin, "three_quarter", (w, h), zoom, pose, ground=0.92), ((len(views) + n) * w, 0))
        save(sheet, f"{key}.png")
    names = list(ICONS)
    sheet = Image.new("RGBA", (len(names) * 72, 72), (120, 120, 120, 255))
    for n, name in enumerate(names):
        pic = ICONS[name]().resize((64, 64), Image.NEAREST)
        sheet.paste(pic, (n * 72 + 4, 4), pic)
    save(sheet, "santa_items.png")
    # the blocks' textures (as they are laid out for the model), four times as big
    looks = [(f"stocking_{r['key']}", blocks.texture(stocking_boxes(r))[0]) for r in STOCKINGS]
    looks += [(f"present_{r['key']}", blocks.texture(present_boxes(r))[0]) for r in PRESENTS]
    looks += [("shelf", blocks.texture(shelf_boxes(TOY_ICONS["teddy"]()))[0])]
    sheet = Image.new("RGBA", (sum(i.width * 4 + 8 for _, i in looks), max(i.height for _, i in looks) * 4 + 8), (120, 120, 120, 255))
    x = 4
    for _, im in looks:
        big = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
        sheet.paste(big, (x, 4), big)
        x += big.width + 8
    save(sheet, "santa_blocks.png")
    # the Santa Hat on an ant
    sp = SPECIES[0]
    bones = model.build(sp, [extra_bones])
    height = model.layout(bones)
    skin = model.paint_skin(sp, bones, height)
    row = [model.render(bones, skin, v, size=300, zoom=12.0, hide=("crown",)) for v in ("three_quarter", "side", "front")]
    sheet = Image.new("RGBA", (900, 300), (255, 255, 255, 255))
    for n, im in enumerate(row):
        sheet.paste(im, (n * 300, 0))
    save(sheet, "santa_hat_ant.png")
    return files
