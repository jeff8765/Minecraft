"""Shack upgrades you buy with Sand Dollars at the Shack Desk. Change prices and wording here, then run
`python tools/make_ocean.py` and deploy.

Each upgrade has one price per level ("prices": [level 1, level 2, ...]) and a line saying what each level does.

2026-12-14 (the family: "add some more upgrades"): the Fishing Net and the Harpoon got two more levels each (what a
level does: catches.py NET["better"], dive_gen.py HARPOON["better"]), and four new upgrades came - Double Hooks,
Chum Bucket, Treasure Magnet and Crew Training (their numbers: HOOKS, CHUM, MAGNET, TRAINING at the end of this file;
their pictures: shack_gen.py; what they do: scripts/perks.js, scripts/chum.js).
"""

UPGRADES = [
    {"key": "net", "name": "Fishing Net", "icon": "textures/ocean/items/fishing_net",
     "prices": [40, 250, 700],
     "says": ["The Tool Stand gets a Fishing Net. Throw it into the sea to scoop up shrimp, starfish, seahorses and more!",
              "A Big Net: you can throw it half as far again, it comes up empty much less often, and it is ready "
              "to throw again sooner.",
              "A Giant Net: it reaches twice as far as the first net, hardly ever comes up empty, is ready again "
              "in no time - and now and then it scoops up TWO creatures at once!"]},
    {"key": "rod", "name": "Better Rod", "icon": "textures/items/fishing_rod_uncast",
     "prices": [60, 250, 800],
     "says": ["Rods from the Tool Stand get Lure I and Luck of the Sea I: faster bites, rarer fish.",
              "Lure II and Luck of the Sea II.",
              "Lure III and Luck of the Sea III: the best rod there is!"]},
    {"key": "hooks", "name": "Double Hooks", "icon": "textures/ocean/items/up_hooks",
     "prices": [200, 600, 1500],
     "says": ["Two hooks on every fishing line: now and then (1 time in 5) you reel in TWO catches at once!",
              "Sharper hooks: two at once about 1 time in 3.",
              "The best hooks there are: two at once every other time you reel in!"]},
    {"key": "traps", "name": "Crab Traps", "icon": "textures/ocean/items/crab_trap",
     "prices": [75, 300, 800],
     "says": ["The Tool Stand gives you 3 Crab Traps. Put them in the water and come back later for crabs and lobsters.",
              "6 Crab Traps, and they fill up faster.",
              "10 Crab Traps, and they fill up even faster."]},
    {"key": "harpoon", "name": "Harpoon", "icon": "textures/ocean/items/harpoon",
     "prices": [120, 450, 1200],
     "says": ["The Tool Stand gets a Harpoon. Use it to shoot - even underwater! A tuna, shark or sardine school you "
              "hit is your catch.",
              "A Quick Harpoon: it is ready to shoot again sooner, the bolt flies faster, and a near miss counts - "
              "little fish are easier to hit.",
              "A Master Harpoon: the quickest to shoot again, the fastest bolt, and it catches a creature the bolt "
              "only just brushes past."]},
    {"key": "dive", "name": "Diving Gear", "icon": "textures/ocean/items/diving_helmet",
     "prices": [200],
     "says": ["The Tool Stand gets Diving Gear: a Diving Helmet (breathe and see underwater), Flippers (swim fast) "
              "and a Wetsuit (safe from bumps)."]},
    {"key": "chum", "name": "Chum Bucket", "icon": "textures/ocean/items/up_chum",
     "prices": [300, 800, 2000],
     "says": ["Fish snacks for the sea! Every few minutes while you are by the sea or out on it, a RARE creature "
              "(Rare or better) swims up close to you - follow the sparkles and catch it with the harpoon, or just "
              "watch it.",
              "Tastier snacks: a rare creature comes to see you much more often.",
              "The tastiest snacks on the coast: a rare creature swims up about every minute and a half!"]},
    {"key": "crew_boat", "name": "Crew Boat", "icon": "textures/ocean/items/crew_boat",
     "prices": [300],
     "says": ["A blue rowing boat for your workers, tied up by the end of the dock. Tap a worker and send them out "
              "to sea in it: out there they catch the big ones that never come near the dock!"]},
    {"key": "training", "name": "Crew Training", "icon": "textures/ocean/items/up_training",
     "prices": [200, 600, 1500],
     "says": ["Fishing lessons for your workers: every worker catches a quarter faster.",
              "More lessons: every worker catches half as fast again.",
              "Master fishers! Every worker catches three quarters faster than an untrained one."]},
    {"key": "restaurant", "name": "Fish Restaurant", "icon": "textures/ocean/items/fish_sandwich",
     "prices": [400],
     "says": ["A restaurant on its own deck next to the shack! Take the cooking tools from the Kitchen Rack, flip the "
              "sign to OPEN, and cook what your customers order: mash, peel, grill and stir. They pay well!"]},
    # Sea Garden: how many plants each level allows and how fast they grow are in farm_gen.py GARDEN (one row a level)
    {"key": "garden", "name": "Sea Garden", "icon": "textures/ocean/items/sea_grapes",
     "prices": [150, 500, 1200],
     "says": ["The Tool Stand gets a Seed Box: cuttings of Seaweed, Sea Lettuce, Sea Grapes, Nori and Giant Kelp. "
              "Plant them on the sea floor (up to 8 plants), watch them grow, tap them to pick them!",
              "Room for 16 sea plants, and the Seed Box gets the special ones: Wakame (cold seas), Dulse (deep water), "
              "Mermaid's Wineglass (warm seas) and Sea Beans (on the beach, by the water).",
              "Room for 24 sea plants, and they all grow faster."]},
    # Lucky Charm: what every level adds is in catches.py CHARM (the game: scripts/luck.js)
    {"key": "luck", "name": "Lucky Charm", "icon": "textures/items/rabbit_foot",
     "prices": [250, 600, 1200, 2500, 5000],
     "says": ["A lucky charm hangs in the shack: rarer fish and sea creatures turn up more often for everyone - on "
              "rods, in nets and crab traps, for your workers, and swimming in the sea. The rarer the tier, the more "
              "it helps!",
              "Even luckier! Rare, Epic and Legendary creatures come more often still - and the Mythical ones and "
              "better most of all.",
              "Luckier again: the super-rare tiers (Mythical and better) now come more than twice as often as with "
              "no charm.",
              "So lucky! A Legendary comes nearly twice as often as with no charm, the super-rare tiers more than "
              "three times.",
              "The luckiest shack on the sea: a Legendary twice as often as with no charm, the super-rare tiers four "
              "times or more - and the Godly ones gain the most of all!"]},
    {"key": "magnet", "name": "Treasure Magnet", "icon": "textures/ocean/items/up_magnet",
     "prices": [250, 700, 1800],
     "says": ["A strong magnet on your line, your net, your traps and your harpoon: now and then a catch comes up "
              "with TREASURE - an old coin, a message in a bottle, a lost coin purse, even a pirate's chest. The "
              "Sand Dollars go straight into the shack's money jar!",
              "A stronger magnet: treasure comes up more often.",
              "The strongest magnet: treasure with about every seventh catch!"]},
    {"key": "market", "name": "Market Stall", "icon": "textures/items/emerald",
     "prices": [400, 1200],
     "says": ["Fish and sea plants sell for 25% more at the Fish Crate.", "Fish and sea plants sell for 50% more."]},
    {"key": "lighthouse", "name": "Lighthouse", "icon": "textures/blocks/sea_lantern",
     "prices": [2000],
     "says": ["Build a tall lighthouse next to the shack! Your workers catch 50% more, and rare fish bite more at night."]},
    # Aquarium: what visitors pay and how much they like it are in aquarium_gen.py (A, LIKE, STARS)
    {"key": "aquarium", "name": "Aquarium", "icon": "textures/ocean/items/clownfish",
     "prices": [2500],
     "says": ["An aquarium next to the shack, with three big glass tanks and a slide for kids! Put the fish and sea "
              "creatures you catch in the tanks, and visitors come to look - the more they like it, the more they pay."]},
    # Water Park: its own upgrades, what guests pay and where it is built are in waterpark_gen.py / waterpark_plan.py
    {"key": "waterpark", "name": "Water Park", "icon": "textures/ocean/items/up_waterpark",
     "prices": [4000],
     "says": ["A water park on stilts off the end of the dock: a Ferris wheel with a sprinkler over every seat, and a "
              "Dolphin Lagoon where you can ride friendly dolphins. Guests come and pay - and the Water Park Desk has "
              "upgrades of its own."]},
]

# Workers: hiring one costs this much (more for each one you already have). Every new worker also needs a Fishing
# Kit, bought at the Shack Desk for "kit" Sand Dollars. "most" = the biggest crew you can have.
# (There used to be a Bunk Room upgrade: workers needed beds. A world that bought it keeps its Bunk Room.)
# Workers' tools (fishing rod, harpoon, crab trap) and their Crew Boat: tools/ocean/workers_gen.py TOOLS, CREW_BOAT.
HIRE = {"price": 50, "more_each": 25, "kit": 30, "most": 6}
# Market Stall: how much more fish sell for at each level (0 = no stall yet).
MARKET = [1.0, 1.25, 1.5]

# ---- the upgrades of 2026-12-14. Every list has one number per level, starting with level 0 (not bought).
# Double Hooks: the chance that a rod catch is two at once (the second is rolled like the first, and counts like it).
HOOKS = [0, 0.2, 0.35, 0.5]
# Crew Training: how many times as fast the workers catch (on top of the Lighthouse's 1.5).
TRAINING = [1.0, 1.25, 1.5, 1.75]
# Treasure Magnet: the chance that a catch YOU make (rod, net, crab trap, harpoon - not the workers') brings treasure
# up with it, and what the treasure can be: "weight" = how often compared with the others, "pay" = Sand Dollars
# (from, to), "big" = everybody hears about it.
MAGNET = {
    "chance": [0, 0.06, 0.1, 0.15],
    "finds": [
        {"name": "an old coin", "weight": 50, "pay": [5, 10]},
        {"name": "a message in a bottle", "weight": 30, "pay": [12, 25]},
        {"name": "a lost coin purse", "weight": 15, "pay": [30, 60]},
        {"name": "a pirate's treasure chest", "weight": 4, "pay": [150, 300], "big": True},
    ],
}
# Chum Bucket: a rare creature swims up close to a player who is by the sea or out on it.
#   every    seconds between two visits for one player (give or take a quarter)
#   rarity   never commoner than this tier (3 = Rare). Which kind comes is rolled like a catch: by the tiers' weights
#            (catches.py RARITY) and the Lucky Charm - so mostly Rare ones, now and then an Epic or a Legendary, and
#            once in a long while one of the super-rare tiers. Deep-water creatures only over deep water, night
#            creatures only at night (the same rules as everywhere else).
#   near     how far from the player it turns up (from, to: blocks), `under` = how far under the surface (from, to)
#   most     no new visitor while this many earlier ones are still swimming near the player
#   sparkle  seconds its sparkles show where it is; `floor` = a creature that crawls only comes where the sea floor
#            is at most this far below the player (or it would sit in the dark where nobody finds it)
#   shack    not inside the shack's own square plus this many blocks (tanks, the basement, the restaurant)
CHUM = {"every": [0, 240, 150, 90], "rarity": 3, "near": [7, 13], "under": [1, 4], "most": 3, "sparkle": 30,
        "floor": 16, "retry": 10, "shack": 2}
