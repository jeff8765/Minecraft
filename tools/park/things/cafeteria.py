"""The cafeteria: one food place with three levels, bought as the Cafeteria and made better at its page
("Make it better"): Cafeteria -> Big Cafeteria -> Food Court. Each level is built round the same entrance square.
Every level sells fries and soda. All the other food and drinks are its ADDONS: stalls bought one by one and built onto
its sides (the second half of this file).
How a thing is written: tools/park/plan.py. Models: tools/park/cafeteria_models.py. What guests do there:
scripts/brains/cafeteria.js (brain "cafeteria"). Notes: ParkAddon/design/cafeteria.md.

Inside every level: counters along the back (their helpers behind them), tables with a chair in front and behind
(chairs are stairs; a guest sits at seat height 1.5 like on the Bench), a main aisle from the entrance to the
counters, a free row in front of the counters ("cross_z", where the queue's front stands) and a free column beside
every table ("aisle"), so guests can walk to a counter and on to their seat without going through anything.
"""
import json

from .. import cafeteria_models as M
from ..common import grid, outline
from ..core_gen import SIGN_ID
from ..plan import AIR, PAY, boxes, facing, lantern, leaves, ring, sign, stairs, thing
from .starter import staff, striped

BRAINS = ["brains/cafeteria.js"]

# ---- the numbers (prices of the next level are the "up" prices)
LEVELS = {
    "cafeteria1": {"price": 300, "stars": 0, "ticket": 4, "fun": 8, "beauty": 0, "up": 1200},
    "cafeteria2": {"ticket": 6, "fun": 12, "beauty": 0, "up": 2500},
    "cafeteria3": {"ticket": 8, "fun": 18, "beauty": 4},
}
REV = 2                  # raise this when a plan here changes: cafeterias in older worlds are then built again by themselves
NEEDS = ["flour", "cheese", "potatoes", "fruit"]       # crates from the Supply Store (things/shops.py): guests pay double while there is some
EAT = (8, 13)            # seconds a guest sits and eats
ORDER = 40               # ticks a guest stands at the front of the queue, ordering
SEAT_Y = 1.5             # seat height (the top of a stair's low half)

QUARTZ = "minecraft:smooth_quartz"
FENCE = "minecraft:birch_fence"
WHITE_C = "minecraft:white_concrete"
SIGN = facing(SIGN_ID, "-z")


def checker(a, b, x0, z0, x1, z1):
    """A floor of a, with b on every other square."""
    return [(a, x0, 0, z0, x1, 0, z1)] + [(b, x, 0, z, x, 0, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)
                                          if (x + z) % 2]


def table_set(x, z, chair, aisle):
    """A table at (x, z) with a chair in front of it (z - 1) and one behind (z + 1), both facing the table.
    -> (blocks, seats); aisle: the x a guest walks along to reach these chairs."""
    blocks_ = [(M.TABLE, x, 1, z, x, 1, z),
               (stairs(chair, "-z"), x, 1, z - 1, x, 1, z - 1),
               (stairs(chair, "+z"), x, 1, z + 1, x, 1, z + 1)]
    seats = [{"at": [x + 0.5, SEAT_Y, z - 0.5], "yaw": 0, "aisle": aisle},
             {"at": [x + 0.5, SEAT_Y, z + 1.5], "yaw": 180, "aisle": aisle}]
    return blocks_, seats


def tables(rows, chair):
    out_b, out_s = [], []
    for x, z, aisle in rows:
        b, s = table_set(x, z, chair, aisle)
        out_b += b
        out_s += s
    return out_b, out_s


def treats(*counters):
    """What a player gets for tapping each of these counters."""
    return {c: M.TREATS[c] for c in counters}


# ---------------------------------------------------------------- kit pictures
PAL = {"O": "f28c28", "w": "fbfbf4", "Y": "ffd23f", "P": "c9a46a", "p": "e8d6b0", "R": "e8463c", "B": "6fc8ff",
       "C": "2f9fd8", "K": "f7a8c8", "G": "3fae4a", "D": "7a5434", "T": "d8283a", "c": "e0a452", "Q": "f4f1e6",
       "y": "f6d04a", "b": "e8a850", "L": "ffe070"}


def icon_cafe1():
    return outline(grid([
        "................",
        ".OwOwOwOwOwOwOw.",
        ".wOwOwOwOwOwOwO.",
        ".P............P.",
        ".P...cccccc...P.",
        ".P....yTyy....P.",
        ".P.....yy.....P.",
        ".PwwwwwwwwwwwwP.",
        ".PRRwwRRwwRRwwP.",
        ".PPPPPPPPPPPPPP.",
        "................",
        "..RwR......RwR..",
        "...D........D...",
        "..DDD......DDD..",
        "................",
        "................",
    ], PAL))


def icon_cafe2():
    return outline(grid([
        "................",
        "BwBwBwBwBwBwBwBw",
        "wBwBwBwBwBwBwBwB",
        "Q.L..........L.Q",
        "Q...ccc..bbb...Q",
        "Q...yTy..RRR...Q",
        "Q...yyy..bbb...Q",
        "QwwwwwwwwwwwwwwQ",
        "QRRwwRRwwRRwwRRQ",
        "QQQQQQQQQQQQQQQQ",
        "................",
        ".RwR..RwR..RwR..",
        "..D....D....D...",
        ".DDD..DDD..DDD..",
        "................",
        "................",
    ], PAL))


def icon_cafe3():
    return outline(grid([
        "................",
        "RwRw.YwYw.KwKw..",
        "wRwR.wYwY.wKwK..",
        "R..R.Y..Y.K..K..",
        "RyTR.YbbY.KKwK..",
        "RRRR.YYYY.KKKK..",
        "................",
        "..TTT....BBB....",
        ".TTwTT..BBwBB...",
        "...D......D.....",
        "..RDR....RDR....",
        "...D......D.....",
        "..DDD....DDD.GG.",
        ".............GG.",
        "................",
        "................",
    ], PAL))


# ---------------------------------------------------------------- level 1: the Cafeteria (7 x 7)
_T1, _S1 = tables([(1, 2, 2.5), (5, 2, 4.5)], "minecraft:oak_stairs")
CAFETERIA1 = thing(
    "cafeteria1", "Cafeteria", "food", LEVELS["cafeteria1"]["price"], (7, 7), [
        *checker(WHITE_C, "minecraft:yellow_concrete", 0, 0, 6, 6),
        (WHITE_C, 0, 1, 4, 0, 2, 6), (WHITE_C, 6, 1, 4, 6, 2, 6),
        ("minecraft:orange_concrete", 0, 1, 6, 6, 2, 6),
        (QUARTZ, 1, 1, 4, 5, 1, 4),
        (facing(M.PIZZA_COUNTER, "-z"), 3, 1, 4, 3, 1, 4),
        (facing(M.FRIES_COUNTER, "-z"), 2, 1, 4, 2, 1, 4), (facing(M.SODA_MACHINE, "-z"), 4, 1, 4, 4, 1, 4),
        (lantern(), 1, 2, 4, 1, 2, 4), (lantern(), 5, 2, 4, 5, 2, 4),
        (sign("-z", "\u00a7lCAFE\u00a7r\nHot pizza!\nFries & soda"), 2, 2, 5, 2, 2, 5),
        ("minecraft:quartz_pillar", 0, 1, 1, 0, 2, 1), ("minecraft:quartz_pillar", 6, 1, 1, 6, 2, 1),
        *_T1,
        *striped("minecraft:orange_wool", "minecraft:white_wool", 0, 6, 3, 0, 6),
        (SIGN, 0, 1, 0, 0, 1, 0),
    ],
    "A little cafeteria with hot pizza, fries and soda! Guests queue at the counter, then sit at a table and eat. "
    "Tap a counter for a treat yourself. Later you can make it bigger and buy add-ons for its sides, so leave room there.",
    icon=icon_cafe1(), brain="cafeteria", high=4, stars=LEVELS["cafeteria1"]["stars"], ticket=LEVELS["cafeteria1"]["ticket"],
    fun=LEVELS["cafeteria1"]["fun"], cap=len(_S1), time=EAT, food=True,
    mobs=[staff(3.5, 5.5)], up={"key": "cafeteria2", "price": LEVELS["cafeteria1"]["up"]},
    counters=[[3, 4]], seats=_S1, queue_z=3.4, front_z=0.5, order=ORDER,
    treats=treats(M.PIZZA_COUNTER, M.FRIES_COUNTER, M.SODA_MACHINE), rev=REV, ADDONS=True, NEEDS=NEEDS)

# ---------------------------------------------------------------- level 2: the Big Cafeteria (11 x 9)
_T2, _S2 = tables([(1, 2, 2.5), (1, 5, 2.5), (9, 2, 8.5), (9, 5, 8.5)], "minecraft:birch_stairs")
CAFETERIA2 = thing(
    "cafeteria2", "Big Cafeteria", "start", 0, (11, 9), [
        *checker(QUARTZ, "minecraft:light_blue_concrete", 0, 0, 10, 8),
        ("minecraft:cyan_concrete", 0, 1, 8, 10, 3, 8), (WHITE_C, 0, 2, 8, 10, 2, 8),
        *[x for side in (0, 10) for x in ((WHITE_C, side, 1, 3, side, 1, 7), ("minecraft:glass", side, 2, 3, side, 2, 7),
                                           (WHITE_C, side, 3, 3, side, 3, 7))],
        (WHITE_C, 2, 1, 7, 2, 3, 7), (WHITE_C, 8, 1, 7, 8, 3, 7),
        (QUARTZ, 3, 1, 6, 7, 1, 6),
        (facing(M.PIZZA_COUNTER, "-z"), 4, 1, 6, 4, 1, 6), (facing(M.BURGER_COUNTER, "-z"), 6, 1, 6, 6, 1, 6),
        (facing(M.SODA_MACHINE, "-z"), 3, 1, 6, 3, 1, 6), (facing(M.FRIES_COUNTER, "-z"), 5, 1, 6, 5, 1, 6),
        (lantern(), 7, 2, 6, 7, 2, 6),
        (sign("-z", "\u00a7lSODA"), 3, 3, 7, 3, 3, 7), (sign("-z", "\u00a7lFRIES"), 5, 3, 7, 5, 3, 7),
        (sign("-z", "\u00a7lPIZZA"), 4, 3, 7, 4, 3, 7), (sign("-z", "\u00a7lBURGERS"), 6, 3, 7, 6, 3, 7),
        ("minecraft:quartz_pillar", 0, 1, 1, 0, 3, 1), ("minecraft:quartz_pillar", 10, 1, 1, 10, 3, 1),
        *_T2,
        *striped("minecraft:light_blue_wool", "minecraft:white_wool", 0, 10, 4, 0, 8),
        *[(lantern(True), x, 3, z, x, 3, z) for x, z in ((1, 2), (1, 5), (9, 2), (9, 5), (5, 3))],
        (leaves("minecraft:azalea_leaves_flowered"), 10, 1, 0, 10, 1, 0),
        (SIGN, 0, 1, 0, 0, 1, 0),
    ],
    "A big cafeteria with pizza, burgers, fries and soda, two helpers, four tables, lanterns and a nice tiled floor. "
    "More guests can eat at once!",
    icon=icon_cafe2(), brain="cafeteria", high=5, ticket=LEVELS["cafeteria2"]["ticket"], fun=LEVELS["cafeteria2"]["fun"],
    cap=len(_S2), time=EAT, food=True,
    mobs=[staff(4.5, 7.5), staff(6.5, 7.5)], up={"key": "cafeteria3", "price": LEVELS["cafeteria2"]["up"]},
    counters=[[4, 6], [6, 6]], seats=_S2, queue_z=5.4, front_z=0.5, order=ORDER,
    treats=treats(M.PIZZA_COUNTER, M.BURGER_COUNTER, M.FRIES_COUNTER, M.SODA_MACHINE), rev=REV, ADDONS=True, NEEDS=NEEDS)

# ---------------------------------------------------------------- level 3: the Food Court (15 x 13)
_STALLS = [(1, "minecraft:red_concrete", "minecraft:red_wool", M.PIZZA_COUNTER, "PIZZA"),
           (6, "minecraft:yellow_concrete", "minecraft:yellow_wool", M.BURGER_COUNTER, "BURGERS\u00a7r\nFries & soda"),
           (11, "minecraft:pink_concrete", "minecraft:pink_wool", M.SUNDAE_COUNTER, "SUNDAES")]
_UMBRELLAS = ["minecraft:red_wool", "minecraft:yellow_wool", "minecraft:light_blue_wool", "minecraft:lime_wool"]
_TABLES3 = [(x, z, aisle) for z in (2, 6) for x, aisle in ((1, 2.5), (4, 5.5), (10, 9.5), (13, 12.5))]
_T3, _S3 = tables(_TABLES3, "minecraft:acacia_stairs")


def _stall(x0, wall, wool, counter, name):
    return [
        (wall, x0, 1, 10, x0 + 2, 1, 10),
        (facing(counter, "-z"), x0 + 1, 1, 10, x0 + 1, 1, 10),
        (wall, x0, 1, 12, x0 + 2, 3, 12),
        (sign("-z", f"\u00a7l{name}"), x0 + 1, 3, 11, x0 + 1, 3, 11),
        *striped(wool, "minecraft:white_wool", x0, x0 + 2, 4, 9, 11),
        (lantern(True), x0 + 1, 3, 9, x0 + 1, 3, 9),
    ]


def _umbrella(i, x, z):
    return [("minecraft:birch_fence", x, 2, z, x, 2, z),
            (_UMBRELLAS[i % len(_UMBRELLAS)], x - 1, 3, z - 1, x + 1, 3, z + 1),
            ("minecraft:white_wool", x, 3, z, x, 3, z)]


CAFETERIA3 = thing(
    "cafeteria3", "Food Court", "start", 0, (15, 13), [
        (QUARTZ, 0, 0, 0, 14, 0, 12),
        *checker(QUARTZ, "minecraft:light_blue_concrete", 1, 1, 13, 8),
        (WHITE_C, 1, 0, 10, 13, 0, 12),
        *boxes("minecraft:cyan_concrete", ring(0, 0, 14, 12), 0),
        *[b for st in _STALLS for b in _stall(*st)],
        (facing(M.SODA_MACHINE, "-z"), 6, 1, 10, 6, 1, 10), (facing(M.FRIES_COUNTER, "-z"), 8, 1, 10, 8, 1, 10),
        *[(WHITE_C, x, 1, 10, x, 3, 12) for x in (0, 4, 10, 14)],
        *[(leaves("minecraft:azalea_leaves_flowered"), x, 1, 10, x, 1, 12) for x in (5, 9)],
        *_T3,
        *[b for i, (x, z, _) in enumerate(_TABLES3) for b in _umbrella(i, x, z)],
        (leaves("minecraft:azalea_leaves_flowered"), 14, 1, 0, 14, 1, 0), (leaves("minecraft:oak_leaves"), 14, 2, 0, 14, 2, 0),
        *[(leaves("minecraft:azalea_leaves_flowered"), x, 1, 8, x, 1, 9) for x in (0, 14)],
        (SIGN, 0, 1, 0, 0, 1, 0),
    ],
    "The Food Court! Pizza, burgers with fries and soda, and ice cream sundaes. Eight tables under bright sun umbrellas, "
    "three helpers, and room for lots of hungry guests.",
    icon=icon_cafe3(), brain="cafeteria", high=5, ticket=LEVELS["cafeteria3"]["ticket"], fun=LEVELS["cafeteria3"]["fun"],
    beauty=LEVELS["cafeteria3"]["beauty"], cap=len(_S3), time=EAT, food=True,
    mobs=[staff(x0 + 1.5, 11.5) for x0, *_ in _STALLS],
    counters=[[x0 + 1, 10] for x0, *_ in _STALLS], seats=_S3, queue_z=9.4, front_z=0.5, order=ORDER,
    treats=treats(M.PIZZA_COUNTER, M.BURGER_COUNTER, M.SUNDAE_COUNTER, M.FRIES_COUNTER, M.SODA_MACHINE), rev=REV, ADDONS=True, NEEDS=NEEDS)

THINGS = [CAFETERIA1, CAFETERIA2, CAFETERIA3]
THING = {t["key"]: t for t in THINGS}


# ================================================================ the add-ons
# Little stalls built onto the cafeteria's sides (they were stands of their own until 2026-12-22). A park buys them one by
# one; a cafeteria remembers its add-ons in the order they were bought, each with its side: th.adds = [["hot_dogs", "r"], ...].
# What a cafeteria with add-ons looks like is put together from its level and the add-ons' pieces: `compose` here (for
# the checks and the tests) and scripts/addons.js (in the game) do the same sums.
def _plus(b, x, y, z=1):
    """A plus shape, 3 x 3, lying flat round (x, y, z)."""
    return [(b, x - 1, y, z, x + 1, y, z), (b, x, y, z - 1, x, y, z + 1)]


def _wool(c):
    return f"minecraft:{c}_wool"


# the giant treats on the roofs: 3 squares wide (x 0..2, z from 0), up to 4 high from y
def _top_lemon(y):
    return [*_plus(_wool("yellow"), 1, y), (_wool("yellow"), 0, y + 1, 0, 2, y + 1, 2), *_plus(_wool("yellow"), 1, y + 2),
            (_wool("lime"), 1, y + 3, 1, 2, y + 3, 1)]


def _top_ice(y):
    t = "minecraft:orange_terracotta"
    return [(t, 1, y, 1, 1, y, 1), *_plus(t, 1, y + 1), (_wool("pink"), 0, y + 2, 0, 2, y + 2, 2), *_plus(_wool("white"), 1, y + 3),
            ("minecraft:red_concrete", 1, y + 3, 1, 1, y + 3, 1)]


def _top_dog(y):
    bun = "minecraft:smooth_sandstone"
    return [(bun, 0, y, 0, 2, y, 4), (bun, 0, y + 1, 0, 0, y + 1, 4), (bun, 2, y + 1, 0, 2, y + 1, 4),
            ("minecraft:red_terracotta", 1, y + 1, 0, 1, y + 2, 5), ("minecraft:yellow_carpet", 1, y + 3, 0, 1, y + 3, 5)]


def _top_popcorn(y):
    return [("minecraft:red_concrete", 0, y, 0, 2, y + 1, 2), ("minecraft:white_concrete", 1, y, 0, 1, y + 1, 2), ("minecraft:white_concrete", 0, y, 1, 2, y + 1, 1),
            (_wool("yellow"), 0, y + 2, 0, 2, y + 2, 2), (_wool("white"), 1, y + 2, 0, 1, y + 2, 0), *_plus(_wool("yellow"), 1, y + 3), (_wool("white"), 1, y + 3, 1, 1, y + 3, 1)]


def _top_candy(y):
    p, b = _wool("pink"), _wool("light_blue")
    return [("minecraft:quartz_pillar", 1, y, 1, 1, y, 1), *_plus(p, 1, y + 1), (p, 0, y + 2, 0, 2, y + 2, 2), (b, 0, y + 2, 0, 0, y + 2, 0),
            (b, 2, y + 1, 1, 2, y + 1, 1), *_plus(p, 1, y + 3)]


def _top_cupcake(y):
    out = [(("minecraft:orange_terracotta" if (x + z) % 2 else "minecraft:brown_terracotta"), x, y, z, x, y, z) for x in range(3) for z in range(3)]
    return out + [(_wool("pink"), 0, y + 1, 0, 2, y + 1, 2), (_wool("yellow"), 0, y + 1, 0, 0, y + 1, 0), (_wool("light_blue"), 2, y + 1, 0, 2, y + 1, 0),
                  *_plus(_wool("pink"), 1, y + 2), ("minecraft:red_concrete", 1, y + 3, 1, 1, y + 3, 1)]


def _top_cup(y):
    return [(_wool("orange"), 0, y, 0, 2, y, 2), (_wool("yellow"), 0, y + 1, 0, 2, y + 1, 2), (_wool("pink"), 0, y + 2, 0, 2, y + 2, 2),
            ("minecraft:red_concrete", 1, y + 3, 1, 1, y + 3, 1)]


def _top_donut(y):
    m = "minecraft:magenta_concrete"
    return [(m, 0, y, 1, 2, y + 2, 1), ("minecraft:stripped_oak_log", 0, y, 2, 2, y + 2, 2), (AIR, 1, y + 1, 1, 1, y + 1, 2),
            ("minecraft:yellow_concrete", 0, y + 2, 1, 0, y + 2, 1), ("minecraft:light_blue_concrete", 2, y + 1, 1, 2, y + 1, 1),
            ("minecraft:white_concrete", 1, y, 1, 1, y, 1)]


def _addon(key, name, price, stars, fun, counters, wall, tile, wool, words, top, icon, says):
    return dict(key=key, name=name, price=price, stars=stars, ticket=1, fun=fun, counters=counters, width=len(counters) + 2, wall=f"minecraft:{wall}_concrete",
                tile=f"minecraft:{tile}_concrete", wool=[_wool(c) for c in wool], words=words, top=top, icon=f"textures/park/items/{icon}", says=says)


ADDONS = [
    _addon("lemonade", "Lemonade Bar", 150, 0, 4, [M.LEMONADE_STAND], "yellow", "yellow", ("yellow", "white"), "LEMONADE", _top_lemon, "kit_lemonade",
           "Cold lemonade for hot, thirsty guests, under a giant lemon."),
    _addon("ice_cream", "Ice Cream Bar", 300, 1, 5, [M.ICE_STAND], "pink", "pink", ("pink", "white"), "ICE CREAM", _top_ice, "kit_ice_cream",
           "Ice cream in pink, mint and chocolate, under a giant cone."),
    _addon("hot_dogs", "Hot Dog Stand", 500, 1, 7, [M.HOT_DOG_COUNTER], "red", "yellow", ("red", "yellow"), "HOT DOGS", _top_dog, "hot_dog",
           "Sizzling hot dogs with ketchup and mustard, and nothing else! There is a giant hot dog on the roof."),
    _addon("popcorn", "Popcorn Bar", 700, 3, 7, [M.POPCORN_CART], "red", "red", ("red", "white"), "POPCORN", _top_popcorn, "kit_popcorn",
           "Pop, pop, pop! Warm popcorn, under a giant box of it."),
    _addon("snack_shack", "Snack Shack", 1000, 2, 9, [M.SHACK_COUNTER, M.COTTON_CART], "light_blue", "pink", ("pink", "light_blue"), "SNACK SHACK\u00a7r\nChips and\ncotton candy",
           _top_candy, "kit_cotton_candy", "Bags of chips and fluffy cotton candy, side by side, under a giant cotton candy."),
    _addon("dessert_bar", "Dessert Bar", 2000, 5, 9, [M.CUPCAKE_COUNTER, M.CHOC_FOUNTAIN], "magenta", "purple", ("purple", "pink"), "DESSERT BAR\u00a7r\nCupcakes and\nchocolate",
           _top_cupcake, "cupcake", "Cupcakes, and strawberries dipped in a chocolate fountain, under a giant cupcake."),
    _addon("smoothies", "Smoothie Bar", 3000, 8, 12, [M.SMOOTHIE_BAR], "orange", "lime", ("orange", "yellow"), "SMOOTHIES", _top_cup, "kit_smoothie",
           "Cold fruit smoothies in every colour, under a giant cup."),
    _addon("donuts", "Donut Bar", 6000, 13, 16, [M.DONUT_BAR], "pink", "white", ("magenta", "white"), "DONUTS", _top_donut, "kit_donuts",
           "Ring donuts with sprinkles, under a giant donut."),
]
ADDON = {a["key"]: a for a in ADDONS}
TOP = 4                  # the giant treats stand this high over the roof
CAFETERIA1["_sold"] = ADDONS      # (core_gen.check counts their points)


def wing(a, base):
    """An add-on's piece for a level, in its own squares: x 0 is the column beside the cafeteria, counting away from it. A
    table column, a column for each counter, and an aisle. -> {"blocks", "seats", "counters", "mobs"}"""
    d, cz, roof = base["size"][1], base["counters"][0][1], base["high"] - 1
    end, n = a["width"] - 1, len(a["counters"])
    tb, seats = tables([(0, 2, end + 0.5)], "minecraft:cherry_stairs")
    blocks_ = [
        *checker(WHITE_C, a["tile"], 0, 0, end, d - 1),
        (a["wall"], 0, 1, cz, end, 1, cz), (lantern(), end, 2, cz, end, 2, cz),
        *[(facing(c, "-z"), 1 + i, 1, cz, 1 + i, 1, cz) for i, c in enumerate(a["counters"])],
        (WHITE_C, 0, 1, d - 1, end, roof - 1, d - 1), (a["wall"], end, 1, cz + 1, end, roof - 1, d - 1),
        (sign("-z", "\u00a7l" + a["words"]), 1, roof - 1, cz + 1, 1, roof - 1, cz + 1),
        *tb, (FENCE, 0, 2, 2, 0, roof - 1, 2),                                   # (the table's pole holds up the roof)
        *striped(*a["wool"], 0, end, roof, 0, d - 1),
        *a["top"](roof + 1),
    ]
    return {"blocks": blocks_, "seats": seats, "counters": [[1 + i, cz] for i in range(n)], "mobs": [staff(1.5 + i, d - 1.5) for i in range(n)]}


def compose(base, adds):
    """A cafeteria level with add-ons [[key, "l" or "r"], ...]: the +x side is "r"; the first one on a side stands next to
    the cafeteria, later ones further out. On the "l" side x counts the other way. (The same as scripts/addons.js.)"""
    w, d = base["size"]
    left = sum(ADDON[k]["width"] for k, side in adds if side == "l")
    right = sum(ADDON[k]["width"] for k, side in adds if side == "r")
    t = dict(base, size=[left + w + right, d], high=base["high"] + (TOP if adds else 0), enter=[base["enter"][0] + left, -1])
    # (what stands in the cafeteria's front corners would be in the way along the front row: the sign goes onto a counter)
    blocks_ = []
    for spec, x0, y0, z0, x1, y1, z1 in base["_blocks"]:
        if y0 >= 1 and z0 == z1 == 0 and x0 == x1 and (x0 == 0 and left or x0 == w - 1 and right):
            continue
        blocks_.append((spec, x0 + left, y0, z0, x1 + left, y1, z1))
    everyone = list(range(len(base["counters"])))
    seats = [dict(s, at=[s["at"][0] + left, *s["at"][1:]], aisle=s["aisle"] + left, counters=everyone) for s in base["seats"]]
    counters = [[x + left, z] for x, z in base["counters"]]
    mobs = [dict(m, at=[m["at"][0] + left, *m["at"][1:]]) for m in base["mobs"]]
    t["treats"] = dict(base["treats"])
    out = {"l": 0, "r": 0}
    for key, side in adds:
        a = ADDON[key]
        p, far = wing(a, base), out[side]
        out[side] += a["width"]
        sq = (lambda x: left + w + far + x) if side == "r" else (lambda x: left - 1 - far - x)
        point = (lambda x: left + w + far + x) if side == "r" else (lambda x: left - far - x)
        mine = [len(counters) + i for i in range(len(p["counters"]))]
        for spec, x0, y0, z0, x1, y1, z1 in p["blocks"]:
            blocks_.append((spec, min(sq(x0), sq(x1)), y0, z0, max(sq(x0), sq(x1)), y1, z1))
        seats += [dict(s, at=[point(s["at"][0]), *s["at"][1:]], aisle=point(s["aisle"]), counters=mine) for s in p["seats"]]
        counters += [[sq(x), z] for x, z in p["counters"]]
        mobs += [dict(m, at=[point(m["at"][0]), m["at"][1], m["at"][2]]) for m in p["mobs"]]
        t["treats"].update(treats(*a["counters"]))
        t["ticket"] += a["ticket"] * PAY
        t["fun"] += a["fun"]
    if left:
        cz = base["counters"][0][1]
        blocks_.append((SIGN, 0, 2, cz, 0, 2, cz))           # (on the outermost add-on's counter: the front row must stay free)
    t.update(_blocks=blocks_, seats=seats, counters=counters, mobs=mobs, cap=len(seats))
    return t


def check():
    """In every plan: nothing stands where guests walk (front row, queues, the row before the counters, the aisles)."""
    keys = [a["key"] for a in ADDONS]
    for base in THINGS:
        for adds in [[]] + [[[k, side]] for k in keys for side in "lr"] + [[[k, "lr"[i % 2]] for i, k in enumerate(keys)], [[k, "r"] for k in keys]]:
            t = compose(base, adds)
            cells = {}
            for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
                assert 0 <= x0 <= x1 < t["size"][0] and 0 <= z0 <= z1 < t["size"][1] and 0 <= y0 <= y1 <= t["high"], (t["key"], adds, spec)
                for x in range(x0, x1 + 1):
                    for y in range(y0, y1 + 1):
                        for z in range(z0, z1 + 1):
                            cells[(x, y, z)] = spec if isinstance(spec, str) else spec["id"]
            solid = {(x, z) for (x, y, z) in cells if y in (1, 2)}
            walk = lambda x0, z0, x1, z1: {(int(x0 + (x1 - x0) * i / 200), int(z0 + (z1 - z0) * i / 200)) for i in range(201)}
            front, row, ent = t["front_z"], t["queue_z"], t["enter"][0] + 0.5
            used = set()
            for s in t["seats"]:
                for k in s.get("counters", range(len(t["counters"]))):
                    cx = t["counters"][k][0] + 0.5
                    used |= walk(ent, front, cx, front) | walk(cx, front, cx, row) | walk(cx, row, s["aisle"], row)
                used |= walk(s["aisle"], row, s["aisle"], front) | walk(s["aisle"], front, ent, front)
                x, y, z = s["at"]
                assert "stairs" in cells[(int(x), 1, int(z))], (t["key"], adds, "a seat without a chair", s)
            assert not used & solid, (t["key"], adds, sorted(used & solid))
            assert len({tuple(s["at"]) for s in t["seats"]}) == t["cap"], t["key"]
            for x, z in t["counters"]:
                assert cells[(x, 1, z)] in t["treats"], (t["key"], adds, "no counter", x, z)


def table_js():
    """The add-ons' pieces for scripts/addons.js: their block kinds are numbered on their own (WING_SPECS)."""
    specs, seen, out = [], {}, []

    def num(spec):
        s = {"id": spec} if isinstance(spec, str) else dict(spec)
        k = json.dumps(s, sort_keys=True)
        if k not in seen:
            seen[k] = len(specs)
            specs.append(s)
        return seen[k]
    sign_no = num(SIGN)
    for a in ADDONS:
        levels = {}
        for base in THINGS:
            p = wing(a, base)
            levels[base["key"]] = {**p, "blocks": [[num(b[0]), *b[1:]] for b in p["blocks"]]}
        out.append({**{k: a[k] for k in ("key", "name", "price", "stars", "fun", "width", "icon", "says")}, "ticket": a["ticket"] * PAY,
                    "treats": treats(*a["counters"]), "levels": levels})
    return ("// MADE BY tools/make_park.py from tools/park/things/cafeteria.py - change it there, not here.\n"
            f"export const TOP = {TOP};\nexport const SIGN_SPEC = {sign_no};\n"
            f"export const WING_SPECS = {json.dumps(specs)};\n"
            f"export const TREAT_NAMES = {json.dumps(M.TREAT_NAMES)};\n"
            "export const WINGS = [\n" + ",\n".join(json.dumps(a, separators=(",", ":")) for a in out) + "\n];\n")


def build(pack):
    check()
    M.build(pack)
