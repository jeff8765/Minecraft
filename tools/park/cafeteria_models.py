"""Models for the cafeteria module (tools/park/things/cafeteria.py): the food counters (pizza, burgers, sundaes, fries,
the soda machine), the add-ons' own counters (the Snack Shack's snacks, the Dessert Bar's cupcakes and chocolate
fountain; the other add-ons use the counters of the old stands: starter, pools_models, more_models), the café table (a sun umbrella's pole is a fence on top of it), and the treat a player gets at each.

Block models are little boxes in pixels (x and z -8..8, y 0..16, the front toward -z): see tools/park/blocks.py.
"""
from . import blocks
from .common import grid, hexc, outline, shade
from .more_models import COTTON, COTTON_CART, DONUT, DONUT_BAR, POPCORN, POPCORN_CART, SMOOTHIE, SMOOTHIE_BAR
from .pools_models import HOT_DOG_ID, ICE_CREAM_ID, ICE_STAND_ID as ICE_STAND, SNACK_ID as HOT_DOG_COUNTER
from .pools_models import _ice_cabinet, _waffle, PINK, MINT, CREAM, CHOC, WHITE, RED, STEEL

PIZZA_COUNTER = "park:pizza_counter"
BURGER_COUNTER = "park:burger_counter"
SUNDAE_COUNTER = "park:sundae_counter"
TABLE = "park:cafe_table"
PIZZA = "park:pizza"
BURGER = "park:burger"
SUNDAE = "park:sundae"
FRIES_COUNTER, SODA_MACHINE = "park:fries_counter", "park:soda_machine"
SHACK_COUNTER, CUPCAKE_COUNTER, CHOC_FOUNTAIN = "park:snack_shack_counter", "park:cupcake_counter", "park:chocolate_fountain"
FRIES, SODA, CHIPS, CUPCAKE, STRAWBERRY = "park:fries", "park:soda", "park:chips", "park:cupcake", "park:choc_strawberry"
LEMONADE_STAND, LEMONADE = "park:lemonade_stand", "park:lemonade"      # (made by things/starter.py)
TREATS = {PIZZA_COUNTER: PIZZA, BURGER_COUNTER: BURGER, SUNDAE_COUNTER: SUNDAE, FRIES_COUNTER: FRIES, SODA_MACHINE: SODA,
          SHACK_COUNTER: CHIPS, COTTON_CART: COTTON, CUPCAKE_COUNTER: CUPCAKE, CHOC_FOUNTAIN: STRAWBERRY,
          LEMONADE_STAND: LEMONADE, ICE_STAND: ICE_CREAM_ID, HOT_DOG_COUNTER: HOT_DOG_ID, POPCORN_CART: POPCORN, SMOOTHIE_BAR: SMOOTHIE,
          DONUT_BAR: DONUT}
TREAT_NAMES = {PIZZA: "a slice of pizza", BURGER: "a burger", SUNDAE: "an ice cream sundae", FRIES: "hot crispy fries", SODA: "a cold fizzy soda",
               CHIPS: "a bag of chips", COTTON: "fluffy cotton candy", CUPCAKE: "a cupcake", STRAWBERRY: "a strawberry dipped in chocolate",
               LEMONADE: "a cup of lemonade", ICE_CREAM_ID: "an ice cream cone", HOT_DOG_ID: "a hot dog", POPCORN: "a box of popcorn",
               SMOOTHIE: "a fruit smoothie", DONUT: "a ring donut"}

CRUST, CHEESE, SAUCE, PEPPERONI = hexc("e0a452"), hexc("f6d04a"), hexc("d8432a"), hexc("a8281e")
BUN, PATTY, LETTUCE, TOMATO = hexc("e8a850"), hexc("7a4424"), hexc("6cc040"), hexc("e8463c")
GREEN = hexc("3a9a4a")


def _flat(c):
    return lambda face, x, y, w, h: c


def _edge(c, k=-26):
    return lambda face, x, y, w, h: shade(c, k) if x in (0, w - 1) or y in (0, h - 1) else c


# ---------------------------------------------------------------- counters
def _cabinet(a, b, trim):
    """A counter's cabinet: stripes of a and b on the front with a trim colour round the edge."""
    def paint(face, x, y, w, h):
        if face == "front":
            if y in (0, h - 1) or x in (0, w - 1):
                return trim
            return a if (x // 2) % 2 == 0 else b
        if face in ("top", "bottom"):
            return shade(WHITE, -10)
        return a if y % 4 < 2 else b
    return paint


def _checks(a, b):
    """A checked cabinet (the pizza counter: red and white like an Italian tablecloth)."""
    def paint(face, x, y, w, h):
        if face in ("top", "bottom"):
            return shade(WHITE, -10)
        if y in (0, h - 1):
            return shade(a, -40)
        return a if ((x // 2) + (y // 2)) % 2 == 0 else b
    return paint


def _pizza_top(face, x, y, w, h):
    if face == "top":
        if x in (0, w - 1) or y in (0, h - 1):
            return CRUST
        if (x, y) in {(2, 2), (5, 3), (3, 6), (7, 6), (6, 2), (2, 5)}:
            return PEPPERONI
        return CHEESE
    return CRUST


def pizza_boxes():
    return [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _checks(RED, WHITE)},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(STEEL, -20)},
        {"origin": (-6.5, 11, -4.5), "size": (9, 0.5, 9), "paint": _edge(hexc("b8864a"), -30)},     # the wooden board
        {"origin": (-6, 11.5, -4), "size": (8, 0.8, 8), "paint": _pizza_top},                      # a whole pizza
        {"origin": (3.5, 11, -3), "size": (3, 0.6, 3), "paint": _pizza_top},                       # a slice on a plate
        {"origin": (3, 11, 1.5), "size": (4, 5, 4), "paint": _edge(hexc("2a8a3a"), -30)},         # a jar of herbs
    ]


def _burger(y0, x0, z0, s=4.0):
    k = s / 4
    return [
        {"origin": (x0, y0, z0), "size": (s, 1 * k, s), "paint": _flat(BUN)},
        {"origin": (x0 - 0.25, y0 + 1 * k, z0 - 0.25), "size": (s + 0.5, 1 * k, s + 0.5), "paint": _flat(PATTY)},
        {"origin": (x0 - 0.4, y0 + 2 * k, z0 - 0.4), "size": (s + 0.8, 0.4 * k, s + 0.8), "paint": _flat(LETTUCE)},
        {"origin": (x0, y0 + 2.4 * k, z0), "size": (s, 1.4 * k, s), "paint": _flat(shade(BUN, 10))},
    ]


def burger_boxes():
    return [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _cabinet(hexc("f2c230"), RED, shade(RED, -40))},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(STEEL, -20)},
        {"origin": (-7, 11, -5), "size": (8, 0.5, 9), "paint": lambda f, x, y, w, h: hexc("2a2a2e") if x % 2 else hexc("55555c")},
        *_burger(11.5, -6, -4), *_burger(11.5, -6, 0.5),
        {"origin": (3, 11, -3), "size": (3.5, 4, 2.5), "paint": _flat(RED)},                       # a box of chips
        {"origin": (3.3, 15, -2.8), "size": (0.6, 1, 0.6), "paint": _flat(hexc("f6d04a"))},
        {"origin": (4.4, 15, -2.2), "size": (0.6, 1, 0.6), "paint": _flat(hexc("f6d04a"))},
        {"origin": (5.5, 15, -2.6), "size": (0.6, 1, 0.6), "paint": _flat(hexc("f6d04a"))},
    ]


def _glass(face, x, y, w, h):
    return hexc("e8f6fa") if (x + y) % 5 else hexc("ffffff")


def _sundae(x0, z0, scoop):
    return [
        {"origin": (x0 + 0.75, 11, z0 + 0.75), "size": (1.5, 1.5, 1.5), "paint": _glass},           # the foot
        {"origin": (x0, 12.5, z0), "size": (3, 2, 3), "paint": _glass},                             # the bowl
        {"origin": (x0 + 0.25, 14.5, z0 + 0.25), "size": (2.5, 1, 2.5), "paint": _flat(scoop)},
        {"origin": (x0 + 1, 15.5, z0 + 1), "size": (1, 0.5, 1), "paint": _flat(hexc("d8283a"))},    # a cherry
    ]


def sundae_boxes():
    return [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _ice_cabinet},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(hexc("f4f4ee"), -18)},
        *_sundae(-6.5, -4, PINK), *_sundae(-1.5, -4, MINT), *_sundae(3.5, -4, CHOC),
        {"origin": (-5, 11, 2), "size": (1.5, 2.5, 1.5), "paint": _waffle},
        {"origin": (-5.5, 13.5, 1.5), "size": (2.5, 2, 2.5), "paint": _flat(CREAM)},
    ]


def _fries(x0, z0, tall=3.0):
    """A red paper box with fries sticking out."""
    out = [{"origin": (x0, 11, z0), "size": (3.5, tall, 2.5), "paint": _flat(RED)}]
    for i, (dx, dz, h) in enumerate(((0.2, 0.3, 1.8), (1.0, 1.3, 2.4), (1.7, 0.4, 2.8), (2.5, 1.2, 2.0), (0.4, 1.5, 1.4), (2.6, 0.2, 1.3))):
        out.append({"origin": (x0 + dx, 11 + tall, z0 + dz), "size": (0.7, h, 0.7), "paint": _flat(hexc("f6d04a" if i % 2 else "ffe27a"))})
    return out


def fries_boxes():
    basket = lambda f, x, y, w, h: hexc("8a949c") if (x + y) % 2 else hexc("d0d8de")
    return [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _cabinet(hexc("ffd23f"), WHITE, RED)},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(STEEL, -20)},
        *_fries(-7, -5), *_fries(-2, -5), *_fries(3, -5),
        {"origin": (-6, 11, 0.5), "size": (6, 2.5, 5), "paint": basket},                           # the frying basket
        {"origin": (-5.5, 13.5, 1), "size": (5, 1, 4), "paint": lambda f, x, y, w, h: hexc("f6d04a") if (x + y) % 2 else hexc("e8b83a")},
        {"origin": (0, 12, 2.5), "size": (4, 0.8, 0.8), "paint": _flat(hexc("3a3a44"))},           # its handle
        {"origin": (5, 11, 2), "size": (1.8, 3.6, 1.8), "paint": _flat(RED)},                      # ketchup
        {"origin": (5.5, 14.6, 2.5), "size": (0.8, 1, 0.8), "paint": _flat(WHITE)},
    ]


SODAS = ["d8283a", "ff9a2a", "6fd040", "8a4ae0"]           # cola red, orange, lime, grape


def _soda_front(face, x, y, w, h):
    """The soda machine: a row of bright flavour buttons over the taps."""
    if face != "front":
        return hexc("c8d0d6") if x not in (0, w - 1) else hexc("9aa4ab")
    if y < 2:
        return hexc("3f8fe0")
    if 2 <= y <= 4 and 1 <= x < w - 1:
        return hexc(SODAS[min(3, (x - 1) * 4 // (w - 2))])
    return hexc("e8eef2")


def soda_boxes():
    out = [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _cabinet(hexc("3f8fe0"), WHITE, hexc("2a5fa8"))},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(STEEL, -20)},
        {"origin": (-7, 11, 0), "size": (14, 5, 5), "paint": _soda_front},
        {"origin": (-7, 14.5, -1.5), "size": (14, 1.5, 1.5), "paint": _flat(hexc("e8eef2"))},
    ]
    for i, c in enumerate(SODAS):
        x = -6.6 + i * 3.6
        out += [{"origin": (x, 11, -4.5), "size": (2.2, 2.8, 2.2), "paint": _flat(hexc(c))},       # a cup of each
                {"origin": (x - 0.1, 13.8, -4.6), "size": (2.4, 0.5, 2.4), "paint": _flat(WHITE)},
                {"origin": (x + 1.2, 14.3, -3.8), "size": (0.5, 1.7, 0.5), "paint": _flat(RED)}]   # a straw
    return out


def shack_boxes():
    """The Snack Shack's counter: bags of chips on a rack, a jar of sweets, a stack of cups."""
    out = [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _cabinet(PINK, hexc("a8dcf8"), WHITE)},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(hexc("f4f4ee"), -18)},
    ]

    def bag(c):
        return lambda f, x, y, w, h: shade(hexc(c), -40) if y in (0, h - 1) else hexc("ffe27a") if y == h // 2 else hexc(c)
    for i, c in enumerate(("e8463c", "3f8fe0", "3fae4a")):
        out.append({"origin": (-7.2 + i * 3.4, 11, -4), "size": (3, 4.5, 1.5), "paint": bag(c)})
    for i, c in enumerate(("ff9a2a", "8a4ae0", "e8463c")):
        out.append({"origin": (-6.4 + i * 3.4, 11, -0.5), "size": (3, 5, 1.5), "paint": bag(c)})
    sweets = [hexc(c) for c in ("ff6fa5", "ffd23f", "6fd0e8", "7ccf3a")]
    out += [{"origin": (4, 11, -4), "size": (3, 3.4, 3), "paint": lambda f, x, y, w, h: sweets[(x * 2 + y * 3) % 4]},
            {"origin": (3.8, 14.4, -4.2), "size": (3.4, 0.7, 3.4), "paint": _flat(RED)},
            {"origin": (4.5, 11, 1), "size": (2.2, 4.5, 2.2), "paint": lambda f, x, y, w, h: WHITE if y % 2 else hexc("a8dcf8")}]
    return out


def _cupcake(x0, z0, frosting, y0=11.0):
    wrap = lambda f, x, y, w, h: hexc("c08850") if x % 2 else hexc("8a5a30")
    return [
        {"origin": (x0, y0, z0), "size": (3, 1.8, 3), "paint": wrap},
        {"origin": (x0 - 0.25, y0 + 1.8, z0 - 0.25), "size": (3.5, 1, 3.5), "paint": _flat(frosting)},
        {"origin": (x0 + 0.5, y0 + 2.8, z0 + 0.5), "size": (2, 0.8, 2), "paint": _flat(shade(frosting, 16))},
        {"origin": (x0 + 1, y0 + 3.6, z0 + 1), "size": (1, 0.8, 1), "paint": _flat(hexc("d8283a"))},
    ]


def cupcake_boxes():
    return [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _cabinet(hexc("d8b0f0"), CREAM, hexc("a870d0"))},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(hexc("f4f4ee"), -18)},
        *_cupcake(-6.8, -4.5, PINK), *_cupcake(-1.6, -4.5, MINT), *_cupcake(3.6, -4.5, CREAM),
        *_cupcake(-6.8, 1.5, CHOC), *_cupcake(-1.6, 1.5, hexc("a8dcf8")), *_cupcake(3.6, 1.5, PINK),
    ]


def choc_boxes():
    """The chocolate fountain: three bowls, one over the other, with chocolate running down; strawberries beside it."""
    d, m = CHOC, hexc("a8683c")
    run = lambda f, x, y, w, h: m if (x * 3 + y) % 4 == 0 else d
    out = [
        {"origin": (-8, 0, -6), "size": (16, 9, 12), "paint": _cabinet(CHOC, CREAM, hexc("5e3218"))},
        {"origin": (-8, 9, -7), "size": (16, 1, 14), "paint": _edge(hexc("f4f4ee"), -18)},
        {"origin": (-4, 10, -3.5), "size": (8, 1.4, 8), "paint": run},
        {"origin": (-1.2, 11.4, -0.7), "size": (2.4, 4, 2.4), "paint": run},
        {"origin": (-2.6, 12.8, -2.1), "size": (5.2, 0.9, 5.2), "paint": run},
        {"origin": (-1.8, 15, -1.3), "size": (3.6, 0.9, 3.6), "paint": run},
    ]
    for x, z in ((-7.4, -5.5), (-7.4, -2), (5.4, -5.5), (5.4, -2), (5.4, 1.5), (-7.4, 1.5)):
        out += [{"origin": (x, 10, z), "size": (2, 1.6, 2), "paint": _flat(d)},
                {"origin": (x, 11.6, z), "size": (2, 1, 2), "paint": _flat(hexc("e8323c"))},
                {"origin": (x + 0.5, 12.6, z + 0.5), "size": (1, 0.5, 1), "paint": _flat(hexc("3fae4a"))}]
    return out


# ---------------------------------------------------------------- tables (top at the block's top: chairs are stairs)
def _cloth(face, x, y, w, h):
    if face == "top":
        return RED if ((x // 2) + (y // 2)) % 2 == 0 else WHITE
    if face == "bottom":
        return shade(WHITE, -30)
    return RED if (x // 2) % 2 == 0 else WHITE


def table_boxes():
    return [
        {"origin": (-7, 14.5, -7), "size": (14, 1.5, 14), "paint": _cloth},
        {"origin": (-1.5, 0, -1.5), "size": (3, 14.5, 3), "paint": _edge(hexc("8a6a40"), -20)},
        {"origin": (-4, 0, -4), "size": (8, 1, 8), "paint": _edge(hexc("6a5030"), -20)},
    ]


# ---------------------------------------------------------------- the treats
def pizza_icon():
    return outline(grid([
        "................",
        "................",
        "..CCCCCCCCCCCC..",
        "..CccccccccccC..",
        "...SyyyyyyyyS...",
        "...SyPPyyyyyS...",
        "....yPPyyPPy....",
        "....yyyyyPPy....",
        ".....yyyyyy.....",
        ".....yPPyyy.....",
        "......PPyy......",
        "......yyyy......",
        ".......yy.......",
        ".......yy.......",
        "................",
        "................",
    ], {"C": "c07a30", "c": "e0a452", "S": "d8432a", "y": "f6d04a", "P": "a8281e"}), hexc("4a2a10"))


def burger_icon():
    return outline(grid([
        "................",
        "................",
        "................",
        ".....bbbbbb.....",
        "...bbbwbbwbbb...",
        "..bbwbbbbbbwbb..",
        "..bbbbbbbbbbbb..",
        ".GGGGGGGGGGGGGG.",
        "..TTTTTTTTTTTT..",
        "..YYYYYYYYYYYY..",
        "..PPPPPPPPPPPP..",
        "..PPPPPPPPPPPP..",
        "..BBBBBBBBBBBB..",
        "...BBBBBBBBBB...",
        "................",
        "................",
    ], {"b": "e8a850", "w": "fff2c8", "G": "6cc040", "T": "e8463c", "Y": "f6d04a", "P": "7a4424", "B": "d89040"}),
        hexc("4a2a10"))


def sundae_icon():
    return outline(grid([
        "................",
        ".......R........",
        "......R.........",
        ".....WWWW.......",
        "...PPPWWMMM.....",
        "..PPPPPMMMMM....",
        "..PPCCCCCCMM....",
        ".gCCCCCCCCCCg...",
        ".ggggggggggggg..",
        "..ggggggggggg...",
        "...ggggggggg....",
        ".....ggggg......",
        "......ggg.......",
        "......ggg.......",
        "....ggggggg.....",
        "................",
    ], {"R": "d8283a", "W": "fbfbf4", "P": "f7a8c8", "M": "a8e8c8", "C": "8a5230", "g": "d8f0f8"}), hexc("2a3a48"))


def fries_icon():
    return outline(grid([
        "................",
        "....y..Y..y.....",
        "...YyY.y.YyY....",
        "...YyYyYyYyY....",
        "...YyYyYyYyYy...",
        "...YyYyYyYyYy...",
        "..RYyYyYyYyYyR..",
        "..RRRyYyYyYRRR..",
        "..RRRRRRRRRRRR..",
        "...RRRWWWWRRR...",
        "...RRWRRRRWRR...",
        "...RRRWWWWRRR...",
        "...RRRRRRRRRR...",
        "....RRRRRRRR....",
        "....RRRRRRRR....",
        "................",
    ], {"Y": "f6d04a", "y": "e0a83a", "R": "d8283a", "W": "fbfbf4"}), hexc("4a2a10"))


def soda_icon():
    return outline(grid([
        "................",
        ".........RR.....",
        "........RR......",
        "........W.......",
        "....WWWWRWWW....",
        "...WWWWWWWWWW...",
        "....bbbbbbbb....",
        "....bBBBBBBb....",
        "....BBWWWBBB....",
        "....BWBBBWBB....",
        ".....BWWWBB.....",
        ".....BBBBWB.....",
        ".....BWWWBB.....",
        ".....BBBBBB.....",
        "......BBBB......",
        "................",
    ], {"W": "fbfbf4", "R": "e8463c", "b": "8ab8f0", "B": "3f8fe0"}), hexc("1a2a48"))


def chips_icon():
    return outline(grid([
        "................",
        "...OOOOOOOOOO...",
        "...OrOrOrOrOO...",
        "....RRRRRRRR....",
        "....RRRRRRRR....",
        "...RRYYYYYYRR...",
        "...RYYYyyYYYR...",
        "...RYYyyyyYYR...",
        "...RYYYyyYYYR...",
        "...RRYYYYYYRR...",
        "....RRRRRRRR....",
        "....RRWWWWRR....",
        "....RRRRRRRR....",
        "...OrOrOrOrOO...",
        "...OOOOOOOOOO...",
        "................",
    ], {"O": "b83028", "r": "8a201a", "R": "e8463c", "Y": "ffd23f", "y": "e0a83a", "W": "fbfbf4"}))


def cupcake_icon():
    return outline(grid([
        "................",
        ".......RR.......",
        ".......RR.......",
        "......PPPP......",
        ".....PPwPPP.....",
        "....PPPPPPPP....",
        "...PwPPPYPPPP...",
        "...PPPBPPPPwP...",
        "..PPPPPPPPPPPP..",
        "..PPYPPPPPBPPP..",
        "...cCcCcCcCcC...",
        "...cCcCcCcCcC...",
        "....CcCcCcCc....",
        "....CcCcCcCc....",
        "................",
        "................",
    ], {"R": "d8283a", "P": "f7a8c8", "w": "ffffff", "Y": "ffd23f", "B": "6fc8ff", "c": "c08850", "C": "8a5a30"}), hexc("4a2a10"))


def strawberry_icon():
    return outline(grid([
        "................",
        "......GG.GG.....",
        ".....GGGGGG.....",
        "....RRGGGGRR....",
        "...RRRRGGRRRR...",
        "...RRyRRRRyRR...",
        "...RRRRRRRRRR...",
        "...CRRRRRRRRC...",
        "...CCRRCCRRCC...",
        "...CcCCCCCCCC...",
        "....CcCCCCCC....",
        "....CcCCCCCC....",
        ".....CCCCCC.....",
        "......CCCC......",
        ".......CC.......",
        "................",
    ], {"G": "3fae4a", "R": "e8323c", "y": "ffe27a", "C": "6a3a1c", "c": "a8683c"}), hexc("2a1408"))


def build(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    blocks.add(pack, PIZZA_COUNTER, "Pizza Counter", pizza_boxes(), turn=True, category="none", components=tap)
    blocks.add(pack, BURGER_COUNTER, "Burger Counter", burger_boxes(), turn=True, category="none", components=tap)
    blocks.add(pack, SUNDAE_COUNTER, "Sundae Counter", sundae_boxes(), turn=True, category="none", components=tap)
    for ident, name, boxes in ((FRIES_COUNTER, "Fries Counter", fries_boxes()), (SODA_MACHINE, "Soda Machine", soda_boxes()),
                               (SHACK_COUNTER, "Snack Shack Counter", shack_boxes()), (CUPCAKE_COUNTER, "Cupcake Counter", cupcake_boxes()),
                               (CHOC_FOUNTAIN, "Chocolate Fountain", choc_boxes())):
        blocks.add(pack, ident, name, boxes, turn=True, category="none", components=tap)
    for ident, name, icon, food, secs in ((FRIES, "Fries", fries_icon(), 4, 1.4), (SODA, "Soda", soda_icon(), 2, 1.4),
                                          (CHIPS, "Bag of Chips", chips_icon(), 3, 1.2), (CUPCAKE, "Cupcake", cupcake_icon(), 4, 1.4),
                                          (STRAWBERRY, "Chocolate Strawberry", strawberry_icon(), 3, 1.0)):
        comp = pack.food(food, saturation=0.5, seconds=secs, always=True)
        if ident == SODA:
            comp["minecraft:use_animation"] = "drink"
        pack.item(ident, name, icon=icon, stack=16, components=comp)
    blocks.add(pack, TABLE, "Café Table", table_boxes(), category="none", components=tap)
    pack.item(PIZZA, "Slice of Pizza", icon=pizza_icon(), stack=16, components=pack.food(4, saturation=0.5, seconds=1.4, always=True))
    pack.item(BURGER, "Burger", icon=burger_icon(), stack=16, components=pack.food(6, saturation=0.7, seconds=1.6, always=True))
    pack.item(SUNDAE, "Ice Cream Sundae", icon=sundae_icon(), stack=16, components=pack.food(3, saturation=0.3, seconds=1.4, always=True))
