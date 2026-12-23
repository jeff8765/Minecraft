"""Safety things: helpers who keep robbers out of the park (the Guard Dog, the Security Guard, the Watch Tower), the
X-ray Machine that catches sneaks with swords, axes and stink bombs, and the Main Gate guests walk in through, in
three levels (Park Gate -> Grand Gate -> Royal Gate, bought at the gate's own page: `up`).
How a thing is written: tools/park/plan.py. Their models: tools/park/security_models.py. What they DO (robbers,
catching, sneaks, guests coming in through the gate) is the core's scripts/security.js, which reads these fields:

    GUARD  {"radius": blocks, "rest": seconds, "mob": index in `mobs` of the one who does the catching}
    XRAY   {"light": (x, y, z)} the middle of the red lamp, in the thing's own squares
    GATE   {"level": 1..3, "more": how many more guests come because of it (x1.1 ...)}
    ONLY   a word: a park may have just one thing with it ("gate", "xray")

All of them just look (brain "none"). Notes: ParkAddon/design/security_things.md.
"""
from .. import security_models as M
from ..common import grid, outline
from ..people import GUARD_LOOK, STAFF_ID
from ..plan import AIR, WATER, boxes, facing, ladder, lantern, leaves, ring, sign, slab, thing

WHITE_C, BLUE_C, LBLUE_C, CYAN_C, YELLOW_C, RED_C = (
    "minecraft:white_concrete", "minecraft:blue_concrete", "minecraft:light_blue_concrete", "minecraft:cyan_concrete",
    "minecraft:yellow_concrete", "minecraft:red_concrete")
QUARTZ = "minecraft:smooth_quartz"
FLOWERS = leaves("minecraft:azalea_leaves_flowered")


def guard(x, z, y=1, yaw=180):
    """A park guard (a park:staff mob in the guard's blue uniform), looking out of the front."""
    return {"id": STAFF_ID, "at": (x, y, z), "yaw": yaw, "props": {"park:look": GUARD_LOOK}}


# ---------------------------------------------------------------- pictures for the kits
PAL = {"G": "dba35a", "c": "f6dcae", "B": "8a5a2e", "K": "1d1d24", "W": "fbfbf4", "R": "e8463c", "Y": "ffd23f",
       "P": "f08aa0", "N": "2b4a8a", "n": "1f2f55", "L": "6fc8ff", "S": "c4ccd4", "s": "7d8790", "g": "0f3a1e",
       "x": "6dff8a", "Q": "f4f1e6", "q": "d8d2c0", "O": "b8864e", "o": "8a5a34", "C": "3fd0d4", "T": "f2c9a0",
       "w": "5a8fd8", "F": "3fae4a", "D": "4a505a", "d": "e8c890"}


def _icon(rows):
    return outline(grid(rows, PAL))


def icon_guard_dog():
    return _icon([
        "................",
        "..BB........BB..",
        ".BBBGGGGGGGGBBB.",
        ".BBGGGGGGGGGGBB.",
        ".BBGGGGGGGGGGBB.",
        ".BBGKWGGGGKWGBB.",
        ".BBGKKGGGGKKGBB.",
        "..BGGGGccGGGGB..",
        "...GGGcKKcGGG...",
        "...GGcccccccG...",
        "....GccKKccG....",
        "....RRRPPRRR....",
        "...RRRRRRRRRR...",
        "......RYYR......",
        ".......YY.......",
        "................",
    ])


def icon_guard_post():
    return _icon([
        "................",
        ".......YY.......",
        ".......YY.......",
        "..LLLLLLLLLLLL..",
        "..LLLLLLLLLLLL..",
        "...wWWWWWWWWw...",
        "...wWLLLLLLWw...",
        "...wWLLnnLLWw...",
        "...wWLTTTTLWw...",
        "...wWWNNNNWWw...",
        "...wWNNYNNNWw...",
        "...wWNNNNNNWw...",
        "...wWWNNNNWWw...",
        "...wWWnnnnWWw...",
        "...wwwnnnnwww...",
        "................",
    ])


def icon_watch_tower():
    return _icon([
        "......YRRY......",
        "....RWRWRWRW....",
        "...RWRWRWRWRW...",
        "....o..NN..o....",
        "....o.oTTYYYo...",
        "....oooooooo....",
        "....OOOOOOOO....",
        ".....O.ss.O.....",
        ".....O.sO.O.....",
        ".....O.ss.O.....",
        "....O..sO..O....",
        "....O..ss..O....",
        "....O..sO..O....",
        "...O...ss...O...",
        "...O...sO...O...",
        "................",
    ])


def icon_xray():
    return _icon([
        "................",
        ".......RR.......",
        "......RRRR......",
        "..SSSSSSSSSSSS..",
        "..SsssssssssSS..",
        "..SsggggggggsS..",
        "..SsgxxxxxxgsS..",
        "..SsgxggRgxgsS..",
        "..SsgxgRRgxgsS..",
        "..SsgxxxxxxgsS..",
        "..SsggggggggsS..",
        "..SssssssssssS..",
        "KKSSKKKKKKKKSSKK",
        "KKSSKKKKKKKKSSKK",
        "..SS........SS..",
        "................",
    ])


def icon_gate1():
    return _icon([
        "................",
        ".R...........w..",
        ".RR.........ww..",
        ".o...........o..",
        ".o...........o..",
        "OOOOOOOOOOOOOOOO",
        "OWWWWWWWWWWWWWWO",
        "OOOOOOOOOOOOOOOO",
        "...o.......o....",
        "...o.......o....",
        "o.oo.......oo.o.",
        "ooooo.....ooooo.",
        "o.oo.......oo.o.",
        "ooooo.....ooooo.",
        "o.oo.......oo.o.",
        "................",
    ])


def icon_gate2():
    return _icon([
        "................",
        "......YYYY......",
        "....LWLWLWLW....",
        "..LWLWLWLWLWLW..",
        "..LWLWLWLWLWLW..",
        "...QQ..YY..QQ...",
        "...QQ..YY..QQ...",
        "...QQ......QQ...",
        "...QQ......QQ...",
        "...QQ.s..s.QQ...",
        "...QQ.s..s.QQ...",
        "FFFQQ......QQFFF",
        "PFPQQ......QQPFP",
        "oooQQ......QQooo",
        "...QQ......QQ...",
        "................",
    ])


def icon_gate3():
    return _icon([
        "..R.........w...",
        "..RR........ww..",
        "..s.........s...",
        ".QsQ.......QsQ..",
        ".QQQCWYCWYCQQQ..",
        ".QQQCWYCWYCQQQ..",
        ".QYQ.......QYQ..",
        ".QQQ...Y...QQQ..",
        ".QQQ.......QQQ..",
        ".QQQ.......QQQ..",
        ".QQQ.......QQQ..",
        ".QNQ.......QNQ..",
        ".QnQ.......QnQ..",
        "LLQQ.......QQLL.",
        "QQQQ.......QQQQ.",
        "................",
    ])


# ---------------------------------------------------------------- the Guard Dog (3 x 3)
# A kennel across the back (its door in the middle), a little yard in front with a fence each side, the bowl, and
# Rex sitting in front of his door.
GUARD_DOG = thing(
    "guard_dog", "Guard Dog", "safety", 150, (3, 3), [
        ("minecraft:spruce_planks", 0, 0, 1, 2, 0, 2),                     # the kennel's floor
        ("minecraft:oak_planks", 0, 1, 1, 2, 1, 2),
        (AIR, 1, 1, 1, 1, 1, 1),                                            # the door
        (RED_C, 0, 2, 1, 2, 2, 2), (RED_C, 1, 3, 1, 1, 3, 2),               # a red roof with a ridge
        (sign("-z", "\u00a7lREX"), 1, 2, 0, 1, 2, 0),
        ("minecraft:oak_fence", 0, 1, 0, 0, 1, 0), ("minecraft:oak_fence", 2, 1, 0, 2, 1, 0),
        (M.BOWL_ID, 1, 1, 0, 1, 1, 0),
    ],
    "Rex barks at robbers who come near and chases them away. Good dog!",
    icon=icon_guard_dog(), high=4, stars=0, beauty=1,
    mobs=[{"id": M.DOG_ID, "at": (1.5, 1, 0.8), "yaw": 180, "props": {"park:pose": M.DOG_POSES["sit"]}}],
    GUARD={"radius": 8, "rest": 15, "mob": 0})

# ---------------------------------------------------------------- the Security Guard (3 x 3)
GUARD_POST = thing(
    "guard_post", "Security Guard", "safety", 500, (3, 3), [
        ("minecraft:smooth_stone", 0, 0, 0, 2, 0, 2),
        (WHITE_C, 0, 1, 1, 2, 3, 2),
        (BLUE_C, 0, 1, 1, 0, 3, 1), (BLUE_C, 2, 1, 1, 2, 3, 1),             # blue corners
        (BLUE_C, 0, 1, 2, 2, 1, 2),                                         # a blue band round the back
        ("minecraft:glass_pane", 1, 2, 1, 1, 2, 1),                         # the window
        (sign("-z", "\u00a7lSECURITY"), 1, 3, 0, 1, 3, 0),
        (LBLUE_C, 0, 4, 0, 2, 4, 2),                                        # a flat roof over the guard too
        (lantern(), 1, 5, 1, 1, 5, 1),                                      # the light on top
    ],
    "A guard who catches robbers who come near. Robbers don't like guards!",
    icon=icon_guard_post(), high=5, stars=1, beauty=1, mobs=[guard(1.5, 0.5)],
    GUARD={"radius": 14, "rest": 10, "mob": 0})

# ---------------------------------------------------------------- the Watch Tower (3 x 3, 9 high)
# Four legs and a middle post with the ladder on its front; the platform at y 4, the guard standing on it (y 5),
# a railing, a striped roof on four posts and a flag; the searchlight at the front corner.
WATCH_TOWER = thing(
    "watch_tower", "Watch Tower", "safety", 1200, (3, 3), [
        ("minecraft:smooth_stone", 0, 0, 0, 2, 0, 2),
        *[("minecraft:spruce_log", x, 1, z, x, 3, z) for x in (0, 2) for z in (0, 2)],
        ("minecraft:spruce_planks", 1, 1, 1, 1, 3, 1),
        ("minecraft:spruce_planks", 0, 4, 0, 2, 4, 2),                     # the platform
        (ladder("-z"), 1, 1, 0, 1, 4, 0),                                  # (up through a hole in it)
        *boxes("minecraft:spruce_fence", [(0, 1, 0, 2), (2, 1, 2, 2), (0, 2, 2, 2)], 5),
        ("minecraft:spruce_fence", 0, 5, 0, 0, 5, 0),
        (facing(M.SEARCHLIGHT_ID, "-z"), 2, 5, 0, 2, 5, 0),
        *[("minecraft:spruce_fence", x, 6, z, x, 6, z) for x in (0, 2) for z in (0, 2)],
        *[(("minecraft:red_wool" if (x + z) % 2 == 0 else "minecraft:white_wool"), x, 7, z, x, 7, z)
          for x in range(3) for z in range(3)],
        ("minecraft:spruce_fence", 1, 8, 1, 1, 9, 1), ("minecraft:yellow_wool", 2, 9, 1, 2, 9, 1),
    ],
    "A tall tower with a guard on top. It sees a long way, so robbers get caught before they get close!",
    icon=icon_watch_tower(), high=9, stars=3, beauty=2, mobs=[guard(1.5, 1.5, y=5)],
    GUARD={"radius": 24, "rest": 8, "mob": 0})

# ---------------------------------------------------------------- the X-ray Machine (5 x 3)
# A belt runs across the middle row (z 1) through the scanner (x 1..3); the screen on the scanner's front, the red
# lamp on top, a bin for what it finds at the front left, the guard at the front right.
XRAY_LIGHT = (2.5, 4.5, 1.5)
XRAY = thing(
    "xray", "X-ray Machine", "safety", 1500, (5, 3), [
        ("minecraft:smooth_stone", 0, 0, 0, 4, 0, 2),
        ("minecraft:light_gray_concrete", 1, 1, 0, 3, 3, 2),
        (WHITE_C, 1, 3, 0, 3, 3, 2),
        (AIR, 1, 1, 1, 3, 2, 1),                                            # the tunnel the belt runs through
        (slab("minecraft:polished_blackstone_slab"), 0, 1, 1, 4, 1, 1),     # the belt
        (facing(M.SCREEN_ID, "-z"), 2, 2, 0, 2, 2, 0),
        (M.LAMP_ID, 2, 4, 1, 2, 4, 1),
        ("minecraft:barrel", 0, 1, 0, 0, 1, 0),
    ],
    "It looks inside every guest's bag. Nobody sneaks a sword, an axe or a stink bomb past it! (One is enough.)",
    icon=icon_xray(), high=5, stars=3, beauty=1, mobs=[guard(4.5, 0.5)],
    XRAY={"light": XRAY_LIGHT}, ONLY="xray")

# ---------------------------------------------------------------- the Main Gate, three levels
# Guests walk in and out through the opening in the middle (the `walk` squares, front to back). Every level has its
# entrance square in front of the middle (the default) so the levels are built round the same square.
GATE1 = thing(
    "gate1", "Park Gate", "safety", 200, (7, 2), [
        ("minecraft:smooth_sandstone", 3, 0, 0, 3, 0, 1),                   # the path through
        ("minecraft:oak_log", 2, 1, 0, 2, 3, 1), ("minecraft:oak_log", 4, 1, 0, 4, 3, 1),
        ("minecraft:birch_planks", 1, 4, 1, 5, 4, 1),                       # the board across the top
        (sign("-z", "\u00a7l\u00a71WATER\nPARK"), 3, 4, 0, 3, 4, 0),             # the sign on its front
        ("minecraft:oak_fence", 1, 5, 1, 1, 6, 1), ("minecraft:oak_fence", 5, 5, 1, 5, 6, 1),
        ("minecraft:red_wool", 0, 6, 1, 0, 6, 1), ("minecraft:light_blue_wool", 6, 6, 1, 6, 6, 1),
        ("minecraft:oak_fence", 0, 1, 0, 1, 1, 0), ("minecraft:oak_fence", 5, 1, 0, 6, 1, 0),
    ],
    "Guests come in through the gate. A nicer gate brings more guests: make it better at its own page!",
    icon=icon_gate1(), high=6, stars=0, beauty=4, walk=[(3, 0, 3, 1)],
    GATE={"level": 1, "more": 1.1}, ONLY="gate", up={"key": "gate2", "price": 800})

GATE2 = thing(
    "gate2", "Grand Gate", "start", 800, (11, 3), [
        (QUARTZ, 4, 0, 0, 6, 0, 2), (LBLUE_C, 5, 0, 0, 5, 0, 2),            # the way in
        ("minecraft:quartz_pillar", 3, 1, 0, 3, 5, 2), ("minecraft:quartz_pillar", 7, 1, 0, 7, 5, 2),
        *[((LBLUE_C if x % 2 == 0 else WHITE_C), x, 6, 0, x, 6, 2) for x in range(2, 9)],      # a striped arch
        *[((WHITE_C if x % 2 == 0 else LBLUE_C), x, 7, 1, x, 7, 1) for x in range(3, 8)],
        (YELLOW_C, 5, 8, 1, 5, 8, 1),
        (sign("-z", "\u00a7l\u00a71WATER PARK\n\u00a7r\u00a71Welcome!"), 5, 7, 0, 5, 7, 0),
        (sign("+z", "\u00a7lSee you soon!"), 5, 7, 2, 5, 7, 2),
        (lantern(True), 4, 5, 0, 4, 5, 0), (lantern(True), 6, 5, 0, 6, 5, 0),
        (lantern(True), 4, 5, 2, 4, 5, 2), (lantern(True), 6, 5, 2, 6, 5, 2),
        ("minecraft:iron_bars", 4, 1, 1, 4, 1, 1), ("minecraft:iron_bars", 6, 1, 1, 6, 1, 1),   # the turnstiles
        # the wings: a fence, a flower box in front of it, a lantern at the end
        ("minecraft:birch_fence", 0, 1, 1, 2, 1, 1), ("minecraft:birch_fence", 8, 1, 1, 10, 1, 1),
        ("minecraft:spruce_planks", 0, 0, 0, 2, 0, 0), ("minecraft:spruce_planks", 8, 0, 0, 10, 0, 0),
        (FLOWERS, 0, 1, 0, 2, 1, 0), (FLOWERS, 8, 1, 0, 10, 1, 0),
        (lantern(), 0, 2, 1, 0, 2, 1), (lantern(), 10, 2, 1, 10, 2, 1),
    ],
    "A grand gate with tall pillars, a stripy arch and turnstiles. More guests come to a park with a gate like this!",
    icon=icon_gate2(), high=8, beauty=9, walk=[(5, 0, 5, 2)],
    GATE={"level": 2, "more": 1.2}, ONLY="gate", up={"key": "gate3", "price": 2200})

_COLS = [CYAN_C, WHITE_C, YELLOW_C]


def _tower(x0):
    """A quartz tower 3 wide over the back two rows (z 1..2), battlements, a flag, a glowing window."""
    return [
        ("minecraft:quartz_bricks", x0, 1, 1, x0 + 2, 7, 2),
        ("minecraft:sea_lantern", x0 + 1, 5, 1, x0 + 1, 5, 1),
        *[("minecraft:quartz_bricks", x, 8, z, x, 8, z) for x in (x0, x0 + 2) for z in (1, 2)],
        ("minecraft:birch_fence", x0 + 1, 8, 1, x0 + 1, 10, 1),
        ("minecraft:red_wool" if x0 < 6 else "minecraft:light_blue_wool", x0 + 1, 10, 0, x0 + 1, 10, 0),
        (lantern(), x0, 1, 0, x0, 1, 0), (lantern(), x0 + 2, 1, 0, x0 + 2, 1, 0),
    ]


def _bowl(x0):
    """A little fountain bowl 3 x 3."""
    return [
        (LBLUE_C, x0, 0, 0, x0 + 2, 0, 2),
        *boxes(QUARTZ, ring(x0, 0, x0 + 2, 2), 1),
        (WATER, x0 + 1, 1, 1, x0 + 1, 1, 1),
    ]


GATE3 = thing(
    "gate3", "Royal Gate", "start", 2200, (15, 3), [
        (QUARTZ, 6, 0, 0, 8, 0, 2), ("minecraft:cyan_terracotta", 7, 0, 0, 7, 0, 2),
        *_tower(3), *_tower(9),
        # the big arch between the towers, in the park's colours, lamps under it
        *[(_COLS[x % 3], x, 6, 1, x, 6, 2) for x in range(6, 9)],
        *[(_COLS[(x + 1) % 3], x, 7, 1, x, 7, 1) for x in range(6, 9)],
        (YELLOW_C, 7, 8, 1, 7, 8, 1),
        ("minecraft:sea_lantern", 6, 6, 1, 6, 6, 1), ("minecraft:sea_lantern", 8, 6, 1, 8, 6, 1),
        (lantern(True), 7, 5, 1, 7, 5, 1),
        (sign("-z", "\u00a7l\u00a71WATER PARK\n\u00a7r\u00a71The best in\nthe world!"), 7, 7, 0, 7, 7, 0),
        (sign("+z", "\u00a7lSee you soon!"), 7, 7, 2, 7, 7, 2),
        *_bowl(0), *_bowl(12),
    ],
    "The Royal Gate: two towers with flags, a big arch, fountains and two guards. The most guests come to this one!",
    icon=icon_gate3(), high=10, beauty=15, walk=[(6, 0, 8, 2)],
    mobs=[guard(4.5, 0.5), guard(10.5, 0.5)],
    fx=[{"id": "park:fountain", "at": (1.5, 1.3, 1.5), "every": 8}, {"id": "park:fountain", "at": (13.5, 1.3, 1.5), "every": 8}],
    GATE={"level": 3, "more": 1.35}, GUARD={"radius": 12, "rest": 10, "mob": 0}, ONLY="gate")

THINGS = [GUARD_DOG, GUARD_POST, WATCH_TOWER, XRAY, GATE1, GATE2, GATE3]
GATES = ["gate1", "gate2", "gate3"]


def build(pack):
    M.build(pack)
