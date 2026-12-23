"""Pools, food and decorations: more pools (Swimming Pool, Diving Pool, Hot Tub, Wave Pool), more food (Ice Cream
Stand, Snack Bar) and decorations at every price (Hedge, Bench, Flag Poles, Lifeguard Chair, Welcome Arch,
Fountain). How a thing is written: tools/park/plan.py. Their models: tools/park/pools_models.py. What guests do in
the pools: scripts/brains/pools.js ("lanes", "dive", "tub", "waves"); the numbers those brains use are in each
thing's own entry (below). Notes: ParkAddon/design/pools.md.

All points are in the thing's own squares (x across, y up from the ground, z from the front row to the back).
A pool's water top is at y 0.89 (the water's top block is y 0).
"""
from .. import pools_models as M
from ..common import grid, outline
from ..core_gen import SIGN_ID, SPRINKLER_ID
from ..people import POSES, STAFF_ID, STAFF_LOOK
from ..plan import ADDON_NOW, WATER, boxes, facing, ladder, lantern, leaves, ring, sign, slab, stairs, thing
from .starter import staff, striped

BRAINS = ["brains/pools.js"]

QUARTZ = "minecraft:smooth_quartz"
TILE = "minecraft:light_blue_concrete"
LINE = "minecraft:blue_concrete"
LIGHT = "minecraft:sea_lantern"
SAND = "minecraft:sand"
WHITE, RED, YELLOW, PINK = ("minecraft:white_wool", "minecraft:red_wool", "minecraft:yellow_wool", "minecraft:pink_wool")
BIRCH_FENCE = "minecraft:birch_fence"
SWIM_Y = 0.25          # a swimmer's own height (the mob's feet): the swim pose lies them along the water's top
SIGN = facing(SIGN_ID, "-z")


# ---------------------------------------------------------------- pictures for the kits
def _icon(rows, pal):
    return outline(grid(rows, pal))


POOL_PAL = {"Q": "f4f1e6", "b": "6fc8ff", "d": "3f9fe0", "R": "e8463c", "W": "ffffff", "H": "f3cdb0", "h": "6a4020",
            "L": "9aa4ab", "Y": "ffd23f", "P": "c9a46a", "S": "ecd9a0", "B": "2f7fd0", "G": "3fae4a", "g": "8fd8a0",
            "w": "fbfbf4", "K": "e0a452", "k": "b87a30", "M": "a8e8c8", "C": "f7a8c8", "T": "d8283a", "D": "7a5434",
            "O": "f28c28", "V": "5a3a20", "N": "e8b060", "s": "c05030", "X": "2a2a2e", "F": "4f7fe0"}


def icon_swimming():
    return _icon([
        "................",
        "................",
        ".QQQQQQQQQQQQQQ.",
        ".QbbbbbbbbbbbbQ.",
        ".QbbbHHdbbbbbbQ.",
        ".QRWRWRWRWRWRWQ.",
        ".QbbbbbbbbHHdbQ.",
        ".QbbbbbbbbbbbbQ.",
        ".QRWRWRWRWRWRWQ.",
        ".QbHHdbbbbbbbbQ.",
        ".QbbbbbbbbbbbbQ.",
        ".QRWRWRWRWRWRWQ.",
        ".QbbbbbbbbbbbbQ.",
        ".QQQQQQQQQQQQQQ.",
        "................",
        "................",
    ], POOL_PAL)


def icon_diving():
    return _icon([
        "................",
        ".........HH.....",
        ".QQQ.....HH.....",
        ".Q.QwwwwW..H....",
        ".QLQ........H...",
        ".Q.Q........b...",
        ".QLQ.......bWb..",
        ".Q.Q........b...",
        ".QLQ............",
        ".Q.Q............",
        "QQQQQQQQQQQQQQQQ",
        "QbbbbbbbbbWbbbbQ",
        "QbbbbbbbbWWWbbbQ",
        "QddddddddddddddQ",
        "QddddddddddddddQ",
        "QQQQQQQQQQQQQQQQ",
    ], POOL_PAL)


def icon_hot_tub():
    return _icon([
        "................",
        "....w...w..w....",
        ".....w.w..w.....",
        "....w...w.......",
        "......HH..HH....",
        "...PPPHHPPHHP...",
        "..PPbbbbbbbbPP..",
        ".PPbWbbWbbWbbPP.",
        ".PbbbbWbbbbWbbP.",
        ".PPbbbbbbbbbbPP.",
        ".DPPPPPPPPPPPPD.",
        ".DPDPDPDPDPDPDD.",
        ".DDDDDDDDDDDDDD.",
        "................",
        "................",
        "................",
    ], POOL_PAL)


def icon_wave():
    return _icon([
        "................",
        "................",
        "......WWWW......",
        "....WWbbbbW.....",
        "...WbbbbbbbW....",
        "..WbbdddW.bbW...",
        "..bbddbW...bW...",
        ".bbddbb.....W...",
        ".bdddbb.........",
        "bdddddbbb...WW..",
        "ddddddddbbbbbbW.",
        "dddddddddddddbbW",
        "SSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSS",
        "................",
        "................",
    ], POOL_PAL)


def icon_ice_cream():
    return _icon([
        "................",
        "......TT........",
        ".....CCCC.......",
        "....CCCCCC......",
        "....CwCCCC......",
        "....CCCCCC......",
        ".....KkKK.......",
        ".CwCwCKKkCwCwCw.",
        ".wCwCwCkKwCwCwC.",
        ".P....kK......P.",
        ".PwwwwwwwwwwwwP.",
        ".PwMMCCwwCCMMwP.",
        ".PwwwwwwwwwwwwP.",
        ".PCCCCCCCCCCCCP.",
        "................",
        "................",
    ], POOL_PAL)


def icon_snack_bar():
    return _icon([
        "................",
        ".RwRwRwRwRwRwRw.",
        ".wRwRwRwRwRwRwR.",
        ".P............P.",
        ".P.......NN...P.",
        ".P......NssN..P.",
        ".P.....NsYsN..P.",
        ".P....NsYsN...P.",
        ".P....NssN....P.",
        ".PPPPPPPPPPPPPP.",
        ".PRwRwRwRwRwRwP.",
        ".PwRwRwRwRwRwRP.",
        ".PPPPPPPPPPPPPP.",
        "................",
        "................",
        "................",
    ], POOL_PAL)


def icon_bench():
    return _icon([
        "................",
        "................",
        "................",
        "................",
        "...PPPPPPPPPP...",
        "...DDDDDDDDDD...",
        "...PPPPPPPPPP...",
        "...D........D...",
        "..PPPPPPPPPPPP..",
        "..DDDDDDDDDDDD..",
        "...V........V...",
        "...V........V...",
        "...V........V...",
        "..GGGGGGGGGGGG..",
        "................",
        "................",
    ], POOL_PAL)


def icon_fountain():
    return _icon([
        "................",
        ".......b........",
        ".....b.b.b......",
        "....b..b..b.....",
        "...b...b...b....",
        "...b...Q...b....",
        ".......Q........",
        "..b....Q....b...",
        ".QQQQQQQQQQQQQQ.",
        ".QbbbbbbbbbbbbQ.",
        ".QbWbbbbbbbWbbQ.",
        ".QQQQQQQQQQQQQQ.",
        "..QQQQQQQQQQQQ..",
        "................",
        "................",
        "................",
    ], POOL_PAL)


def icon_flags():
    return _icon([
        "................",
        ".LRR..LFF..LGG..",
        ".LRRR.LFFF.LGGG.",
        ".LYY..LWW..Lgg..",
        ".LYYY.LWWW.Lggg.",
        ".L....L....L....",
        ".L....L....L....",
        ".L....L....L....",
        ".L....L....L....",
        ".L....L....L....",
        ".L....L....L....",
        ".L....L....L....",
        ".L....L....L....",
        "GGGGGGGGGGGGGGGG",
        "................",
        "................",
    ], POOL_PAL)


def icon_hedge():
    return _icon([
        "................",
        "................",
        "................",
        "................",
        "..GG........GG..",
        ".GGGG......GGGG.",
        ".GGGG......GGGG.",
        ".GGGGGGGGGGGGGG.",
        ".GgGGCGGgGGCGgG.",
        ".GGGGGGGGGGGGGG.",
        ".GGCGgGGGCGGgGG.",
        ".GGGGGGGGGGGGGG.",
        ".DDDDDDDDDDDDDD.",
        "................",
        "................",
        "................",
    ], POOL_PAL)


def icon_lifeguard():
    return _icon([
        "................",
        "...RRwwRRwwRR...",
        "..RwwRRwwRRwwR..",
        "......L.........",
        "......L.HH......",
        "......L.HH......",
        "...wwwwRRRRw....",
        "...w..wROORw....",
        "...wwwwRRRRw....",
        "...wwwwwwwwww...",
        "...w........w...",
        "...w........w...",
        "...w........w...",
        "...w........w...",
        "SSSSSSSSSSSSSSSS",
        "................",
    ], POOL_PAL)


def icon_arch():
    return _icon([
        "................",
        "................",
        ".BwYBwYBwYBwYBw.",
        ".BwYBwYBwYBwYBw.",
        ".QQ..........QQ.",
        ".QQ..Y....Y..QQ.",
        ".QQ..........QQ.",
        ".QQ..........QQ.",
        ".QQ..........QQ.",
        ".QQ..........QQ.",
        ".QQ..........QQ.",
        ".QQ..........QQ.",
        ".QQ..........QQ.",
        ".QQSSSSSSSSSSQQ.",
        "................",
        "................",
    ], POOL_PAL)


# ---------------------------------------------------------------- the Swimming Pool (11 x 9)
# Lanes run across (along x) over the deep part, x 3..9; the shallow end (x 1..2) is for splashing.
_LANES = [2.5, 4.5, 6.5]
SWIMMING_POOL = thing(
    "swimming_pool", "Swimming Pool", "rides", 500, (11, 9), [
        (TILE, 0, -2, 0, 10, -2, 8),
        *boxes(TILE, ring(0, 0, 10, 8), -1),
        *boxes(QUARTZ, ring(0, 0, 10, 8), 0),
        (TILE, 1, -1, 1, 2, -1, 7),                                         # the shallow end's floor
        *[(LINE, 4, -2, int(z), 8, -2, int(z)) for z in _LANES],           # lane lines on the floor
        (LINE, 4, -2, 1, 4, -2, 7), (LIGHT, 10, -1, 4, 10, -1, 4), (LIGHT, 5, -1, 8, 5, -1, 8),
        (WATER, 3, -1, 1, 9, -1, 7), (WATER, 1, 0, 1, 9, 0, 7),
        (stairs("minecraft:quartz_stairs", "-z"), 1, 0, 1, 2, 0, 1),     # steps down into the shallow end
        (ladder("+z"), 4, -1, 1, 4, 0, 1), (ladder("+z"), 8, -1, 1, 8, 0, 1),
        (SIGN, 0, 1, 0, 0, 1, 0),
    ],
    "A real swimming pool with lanes. Grown-ups swim lengths; kids splash in the shallow end.",
    icon=icon_swimming(), brain="lanes", high=3, stars=1, ticket=2, fun=9, cap=8, time=(14, 22), says_key="water",
    swim_y=SWIM_Y, swim_speed=1.3, lanes=_LANES, lane_side=0.3, ends=[3.6, 9.4], ladders=[4.5, 8.5], ladder_z=1.3,
    steps=[1.5, 2.5], laps=[2, 4],
    shallow=[[1.5, 0, 2.6], [2.5, 0, 3.6], [1.5, 0, 4.6], [2.5, 0, 5.6], [1.5, 0, 6.6], [2.5, 0, 7.4]])

# ---------------------------------------------------------------- the Diving Pool (9 x 11)
# The deck is at the front (z 0..2) with the tower on it; the board sticks out over the deep water (z 3..9).
DIVING_POOL = thing(
    "diving_pool", "Diving Pool", "rides", 900, (9, 11), [
        (TILE, 0, -5, 2, 8, -5, 10),
        *boxes(TILE, ring(0, 2, 8, 10), -4, -1),
        (QUARTZ, 0, 0, 0, 8, 0, 2),
        *boxes(QUARTZ, ring(0, 2, 8, 10), 0),
        (LINE, 4, -5, 5, 4, -5, 9), (LINE, 2, -5, 7, 6, -5, 7), ("minecraft:red_concrete", 4, -5, 7, 4, -5, 7),
        (LIGHT, 1, -5, 3, 1, -5, 3), (LIGHT, 7, -5, 3, 7, -5, 3), (LIGHT, 1, -5, 9, 1, -5, 9), (LIGHT, 7, -5, 9, 7, -5, 9),
        (WATER, 1, -4, 3, 7, 0, 9),
        # the tower and its board
        ("minecraft:quartz_pillar", 3, 1, 1, 3, 4, 1), ("minecraft:quartz_pillar", 5, 1, 1, 5, 4, 1),
        ("minecraft:cyan_concrete", 4, 1, 1, 4, 4, 1),
        (QUARTZ, 3, 5, 1, 5, 5, 1),
        (BIRCH_FENCE, 3, 6, 1, 3, 6, 1), (BIRCH_FENCE, 5, 6, 1, 5, 6, 1),
        (slab("minecraft:smooth_quartz_slab", top=True), 4, 5, 2, 4, 5, 5),
        (ladder("-z"), 4, 1, 0, 4, 5, 0),
        # ladders to climb out
        (ladder("+z"), 1, -3, 3, 1, 0, 3), (ladder("+z"), 7, -3, 3, 7, 0, 3),
        (SIGN, 0, 1, 0, 0, 1, 0),
    ],
    "A deep pool with a diving board up high. Climb the ladder, bounce, and SPLASH! You can jump in too.",
    icon=icon_diving(), brain="dive", high=7, stars=2, ticket=3, fun=12, cap=4, time=(4, 6), says_key="water",
    swim_y=SWIM_Y, surface=0.89,
    queue=[[1.5, 1, 0.6], [7.5, 1, 0.6], [2.5, 1, 1.6], [6.5, 1, 1.6]],
    foot=[4.5, 1, 0.5], top=[4.5, 6.02, 0.5], platform=[4.5, 6, 1.5], board_end=[4.5, 6, 5.2],
    land=[4.5, -1.8, 7.8], exits=[1.5, 7.5], exit_z=3.32, jump_high=1.0, gravity=24)

# ---------------------------------------------------------------- the Hot Tub (5 x 5, raised one block)
_TUB_RIM = [(1, 0, 3, 0), (1, 4, 3, 4), (0, 1, 0, 3), (4, 1, 4, 3)]
_SEAT_Y = 1.05
HOT_TUB = thing(
    "hot_tub", "Hot Tub", "rides", 400, (5, 5), [
        (TILE, 1, -1, 1, 3, -1, 3), (LIGHT, 2, -1, 2, 2, -1, 2),
        *boxes("minecraft:spruce_planks", _TUB_RIM, 0, 1),
        (WATER, 1, 0, 1, 3, 1, 3),
        *[(QUARTZ, x, 0, z, x, 0, z) for x, z in ((2, 1), (1, 2), (3, 2), (2, 3))],     # the seats under the water
        *[x for cx, cz in ((4, 0), (0, 4), (4, 4)) for x in (("minecraft:spruce_fence", cx, 1, cz, cx, 1, cz),
                                                              (lantern(), cx, 2, cz, cx, 2, cz))],
        (SIGN, 0, 1, 0, 0, 1, 0),
    ],
    "A warm, bubbly tub for grown-ups. Four guests sit in it and relax. Aaah!",
    icon=icon_hot_tub(), brain="tub", high=3, stars=1, ticket=2, fun=6, cap=4, time=(10, 16), who="grownups",
    says_key="rest",
    seats=[{"at": [2.5, _SEAT_Y, 1.5], "path": [[2.5, 2, 0.5]]},
           {"at": [1.5, _SEAT_Y, 2.5], "path": [[1.5, 2, 0.5], [0.5, 2, 1.5], [0.5, 2, 2.5]]},
           {"at": [3.5, _SEAT_Y, 2.5], "path": [[3.5, 2, 0.5], [4.5, 2, 1.5], [4.5, 2, 2.5]]},
           {"at": [2.5, _SEAT_Y, 3.5], "path": [[1.5, 2, 0.5], [0.5, 2, 1.5], [0.5, 2, 3.5], [1.5, 2, 4.5], [2.5, 2, 4.5]]}],
    fx=[{"id": M.PARTICLES["bubbles"], "at": (2.5, 0.9, 2.5), "every": 3, "sound": "bubble.pop"},
        {"id": M.PARTICLES["steam"], "at": (2.5, 2.0, 2.5), "every": 12}])

# ---------------------------------------------------------------- the Wave Pool (13 x 15)
# A sandy beach at the front (z 0..2), shallow water (z 3..5), deeper (6..7), deep (8..13), the wave machine at the back.
WAVE_POOL = thing(
    "wave_pool", "Wave Pool", "rides", 1600, (13, 15), [
        (TILE, 0, -3, 0, 12, -3, 14),
        *boxes(TILE, [(0, 3, 0, 14), (12, 3, 12, 14), (1, 14, 11, 14)], -2, -1),
        *boxes(QUARTZ, [(0, 3, 0, 14), (12, 3, 12, 14), (1, 14, 11, 14)], 0),
        (SAND, 0, -2, 0, 12, 0, 2), (SAND, 1, -2, 3, 11, -1, 5), (SAND, 1, -2, 6, 11, -2, 7),
        (LIGHT, 3, -3, 11, 3, -3, 11), (LIGHT, 9, -3, 11, 9, -3, 11),
        (WATER, 1, 0, 3, 11, 0, 13), (WATER, 1, -1, 6, 11, -1, 13), (WATER, 1, -2, 8, 11, -2, 13),
        # the wave machine
        (LINE, 0, 1, 14, 12, 1, 14), ("minecraft:white_concrete", 0, 2, 14, 12, 2, 14),
        (LIGHT, 2, 2, 14, 2, 2, 14), (LIGHT, 6, 2, 14, 6, 2, 14), (LIGHT, 10, 2, 14, 10, 2, 14),
        ("minecraft:cyan_concrete", 0, 3, 14, 12, 3, 14),
        # two sun umbrellas on the beach
        (BIRCH_FENCE, 1, 1, 1, 1, 2, 1), (BIRCH_FENCE, 11, 1, 1, 11, 2, 1),
        *striped(RED, WHITE, 0, 2, 3, 0, 2), *striped(YELLOW, WHITE, 10, 12, 3, 0, 2),
        (SIGN, 0, 1, 0, 0, 1, 0),
    ],
    "A big pool with a sandy beach. When the horn blows, waves roll in! Jump the waves!",
    icon=icon_wave(), brain="waves", high=4, stars=3, ticket=4, fun=14, cap=10, time=(16, 26), says_key="water",
    swim_y=SWIM_Y, beach_z=1.5, shore_z=3.3, wade_to=5.4, float_from=6.8,
    wade=[[x + 0.5, 0, z] for z in (3.8, 5.0) for x in (2, 4, 6, 8, 10)],
    float=[[x + 0.5, SWIM_Y, z] for x, z in ((2, 7.6), (4, 7.6), (6, 7.6), (8, 7.6), (10, 7.6),
                                             (3, 9.8), (5, 9.8), (7, 9.8), (9, 9.8))],
    wave_from=13.4, wave_to=3.2, wave_speed=2.8, wave_count=3, wave_gap=0.8, wave_every=[22, 32], wave_first=8,
    wave_mid=6.5, bob=0.5, horn="horn.call.0")

# ---------------------------------------------------------------- food
ICE_CREAM = thing(
    "ice_cream", "Ice Cream Stand", "start", 300, (3, 3), [
        ("minecraft:white_concrete", 0, 0, 0, 2, 0, 2),
        *[("minecraft:pink_concrete", x, 0, z, x, 0, z) for x, z in ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2))],
        (facing(M.ICE_STAND_ID, "-z"), 1, 1, 0, 1, 1, 0),
        (BIRCH_FENCE, 0, 1, 0, 0, 2, 0), (BIRCH_FENCE, 2, 1, 0, 2, 2, 0),
        ("minecraft:white_concrete", 0, 1, 2, 0, 1, 2), ("minecraft:white_concrete", 2, 1, 2, 2, 1, 2),
        *striped(PINK, WHITE, 0, 2, 3, 0, 2),
        (M.CONE_ID, 1, 4, 1, 1, 4, 1),
    ],
    "Ice cream in pink, mint and chocolate! Hot guests buy a cone. Tap the stand to get one yourself.",
    icon=icon_ice_cream(), brain="stall", high=5, stars=1, ticket=3, fun=5, cap=1, time=(2, 3), food=True,
    mobs=[staff(1.5, 1.5)], treat=M.ICE_CREAM_ID, says_key="food", retired=ADDON_NOW)

_TABLE = [(slab("minecraft:birch_slab"), 0, 1, 1, 1, 1, 1), (slab("minecraft:birch_slab", top=True), 0, 1, 2, 1, 1, 2),
          (slab("minecraft:birch_slab"), 0, 1, 3, 1, 1, 3)]
SNACK_BAR = thing(
    "snack_bar", "Snack Bar", "start", 500, (9, 5), [
        ("minecraft:smooth_sandstone", 2, 0, 0, 6, 0, 3),
        *_TABLE, *[(b, x0 + 7, y0, z0, x1 + 7, y1, z1) for b, x0, y0, z0, x1, y1, z1 in _TABLE],   # two picnic tables
        ("minecraft:quartz_pillar", 2, 1, 0, 2, 3, 0), ("minecraft:quartz_pillar", 6, 1, 0, 6, 3, 0),
        ("minecraft:white_concrete", 2, 1, 1, 2, 3, 3), ("minecraft:white_concrete", 6, 1, 1, 6, 3, 3),
        ("minecraft:white_concrete", 3, 1, 3, 5, 3, 3),
        ("minecraft:red_concrete", 3, 1, 0, 3, 1, 0), ("minecraft:red_concrete", 5, 1, 0, 5, 1, 0),
        (facing(M.SNACK_ID, "-z"), 4, 1, 0, 4, 1, 0),
        ("minecraft:barrel", 3, 1, 2, 3, 1, 2), ("minecraft:barrel", 5, 1, 2, 5, 1, 2),
        ("minecraft:white_concrete", 3, 3, 1, 5, 3, 1),
        (sign("-z", "\u00a7lSNACKS\u00a7r\nHot dogs\nChips\nCold drinks"), 4, 3, 0, 4, 3, 0),
        *striped(RED, WHITE, 1, 7, 4, -1, 3),
        (lantern(True), 1, 3, 0, 1, 3, 0), (lantern(True), 7, 3, 0, 7, 3, 0),
    ],
    "A big snack bar with a stripy roof and two picnic tables. Hot dogs! Tap the counter to get one yourself.",
    icon=icon_snack_bar(), brain="stall", high=5, over=1, stars=2, ticket=5, fun=7, cap=1, time=(2, 3), food=True,
    mobs=[staff(4.5, 1.5)], treat=M.HOT_DOG_ID, says_key="food", retired=ADDON_NOW)

# ---------------------------------------------------------------- decorations
HEDGE = thing(
    "hedge", "Hedge", "decor", 15, (5, 1), [
        (leaves("minecraft:azalea_leaves"), 0, 1, 0, 4, 1, 0),
        (leaves("minecraft:azalea_leaves_flowered"), 1, 1, 0, 1, 1, 0), (leaves("minecraft:azalea_leaves_flowered"), 3, 1, 0, 3, 1, 0),
        (leaves("minecraft:oak_leaves"), 0, 2, 0, 0, 2, 0), (leaves("minecraft:oak_leaves"), 4, 2, 0, 4, 2, 0),
    ],
    "A little green hedge with pink flowers, 5 squares long. Guests walk round it, so don't shut them in!",
    icon=icon_hedge(), high=2, beauty=2)

BENCH = thing(
    "bench", "Bench", "decor", 30, (3, 1), [
        ("minecraft:smooth_stone", 0, 0, 0, 2, 0, 0),                      # paving (a dirt path turns to dirt under it)
        (stairs("minecraft:spruce_stairs", "+z"), 0, 1, 0, 2, 1, 0),
    ],
    "A wooden bench. Tired guests sit down for a rest, then stay for another ride.",
    icon=icon_bench(), brain="rest", high=2, fun=1, beauty=2, cap=3, time=(8, 14),
    spots=[(0.5, 1.5, 0.5), (1.5, 1.5, 0.5), (2.5, 1.5, 0.5)], pose={"kid": "sit", "big": "sit"}, spot_yaw=180,
    says_key="rest")

FLAGS = thing(
    "flags", "Flag Poles", "decor", 45, (5, 1), [
        (BIRCH_FENCE, 0, 1, 0, 0, 6, 0), (BIRCH_FENCE, 2, 1, 0, 2, 6, 0), (BIRCH_FENCE, 4, 1, 0, 4, 6, 0),
        (RED, 1, 6, 0, 1, 6, 0), (YELLOW, 1, 5, 0, 1, 5, 0),
        ("minecraft:blue_wool", 3, 6, 0, 3, 6, 0), (WHITE, 3, 5, 0, 3, 5, 0),
        ("minecraft:lime_wool", 5, 6, 0, 5, 6, 0), ("minecraft:orange_wool", 5, 5, 0, 5, 5, 0),
    ],
    "Three tall flag poles with bright flags. You can see your park from far away!",
    icon=icon_flags(), high=6, over=1, beauty=3)

LIFEGUARD = thing(
    "lifeguard", "Lifeguard Chair", "decor", 90, (3, 3), [
        (SAND, 0, 0, 0, 2, 0, 2),
        *[(BIRCH_FENCE, x, 1, z, x, 2, z) for x in (0, 2) for z in (0, 2)],
        ("minecraft:white_concrete", 0, 3, 0, 2, 3, 2),
        (stairs("minecraft:birch_stairs", "+z"), 1, 4, 1, 1, 4, 1),
        (BIRCH_FENCE, 0, 4, 1, 0, 4, 1), (BIRCH_FENCE, 2, 4, 1, 2, 4, 1),
        ("minecraft:red_concrete", 0, 4, 2, 2, 5, 2), ("minecraft:white_concrete", 1, 5, 2, 1, 5, 2),
        *striped(RED, WHITE, 0, 2, 6, 0, 2),
    ],
    "A tall chair with a lifeguard on it, keeping an eye on everybody. It makes guests feel safe.",
    icon=icon_lifeguard(), high=6, beauty=5,
    mobs=[{"id": STAFF_ID, "at": (1.5, 4.5, 1.5), "yaw": 180, "props": {"park:look": STAFF_LOOK, "park:pose": POSES["sit"]}}])

ARCH = thing(
    "arch", "Welcome Arch", "decor", 140, (5, 1), [
        ("minecraft:smooth_sandstone", 0, 0, 0, 4, 0, 0),                  # a paved path under it
        ("minecraft:quartz_pillar", 0, 1, 0, 0, 4, 0), ("minecraft:quartz_pillar", 4, 1, 0, 4, 4, 0),
        *[(("minecraft:cyan_concrete", "minecraft:white_concrete", "minecraft:yellow_concrete")[x % 3], x, 5, 0, x, 5, 0)
          for x in range(5)],
        ("minecraft:yellow_concrete", 2, 6, 0, 2, 6, 0),
        (lantern(True), 1, 4, 0, 1, 4, 0), (lantern(True), 3, 4, 0, 3, 4, 0),
        (sign("-z", "\u00a7lWELCOME!"), 2, 5, -1, 2, 5, -1), (sign("+z", "\u00a7lSee you soon!"), 2, 5, 1, 2, 5, 1),
    ],
    "A big archway that says WELCOME! Guests walk right under it.",
    icon=icon_arch(), high=6, over=1, beauty=6, walk=[(1, 0, 3, 0)])

FOUNTAIN = thing(
    "fountain", "Fountain", "decor", 220, (5, 5), [
        (TILE, 1, 0, 1, 3, 0, 3), *boxes(QUARTZ, _TUB_RIM, 0, 1), (LIGHT, 2, 0, 2, 2, 0, 2),
        (WATER, 1, 1, 1, 3, 1, 3),
        ("minecraft:quartz_pillar", 2, 1, 2, 2, 2, 2), (SPRINKLER_ID, 2, 3, 2, 2, 3, 2),
    ],
    "A round fountain with a tall jet of water in the middle. So pretty!",
    icon=icon_fountain(), high=4, beauty=7,
    fx=[{"id": "park:fountain", "at": (2.5, 3.2, 2.5), "every": 6}])

THINGS = [SWIMMING_POOL, DIVING_POOL, HOT_TUB, WAVE_POOL, ICE_CREAM, SNACK_BAR, HEDGE, BENCH, FLAGS, LIFEGUARD,
          ARCH, FOUNTAIN]


def build(pack):
    M.build(pack)
