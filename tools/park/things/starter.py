"""The things every park starts from: the Check-In Station (five levels), the Baby Pool, and the first cheap
things to buy: a Sprinkler, Beach Chairs, a Lemonade Stand, a Palm Tree, a Flower Bed and a Lamp Post.
How a thing is written: tools/park/plan.py.
"""
import math

from .. import blocks
from ..common import grid, hexc, outline
from ..core_gen import DESK_ID, SIGN_ID, SPRINKLER_ID
from ..people import STAFF_ID, STAFF_LOOK
from ..plan import ADDON_NOW, AIR, WATER, boxes, facing, lantern, leaves, ring, slab, stairs, thing

LEMONADE_STAND_ID = "park:lemonade_stand"
LEMONADE_ID = "park:lemonade"
WHITE, CYAN, BLUE, YELLOW, RED = ("minecraft:white_wool", "minecraft:cyan_wool", "minecraft:light_blue_wool",
                                  "minecraft:yellow_wool", "minecraft:red_wool")
QUARTZ = "minecraft:smooth_quartz"
POOL_FLOOR = "minecraft:light_blue_concrete"


def staff(x, z, y=1):
    return {"id": STAFF_ID, "at": (x, y, z), "yaw": 180, "props": {"park:look": STAFF_LOOK}}


def striped(a, b, x0, x1, y, z0, z1):
    """A roof of stripes running front to back."""
    return [((a if (x - x0) % 2 == 0 else b), x, y, z0, x, y, z1) for x in range(x0, x1 + 1)]


# ---------------------------------------------------------------- pictures for the kits
def icon_checkin():
    return outline(grid([
        "................",
        ".WBWBWBWBWBWBWB.",
        ".BWBWBWBWBWBWBW.",
        ".P............P.",
        ".P....GG......P.",
        ".P...G..G.....P.",
        ".P......G.....P.",
        ".P.....G......P.",
        ".P.cccccccccc.P.",
        ".P.cwwwwwwwwc.P.",
        ".P.cwggwwwwwc.P.",
        ".P.cwwggwggwc.P.",
        ".P.cwwwgggwwc.P.",
        ".P.cccccccccc.P.",
        ".PPPPPPPPPPPPPP.",
        "................",
    ], {"W": "fbfbf4", "B": "6fc8ff", "P": "c9a46a", "c": "2f7fd0", "w": "fbfbf4", "g": "3fae4a", "G": "ffd23f"}))


def icon_pool(deep="2f7fd0", light="6fc8ff", toy="ffd23f"):
    return outline(grid([
        "................",
        "................",
        "...QQQQQQQQQQ...",
        "..QQbbbbbbbbQQ..",
        ".QQbbwbbbbbbbQQ.",
        ".QbbbbbbbwbbbbQ.",
        ".QbbTTbbbbbbbbQ.",
        ".QbTTTTbbbbbwbQ.",
        ".QbbTTbbbbbbbbQ.",
        ".QbbbbbbwbbbbbQ.",
        ".QQbbbbbbbbbbQQ.",
        "..QQbbbbbbbbQQ..",
        "...QQQQQQQQQQ...",
        "................",
        "................",
        "................",
    ], {"Q": "f4f1e6", "b": light, "w": "ffffff", "T": toy, "d": deep}))


def icon_sprinkler():
    return outline(grid([
        "................",
        "...w....w....w..",
        "....w...w...w...",
        ".w...w..w..w...w",
        "..w...w.w.w...w.",
        "...w..w.w.w..w..",
        "....w..www..w...",
        ".....w.www.w....",
        "......wwwww.....",
        ".......GGG......",
        ".......GGG......",
        "......GGGGG.....",
        "..CCWWCCWWCCWW..",
        "..WWCCWWCCWWCC..",
        "................",
        "................",
    ], {"w": "6fc8ff", "G": "9aa4ab", "C": "3fd0d4", "W": "fbfbf4"}))


def icon_chairs():
    return outline(grid([
        "................",
        "....RRWWRRWW....",
        "..RRWWRRWWRRWW..",
        ".RRWWRRWWRRWWRR.",
        ".......PP.......",
        ".......PP.......",
        ".......PP.......",
        ".......PP.......",
        ".B.....PP.....B.",
        ".BB....PP....BB.",
        ".BBB...PP...BBB.",
        ".BBBBB.PP.BBBBB.",
        ".B...B.PP.B...B.",
        ".B...B.PP.B...B.",
        "ssssssssssssssss",
        "................",
    ], {"R": "e8463c", "W": "fbfbf4", "P": "c9a46a", "B": "d8c48a", "s": "ecd9a0"}))


def icon_lemonade():
    return outline(grid([
        "................",
        ".YWYWYWYWYWYWYW.",
        ".WYWYWYWYWYWYWY.",
        ".P............P.",
        ".P....gg......P.",
        ".P...gyyg.....P.",
        ".P...gyyg..LL.P.",
        ".P...gyyg.LLLLP.",
        ".P...gggg..LL.P.",
        ".PPPPPPPPPPPPPP.",
        ".PppppppppppppP.",
        ".PpPPPPPPPPPPpP.",
        ".PppppppppppppP.",
        ".PPPPPPPPPPPPPP.",
        "................",
        "................",
    ], {"Y": "ffd23f", "W": "fbfbf4", "P": "c9a46a", "p": "e8d6b0", "g": "d8f0f4", "y": "ffe86a", "L": "f4d020"}))


def icon_palm():
    return outline(grid([
        "................",
        "..GGG....GGG....",
        ".GGGGG..GGGGG...",
        "GG..GGGGGG..GG..",
        "G....GGGG....G..",
        "...GGGTTGGG.....",
        "..GGG.TT.GGG....",
        ".GG...TT...GG...",
        ".G....TT....G...",
        "......TT........",
        "......TT........",
        ".....TTT........",
        ".....TTT........",
        ".....TTT........",
        "...ssssssss.....",
        "................",
    ], {"G": "3fae4a", "T": "9a6a3c", "s": "ecd9a0"}))


def icon_flowers():
    return outline(grid([
        "................",
        "................",
        "................",
        "..R.....Y....B..",
        ".RYR...YWY..BYB.",
        "..R.....Y....B..",
        "..g.....g....g..",
        "..g.g...g..g.g..",
        "..gg....gg..gg..",
        "..g.....g....g..",
        ".GGGGGGGGGGGGGG.",
        ".DDDDDDDDDDDDDD.",
        ".DDDDDDDDDDDDDD.",
        "................",
        "................",
        "................",
    ], {"R": "e8463c", "Y": "ffd23f", "W": "ffffff", "B": "4f7fe0", "g": "3fae4a", "G": "5fbf4a", "D": "8a5a34"}))


def icon_lamp():
    return outline(grid([
        "................",
        "......DDDD......",
        ".....DYYYYD.....",
        ".....DYWWYD.....",
        ".....DYWWYD.....",
        ".....DYYYYD.....",
        "......DDDD......",
        ".......PP.......",
        ".......PP.......",
        ".......PP.......",
        ".......PP.......",
        ".......PP.......",
        ".......PP.......",
        "......PPPP......",
        "................",
        "................",
    ], {"D": "3a3a44", "Y": "ffd23f", "W": "fff6c8", "P": "c9a46a"}))


def lemonade_icon():
    return outline(grid([
        "................",
        "..........SS....",
        ".........SS.....",
        "........SS......",
        "....gggSSggg....",
        "....gyyyyyyg....",
        "....gyyLyyyg....",
        "....gyLLLyyg....",
        "....gyyLyywg....",
        "....gyyyywyg....",
        "....gyyyyyyg....",
        ".....gyyyyg.....",
        ".....gyyyyg.....",
        ".....gggggg.....",
        "................",
        "................",
    ], {"S": "e8463c", "g": "d8f0f4", "y": "ffe86a", "L": "f4d020", "w": "ffffff"}))


# ---------------------------------------------------------------- the Check-In Station
CHECKIN_1 = thing(
    "checkin1", "Newbie Check-In Station", "start", 0, (5, 3), [
        ("minecraft:oak_planks", 0, 0, 0, 4, 0, 2),
        ("minecraft:oak_fence", 0, 1, 1, 0, 2, 1), ("minecraft:oak_fence", 4, 1, 1, 4, 2, 1),
        *striped(WHITE, BLUE, 0, 4, 3, 0, 2),
        (facing(DESK_ID, "-z"), 2, 1, 1, 2, 1, 1),
    ],
    "A little desk under a stripy cloth roof. Guests pay to come into your park here. Build it first!",
    icon=icon_checkin(), brain="checkin", high=4, level=1, mobs=[staff(2.5, 2.5)])

CHECKIN_2 = thing(
    "checkin2", "Ticket Booth", "start", 300, (7, 4), [
        ("minecraft:smooth_sandstone", 0, 0, 0, 6, 0, 3),
        # the booth: a back wall and two sides, a counter either side of the desk
        ("minecraft:white_concrete", 1, 1, 3, 5, 3, 3),
        ("minecraft:white_concrete", 1, 1, 2, 1, 3, 2), ("minecraft:white_concrete", 5, 1, 2, 5, 3, 2),
        ("minecraft:glass_pane", 2, 2, 3, 4, 2, 3),
        ("minecraft:cyan_concrete", 2, 1, 1, 2, 1, 1), ("minecraft:cyan_concrete", 4, 1, 1, 4, 1, 1),
        (facing(DESK_ID, "-z"), 3, 1, 1, 3, 1, 1),
        # posts at the front corners, a stripy roof over it all
        ("minecraft:quartz_pillar", 0, 1, 0, 0, 3, 0), ("minecraft:quartz_pillar", 6, 1, 0, 6, 3, 0),
        *striped(CYAN, WHITE, 0, 6, 4, 0, 3),
        (lantern(True), 1, 3, 0, 1, 3, 0), (lantern(True), 5, 3, 0, 5, 3, 0),
    ],
    "A proper ticket booth with a counter and a big stripy roof. Guests pay more to get in, and more can come at once.",
    icon=icon_checkin(), brain="checkin", high=5, level=2, mobs=[staff(3.5, 2.5)])

_ARCH = ["minecraft:cyan_concrete", "minecraft:white_concrete", "minecraft:yellow_concrete"]
CHECKIN_3 = thing(
    "checkin3", "Grand Entrance", "start", 1500, (11, 5), [
        ("minecraft:smooth_quartz", 0, 0, 0, 10, 0, 4),
        ("minecraft:cyan_terracotta", 4, 0, 0, 6, 0, 4),                    # the way in, through the arch
        # the arch: two thick pillars and a top of three colours, sea lanterns under it
        ("minecraft:quartz_pillar", 3, 1, 1, 3, 5, 3), ("minecraft:quartz_pillar", 7, 1, 1, 7, 5, 3),
        *[(_ARCH[x % 3], x, 6, 1, x, 6, 3) for x in range(2, 9)],
        *[(_ARCH[(x + 1) % 3], x, 7, 2, x, 7, 2) for x in range(3, 8)],
        ("minecraft:sea_lantern", 4, 6, 2, 4, 6, 2), ("minecraft:sea_lantern", 6, 6, 2, 6, 6, 2),
        # the ticket booth on the left
        ("minecraft:white_concrete", 0, 1, 3, 2, 3, 3), ("minecraft:white_concrete", 0, 1, 2, 0, 3, 2),
        ("minecraft:glass_pane", 1, 2, 3, 1, 2, 3),
        ("minecraft:cyan_concrete", 0, 1, 1, 0, 1, 1), ("minecraft:cyan_concrete", 2, 1, 1, 2, 1, 1),
        (facing(DESK_ID, "-z"), 1, 1, 1, 1, 1, 1),
        *striped(CYAN, WHITE, 0, 2, 4, 0, 3),
        # the flower shop window on the right
        ("minecraft:white_concrete", 8, 1, 3, 10, 3, 3), ("minecraft:white_concrete", 10, 1, 2, 10, 3, 2),
        ("minecraft:glass_pane", 9, 2, 3, 9, 2, 3),
        ("minecraft:cyan_concrete", 8, 1, 1, 10, 1, 1),
        ("minecraft:flower_pot", 8, 2, 1, 8, 2, 1), ("minecraft:flower_pot", 10, 2, 1, 10, 2, 1),
        *striped(YELLOW, WHITE, 8, 10, 4, 0, 3),
        (lantern(True), 2, 3, 0, 2, 3, 0), (lantern(True), 8, 3, 0, 8, 3, 0),
    ],
    "A grand archway with a ticket booth. Guests walk right through it. Everybody wants to come to a park like this!",
    icon=icon_checkin(), brain="checkin", high=8, level=3, enter=(1, -1), walk=[(4, 0, 6, 4)],
    mobs=[staff(1.5, 2.5)])

_BOW = {2: "minecraft:blue_concrete", 3: "minecraft:lime_concrete", 4: "minecraft:yellow_concrete", 5: "minecraft:red_concrete"}


def rainbow(cx, z, spring):
    """A rainbow standing across x: straight up to y `spring`, then round. You walk through under it (3 wide)."""
    out = []
    for dx in range(-5, 6):
        for y in range(1, spring + 6):
            r = round(math.hypot(dx, max(0, y - spring)))
            if r in _BOW:
                out.append((_BOW[r], cx + dx, y, z, cx + dx, y, z))
    return out


CHECKIN_4 = thing(
    "checkin4", "Rainbow Entrance", "start", 9000, (13, 6), [
        ("minecraft:smooth_quartz", 0, 0, 0, 12, 0, 5),
        ("minecraft:cyan_terracotta", 6, 0, 0, 8, 0, 5),                    # the way in, under the rainbow
        *rainbow(7, 5, 4),
        # the ticket office on the left
        ("minecraft:white_concrete", 0, 1, 4, 4, 3, 4), ("minecraft:white_concrete", 0, 1, 2, 0, 3, 3),
        ("minecraft:light_blue_stained_glass", 1, 2, 4, 3, 2, 4),
        ("minecraft:cyan_concrete", 0, 1, 1, 1, 1, 1), ("minecraft:cyan_concrete", 3, 1, 1, 4, 1, 1),
        (facing(DESK_ID, "-z"), 2, 1, 1, 2, 1, 1),
        *striped(CYAN, WHITE, 0, 4, 4, 0, 4),
        # a round fountain bed of flowers on the right
        *boxes(QUARTZ, ring(10, 1, 12, 3), 1), (WATER, 11, 1, 2, 11, 1, 2),
        ("minecraft:flower_pot", 10, 2, 1, 10, 2, 1), ("minecraft:flower_pot", 12, 2, 1, 12, 2, 1),
        ("minecraft:flower_pot", 10, 2, 3, 10, 2, 3), ("minecraft:flower_pot", 12, 2, 3, 12, 2, 3),
        (lantern(True), 1, 3, 0, 1, 3, 0), (lantern(True), 3, 3, 0, 3, 3, 0),
    ],
    "Guests walk into your park right under a rainbow! A big ticket office lets many more of them in at once.",
    icon=icon_checkin(), brain="checkin", high=11, level=4, enter=(2, -1), walk=[(6, 0, 8, 5)],
    mobs=[staff(2.5, 2.5)], fx=[{"id": "park:fountain", "at": (11.5, 2.1, 2.5), "every": 8}])


def _tower(x0, z0, top, colour):
    """A round-looking palace tower, 3 x 3, with a pointed roof."""
    return [(QUARTZ, x0, 1, z0, x0 + 2, top, z0 + 2),
            ("minecraft:light_blue_stained_glass", x0 + 1, top - 1, z0, x0 + 1, top - 1, z0),
            (colour, x0, top + 1, z0, x0 + 2, top + 1, z0 + 2), (colour, x0 + 1, top + 2, z0 + 1, x0 + 1, top + 3, z0 + 1),
            ("minecraft:gold_block", x0 + 1, top + 4, z0 + 1, x0 + 1, top + 4, z0 + 1)]


CHECKIN_5 = thing(
    "checkin5", "Royal Palace Entrance", "start", 25000, (15, 7), [
        ("minecraft:smooth_quartz", 0, 0, 0, 14, 0, 6),
        ("minecraft:gold_block", 7, 0, 0, 9, 0, 6), ("minecraft:cyan_terracotta", 8, 0, 0, 8, 0, 6),
        # the gatehouse over the way in, a tower on each side of it
        *_tower(4, 3, 9, "minecraft:light_blue_concrete"), *_tower(10, 3, 9, "minecraft:light_blue_concrete"),
        (QUARTZ, 7, 6, 3, 9, 8, 5), ("minecraft:gold_block", 7, 9, 3, 9, 9, 5),
        ("minecraft:sea_lantern", 8, 6, 4, 8, 6, 4), ("minecraft:cyan_concrete", 8, 7, 3, 8, 7, 3),
        # the ticket hall on the left
        ("minecraft:white_concrete", 0, 1, 5, 3, 3, 5), ("minecraft:white_concrete", 0, 1, 2, 0, 3, 4),
        ("minecraft:light_blue_stained_glass", 1, 2, 5, 2, 2, 5),
        ("minecraft:gold_block", 1, 1, 1, 2, 1, 1), ("minecraft:gold_block", 4, 1, 1, 5, 1, 1),
        (facing(DESK_ID, "-z"), 3, 1, 1, 3, 1, 1),
        ("minecraft:quartz_pillar", 0, 1, 0, 0, 3, 0), ("minecraft:quartz_pillar", 5, 1, 0, 5, 3, 0),
        *striped(BLUE, WHITE, 0, 5, 4, 0, 2), *striped(BLUE, WHITE, 0, 3, 4, 3, 5),
        # a fountain on the right
        *boxes(QUARTZ, ring(11, 0, 13, 2), 1), (WATER, 12, 1, 1, 12, 1, 1),
        (lantern(True), 1, 3, 0, 1, 3, 0), (lantern(True), 4, 3, 0, 4, 3, 0),
    ],
    "A palace with towers and golden roofs. The most guests of all, from all over the world, walk in through its gate!",
    icon=icon_checkin(), brain="checkin", high=14, level=5, enter=(3, -1), walk=[(7, 0, 9, 6)],
    mobs=[staff(2.5, 2.5), staff(3.5, 2.5)], fx=[{"id": "park:fountain", "at": (12.5, 2.1, 1.5), "every": 6}])

# ---------------------------------------------------------------- the first things
_POOL_SPOTS = [(x + 0.5, 0, z + 0.5) for z in (1, 3, 5) for x in (1, 3, 5) if (x, z) != (3, 3)]
BABY_POOL = thing(
    "baby_pool", "Baby Pool", "rides", 120, (7, 7), [
        (POOL_FLOOR, 0, -1, 0, 6, -1, 6),
        *boxes(QUARTZ, ring(0, 0, 6, 6), 0),
        (WATER, 1, 0, 1, 5, 0, 5),
        (QUARTZ, 3, 0, 3, 3, 0, 3),                                        # a little fountain in the middle
        (SPRINKLER_ID, 3, 1, 3, 3, 1, 3),
        (facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0),
    ],
    "A shallow pool with a little fountain in the middle. Small kids splash about; grown-ups cool their feet.",
    icon=icon_pool(), brain="spots", high=3, ticket=1, fun=5, cap=4, time=(8, 13), spots=_POOL_SPOTS,
    pose={"kid": "splash", "big": "look"}, says_key="water",
    fx=[{"id": "park:fountain", "at": (3.5, 1.2, 3.5), "every": 10}])

SPRINKLER = thing(
    "sprinkler", "Sprinkler", "rides", 60, (3, 3), [
        ("minecraft:cyan_concrete", 0, 0, 0, 2, 0, 2),
        *[("minecraft:white_concrete", x, 0, z, x, 0, z) for x, z in ((0, 0), (2, 0), (0, 2), (2, 2), (1, 1))],
        (SPRINKLER_ID, 1, 1, 1, 1, 1, 1),
    ],
    "A sprinkler that shoots water up in the air. Guests run through it and squeal!",
    icon=icon_sprinkler(), brain="spots", high=3, ticket=1, fun=4, cap=3, time=(6, 10),
    spots=[(0.5, 1, 0.5), (2.5, 1, 0.5), (0.5, 1, 2.5), (2.5, 1, 2.5)],
    pose={"kid": "splash", "big": "splash"}, says_key="water",
    fx=[{"id": "park:fountain", "at": (1.5, 1.2, 1.5), "every": 6}])

BEACH_CHAIRS = thing(
    "beach_chairs", "Beach Chairs", "decor", 40, (3, 3), [
        ("minecraft:sand", 0, 0, 0, 2, 0, 2),
        (stairs("minecraft:birch_stairs", "+z"), 0, 1, 1, 0, 1, 1), (stairs("minecraft:birch_stairs", "+z"), 2, 1, 1, 2, 1, 1),
        ("minecraft:birch_fence", 1, 1, 1, 1, 2, 1),
        (WHITE, 0, 3, 0, 2, 3, 2), (RED, 1, 3, 0, 1, 3, 2), (RED, 0, 3, 1, 2, 3, 1),
    ],
    "Two beach chairs under a sun umbrella. Tired guests sit down for a rest, then stay for another ride.",
    icon=icon_chairs(), brain="rest", high=4, fun=2, beauty=3, cap=2, time=(8, 14),
    spots=[(0.5, 1.5, 1.5), (2.5, 1.5, 1.5)], pose={"kid": "sit", "big": "sit"}, spot_yaw=180, says_key="rest")

LEMONADE = thing(
    "lemonade", "Lemonade Stand", "start", 150, (3, 3), [
        ("minecraft:birch_planks", 0, 0, 0, 2, 0, 2),
        (facing(LEMONADE_STAND_ID, "-z"), 1, 1, 0, 1, 1, 0),
        ("minecraft:birch_fence", 0, 1, 0, 0, 2, 0), ("minecraft:birch_fence", 2, 1, 0, 2, 2, 0),
        ("minecraft:barrel", 2, 1, 2, 2, 1, 2),
        *striped(YELLOW, WHITE, 0, 2, 3, 0, 2),
    ],
    "Cold lemonade! Hungry, thirsty guests buy a cup. Tap the stand to get one yourself.",
    icon=icon_lemonade(), brain="stall", high=4, ticket=2, fun=4, cap=1, time=(2, 3), food=True,
    mobs=[staff(1.5, 1.5)], treat=LEMONADE_ID, says_key="food", retired=ADDON_NOW)

PALM = thing(
    "palm", "Palm Tree", "decor", 25, (1, 1), [
        ("minecraft:sand", 0, 0, 0, 0, 0, 0),
        ("minecraft:jungle_log", 0, 1, 0, 0, 5, 0),
        (leaves(), -2, 6, 0, 2, 6, 0), (leaves(), 0, 6, -2, 0, 6, 2),
        (leaves(), -1, 6, -1, 1, 6, 1),
        (leaves(), -2, 5, 0, -2, 5, 0), (leaves(), 2, 5, 0, 2, 5, 0), (leaves(), 0, 5, -2, 0, 5, -2), (leaves(), 0, 5, 2, 0, 5, 2),
        (leaves(), 0, 7, 0, 0, 7, 0),
    ],
    "A tall palm tree. It makes the park look like a holiday!",
    icon=icon_palm(), high=7, over=2, beauty=4)

FLOWERS = thing(
    "flowers", "Flower Bed", "decor", 20, (3, 1), [
        ("minecraft:grass_block", 0, 0, 0, 2, 0, 0),
        ("minecraft:poppy", 0, 1, 0, 0, 1, 0), ("minecraft:dandelion", 1, 1, 0, 1, 1, 0), ("minecraft:cornflower", 2, 1, 0, 2, 1, 0),
    ],
    "Three pretty flowers in a row.",
    icon=icon_flowers(), high=2, beauty=3)

LAMP = thing(
    "lamp", "Lamp Post", "decor", 30, (1, 1), [
        ("minecraft:birch_fence", 0, 1, 0, 0, 2, 0),
        (lantern(False), 0, 3, 0, 0, 3, 0),
    ],
    "A lantern on a post, so the park glows at night.",
    icon=icon_lamp(), high=3, beauty=2)

THINGS = [CHECKIN_1, CHECKIN_2, CHECKIN_3, CHECKIN_4, CHECKIN_5, BABY_POOL, SPRINKLER, BEACH_CHAIRS, LEMONADE, PALM, FLOWERS, LAMP]


# ---------------------------------------------------------------- this module's own blocks and items
def _stand_paint(face, x, y, w, h):
    wood, light, lemon = hexc("c9a46a"), hexc("e8d6b0"), hexc("ffd23f")
    if face == "front" and 2 <= x < w - 2 and 2 <= y < h - 2:
        return lemon if (x + y) % 4 < 2 else hexc("fbfbf4")
    return light if y % 4 == 3 else wood


def _jug(face, x, y, w, h):
    glass, drink = hexc("d8f0f4"), hexc("ffe86a")
    if face in ("top", "bottom"):
        return drink
    return glass if y < 1 or x in (0, w - 1) else drink


def build(pack):
    blocks.add(pack, LEMONADE_STAND_ID, "Lemonade Stand", [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _stand_paint},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": blocks.wood(hexc("e8d6b0"))},
        {"origin": (-5, 11, -2), "size": (4, 5, 4), "paint": _jug},
        {"origin": (2, 11, -3), "size": (2, 3, 2), "paint": _jug}, {"origin": (5, 11, -1), "size": (2, 3, 2), "paint": _jug},
    ], turn=True, category="none", components={"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}})
    pack.item(LEMONADE_ID, "Lemonade", icon=lemonade_icon(), stack=16, components={
        **pack.food(2, saturation=0.3, seconds=1.2, always=True), "minecraft:use_animation": "drink"})
