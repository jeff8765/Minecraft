"""Billy Bob's Normal-Sized Shrimp: THE table of the second kind of restaurant (the first is the Burger
Bar in restaurants.py): the shrimp meals, the trays, the seaside shack and where it turns up.

THE JOKE: Billy Bob's shrimp are completely NORMAL sized. But you are an ANT, so to you one normal
shrimp is ENORMOUS: it is as long as you are. (Billy Bob is a made-up cook, not a real restaurant.)

Change things here, run `python tools/make_ants.py`, deploy. The generator (shrimp_gen.py for the
pictures, items and recipes; restaurants_gen.py for the trays, the building and the world files) turns
this into game files; scripts/restaurants.js runs every kind of restaurant (the cook's funny lines for
each kind are in the SAYS block at the top of that script).
"""

NAME = "Billy Bob's Normal-Sized Shrimp"     # the whole name (on the guide page and the "you smell..." line)
SHORT = "Billy Bob's"                        # what the short messages call it
COOK_NAME = "Billy Bob"                      # the name floating over the cook

# ---------------------------------------------------------------- the meals
#   key       the item is ants:<key>, its picture is drawn in shrimp_gen.py (ICONS)
#   name      what the game calls it
#   food      what ONE is worth to the colony's food store (bread is 5, cooked meat 6, a hamburger 12)
#   hunger    what it gives a player who eats it, in half drumsticks (bread 5, steak 8)
#   filling   how long it keeps you full: 0.3 = a snack, 0.6 = normal, 1.0 = a proper dinner
#   seconds   how long it takes to eat (normal food: 1.6)
#   villager  how often villagers drop it, next to the apples and cookies in scripts/village.js (0 = never)
#   say       the line an ANT sees when it has eaten one
#   made_from the crafting recipe: any shape, these things anywhere in the grid ("ants:..." = one of ours,
#             anything else is the game's own). No made_from = it cannot be crafted: pinch it at Billy Bob's.
#   makes     how many you get from crafting once
#
# A recipe should never lose food: `makes` x `food` is a little MORE than the things it is made from are
# worth (a shrimp 4, bread 5, egg 4, wheat / carrot / potato 3, a stick 0).
MEALS = [
    # the shrimp itself: pink, curly and (to an ant) gigantic. Everything else is cooked from it.
    dict(key="shrimp", name="Normal-Sized Shrimp", food=4, hunger=3, filling=0.6, seconds=1.6, villager=2,
         say="A completely normal shrimp. It was as long as you are!"),
    dict(key="fried_shrimp", name="Fried Shrimp", food=4, hunger=4, filling=0.6, seconds=1.2, villager=2,
         say="Crunch! Crispy, golden and... normal sized.",
         made_from=["ants:shrimp", "wheat"], makes=2),
    dict(key="shrimp_skewer", name="Shrimp on a Stick", food=9, hunger=6, filling=0.6, seconds=1.6, villager=1,
         say="Shrimp on a stick! To you the stick is a tree trunk.",
         made_from=["ants:shrimp", "ants:shrimp", "stick"], makes=1),
    dict(key="popcorn_shrimp", name="Popcorn Shrimp", food=3, hunger=2, filling=0.3, seconds=0.8, villager=2,
         say="Pop! Even the tiny ones are as big as your head.",
         made_from=["ants:shrimp", "ants:shrimp", "wheat"], makes=4),
    dict(key="shrimp_burger", name="Shrimp Burger", food=10, hunger=7, filling=0.8, seconds=1.6, villager=0,
         say="A shrimp burger! You needed all six legs to hold it.",
         made_from=["bread", "ants:shrimp"], makes=1),
    dict(key="shrimp_soup", name="Shrimp Soup", food=6, hunger=5, filling=0.8, seconds=1.6, villager=0,
         say="Slurp! An ant could go swimming in that bowl.",
         made_from=["ants:shrimp", "carrot", "potato"], makes=2),
    # (wheat stands in for the rice)
    dict(key="shrimp_fried_rice", name="Shrimp Fried Rice", food=8, hunger=6, filling=0.8, seconds=1.6, villager=0,
         say="Every grain of rice was a whole mouthful!",
         made_from=["ants:shrimp", "wheat", "egg", "carrot"], makes=2),
    # the silly one: a big plate with ONE shrimp on it
    dict(key="shrimp_platter", name="Normal-Sized Shrimp Platter", food=14, hunger=10, filling=1.0, seconds=2.4, villager=0,
         say="One shrimp. ONE. Normal sized. And you are SO full!",
         made_from=["ants:shrimp", "ants:shrimp", "ants:shrimp"], makes=1),
]

# ---------------------------------------------------------------- the trays
# meal = a key from MEALS; take = how many you get from a full tray (from, to); letter = its mark in PLAN
TRAYS = [
    dict(meal="shrimp", letter="a", take=(1, 2)),             # the shrimp bucket on the shelf
    dict(meal="fried_shrimp", letter="f", take=(1, 2)),
    dict(meal="shrimp_skewer", letter="j", take=(1, 1)),
    dict(meal="popcorn_shrimp", letter="o", take=(2, 3)),
    dict(meal="shrimp_burger", letter="g", take=(1, 1)),
    dict(meal="shrimp_soup", letter="s", take=(1, 1)),
    dict(meal="shrimp_fried_rice", letter="i", take=(1, 1)),
    dict(meal="shrimp_platter", letter="y", take=(1, 1)),
]

# ---------------------------------------------------------------- how rare, and where
# The same idea as the Burger Bar (see restaurants.py): the Overworld is cut into squares of CELL x CELL
# chunks and each square gets ONE chunk where a shrimp shack may stand, if the land there is in one of
# the BIOMES, flat and dry. Billy Bob likes the seaside and warm places: beaches, river banks, deserts...
# (Beaches are narrow, so few shacks fit on one: most stand a little way inland.)
# In the test world about one chosen chunk in six really got a shack (the others were the wrong kind of
# land, water, hills or trees). With CELL 12 that is one shack in every 470 x 470 blocks of new land or so:
# about as often as a Burger Bar. (CELL 10 was tried first: 5 shacks in 30 chosen chunks, nearly twice as many.)
CELL = 12
EDGE = 2
TRIES = 6                    # shack spots planted in the chosen chunk (only one of them becomes a shack)
SALT = (37, 101)             # mixes the squares up differently from the Burger Bar's, so the two are not side by side
BIOMES = ["beach", "river", "desert", "savanna", "plains", "swamp", "jungle", "mesa", "meadow"]
SEED_ON = ["minecraft:sand", "minecraft:red_sand", "minecraft:gravel", "minecraft:grass_block", "minecraft:dirt",
           "minecraft:coarse_dirt", "minecraft:mud", "minecraft:podzol"]

# ---------------------------------------------------------------- the building
# A seaside shack: sun-bleached plank walls, a blue and white striped roof, a porch with two signs, barrels
# for a counter, fishing nets in the corners, and on the roof a GIANT pink shrimp (normal sized, says Billy Bob).
# One letter = one block. Layers go from the floor up; in each layer the rows go from the BACK wall
# (first row) to the FRONT (last row: the porch), and each row reads from left to right.
#   "." = air (anything there is cleared)      " " = left as it is
LEGEND = {
    "#": "minecraft:birch_planks",          # walls
    "D": "minecraft:spruce_planks",         # the dark boards at the bottom of the walls and round the ceiling
    "O": "minecraft:stripped_spruce_log",   # corner posts
    "U": "minecraft:light_blue_concrete",   # the roof and the porch roof: blue...
    "V": "minecraft:white_concrete",        # ...and white stripes, like a beach hut
    "G": "minecraft:glass",                 # windows
    "B": "minecraft:sandstone",             # under the walls
    "k": "minecraft:smooth_stone",          # kitchen floor
    "P": "minecraft:spruce_planks",         # the deck: the dining room floor, the porch and the bedroom floor
    "C": ("minecraft:barrel", {"facing_direction": 1}),     # the counter and the shelf are rows of barrels
    "t": ("minecraft:spruce_slab", {"minecraft:vertical_half": "top"}),    # a table (an ant can hide under it)
    "L": "minecraft:sea_lantern",           # lights in the ceiling (so nothing nasty moves in at night)
    "m": "minecraft:pink_carpet",           # the door mat (shrimp pink)
    "u": ("minecraft:cauldron", {"fill_level": 6, "cauldron_liquid": "water"}),   # the wash tub
    "c": "minecraft:barrel",                # a barrel lying about
    "p": "minecraft:spruce_fence",          # the posts that hold the porch roof up
    "N": "minecraft:web",                   # a fishing net hung up to dry (always above head height)
    "q": "minecraft:spruce_wall_sign",      # a sign (what each one says: SIGNS below)
    "X": "ants:shrimp_fryer",               # the fryer: the cook belongs to it (and comes back to it)
    "S": "ants:soda_machine",
    "@": "minecraft:air",                   # where the cook stands
    # the staff room upstairs
    "|": "minecraft:ladder",                # up from the kitchen (on the back wall)
    "H": ("minecraft:bed", {"head_piece_bit": True}),    # a bed: the pillow end...
    "F": ("minecraft:bed", {"head_piece_bit": False}),   # ...and the foot end (always the next row toward the door)
    "r": "minecraft:cyan_carpet",           # a rug
    # the giant shrimp on the roof
    "1": "minecraft:pink_concrete",         # its shell
    "2": "minecraft:white_concrete",        # the stripes between the rings of the shell
    "3": "minecraft:black_concrete",        # its eye
    "4": "minecraft:orange_concrete",       # feelers and legs
    "5": "minecraft:red_concrete",          # the tail fan
}
# The giant shrimp, seen from the front door: head on the right, feelers waving, its tail curled under on the left.
SHRIMP_SIGN = [
    "..1111.4.",
    ".1212114.",
    "121..1314",
    "11.44.11.",
    "21.4.....",
    "112......",
    ".1215....",
    "..155....",
]
_BLANK = "         "
PLAN = [
    [   # the floor (level with the ground)
        "BBBBBBBBB",
        "BkkkkkkkB",
        "BkkkkkkkB",
        "BkkkkkkkB",
        "BPPPPPPPB",
        "BPPPPPPPB",
        "BPPPPPPPB",
        "BBBBPBBBB",
        "PPPPPPPPP",
    ],
    [   # standing height: the ant hole in the back wall, the kitchen, the barrel counter (with a sign at ANT height
        # on the front of it), tables, the door, the porch
        "DDDDDDD.D",
        "DcXu|CC.D",
        "D..@....D",
        "DCCCCCC.D",
        "D..q....D",
        "D.t..t.SD",
        "Dc..m..cD",
        "DDDD.DDDD",
        "p.......p",
    ],
    [   # on top of the counter: the trays. On the porch: the two signs
        "O#######O",
        "#...|ay.#",
        "#.......#",
        "#fj.gsi.#",
        "G.......G",
        "G.o.....G",
        "#.......#",
        "OG##.##GO",
        "p.q...q.p",
    ],
    [   # fishing nets in the corners, and a sign over the shelf
        "O#######O",
        "#N..|.q.#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#N.....N#",
        "O#######O",
        "pN.....Np",
    ],
    [   # the kitchen and dining room ceiling = the staff room floor (the ladder comes up through a hole); the porch roof
        "DDDDDDDDD",
        "DPPP|PPPD",
        "DPLPPPLPD",
        "DPPPPPPPD",
        "DPPPPPPPD",
        "DPLPPPLPD",
        "DPPPPPPPD",
        "DDDDDDDDD",
        "UVUVUVUVU",
    ],
    [   # the staff room: two beds for the workers, barrels and a rug
        "O#######O",
        "#.H...H.#",
        "#.F...F.#",
        "#..rrr..#",
        "#..rrr..#",
        "#c.....c#",
        "#.......#",
        "O#######O",
        _BLANK,
    ],
    [
        "O#######O",
        "#...q...#",
        "#.......#",
        "G.......G",
        "G.......G",
        "#.......#",
        "#.......#",
        "O#GG#GG#O",
        _BLANK,
    ],
    [
        "O#######O",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "#.......#",
        "O#######O",
        _BLANK,
    ],
    ["UVUVUVUVU"] * 8 + [_BLANK],      # the striped roof
] + [   # the giant shrimp stands on the roof, two blocks thick (the bottom row of the picture first)
    [_BLANK] * 3 + [row.replace(".", " ")] * 2 + [_BLANK] * 4 for row in reversed(SHRIMP_SIGN)
]
DOOR = (4, 1, 8)             # x (left to right), layer, row: the gap at the front of the porch, in line with the doorway
HOLE = (7, 1, 0)             # the ant hole in the back wall
PORCH = 1                    # this many rows at the front are outdoors (the cook only minds ants who come INSIDE)
PROP = "minecraft:sandstone"     # what the floor is propped up with where the ground dips, and the step outside the door
# blocks that point one way, and which way that is in the plan: "front" = toward the door, "back" = toward the
# back wall. (The script turns them with the building.) A bed points the way its pillow end is; a sign and a
# ladder face away from the wall they hang on.
TURNED = {"H": "back", "F": "back", "|": "front", "q": "front"}
# What the signs say, in the order the "q"s come in the plan (layer by layer, row by row, left to right).
# A sign has four short lines of about 15 letters.
SIGNS = [
    "NOTICE TO ANTS\nThe shrimp are\nNOT for you.\n- Billy Bob",   # on the front of the counter, down at ant height
    "BILLY BOB'S\nNormal-Sized\nShrimp",                  # on the porch, left of the door
    "No jumbo shrimp\nhere.\nJust normal.",               # on the porch, right of the door
    "Our shrimp are\ncompletely\nNORMAL sized!",          # in the kitchen, over the shelf
    "Billy Bob's bed\n(also\nnormal sized)",              # upstairs
]
NIGHT_BED = 0                # which bed the cook sleeps in (0 = the first "H" in the plan)

# ---------------------------------------------------------------- Ant Points
FIRST = "shrimp"             # the first-time prize (shop.py FIRSTS) for the first thing you pinch here

# The row restaurants.py puts in its KINDS table.
KIND = dict(
    key="shrimp", name=NAME, short=SHORT, cook_name=COOK_NAME, art="shrimp_gen",
    seed="ants:shrimp_seed", seed_name="Shrimp Shack Spot", grill="ants:shrimp_fryer", grill_name="Shrimp Fryer",
    cell=CELL, edge=EDGE, tries=TRIES, salt=SALT, biomes=BIOMES, seed_on=SEED_ON,
    meals=MEALS, trays=TRAYS, legend=LEGEND, plan=PLAN, door=DOOR, hole=HOLE, porch=PORCH, prop=PROP,
    turned=TURNED, signs=SIGNS, night_bed=NIGHT_BED, first=FIRST,
)
