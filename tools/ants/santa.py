"""Santa's Workshop: THE table (how rare it is, how big, who lives there, the toys and treats, what you win).

Somewhere out in the world, in a patch of magic snow, stands SANTA'S WORKSHOP: a red-and-white wooden house
with candy-cane posts by the door, a big smoking chimney and fairy lights along the roof. Inside, ELVES
hammer toys at their benches and bake treats in the kitchen, and SANTA puts the toys and treats into the
STOCKINGS that hang over the great fireplace.

You can sneak in and take things out of the stockings and off the toy shelves... but that is NAUGHTY.
An elf that sees a naughty ant shouts for Santa. When Santa catches you:
    NICE (you took nothing)       he gives you a present and you can go
    NAUGHTY (you took something)  you have to battle him!

Change things here, run `python tools/make_ants.py`, deploy. The generator (santa_gen.py) turns this into
the building plan, the two mobs (model, skin, moves), the blocks (stockings, toy shelves, presents), the
items and scripts/santa_table.js; scripts/santa.js runs the game side (finding a place, building, the
elves' eyes, the battle, the prizes). The numbers for all that are in the S block at the top of that script.

How a workshop gets into the world: like the Rich Guy's Mansion, no world generation is needed. The
Overworld is cut into big squares; most squares have one spot. The first time a player comes near a spot
the script looks at the ground there and builds the workshop where the land is dry and not too hilly and
nobody has built anything.
"""

NAME = "Santa's Workshop"     # what the messages call the building
BOSS = "Santa"                # ...and the boss

# ---------------------------------------------------------------- how rare
CELL = 448                   # blocks: the Overworld is cut into squares this wide; each has at most ONE workshop spot
EDGE = 56                    # the spot keeps this far from the square's edge
CHANCE = 0.8                 # the share of the squares that have a spot at all (1 = every square)
# (a mansion square is 640 blocks wide: there are about two workshop squares for every mansion square)

# ---------------------------------------------------------------- how big
# (Changing these moves every wall and room: run make_ants.py and look at the pictures it can draw -
#  python tools/preview_ant_santa.py <folder> - before putting it in the game.)
WIDE = 37                    # blocks from west to east
DEEP = 25                    # blocks from north (the back) to south (the front door)
FLOOR_HEIGHT = 5             # blocks from one floor to the next (4 of air and the floor itself); there are two floors
# the snowy yard round the house: how many blocks of it on each side (the sleigh stands in the east yard)
YARD = {"west": 4, "east": 9, "north": 3, "south": 6}

# ---------------------------------------------------------------- what it is built of
LOOK = {
    "floor": "minecraft:spruce_planks",            # every floor and ceiling
    "wall": "minecraft:red_terracotta",            # the outside walls
    "trim": "minecraft:white_wool",                # the white line round the house at every floor, and the gable ends
    "pillar": "minecraft:spruce_log",              # the beams between the windows
    "window": "minecraft:glass_pane",
    "inner_wall": "minecraft:spruce_planks",       # the walls between the rooms...
    "skirting": "minecraft:stripped_spruce_log",   # ...and their bottom row
    "roof": "minecraft:snow",                      # a thick, snowy roof (snow BLOCKS: they never melt)
    "chimney": "minecraft:brick_block",
    "yard": "minecraft:snow",                      # Santa's magic snow on the ground round the house
    "path": "minecraft:polished_andesite",         # the path to the front door
    "stairs": "minecraft:spruce_stairs",
    "rail": "minecraft:spruce_fence",
    "lamp": ("minecraft:lantern", {"hanging": True}),
    "cane_red": "minecraft:red_concrete",          # the candy-cane posts by the door: red and white, one on the other
    "cane_white": "minecraft:white_concrete",
    "sleigh": "minecraft:red_concrete",            # the sleigh in the east yard...
    "sleigh_trim": "minecraft:yellow_concrete",    # ...with its golden trim (not real gold: nobody mines a fortune out of it)
}
# the fairy lights along the roof and in the trees, one after the other
FAIRY_LIGHTS = ["minecraft:ochre_froglight", "minecraft:verdant_froglight", "minecraft:pearlescent_froglight"]
# the moving line of carpet in the toy workshop (the script shifts the colours along, so it looks as if it runs)
CONVEYOR = ["minecraft:gray_carpet", "minecraft:gray_carpet", "minecraft:light_gray_carpet"]

# ---------------------------------------------------------------- who lives there
# health / bump = hit points and the damage of his belly bump; speed = like `speed` in species.py (mobs walk
# slower than players at the same number); sees = from how many blocks he spots a naughty ant;
# bump_every = seconds between two belly bumps
SANTA = {"health": 150, "bump": 3, "speed": 0.22, "sees": 14, "bump_every": 2.0}
# The elves never hurt anybody, and nobody can hurt them. sees = from how many blocks an elf spots a naughty ant
# (half that when the ant is sneaking; never through a wall)
ELF = {"sees": 10}
ELVES = 6                    # four at the workbenches, one baking in the kitchen, one in the wrapping room

# ---------------------------------------------------------------- toys and treats ("he makes toys and food for stockings")
# TOYS: the item is ants:toy_<key>. Tap your queen holding one and it goes into the colony's toy box (the baby
# ants love it!): Ant Points every time, a bit more the first time for each kind (shop.py: toy_given, toy_<key>).
#   main / light / dark = the colours of its picture (drawn in santa_gen.py)
TOYS = [
    {"key": "soldier", "name": "Toy Soldier"},
    {"key": "teddy", "name": "Teddy Bear"},
    {"key": "train", "name": "Toy Train"},
    {"key": "yoyo", "name": "Yo-Yo"},
    {"key": "top", "name": "Spinning Top"},
    {"key": "duck", "name": "Rubber Duck"},
]
TOY_STACK = 16               # how many toys fit in one inventory slot

# TREATS: the item is ants:<key>. Like the picnic food:
#   food      what ONE is worth to the colony's food store (bread is 5, a cookie 2)
#   hunger    what it gives a player who eats it, in half drumsticks
#   filling   how long it keeps you full: 0.3 = a snack, 0.6 = normal
#   seconds   how long it takes to eat
#   drink     True = you drink it (and it gives a little boost: effect / level / seconds_on / say)
# They only come from the workshop (stockings, chests, Santa's presents and sacks): nobody else hands them out.
TREATS = [
    {"key": "candy_cane", "name": "Candy Cane", "food": 3, "hunger": 2, "filling": 0.3, "seconds": 1.0},
    {"key": "gingerbread_ant", "name": "Gingerbread Ant", "food": 5, "hunger": 4, "filling": 0.6, "seconds": 1.4},
    {"key": "christmas_cookie", "name": "Christmas Cookie", "food": 4, "hunger": 3, "filling": 0.4, "seconds": 1.2},
    {"key": "chocolate_coin", "name": "Chocolate Coin", "food": 3, "hunger": 2, "filling": 0.3, "seconds": 0.8},
    {"key": "peppermint", "name": "Peppermint", "food": 2, "hunger": 1, "filling": 0.2, "seconds": 0.8},
    {"key": "hot_cocoa", "name": "Hot Cocoa", "food": 5, "hunger": 3, "filling": 0.6, "seconds": 1.2, "drink": True,
     "effect": "regeneration", "level": 1, "seconds_on": 10, "say": "Mmm! Warm and cosy all the way down."},
]

# ---------------------------------------------------------------- stockings, presents, chests
# the colours of the stockings over the fireplace (and of the stocking you win for your nest: the first one)
STOCKINGS = [
    {"key": "red", "main": "c62828", "dark": "8e1b1b"},
    {"key": "green", "main": "2e8b3d", "dark": "1d5e28"},
    {"key": "blue", "main": "2f6fd0", "dark": "1f4a8f"},
]
# the wrapped presents in the wrapping room and under the tree: paper and ribbon
PRESENTS = [
    {"key": "red", "paper": "c62828", "ribbon": "f2c230"},
    {"key": "green", "paper": "2e8b3d", "ribbon": "e53935"},
    {"key": "blue", "paper": "2f6fd0", "ribbon": "f4f4f0"},
    {"key": "purple", "paper": "8e44ad", "ribbon": "7fe0a0"},
]
# What the chests hold: for every kind of chest, how many different things (rolls) and the things to pick
# from: (item, least, most, weight). "toy" and "treat" stand for one of the TOYS / TREATS, picked by chance.
LOOT = {
    "store": {"rolls": (3, 4), "items": [
        ("toy", 1, 2, 5), ("treat", 2, 4, 6), ("minecraft:cookie", 2, 6, 3), ("minecraft:sugar", 2, 5, 2),
        ("minecraft:paper", 2, 6, 2), ("minecraft:string", 1, 4, 2)]},
    "bunk": {"rolls": (2, 3), "items": [
        ("treat", 1, 3, 5), ("minecraft:cookie", 1, 4, 4), ("minecraft:bread", 1, 2, 3), ("minecraft:apple", 1, 3, 2)]},
}

# ---------------------------------------------------------------- the prizes
# Santa's present for a NICE ant: one toy and one treat, once every game day.
# The Big Gift Sack (every time you win the battle): use it and it opens into this many toys and treats
# (and Ant Points: the "sack_opened" row in shop.py).
SACK = {"toys": (2, 3), "treats": (4, 6)}
# The first win also brings the Santa Hat for your ant and a Christmas Stocking for your nest.
HAT_NAME = "Santa Hat"
NEST_STOCKING_NAME = "Christmas Stocking"
SACK_NAME = "Big Gift Sack"
COAL_NAME = "Lump of Coal"      # what a naughty ant who is caught gets: a funny, worthless thing

# Ant Points: the EARN rows "santa_won", "toy_given" and "sack_opened" and the FIRSTS rows "santa" and
# "toy_<key>" (one for every toy) are in shop.py.
