"""Upgrades of the other buildings (Shack Desk -> Building Upgrades; 2026-12-12, the young designer: "more upgrades to
different things... cool upgrades for the other buildings too"): the parts they build. Loaded at the very end of
shack.py: it adds its parts to shack.PARTS / LOOSE and the places the script needs to SPOTS_B (-> buildings_table.js).
Prices, words and numbers: tools/ocean/buildings_gen.py. The game: scripts/buildings.js.

Coordinates are the shack's own (see shack.py): x across, y up from the deck (you stand at y 1), z out to sea.

THE CABIN (13 x 11, walls y 1..3; its old roof is a solid wedge y 4..11 over x -7..7, z 2..14)
    cabin_upstairs     a second storey: the old roof goes, the floor is y 4 (the old ceiling), walls y 5..7, the roof
                       one storey up (y 8..15). Stairs along the dock-side wall (z 12, x 4 -> 1, going up toward -x,
                       solid planks under them), a railed hole in the floor above them, four beds, a bookshelf, a rug,
                       and a door out onto a balcony over the deck (x -3..3, z 14..15) with posts down to the deck.
                       The ground floor keeps every bit of furniture, both doors and the side door at (6, 8).
    cabin_trophies     the land-side wall inside (z 3, seen from z 4): its windows become a dark board, four signs at
                       y 3 and four mounted trophies (the script's ocean:trophy_fish mobs) at y 2.
    cabin_stove        a cosy stove at (-5, 1, 12) (the corner by the chests) with bricks above it...
    cabin_chimney_low  ...going on up through the old roof to a campfire on top (no Upstairs Bedroom), or
    cabin_chimney_up   ...through the Upstairs Bedroom and its roof (built after cabin_upstairs).
THE LIGHTHOUSE (tower x -15..-11, z 6..10; lamp room y 14..15, its floor y 13; roof y 16..18)
    lh_lamp_1..3       Brighter Lamp: two more lamps inside and lanterns on the roof's corners; a glowing band of sea
                       lanterns round the lamp room's floor; the whole top glowing.
    lh_telescope       a telescope in the lamp room (corner -12, 14, 9) and a sign about it by the door.
    lh_horn            the Fog Horn on the platform by the door (-10, 1, 10), clear of the door and the way across.
THE FISH RESTAURANT (x 10..22, z 15..27; kitchen along x 22, the cook at x 21)
    rs_tables_1, _2    More Tables: two tables at z 25, then two by the kitchen at x 20 (four chairs each level).
    rs_music           a jukebox and a note block in the corner (19..20, 1, 26), a lantern on top.
    rs_icecream        the Ice Cream Cart just inside the way in (12, 1, 16).
Each part is built once, when bought, and again when the building under it is built again (scripts/buildings.js).
"""
from . import shack
from .shack import (AIR, PLANKS, LOG, FENCE, ROOF_SLAB, GLASS, stairs, stand, bed, log, slab, lantern, sign, door,
                    gable, LH_X0, LH_X1, LH_Z0, LH_Z1, LH_X, LH_Z, SEAT, TABLE)

STEP = "minecraft:spruce_stairs"
BRICKS = "minecraft:brick_block"
LIGHT = "minecraft:sea_lantern"
BACK = {"+x": "-x", "-x": "+x", "+z": "-z", "-z": "+z"}

# ------------------------------------------------------------------------------------------ the cabin
CABIN_UPSTAIRS = [
    (AIR, -7, 4, 2, 7, 16, 14),                                     # the old roof goes
    (PLANKS, -6, 4, 3, 6, 4, 13),                                   # the new floor (where the old ceiling was)...
    (AIR, 2, 4, 12, 4, 4, 12),                                      # ...with a hole over the stairs
    # a log beam round the floor line, eaves over the ground floor's walls (not where the balcony is)
    (log(LOG, "x"), -6, 4, 3, 6, 4, 3), (log(LOG, "x"), -6, 4, 13, 6, 4, 13),
    (log(LOG, "z"), -6, 4, 4, -6, 4, 12), (log(LOG, "z"), 6, 4, 4, 6, 4, 12),
    (slab(ROOF_SLAB, top=True), -7, 4, 2, 7, 4, 2),
    (slab(ROOF_SLAB, top=True), -7, 4, 3, -7, 4, 14), (slab(ROOF_SLAB, top=True), 7, 4, 3, 7, 4, 14),
    (slab(ROOF_SLAB, top=True), -6, 4, 14, -4, 4, 14), (slab(ROOF_SLAB, top=True), 4, 4, 14, 6, 4, 14),
    # the walls, log corners, windows all round
    (PLANKS, -6, 5, 3, 6, 7, 3), (PLANKS, -6, 5, 13, 6, 7, 13), (PLANKS, -6, 5, 4, -6, 7, 12), (PLANKS, 6, 5, 4, 6, 7, 12),
    (LOG, -6, 5, 3, -6, 7, 3), (LOG, 6, 5, 3, 6, 7, 3), (LOG, -6, 5, 13, -6, 7, 13), (LOG, 6, 5, 13, 6, 7, 13),
    (GLASS, -6, 6, 5, -6, 6, 6), (GLASS, -6, 6, 9, -6, 6, 10), (GLASS, 6, 6, 5, 6, 6, 6), (GLASS, 6, 6, 9, 6, 6, 10),
    (GLASS, -4, 6, 3, -2, 6, 3), (GLASS, 2, 6, 3, 4, 6, 3), (GLASS, -4, 6, 13, -2, 6, 13), (GLASS, 2, 6, 13, 4, 6, 13),
    # the roof, one storey up
    *gable(-7, 7, 2, 14, 8),
    # the stairs: from beside the bed (x 4) up toward the dock door's side (x 1); solid underneath
    (stairs(STEP, "-x"), 4, 1, 12, 4, 1, 12), (stairs(STEP, "-x"), 3, 2, 12, 3, 2, 12),
    (stairs(STEP, "-x"), 2, 3, 12, 2, 3, 12), (stairs(STEP, "-x"), 1, 4, 12, 1, 4, 12),
    (PLANKS, 3, 1, 12, 3, 1, 12), (PLANKS, 2, 1, 12, 2, 2, 12), (PLANKS, 1, 1, 12, 1, 3, 12),
    # upstairs: a railing round the hole, four beds, a bookshelf, a rug, two lanterns
    (FENCE, 2, 5, 11, 4, 5, 11), (FENCE, 5, 5, 12, 5, 5, 12),
    (bed("-x"), -4, 5, 5, -4, 5, 5), (bed("-x"), -4, 5, 7, -4, 5, 7),
    (bed("+x"), 4, 5, 5, 4, 5, 5), (bed("+x"), 4, 5, 7, 4, 5, 7),
    ("minecraft:bookshelf", -5, 5, 9, -5, 5, 10),
    ("minecraft:light_blue_carpet", -2, 5, 5, 2, 5, 9), ("minecraft:white_carpet", -1, 5, 6, 1, 5, 8),
    (lantern(True), 0, 7, 6, 0, 7, 6), (lantern(True), 0, 7, 10, 0, 7, 10),
    # the balcony: a door out, a floor over the deck, a railing, posts down to the deck, lanterns on the corners
    (AIR, 0, 5, 13, 0, 6, 13), (door("+z"), 0, 5, 13, 0, 5, 13),
    (PLANKS, -3, 4, 14, 3, 4, 15),
    (FENCE, -3, 5, 15, 3, 5, 15), (FENCE, -3, 5, 14, -3, 5, 14), (FENCE, 3, 5, 14, 3, 5, 14),
    (FENCE, -3, 1, 15, -3, 3, 15), (FENCE, 3, 1, 15, 3, 3, 15),
    (lantern(), -3, 6, 15, -3, 6, 15), (lantern(), 3, 6, 15, 3, 6, 15),
]

# The Trophy Wall: four trophies, each a mounted creature (at "fish") under a sign (at "sign")
TROPHY_SLOTS = [
    {"key": "rarest", "title": "Rarest Catch", "fish": [-4, 2, 4], "sign": [-4, 3, 4]},
    {"key": "biggest", "title": "Biggest Catch", "fish": [-2, 2, 4], "sign": [-2, 3, 4]},
    {"key": "tiniest", "title": "Tiniest Catch", "fish": [2, 2, 4], "sign": [2, 3, 4]},
    {"key": "newest", "title": "Newest Rare One", "fish": [4, 2, 4], "sign": [4, 3, 4]},
]
BOARD = "minecraft:dark_oak_planks"
CABIN_TROPHIES = [
    (BOARD, -5, 2, 3, -1, 3, 3), (BOARD, 1, 2, 3, 5, 3, 3),         # the windows become a dark board
    (sign("+z", "~ Trophy ~\n~ Wall ~"), 0, 3, 4, 0, 3, 4),
    *[(sign("+z", t["title"]), *t["sign"], *t["sign"]) for t in TROPHY_SLOTS],
]

STOVE = (-5, 1, 12)
CABIN_STOVE = [(stand("ocean:cosy_stove", "+x"), *STOVE, *STOVE), (BRICKS, -5, 2, 12, -5, 3, 12)]
# up through the old roof (its top at x -5 is y 6), a campfire on top that smokes
CABIN_CHIMNEY_LOW = [(BRICKS, -5, 4, 12, -5, 6, 12), ("minecraft:campfire", -5, 7, 12, -5, 7, 12)]
# up through the Upstairs Bedroom and its roof (its top at x -5 is y 10)
CABIN_CHIMNEY_UP = [(BRICKS, -5, 4, 12, -5, 10, 12), ("minecraft:campfire", -5, 11, 12, -5, 11, 12)]

# ------------------------------------------------------------------------------------------ the Lighthouse
LH_LAMP_1 = [
    (LIGHT, LH_X1 - 1, 15, LH_Z - 1, LH_X1 - 1, 15, LH_Z - 1), (LIGHT, LH_X1 - 1, 15, LH_Z + 1, LH_X1 - 1, 15, LH_Z + 1),
    *[(lantern(), x, 17, z, x, 17, z) for x in (LH_X0, LH_X1) for z in (LH_Z0, LH_Z1)],
]
LH_LAMP_2 = [   # the edge of the lamp room's floor: a glowing band round the tower
    (LIGHT, LH_X0, 13, LH_Z0, LH_X1, 13, LH_Z0), (LIGHT, LH_X0, 13, LH_Z1, LH_X1, 13, LH_Z1),
    (LIGHT, LH_X0, 13, LH_Z0 + 1, LH_X0, 13, LH_Z1 - 1), (LIGHT, LH_X1, 13, LH_Z0 + 1, LH_X1, 13, LH_Z1 - 1),
]
LH_LAMP_3 = [   # the top glows: the roof's crown and its tip
    (LIGHT, LH_X0 + 1, 17, LH_Z0 + 1, LH_X1 - 1, 17, LH_Z1 - 1), ("minecraft:glowstone", LH_X, 18, LH_Z, LH_X, 18, LH_Z),
]
TELESCOPE = (LH_X1 - 1, 14, LH_Z + 1)
LH_TELESCOPE = [(stand("ocean:telescope", "+z"), *TELESCOPE, *TELESCOPE),
                (sign("+x", "Telescope\nat the top!"), LH_X1 + 1, 2, LH_Z0, LH_X1 + 1, 2, LH_Z0)]
HORN = (LH_X1 + 1, 1, LH_Z1)
LH_HORN = [(stand("ocean:fog_horn", "+x"), *HORN, *HORN),
           (sign("+x", "FOG HORN\nTap it to call\na shoal!"), LH_X1 + 1, 2, LH_Z1, LH_X1 + 1, 2, LH_Z1)]

# ------------------------------------------------------------------------------------------ the Fish Restaurant
# (x, z, the way the customer looks) - like shack.SEATS; each level's chairs and tables
MORE_SEATS = [
    [(12, 25, "+x"), (14, 25, "-x"), (16, 25, "+x"), (18, 25, "-x")],
    [(20, 18, "+z"), (20, 20, "-z"), (20, 22, "+z"), (20, 24, "-z")],
]
MORE_TABLES = [[(13, 25), (17, 25)], [(20, 19), (20, 23)]]


def _tables(level):
    return [*[(slab(TABLE, top=True), x, 1, z, x, 1, z) for x, z in MORE_TABLES[level]],
            *[(stairs(SEAT, BACK[look]), x, 1, z, x, 1, z) for x, z, look in MORE_SEATS[level]]]


RS_TABLES_1 = _tables(0) + [(lantern(True), 15, 3, 25, 15, 3, 25)]
RS_TABLES_2 = _tables(1)
JUKEBOX = (20, 1, 26)
RS_MUSIC = [("minecraft:jukebox", *JUKEBOX, *JUKEBOX), ("minecraft:noteblock", 19, 1, 26, 19, 1, 26),
            (lantern(), 20, 2, 26, 20, 2, 26)]
CART = (12, 1, 16)
RS_ICECREAM = [(stand("ocean:ice_cream_cart", "-x"), *CART, *CART)]

# ------------------------------------------------------------------------------------------ into the shack's plan
PARTS = {
    "cabin_upstairs": CABIN_UPSTAIRS, "cabin_trophies": CABIN_TROPHIES, "cabin_stove": CABIN_STOVE,
    "cabin_chimney_low": CABIN_CHIMNEY_LOW, "cabin_chimney_up": CABIN_CHIMNEY_UP,
    "lh_lamp_1": LH_LAMP_1, "lh_lamp_2": LH_LAMP_2, "lh_lamp_3": LH_LAMP_3, "lh_telescope": LH_TELESCOPE, "lh_horn": LH_HORN,
    "rs_tables_1": RS_TABLES_1, "rs_tables_2": RS_TABLES_2, "rs_music": RS_MUSIC, "rs_icecream": RS_ICECREAM,
}
for _name, _boxes in PARTS.items():
    shack.PARTS[_name] = _boxes
    if _name.startswith("rs_"):
        shack.LOOSE.add(_name)          # (the restaurant's own deck is not over OPEN_SEA)
# the two chimneys never stand together: the low one is not part of the finished building with the bedroom upstairs
shack.SPARE = getattr(shack, "SPARE", set()) | {"cabin_chimney_low"}

# Places the script needs (plan squares; "lamp" and "look" are points)
SPOTS_B = {
    "upstairs": [-6, 6, 4, 7, 3, 13],               # x0, x1, y0, y1, z0, z1: sleeping in here counts as upstairs
    "stove": list(STOVE), "telescope": list(TELESCOPE), "horn": list(HORN), "cart": list(CART), "jukebox": list(JUKEBOX),
    "lamp": [LH_X + 0.5, 14.5, LH_Z + 0.5],          # the middle of the lamp room
    "look": [0, -1, 34],                             # the sea just past the dock's end (what is biting "here")
    "shoal": [-4, 2, 35, 41, -2],                    # x0, x1, z0, z1, y: where a shoal called by the Fog Horn turns up
    "trophies": TROPHY_SLOTS,
    "seats": [[list(s) for s in level] for level in MORE_SEATS],
}
