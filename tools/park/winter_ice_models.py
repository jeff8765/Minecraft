"""The looks of the two ice rides, Penguin Fishing Holes and Penguin Disco Rink (tools/park/things/winter_ice.py has the plans,
numbers and words; what the parts DO is in ParkAddon/behavior_pack/scripts/brains/winter_ice.js).

Written like winter_play_models.py (its helpers are used here): the THING's directions, x across, y up, z toward the back; a mob
looks toward +z at yaw 0. Boxes are in blocks. Bones turn the way winter_play_models.py says:
    rotation x = +a carries what stands up toward +z, what hangs down toward -z;   y = +a carries +x toward +z
    rotation z = +a dips the +x end (an arm that hangs down swings toward -x)
"""
import math

from .common import hexc, shade
from .winter_play_models import bone, drawn, in_blocks, lump, tin, tufts

sin, cos, rad = math.sin, math.cos, math.radians
WHITE, SNOW, ICE = hexc("fbfdff"), hexc("eef5fb"), hexc("bfe3f7")
RED, ORANGE, YELLOW, GREEN, BLUE, PURPLE, PINK = (hexc(c) for c in ("e8463c", "ff9a2a", "ffd23f", "3fae4a", "3f8fe0", "9a6ae0", "ff7fc0"))
COAT, INK, GOLD, WOOD, WOOD_D, STEEL = hexc("2c3550"), hexc("1c1c26"), hexc("ffcf3a"), hexc("a8683a"), hexc("6b4426"), hexc("c9d6e2")
R = 12


# ================================================================ a penguin (its feet at 0, 1.45 high); what it wears tells who it is
KINDS = ["scarf", "bow tie", "bobble hat", "party hat", "ear muffs", "star glasses and crown", "headphones", "fisherman's hat"]
LEADER, DJ, FISHER = 5, 6, 7


def penguin_bones():
    trunk = lump((0, .54, 0), (.37, .49, .32), COAT, R, h=2, cuts=3)
    tummy = drawn(trunk, lambda x, y: WHITE if (x / .25) ** 2 + ((y - .46) / .37) ** 2 < 1 else None, R)
    body = in_blocks(trunk + tummy, R) + [(s * .17 - .12, 0, -.06, s * .17 + .12, .07, .38, ORANGE) for s in (-1, 1)] + [(-.09, .14, -.44, .09, .24, -.26, COAT)]
    skull = lump((0, 1.17, 0), (.3, .29, .29), COAT, R, h=2, cuts=3)
    face = drawn(skull, lambda x, y: INK if any(math.hypot(x - s * .11, y - 1.21) < .055 for s in (-1, 1)) else PINK if any(math.hypot(x - s * .2, y - 1.07) < .045 for s in (-1, 1))
                 else WHITE if min(math.hypot(x - s * .1, y - 1.19) for s in (-1, 1)) < .13 or (x / .2) ** 2 + ((y - 1.06) / .12) ** 2 < 1 else None, R)
    head = in_blocks(skull + face, R) + [(-.09, 1.05, .27, .09, 1.14, .42, ORANGE), (-.05, 1.06, .42, .05, 1.12, .5, ORANGE)]
    bones = [bone("root"), bone("body", "root", boxes=body), bone("head", "body", (0, .95, 0), boxes=head)]
    for name, s in (("wing_l", 1), ("wing_r", -1)):
        side = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
        w = []
        for (a, b), y0, y1, z in (((.32, .42), .5, .84, .12), ((.36, .45), .34, .5, .09), ((.39, .47), .24, .34, .06)):
            x0, x1 = side(a, b)
            w.append((x0, y0, -z, x1, y1, z, COAT))
        bones.append(bone(name, "body", (s * .34, .82, 0), boxes=w))
    # round the neck
    band = lambda c, w=.31: [(-w, .86, -w + .04, w, .98, w - .04, c), (-w + .04, .86, -w, w - .04, .98, w, c)]
    neck = {0: band(RED) + [(.06, .56, .3, .2, .9, .37, RED), (.06, .64, .29, .2, .7, .375, WHITE), (.06, .76, .29, .2, .82, .375, WHITE)],
            1: [(-.24, .8, .29, -.06, 1.0, .37, PINK), (.06, .8, .29, .24, 1.0, .37, PINK), (-.06, .85, .28, .06, .95, .4, shade(PINK, -40))],
            5: [(-.33, .3, -.42, .33, .92, -.34, PURPLE), (-.4, .1, -.46, .4, .3, -.36, PURPLE), (-.4, .06, -.47, .4, .12, -.35, GOLD)] + band(GOLD, .32)}
    top = 1.44
    hats = {
        2: in_blocks(tin((0, 0), .31, 1.38, 1.46, WHITE, R) + lump((0, 1.38, 0), (.29, .3, .29), BLUE, R, h=2, cuts=3, low=1.46), R) + [(-.09, 1.62, -.09, .09, 1.8, .09, WHITE)],
        3: [(-r, top - .06 + .13 * i, -r, r, top + .07 + .13 * i, r, c) for i, (r, c) in enumerate(((.2, PINK), (.15, YELLOW), (.1, PINK), (.05, YELLOW)))] + [(-.07, 1.88, -.07, .07, 2.0, .07, WHITE)],
        4: [(-.31, 1.42, -.05, .31, 1.49, .05, GREEN), (-.39, 1.05, -.13, -.28, 1.31, .13, GREEN), (.28, 1.05, -.13, .39, 1.31, .13, GREEN),
            (-.35, 1.28, -.04, -.29, 1.46, .04, GREEN), (.29, 1.28, -.04, .35, 1.46, .04, GREEN)],
        5: ([(-.22, top - .04, -.22, .22, top + .1, .22, GOLD)] + [(x - .05, top + .1, z - .05, x + .05, top + .24, z + .05, GOLD) for x in (-.17, .17) for z in (-.17, .17)]
            + [(-.05, top + .1, .12, .05, top + .3, .22, GOLD), (-.04, top, .22, .04, top + .07, .25, RED)] + star_glasses()),
        6: [(-.32, 1.42, -.06, .32, 1.51, .06, INK), (-.43, 1.02, -.16, -.29, 1.34, .16, RED), (.29, 1.02, -.16, .43, 1.34, .16, RED),
            (-.45, 1.1, -.08, -.43, 1.26, .08, GOLD), (.43, 1.1, -.08, .45, 1.26, .08, GOLD), (-.37, 1.3, -.05, -.31, 1.46, .05, INK), (.31, 1.3, -.05, .37, 1.46, .05, INK),
            (-.25, 1.14, .3, -.03, 1.29, .36, INK), (.03, 1.14, .3, .25, 1.29, .36, INK), (-.03, 1.21, .3, .03, 1.26, .35, INK), (-.21, 1.23, .36, -.15, 1.27, .37, WHITE), (.07, 1.23, .36, .13, 1.27, .37, WHITE)],
        7: in_blocks(tin((0, 0), .4, 1.36, 1.44, YELLOW, R) + lump((0, 1.4, 0), (.28, .27, .28), YELLOW, R, h=2, cuts=3, low=1.44), R) + [(-.25, 1.28, -.5, .25, 1.4, -.34, YELLOW)],
    }
    bones += [bone(f"neck{k}", "body", (0, .9, 0), boxes=b) for k, b in neck.items()]
    bones += [bone(f"hat{k}", "head", (0, 1.4, 0), boxes=b) for k, b in hats.items()]
    return bones


def star_glasses():
    out = [(-.04, 1.2, .3, .04, 1.25, .36, GOLD)]
    for s in (-1, 1):
        x = s * .14
        out += [(x - .12, 1.19, .31, x + .12, 1.26, .37, GOLD), (x - .05, 1.12, .31, x + .05, 1.35, .37, GOLD), (x - .09, 1.11, .315, x - .03, 1.18, .365, GOLD),
                (x + .03, 1.11, .315, x + .09, 1.18, .365, GOLD), (x - .045, 1.17, .36, x + .045, 1.27, .38, INK)]
    return out


def penguin_shown(kind):
    return lambda name: not (name[-1].isdigit() and name[-1] != str(kind))


# v.g = glides, v.d = dances, v.c = in the conga line, v.j = jumps for joy (each 0..1, softly from one to the other)
PENGUIN_ANIM = {"loop": True, "bones": {
    "body": {"rotation": ["v.g * 9 + v.c * 5", 0, "math.sin(q.life_time * 100) * 2.5 + math.sin(q.life_time * 180) * 5 * v.g + math.sin(q.life_time * 360) * 13 * v.d + math.sin(q.life_time * 360) * 9 * v.c"],
             "position": [0, "math.abs(math.sin(q.life_time * 360)) * (1.5 * v.d + 2.5 * v.c) + math.abs(math.sin(q.life_time * 400)) * 6 * v.j", 0]},
    "head": {"rotation": ["-v.g * 9", "math.sin(q.life_time * 45) * 20 * (1 - v.c)", "math.sin(q.life_time * 360 + 90) * 9 * v.d"]},
    "wing_l": {"rotation": ["-60 * v.c", 0, "-12 - 45 * v.g - (45 + 40 * math.sin(q.life_time * 360)) * v.d - (95 + 25 * math.sin(q.life_time * 900)) * v.j"]},
    "wing_r": {"rotation": ["-60 * v.c", 0, "12 + 45 * v.g + (45 - 40 * math.sin(q.life_time * 360)) * v.d + (95 + 25 * math.sin(q.life_time * 900)) * v.j"]}}}


def penguin_moves(do, t=0.0):
    """The bones' moves for a picture: do = "still" | "glide" | "dance" | "conga" | "jump"."""
    s = sin(rad(t * 360))
    lean, tilt, up, wx, wl, wr = {"still": (0, 0, 0, 0, -12, 12), "glide": (9, 4 * s, 0, 0, -57, 57), "dance": (0, 13 * s, .1 * abs(s), 0, -57 - 40 * s, 57 - 40 * s),
                                  "conga": (5, 9 * s, .15 * abs(s), -60, -12, 12), "jump": (0, 0, .35, 0, -107, 107)}[do]
    return {"body": {"r": (lean, 0, tilt), "y": up}, "head": {"r": (-lean, 0, 0)}, "wing_l": {"r": (wx, 0, wl)}, "wing_r": {"r": (wx, 0, wr)}}


# ================================================================ a giant ice skate to sit in (it looks at +z)
SKATE_R, SKATE_BENCH = .72, .46
SKATE_COLOURS = [("e8463c", "ffd23f"), ("3f8fe0", "ffd23f"), ("ff7fc0", "9a6ae0"), ("3fae4a", "ff9a2a")]


def skate_bones():
    """Colour keys A (the boot), B (its laces and star), W (fur, sole), S (the seat), I (the blade): its pictures fill them in."""
    out = [(-.06, 0, -.92, .06, .1, .95, "I"), (-.06, .08, .9, .06, .2, 1.04, "I")]
    out += [(-.08, .1, z - .12, .08, .24, z + .12, "I") for z in (-.55, .1, .65)]
    out += [(-.4, .22, -.86, .4, .32, .88, "W"), (-.36, .32, -.72, .36, SKATE_BENCH, .42, "S")]
    for s in (-1, 1):                       # its sides: higher toward the heel
        for a, b, z0, z1, y in ((.34, .45, -.74, .42, .7), (.35, .445, -.74, -.1, .92), (.355, .44, -.74, -.36, 1.12)):
            out.append((min(s * a, s * b), .32, z0, max(s * a, s * b), y, z1, "A"))
    out += [(-.42, .32, .4, .42, .66, .84, "A"), (-.33, .32, .84, .33, .56, .97, "A"), (-.34, .66, .4, .34, .74, .62, "A")]        # its toe
    out += [(-.45, .32, -.88, .45, 1.34, -.74, "A"), (-.52, 1.3, -.95, .52, 1.48, -.66, "W")]                                      # the heel is the back of the seat
    out += [(-.26, .735, .43, .26, .775, .48, "B"), (-.26, .735, .54, .26, .775, .59, "B"), (-.24, .65, .68, .24, .695, .73, "B")]  # laces
    out += [(-.13, .69, .74, .13, .9, .92, "W")]                                                                                    # a pompom
    out += [(-.2, .9, -.9, .2, 1.0, -.87, "B"), (-.06, .76, -.9, .06, 1.16, -.87, "B"), (-.14, .72, -.895, -.04, .9, -.87, "B"), (.04, .72, -.895, .14, .9, -.87, "B")]    # a star
    return [bone("root"), bone("skate", "root", boxes=out)]


def skate_colours(a, b):
    out = {}
    for k, c in (("A", hexc(a)), ("B", hexc(b)), ("W", hexc("fff8ea")), ("S", hexc("8a5a34")), ("I", STEEL)):
        out.update({k + "t": shade(c, 14), k + "s": c, k + "b": shade(c, -40)})
    return out


# ================================================================ the disco lights: soft round spots on the ice, and the ball over them
# Everything here is slow on purpose (safe for children whom flashing lights make ill): a spot takes PERIOD seconds to grow, stay
# and fade again, and nothing ever switches on or off at once. (things/winter_ice.py check() holds these numbers.)
PERIOD, TURN, SIDE_TURN, BALL_TURN = 12.0, 5.0, -7.0, 18.0          # seconds; degrees a second
SPOT_COLOURS = [hexc(c) for c in ("ffb3d9", "ffe59a", "a8f0c0", "a9d4ff", "d3b8ff")]
SPOT_R, SIDE_X = .85, 6.35
BALL_UP = 5.6                               # the middle of the ball over the ice


def spots():
    """[(cluster, x, z)] of the spots, x and z from the middle of their cluster."""
    out = []
    for i in range(5):
        out.append(("mid", 3.5 * cos(rad(72 * i)), 3.5 * sin(rad(72 * i))))
    for i in range(8):
        out.append(("mid", 5.4 * cos(rad(45 * i + 20)), 5.4 * sin(rad(45 * i + 20))))
    for name in ("left", "right"):
        for i in range(4):
            out.append((name, 1.85 * cos(rad(90 * i)), 1.85 * sin(rad(90 * i))))
    return out


CLUSTERS = {"mid": (0.0, .012), "left": (-SIDE_X, .03), "right": (SIDE_X, .03)}      # x of the middle, how high the spots lie


def lights_bones():
    bones = [bone("root")] + [bone(n, "root", (x, 0, 0)) for n, (x, _) in CLUSTERS.items()]
    for i, (name, x, z) in enumerate(spots()):
        cx, y = CLUSTERS[name]
        cx += x
        q = [(cx - SPOT_R * w, y, z - SPOT_R * d, cx + SPOT_R * w, y + .012, z + SPOT_R * d, SPOT_COLOURS[i % 5]) for w, d in ((1, .42), (.76, .76), (.42, 1))]
        bones.append(bone(f"spot{i}", name, (cx, y, z), boxes=q))
    c, r = (0, BALL_UP, 0), (.78, .78, .78)
    ball = in_blocks(lump(c, r, hexc("dfe8f2"), 8, h=2, cuts=3), 8)
    ball += tufts(c, (.84, .84, .84), 46, (.1, .1, .1), [*SPOT_COLOURS, WHITE])
    bones.append(bone("ball", "root", c, boxes=ball))
    bones.append(bone("cord", "root", boxes=[(-.05, BALL_UP + .7, -.05, .05, 7.0, .05, STEEL), (-.16, BALL_UP + .72, -.16, .16, BALL_UP + .86, .16, GOLD)]))
    return bones


def spot_size(i, t):
    """How big spot i is after t seconds (0..1): the same sum as in the animation."""
    return max(0.0, min(1.0, .5 + .75 * sin(rad(t * 360 / PERIOD + 72 * (i % 5)))))


def lights_anim():
    b = {"mid": {"rotation": [0, f"q.life_time * {TURN}", 0]}, "left": {"rotation": [0, f"q.life_time * {SIDE_TURN}", 0]},
         "right": {"rotation": [0, f"q.life_time * {SIDE_TURN}", 0]}, "ball": {"rotation": [0, f"q.life_time * {BALL_TURN}", 0]}}
    for i in range(len(spots())):
        s = f"math.clamp(0.5 + 0.75 * math.sin(q.life_time * {360 / PERIOD:g} + {72 * (i % 5)}), 0, 1)"
        b[f"spot{i}"] = {"scale": [s, 1, s]}
    return {"loop": True, "bones": b}


def lights_moves(t):
    m = {"mid": {"r": (0, t * TURN, 0)}, "left": {"r": (0, t * SIDE_TURN, 0)}, "right": {"r": (0, t * SIDE_TURN, 0)}, "ball": {"r": (0, t * BALL_TURN, 0)}}
    m.update({f"spot{i}": {"s": spot_size(i, t)} for i in range(len(spots()))})
    return m


# ================================================================ a fishing rod over a hole (the hole's middle at 0, whoever fishes sits at +x)
def rod_bones():
    rod = []
    a, b = (1.5, .62), (.06, 1.42)
    for i in range(6):
        k0, k1 = i / 6, (i + 1) / 6
        x0, x1, y = a[0] + (b[0] - a[0]) * k0, a[0] + (b[0] - a[0]) * k1, a[1] + (b[1] - a[1]) * (k0 + k1) / 2
        w = .05 - .004 * i
        rod.append((x1 - .02, y - w - .05, -w, x0 + .02, y + w + .05, w, WOOD if i % 2 else shade(WOOD, 20)))
    rod += [(1.12, .62, -.12, 1.3, .82, .12, RED), (1.17, .66, .12, 1.25, .76, .2, GOLD)]
    post = [(.92, 0, -.05, 1.02, .78, .05, WOOD_D), (.9, .7, -.13, 1.04, .8, -.05, WOOD_D), (.9, .7, .05, 1.04, .8, .13, WOOD_D)]
    bob = [(-.14, -.06, -.14, .14, .1, .14, WHITE), (-.14, .1, -.14, .14, .24, .14, RED), (-.05, .24, -.05, .05, .34, .05, RED)]
    line = [(-.015, .3, -.015, .015, 1.4, .015, WHITE)]
    drops = []
    for i in range(8):
        x, z = .36 * cos(rad(45 * i)), .36 * sin(rad(45 * i))
        drops.append((x - .05, .02, z - .05, x + .05, .16 + .1 * (i % 2), z + .05, WHITE if i % 2 else ICE))
    return [bone("root", boxes=post), bone("rod", "root", (1.0, .8, 0), boxes=rod), bone("bob", "root", (0, 0, 0), boxes=bob), bone("line", "root", (0, 1.4, 0), boxes=line),
            bone("splash", "root", boxes=drops)]


# v.w = it swims in the water, v.p = something pulls
ROD_ANIM = {"loop": True, "bones": {
    "rod": {"rotation": [0, 0, "-v.p * (5 + math.sin(q.life_time * 700) * 2)"]},
    "bob": {"position": [0, "v.w * math.sin(q.life_time * 130) * 0.7 - v.p * 6", 0], "rotation": ["v.w * math.sin(q.life_time * 90) * 8", 0, "v.w * math.sin(q.life_time * 110) * 8"]},
    "splash": {"scale": "v.p * (0.8 + 0.35 * math.sin(q.life_time * 400))", "rotation": [0, "q.life_time * 90", 0]}}}


# ================================================================ what is pulled up (its middle at 0; it looks at +z)
CATCHES = ["boot", "mitten", "duck", "shark", "sleepy", "sock", "clock", "pizza", "bather", "king"]


def _fish(c, fin, long=.42, high=.2):
    return [(-.13, -high, -long * .6, .13, high, long * .55, c), (-.1, -high * .7, long * .55, .1, high * .7, long * .8, c), (-.05, -high * .5, -long * .85, .05, high * .5, -long * .6, c),
            (-.04, -high * 1.1, -long * 1.2, .04, high * 1.1, -long * .85, fin), (-.03, high, -long * .3, .03, high + .11, long * .2, fin)]


def catch_boxes(kind):
    eye = lambda x, y, z, s=.05: [(min(x, x + .03 * (1 if x > 0 else -1)), y - s, z - s, max(x, x + .03 * (1 if x > 0 else -1)), y + s, z + s, INK)]
    if kind == "boot":
        B = hexc("8a5a34")
        return [(-.16, -.3, -.24, .16, -.22, .38, shade(B, -45)), (-.15, -.22, -.22, .15, .34, .1, B), (-.15, -.22, .1, .15, -.02, .34, B), (-.17, .28, -.24, .17, .4, .12, shade(B, 30)),
                (-.08, .02, .1, .08, .06, .13, YELLOW), (-.08, .14, .1, .08, .18, .13, YELLOW), (.02, .4, -.1, .1, .54, -.02, GREEN), (-.02, .5, -.12, .14, .56, 0, GREEN)]
    if kind == "mitten":                    # Mittens the yeti's: far too big for anybody else
        return [(-.3, -.28, -.12, .3, .42, .12, RED), (-.24, .42, -.1, .24, .52, .1, RED), (-.26, -.22, -.15, .26, .36, .15, RED), (.3, -.1, -.1, .46, .14, .1, RED), (.38, .06, -.09, .5, .26, .09, RED),
                (-.34, -.48, -.16, .34, -.28, .16, WHITE), (-.27, -.06, -.16, .27, .02, .16, YELLOW), (-.27, .1, -.16, .27, .18, .16, YELLOW)]
    if kind == "duck":
        return [(-.24, -.26, -.32, .24, .04, .26, YELLOW), (-.18, .04, -.26, .18, .1, .1, YELLOW), (-.08, .0, -.44, .08, .14, -.3, YELLOW), (-.18, .04, .0, .18, .38, .32, YELLOW), (-.13, .38, .04, .13, .43, .27, YELLOW),
                (-.11, .13, .32, .11, .2, .46, ORANGE), *eye(-.18, .27, .22), *eye(.18, .27, .22), (-.28, -.16, -.2, -.24, -.02, .1, shade(YELLOW, -25)), (.24, -.16, -.2, .28, -.02, .1, shade(YELLOW, -25))]
    if kind == "shark":                     # a very small one, in a top hat
        G = hexc("7f96ac")
        return [(-.14, -.1, -.34, .14, .14, .34, G), (-.13, -.18, -.3, .13, -.1, .32, WHITE), (-.1, -.08, .34, .1, .1, .46, G), (-.03, .14, -.12, .03, .32, .02, G), (-.03, -.1, -.52, .03, .26, -.34, G),
                (-.32, -.1, -.02, -.14, -.05, .14, G), (.14, -.1, -.02, .32, -.05, .14, G), *eye(-.14, .05, .26), *eye(.14, .05, .26), (-.09, -.12, .32, .09, -.08, .4, INK), (-.07, -.1, .4, -.03, -.05, .42, WHITE), (.03, -.1, .4, .07, -.05, .42, WHITE),
                (-.18, .14, .08, .18, .18, .42, INK), (-.12, .18, .13, .12, .42, .37, INK), (-.125, .2, .125, .125, .26, .375, RED)]
    if kind == "sleepy":                    # with a nightcap
        c = hexc("6cc3e8")
        return _fish(c, hexc("3f8fe0")) + [(-.15, .02, .1, -.13, .05, .2, INK), (.13, .02, .1, .15, .05, .2, INK), (-.12, .18, -.02, .12, .28, .22, PURPLE), (-.09, .28, -.06, .09, .38, .14, PURPLE), (-.06, .34, -.18, .06, .42, .04, PURPLE),
                                         (-.07, .24, -.3, .07, .38, -.16, WHITE), (-.13, .16, -.03, .13, .2, .23, WHITE), (-.05, -.08, .34, .05, .0, .36, INK)]
    if kind == "sock":                      # one of Socks the yeti's
        out = [(-.13, -.1 + .13 * i, -.14, .13, .03 + .13 * i, .14, GREEN if i % 2 else WHITE) for i in range(4)]
        return out + [(-.13, -.34, -.14, .13, -.1, .14, GREEN), (-.13, -.34, .14, .13, -.1, .28, WHITE), (-.13, -.34, .28, .13, -.1, .42, GREEN), (-.12, -.32, .42, .12, -.12, .5, RED), (-.15, .42, -.16, .15, .52, .16, RED)]
    if kind == "clock":                     # an alarm clock, still ringing
        return [(-.26, -.2, -.1, .26, .2, .1, RED), (-.2, -.26, -.1, .2, .26, .1, RED), (-.2, -.15, .1, .2, .15, .13, WHITE), (-.15, -.2, .1, .15, .2, .13, WHITE), (-.02, -.02, .13, .02, .14, .15, INK), (-.02, -.02, .13, .11, .02, .15, INK),
                (-.24, .24, -.06, -.06, .36, .06, GOLD), (.06, .24, -.06, .24, .36, .06, GOLD), (-.03, .26, -.03, .03, .42, .03, INK), (-.2, -.36, -.04, -.12, -.22, .04, INK), (.12, -.36, -.04, .2, -.22, .04, INK)]
    if kind == "pizza":                     # cold pizza
        out = [(-.34 + .07 * i, .16 - .13 * i, -.05, .34 - .07 * i, .29 - .13 * i, .05, YELLOW) for i in range(5)]
        return out + [(-.38, .28, -.08, .38, .42, .08, hexc("c98c48")), (-.2, .08, .05, -.06, .22, .08, RED), (.06, .02, .05, .2, .16, .08, RED), (-.07, -.18, .05, .07, -.04, .08, RED), (-.04, .18, .05, .06, .24, .075, GREEN)]
    if kind == "bather":                    # somebody who was having a bath
        return [(-.2, -.34, -.16, .2, .1, .16, COAT), (-.14, -.3, .16, .14, .06, .19, WHITE), (-.17, .1, -.15, .17, .4, .15, COAT), (-.12, .14, .15, .12, .32, .18, WHITE), (-.05, .18, .18, .05, .24, .28, ORANGE),
                (-.1, .27, .17, -.05, .32, .2, INK), (.05, .27, .17, .1, .32, .2, INK), (-.21, .38, -.19, .21, .46, .19, PINK), (-.17, .46, -.15, .17, .56, .15, PINK), (-.21, .4, .18, .21, .44, .2, WHITE),
                (.2, -.1, -.06, .34, -.02, .06, COAT), (.3, -.08, -.04, .36, .3, .04, WOOD), (.28, .28, -.07, .38, .44, .07, WHITE), (-.3, -.2, -.05, -.2, .06, .05, COAT), (-.18, -.4, -.05, .18, -.34, .24, ORANGE)]
    # the King Fish: gold, with a crown
    return _fish(GOLD, ORANGE, .5, .25) + [*eye(-.13, .08, .22, .055), *eye(.13, .08, .22, .055), (-.12, .25, .02, .12, .33, .26, YELLOW), (-.12, .33, .02, -.05, .42, .09, YELLOW), (.05, .33, .02, .12, .42, .09, YELLOW),
                                          (-.12, .33, .19, -.05, .42, .26, YELLOW), (.05, .33, .19, .12, .42, .26, YELLOW), (-.04, .26, .26, .04, .32, .28, RED), (-.14, -.12, .1, -.13, .0, .2, ORANGE), (.13, -.12, .1, .14, .0, .2, ORANGE)]


def catch_bones():
    return [bone("root"), bone("show", "root")] + [bone(f"kind{i}", "show", boxes=catch_boxes(k)) for i, k in enumerate(CATCHES)]


# (a slow turn, a little wriggle)
CATCH_ANIM = {"loop": True, "bones": {"show": {"rotation": [0, "math.sin(q.life_time * 80) * 38", "math.sin(q.life_time * 500) * 5"], "scale": 1.35}}}


# ================================================================ the prize: a golden fish on a stand (a block; pixels, front at -z)
def trophy_boxes():
    wood, gold, dark = hexc("8a5a34"), hexc("ffcf3a"), hexc("f0a92a")

    def fish(face, x, y, w, h):
        return shade(gold, 18 if (x + y) % 5 == 0 else -16 if (x * 3 + y * 5) % 7 == 0 else 0)

    def side(face, x, y, w, h):
        if face in ("side_a", "side_b") and y == 1 and x == (1 if face == "side_b" else w - 2):
            return hexc("1c1c26")
        return fish(face, x, y, w, h)
    q = lambda o, s, p: {"origin": o, "size": s, "paint": p}
    return [q((-5, 0, -4), (10, 2, 8), wood), q((-4, 2, -3), (8, 1, 6), shade(wood, 24)), q((-1, 3, -1), (2, 2, 2), dark),
            q((-4, 5, -1.5), (7, 5, 3), side), q((-6, 6, -1), (2, 3, 2), side), q((3, 6, -1), (1, 3, 2), fish), q((4, 5, -.5), (2, 5, 1), dark), q((-2, 10, -.5), (4, 1, 1), dark),
            q((-4, 10, -1.5), (3, 1, 3), hexc("ffe98a")), q((-4, 11, -1.5), (1, 1, 1), hexc("ffe98a")), q((-2, 11, -1.5), (1, 1, 1), hexc("ffe98a")), q((-3, 1, -4.4), (6, 1, 1), hexc("fff2c0"))]
