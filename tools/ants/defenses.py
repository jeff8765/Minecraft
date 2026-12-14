"""Nest defenses: THE table for the doors and walls on the Ant Shop's "Defenses" page.

The PRICES are in shop.py with every other price (the two UPGRADES rows called "door" and "walls").
Here is what each level is called, how strong it is and what it looks like. Change a number here, run
python tools/make_ants.py  and put the add-on back in the game.
(The blocks, their pictures and scripts/defenses_table.js are built from this file by tools/ants/defenses_gen.py;
how the door behaves - how fast raiders chew, how often the laser zaps, how long a repair takes - is in the
D block at the top of scripts/defenses.js.)

    DOORS   one row per door level, weakest first. The colony's ants put the door in the doorway at the bottom
            of the nest's stair, between the tunnel and the queen's chamber.
    WALLS   one row per wall level. The walls round the queen's chamber and beside the stair turn into this block.
    BITES   how much one bite of each raider takes off a door
    STICKY / ACID / PEBBLES / WIRE   the four traps (further down): sticky goo on the tunnel steps, acid
            sprayers beside the nest hole, pebble pockets in the tunnel ceiling, barbed wire round the hole
"""

DOOR_KEY = "door"       # the shop.py UPGRADES rows these tables belong to
WALLS_KEY = "walls"

# hp     how much chewing the door takes before it breaks (one raider ant bite = 2, see BITES)
# zap    damage to every enemy touching the door, each time it zaps (0 = it doesn't zap)
# light  how brightly the door glows (0-15)
# main / dark / light_c / window   colours of the door's picture
DOORS = [
    {"key": "iron", "name": "Iron Door", "block": "ants:door_iron", "hp": 40, "zap": 0, "light": 0,
     "main": "c9cdd2", "dark": "7d838b", "light_c": "eef1f4", "window": "30343a"},
    {"key": "gold", "name": "Gold Door", "block": "ants:door_gold", "hp": 80, "zap": 0, "light": 0,
     "main": "f2c230", "dark": "b07d12", "light_c": "fff0a0", "window": "2a3a55"},
    {"key": "diamond", "name": "Diamond Door", "block": "ants:door_diamond", "hp": 140, "zap": 0, "light": 3,
     "main": "5fe0d8", "dark": "279a96", "light_c": "d8fffb", "window": "1d5f6e"},
    # the laser door is a grid of beams, not a plate: beam = the beams, glow = their bright middle
    {"key": "laser", "name": "Laser Door", "block": "ants:door_laser", "hp": 200, "zap": 2, "light": 10,
     "main": "4a4f5c", "dark": "2b2e37", "light_c": "8c93a3", "window": "ff2d55", "beam": "ff2d55", "glow": "ffd0da"},
]

# slow    raiders need this many times longer to dig through the walls into the nest
# solid   True = nobody digs through at all while the door still stands: raiders have to go to the door
# mine    seconds a player needs to dig one block out with bare jaws (packed mud takes about 1.5)
# light   how brightly the wall glows (0-15)
# main / dark / light_c   colours of the block
WALLS = [
    {"key": "stone", "name": "Stone Walls", "block": "ants:wall_stone", "slow": 2, "solid": False, "mine": 3, "light": 0,
     "main": "8d8f93", "dark": "5f6166", "light_c": "b4b6ba"},
    {"key": "iron", "name": "Iron Walls", "block": "ants:wall_iron", "slow": 3, "solid": False, "mine": 6, "light": 0,
     "main": "c9cdd2", "dark": "8e949c", "light_c": "eef1f4"},
    {"key": "crystal", "name": "Crystal Walls", "block": "ants:wall_crystal", "slow": 5, "solid": True, "mine": 10, "light": 5,
     "main": "a8dcf0", "dark": "5d9fc4", "light_c": "f0fbff"},
]

# What one bite at the door takes off it. Beetles BASH (it is called Beetle Bash for a reason) and the two
# boss animals would smash a door in a few blows, if one ever got down the tunnel.
BITES = {
    "ants:ant": 2,
    "minecraft:spider": 2,
    "minecraft:cave_spider": 1,
    "ants:beetle": 5,
    "ants:antlion": 15,
    "ants:anteater": 15,
}
BITE_OTHER = 2      # any other raider
BITE_KING = 10      # the Beetle King


# ---- TRAPS: three more rows of the Defenses page (scripts/traps.js makes them work) ---------------------------
# All three are things real ants do: some plug the way in with sticky stuff, wood ants SPRAY formic acid at
# whatever attacks the nest, and desert ants drop little stones on enemies at their nest hole.
# How often things are looked at, how close is "close" etc. is in the T block at the top of scripts/traps.js.
STICKY_KEY = "sticky"
ACID_KEY = "acid"
PEBBLE_KEY = "pebbles"

# STICKY TRAPS: a puddle of goo on every step of the nest tunnel. You and your ants walk through it as if it
# was not there; enemies get stuck in it.
# slow   how slow an enemy standing in the goo gets (Slowness level: 2 = a third slower, 4 = more than half)
# hold   seconds the goo holds an enemy completely still when it first steps in (0 = never)...
# rest   ...and seconds before the same enemy can be held again
# main / dark / shine   colours of the goo
STICKY = [
    {"key": "sap", "name": "Sticky Sap", "block": "ants:goo_sap", "slow": 2, "hold": 0, "rest": 0,
     "main": "d98a1f", "dark": "a65e10", "shine": "ffd27a"},
    {"key": "honey", "name": "Honey Glue", "block": "ants:goo_honey", "slow": 4, "hold": 0, "rest": 0,
     "main": "f2b632", "dark": "c7861a", "shine": "fff0b0"},
    {"key": "silk", "name": "Spider Silk", "block": "ants:goo_silk", "slow": 4, "hold": 2, "rest": 6,
     "main": "eef0f4", "dark": "b9bec8", "shine": "ffffff"},
]

# ACID SPRAYERS: little acid tanks on the mound beside the nest hole. They squirt at enemies on the ground
# round the nest (raiders, rival ants, monsters; never you, your ants, villagers or animals).
# turrets  how many (1 = left of the hole, 2 = both sides)
# range    blocks   damage  per squirt   every  seconds between two squirts of one sprayer
# poison   seconds of Poison a squirt gives (0 = none)   splash  blocks round the target that get splashed too
# light    glow of the acid (0-15)   main / dark / acid / glow   colours
ACID = [
    {"key": "squirter", "name": "Acid Squirter", "block": "ants:acid_squirter", "turrets": 1, "range": 6, "damage": 2,
     "every": 3, "poison": 0, "splash": 0, "light": 4,
     "main": "a0663a", "dark": "6e4224", "acid": "8de03a", "glow": "e2ff9a"},
    {"key": "sprayer", "name": "Acid Sprayer", "block": "ants:acid_sprayer", "turrets": 2, "range": 8, "damage": 2,
     "every": 2.5, "poison": 3, "splash": 0, "light": 6,
     "main": "c27a43", "dark": "7c4a26", "acid": "7ef03c", "glow": "eaffb0"},
    {"key": "cannon", "name": "Acid Cannon", "block": "ants:acid_cannon", "turrets": 2, "range": 10, "damage": 3,
     "every": 2, "poison": 3, "splash": 2, "light": 8,
     "main": "5b6470", "dark": "343a42", "acid": "6dff40", "glow": "f0ffc0"},
]

# PEBBLE TRAPS: pockets full of stones in the ceiling of the nest tunnel, just in front of the door. When an
# enemy stands under one, the stones fall on its head and it is too dizzy to chew the door for a moment.
# pockets  how many steps (counted from the door) have a pocket above them (1 or 2: the third step has the lamp)
# damage   per drop   stun  seconds it stands still, dizzy   every  seconds before a pocket is full again
# size     how big the falling stones look   main / dark / stone   colours of the pocket
PEBBLES = [
    {"key": "pebble", "name": "Pebble Drop", "block": "ants:pebble_pocket", "pockets": 1, "damage": 1, "stun": 1,
     "every": 4, "size": 0.08, "main": "8a6a4c", "dark": "5a4430", "stone": "a7a29a"},
    {"key": "rock", "name": "Rock Drop", "block": "ants:rock_pocket", "pockets": 2, "damage": 2, "stun": 1.5,
     "every": 3, "size": 0.14, "main": "7a5c40", "dark": "4c3826", "stone": "8e8a84"},
    {"key": "boulder", "name": "Boulder Drop", "block": "ants:boulder_pocket", "pockets": 2, "damage": 4, "stun": 2,
     "every": 3, "size": 0.22, "main": "6a5038", "dark": "3e2e20", "stone": "77736e"},
]

# BARBED WIRE: a ring of wire on the ground round the nest hole, a block out from the mound (and round the
# guard post in front of the hole). You and your
# ants step through it; an enemy in it gets scratched and slowed down.
# damage  each time it scratches (once every "every" seconds while the enemy stands in the wire)
# slow    Slowness level while in the wire
# zap     extra damage of an electric zap (0 = no zaps); zap_every seconds between two zaps of one enemy,
#         and each zap throws it zap_throw blocks back, away from the nest hole
# main / dark / barb   colours of the wire (electric wire glows: light)
WIRE_KEY = "wire"
WIRE = [
    {"key": "barbed", "name": "Barbed Wire", "block": "ants:wire_barbed", "damage": 1, "every": 1, "slow": 1,
     "zap": 0, "zap_every": 0, "zap_throw": 0, "light": 0, "main": "8a8f96", "dark": "5a5f66", "barb": "b5bac2"},
    {"key": "razor", "name": "Razor Wire", "block": "ants:wire_razor", "damage": 2, "every": 1, "slow": 2,
     "zap": 0, "zap_every": 0, "zap_throw": 0, "light": 0, "main": "c9d0d8", "dark": "8a929c", "barb": "ffffff"},
    {"key": "electric", "name": "Electric Wire", "block": "ants:wire_electric", "damage": 2, "every": 1, "slow": 2,
     "zap": 3, "zap_every": 3, "zap_throw": 3, "light": 6, "main": "e8c84a", "dark": "8a7420", "barb": "8ff8ff"},
]
