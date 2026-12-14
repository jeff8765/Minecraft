"""The Fish Restaurant's look: its kitchen blocks, cooking tools and dishes, the food you see on a station while you
cook (ocean:kitchen_food) and the people who come to eat (ocean:customer). What they DO is in
scripts/restaurant.js; this module only draws them and writes their game files.

    build(pack)       writes everything (called by tools/make_ocean.py through the restaurant feature)
    preview(folder)   draws pictures of every block, customer, dish and icon (for checking without the game)

Exported for the script side / the building plan:
    TOP       pixels from a station's bottom to its work surface (the kitchen food stands there)
    POT_TOP   the soup's surface in the Soup Pot (pixels)
    TINTS     the fish skin colours (index = ocean:tint on the kitchen food)
    LOOKS     the customers' looks (index = ocean:look on the customer)
    POSES     ocean:pose on the customer
    FOODS     ocean:food on the customer (what is on the table in front of them)
    SHAPES    ocean:shape on the kitchen food

Model space (blocks and mobs): 16 pixels = 1 block, y up, the FRONT is -z. In the game a model's +x is on the right
of someone standing in front of it looking at it (the worker's notes: its right hand is at -x).
Block faces get painters paint(face, x, y, w, h); mob skins are painted by colour(part, face, x, y, z) like the
hired workers (workers_gen.py), whose bone/skin helpers this module reuses.

Kitchen food notes: once the fish is flatter than PATTY_FLAT and all three skin strips are off, its head and tail go
too (it is a patty). A flip is a hop with a full 360-degree turn (a 180 would land upside down and snap back).
Customer notes: seated, the person sits on the seat's top (their own position), moved SEAT_FORWARD so their back clears
the stair's back half; shins hang down inside the stair. Kids are KID_SIZE big and sit on a booster cushion.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

from . import blocks
from . import workers_gen as wg
from .blocks import wood
from .common import hexc, shade, mix, outline, Pack

ENTITY_FORMAT = "1.21.40"
FOOD_ID = "ocean:kitchen_food"
CUSTOMER_ID = "ocean:customer"

# ---------------------------------------------------------------- numbers the script side uses
TOP = 13             # a station's work surface (cutting board, grill plate, sandwich plate), pixels above its bottom
POT_TOP = 12         # the soup's surface in the Soup Pot
POSES = {"stand": 0, "walk": 1, "sit": 2, "eat": 3, "happy": 4, "sad": 5}
FOODS = {"none": 0, "sandwich": 1, "fish": 2, "soup": 3}
SHAPES = {"none": 0, "fish": 1, "sandwich": 2, "soup": 3}
SEATED = ("sit", "eat", "happy", "sad")
TABLE_Y = 8.0        # the table top, pixels above the seat (the customer's own position when seated)
TABLE_Z = -12.2      # where the dish stands: pixels in front of the customer (its chest's front is at -2; the
                     # table block starts 8 in front of the seat's middle, so the plate (8 across) stays on it)

# the fish skin colours on the cutting board (ocean:tint)
TINTS = [
    (122, 148, 172),     # 0 grey-blue
    (200, 208, 218),     # 1 silver
    (238, 140, 50),      # 2 orange
    (212, 62, 50),       # 3 red
    (240, 204, 62),      # 4 yellow
    (96, 168, 88),       # 5 green
    (142, 102, 64),      # 6 brown
    (196, 110, 178),     # 7 pink-purple
]
TINT_NAMES = ["grey-blue", "silver", "orange", "red", "yellow", "green", "brown", "pink-purple"]
COOKS = 4            # ocean:cook 0 raw, 1 grilled on top, 2 golden all over, 3 burnt

# ---------------------------------------------------------------- the customers
# what: a few words for the script / menus. outfit: the shirt (see _torso). bottom: shorts | trousers | skirt | wetsuit
# wear: extra bones shown for this look (hats, glasses, hair...). kid: drawn smaller.
LOOKS = [
    dict(key="tourist_red", what="a tourist in a red flowery shirt and a sun hat", outfit="flowers", top="e2463c",
         flower="ffe36e", leaf="2f9a55", bottom="shorts", legs="e6d3a3", shoes="f4f4f4", skin="f1c6a0", hair="6b3e1f",
         wear=["hat_sun", "sunglasses"], hat="f1d48a", band="e2463c"),
    dict(key="tourist_blue", what="a tourist in a blue flowery shirt with a camera", outfit="flowers", top="2f8fd8",
         flower="ffffff", leaf="f5a623", camera=True, bottom="shorts", legs="2b3a67", shoes="d8452e", skin="d79a6c",
         hair="1f1712", wear=["cap"], hat="f28c1c", socks="ffffff"),
    dict(key="grandma", what="a grandma in a lilac cardigan", outfit="cardigan", top="b59ad6", shirt="ffffff",
         bottom="skirt", legs="3b4f8a", shoes="6b3a2a", skin="f3cdb0", hair="d9d9de", wear=["hair_bun", "glasses", "skirt"],
         pearls=True, socks="e8d8c8"),
    dict(key="grandpa", what="a grandpa with a flat cap and a bow tie", outfit="vest", top="8a6440", shirt="f4f1e6",
         tie="c62828", bottom="trousers", legs="6b6f78", shoes="3a2618", skin="eec3a2", hair="e8e8e4",
         wear=["flat_cap", "moustache", "glasses"], hat="7c7f6a", beard="eeeeea"),
    dict(key="sailor", what="a sailor in a stripy shirt", outfit="stripes", top="25407a", scarf="d23b3b",
         bottom="trousers", legs="f2f2ee", shoes="1d1d1d", skin="c98c5d", hair="2a1d14", wear=["hat_sailor"]),
    dict(key="pirate", what="a pirate with an eyepatch", outfit="pirate", top="b3262d", shirt="f4efe2",
         bottom="trousers", legs="2e2a33", shoes="1a1410", skin="e0ad84", hair="1b1410", beard="1b1410",
         wear=["tricorn", "beard", "skirt"], eyepatch=True),
    dict(key="diver", what="a diver still in a wetsuit", outfit="wetsuit", top="22252b", stripe="1fa3d6",
         bottom="wetsuit", legs="22252b", shoes="f2d21b", skin="b9784c", hair="3a2516", wear=["diver_mask"]),
    dict(key="critic", what="a food critic in a tall chef's hat", outfit="chef", top="f7f7f2", tie="d23b3b",
         bottom="trousers", legs="2b2b33", shoes="111111", skin="f0c4a4", hair="2b2420", beard="2b2420",
         wear=["toque", "moustache"], monocle=True),
    dict(key="kid_star", what="a little kid with a propeller cap", outfit="tee", top="45b649", star="ffe14d",
         bottom="shorts", legs="2f6fc8", shoes="e23b3b", skin="f2cfae", hair="c46a2a", wear=["cap", "propeller"],
         hat="e23b3b", kid=True, freckles=True, socks="ffffff"),
    dict(key="surfer", what="a surfer with a flower in her hair", outfit="tank", top="ff6fa8", bottom="shorts",
         legs="23c2b4", shoes="f4e04d", skin="c98552", hair="f0cc6a", wear=["ponytail", "flower"]),
    dict(key="kid_bow", what="a little girl in a yellow dress", outfit="dress", top="ffd23f", bottom="skirt",
         legs="f2cfae", shoes="e04e8a", skin="8d5a3b", hair="2a1a12", wear=["pigtails", "bow", "skirt"], kid=True,
         socks="ffffff", bow="e04e8a"),
    dict(key="lifeguard", what="a lifeguard with a whistle", outfit="lifeguard", top="e8332f", bottom="shorts",
         legs="e8332f", shoes="f2f2f2", skin="a8693f", hair="1a120c", wear=["visor"], hat="f2f2f2", whistle=True),
]
KID_SIZE = 0.72      # how big a kid is next to a grown-up

# the bones a look can switch on (all off unless the look lists them in "wear")
WEAR = ["hat_sun", "sunglasses", "cap", "propeller", "hair_bun", "glasses", "flat_cap", "moustache", "beard",
        "hat_sailor", "tricorn", "diver_mask", "toque", "ponytail", "pigtails", "bow", "flower", "visor", "skirt"]


# ================================================================ painters for the blocks
CLEAR = (0, 0, 0, 0)
WOOD = hexc("9a6a3c")
DARK_WOOD = hexc("5e3d22")
LIGHT_WOOD = hexc("d3a46a")
BOARD = hexc("e0b77c")
COUNTER_TOP = hexc("eeeae0")
CABINET = hexc("3f7fb8")         # friendly blue kitchen cupboards
IRON = hexc("3a3d42")
STEEL = hexc("b8c0c8")


def flat(c):
    return lambda face, x, y, w, h: c


def edged(c, edge=-22):
    def paint(face, x, y, w, h):
        return shade(c, edge) if x in (0, w - 1) or y in (0, h - 1) else c
    return paint


def cupboard(colour=CABINET, knob=hexc("f2c230")):
    """A cupboard: a door with a frame and a knob on the front, plain panels round the sides."""
    def paint(face, x, y, w, h):
        k = colour
        if face in ("top", "bottom"):
            return shade(colour, -30)
        if x in (0, w - 1) or y in (0, h - 1):
            return shade(colour, -28)
        if face == "front":
            if x in (1, w - 2) or y in (1, h - 2):
                return shade(colour, 16)                     # the door's frame
            if x == w // 2:
                return shade(colour, -36)                    # two doors meet in the middle
            if y == h // 2 and x in (w // 2 - 1, w // 2 + 1):
                return knob
        if face in ("side_a", "side_b", "back") and (x + 2 * y) % 9 == 0:
            k = shade(colour, -8)
        return k
    return paint


def counter_top(colour=COUNTER_TOP):
    def paint(face, x, y, w, h):
        if face == "top":
            return shade(colour, -10) if (x * 3 + y * 5) % 13 == 0 else colour
        return shade(colour, -26)
    return paint


def board_paint(face, x, y, w, h):
    """The cutting board: light wood with a darker rim and a little hole to hang it up."""
    k = BOARD
    if face == "top":
        if x in (0, w - 1) or y in (0, h - 1):
            k = shade(BOARD, -26)
        elif (x * 7 + y * 3) % 11 == 0:
            k = shade(BOARD, -10)
        elif y % 3 == 1 and (x + y) % 5 == 0:
            k = shade(BOARD, 8)
        return k
    return shade(BOARD, -30)


def grill_plate(face, x, y, w, h):
    """A dark iron grill: bars running across, with a lighter shine."""
    if face == "top":
        if x in (0, w - 1) or y in (0, h - 1):
            return hexc("55595f")
        return hexc("2a2c30") if x % 2 == 0 else hexc("16171a")
    return hexc("2f3237")


def stove(face, x, y, w, h):
    """The grill's body: black iron with a row of glowing coals behind a grate at the front."""
    if face == "front" and 2 <= y <= 4 and 1 <= x <= w - 2:
        if x % 2 == 0:
            return hexc("2a2c30")                            # the grate's bars
        return hexc("ffb52e") if (x + y) % 3 else hexc("ff5a1f")
    if face == "top":
        return IRON
    k = IRON
    if x in (0, w - 1) or y in (0, h - 1):
        k = shade(IRON, -14)
    if face == "front" and y == h - 2 and x in (2, w - 3):
        k = STEEL                                            # little knobs
    return k


def coals(face, x, y, w, h):
    return hexc("ffd24a") if (x * 3 + y) % 4 == 0 else (hexc("ff7a22") if (x + y) % 2 else hexc("e0401c"))


def plate_paint(face, x, y, w, h):
    if face == "top":
        if x in (0, w - 1) or y in (0, h - 1):
            return hexc("d8e6f0")                            # a pale blue rim
        return hexc("fbfbf8")
    return hexc("c8d6e2")


def wicker(face, x, y, w, h):
    base = hexc("c79a58")
    return shade(base, -26) if (x + y) % 2 else base


def bun_paint(face, x, y, w, h):
    if face == "top":
        if (x * 5 + y * 3) % 7 == 0:
            return hexc("fbf1d8")                            # sesame seeds
        return hexc("d98b3a")
    if face == "bottom":
        return hexc("f0d29a")
    return hexc("e09a48") if y < h - 1 else hexc("f0d29a")


def pot_paint(face, x, y, w, h):
    """A big red enamel soup pot with a lighter band."""
    red = hexc("d8452e")
    if face == "top":
        return shade(red, 18)
    if y == 1:
        return hexc("f4efe2")
    if face == "bottom":
        return shade(red, -40)
    return shade(red, -12) if x in (0, w - 1) else red


def pot_inside(face, x, y, w, h):
    return hexc("2a1a14")


def fire_box(face, x, y, w, h):
    """The stove under the pot: black iron with flames showing through the front door."""
    if face == "front" and 1 <= y <= h - 2 and 2 <= x <= w - 3:
        if y >= h - 3:
            return hexc("ff5a1f") if x % 2 else hexc("ffb52e")
        return hexc("ffd24a") if (x + y) % 3 == 0 else (hexc("ff8a2a") if x % 2 else hexc("3a1a10"))
    k = IRON
    if x in (0, w - 1) or y in (0, h - 1):
        k = shade(IRON, -14)
    return k


def steel(face, x, y, w, h):
    return shade(STEEL, 20) if (x + y) % 5 == 0 else STEEL


# ================================================================ the blocks
def counter_boxes(colour=CABINET):
    """A kitchen counter 12 pixels high: a cupboard and a stone top (its top at y 12)."""
    return [
        {"origin": (-7.5, 0, -7.5), "size": (15, 11, 15), "paint": cupboard(colour)},
        {"origin": (-8, 11, -8), "size": (16, 1, 16), "paint": counter_top()},
    ]


def rack_boxes():
    """A wooden rack: two posts, a back board, a rail with four tools hanging on hooks, and a little shelf."""
    b = [
        {"origin": (-7, 0, 4), "size": (2, 16, 2), "paint": wood(DARK_WOOD, plank=0)},
        {"origin": (5, 0, 4), "size": (2, 16, 2), "paint": wood(DARK_WOOD, plank=0)},
        {"origin": (-5, 2, 5), "size": (10, 13, 1), "paint": wood(LIGHT_WOOD, plank=3)},
        {"origin": (-7, 13, 2.5), "size": (14, 1, 1.5), "paint": wood(DARK_WOOD, plank=0)},     # the rail
        {"origin": (-7, 2, 1), "size": (14, 1, 4), "paint": wood(WOOD, plank=0)},             # the shelf
        {"origin": (-7, 0, 1), "size": (14, 2, 5), "paint": wood(DARK_WOOD)},                  # the foot
    ]
    b += hanging_tools()
    return b


def hanging_tools():
    """The four tools on hooks under the rail (left to right as you look at it: masher, shredder, spatula, ladle);
    the same colours as their item pictures."""
    out = []
    xs = (-4.3, -1.45, 1.45, 4.3)
    for x in xs:
        out.append({"origin": (x - 0.3, 12.2, 2.9), "size": (0.6, 1.0, 0.6), "paint": flat(hexc("3a3a3e"))})
    x = xs[0]                                                                                   # the masher
    out.append({"origin": (x - 0.5, 7.4, 2.7), "size": (1, 5.0, 1), "paint": flat(hexc("b98a54"))})
    out.append({"origin": (x - 1.5, 4.4, 2.2), "size": (3, 3, 1.7), "paint": mallet})
    x = xs[1]                                                                                   # the shredder
    out.append({"origin": (x - 0.5, 8.6, 2.8), "size": (1, 3.8, 0.8), "paint": flat(hexc("e04e3a"))})
    out.append({"origin": (x - 1.4, 3.6, 2.95), "size": (2.8, 5.0, 0.5), "paint": grater})
    x = xs[2]                                                                                   # the spatula
    out.append({"origin": (x - 0.5, 8.6, 2.8), "size": (1, 3.8, 0.8), "paint": flat(hexc("2f6fb8"))})
    out.append({"origin": (x - 1.35, 4.2, 3.0), "size": (2.7, 4.4, 0.4), "paint": slotted})
    x = xs[3]                                                                                   # the ladle
    out.append({"origin": (x - 0.4, 6.8, 2.8), "size": (0.8, 5.6, 0.8), "paint": steel})
    out.append({"origin": (x - 1.35, 4.4, 1.9), "size": (2.7, 2.4, 2.7), "paint": ladle_bowl})
    return out


def mallet(face, x, y, w, h):
    base = hexc("d3a46a")
    if face in ("side_a", "side_b"):
        return hexc("a87a48")                                # the ends
    if face == "front" and (x + y) % 2 == 0:
        return hexc("8a5f36")                                # the bumpy face that does the mashing
    return shade(base, -12) if y == h - 1 else base


def ladle_bowl(face, x, y, w, h):
    if face == "top":
        return hexc("5a6168") if 0 < x < w - 1 and 0 < y < h - 1 else STEEL
    return shade(STEEL, -10) if y == h - 1 else STEEL


def grater(face, x, y, w, h):
    if face in ("front", "back") and (x + y) % 2 == 1 and 0 < y < h - 1:
        return hexc("4a5158")
    return STEEL


def slotted(face, x, y, w, h):
    if face in ("front", "back") and x == 1 and 0 < y < h - 1:
        return hexc("1f2a3a")
    return hexc("dfe4e8")


def cutting_board_boxes():
    return counter_boxes() + [
        {"origin": (-7, 12, -5), "size": (14, 1, 10), "paint": board_paint},
        # a knife resting at the back
        {"origin": (-6, 12, 6), "size": (6, 0.5, 1), "paint": flat(hexc("d8dde2"))},
        {"origin": (0, 12, 6), "size": (3, 0.75, 1), "paint": flat(hexc("3a2a1a"))},
    ]


def grill_boxes():
    return [
        {"origin": (-7.5, 0, -7.5), "size": (15, 11, 15), "paint": stove},
        {"origin": (-8, 11, -8), "size": (16, 1, 16), "paint": edged(hexc("4a4e54"))},
        {"origin": (-7, 12, -7), "size": (14, 1, 14), "paint": grill_plate},
        {"origin": (-6, 11.5, -7.6), "size": (12, 0.5, 0.2), "paint": coals},
    ]


def sandwich_boxes():
    return counter_boxes(hexc("4a9a5a")) + [
        {"origin": (-4.5, 12, -4.5), "size": (9, 1, 9), "paint": plate_paint},
        {"origin": (-5, 12, 4.5), "size": (10, 2, 3), "paint": wicker},
        {"origin": (-4.5, 14, 5), "size": (2.8, 1.5, 2), "paint": bun_paint},
        {"origin": (-1.4, 14, 5), "size": (2.8, 1.5, 2), "paint": bun_paint},
        {"origin": (1.7, 14, 5), "size": (2.8, 1.5, 2), "paint": bun_paint},
    ]


def pot_boxes():
    wall = 7.5
    top = POT_TOP + 1.5
    return [
        {"origin": (-7, 0, -7), "size": (14, 6, 14), "paint": fire_box},
        {"origin": (-4, 6, -6), "size": (8, wall, 1), "paint": pot_paint},
        {"origin": (-4, 6, 5), "size": (8, wall, 1), "paint": pot_paint},
        {"origin": (-6, 6, -4), "size": (1, wall, 8), "paint": pot_paint},
        {"origin": (5, 6, -4), "size": (1, wall, 8), "paint": pot_paint},
        {"origin": (-5, 6, -5), "size": (1, wall, 1), "paint": pot_paint},
        {"origin": (4, 6, -5), "size": (1, wall, 1), "paint": pot_paint},
        {"origin": (-5, 6, 4), "size": (1, wall, 1), "paint": pot_paint},
        {"origin": (4, 6, 4), "size": (1, wall, 1), "paint": pot_paint},
        {"origin": (-4.9, 6, -4.9), "size": (9.8, POT_TOP - 1 - 6, 9.8), "paint": pot_inside},    # dark inside, 1 below the soup
        {"origin": (-7.5, top - 3, -1), "size": (1.5, 1, 2), "paint": flat(IRON)},                # handles
        {"origin": (6, top - 3, -1), "size": (1.5, 1, 2), "paint": flat(IRON)},
    ]


SIGN_RES = 4         # the sign's texture has 4 texels per pixel so its letters are sharp
SIGN_BOARD = {"origin": (-7.9, 6, -0.5), "size": (15.8, 8, 1)}


def sign_boxes(open_=False):
    return [
        {"origin": (-6.5, 0, -2), "size": (2, 1, 4), "paint": wood(DARK_WOOD, plank=0)},           # feet
        {"origin": (4.5, 0, -2), "size": (2, 1, 4), "paint": wood(DARK_WOOD, plank=0)},
        {"origin": (-6, 1, -0.5), "size": (1, 5.5, 1), "paint": wood(WOOD, plank=0)},              # legs
        {"origin": (5, 1, -0.5), "size": (1, 5.5, 1), "paint": wood(WOOD, plank=0)},
        dict(SIGN_BOARD, paint=flat(hexc("3aa35a") if open_ else hexc("d23b3b"))),
        # a little orange fish on top
        {"origin": (-3, 14, -0.35), "size": (4.5, 2, 0.7), "paint": sign_fish},
        {"origin": (1.4, 14.1, -0.3), "size": (1.6, 1.8, 0.6), "paint": flat(hexc("e0701c"))},
    ]


def sign_fish(face, x, y, w, h):
    if face in ("front", "back") and y == 0 and ((face == "front" and x == 1) or (face == "back" and x == w - 2)):
        return hexc("15121c")                                # its eye
    return hexc("f28c28") if y < h - 1 else hexc("f6b25a")


# ================================================================ the cooking tools and dishes (16x16 pictures)
def _pic():
    return Image.new("RGBA", (16, 16), CLEAR)


def _fill(img, inside, colour):
    """Colour every pixel whose centre is inside; colour may be fn(x, y) (pixel centres)."""
    px = img.load()
    for y in range(16):
        for x in range(16):
            cx, cy = x + 0.5, y + 0.5
            if inside(cx, cy):
                k = colour(cx, cy) if callable(colour) else colour
                if k:
                    px[x, y] = k


def _bar(a, b, half):
    """A thick line from a to b (pixel coordinates)."""
    def inside(x, y):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
        return (x - a[0] - t * dx) ** 2 + (y - a[1] - t * dy) ** 2 <= half * half
    return inside


def _local(c, angle):
    """-> fn(x, y) giving (u, v): u along the direction `angle` (degrees, screen y down), v across it."""
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return lambda x, y: ((x - c[0]) * ca + (y - c[1]) * sa, -(x - c[0]) * sa + (y - c[1]) * ca)


def _rect(c, angle, hu, hv):
    loc = _local(c, angle)
    return lambda x, y: abs(loc(x, y)[0]) <= hu and abs(loc(x, y)[1]) <= hv


def _oval(c, rx, ry):
    return lambda x, y: ((x - c[0]) / rx) ** 2 + ((y - c[1]) / ry) ** 2 <= 1


def _handle(img, a, b, colour, half=0.95):
    light = shade(colour, 30)
    # (the upper-left edge of the handle catches the light)
    _fill(img, _bar(a, b, half), lambda x, y: light if (x - y) < (a[0] - a[1]) - 0.6 else colour)


def masher_icon():
    """A wooden fish mallet with a bumpy head."""
    img = _pic()
    _handle(img, (2.5, 13.5), (8.5, 7.5), hexc("b98a54"))
    loc = _local((10.6, 5.4), 45)

    def head(x, y):
        u, v = loc(x, y)
        if abs(u) > 3.0:
            return hexc("a87a48")                            # the ends
        if v < -1.0:
            return hexc("8a5f36") if (int(x) + int(y)) % 2 else hexc("c99a62")    # the bumpy face
        return hexc("e2b478") if v > 1.2 else hexc("d3a46a")
    _fill(img, _rect((10.6, 5.4), 45, 4.2, 2.5), head)
    return outline(img, hexc("3a2414"))


def shredder_icon():
    """A fish shredder: a steel grater plate full of little holes, with a red handle."""
    img = _pic()
    _handle(img, (2.5, 13.5), (7.0, 9.0), hexc("e04e3a"))
    loc = _local((10.2, 5.8), -45)

    def plate(x, y):
        u, v = loc(x, y)
        if abs(u) > 3.6 or abs(v) > 2.0:
            return hexc("dfe5ea")                            # the rim
        return hexc("4a5158") if (int(x) + int(y)) % 2 == 0 else hexc("b8c0c8")
    _fill(img, _rect((10.2, 5.8), -45, 4.6, 2.9), plate)
    return outline(img, hexc("2a2e34"))


def spatula_icon():
    """A spatula: a blue handle and a wide slotted blade for flipping fish."""
    img = _pic()
    _handle(img, (2.5, 13.5), (8.0, 8.0), hexc("2f6fb8"))
    loc = _local((10.8, 5.2), -45)

    def blade(x, y):
        u, v = loc(x, y)
        if abs(v) < 2.2 and abs(abs(v) - 1.1) < 0.5 and -2.0 < u < 2.2:
            return hexc("5a6168")                            # two slots
        return hexc("f2f4f6") if v < -2.2 else hexc("d0d6dc")
    _fill(img, _rect((10.8, 5.2), -45, 3.3, 3.2), blade)
    return outline(img, hexc("2a2e34"))


def ladle_icon():
    """A soup ladle: a long steel handle with a hook, and a deep round bowl."""
    img = _pic()
    _fill(img, _bar((2.5, 2.5), (9.0, 9.0), 0.8), hexc("c8d0d8"))
    _fill(img, _bar((1.5, 4.0), (2.5, 2.5), 0.7), hexc("c8d0d8"))
    _fill(img, _oval((10.8, 10.8), 4.4, 4.0), lambda x, y: hexc("8a939c") if y > 12.5 else hexc("b8c0c8"))
    _fill(img, _oval((10.6, 10.0), 3.0, 2.0), lambda x, y: hexc("f0d9a8") if y > 9.6 else hexc("e6c88c"))
    img.putpixel((9, 9), hexc("ffffff"))
    return outline(img, hexc("2a2e34"))


def _fish_pic(body, belly, fin, height=5):
    from . import fish_art
    return fish_art.fish({"body": body, "belly": belly, "fin": fin, "length": 11, "height": height})


def peeled_fish_icon():
    """A fish with its skin off: pale pink flesh with flaky lines, still with its tail."""
    img = _fish_pic("f2c4b6", "fbe3da", "e8a898")
    px = img.load()
    for x in range(4, 12):
        for y in range(16):
            r, g, b, a = px[x, y]
            if a and (r, g, b) in ((0xf2, 0xc4, 0xb6), (0xfb, 0xe3, 0xda)) and (x + y) % 3 == 0:
                px[x, y] = hexc("e2a898")
    return img


def _patty(top, side, lines=None, burnt=False):
    img = _pic()
    _fill(img, _oval((8, 10.0), 6.6, 4.2), side)
    _fill(img, _oval((8, 8.4), 6.6, 4.2), lambda x, y: shade(top, 18) if (x - 6) ** 2 + (y - 7) ** 2 < 2.5 else top)
    if lines:
        _fill(img, lambda x, y: _oval((8, 8.4), 5.6, 3.4)(x, y) and int(x - y + 40) % 4 == 0, lines)
    else:
        _fill(img, lambda x, y: _oval((8, 8.4), 5.6, 3.4)(x, y) and (int(x) * 7 + int(y) * 3) % 5 == 0, shade(top, -16))
    return outline(img, shade(side, -70))


def patty_icon(cooked=False):
    if cooked:
        return _patty(hexc("d8933c"), hexc("a8642c"), lines=hexc("6a3418"))
    return _patty(hexc("f4d0c4"), hexc("d6a294"))


def grilled_fish_icon():
    """A golden grilled fish on a white plate, with a slice of lemon."""
    img = _pic()
    _fill(img, _oval((8, 10.5), 7.6, 4.4), hexc("cfe0ec"))
    _fill(img, _oval((8, 10.2), 6.2, 3.3), hexc("fbfbf8"))
    fish = _fish_pic("c47a32", "e0a656", "9a5a26", height=4)
    px = fish.load()
    for x in range(16):
        for y in range(16):
            r, g, b, a = px[x, y]
            if a and (r, g, b) == (0xc4, 0x7a, 0x32) and (x + y) % 3 == 0:
                px[x, y] = hexc("6a3418")                    # grill marks
    img.alpha_composite(fish, (0, 1))
    _fill(img, _oval((13.2, 12.6), 1.8, 1.4), hexc("ffe14d"))
    img.putpixel((13, 12), hexc("fff6b0"))
    return img


def sandwich_icon():
    """A fish sandwich: a sesame bun, lettuce, a golden fish patty, the bottom bun."""
    rows = [
        "................",
        "................",
        ".....######.....",
        "...##TTsTTT##...",
        "..#TTTTTTTsTT#..",
        ".#TsTTTTTTTTsT#.",
        ".#TTTTsTTTTTTT#.",
        ".#ccccccccccccc#",
        "#LlLlLlLlLlLlLl#",
        ".#PPPPPPPPPPPP#.",
        ".#PpPPPpPPPpPP#.",
        ".#BBBBBBBBBBBB#.",
        ".#bBBBBBBBBBBb#.",
        "..############..",
        "................",
        "................",
    ]
    from .common import grid
    return grid(rows, {"#": "5a3414", "T": "e08a32", "s": "fff3d6", "c": "f6d8a0", "L": "6cc04a", "l": "3f9a3a",
                       "P": "b8702e", "p": "7a4218", "B": "f2bd66", "b": "d99a48"})


def soup_icon():
    """A blue bowl of creamy fish soup with bits in it, and steam."""
    rows = [
        "......w.........",
        ".....w...w......",
        "......w.w.......",
        ".....w...w......",
        "......w.w.......",
        "..#############.",
        ".#CCgCCfCCCoCCC#",
        ".#CfCCCCgCCCfCC#",
        ".##############.",
        ".#BBBBBBBBBBBBB#",
        "..#WWWWWWWWWWW#.",
        "..#BBBBBBBBBBB#.",
        "...#bBBBBBBBb#..",
        "....#########...",
        ".....#bbbbb#....",
        "......#####.....",
    ]
    from .common import grid
    return grid(rows, {"#": "1d2a44", "C": "f0d9a8", "g": "3f9a3a", "f": "fbf4ea", "o": "f08a24", "B": "2f6fb8",
                       "W": "f4f4f0", "b": "24568f", "w": "e8eef4"})


TOOL_ITEMS = [("ocean:masher", "Fish Masher", masher_icon), ("ocean:shredder", "Fish Shredder", shredder_icon),
              ("ocean:spatula", "Spatula", spatula_icon), ("ocean:ladle", "Soup Ladle", ladle_icon)]
FOOD_ITEMS = [("ocean:peeled_fish", "Peeled Fish", peeled_fish_icon, None),
              ("ocean:fish_patty", "Fish Patty", lambda: patty_icon(False), None),
              ("ocean:grilled_patty", "Grilled Fish Patty", lambda: patty_icon(True), None),
              ("ocean:grilled_fish", "Grilled Fish", grilled_fish_icon, 8),
              ("ocean:fish_sandwich", "Fish Sandwich", sandwich_icon, 10),
              ("ocean:fish_soup", "Fish Soup", soup_icon, 8)]


# ================================================================ model helpers (bones like workers_gen)
def _geometry(identifier, bones, width, height, bounds=(3, 3.5, 1.0)):
    out = []
    for b in bones:
        jb = {"name": b["name"], "pivot": b["pivot"]}
        if b["parent"]:
            jb["parent"] = b["parent"]
        if any(b["rotation"]):
            jb["rotation"] = b["rotation"]
        if b["cubes"]:
            jb["cubes"] = [{"origin": c["origin"], "size": c["size"], "uv": c["uv"]} for c in b["cubes"]]
        out.append(jb)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": wg.SKIN_W, "texture_height": height,
                        "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1],
                        "visible_bounds_offset": [0, bounds[2], 0]},
        "bones": out}]}


def _keys(length, fn, step=0.05):
    """Sample fn(t) (seconds) into key frames for the game (straight lines between them)."""
    n = max(1, int(round(length / step)))
    out = {}
    for i in range(n + 1):
        t = length * i / n
        out[str(round(t, 3))] = [round(float(v), 2) for v in fn(t)]
    return out


def _anim_json(spec):
    """spec: {"length": s, "loop": bool, "bones": {bone: {channel: tuple | fn(t) | [molang...]}}}"""
    bones = {}
    for bone, chans in spec["bones"].items():
        jb = {}
        for ch, v in chans.items():
            jb[ch] = _keys(spec["length"], v, spec.get("step", 0.05)) if callable(v) else [
                (round(float(x), 3) if isinstance(x, (int, float)) else x) for x in v]
        bones[bone] = jb
    out = {"loop": spec.get("loop", True), "bones": bones}
    if spec.get("length"):
        out["animation_length"] = spec["length"]
    return out


def _pose_at(specs, t, values=None):
    """{bone: {"rotation": (..), "position": (..), "scale": (..)}} for a picture: the animations at time t
    (Molang strings are worked out by `values`: {molang: number})."""
    pose = {}
    for spec in specs:
        L = spec.get("length") or 1.0
        tt = (t % L) if spec.get("loop", True) else min(t, L)
        for bone, chans in spec["bones"].items():
            for ch, v in chans.items():
                vec = v(tt) if callable(v) else [values[x] if isinstance(x, str) else x for x in v]
                if ch == "scale" and len(vec) == 1:
                    vec = vec * 3
                old = pose.setdefault(bone, {}).get(ch)
                if old is None:
                    pose[bone][ch] = tuple(vec)
                elif ch == "scale":
                    pose[bone][ch] = tuple(a * b for a, b in zip(old, vec))
                else:
                    pose[bone][ch] = tuple(a + b for a, b in zip(old, vec))
    return pose


# ================================================================ the kitchen food (ocean:kitchen_food)
FLIP_SECONDS = 0.4
PATTY_FLAT = 0.9     # flatter than this and fully peeled: the head and tail go, it is a patty now
FLIP_HOP = 6.0


def food_bones():
    """Everything a station can show; the render controller picks by ocean:shape (y 0 = the work surface)."""
    b = []
    bone = lambda *a, **k: wg._bone(b, *a, **k)
    C = wg._cube
    bone("food", None, (0, 0, 0))
    # ---- 1: a fish lying on its belly, head to the left (-x), tail to the right; three strips of skin on top
    #      the body is pale flesh under three strips of skin (ocean:peel takes them off front to back); the head and
    #      tail go too once it is flat and fully peeled (then it is a patty)
    bone("flip", "food", (-0.5, 2, 0))
    bone("fish", "flip", (0, 0, 0), cubes=[C((-3.4, 0.02, -3), (5.6, 3.5, 6), "flesh")])
    bone("fish_head", "fish", (0, 0, 0), cubes=[
        C((-6.0, 0.02, -2.5), (2.7, 3.2, 5), "head"),
        C((-6.6, 0.5, -1.8), (0.7, 2.0, 3.6), "snout"),
        C((-5.4, 1.4, -2.7), (1.8, 1.8, 0.25), "eye_white"), C((-5.0, 1.6, -2.85), (1.0, 1.0, 0.2), "pupil"),
        C((-5.4, 1.4, 2.45), (1.8, 1.8, 0.25), "eye_white"), C((-5.0, 1.6, 2.65), (1.0, 1.0, 0.2), "pupil")])
    bone("fish_tail", "fish", (0, 0, 0), cubes=[
        C((2.1, 0.7, -1.8), (1.6, 2.2, 3.6), "tail"),
        C((3.5, 0.9, -3), (1.6, 1.2, 6), "fin")])
    bone("strip_front", "fish", (0, 0, 0), cubes=[C((-3.5, 0.6, -3.15), (5.8, 3.1, 2.2), "skin")])
    bone("strip_mid", "fish", (0, 0, 0), cubes=[C((-3.5, 2.9, -1.0), (5.8, 0.82, 2.0), "skin_top"),
                                                C((-2.0, 3.6, -0.3), (3.2, 1.1, 0.6), "dorsal")])
    bone("strip_back", "fish", (0, 0, 0), cubes=[C((-3.5, 0.6, 0.95), (5.8, 3.1, 2.2), "skin")])
    # ---- 2: a sandwich: bottom bun, patty, a ring of lettuce; the top bun on its own bone (ocean:bun, ocean:slide)
    bone("sandwich", "food", (0, 0, 0), cubes=[
        C((-4.2, 0.02, -4.2), (8.4, 1.8, 8.4), "bun_base"),
        C((-4.4, 1.82, -4.4), (8.8, 1.1, 8.8), "patty"),
        C((-4.8, 2.94, -4.8), (9.6, 0.35, 9.6), "lettuce")])
    bone("top_bun", "sandwich", (0, 3.35, 0), cubes=[
        C((-4.2, 3.35, -4.2), (8.4, 1.5, 8.4), "bun_mid"),
        C((-3.4, 4.85, -3.4), (6.8, 1.3, 6.8), "bun_dome")])
    # ---- 3: soup in the pot: a round-ish disc of broth with bits in it (turned by ocean:spin)
    bone("soup", "food", (0, 0, 0), cubes=[
        C((-3.5, -0.3, -3.5), (7, 0.3, 7), "broth"),
        C((-4.5, -0.3, -2), (1, 0.3, 4), "broth"), C((3.5, -0.3, -2), (1, 0.3, 4), "broth"),
        C((-2, -0.3, -4.5), (4, 0.3, 1), "broth"), C((-2, -0.3, 3.5), (4, 0.3, 1), "broth"),
        C((-2.5, -0.2, -1.5), (1.4, 0.45, 1.1), "chunk"), C((1.2, -0.2, 0.8), (1.2, 0.45, 1.3), "chunk"),
        C((-0.6, -0.2, 2.2), (1.1, 0.4, 1.0), "chunk"),
        C((1.6, -0.1, -2.4), (0.7, 0.2, 0.7), "herb"), C((-2.8, -0.1, 1.6), (0.6, 0.2, 0.7), "herb"),
        C((0.2, -0.1, -0.4), (0.6, 0.2, 0.6), "herb"), C((-0.9, -0.15, -3.1), (0.9, 0.3, 0.8), "carrot")])
    return b


RAW = hexc("f6d4c8")
GOLDEN = hexc("cf8a36")
BURNT = hexc("3a2a22")
BUN = hexc("f2bd66")
CRUST = hexc("d9822e")
CRUMB = hexc("f8e4b4")


def food_colour(tint, cook):
    """-> colour(part, face, x, y, z) for one skin colour and one cooking level."""
    skin = tuple(TINTS[tint]) + (255,)
    toward = {0: (None, 0), 1: (hexc("b0703a"), 0.25), 2: (hexc("a8642c"), 0.5), 3: (BURNT, 0.85)}[cook]
    if toward[0]:
        skin = mix(skin, toward[0], toward[1])
    lit = lambda k, face, x, y, z, salt=1, amount=8: shade(k, wg.LIGHT[face] + (wg.speck(x, y, z, salt) - 0.5) * amount)

    belly = mix(skin, hexc("fbf6ec"), 0.65)

    def flesh(face, x, y, z):
        top = face == "top"
        if cook == 0 or (cook == 1 and not top):
            k = RAW
            if top and int(math.floor(x * 1.2 + z * 0.6 + 40)) % 3 == 0:
                k = shade(RAW, -14)                          # the flakes of the flesh
        elif cook == 3:
            k = BURNT
        else:
            k = GOLDEN if top else shade(GOLDEN, 10)
        if top and cook in (1, 2) and int(math.floor(x - z + 40)) % 3 == 0:
            k = hexc("6a3418")                               # grill lines
        if cook == 3 and wg.speck(x, y, z, 5) < 0.3:
            k = hexc("1a1210")
        return lit(k, face, x, y, z, 2, 6)

    def colour(part, face, x, y, z):
        if part in ("flesh", "patty"):
            return flesh(face, x, y, z)
        if part in ("skin", "skin_top"):
            k = skin
            if face == "top":
                if part == "skin_top":
                    k = shade(skin, -26)                     # a darker back
                if (int(math.floor(x + 40)) + int(math.floor(z + 40))) % 2 == 0:
                    k = shade(k, 14)                         # scales
            elif face in ("front", "back"):
                if y < 1.6:
                    k = belly
                elif 2.2 < y < 2.8:
                    k = shade(skin, 22)                      # a shiny stripe along the side
            return lit(k, face, x, y, z, 3, 6)
        if part in ("head", "snout"):
            k = skin
            if face in ("front", "back") and y < 1.2:
                k = belly
            if face in ("front", "back") and -3.9 < x < -3.3:
                k = shade(skin, -40)                         # the gill
            if part == "snout" and face == "right" and 1.4 < y < 1.9:
                return hexc("5a2a2a")                        # its mouth
            if face == "top" and part == "head":
                k = shade(skin, -14)
            return lit(k, face, x, y, z, 3, 6)
        if part in ("tail", "dorsal"):
            return lit(shade(skin, -14), face, x, y, z, 4, 8)
        if part == "fin":
            if face in ("top", "bottom") and x > 4.2 and abs(z) < 1.5:
                return CLEAR                                 # the fork in the tail
            k = shade(skin, -24)
            if face == "top" and int(math.floor(z + 40)) % 2 == 0:
                k = shade(skin, -10)                         # fin rays
            return lit(k, face, x, y, z, 4, 4)
        if part == "eye_white":
            return hexc("ffffff")
        if part == "pupil":
            return hexc("15121c")
        if part == "bun_base":
            return lit(CRUMB if face == "top" else BUN, face, x, y, z, 6, 6)
        if part == "lettuce":
            ring = face in ("top", "bottom") and (abs(x) > 4.3 or abs(z) > 4.3)
            edge = face not in ("top", "bottom")
            if not (ring or edge):
                return CLEAR                                 # (the patty shows through the middle)
            wavy = (int(math.floor(x + 40)) + int(math.floor(z + 40))) % 2
            if edge and wavy:
                return CLEAR
            return lit(hexc("74c84e") if wavy else hexc("4fa83a"), face, x, y, z, 7, 6)
        if part in ("bun_mid", "bun_dome"):
            if face == "top" and part == "bun_dome" and wg.speck(x, y, z, 8) < 0.22:
                return hexc("fff6dc")                        # sesame seeds
            if face == "bottom":
                return CRUMB
            if part == "bun_mid" and face == "top":
                return lit(shade(CRUST, 8), face, x, y, z, 8, 6)
            return lit(CRUST if part == "bun_dome" or y > 4.1 else BUN, face, x, y, z, 8, 6)
        if part == "broth":
            k = hexc("f0d9a8") if wg.speck(x, y, z, 9) > 0.25 else hexc("e6c88c")
            return lit(k, face, x, y, z, 9, 4)
        if part == "chunk":
            return lit(hexc("fbf4ea"), face, x, y, z, 10, 8)
        if part == "herb":
            return lit(hexc("3f9a3a"), face, x, y, z, 11, 6)
        if part == "carrot":
            return lit(hexc("f08a24"), face, x, y, z, 12, 6)
        return hexc("ff00ff")
    return colour


def food_model():
    """-> (bones, height, {(tint, cook): skin})"""
    bones = food_bones()
    height = wg.layout(bones)
    skins = {(t, c): wg.paint(bones, height, food_colour(t, c)) for t in range(len(TINTS)) for c in range(COOKS)}
    return bones, height, skins


def food_anims():
    p = lambda name: f"q.property('ocean:{name}')"
    flat = p("flat")

    def flip_pos(t):
        u = t / FLIP_SECONDS
        return (0, FLIP_HOP * 4 * u * (1 - u), 0)

    def flip_rot(t):
        u = min(1.0, t / FLIP_SECONDS)
        return (360 * (u * u * (3 - 2 * u)), 0, 0)
    return {
        "flatten": {"bones": {"fish": {"scale": [f"1 + 0.3 * {flat}", f"1 - 0.65 * {flat}", f"1 + 0.3 * {flat}"]}}},
        "bun": {"bones": {"top_bun": {"position": [f"{p('slide')} * 6", f"{p('bun')} == 1 ? 6 : 0", 0]}}},
        "spin": {"bones": {"soup": {"rotation": [0, p("spin"), 0]}}},
        "flip": {"length": FLIP_SECONDS, "loop": False, "step": 0.04,
                 "bones": {"flip": {"position": flip_pos, "rotation": flip_rot}}},
    }


def food_render_controller():
    p = lambda name: f"q.property('ocean:{name}')"
    shape = p("shape")
    fish, sandwich = f"{shape} == {SHAPES['fish']}", f"{shape} == {SHAPES['sandwich']}"
    patty = f"{p('flat')} > {PATTY_FLAT} && {p('peel')} >= 3"
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.ocean.kitchen_food": {
        "arrays": {"textures": {"Array.skins": [f"Texture.t{t}c{c}" for t in range(len(TINTS)) for c in range(COOKS)]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[math.clamp({p('tint')}, 0, {len(TINTS) - 1}) * {COOKS} + math.clamp({p('cook')}, 0, {COOKS - 1})]"],
        "part_visibility": [
            {"*": True},
            {"fish": fish}, {"flip": fish},
            {"fish_head": f"{fish} && !({patty})"}, {"fish_tail": f"{fish} && !({patty})"},
            {"strip_front": f"{fish} && {p('peel')} < 1"},
            {"strip_mid": f"{fish} && {p('peel')} < 2"},
            {"strip_back": f"{fish} && {p('peel')} < 3"},
            {"sandwich": sandwich},
            {"top_bun": f"{sandwich} && {p('bun')} >= 1"},
            {"soup": f"{shape} == {SHAPES['soup']}"},
        ]}}}


def food_controller():
    flips = "math.mod(q.property('ocean:flips'), 2)"
    even, odd = f"{flips} < 0.5", f"{flips} >= 0.5"
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ocean.kitchen_food.flip": {
        "initial_state": "start",
        "states": {
            # (no flip when it first appears, whatever ocean:flips is then)
            "start": {"transitions": [{"rest_even": even}, {"rest_odd": odd}]},
            "rest_even": {"transitions": [{"flip_odd": odd}]},
            "rest_odd": {"transitions": [{"flip_even": even}]},
            "flip_even": {"animations": ["flip"], "transitions": [{"flip_odd": odd}]},
            "flip_odd": {"animations": ["flip"], "transitions": [{"flip_even": even}]},
        }}}}


def food_behavior():
    props = {
        "ocean:shape": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True},
        "ocean:tint": {"type": "int", "range": [0, len(TINTS) - 1], "default": 0, "client_sync": True},
        "ocean:flat": {"type": "float", "range": [0.0, 1.0], "default": 0.0, "client_sync": True},
        "ocean:peel": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True},
        "ocean:cook": {"type": "int", "range": [0, COOKS - 1], "default": 0, "client_sync": True},
        "ocean:flips": {"type": "int", "range": [0, 7], "default": 0, "client_sync": True},
        "ocean:bun": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True},
        "ocean:slide": {"type": "float", "range": [-1.0, 1.0], "default": 0.0, "client_sync": True},
        "ocean:spin": {"type": "float", "range": [0.0, 360.0], "default": 0.0, "client_sync": True},
    }
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": FOOD_ID, "is_spawnable": False, "is_summonable": True, "properties": props},
        "components": {
            "minecraft:type_family": {"family": ["ocean_kitchen_food", "inanimate"]},
            "minecraft:collision_box": {"width": 0.05, "height": 0.05},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:conditional_bandwidth_optimization": {},
        }}}


def food_client():
    a = "animation.ocean.kitchen_food."
    textures = {f"t{t}c{c}": f"textures/ocean/entity/kitchen_food_{t}_{c}" for t in range(len(TINTS)) for c in range(COOKS)}
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": FOOD_ID,
        "materials": {"default": "entity_alphatest"},
        "textures": textures,
        "geometry": {"default": "geometry.ocean.kitchen_food"},
        "render_controllers": ["controller.render.ocean.kitchen_food"],
        "animations": {"flatten": a + "flatten", "bun": a + "bun", "spin": a + "spin", "flip": a + "flip",
                       "flips": "controller.animation.ocean.kitchen_food.flip"},
        "scripts": {"animate": ["flatten", "bun", "spin", "flips"]}}}}


# ================================================================ the customers (ocean:customer)
def customer_bones():
    b = []
    bone = lambda *a, **k: wg._bone(b, *a, **k)
    C = wg._cube
    bone("customer", None, (0, 0, 0))
    bone("seat", "customer", (0, 0, 0))              # sinks the whole person onto the seat (seated poses)
    bone("size", "seat", (0, 0, 0))                  # kids are smaller (scale)
    bone("body", "size", (0, 12, 0), cubes=[C((-4, 12, -2), (8, 12, 4), "torso")])
    bone("skirt", "body", (0, 12, 0), cubes=[C((-4.5, 6.5, -2.5), (9, 5.5, 5), "skirt")])
    bone("head", "body", (0, 24, 0), cubes=[C((-4, 24, -4), (8, 8, 8), "head"), C((-1, 26, -5), (2, 2, 1), "nose")])
    # things on the head
    bone("hat_sun", "head", (0, 31, 0), cubes=[C((-7.5, 31, -7.5), (15, 0.75, 15), "hat_brim"),
                                               C((-4.4, 31.5, -4.4), (8.8, 3, 8.8), "hat"),
                                               C((-4.5, 31.6, -4.5), (9, 1, 9), "band")])
    bone("sunglasses", "head", (0, 28, -4), cubes=[C((-4.2, 27, -4.5), (8.4, 2, 0.4), "shades")])
    bone("glasses", "head", (0, 28, -4), cubes=[C((-4.2, 26.5, -4.5), (8.4, 3, 0.4), "specs")])
    bone("cap", "head", (0, 31, 0), cubes=[C((-4.3, 30.5, -4.3), (8.6, 3, 8.6), "cap"),
                                           C((-4, 30.5, -8), (8, 0.6, 4), "cap_bill")])
    bone("propeller", "cap", (0, 33.5, 0), cubes=[C((-0.4, 33.5, -0.4), (0.8, 1.5, 0.8), "prop_stick"),
                                                  C((-3.5, 35, -0.5), (7, 0.4, 1), "prop_blade")])
    bone("hair_bun", "head", (0, 32, 2), cubes=[C((-2, 31.5, 0.5), (4, 3, 4), "hair")])
    bone("flat_cap", "head", (0, 31, 0), cubes=[C((-4.4, 30.5, -4.6), (8.8, 2, 8.8), "flatcap"),
                                                C((-4, 30.5, -6.6), (8, 0.8, 2.3), "flatcap")])
    bone("moustache", "head", (0, 26, -4), cubes=[C((-3, 25.4, -4.7), (6, 1.2, 0.8), "moustache")])
    bone("beard", "head", (0, 26, -4), cubes=[C((-4, 23, -4.9), (8, 3.5, 1.2), "beard"),
                                              C((-3, 21, -4.9), (6, 2, 1.2), "beard")])
    bone("hat_sailor", "head", (0, 31, 0), cubes=[C((-4.3, 31, -4.3), (8.6, 2.5, 8.6), "sailor_hat"),
                                                  C((-5, 30.5, -5), (10, 1.5, 10), "sailor_brim")])
    bone("tricorn", "head", (0, 31, 0), cubes=[C((-6, 31, -6), (12, 1, 12), "tricorn"),
                                               C((-4.5, 32, -4.5), (9, 3, 9), "tricorn"),
                                               C((-5, 32, -6), (10, 2.5, 1), "tricorn_front"),
                                               C((-6, 32, -6), (1, 2.5, 12), "tricorn"),
                                               C((5, 32, -6), (1, 2.5, 12), "tricorn")])
    bone("diver_mask", "head", (0, 30, -4), cubes=[C((-4.4, 29.6, -5.2), (8.8, 3.2, 1.4), "mask"),
                                                   C((-4.3, 30.2, -4.3), (8.6, 1, 8.6), "strap"),
                                                   C((-5.4, 25, -1), (1, 8, 1), "snorkel"),
                                                   C((-5.4, 32.5, -1), (1, 1.5, 1), "snorkel_top")])
    bone("toque", "head", (0, 31, 0), cubes=[C((-4.3, 30.5, -4.3), (8.6, 2, 8.6), "toque_band"),
                                             C((-5, 32.5, -5), (10, 5, 10), "toque")])
    bone("ponytail", "head", (0, 29, 4), (25, 0, 0), cubes=[C((-1.5, 23, 3.5), (3, 6, 2), "hair"),
                                                            C((-2, 28, 3.5), (4, 2, 1.5), "hair_band")])
    bone("pigtails", "head", (0, 28, 0), cubes=[C((-6, 24.5, -1), (2, 5, 2), "hair"), C((4, 24.5, -1), (2, 5, 2), "hair"),
                                                C((-5.5, 28.5, -1.2), (1.5, 1, 2.4), "hair_band"),
                                                C((4, 28.5, -1.2), (1.5, 1, 2.4), "hair_band")])
    bone("bow", "head", (0, 32, 0), cubes=[C((-3, 32, -1), (2.5, 2, 1.5), "bow"), C((0.5, 32, -1), (2.5, 2, 1.5), "bow"),
                                           C((-0.6, 32.2, -1.1), (1.2, 1.4, 1.7), "bow_knot")])
    bone("flower", "head", (4, 30, -2), cubes=[C((3.8, 29.5, -3), (1.4, 2.4, 2.4), "flower")])
    bone("visor", "head", (0, 31, 0), cubes=[C((-4.4, 30, -4.4), (8.8, 1.2, 8.8), "visor"),
                                             C((-4, 30, -8.2), (8, 0.6, 4), "visor")])
    # arms (the right one at -x); a bite of the dish in the right hand while eating
    bone("arm_r", "body", (-5, 22, 0), cubes=[C((-7, 12, -1.5), (3, 12, 3), "arm")])
    bone("arm_l", "body", (5, 22, 0), cubes=[C((4, 12, -1.5), (3, 12, 3), "arm")])
    bone("bite_sandwich", "arm_r", (-5.5, 12, 0), cubes=[C((-6.75, 10, -2.25), (2.5, 0.8, 2.5), "bun_side"),
                                                         C((-7, 10.8, -2.5), (3, 0.6, 3), "patty"),
                                                         C((-6.75, 11.4, -2.25), (2.5, 0.9, 2.5), "bun_side")])
    bone("bite_fish", "arm_r", (-5.5, 12, 0), cubes=[C((-5.9, 8.5, -0.4), (0.8, 4, 0.8), "fork"),
                                                     C((-6.5, 7.2, -1.0), (2, 1.5, 2), "fish_bit")])
    bone("bite_soup", "arm_r", (-5.5, 12, 0), cubes=[C((-5.9, 9, -0.4), (0.8, 3.5, 0.8), "spoon"),
                                                     C((-6.8, 8, -1.3), (2.6, 1, 2.6), "spoon_bowl")])
    # legs: thighs and shins (knees bend when sitting)
    bone("leg_r", "size", (-2, 12, 0), cubes=[C((-4, 6, -2), (4, 6, 4), "thigh")])
    bone("shin_r", "leg_r", (-2, 6, 2), cubes=[C((-4, 0, -2), (4, 6, 4), "shin")])     # knee at the back
    bone("leg_l", "size", (2, 12, 0), cubes=[C((0, 6, -2), (4, 6, 4), "thigh")])
    bone("shin_l", "leg_l", (2, 6, 2), cubes=[C((0, 0, -2), (4, 6, 4), "shin")])
    # a booster cushion for kids (seated poses only)
    bone("booster", "customer", (0, 0, 0), cubes=[C((-4.5, 0.02, -6.6), (9, BOOSTER - 0.02, 6.4), "cushion")])
    # the dish on the table in front of them (not part of the person: it stays put)
    x, y, z = 0.0, TABLE_Y, TABLE_Z
    bone("dish", "customer", (x, y, z), cubes=[C((x - 4, y, z - 4), (8, 0.4, 8), "plate")])
    bone("dish_sandwich", "dish", (x, y, z), cubes=[C((x - 2.5, y + 0.4, z - 2.5), (5, 1.4, 5), "bun_side"),
                                                    C((x - 2.8, y + 1.8, z - 2.8), (5.6, 0.9, 5.6), "patty"),
                                                    C((x - 3, y + 2.65, z - 3), (6, 0.3, 6), "lettuce"),
                                                    C((x - 2.5, y + 2.9, z - 2.5), (5, 1.8, 5), "bun_top")])
    bone("dish_fish", "dish", (x, y, z), cubes=[C((x - 3.5, y + 0.4, z - 1.5), (5.5, 1.6, 3), "grilled"),
                                                C((x + 2, y + 0.6, z - 1.5), (1.6, 1.2, 3), "grilled_tail"),
                                                C((x - 3.5, y + 0.4, z + 1.8), (1.6, 1.0, 1.4), "lemon")])
    bone("dish_soup", "dish", (x, y, z), cubes=[C((x - 3, y + 0.4, z - 3), (6, 2.6, 6), "bowl"),
                                                C((x + 3.2, y + 0.4, z - 1), (0.6, 0.4, 3.5), "spoon")])
    return b


def look_colour(look):
    """-> colour(part, face, x, y, z) for one customer (y in the standing model: feet 0, head 24..32)."""
    H = lambda key, default="ff00ff": hexc(look[key]) if key in look else hexc(default)
    skin, hair, top = H("skin"), H("hair"), H("top")
    legs, shoes = H("legs"), H("shoes")
    outfit, bottom = look["outfit"], look["bottom"]
    WHITE, INK = hexc("f6f6f2"), hexc("1e1a2a")

    def lit(k, face, x, y, z, salt=1, amount=8):
        return shade(k, wg.LIGHT[face] + (wg.speck(x, y, z, salt) - 0.5) * amount)

    def torso(face, x, y, z, sleeve=False):
        k = top
        if outfit == "flowers":
            if sleeve and y < 19:
                return None
            s = wg.speck(math.floor(x * 0.7), math.floor(y * 0.7), math.floor(z * 0.7), 21)
            if s < 0.16:
                k = H("flower")
            elif s < 0.24:
                k = H("leaf")
            if not sleeve and face == "front" and abs(x) < 0.5:
                k = shade(top, -30)
            if look.get("camera") and not sleeve and face == "front":
                if 14 < y < 17 and -2 < x < 2:
                    if -1 < x < 1 and 15 < y < 16.9:
                        return hexc("8ab4e8") if y > 16 else hexc("2f5f9a")    # the lens
                    return hexc("ffffff") if (x > 1 and y > 16) else hexc("2a2a2e")
                if y > 17 and abs(abs(x) - 1.5 - (y - 17) * 0.45) < 0.5:
                    return hexc("2a2a2e")                        # its strap round the neck
            return lit(k, face, x, y, z, 4, 4)
        if outfit == "tee":
            if sleeve and y < 19:
                return None
            if not sleeve and face == "front" and "star" in look:
                star = ["..#..", ".###.", "#####", ".###.", ".#.#."]
                i, j = int(math.floor(x + 2)), int(math.floor(21 - y))
                if 0 <= i < 5 and 0 <= j < 5 and star[j][i] == "#":
                    k = H("star")
            return lit(k, face, x, y, z, 4, 5)
        if outfit == "tank":
            if sleeve:
                return None
            if face in ("front", "back") and y > 21 and abs(x) < 2.6:
                return None                                      # skin at the neckline
            return lit(k, face, x, y, z, 4, 5)
        if outfit == "dress":
            if sleeve and y < 20:
                return None
            if not sleeve and face == "front" and 22 < y and abs(x) < 1.5:
                return lit(WHITE, face, x, y, z, 4, 3)           # a white collar
            if not sleeve and 12 < y < 13.5:
                return lit(H("bow", "e04e8a"), face, x, y, z, 4, 3)    # a ribbon round the waist
            return lit(k, face, x, y, z, 4, 5)
        if outfit == "lifeguard":
            if sleeve and y < 19:
                return None
            if not sleeve and face == "back" and (15 < y < 21 and abs(x) < 1 or 17 < y < 19 and abs(x) < 3):
                return lit(WHITE, face, x, y, z, 4, 3)           # a big white cross on the back
            if not sleeve and face == "front":
                if 16 < y < 18 and -1 < x < 1:
                    return hexc("e8ecf0") if y > 17 else hexc("9aa2aa")     # a shiny whistle...
                if y > 18 and abs(abs(x) - 0.5 - (y - 18) * 0.5) < 0.5:
                    return hexc("ffd23f")                        # ...on a yellow cord
            return lit(k, face, x, y, z, 4, 5)
        if outfit == "cardigan":
            if not sleeve and face == "front":
                if abs(x) < 1.6 and y > 17:
                    if y > 22 and int(math.floor(x * 2 + 10)) % 2 == 0 and look.get("pearls"):
                        return hexc("fbfbf4")                    # a pearl necklace
                    return lit(H("shirt"), face, x, y, z, 4, 3)
                if abs(abs(x) - 1.9) < 0.4 and int(math.floor(y)) % 3 == 0:
                    return hexc("f2e8d0")                        # buttons
            if sleeve and y < 13.5:
                return None
            k = shade(top, -8) if int(math.floor(y)) % 2 == 0 else top    # knitted rows
            return lit(k, face, x, y, z, 4, 4)
        if outfit == "vest":
            if sleeve:
                return None if y < 13.5 else lit(H("shirt"), face, x, y, z, 4, 3)
            if face == "front":
                if y > 16 and abs(x) < (y - 16) * 0.45:
                    if y > 22 and abs(x) < 1.4:
                        return hexc("c62828") if abs(x) > 0.4 else hexc("8e1c1c")   # a bow tie
                    return lit(H("shirt"), face, x, y, z, 4, 3)
                if abs(x) < 0.5 and int(math.floor(y)) % 2 == 0:
                    return hexc("e2c46a")                        # little gold buttons
            return lit(k, face, x, y, z, 4, 6)
        if outfit == "stripes":
            if sleeve and y < 14:
                return None
            k = WHITE if int(math.floor(y)) % 2 else top
            if not sleeve and face == "front" and y > 19 and abs(x) < (y - 19) * 0.9:
                return lit(H("scarf"), face, x, y, z, 4, 3)
            return lit(k, face, x, y, z, 4, 4)
        if outfit == "pirate":
            if sleeve:
                if y < 13.5:
                    return None
                if y < 15:
                    return lit(hexc("e2b23a"), face, x, y, z, 4, 3)   # gold cuffs
                return lit(top, face, x, y, z, 4, 6)
            if 12 < y < 13.6:
                if face == "front" and abs(x) < 1:
                    return hexc("f2c230")                        # the belt buckle
                return hexc("2a1a10")                            # a wide belt
            if face == "front" and abs(x) < 2.4:
                return lit(H("shirt"), face, x, y, z, 4, 3)      # the white shirt under the open coat
            return lit(top, face, x, y, z, 4, 6)
        if outfit == "wetsuit":
            if sleeve and y < 13:
                return None
            if face in ("right", "left") and not sleeve:
                return lit(H("stripe"), face, x, y, z, 4, 3)
            if sleeve and face in ("right", "left"):
                return lit(H("stripe"), face, x, y, z, 4, 3)
            if not sleeve and face == "front" and abs(x) < 0.4:
                return hexc("8a8e96")                            # the zip
            return lit(top, face, x, y, z, 4, 4)
        if outfit == "chef":
            if sleeve and y < 13.5:
                return None
            if not sleeve and face == "front":
                if y > 21.5 and abs(x) < 2:
                    return lit(H("tie"), face, x, y, z, 4, 3)    # a red neckerchief
                if abs(abs(x - 0.6) - 1.8) < 0.45 and int(math.floor(y)) % 3 == 0:
                    return hexc("2a2a30")                        # two rows of buttons
            return lit(top, face, x, y, z, 4, 3)
        return hexc("ff00ff")

    def head(face, x, y, z):
        ax = abs(x)
        style = look.get("hair_style", "long" if any(w in look["wear"] for w in ("ponytail", "pigtails")) else "short")
        if face == "front":
            if look.get("eyepatch") and 26.6 < y < 29.4 and 0.6 < x < 3.4:
                return hexc("15151a")                            # the eyepatch (over the left eye)
            if look.get("eyepatch") and 29 < y < 29.8 and -4 < x < 0.6:
                return hexc("15151a")                            # its strap
            if 27 < y < 29 and 1 < ax < 3:
                if 28 < y < 29 and 1 < ax < 2:
                    return hexc("ffffff")
                return INK
            if look.get("monocle") and 26.5 < y < 29.5 and 0.5 < x < 3.5 and not (27 < y < 29 and 1 < x < 3):
                return hexc("e2c46a")                            # a gold monocle round one eye
            if 25 < y < 26 and ax < 2 or 26 < y < 27 and 2 < ax < 3:
                return hexc("9a3b32")                            # a smile
            if 26 < y < 27 and 3 < ax:
                return mix(skin, hexc("f08c8c"), 0.45)
            if look.get("freckles") and 26 < y < 27.5 and 1.5 < ax < 3.5 and int(math.floor(x * 2)) % 2 == 0:
                return shade(skin, -40)
            if y > 30.5:
                return lit(hair, face, x, y, z, 2, 8)
            return lit(skin, face, x, y, z, 3, 5)
        if face == "top":
            return lit(hair, face, x, y, z, 2, 10)
        if face == "back" and (y > 25 or style == "long"):
            return lit(hair, face, x, y, z, 2, 10)
        if face in ("right", "left"):
            if y > 29 or (y > 25 and z > 1) or (style == "long" and z > -2):
                return lit(hair, face, x, y, z, 2, 10)
            if 27 < y < 29 and -1 < z < 1:
                return lit(shade(skin, -12), face, x, y, z, 3, 3)
        return lit(skin, face, x, y, z, 3, 5)

    def leg(part, face, x, y, z):
        if y < 1.6 or face == "bottom":
            k = shoes
            if 1.2 < y < 1.6:
                k = shade(shoes, -25)
            return lit(k, face, x, y, z, 5, 6)
        if bottom == "shorts":
            if y > 7.5:
                return lit(legs, face, x, y, z, 6, 6)
            if "socks" in look and y < 3:
                return lit(H("socks"), face, x, y, z, 6, 3)
            return lit(skin, face, x, y, z, 3, 5)
        if bottom == "skirt":
            if "socks" in look and y < 3.5:
                return lit(H("socks"), face, x, y, z, 6, 3)
            return lit(legs if look["key"] != "kid_bow" else skin, face, x, y, z, 6, 5)
        if bottom == "wetsuit":
            if face in ("right", "left") and y > 2:
                return lit(H("stripe"), face, x, y, z, 6, 3)
            return lit(legs, face, x, y, z, 6, 4)
        return lit(legs, face, x, y, z, 6, 8)                   # trousers

    def colour(part, face, x, y, z):
        if part == "head":
            return head(face, x, y, z)
        if part == "nose":
            return lit(shade(skin, -6), face, x, y, z, 3, 3)
        if part == "torso":
            k = torso(face, x, y, z)
            return k if k else lit(skin, face, x, y, z, 3, 5)
        if part == "arm":
            if y < 14 or face == "bottom":
                return lit(skin, face, x, y, z, 3, 5)
            k = torso(face, x, y, z, sleeve=True)
            return k if k else lit(skin, face, x, y, z, 3, 5)
        if part in ("thigh", "shin"):
            return leg(part, face, x, y, z)
        if part == "skirt":
            k = top if look["key"] in ("pirate", "kid_bow") else legs
            if y < 7.6:
                k = shade(k, -16)
            if look["key"] == "pirate" and face == "front" and abs(x) < 2.4:
                return lit(hexc("2e2a33"), face, x, y, z, 6, 6)
            return lit(k, face, x, y, z, 6, 6)
        if part == "hair":
            return lit(hair, face, x, y, z, 2, 12)
        if part == "hair_band":
            return lit(H("bow", "d23b3b"), face, x, y, z, 2, 6)
        if part in ("hat", "hat_brim"):
            k = H("hat", "e3c46e")
            weave = (int(math.floor(x + 20)) + int(math.floor(z + 20))) % 2
            return lit(shade(k, -12 if weave else 0), face, x, y, z, 7, 6)
        if part == "band":
            return lit(H("band", "2b4f9e"), face, x, y, z, 7, 4)
        if part == "shades":
            if face == "front" and (1 < abs(x) < 3.6) and 27.3 < y < 28.8:
                return hexc("2a2f3a") if y > 28 else hexc("4a6a8a")
            return hexc("15151a")
        if part == "specs":
            if face == "front" and 0.8 < abs(x) < 3.4 and 27 < y < 29:
                return CLEAR                                     # see the eyes through the lenses
            return hexc("6a3a1a") if look["key"] == "grandpa" else hexc("8a4ab0")
        if part in ("cap", "cap_bill"):
            k = H("hat", "e23b3b")
            if look.get("kid") and part == "cap" and face != "bottom":
                seg = int(math.floor(math.atan2(z, x) / (math.pi / 2) + 4)) % 4
                k = [hexc("e23b3b"), hexc("ffd23f"), hexc("2f6fc8"), hexc("45b649")][seg]
            return lit(shade(k, -10 if part == "cap_bill" else 0), face, x, y, z, 7, 5)
        if part == "prop_stick":
            return hexc("2a2a30")
        if part == "prop_blade":
            return hexc("ffd23f") if x < 0 else hexc("e23b3b")
        if part == "flatcap":
            k = H("hat", "7c7f6a")
            return lit(shade(k, -10) if (int(math.floor(x + 20)) + int(math.floor(z + 20))) % 3 == 0 else k, face, x, y, z, 7, 4)
        if part == "moustache":
            return lit(H("beard", "eeeeea"), face, x, y, z, 4, 8)
        if part == "beard":
            return lit(H("beard", "1b1410"), face, x, y, z, 4, 14)
        if part in ("sailor_hat", "sailor_brim"):
            return lit(WHITE if part == "sailor_hat" else hexc("e6e6e0"), face, x, y, z, 9, 4)
        if part == "tricorn":
            return lit(hexc("1d1a20"), face, x, y, z, 9, 6)
        if part == "tricorn_front":
            if face == "front" and abs(x) < 1.1 and 32.6 < y < 34:
                return hexc("f4f4f0")                            # a little skull
            return lit(hexc("1d1a20"), face, x, y, z, 9, 6) if not (face == "top") else hexc("e2b23a")
        if part == "mask":
            if face == "front" and 0.6 < abs(x) < 4 and 30.2 < y < 32.2:
                return hexc("9fd8ef") if y > 31.3 else hexc("6fb8dc")     # the glass
            return hexc("f2d21b")
        if part == "strap":
            return hexc("22252b")
        if part in ("snorkel", "snorkel_top"):
            return hexc("f26b1d") if part == "snorkel_top" else hexc("f2d21b")
        if part == "toque_band":
            return lit(hexc("f4f4f0"), face, x, y, z, 9, 3)
        if part == "toque":
            k = hexc("ffffff") if wg.speck(x, y, z, 13) > 0.3 else hexc("ececea")
            return lit(k, face, x, y, z, 9, 4)
        if part in ("bow", "bow_knot"):
            return lit(shade(H("bow", "e04e8a"), -16 if part == "bow_knot" else 0), face, x, y, z, 9, 4)
        if part == "flower":
            if face in ("right", "left") and abs(z + 1.8) < 0.5 and abs(y - 30.7) < 0.5:
                return hexc("ffe14d")
            return hexc("ff8fc0")
        if part == "visor":
            return lit(H("hat", "f2f2f2"), face, x, y, z, 9, 4)
        # the dishes
        if part == "plate":
            return plate_colour(face, x, y, z)
        if part == "cushion":
            k = hexc("e04e5a") if (int(math.floor(x + 20)) + int(math.floor(z + 20))) % 4 else hexc("f4f4f0")
            return lit(k if face == "top" else hexc("c83a48"), face, x, y, z, 18, 4)
        if part in ("bun_side", "bun_top"):
            if face == "top" and part == "bun_top" and wg.speck(x, y, z, 14) < 0.2:
                return hexc("fbf1d8")
            return lit(hexc("d98b3a") if face == "top" else hexc("e6a456"), face, x, y, z, 14, 6)
        if part == "patty":
            return lit(GOLDEN, face, x, y, z, 15, 8)
        if part == "lettuce":
            return lit(hexc("6cc04a"), face, x, y, z, 15, 6)
        if part in ("grilled", "grilled_tail", "fish_bit"):
            k = hexc("c9823a")
            if face == "top" and int(math.floor(x + z + 40)) % 3 == 0 and part == "grilled":
                k = hexc("6a3a1a")
            return lit(k, face, x, y, z, 16, 8)
        if part == "lemon":
            return lit(hexc("ffe14d"), face, x, y, z, 16, 4)
        if part == "bowl":
            if face == "top":
                return soup_colour(x, z)
            return lit(hexc("2f6fb8"), face, x, y, z, 17, 6)
        if part in ("spoon", "spoon_bowl", "fork"):
            if part == "spoon_bowl" and face == "top":
                return hexc("f0d9a8")
            return lit(STEEL, face, x, y, z, 17, 6)
        return hexc("ff00ff")
    return colour


def plate_colour(face, x, y, z):
    if face == "top" and (abs(x) > 3 or abs(z - TABLE_Z) > 3):
        return hexc("d8e6f0")
    return hexc("fbfbf8") if face == "top" else hexc("c8d6e2")


def soup_colour(x, z):
    s = wg.speck(x, 0, z, 30)
    if s < 0.12:
        return hexc("3f9a3a")
    if s < 0.24:
        return hexc("fbf4ea")
    return hexc("f0d9a8")


def customer_model():
    bones = customer_bones()
    height = wg.layout(bones)
    return bones, height, [wg.paint(bones, height, look_colour(lk)) for lk in LOOKS]


# ---- the poses (key-framed from Python, so the pictures and the game use the same numbers)
SIT_DROP = -12.0         # a grown-up sinks this far (times their size) so the bottom of their body is on the seat
BOOSTER = 3.4            # kids sit on a cushion this thick (so they can reach the table)
SEAT_FORWARD = -2.2      # seated, the person moves this far forward so their back is just in front of the stair's back
THIGH_LIFT = 2.0         # the thighs sit on top of the seat, not in it
# arm turns (right arm; the left one mirrors y and z), found by searching for where the hand ends up
ARM_TABLE = (-84.0, -6.0, 0.0)      # a forearm resting on the table
ARM_MOUTH = (-116.0, -30.0, 16.0)   # the hand (and the bite in it) at the mouth
ARM_CROSSED = (-44.0, -58.0, -16.0)  # arms folded in front of the chest
ARM_CLAP = (-52.0, -18.0, -12.0)    # hands together in front


def _mirror(rot, plus=(0, 0, 0)):
    """The left arm's turn for a right arm's turn (y and z the other way)."""
    return (rot[0] + plus[0], -rot[1] + plus[1], -rot[2] + plus[2])


def customer_anims():
    sz = "v.size"
    seated_bones = {
        "seat": {"position": [0, f"{SIT_DROP} * {sz} + v.lift", SEAT_FORWARD]},
        "leg_r": {"rotation": (-90, 6, 0), "position": (0, THIGH_LIFT, 0)},
        "leg_l": {"rotation": (-90, -6, 0), "position": (0, THIGH_LIFT, 0)},
        "shin_r": {"rotation": (90, 0, 0)}, "shin_l": {"rotation": (90, 0, 0)},
        "skirt": {"rotation": (-80, 0, 0), "position": (0, THIGH_LIFT + 0.5, 0)},
    }

    def lerp(a, b, u):
        return tuple(x + (y - x) * u for x, y in zip(a, b))

    def smooth(u):
        u = max(0.0, min(1.0, u))
        return u * u * (3 - 2 * u)

    def stand_head(t):
        return (0, 25 * math.sin(2 * math.pi * t / 6.0), 0)

    walk_len = 0.8

    def walk_leg(sign):
        return lambda t: (sign * 32 * math.sin(2 * math.pi * t / walk_len), 0, 0)

    def walk_arm(sign):
        return lambda t: (-sign * 28 * math.sin(2 * math.pi * t / walk_len), 0, sign * -3)

    sit_len = 6.0

    def sit_arm_r(t):
        # resting on the table, drumming the fingers twice in the middle of the loop
        tap = 0.0
        if 3.0 < t < 4.2:
            tap = -8 * abs(math.sin(2 * math.pi * (t - 3.0) / 0.3))
        return (ARM_TABLE[0] + tap, ARM_TABLE[1], ARM_TABLE[2])

    def sit_head(t):
        return (4, 35 * math.sin(2 * math.pi * t / sit_len) * (1 if t < 3 else 0.5), 0)

    eat_len = 2.4

    def eat_u(t):
        # 0 at the table, 1 at the mouth
        if t < 0.5:
            return smooth(t / 0.5)
        if t < 1.5:
            return 1.0
        if t < 2.0:
            return 1 - smooth((t - 1.5) / 0.5)
        return 0.0

    def eat_arm(t):
        return lerp(ARM_TABLE, ARM_MOUTH, eat_u(t))

    def eat_head(t):
        chew = 4 * math.sin(2 * math.pi * t / 0.3) if 0.5 < t < 1.6 else 0
        return (6 + chew, 0, 0)

    happy_len = 3.0

    def happy_arm(sign):
        def fn(t):
            if t < 1.5:
                wiggle = 10 * math.sin(2 * math.pi * t / 0.5)
                return (-165 + wiggle, 0, -sign * 18)
            apart = (1 + math.sin(2 * math.pi * (t - 1.5) / 0.3)) / 2     # 0 hands together .. 1 apart
            x, y, z = ARM_CLAP
            return (x, sign * (y + 16 * apart), sign * z)
        return fn

    def happy_body(t):
        return (0, 0, 0) if t >= 1.5 else (0, 0, 3 * math.sin(2 * math.pi * t / 0.5))

    def happy_seat(t):
        return (0, abs(math.sin(2 * math.pi * t / 0.75)) * 1.0, 0) if t < 1.5 else (0, 0, 0)

    sad_len = 4.0

    def sad_head(t):
        return (16, 22 * math.sin(2 * math.pi * t / 2.0), 0)

    return {
        "grow": {"bones": {"size": {"scale": [sz, sz, sz]}}},
        "propeller": {"bones": {"propeller": {"rotation": [0, "q.life_time * 540", 0]}}},
        "stand": {"length": 6.0, "step": 0.25, "bones": {
            "head": {"rotation": stand_head},
            "body": {"rotation": lambda t: (1.2 * math.sin(2 * math.pi * t / 3.0), 0, 0)},
            "arm_r": {"rotation": lambda t: (0, 0, 3 + 1.5 * math.sin(2 * math.pi * t / 3.0))},
            "arm_l": {"rotation": lambda t: (0, 0, -3 - 1.5 * math.sin(2 * math.pi * t / 3.0))}}},
        "walk": {"length": walk_len, "step": 0.05, "bones": {
            "leg_r": {"rotation": walk_leg(1)}, "leg_l": {"rotation": walk_leg(-1)},
            "arm_r": {"rotation": walk_arm(1)}, "arm_l": {"rotation": walk_arm(-1)},
            "seat": {"position": lambda t: (0, 0.6 * abs(math.sin(2 * math.pi * t / walk_len)), 0)}}},
        "seated": {"bones": seated_bones},
        "sit": {"length": sit_len, "step": 0.1, "bones": {
            "arm_r": {"rotation": sit_arm_r},
            "arm_l": {"rotation": _mirror(ARM_TABLE)},
            "head": {"rotation": sit_head}}},
        "eat": {"length": eat_len, "step": 0.1, "bones": {
            "arm_r": {"rotation": eat_arm},
            "arm_l": {"rotation": _mirror(ARM_TABLE)},
            "body": {"rotation": lambda t: (6 * eat_u(t), 0, 0)},
            "head": {"rotation": eat_head}}},
        "happy": {"length": happy_len, "step": 0.05, "bones": {
            "arm_r": {"rotation": happy_arm(1)}, "arm_l": {"rotation": happy_arm(-1)},
            "body": {"rotation": happy_body},
            "head": {"rotation": lambda t: (-12, 0, 0)},
            "size": {"position": happy_seat}}},
        "sad": {"length": sad_len, "step": 0.1, "bones": {
            "arm_r": {"rotation": ARM_CROSSED}, "arm_l": {"rotation": _mirror(ARM_CROSSED, (4, 0, 0))},
            "head": {"rotation": sad_head},
            "body": {"rotation": (6, 0, 0)}}},
    }


def _looks_with(test):
    ids = [i for i, lk in enumerate(LOOKS) if test(lk)]
    if not ids:
        return "false"
    return " || ".join(f"q.property('ocean:look') == {i}" for i in ids)


def customer_render_controller():
    pose, food = "q.property('ocean:pose')", "q.property('ocean:food')"
    show = [{"*": True}]
    for w in WEAR:
        cond = _looks_with(lambda lk, w=w: w in lk["wear"])
        if w == "propeller":
            cond = _looks_with(lambda lk: "propeller" in lk["wear"] and "cap" in lk["wear"])
        show.append({w: cond})
    eating = f"{pose} == {POSES['eat']}"
    kids = _looks_with(lambda lk: lk.get("kid"))
    show += [
        {"booster": f"({kids}) && {pose} >= {POSES['sit']}"},
        {"dish": f"{food} > 0"},
        {"dish_sandwich": f"{food} == {FOODS['sandwich']}"},
        {"dish_fish": f"{food} == {FOODS['fish']}"},
        {"dish_soup": f"{food} == {FOODS['soup']}"},
        {"bite_sandwich": f"{eating} && {food} == {FOODS['sandwich']}"},
        {"bite_fish": f"{eating} && {food} == {FOODS['fish']}"},
        {"bite_soup": f"{eating} && {food} == {FOODS['soup']}"},
    ]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.ocean.customer": {
        "arrays": {"textures": {"Array.skins": [f"Texture.look{i}" for i in range(len(LOOKS))]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[math.clamp(q.property('ocean:look'), 0, {len(LOOKS) - 1})]"],
        "part_visibility": show}}}


STATE_ANIMS = {"stand": ["stand"], "walk": ["walk"], "sit": ["seated", "sit"], "eat": ["seated", "eat"],
               "happy": ["seated", "happy"], "sad": ["seated", "sad"]}


def customer_controller():
    p = "q.property('ocean:pose')"
    states = {}
    for name, anims in STATE_ANIMS.items():
        states[name] = {"animations": anims, "blend_transition": 0.25,
                        "transitions": [{other: f"{p} == {POSES[other]}"} for other in STATE_ANIMS if other != name]}
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ocean.customer": {
        "initial_state": "stand", "states": states}}}


def customer_client():
    a = "animation.ocean.customer."
    kids = " || ".join(f"q.property('ocean:look') == {i}" for i, lk in enumerate(LOOKS) if lk.get("kid")) or "false"
    anims = {name: a + name for name in customer_anims()}
    anims["moves"] = "controller.animation.ocean.customer"
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": CUSTOMER_ID,
        "materials": {"default": "entity_alphatest"},
        "textures": {f"look{i}": f"textures/ocean/entity/customer_{i}" for i in range(len(LOOKS))},
        "geometry": {"default": "geometry.ocean.customer"},
        "render_controllers": ["controller.render.ocean.customer"],
        "animations": anims,
        "scripts": {"pre_animation": [f"v.size = ({kids}) ? {KID_SIZE} : 1.0;",
                                      f"v.lift = ({kids}) ? {BOOSTER} : 0.0;"],
                    "animate": ["grow", "propeller", "moves"]}}}}


def customer_behavior():
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": CUSTOMER_ID, "is_spawnable": False, "is_summonable": True, "properties": {
            "ocean:look": {"type": "int", "range": [0, len(LOOKS) - 1], "default": 0, "client_sync": True},
            "ocean:pose": {"type": "int", "range": [0, max(POSES.values())], "default": 0, "client_sync": True},
            "ocean:food": {"type": "int", "range": [0, max(FOODS.values())], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["ocean_customer", "mob"]},
            "minecraft:collision_box": {"width": 0.6, "height": 1.8},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            # tapping a customer serves them (scripts/restaurant.js)
            "minecraft:interact": {"interactions": [{
                "on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"},
                                "event": "ocean:customer_tapped", "target": "self"},
                "interact_text": "action.ocean.customer", "swing": True}]},
            "minecraft:conditional_bandwidth_optimization": {},
        },
        "events": {"ocean:customer_tapped": {}}}}


# ================================================================ writing it all
def _save_skins(pack, name, skins):
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    for key, img in skins.items():
        img.save(folder / f"{name}_{key}.png")


def _anim_file(prefix, specs):
    return {"format_version": "1.8.0", "animations": {f"{prefix}{name}": _anim_json(s) for name, s in specs.items()}}


def _layout_paint(boxes, width, height, res=1):
    """Paint boxes that already have "uv" (from blocks.texture) at `res` texels per pixel."""
    img = Image.new("RGBA", (width * res, height * res), CLEAR)
    px = img.load()
    for b in boxes:
        paint = b["paint"]
        for face, (fx, fy, fw, fh) in blocks.faces(b).items():
            for yy in range(fh):
                for xx in range(fw):
                    k = paint(face, xx, yy, fw, fh) if callable(paint) else paint
                    for i in range(res):
                        for j in range(res):
                            px[(fx + xx) * res + i, (fy + yy) * res + j] = k
    return img


# a 4 x 7 pixel font for the sign
FONT = {
    "C": [".##.", "#..#", "#...", "#...", "#...", "#..#", ".##."],
    "L": ["#...", "#...", "#...", "#...", "#...", "#...", "####"],
    "O": [".##.", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
    "S": [".###", "#...", "#...", ".##.", "...#", "...#", "###."],
    "E": ["####", "#...", "#...", "###.", "#...", "#...", "####"],
    "D": ["###.", "#..#", "#..#", "#..#", "#..#", "#..#", "###."],
    "P": ["###.", "#..#", "#..#", "###.", "#...", "#...", "#..."],
    "N": ["#..#", "##.#", "##.#", "#.##", "#.##", "#..#", "#..#"],
}


def sign_face(w, h, word, open_):
    """The board's face at SIGN_RES texels per pixel: a frame, the word in big letters, little fish."""
    R = SIGN_RES
    W, Hh = w * R, h * R
    img = Image.new("RGBA", (W, Hh), CLEAR)
    d = ImageDraw.Draw(img)
    base = hexc("3aa35a") if open_ else hexc("d23b3b")
    d.rectangle([0, 0, W - 1, Hh - 1], fill=hexc("5e3d22"))
    d.rectangle([2, 2, W - 3, Hh - 3], fill=base)
    d.rectangle([3, 3, W - 4, Hh - 4], outline=shade(base, 40))
    scale = 2
    gap = 1 if len(word) > 4 else 3
    tw = len(word) * 4 * scale + (len(word) - 1) * gap
    th = 7 * scale
    x0, y0 = (W - tw) // 2, (Hh - th) // 2 + 1
    ink = hexc("ffffff")
    for n, ch in enumerate(word):
        for r, row in enumerate(FONT[ch]):
            for c, cell in enumerate(row):
                if cell == "#":
                    x = x0 + n * (4 * scale + gap) + c * scale
                    y = y0 + r * scale
                    d.rectangle([x, y, x + scale - 1, y + scale - 1], fill=ink)
    if open_:
        # two little fish swimming towards the word
        fish = ["..###.#", ".######", "#.#####", ".######", "..###.#"]
        fy = (Hh - len(fish)) // 2
        for r, row in enumerate(fish):
            for c, cell in enumerate(row):
                if cell == "#":
                    img.putpixel((W - 6 - len(row) + c, fy + r), hexc("fff3b0"))       # right one faces left
                    img.putpixel((5 + len(row) - 1 - c, fy + r), hexc("fff3b0"))       # left one faces right
    return img


def sign_block(pack):
    """The Restaurant Sign: red CLOSED / green OPEN (state ocean:open)."""
    closed, opened = sign_boxes(False), sign_boxes(True)
    blocks.add(pack, "ocean:open_sign", "Restaurant Sign", closed, turn=True, category="items",
               states={"ocean:open": [False, True]},
               permutations=[{"condition": "q.block_state('ocean:open')", "components": {
                   "minecraft:material_instances": {"*": {"texture": "ocean_open_sign_open", "render_method": "alpha_test"}}}}])
    need = max(2 * (int(math.ceil(b["size"][0])) + int(math.ceil(b["size"][2]))) for b in closed)
    width = 32 if need <= 32 else 64 if need <= 64 else 128
    bottom = max(b["uv"][1] + int(math.ceil(b["size"][2])) + int(math.ceil(b["size"][1])) for b in closed)
    height = 16
    while height < bottom:
        height *= 2
    for b_closed, b_open in zip(closed, opened):
        b_open["uv"] = b_closed["uv"]
    pictures = {}
    for open_, boxes in ((False, closed), (True, opened)):
        img = _layout_paint(boxes, width, height, SIGN_RES)
        board = next(b for b in boxes if tuple(b["origin"]) == SIGN_BOARD["origin"])
        f = blocks.faces(board)
        for face in ("front", "back"):
            fx, fy, fw, fh = f[face]
            img.paste(sign_face(fw, fh, "OPEN" if open_ else "CLOSED", open_), (fx * SIGN_RES, fy * SIGN_RES))
        pictures[open_] = img
    pictures[False].save(pack.rp / "textures/ocean/blocks/open_sign.png")
    blocks.extra_texture(pack, "open_sign_open", pictures[True])
    return closed, opened, pictures


BLOCKS = [
    ("ocean:kitchen_rack", "Kitchen Rack", rack_boxes, 0),
    ("ocean:cutting_board", "Cutting Board", cutting_board_boxes, 0),
    ("ocean:fish_grill", "Fish Grill", grill_boxes, 7),
    ("ocean:sandwich_board", "Sandwich Board", sandwich_boxes, 0),
    ("ocean:soup_pot", "Soup Pot", pot_boxes, 5),
]


def build_blocks(pack):
    for ident, name, make, light in BLOCKS:
        boxes = make()
        sel = None
        if ident != "ocean:kitchen_rack":
            sel = {"origin": [-8.0, 0.0, -8.0], "size": [16.0, float(TOP if ident != "ocean:soup_pot" else POT_TOP + 1.5), 16.0]}
        blocks.add(pack, ident, name, boxes, turn=True, light=light, sound="wood" if ident == "ocean:kitchen_rack" else "stone",
                   collision=sel or True, selection=sel or True)
    sign_block(pack)


def build_items(pack):
    for ident, name, draw in TOOL_ITEMS:
        pack.item(ident, name, icon=draw(), stack=1, category="equipment",
                  components={"minecraft:hand_equipped": True})
    for ident, name, draw, food in FOOD_ITEMS:
        pack.item(ident, name, icon=draw(), stack=1, category="items",
                  components=Pack.food(food) if food else None)


def build(pack):
    build_blocks(pack)
    build_items(pack)
    # the kitchen food
    bones, height, skins = food_model()
    pack.json(pack.bp / "entities/kitchen_food.json", food_behavior())
    pack.json(pack.rp / "models/entity/kitchen_food.geo.json",
              _geometry("geometry.ocean.kitchen_food", bones, wg.SKIN_W, height, bounds=(1.5, 1.5, 0.25)))
    _save_skins(pack, "kitchen_food", {f"{t}_{c}": img for (t, c), img in skins.items()})
    pack.json(pack.rp / "entity/kitchen_food.entity.json", food_client())
    pack.json(pack.rp / "render_controllers/kitchen_food.render_controllers.json", food_render_controller())
    pack.json(pack.rp / "animations/kitchen_food.animation.json", _anim_file("animation.ocean.kitchen_food.", food_anims()))
    pack.json(pack.rp / "animation_controllers/kitchen_food.animation_controllers.json", food_controller())
    pack.lang(f"entity.{FOOD_ID}.name", "Food")
    # the customers
    bones, height, skins = customer_model()
    pack.json(pack.bp / "entities/customer.json", customer_behavior())
    pack.json(pack.rp / "models/entity/customer.geo.json",
              _geometry("geometry.ocean.customer", bones, wg.SKIN_W, height, bounds=(3, 3.5, 1.0)))
    _save_skins(pack, "customer", dict(enumerate(skins)))
    pack.json(pack.rp / "entity/customer.entity.json", customer_client())
    pack.json(pack.rp / "render_controllers/customer.render_controllers.json", customer_render_controller())
    pack.json(pack.rp / "animations/customer.animation.json", _anim_file("animation.ocean.customer.", customer_anims()))
    pack.json(pack.rp / "animation_controllers/customer.animation_controllers.json", customer_controller())
    pack.lang(f"entity.{CUSTOMER_ID}.name", "Customer")
    pack.lang("action.ocean.customer", "Serve")


# ================================================================ pictures without the game (for checking)
def _rot_of(r):
    return wg._rot(*r)


def _transform(by, bone, point, pose):
    """Where `point` (model space, on bone) ends up: each bone scales and turns about its pivot, then moves."""
    b, p = by[bone], list(point)
    while b:
        ch = (pose or {}).get(b["name"], {})
        r = [a + e for a, e in zip(b["rotation"], ch.get("rotation", (0, 0, 0)))]
        s = ch.get("scale", (1, 1, 1))
        t = ch.get("position", (0, 0, 0))
        R, piv = _rot_of(r), b["pivot"]
        q = [(p[i] - piv[i]) * s[i] for i in range(3)]
        p = [sum(R[i][k] * q[k] for k in range(3)) + piv[i] + t[i] for i in range(3)]
        b = by.get(b["parent"])
    return p


class Scene:
    """Collects little textured quads (one per texel) and draws them back to front."""

    def __init__(self, yaw=-30, pitch=28, zoom=12.0, size=(360, 360), centre=(0.5, 0.62), bg=(206, 224, 236, 255)):
        self.yaw, self.pitch, self.zoom, self.size, self.centre, self.bg = yaw, pitch, zoom, size, centre, bg
        self.quads = []
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        self._c = (cy, sy, cp, sp)

    def cam(self, p):
        cy, sy, cp, sp = self._c
        x = p[0] * cy + p[2] * sy
        z = -p[0] * sy + p[2] * cy
        y = p[1] * cp + z * sp
        depth = -p[1] * sp + z * cp
        return (self.size[0] * self.centre[0] + x * self.zoom, self.size[1] * self.centre[1] - y * self.zoom, depth)

    def cube(self, c, skin, place, res=1):
        """c: a cube with origin/size/uv; place(point) -> world point; skin: its texture (res texels per pixel)."""
        o, s = c["origin"], c["size"]
        spx = skin.load()
        centre = place([o[k] + s[k] / 2 for k in range(3)])
        light = [-0.45, 0.8, -0.4]
        ln = math.sqrt(sum(v * v for v in light))
        for face, fx, fy, nu, nv, corner, du, dv in wg.face_frames(c):
            pts = lambda a, b: place([o[k] + (corner[k] + a * du[k] + b * dv[k]) * s[k] for k in range(3)])
            fc = pts(nu / 2, nv / 2)
            n = [fc[k] - centre[k] for k in range(3)]
            nl = math.sqrt(sum(v * v for v in n)) or 1
            n = [v / nl for v in n]
            # facing the camera? (camera looks along +depth)
            cy, sy, cp, sp = self._c
            nz = -n[0] * sy + n[2] * cy
            ndepth = -n[1] * sp + nz * cp
            if ndepth > 0.02:
                continue
            f = 0.62 + 0.38 * max(0.0, sum(n[k] * light[k] for k in range(3)) / ln)
            sub = res
            for i in range(nu * sub):
                for j in range(nv * sub):
                    k = spx[fx * res + i * res // sub, fy * res + j * res // sub] if sub == res else spx[fx + i, fy + j]
                    if k[3] == 0:
                        continue
                    a, b = i / sub, j / sub
                    q = [self.cam(pts(a, b)), self.cam(pts(a + 1 / sub, b)), self.cam(pts(a + 1 / sub, b + 1 / sub)),
                         self.cam(pts(a, b + 1 / sub))]
                    col = tuple(min(255, int(k[m] * f)) for m in range(3))
                    self.quads.append((0, [(p[0], p[1]) for p in q], col, [p[2] for p in q]))

    def model(self, bones, skin, pose=None, hide=(), offset=(0, 0, 0), turn=0):
        by = {b["name"]: b for b in bones}

        def hidden(b):
            while b:
                if b["name"] in hide:
                    return True
                b = by.get(b["parent"])
            return False
        R = wg._rot(0, turn, 0)
        for b in bones:
            if hidden(b):
                continue
            for c in b["cubes"]:
                def place(p, name=b["name"]):
                    q = _transform(by, name, p, pose)
                    q = [sum(R[i][k] * q[k] for k in range(3)) for i in range(3)]
                    return [q[i] + offset[i] for i in range(3)]
                self.cube(c, skin, place)

    def boxes(self, boxes, image, res=1, offset=(0, 0, 0)):
        for c in boxes:
            self.cube(c, image, lambda p: [p[i] + offset[i] for i in range(3)], res)

    def draw(self):
        """Draw with a depth buffer (so the picture shows what is really in front, and coplanar faces flicker
        like they would in the game)."""
        import numpy as np
        W, H = self.size
        zbuf = np.full((H, W), np.inf)
        rgb = np.zeros((H, W, 3), dtype=np.uint8)
        rgb[:, :] = self.bg[:3]
        for _, poly, col, depths in self.quads:
            for tri in ((0, 1, 2), (0, 2, 3)):
                (x0, y0), (x1, y1), (x2, y2) = (poly[i] for i in tri)
                d0, d1, d2 = (depths[i] for i in tri)
                minx, maxx = max(0, int(math.floor(min(x0, x1, x2)))), min(W - 1, int(math.ceil(max(x0, x1, x2))))
                miny, maxy = max(0, int(math.floor(min(y0, y1, y2)))), min(H - 1, int(math.ceil(max(y0, y1, y2))))
                if minx > maxx or miny > maxy:
                    continue
                area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                if abs(area) < 1e-9:
                    continue
                xs, ys = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
                w0 = ((x1 - xs) * (y2 - ys) - (x2 - xs) * (y1 - ys)) / area
                w1 = ((x2 - xs) * (y0 - ys) - (x0 - xs) * (y2 - ys)) / area
                w2 = 1 - w0 - w1
                inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
                z = w0 * d0 + w1 * d1 + w2 * d2
                sub = zbuf[miny:maxy + 1, minx:maxx + 1]
                hit = inside & (z < sub)
                sub[hit] = z[hit]
                rgb[miny:maxy + 1, minx:maxx + 1][hit] = col
        return Image.fromarray(rgb, "RGB").convert("RGBA")


def _block_image(boxes, res=1):
    img, w, h = blocks.texture(boxes)
    return img


def _label(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width, 14], fill=(255, 255, 255, 200))
    d.text((4, 2), text, fill=(0, 0, 0, 255))
    return img


def _sheet(pics, cols):
    w, h = pics[0].size
    rows = (len(pics) + cols - 1) // cols
    out = Image.new("RGBA", (w * cols, h * rows), (255, 255, 255, 255))
    for i, p in enumerate(pics):
        out.paste(p, ((i % cols) * w, (i // cols) * h))
    return out


def _food_hide(shape, peel=0, bun=0, patty=False):
    hide = {"fish", "sandwich", "soup", "flip"} - ({"fish", "flip"} if shape == 1 else {"sandwich"} if shape == 2 else {"soup"} if shape == 3 else set())
    for i, name in enumerate(("strip_front", "strip_mid", "strip_back")):
        if peel > i:
            hide.add(name)
    if bun < 1:
        hide.add("top_bun")
    if patty:
        hide |= {"fish_head", "fish_tail"}
    return hide


def _food_pose(flat=0.0, bun=0, slide=0.0, spin=0.0, flip_t=None):
    vals = {}
    specs = food_anims()
    p = lambda n: f"q.property('ocean:{n}')"
    vals[f"1 + 0.3 * {p('flat')}"] = 1 + 0.3 * flat
    vals[f"1 - 0.65 * {p('flat')}"] = 1 - 0.65 * flat
    vals[f"{p('slide')} * 6"] = slide * 6
    vals[f"{p('bun')} == 1 ? 6 : 0"] = 6 if bun == 1 else 0
    vals[p("spin")] = spin
    use = [specs["flatten"], specs["bun"], specs["spin"]]
    pose = _pose_at(use, 0, vals)
    if flip_t is not None:
        fp = _pose_at([specs["flip"]], flip_t, vals)
        pose.update(fp)
    return pose


def preview_food(folder, bones=None, skins=None):
    if bones is None:
        bones, _, skins = food_model()
    pics = []

    def shot(label, shape, tint=0, cook=0, peel=0, flat=0.0, bun=0, slide=0.0, spin=0.0, flip_t=None, yaw=-30, pitch=35):
        sc = Scene(yaw=yaw, pitch=pitch, zoom=14, size=(240, 200), centre=(0.5, 0.6))
        # a bit of cutting board under it
        board = [{"origin": (-8, -2 if shape == 3 else -1, -6), "size": (16, 1, 12), "uv": [0, 0]}]
        sc.boxes(board, Image.new("RGBA", (64, 32), BOARD))
        sc.model(bones, skins[(tint, cook)], _food_pose(flat, bun, slide, spin, flip_t),
                 _food_hide(shape, peel, bun, flat > PATTY_FLAT and peel >= 3))
        pics.append(_label(sc.draw(), label))
    shot("whole fish", 1)
    shot("flat 0.5", 1, flat=0.5)
    for peel in range(4):
        shot(f"flat 1 peel {peel}", 1, flat=1.0, peel=peel)
    for cook in range(4):
        shot(f"patty cook {cook}", 1, flat=1.0, peel=3, cook=cook)
    for cook in range(4):
        shot(f"whole fish cook {cook}", 1, cook=cook, tint=2)
    for t in range(8):
        shot(f"tint {t} {TINT_NAMES[t]}", 1, tint=t, yaw=-10, pitch=40)
    for ft in (0.1, 0.2, 0.3):
        shot(f"flip t={ft}", 1, flat=1.0, peel=3, cook=1, flip_t=ft)
    for bun in range(3):
        for slide in (-1, 0, 1):
            shot(f"bun {bun} slide {slide}", 2, cook=2, bun=bun, slide=slide, yaw=-20, pitch=20)
    shot("sandwich raw patty", 2, cook=0, bun=0)
    shot("soup", 3, pitch=55)
    shot("soup spin 45", 3, spin=45, pitch=55)
    sheet = _sheet(pics, 6)
    sheet.save(folder / "kitchen_food.png")
    return folder / "kitchen_food.png"


def preview_blocks(folder):
    """Every block, with the kitchen food on it (and the sign closed and open)."""
    bones, _, skins = food_model()
    pics = []
    for ident, name, make, light in BLOCKS:
        boxes = make()
        img = _block_image(boxes)
        for yaw, pitch in ((-35, 28), (150, 25)):
            sc = Scene(yaw=yaw, pitch=pitch, zoom=11, size=(300, 300), centre=(0.5, 0.75))
            sc.boxes(boxes, img)
            on = {"ocean:cutting_board": dict(shape=1, flat=0.0), "ocean:fish_grill": dict(shape=1, flat=1.0, peel=3, cook=1),
                  "ocean:sandwich_board": dict(shape=2, bun=1), "ocean:soup_pot": dict(shape=3)}.get(ident)
            if on and yaw < 0:
                y = POT_TOP if on["shape"] == 3 else TOP
                sc.model(bones, skins[(2, on.get("cook", 0))],
                         _food_pose(on.get("flat", 0.0), on.get("bun", 0)), _food_hide(on["shape"], on.get("peel", 0), on.get("bun", 0), on.get("flat", 0) > PATTY_FLAT and on.get("peel", 0) >= 3),
                         offset=(0, y, 0))
            pics.append(_label(sc.draw(), name + ("" if yaw < 0 else " (back)")))
    # the sign
    pack = Pack(folder / "_bp", folder / "_rp")
    closed, opened, pictures = sign_block(pack)
    for open_ in (False, True):
        for yaw in (-20, 160):
            sc = Scene(yaw=yaw, pitch=12, zoom=11, size=(300, 300), centre=(0.5, 0.75))
            sc.boxes(opened if open_ else closed, pictures[open_], res=SIGN_RES)
            pics.append(_label(sc.draw(), ("open" if open_ else "closed") + (" back" if yaw > 90 else "")))
    import shutil
    shutil.rmtree(folder / "_bp", ignore_errors=True)
    shutil.rmtree(folder / "_rp", ignore_errors=True)
    sheet = _sheet(pics, 4)
    sheet.save(folder / "blocks.png")
    return folder / "blocks.png"


def _customer_hide(look, food=0, pose="stand"):
    hide = {w for w in WEAR if w not in look["wear"]}
    if "cap" not in look["wear"]:
        hide.add("propeller")
    if not (look.get("kid") and pose in SEATED):
        hide.add("booster")
    if food == 0:
        hide.add("dish")
    for name, k in FOODS.items():
        if k and k != food:
            hide.add("dish_" + name)
            hide.add("bite_" + name)
        if k and pose != "eat":
            hide.add("bite_" + name)
    return hide


def customer_pose(look, pose, t):
    specs = customer_anims()
    size = KID_SIZE if look.get("kid") else 1.0
    vals = {"v.size": size, f"{SIT_DROP} * v.size + v.lift": SIT_DROP * size + (BOOSTER if look.get("kid") else 0),
            "q.life_time * 540": t * 540}
    use = [specs["grow"], specs["propeller"]] + [specs[n] for n in STATE_ANIMS[POSES_NAME[pose] if isinstance(pose, int) else pose]]
    return _pose_at(use, t, vals)


POSES_NAME = {v: k for k, v in POSES.items()}
STAIR = [{"origin": (-8, -8, -8), "size": (16, 8, 16), "uv": [0, 0]}, {"origin": (-8, 0, 0), "size": (16, 8, 8), "uv": [0, 0]}]
TABLE = [{"origin": (-8, -8, -24), "size": (16, 16, 16), "uv": [0, 0]}]


def preview_customers(folder):
    bones, _, skins = customer_model()
    out = []
    stand = []
    for i, (lk, skin) in enumerate(zip(LOOKS, skins)):
        sc = Scene(yaw=-28, pitch=10, zoom=6.5, size=(240, 300), centre=(0.5, 0.88))
        sc.model(bones, skin, customer_pose(lk, "stand", 0.0), _customer_hide(lk))
        stand.append(_label(sc.draw(), f"{i} {lk['key']}"))
        sc = Scene(yaw=150, pitch=10, zoom=6.5, size=(240, 300), centre=(0.5, 0.88))
        sc.model(bones, skin, customer_pose(lk, "walk", 0.2), _customer_hide(lk))
        stand.append(_label(sc.draw(), f"{lk['key']} walk (back)"))
    _sheet(stand, 6).save(folder / "customers_standing.png")
    out.append(folder / "customers_standing.png")
    stone = Image.new("RGBA", (64, 64), (150, 150, 156, 255))
    oak = Image.new("RGBA", (64, 64), (170, 128, 80, 255))
    for i, (lk, skin) in enumerate(zip(LOOKS, skins)):
        pics = []
        for pose, t in (("sit", 0.5), ("sit", 3.15), ("eat", 0.2), ("eat", 1.0), ("happy", 0.3), ("happy", 1.9),
                        ("sad", 0.5), ("sad", 1.5)):
            for food in ((1, 2, 3) if pose == "eat" else (FOODS["fish"],) if pose == "sit" else (0,)):
                if pose == "eat" and t < 0.5 and food != 1:
                    continue
                sc = Scene(yaw=-35, pitch=14, zoom=6.5, size=(240, 260), centre=(0.5, 0.7))
                sc.boxes(STAIR, stone, offset=(0, 0, 0))
                sc.boxes(TABLE, oak)
                sc.model(bones, skin, customer_pose(lk, pose, t), _customer_hide(lk, food, pose))
                pics.append(_label(sc.draw(), f"{lk['key']} {pose} t={t} food={food}"))
        _sheet(pics, 5).save(folder / f"customer_{i}_{lk['key']}.png")
        out.append(folder / f"customer_{i}_{lk['key']}.png")
    # side view of one sitter to check the seat and table heights
    sc = Scene(yaw=-90, pitch=0, zoom=8, size=(320, 320), centre=(0.5, 0.65))
    sc.boxes(STAIR, stone)
    sc.boxes(TABLE, oak)
    lk = LOOKS[0]
    sc.model(bones, skins[0], customer_pose(lk, "eat", 1.0), _customer_hide(lk, 2, "eat"))
    _label(sc.draw(), "side: eat").save(folder / "customer_side.png")
    out.append(folder / "customer_side.png")
    return out


def preview_icons(folder):
    pics = []
    for ident, name, draw in TOOL_ITEMS:
        pics.append((name, draw()))
    for ident, name, draw, food in FOOD_ITEMS:
        pics.append((name, draw()))
    cell = 16 * 8
    sheet = Image.new("RGBA", (cell * 5, (cell + 16) * 2), (200, 200, 200, 255))
    d = ImageDraw.Draw(sheet)
    for i, (name, img) in enumerate(pics):
        x, y = (i % 5) * cell, (i // 5) * (cell + 16)
        bg = Image.new("RGBA", (cell, cell), (139, 139, 139, 255))
        bg.alpha_composite(img.resize((cell, cell), Image.NEAREST))
        sheet.paste(bg, (x, y))
        d.text((x + 3, y + cell + 2), name, fill=(0, 0, 0, 255))
    small = Image.new("RGBA", (16 * 10 + 9 * 4, 16), (139, 139, 139, 255))
    for i, (_, img) in enumerate(pics):
        small.alpha_composite(img, (i * 20, 0))
    sheet.save(folder / "icons.png")
    small.resize((small.width * 3, 48), Image.NEAREST).save(folder / "icons_small.png")
    return folder / "icons.png"


def preview(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    return [preview_blocks(folder), preview_food(folder), preview_icons(folder)] + preview_customers(folder)
