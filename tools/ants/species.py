"""The ten ants you can be. Everything else (models, skins, stats, item names) is built from this
table by tools/make_ants.py, so this is THE place to change how an ant looks or how strong it is.

    scale   how big the ant is next to a normal player (1.0 = human size)
    health  hit points (a normal player has 20 = 10 hearts)
    speed   walking speed (a normal player is 0.10)
    attack  bite damage with an empty hand (a normal player does 1)
    armor   how much damage the shell blocks, 0-4 (each point = Resistance level, about 20%)
    cooldown  seconds between uses of the special power
    shape   body part sizes in model pixels (16 pixels = 1 block at scale 1.0): (wide, tall, long)
    colors  hex colours for each body part
"""

DEFAULT_SHAPE = {
    "head": (5, 5, 5), "thorax": (4, 4, 7), "abdomen": (6, 6, 9),
    "mandible": 2,          # how long the jaws are
    "mandible_angle": 18,   # + = jaws closed inward, - = jaws wide open
    "antenna": 5, "eye": 0,  # eye 0 = painted on; 2 or 3 = big bulging eyes that size
    "femur": 5, "stinger": 1,
}

SPECIES = [
    {
        "id": 1, "key": "ghost", "name": "Ghost Ant",
        "scale": 0.24, "health": 12, "speed": 0.15, "attack": 2, "armor": 0, "cooldown": 20,
        "power": "Ghost Fade",
        "power_text": "Turn invisible and super fast for 8 seconds.",
        "passive": "Tiny and very fast. Monsters have a hard time spotting you.",
        "fact": "Real ghost ants have see-through legs and tummies, so they seem to vanish!",
        "shape": {"head": (4, 4, 4), "thorax": (3, 3, 6), "abdomen": (5, 5, 7), "mandible": 1, "antenna": 5, "femur": 4},
        "colors": {"head": "3b2a20", "thorax": "4a3528", "abdomen": "ece6d2", "band": "d9d0b6", "legs": "f1ead8",
                   "mandible": "6b4a30", "eye": "0c0c0c", "antenna": "e2d9c0"},
    },
    {
        "id": 2, "key": "bulldog", "name": "Bulldog Ant",
        "scale": 0.46, "health": 28, "speed": 0.11, "attack": 6, "armor": 1, "cooldown": 8,
        "power": "Bulldog Leap",
        "power_text": "Leap a long way forward. Your next bites hit extra hard.",
        "passive": "Big, strong and a great jumper.",
        "fact": "Bulldog ants have huge eyes and can jump at things that bother them.",
        "shape": {"head": (6, 5, 6), "mandible": 5, "mandible_angle": 8, "eye": 2, "abdomen": (6, 6, 9), "stinger": 2},
        "colors": {"head": "8a2f18", "thorax": "9a3a1c", "abdomen": "1e1a1a", "band": "332b2b", "legs": "b5651d",
                   "mandible": "e3b440", "eye": "0c0c0c", "antenna": "b5651d"},
    },
    {
        "id": 3, "key": "green", "name": "Green Ant",
        "scale": 0.32, "health": 18, "speed": 0.12, "attack": 3, "armor": 1, "cooldown": 10,
        "power": "Acid Spray",
        "power_text": "Spray stinging acid at everything in front of you.",
        "passive": "Your bite poisons enemies.",
        "fact": "Green-head ants shine like metal: green, blue and purple all at once.",
        "shape": {},
        "colors": {"head": "22a35a", "thorax": "2b8f6a", "abdomen": "187a4c", "band": "6a3fa0", "legs": "184d33",
                   "mandible": "0f3d27", "eye": "101010", "antenna": "184d33"},
    },
    {
        "id": 4, "key": "army", "name": "Army Ant",
        "scale": 0.34, "health": 20, "speed": 0.13, "attack": 4, "armor": 1, "cooldown": 45,
        "power": "Call the Swarm",
        "power_text": "Five soldier ants rush in and fight beside you for 30 seconds.",
        "passive": "Never alone: the swarm is always close by.",
        "fact": "Army ants never build a nest. They march, and make a living tent out of their own bodies.",
        "shape": {"head": (7, 6, 6), "mandible": 4, "mandible_angle": 30},
        "colors": {"head": "c9772e", "thorax": "8a4b22", "abdomen": "5c3218", "band": "7a4420", "legs": "7a4420",
                   "mandible": "f0d9a0", "eye": "2a1a10", "antenna": "8a4b22"},
    },
    {
        "id": 5, "key": "weaver", "name": "Weaver Ant",
        "scale": 0.32, "health": 18, "speed": 0.12, "attack": 3, "armor": 0, "cooldown": 4,
        "power": "Silk Glue",
        "power_text": "Weave a leaf bridge where you look. Sneak and use it to glue a monster in sticky silk.",
        "passive": "Your bite is sticky: enemies you bite slow right down.",
        "fact": "Weaver ants pull leaves together and glue them with silk to build nests in the trees.",
        "shape": {"thorax": (3, 4, 8), "abdomen": (5, 5, 7), "femur": 6, "antenna": 6},
        "colors": {"head": "d98a2b", "thorax": "d07f25", "abdomen": "6bbf3a", "band": "4e9a28", "legs": "c9772e",
                   "mandible": "8a4b12", "eye": "1a1208", "antenna": "c9772e"},
    },
    {
        "id": 6, "key": "dinosaur", "name": "Dinosaur Ant",
        "scale": 0.42, "health": 26, "speed": 0.11, "attack": 5, "armor": 2, "cooldown": 14,
        "power": "Ancient Roar",
        "power_text": "A roar from the age of dinosaurs blasts enemies away and leaves them weak.",
        "passive": "You can see in the dark.",
        "fact": "Dinosaur ants are living fossils. They hunt alone on cold nights with their big eyes.",
        "shape": {"eye": 3, "mandible": 3, "mandible_angle": 12, "stinger": 2},
        "colors": {"head": "d9a441", "thorax": "cf9a3a", "abdomen": "b9822c", "band": "8f6220", "legs": "e2b866",
                   "mandible": "7a5416", "eye": "0c0c0c", "antenna": "e2b866"},
    },
    {
        "id": 7, "key": "trapjaw", "name": "Trap-Jaw Ant",
        "scale": 0.34, "health": 18, "speed": 0.12, "attack": 4, "armor": 0, "cooldown": 6,
        "power": "Jaw Snap",
        "power_text": "Snap at an enemy to send it flying. Look down and snap to launch yourself into the air!",
        "passive": "Your bites knock enemies back.",
        "fact": "A trap-jaw ant's jaws snap shut faster than almost anything else in the animal world.",
        "shape": {"head": (5, 4, 7), "mandible": 5, "mandible_angle": -78},
        "colors": {"head": "6a4428", "thorax": "573822", "abdomen": "33221a", "band": "4a3222", "legs": "8a6238",
                   "mandible": "d2ac60", "eye": "0c0c0c", "antenna": "8a6238"},
    },
    {
        "id": 8, "key": "bullet", "name": "Bullet Ant",
        "scale": 0.46, "health": 24, "speed": 0.11, "attack": 5, "armor": 1, "cooldown": 12,
        "power": "Bullet Sting",
        "power_text": "The most painful sting in the world. Huge damage to one enemy.",
        "passive": "Big and tough.",
        "fact": "People say a bullet ant sting hurts more than any other insect sting on Earth.",
        "shape": {"head": (6, 6, 6), "thorax": (5, 5, 8), "abdomen": (6, 6, 10), "mandible": 3, "stinger": 3},
        "colors": {"head": "2a1512", "thorax": "3f1c15", "abdomen": "2a1512", "band": "5e2619", "legs": "3f1c15",
                   "mandible": "6e2c1c", "eye": "050505", "antenna": "3f1c15"},
    },
    {
        "id": 9, "key": "carpenter", "name": "Carpenter Ant",
        "scale": 0.38, "health": 22, "speed": 0.12, "attack": 4, "armor": 1, "cooldown": 1,
        "power": "Chew Wood",
        "power_text": "Chew straight through wood, logs, planks and leaves.",
        "passive": "You dig and mine faster.",
        "fact": "Carpenter ants carve smooth tunnels and rooms inside old wood to live in.",
        "shape": {"head": (6, 5, 5), "thorax": (5, 5, 7), "abdomen": (7, 6, 10), "mandible": 3},
        "colors": {"head": "181818", "thorax": "8a2a1a", "abdomen": "181818", "band": "4a4a4a", "legs": "2a1a14",
                   "mandible": "3a3a3a", "eye": "000000", "antenna": "2a1a14"},
    },
    {
        "id": 10, "key": "honeypot", "name": "Honeypot Ant",
        "scale": 0.36, "health": 30, "speed": 0.095, "attack": 2, "armor": 0, "cooldown": 15,
        "power": "Honey Share",
        "power_text": "Share honey: heals and feeds you and every friend nearby.",
        "passive": "You never get hungry, and you slowly heal.",
        "fact": "Honeypot ants fill up with nectar until they are round as a grape, then feed the whole colony.",
        "shape": {"abdomen": (11, 11, 12), "stinger": 0},
        "colors": {"head": "b5651d", "thorax": "a85a18", "abdomen": "f2a81d", "band": "8a5210", "legs": "8a4a14",
                   "mandible": "6a3a0e", "eye": "1a1208", "antenna": "8a4a14"},
    },
]

for _s in SPECIES:
    _s["shape"] = {**DEFAULT_SHAPE, **_s["shape"]}

BY_KEY = {s["key"]: s for s in SPECIES}
KEYS = [s["key"] for s in SPECIES]
