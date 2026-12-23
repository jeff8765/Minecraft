"""The winter hills' looks and ride paths (tools/park/things/winter_hills.py has the plans, numbers and words; what the parts
DO is in ParkAddon/behavior_pack/scripts/brains/winter_hills.js). Made with the helpers of thrill_models.py (little cubes or
plain boxes -> bones) and coasters_models.py (paths, tracks).

A model is written in the thing's own directions (x across, y up, z toward the back), measured from the mob's own point; a
mob that moves has its FRONT toward +z. A bone turned round x by -a lifts the front by a degrees (as the coasters' boats do),
so +a dips it: that is what "rolling forward" is.
"""
import math

from . import coasters_models as CM
from . import slides_models as SM
from . import thrill_models as M
from .common import hexc, mix, shade

PX = 16
sin, cos, rad = math.sin, math.cos, math.radians
WHITE, SNOW, SHADOW, ICE, DEEP = hexc("fbfdff"), hexc("f1f7ff"), hexc("d6e6f7"), hexc("a9d8f5"), hexc("5aa9e0")
RED, GOLD, INK, ORANGE = hexc("e23b3b"), hexc("ffd23f"), hexc("23232e"), hexc("ff9a2e")


# ================================================================ a snowy slope: columns of pixels, rows of the same height merged
def slope_model(identifier, strips, palette, origin, extra=()):
    """strips: [(across0, across1, along0, along1, height(along), bottom(along), colour(along, row number))]; `along` is z for a
    slope that runs front to back and the strip's boxes lie across x (axis "z"), or the other way round (axis "x"): each
    strip is a dict with "axis". -> (geometry, boxes). extra: more boxes in the thing's own blocks."""
    out = list(extra)
    for st in strips:
        a0, a1 = round(st["from"] * PX), round(st["to"] * PX)
        rows = []
        for i in range(a0, a1):
            c = (i + .5) / PX
            top, low = round(st["high"](c) * PX), round(st["low"](c) * PX)
            if top <= low:
                continue
            rows.append((i, top, low, st["colour"](c)))
        runs = []
        for i, top, low, col in rows:
            if runs and runs[-1][1] == i and runs[-1][2:] == [top, low, col]:
                runs[-1][1] = i + 1
            else:
                runs.append([i, i + 1, top, low, col])
        for i, j, top, low, col in runs:
            u0, u1 = st["side"]
            box = (u0, low / PX, i / PX, u1, top / PX, j / PX) if st["axis"] == "z" else (i / PX, low / PX, u0, j / PX, top / PX, u1)
            out.append((*box, col))
    return M.model(identifier, [M.bone("root", boxes=out)], palette, origin=origin)


# ================================================================ Tumble Tube Hill
# Three lanes side by side (x 2..3, 5..6, 8..9) come down from the deck at the back (you stand at y 6, z 13..16) toward the
# front, each into its own snow pile (middle at z 2). The stairs are at x 0.
TUBE = {"lanes": [3.0, 6.0, 9.0], "half": 1.0, "deck": 6.0, "top_z": 13.7, "lip_z": 3.2, "pile_z": 2.0, "pile_r": 1.2, "pile_h": 1.8, "model_z": 13.0}
_TK = [(0.0, 6.0, 0.0), (0.7, 5.98, -0.05), (3.0, 5.15, -0.5), (7.6, 2.75, -0.5), (10.5, 1.7, -0.12)]
TUBE_H = SM.hermite(_TK)                                    # height by the distance from top_z toward the front


def tube_height(lane, z):
    d = TUBE["top_z"] - z
    h = TUBE_H(d)
    if lane == 1 and 2.6 < d < 9.6:                         # the bumpy lane: four humps
        h += .24 * (1 - cos(2 * math.pi * (d - 2.6) / 1.75))
    return h


def tube_step(z):
    """The top of the blocks under the slope at this z."""
    k = math.floor(z)
    if z < TUBE["lip_z"]:
        return 1
    if z >= 13:
        return 6
    return max(1, math.floor(min(TUBE_H(TUBE["top_z"] - max(TUBE["lip_z"], k)), TUBE_H(TUBE["top_z"] - (k + 1))) + 1e-6))


LANE_COLOURS = [("3f9be8", "bfe2ff"), ("ffb51f", "ffe39a"), ("ff5fa8", "ffc4e2")]     # smooth, bumpy, spinny: strong, pale


def tube_hill_model(identifier, palette, origin):
    T = TUBE
    strips = []
    for n, x in enumerate(T["lanes"]):
        strong, pale = (hexc(c) for c in LANE_COLOURS[n])
        if n == 0:
            colour = lambda z, p=pale: WHITE
        elif n == 1:
            colour = lambda z, p=pale: p if 2.6 < T["top_z"] - z < 9.6 and cos(2 * math.pi * (T["top_z"] - z - 2.6) / 1.75) < -.35 else WHITE
        else:
            colour = lambda z, p=pale: p if int((z + 40) / .55) % 2 else WHITE
        half = T["half"]
        strips.append({"axis": "z", "side": (x - half, x + half), "from": T["lip_z"], "to": T["model_z"], "high": lambda z, n=n: tube_height(n, z),
                       "low": tube_step, "colour": colour})
        # two painted tracks along the smooth lane, a stripe along each side of every lane
        for a, b in ((x - half, x - half + .12), (x + half - .12, x + half)):
            strips.append({"axis": "z", "side": (a, b), "from": T["lip_z"], "to": T["model_z"], "high": lambda z, n=n: tube_height(n, z) + .07,
                           "low": lambda z, n=n: tube_height(n, z) - .1, "colour": lambda z, s=strong: s})
    for x in (1, 4, 7, 10):                                 # the banks of snow between the lanes
        strips.append({"axis": "z", "side": (x, x + 1), "from": T["lip_z"], "to": T["model_z"], "low": tube_step,
                       "high": lambda z, x=x: TUBE_H(T["top_z"] - z) + .42 + .07 * sin(z * 2.3 + x), "colour": lambda z: SNOW})
        strips.append({"axis": "z", "side": (x + .2, x + .8), "from": T["lip_z"], "to": T["model_z"], "low": lambda z: TUBE_H(T["top_z"] - z) + .2,
                       "high": lambda z, x=x: TUBE_H(T["top_z"] - z) + .6 + .07 * sin(z * 2.3 + x), "colour": lambda z: WHITE})
    # the piles, and a stack of spare rubber tubes on the deck
    v = {}
    for n, x in enumerate(T["lanes"]):
        R, H, cz = T["pile_r"], T["pile_h"], T["pile_z"]

        def pile(X, Y, Z, x=x, n=n):
            r = math.hypot(X - x, Z - cz)
            a = math.atan2(Z - cz, X - x)
            edge = R + .1 * sin(3 * a + n)
            if r >= edge or Y - 1 >= H * (1 - (r / edge) ** 2.2) + .05 * sin(7 * a):
                return None
            return WHITE if (math.floor(X * 8) * 7 + math.floor(Z * 8) * 5 + math.floor(Y * 8) * 3) % 9 else SHADOW
        M.paint_box(v, (x - 1.4, 1, cz - 1.4, x + 1.4, 1 + H, cz + 1.4), pile)
    for k, c in enumerate(("e8463c", "3f8fe0", "ffd23f")):
        col = hexc(c)

        def ring(X, Y, Z, col=col, k=k):
            r = abs(math.hypot(X - 9.6, Z - 15.9) - .5)
            if r > .24:
                return None
            return WHITE if int((math.atan2(Z - 15.9, X - 9.6) + math.pi) / (math.pi / 4)) % 2 else col
        M.paint_box(v, (8.8, 6 + k * .375, 15.1, 10.4, 6.375 + k * .375, 16.7), ring)
    extra = [(*(q / 8 for q in b[:6]), b[6]) for b in M.boxes_of(v)]
    return slope_model(identifier, strips, palette, origin, extra)


def tube_track(lane):
    """A go down a lane: [z, y, pitch] a tick (y = the snow under the tube; pitch + = nose up), then the plop into the pile."""
    T = TUBE
    z, v = T["top_z"], 0.9
    out = []
    dt = .05 / 10
    slope = lambda z: (tube_height(lane, z - .06) - tube_height(lane, z + .06)) / .12     # (toward the front)
    while z > T["lip_z"]:
        m = slope(z)
        out.append([round(z, 3), round(tube_height(lane, z), 3), round(math.degrees(math.atan(m)), 1)])
        for _ in range(10):
            m = slope(z)
            c = 1 / math.sqrt(1 + m * m)
            drag = (.55, .9, 1.0)[lane]
            v = min(6.5, max(1.2, v + (-9.8 * m * c - drag - .03 * v * v) * dt))
            z -= v * c * dt
    n = 9                                                    # plop: over the lip and into the pile
    for k in range(1, n + 1):
        t = k / n
        y = tube_height(lane, T["lip_z"]) + .35 * sin(math.pi * t) * 1.2 + (0.35 - tube_height(lane, T["lip_z"])) * t ** 2
        out.append([round(T["lip_z"] + (T["pile_z"] - T["lip_z"]) * t, 3), round(y, 3), round(-35 * t, 1)])
    return out


def snow_tube():
    """A rubber tube that can tip (bone tilt) and spin (bone spin); it lies on its mob's point. Colour keys A, B: its picture."""
    v = {}
    R, F = 7.6, 3.1
    for i in range(-11, 11):
        for k in range(-11, 11):
            r = math.hypot(i + .5, k + .5)
            d = abs(r - R)
            if d <= F:
                h = max(1, round(math.sqrt(F * F - d * d)))
                a = "A" if int((math.atan2(k + .5, i + .5) + math.pi) / (math.pi / 4)) % 2 else "B"
                for j in range(3 - h, 3 + h):
                    v[(i, j, k)] = a
            elif r < R:
                v[(i, 1, k)] = "D"
    for i in range(-1, 1):                                    # a handle on each side
        for j in range(5, 8):
            for s in (-8, 7):
                v[(s, j, i)] = "D"
    boxes = [(*(q / PX for q in b[:6]), b[6]) for b in M.boxes_of(v)]
    return [M.bone("root"), M.bone("tilt", "root", pivot=(0, .2, 0)), M.bone("spin", "tilt", pivot=(0, .2, 0), boxes=boxes)]


TUBES = [("e8463c", "fbfbf4"), ("3f8fe0", "fbfbf4"), ("ffd23f", "e8463c"), ("6fe06a", "fbfbf4"), ("b07ae8", "ffd23f")]


def tube_colours(a, b):
    out = {}
    for k, c in (("A", hexc(a)), ("B", hexc(b)), ("D", hexc("33363f"))):
        out.update({k + "t": shade(c, 14), k + "s": c, k + "b": shade(c, -45)})
    return out


# ================================================================ Ski Lift & Slalom
# The hill goes down along x, from the deck at the right (you stand at y 13, x 29..34) toward -x: ten gates, a little ski jump
# over the penguins, and a run-out on the ground at the left. The skis run at z 5.5..16. The lift: chairs go up at z 3.5 and
# come down again at z 1.5, round a wheel at each end.
SKI = {"deck": 13.0, "deck_x": 29.0, "z": (6.0, 15.6), "mid": 11.0, "start_x": 30.2, "lip_x": 8.3, "land_x": 3.7, "stop_x": 2.2, "side": (5.0, 17.0),
       "penguin_x": 6.0, "gate_half": 1.35}
_SK = [(0.0, 13.0, 0.0), (1.2, 13.0, 0.0), (2.2, 12.72, -.45), (4.2, 11.5, -.6), (19.0, 2.75, -.5), (20.6, 2.45, .1), (21.9, 2.95, .5)]
SKI_H = SM.hermite(_SK)
GATE_Z = [11.0, 12.4, 13.5, 13.5, 12.2, 10.5, 9.0, 8.2, 8.8, 10.3]
GATE_X = [round(27.2 - 1.92 * i, 2) for i in range(10)]


def ski_height(x):
    """The snow's height at x (the ground at the left of the ski jump)."""
    if x < SKI["lip_x"]:
        return 1.0
    return SKI_H(SKI["start_x"] - x)


def ski_step(x):
    k = math.floor(x)
    if x < SKI["lip_x"]:
        return 1
    if x >= SKI["deck_x"]:
        return 13
    lo = max(SKI["lip_x"], k)
    return max(1, math.floor(min(ski_height(lo + 1e-6), ski_height(k + 1), ski_height((lo + k + 1) / 2)) + 1e-6))


def ski_hill_model(identifier, palette, origin):
    S = SKI
    z0, z1 = S["side"]
    band = lambda x: WHITE if int(x / 2.4) % 2 else SNOW
    strips = [{"axis": "x", "side": (z0, z1), "from": S["lip_x"], "to": S["deck_x"], "high": ski_height, "low": ski_step, "colour": band}]
    # tracks somebody left, weaving through the gates: thin blue lines
    way = SM.hermite([(-S["start_x"], S["mid"], 0)] + [(-x, z, 0) for x, z in zip(GATE_X, GATE_Z)] + [(-S["lip_x"], S["mid"], 0)])
    extra = []
    for off in (-.2, .2):
        i = round(S["lip_x"] * 4) + 1
        while i < S["deck_x"] * 4:
            x = i / 4
            z = round((way(-(x + .125)) + off) * 16) / 16
            top = ski_height(x + .125)
            extra.append((x, top - .1, z - .06, x + .25, top + .045, z + .06, ICE))
            i += 1
    # banks along both sides
    for a, b in ((z0, z0 + .5), (z1 - .5, z1)):
        strips.append({"axis": "x", "side": (a, b), "from": S["lip_x"], "to": S["deck_x"], "low": lambda x: ski_height(x) - .1,
                       "high": lambda x, a=a: ski_height(x) + .4 + .12 * sin(x * 1.7 + a), "colour": lambda x: WHITE})
    # the gates: two poles with a flag each, red and blue by turns; a banner over the start, a chequered line at the end
    for n, (x, z) in enumerate(zip(GATE_X, GATE_Z)):
        c = hexc("e23b3b") if n % 2 == 0 else hexc("2f6fe0")
        g = ski_height(x)
        for s in (-1, 1):
            p = z + s * S["gate_half"]
            extra.append((x - .05, g - .3, p - .05, x + .05, g + 1.7, p + .05, c))
            extra.append((x - .04, g + .95, *sorted((p, p + s * .6))[:1], x + .04, g + 1.6, sorted((p, p + s * .6))[1], c))
            extra.append((x - .06, g + 1.2, *sorted((p + s * .15, p + s * .45))[:1], x + .06, g + 1.38, sorted((p + s * .15, p + s * .45))[1], WHITE))
    extra = [(e[0], e[1], e[2], e[3], e[4], e[5], e[6]) for e in extra]
    lip = S["lip_x"]
    for i in range(int((z1 - z0 - 1) * 2)):                  # the lip of the jump: red and white
        extra.append((lip - .05, ski_height(lip + .01) - .28, z0 + .5 + i * .5, lip + .12, ski_height(lip + .01) + .03, z0 + 1 + i * .5, RED if i % 2 else WHITE))
    extra.append((lip, 1, z0, lip + .3, ski_height(lip + .01) - .28, z1, SHADOW))
    return slope_model(identifier, strips, palette, origin, extra)


LIFT = {"up_z": 3.95, "down_z": 1.85, "mid_z": 2.9, "x0": 5.0, "x1": 32.4, "low": 1.55, "high": 13.55, "rise": (8.6, 29.0), "hang": 2.35, "speed": 2.5, "chairs": 8,
        "board_x": 6.6, "off_x": 30.6}


def lift_height(x):
    """The height of a chair's bench at x."""
    a, b = LIFT["rise"]
    return LIFT["low"] + (LIFT["high"] - LIFT["low"]) * _eased(min(1.0, max(0.0, (x - a) / (b - a))))


def _eased(t, e=.1):
    """0..1, a straight line with soft ends."""
    k = 1 / (1 - e)
    if t < e:
        return k * t * t / (2 * e)
    if t > 1 - e:
        return 1 - k * (1 - t) ** 2 / (2 * e)
    return k * (t - e / 2)


def lift_track():
    """The chairs' round, one [x, y, z, yaw] a tick (y = the bench's top); it starts at the bottom wheel, going up."""
    L = LIFT
    r = (L["up_z"] - L["down_z"]) / 2
    pts = []
    line = lambda a, b, z, n=400: [(a + (b - a) * i / n, lift_height(a + (b - a) * i / n), z) for i in range(n)]
    arc = lambda cx, a0, a1, y, n=60: [(cx + r * cos(a0 + (a1 - a0) * i / n), y, L["mid_z"] + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n)]
    pts += line(L["x0"], L["x1"], L["up_z"])
    pts += arc(L["x1"], math.pi / 2, -math.pi / 2, L["high"])
    pts += line(L["x1"], L["x0"], L["down_z"])
    pts += arc(L["x0"], 3 * math.pi / 2, math.pi / 2, L["low"])
    pts.append(pts[0])
    s = [0.0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + math.dist(a, b))
    n = round(s[-1] / (L["speed"] / 20))
    n -= n % L["chairs"]
    out, j = [], 0
    for k in range(n):
        at = s[-1] * k / n
        while s[j + 1] < at:
            j += 1
        t = (at - s[j]) / (s[j + 1] - s[j])
        p = [u + (v - u) * t for u, v in zip(pts[j], pts[j + 1])]
        dx, dz = pts[j + 1][0] - pts[j][0], pts[j + 1][2] - pts[j][2]
        out.append([round(p[0], 3), round(p[1], 3), round(p[2], 3), round(CM.yaw_deg(dx, dz), 1)])
    return out


def lift_model(identifier, palette, origin):
    """What stands still of the lift: the cable, the wheels and the poles between the two lines."""
    L = LIFT
    v = {}
    steel, dark = hexc("7d8a9a"), hexc("3f4653")
    for z in (L["up_z"], L["down_z"]):
        i = round(L["x0"] * 8)
        while i < round(L["x1"] * 8):
            y = lift_height((i + .5) / 8) + L["hang"]
            y2 = lift_height((i + 1.5) / 8) + L["hang"]
            for j in range(round(y * 8), max(round(y * 8), round(y2 * 8) - 1) + 1):
                v[(i, j, round(z * 8))] = dark
            i += 1
    for x, y in ((L["x0"], L["low"]), (L["x1"], L["high"])):
        top = y + L["hang"]
        M.paint_box(v, (x - 1.25, top - .125, L["mid_z"] - 1.25, x + 1.25, top + .125, L["mid_z"] + 1.25),
                    lambda X, Y, Z, x=x: (RED if abs(math.hypot(X - x, Z - L["mid_z"]) - .95) < .2 else GOLD) if math.hypot(X - x, Z - L["mid_z"]) < 1.12
                    and (abs(math.hypot(X - x, Z - L["mid_z"]) - .95) < .2 or abs(X - x) < .15 or abs(Z - L["mid_z"]) < .15) else None)
        M.paint_box(v, (x - .25, 1 if y < 5 else 13, L["mid_z"] - .25, x + .25, top + .5, L["mid_z"] + .25), steel)
        M.paint_box(v, (x - .4, top + .5, L["mid_z"] - .4, x + .4, top + .75, L["mid_z"] + .4), RED)
    for x in (12.5, 18.5, 24.5):
        top = lift_height(x) + L["hang"]
        M.paint_box(v, (x - .125, 1, L["mid_z"] - .125, x + .125, top + .25, L["mid_z"] + .125), lambda X, Y, Z: RED if int(Y / .75) % 2 else WHITE)
        M.paint_box(v, (x - .125, top + .125, L["down_z"] - .25, x + .125, top + .375, L["up_z"] + .375), steel)
    boxes = [(*(q / 8 for q in b[:6]), b[6]) for b in M.boxes_of(v)]
    return M.model(identifier, [M.bone("root", boxes=boxes)], palette, origin=origin)


CHAIR = {"places": [-.42, .42]}                                # how far to the right each person sits


def ski_chair():
    """A chair for two; its mob's point is the middle of the bench's top; its front is +z (the way it goes)."""
    c, d, w = hexc("ff8a2a"), hexc("3f4653"), hexc("7a4a22")
    b = [(-.85, -.12, -.3, .85, 0, .2, w), (-.85, 0, -.36, .85, .7, -.24, c), (-.85, .28, -.24, .85, .4, -.2, WHITE)]
    for x in (-.92, .85):
        b += [(x, -.12, -.36, x + .07, .3, .2, d), (x, .3, -.36, x + .07, .37, .3, d)]
    b += [(-.04, .7, -.36, .04, 2.35, -.28, d), (-.04, 2.27, -.36, .04, 2.35, .06, d), (-.1, 2.3, -.1, .1, 2.5, .1, RED)]
    return [M.bone("root", boxes=b)]


def ski_set():
    """A pair of skis (bone skis) and, for a player who sits, a little seat with a handlebar (bone seat). The mob's point is on the
    snow; the bone tilt tips it all with the slope, lean leans it into the turn."""
    a, b = RED, GOLD
    skis = []
    for s in (-1, 1):
        x = s * .16
        skis += [(x - .07, .0, -.75, x + .07, .05, .85, a), (x - .07, .05, .85, x + .07, .14, 1.0, a), (x - .07, .12, 1.0, x + .07, .24, 1.08, b),
                 (x - .07, .05, -.1, x + .07, .09, .25, b)]
    seat = [(-.2, .09, -.3, .2, .16, .2, INK), (-.06, .16, -.12, .06, .34, .02, INK), (-.24, .34, -.32, .24, .44, .2, hexc("2f6fe0")),
            (-.24, .44, -.38, .24, .75, -.28, hexc("2f6fe0")), (-.05, .1, .5, .05, .8, .58, INK), (-.32, .74, .48, .32, .82, .58, GOLD)]
    return [M.bone("root"), M.bone("tilt", "root"), M.bone("lean", "tilt"), M.bone("skis", "lean", boxes=skis), M.bone("seat", "lean", boxes=seat)]


# ---------------------------------------------------------------- penguins
def penguin_boxes(x=0.0, z=0.0, y=0.0, scarf="e23b3b", k=1.0, board=False):
    """{"body": boxes, "head": boxes, "wing": boxes} of a penguin (front +z), about a block high."""
    bl, wh, o, sc = hexc("20242f"), hexc("fbfbf4"), hexc("ff9a2e"), hexc(scarf)
    at = lambda q: (x + q[0] * k, y + q[1] * k, z + q[2] * k, x + q[3] * k, y + q[4] * k, z + q[5] * k, q[6])
    body = [(-.26, .06, -.2, .26, .62, .2, bl), (-.2, .1, .2, .2, .56, .25, wh), (-.22, 0, .02, -.04, .07, .34, o), (.04, 0, .02, .22, .07, .34, o),
            (-.08, .08, -.3, .08, .2, -.2, bl)]
    wing = [(-.34, .22, -.1, -.26, .6, .12, bl), (.26, .22, -.1, .34, .6, .12, bl)]
    head = [(-.22, .62, -.18, .22, 1.0, .2, bl), (-.17, .66, .2, .17, .86, .23, wh), (-.07, .7, .23, .07, .78, .38, o),
            (-.13, .84, .2, -.05, .92, .235, wh), (.05, .84, .2, .13, .92, .235, wh), (-.11, .85, .235, -.06, .9, .25, INK), (.06, .85, .235, .11, .9, .25, INK),
            (-.25, .56, -.23, .25, .66, .24, sc), (.08, .34, .22, .2, .6, .28, sc)]
    if board:
        body = [(q[0], q[1] + .08, q[2], q[3], q[4] + .08, q[5], q[6]) for q in body] + [(-.55, 0, -.17, .55, .08, .3, hexc("ff5fa8")), (-.65, .05, -.17, -.55, .16, .3, GOLD), (.55, .05, -.17, .65, .16, .3, GOLD)]
        wing = [(-.62, .62, -.06, -.26, .7, .1, bl), (.26, .62, -.06, .62, .7, .1, bl)]
        head = [(q[0], q[1] + .08, q[2], q[3], q[4] + .08, q[5], q[6]) for q in head]
    return {n: [at(q) for q in b] for n, b in (("body", body), ("head", head), ("wing", wing))}


SCARVES = ["e23b3b", "3f8fe0", "ffd23f", "3fae4a", "b07ae8", "ff8a2a"]


def penguin_row():
    """Six penguins side by side (their mob's point in the middle, all looking +z); each one squeezes flat when a skier comes over."""
    bones = [M.bone("root")]
    for i in range(6):
        x = (i - 2.5) * 1.6
        p = penguin_boxes(x, scarf=SCARVES[i])
        bones += [M.bone(f"p{i}", "root", pivot=(x, 0, 0), boxes=p["body"] + p["wing"]), M.bone(f"h{i}", f"p{i}", pivot=(x, .6, 0), boxes=p["head"])]
    return bones


def penguin_row_anim():
    """v.d 0 = standing (they hop and look about), 1 = ducking: squeezed low and wide, heads tucked in."""
    bones = {}
    for i in range(6):
        hop = f"math.max(0, math.sin(q.life_time * 260 + {i * 77})) * 1.2 * (1 - v.d)"
        bones[f"p{i}"] = {"scale": ["1 + 0.35 * v.d", "1 - 0.55 * v.d", "1 + 0.35 * v.d"], "position": [0, hop, 0]}
        bones[f"h{i}"] = {"rotation": ["20 * v.d", f"math.sin(q.life_time * 70 + {i * 50}) * 25 * (1 - v.d)", 0], "position": [0, "-3 * v.d", 0]}
    return {"loop": True, "bones": bones}


# ================================================================ Avalanche Express: the yeti, the avalanche, the snow coat
def yeti():
    """A fluffy yeti who sleeps sitting up; about 5 blocks high, front +z. Bones: body > head > nose, mouth, lids; arms; the snow
    on his head (it slides off when he sneezes)."""
    fur, fur2, skin, dark = hexc("f7fbff"), hexc("d5e5f6"), hexc("8fc4ea"), hexc("4a7fb0")
    R = lambda x, y, z: (math.floor(x * 8) * 13 + math.floor(y * 8) * 7 + math.floor(z * 8) * 5) % 8
    coat = lambda x, y, z: fur2 if R(x, y, z) == 0 else fur
    body = {}
    M.paint_box(body, (-2, 0, -1.6, 2, 3.2, 1.6), lambda x, y, z: (skin if z > .95 and (x / 1.1) ** 2 + ((y - 1.4) / 1.05) ** 2 < 1 else coat(x, y, z))
                if (x / 1.95) ** 2 + ((y - 1.35) / 1.85) ** 2 + (z / 1.5) ** 2 < 1 else None)
    for s in (-1, 1):                                        # big feet, soles showing
        M.paint_box(body, (s * 1.15 - .6, 0, .9, s * 1.15 + .6, 1.25, 2.1), lambda x, y, z, s=s: (skin if z > 1.8 and math.hypot(x - s * 1.15, y - .6) < .42 else coat(x, y, z))
                    if ((x - s * 1.15) / .58) ** 2 + ((y - .6) / .62) ** 2 < 1 else None)
    head = {}
    M.paint_box(head, (-1.4, 2.9, -1.2, 1.4, 5.1, 1.4), lambda x, y, z: coat(x, y, z) if (x / 1.35) ** 2 + ((y - 4.0) / 1.08) ** 2 + (z / 1.2) ** 2 < 1 else None)
    M.paint_box(head, (-1, 3.3, .7, 1, 4.6, 1.35), lambda x, y, z: skin if (x / .98) ** 2 + ((y - 3.95) / .66) ** 2 < 1 and (x / 1.35) ** 2 + ((y - 4.0) / 1.08) ** 2 + (z / 1.3) ** 2 < 1.02 else None)
    for s in (-1, 1):                                        # ears; eyebrows; open eyes (the lids lie over them)
        M.paint_box(head, (s * 1.35 - .3, 3.9, -.25, s * 1.35 + .3, 4.6, .25), lambda x, y, z, s=s: skin if z > .1 and math.hypot(x - s * 1.35, y - 4.25) < .2 else coat(x, y, z) if math.hypot(x - s * 1.35, y - 4.25) < .34 else None)
    hb = [(*(q / 8 for q in b[:6]), b[6]) for b in M.boxes_of(head)]
    for s in (-1, 1):
        x = s * .45
        hb += [(x - .24, 3.98, 1.3, x + .24, 4.42, 1.4, WHITE), (x - .1, 4.06, 1.4, x + .1, 4.3, 1.44, INK), (x - .3, 4.5, 1.2, x + .3, 4.66, 1.48, fur)]
    lids = [(s * .45 - .26, 3.96, 1.4, s * .45 + .26, 4.44, 1.47, skin) for s in (-1, 1)] + [(s * .45 - .22, 4.0, 1.47, s * .45 + .22, 4.07, 1.5, dark) for s in (-1, 1)]
    nose = [(-.24, 3.62, 1.3, .24, 3.96, 1.66, dark), (-.16, 3.66, 1.66, -.04, 3.78, 1.68, INK), (.04, 3.66, 1.66, .16, 3.78, 1.68, INK)]
    mouth = [(-.34, 3.2, 1.05, .34, 3.52, 1.42, hexc("b43a55")), (-.3, 3.44, 1.36, -.14, 3.56, 1.46, WHITE), (.14, 3.44, 1.36, .3, 3.56, 1.46, WHITE)]
    cap = {}
    M.paint_box(cap, (-1.1, 4.6, -1, 1.1, 5.5, 1), lambda x, y, z: (WHITE if R(x, y, z) else ICE) if (x / 1.05) ** 2 + ((y - 4.85) / .55) ** 2 + (z / .95) ** 2 < 1 and y > 4.75 else None)
    arm = lambda s: {k: c for v in [{}] for _ in [M.paint_box(v, (s * 1.95 - .55, .6, -.5, s * 1.95 + .55, 2.9, .9), lambda x, y, z: (dark if y < .95 and z > .2 else coat(x, y, z))
                     if ((x - s * 1.95) / .5) ** 2 + ((z - .1 - (2.4 - y) * .15) / .52) ** 2 < 1 else None)] for k, c in v.items()}
    vb = lambda name, parent, pivot, v: M.bone(name, parent, pivot=pivot, vox=v)
    # a striped scarf round the neck
    scarf = {}
    M.paint_box(scarf, (-1.4, 2.7, -1.25, 1.4, 3.15, 1.45), lambda x, y, z: (RED if int((math.atan2(z, x) + math.pi) / .35) % 2 else WHITE) if .8 < (x / 1.35) ** 2 + (z / 1.3) ** 2 < 1.12 else None)
    M.paint_box(scarf, (.5, 1.5, 1.35, 1.0, 2.9, 1.6), lambda x, y, z: RED if int(y / .3) % 2 else WHITE)
    return [M.bone("root"), vb("body", "root", (0, 0, 0), body), vb("scarf", "body", (0, 2.9, 0), scarf), vb("arm_r", "body", (-1.8, 2.7, 0), arm(-1)), vb("arm_l", "body", (1.8, 2.7, 0), arm(1)),
            M.bone("head", "body", pivot=(0, 3.1, 0), boxes=hb), M.bone("lids", "head", pivot=(0, 4.2, 1.4), boxes=lids), M.bone("nose", "head", pivot=(0, 3.8, 1.3), boxes=nose),
            M.bone("mouth", "head", pivot=(0, 3.5, 1.2), boxes=mouth), vb("cap", "head", (0, 4.9, 0), cap)]


# what he does (property park:act): 0 asleep, 1 his nose tickles, 2 ACHOO, 3 "oops!"
def yeti_anims():
    B = "math.sin(q.anim_time * 90)"                           # one breath in four seconds
    return {
        "sleep": {"loop": True, "bones": {"body": {"scale": [f"1 + 0.02 * {B}", f"1 + 0.045 * {B}", f"1 + 0.03 * {B}"]}, "head": {"rotation": [f"16 - 5 * {B}", 0, 8]},
                                          "mouth": {"scale": [1, f"0.55 + 0.45 * {B}", 1]}, "nose": {"scale": f"1 + 0.12 * {B}"}, "arm_r": {"rotation": [f"-6 + 3 * {B}", 0, 0]},
                                          "arm_l": {"rotation": [f"-6 + 3 * {B}", 0, 0]}}},
        "tickle": {"loop": True, "bones": {"body": {"scale": [1, "1 + 0.02 * q.anim_time", 1]}, "head": {"rotation": ["math.max(-32, 12 - 11 * q.anim_time) + 1.5 * math.sin(q.anim_time * 900)", 0, "3 * math.sin(q.anim_time * 700)"]},
                                           "nose": {"scale": "1.15 + 0.3 * math.abs(math.sin(q.anim_time * 800))", "position": ["0.8 * math.sin(q.anim_time * 1100)", 0, 0]},
                                           "mouth": {"scale": [1, "math.min(1.7, 0.6 + 0.28 * q.anim_time)", 1]}, "lids": {"scale": [1, "0.75 + 0.25 * math.sin(q.anim_time * 600)", 1]},
                                           "arm_r": {"rotation": ["math.max(-70, -18 * q.anim_time)", 0, 0]}, "arm_l": {"rotation": ["math.max(-70, -18 * q.anim_time)", 0, 0]}}},
        "sneeze": {"loop": "hold_on_last_frame", "animation_length": 1.2, "bones": {
            "body": {"rotation": {"0.0": [-8, 0, 0], "0.12": [22, 0, 0], "0.5": [14, 0, 0], "1.2": [0, 0, 0]}}, "head": {"rotation": {"0.0": [-32, 0, 0], "0.12": [38, 0, 0], "0.6": [24, 0, 0], "1.2": [0, 0, 0]}},
            "mouth": {"scale": {"0.0": [1, 1.7, 1], "0.12": [1.5, 2.6, 1.2], "0.8": [1.1, 1, 1]}}, "nose": {"scale": {"0.0": [1.4, 1.4, 1.4], "0.12": [1.9, 1.9, 1.9], "0.8": [1, 1, 1]}},
            "cap": {"position": {"0.0": [0, 0, 0], "0.2": [0, 14, -10], "0.7": [0, -30, -60]}, "scale": {"0.5": [1, 1, 1], "0.7": [0, 0, 0]}},
            "arm_r": {"rotation": {"0.0": [-70, 0, 0], "0.12": [30, 0, 0], "1.2": [0, 0, 0]}}, "arm_l": {"rotation": {"0.0": [-70, 0, 0], "0.12": [30, 0, 0], "1.2": [0, 0, 0]}}}},
        "oops": {"loop": True, "bones": {"head": {"rotation": [0, "18 * math.sin(q.anim_time * 160)", 0]}, "lids": {"scale": 0}, "cap": {"scale": 0}, "mouth": {"scale": [0.6, "0.9 + 0.2 * math.sin(q.anim_time * 300)", 1]},
                                         "arm_r": {"rotation": [-105, 0, -14]}, "arm_l": {"rotation": [-105, 0, 14]}}},
    }


def avalanche():
    """A rolling wall of snowballs with things sticking out of it, and a penguin who surfs on top of it. Its point is on the track
    under its middle; its front is +z. Bones: size > roll (the big ball), roll2 (the balls beside it), surf (the penguin)."""
    def ball(cx, cy, cz, r, seed):
        v = {}

        def c(x, y, z):
            d = math.dist((x, y, z), (cx, cy, cz)) + .14 * sin(5 * x + seed) * cos(4 * y + seed) * sin(5 * z)
            if d > r:
                return None
            n = (math.floor(x * 6) * 11 + math.floor(y * 6) * 5 + math.floor(z * 6) * 7 + seed) % 7
            return ICE if n == 0 else SHADOW if n < 3 else WHITE
        M.paint_box(v, (cx - r - .3, cy - r - .3, cz - r - .3, cx + r + .3, cy + r + .3, cz + r + .3), c)
        return v
    big = ball(0, 1.5, 0, 1.45, 1)
    M.paint_box(big, (.4, 2.7, -.2, .6, 3.4, 0), hexc("7a4a22"))             # a branch, a carrot, a lost ski, a hat
    M.paint_box(big, (-1.0, 1.4, 1.2, -.75, 1.65, 2.0), ORANGE)
    M.paint_box(big, (-.5, -.3, -1.0, -.25, .2, -.2), RED)
    M.paint_box(big, (.5, .9, -1.9, 1.1, 1.3, -1.3), INK)
    side = {}
    side.update(ball(-1.45, .95, -.35, .9, 3))
    side.update(ball(1.45, .85, -.25, .85, 5))
    foam = {}
    for i, (x, z, r) in enumerate(((-1.7, 1.0, .42), (-.6, 1.5, .5), (.5, 1.45, .45), (1.6, 1.0, .45), (0, -1.6, .6), (-1.2, -1.4, .5), (1.2, -1.3, .5))):
        foam.update(ball(x, r * .75, z, r, i))
    p = penguin_boxes(0, 0, 3.0, scarf="ffd23f", k=1.25, board=True)
    return [M.bone("root"), M.bone("size", "root"), M.bone("roll", "size", pivot=(0, 1.5, 0), vox=big), M.bone("roll2", "size", pivot=(0, .9, -.3), vox=side),
            M.bone("foam", "size", vox=foam), M.bone("surf", "size", pivot=(0, 3.0, 0), boxes=p["body"] + p["head"] + p["wing"])]


def avalanche_anim():
    return {"loop": True, "bones": {
        "size": {"scale": "v.sz"}, "roll": {"rotation": ["q.life_time * 420", 0, 0]}, "roll2": {"rotation": ["q.life_time * 610", 0, 0]},
        "foam": {"position": [0, "1.2 * math.sin(q.life_time * 900)", 0], "scale": ["1 + 0.08 * math.sin(q.life_time * 1300)", "1 + 0.2 * math.sin(q.life_time * 1100)", 1]},
        "surf": {"rotation": ["6 * math.sin(q.life_time * 500)", "25 * math.sin(q.life_time * 170)", "14 * math.sin(q.life_time * 310)"], "position": [0, "2 * math.abs(math.sin(q.life_time * 500))", 0]}}}


def snow_coat():
    """Lumps of snow on somebody's shoulders, back and lap and a cap of it on their head: it is put where they sit (its point = the
    top of the seat) for a moment after the avalanche. Open in the middle, so that the one inside can still look out."""
    v = {}

    def lump(x, y, z, a, b, c, n):
        M.paint_box(v, (x - a, y - b, z - c, x + a, y + b, z + c), lambda X, Y, Z: (WHITE if (math.floor(X * 8) + math.floor(Z * 8) * 3 + math.floor(Y * 8) * 5 + n) % 6 else SHADOW)
                    if ((X - x) / a) ** 2 + ((Y - y) / b) ** 2 + ((Z - z) / c) ** 2 < 1 else None)
    lump(-.38, .72, 0, .22, .16, .26, 1), lump(.38, .74, 0, .24, .18, .26, 2), lump(0, .45, -.36, .32, .42, .16, 3), lump(0, .16, .42, .34, .16, .32, 4)
    M.paint_box(v, (-.38, 1.36, -.38, .38, 1.75, .38), lambda x, y, z: WHITE if (x / .37) ** 2 + ((y - 1.4) / .3) ** 2 + (z / .37) ** 2 < 1 else None)
    return [M.bone("root", vox=v)]


# ================================================================ a track that forks
def fork_track(path_a, path_b, spec, s_fork):
    """The little cubes of two closed lines that are the same up to s_fork and meet again: one set of cubes. Where the two still run
    into each other the walls of one are left out inside the trough of the other (else a wall would stand across the way)."""
    out = {}
    inner = [{}, {}]
    d = 1 / 16
    for i, path in enumerate((path_a, path_b)):
        vox = CM.track_voxels(path, spec[i])
        for k, c in vox.items():
            if k not in out or c[0] < out[k][0]:             # (a floor wins over a wall)
                out[k] = (c[0], c[1])
        L = path[-1]["s"]
        n = int((L - s_fork + 6) / d)
        hw = spec[i]["hw"] - spec[i]["rw"] - .02
        for j in range(n + 1):
            fr = CM.frame_at(path, min(L, s_fork - 6 + j * d))
            if "bare" in fr["tags"]:
                continue
            P, u = fr["p"], fr["u"]
            lf = CM.cross(u, CM.norm(fr["f"]))
            a = -hw
            while a <= hw:
                for b in (.06, .19, .32, .44, .56):
                    q = CM.add(P, CM.add(CM.mul(lf, a), CM.mul(u, b)))
                    inner[i][(math.floor(q[0] * 8), math.floor(q[1] * 8), math.floor(q[2] * 8))] = True
                a += d
    for k in [k for k, (rank, _) in out.items() if rank == 2 and (k in inner[0] or k in inner[1])]:
        del out[k]
    return out
