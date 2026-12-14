"""Rich Guy's Mansion: everything the generator makes for it. The table (how rare, how big, the rooms,
who lives there, the prizes) is mansion.py; the game side is scripts/mansion.js. Loaded by tools/make_ants.py.

    - THE PLAN of the building: every wall, floor, stair, window and piece of furniture, worked out here
      from the sizes and the room list in mansion.py and written to scripts/mansion_table.js as a short
      list of boxes ("fill this box with that block"). The plan is checked here, without the game: can
      you walk from the front door to every room, up every stair and to the Rich Guy's throne?
    - the two mobs: ants:rich_guy (the boss) and ants:butler (butlers, and security guards = its second
      look): how they behave, their models, painted skins and moves
    - the four prize walls of the nest: ants:nest_wall_gold / _diamond / _emerald / _netherite
    - the things the Rich Guy's Vault sells (items + pictures), the top hat on every ant model,
      the gold coin of the Money Rain
    - the prison: the cell in the cellar and its way out (part of the plan), the Loose Brick (ants:loose_brick)
    - the Ant Cage (ants:ant_cage): one block whose state ants:kind says which ant sits in it (0 = open and
      empty, 1 to 10 = the ant's number in species.py), with that ant's face showing between the bars
    - scripts/mansion_table.js: all of it again, for the script

Pictures without the game: python tools/preview_ant_mansion.py <folder>

Words used for places in the plan: x runs from west to east, z from north (the back of the house) to
south (the front door), y from the ground floor's floor blocks (0) up. One floor is FLOOR_HEIGHT high.
"""
import json
import math

from PIL import Image, ImageDraw

from . import blocks, bosses_gen, entities, model, shop
from .bosses_gen import Shape, speck
from .icons import ant_face, grid
from .jobs_gen import EMPTY_LOOT, NO_MINING
from .mansion import (BOSS, BUTLER, CAGE, CAGE_ORDER, CAGED_EACH, CAGES_IN_CELL, CAGES_ON_FLOOR, CELL, CHANCE, DEEP, DISCOUNT,
                      EDGE, FLOOR_HEIGHT, FLOORS, GOLDEN_SHOP_NAME, GOLDEN_SHOP_WINS, GUARD, LOOK, LOOSE_BRICK, LOOT, NAME,
                      PLAIN_WALL, PORCH, PRISON_WALL, RICH_GUY, RICH_GUY_DROPS, ROOMS, RUNNERS, STAFF, STAFF_DROPS, TOP_ROOMS,
                      VAULT, VAULT_NAME, WALL_DROPS, WALLS, WIDE)
from .model import hexc, mix, shade
from .species import BY_KEY, SPECIES

W, D, FH = WIDE, DEEP, FLOOR_HEIGHT
TOP = FLOORS * FH                 # the level of the ceiling over the top floor
ROOF = 7                          # layers of roof over that
SX, SY, SZ = W, TOP + ROOF + 2, D + PORCH
MID = D // 2                      # the middle row of the long hall
HALL = (MID - 3, MID + 3)         # the hall's first and last row; its walls are one row further out
WALL_N, WALL_S = MID - 4, MID + 4
CROSS = (16, W - 1 - 16)          # the two walls that cut each side of the house into three rooms
DOOR_X = (W // 2 - 1, W // 2 + 1)  # the front door
STAIR_LONG = FH                   # steps in one flight (each one block up and one along)
CELLAR = 3                        # how far the prison cell goes under the ground floor (its floor is that deep)
RICH, STAFF_MOB = "ants:rich_guy", "ants:butler"
CAGE_BLOCK, LOOSE = "ants:ant_cage", "ants:loose_brick"
COIN = "ants:coin"                # the particle of the Money Rain
RICH_LOOT, STAFF_LOOT, WALL_LOOT = "loot_tables/ants/rich_guy.json", "loot_tables/ants/butler.json", "loot_tables/ants/nest_wall.json"

assert W % 4 == 1 and D % 4 == 1, "WIDE and DEEP must be a multiple of 4, plus 1 (the beams stand every 4 blocks)"
assert MID % 4 == 0 and W >= 41 and D >= 29 and FLOORS >= 2 and FH >= 5
assert len(CAGE_ORDER) == len(SPECIES) and set(CAGE_ORDER) == set(BY_KEY), "CAGE_ORDER must name every kind of ant once"
assert len(CAGES_ON_FLOOR) == FLOORS and CAGES_IN_CELL + sum(CAGES_ON_FLOOR) == CAGED_EACH * len(SPECIES), \
    f"CAGES_IN_CELL and CAGES_ON_FLOOR must add up to {CAGED_EACH * len(SPECIES)} cages"

# ================================================================ the blocks of the plan
# name -> (block, states, kind)    kind: "solid" (a whole block), "pass" (you can walk through it), "low" (furniture),
#                                         "stairs", "late" things need the block they hang from or stand on first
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
    "air": ("minecraft:air", {}, "air", False),      # (only where the plan must dig: the cellar, the hole for its stairs)
    "cell_wall": _named(PRISON_WALL), "loose": _b(LOOSE),
    "hatch": _b("minecraft:iron_trapdoor", direction=0, open_bit=False, upside_down_bit=True),
    "floor_lamp": _b("minecraft:lantern", "low", late=True, hanging=False),
    **{f"cage_{sp['id']}": _b(CAGE_BLOCK, "low", **{"ants:kind": sp["id"]}) for sp in SPECIES},
    "floor": _named(LOOK["floor"]), "ground_wall": _named(LOOK["ground_wall"]), "wall": _named(LOOK["wall"]),
    "pillar": _named(LOOK["pillar"]), "band": _named(LOOK["band"]),
    "window": _named(LOOK["window"]), "top_window": _named(LOOK["top_window"]),
    "inner_wall": _named(LOOK["inner_wall"]), "skirting": _named(LOOK["skirting"]),
    "roof": _named(LOOK["roof"]), "ridge": _named(LOOK["ridge"]), "chimney": _named(LOOK["chimney"]),
    "terrace": _named(LOOK["terrace"]), "rail": _named(LOOK["rail"], "low"),
    "lamp": _named(LOOK["lamp"], "pass", late=True),
    **{f"stairs_{t}": _stairs(LOOK["stairs"], t) for t in "ewsn"},
    **{f"runner_{n}": _b(c, "pass", late=True) for n, c in enumerate(RUNNERS)},
    # ---- furniture
    "table": _b("minecraft:dark_oak_slab", "low", **{"minecraft:vertical_half": "top"}),
    "keys": _b("minecraft:quartz_slab", "low", **{"minecraft:vertical_half": "bottom"}),
    "planks": _b("minecraft:dark_oak_planks"), "quartz": _b("minecraft:quartz_block"),
    "andesite": _b("minecraft:polished_andesite"), "blackstone": _b("minecraft:polished_blackstone"),
    "bricks": _b("minecraft:brick_block"), "bars": _b("minecraft:iron_bars", "low"),
    "gold": _b("minecraft:gold_block"), "emerald": _b("minecraft:emerald_block"), "diamond": _b("minecraft:diamond_block"),
    "shelf": _b("minecraft:bookshelf"), "barrel": _b("minecraft:barrel", facing_direction=1),
    "hay": _b("minecraft:hay_block"), "pumpkin": _b("minecraft:pumpkin"), "melon": _b("minecraft:melon_block"),
    "crafting": _b("minecraft:crafting_table"), "note": _b("minecraft:noteblock"), "jukebox": _b("minecraft:jukebox"),
    "map_table": _b("minecraft:cartography_table"), "slime": _b("minecraft:slime"),
    "white_tile": _b("minecraft:white_concrete"), "black_tile": _b("minecraft:black_concrete"),
    "moss": _b("minecraft:moss_block"), "log": _b("minecraft:oak_log"),
    "leaves": _b("minecraft:azalea_leaves_flowered", persistent_bit=True),
    "screen": _b("minecraft:sea_lantern"), "dark_screen": _b("minecraft:black_concrete"),
    "cauldron": _b("minecraft:cauldron", "low", fill_level=6, cauldron_liquid="water"),
    "fire": _b("minecraft:campfire", "low", late=True),
    "cake": _b("minecraft:cake", "low", late=True),
    "candle": _b("minecraft:candle", "pass", late=True, candles=2, lit=True),
    "water": _b("minecraft:water", "low", late=True),
    **{f"smoker_{t}": _b("minecraft:smoker", **{"minecraft:cardinal_direction": t}) for t in ("north", "south")},
    **{f"furnace_{t}": _b("minecraft:furnace", **{"minecraft:cardinal_direction": t}) for t in ("north", "south")},
    **{f"chest_{t}": _b("minecraft:chest", "low", **{"minecraft:cardinal_direction": t}) for t in ("north", "south", "west")},
    **{f"lectern_{t}": _b("minecraft:lectern", "low", **{"minecraft:cardinal_direction": t}) for t in ("north", "south")},
    # (measured in the game: a bed's direction 0 / 2 = its pillow end is south / north of its foot end;
    #  weirdo_direction of stairs: 0 = the high side is east, 1 = west, 2 = south, 3 = north)
    **{f"bed_{part}_{t}": _b("minecraft:bed", "low", late=True, direction={"s": 0, "n": 2}[t], head_piece_bit=part == "head")
       for part in ("head", "foot") for t in "sn"},
    **{f"carpet_{c}": _b(f"minecraft:{c}_carpet", "pass", late=True) for c in ("red", "white", "light_blue", "purple", "pink", "lime", "yellow", "orange")},
    **{f"wool_{c}": _b(f"minecraft:{c}_wool") for c in ("red", "yellow", "lime", "light_blue", "pink", "green", "white", "cyan", "orange", "purple")},
    **{f"plant_{p}": _b(f"minecraft:{p}", "pass", late=True) for p in ("poppy", "dandelion", "blue_orchid", "allium", "azure_bluet")},
    "bush": _b("minecraft:flowering_azalea", "low", late=True),
    **{f"show_{n}": _b(b) for n, b in enumerate(["minecraft:amethyst_block", "minecraft:sea_lantern", "minecraft:gilded_blackstone",
                                                  "minecraft:glowstone", "minecraft:lapis_block", "minecraft:redstone_block",
                                                  "minecraft:copper_block", "minecraft:iron_block", "minecraft:quartz_bricks"])},
}
# Blocks that are put down one at a time, never as a box of several. (Measured in the game: two bed ends side by
# side placed as ONE box came out a block away from where they belong, and their other ends vanished.)
ONE_BY_ONE = {k for k, b in BLOCKS.items() if b[0] == "minecraft:bed"}
SHOWS = sum(1 for k in BLOCKS if k.startswith("show_"))
WOOLS = [k for k in BLOCKS if k.startswith("wool_")]
CARPETS = [k for k in BLOCKS if k.startswith("carpet_")]
PLANTS = [k for k in BLOCKS if k.startswith("plant_")]


# ================================================================ the plan
class Plan:
    """The building as one big grid of block names (None = air)."""

    def __init__(self):
        self.cells = {}            # (x, y, z) -> block name
        self.chests = []           # (x, y, z, kind of loot)
        self.rooms = []            # (name, floor, a free place inside it) for the checks
        self.staff = []            # (x, y, z, "butler" | "guard")
        self.cages = []            # (x, y, z, the ant's number in species.py); the first CAGES_IN_CELL are in the prison
        self.made = []             # (floor, Room) for every room, in the order they were made

    def put(self, x, y, z, name):
        assert 0 <= x < SX and -CELLAR <= y < SY and 0 <= z < SZ, (x, y, z, name)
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


class Room:
    """One room, with its own way of counting: u = along the house (0 = the room's west end), v = away from the
    door wall (0 = the row next to the hall, deep - 1 = the row under the windows), h = up (0 = the floor
    blocks themselves, 1 = standing on the floor). Furniture keeps out of rows 0 and 1, so the door is never blocked."""

    def __init__(self, plan, floor, x0, x1, north, z0=None, z1=None):
        self.plan, self.floor, self.x0, self.north = plan, floor, x0, north
        self.w = x1 - x0 + 1
        self.z_door, self.z_back = (WALL_N - 1, 1) if north else (WALL_S + 1, D - 2)
        if z0 is not None:
            self.z_door, self.z_back = z0, z1
        self.d = abs(self.z_back - self.z_door) + 1
        self.c = self.w // 2
        self.face = "south" if north else "north"     # which way a thing against the back wall looks
        self.back, self.front = ("n", "s") if north else ("s", "n")

    def at(self, u, v, h=1):
        assert 0 <= u < self.w and 0 <= v < self.d, (u, v)
        return (self.x0 + u, self.floor * FH + h, self.z_door + (-v if self.north else v))

    def put(self, u, v, h, name):
        assert name is None or h == 0 or h >= 4 or v >= 2 or BLOCKS[name][2] == "pass", f"{name} at {(u, v, h)} would stand in the doorway"
        self.plan.put(*self.at(u, v, h), name)

    def box(self, u0, v0, h0, u1, v1, h1, name):
        for u in range(u0, u1 + 1):
            for v in range(v0, v1 + 1):
                for h in range(h0, h1 + 1):
                    self.put(u, v, h, name)

    def lamp(self, u=None, v=None):
        """A lantern under the ceiling. With no place given: two, a quarter of the way in from each end of the room."""
        if u is None and v is None:
            for uu in (self.w // 4, self.w - 1 - self.w // 4):
                self.put(uu, self.d // 2, FH - 1, "lamp")
            return
        self.put(self.c if u is None else u, self.d // 2 if v is None else v, FH - 1, "lamp")

    def chest(self, u, v, kind, h=1):
        self.put(u, v, h, f"chest_{self.face}")
        self.plan.chests.append((*self.at(u, v, h), kind))

    def bed(self, u, v):
        """A bed with its pillow at v (towards the back wall) and its foot at v - 1."""
        self.put(u, v, 1, f"bed_head_{self.back}")
        self.put(u, v - 1, 1, f"bed_foot_{self.back}")

    def seat(self, u, v, back_to="door", h=1):
        """A chair (a stair block). back_to: where its back rest is - "door", "back" (the window wall), "west" or "east"."""
        toward = {"door": self.front, "back": self.back, "west": "w", "east": "e"}[back_to]
        self.put(u, v, h, f"stairs_{toward}")


def _pick(seq, *salt):
    return seq[int(speck(*salt[:3], salt[3] if len(salt) > 3 else 0) * len(seq)) % len(seq)]


# ---------------------------------------------------------------- what is in each room
def room_kitchen(r):
    r.box(0, 0, 0, r.w - 1, r.d - 1, 0, "andesite")
    back = r.d - 1
    for u, name in enumerate([f"smoker_{r.face}", f"furnace_{r.face}", "crafting", "cauldron", "barrel", "barrel"], start=1):
        r.put(u, back, 1, name)
    r.put(6, back, 2, "barrel")
    r.box(4, 5, 1, r.w - 5, 6, 1, "table")           # the big kitchen table, with a cake on it
    r.put(r.c, 5, 2, "cake")
    r.put(r.c + 2, 6, 2, "candle")
    r.chest(r.w - 2, back, "small")
    r.lamp()


def room_pantry(r):
    back = r.d - 1
    for u in range(r.w):
        if u == r.c:
            continue
        r.put(u, back, 1, "barrel")
        if u % 2 == 0:
            r.put(u, back, 2, "barrel")
    for u, v, name in [(0, 6, "hay"), (0, 7, "hay"), (0, 8, "pumpkin"), (r.w - 1, 6, "melon"), (r.w - 1, 7, "hay"), (r.w - 1, 8, "melon")]:
        r.put(u, v, 1, name)
    r.put(0, 7, 2, "pumpkin")
    r.chest(r.c, back, "small")
    r.lamp()


def room_dining(r):
    r.box(3, 4, 1, r.w - 4, 6, 1, "table")            # the long table
    for u in range(3, r.w - 3, 2):
        r.seat(u, 3, "door")
        r.seat(u, 7, "back")
    for u in range(4, r.w - 4, 3):
        r.put(u, 5, 2, "cake" if (u // 3) % 2 else "candle")
    r.box(3, 8, 0, r.w - 4, 8, 0, "quartz")
    r.put(0, r.d - 1, 1, "shelf")
    r.put(r.w - 1, r.d - 1, 1, "shelf")
    r.lamp(4)
    r.lamp(r.w - 5)


def room_butlers(r):
    back = r.d - 1
    for u in range(1, r.w - 1, 3):
        r.bed(u, back)
    r.chest(0, 6, "small")
    r.put(r.w - 1, 6, 1, "barrel")
    r.box(3, 4, 1, 5, 4, 1, "carpet_white")
    r.lamp()


def room_lounge(r):
    back, c = r.d - 1, r.c
    for u in (c - 1, c + 1):                         # the fireplace
        r.box(u, back, 1, u, back, 3, "bricks")
    r.box(c, back, 2, c, back, 3, "bricks")
    r.put(c, back, 1, "fire")
    for u in range(c - 2, c + 3):                    # a sofa looking at the fire
        r.seat(u, 5, "door")
    r.seat(c - 4, 7, "west")
    r.seat(c + 4, 7, "east")
    r.box(c - 2, 6, 1, c + 2, 8, 1, "carpet_white")
    for v in range(4, 9):
        r.box(0, v, 1, 0, v, 2, "shelf")
    r.lamp()


def room_library(r):
    back = r.d - 1
    r.box(0, back, 1, r.w - 1, back, 3, "shelf")
    for u in range(3, r.w - 2, 4):
        r.box(u, 4, 1, u, 8, 3, "shelf")
    r.put(1, 3, 1, f"lectern_{r.face}")
    r.chest(r.w - 1, 6, "study")
    r.lamp()


def room_music(r):
    back, c = r.d - 1, r.c
    r.box(1, back, 1, 4, back, 1, "note")
    r.put(r.w - 2, back, 1, "jukebox")
    r.box(c - 1, 7, 1, c + 1, 7, 1, "blackstone")    # the grand piano: a black body and white keys
    r.box(c - 1, 8, 1, c + 1, 8, 1, "blackstone")
    r.box(c - 1, 6, 1, c + 1, 6, 1, "keys")
    r.seat(c, 5, "door")
    r.box(c - 2, 4, 1, c + 2, 4, 1, "carpet_purple")
    r.lamp()


def _show(r, salt, tall=False):
    n = 0
    for u in range(2, r.w - 1, 4):
        for v in (4, 8):
            r.put(u, v, 1, "blackstone")
            r.put(u, v, 2, f"show_{(n + salt) % SHOWS}")
            if tall and n % 2 == 0:
                r.put(u, v, 3, "candle")
            n += 1
    r.box(1, 6, 1, r.w - 2, 6, 1, "carpet_red")
    r.lamp(3)
    r.lamp(r.w - 4)


def room_gallery(r):
    _show(r, 0)


def room_trophies(r):
    _show(r, 4, tall=True)


def room_study(r):
    back, c = r.d - 1, r.c
    r.box(c - 2, 7, 1, c + 1, 7, 1, "table")          # the desk, and a chair behind it
    r.seat(c, 8, "back")
    r.put(c - 2, 7, 2, "candle")
    r.box(1, back, 1, 4, back, 3, "shelf")
    r.put(r.w - 4, back, 1, "map_table")
    r.chest(r.w - 2, back, "study")
    r.box(c - 2, 4, 1, c + 1, 5, 1, "carpet_lime")
    r.lamp()


def room_games(r):
    c = r.c
    for u in range(c - 3, c + 3):                    # a chess board in the floor
        for v in range(3, 9):
            r.put(u, v, 0, "white_tile" if (u + v) % 2 else "black_tile")
    r.seat(c - 4, 6, "west")
    r.seat(c + 3, 6, "east")
    r.put(0, r.d - 1, 1, "note")
    r.put(r.w - 1, r.d - 1, 1, "jukebox")
    r.lamp()


def room_bedroom(r, loot="small", carpet="carpet_light_blue"):
    back, c = r.d - 1, r.c
    r.bed(c, back)
    r.bed(c + 1, back)
    r.put(c - 1, back, 1, "barrel")
    r.put(c + 2, back, 1, "barrel")
    r.put(c - 1, back, 2, "candle")
    r.chest(1, back, loot)
    r.box(c - 2, 5, 1, c + 3, 7, 1, carpet)
    r.box(r.w - 1, 5, 1, r.w - 1, 7, 2, "shelf")
    r.lamp()


def _pool(r, u0, u1, v0, v1):
    r.box(u0, v0, 1, u1, v1, 1, "quartz")
    r.box(u0 + 1, v0 + 1, 1, u1 - 1, v1 - 1, 1, "water")
    r.box(0, 2, 0, r.w - 1, r.d - 1, 0, "quartz")


def room_bath(r):
    _pool(r, 3, r.w - 4, 5, 9)
    r.put(0, r.d - 1, 1, "cauldron")
    r.put(r.w - 1, r.d - 1, 1, "cauldron")
    r.lamp()


def room_pool(r):
    _pool(r, 2, r.w - 3, 3, 9)
    r.lamp()


def room_garden(r):
    r.box(0, 2, 0, r.w - 1, r.d - 1, 0, "moss")
    trees = [(3, 7), (r.w - 4, 5), (r.c, 9)]
    for u, v in trees:                               # three little trees
        r.box(u, v, 1, u, v, 2, "log")
        for du, dv in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            r.put(u + du, v + dv, 3, "leaves")
        r.put(u, v, 4, "leaves")
    for u in range(r.w):
        for v in range(2, r.d):
            if any(abs(u - tu) <= 1 and abs(v - tv) <= 1 for tu, tv in trees):
                continue
            roll = speck(u, v, r.floor, 71)
            if roll < 0.22:
                r.put(u, v, 1, _pick(PLANTS, u, v, r.floor, 72))
            elif roll < 0.27 and u not in (r.c - 1, r.c, r.c + 1):
                r.put(u, v, 1, "bush")
    r.lamp()


def room_wardrobe(r):
    back = r.d - 1
    for u in range(1, r.w - 1):                      # shelves of folded clothes
        if u == r.c:
            continue
        for h in (1, 2):
            r.put(u, back, h, _pick(WOOLS, u, h, r.floor, 73))
    r.chest(r.c, back, "small")
    r.box(r.c - 1, 4, 1, r.c + 1, 6, 1, "carpet_pink")
    r.put(0, 6, 1, "barrel")
    r.lamp()


def room_vault(r):
    back, c = r.d - 1, r.c
    r.box(0, 4, 1, r.w - 1, 4, FH - 1, "bars")        # the vault's bars, with a gap to squeeze through
    r.box(c, 4, 1, c, 4, 2, None)
    for u, v, h in [(1, back, 1), (2, back, 1), (3, back, 1), (1, back - 1, 1), (2, back - 1, 1), (3, back - 1, 1), (1, back, 2), (2, back, 2)]:
        r.put(u, v, h, "gold")
    r.put(r.w - 2, back, 1, "emerald")
    r.put(r.w - 3, back, 1, "emerald")
    r.put(r.w - 2, back, 2, "diamond")
    r.chest(c, back, "vault")
    r.chest(c + 2, back, "vault")
    r.box(0, 5, 0, r.w - 1, back, 0, "blackstone")
    r.lamp(c, 7)
    r.lamp(c, 2)


def room_toys(r):
    back, c = r.d - 1, r.c
    r.box(c - 1, 5, 0, c + 1, 7, 0, "slime")          # a trampoline!
    for u in range(r.w):                             # towers of building blocks
        if u % 2 == 0:
            tall = 1 + int(speck(u, 0, r.floor, 74) * 3)
            for h in range(1, tall + 1):
                r.put(u, back, h, _pick(WOOLS, u, h, r.floor, 75))
    for u in range(1, r.w - 1):                      # a play mat of many colours
        if abs(u - c) > 1:
            r.put(u, 3, 1, _pick(CARPETS, u, 3, r.floor, 76))
    r.chest(0, 7, "small")
    r.lamp()


def room_security(r):
    back = r.d - 1
    for u in range(2, r.w - 2):                      # a wall of screens over a long desk
        r.put(u, back, 1, "table")
        r.put(u, back, 2, "screen" if u % 2 else "dark_screen")
        r.put(u, back, 3, "dark_screen" if u % 2 else "screen")
    for u in range(3, r.w - 3, 3):
        r.seat(u, back - 1, "door")
    r.chest(0, 6, "study")
    r.box(r.w - 1, 4, 1, r.w - 1, 8, 2, "bars")
    r.lamp()


def room_juice_bar(r):
    back = r.d - 1
    for u in range(r.w):
        r.put(u, back, 1, "barrel")
        if u % 3:
            r.put(u, back, 2, "barrel")
    r.box(2, 6, 1, r.w - 3, 6, 1, "table")            # the bar, with stools in front of it
    for u in range(2, r.w - 2, 2):
        r.seat(u, 4, "door")
    r.put(r.c, 6, 2, "cake")
    r.put(2, 6, 2, "candle")
    r.lamp()


def room_entrance(r):
    r.box(r.c - 1, 0, 1, r.c + 1, r.d - 1, 1, "carpet_red")
    for u in (1, r.w - 2):
        r.box(u, 3, 1, u, 3, FH - 1, "quartz")
        r.box(u, 8, 1, u, 8, FH - 1, "quartz")
        r.put(u, 5, 1, "log")                        # a little tree in each corner
        r.put(u, 5, 2, "leaves")
        r.put(u, 6, 1, "candle")
    r.lamp(r.c, 2)
    r.lamp(r.c, 8)


def room_master_bedroom(r):
    room_bedroom(r, loot="master", carpet="carpet_purple")
    back, c = r.d - 1, r.c
    r.put(c - 2, back, 1, "gold")
    r.put(c + 3, back, 1, "gold")
    r.box(0, 5, 1, 0, 8, 3, "shelf")


def room_office(r):
    back, c = r.d - 1, r.c
    r.box(c - 3, 7, 1, c + 2, 7, 1, "table")          # a desk as long as a bus
    r.seat(c, 8, "back")
    r.put(c - 3, 7, 2, "candle")
    r.put(c + 2, 7, 2, "cake")
    r.box(1, back, 1, 5, back, 3, "shelf")
    r.put(r.w - 4, back, 1, "map_table")
    r.chest(r.w - 2, back, "vault")
    r.box(c - 3, 4, 1, c + 2, 5, 1, "carpet_yellow")
    r.lamp()


def room_throne(r):
    """The whole east of the top floor: a hall with four pillars, a long carpet and the throne on a platform."""
    mid = r.d // 2
    for u in range(5, r.w - 6, 8):
        for v in (mid - 8, mid + 8):
            r.plan.box(*r.at(u, v, 1), *r.at(u, v, FH - 1), "quartz")
    for v in (mid - 1, mid, mid + 1):
        r.plan.box(*r.at(0, v, 1), *r.at(r.w - 7, v, 1), "runner_%d" % (FLOORS - 1))
    u0 = r.w - 5                                      # the platform, with a step all along its front
    r.plan.box(*r.at(u0, mid - 4, 1), *r.at(r.w - 1, mid + 4, 1), "blackstone")
    r.plan.box(*r.at(u0 - 1, mid - 4, 1), *r.at(u0 - 1, mid + 4, 1), "stairs_e")
    r.plan.put(*r.at(r.w - 1, mid, 2), "stairs_e")    # the throne: a seat between two golden posts
    for v in (mid - 1, mid + 1):
        r.plan.box(*r.at(r.w - 1, v, 2), *r.at(r.w - 1, v, 3), "gold")
    for u in (4, 12, 20, r.w - 3):
        for v in (mid - 10, mid, mid + 10):
            r.plan.put(*r.at(u, v, FH - 1), "lamp")


ROOM_MAKERS = {name[5:]: fn for name, fn in list(globals().items()) if name.startswith("room_")}


# ---------------------------------------------------------------- the house itself
def stair_cells(k):
    """The flight from floor k up to floor k + 1: [(x, y)] of its steps from the bottom one up, the rows (z) it
    covers and which way it climbs ("e" or "w"). Flights swap ends, so you cross every floor on your way up."""
    east = k % 2 == 0
    x0 = W - 12 if east else 11
    steps = [(x0 + (i if east else -i), k * FH + 1 + i) for i in range(STAIR_LONG)]
    return steps, (HALL[0], HALL[0] + 1), "e" if east else "w"


def build_plan():
    p = Plan()
    # ---- floors, the outside walls, the beams and the windows
    for k in range(FLOORS + 1):
        p.box(0, k * FH, 0, W - 1, k * FH, D - 1, "floor")
    for y in range(TOP + 1):
        floor = min(FLOORS - 1, y // FH)
        level = y % FH
        for x in range(W):
            for z in range(D):
                if x not in (0, W - 1) and z not in (0, D - 1):
                    continue
                beam = (x % 4 == 0) if z in (0, D - 1) else (z % 4 == 0)
                if beam:
                    name = "pillar"
                elif level == 0:
                    name = "ground_wall" if y == 0 else "band"
                elif level in (2, 3) and y < TOP:
                    name = "top_window" if floor == FLOORS - 1 else "window"
                else:
                    name = "ground_wall" if floor == 0 else "wall"
                p.put(x, y, z, name)
    p.box(DOOR_X[0], 1, D - 1, DOOR_X[1], 4, D - 1, None)                # the front door
    # ---- the terrace and the porch
    p.box(0, 0, D, W - 1, 0, SZ - 1, "terrace")
    for x in (DOOR_X[0] - 2, DOOR_X[1] + 2):
        p.box(x, 1, SZ - 1, x, 4, SZ - 1, "pillar")
    p.box(DOOR_X[0] - 2, 5, D, DOOR_X[1] + 2, 5, SZ - 1, "floor")
    p.put(W // 2, 4, D + 1, "lamp")
    p.box(W // 2, 1, D, W // 2, 1, SZ - 1, "carpet_red")
    # ---- the walls inside
    for k in range(FLOORS):
        y0 = k * FH

        def wall(x0, z0, x1, z1):
            p.box(x0, y0 + 1, z0, x1, y0 + 1, z1, "skirting")
            p.box(x0, y0 + 2, z0, x1, y0 + FH - 1, z1, "inner_wall")

        def door(x0, z0, x1, z1, high=3):
            p.box(x0, y0 + 1, z0, x1, y0 + high, z1, None)

        top = k == FLOORS - 1
        x_end = CROSS[0] if top else W - 2
        wall(1, WALL_N, x_end, WALL_N)
        wall(1, WALL_S, x_end, WALL_S)
        if top:
            wall(CROSS[0], 1, CROSS[0], D - 2)
            door(CROSS[0], MID - 2, CROSS[0], MID + 2, 4)                # the grand doorway to the throne hall
        else:
            for x in CROSS:
                wall(x, 1, x, WALL_N - 1)
                wall(x, WALL_S + 1, x, D - 2)
        # doorways into the rooms (never where a stair runs along the wall)
        doors = {"NW": (2, 3, WALL_N), "SW": (7, 8, WALL_S)}
        if not top:
            doors.update({"N": (DOOR_X[0], DOOR_X[1], WALL_N), "NE": (W - 4, W - 3, WALL_N),
                          "S": (DOOR_X[0], DOOR_X[1], WALL_S), "SE": (W - 9, W - 8, WALL_S)})
        for x0, x1, z in doors.values():
            door(x0, z, x1, z)
        # the long carpet and the lamps of the hall
        runner = f"runner_{k}"
        p.box(1, y0 + 1, MID - 1, x_end, y0 + 1, MID + 1, runner)
        if k == 0:
            p.box(DOOR_X[0], 1, MID + 2, DOOR_X[1], 1, WALL_S, "carpet_red")      # from the front door to the hall
        for x in range(4, x_end, 7):
            p.put(x, y0 + FH - 1, MID, "lamp")
        # ---- the rooms
        spans = {"NW": (1, CROSS[0] - 1, True), "N": (CROSS[0] + 1, CROSS[1] - 1, True), "NE": (CROSS[1] + 1, W - 2, True),
                 "SW": (1, CROSS[0] - 1, False), "S": (CROSS[0] + 1, CROSS[1] - 1, False), "SE": (CROSS[1] + 1, W - 2, False)}
        names = TOP_ROOMS if top else ROOMS[k]
        for where, name in names.items():
            if where == "hall":
                room = Room(p, k, CROSS[0] + 1, W - 2, True, z0=D - 2, z1=1)
            else:
                x0, x1, north = spans[where]
                room = Room(p, k, x0, x1, north)
            if name == "entrance":
                door(room.x0, WALL_S, room.x0 + room.w - 1, WALL_S, FH - 1)   # the entrance hall is open to the long hall
            ROOM_MAKERS[name](room)
            free = room.at(room.c, 1) if where != "hall" else room.at(2, room.d // 2)
            p.rooms.append((name, k, free))
            p.made.append((k, where, room))
    # ---- the stairs
    for k in range(FLOORS - 1):
        steps, rows, toward = stair_cells(k)
        up = (k + 1) * FH
        for i, (x, y) in enumerate(steps):
            for z in rows:
                if i:
                    p.box(x, k * FH + 1, z, x, y - 1, z, "planks")              # solid under every step
                p.put(x, y, z, f"stairs_{toward}")
                if 0 < i < STAIR_LONG - 1:
                    p.put(x, up, z, None)                                        # the hole in the floor above
                    p.put(x, up + 1, z, None)
        # a rail round the hole, on the floor above
        first, last = steps[0][0], steps[-2][0]
        for z in rows:
            p.put(first, up + 1, z, "rail")
        for x in range(min(first, last), max(first, last) + 1):
            p.put(x, up + 1, rows[1] + 1, "rail")
    # ---- the roof, two chimneys and the golden ridge
    for j in range(1, ROOF + 1):
        p.box(2 * j, TOP + j, 2 * j, W - 1 - 2 * j, TOP + j, D - 1 - 2 * j, "roof")
    for x in (6, W - 8):
        p.box(x, TOP + 1, 6, x + 1, TOP + 6, 7, "chimney")
        p.box(x, TOP + 7, 6, x + 1, TOP + 7, 7, "fire")
    p.box(W // 2 - 2, TOP + ROOF + 1, MID, W // 2 + 2, TOP + ROOF + 1, MID, "ridge")
    build_prison(p)
    place_cages(p)
    # ---- who stands where
    hall_posts = [(W // 2, MID - 1), (14, MID + 1), (W - 15, MID + 1), (W // 2, MID - 3)]
    for k, row in enumerate(STAFF):
        who = ["guard"] * row.get("guard", 0) + ["butler"] * row.get("butler", 0)
        assert len(who) <= len(hall_posts), f"floor {k + 1}: at most {len(hall_posts)} of the staff fit in the hall"
        for (x, z), kind in zip(hall_posts, who):
            p.staff.append((x, k * FH + 1, z, kind))
    return p


# ---------------------------------------------------------------- the prison
# The cell lies under the south-west room. Its floor is CELLAR deep; you stand at -(CELLAR - 1).
CELL_X, CELL_Z = (8, 12), (27, 30)                         # the cell's inside, from west to east and from north to south
CELL_Y = -(CELLAR - 1)                                     # where a prisoner's feet are
CELL_STAND = (10, CELL_Y, 28)                              # where a caught player is put down
BRICK = (10, CELL_Y, CELL_Z[1] + 1)                        # the lower of the two loose bricks, in the cell's south wall
BRICKS = [BRICK, (BRICK[0], BRICK[1] + 1, BRICK[2])]       # (two, one on the other: a way out for a human too)
CELL_OUT = (10, 1, D + PORCH - 1)                          # the top of the cellar stairs, on the terrace
CELL_CAGES = [(CELL_X[0], CELL_Y, CELL_Z[0]), (CELL_X[1], CELL_Y, CELL_Z[0])]


def build_prison(p):
    """The cell, the two loose bricks, and behind them a short tunnel with three steps up to the terrace."""
    x0, x1 = CELL_X
    z0, z1 = CELL_Z
    p.box(x0 - 1, -CELLAR, z0 - 1, x1 + 1, -1, z1 + 1, "cell_wall")
    p.box(x0, CELL_Y, z0, x1, -1, z1, "air")
    for q in BRICKS:
        p.put(*q, "loose")
    p.put(x1, CELL_Y, z1, "floor_lamp")
    p.put(CELL_STAND[0], 0, CELL_STAND[2], "hatch")           # the iron hatch they drop you through (it does not open)
    # the way out: under the front wall, then up
    bx, _, bz = BRICK
    p.box(bx - 1, -CELLAR, bz + 1, bx + 1, -1, SZ - 1, "cell_wall")
    p.box(bx, CELL_Y, bz + 1, bx, -1, bz + 1, "air")
    p.put(bx, -1, bz + 1, "lamp")                              # (a lantern under the front wall, so the tunnel is never dark)
    for i in range(CELLAR):
        z, y = bz + 2 + i, CELL_Y + i
        assert z < SZ, "the terrace is too narrow for the cellar stairs"
        p.put(bx, y, z, "stairs_s")
        for up in range(y + 1, 1):
            p.put(bx, up, z, "air")
        p.put(bx, 1, z, None)
    assert (bx, 1, bz + 1 + CELLAR) == CELL_OUT, (CELL_OUT, bz)


# ---------------------------------------------------------------- the caged ants
def _cage_places(room):
    """Where cages may stand in a room: against its west and east wall, away from the door wall, where nothing
    stands yet and the place in front is free. Every other place, so two cages never touch."""
    p, sides = room.plan, []
    for u, inward, rows in ((0, 1, range(3, room.d - 1, 2)), (room.w - 1, room.w - 2, range(room.d - 3, 1, -2))):
        side = []
        for v in rows:
            here, front = room.at(u, v, 1), room.at(inward, v, 1)
            above, front_above = room.at(u, v, 2), room.at(inward, v, 2)
            if all(p.get(*q) is None for q in (here, above)) and all(p.kind(*q) in ("air", "pass") for q in (front, front_above)):
                side.append(here)
        sides.append(side)
    out = []                                              # one on the west wall, one on the east wall, and so on
    for i in range(max(len(s) for s in sides)):
        out += [s[i] for s in sides if i < len(s)]
    return out


def place_cages(p):
    slots = list(CELL_CAGES[:CAGES_IN_CELL])
    assert len(slots) == CAGES_IN_CELL, "the cell has room for two cages"
    for k, want in enumerate(CAGES_ON_FLOOR):
        rooms = [room for floor, where, room in p.made if floor == k and where != "hall"]
        halls = [room for floor, where, room in p.made if floor == k and where == "hall"]
        got = []
        if halls:                                         # the throne hall: a row of cages along both long walls
            hall = halls[0]
            for u in range(2, hall.w - 7, 4):
                got += [hall.at(u, 0, 1), hall.at(u, hall.d - 1, 1)]
            got = got[:want - len(rooms)]
        places = [_cage_places(room) for room in rooms]
        turn = 0
        while len(got) < want and any(places):            # one room after the other, until the floor has its share
            if places[turn % len(places)]:
                got.append(places[turn % len(places)].pop(0))
            turn += 1
        assert len(got) == want, f"floor {k + 1} has room for only {len(got)} of its {want} cages"
        slots += sorted(got, key=lambda q: (q[2], q[0]))
    # which ant sits where: the kinds of CAGE_ORDER from the cellar up, shuffled a little (the same every build)
    kinds = [key for key in CAGE_ORDER for _ in range(CAGED_EACH)]
    order = sorted(range(len(kinds)), key=lambda i: i + speck(i, 7, 3, 77) * 9)
    for (x, y, z), i in zip(slots, order):
        sp = BY_KEY[kinds[i]]
        p.put(x, y, z, f"cage_{sp['id']}")
        p.cages.append((x, y, z, sp["id"]))


BOSS_POST = (W - 9, (FLOORS - 1) * FH + 1, MID)            # where the Rich Guy stands (in front of his throne)
CALL_POSTS = [(W - 15, (FLOORS - 1) * FH + 1, MID - 5), (W - 15, (FLOORS - 1) * FH + 1, MID + 5)]   # where the butlers he calls turn up
FRONT = (W // 2, 1, SZ - 1)                                # just outside the porch


def walk_route():
    """The way a visitor walks from the terrace to the Rich Guy, as places to head for one after the other
    (the middle of a block; y = where the feet are). The test walks a player along it."""
    route = [FRONT, (W // 2, 1, D - 3), (W // 2, 1, MID + 1)]
    for k in range(FLOORS - 1):
        steps, rows, toward = stair_cells(k)
        sx = 1 if toward == "e" else -1
        y0, y1, z = k * FH + 1, (k + 1) * FH + 1, rows[1]
        foot, head = steps[0][0] - 2 * sx, steps[-1][0] + 2 * sx
        route += [(foot, y0, MID + 1), (foot, y0, z), (head, y1, z), (head, y1, MID + 1)]
    return route + [(BOSS_POST[0], BOSS_POST[1], MID + 1), BOSS_POST]


# ---------------------------------------------------------------- checking it (no game needed)
def _free(p, x, y, z):
    return p.kind(x, y, z) in ("air", "pass")


def _stand(p, x, y, z):
    """Can you stand here: something to stand on, and two blocks of room?"""
    if not (0 <= x < SX and 0 <= z < SZ and -CELLAR < y < SY - 2):
        return False
    return _free(p, x, y, z) and _free(p, x, y + 1, z) and p.kind(x, y - 1, z) in ("solid", "stairs")


def reachable(p, start=FRONT):
    """Every place you can walk to from the terrace. You only get UP by a stair block (no jumping), and never
    drop more than one block: so this is what a butler, or a careful visitor, can reach."""
    seen, todo = {start}, [start]
    assert _stand(p, *start), "nobody can stand in front of the porch"
    while todo:
        x, y, z = todo.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            for ny in (y, y + 1, y - 1):
                if (nx, ny, nz) in seen or not _stand(p, nx, ny, nz):
                    continue
                if ny == y + 1 and p.kind(nx, y, nz) != "stairs":
                    continue                           # up only by a step
                if ny == y - 1 and p.kind(x, y - 1, z) != "stairs":
                    continue                           # down only by a step
                seen.add((nx, ny, nz))
                todo.append((nx, ny, nz))
                break
    return seen


# how bright the plan's own lights are (the game's numbers; a lit candle block here holds two candles)
LIGHTS = {"minecraft:lantern": 15, "minecraft:campfire": 15, "minecraft:sea_lantern": 15, "minecraft:glowstone": 15, "minecraft:candle": 6}


def light_map(p):
    """How bright every open place in the house is by its own lamps alone (at night, with no moon): light spreads
    from block to block and loses one each step, and does not go through walls and floors. -> {(x, y, z): 1..15}"""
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
                if not (0 <= q[0] < SX and -CELLAR <= q[1] < SY and 0 <= q[2] < SZ) or p.kind(*q) in ("solid", "stairs"):
                    continue
                if light.get(q, 0) < here - 1:
                    light[q] = here - 1
                    nxt.append(q)
        todo = nxt
    return light


def check_plan(p):
    ok = reachable(p)
    # no dark corner anywhere a visitor can stand inside the house: the game's own monsters only turn up in the dark
    # the prison: nobody walks INTO the cell from outside, and with the loose brick dug out a prisoner walks out
    assert CELL_STAND not in ok, "the prison cell is open: anybody can walk in and out"
    assert all(p.get(*q) == "loose" for q in BRICKS)
    for q in BRICKS:
        p.put(*q, "air")
    out = reachable(p, CELL_STAND)
    for q in BRICKS:
        p.put(*q, "loose")
    assert FRONT in out and CELL_OUT in out, "there is no way out of the prison cell, even with the loose brick gone"
    inside = {q for q in out if CELL_X[0] <= q[0] <= CELL_X[1] and CELL_Z[0] <= q[2] <= CELL_Z[1] and q[1] == CELL_Y}
    ok_all = ok | inside
    # the cages: the right number of every kind, each with a place to stand in front of it
    counts = {}
    for x, y, z, kind in p.cages:
        counts[kind] = counts.get(kind, 0) + 1
        assert any((x + dx, y, z + dz) in ok_all for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))), f"nobody can get to the cage at {(x, y, z)}"
    assert counts == {sp["id"]: CAGED_EACH for sp in SPECIES}, counts
    assert sum(1 for x, y, z, _ in p.cages if (x, y, z) in CELL_CAGES) == CAGES_IN_CELL
    light = light_map(p)
    dark = sorted(q for q in ok_all if q[2] < D and light.get(q, 0) < 2)
    assert not dark, f"{len(dark)} places in the house are dark (monsters would turn up there), e.g. {dark[:6]}"
    for name, floor, place in p.rooms:
        assert place in ok, f"the {name} on floor {floor + 1} cannot be reached from the front door (at {place})"
    for k in range(FLOORS):
        assert any(y == k * FH + 1 for _, y, _ in ok), f"floor {k + 1} cannot be reached"
    assert BOSS_POST in ok, "the Rich Guy's place cannot be reached"
    for x, y, z, kind in p.staff:
        assert (x, y, z) in ok, f"a {kind} would stand where nobody can walk: {(x, y, z)}"
    for post in CALL_POSTS:
        assert post in ok, post
    route = walk_route()
    for a, b in zip(route, route[1:]):
        assert a in ok and b in ok, f"the walk goes through a wall near {a} -> {b}"
        assert a[0] == b[0] or a[2] == b[2], f"the walk must go straight from {a} to {b}"
        n = max(abs(a[0] - b[0]), abs(a[2] - b[2]))
        for i in range(n + 1):                          # ...and nothing stands in the way of a straight walk
            x, z = a[0] + (b[0] - a[0]) * i // max(1, n), a[2] + (b[2] - a[2]) * i // max(1, n)
            assert any((x, y, z) in ok for y in range(min(a[1], b[1]), max(a[1], b[1]) + 1)), f"something is in the way at {(x, z)} between {a} and {b}"
    for x, y, z, kind in p.chests:
        assert kind in LOOT, kind
        assert any((x + dx, y, z + dz) in ok for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))), f"nobody can get to the chest at {(x, y, z)}"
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
    first = flat(lambda n: not BLOCKS[n][3])
    late = flat(lambda n: BLOCKS[n][3] and n != "water")
    wet = flat(lambda n: n == "water")
    return {
        "size": [SX, SY, SZ], "floors": FLOORS, "floor_height": FH, "house": [W, TOP, D],
        "palette": [[BLOCKS[n][0], BLOCKS[n][1]] for n in used],
        "first": first, "late": late, "wet": wet,
        "chests": [list(c) for c in p.chests], "staff": [list(s) for s in p.staff],
        "cages": [list(c) for c in p.cages], "deep": CELLAR,
        "cell": {"inside": [CELL_X[0], CELL_Y, CELL_Z[0], CELL_X[1], -1, CELL_Z[1]], "stand": list(CELL_STAND),
                 "bricks": [list(q) for q in BRICKS], "out": list(CELL_OUT)},
        "boss": list(BOSS_POST), "calls": [list(c) for c in CALL_POSTS], "front": list(FRONT),
        "door": [W // 2, 1, D - 1], "walk": [list(w) for w in walk_route()],
        "top_floor": (FLOORS - 1) * FH + 1,
    }


# ================================================================ where mansions may be
def _scramble(a, b, salt):
    """The same sum as in scripts/mansion.js (whole numbers under 16 million only)."""
    t = (a * 211 + b * 467 + salt * 83 + 41) % 541
    u = (t * t + a * 59 + b * 97) % 521
    return (u * u + t * 17 + 11) % 503


def spot_of_cell(gx, gz):
    """The mansion spot (x, z: the middle of the house) of square gx, gz, or None: this square has none."""
    a, b = gx % 1024, gz % 1024
    if _scramble(a, b, 1) % 100 >= CHANCE * 100:
        return None
    n = CELL - 2 * EDGE
    return gx * CELL + EDGE + (_scramble(a, b, 2) * 7 + _scramble(a, b, 4)) % n, gz * CELL + EDGE + (_scramble(a, b, 3) * 7 + _scramble(a, b, 5)) % n


# ================================================================ the prize walls of the nest
def wall_picture(row):
    """16 x 16: bricks of gold (or diamond, emerald, netherite) laid like the nest's own mud bricks."""
    main, light, dark, shine = (hexc(row[k]) for k in ("main", "light", "dark", "shine"))
    img = Image.new("RGBA", (16, 16), main)
    px = img.load()
    for y in range(16):
        course = y // 4
        for x in range(16):
            bx = (x + (4 if course % 2 else 0)) % 8          # where we are in the brick
            k = shade(main, (speck(x, y, len(row["key"]), 81) - 0.5) * 16)
            if y % 4 == 3 or bx == 7:
                k = dark                                     # the gaps between the bricks
            elif y % 4 == 0 or bx == 0:
                k = light                                    # light falls on the top and left edge
            if (x, y) in ((2, 1), (11, 5), (5, 9), (13, 13)):
                k = shine                                    # sparkles
            px[x, y] = k
    return img


def wall_block(row):
    short = f"nest_wall_{row['key']}"
    return {"format_version": "1.21.90", "minecraft:block": {
        "description": {"identifier": f"ants:{short}", "menu_category": {"category": "construction"}},
        "components": {
            "minecraft:geometry": "minecraft:geometry.full_block",
            "minecraft:material_instances": {"*": {"texture": f"ants_{short}", "render_method": "opaque"}},
            "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0},
            "minecraft:destructible_by_explosion": {"explosion_resistance": 3},
            "minecraft:loot": WALL_LOOT,                     # dig it out and you get plain packed mud, not a fortune
            "minecraft:map_color": "#" + row["main"],
        }}}


def loose_picture():
    """16 x 16: grey stone bricks like the cell's wall, with a crack running through them."""
    main, light, dark, crack = (hexc(LOOSE_BRICK[k]) for k in ("main", "light", "dark", "crack"))
    img = Image.new("RGBA", (16, 16), main)
    px = img.load()
    for y in range(16):
        for x in range(16):
            bx = (x + (8 if (y // 8) % 2 else 0)) % 16
            k = shade(main, (speck(x, y, 5, 82) - 0.5) * 18)
            if y % 8 == 7 or bx == 15:
                k = dark
            elif y % 8 == 0 or bx == 0:
                k = light
            px[x, y] = k
    for x, y in ((9, 0), (9, 1), (8, 2), (8, 3), (7, 4), (6, 5), (6, 6), (7, 7), (7, 8), (8, 9), (9, 10), (9, 11), (8, 12), (7, 13), (7, 14),
                 (6, 15), (5, 5), (4, 4), (10, 10), (11, 9), (12, 9)):
        px[x, y] = crack
    return img


def loose_block():
    return {"format_version": "1.21.90", "minecraft:block": {
        "description": {"identifier": LOOSE, "menu_category": {"category": "construction"}},
        "components": {
            "minecraft:geometry": "minecraft:geometry.full_block",
            "minecraft:material_instances": {"*": {"texture": "ants_loose_brick", "render_method": "opaque"}},
            "minecraft:destructible_by_mining": {"seconds_to_destroy": LOOSE_BRICK["seconds"]},
            "minecraft:destructible_by_explosion": {"explosion_resistance": 3},
            "minecraft:loot": EMPTY_LOOT,
            "minecraft:map_color": "#" + LOOSE_BRICK["main"],
        }}}


def _bar(face, x, y, w, h):
    k = hexc(CAGE["bars_light"] if face in ("top", "side_a") else CAGE["bars"])
    return shade(k, (speck(x, y, w, 83) - 0.5) * 10)


def _cage_floor(face, x, y, w, h):
    return shade(hexc(CAGE["floor"]), (-18 if face == "bottom" else 0) + ((x + y) % 2) * 6)


def cage_boxes(icon=None):
    """A cage: a wooden floor, a roof of bars and thin bars all round. icon: the 16 x 16 face of the ant inside
    (None = the cage is open and empty); it stands in the middle, twice, crossed, so it shows from every side."""
    if icon is None:
        face = (0, 0, 0, 0)
    else:
        px = icon.convert("RGBA").load()
        face = lambda f, x, y, w, h: px[x, y] if w == 16 and h == 16 else (0, 0, 0, 0)  # noqa: E731
    boxes = [{"origin": (-8, 0, -8), "size": (16, 1, 16), "paint": _cage_floor},
             {"origin": (-8, 15, -8), "size": (16, 1, 16), "paint": _bar}]
    for a in (-8, -4, 0, 3, 7):                       # the bars: five along every side
        for origin in ((a, 1, -8), (a, 1, 7), (-8, 1, a), (7, 1, a)):
            if origin not in [b["origin"] for b in boxes]:
                boxes.append({"origin": origin, "size": (1, 14, 1), "paint": _bar})
    boxes += [{"origin": (-8, 0.5, 0), "size": (16, 16, 0), "paint": face, "rotation": [0, 45, 0], "pivot": [0, 0, 0]},
              {"origin": (-8, 0.5, 0), "size": (16, 16, 0), "paint": face, "rotation": [0, -45, 0], "pivot": [0, 0, 0]}]
    return boxes


def write_cage(BP, RP, write_json):
    perms = []
    for sp in SPECIES:
        image, _, _ = blocks.texture(cage_boxes(ant_face(sp)))
        terrain = blocks.extra_texture(RP, f"ant_cage_{sp['key']}", image)
        perms.append({"condition": f"q.block_state('ants:kind') == {sp['id']}",
                      "components": {"minecraft:material_instances": {"*": {"texture": terrain, "render_method": "alpha_test"}}}})
    whole = {"origin": [-8.0, 0.0, -8.0], "size": [16.0, 16.0, 16.0]}
    blocks.add(BP, RP, write_json, CAGE_BLOCK, CAGE["name"], cage_boxes(), collision=whole, selection=whole, sound="metal",
               category="items", permutations=perms, states={"ants:kind": list(range(len(SPECIES) + 1))},
               components={**NO_MINING, "minecraft:loot": EMPTY_LOOT})


def _drops(rows):
    pools = []
    for item, least, most in rows:
        pools.append({"rolls": 1, "entries": [{"type": "item", "name": item, "weight": 1, "functions": [
            {"function": "set_count", "count": {"min": least, "max": most}}]}]})
    return {"pools": pools}


# ================================================================ the mobs: what they do
def _family(name):
    return {"test": "is_family", "subject": "other", "value": name}


def _victims(sees):
    """Who the mansion's people go for: players and colony ants they can SEE (so nobody upstairs comes running
    through the floor)."""
    return {"priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(sees),
            "entity_types": [{"filters": {"any_of": [_family("player"), _family("ant_colony")]}, "max_dist": sees}]}


def _common(row, families, loot):
    return {
        "minecraft:type_family": {"family": families + ["mansion", "monster", "mob"]},
        "minecraft:collision_box": {"width": 0.6, "height": 1.9},
        "minecraft:health": {"value": row["health"], "max": row["health"]},
        "minecraft:attack": {"damage": row["attack"]},
        "minecraft:movement": {"value": row["speed"]},
        "minecraft:follow_range": {"value": row["sees"] + 4},
        "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:movement.basic": {}, "minecraft:jump.static": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "avoid_damage_blocks": True},
        "minecraft:persistent": {}, "minecraft:nameable": {},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
        "minecraft:damage_sensor": {"triggers": [entities.NO_FALL]},
        "minecraft:loot": {"table": loot},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.nearest_attackable_target": _victims(row["sees"]),
        "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.7, "xz_dist": 5, "y_dist": 1},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 8.0, "probability": 0.05},
        "minecraft:behavior.random_look_around": {"priority": 8},
    }


def rich_guy_behavior():
    comps = _common(RICH_GUY, ["rich_guy"], RICH_LOOT)
    comps.update({
        "minecraft:collision_box": {"width": 0.75, "height": 1.95},
        "minecraft:knockback_resistance": {"value": 0.8},
        "minecraft:boss": {"hud_range": 28, "should_darken_sky": False, "name": BOSS},
        "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 30 : 0"},
        # he lifts his cane and brings it down: it hurts halfway through the swing
        "minecraft:behavior.delayed_attack": {"priority": 3, "reach_multiplier": 1.8, "speed_multiplier": 1.0,
                                              "attack_duration": RICH_GUY["swing_takes"], "hit_delay_pct": 0.5,
                                              "track_target": True, "require_complete_path": False},
    })
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": RICH, "spawn_category": "creature", "is_spawnable": False, "is_summonable": True},
        "component_groups": {}, "components": comps, "events": {}}}


def butler_behavior():
    comps = _common(BUTLER, ["butler"], STAFF_LOOT)
    comps.update({
        "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 3 : 0"},
        "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": 1.2, "track_target": True,
                                                "horizontal_reach": 0.9, "cooldown_time": 1.5},
    })
    # the security guard: the same mob in a blue uniform, tougher (script calls the event when it brings one)
    guard = {"minecraft:variant": {"value": 1},
             "minecraft:health": {"value": GUARD["health"], "max": GUARD["health"]},
             "minecraft:attack": {"damage": GUARD["attack"]},
             "minecraft:movement": {"value": GUARD["speed"]},
             "minecraft:follow_range": {"value": GUARD["sees"] + 4},
             "minecraft:behavior.nearest_attackable_target": _victims(GUARD["sees"])}
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": STAFF_MOB, "spawn_category": "creature", "is_spawnable": False, "is_summonable": True},
        "component_groups": {"ants:guard": guard}, "components": comps,
        "events": {"ants:as_guard": {"add": {"component_groups": ["ants:guard"]}}}}}


# ================================================================ the mobs: how they look
# Model space as in bosses_gen.py: 16 pixels = 1 block, y is up, the mob faces -z, its RIGHT side is at -x.
def human_bones(kind):
    """kind "rich_guy": a portly gentleman with a top hat, a monocle, a big moustache and a cane.
    kind "butler": slim, in a tail coat, one arm held out in front (the butler carries a tray on it, the
    security guard a torch; the model has both, and the guard's cap, and shows the ones that fit)."""
    s, cube = Shape(), Shape.cube
    rich = kind == "rich_guy"
    bw, bd = (10, 6) if rich else (8, 4)
    hx = bw / 2 + 2                                    # how far out the arms hang
    s.bone("human", None, (0, 0, 0))
    body = [cube((-bw / 2, 12, -bd / 2), (bw, 12, bd), "suit"),
            cube((-bw / 2, 7, bd / 2 - 1), (bw, 5, 1), "tails")]
    if rich:
        body.append(cube((-4, 13, -bd / 2 - 1), (8, 7, 1), "belly"))
    else:
        body.append(cube((-1.5, 22, -bd / 2 - 1), (3, 1, 1), "bow"))
    s.bone("body", "human", (0, 12, 0), cubes=body)
    s.bone("head", "body", (0, 24, 0), cubes=[cube((-4, 24, -4), (8, 8, 8), "head")])
    if rich:
        s.bone("moustache", "head", (0, 26, -4), cubes=[cube((-3, 25.5, -5), (6, 1, 1), "moustache")])
        s.bone("monocle", "head", (-2, 28, -4), cubes=[cube((-3.5, 27, -5), (3, 3, 1), "monocle")])
        s.bone("hat", "head", (0, 32, 0), cubes=[cube((-5, 32, -5), (10, 1, 10), "brim"),
                                                  cube((-3.5, 33, -3.5), (7, 6, 7), "hat")])
    else:
        s.bone("cap", "head", (0, 32, 0), cubes=[cube((-4.5, 32, -4.5), (9, 2, 9), "cap"),
                                                  cube((-4.5, 32, -6.5), (9, 1, 2), "peak")])
    s.bone("arm_r", "body", (-hx, 22, 0), cubes=[cube((-hx - 2, 12, -2), (4, 12, 4), "arm")])
    if rich:
        s.bone("arm_l", "body", (hx, 22, 0), cubes=[cube((hx - 2, 12, -2), (4, 12, 4), "arm")])
        s.bone("cane", "arm_r", (-hx, 13, -3), cubes=[cube((-hx - 0.5, 1, -3.5), (1, 12, 1), "cane"),
                                                       cube((-hx - 1, 13, -4), (2, 2, 2), "knob")])
    else:
        # the left arm is held out in front. The tray is drawn standing in front of the hanging hand, so
        # that it lies flat on the hand once the arm is lifted.
        s.bone("arm_l", "body", (hx, 22, 0), (-80, 0, 0), cubes=[cube((hx - 2, 12, -2), (4, 12, 4), "arm")])
        s.bone("tray", "arm_l", (hx, 12, -2), cubes=[cube((hx - 3.5, 9, -3), (7, 7, 1), "tray"),
                                                      cube((hx - 1.5, 11, -5), (3, 3, 2), "cloche")])
        s.bone("torch", "arm_l", (hx, 12, 0), cubes=[cube((hx - 1, 7, -1), (2, 5, 2), "torch")])
    lx = 2.5 if rich else 2
    s.bone("leg_r", "human", (-lx, 12, 0), cubes=[cube((-lx - 2, 0, -2), (4, 12, 4), "leg")])
    s.bone("leg_l", "human", (lx, 12, 0), cubes=[cube((lx - 2, 0, -2), (4, 12, 4), "leg")])
    return s.bones


SKIN, GOLD, WHITE_C = hexc("e9b98f"), hexc("f2c230"), hexc("f4f4f0")


def _face(x, y, hair, eyes=hexc("2b2118"), glasses=False):
    """The front of a head (x from the mob's right at -4 to its left at 4, y from 24 to 32)."""
    ax = abs(x)
    if y > 30.5:
        return hair
    if glasses and 28 < y < 30 and ax < 3.6:
        return hexc("101014")
    if 28 < y < 29 and 1 < ax < 3:
        return eyes
    if 29 < y < 30 and 1 < ax < 3.2:
        return shade(hair, -10)                        # eyebrows
    if 26 < y < 28 and ax < 0.6:
        return shade(SKIN, -22)                        # nose
    if 25 < y < 26 and ax < 1.6:
        return hexc("a5584c")                          # mouth
    return shade(SKIN, (speck(x, y, 0, 91) - 0.5) * 8)


def rich_colour(part, face, x, y, z):
    suit, grey = hexc("1b1d2a"), hexc("d9d9d9")
    grain = (speck(abs(x), y, z, 92) - 0.5) * 10
    if part == "head":
        if face == "front":
            return _face(x, y, grey)
        if face == "top" or (face in ("side", "back") and (y > 29 or (face == "back" and y > 27))):
            return shade(grey, grain)
        return shade(SKIN, grain * 0.7 - (14 if face == "bottom" else 0))
    if part == "moustache":
        return shade(WHITE_C, -6 if abs(x) < 0.6 else grain * 0.5)
    if part == "monocle":
        if face == "front":
            return GOLD if (abs(x + 2) > 1 or abs(y - 28.5) > 1) else hexc("c8f0ff", 200)
        return GOLD
    if part == "brim":
        return shade(hexc("121218"), grain * 0.5)
    if part == "hat":
        return shade(GOLD, grain) if 33 <= y < 35 and face not in ("top", "bottom") else shade(hexc("15151c"), grain * 0.5)
    if part == "belly":                                # a golden waistcoat with buttons
        if face == "front" and abs(x) < 0.6 and int(y) % 2 == 0:
            return hexc("5a3d0c")
        return shade(hexc("d9a521"), grain)
    if part in ("suit", "tails"):
        if part == "suit" and face == "front":
            ax = abs(x)
            if y > 20 and ax < (y - 20) * 0.9 + 0.5:
                return shade(hexc("a61d24"), grain) if ax < 0.6 else WHITE_C     # shirt and a red tie
            if abs(ax - ((y - 12) * 0.12 + 1.6)) < 0.5 and y > 14:
                return shade(suit, 22)                 # lapels
            if 3 < x < 4.6 and 19 < y < 20.5:
                return GOLD                            # a golden hanky in the pocket
        return shade(suit, grain + (8 if face == "top" else -10 if face == "bottom" else 0))
    if part == "arm":
        if y < 14.5:
            return shade(WHITE_C, grain * 0.5)         # white gloves
        if 14.5 <= y < 15.5:
            return GOLD                                # golden cuffs
        return shade(suit, grain)
    if part == "leg":
        if y < 2 or face == "bottom":
            return shade(hexc("0b0b0d"), 12 if face == "top" else 0)
        k = hexc("2a2b38")
        return shade(k, 26 if int(round(x * 2 + z * 2)) % 3 == 0 else grain)    # pinstripes
    if part == "cane":
        return shade(hexc("3a2716"), grain)
    if part == "knob":
        return shade(GOLD, grain + (14 if face == "top" else 0))
    return hexc("ff00ff")


def staff_colour(guard):
    suit = hexc("23365f") if guard else hexc("1c1c21")
    shirt = hexc("bcd6f2") if guard else WHITE_C
    hair = hexc("2a2017") if guard else hexc("3a3a40")

    def colour(part, face, x, y, z):
        grain = (speck(abs(x), y, z, 93) - 0.5) * 10
        if part == "head":
            if face == "front":
                return _face(x, y, hair, glasses=guard)
            if face == "top" or (face in ("side", "back") and y > 29):
                return shade(hair, grain)
            return shade(SKIN, grain * 0.7 - (14 if face == "bottom" else 0))
        if part == "bow":
            return hexc("0d0d10")
        if part in ("cap", "peak"):
            if part == "cap" and face == "front" and abs(x) < 1 and y > 32.4:
                return GOLD                            # the badge
            return shade(hexc("1a2848"), grain + (10 if face == "top" else 0))
        if part in ("suit", "tails"):
            if part == "suit" and face == "front":
                ax = abs(x)
                if y > 17 and ax < (y - 17) * 0.45 + 0.6:
                    return hexc("101014") if (guard and ax < 0.6) else shirt       # shirt front (and the guard's tie)
                if guard and -3.6 < x < -2 and 19 < y < 21:
                    return GOLD                        # the guard's badge
                if not guard and ax < 0.6 and y <= 17 and int(y) % 2 == 0:
                    return hexc("8c8c96")              # buttons
            return shade(suit, grain + (8 if face == "top" else -10 if face == "bottom" else 0))
        if part == "arm":
            return shade(WHITE_C if (y < 14.5 and not guard) else SKIN if y < 14 else suit, grain * 0.6)
        if part == "leg":
            if y < 2 or face == "bottom":
                return hexc("0b0b0d")
            return shade(suit, grain - 6)
        if part == "tray":
            edge = min(abs(x - (6 - 3.5)), abs(x - (6 + 3.5)), abs(y - 9), abs(y - 16))
            return shade(hexc("c9ced6"), 16 if edge < 1 else grain)
        if part == "cloche":
            return shade(hexc("eef2f7"), grain)
        if part == "torch":
            return hexc("ffe27a") if y < 8 else hexc("15151a")
        return hexc("ff00ff")
    return colour


MOB_SKIN_WIDTH = 64
BOUNDS = (3, 3)


def make_mob(kind, variant=0):
    """-> (bones with their texture places, skin picture). variant: 0 butler, 1 guard (only for "butler")."""
    bones = human_bones(kind)
    height = model.layout(bones, MOB_SKIN_WIDTH)
    colour = rich_colour if kind == "rich_guy" else staff_colour(variant == 1)
    return bones, bosses_gen.paint(bones, MOB_SKIN_WIDTH, height, colour)


def mob_clients():
    def desc(key, textures, anims, animate):
        return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"ants:{key}", "materials": {"default": "entity_alphatest"}, "textures": textures,
            "geometry": {"default": f"geometry.ants.{key}"}, "animations": anims, "scripts": {"animate": animate},
            "render_controllers": [f"controller.render.ants.{key}"]}}}
    a = "animation.ants.mansion."
    return {
        "rich_guy": desc("rich_guy", {"default": "textures/ants/rich_guy"},
                         {"walk": a + "walk", "look": a + "look", "idle": a + "rich_idle", "swing": a + "rich_swing",
                          "moves": "controller.animation.ants.rich_guy"}, ["look", "moves"]),
        "butler": desc("butler", {"butler": "textures/ants/butler", "guard": "textures/ants/guard"},
                       {"walk": a + "walk", "look": a + "look", "chase": a + "chase"},
                       ["look", {"walk": "q.modified_move_speed"}, {"chase": "q.has_target"}]),
    }


def mob_render_controllers():
    return {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.rich_guy": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                            "textures": ["Texture.default"]},
        "controller.render.ants.butler": {
            "arrays": {"textures": {"Array.skins": ["Texture.butler", "Texture.guard"]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.skins[q.variant]"],
            "part_visibility": [{"*": True}, {"tray": "q.variant == 0"}, {"torch": "q.variant == 1"},
                                {"cap": "q.variant == 1"}]}}}


def mob_animations():
    swing = "math.cos(q.anim_time * 38.17) * 32"        # (the game's own two-legged walk uses the same number)
    takes = RICH_GUY["swing_takes"]
    keys = bosses_gen._keys
    return {"format_version": "1.8.0", "animations": {
        "animation.ants.mansion.walk": {"loop": True, "anim_time_update": "q.modified_distance_moved", "bones": {
            "leg_r": {"rotation": [swing, 0, 0]}, "leg_l": {"rotation": [f"-({swing})", 0, 0]},
            "arm_r": {"rotation": [f"-({swing}) * 0.5", 0, 0]}}},
        "animation.ants.mansion.look": {"loop": True, "bones": {"head": {"rotation": [
            "math.clamp(q.target_x_rotation, -30, 30)", "math.clamp(q.target_y_rotation, -60, 60)", 0]}}},
        # the Rich Guy: his belly goes in and out, and he taps his cane
        "animation.ants.mansion.rich_idle": {"loop": True, "bones": {
            "body": {"scale": ["1 + math.sin(q.life_time * 70) * 0.015", 1, "1 + math.sin(q.life_time * 70) * 0.03"]},
            "arm_l": {"rotation": [0, 0, "-4 + math.sin(q.life_time * 70) * 2"]},
            "cane": {"rotation": ["math.sin(q.life_time * 240) > 0.9 ? -8 : 0", 0, 0]}}},
        # the swing: the cane goes up over his head, then comes down just as it hurts (halfway)
        "animation.ants.mansion.rich_swing": {"loop": True, "animation_length": takes, "bones": {
            "arm_r": {"rotation": keys(takes, {0: [0, 0, 0], 0.38: [-165, 0, 10], 0.5: [-40, 0, 0], 0.7: [-25, 0, 0], 1: [0, 0, 0]})},
            "body": {"rotation": keys(takes, {0: [0, 0, 0], 0.38: [-8, 0, 0], 0.5: [10, 0, 0], 1: [0, 0, 0]})}}},
        # the staff: the free hand goes up when they are after somebody
        "animation.ants.mansion.chase": {"loop": True, "bones": {
            "arm_r": {"rotation": ["-70 + math.sin(q.life_time * 500) * 14", 0, 0]}}},
    }}


def mob_animation_controllers():
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ants.rich_guy": {
        "initial_state": "default", "states": {
            "default": {"animations": ["idle", {"walk": "q.modified_move_speed"}],
                        "transitions": [{"swing": "q.is_delayed_attacking"}], "blend_transition": 0.1},
            "swing": {"animations": ["swing"], "transitions": [{"default": "!q.is_delayed_attacking"}], "blend_transition": 0.1}}}}}


# ================================================================ the top hat on every ant
# (three little boxes on the head; only a PLAYER who put the Top Hat on shows them: the player's ants:hat)
model.EXTRA_PARTS["top_hat"] = "15151c"
model.EXTRA_PARTS["top_hat_band"] = "f2c230"


def extra_bones(sp, bone, cube, d):
    cy = d["h_bottom"] + d["hh"]
    cz = d["h_front"] + d["hd"] / 2
    bone("top_hat", "ant_head", (0, cy, cz), (-6, 0, 0), cubes=[
        cube((-2.5, cy, cz - 2.5), (5, 1, 5), "top_hat"),
        cube((-1.5, cy + 1, cz - 1.5), (3, 1, 3), "top_hat_band"),
        cube((-1.5, cy + 2, cz - 1.5), (3, 2, 3), "top_hat")])


def extend_player(ent):
    ent["description"]["properties"]["ants:hat"] = {"type": "bool", "default": False, "client_sync": True}


def extend_render_controllers(controllers):
    for name, rc in controllers.items():
        if "part_visibility" not in rc or name.endswith("player_arm"):
            continue
        rc["part_visibility"].append({"top_hat": "q.property('ants:hat')" if name.endswith(".player") else False})


# ================================================================ pictures (16 x 16)
def _pic(rows, palette):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return lambda: grid(rows, {k: hexc(v) for k, v in palette.items()})


_GOLDS = {"g": "f2c230", "G": "fff27a", "d": "b8861b", "k": "15151c", "K": "34343f", "w": "f4f4f0", "r": "c9302c",
          "R": "8e1f1c", "b": "6b4a2b", "B": "8a6238", "e": "2fce62", "s": "c9ced6", "S": "eef2f7", "p": "f29ac0",
          "o": "3d2b1b", "y": "ffe27a", "c": "62e4dc", "n": "23365f"}
ICONS = {
    "top_hat": _pic([
        "................",
        "................",
        "....kkkkkkkk....",
        "....kKKkkkkk....",
        "....kKkkkkkk....",
        "....kKkkkkkk....",
        "....kKkkkkkk....",
        "....kkkkkkkk....",
        "....gGgggggd....",
        "....gggggggd....",
        "....kkkkkkkk....",
        ".kkkkkkkkkkkkkk.",
        "kKKKkkkkkkkkkkkk",
        ".kkkkkkkkkkkkkk.",
        "................",
        "................",
    ], _GOLDS),
    "money_rain": _pic([
        "..gg......gg....",
        ".gGgd....gGgd...",
        ".gggd....gggd...",
        "..dd..gg..dd....",
        ".....gGgd.....gg",
        ".....gggd....gGg",
        "......dd.....ggg",
        "..gg..........dd",
        ".gGgd...gg......",
        ".gggd..gGgd.....",
        "..dd...gggd..gg.",
        "........dd..gGgd",
        "....gg......gggd",
        "...gGgd......dd.",
        "...gggd.........",
        "....dd..........",
    ], _GOLDS),
    "golden_cane": _pic([
        "..........ggg...",
        ".........gGGgd..",
        ".........gGggd..",
        "..........gdd...",
        ".........gd.....",
        "........gGd.....",
        "........gd......",
        ".......gGd......",
        ".......gd.......",
        "......gGd.......",
        "......gd........",
        ".....gGd........",
        ".....gd.........",
        "....gGd.........",
        "....kk..........",
        "...kk...........",
    ], _GOLDS),
    "royal_banquet": _pic([
        "................",
        ".......gg.......",
        "......gGGg......",
        "....ssSSSSss....",
        "...sSSSSSSSSs...",
        "..sSSSSSSSSSSs..",
        "..sSSSSSSSSSSs..",
        ".sSSSSSSSSSSSSs.",
        ".ssssssssssssss.",
        "gggggggggggggggg",
        "gGGGGGGGGGGGGGGd",
        ".dgggggggggggd..",
        "..dddddddddddd..",
        "................",
        "................",
        "................",
    ], _GOLDS),
    # the page in the Ant Guide: a tall dark house with golden windows
    "mansion": _pic([
        ".......gg.......",
        "......KKKK......",
        ".....KKKKKK.....",
        "....KKKKKKKK....",
        "...KKKKKKKKKK...",
        "..oooooooooooo..",
        "..oyoyoyoyoyoo..",
        "..oooooooooooo..",
        "..oyoyoyoyoyoo..",
        "..oooooooooooo..",
        "..oyoyoyoyoyoo..",
        "..oooooooooooo..",
        "..oyoyobboyoyo..",
        "..oooooBBooooo..",
        "..sssssBBsssss..",
        "................",
    ], _GOLDS),
    # the Rich Guy's Vault page in the shop: a round safe door
    "vault": _pic([
        "................",
        "..ssssssssssss..",
        ".sSSSSSSSSSSSSs.",
        ".sSssssssssssSs.",
        ".sSsSSSSSSSSsSs.",
        ".sSsSSSggSSSsSs.",
        ".sSsSSgGGgSSsSs.",
        ".sSsSgGddGgSsSs.",
        ".sSsSgGddGgSsSs.",
        ".sSsSSgGGgSSsSs.",
        ".sSsSSSggSSSsSs.",
        ".sSsSSSSSSSSsSs.",
        ".sSssssssssssSs.",
        ".sSSSSSSSSSSSSs.",
        "..ssssssssssss..",
        "................",
    ], _GOLDS),
    # the Golden Ant Shop's own picture: a golden shop sign with a crown
    "golden_shop": _pic([
        "................",
        "...g..g..g..g...",
        "...gg.gg.gg.g...",
        "...gGgGGgGGgg...",
        "...gggggggggg...",
        "................",
        ".dddddddddddddd.",
        ".dGGGGGGGGGGGGd.",
        ".dGggggggggggGd.",
        ".dGgkgkkgkgkgGd.",
        ".dGgkgkgkgkkgGd.",
        ".dGggggggggggGd.",
        ".dGGGGGGGGGGGGd.",
        ".dddddddddddddd.",
        "....dd....dd....",
        "................",
    ], _GOLDS),
}


def coin_picture():
    rows = ["..gggg..", ".gGGGGd.", "gGGggGgd", "gGgGGggd", "gGgGGggd", "gGggggGd", ".gddddd.", "..dddd.."]
    return grid(rows, {"g": hexc("f2c230"), "G": hexc("fff27a"), "d": hexc("b8861b")}).crop((0, 0, 8, 8))


def coin_particle():
    """One gold coin that falls, bounces once or twice and is gone."""
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": COIN, "basic_render_parameters": {
            "material": "particles_alpha", "texture": "textures/ants/particles/coin"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 1},
            "minecraft:emitter_lifetime_once": {"active_time": 0.1},
            "minecraft:emitter_shape_point": {"direction": ["math.random(-0.3, 0.3)", -1, "math.random(-0.3, 0.3)"]},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.6, 2.4)"},
            "minecraft:particle_initial_speed": "math.random(0.5, 2.0)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 0.6},
            "minecraft:particle_motion_collision": {"collision_radius": 0.06, "coefficient_of_restitution": 0.45,
                                                    "collision_drag": 3, "expire_on_contact": False},
            "minecraft:particle_appearance_billboard": {
                "size": [0.11, 0.11], "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_lighting": {}}}}


# ================================================================ names + the table for the script
LANG = [f"entity.{RICH}.name={BOSS}", f"entity.{STAFF_MOB}.name=Butler"]


def vault_rows():
    rows = []
    for row in VAULT:
        assert row["key"].replace("_", "").isalpha() and len(row["text"]) <= 60, row["key"]
        assert row["key"] in ICONS, f"the vault's {row['key']} needs a picture in mansion_gen.ICONS"
        rows.append({**row, "id": f"ants:{row['key']}", "icon": f"textures/ants/items/{row['key']}",
                     **({"category": f"ants_{row['key']}"} if row.get("cooldown") else {})})
    return rows


def table_js():
    walls = [{"wins": w["wins"], "key": w["key"], "name": w["name"], "id": f"ants:nest_wall_{w['key']}"} for w in WALLS]
    assert [w["wins"] for w in walls] == sorted({w["wins"] for w in walls}), "WALLS must go up in wins, each number once"
    assert GOLDEN_SHOP_WINS > walls[-1]["wins"], "the Golden Ant Shop should be the last prize"
    loot = {kind: {"rolls": list(t["rolls"]), "items": [list(i) for i in t["items"]]} for kind, t in LOOT.items()}
    dump = lambda v: json.dumps(v, separators=(",", ":"))  # noqa: E731
    pretty = lambda v: json.dumps(v, indent=2)  # noqa: E731
    return ("// MADE BY tools/make_ants.py from tools/ants/mansion.py - change it there, not here.\n"
            f"export const NAME = {json.dumps(NAME)};\n"
            f"export const BOSS = {json.dumps(BOSS)};\n"
            f"export const RICH = {json.dumps(RICH)}; // the boss\n"
            f"export const STAFF = {json.dumps(STAFF_MOB)}; // butlers and (event ants:as_guard) security guards\n"
            f"export const COIN = {json.dumps(COIN)}; // the Money Rain's particle\n"
            f"export const CAGE = {json.dumps(CAGE_BLOCK)}; // the Ant Cage (state ants:kind: 0 = open, 1 to {len(SPECIES)} = that ant of species.js)\n"
            f"export const LOOSE = {json.dumps(LOOSE)}; // the loose brick of the prison cell\n"
            f"export const SPOTS = {json.dumps({'cell': CELL, 'edge': EDGE, 'chance': CHANCE})};\n"
            f"export const MOBS = {pretty({'rich_guy': RICH_GUY, 'butler': BUTLER, 'guard': GUARD})};\n"
            f"export const WALLS = {pretty(walls)}; // the nest's walls by wins\n"
            f"export const PLAIN_WALL = {json.dumps(PLAIN_WALL)};\n"
            f"export const GOLDEN = {json.dumps({'wins': GOLDEN_SHOP_WINS, 'name': GOLDEN_SHOP_NAME, 'discount': DISCOUNT, 'vault': VAULT_NAME})};\n"
            f"export const VAULT = {pretty(vault_rows())};\n"
            f"export const LOOT = {dump(loot)};\n"
            "// The building. first / late / wet are lists of boxes, seven numbers each: block (a place in palette),\n"
            "// then x, y, z of one corner and x, y, z of the other. first = walls and floors, late = things that\n"
            "// hang or stand on them, wet = water.\n"
            f"export const PLAN = {dump(plan_table())};\n")


def write(BP, RP, write_json, write_text):
    earn, firsts = shop.EARN, shop.FIRSTS
    assert "mansion_won" in earn and earn["mansion_won"].get("first") == "mansion" and "mansion" in firsts, \
        "shop.py needs the EARN row mansion_won (first: mansion) and the FIRSTS row mansion"
    assert "ant_rescued" in earn and earn["ant_rescued"].get("first") == "rescue" and "rescue" in firsts, \
        "shop.py needs the EARN row ant_rescued (first: rescue) and the FIRSTS row rescue"
    # ---- the prize walls
    (RP / "textures/ants/blocks").mkdir(parents=True, exist_ok=True)
    for row in WALLS:
        short = f"nest_wall_{row['key']}"
        blocks.extra_texture(RP, short, wall_picture(row))
        write_json(BP / f"blocks/{short}.json", wall_block(row))
        blocks._sounds[f"ants:{short}"] = {"sound": "stone"}
        blocks._names.append(f"tile.ants:{short}.name={row['name']}")
    write_json(BP / WALL_LOOT, {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": WALL_DROPS, "weight": 1}]}]})
    # ---- the prison's loose brick and the ant cage
    blocks.extra_texture(RP, "loose_brick", loose_picture())
    write_json(BP / "blocks/loose_brick.json", loose_block())
    blocks._sounds[LOOSE] = {"sound": "stone"}
    blocks._names.append(f"tile.{LOOSE}.name={LOOSE_BRICK['name']}")
    write_cage(BP, RP, write_json)
    # ---- the mobs
    write_json(BP / "entities/rich_guy.json", rich_guy_behavior())
    write_json(BP / "entities/butler.json", butler_behavior())
    write_json(BP / RICH_LOOT, _drops(RICH_GUY_DROPS))
    write_json(BP / STAFF_LOOT, _drops(STAFF_DROPS))
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    for key, variants in (("rich_guy", ["rich_guy"]), ("butler", ["butler", "guard"])):
        for n, name in enumerate(variants):
            bones, skin = make_mob(key, n)
            skin.save(RP / f"textures/ants/{name}.png")
        write_json(RP / f"models/entity/{key}.geo.json", bosses_gen.geometry(key, bones, skin.width, skin.height, BOUNDS))
        write_json(RP / f"entity/{key}.entity.json", mob_clients()[key])
    write_json(RP / "animations/ants_mansion.animation.json", mob_animations())
    write_json(RP / "animation_controllers/ants_mansion.animation_controllers.json", mob_animation_controllers())
    write_json(RP / "render_controllers/ants_mansion.render_controllers.json", mob_render_controllers())
    # ---- the vault's things
    for row in vault_rows():
        extra = {"minecraft:max_stack_size": row["stack"]}
        if row["key"] == "golden_cane":
            extra["minecraft:hand_equipped"] = True
        write_json(BP / f"items/{row['key']}.json", entities.item(
            row["id"], row["name"], f"ants_{row['key']}", cooldown=(row["category"], row["cooldown"]) if row.get("cooldown") else None,
            category="equipment", extra=extra))
    (RP / "textures/ants/particles").mkdir(parents=True, exist_ok=True)
    coin_picture().save(RP / "textures/ants/particles/coin.png")
    write_json(RP / "particles/ants_coin.particle.json", coin_particle())
    write_text(BP / "scripts/mansion_table.js", table_js())


# ================================================================ pictures to look at (no game needed)
_COLOURS = {"solid": (70, 52, 38), "low": (176, 138, 84), "stairs": (224, 172, 60), "pass": (200, 80, 80)}


def floor_picture(p, ok, k, scale=12):
    """One floor from above: walls dark, furniture light brown, stairs yellow, carpets red, where you can walk pale green."""
    img = Image.new("RGB", (SX * scale, SZ * scale), (235, 235, 228))
    d = ImageDraw.Draw(img)
    for x in range(SX):
        for z in range(SZ):
            col = None
            for y in (k * FH + 3, k * FH + 2, k * FH + 1):
                kind = p.kind(x, y, z)
                if kind != "air":
                    col = _COLOURS[kind]
                    name = p.get(x, y, z)
                    if "window" in name:
                        col = (120, 190, 230)
                    elif name == "water":
                        col = (70, 120, 230)
                    elif name in ("gold", "emerald", "diamond"):
                        col = {"gold": (250, 210, 50), "emerald": (40, 200, 90), "diamond": (90, 230, 220)}[name]
                    break
            if col is None and (x, k * FH + 1, z) in ok:
                col = (206, 232, 196)
            if col:
                d.rectangle([x * scale, z * scale, (x + 1) * scale - 1, (z + 1) * scale - 1], fill=col)
    for x, y, z, kind in p.staff:
        if y == k * FH + 1:
            d.ellipse([x * scale + 2, z * scale + 2, (x + 1) * scale - 3, (z + 1) * scale - 3], fill=(30, 30, 160) if kind == "guard" else (20, 20, 20))
    if k == FLOORS - 1:
        x, _, z = BOSS_POST
        d.ellipse([x * scale, z * scale, (x + 1) * scale - 1, (z + 1) * scale - 1], fill=(160, 20, 160))
    for x, y, z, _ in p.chests:
        if y // FH == k:
            d.rectangle([x * scale + 3, z * scale + 3, (x + 1) * scale - 4, (z + 1) * scale - 4], fill=(240, 120, 20))
    for x, y, z, _ in p.cages:                           # cages: a barred square
        if y > 0 and y // FH == k:
            d.rectangle([x * scale, z * scale, (x + 1) * scale - 1, (z + 1) * scale - 1], fill=(40, 40, 46), outline=(250, 250, 250))
    return img


def cellar_picture(p, scale=12):
    """The prison cell from above (its walls dark, the loose brick red, cages orange, the stairs yellow)."""
    img = Image.new("RGB", (SX * scale, SZ * scale), (120, 96, 70))
    d = ImageDraw.Draw(img)
    for x in range(SX):
        for z in range(SZ):
            name = p.get(x, CELL_Y, z)
            if name is None:
                continue
            col = {"air": (206, 232, 196), "loose": (220, 60, 50), "floor_lamp": (250, 220, 90)}.get(name, _COLOURS.get(BLOCKS[name][2], (70, 52, 38)))
            if name.startswith("cage_"):
                col = (240, 120, 20)
            d.rectangle([x * scale, z * scale, (x + 1) * scale - 1, (z + 1) * scale - 1], fill=col)
    return img


def side_picture(p, z, scale=12):
    """A cut through the house from west to east at row z."""
    img = Image.new("RGB", (SX * scale, SY * scale), (200, 222, 240))
    d = ImageDraw.Draw(img)
    for x in range(SX):
        for y in range(SY):
            kind = p.kind(x, y, z)
            if kind != "air":
                d.rectangle([x * scale, (SY - 1 - y) * scale, (x + 1) * scale - 1, (SY - y) * scale - 1], fill=_COLOURS[kind])
    return img


def preview(out_dir):
    """Writes mansion_floor_<n>.png, mansion_side.png, rich_guy.png, butler.png, guard.png, mansion_items.png. -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    p, ok = plan()
    files = []
    for k in range(FLOORS):
        f = out_dir / f"mansion_floor_{k + 1}.png"
        floor_picture(p, ok, k).save(f)
        files.append(f)
    f = out_dir / "mansion_side.png"
    side_picture(p, HALL[0]).save(f)
    files.append(f)
    f = out_dir / "mansion_cellar.png"
    cellar_picture(p).save(f)
    files.append(f)
    for key, variant, name in (("rich_guy", 0, "rich_guy"), ("butler", 0, "butler"), ("butler", 1, "guard")):
        bones, skin = make_mob(key, variant)
        hide = {"butler": ("torch", "cap"), "guard": ("tray", "bow")}.get(name, ())
        shown = [b for b in bones if b["name"] not in hide and b["parent"] not in hide]
        views = ["three_quarter", "front", "side", "back_quarter"]
        w, h = 300, 420
        sheet = Image.new("RGBA", (w * (len(views) + 1), h), (255, 255, 255, 255))
        for n, view in enumerate(views):
            sheet.paste(bosses_gen.render(shown, skin, view, (w, h), 9.0, ground=0.9), (n * w, 0))
        pose = {"arm_r": (-165, 0, 10)} if key == "rich_guy" else {"arm_r": (-70, 0, 0), "leg_r": (30, 0, 0), "leg_l": (-30, 0, 0)}
        sheet.paste(bosses_gen.render(shown, skin, "three_quarter", (w, h), 9.0, pose, ground=0.9), (len(views) * w, 0))
        f = out_dir / f"{name}.png"
        sheet.save(f)
        files.append(f)
    names = list(ICONS)
    sheet = Image.new("RGBA", (len(names) * 72 + len(WALLS) * 72, 72), (120, 120, 120, 255))
    for n, name in enumerate(names):
        pic = ICONS[name]().resize((64, 64), Image.NEAREST)
        sheet.paste(pic, (n * 72 + 4, 4), pic)
    for n, row in enumerate(WALLS):
        sheet.paste(wall_picture(row).resize((64, 64), Image.NEAREST), ((len(names) + n) * 72 + 4, 4))
    f = out_dir / "mansion_items.png"
    sheet.save(f)
    files.append(f)
    return files
