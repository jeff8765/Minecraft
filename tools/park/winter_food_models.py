"""Shapes, models and pictures for the module `winter_food` (tools/park/things/winter_food.py): three cooks (Toasty the marshmallow,
Ginger the gingerbread baker, Puff the little noodle dragon), their counters and the nine treats. Mobs, painters and pictures work
as in winter_town_models.py (whose makers are used here).
"""
from . import blocks
from . import winter_town_models as W
from .common import grid, hexc, mix, outline, shade
from .winter_town_models import S, SIDES, _band, _flat, _planks, _puffy, _up, box, knit, snowy, wood

TOASTY, GINGER, PUFF = "park:toasty", "park:ginger", "park:puff_dragon"
TOAST_FIRE, GINGER_BAR, NOODLE_BAR = "park:toast_fire", "park:gingerbread_counter", "park:noodle_counter"
MARSH = ["park:marshmallow_soft", "park:marshmallow_golden", "park:marshmallow_crispy"]
COOKIES = ["park:gingerbread_man", "park:gingerbread_star", "park:gingerbread_heart"]
NOODLES = ["park:noodles_mild", "park:noodles_warm", "park:noodles_dragon"]
NAMES = {MARSH[0]: "Squishy Marshmallow", MARSH[1]: "Golden Marshmallow", MARSH[2]: "Crispy Black Marshmallow",
         COOKIES[0]: "Gingerbread Man", COOKIES[1]: "Gingerbread Star", COOKIES[2]: "Gingerbread Heart",
         NOODLES[0]: "Snowy Noodles", NOODLES[1]: "Toasty Noodles", NOODLES[2]: "DRAGON Noodles"}


def _mallow(top="ffffff", low="f0e4d8"):
    """Soft and round: white at the top, a little toasted at the bottom."""
    a, b = hexc(top), hexc(low)

    def paint(f, x, y, w, h):
        c = a if f == "top" else b if f == "bottom" else mix(a, b, (y / max(1, h - 1)) ** 2)
        return shade(c, -10) if f in SIDES and x in (0, w - 1) else c
    return paint


def _gingery(salt=0, edge=True):
    c = hexc("b5713a")

    def paint(f, x, y, w, h):
        if edge and f == "front" and (y == 0 or x in (0, w - 1)) and (x + y) % 2 == 0:
            return hexc("fff6ea")                                                   # a line of icing
        return shade(c, [0, -8, 6][(x * 3 + y * 5 + salt) % 3])
    return paint


# ================================================================ Toasty: a big marshmallow with a stick
def toasty_model(look=0):
    def face(f, x, y, w, h):
        if f == "front":
            if (x, y) in ((3, 4), (3, 5), (8, 4), (8, 5)):
                return hexc("2a2030")
            if y == 7 and x in (4, 7) or y == 8 and x in (5, 6):
                return hexc("c0405a")
            if y in (6, 7) and x in (1, 2, 9, 10):
                return hexc("ffb8c8")
        return _mallow()(f, x, y, w, h)
    bones = {"root": (None, (0, 0, 0)), "body": ("root", (0, 2, 0)), "arm_r": ("body", (-6, 11, 0)), "arm_l": ("body", (6, 11, 0)), "treat": ("arm_r", (-9, 12, -14)), "hat": ("body", (0, 18, 0))}
    return bones, [
        box("body", (-6, 2, -6), (12, 16, 12), face), box("body", (-6.6, 9.5, -6.6), (13.2, 2, 13.2), knit("e8463c", "ffffff")), box("body", (2, 4, -7), (3, 6, 1), knit("e8463c")),
        box("root", (-5, 0, -4), (4, 2.4, 6), _flat("7a4a2a")), box("root", (1, 0, -4), (4, 2.4, 6), _flat("7a4a2a")),
        box("arm_r", (-9, 9.5, -2), (3, 3, 4), _mallow()), box("arm_l", (6, 9.5, -2), (3, 3, 4), _mallow()),
        box("arm_r", (-8, 11, -13), (1, 1, 13), wood("8a6238")), box("treat", (-9.5, 9.5, -16), (4, 4, 4), _mallow("ffe9b8", "c98030")),
        box("hat", (-6.4, 17.4, -6.4), (12.8, 3, 12.8), knit("3f8ff0", "ffffff")), box("hat", (-5, 20.4, -5), (10, 3, 10), knit("3f8ff0")), box("hat", (-1.5, 23.4, -1.5), (3, 3, 3), snowy(3)),
    ]


TOASTY_ANIMS = {"toast": {"length": 4.0, "step": 0.1, "bones": {
    "body": {"scale": lambda t: (1 + .04 * S(t, 1), 1 - .05 * S(t, 1), 1 + .04 * S(t, 1)), "rotation": lambda t: (0, 8 * S(t, 4), 3 * S(t, 2))},
    "arm_r": {"rotation": lambda t: (10 + 6 * S(t, 2), 0, 0)}, "arm_l": {"rotation": lambda t: (-150 * _up(t, 2.4, 2.7, 3.4, 3.8) + 12 * S(t, .4) * (2.7 < t < 3.4), 0, 0)},
    "treat": {"rotation": lambda t: (0, 0, 90 * t)}}}}


# ================================================================ Ginger: a gingerbread woman in a baker's hat
def ginger_model(look=0):
    def head(f, x, y, w, h):
        if f == "front":
            if (x, y) in ((3, 4), (8, 4), (3, 5), (8, 5)):
                return hexc("ffffff") if y == 4 else hexc("3a2010")
            if (y, x) in ((7, 3), (7, 8), (8, 4), (8, 5), (8, 6), (8, 7)):
                return hexc("fff6ea")
            if y == 7 and x in (2, 9):
                return hexc("ff8a9a")
        return _gingery(1)(f, x, y, w, h)

    def body(f, x, y, w, h):
        if f == "front" and x in (w // 2 - 1, w // 2) and y in (2, 3, 6, 7):
            return hexc("e8463c" if y < 5 else "3fae4a")                             # two sugar buttons
        return _gingery(2)(f, x, y, w, h)
    bones = {"root": (None, (0, 0, 0)), "body": ("root", (0, 6, 0)), "head": ("body", (0, 16, 0)), "arm_r": ("body", (-5, 15, 0)), "arm_l": ("body", (5, 15, 0)),
             "leg_r": ("root", (-3, 6, 0)), "leg_l": ("root", (3, 6, 0)), "tray": ("arm_l", (8, 7, -5))}
    icing = _flat("fff6ea")
    return bones, [
        box("body", (-5, 6, -2), (10, 10, 4), body), box("body", (-5.4, 5.4, -2.4), (10.8, 4, 4.8), _band("ff9ac0", "ffffff")),
        box("head", (-6, 16, -2.5), (12, 11, 5), head), box("head", (-5, 27, -3), (10, 3, 6), _flat("ffffff")), box("head", (-6, 30, -4), (12, 5, 8), _puffy("ffffff")),
        box("arm_r", (-8.5, 6, -2), (3.5, 10, 4), _gingery(3)), box("arm_r", (-8.7, 7, -2.2), (3.9, 1, 4.4), icing), box("arm_l", (5, 6, -2), (3.5, 10, 4), _gingery(4)), box("arm_l", (4.8, 7, -2.2), (3.9, 1, 4.4), icing),
        box("leg_r", (-5, 0, -2), (4, 6, 4), _gingery(5)), box("leg_l", (1, 0, -2), (4, 6, 4), _gingery(6)), box("leg_r", (-5.2, 1.2, -2.2), (4.4, 1, 4.4), icing), box("leg_l", (.8, 1.2, -2.2), (4.4, 1, 4.4), icing),
        box("tray", (2, 5, -13), (11, 1, 9), _flat("9aa4ab")), box("tray", (3, 6, -12), (3, 1.4, 3), _gingery(7, False)), box("tray", (8.5, 6, -12), (3, 1.4, 3), _flat("ff8aa8")), box("tray", (5.6, 6, -8), (3, 1.4, 3), _flat("ffd23f")),
    ]


GINGER_ANIMS = {"bake": {"length": 4.0, "step": 0.1, "bones": {
    "body": {"rotation": lambda t: (0, 0, 7 * S(t, 2)), "position": lambda t: (0, .8 * abs(S(t, 2)), 0)}, "head": {"rotation": lambda t: (0, 14 * S(t, 4), -6 * S(t, 2))},
    "arm_r": {"rotation": lambda t: (0, 0, 60 * _up(t, 0, .4, 1.6, 2) + 16 * S(t, .5) * (.4 < t < 1.6))}, "arm_l": {"rotation": lambda t: (-22 + 4 * S(t, 2), 0, 0)}}}}


# ================================================================ Puff: a small dragon who blows under the noodle pot
def puff_model(look=0):
    ice, belly, horn = hexc("6fc4f0"), hexc("e4f6ff"), hexc("ffd23f")
    scale_ = lambda f, x, y, w, h: shade(ice, -16 if (x + 2 * (y // 2)) % 4 == 0 else 0)

    def head(f, x, y, w, h):
        if f == "front" and y in (3, 4) and x in (1, 2, w - 3, w - 2):
            return hexc("ffffff") if y == 3 and x in (1, w - 3) else hexc("1a2240")
        return scale_(f, x, y, w, h)
    snout = lambda f, x, y, w, h: hexc("2a5a8a") if f == "front" and y == 1 and x in (1, w - 2) else hexc("e8607a") if f == "front" and y == h - 1 and 1 < x < w - 2 else belly
    wing = lambda f, x, y, w, h: hexc("a8dcff") if (x + y) % 5 else hexc("4a9ad8")
    bones = {"root": (None, (0, 0, 0)), "body": ("root", (0, 2, 2)), "head": ("body", (0, 16, -2)), "wing_r": ("body", (-5, 13, 3)), "wing_l": ("body", (5, 13, 3)), "tail": ("body", (0, 4, 7)), "hat": ("head", (0, 26, -2)),
             "flame": ("head", (0, 18, -12))}
    return bones, [
        box("body", (-5.5, 2, -4), (11, 13, 11), scale_), box("body", (-3.5, 3, -4.6), (7, 11, 1), _band("e4f6ff", "bfe3f7")),
        box("root", (-6.5, 0, -5), (5, 4, 7), scale_), box("root", (1.5, 0, -5), (5, 4, 7), scale_), box("body", (-6.5, 8, -7), (3, 3, 5), scale_), box("body", (3.5, 8, -7), (3, 3, 5), scale_),
        box("head", (-5, 15, -7), (10, 10, 10), head), box("head", (-3.5, 15.6, -11), (7, 5, 4), snout), box("head", (-5, 25, -1), (2, 4, 2), horn), box("head", (3, 25, -1), (2, 4, 2), horn),
        box("hat", (-3, 25, -6), (6, 2, 5), _flat("ffffff")), box("hat", (-3.6, 27, -6.6), (7.2, 4, 6.2), _puffy("ffffff")),
        box("wing_r", (-15, 9, 3), (10, 9, 1), wing), box("wing_l", (5, 9, 3), (10, 9, 1), wing), box("tail", (-2, 2, 6), (4, 4, 9), scale_), box("tail", (-3, 2, 14), (6, 5, 2), horn),
        *(box("body", (-1, 13 - 4 * i, 7), (2, 3, 2), horn) for i in range(2)),
        box("flame", (-1.5, 15.8, -15), (3, 2.6, 4), _flat("ffb02a")), box("flame", (-2.4, 15, -19), (4.8, 4.2, 4), _flat("ff8a1c")),
    ]


PUFF_ANIMS = {"cook": {"length": 5.0, "step": 0.05, "bones": {
    "body": {"rotation": lambda t: (0, 0, 3 * S(t, 2.5)), "scale": lambda t: (1 + .1 * _up(t, .6, 1.5, 1.7, 1.9),) * 3}, "head": {"rotation": lambda t: (-18 * _up(t, .6, 1.5, 1.7, 1.9) + 14 * _up(t, 1.7, 1.9, 3.2, 3.6), 10 * S(t, 5) * (t < .6 or t > 3.6), 0)},
    "wing_r": {"rotation": lambda t: (0, 0, 20 * S(t, .5))}, "wing_l": {"rotation": lambda t: (0, 0, -20 * S(t, .5))}, "tail": {"rotation": lambda t: (0, 22 * S(t, 1.25), 0)},
    "flame": {"scale": lambda t: (max(.01, _up(t, 1.8, 2.0, 3.1, 3.3) * (1 + .2 * S(t, .2))),) * 3}}}}

MOBS = {
    TOASTY: {"short": "toasty", "name": "Toasty", "model": toasty_model, "looks": [0], "anims": TOASTY_ANIMS, "size": (0.8, 1.6), "bounds": (4, 5), "animate": ["toast"], "friend": True},
    GINGER: {"short": "ginger", "name": "Ginger", "model": ginger_model, "looks": [0], "anims": GINGER_ANIMS, "size": (0.8, 2.1), "bounds": (4, 5), "animate": ["bake"], "friend": True},
    PUFF: {"short": "puff_dragon", "name": "Puff", "model": puff_model, "looks": [0], "anims": PUFF_ANIMS, "size": (0.9, 1.7), "bounds": (5, 5), "animate": ["cook"], "friend": True},
}


# ================================================================ counters
def toast_boxes():
    """A ring of stones, pretend flames, and two marshmallows on sticks leaning over them."""
    out = W.fire_boxes()
    for a, c in ((-24, "ffffff"), (24, "f0c070")):
        t = {"rotation": [0, 0, a], "pivot": [0, 0, -5]}
        out += [{"origin": (-.5, 0, -6), "size": (1, 13, 1), "paint": wood("8a6238"), **t}, {"origin": (-1.8, 11, -7.2), "size": (3.6, 3.6, 3.6), "paint": _mallow(c, "e0b080"), **t}]
    return out


def ginger_boxes():
    def front(f, x, y, w, h):
        if f == "front" and (y in (0, h - 1)) and x % 2 == 0:
            return hexc("fff6ea")
        if f == "front" and 3 < y < 8 and x % 5 in (1, 2, 3):
            return hexc(["ff6fa5", "3fae4a", "3f8ff0"][x // 5 % 3]) if y in (5, 6) or x % 5 == 2 else _gingery(1, False)(f, x, y, w, h)
        return _gingery(1, False)(f, x, y, w, h)
    out = [{"origin": (-8, 0, -6), "size": (16, 11, 12), "paint": front}, {"origin": (-8, 11, -7), "size": (16, 1.5, 14), "paint": snowy(2)}, {"origin": (-6.5, 12.5, -5), "size": (8, .6, 8), "paint": _flat("ffffff")}]
    man = [(-3.5, 14.8, -2, 3, 3), (-4, 13.1, -2, 4, 2)]
    out += [{"origin": (x, y, z), "size": (w, h, 1), "paint": _gingery(2)} for x, y, z, w, h in man]
    out += [{"origin": (-6, 13.1, 0), "size": (3, 1, 3), "paint": _flat("ffd23f")}, {"origin": (-2, 13.1, .4), "size": (3, 1, 2.6), "paint": _flat("ff8aa8")}]
    return out + [{"origin": (3, 12.5, -3), "size": (4, 6, 4), "paint": lambda f, x, y, w, h: hexc(["ff6fa5", "ffd23f", "3fae4a", "3f8ff0"][(x + 2 * y) % 4])}, {"origin": (2.6, 18.5, -3.4), "size": (4.8, 1, 4.8), "paint": _flat("e8463c")}]


def noodle_boxes():
    red = lambda f, x, y, w, h: hexc("ffd23f") if f in SIDES and y in (1, h - 2) else shade(hexc("c8302a"), -14 if (x + y) % 6 == 0 else 0)
    noodles = lambda f, x, y, w, h: hexc("ffe9a0") if (x + (y // 2)) % 2 else hexc("f0c860")
    out = [{"origin": (-8, 0, -6), "size": (16, 11, 12), "paint": red}, {"origin": (-8, 11, -7), "size": (16, 1.5, 14), "paint": _planks("5a2a20")}]
    for x, z, c in ((-6.5, -5, "ffffff"), (1, -4, "3f8ff0")):
        out += [{"origin": (x, 12.5, z), "size": (6, 3, 6), "paint": _band(c, "ffd23f")}, {"origin": (x + .6, 15.3, z + .6), "size": (4.8, 1, 4.8), "paint": noodles},
                {"origin": (x + 3.6, 15.5, z + 2), "size": (.6, 5, .6), "paint": wood("c98f52"), "rotation": [18, 0, -14], "pivot": [x + 3.6, 15.5, z + 2]}, {"origin": (x + 4.6, 15.5, z + 2.6), "size": (.6, 5, .6), "paint": wood("c98f52"), "rotation": [18, 0, -14], "pivot": [x + 4.6, 15.5, z + 2.6]}]
    return out


# ================================================================ pictures
PAL = {**W.PAL, "K": "26262c", "k": "4a4048", "D": "b5713a", "d": "8a5228", "I": "fff6ea", "U": "ffe9a0", "u": "f0c860", "J": "6fc4f0", "j": "e4f6ff", "H": "c98030", "h": "f0c070"}
PICTURES = {
    "marshmallows": ["................", ".....WWWWW......", ".....WWWWw......", ".....WWWww......", ".....hhhhh......", ".....hhhHh......", ".....hhHHh......", ".....CCCCC......",
                     ".....CCCCC......", ".......L........", "...O...L...O....", "...OO..L..OO....", "..OYYO.LO.YYO...", "..OYYYOLOYYYO...", ".AATTTTTTTTTAA..", "..AA.AA.AA.AA..."],
    "gingerbread": ["................", ".......R........", "......WWW.......", ".....WWWWW......", "....WWDDDWW.....", "...WWDDPDDWW....", "..WWDDDDDDDWW...", ".WWDDDDDDDDDWW..",
                    "..DIDIDIDIDID...", "..DDYYDDDYYDD...", "..DDYYdddYYDD...", "..DDDDdddDDDD...", "..DRDDdddDDGD...", "..DDDDdddDDDD...", ".WWWWWWWWWWWWW..", "................"],
    "noodles": ["..........L..L..", ".........L..L...", "........L..L....", "...UUUUL..LUU...", "..UuUuUuUuUuUu..", ".RRRRRRRRRRRRRR.", ".RYRRYRRYRRYRRR.", "..RRRRRRRRRRRR..",
                "...RRRRRRRRRR...", "....JJ....JJ....", "...JJJJJJJJJJ...", "..JJWNJJJJWNJJ..", "..JJNNJJJJNNJJ..", "...jjjjjjjjjj...", "...jNjjRRjjNj...", "................"],
}


def icon(key):
    return outline(grid(PICTURES[key], PAL))


def treat_icon(ident):
    if ident in MARSH:
        a, b, c = [("W", "w", "W"), ("h", "H", "U"), ("K", "k", "k")][MARSH.index(ident)]
        rows = ["................", ".......AAAA.....", "......CAAAAA....", "......AAAAAB....", ".....CAAAABB....", ".....AAAAABB....", ".....AAAABB.....", "......BBBB......",
                ".....L..........", "....L...........", "...L............", "..L.............", ".L..............", "................", "................", "................"]
        return outline(grid([r.replace("A", a).replace("B", b).replace("C", c) for r in rows], PAL))
    if ident == COOKIES[0]:
        return outline(grid(["................", "......DDDD......", ".....DDDDDD.....", ".....DNDDND.....", ".....DDDDDD.....", ".....DDIIDD.....", "......DDDD......", "..DDDDDRRDDDDD..",
                             "..IDDDDDDDDDDI..", "......DGGD......", "......DDDD......", ".....DDDDDD.....", "....DDD..DDD....", "....III..III....", "....DDD..DDD....", "................"], PAL))
    if ident == COOKIES[1]:
        return outline(grid(["................", ".......DD.......", ".......DD.......", "......DIID......", "......DYYD......", ".DDDDDIYYIDDDDD.", "..DIIIYYYYIIID..", "...DDYYYYYYDD...",
                             "....DIYYYYID....", "....DYYYYYYD....", "...DIYYDDYYID...", "...DYIDDDDIYD...", "..DDDD....DDDD..", "..DD........DD..", "................", "................"], PAL))
    if ident == COOKIES[2]:
        return outline(grid(["................", "................", "...DDDD..DDDD...", "..DIIIIDDIIIID..", ".DIPPPPIIPPPPID.", ".DIPWPPPPPPPPID.", ".DIPPPPPPPPPPID.", ".DIPPPPPPPPPPID.",
                             "..DIPPPPPPPPID..", "...DIPPPPPPID...", "....DIPPPPID....", ".....DIPPID.....", "......DIID......", ".......DD.......", "................", "................"], PAL))
    bowl, top = [("B", "W"), ("O", "R"), ("R", "K")][NOODLES.index(ident)]
    flame = ["....O...O...O...", "...OYO.OYO.OYO.."] if ident == NOODLES[2] else ["..........L..L..", ".........L..L..."]
    return outline(grid(flame + ["........L..L....", "...UUUUUUUUUU...", "..UuUuUuUuUuUu..", "..uUuUuUuUuUuU..", ".AAAAAAAAAAAAAA.", ".ACCACCACCACCAA.", "..AAAAAAAAAAAA..", "..AAAAAAAAAAAA..",
                                 "...AAAAAAAAAA...", "....AAAAAAAA....", ".....AAAAAA.....", "................", "................", "................"], {**PAL, "A": PAL[bowl], "C": PAL[top]}))


def build(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    blocks.add(pack, TOAST_FIRE, "Toasting Fire", toast_boxes(), turn=True, category="none", light=14, components=tap)
    blocks.add(pack, GINGER_BAR, "Gingerbread Counter", ginger_boxes(), turn=True, category="none", components=tap)
    blocks.add(pack, NOODLE_BAR, "Noodle Counter", noodle_boxes(), turn=True, category="none", components=tap)
    for ident in MARSH + COOKIES + NOODLES:
        food = pack.food(8 if ident in NOODLES else 6 if ident == MARSH[1] else 4, saturation=0.5, seconds=1.4, always=True)
        pack.item(ident, NAMES[ident], icon=treat_icon(ident), stack=16, components=food)
    for ident, m in MOBS.items():
        W.build_mob(pack, ident, m)
