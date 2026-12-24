"""More warm food for the winter park (asked for 2026-12-23): Toasty's Marshmallow Fire, the Gingerbread Bakery and the Dragon Noodle
Igloo. Notes: ParkAddon/design/winter_food.md. Models and pictures: tools/park/winter_food_models.py. The guests' part is winter_town's
brain "snack" (so this module needs `winter_town`); the toasting game, the noodle menu and the dragon's breath: scripts/brains/winter_food.js.
    words    what guests order, what they say about it, what the cook says
"""
import json

from .. import more_models as MM, winter_food_models as F, winter_town_models as M
from ..core_gen import SIGN_ID
from ..plan import facing
from . import winter_town as T
from .winter_town import BLUE, GLOW, ICE, LAMP, SIGN, SNOW, STONE, STRIP, WHITE, YELLOW, mc

BRAINS = ["brains/winter_food.js"]
# the toasting game: seconds in the fire until it is golden, until it burns, until Toasty pulls it out by himself
TOAST = {"GOLD": 3.5, "BURN": 6.0, "OUT": 8.5}
FIERY = 30          # seconds you breathe (pretend) fire after DRAGON noodles
SEAT = lambda way: facing(M.SEAT_ID, way)
WORDS = {
    "marshmallows": {"order": ["A golden one, please!", "Burnt! I like them burnt!", "Can I hold the stick?"], "yum": ["Sticky fingers!", "It's all gooey inside!", "It's stuck to my scarf!"],
                     "cook": ["Not me! Toast the little ones!", "Turn it slowly...", "Mmm, golden!"]},
    "gingerbread": {"order": ["The one with the buttons!", "A star, please!", "Is the house for eating?"], "yum": ["I ate his hat first!", "Crunch!", "He winked at me!"],
                    "cook": ["Do NOT nibble my walls!", "Fresh from the oven!", "Catch him, he's running!"]},
    "noodles": {"order": ["Extra long ones!", "The DRAGON one!", "Not too hot, please!"], "yum": ["Sluuuuurp!", "My ears are smoking!", "One noodle, ten metres!"],
                "cook": ["Hot hot PUFF!", "I'm the cook AND the cooker!", "Sluuurp!"]},
}


def _food(key, name, stars, price, ticket, fun, size, c, says, nodes, links, orders, eats, treats, **more):
    """winter_town's snack(), with this module's pictures and words."""
    keep, M.icon = M.icon, F.icon
    try:
        return T.snack(key, name, stars, price, ticket, fun, size, c, says, nodes, links, orders, eats, treats, lines=key, words=WORDS[key], names=F.NAMES, **more)
    finally:
        M.icon = keep


def marshmallows():
    c = MM.Canvas(9, 9)
    c.box(SNOW, 0, 0, 0, 8, 0, 8), c.box(mc("spruce_planks"), 3, 0, 0, 5, 0, 3), c.box(STONE, 1, 0, 4, 7, 0, 8)
    for x in range(1, 8):
        c.put(facing(F.TOAST_FIRE, "-z") if x in (3, 5) else STONE, x, 1, 4)
    c.put(LAMP, 1, 2, 4), c.put(LAMP, 7, 2, 4)
    # three giant marshmallows on a giant stick: white, golden, and one that stayed in too long
    c.box(STRIP, 4, 1, 7, 4, 3, 7)
    for y, side, end in ((4, mc("brown_concrete"), mc("black_concrete")), (6, mc("yellow_terracotta"), mc("orange_terracotta")), (8, mc("smooth_quartz"), WHITE)):
        c.disc(side, 4, y, 7, 1.5), c.disc(end, 4, y + 1, 7, 1.5)
    c.box(STRIP, 4, 10, 7, 4, 10, 7)
    c.put(SEAT("+x"), 0, 1, 2), c.put(SEAT("-x"), 8, 1, 2), c.put(facing(M.MUG_ID, "-z"), 0, 1, 1), c.put(facing(M.MUG_ID, "-z"), 8, 1, 1), c.put(SIGN, 0, 1, 0)
    c.box(SNOW, 0, 1, 6, 0, 1, 8), c.box(SNOW, 8, 1, 6, 8, 1, 8), c.put(SNOW, 0, 2, 8), c.put(SNOW, 8, 2, 8)
    nodes = {"in": (4.5, 1, .5), "mid": (4.5, 1, 1.9), "o0": (3.5, 1, 3.45), "o1": (5.5, 1, 3.45), "e0": (1.6, 1, 2.5), "e1": (7.4, 1, 2.5), "e2": (2.4, 1, 1), "e3": (6.6, 1, 1)}
    links = [("in", "mid"), ("mid", "o0"), ("mid", "o1"), ("mid", "e0"), ("mid", "e1"), ("in", "e2"), ("in", "e3"), ("mid", "e2"), ("mid", "e3")]
    eats = [{"n": "e0", "sit": [.62, 1.54, 2.5], "yaw": -90}, {"n": "e1", "sit": [8.38, 1.54, 2.5], "yaw": 90}, {"n": "e2", "yaw": 140}, {"n": "e3", "yaw": 220}]
    return _food("marshmallows", "Toasty's Marshmallow Fire", 1, 180, 3, 6, (9, 9), c, "Hold a marshmallow in the fire and pull it out when it is GOLDEN. Too long, and... crunch!", nodes, links, ["o0", "o1"], eats,
                 F.MARSH, counter=F.TOAST_FIRE, menu="toast", high=11, time=(4, 7), mobs=[{"id": F.TOASTY, "at": (4.5, 1, 5.7), "yaw": 180}],
                 town=[{"k": "puff", "id": M.P_EMBER, "at": (3.5, 2, 4.5), "every": 16}, {"k": "puff", "id": M.P_EMBER, "at": (5.5, 2, 4.5), "every": 18}])


def _benches(c):
    for x, z in ((1, 3), (9, 3), (1, 1), (9, 1)):
        c.put(SEAT("+x" if x == 1 else "-x"), x, 1, z)
    for x in (0, 10):
        c.put(facing(M.MUG_ID, "-z"), x, 1, 2), c.put(LAMP, x, 1, 4)
    c.put(SIGN, 0, 1, 0)
    nodes = {"in": (5.5, 1, .5), "mid": (5.5, 1, 2.4), "o0": (4.5, 1, 4.45), "o1": (6.5, 1, 4.45), "e0": (2.4, 1, 3.5), "e1": (8.6, 1, 3.5), "e2": (2.4, 1, 1.5), "e3": (8.6, 1, 1.5), "e4": (3.6, 1, 2.5), "e5": (7.4, 1, 2.5)}
    links = [("in", "mid"), ("mid", "o0"), ("mid", "o1")] + [("mid", f"e{i}") for i in range(6)]
    eats = [{"n": f"e{i}", "sit": [1.6 if i % 2 == 0 else 9.4, 1.54, 3.5 if i < 2 else 1.5], "yaw": -90 if i % 2 == 0 else 90} for i in range(4)] + [{"n": "e4", "yaw": 0}, {"n": "e5", "yaw": 0}]
    return nodes, links, eats


def gingerbread():
    c = MM.Canvas(11, 11)
    BREAD, DOUGH = mc("brown_terracotta"), mc("hardened_clay")
    c.box(SNOW, 0, 0, 0, 10, 0, 10), c.box(WHITE, 2, 0, 5, 8, 0, 10)
    for x in range(4, 7):
        for z in range(0, 5):
            c.put([mc("pink_concrete"), mc("white_concrete")][(x + z) % 2], x, 0, z)
    for x in range(2, 9):
        c.put(facing(F.GINGER_BAR, "-z") if x in (4, 6) else DOUGH, x, 1, 5)
    # the house behind her: gingerbread walls, icing at the corners, sweets on the front, a roof of snow
    c.box(DOUGH, 2, 1, 7, 8, 4, 10), c.cut(3, 1, 8, 7, 3, 9)
    for x in (2, 8):
        c.box(WHITE, x, 1, 7, x, 4, 7)
    c.box(BREAD, 5, 1, 7, 5, 2, 7), c.box(YELLOW, 3, 2, 7, 3, 3, 7), c.box(YELLOW, 7, 2, 7, 7, 3, 7), c.put(GLOW, 3, 2, 8), c.put(GLOW, 7, 2, 8)
    SWEETS = [mc(f"{k}_wool") for k in ("red", "lime", "light_blue", "yellow", "pink")]
    for i, x in enumerate(range(3, 8)):
        c.put(SWEETS[i], x, 4, 7)
    top = T.gable(c, 1, 9, 7, 10, 5, DOUGH, WHITE, 7)
    c.put(mc("red_wool"), 5, 6, 7), c.put(mc("lime_wool"), 4, 6, 7), c.put(mc("light_blue_wool"), 6, 6, 7), c.put(mc("yellow_wool"), 5, 7, 7)
    c.put(mc("red_concrete"), 5, top + 1, 7)
    c.box(mc("brick_block"), 7, 7, 9, 7, 9, 9), c.put(SNOW, 7, 10, 9)
    for x, way in ((1, 1), (9, -1)):                                          # candy canes
        for y in range(1, 5):
            c.put(mc("red_concrete") if y % 2 else mc("white_concrete"), x, y, 5)
        c.put(mc("red_concrete"), x + way, 4, 5)
    nodes, links, eats = _benches(c)
    return _food("gingerbread", "Gingerbread Bakery", 2, 600, 5, 9, (11, 11), c, "Ginger bakes little men, stars and hearts. Please do not nibble the house!", nodes, links, ["o0", "o1"], eats,
                 F.COOKIES, counter=F.GINGER_BAR, high=12, time=(4, 7), mobs=[{"id": F.GINGER, "at": (5.5, 1, 6.4), "yaw": 180}], town=[{"k": "puff", "id": M.P_STEAM, "at": (7.5, 11.1, 9.5), "every": 12}])


def noodles():
    c = MM.Canvas(11, 11)
    RED, GOLD = mc("red_concrete"), mc("yellow_concrete")
    c.box(SNOW, 0, 0, 0, 10, 0, 10), c.box(RED, 4, 0, 0, 6, 0, 4), c.box(mc("dark_oak_planks"), 2, 0, 5, 8, 0, 9)
    # half an igloo, open at the front, with a rim of blue ice
    c.ball(lambda x, y, z: SNOW if (x + 2 * y + z) % 5 else ICE, 5, .5, 6, 4.6, 5.0, 4.5)
    for (x, y, z) in [k for k in c.c if k[1] > 0 and ((k[0] - 5) / 3.6) ** 2 + ((k[1] - .5) / 4.0) ** 2 + ((k[2] - 6) / 3.6) ** 2 <= 1]:
        del c.c[(x, y, z)]
    c.cut(0, 1, 0, 10, 9, 4)
    for (x, y, z) in [k for k in c.c if k[1] > 0 and k[2] == 5]:
        c.put(BLUE, x, y, z)
    for x in range(2, 9):
        c.put(facing(F.NOODLE_BAR, "-z") if x in (4, 6) else RED, x, 1, 5)
    # the bowl on the roof, with noodles and chopsticks
    c.disc(RED, 5, 6, 7, 1.5), c.disc(GOLD, 5, 7, 7, 2.3), c.disc(RED, 5, 8, 7, 2.9, 1.9), c.disc(mc("yellow_wool"), 5, 8, 7, 1.9)
    c.put(mc("yellow_wool"), 5, 9, 7), c.put(mc("orange_wool"), 4, 9, 7), c.put(mc("lime_wool"), 5, 9, 6)
    for i in range(3):
        c.put(STRIP, 6 + i // 2, 9 + i, 8), c.put(STRIP, 4 + i // 2, 9 + i, 8)
    for x in (3, 7):                                                          # paper lanterns over the counter
        c.put(mc("shroomlight"), x, 3, 5)
    nodes, links, eats = _benches(c)
    return _food("noodles", "Dragon Noodle Igloo", 4, 1800, 8, 16, (11, 11), c, "Puff the little dragon cooks with his own breath. Dare you try the DRAGON noodles?", nodes, links, ["o0", "o1"], eats,
                 F.NOODLES, counter=F.NOODLE_BAR, menu="noodles", high=13, time=(5, 8), mobs=[{"id": F.PUFF, "at": (5.5, 1, 7.1), "yaw": 180}], town=[{"k": "puff", "id": M.P_STEAM, "at": (5.5, 9.9, 7.5), "every": 10}])


THINGS = [marshmallows(), gingerbread(), noodles()]


def build(pack):
    F.build(pack)


def table_js():
    out = {"MARSH": F.MARSH, "COOKIES": F.COOKIES, "NOODLES": F.NOODLES, "NAMES": F.NAMES, "TOAST": TOAST, "FIERY": FIERY}
    return "// MADE BY tools/park/things/winter_food.py: names and numbers of the winter park's newer food places.\nexport const FOOD = " + json.dumps(out, indent=1) + ";\n"
