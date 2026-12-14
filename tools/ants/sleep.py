"""Sleep: the Zz bar, the Resting Room and comfy beds. Change things here, then run  python tools/make_ants.py.
(The generator that reads this file is sleep_gen.py; the script side is scripts/sleep.js.)

Where each number lives:
    how fast you get sleepy, when the warnings come, how much it hurts at zero, how fast you rest
                    -> the SL block at the top of scripts/sleep.js
    the PRICES of the Resting Room and of Comfy Beds, and how much faster comfy beds are
                    -> shop.py (UPGRADES, the rows called "rest_room" and "comfy_bed")
    what the leaf bed and the firefly jar look like, and what the three kinds of bed are called
                    -> this file
"""

ROOM_KEY = "rest_room"      # the row in shop.py UPGRADES that digs the Resting Room (for the whole colony)
COMFY_KEY = "comfy_bed"     # the row in shop.py UPGRADES that makes beds comfy (for the player who buys it)

BED = "ants:leaf_bed"           # the soft bed in the Resting Room
JAR = "ants:firefly_jar"        # its dim little lamp
JAR_LIGHT = 9                   # how bright the jar is (a torch is 14, a froglight 15)

# What a bed is called (and what is on it) at each comfy level: 0 = nothing bought yet.
# The leaf bed block shows it: its "ants:comfy" state is 0, 1 or 2.
BEDS = [
    {"name": "Leaf Bed", "has": "a soft pile of leaves and moss"},
    {"name": "Comfy Bed", "has": "a soft petal pillow"},
    {"name": "Super Comfy Bed", "has": "a petal pillow and a warm blanket"},
]

# Colours (hex) of the leaf bed and the jar.
COLORS = {
    "leaf": "3f8f3a", "leaf_dark": "2c6b2c", "leaf_light": "63b04e",     # the rim of curled leaves
    "moss": "6aa84f", "moss_light": "8cc66a",                             # the mattress
    "pillow": "f7d9e6", "pillow_shade": "e8b4cc",                         # a pink petal pillow
    "blanket": "e8a13a", "blanket_shade": "c9822a", "blanket_dot": "f6d26a",   # an autumn-leaf blanket
    "glass": "bfe3ea", "lid": "7a5a3a", "glow": "f6f08a", "glow_dim": "b9c95a",
}
