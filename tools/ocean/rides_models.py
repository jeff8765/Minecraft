"""The rides' looks: the carousel's seahorses, the Rocking Whale, the invisible seat a slide rider sits on, the Jelly
Trampoline's pad, the carousel's pole and the colours of the slides' pieces. What they DO is in scripts/rides.js;
rides_gen.py writes their game files; tools/preview_ocean_rides.py draws them.

Model space: 16 pixels = 1 block, y up, the front toward -z (the game turns a mob to face the way it looks).
A model is {"bones": [{"name", "parent", "pivot", "cubes": [{"origin", "size", "paint"}]}], "anims": {...}};
painters are paint(face, x, y, w, h) -> (r, g, b, a) as in blocks.py. Bold, simple shapes: they are for a child.
"""
import colorsys
import math

from .common import hexc, shade, mix

SEAHORSE_COLOURS = [   # body, belly, fin: one carousel seahorse each
    ("ff6fb5", "ffd1e8", "c23d86"),     # pink
    ("ffc93c", "fff1b8", "e07b12"),     # sunny yellow
    ("3fd0d4", "c8f6f2", "1f7f9a"),     # aqua
    ("8ee05a", "e2fbc8", "3f9a2a"),     # lime
]
GOLD, WHITE, RED, BLACK = hexc("f2c230"), hexc("fbfbf4"), hexc("e8463c"), hexc("1d1d24")


def flat(c):
    return lambda face, x, y, w, h: c


def edged(c, edge=-28):
    def paint(face, x, y, w, h):
        return shade(c, edge) if (x in (0, w - 1) or y in (0, h - 1)) and min(w, h) > 2 else c
    return paint


def candy(a, b, every=3):
    """Diagonal stripes (a pole like a stick of rock)."""
    def paint(face, x, y, w, h):
        return a if ((x + y) // every) % 2 == 0 else b
    return paint


def rings(body, belly, every=2):
    """A seahorse's ringed body: light bands down its front, darker ridges on its sides."""
    def paint(face, x, y, w, h):
        if face == "front":
            return belly if y % every else shade(belly, -26)
        if face in ("top", "bottom"):
            return shade(body, 14)
        return body if y % every else shade(body, -22)
    return paint


def eye(face, x, y, w, h):
    if face in ("side_a", "side_b"):
        return WHITE if (x, y) == (0, 0) else BLACK
    return BLACK


def saddle(face, x, y, w, h):
    if face == "top":
        return GOLD if x in (0, w - 1) or y in (0, h - 1) else RED
    return GOLD if y == 0 else shade(RED, -20)


def cube(origin, size, paint):
    return {"origin": tuple(float(v) for v in origin), "size": tuple(float(v) for v in size), "paint": paint}


# ---------------------------------------------------------------- a carousel seahorse (ocean:seahorse_ride)
# Its origin is where it stands (the script bobs it up and down); the gold pole goes through its chest from under the
# floor (0.75 down) up into the canopy (3.75 up), so it looks fixed to both while it bobs. The rider sits on the saddle.
def seahorse(colours):
    body, belly, fin = (hexc(c) for c in colours)
    return {"bones": [
        {"name": "root", "parent": None, "pivot": [0, 0, 0], "cubes": [
            cube((-1, -12, -5.5), (2, 72, 2), candy(GOLD, WHITE))]},
        {"name": "body", "parent": "root", "pivot": [0, 8, 0], "cubes": [
            cube((-3.5, 4, -3), (7, 9, 7), rings(body, belly)),
            cube((-3, 11, -6), (6, 7, 4), rings(body, belly)),
            cube((-4, 13, -2), (8, 2, 6), saddle),
            cube((-0.5, 4, 4), (1, 8, 3), edged(hexc(colours[2]))),
            cube((-4.5, 8, 0), (1, 3, 2), flat(fin)), cube((3.5, 8, 0), (1, 3, 2), flat(fin))]},
        {"name": "head", "parent": "body", "pivot": [0, 17, -4], "cubes": [
            cube((-3, 17, -8), (6, 6, 6), rings(body, belly)),
            cube((-1.5, 18.5, -13), (3, 2.5, 5), edged(body)),
            cube((-2, 18, -14), (4, 3.5, 1.5), edged(shade(body, -10))),
            cube((-0.5, 23, -6), (1, 3, 5), edged(fin)),
            cube((-3.4, 20, -7.5), (0.6, 2, 2), eye), cube((2.8, 20, -7.5), (0.6, 2, 2), eye)]},
        {"name": "tail", "parent": "body", "pivot": [0, 4, 0], "cubes": [
            cube((-2.5, 0, -1), (5, 4, 5), rings(body, belly)),
            cube((-2, -3, 1), (4, 3, 4), rings(body, belly)),
            cube((-1.5, -5, -1), (3, 2, 4), edged(body)),
            cube((-1, -4, -3), (2, 2, 2), edged(fin))]},
    ], "anims": {
        # a happy little nod and a curling tail (always on: it is a toy that looks alive)
        "alive": {"loop": True, "bones": {
            "head": {"rotation": ["math.sin(q.life_time * 150) * 6", 0, 0]},
            "tail": {"rotation": ["math.sin(q.life_time * 150 + 60) * 8", 0, 0]}}},
    }}


SEAHORSE_SEAT = [0.0, 0.75, 0.0]        # where a player sits: a little under the saddle's top (0.94 up), as a pig's
                                         # seat is under its back (measured: a rider's feet are 0.4 below this; UNSEEN)
SEAHORSE_KID = 0.94                      # a kid visitor (teleported along) sits this far above the seahorse's origin


# ---------------------------------------------------------------- the Rocking Whale (ocean:rocking_whale)
# Everything hangs on the bone "pitch" (pivot on the floor between the rockers): the game tips it by the mob's own
# up/down turn, which the script rocks to and fro (like the boss models with a "pitch" bone).
WHALE_BLUE, WHALE_BELLY, WOOD = hexc("3d8fe0"), hexc("e8f2fb"), hexc("b07a44")


def whale_body(face, x, y, w, h):
    if face == "front":
        # a big smile and rosy cheeks on the front
        smile = y == h - 4 and 2 < x < w - 3 or (y == h - 5 and x in (2, w - 3))
        if smile:
            return BLACK
        if y == h - 5 and x in (1, w - 2):
            return hexc("ff8fb0")
        return WHALE_BLUE if y < h - 3 else WHALE_BELLY
    if face == "bottom":
        return WHALE_BELLY
    if face in ("side_a", "side_b"):
        if y >= h - 3:
            return WHALE_BELLY
        if y == h - 4 and x % 3 == 0:
            return shade(WHALE_BLUE, -25)
    if face == "top" and (x * 3 + y * 5) % 17 == 0:
        return shade(WHALE_BLUE, 25)
    return WHALE_BLUE


def wood(face, x, y, w, h):
    return shade(WOOD, -18) if (x + 2 * y) % 5 == 0 else WOOD


def whale():
    runners = []
    for i in range(-5, 5):
        z = i * 2.0
        lift = 0.18 * (i + 0.5) ** 2
        for x in (-5.5, 3.5):
            runners.append(cube((x, lift, z), (2, 2, 2.2), wood))
    return {"bones": [
        {"name": "root", "parent": None, "pivot": [0, 0, 0], "cubes": []},
        {"name": "pitch", "parent": "root", "pivot": [0, 0, 0], "cubes": runners + [
            cube((-5.5, 2, -5), (11, 1.5, 2), wood), cube((-5.5, 2, 4), (11, 1.5, 2), wood),
            cube((-7, 3.5, -10), (14, 11, 20), whale_body),
            cube((-6, 4.5, -12), (12, 9, 2), whale_body),
            cube((-6, 14.5, -8), (12, 1.5, 15), edged(shade(WHALE_BLUE, 10))),
            cube((-4.5, 16, -4), (9, 1.5, 7), saddle),
            cube((-9, 6, -4), (2, 2, 5), edged(shade(WHALE_BLUE, -15))),
            cube((7, 6, -4), (2, 2, 5), edged(shade(WHALE_BLUE, -15))),
            cube((-7.1, 10, -9), (0.6, 2, 2), eye), cube((6.5, 10, -9), (0.6, 2, 2), eye),
            cube((-3, 7, 10), (6, 5, 5), whale_body)]},
        {"name": "fluke", "parent": "pitch", "pivot": [0, 10, 14], "cubes": [
            cube((-8, 11, 14), (16, 2, 4), edged(shade(WHALE_BLUE, -12)))]},
        {"name": "spout", "parent": "pitch", "pivot": [0, 16, -7], "cubes": [
            cube((-1, 16, -8), (2, 3, 2), flat(hexc("9fd8ff"))),
            cube((-2.5, 19, -9.5), (5, 1, 5), edged(hexc("c9ecff"), 12))]},
    ], "anims": {
        "rock": {"loop": True, "bones": {"pitch": {"rotation": ["q.target_x_rotation", 0, 0]}}},
        "alive": {"loop": True, "bones": {
            "fluke": {"rotation": ["math.sin(q.life_time * 120) * 10", 0, 0]},
            "spout": {"scale": [1, "1 + math.sin(q.life_time * 240) * 0.15", 1]}}},
    }}


WHALE_SEAT = [0.0, 0.9, 0.0]            # a player's seat: a little under the saddle's top (1.09 up; UNSEEN in the game)
WHALE_KID = 1.09                         # a kid visitor sits this far above the whale's origin


# ---------------------------------------------------------------- the invisible seat (ocean:ride_seat)
SEAT_SEAT = [0.0, -0.2, 0.0]            # a slide rider's seat: the seat mob is ON the chute, their hips on it (UNSEEN)


def seat():
    return {"bones": [{"name": "root", "parent": None, "pivot": [0, 0, 0], "cubes": []}], "anims": {}}


# ---------------------------------------------------------------- blocks
PAD_PINK, PAD_SPOT = hexc("ff7ad1"), hexc("fff0fa")
PAD_HIGH = 5                             # the Jelly Trampoline's pad: this many pixels high


def jelly(face, x, y, w, h):
    if face == "top":
        spot = ((x - 3) % 6 in (0, 1)) and ((y - 3) % 6 in (0, 1)) and ((x // 6 + y // 6) % 2 == 0)
        return PAD_SPOT if spot else (shade(PAD_PINK, 18) if (x + y) % 7 == 0 else PAD_PINK)
    if face == "bottom":
        return shade(PAD_PINK, -50)
    # the sides: a wavy jelly edge with little tentacle stripes
    return shade(PAD_PINK, -35) if x % 4 == 1 else shade(PAD_PINK, -12)


def pad_boxes():
    return [{"origin": (-8, 0, -8), "size": (16, PAD_HIGH - 1, 16), "paint": jelly},
            {"origin": (-6, PAD_HIGH - 1, -6), "size": (12, 1, 12), "paint": lambda f, x, y, w, h: shade(PAD_PINK, 28) if f == "top" else PAD_PINK}]


def pole_boxes():
    return [{"origin": (-2.5, 0, -2.5), "size": (5, 16, 5), "paint": candy(RED, WHITE, 3)},
            {"origin": (-3, 0, -3), "size": (6, 1, 6), "paint": flat(GOLD)},
            {"origin": (-3, 15, -3), "size": (6, 1, 6), "paint": flat(GOLD)}]


# ---- the slides' pieces: the smooth slide sunny yellow with red rails; the Giant Slide a rainbow along its length
LITTLE = {"floor": hexc("ffd23f"), "rail": RED, "side": hexc("ff8a2a")}


def piece_paint(slide, kind, s, length):
    """A painter for one box of a slide piece (kind "floor" or "rail", s: how far along the slide it is)."""
    # (the chute's floor is one colour on every face: its 1-pixel steps then read as one smooth surface, not stairs)
    if slide == "little":
        top = LITTLE[kind]
        side = shade(LITTLE["floor"], -10) if kind == "floor" else shade(RED, -25)
    else:
        r, g, b = colorsys.hsv_to_rgb((s / length) * 0.83, 0.75, 1.0)
        rainbow = (int(r * 255), int(g * 255), int(b * 255), 255)
        top = rainbow if kind == "floor" else WHITE
        side = shade(rainbow, -10) if kind == "floor" else shade(rainbow, -22)

    def paint(face, x, y, w, h):
        if face == "top":
            return top
        if face == "bottom":
            return shade(side, -30)
        if slide == "giant" and kind == "rail" and y == 0 and h > 2:
            return mix(WHITE, side, 0.3)        # a white stripe along the top of the rail's outside
        return side
    return paint


# ---------------------------------------------------------------- model files
def geometry(identifier, model, texture_width=None, bounds=(4, 5, 1.5)):
    """-> (geometry json, texture image). Lays the boxes out on one skin and paints them."""
    from . import blocks
    cubes = [c for b in model["bones"] for c in b["cubes"]]
    if cubes:
        image, width, height = blocks.texture(cubes, width=texture_width)
    else:
        from PIL import Image
        image, width, height = Image.new("RGBA", (16, 16), (0, 0, 0, 0)), 16, 16
    bones = []
    for b in model["bones"]:
        jb = {"name": b["name"], "pivot": [float(v) for v in b["pivot"]]}
        if b["parent"]:
            jb["parent"] = b["parent"]
        if b["cubes"]:
            jb["cubes"] = [{"origin": list(c["origin"]), "size": list(c["size"]), "uv": c["uv"]} for c in b["cubes"]]
        bones.append(jb)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": width, "texture_height": height,
                        "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1],
                        "visible_bounds_offset": [0, bounds[2], 0]},
        "bones": bones}]}
    return geo, image


def anim_json(model):
    return {name: {"loop": a["loop"], "bones": a["bones"]} for name, a in model["anims"].items()}


def preview_angle(expr, t, pitch=0.0):
    """Work out the few Molang lines used here for a picture (t seconds, the mob's pitch)."""
    if isinstance(expr, (int, float)):
        return float(expr)
    e = expr.replace("q.target_x_rotation", str(pitch)).replace("q.life_time", str(t)).replace("math.sin", "_sin")
    return float(eval(e, {"_sin": lambda d: math.sin(math.radians(d))}))
