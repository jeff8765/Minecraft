"""THE table of fruit. Change things here, then run  python tools/make_ants.py.
(The generator that reads this table is fruit_gen.py; the script side is scripts/fruit.js.)

Each fruit is an item you can eat or carry home, and a plant it grows on. Tap a ripe plant to pick
it; the fruit grows back. Hold a fruit and tap grass or dirt to plant a new one.
"""

# what a fruit plant can grow on (planting, sprouting near the nest, and in the wild)
SOIL = ["minecraft:grass_block", "minecraft:dirt", "minecraft:podzol", "minecraft:farmland", "minecraft:moss_block",
        "minecraft:dirt_with_roots", "minecraft:mud"]

FRUITS = [
    {
        "key": "strawberry", "name": "Strawberry", "many": "strawberries",
        "plant": "strawberry_plant", "plant_name": "Strawberry Plant", "shape": "low",
        "food": 3,                 # what one is worth to the colony (bread is 5, sweet berries 2)
        "pick": (2, 3),            # how many you get from a ripe plant: from, to
        "hunger": 2,               # half drumsticks it fills when YOU eat it
        "eat_seconds": 0.8,
        "leaf": "3f8f2f", "fruit": "d8232f", "fruit_dots": "f4d35e",
        # where it grows wild (biome tags) and how common: one patch in about this many chunks
        "biomes": ["plains", "forest", "meadow", "flower_forest", "cherry_grove"], "chunks": 14, "patch": 3,
    },
    {
        "key": "blueberries", "name": "Blueberries", "many": "blueberries",
        "plant": "blueberry_bush", "plant_name": "Blueberry Bush", "shape": "bush",
        "food": 2, "pick": (3, 5), "hunger": 1, "eat_seconds": 0.6,
        "leaf": "2f7a3a", "fruit": "3b55c4", "fruit_dots": "6f86e8",
        "biomes": ["taiga", "forest", "birch"], "chunks": 14, "patch": 3,
    },
    {
        "key": "lemon", "name": "Lemon", "many": "lemons",
        "plant": "lemon_tree", "plant_name": "Lemon Tree", "shape": "tree",
        "food": 4, "pick": (1, 2), "hunger": 2, "eat_seconds": 1.2,
        "leaf": "4c9a2a", "fruit": "f5dc3a", "fruit_dots": "fff29a",
        "sour": True,              # eating one makes you zoom for a moment (see F.SOUR_SECONDS in scripts/fruit.js)
        "biomes": ["savanna", "plains"], "chunks": 24, "patch": 2,
    },
    {
        "key": "cranberry", "name": "Cranberry", "many": "cranberries",
        "plant": "cranberry_bush", "plant_name": "Cranberry Bush", "shape": "mat",
        "food": 2, "pick": (3, 5), "hunger": 1, "eat_seconds": 0.6,
        "leaf": "2d6b3f", "fruit": "a3122b", "fruit_dots": "d43a52",
        "biomes": ["swamp", "mangrove_swamp", "taiga"], "chunks": 12, "patch": 4,
    },
    {
        "key": "clementine", "name": "Clementine", "many": "clementines",
        "plant": "clementine_tree", "plant_name": "Clementine Tree", "shape": "tree",
        "food": 4, "pick": (1, 2), "hunger": 3, "eat_seconds": 1.2,
        "leaf": "2e7d32", "fruit": "f58a1f", "fruit_dots": "ffb347",
        "biomes": ["jungle", "forest"], "chunks": 24, "patch": 2,
    },
    {
        "key": "apricot", "name": "Apricot", "many": "apricots",
        "plant": "apricot_tree", "plant_name": "Apricot Tree", "shape": "tree",
        "food": 3, "pick": (2, 3), "hunger": 2, "eat_seconds": 1.0,
        "leaf": "5a9e3a", "fruit": "f4a43a", "fruit_dots": "e8703a",
        "biomes": ["birch", "meadow", "cherry_grove"], "chunks": 20, "patch": 2,
    },
    {
        "key": "guava", "name": "Guava", "many": "guavas",
        "plant": "guava_tree", "plant_name": "Guava Tree", "shape": "tree",
        "food": 4, "pick": (1, 2), "hunger": 3, "eat_seconds": 1.2,
        "leaf": "3d8a3a", "fruit": "b9d65a", "fruit_dots": "f28a9a",
        "biomes": ["jungle", "mangrove_swamp"], "chunks": 22, "patch": 2,
    },
    {
        "key": "mango", "name": "Mango", "many": "mangoes",
        "plant": "mango_tree", "plant_name": "Mango Tree", "shape": "tree",
        "food": 5, "pick": (1, 2), "hunger": 3, "eat_seconds": 1.4,
        "leaf": "2f7a2a", "fruit": "f6b02a", "fruit_dots": "e2502a",
        "biomes": ["savanna", "jungle"], "chunks": 22, "patch": 2,
    },
    {
        "key": "banana", "name": "Banana", "many": "bananas",
        "plant": "banana_plant", "plant_name": "Banana Plant", "shape": "palm",
        "food": 4, "pick": (2, 3), "hunger": 3, "eat_seconds": 1.0,
        "leaf": "5fae3a", "fruit": "f2d43a", "fruit_dots": "c9a227",
        "biomes": ["jungle"], "chunks": 18, "patch": 3,
    },
    # the two melons: one big fruit lying on a vine ("melon" shape). Worth a lot, but only one at a time.
    {
        "key": "honeydew", "name": "Honeydew", "many": "honeydews",
        "plant": "honeydew_vine", "plant_name": "Honeydew Vine", "shape": "melon",
        "food": 6, "pick": (1, 1), "hunger": 4, "eat_seconds": 1.6,
        "leaf": "4a9a3a", "fruit": "cfe3a0", "fruit_dots": "e6f2c4",
        "biomes": ["plains", "meadow", "flower_forest"], "chunks": 22, "patch": 2,
    },
    {
        "key": "watermelon", "name": "Watermelon", "many": "watermelons",
        "plant": "watermelon_vine", "plant_name": "Watermelon Vine", "shape": "melon",
        "food": 7, "pick": (1, 1), "hunger": 5, "eat_seconds": 1.6,
        "leaf": "3f8f2f", "fruit": "3f9a3a", "fruit_dots": "1f5f26",
        "stripes": True,           # dark stripes instead of speckles on the plant's fruit
        "biomes": ["jungle", "savanna", "plains"], "chunks": 22, "patch": 2,
    },
]

PLANT_BLOCKS = ["ants:" + f["plant"] for f in FRUITS]
