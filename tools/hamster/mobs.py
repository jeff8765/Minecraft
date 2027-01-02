"""The add-on's creatures: the hamsters (hamster:pet) and the guards (the same model with a helmet or a mask), the hamster wheel
(hamster:wheel), and the robbers (hamster:robber: the Water Park's people in the clothes of its robbers). None has a game brain: the scripts
move them. The model's front is -z."""
import json
import math

from functools import cache
from PIL import Image

from ocean import restaurant_models as rm
from ocean import workers_gen as wg
from park import people
from park.common import hexc, shade

from .rules import ANOMALIES, GUARDS, HAMSTERS, MAN_POSES, ODD_ITEMS, POSES, ROBBERS

LOOKS = [*HAMSTERS, *GUARDS, *[a for a in ANOMALIES if a["tell"] == "color"]]                  # look number -> how it is painted (new ones: at the end of HAMSTERS moves the guards: scripts set looks again)
C, B = wg._cube, wg._bone
SPIN = 1.0                                    # seconds for a wheel to turn once


# ================================================================ the hamster
def hamster_bones():
    b = []
    B(b, "root", None, (0, 0, 0))
    B(b, "body", "root", (0, 5, 3), cubes=[C((-6, 1.5, -5), (12, 10, 12), "body"), C((-5, 2.5, 7), (10, 7, 1.5), "body"), C((-4.5, 11.5, -3.5), (9, 1, 9), "body")])
    B(b, "tail", "body", (0, 5, 8), cubes=[C((-1, 4.5, 8), (2, 2, 1.5), "pink")])
    B(b, "head", "body", (0, 7, -4), cubes=[C((-5, 3, -10), (10, 8.5, 7), "head"), C((-3, 3.5, -11.5), (6, 4, 2), "snout"), C((-.8, 6.2, -12), (1.6, 1.2, .8), "nose"), C((-1, 2.6, -11), (2, 1.2, .6), "tooth"),
                                            C((-6.2, 3, -9), (2, 4.6, 5), "cheek"), C((4.2, 3, -9), (2, 4.6, 5), "cheek")])
    B(b, "ear_r", "head", (-3.6, 11, -6), (0, 0, -14), [C((-5.6, 10.6, -6.5), (3.4, 3.6, 1), "ear")])
    B(b, "ear_l", "head", (3.6, 11, -6), (0, 0, 14), [C((2.2, 10.6, -6.5), (3.4, 3.6, 1), "ear")])
    for side, x in (("r", -4.4), ("l", 1.9)):
        B(b, f"arm_{side}", "body", (x + 1.2, 3, -4), cubes=[C((x, 0, -5.4), (2.5, 3, 2.8), "paw")])
        B(b, f"leg_{side}", "body", (x + 1.2, 3, 5), cubes=[C((x - .4, 0, 2.6), (3, 3, 4), "paw")])
    B(b, "phone", "head", (0, 3, -12), cubes=[C((-2.4, -2.6, -12.6), (4.8, 7, 1), "phone")])
    B(b, "snack", "head", (0, 3, -12), cubes=[C((-1.6, .6, -13.4), (3.2, 3, 2), "snack")])
    # what they ride: a go-kart, a board on little wheels; and a cape
    B(b, "kart", "root", (0, 0, 0), cubes=[C((-7, 1.6, -11), (14, 2, 23), "kart"), C((-7, 3.6, 6), (14, 5, 6), "kart"), C((-6, 3.6, -13), (12, 2.6, 5), "kart"), C((-8, 1.4, -14), (16, 2, 1.6), "bumper"), C((-1, 6, -12), (2, 3, 1), "tyre"), C((-3, 8, -11.6), (6, 1.4, 1.4), "bumper"),
                                              *[C((x, 0, z), (2.4, 5, 5), "tyre") for x in (-9, 6.6) for z in (-10, 6)]])
    B(b, "board", "root", (0, 0, 0), cubes=[C((-4.5, 1.6, -13), (9, 1.4, 26), "board"), *[C((x, 0, z), (1.6, 1.8, 1.8), "tyre") for x in (-3.6, 2) for z in (-9, 7)]])
    B(b, "cape", "body", (0, 11.5, -3), cubes=[C((-5.5, 11.9, -3), (11, .8, 15), "cape")])
    # bubbles in the bath, long fur, guards' things
    foam = [((-4, 12, -2), (5, 2.5, 5)), ((0, 12.4, 1), (4.5, 3, 4.5)), ((-6.8, 7, 0), (1.6, 4, 4)), ((5.2, 6, -3), (1.6, 4, 5)), ((-2, 11, -9), (4, 3, 4))]
    B(b, "foam", "body", (0, 12, 0), cubes=[C(o, s, "foam") for o, s in foam])
    B(b, "fur", "body", (0, 6, 0), cubes=[C((-7.2, 1, -4), (1.6, 8, 11), "fur"), C((5.6, 1, -4), (1.6, 8, 11), "fur"), C((-3, 11.6, -9), (6, 2.6, 5), "fur"), C((-5, 1.6, 8), (10, 7, 1.6), "fur")])
    B(b, "helmet", "head", (0, 11, -6), cubes=[C((-5.4, 9, -10.4), (10.8, 3.4, 7.8), "steel"), C((-.8, 5.6, -10.6), (1.6, 3.6, .8), "steel"), C((-1, 12.4, -9), (2, 3.6, 6), "plume")])
    B(b, "armor", "body", (0, 5, 0), cubes=[C((-6.4, 3, -4), (12.8, 9, 6), "steel")])
    B(b, "mask", "head", (0, 9, -6), cubes=[C((-5.3, 8.6, -10.3), (10.6, 2.2, 7.4), "mask"), C((-1.4, 8, -3.2), (1.2, 2, 4.4), "mask"), C((.6, 7.4, -3.2), (1.2, 2, 3.4), "mask")])
    B(b, "crown", "head", (0, 11, -6), cubes=[C((-3, 11.2, -9), (6, 1.6, 6), "crown"), *[C((x, 12.8, z), (1.2, 1.6, 1.2), "crown") for x in (-3, -.6, 1.8) for z in (-9, -4.2)]])
    # what only an anomaly has (ODD_ITEMS)
    B(b, "sword", "head", (0, 4, -12), (0, 0, 8), [C((1.5, 3.3, -12.7), (11, 2.2, 1), "blade"), C((.4, 1.8, -13), (1.2, 5.2, 1.6), "guard"), C((-4, 3.8, -12.7), (4.4, 1.2, 1), "hilt")])
    B(b, "tnt", "body", (0, 12.5, 1), cubes=[C((-4, 12.5, -2), (8, 8, 8), "tnt"), C((-.5, 20.5, 1.5), (1, 2, 1), "fuse")])
    B(b, "fish", "head", (0, 4, -12), (0, 0, -6), [C((-5, 2.6, -13), (8, 3.4, 1.6), "fish"), C((3, 2, -12.7), (2, 4.6, 1), "fin"), C((-2.6, 6, -12.7), (3, 1, 1), "fin")])
    B(b, "cone", "head", (0, 11.5, -6), cubes=[C((-4, 11.5, -9.6), (8, 1, 7), "cone"), C((-2.5, 12.5, -8.6), (5, 2.5, 5), "cone"), C((-1.75, 15, -7.85), (3.5, 2.5, 3.5), "cone"), C((-1, 17.5, -7.1), (2, 2, 2), "cone")])
    B(b, "bag", "body", (0, 12.5, 1), cubes=[C((-4, 12.5, -2.5), (8, 6.5, 7), "bag"), C((-1.5, 19, -.5), (3, 1, 3), "string"), C((-2.5, 20, -1.5), (5, 1.5, 5), "bag")])
    B(b, "glasses", "head", (0, 8, -10), cubes=[C((-5.3, 6.4, -10.9), (4.7, 3.6, .9), "lens"), C((.6, 6.4, -10.9), (4.7, 3.6, .9), "lens"), C((-.6, 8, -10.9), (1.2, 1, .9), "frame"), C((-5.5, 8.4, -10), (.6, 1, 5), "frame"), C((4.9, 8.4, -10), (.6, 1, 5), "frame")])
    return b


EXTRA = {"fur": ["fluffy"], "helmet": ["knight"], "armor": ["knight"], "mask": ["ninja"], "crown": ["royal"]}
RAIN = ["ff5a5a", "ff9f3a", "ffe04a", "5fd06a", "4fa8f0", "b07ae8"]


FURRY = {"body", "head", "snout", "nose", "tooth", "cheek", "ear", "paw", "pink"}


def odd_filter(kind, k, x, y, z):
    """The colors of an anomaly: what was painted there, and what went wrong with it."""
    if kind == "gray":
        g = int(.3 * k[0] + .59 * k[1] + .11 * k[2])
        return (g, g, g, k[3])
    if kind == "negative":
        return (255 - k[0], 255 - k[1], 255 - k[2], k[3])
    if kind == "missing":
        return hexc("f800f8" if (math.floor(x / 3) + math.floor(y / 3) + math.floor(z / 3)) % 2 else "101010")
    if kind == "static":
        g = int(40 + 215 * wg.speck(x, y, z, 31))
        return (g, g, g, k[3])
    return k


def coat(look, dirty=False):
    main, belly, mark = hexc(look["main"]), hexc(look["belly"]), hexc(look.get("mark", look["main"]))
    pat = look["pattern"]
    ride = hexc(["e8463c", "3f9be8", "4faa3a", "f0a020", "b07ae8", "ff6fb5"][sum(map(ord, look["key"])) % 6])      # (the color of its go-kart and its board)

    def fur(part, face, x, y, z):
        k = main
        if pat == "rainbow":
            k = hexc(RAIN[int((z + 12) // 3.4) % 6])
        if pat == "gold" and wg.speck(x, y, z, 9) > .86:
            k = hexc("fff6c0")
        if pat == "spots" and wg.speck(math.floor(x / 3), math.floor(y / 3), math.floor(z / 3), 7) < .3:
            k = mark
        if pat in ("stars", "seeds") and wg.speck(x, y, z, 21) > .93:
            k = mark
        if pat == "stripe" and face == "top" and abs(x) < 1.4 and part == "body":
            k = mark
        if pat == "panda" and part == "body" and -5 < z < 0:
            k = mark
        if pat == "fluffy" and math.floor(x * 1.3 + z + y) % 3 == 0:
            k = mark
        if pat != "plain" and (y < 4.4 and part == "body" or part == "head" and y < 4.6):
            k = belly
        return k

    def colour(part, face, x, y, z):
        k = plain(part, face, x, y, z)
        return odd_filter(look["filter"], k, x, y, z) if look.get("filter") and part in FURRY else k

    def plain(part, face, x, y, z):
        if part in ("pink", "nose"):
            k = hexc("f08aa0" if part == "nose" else "f3b3b0")
        elif part == "tooth":
            k = hexc("fffbe8")
        elif part == "snack":
            k = hexc("ffd23f") if wg.speck(x, y, z, 2) > .25 else hexc("f0a81f")
        elif part == "phone":
            edge = abs(x) > 1.8 or y < -1.8 or y > 3.6
            k = hexc("26262c") if edge else hexc("8fe0ff") if face == "back" else hexc("ff6fb5") if face == "front" and wg.speck(x, y, z, 2) > .1 else hexc("26262c")
        elif part == "kart":
            k = hexc("fbfbf4") if abs(x) < 1.6 else ride
        elif part == "board":
            k = hexc("ffd23f") if math.floor((z + 13) / 4) % 3 == 0 else ride
        elif part == "cape":
            k = hexc("ffd23f") if abs(x) < 2 and 2 < z < 6 else hexc("d8262c")
        elif part == "tyre":
            k = hexc("26262c") if abs(y - 2.5) > 1 or face not in ("left", "right") else hexc("b9c0ca")
        elif part == "bumper":
            k = hexc("b9c0ca")
        elif part == "foam":
            k = hexc("ffffff") if wg.speck(x, y, z, 3) > .3 else hexc("d4efff")
        elif part == "steel":
            k = hexc("b9c0ca") if wg.speck(x, y, z, 5) > .15 else hexc("8d96a3")
        elif part == "plume":
            k = hexc("e8463c")
        elif part == "mask":
            k = hexc("c62828")
        elif part == "crown":
            k = hexc("e8463c") if 13 < y < 13.6 else hexc("ffdf5a")
        elif part == "blade":
            k = hexc("3fe0d8") if y > 4.3 else hexc("1f9f9c")
        elif part == "guard":
            k = hexc("167a78")
        elif part == "hilt":
            k = hexc("6b4a2c")
        elif part == "tnt":
            k = hexc("db3b22") if not 15 <= y < 18 else hexc("26262c") if face not in ("top", "bottom") and y > 15.6 and y < 17.4 and int(math.floor((x + z) * 1.0)) % 3 else hexc("f4f4ee")
            if face == "top":
                k = hexc("c9a27a") if (math.floor(x) + math.floor(z)) % 2 else hexc("db3b22")
        elif part == "fuse":
            k = hexc("d8d8d0") if y < 21.6 else hexc("ffb23f")
        elif part == "fish":
            k = hexc("17141c") if x < -3.4 and 4.4 <= y < 5.4 else hexc("ffb27a") if y < 3.6 else hexc("ff7a2f") if math.floor(x) % 3 else hexc("fbfbf4")
        elif part == "fin":
            k = hexc("d85a18")
        elif part == "cone":
            k = hexc("fbfbf4") if 13.6 <= y < 15 or 16.4 <= y < 17.5 else hexc("ff7414")
        elif part == "bag":
            k = hexc("c9a566")
            if face in ("left", "right", "front", "back"):
                a = z - 1 if face in ("left", "right") else x
                if abs(a) < .8 and 13 <= y < 18.4 or abs(a) < 2 and int(math.floor(y)) in (14, 16, 17):
                    k = hexc("2f8f3a")
        elif part == "string":
            k = hexc("7a4a22")
        elif part == "lens":
            edge = abs(abs(x) - 2.95) > 1.6 or y < 7 or y > 9.4
            k = hexc("fbfbf4") if edge else hexc("e8302c") if x < 0 else hexc("28b8e8")
        elif part == "frame":
            k = hexc("fbfbf4")
        elif part == "paw":
            k = hexc("f3b3b0") if y < 1.2 else (mark if pat == "panda" else main)
        elif part == "ear":
            k = hexc("f3b3b0") if face == "front" and abs(abs(x) - 3.9) < 1.1 and y < 13.4 else (mark if pat in ("panda", "stripe") else shade(main, -14))
        elif part in ("snout", "cheek"):
            k = belly if pat != "plain" else main
        elif part == "fur":
            k = mark if math.floor(z + x) % 2 else main
            if y < 2.4 and math.floor(z) % 2:
                return (0, 0, 0, 0)
        else:
            k = fur(part, face, x, y, z)
        if part == "head" and face == "front":
            ax = abs(x)
            if pat == "panda" and math.hypot(ax - 3, y - 8) < 1.9:
                k = mark
            if 2 <= ax < 4 and 7 <= y < 9.4 and look.get("eyes"):
                return hexc(look["eyes"])
            if 2 <= ax < 4 and 7 <= y < 9.4:                               # big shiny eyes
                k = hexc("17141c") if not (ax > 3 and y > 8.4) else hexc("ffffff")
                return k
        if dirty and part in ("body", "head", "paw", "fur", "cheek") and wg.speck(math.floor(x / 1.6), math.floor(y / 1.6), math.floor(z / 1.6), 77) < (.5 if y < 6 else .28):
            k = hexc("6b4a2c")
        return shade(k, wg.LIGHT[face] + (wg.speck(x, y, z, 1) - .5) * (4 if part in ("steel", "snack") else 9))
    return colour


sin = lambda t, L, a=1.0, ph=0.0: a * math.sin(2 * math.pi * t / L + ph)


def scurry(L, swing):
    """Little legs, very fast."""
    return {"arm_r": {"rotation": lambda t: (sin(t, L, swing), 0, 0)}, "arm_l": {"rotation": lambda t: (sin(t, L, -swing), 0, 0)},
            "leg_r": {"rotation": lambda t: (sin(t, L, -swing), 0, 0)}, "leg_l": {"rotation": lambda t: (sin(t, L, swing), 0, 0)}}


def hamster_anims():
    out = {}
    out["stand"] = {"length": 3.0, "step": .1, "bones": {"body": {"scale": lambda t: (1, 1 + sin(t, 1.0, .015), 1)}, "head": {"rotation": lambda t: (sin(t, 3, 5), sin(t, 3, 14, 1), 0)},
                                                      "ear_r": {"rotation": lambda t: (0, 0, sin(t, .6, 6) if t < .6 else 0)}}}
    out["walk"] = {"length": .4, "step": .05, "bones": {**scurry(.4, 42), "body": {"position": lambda t: (0, abs(sin(t, .4, .6)), 0), "rotation": lambda t: (0, 0, sin(t, .4, 3))}, "head": {"rotation": lambda t: (sin(t, .4, 3), 0, 0)}}}
    out["run"] = {"length": .24, "step": .03, "bones": {**scurry(.24, 60), "body": {"position": lambda t: (0, abs(sin(t, .24, 1)), 0), "rotation": lambda t: (sin(t, .24, 4), 0, 0)}}}
    # sitting up on the hind legs, a snack in both paws, nibbling very fast
    up = {"body": {"rotation": (-48, 0, 0), "position": (0, 1.5, 0)}, "arm_r": {"rotation": (40, 0, 0)}, "arm_l": {"rotation": (40, 0, 0)}, "leg_r": {"rotation": (48, 0, 0)}, "leg_l": {"rotation": (48, 0, 0)}}
    out["eat"] = {"length": .6, "step": .05, "bones": {**up, "head": {"rotation": lambda t: (40 + sin(t, .2, 5), 0, 0)}}}
    out["sit"] = {"length": 4.0, "step": .1, "bones": {**up, "head": {"rotation": lambda t: (42 + sin(t, 1.0, 2), sin(t, 4, 18), 0)}}}
    out["text"] = {"length": 1.2, "step": .05, "bones": {**up, "head": {"rotation": lambda t: (46 + sin(t, 1.2, 2), 0, 0)}, "arm_r": {"rotation": lambda t: (34 + sin(t, .2, 6), 0, 0)}, "arm_l": {"rotation": lambda t: (34 - sin(t, .2, 6), 0, 0)}}}
    out["sleep"] = {"length": 2.4, "step": .1, "bones": {"body": {"position": (0, -1.4, 0), "scale": lambda t: (1.04 + sin(t, 2.4, .03), .9 + sin(t, 2.4, .05), 1)}, "head": {"rotation": (16, 24, 8), "position": (0, -1, 2)},
                                                          "arm_r": {"rotation": (-60, 0, 0)}, "arm_l": {"rotation": (-60, 0, 0)}}}
    out["bath"] = {"length": .8, "step": .05, "bones": {"body": {"rotation": lambda t: (-20, 0, sin(t, .8, 9)), "position": (0, .5, 0)}, "arm_r": {"rotation": lambda t: (-70 + sin(t, .4, 40), 0, 0)}, "arm_l": {"rotation": lambda t: (-70 - sin(t, .4, 40), 0, 0)},
                                                         "head": {"rotation": lambda t: (18, sin(t, .8, 20), 0)}, "foam": {"scale": lambda t: (1 + sin(t, .4, .06),) * 3}}}
    out["dance"] = {"length": 1.2, "step": .05, "bones": {"root": {"rotation": lambda t: (0, 360 * t / 1.2, 0), "position": lambda t: (0, 3 * abs(sin(t, .6)), 0)}, "body": {"rotation": lambda t: (-42, 0, sin(t, .6, 10)), "position": (0, 1.5, 0)},
                                                           "arm_r": {"rotation": lambda t: (-80 + sin(t, .3, 25), 0, 0)}, "arm_l": {"rotation": lambda t: (-80 - sin(t, .3, 25), 0, 0)}, "leg_r": {"rotation": (42, 0, 0)}, "leg_l": {"rotation": (42, 0, 0)}, "head": {"rotation": (34, 0, 0)}}}
    out["dig"] = {"length": .3, "step": .03, "bones": {"body": {"rotation": lambda t: (12, sin(t, .3, 4), 0)}, "arm_r": {"rotation": lambda t: (sin(t, .3, 70), 0, 0)}, "arm_l": {"rotation": lambda t: (sin(t, .3, -70), 0, 0)}, "head": {"rotation": (14, 0, 0)}}}
    out["swim"] = {"length": 1.0, "step": .05, "bones": {**scurry(.5, 50), "body": {"position": lambda t: (0, sin(t, 1.0, 1.2), 0), "rotation": lambda t: (-10, 0, sin(t, 1.0, 6))}}}
    out["float"] = {"length": 6.0, "step": .1, "bones": {"root": {"position": lambda t: (0, sin(t, 3, 4), 0)}, "body": {"rotation": lambda t: (360 * t / 6, sin(t, 6, 20), 0)}, "arm_r": {"rotation": (-60, 0, 20)}, "arm_l": {"rotation": (-60, 0, -20)}}}
    out["happy"] = {"length": .6, "step": .03, "bones": {"root": {"position": lambda t: (0, 6 * abs(sin(t, 1.2)), 0)}, "body": {"rotation": lambda t: (-18, 0, sin(t, .6, 5))}, "arm_r": {"rotation": (-60, 0, 0)}, "arm_l": {"rotation": (-60, 0, 0)}, "head": {"rotation": (12, 0, 0)}}}
    out["scared"] = {"length": .2, "step": .025, "bones": {"body": {"position": lambda t: (sin(t, .1, .5), -1, 0), "rotation": (6, 0, 0)}, "ear_r": {"rotation": (30, 0, -20)}, "ear_l": {"rotation": (30, 0, 20)}, "head": {"rotation": (8, 0, 0)}}}
    out["carried"] = {"length": .5, "step": .04, "bones": {**scurry(.25, 55), "body": {"rotation": lambda t: (0, sin(t, .5, 12), sin(t, .5, 10))}, "head": {"rotation": lambda t: (-14, sin(t, .5, 24), 0)}}}
    out["bonk"] = {"length": .5, "step": .04, "bones": {"body": {"rotation": lambda t: (-50 + 55 * abs(sin(t, 1.0)), 0, 0)}, "arm_r": {"rotation": lambda t: (-120 * abs(sin(t, .5)), 0, 0)}, "arm_l": {"rotation": lambda t: (-120 * abs(sin(t, .5, 1, 1.5)), 0, 0)}}}
    out["drive"] = {"length": .4, "step": .04, "bones": {"root": {"position": lambda t: (0, .3 * abs(sin(t, .2)), 0)}, **up, "body": {"rotation": (-40, 0, 0), "position": (0, 4.2, 1.5)}, "head": {"rotation": lambda t: (34 + sin(t, .2, 1.5), 0, sin(t, .4, 3))}, "arm_r": {"rotation": lambda t: (-20 + sin(t, .4, 8), 0, 0)}, "arm_l": {"rotation": lambda t: (-20 - sin(t, .4, 8), 0, 0)},
                                                         "ear_r": {"rotation": lambda t: (34, 0, sin(t, .2, 6))}, "ear_l": {"rotation": lambda t: (34, 0, sin(t, .2, 6))}}}
    out["board"] = {"length": 1.2, "step": .05, "bones": {"root": {"rotation": lambda t: (0, 0, sin(t, 1.2, 5))}, "body": {"position": (0, 3, 0), "rotation": lambda t: (-8, 24, sin(t, 1.2, 8, 1))}, "head": {"rotation": lambda t: (8, -24 + sin(t, 1.2, 6), 0)}, "arm_r": {"rotation": lambda t: (-20, 0, 60 + sin(t, .6, 14))}, "arm_l": {"rotation": lambda t: (-20, 0, -60 + sin(t, .6, 14))}}}
    out["fly"] = {"length": 1.0, "step": .05, "bones": {"body": {"position": lambda t: (0, sin(t, 1.0, .8), 0), "rotation": lambda t: (-6, 0, sin(t, 1.0, 6))}, "head": {"rotation": (4, 0, 0)}, "arm_r": {"rotation": (-86, 0, 0)}, "arm_l": {"rotation": (-86, 0, 0)}, "leg_r": {"rotation": lambda t: (70 + sin(t, .5, 8), 0, 0)}, "leg_l": {"rotation": lambda t: (70 - sin(t, .5, 8), 0, 0)}, "cape": {"rotation": lambda t: (14 + sin(t, .5, 9), 0, sin(t, 1.0, 5))},
                                                       "ear_r": {"rotation": (30, 0, 0)}, "ear_l": {"rotation": (30, 0, 0)}}}
    assert set(out) == set(POSES)
    return out


HAMSTER_SHOW = {"kart": lambda look, pose: pose == "drive", "board": lambda look, pose: pose == "board", "cape": lambda look, pose: pose == "fly", "phone": lambda look, pose: pose == "text", "snack": lambda look, pose: pose == "eat", "foam": lambda look, pose: pose == "bath"}


def hamster_hidden(look, pose, item=None):
    return {i for i in ODD_ITEMS if i != item} | {b for b, keys in EXTRA.items() if look["key"] not in keys} | {b for b, test in HAMSTER_SHOW.items() if not test(look, pose)}


# ================================================================ the wheel (its open side: -x)
WHEEL_R, WHEEL_Y, WHEEL_W = 17.0, 19.0, 15.0


def wheel_bones():
    b = []
    B(b, "base", None, (0, 0, 0), cubes=[C((8.2, 0, -10), (2, 2, 20), "stand"), C((8.4, 0, -1.5), (1.6, 19, 3), "stand"), C((-9, 0, -12), (18, 1, 3), "stand"), C((-9, 0, 9), (18, 1, 3), "stand")])
    B(b, "ring", None, (0, WHEEL_Y, 0), cubes=[C((7.4, WHEEL_Y - 1.5, -1.5), (1.4, 3, 3), "hub")])
    for i in range(16):
        B(b, f"seg{i}", "ring", (0, WHEEL_Y, 0), (22.5 * i, 0, 0), [C((-WHEEL_W / 2, WHEEL_Y - WHEEL_R - 1, -3.5), (WHEEL_W, 1, 7), f"tread{i % 2}")] + ([C((7, WHEEL_Y - WHEEL_R, -.7), (.8, WHEEL_R, 1.4), "spoke")] if i % 4 == 0 else []))
    return b


def wheel_colour(part, face, x, y, z):
    k = {"stand": "f4f4ee", "hub": "ffd23f", "tread0": "3f9be8", "tread1": "ffd23f", "spoke": "ff6fb5"}[part]
    if part.startswith("tread") and face == "top" and math.floor(z) % 2:
        return shade(hexc(k), -24)
    return shade(hexc(k), wg.LIGHT[face])


# ================================================================ a bowling lane: a ball and ten pins (they stand toward -z)
PINS = [(4.4 * (i - row / 2), -30 - 4.4 * row) for row in range(4) for i in range(row + 1)]      # (x, z)
BALL_Z, BALL_R, THROW = 27.0, 4.5, 4.0           # two throws: THROW seconds each. The first one is a strike; after the second two pins still stand
LEFT = (6, 9)                                    # these two


def lane_bones():
    b = []
    B(b, "ball", None, (0, BALL_R, BALL_Z), cubes=[C((-3, 0, BALL_Z - 3), (6, 9, 6), "ball"), C((-4.5, 1.5, BALL_Z - 3), (9, 6, 6), "ball"), C((-3, 1.5, BALL_Z - 4.5), (6, 6, 9), "ball"), C((-4, .5, BALL_Z - 4), (8, 8, 8), "ball")])
    for i, (x, z) in enumerate(PINS):
        B(b, f"pin{i}", None, (x, 0, z), cubes=[C((x - 1.5, 0, z - 1.5), (3, 7, 3), "pin"), C((x - 1, 7, z - 1), (2, 2, 2), "neck"), C((x - 1.25, 9, z - 1.25), (2.5, 3, 2.5), "pin")])
    return b


def lane_colour(part, face, x, y, z):
    if part == "ball":
        k = hexc("3a2fd0") if wg.speck(x, y, z, 5) > .35 else hexc("7a5cff")
        if face == "top" and abs(x) < 2 and abs(z - BALL_Z) < 1:
            k = hexc("17141c")
        return shade(k, wg.LIGHT[face])
    return shade(hexc({"pin": "fbfbf4", "neck": "e8463c"}[part]), wg.LIGHT[face])


def lane_anims():
    """One loop of two throws. In each: a moment to aim, the ball rolls, the pins fly, everything is lifted and new pins come down."""
    AIM, HIT, GONE, DOWN = .5, 1.6, 2.7, 3.2
    mix = lambda a, b, k: a + (b - a) * max(0, min(1, k))
    end = -52.0

    def ball(t):
        k = t % THROW
        if k < AIM:
            return (0, 0, 0)
        if k < 2.0:
            return (0, 0, mix(0, end + 4 - BALL_Z, (k - AIM) / (2.0 - AIM)))
        return (0, 0, 0)

    def ball_size(t):
        k = t % THROW
        return (0, 0, 0) if 2.0 <= k < 3.4 else (mix(0, 1, (k - 3.4) / .3),) * 3 if k >= 3.4 else (1, 1, 1)

    def pin(i):
        x, z = PINS[i]
        hit = HIT - .35 + (-30 - z) * .012
        side = (1 if x > .1 else -1 if x < -.1 else (1 if i % 2 else -1))
        falls = lambda t: not (t % (2 * THROW) >= THROW and i in LEFT)

        def turn(t):
            k = t % THROW
            f = max(0, min(1, (k - hit) / .35))
            return (0, 0, 0) if not falls(t) or k >= GONE else (-80 * f, 0, side * (30 + 9 * (i % 4)) * f)

        def move(t):
            k = t % THROW
            if k >= GONE:
                return (0, mix(18, 0, (k - DOWN) / .5), 0)
            if not falls(t) or k < hit:
                return (0, 0, 0)
            f = min(1, (k - hit) / .45)
            return (side * (2 + i % 3) * f, 9 * f * (1 - f) * 2 + 1.4 * f, -min(5.0, 47 + z) * f)

        def size(t):
            k = t % THROW
            return (0, 0, 0) if GONE <= k < DOWN else (1, 1, 1)
        return {"rotation": turn, "position": move, "scale": size}
    return {"spin": {"length": 2 * THROW, "step": .1, "bones": {"ball": {"position": ball, "rotation": lambda t: (-ball(t)[2] / BALL_R * 57.3, 0, 0), "scale": ball_size}, **{f"pin{i}": pin(i) for i in range(10)}}}}


# ================================================================ robbers
MEN = [people.LOOKS[next(i for i, lk in enumerate(people.LOOKS) if lk["key"] == key)] for r in ROBBERS for key in r["looks"]]
UNSEEN = len(MEN)                            # a robber nobody can see


def man_hidden(look):
    hide = people.hidden(look)
    if look.get("kind") == "king":
        hide = (hide - {"party_crown"})
    return hide


def man_bones():
    bones = people.party_bones(rm.customer_bones())
    never = set.intersection(*(man_hidden(lk) for lk in MEN))
    bones = [b for b in bones if b["name"] not in never]
    names = {b["name"] for b in bones}
    assert all(b["parent"] is None or b["parent"] in names for b in bones)
    return bones


def man_anims():
    all_ = people.anims()
    out = {k: all_[k] for k in ("stand", "walk", "point", "sad", "grow")}
    out["carry"] = {**all_["walk"], "bones": {**all_["walk"]["bones"], "arm_r": {"rotation": (-168, 0, 8)}, "arm_l": {"rotation": (-168, 0, -8)}}}
    return out


# ================================================================ files
def _bool(tests):
    return " || ".join(tests) or "false"


def _write(pack, short, bones, skins, anims, poses, rc_show, client_more, width_bounds):
    h = skins[0].size[1]
    pack.json(pack.rp / f"models/entity/{short}.geo.json", rm._geometry(f"geometry.hamster.{short}", bones, wg.SKIN_W, h, width_bounds))
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    for i, img in enumerate(skins):
        img.save(folder / f"{short}_{i}.png")
    pack.json(pack.rp / f"animations/{short}.animation.json", rm._anim_file(f"animation.hamster.{short}.", anims))
    n = len(skins)
    tex = client_more.pop("skin", "0")
    pack.json(pack.rp / f"render_controllers/{short}.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {f"controller.render.hamster.{short}": {
        "arrays": {"textures": {"Array.skins": [f"Texture.skin{i}" for i in range(n)]}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[math.clamp({tex}, 0, {n - 1})]"], "part_visibility": [{"*": True}, *rc_show]}}})
    if poses:
        p = "q.property('hamster:pose')"
        states = {a: {"animations": [a], "blend_transition": .15, "transitions": [{o: f"{p} == {poses.index(o)}"} for o in poses if o != a]} for a in poses}
        pack.json(pack.rp / f"animation_controllers/{short}.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": {
            f"controller.animation.hamster.{short}": {"initial_state": poses[0], "states": states}}})
    pack.json(pack.rp / f"entity/{short}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"hamster:{short}", "materials": {"default": "entity_alphatest"}, "textures": {f"skin{i}": f"textures/park/entity/{short}_{i}" for i in range(n)},
        "geometry": {"default": f"geometry.hamster.{short}"}, "render_controllers": [f"controller.render.hamster.{short}"],
        "animations": {**{a: f"animation.hamster.{short}.{a}" for a in anims}, **({"moves": f"controller.animation.hamster.{short}"} if poses else {})}, **client_more}}})


def _behavior(pack, short, name, props, width, height, tap=None, stay=True, named=True):
    comp = {
        "minecraft:type_family": {"family": [f"hamster_{short}", "mob"]}, "minecraft:collision_box": {"width": width, "height": height}, "minecraft:health": {"value": 20, "max": 20},
        "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]}, "minecraft:fire_immune": {}, "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False}, "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True, "breathes_solids": True}, "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:nameable": {"always_show": named, "allow_name_tag_renaming": False}}
    if stay:
        comp["minecraft:persistent"] = {}
    ent = {"description": {"identifier": f"hamster:{short}", "is_spawnable": False, "is_summonable": True,
                           "properties": {f"hamster:{k}": {"type": "int", "range": [0, top], "default": 0, "client_sync": True} for k, top in props.items()}}, "components": comp}
    if tap:
        comp["minecraft:interact"] = {"interactions": [{"on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": "hamster:tapped", "target": "self"},
                                                         "interact_text": f"action.hamster.{short}", "swing": True}]}
        ent["events"] = {"hamster:tapped": {}}
        pack.lang(f"action.hamster.{short}", tap)
    pack.json(pack.bp / f"entities/{short}.json", {"format_version": "1.21.40", "minecraft:entity": ent})
    pack.lang(f"entity.hamster:{short}.name", name)


@cache                 # (takes seconds; nobody changes what it gives back)
def hamster_model():
    bones = hamster_bones()
    h = wg.layout(bones)
    return bones, [wg.paint(bones, h, coat(lk, dirty)) for lk in LOOKS for dirty in (False, True)]


def wheel_model():
    bones = wheel_bones()
    return bones, [wg.paint(bones, wg.layout(bones), wheel_colour)]


def lane_model():
    bones = lane_bones()
    return bones, [wg.paint(bones, wg.layout(bones), lane_colour)]


@cache                 # (takes seconds; nobody changes what it gives back)
def man_model():
    bones = man_bones()
    h = wg.layout(bones)
    skins = [wg.paint(bones, h, people._party_paint(lk, people.look_colour(lk))) for lk in MEN]
    return bones, [*skins, Image.new("RGBA", skins[0].size, (0, 0, 0, 0))]


def build(pack):
    look, pose = "q.property('hamster:look')", "q.property('hamster:pose')"
    bones, skins = hamster_model()
    show = [{b: _bool([f"{look} == {i}" for i, lk in enumerate(LOOKS) if lk["key"] in keys])} for b, keys in EXTRA.items()]
    show += [{"phone": f"{pose} == {POSES.index('text')}"}, {"snack": f"{pose} == {POSES.index('eat')}"}, {"foam": f"{pose} == {POSES.index('bath')}"}, {"kart": f"{pose} == {POSES.index('drive')}"}, {"board": f"{pose} == {POSES.index('board')}"}, {"cape": f"{pose} == {POSES.index('fly')}"}]
    show += [{b: f"q.property('hamster:item') == {i + 1}"} for i, b in enumerate(ODD_ITEMS)]
    _write(pack, "pet", bones, skins, hamster_anims(), POSES, show, {"skin": f"{look} * 2 + q.property('hamster:dirty')", "scripts": {"animate": ["moves"]}}, (3, 2.5, .7))
    _behavior(pack, "pet", "Hamster", {"look": len(LOOKS) - 1, "pose": len(POSES) - 1, "dirty": 1, "item": len(ODD_ITEMS)}, .95, .95, tap="Stroke or feed")
    bones, skins = wheel_model()
    _write(pack, "wheel", bones, skins, {"spin": {"length": SPIN, "step": SPIN / 8, "bones": {"ring": {"rotation": lambda t: (360 * t / SPIN, 0, 0)}}}}, None, [],
           {"scripts": {"animate": [{"spin": "q.property('hamster:spin') == 1"}]}}, (4, 4, 1.2))
    _behavior(pack, "wheel", "Hamster Wheel", {"spin": 1}, .1, .1, named=False)
    bones, skins = lane_model()
    _write(pack, "lane", bones, skins, lane_anims(), None, [], {"scripts": {"animate": [{"spin": "q.property('hamster:spin') == 1"}]}}, (8, 3, 1))
    _behavior(pack, "lane", "Bowling Lane", {"spin": 1}, .1, .1, named=False)
    bones, skins = man_model()
    names = [b["name"] for b in bones]
    show = []
    for n in names:
        seen = [i for i, lk in enumerate(MEN) if n not in man_hidden(lk)]
        if len(seen) < len(MEN):
            show.append({n: _bool([f"{look} == {i}" for i in seen])})
    size = " ".join(f"v.size = {look} == {i} ? {lk['size']} : v.size;" for i, lk in enumerate(MEN) if lk.get("size"))
    _write(pack, "robber", bones, skins, man_anims(), MAN_POSES, show, {"skin": look, "scripts": {"pre_animation": ["v.size = 1.0;", *[s + ";" for s in size.split(";") if s.strip()]], "animate": ["grow", "moves"]}}, (3, 3.5, 1))
    _behavior(pack, "robber", "Robber", {"look": len(MEN), "pose": len(MAN_POSES) - 1}, .7, 1.9, tap="Bonk!", stay=False)
    json.dumps(show)
