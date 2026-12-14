"""Rich Guy's Mansion: THE table (how rare it is, how big, who lives there, what you win).

A Rich Guy's Mansion is a huge dark-wood manor out in the Overworld: FIVE floors joined by stairs, with a
kitchen, a dining hall, a library, a music room, bedrooms, an indoor garden, a toy room, a VAULT full of
gold and - right at the top - the throne hall of THE RICH GUY, a boss in a fancy suit and a top hat.
Butlers and security guards look after the floors below him.

Beat a Rich Guy and it counts as one WIN for your colony. The prizes go by how many you have beaten:
    1 win   your nest's walls turn to GOLD          2 wins  DIAMOND
    3 wins  EMERALD                                 4 wins  NETHERITE
    5 wins  the Ant Shop becomes the GOLDEN ANT SHOP: everything costs less, and a new page,
            "Rich Guy's Vault", sells fancy things you can't get anywhere else.

Change things here, run `python tools/make_ants.py`, deploy. The generator (mansion_gen.py) turns this
into the building plan, the two mobs (model, skin, moves), the four nest wall blocks, the vault's items
and scripts/mansion_table.js; scripts/mansion.js runs the game side (finding a place, building, the
fight, the prizes). The numbers for the fight are in the M block at the top of that script.

How a mansion gets into the world: no world generation is needed, so they also turn up in land that was
explored long ago. The Overworld is cut into big squares; most squares have one spot (always the same spot
for the same square). The first time a player comes near a spot the script looks at the ground there
(and a few places round it) and builds the mansion where the land is dry and not too hilly, and where
nobody has built anything. If there is no such place, that square has no mansion.
"""

NAME = "Rich Guy's Mansion"   # what the messages call the building
BOSS = "The Rich Guy"         # ...and the boss

# ---------------------------------------------------------------- how rare
CELL = 640                   # blocks: the Overworld is cut into squares this wide; each has at most ONE mansion spot
EDGE = 64                    # the spot keeps this far from the square's edge
CHANCE = 0.75                # the share of the squares that have a spot at all (1 = every square)
# (a Big Picnic square is 176 blocks wide: there are about thirteen picnic squares for every mansion square)

# ---------------------------------------------------------------- how big
# (Changing these moves every wall, stair and room: run make_ants.py and look at the pictures it can
#  draw - python tools/preview_ant_mansion.py <folder> - before putting it in the game.)
FLOORS = 5                   # the son asked for five
FLOOR_HEIGHT = 6             # blocks from one floor to the next (5 of air and the floor itself)
WIDE = 45                    # blocks from west to east (a woodland mansion is about 40 to 50 wide but has 3 floors)
DEEP = 33                    # blocks from north (the back) to south (the front door)
PORCH = 3                    # the paved terrace and the porch in front of the door

# ---------------------------------------------------------------- what it is built of
# name used in the generator -> block (or (block, {state: value}))
LOOK = {
    "floor": "minecraft:dark_oak_planks",          # every floor and ceiling
    "ground_wall": "minecraft:stone_bricks",       # the outside wall of the ground floor
    "wall": "minecraft:dark_oak_planks",           # the outside wall of the floors above
    "pillar": "minecraft:dark_oak_log",            # the beams between the windows
    "band": "minecraft:stripped_dark_oak_log",     # the line round the house at every floor
    "window": "minecraft:glass_pane",
    "top_window": "minecraft:yellow_stained_glass_pane",   # the Rich Guy's own floor has golden windows
    "inner_wall": "minecraft:spruce_planks",       # walls between the rooms...
    "skirting": "minecraft:dark_oak_planks",       # ...and their bottom row
    "roof": "minecraft:deepslate_tiles",
    "ridge": "minecraft:gold_block",               # a line of gold along the very top (it IS a rich guy's house)
    "chimney": "minecraft:brick_block",
    "terrace": "minecraft:stone_bricks",           # the paving in front of the door
    "stairs": "minecraft:dark_oak_stairs",
    "rail": "minecraft:dark_oak_fence",
    "lamp": ("minecraft:lantern", {"hanging": True}),
}
# the carpet down the middle of each floor's long hall, ground floor first
RUNNERS = ["minecraft:red_carpet", "minecraft:purple_carpet", "minecraft:blue_carpet", "minecraft:green_carpet",
           "minecraft:yellow_carpet"]

# ---------------------------------------------------------------- the rooms
# Every floor has a long hall down the middle with three rooms on each side:
#     NW  N  NE        (the back of the house)
#     ======= hall
#     SW  S  SE        (the front; the door is in the middle of the ground floor)
# What is in a room is drawn by a function of the same name in mansion_gen.py (def room_<name>).
# The top floor is different: two rooms in the west and one huge throne hall (see TOP_ROOMS).
ROOMS = [
    {"NW": "kitchen", "N": "pantry", "NE": "dining", "SW": "butlers", "S": "entrance", "SE": "lounge"},
    {"NW": "library", "N": "music", "NE": "gallery", "SW": "study", "S": "games", "SE": "lounge"},
    {"NW": "bedroom", "N": "bath", "NE": "garden", "SW": "bedroom", "S": "wardrobe", "SE": "pool"},
    {"NW": "trophies", "N": "vault", "NE": "toys", "SW": "security", "S": "juice_bar", "SE": "study"},
]
TOP_ROOMS = {"NW": "master_bedroom", "SW": "office", "hall": "throne"}

# ---------------------------------------------------------------- who lives there
# health / attack = hit points and damage per hit; speed = like `speed` in species.py (a player is 0.10,
# but mobs walk slower than players at the same number); sees = from how many blocks it spots you
RICH_GUY = {"health": 120, "attack": 4, "speed": 0.2, "sees": 14, "swing_takes": 1.2}
BUTLER = {"health": 16, "attack": 2, "speed": 0.23, "sees": 10}
GUARD = {"health": 28, "attack": 3, "speed": 0.21, "sees": 12}
# who stands on each floor when the mansion is built, ground floor first (the Rich Guy is always on the top floor)
STAFF = [
    {"butler": 2, "guard": 0},
    {"butler": 2, "guard": 0},
    {"butler": 2, "guard": 1},
    {"butler": 1, "guard": 3},      # the vault floor
    {"butler": 0, "guard": 0},      # (he calls two butlers himself when he is half beaten: M.CALLS in mansion.js)
]

# ---------------------------------------------------------------- the prison and the caged ants
# CAUGHT: the mansion's people never beat a player for good. Whoever they bring down to two hearts is "caught" and
# thrown into the PRISON CELL in the cellar (healed a little, nothing lost). One brick of the cell's wall is loose:
# dig it out and a little tunnel leads up to the terrace. (The numbers are in the M block of scripts/mansion.js.)
PRISON_WALL = "minecraft:stone_bricks"     # what the cell is built of
LOOSE_BRICK = {"name": "Loose Brick", "seconds": 0.6,      # seconds = how long it takes to dig out by hand
               "main": "7d7d7d", "light": "9a9a9a", "dark": "5a5a5a", "crack": "2e2e2e"}

# CAGED ANTS: the Rich Guy keeps ants in cages - CAGED_EACH of every kind of ant in species.py. Open a cage (tap it
# and stay close while the lock is picked) and the ant comes with you and joins your colony, as its own kind.
CAGED_EACH = 5
# how many cages stand in the prison cell and on each floor, ground floor first (they must add up to
# CAGED_EACH x the number of kinds of ant: 50). More on the higher, harder floors.
CAGES_IN_CELL = 2
CAGES_ON_FLOOR = [6, 8, 10, 12, 12]
# the kinds from the ones you find downstairs to the ones you only find high up
CAGE_ORDER = ["ghost", "green", "weaver", "trapjaw", "army", "carpenter", "honeypot", "bullet", "dinosaur", "bulldog"]
CAGE = {"name": "Ant Cage", "bars": "3b3f46", "bars_light": "5a606b", "floor": "6b4a2b"}

# ---------------------------------------------------------------- treasure
# What the chests hold: for every kind of chest, how many different things (rolls) and the things to
# pick from: (item, least, most, weight). The vault's gold, emerald and diamond BLOCKS are in the plan itself.
LOOT = {
    "small": {"rolls": (2, 3), "items": [
        ("minecraft:bread", 1, 3, 4), ("minecraft:cookie", 2, 6, 4), ("minecraft:apple", 1, 3, 3),
        ("minecraft:gold_nugget", 2, 6, 3), ("minecraft:cake", 1, 1, 1), ("minecraft:honey_bottle", 1, 2, 2)]},
    "study": {"rolls": (3, 4), "items": [
        ("minecraft:book", 1, 4, 4), ("minecraft:paper", 2, 6, 3), ("minecraft:gold_ingot", 1, 3, 3),
        ("minecraft:emerald", 1, 2, 2), ("minecraft:name_tag", 1, 1, 1), ("minecraft:golden_carrot", 1, 3, 2)]},
    "vault": {"rolls": (4, 5), "items": [
        ("minecraft:gold_ingot", 3, 8, 6), ("minecraft:emerald", 2, 5, 4), ("minecraft:diamond", 1, 2, 2),
        ("minecraft:golden_apple", 1, 2, 2), ("minecraft:golden_carrot", 2, 5, 3), ("minecraft:gold_nugget", 5, 12, 3)]},
    "master": {"rolls": (5, 6), "items": [
        ("minecraft:gold_ingot", 4, 9, 5), ("minecraft:emerald", 3, 6, 4), ("minecraft:diamond", 1, 3, 3),
        ("minecraft:golden_apple", 1, 3, 3), ("minecraft:cake", 1, 1, 2), ("minecraft:name_tag", 1, 1, 1)]},
}
# what the mobs drop: (item, least, most)
RICH_GUY_DROPS = [("minecraft:gold_ingot", 6, 12), ("minecraft:emerald", 2, 5)]
STAFF_DROPS = [("minecraft:gold_nugget", 0, 2), ("minecraft:cookie", 0, 1)]

# ---------------------------------------------------------------- the prizes
# The nest's walls, by how many Rich Guys the colony has beaten. Each is its own block (ants:nest_wall_<key>)
# that only LOOKS like gold, diamond, emerald or netherite: dig one out and you get the old packed mud back,
# so nobody can mine a fortune out of their own nest (WALL_DROPS).
#   main / light / dark / shine = the colours of its picture
WALLS = [
    {"wins": 1, "key": "gold", "name": "Golden Nest Wall", "main": "f5d33d", "light": "fff27a", "dark": "c9952a", "shine": "ffffff"},
    {"wins": 2, "key": "diamond", "name": "Diamond Nest Wall", "main": "62e4dc", "light": "b6fbf4", "dark": "2ea8a6", "shine": "ffffff"},
    {"wins": 3, "key": "emerald", "name": "Emerald Nest Wall", "main": "2fce62", "light": "7ff5a0", "dark": "168a3c", "shine": "e9ffe0"},
    {"wins": 4, "key": "netherite", "name": "Netherite Nest Wall", "main": "4a4548", "light": "6b6367", "dark": "2c292b", "shine": "8f8589"},
]
WALL_DROPS = "minecraft:packed_mud"     # what a prize wall gives when it is dug out (the same as before the prize)
PLAIN_WALL = "minecraft:packed_mud"     # what a nest is built of to begin with (the same word as WALL in scripts/colony.js)

GOLDEN_SHOP_WINS = 5         # wins that turn the Ant Shop into the Golden Ant Shop
GOLDEN_SHOP_NAME = "Golden Ant Shop"
DISCOUNT = 0.25              # ...where every tool and upgrade costs this much less (0.25 = a quarter off)
VAULT_NAME = "Rich Guy's Vault"
# The new page in the Golden Ant Shop. price = Ant Points (already the price you pay: no discount on top).
#   keep: True = you keep it when you are beaten (like the tools); stack = how many fit in one slot
#   cooldown = seconds before it can be used again
#   every other number is read by scripts/mansion.js
VAULT = [
    {"key": "top_hat", "name": "Top Hat", "price": 80, "keep": True, "stack": 1,
     "text": "Use it to put it on (or take it off). Very fancy!"},
    {"key": "money_rain", "name": "Money Rain", "price": 60, "keep": True, "stack": 1, "cooldown": 20,
     "seconds": 8, "range": 8, "party": 15,
     "text": "Party time! It rains gold coins all around you."},
    {"key": "golden_cane", "name": "Golden Cane", "price": 120, "keep": True, "stack": 1,
     "push": 1.6, "lift": 0.55,
     "text": "BONK! Enemies you hit with it go flying."},
    {"key": "royal_banquet", "name": "Royal Banquet", "price": 45, "keep": False, "stack": 16,
     "range": 8,
     "text": "Use it near your queen: the food store is full!"},
]

# Ant Points: the EARN rows "mansion_won" and "ant_rescued" and the FIRSTS rows "mansion" and "rescue" are in shop.py.
