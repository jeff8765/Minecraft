"""Fast-food restaurants: THE table (what the building looks like, what is on the trays, how rare it is).

This file is the BURGER BAR. There are more kinds of restaurant: the KINDS table at the very bottom has one
row for each (the second is Billy Bob's Normal-Sized Shrimp, whose own table is shrimp.py).

Change things here, run `python tools/make_ants.py`, deploy. The generator (restaurants_gen.py) turns
this into the blocks, the cook, the world-generation files and scripts/restaurants_table.js;
scripts/restaurants.js runs the game side (taking food, the cook, the soda machine). The numbers for
sneaking and refilling are in the R block at the top of that script.

How a restaurant gets into the world: in NEW land the game plants one tiny "restaurant spot" block
(ants:restaurant_seed) on the ground in a few chosen chunks. When a player comes near, the script looks
at the ground round it and, if it is flat and dry, builds the restaurant there (script, PLAN below).

Upstairs is the staff room with beds for the workers: the cook sleeps in one at night (NIGHT_BED), and
bedbugs crawl out of them (scripts/bedbugs.js).
"""

NAME = "Burger Bar"          # what the messages call it (a made-up, plain name: no real restaurant)

# ---------------------------------------------------------------- how rare
# The Overworld is cut into squares of CELL x CELL chunks and each square gets ONE chunk where a
# restaurant may stand (if the land there is in one of the BIOMES, flat and dry). Bigger = rarer.
# 12 chunks = 192 blocks, so at the very most one restaurant every 192 blocks. In the test world about
# one chosen chunk in seven really got one (the others were sea, hills or thick forest): roughly one
# restaurant in every 500 x 500 blocks of new land, about as rare as a village.
CELL = 12
EDGE = 2                     # the chosen chunk is never in the outer EDGE chunks of its square
#                              (so two restaurants are always at least 2 x EDGE chunks apart)
TRIES = 4                    # restaurant spots planted in the chosen chunk (only one of them becomes a restaurant)
BIOMES = ["plains", "savanna", "desert", "meadow", "forest", "birch", "taiga", "flower_forest", "cherry_grove", "mesa", "ice_plains"]
# the ground a restaurant spot may be planted on
SEED_ON = ["minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:podzol", "minecraft:sand",
           "minecraft:red_sand", "minecraft:snow_layer", "minecraft:snow"]

# ---------------------------------------------------------------- the trays
# meal = a key from meals.py; take = how many you get from a full tray (from, to); letter = its mark in PLAN
TRAYS = [
    dict(meal="hamburger", letter="h", take=(1, 1)),
    dict(meal="french_fries", letter="f", take=(1, 2)),
    dict(meal="hot_dog", letter="d", take=(1, 1)),
    dict(meal="pizza_slice", letter="p", take=(1, 1)),
    dict(meal="salad", letter="s", take=(1, 1)),
    dict(meal="chicken_nuggets", letter="n", take=(1, 2)),
]

# ---------------------------------------------------------------- the building
# One letter = one block. Layers go from the floor up; in each layer the rows go from the BACK wall
# (first row) to the FRONT wall with the door (last row), and each row reads from left to right.
#   "." = air (anything there is cleared)      " " = left as it is
LEGEND = {
    "#": "minecraft:white_concrete",        # walls
    "T": "minecraft:cyan_concrete",         # the bottom of the walls and the roof (teal: easy to spot)
    "G": "minecraft:glass",                 # windows
    "B": "minecraft:stone_bricks",          # under the walls
    "k": "minecraft:smooth_stone",          # kitchen floor
    "w": "minecraft:white_concrete",        # the dining room floor is black and white squares
    "b": "minecraft:black_concrete",
    "C": "minecraft:smooth_stone",          # the counter and the shelf at the back
    "t": ("minecraft:smooth_stone_slab", {"minecraft:vertical_half": "top"}),   # a table (an ant can hide under it)
    "L": "minecraft:sea_lantern",           # lights in the ceiling (so nothing nasty moves in at night)
    "m": "minecraft:orange_carpet",         # the door mat
    "u": "minecraft:cauldron",              # the mop bucket
    "c": "minecraft:barrel",                # a crate
    "X": "ants:kitchen_grill",              # the grill: the cook belongs to it (and comes back to it)
    "S": "ants:soda_machine",
    "@": "minecraft:air",                   # where the cook stands
    # the staff room upstairs
    "|": "minecraft:ladder",                # up from the kitchen (on the back wall)
    "P": "minecraft:spruce_planks",         # the bedroom floor
    "H": ("minecraft:bed", {"head_piece_bit": True}),    # a bed: the pillow end...
    "F": ("minecraft:bed", {"head_piece_bit": False}),   # ...and the foot end (always the next row toward the door)
    "r": "minecraft:light_blue_carpet",     # a rug
    # the big burger on the roof
    "1": "minecraft:yellow_terracotta",     # bun
    "2": "minecraft:brown_concrete",        # patty
    "3": "minecraft:yellow_concrete",       # cheese
    "4": "minecraft:lime_concrete",         # lettuce
}
PLAN = [
    [   # the floor (level with the ground)
        "BBBBBBBBB",
        "BkkkkkkkB",
        "BkkkkkkkB",
        "BkkkkkkkB",
        "BwbwbwbwB",
        "BbwbwbwbB",
        "BwbwbwbwB",
        "BBBBkBBBB",
    ],
    [   # standing height: the ant hole in the back wall, the kitchen, the counter, tables, the door
        "T.TTTTTTT",
        "T.CC|uXcT",
        "T....@..T",
        "T.CCCCCCT",
        "T.......T",
        "TS.t..t.T",
        "T...m...T",
        "TTTT.TTTT",
    ],
    [   # on top of the counter: the trays
        "#########",
        "#.h.|...#",
        "#.......#",
        "#.sfd.pn#",
        "G.......G",
        "G.....f.G",
        "#.......#",
        "#GG#.#GG#",
    ],
    [
        "#########",
        "#...|...#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#########",
    ],
    [   # the kitchen and dining room ceiling = the staff room floor (the ladder comes up through a hole)
        "TTTTTTTTT",
        "TPPP|PPPT",
        "TPLPPPLPT",
        "TPPPPPPPT",
        "TPPPPPPPT",
        "TPLPPPLPT",
        "TPPPPPPPT",
        "TTTTTTTTT",
    ],
    [   # the staff room: two beds for the workers, lockers and a rug
        "#########",
        "#.H...H.#",
        "#.F...F.#",
        "#..rrr..#",
        "#..rrr..#",
        "#c.....c#",
        "#.......#",
        "#########",
    ],
    [
        "#########",
        "#.......#",
        "#.......#",
        "G.......G",
        "G.......G",
        "#.......#",
        "#.......#",
        "#GG###GG#",
    ],
    [
        "#########",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#########",
    ],
    [   # the roof
        "TTTTTTTTT",
        "TTTTTTTTT",
        "TTTTTTTTT",
        "TTTTTTTTT",
        "TTTTTTTTT",
        "TTTTTTTTT",
        "TTTTTTTTT",
        "TTTTTTTTT",
    ],
] + [   # the sign: a pole...
    ["         ", "         ", "         ", "         ", "    #    ", "         ", "         ", "         "],
] * 2 + [   # ...with a giant burger on top
    ["         ", "         ", "         ", "   %%%   ".replace("%", ch), "   %%%   ".replace("%", ch), "   %%%   ".replace("%", ch),
     "         ", "         "] for ch in "12341"
] + [
    ["         ", "         ", "         ", "         ", "    1    ", "         ", "         ", "         "],
]
DOOR = (4, 1, 7)             # x (left to right), layer, row of the doorway's lower half
HOLE = (1, 1, 0)             # the ant hole in the back wall
# blocks that point one way, and which way that is in the plan: "front" = toward the door, "back" = toward the
# back wall. (The script turns them with the building.) A bed points the way its pillow end is.
TURNED = {"H": "back", "F": "back", "|": "front"}

# ---------------------------------------------------------------- bedtime
# At night the cook goes up to the first bed in the plan (the one nearest the top left) and sleeps; the
# trays are left unguarded. The times and how close you may tiptoe are in the R block of scripts/restaurants.js.
NIGHT_BED = 0                # which bed (0 = the first "H" in the plan, reading layer by layer, row by row)

# ---------------------------------------------------------------- every kind of restaurant
# One row per KIND of restaurant. The first row is the Burger Bar: everything above this line. The second is
# Billy Bob's Normal-Sized Shrimp (shrimp.py has its own table: its meals, trays, shack and where it turns up).
# To add another kind: write its table like shrimp.py and put its row here.
#   key        short name used in the files and commands (/scriptevent ants:restaurant here <key>)
#   name       what the messages call it;  short = a shorter name for the short messages
#   cook_name  the name floating over its cook (None = no name)
#   art        the generator module that draws its trays, grill, spot and cook (None = restaurants_gen.py itself)
#   seed/grill the block the game plants for it, and the block its cook belongs to
#   salt       mixes up which chunk of a square is chosen, so two kinds do not pick the same one
#   meals      foods this kind brings with it (the Burger Bar's meals are the picnic meals in meals.py)
#   porch      rows at the front of the plan that are outdoors;  prop = what holds the floor up over a dip
#   signs      what its signs say;  first = a first-time prize (shop.py FIRSTS) for the first thing pinched there
from . import shrimp  # noqa: E402

KINDS = [
    dict(key="burger", name=NAME, short=NAME, cook_name=None, art=None,
         seed="ants:restaurant_seed", seed_name="Restaurant Spot", grill="ants:kitchen_grill", grill_name="Kitchen Grill",
         cell=CELL, edge=EDGE, tries=TRIES, salt=(0, 0), biomes=BIOMES, seed_on=SEED_ON,
         meals=[], trays=TRAYS, legend=LEGEND, plan=PLAN, door=DOOR, hole=HOLE, porch=0, prop="minecraft:stone_bricks",
         turned=TURNED, signs=[], night_bed=NIGHT_BED, first=None),
    shrimp.KIND,
]
