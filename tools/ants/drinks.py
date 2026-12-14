"""THE table of drinks. Change things here, then run  python tools/make_ants.py.
(The generator that reads this table is drinks_gen.py; the script side is scripts/drinks.js.)

The Drink Room, a colony upgrade in the Ant Shop, is where you KEEP drinks (a cooler that holds D.HOLDS,
in the D block at the top of scripts/drinks.js). Buying it also makes villagers, picnics and the Burger Bar
share drinks. Its PRICE is with all the other prices, in shop.py (UPGRADES, the row called "drink_room").

No real brands here: the cola is just "Cola".

Twelve drinks: cola, orange juice, apple juice, lemonade, berry smoothie, chocolate milk, cranberry juice,
soy milk, almond milk, clementine juice, strawberry juice, strawberry milk.
"""

# In every row:
#   name      what the item is called
#   food      what one is worth to the colony's food store (bread is 5, an apple 4)
#   hunger    half drumsticks it fills when YOU drink it
#   weight    how often villagers / picnics give it, compared with the others (3 = three times as often as 1)
#   effect    the little boost it gives: a Minecraft effect name...
#   level     ...how strong (1 = I, 2 = II, 3 = III)...
#   seconds   ...and for how long
#   say       the line that pops up when you drink it
#   about     the same in a few words, for the Ant Guide
#   can       the colour of this drink where it stands in the Drink Cooler block (the first four rows)
# (Some ants already have a boost all the time: bulldog ants Jump Boost II, carpenter ants Haste II,
#  honeypot ants Regeneration I. A drink has to be one level higher than that or they feel nothing.)
DRINKS = [
    {"key": "cola", "name": "Cola", "food": 3, "hunger": 1, "weight": 3,
     "effect": "jump_boost", "level": 3, "seconds": 8,
     "say": "FIZZ! The bubbles make you jump super high!", "about": "fizzy: jump super high", "can": "5a2f1a"},
    {"key": "orange_juice", "name": "Orange Juice", "food": 4, "hunger": 2, "weight": 3,
     "effect": "regeneration", "level": 2, "seconds": 5,
     "say": "Fresh! You feel much better.", "about": "heals you a little", "can": "f58a1f"},
    {"key": "apple_juice", "name": "Apple Juice", "food": 4, "hunger": 2, "weight": 3,
     "effect": "haste", "level": 3, "seconds": 12,
     "say": "Apple power! You dig super fast.", "about": "dig faster", "can": "d9b83a"},
    {"key": "lemonade", "name": "Lemonade", "food": 6, "hunger": 1, "weight": 2,
     "effect": "speed", "level": 2, "seconds": 10,
     "say": "Sweet and SOUR! Your legs go zoom!", "about": "run fast", "can": "f8e64a",
     "made_from": ["ants:lemon", "minecraft:sugar"]},
    {"key": "berry_smoothie", "name": "Berry Smoothie", "food": 5, "hunger": 3, "weight": 2,
     "effect": "absorption", "level": 1, "seconds": 30,
     "say": "Berry strong! Two extra hearts for a while.", "about": "two extra hearts", "can": "b0408f"},
    {"key": "chocolate_milk", "name": "Chocolate Milk", "food": 5, "hunger": 3, "weight": 2,
     "effect": "strength", "level": 1, "seconds": 12,
     "say": "Choco power! You bite harder.", "about": "bite harder", "can": "8a5a36"},
    # (cranberries grow in bogs, and farmers flood the fields to pick them: hence the swimming)
    {"key": "cranberry_juice", "name": "Cranberry Juice", "food": 4, "hunger": 2, "weight": 2,
     "effect": "water_breathing", "level": 1, "seconds": 30,
     "say": "Bog power! You can breathe under water for a while.", "about": "breathe under water", "can": "a3122b",
     "made_from": ["ants:cranberry", "ants:cranberry"]},
    {"key": "soy_milk", "name": "Soy Milk", "food": 4, "hunger": 2, "weight": 2,
     "effect": "night_vision", "level": 1, "seconds": 30,
     "say": "Smooth and creamy! You can see in the dark tunnels.", "about": "see in the dark", "can": "efe6c8"},
    {"key": "almond_milk", "name": "Almond Milk", "food": 4, "hunger": 2, "weight": 2,
     "effect": "slow_falling", "level": 1, "seconds": 15,
     "say": "Light as a feather! You float down gently.", "about": "float down gently", "can": "d9b48a"},
    {"key": "clementine_juice", "name": "Clementine Juice", "food": 4, "hunger": 2, "weight": 2,
     "effect": "health_boost", "level": 1, "seconds": 30,
     "say": "Vitamin power! You get two extra hearts for a while.", "about": "two more hearts to fill", "can": "ff9a2e",
     "made_from": ["ants:clementine"]},
    {"key": "strawberry_juice", "name": "Strawberry Juice", "food": 6, "hunger": 2, "weight": 2,
     "effect": "fire_resistance", "level": 1, "seconds": 20,
     "say": "Red hot! Fire and lava can't burn you for a while.", "about": "fire can't burn you", "can": "e02a35",
     "made_from": ["ants:strawberry", "ants:strawberry"]},
    {"key": "strawberry_milk", "name": "Strawberry Milk", "food": 5, "hunger": 3, "weight": 2,
     "effect": "resistance", "level": 1, "seconds": 20,
     "say": "Pink and creamy! Strong bones: bites hurt less.", "about": "bites hurt less", "can": "f7a8c4"},
]
# A drink may also have
#   made_from  a crafting recipe (any shape, these things anywhere in the grid; makes one). The fruit juices
#              have one (cranberry, clementine, strawberry juice, and lemonade = lemon + sugar): the fruit grows
#              in the wild (tools/ants/fruit.py), so you can make them before your colony has a Drink Room.
#              A juice is worth the same food as the fruit it is made from (2 cranberries 4, 2 strawberries 6,
#              lemon 4 + sugar 2 = lemonade 6).

DRINK_SECONDS = 1.2      # how long it takes to drink one
STACK = 16               # how many fit in one inventory slot
COOLER_SHOWS = 4         # the Drink Cooler block can show this many drinks standing in the ice (0 to 4)

UPGRADE_KEY = "drink_room"    # the row in shop.py UPGRADES that unlocks all this
