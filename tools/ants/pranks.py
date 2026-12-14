"""Prankster Points and the Prankster Shop: THE one place for prank tool prices and numbers.

Change a number here, run  python tools/make_ants.py  and put the add-on back in the game.
(The tool items, their pictures, the two prank blocks and scripts/pranks_table.js are built from
this file by tools/ants/pranks_gen.py. How the tools work is scripts/pranks.js; how many points a
snack is worth and the "not again so soon" waiting times are in the PR block at the top of that file.)

Prankster Points are NOT Ant Points: a separate wallet, earned only by pranking villagers and
snatching their snacks, spent only in the Prankster Shop.

    CURRENCY    what the points are called everywhere
    TOOLS       the prank tools, cheapest first. Each has ONE level (no upgrades).
    SNACKS      what a villager can lose to a snatcher or a sneeze
"""

CURRENCY = "Prankster Points"

# In every tool:
#   key       short name used by commands (/scriptevent ants:prank buy cushion); the item is ants:prank_<key>
#   price     Prankster Points (0 = free)
#   cooldown  seconds before the tool can be used again
#   points    Prankster Points for each villager it pranks (the PR block says how often one villager pays)
#   text      one short line shown on the item and in the shop (46 letters at most)
#   about     what the shop page says about it (any length)
#   every other number is read by scripts/pranks.js (see each tool's note)
TOOLS = [
    # reach = how far away the villager may be (blocks)
    {"key": "snatcher", "name": "Snack Snatcher", "price": 0, "cooldown": 1, "points": 0, "reach": 4,
     "text": "Snatch a snack from BEHIND a villager.",
     "about": "A grabby hand on a stick. Creep up behind a villager, point at it and use the snatcher: "
              "you grab its snack! If the villager is looking at you, it catches you and keeps its snack. "
              "(Without the snatcher: sneak behind a villager and tap it with an empty hand.)"},
    # most = how many cushions you can have out at once (a new one takes the place of your oldest),
    # radius = how close a villager has to come to sit on it, seconds = how long it lies there
    {"key": "cushion", "name": "Whoopee Cushion", "price": 5, "cooldown": 2, "points": 2,
     "most": 2, "radius": 0.9, "seconds": 300, "jump": 0.5,
     "text": "Put it down. Villagers who step on it: TOOT!",
     "about": "Use it on the ground where villagers walk. When one steps on it: TOOT! The villager jumps "
              "in surprise. It works again and again for 5 minutes (you can have 2 out at once)."},
    # radius = villagers this close to you jump, jump = how high
    {"key": "popper", "name": "Confetti Popper", "price": 12, "cooldown": 4, "points": 1,
     "radius": 6, "jump": 0.45,
     "text": "BANG! Confetti! Villagers near you jump.",
     "about": "Pull the string: BANG! A shower of confetti, and every villager within 6 blocks jumps."},
    # reach = how far away the villager may be, jump = the little hop of the sneeze
    {"key": "sneeze", "name": "Sneezing Powder", "price": 20, "cooldown": 5, "points": 3,
     "reach": 5, "jump": 0.25,
     "text": "Puff at a villager: ACHOO! It drops a snack.",
     "about": "Point at a villager and puff. ACHOO! It sneezes so hard it drops a snack. Pick it up!"},
    # radius = villagers this close to the spider get scared, seconds = how long it lies there,
    # run = how hard they run away, most = spiders out at once
    {"key": "spider", "name": "Fake Spider", "price": 30, "cooldown": 3, "points": 3,
     "most": 1, "radius": 3, "seconds": 60, "run": 0.9,
     "text": "Put it down. Villagers yell EEK! and run away.",
     "about": "A rubber spider. Put it on the ground: every villager that comes within 3 blocks yells EEK! "
              "and runs away. It is only rubber, so it never bites. It stays for a minute."},
    # radius = how far the stink spreads, seconds = how long the cloud stays, run = how hard they run away
    {"key": "stink", "name": "Stink Bomb", "price": 45, "cooldown": 8, "points": 2,
     "radius": 5, "seconds": 6, "run": 0.8,
     "text": "A green stink cloud. Villagers run away!",
     "about": "Throw it a few blocks in front of you: a big green cloud of stink! Villagers hold their noses "
              "and run away from it until it clears (6 seconds)."},
]

# id, short name (said by the villager: "Hey! My cookie!"), how often (bigger = more often), and
# drop: False = never dropped on the ground (villagers pick bread, carrots and potatoes straight back up)
SNACKS = [
    {"id": "minecraft:cookie", "name": "cookie", "weight": 10},
    {"id": "minecraft:apple", "name": "apple", "weight": 10},
    {"id": "minecraft:bread", "name": "bread", "weight": 8, "drop": False},
    {"id": "minecraft:melon_slice", "name": "melon", "weight": 6},
    {"id": "minecraft:sweet_berries", "name": "berries", "weight": 6},
    {"id": "minecraft:baked_potato", "name": "potato", "weight": 5},
    {"id": "minecraft:carrot", "name": "carrot", "weight": 4, "drop": False},
    {"id": "minecraft:pumpkin_pie", "name": "pie", "weight": 2},
    {"id": "minecraft:cake", "name": "cake", "weight": 1},
    # snacks from other parts of the add-on (skipped quietly if that part is missing)
    {"id": "ants:strawberry", "name": "strawberry", "weight": 3},
    {"id": "ants:toast", "name": "toast", "weight": 3},
    {"id": "ants:bacon", "name": "bacon", "weight": 2},
    {"id": "ants:sausage", "name": "sausage", "weight": 2},
]
