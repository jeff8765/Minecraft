"""The Big Picnic: THE table (what it looks like, who sits there, how rare it is).

A Big Picnic is a large picnic out in the Overworld: three checked blankets, a picnic table with
benches, a parasol, a basket and two lanterns. A few villagers sit there and NEVER leave, and the food
on the plates depends on the time of day: breakfast in the morning, lunch around noon, dinner from the
afternoon on (the three tables in meals.py). An ant can pinch the food when nobody is looking.

Change things here, run `python tools/make_ants.py`, deploy. The generator (bigpicnic_gen.py) turns this
into the blocks (the plate, the basket), the invisible seat the villagers sit on and
scripts/bigpicnic_table.js; scripts/bigpicnic.js runs the game side (building, the villagers, taking
food). The numbers for sneaking, refilling and the villagers are in the B block at the top of that script.

How a Big Picnic gets into the world: no world generation is needed, so they also turn up in land that
was explored long ago. The Overworld is cut into squares; most squares have one spot (always the same
spot for the same square). The first time a player comes near a spot the script looks at the ground
there (and up to 24 blocks round it) and lays the picnic out where it is dry, fairly flat and no tree
trunk is in the way. If there is no such place, that square has no picnic.
"""

NAME = "Big Picnic"           # what the messages call it

# ---------------------------------------------------------------- how rare
CELL = 128                   # blocks: the Overworld is cut into squares this wide; each has at most ONE picnic spot
EDGE = 24                    # the spot keeps this far from the square's edge (so two picnics are never side by side)
CHANCE = 0.9                 # the share of the squares that have a spot at all (1 = every square)
# (only spots with open, fairly flat, dry ground close by become a picnic: in the test world, which is
#  mostly forest and sea round the middle, 3 spots in 12 did with the old CELL 176 / CHANCE 0.6 - about one Big
#  Picnic in every 450 x 450 blocks; CELL 128 / CHANCE 0.9 gives about 2.7 times as many)

# ---------------------------------------------------------------- who sits there
# When the script lays a Big Picnic out it first asks villagers who happen to be close by to sit down.
# If there are not enough, it brings its own: one for every empty seat (the game's own villager "spawn
# events": each picks one of a few jobs, so the clothes differ from picnic to picnic)...
GUESTS = ["minecraft:spawn_farmer", "minecraft:spawn_butcher", "minecraft:spawn_librarian"]
CHILDREN = 1                 # ...and this many children, who run about between the blankets instead of sitting
CHILD_EVENT = "minecraft:entity_born"

# ---------------------------------------------------------------- the picnic
# One letter = one block. Layers go from the grass up (the first layer lies ON the ground); in each layer
# the rows go from the BACK (first row, north) to the FRONT (last row, south), each row from left (west)
# to right (east).    "." = air (grass and flowers there are mown)      " " = left as it is
LEGEND = {
    "r": "minecraft:red_carpet",            # the red and white blanket
    "w": "minecraft:white_carpet",
    "c": "minecraft:light_blue_carpet",     # the blue and yellow blanket
    "y": "minecraft:yellow_carpet",
    "l": "minecraft:lime_carpet",           # the green and orange blanket
    "o": "minecraft:orange_carpet",
    "t": ("minecraft:oak_slab", {"minecraft:vertical_half": "top"}),       # the picnic table (an ant can hide under it)
    "s": ("minecraft:oak_slab", {"minecraft:vertical_half": "bottom"}),    # its two benches
    "f": "minecraft:oak_fence",             # the parasol's pole, and the lantern posts
    "L": "minecraft:lantern",               # light, so nothing nasty turns up at night
    "R": "minecraft:red_wool",              # the parasol
    "Y": "minecraft:yellow_wool",
    "K": "ants:picnic_basket",              # the basket: the picnic belongs to it (take it away and the picnic is over)
    "P": "ants:picnic_plate",               # a plate of food
}
PLAN = [
    [   # on the grass: the blankets, the table and its benches, the basket, the posts
        ".............",
        ".rwr.....cyc.",
        ".wPw.....yPy.",
        ".rwr.....cyc.",
        ".....K.......",
        "f.....f.....f",
        ".............",
        ".sss.....lol.",
        ".ttt.....oPo.",
        ".sss.....lol.",
        ".............",
    ],
    [   # on the table: two plates
        "             ",
        "             ",
        "             ",
        "             ",
        "             ",
        "f     f     f",
        "             ",
        "             ",
        " P.P         ",
        "             ",
        "             ",
    ],
    [   # the lanterns
        "             ",
        "             ",
        "             ",
        "             ",
        "             ",
        "L     f     L",
        "             ",
        "             ",
        "             ",
        "             ",
        "             ",
    ],
    [   # the parasol
        "             ",
        "             ",
        "             ",
        "             ",
        "     RYR     ",
        "     YRY     ",
        "     RYR     ",
        "             ",
        "             ",
        "             ",
        "             ",
    ],
    [
        "             ",
        "             ",
        "             ",
        "             ",
        "             ",
        "      R      ",
        "             ",
        "             ",
        "             ",
        "             ",
        "             ",
    ],
]

# Where the grown-up villagers sit: (x, row) in the plan, how high the seat is above the grass (a blanket
# is 1/16 of a block thick, a bench half a block), and the place they look at (x, row; the plate in front
# of them). Seats are filled in this order.
SEATS = [
    dict(at=(2, 1), height=0.0625, faces=(2, 2)),      # on the red blanket, behind the plate
    dict(at=(11, 2), height=0.0625, faces=(10, 2)),    # on the blue blanket, right of the plate
    dict(at=(2, 9), height=0.5, faces=(2, 8)),         # on the front bench, at the table
]
PLAY = (6, 7)                # (x, row): the middle of the lawn where the children run about
