"""Shapes, models and pictures for the module `winter_town` (tools/park/things/winter_town.py): Mittens the yeti, the
penguins who run the town, the runaway snowball, the snowman who isn't, the counters, the treats, the snow.

    MOBS        every mob here: name, bones and boxes, looks, animations, what its numbers (properties) mean
    *_boxes     block models (see tools/park/blocks.py)
    particles   snowfall, breath, puffs...
    icon(key)   the kits' pictures;  treat_icon(id) the treats'

A model: bones {name: (parent, pivot[, rest rotation])} and boxes {bone, origin, size, paint}, in pixels (16 a block, the front
toward -z). Its animations are Python functions of the time, so a picture (tools/preview_park_winter_town.py) and the game use
the same numbers. A bone that is hidden does not hide the bones hanging from it: SHOW names every one.
"""
import colorsys
import math

from ocean import restaurant_models as rm

from . import blocks
from .common import grid, hexc, mix, outline, shade
from .more_models import _board, _edge, _flat, speck

MITTENS, SCOOPS, PENGUIN, SNOWMAN = "park:mittens", "park:cone_yeti", "park:town_penguin", "park:snowman_robber"
BALL, LIGHTS, AURORA = "park:runaway_snowball", "park:pine_lights", "park:aurora"
DESK_ID, PILE_ID, SEAT_ID, FIRE_ID = "park:lodge_desk", "park:snowball_pile", "park:log_seat", "park:pretend_fire"
COCOA_BAR, CONE_BAR, PANCAKE_BAR = "park:cocoa_counter", "park:snow_cone_counter", "park:pancake_counter"
CANNON_ID, POST_ID, MUG_ID = "park:snow_cannon", "park:penguin_signpost", "park:cocoa_mugs"
COCOA = ["park:cocoa_marshmallow", "park:cocoa_rainbow", "park:cocoa_snowman"]
CONES = ["park:snow_cone_red", "park:snow_cone_yellow", "park:snow_cone_blue"]
PANCAKES = "park:pancakes"
P_SNOW, P_BREATH, P_SHINE, P_PUFF, P_ZZZ, P_FLAKE, P_DRIFT, P_GLOW, P_STEAM, P_EMBER = (
    "park:town_snowfall", "park:town_breath", "park:town_shine", "park:town_puff", "park:town_zzz", "park:town_flake",
    "park:town_drift", "park:town_glow", "park:town_steam", "park:town_ember")
SIDES = ("front", "back", "side_a", "side_b")


# ================================================================ painters
def fur(light="fbfdff", low="cadcee", salt=0, tips=3):
    """Long soft fur: locks hanging down, a little bluer at the bottom, with a ragged edge."""
    light, low = hexc(light), hexc(low)

    def paint(face, x, y, w, h):
        k = salt + (0 if face == "front" else 17 if face == "back" else 31 if face == "side_a" else 47)
        if face in ("top", "bottom"):
            return shade(light if face == "top" else low, [0, -6, -12, 3][int(speck(x // 2, 0, y // 2, k) * 4)])
        lock = speck(x // 2, 0, 3, k)
        if tips and y >= h - int([1, tips, tips - 1, 0][int(lock * 4)]):
            return (0, 0, 0, 0)
        t = 0.75 * (y / max(1, h - 1)) ** 1.6 + (0.22 if speck(x, (y + int(lock * 5)) // 4, 5, k) > 0.7 else 0)
        c = mix(light, low, min(1, t))
        return shade(c, -9) if (x + int(lock * 9)) % 4 == 0 and y > 1 else c
    return paint


def snowy(salt=0, base="f6fbff"):
    base = hexc(base)

    def paint(face, x, y, w, h):
        n = speck(x // 2, y // 2, w + 3 * h, salt)
        c = shade(base, -10 if n < 0.18 else 4 if n > 0.8 else 0)
        return shade(c, -8) if face in SIDES and y >= h - 1 else c
    return paint


def knit(c, rib="ffffff", band=None):
    c, rib = hexc(c), hexc(rib)

    def paint(face, x, y, w, h):
        if band and face in SIDES and band[0] <= y < band[1]:
            return rib if (x + y) % 2 == 0 else c
        return shade(c, [0, -14][(x + (y // 2)) % 2]) if face in SIDES else shade(c, 6)
    return paint


def picture(rows, pal, rest):
    """A front painted from rows (the box's front must be as big), the other faces `rest`."""
    pal = {k: hexc(v) if isinstance(v, str) else v for k, v in pal.items()}
    rest = hexc(rest) if isinstance(rest, str) else rest

    def paint(face, x, y, w, h):
        if face == "front" and y < len(rows) and x < len(rows[y]):
            return pal.get(rows[y][x], rest)
        return rest
    return paint


def wood(c="8a6238"):
    c = hexc(c)
    return lambda face, x, y, w, h: shade(c, [0, -10, 6, -18][(x * 3 + (y // 3) * 5) % 4])


def box(bone, origin, size, paint):
    return {"bone": bone, "origin": origin, "size": size, "paint": paint}


# ================================================================ the yetis (Mittens; Scoops is his little cousin, half as big)
YETI_LOOKS = [
    {"fur": ("fbfdff", "c6daee"), "skin": "bfe3f7", "nose": "3f8ff0", "toe": "8fc4ec", "mitten": "e5383b"},
    {"fur": ("e9fff6", "a9dcc8"), "skin": "d8f3ff", "nose": "9a6ae0", "toe": "b79ae8", "mitten": "ffd23f"}]
FACE = ["SSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSS",
        "SSSSSSSSSSSSSSSSS",
        "PPPSSSSSSSSSSSPPP",
        "PpPPSSSSSSSSSPPpP",
        "SPPSMSSSSSSSMSPPS",
        "SSSSMMWWMWWMMSSSS",
        "SSSSMMMMMMMMMSSSS",
        "SSSSSMMRRRMMSSSSS"]
EYE = ["NNNNN", "NWWNN", "NWWNN", "NNNNN", "NNNbN", "NbbbN"]
SLEEPY = ["SSSSS", "SSSSS", "SNNNS", "NNSNN", "NSSSN", "SSSSS"]


def yeti_model(look=0):
    k = YETI_LOOKS[look]
    F = lambda salt, tips=3: fur(*k["fur"], salt=salt, tips=tips)
    skin, nose, toe = k["skin"], hexc(k["nose"]), hexc(k["toe"])
    bones = {
        "base": (None, (0, 0, 0)), "mound": ("base", (0, 0, 2)), "peek_nose": ("base", (0, 11, -12)), "peek_mitten": ("base", (13, 12, -4)),
        "root": ("base", (0, 0, 0)), "body": ("root", (0, 8, 0)), "head": ("body", (0, 38, 0)), "cap": ("head", (0, 57, 0)),
        "tuft_a": ("head", (0, 58, -1), (0, 0, -34)), "tuft_b": ("head", (0, 58, -1), (10, 0, 4)), "tuft_c": ("head", (0, 58, -1), (0, 0, 40)),
        "eye_r": ("head", (-5, 49, -12)), "eye_l": ("head", (5, 49, -12)), "shut_r": ("head", (-5, 49, -12)), "shut_l": ("head", (5, 49, -12)),
        "arm_p": ("body", (-14, 35, 0)), "arm_m": ("body", (14, 35, 0)), "mitten": ("arm_m", (18, 13, 0)),
        "leg_r": ("root", (-8, 10, 0)), "leg_l": ("root", (8, 10, 0)),
        "paper_hat": ("head", (0, 57, 0)), "scoop": ("arm_p", (-18, 10, 0))}
    shine = lambda c: lambda f, x, y, w, h: hexc("ffffff") if f in ("front", "top") and (x, y) in ((1, 1), (2, 1)) else shade(c, -20 if f in SIDES and y >= h - 1 else 0)
    out = [
        # ---- the snow hill he sleeps in, and what looks out of it
        box("mound", (-21, 0, -15), (42, 9, 35), snowy(1)), box("mound", (-18, 9, -12), (36, 7, 29), snowy(2)),
        box("mound", (-13, 16, -7), (26, 5, 21), snowy(3)), box("mound", (-7, 21, -2), (13, 3, 12), snowy(4)),
        box("peek_nose", (-4.5, 10, -17), (9, 7, 7), shine(nose)),
        box("peek_mitten", (8, 14, -8), (10, 11, 6), knit(k["mitten"])), box("peek_mitten", (5, 15, -7), (3, 6, 4), knit(k["mitten"])),
        box("peek_mitten", (7.5, 11, -8.5), (11, 4, 7), knit("ffffff", "f0b8b8", (0, 9))),
        # ---- the body: rows of long fur, each hanging over the one below
        box("body", (-16, 5, -12), (32, 15, 24), F(1)), box("body", (-15, 15, -11.5), (30, 15, 23), F(2)),
        box("body", (-13.5, 26, -10.5), (27, 13, 21), F(3)), box("body", (-8, 12, -13), (16, 19, 3), F(4)),
        box("body", (-5, 7, 11), (10, 9, 6), F(5)),
        # ---- the head
        box("head", (-12, 38, -10), (24, 19, 20), F(6, 2)), box("head", (-13.5, 40, -7), (27, 11, 14), F(7)),
        box("head", (-8.5, 41, -11.4), (17, 12, 2), picture(FACE, {"S": skin, "P": "f7b4c8", "p": "f99ab4", "M": "3a4c80", "W": "ffffff", "R": "f4849a"}, skin)),
        box("head", (-3, 44.4, -15), (6, 4.6, 5), shine(nose)),
        box("head", (-10, 53, -12.6), (20, 5, 4), F(8, 2)), box("head", (-7, 57, -8), (14, 2, 14), F(9, 0)),
        *(box(f"tuft_{k}", (-2, 57, -3), (4, h, 4), F(40 + i, 0)) for i, (k, h) in enumerate((("a", 7), ("b", 9), ("c", 6)))),
        box("head", (-15.5, 51, -3), (5, 6, 5), F(11, 0)), box("head", (10.5, 51, -3), (5, 6, 5), F(12, 0)),
        box("head", (-14.5, 52, -3.6), (3, 4, 1), _flat(skin)), box("head", (11.5, 52, -3.6), (3, 4, 1), _flat(skin)),
        box("cap", (-7, 58.5, -9), (15, 3, 15), snowy(5)), box("cap", (-4, 61, -5), (9, 2.5, 9), snowy(6)),
        box("mitten", (13, 6, -6.5), (11, 9, 12), knit(k["mitten"])), box("mitten", (13, 8, -10), (4, 7, 4), knit(k["mitten"])),
        box("mitten", (12.5, 14, -7), (12, 4, 13), knit("ffffff", "f0b8b8", (0, 9))),
        # ---- arms and legs
        box("arm_p", (-23, 24, -5.5), (10, 13, 11), F(13)), box("arm_p", (-22.5, 12, -5), (9, 15, 10), F(14)),
        box("arm_p", (-23, 7, -6), (10, 7, 11), _pawed(skin, toe)),
        box("arm_m", (13, 24, -5.5), (10, 13, 11), F(15)), box("arm_m", (13.5, 14, -5), (9, 13, 10), F(16)),
        box("leg_r", (-15, 2, -8), (13, 10, 15), F(17)), box("leg_r", (-15.5, 0, -12), (14, 4, 19), F(18, 0)),
        box("leg_l", (2, 2, -8), (13, 10, 15), F(19)), box("leg_l", (1.5, 0, -12), (14, 4, 19), F(20, 0)),
        # ---- Scoops' paper hat and his scoop
        box("paper_hat", (-9, 57, -8), (18, 5, 14), _band("ffffff", "ff6fa5")), box("paper_hat", (-6, 62, -6), (12, 3, 10), _flat("ffffff")),
        box("scoop", (-19.5, 4, -16), (3, 3, 12), _flat("9aa4ab")), box("scoop", (-21.5, 2, -23), (7, 6, 7), snowy(8, "ff9ac0")),
    ]
    out += [box(f"leg_{s}", (x, 0.5, -13.5), (3, 3, 2), _flat(toe)) for s, xs in (("r", (-14, -10, -6)), ("l", (3, 7, 11))) for x in xs]
    for s, x in (("r", -8), ("l", 3)):
        out.append(box(f"eye_{s}", (x, 47.3, -12.4), (5, 6, 2), picture(EYE, {"N": "1a2240", "W": "ffffff", "b": "4a78d8"}, "1a2240")))
        out.append(box(f"shut_{s}", (x, 47.3, -12.2), (5, 6, 2), picture(SLEEPY, {"N": "3a4c80", "S": skin}, skin)))
    return bones, out


def _pawed(skin, toe):
    skin = hexc(skin)
    return lambda f, x, y, w, h: toe if f == "bottom" or f == "front" and y >= h - 2 and x % 4 != 3 else skin


def _band(a, b):
    a, b = hexc(a), hexc(b)
    return lambda f, x, y, w, h: b if f in SIDES and y in (h - 2, h - 1) else a


S = lambda t, per, ph=0.0: math.sin(2 * math.pi * (t / per + ph))
_up = lambda t, a, b, c, d: 0 if t <= a or t >= d else (t - a) / (b - a) if t < b else 1 if t <= c else (d - t) / (d - c)
SIT = -8
YETI_ANIMS = {
    # 0: the hill goes up and down; the nose twitches, the mitten too
    "sleep": {"length": 4.0, "step": 0.1, "bones": {
        "mound": {"scale": lambda t: (1 + .02 * S(t, 4), 1 + .09 * S(t, 4), 1 + .02 * S(t, 4))},
        "peek_nose": {"position": lambda t: (0, 1.1 * S(t, 4), -.5 * S(t, 4)), "scale": lambda t: (1 + .05 * S(t, 4),) * 3},
        "peek_mitten": {"position": lambda t: (0, 1.1 * S(t, 4), 0), "rotation": lambda t: (0, 0, -8 + 14 * _up(t, 2.4, 2.6, 2.7, 3.2) - 4 * S(t, 4))}}},
    # 1: only his head looks out, one eye open; he looks round without moving the rest
    "peek": {"length": 6.0, "step": 0.1, "bones": {
        "root": {"position": (0, -25, 0)}, "mound": {"scale": lambda t: (1, 1 + .03 * S(t, 3), 1)},
        "head": {"rotation": lambda t: (2 * S(t, 3), 20 * S(t, 6), 7 + 2 * S(t, 3))}}},
    # 2: sitting up, waving the mitten
    "sit": {"length": 4.0, "step": 0.05, "bones": {
        "root": {"position": (0, SIT, 0)}, "body": {"rotation": lambda t: (-5 + 2 * S(t, 4), 0, 2 * S(t, 2))},
        "leg_r": {"rotation": lambda t: (-80, 14, 5 * S(t, 2)), "position": (-1, 4, -9)}, "leg_l": {"rotation": lambda t: (-80, -14, -5 * S(t, 2)), "position": (1, 4, -9)},
        "arm_p": {"rotation": (-28, 0, 14)}, "arm_m": {"rotation": lambda t: (-12, 0, -138 + 20 * S(t, .8))},
        "head": {"rotation": lambda t: (3 * S(t, 4), 0, -6 + 4 * S(t, 2))}}},
    # 3: the wiggle dance
    "dance": {"length": 3.2, "step": 0.05, "bones": {
        "root": {"position": lambda t: (3 * S(t, 1.6), 2.4 * abs(S(t, 1.6)), 0), "rotation": lambda t: (0, 14 * S(t, 3.2), 0)},
        "body": {"rotation": lambda t: (0, 0, 9 * S(t, 1.6))}, "head": {"rotation": lambda t: (0, 0, -13 * S(t, 1.6))},
        "arm_p": {"rotation": lambda t: (0, 0, 80 + 62 * S(t, 1.6))}, "arm_m": {"rotation": lambda t: (0, 0, -80 + 62 * S(t, 1.6))},
        "leg_r": {"rotation": lambda t: (0, 0, -9 * S(t, 1.6)), "position": lambda t: (0, 3 * max(0, S(t, 1.6)), 0)},
        "leg_l": {"rotation": lambda t: (0, 0, -9 * S(t, 1.6)), "position": lambda t: (0, 3 * max(0, -S(t, 1.6)), 0)}}},
    # 4 and 5: standing there, breathing, looking about
    "stand": {"length": 6.0, "step": 0.1, "bones": {
        "body": {"scale": lambda t: (1 + .012 * S(t, 3), 1 + .012 * S(t, 3), 1)}, "head": {"rotation": lambda t: (2 * S(t, 3), 16 * S(t, 6), 3 * S(t, 6, .2))},
        "arm_p": {"rotation": lambda t: (3 * S(t, 6), 0, 6 + 2 * S(t, 3))}, "arm_m": {"rotation": lambda t: (-3 * S(t, 6), 0, -6 - 2 * S(t, 3))}}},
    # ---- what he does on top of that (park:do)
    "bow": {"length": 2.4, "step": 0.05, "loop": False, "bones": {
        "body": {"rotation": lambda t: (40 * _up(t, 0, .7, 1.5, 2.3), 0, 0)}, "head": {"rotation": lambda t: (12 * _up(t, 0, .7, 1.5, 2.3), 0, 0)},
        "arm_m": {"rotation": lambda t: (-55 * _up(t, 0, .6, 1.6, 2.3), 0, 34 * _up(t, 0, .6, 1.6, 2.3))},
        "arm_p": {"rotation": lambda t: (28 * _up(t, 0, .6, 1.6, 2.3), 0, 22 * _up(t, 0, .6, 1.6, 2.3))}}},
    "walk": {"length": 1.6, "step": 0.05, "bones": {
        "leg_r": {"rotation": lambda t: (26 * S(t, 1.6), 0, 0)}, "leg_l": {"rotation": lambda t: (-26 * S(t, 1.6), 0, 0)},
        "arm_p": {"rotation": lambda t: (-22 * S(t, 1.6), 0, 0)}, "arm_m": {"rotation": lambda t: (14 * S(t, 1.6), 0, 0)},
        "body": {"rotation": lambda t: (0, 0, 3 * S(t, 1.6))}, "root": {"position": lambda t: (0, abs(S(t, 1.6)), 0)}}},
    # ah... ah... TCHOO!
    "sneeze": {"length": 2.2, "step": 0.05, "loop": False, "bones": {
        "head": {"rotation": lambda t: (-30 * _up(t, 0, 1.0, 1.15, 1.25) + 34 * _up(t, 1.15, 1.25, 1.5, 2.1) + (3 * S(t, .2) if .5 < t < 1.1 else 0), 0, 0)},
        "body": {"rotation": lambda t: (14 * _up(t, 1.15, 1.25, 1.5, 2.1) - 6 * _up(t, 0, 1.0, 1.15, 1.25), 0, 0)}}},
    "giggle": {"length": 0.4, "step": 0.05, "bones": {
        "body": {"position": lambda t: (0, .8 * abs(S(t, .4)), 0), "scale": lambda t: (1 + .03 * S(t, .4), 1 - .03 * S(t, .4), 1)},
        "head": {"rotation": lambda t: (-10, 0, 7 * S(t, .4))}}},
    # Scoops: digs into his snow pile, holds the cone out
    "scooping": {"length": 3.0, "step": 0.05, "bones": {
        "body": {"rotation": lambda t: (12 * _up(t, 0, .5, .9, 1.4), 26 * _up(t, 0, .5, .9, 1.4), 0)},
        "arm_p": {"rotation": lambda t: (-50 - 34 * _up(t, 1.3, 1.8, 2.5, 3.0) + 30 * _up(t, 0, .5, .9, 1.4) + 6 * S(t, .5), 0, 8)},
        "arm_m": {"rotation": lambda t: (-38, 0, 10)}, "head": {"rotation": lambda t: (4, 14 * _up(t, 0, .5, .9, 1.4), 5 * S(t, 1.5))}}},
}
_G = lambda n: f"q.property('park:{n}')"
_BLINK = "math.mod(q.life_time, 4.7) > 4.5"
YETI_SHOW = {   # when each bone shows (left out: always)
    "mound": f"{_G('stage')} < 2", "peek_nose": f"{_G('stage')} == 0", "peek_mitten": f"{_G('stage')} == 0",
    **{b: f"{_G('stage')} > 0" for b in ("body", "head", "tuft_a", "tuft_b", "tuft_c")}, "cap": f"{_G('stage')} == 1 || {_G('stage')} == 2",
    **{b: f"{_G('stage')} > 1" for b in ("arm_p", "arm_m", "mitten", "leg_r", "leg_l")},
    "eye_r": f"{_G('stage')} > 1 && !({_BLINK})", "shut_r": f"{_G('stage')} == 1 || ({_G('stage')} > 1 && {_BLINK})",
    "eye_l": f"{_G('stage')} > 0 && !({_BLINK})", "shut_l": f"{_G('stage')} > 0 && ({_BLINK})", "paper_hat": "false", "scoop": "false"}
SCOOPS_SHOW = {"mound": "false", "peek_nose": "false", "peek_mitten": "false", "cap": "false", **{f"tuft_{k}": "false" for k in "abc"}, "eye_r": f"!({_BLINK})", "eye_l": f"!({_BLINK})",
               "shut_r": _BLINK, "shut_l": _BLINK}


# ================================================================ the penguins who run the town
def penguin_model(look=0):
    """0 the signpost's, 1 Grandma, 2 the Lodge's clerk, 3 the cocoa cook"""
    black, white, orange = hexc(["2b3550", "5a6478", "2b3550", "3a2f4a"][look]), hexc("fbfbf4"), hexc("ff9a2a")
    body = lambda f, x, y, w, h: white if f == "front" and 2 <= x < w - 2 and y > 0 else black
    eyes = {(1, 4), (2, 4), (1, 5), (2, 5), (8, 4), (9, 4), (8, 5), (9, 5)}

    def head(f, x, y, w, h):
        if f != "front" or y < 2 or not 1 <= x < w - 1:
            return black
        if (x, y) in eyes:
            return hexc("ffffff") if (x, y) in ((1, 4), (8, 4)) else hexc("141826")
        return hexc("f7b4c8") if y in (7, 8) and x in (1, 2, 8, 9) else white
    cloth = hexc(["e8463c", "9a6ae0", "e8463c", "3fae4a"][look])
    apron = lambda f, x, y, w, h: hexc("ffffff") if (x + y) % 4 == 0 else cloth
    bones = {"root": (None, (0, 0, 0)), "body": ("root", (0, 2, 0)), "head": ("body", (0, 15, 0)), "wing_r": ("body", (-6, 14, 0)), "wing_l": ("body", (6, 14, 0)),
             "scarf": ("body", (0, 14, 0)), "apron": ("body", (0, 12, 0)), "captain": ("head", (0, 25, 0)), "granny": ("head", (0, 25, 0)),
             "bellhop": ("head", (0, 25, 0)), "cook": ("head", (0, 25, 0)), "pan": ("wing_l", (8, 5, 0)), "cake": ("root", (9, 8, -11))}
    gold, red = hexc("ffd23f"), hexc("d8363a")
    syrup = lambda f, x, y, w, h: hexc("8a4a1c") if f == "top" and (2 <= x < w - 2 and 2 <= y < h - 2) else hexc("e0a050") if f == "top" else hexc("c07c34")
    return bones, [
        box("body", (-6, 1, -5), (12, 14, 10), body), box("body", (-2, 1, 5), (4, 3, 3), _flat(black)),
        box("head", (-5.5, 15, -5), (11, 10, 10), head), box("head", (-1.5, 18, -8), (3, 2, 4), _flat(orange)),
        box("wing_r", (-7.5, 4, -2.5), (2, 10, 5), _flat(black)), box("wing_l", (5.5, 4, -2.5), (2, 10, 5), _flat(black)),
        box("root", (-5.5, 0, -7), (5, 1.5, 7), _flat(orange)), box("root", (.5, 0, -7), (5, 1.5, 7), _flat(orange)),
        box("scarf", (-6.5, 13.5, -5.5), (13, 2, 11), knit("e8463c", "ffffff")), box("scarf", (2, 7, -6), (3, 7, 1), knit("e8463c", "ffffff")),
        box("apron", (-5, 2.5, -5.6), (10, 9, 1), apron),
        box("captain", (-6, 24.5, -5.5), (12, 3, 11), _band("ffffff", "2b4a8a")), box("captain", (-6, 24, -8), (12, 1, 3), _flat("1a2240")),
        box("captain", (-1.5, 25, -6.2), (3, 3, 1), _flat(gold)),
        box("granny", (-6, 23, -4.5), (12, 3.5, 10.5), _puffy("e8ecf4")), box("granny", (-3, 26, -1), (6, 4, 6), _puffy("e8ecf4")),
        box("granny", (-5, 18.5, -5.7), (4, 4, .8), _ring("c99a1a")), box("granny", (1, 18.5, -5.7), (4, 4, .8), _ring("c99a1a")),
        box("granny", (-1, 20, -5.7), (2, 1, .8), _flat("c99a1a")),
        box("bellhop", (-4, 25, -4), (8, 5, 8), _band("d8363a", "ffd23f")), box("bellhop", (-1, 30, -1), (2, 1, 2), _flat(gold)),
        box("cook", (-5, 24.5, -5), (10, 3, 10), _flat("ffffff")), box("cook", (-6, 27.5, -6), (12, 5, 12), _puffy("ffffff")),
        box("pan", (7, 4.5, -7), (2, 1.5, 7), _flat("4a3424")), box("pan", (4, 4, -16), (9, 2, 9), _edge("3a3a44", 24)),
        box("cake", (4.5, 6.2, -15.5), (8, 1.6, 8), syrup),
    ]


def _puffy(c):
    c = hexc(c)
    return lambda f, x, y, w, h: shade(c, [0, -10, 5, -5][(x * 3 + y * 5 + (x * y) % 3) % 4])


def _ring(c):
    c = hexc(c)
    return lambda f, x, y, w, h: c if x in (0, w - 1) or y in (0, h - 1) else (0, 0, 0, 0)


def _toss(t):
    """The pancake: a wobble in the pan, up and up, down on her head, and back into the pan."""
    if t < 1:
        return (0, .4 * abs(S(t, .5)), 0)
    if t < 2.8:
        u = (t - 1) / 1.8
        return (-9 * u, 19 * u + 170 * u * (1 - u), 11 * u)
    if t < 4.4:
        return (-8.6, 19 + 1.2 * math.exp(-4 * (t - 2.8)) * abs(math.cos((t - 2.8) * 11)), 11)
    u = min(1, (t - 4.4) / .5)
    return (-8.6 * (1 - u), 19 * (1 - u) + 22 * u * (1 - u), 11 * (1 - u))


def _points(t, a):
    """Which way a flipper points: a new way every two seconds, with a swing in between."""
    i = int(t // 2)
    u = min(1, (t % 2) / .35)
    p, q = a[i - 1], a[i % len(a)]
    return tuple(p[k] + (q[k] - p[k]) * u for k in range(3))


PENGUIN_ANIMS = {
    "idle": {"length": 4.0, "step": 0.1, "bones": {
        "body": {"rotation": lambda t: (0, 0, 4 * S(t, 2))}, "head": {"rotation": lambda t: (3 * S(t, 4), 18 * S(t, 4), 0)},
        "wing_r": {"rotation": lambda t: (0, 0, 16 + 8 * S(t, 1))}, "wing_l": {"rotation": lambda t: (0, 0, -16 - 8 * S(t, 1))}}},
    # the signpost's: one flipper left, one up, the beak right... no, wait
    "point": {"length": 6.0, "step": 0.05, "bones": {
        "wing_r": {"rotation": lambda t: _points(t, [(0, 0, 95), (-95, 0, 10), (0, 0, 155)])},
        "wing_l": {"rotation": lambda t: _points(t, [(0, 0, -150), (0, 0, -95), (-95, 0, -10)])},
        "head": {"rotation": lambda t: tuple(a + b for a, b in zip(_points(t, [(0, -50, 0), (-20, 0, 12), (0, 50, 0)]), (0, 10 * S(t, .3) if t % 2 > 1.5 else 0, 0)))},
        "body": {"rotation": lambda t: (0, 0, 4 * S(t, 2))}}},
    "flip": {"length": 5.0, "step": 0.05, "bones": {
        "body": {"rotation": lambda t: (0, 0, 2 * S(t, 2.5)), "position": lambda t: (0, -1.6 * _up(t, 2.8, 2.9, 2.95, 3.2), 0)},
        "wing_l": {"rotation": lambda t: (-10 - 40 * _up(t, .8, 1.0, 1.05, 1.5) + 4 * S(t, .5) * (t < .8), 0, -4)},
        "wing_r": {"rotation": lambda t: (0, 0, 14 + 60 * _up(t, 2.8, 3.0, 3.6, 4.0))},
        "head": {"rotation": lambda t: (-38 * _up(t, 1.1, 1.4, 2.4, 2.75) + 5 * S(t, .4) * (2.9 < t < 4.3), 0, 0)},
        "cake": {"position": _toss, "rotation": lambda t: (720 * max(0, min(1, (t - 1) / 1.8)), 0, 0)}}},
}
_L = "q.property('park:look')"
PENGUIN_SHOW = {"scarf": f"{_L} == 0 || {_L} == 2", "captain": f"{_L} == 0", "granny": f"{_L} == 1", "pan": f"{_L} == 1", "cake": f"{_L} == 1",
                "apron": f"{_L} == 1 || {_L} == 3", "bellhop": f"{_L} == 2", "cook": f"{_L} == 3"}


# ================================================================ the Snowman Who Isn't
def snowman_model(look=0):
    coal, carrot = hexc("20242e"), hexc("ff8a2a")

    def mid(f, x, y, w, h):
        return coal if f == "front" and x in (6, 7) and y in (2, 3, 7, 8) else snowy(3)(f, x, y, w, h)

    def head(f, x, y, w, h):
        if f == "front":
            if y in (3, 4) and x in (2, 3, 8, 9):
                return coal
            if (x, y) in ((2, 7), (3, 8), (4, 9), (5, 9), (6, 9), (7, 9), (8, 8), (9, 7)):
                return coal
        return snowy(4)(f, x, y, w, h)

    def face(f, x, y, w, h):
        skin, mask = hexc("f1c6a0"), hexc("17171c")
        if y < 2 or f in ("top", "back") and y < 5:
            return hexc("3a2516")
        if y in (3, 4) and f in SIDES:
            return hexc("ffffff") if f == "front" and x in (1, 6) else hexc("2a3a6a") if f == "front" and x in (2, 5) and y == 4 else mask
        if f == "front" and y == 5 and x in (0, 1, 6, 7) or f == "front" and y == 6 and x in (0, 7):
            return hexc("ff6f7f")                                                  # he blushes
        return hexc("a04a4a") if f == "front" and y == 6 and x in (3, 4) else skin
    bones = {"root": (None, (0, 0, 0)), "boot_r": ("root", (-4, 5, 0)), "boot_l": ("root", (4, 5, 0)), "suit": ("root", (0, 4, 0)), "face": ("suit", (0, 27, 0)),
             "snow_head": ("suit", (0, 27, 0)), "stick_r": ("suit", (-7, 23, 0)), "stick_l": ("suit", (7, 23, 0))}
    boot = lambda f, x, y, w, h: hexc("5a3a22") if y < h - 1 or f in ("top",) else hexc("2a1a10")
    out = [box(f"boot_{s}", (x, 0, -5), (5, 5, 8), boot) for s, x in (("r", -6.5), ("l", 1.5))]
    return bones, out + [
        box("suit", (-10, 4, -9), (20, 13, 18), snowy(1)), box("suit", (-8.5, 3, -7.5), (17, 1, 15), snowy(2)),
        box("suit", (-7, 16, -6.5), (14, 11, 13), mid), box("suit", (-7.5, 25, -7), (15, 3, 14), knit("3f8ff0", "ffffff", (1, 2))),
        box("suit", (3, 17, -8), (4, 9, 1.4), knit("3f8ff0")),
        box("face", (-4, 27, -4), (8, 8, 8), face),
        box("snow_head", (-6, 27.5, -5.5), (12, 11, 11), head), box("snow_head", (-1, 31.5, -11), (2, 2, 6), _flat(carrot)),
        box("snow_head", (-7, 38, -6.5), (14, 1.5, 13), _flat("23262f")), box("snow_head", (-4.5, 39.5, -4), (9, 7, 8), _band("23262f", "e8463c")),
        box("stick_r", (-19, 22, -.5), (12, 1.4, 1.4), wood("6a4a2a")), box("stick_r", (-19, 23, -.5), (1.4, 4, 1.4), wood("6a4a2a")),
        box("stick_l", (7, 22, -.5), (12, 1.4, 1.4), wood("6a4a2a")), box("stick_l", (17.6, 23, -.5), (1.4, 4, 1.4), wood("6a4a2a"))]


SNOWMAN_ANIMS = {
    "still": {"length": 1.0, "bones": {"stick_r": {"rotation": (0, 0, 0)}}},
    "shuffle": {"length": 0.6, "step": 0.05, "bones": {
        "suit": {"rotation": lambda t: (0, 0, 6 * S(t, .6))}, "boot_r": {"position": lambda t: (0, 1.6 * max(0, S(t, .6)), 1.5 * S(t, .6, .25))},
        "boot_l": {"position": lambda t: (0, 1.6 * max(0, -S(t, .6)), -1.5 * S(t, .6, .25))}}},
    "run": {"length": 0.4, "step": 0.05, "bones": {
        "root": {"position": lambda t: (0, 1.6 * abs(S(t, .4)), 0)}, "suit": {"position": (0, 2, 0), "rotation": lambda t: (8, 0, 5 * S(t, .4))},
        "boot_r": {"rotation": lambda t: (48 * S(t, .4), 0, 0)}, "boot_l": {"rotation": lambda t: (-48 * S(t, .4), 0, 0)},
        "stick_r": {"rotation": lambda t: (0, 0, -35 + 25 * S(t, .2))}, "stick_l": {"rotation": lambda t: (0, 0, 35 - 25 * S(t, .2))}}},
    # poink! the head flies off, turning over
    "pop": {"length": 1.0, "step": 0.05, "loop": False, "bones": {
        "snow_head": {"position": lambda t: (10 * t, 60 * t - 62 * t * t, 34 * t), "rotation": lambda t: (-420 * t, 0, 90 * t),
                      "scale": lambda t: (1 - .9 * max(0, t - .7) / .3,) * 3},
        "stick_r": {"rotation": (0, 0, -50)}, "stick_l": {"rotation": (0, 0, 50)}, "face": {"rotation": lambda t: (0, 26 * S(t, .33), 0)}}},
}
SNOWMAN_SHOW = {"snow_head": f"{_G('suit')} < 2", "face": f"{_G('suit')} > 0"}


# ================================================================ the runaway snowball (the game shows it BALL_SCALE times as big)
BALL_R = 18.0
BALL_SCALE = 1.7
_WAYS = [(35, 0, 0), (0, 0, 80), (150, 0, 25), (0, 0, -75), (-60, 0, 20), (95, 0, -40), (-110, 0, 35), (-20, 0, -30)]


def ball_model(look=0):
    r = BALL_R
    bones, out = {"base": (None, (0, 0, 0)), "ball": ("base", (0, r, 0))}, []
    cuts = [-r, -15.5, -11.5, -6, 6, 11.5, 15.5, r]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        e = max(0, min(abs(a), abs(b))) if a * b > 0 else 0
        q = math.sqrt(max(4, r * r - (e + (abs(b - a) * .35 if a * b > 0 else 0)) ** 2))
        for n, (w, d) in enumerate(((q, q * .62), (q * .62, q), (q * .84, q * .84))):
            w, d = max(2, round(w * 2)), max(2, round(d * 2))
            out.append(box("ball", (-w / 2, r + a + n * .02, -d / 2), (w, b - a - n * .04, d), snowy(i * 3 + n)))
    pants = ["3f7fe0", "e8463c", "3fae4a", "9a6ae0", "ff8a2a", "23c2b4", "ff6fb5", "5a4a3a"]
    for i, way in enumerate(_WAYS):
        bones[f"way{i}"] = ("ball", (0, r, 0), way)
        for s, x in (("a", -2), ("b", 2)):
            bones[f"leg{i}{s}"] = (f"way{i}", (x, 2 * r - 2, 0))
            out += [box(f"leg{i}{s}", (x - 1.4, 2 * r - 3, -1.4), (2.8, 9, 2.8), _flat(pants[i])), box(f"leg{i}{s}", (x - 1.5, 2 * r + 6, -3), (3, 2.4, 4.6), _flat("3a2a22"))]
    return bones, out


BALL_ANIMS = {
    "roll": {"length": 2.6, "step": 0.1, "bones": {"ball": {"rotation": lambda t: (360 * t / 2.6, 0, 0)}}},
    "kick": {"length": 0.5, "step": 0.05, "bones": {f"leg{i}{s}": {"rotation": (lambda t, k=k, i=i: (34 * S(t, .5, i * .13) * k, 0, 0))}
                                                     for i in range(len(_WAYS)) for s, k in (("a", 1), ("b", -1))}}}
BALL_SHOW = {f"leg{i}{s}": f"{_G('legs')} > {i}" for i in range(len(_WAYS)) for s in "ab"}


# ================================================================ small things: the pine's lights, the aurora
BULBS = ["ff4a4a", "ffd23f", "4ad05a", "4aa8ff", "ff7ad0", "ff9a2a"]
PINE_LAYERS = {2: 2.6, 3: 2.3, 4: 1.9, 5: 2.0, 6: 1.5, 7: 1.0, 8: 1.0, 9: 0.5}        # how high (own blocks of the plan): how far out the leaves go


def pine_cells():
    """The squares of the Singing Pine's leaves, round its trunk at (0, 0)."""
    return {(x, y, z) for y, r in PINE_LAYERS.items() for x in range(-3, 4) for z in range(-3, 4) if math.hypot(x, z) <= r and not (x == z == 0 and y < 3)}


def lights_model(look=0):
    """Looks 0-2: lit, blinking in turn; 3: off. (Low alpha is bright in the dark: the material is entity_emissive_alpha.)"""
    cells, out, n = pine_cells(), [], 0
    for x, y, z in sorted(cells, key=lambda q: (q[1], math.atan2(q[2], q[0]))):
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):                      # a bulb on some of the free sides
            if (x + dx, y, z + dz) in cells or speck(x + 2 * dx, y, z + 2 * dz, 7) > .55:
                continue
            c = hexc(BULBS[n % 6])
            c = tuple(c[:3]) + (20,) if look < 3 and n % 3 != look else shade(c, -70)
            h = .25 + .4 * speck(x, y, z + 3 * dx, 8)
            out.append(box("root", (16 * (x + dx * .56) - 1.5, 16 * (y - 1 + h), 16 * (z + dz * .56) - 1.5), (3, 3, 3), c))
            n += 1
    star = (255, 226, 90, 20) if look < 3 else hexc("d8a020")
    for w, h in ((10, 3), (3, 10), (6, 6)):
        out.append(box("star", (-w / 2, 16 * 9.35 - h / 2, -1), (w, h, 2), star))
    return {"root": (None, (0, 0, 0)), "star": ("root", (0, 150, 0))}, out


LIGHTS_ANIMS = {"turn": {"length": 4.0, "step": 0.2, "bones": {"star": {"rotation": lambda t: (0, 90 * t, 0)}}}}
AURORA_N, AURORA_FRAMES, AURORA_R = 31, 8, 5.7


def aurora_model(look=0):
    """Ribbons of light along the arch (the mob stands in the middle under it, AURORA_Y up): the colours move on one step a look."""
    bones, out = {"root": (None, (0, 0, 0))}, []
    for i in range(AURORA_N):
        a = 180 * i / (AURORA_N - 1) - 90
        bones[f"r{i}"] = ("root", (0, 0, 0), (0, 0, a))

        def paint(f, x, y, w, h, i=i):
            hue = (.32 + .55 * (.5 + .5 * math.sin(2 * math.pi * (i / 15 + look / AURORA_FRAMES))) + y * .006) % 1
            r, g, b = colorsys.hsv_to_rgb(hue, .62 - .3 * (y / h), 1 - .25 * (y / h))
            return int(r * 255), int(g * 255), int(b * 255), 20
        R = AURORA_R * 16
        out += [box(f"r{i}", (-6, R, -1), (12, [11, 14, 17, 14][i % 4], 2), paint), box(f"r{i}", (-3, R - 4, -2.5), (6, 5, 5), paint)]
    return bones, out


AURORA_ANIMS = {"ripple": {"length": 3.0, "step": 0.1, "bones": {
    f"r{i}": {"position": (lambda t, i=i: (0, 0, 2.5 * S(t, 3, i / 7))), "scale": (lambda t, i=i: (1, 1 + .06 * S(t, 1.5, i / 5), 1))} for i in range(AURORA_N)}}}


# ================================================================ the list of mobs
def _controller(states, prop, first):
    p = f"q.property('park:{prop}')" if prop else None
    return {"initial_state": first, "states": {name: {**({"animations": [name]} if name != "nothing" else {}), "blend_transition": 0.25,
            "transitions": [{o: " || ".join(f"{p} == {v}" for v in vs)} for o, vs in states.items() if o != name]} for name in states}}


def _states(prop, states):
    return {"prop": prop, "states": states}


MOBS = {
    MITTENS: {"short": "mittens", "seat": [0, 2.75, -0.75], "name": "Mittens", "model": yeti_model, "looks": [0], "anims": YETI_ANIMS, "show": YETI_SHOW, "size": (2.2, 3.9), "bounds": (6, 7),
              "props": {"stage": (0, 5), "do": (0, 4)}, "tap": "action.park.mittens",
              "control": [_states("stage", {"sleep": [0], "peek": [1], "sit": [2], "dance": [3], "stand": [4, 5]}),
                          _states("do", {"nothing": [0], "bow": [1], "walk": [2], "sneeze": [3], "giggle": [4]})]},
    SCOOPS: {"short": "cone_yeti", "name": "Scoops", "model": yeti_model, "looks": [1], "anims": {k: YETI_ANIMS[k] for k in ("scooping",)}, "show": SCOOPS_SHOW,
             "size": (1.0, 1.9), "bounds": (4, 5), "scale": 0.52, "animate": ["scooping"], "friend": True},
    PENGUIN: {"short": "town_penguin", "name": "Penguin", "model": penguin_model, "looks": [0, 1, 2, 3], "anims": PENGUIN_ANIMS, "show": PENGUIN_SHOW,
              "size": (0.7, 1.5), "bounds": (4, 9), "animate": [{"point": f"{_L} == 0"}, {"flip": f"{_L} == 1"}, {"idle": f"{_L} > 1"}], "friend": True},
    SNOWMAN: {"short": "snowman_robber", "name": "Snowman?", "model": snowman_model, "looks": [0], "anims": SNOWMAN_ANIMS, "show": SNOWMAN_SHOW, "size": (1.1, 2.5),
              "bounds": (4, 6), "props": {"suit": (0, 2), "do": (0, 3)}, "tap": "action.park.snowman", "brief": True,
              "control": [_states("do", {"still": [0], "shuffle": [1], "run": [2], "pop": [3]})]},
    BALL: {"short": "runaway_snowball", "name": "Runaway Snowball", "model": ball_model, "looks": [0], "anims": BALL_ANIMS, "show": BALL_SHOW, "size": (3.4, 3.8),
           "bounds": (7, 7), "scale": BALL_SCALE, "props": {"legs": (0, 8)}, "animate": ["roll", "kick"], "brief": True},
    LIGHTS: {"short": "pine_lights", "name": "Pine Lights", "model": lights_model, "looks": [0, 1, 2, 3], "anims": LIGHTS_ANIMS, "size": (0.1, 0.1), "bounds": (7, 20),
             "props": {"lit": (0, 1)}, "animate": [{"turn": f"{_G('lit')} == 1"}], "material": "entity_emissive_alpha",
             "pick": f"{_G('lit')} == 1 ? math.mod(math.floor(q.life_time * 5), 3) : 3"},
    AURORA: {"short": "aurora", "name": "Aurora", "model": aurora_model, "looks": list(range(AURORA_FRAMES)), "anims": AURORA_ANIMS, "size": (0.1, 0.1), "bounds": (15, 16),
             "animate": ["ripple"], "material": "entity_emissive_alpha", "pick": f"math.mod(math.floor(q.life_time * 6), {AURORA_FRAMES})"},
}


def scene_model(identifier, look=0):
    """-> (bones, skin) as rm.Scene draws them."""
    bones, boxes = MOBS[identifier]["model"](look)
    img, _, _ = blocks.texture(boxes, width=_width(boxes))
    return bone_list(bones, boxes), img


def _width(boxes):
    need = max(2 * (math.ceil(b["size"][0]) + math.ceil(b["size"][2])) for b in boxes)
    area = sum(2 * (math.ceil(b["size"][0]) + math.ceil(b["size"][2])) * (math.ceil(b["size"][1]) + math.ceil(b["size"][2])) for b in boxes)
    w = 64
    while w < need or w * w < area:
        w *= 2
    return w


def bone_list(bones, boxes):
    return [{"name": n, "parent": v[0], "pivot": list(v[1]), "rotation": list(v[2]) if len(v) > 2 else [0, 0, 0],
             "cubes": [{"origin": [float(q) for q in b["origin"]], "size": [float(q) for q in b["size"]], "uv": b["uv"]} for b in boxes if b["bone"] == n]}
            for n, v in bones.items()]


def build_mob(pack, ident, m):
    short, ctrl = m["short"], f"controller.render.park.{m['short']}"
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    for i, look in enumerate(m["looks"]):
        bones, boxes = m["model"](look)
        img, w, h = blocks.texture(boxes, width=_width(boxes))
        img.save(folder / f"{short}_{i}.png")
    bl = bone_list(bones, boxes)
    b = m["bounds"]
    pack.json(pack.rp / f"models/entity/{short}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.park.{short}", "texture_width": w, "texture_height": h, "visible_bounds_width": b[0], "visible_bounds_height": b[1],
                        "visible_bounds_offset": [0, b[1] / 2 - 1, 0]},
        "bones": [{"name": x["name"], "pivot": x["pivot"], **({"parent": x["parent"]} if x["parent"] else {}), **({"rotation": x["rotation"]} if any(x["rotation"]) else {}),
                   **({"cubes": x["cubes"]} if x["cubes"] else {})} for x in bl]}]})
    n = len(m["looks"])
    pick = m.get("pick") or (f"math.clamp(q.property('park:look'), 0, {n - 1})" if n > 1 else "0")
    for name in m.get("show", {}):
        assert name in bones, (ident, name)
    pack.json(pack.rp / f"render_controllers/{short}.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {ctrl: {
        "arrays": {"textures": {"Array.skins": [f"Texture.look{i}" for i in range(n)]}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[{pick}]"], "part_visibility": [{"*": True}] + [{k: (False if v == "false" else v)} for k, v in m.get("show", {}).items()]}}})
    anims = {k: f"animation.park.{short}.{k}" for k in m["anims"]}
    if anims:
        pack.json(pack.rp / f"animations/{short}.animation.json", rm._anim_file(f"animation.park.{short}.", m["anims"]))
    animate = list(m.get("animate", []))
    if m.get("control"):
        ctrls = {}
        for i, c in enumerate(m["control"]):
            ctrls[f"controller.animation.park.{short}.c{i}"] = _controller(c["states"], c["prop"], next(iter(c["states"])))
            anims[f"c{i}"] = f"controller.animation.park.{short}.c{i}"
            animate.append(f"c{i}")
        pack.json(pack.rp / f"animation_controllers/{short}.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": ctrls})
    scripts = {**({"scale": str(m["scale"])} if "scale" in m else {}), **({"animate": animate} if animate else {})}
    pack.json(pack.rp / f"entity/{short}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ident, "materials": {"default": m.get("material", "entity_alphatest")}, "textures": {f"look{i}": f"textures/park/entity/{short}_{i}" for i in range(n)},
        "geometry": {"default": f"geometry.park.{short}"}, "render_controllers": [ctrl], **({"animations": anims} if anims else {}), **({"scripts": scripts} if scripts else {})}}})
    props = {f"park:{k}": {"type": "int", "range": list(v), "default": 0, "client_sync": True} for k, v in m.get("props", {}).items()}
    if n > 1 and "pick" not in m:
        props["park:look"] = {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True}
    pack.json(pack.bp / f"entities/{short}.json", behavior(ident, m["size"], props, m.get("tap"), not m.get("brief"), m.get("seat"), m.get("friend")))
    pack.lang(f"entity.{ident}.name", m["name"])


def behavior(ident, size, props=None, tap=None, stay=True, seat=None, talk=False):
    comp = {
        "minecraft:type_family": {"family": ["park_friend", "inanimate"]}, "minecraft:collision_box": {"width": size[0], "height": size[1]},
        "minecraft:health": {"value": 20, "max": 20}, "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
        "minecraft:fire_immune": {}, "minecraft:knockback_resistance": {"value": 1.0}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True, "breathes_solids": True},
        "minecraft:conditional_bandwidth_optimization": {}}
    if stay:
        comp["minecraft:persistent"] = {}
    ent = {"description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, **({"properties": props} if props else {})}, "components": comp}
    if tap or talk:                                                           # (words over its head)
        comp["minecraft:nameable"] = {"always_show": True, "allow_name_tag_renaming": False}
    if tap:
        comp["minecraft:interact"] = {"interactions": [{"on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": "park:tapped",
                                                                        "target": "self"}, "interact_text": tap, "swing": True}]}
        ent["events"] = {"park:tapped": {}}
    if seat:
        comp["minecraft:rideable"] = {"seat_count": 1, "family_types": ["player"], "pull_in_entities": False, "crouching_skip_interact": True, "interact_text": tap,
                                      "seats": [{"position": seat, "min_rider_count": 0, "max_rider_count": 1}]}
    return {"format_version": "1.21.40", "minecraft:entity": ent}


# ================================================================ block models
def _planks(c):
    return blocks.wood(hexc(c))


FLAKE_ART = ["....B....", ".B..B..B.", "..B.B.B..", "...BBB...", "BBBBBBBBB", "...BBB...", "..B.B.B..", ".B..B..B.", "....B...."]


def _flake_front(face, x, y, w, h):
    if face == "front" and 3 <= x < 12 and 1 <= y < 10 and FLAKE_ART[y - 1][x - 3] == "B":
        return hexc("3f9be8")
    if face == "front":
        return hexc("fbfdff") if 0 < x < w - 1 else hexc("8a6238")
    return _planks("a5713d")(face, x, y, w, h)


def desk_boxes():
    """The Lodge's front desk: a counter with a snowflake, a bell and a row of keys."""
    out = [{"origin": (-7.5, 0, -6), "size": (15, 11, 12), "paint": _flake_front}, {"origin": (-8, 11, -7), "size": (16, 2, 14), "paint": _planks("c98f52")},
           {"origin": (-8, 13, -7), "size": (16, .6, 4), "paint": snowy(1)},
           {"origin": (3, 13, -2), "size": (4, 2, 4), "paint": _flat("ffd23f")}, {"origin": (4.5, 15, -.5), "size": (1, 1, 1), "paint": _flat("e8b020")},
           {"origin": (-7, 13, 3), "size": (9, 7, 1), "paint": _planks("8a6238")}]
    return out + [{"origin": (-6 + 3 * i, 15, 2.4), "size": (1, 3, .6), "paint": _flat("ffd23f")} for i in range(3)]


def pile_boxes():
    """A pile of snowballs in a wooden tray."""
    out = [{"origin": (-8, 0, -8), "size": (16, 3, 16), "paint": _planks("a5713d")}]
    for y, n, at in ((3, 5, (-7.2, -2.4, 2.4)), (7, 5, (-4.8, 0)), (11, 5, (-2.4,))):
        out += [{"origin": (x, y, z), "size": (n - .3, n - .6, n - .3), "paint": _round(int(x + 3 * z + y))} for x in at for z in at]
    return out


def _round(salt):
    p = snowy(salt)
    return lambda f, x, y, w, h: (shade(p(f, x, y, w, h), -34) if (x in (0, w - 1)) and (y in (0, h - 1)) else p(f, x, y, w, h))


def seat_boxes():
    bark, ring = wood("6b4a2c"), hexc("d8b078")

    def paint(f, x, y, w, h):
        if f in ("side_a", "side_b"):
            return ring if (x + y) % 3 and 0 < x < w - 1 and 0 < y < h - 1 else hexc("b08850")
        return bark(f, x, y, w, h)
    return [{"origin": (-8, 0, -5), "size": (16, 8, 10), "paint": paint}, {"origin": (-7, 8, -4), "size": (14, .6, 8), "paint": knit("e8463c", "ffffff")}]


def fire_boxes():
    """A fire that is only pretend: orange glass over a lantern, on crossed logs in a ring of stones."""
    glass = lambda c, k=0: (lambda f, x, y, w, h: shade(hexc(c), 26 if (x + y) % 4 == 0 else -10 if y > h * .7 else 0))
    out = [{"origin": (x, 0, z), "size": (4, 3, 4), "paint": _puffy("8a94a0")} for x, z in ((-8, -2), (4, -2), (-2, -8), (-2, 4), (-7, -7), (3, -7), (-7, 3), (3, 3))]
    out += [{"origin": (-6, 1, -1.5), "size": (12, 3, 3), "paint": wood("6b4a2c"), "rotation": [0, 45, 0], "pivot": [0, 0, 0]},
            {"origin": (-6, 1.2, -1.5), "size": (12, 3, 3), "paint": wood("6b4a2c"), "rotation": [0, -45, 0], "pivot": [0, 0, 0]},
            {"origin": (-3, 4, -3), "size": (6, 6, 6), "paint": glass("ff8a1c")}, {"origin": (-2, 9, -2), "size": (4, 4, 4), "paint": glass("ffb02a")},
            {"origin": (-1, 12.5, -1), "size": (2, 3.4, 2), "paint": glass("ffe05a")},
            {"origin": (-5, 4, -1), "size": (2, 4, 2), "paint": glass("ffb02a")}, {"origin": (3, 4, 0), "size": (2, 5, 2), "paint": glass("ffb02a")}]
    return out


def _mug(x, y, z, cup, top, s=3):
    return [{"origin": (x, y, z), "size": (s, s + .5, s), "paint": _flat(cup)}, {"origin": (x + .4, y + s + .3, z + .4), "size": (s - .8, .8, s - .8), "paint": _flat(top)},
            {"origin": (x + s, y + .8, z + s / 2 - .5), "size": (1, 2, 1), "paint": _flat(cup)}]


def cocoa_boxes():
    out = [{"origin": (-8, 0, -6), "size": (16, 11, 12), "paint": _heart_front}, {"origin": (-8, 11, -7), "size": (16, 1.5, 14), "paint": _planks("c98f52")},
           {"origin": (-7, 12.5, 0), "size": (6, 6, 6), "paint": _edge("c0503a")}, {"origin": (-6, 18.5, 1), "size": (4, 1, 4), "paint": _flat("4a2a16")},
           {"origin": (-1, 15, 2), "size": (2, 1.5, 1.5), "paint": _flat("c0503a")}]
    return out + _mug(-6.5, 12.5, -5.5, "e8463c", "ffffff") + _mug(-1, 12.5, -5.5, "3fae4a", "ff9ad0") + _mug(4, 12.5, -5, "3f8ff0", "ffffff") + _mug(3, 12.5, 1, "ffd23f", "5a3420")


def _heart_front(face, x, y, w, h):
    rows = [".PP.PP.", "PPPPPPP", "PPPPPPP", ".PPPPP.", "..PPP..", "...P..."]
    if face == "front" and 5 <= x < 12 and 2 <= y < 8 and rows[y - 2][x - 5] == "P":
        return hexc("ffd8d0")
    return _planks("8a4a2c")(face, x, y, w, h)


def cone_boxes():
    ice = lambda f, x, y, w, h: shade(hexc("a8dcf8"), 26 if (x + 2 * y) % 7 == 0 else -14 if x in (0, w - 1) or y == h - 1 else 0)
    out = [{"origin": (-8, 0, -6), "size": (16, 11, 12), "paint": ice}, {"origin": (-8, 11, -7), "size": (16, 1.5, 14), "paint": snowy(3)}]
    for x, c in ((-6.5, "ff4a5a"), (-1.5, "ffd23f"), (3.5, "4a9aff")):
        out += [{"origin": (x, 12.5, -4), "size": (3, 4, 3), "paint": _flat("f0c080")}, {"origin": (x - .7, 16.5, -4.7), "size": (4.4, 4, 4.4), "paint": snowy(5, c)}]
        out += [{"origin": (x, 12.5, 2), "size": (2.4, 6, 2.4), "paint": _flat(c)}, {"origin": (x + .7, 18.5, 2.7), "size": (1, 1.5, 1), "paint": _flat("ffffff")}]
    return out


def pancake_boxes():
    cake = lambda f, x, y, w, h: hexc("e8b060") if f == "top" else hexc("f4d090") if y == 0 else hexc("c07c34")
    check = lambda f, x, y, w, h: hexc("ffffff") if ((x // 2) + (y // 2)) % 2 else hexc("9a6ae0")
    out = [{"origin": (-8, 0, -6), "size": (16, 11, 12), "paint": check}, {"origin": (-8, 11, -7), "size": (16, 1.5, 14), "paint": _planks("e8d6b0")},
           {"origin": (-6.5, 12.5, -5.5), "size": (9, .6, 9), "paint": _flat("ffffff")}]
    out += [{"origin": (-6 + (i % 2) * .4, 13 + 1.7 * i, -5 + (i % 3) * .3), "size": (8, 1.6, 8), "paint": cake} for i in range(5)]
    return out + [{"origin": (-3, 21.5, -2.5), "size": (2, 1, 2), "paint": _flat("ffe86a")}, {"origin": (4, 12.5, -3), "size": (3, 6, 3), "paint": _flat("7a3a14")},
                  {"origin": (4.7, 18.5, -2.3), "size": (1.6, 1.4, 1.6), "paint": _flat("ffd23f")}]


def cannon_boxes():
    """A fat blue barrel that looks up to the front, on snowshoes."""
    tilt = {"rotation": [-30, 0, 0], "pivot": [0, 7, 2]}
    stripe = lambda f, x, y, w, h: hexc("ffffff") if f in SIDES and (y // 3 if f in ("front", "back") else x // 3) % 2 else hexc("3f8ff0")
    hole = lambda f, x, y, w, h: hexc("1a2a4a") if f == "front" and 2 <= x < w - 2 and 2 <= y < h - 2 else hexc("ffd23f")
    return [{"origin": (-7, 0, -7), "size": (5, 2, 15), "paint": _planks("c98f52")}, {"origin": (2, 0, -7), "size": (5, 2, 15), "paint": _planks("c98f52")},
            {"origin": (-7, 2, 0), "size": (2, 8, 5), "paint": _flat("e8463c")}, {"origin": (5, 2, 0), "size": (2, 8, 5), "paint": _flat("e8463c")},
            {"origin": (-5, 4, -3), "size": (10, 10, 11), "paint": stripe, **tilt}, {"origin": (-6, 3, -7), "size": (12, 12, 4), "paint": hole, **tilt},
            {"origin": (-6, 14, -6.5), "size": (12, 1.4, 3), "paint": snowy(2), **tilt}]


def post_boxes():
    """A signpost whose three arrows disagree."""
    def arrow(c, left):
        c = hexc(c)

        def paint(f, x, y, w, h):
            if f in ("front", "back"):
                u = x if left == (f == "front") else w - 1 - x
                if u < 2 and abs(y - (h - 1) / 2) > u:
                    return (0, 0, 0, 0)
                return hexc("ffffff") if 4 <= u < w - 3 and y == h // 2 else c
            return shade(c, -24)
        return paint
    turn = lambda a: {"rotation": [0, a, 0], "pivot": [0, 0, 0]}
    return [{"origin": (-1.5, 0, -1.5), "size": (3, 26, 3), "paint": wood("8a6238")}, {"origin": (-2.5, 26, -2.5), "size": (5, 2, 5), "paint": snowy(2)},
            {"origin": (-12, 20, -2.6), "size": (15, 5, 1), "paint": arrow("e8463c", True), **turn(-12)},
            {"origin": (-3, 14, -2.6), "size": (15, 5, 1), "paint": arrow("3fae4a", False), **turn(14)},
            {"origin": (-11, 8, -2.6), "size": (15, 5, 1), "paint": arrow("3f8ff0", True), **turn(34)}]


def mugs_boxes():
    """A small round table with somebody's cocoa on it."""
    return [{"origin": (-1.5, 0, -1.5), "size": (3, 11, 3), "paint": wood("6b4a2c")}, {"origin": (-6, 11, -6), "size": (12, 1.5, 12), "paint": _planks("c98f52")}] + \
        _mug(-4.5, 12.5, -3, "e8463c", "ffffff") + _mug(1, 12.5, 0, "3f8ff0", "ff9ad0")


# ================================================================ particles
def _particle(identifier, components, texture, material="particles_alpha"):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": identifier, "basic_render_parameters": {"material": material, "texture": f"textures/park/particle/town_{texture}"}},
        "components": {"minecraft:emitter_lifetime_once": {"active_time": 0.1}, **components}}}


def particles():
    fade = "1.0 - v.particle_age / v.particle_lifetime"
    now, life = "minecraft:emitter_rate_instant", "minecraft:particle_lifetime_expression"
    look, tint, go, speed = ("minecraft:particle_appearance_billboard", "minecraft:particle_appearance_tinting", "minecraft:particle_motion_dynamic",
                             "minecraft:particle_initial_speed")
    ball = lambda r, d="outwards": {"radius": r, "direction": d}
    return [
        _particle(P_SNOW, {                                    # the snow that falls round a player (a flake is gone when it meets a block)
            now: {"num_particles": 12}, "minecraft:emitter_shape_box": {"half_dimensions": [11, 1, 11], "direction": ["math.random(-0.35, 0.35)", -1, "math.random(-0.35, 0.35)"]},
            speed: "math.random(1.1, 1.9)", go: {}, life: {"max_lifetime": "math.random(4.5, 7.0)"},
            "minecraft:particle_motion_collision": {"collision_radius": 0.05, "expire_on_contact": True},
            look: _board("0.05 + v.particle_random_1 * 0.07"), tint: {"color": [1.0, 1.0, 1.0, 0.95]}}, "flake"),
        _particle(P_BREATH, {
            now: {"num_particles": 5}, "minecraft:emitter_shape_sphere": ball(0.06), speed: "math.random(0.15, 0.4)", go: {"linear_acceleration": [0, 0.35, 0], "linear_drag_coefficient": 1.2},
            life: {"max_lifetime": "math.random(0.9, 1.5)"}, look: _board("0.05 + 0.13 * v.particle_age / v.particle_lifetime"),
            tint: {"color": [1.0, 1.0, 1.0, f"0.38 * ({fade})"]}}, "puff", "particles_blend"),
        _particle(P_SHINE, {                                   # after a blue snow cone
            now: {"num_particles": 7}, "minecraft:emitter_shape_sphere": ball(0.1), speed: "math.random(0.3, 0.9)", go: {"linear_acceleration": [0, 0.5, 0], "linear_drag_coefficient": 1.4},
            life: {"max_lifetime": "math.random(0.9, 1.7)"}, look: _board("0.13 * math.sin(v.particle_age / v.particle_lifetime * 180)"),
            tint: {"color": ["0.35 + v.particle_random_2 * 0.5", "0.75 + v.particle_random_3 * 0.25", 1.0, 1.0]}}, "star"),
        _particle(P_PUFF, {                                    # poof: a cloud of powder snow
            now: {"num_particles": 26}, "minecraft:emitter_shape_sphere": ball(0.5), speed: "math.random(1.5, 4.0)", go: {"linear_acceleration": [0, -2.2, 0], "linear_drag_coefficient": 1.8},
            life: {"max_lifetime": "math.random(0.7, 1.5)"}, look: _board("0.10 + v.particle_random_1 * 0.22"), tint: {"color": [1.0, 1.0, 1.0, f"0.9 * ({fade})"]}}, "puff", "particles_blend"),
        _particle(P_ZZZ, {
            now: {"num_particles": 1}, "minecraft:emitter_shape_point": {"direction": ["math.random(-0.2, 0.4)", 1, 0]}, speed: 0.55, go: {},
            life: {"max_lifetime": 2.6}, look: _board("0.10 + 0.22 * v.particle_age / v.particle_lifetime"), tint: {"color": [0.45, 0.68, 1.0, fade]}}, "zzz", "particles_blend"),
        _particle(P_FLAKE, {                                   # snowflakes blown toward v.dx, v.dz
            now: {"num_particles": 22}, "minecraft:emitter_shape_sphere": ball(0.3, ["v.dx + math.random(-0.45, 0.45)", "0.15 + math.random(-0.3, 0.4)", "v.dz + math.random(-0.45, 0.45)"]),
            speed: "math.random(2.5, 6.0)", go: {"linear_acceleration": [0, -1.2, 0], "linear_drag_coefficient": 1.1}, life: {"max_lifetime": "math.random(1.4, 2.6)"},
            look: _board("0.10 + v.particle_random_1 * 0.12"), tint: {"color": ["0.75 + v.particle_random_2 * 0.25", "0.9 + v.particle_random_3 * 0.1", 1.0, 1.0]}}, "flake"),
        _particle(P_DRIFT, {                                   # out of the snow cannon: up, over, and slowly down
            now: {"num_particles": 12}, "minecraft:emitter_shape_sphere": ball(0.2, ["v.dx + math.random(-0.3, 0.3)", "1.0 + math.random(-0.2, 0.3)", "v.dz + math.random(-0.3, 0.3)"]),
            speed: "math.random(4.5, 7.5)", go: {"linear_acceleration": [0, -2.4, 0], "linear_drag_coefficient": 0.9}, life: {"max_lifetime": "math.random(2.4, 4.2)"},
            "minecraft:particle_motion_collision": {"collision_radius": 0.05, "expire_on_contact": True},
            look: _board("0.08 + v.particle_random_1 * 0.12"), tint: {"color": [1.0, 1.0, 1.0, 0.95]}}, "puff"),
        _particle(P_GLOW, {                                    # a twinkle of colour: v.r, v.g, v.b
            now: {"num_particles": 5}, "minecraft:emitter_shape_sphere": ball(0.35), speed: 0.4, go: {"linear_acceleration": [0, 0.3, 0]},
            life: {"max_lifetime": "math.random(0.6, 1.2)"}, look: _board("0.16 * math.sin(v.particle_age / v.particle_lifetime * 180)"),
            tint: {"color": ["v.r", "v.g", "v.b", 1.0]}}, "star"),
        _particle(P_STEAM, {
            now: {"num_particles": 2}, "minecraft:emitter_shape_box": {"half_dimensions": [0.7, 0.1, 0.5], "direction": [0, 1, 0]}, speed: "math.random(0.3, 0.6)", go: {"linear_acceleration": [0, 0.15, 0]},
            life: {"max_lifetime": "math.random(1.6, 2.6)"}, look: _board("0.14 + 0.3 * v.particle_age / v.particle_lifetime"), tint: {"color": [1.0, 1.0, 1.0, f"0.4 * ({fade})"]}}, "puff", "particles_blend"),
        _particle(P_EMBER, {
            now: {"num_particles": 2}, "minecraft:emitter_shape_sphere": ball(0.2, ["math.random(-0.3, 0.3)", 1, "math.random(-0.3, 0.3)"]), speed: "math.random(0.4, 0.9)", go: {"linear_acceleration": [0, 0.2, 0]},
            life: {"max_lifetime": "math.random(0.9, 1.6)"}, look: _board(f"0.07 * ({fade})"), tint: {"color": [1.0, "0.55 + v.particle_random_2 * 0.35", 0.2, 1.0]}}, "star"),
    ]


PARTICLE_ART = {
    "flake": ["...W....", ".W.W.W..", "..WWW...", "WWWWWWW.", "..WWW...", ".W.W.W..", "...W....", "........"],
    "puff": ["..WWWW..", ".WWWWWW.", "WWWWWWWW", "WWWWWWWW", "WWWWWWWW", "WWWWWWWW", ".WWWWWW.", "..WWWW.."],
    "star": ["...W....", "...W....", "..WWW...", "WWWWWWW.", "..WWW...", "...W....", "...W....", "........"],
    "zzz": ["........", ".WWWWWW.", ".....WW.", "....WW..", "...WW...", "..WW....", ".WWWWWW.", "........"]}


# ================================================================ pictures
PAL = {"W": "ffffff", "w": "dce8f4", "B": "3f8ff0", "b": "a8dcf8", "N": "1a2240", "R": "e5383b", "r": "a82428", "T": "8a6238", "t": "5a3e22", "L": "c98f52", "Y": "ffd23f",
       "O": "ff8a2a", "G": "2f8a4a", "g": "4ab862", "P": "f7a8c8", "V": "9a6ae0", "C": "5a3420", "c": "8a5a34", "X": "2b3550", "S": "bfe3f7", "A": "9aa4ab", "M": "23c2b4", "E": "e8b060", "e": "c07c34"}
PICTURES = {
    "lodge1": ["................", "...........TT...", ".....WWW...TT...", "....WWWWWW.TT...", "...WWWWWWWWWT...", "..WWWWWWWWWWWW..", ".WWWWWWWWWWWWWW.", ".wLLLLLLLLLLLLw.",
               "..LTTTTTTTTTTL..", "..LLYYLLLLYYLL..", "..LTYYTttTYYTL..", "..LLLLLttLLLLL..", "..LTTTTttTTTTL..", "..LLLLLttLLLLL..", "WWWWWWWWWWWWWWWW", "wwwwwwwwwwwwwwww"],
    "lodge2": [".......WW.......", "......WWWW......", ".....WWRRWW.....", "....WWLLLLWW....", "....WLYYYYLW....", "...WWLYYYYLWW...", "...WLLLLLLLLW...", "..WWTTTTTTTTWW..",
               "..WLYYLLLLYYLW..", ".WWLYYLttLYYLWW.", ".WLLLLLttLLLLLW.", "WWTTTTTttTTTTTWW", "W.LLLLLttLLLLL.W", "..LLLLLttLLLLL..", "WWWWWWWWWWWWWWWW", "wwwwwwwwwwwwwwww"],
    "lodge3": ["..B..........B..", "..W....BB....W..", ".WWW...WW...WWW.", ".WWW..WWWW..WWW.", "WWWWWWWWWWWWWWWW", ".bSb.bbSSbb.bSb.", ".bBb.bSSSSb.bBb.", ".bSbbbbbbbbbbSb.",
               ".bbbbSBBBBSbbbb.", ".bBbbBWWWWBbbBb.", ".bSbbBWNNWBbbSb.", ".bbbbBNNNNBbbbb.", ".bBbbBNNNNBbbBb.", ".bSbbBNNNNBbbSb.", "WWWWWWWWWWWWWWWW", "wwwwwwwwwwwwwwww"],
    "cocoa_cabin": ["................", "....w...w.......", ".....w...w......", "....w...w.......", "..WWPWWWPWWW....", "..WPWWWWWWPW....", "..RRRRRRRRRRRR..", "..RRRWRRRWRR.RR.",
                    "..RRWWWRWWWR..R.", "..RRRWWWWWRR..R.", "..RRRRWWWRRR.RR.", "..RRRRRWRRRRRR..", "..RRRRRRRRRR....", "...RRRRRRRR.....", "..wwwwwwwwwww...", "................"],
    "snow_cone": ["................", ".....BBBBB......", "...BBBWBBBBB....", "..BBWBBBBBBBB...", "..BWBBBBBRRBB...", "..YYYBBRRRRRR...", "..YYYYYRRRRRR...", "..YYYYYYRRRRR...",
                  "...EEEEEEEEE....", "...EeEeEeEeE....", "....EEEEEEE.....", "....EeEeEeE.....", ".....EEEEE......", "......EeE.......", ".......E........", "................"],
    "pancakes": ["................", "................", "......YYY.......", "...CCCYYYCCC....", "..CCEEEEEEECC...", ".EECEEEEEECEEE..", ".eeCeeeeeeCeee..", ".EECEEEEEECEEE..",
                 ".eeeeeeeeeCeee..", ".EEEEEEEEECEEE..", ".eeeeeeeeeeeee..", ".EEEEEEEEEEEEE..", ".eeeeeeeeeeeee..", "WWWWWWWWWWWWWWW.", ".wwwwwwwwwwwww..", "................"],
    "singing_pine": [".......Y........", "......YYY.......", ".......Y........", "......GGG.......", ".....GRGWG......", ".....WGGGG......", "....GGGBGGG.....", "...WGGGGGRGW....",
                     ".....GYGGG......", "....GGGGGGG.....", "...GRGGWGGBG....", "..WGGGGGGGGGW...", "......TTT.......", "......TTT.......", "....WWWWWWW.....", "................"],
    "penguin_sign": ["......TT........", ".RRRRRRRRR......", "RRWWWWWWRR......", ".RRRRRRRRR......", "......TT........", ".....GGGGGGGG...", ".....GGWWWWGGG..", ".....GGGGGGGG...",
                     "......TT.XXXX...", "......TT.XNWNX..", "......TT.XWOWX..", "......TTXXRRRXX.", "......TTXXWWWXX.", "......TT.XWWWX..", ".WWWWWWWWOOWOO..", "................"],
    "campfire": ["................", ".......O........", "......OO........", "......OYO.......", ".....OYYO.O.....", "....OOYYYOO.....", "....OYYWYYO.....", "....OYWWWYO.....",
                 "....OYYWYYO.....", ".TT..OYYYO..TT..", ".TTTT.TTT.TTTT..", "....TTTTTTT.....", "..AATTT.TTTAA...", "..AA.AA.AA.AA...", "WWWWWWWWWWWWWWW.", "................"],
    "snow_cannon": ["................", ".W...W..........", "...W...W........", ".W..W...........", "...W..YYY.......", ".W...YYYYB......", "...WYYYYBBB.....", ".....YYBBWBB....",
                    "......YBWWBBB...", ".......BBBBBBB..", "........BBBBBR..", ".........BBBRR..", "........R..RRR..", ".......RR...RR..", "..LLLLLLLLLLLLL.", "................"],
    "ice_dragon": ["................", "..b..b..........", "..bbbb.......b..", ".bbbbbb.....bbb.", "bbNbbbb....bBbb.", "BbbbbbbB..bBBb..", ".BB.bbbbBbBBb...", "W....bbbbbBb....",
                   ".W...bBbbbbb....", "W....bbBBbbbb.b.", ".....bbbbbbbbbb.", ".....bb.bbb.bb..", ".....bB..bB.....", "....bbB.bbB.....", "WWWWWWWWWWWWWWWW", "................"],
    "aurora_arch": ["................", ".....MMMMMM.....", "...gMMBBBBMMV...", "..ggMBBBBBBVVV..", ".ggMMwwwwwwVVVP.", ".gMMww....wwVPP.", "ggMww......wwPPP", "gMww........wwPP",
                    "gMw..........wPP", "MMw..........wPV", "MBw..........wVV", ".bw..........wb.", ".bw..........wb.", ".bw..........wb.", "WWWW........WWWW", "................"],
}


def icon(key):
    return outline(grid(PICTURES[key], PAL))


def _cocoa_icon(top):
    mug = ["................"] * 0 + top + ["..RRRRRRRRR.....", "..RCCCCCCCRRR...", "..RRRRRRRRR.R...", "..RRWRRRWRR.R...", "..RRRRWRRRR.R...", "..RRWRRRWRRRR...",
                                            "..RRRRRRRRR.....", "...RRRRRRR......", "................"]
    return outline(grid(mug, PAL))


def treat_icon(ident):
    if ident == COCOA[0]:
        return _cocoa_icon(["................", "....w....w......", ".....w....w.....", "....w....w......", "...PP.WW........", "..WPPWWWWPP.....", "..WWWPPWWPP....."])
    if ident == COCOA[1]:
        return _cocoa_icon(["................", ".....VV.........", "....BBBB........", "...gggggg.......", "..YYYYYYYY......", "..OOOOOOOOO.....", "..PPPPPPPPP....."])
    if ident == COCOA[2]:
        return _cocoa_icon(["....NNN.........", "...NNNNN........", "....WWW.........", "...WNWNW........", "...WWOOO........", "....RRR.........", "...WWNWW........"])
    if ident in CONES:
        a, b = {CONES[0]: ("ff4a5a", "ff8a92"), CONES[1]: ("ffd23f", "ffe88a"), CONES[2]: ("3f8ff0", "a8dcff")}[ident]
        return outline(grid(["................", ".....KKKKK......", "...KKkKKKKKK....", "..KKkKKKKkKKK...", "..KkKKkKKKKKK...", "..KKKKKKKkKKK...", "..KKkKKKKKKKK...", "...KKKKKkKKK....",
                             "...EEEEEEEEE....", "...EeEeEeEeE....", "....EEEEEEE.....", "....EeEeEeE.....", ".....EEEEE......", "......EeE.......", ".......E........", "................"],
                            {**PAL, "K": a, "k": b}))
    return icon("pancakes")


NAMES = {COCOA[0]: "Cocoa with Marshmallows", COCOA[1]: "Cocoa with Rainbow Cream", COCOA[2]: "Cocoa with a Tiny Snowman",
         CONES[0]: "Strawberry Snow Cone", CONES[1]: "Lemon Snow Cone", CONES[2]: "Sparkle Snow Cone", PANCAKES: "Grandma's Pancakes"}


# ================================================================ everything
def build(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    for ident, name, boxes, more in (
            (DESK_ID, "Lodge Desk", desk_boxes(), {"light": 4}), (PILE_ID, "Snowball Pile", pile_boxes(), {}), (SEAT_ID, "Log Seat", seat_boxes(), {}),
            (COCOA_BAR, "Cocoa Counter", cocoa_boxes(), {}), (CONE_BAR, "Snow Cone Counter", cone_boxes(), {}), (PANCAKE_BAR, "Pancake Counter", pancake_boxes(), {}),
            (CANNON_ID, "Snow Cannon", cannon_boxes(), {"sound": "metal"}), (POST_ID, "Penguin Signpost", post_boxes(), {}), (MUG_ID, "Cocoa Table", mugs_boxes(), {})):
        blocks.add(pack, ident, name, boxes, turn=True, category="none", components=tap, **more)
    blocks.add(pack, FIRE_ID, "Pretend Fire", fire_boxes(), category="none", light=14, components=tap)
    for ident in COCOA + CONES + [PANCAKES]:
        comp = pack.food(8 if ident == PANCAKES else 5 if ident in COCOA else 3, saturation=0.5, seconds=1.4, always=True)
        if ident in COCOA:
            comp["minecraft:use_animation"] = "drink"
        pack.item(ident, NAMES[ident], icon=treat_icon(ident), stack=16, components=comp)
    for ident, m in MOBS.items():
        build_mob(pack, ident, m)
    pack.lang("action.park.mittens", "Say hello to Mittens")
    pack.lang("action.park.snowman", "Poke it")
    folder = pack.rp / "textures/park/particle"
    folder.mkdir(parents=True, exist_ok=True)
    for k, rows in PARTICLE_ART.items():
        grid(rows, {"W": "ffffff"}, 8).save(folder / f"town_{k}.png")
    for p in particles():
        pack.json(pack.rp / f"particles/{p['particle_effect']['description']['identifier'].split(':')[1]}.json", p)
