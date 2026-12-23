"""The looks of the winter play rides (tools/park/things/winter_play.py has the plans, numbers and words; what the parts DO is
in ParkAddon/behavior_pack/scripts/brains/winter_play.js).

Models are made of little cubes like those of thrill_models.py (paint them, merge them into few boxes), written in the
THING's directions: x across, y up, z toward the back. A mob looks toward +z at yaw 0. Snowmen, teapots and penguins are
drawn looking at +z (so the script can turn them); the yeti is drawn looking at the front (-z) and is never turned.

Bones that turn, the way the game turns them:
    rotation x = +a carries what hangs down toward -z (the thing's front), and what stands up toward +z
    rotation y = +a carries +x toward +z;      rotation z = +a dips the +x end
"""
import math
import random

from . import thrill_models as TM
from .common import hexc, shade

sin, cos, rad = math.sin, math.cos, math.radians
WHITE, SNOW, ICE = hexc("fbfdff"), hexc("eef5fb"), hexc("bfe3f7")
RED, ORANGE, YELLOW, GREEN, BLUE, PURPLE, PINK = (hexc(c) for c in ("e8463c", "ff8a2a", "ffd23f", "3fae4a", "3f8fe0", "9a6ae0", "ff7fc0"))
INK, WOOD, WOOD_D, GOLD, TERRA = hexc("23232e"), hexc("9a6232"), hexc("6b4426"), hexc("ffcf3a"), hexc("c8693a")
box, line = TM.paint_box, TM.paint_line


def bone(name, parent=None, pivot=(0, 0, 0), vox=None, res=8, boxes=None):
    if boxes is None:
        boxes = [(*(q / res for q in b[:6]), b[6]) for b in TM.boxes_of(vox)] if vox else []
    return TM.bone(name, parent, pivot, boxes=boxes)


def ball(v, c, r, colour, res):
    """An egg shape: middle c, half sizes r (a number or three)."""
    r = (r, r, r) if not isinstance(r, tuple) else r

    def fn(x, y, z):
        if sum(((p - m) / q) ** 2 for p, m, q in zip((x, y, z), c, r)) < 1:
            return colour(x, y, z) if callable(colour) else colour
        return None
    box(v, tuple(m - q for m, q in zip(c, r)) + tuple(m + q for m, q in zip(c, r)), fn, res)


def disc(v, c, r, y0, y1, colour, res, r_in=0.0):
    """A flat round plate (or a ring) round (x, z) = c."""
    def fn(x, y, z):
        d = math.hypot(x - c[0], z - c[1])
        return (colour(x, y, z) if callable(colour) else colour) if r_in <= d < r else None
    box(v, (c[0] - r, y0, c[1] - r, c[0] + r, y1, c[1] + r), fn, res)


def draw_on(v, fn, res, side=1, out=False):
    """Draw a picture on what faces +z (side 1) or -z (-1): fn(x, y) -> colour or None. out: as new cubes that stand out
    of it (returned), else the cubes themselves change colour."""
    front = {}
    for (i, j, k) in v:
        if (i, j) not in front or k * side > front[(i, j)] * side:
            front[(i, j)] = k
    new = {}
    for (i, j), k in front.items():
        c = fn((i + .5) / res, (j + .5) / res)
        if c:
            (new if out else v)[(i, j, k + side if out else k)] = c
    return new


# ---- big round things out of few boxes: every layer of a ball is a few long boxes laid across each other. Boxes that overlap
# have one colour, so nothing flickers; what has another colour stands out a little or is nudged off the grid.
# (All in cubes: (x0, y0, z0, x1, y1, z1, colour); in_blocks makes them blocks.)
def lump(c, r, colour, res, h=2, cuts=4, low=None, high=None, flat=0.0):
    """An egg shape: middle c, half sizes r, in layers h cubes high, each of `cuts` boxes. colour: one, or colour(y). low, high: only the
    part between them. flat: 0 = an egg, 1 = a tin (straight up)."""
    r = (r, r, r) if not isinstance(r, tuple) else r
    y0 = round(max(c[1] - r[1], c[1] - r[1] if low is None else low) * res)
    y1 = round(min(c[1] + r[1], c[1] + r[1] if high is None else high) * res)
    layers = []
    for j in range(y0, y1, h):
        k = min(j + h, y1)
        t = ((j + k) / 2 / res - c[1]) / r[1]
        w = max(flat, math.sqrt(max(0.0, 1 - t * t)))
        col = colour((j + k) / 2 / res) if callable(colour) else colour
        if col is None:
            continue
        rects = []
        for n in range(cuts):
            a = rad(90 * (n + .5) / cuts)
            q = tuple(round((m + d * u * w * 1.03) * res) for d in (-1, 1) for m, u in ((c[0], r[0] * cos(a)), (c[2], r[2] * sin(a))))
            if q[2] > q[0] and q[3] > q[1]:
                rects = [o for o in rects if not (o[0] >= q[0] and o[1] >= q[1] and o[2] <= q[2] and o[3] <= q[3])]
                if not any(o[0] <= q[0] and o[1] <= q[1] and o[2] >= q[2] and o[3] >= q[3] for o in rects):
                    rects.append(q)
        if layers and layers[-1][2] == rects and layers[-1][3] == col and layers[-1][1] == j:
            layers[-1][1] = k
        else:
            layers.append([j, k, rects, col])
    return [(x0, j, z0, x1, k, z1, col) for j, k, rects, col in layers for x0, z0, x1, z1 in rects]


def tin(c, r, y0, y1, colour, res, cuts=3):
    """A round plate or post round (x, z) = c."""
    r = (r, r) if not isinstance(r, tuple) else r
    return lump((c[0], (y0 + y1) / 2, c[1]), (r[0], (y1 - y0) / 2, r[1]), colour, res, h=99, cuts=cuts, flat=1.0)


def cells(boxes):
    return {(x, y, z): q[6] for q in boxes for x in range(q[0], q[3]) for y in range(q[1], q[4]) for z in range(q[2], q[5])}


def drawn(boxes, fn, res, side=1, flat=False):
    """A picture on the front of some boxes (draw_on, standing out of them), as boxes. flat: all of it in one plane."""
    v = draw_on(cells(boxes), fn, res, side, out=True)
    if flat:
        z = max(k * side for _, _, k in v) * side
        v = {(i, j, m): c for (i, j, k), c in v.items() for m in range(min(k, z), max(k, z) + 1)}
    return TM.boxes_of(v)


def in_blocks(boxes, res, nudge=(0.0, 0.0, 0.0)):
    return [(*(v / res + nudge[i % 3] for i, v in enumerate(q[:6])), q[6]) for q in boxes]


def tufts(c, r, n, half, colours, where=lambda x, y, z: True):
    """n little patches spread over an egg shape (blocks), standing out of it a little."""
    out = []
    for i in range(n):
        y = 1 - 2 * (i + .5) / n
        a = i * 2.39996
        q = [m + .93 * u * d for m, u, d in zip(c, r, (math.sqrt(1 - y * y) * cos(a), y, math.sqrt(1 - y * y) * sin(a)))]
        if where(*q):
            out.append((*(v - h for v, h in zip(q, half)), *(v + h for v, h in zip(q, half)), colours[i % len(colours)]))
    return out


def posed(bones, moves=None):
    """The model's boxes as eight corners, every bone moved the way an animation moves it.
    moves: {bone: {"r": (x, y, z) degrees, "y": blocks up, "s": size}} -> [([8 corners], colour, bone)]"""
    moves = moves or {}
    by = {b["name"]: b for b in bones}

    def apply(b, p):
        m = moves.get(b["name"], {})
        rx, ry, rz = (rad(a) for a in m.get("r", (0, 0, 0)))
        s = m.get("s", 1.0)
        x, y, z = ((p[i] - b["pivot"][i]) * s for i in range(3))
        y, z = y * cos(rx) - z * sin(rx), y * sin(rx) + z * cos(rx)
        x, z = x * cos(ry) - z * sin(ry), x * sin(ry) + z * cos(ry)
        x, y = x * cos(rz) + y * sin(rz), -x * sin(rz) + y * cos(rz)
        q = (x + b["pivot"][0], y + b["pivot"][1] + m.get("y", 0.0), z + b["pivot"][2])
        return apply(by[b["parent"]], q) if b["parent"] else q
    return [([apply(b, (x, y, z)) for x in (q[0], q[3]) for y in (q[1], q[4]) for z in (q[2], q[5])], q[6], b["name"])
            for b in bones for q in b["boxes"]]


# ================================================================ a snowman (his feet at 0; he looks at +z)
SR = 12
HATS = ["top hat", "bobble hat", "crown", "teapot", "flower pot"]
NOSES = ["carrot", "banana", "fish", "clown nose", "pickle", "ice cream"]
SCARVES = [("e8463c", "fbfdff"), ("3fae4a", "ffd23f"), ("3f8fe0", "bfe3f7"), ("ff7fc0", "9a6ae0"), ("ff8a2a", "23232e")]
ARMS = ["sticks", "mittens", "fork and spoon", "tentacles", "wings"]
NECK, HEAD_Y, HAT_Y, NOSE_AT = 2.17, 2.62, 2.98, (0, 2.58, .44)


def thing_boxes(v):
    return in_blocks(TM.boxes_of(v), SR)


def hat_boxes(n):
    """[boxes in blocks] (like nose_boxes, scarf_boxes and arm_boxes)"""
    y = HAT_Y
    if n == 0:
        q = tin((0, 0), .56, y, y + .09, INK, SR, 4) + tin((0, 0), .4, y + .09, y + .25, RED, SR) + tin((0, 0), .37, y + .25, y + .66, INK, SR)
    elif n == 1:
        q = (tin((0, 0), .56, y - .1, y + .06, WHITE, SR, 4) + lump((0, y - .06, 0), (.53, .52, .53), lambda h: GREEN if int((h - y) / .11) % 2 else YELLOW, SR, h=1, cuts=3, low=y + .06)
             + lump((0, y + .52, 0), .17, WHITE, SR, h=1, cuts=2))
    elif n == 2:
        q = []
        a, b, m = round((y - .06) * SR), round((y + .2) * SR), round((y + .44) * SR)
        for u, w in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            f = lambda lo, hi, half: ((*(sorted((u * lo, u * hi)) if u else (-half, half)),), (*(sorted((w * lo, w * hi)) if w else (-half, half)),))
            (x0, x1), (z0, z1) = f(4, 5, 3)
            q.append((x0, a, z0, x1, b, z1, GOLD))
            (x0, x1), (z0, z1) = f(4, 5, 1)
            q.append((x0, b, z0, x1, m, z1, GOLD))
            (x0, x1), (z0, z1) = f(5, 6, 1)
            q.append((x0, a + 1, z0, x1, a + 3, z1, RED))
        for u in (-1, 1):
            for w in (-1, 1):
                (x0, x1), (z0, z1) = sorted((u * 3, u * 4)), sorted((w * 3, w * 4))
                q.append((x0, a, z0, x1, m, z1, GOLD))
    elif n == 3:
        v = {}
        line(v, (.42, y + .24, 0), (.7, y + .46, 0), .07, PINK, SR)
        q = (lump((0, y + .3, 0), (.44, .32, .44), PINK, SR, cuts=3) + tin((0, 0), .2, y + .58, y + .66, shade(PINK, -30), SR, 2) + lump((0, y + .72, 0), .09, GOLD, SR, cuts=1)
             + TM.boxes_of(v))
        h = round((y + .3) * SR)
        q += [(-8, h + 2, -1, -5, h + 3, 1, PINK), (-8, h - 1, -1, -7, h + 2, 1, PINK), (-8, h - 2, -1, -5, h - 1, 1, PINK)]
        q += [(-1, h, 5, 1, h + 2, 6, WHITE), (-1, h, -6, 1, h + 2, -5, WHITE)]
    else:
        q = tin((0, 0), .36, y - .04, y + .24, TERRA, SR) + tin((0, 0), .43, y + .24, y + .38, shade(TERRA, 18), SR) + tin((0, 0), .32, y + .38, y + .46, WOOD_D, SR, 2)
        a, b = round((y + .42) * SR), round((y + 1.02) * SR)
        q += [(-1, a, 0, 0, b - 2, 1, GREEN), (-4, b - 2, 0, 3, b + 2, 1, YELLOW), (-3, b - 3, 0, 2, b + 3, 1, YELLOW), (-2, b - 1, -1, 1, b + 1, 2, WOOD)]
    return in_blocks(q, SR)


def nose_boxes(n):
    x, y, z = NOSE_AT
    c = lambda half, y0, y1, z0, z1, col: (-half, y + y0, z + z0, half, y + y1, z + z1, col)
    if n == 0:
        return [c(.13, -.13, .12, -.02, .16, ORANGE), c(.105, -.105, .09, .16, .32, ORANGE), c(.075, -.075, .055, .32, .46, shade(ORANGE, -30)), c(.04, -.045, .02, .46, .62, ORANGE)]
    if n == 1:
        v = {}
        for i in range(5):
            a = rad(-50 + 26 * i)
            p = (0, y + .33 - .42 * cos(a), z + .38 + .48 * sin(a))
            line(v, p, p, .085 if 0 < i < 4 else .045, YELLOW if 0 < i < 4 else WOOD_D, SR)
        return thing_boxes(v)
    if n == 2:
        return [c(.05, -.2, .2, -.06, .05, shade(BLUE, -30)), c(.08, -.04, .16, .05, .6, BLUE), c(.08, -.15, -.04, .05, .6, ICE), c(.1, -.1, .1, .14, .5, BLUE), c(.13, .02, .1, .42, .48, INK)]
    if n == 3:
        return in_blocks(lump((0, y, z + .14), .2, RED, SR, cuts=2), SR) + [(-.1, y + .06, z + .26, -.02, y + .13, z + .37, WHITE)]
    if n == 4:
        P, L = hexc("4f9a34"), hexc("9ddc5a")
        return [c(.09, -.1, .1, -.08, .7, P), c(.12, -.13, .13, .04, .56, P), c(.05, .1, .15, .14, .22, L), c(.14, -.04, .04, .32, .4, L), c(.04, -.02, .06, .62, .72, L)]
    # (the cone points at you, a scoop on its wide end)
    return (in_blocks(lump((0, y, z + .06), .19, PINK, SR, cuts=2), SR) + [c(.05, .14, .24, .02, .12, RED)]
            + [c(.16 - .04 * i, -.16 + .04 * i, .16 - .04 * i, .2 + .11 * i, .31 + .11 * i, hexc("e0a860") if i % 2 else hexc("c98c48")) for i in range(4)])


def scarf_boxes(n):
    a, b = (hexc(c) for c in SCARVES[n])
    y0, y1 = round((NECK - .1) * SR), round((NECK + .14) * SR)
    q = [(4, y0, -3, 7, y1, 3, a), (-7, y0, -3, -4, y1, 3, a), (-3, y0, 4, 3, y1, 7, a), (-3, y0, -7, 3, y1, -4, a)]
    q += [(min(3 * u, 6 * u), y0, min(3 * w, 6 * w), max(3 * u, 6 * u), y1, max(3 * w, 6 * w), b) for u in (-1, 1) for w in (-1, 1)]
    q += [(2, y0 - 2 * i - 2, 6, 5, y0 - 2 * i, 7, a if i % 2 else b) for i in range(4)]
    return in_blocks(q, SR, (0, .02, .02))


def arm_boxes(n, s):
    """The arm on the +x (s 1) or -x (s -1) side."""
    side = lambda q: [(min(s * b[0], s * b[3]), b[1], b[2], max(s * b[0], s * b[3]), b[4], b[5], b[6]) for b in q]
    at = (.52, 1.85, 0)
    if n == 0:
        v = {}
        line(v, (*at[:2], 0), (1.2, 2.15, 0), .05, WOOD_D, SR)
        line(v, (1.0, 2.05, 0), (1.12, 2.4, 0), .045, WOOD_D, SR)
        line(v, (1.05, 2.08, 0), (1.32, 2.04, 0), .045, WOOD_D, SR)
        return side(thing_boxes(v))
    if n == 1:
        return side([(.48, 1.76, -.09, .76, 1.96, .09, BLUE), (.7, 1.84, -.1, .96, 2.06, .1, BLUE), (.92, 1.88, -.13, 1.0, 2.16, .13, WHITE),
                     (1.0, 1.94, -.12, 1.3, 2.26, .12, RED), (1.04, 1.9, -.1, 1.26, 2.3, .1, RED), (.96, 2.16, -.06, 1.08, 2.32, .06, RED)])
    if n == 2:
        G = hexc("c3ccd4")
        q = [(.48, 1.8, -.05, .76, 1.92, .05, G), (.7, 1.9, -.05, .96, 2.02, .05, G), (.9, 2.0, -.05, 1.16, 2.12, .05, G)]
        if s > 0:
            return side(q + [(1.12, 2.1, -.05, 1.5, 2.32, .05, G), (1.18, 2.05, -.05, 1.44, 2.37, .05, G)])
        return side(q + [(1.12, 1.98, -.04, 1.2, 2.28, .04, G)] + [(1.2, 1.98 + .12 * i, -.03, 1.44, 2.04 + .12 * i, .03, G) for i in range(3)])
    if n == 3:
        q = []
        for i in range(7):
            t = i / 6
            m, h, w = .54 + .84 * t, 1.85 + .22 * sin(t * 5.2), .12 - .06 * t
            q.append((m - .08, h - w, -w, m + .08, h + w, w, hexc("9ddc5a") if i % 2 else GREEN))
        return side(q)
    out = []
    for cx, cy, r in ((1.0, 2.2, .4), (.88, 1.68, .28)):
        for w, h, d, col in ((1, .55, .04, PURPLE), (.55, 1, .04, PURPLE), (.8, .8, .04, PURPLE), (.72, .5, .055, PINK), (.5, .72, .055, PINK), (.33, .33, .07, YELLOW)):
            out.append((cx - r * w, cy - r * h, -.13 - d, cx + r * w, cy + r * h, -.13 + d, col))
    return side(out + [(.42, 1.8, -.15, .66, 2.0, -.11, PURPLE)])


def snowman_bones():
    heap = lump((0, -.05, 0), (.95, .5, .85), WHITE, SR, low=0)
    low = lump((0, .66, 0), (.84, .74, .84), WHITE, SR, low=0)
    mid = lump((0, 1.7, 0), (.62, .6, .62), WHITE, SR)
    head = lump((0, HEAD_Y, 0), (.5, .48, .5), WHITE, SR)
    buttons = drawn(mid, lambda x, y: INK if abs(x) < .09 and min(abs(y - 1.99), abs(y - 1.375)) < .06 else None, SR)

    def heart(x, y, cy=1.68, k=.2):
        u, w = x / k, (y - cy) / k
        return RED if (u * u + w * w - .5) ** 3 - u * u * w ** 3 * 1.4 < 0 else None

    def opened(x, y):
        for s in (-1, 1):
            if math.hypot(x - s * .2 - .03, y - 2.8) < .045:
                return WHITE
            if math.hypot(x - s * .2, y - 2.76) < .095:
                return INK
        d = math.hypot(x, y - 2.55)
        return INK if .24 < d < .31 and y < 2.45 else PINK if any(math.hypot(x - s * .33, y - 2.56) < .06 for s in (-1, 1)) else None
    shut = lambda x, y: INK if any(.05 < math.hypot(x - s * .2, y - 2.8) < .13 and y < 2.76 for s in (-1, 1)) or math.hypot(x, y - 2.34) < .05 else None
    # (a few patches of older snow, so he is not one big white blob)
    old = lambda c, r, n, k: tufts(c, r, n, k, [SNOW], lambda x, y, z: z < .55 * r[2] and y > .1)
    bones = [bone("root"), bone("dance", "root"), bone("heap", "root", boxes=in_blocks(heap, SR)),
             bone("low", "dance", boxes=in_blocks(low, SR) + old((0, .66, 0), (.84, .74, .84), 14, (.13, .09, .13))),
             bone("mid", "low", (0, 1.25, 0), boxes=in_blocks(mid + buttons, SR) + old((0, 1.7, 0), (.62, .6, .62), 9, (.1, .08, .1))),
             bone("heart", "mid", (0, 1.68, .6), boxes=in_blocks(drawn(mid, heart, SR, flat=True), SR)),
             bone("head", "mid", (0, 2.2, 0), boxes=in_blocks(head, SR)),
             bone("eyes_open", "head", (0, 2.7, 0), boxes=in_blocks(drawn(head, opened, SR), SR)),
             bone("eyes_shut", "head", (0, 2.7, 0), boxes=in_blocks(drawn(head, shut, SR), SR))]
    bones += [bone(f"hat{i + 1}", "head", (0, HAT_Y, 0), boxes=hat_boxes(i)) for i in range(len(HATS))]
    bones += [bone(f"nose{i + 1}", "head", NOSE_AT, boxes=nose_boxes(i)) for i in range(len(NOSES))]
    bones += [bone(f"scarf{i + 1}", "mid", (0, NECK, 0), boxes=scarf_boxes(i)) for i in range(len(SCARVES))]
    for name, s in (("arm_l", 1), ("arm_r", -1)):
        bones.append(bone(name, "mid", (s * .52, 1.85, 0)))
        bones += [bone(f"{name}{i + 1}", name, (s * .52, 1.85, 0), boxes=arm_boxes(i, s)) for i in range(len(ARMS))]
    return bones


def snowman_shown(bones, hat=1, nose=1, scarf=1, arms=1, awake=True):
    """Which bones a snowman shows (for the picture)."""
    on = {"heap": False, "heart": awake, "eyes_open": awake, "eyes_shut": not awake}
    for n, k in (("hat", hat), ("nose", nose), ("scarf", scarf), ("arm_l", arms), ("arm_r", arms)):
        for b in bones:
            if b["name"][:-1] == n and b["name"][-1].isdigit():
                on[b["name"]] = b["name"][-1] == str(k)
    return lambda name: on.get(name, True)


# ---------------------------------------------------------------- the dressing table: a stump of snow with a thing over it
CHOICES = ["hat", "nose", "scarf", "arms", "heart"]


def choice_bones():
    st = {}
    disc(st, (0, 0), .42, 0, .12, ICE, SR)
    disc(st, (0, 0), .36, .12, .55, lambda x, y, z: WHITE if int((math.degrees(math.atan2(z, x)) % 360) / 30) % 2 else SNOW, SR)
    disc(st, (0, 0), .45, .55, .68, WHITE, SR)
    shift = lambda q, *d: [(*(v + d[i % 3] for i, v in enumerate(b[:6])), b[6]) for b in q]
    heart = {}
    k = .36
    box(heart, (-.5, .7, -.12, .5, 1.6, .12), lambda x, y, z: (hexc("ff8f88") if x < -.12 and y > 1.22 else RED)
        if ((x / k) ** 2 + ((y - 1.12) / k) ** 2 - 1) ** 3 - (x / k) ** 2 * ((y - 1.12) / k) ** 3 < 0 else None, SR)
    scarf = {}
    disc(scarf, (0, 0), .36, .85, 1.02, lambda x, y, z: RED if int((math.degrees(math.atan2(z, x)) % 360) / 24) % 2 else WHITE, SR, r_in=.18)
    box(scarf, (.12, .78, .26, .34, 1.3, .38), lambda x, y, z: RED if int(y / .14) % 2 else WHITE, SR)
    arm = {}
    line(arm, (-.35, .85, 0), (.3, 1.25, 0), .05, WOOD_D, SR)
    ball(arm, (.38, 1.33, 0), (.18, .2, .13), RED, SR)
    show = [shift(hat_boxes(0), 0, .85 - HAT_Y, 0), shift(nose_boxes(0), 0, 1.1 - NOSE_AT[1], -.7), *(thing_boxes(v) for v in (scarf, arm, heart))]
    return [bone("root", vox=st, res=SR), bone("item", "root", (0, 1.1, 0))] + [bone(f"item{i}", "item", (0, 1.1, 0), boxes=q) for i, q in enumerate(show)]


# ================================================================ the snow globe: its village, and its huge snowflakes
def village_bones():
    """Little houses round a clock tower (its middle on the floor in the middle of the globe; nothing reaches past 2)."""
    v = {}
    R = 8
    disc(v, (0, 0), 1.95, 0, .13, lambda x, y, z: ICE if math.hypot(x - .9, z + 1.1) < .5 else WHITE, R)
    houses = [(1.15, .45, RED), (.1, 1.35, BLUE), (-1.2, .55, YELLOW), (-1.0, -.85, GREEN)]
    for x, z, c in houses:
        x, z = round(x * R) / R, round(z * R) / R
        out = math.atan2(z, x)
        box(v, (x - .375, .125, z - .375, x + .375, .875, z + .375), c, R)
        for i in range(4):
            w = .5 - i * .125
            box(v, (x - w, .875 + i * .125, z - .5, x + w, 1.0 + i * .125, z + .5), WHITE, R)
        dx, dz = (1, 0) if abs(cos(out)) > abs(sin(out)) else (0, 1)
        s = 1 if (cos(out) if dx else sin(out)) > 0 else -1
        lo, hi = sorted((s * .375, s * .5))
        for m, w, h0, h1, col in ((-.2, .1, .4, .65, hexc("ffe98a")), (.2, .1, .125, .6, WOOD_D)):       # a lit window and a door
            if dx:
                box(v, (x + lo, h0, z + m - w, x + hi, h1, z + m + w), col, R)
            else:
                box(v, (x + m - w, h0, z + lo, x + m + w, h1, z + hi), col, R)
    # the clock tower in the middle
    box(v, (-.375, .125, -.375, .375, 2.25, .375), hexc("c98c5d"), R)
    for i in range(5):
        w = .5 - i * .1
        box(v, (-w, 2.25 + i * .2, -w, w, 2.45 + i * .2, w), WHITE if i else hexc("3f8fe0"), R)
    box(v, (-.0625, 3.25, -.0625, .0625, 3.5, .0625), GOLD, R)
    for s in (-1, 1):
        lo, hi = sorted((s * .375, s * .5))
        box(v, (-.25, 1.5, lo, .25, 2.0, hi), WHITE, R)
        box(v, (-.0625, 1.7, *sorted((s * .5, s * .625))[:1], .0625, 1.95, *sorted((s * .5, s * .625))[1:]), INK, R)
        box(v, (lo, 1.5, -.25, hi, 2.0, .25), WHITE, R)
    for x, z in ((.75, -1.6), (1.65, -.4), (.95, 1.45), (-.85, 1.5), (-1.7, -.2), (-.3, -1.55)):
        x, z = round(x * R) / R, round(z * R) / R
        box(v, (x - .0625, .125, z - .0625, x + .0625, .375, z + .0625), WOOD_D, R)
        for i, w in enumerate((.3125, .25, .1875, .125)):
            box(v, (x - w, .375 + i * .19, z - w, x + w, .375 + (i + 1) * .19, z + w), WHITE if i in (1, 3) else hexc("2f8a4a"), R)
    return [bone("root", vox=v, res=R)]


FLAKES = 12


def flake_boxes(kind):
    """One big snowflake, flat in x and y, its middle at 0."""
    v = {}
    c = [WHITE, ICE, hexc("9fd4f2")][kind % 3]
    for a in range(0, 360, 60):
        ux, uy = cos(rad(a + 30)), sin(rad(a + 30))
        line(v, (0, 0, 0), (ux * .58, uy * .58, 0), .05, c, 10)
        for t, n in (((.34, .2),) if kind % 2 else ((.24, .14), (.42, .14))):
            for s in (-55, 55):
                wx, wy = cos(rad(a + 30 + s)), sin(rad(a + 30 + s))
                line(v, (ux * t, uy * t, 0), (ux * t + wx * n, uy * t + wy * n, 0), .05, c, 10)
    return v


def flake_place(i):
    """(angle round the globe, how far out, how high it flies: 0..1 of the way) of big snowflake i."""
    return (i * 137.5 % 360, 1.6 + 1.9 * ((i * 5) % 7) / 6, .22 + .78 * ((i * 7) % FLAKES) / (FLAKES - 1))


def flake_bones():
    out = [bone("root"), bone("whirl", "root")]
    boxes = [bone("x", vox=flake_boxes(k), res=10)["boxes"] for k in range(3)]
    for i in range(FLAKES):
        a, r, _ = flake_place(i)
        x, z = r * cos(rad(a)), r * sin(rad(a))
        out.append(bone(f"fly{i}", "whirl", (x, 0, z)))
        out.append(bone(f"flake{i}", f"fly{i}", (x, 0, z), boxes=[(q[0] + x, q[1], q[2] + z, q[3] + x, q[4], q[5] + z, q[6]) for q in boxes[i % 3]]))
    return out


def flake_anim():
    """v.up = how high the snow flies (blocks), v.tw = the turn."""
    b = {"whirl": {"rotation": [0, "v.tw", 0]}}
    for i in range(FLAKES):
        _, _, h = flake_place(i)
        b[f"fly{i}"] = {"position": [0, f"16 * (0.5 + v.up * {round(1.25 * h, 3)} + math.sin(q.life_time * 50 + {i * 47}) * 0.3)", 0], "scale": "math.clamp(v.up * 0.8, 0, 1)"}
        b[f"flake{i}"] = {"rotation": [0, f"q.life_time * {40 + 9 * (i % 5)} + {i * 60}", f"math.sin(q.life_time * 40 + {i * 80}) * 25"]}
    return {"loop": True, "bones": b}


# ================================================================ Socks the yeti (he looks at -z; his feet at 0) and the basket
YR = 6
YETI = {"at": (7.5, 1.0, 9.0),       # where he stands
        "shoulder": 7.2, "arm": 4.4, "side": 1.95,     # his shoulders (over his feet), how long his arms are, how far from the middle
        "crouch": 3.0,               # how far his body comes down when he sits
        "hang": 1.37}                # the basket's bottom is this far under his hands
FUR, FUR_L, FUR_D, BELLY, SKIN = hexc("7f9cc4"), hexc("9db6d8"), hexc("6884ad"), hexc("cfdcee"), hexc("4b5f86")


def yeti_bones():
    Y = YETI
    sh, L = Y["shoulder"], Y["arm"]
    F = [FUR_D, FUR_L, FUR_D]
    grey = lambda c, r, n, h, where=lambda x, y, z: True: tufts(c, r, n, h, F, where)
    legs, body = [], []
    for s in (-1, 1):
        x = s * 1.05
        legs += in_blocks(lump((x, 1.95, 0), (.85, 1.45, .85), lambda y: FUR if y > 1.9 else GREEN if int(y / .34) % 2 else WHITE, YR, cuts=5, flat=1.0), YR)     # stripy socks
        legs += in_blocks(lump((x, .1, -.45), (.95, .75, 1.35), WHITE, YR, h=1, cuts=5, low=0), YR)
        # (the socks' stripes go over his feet, and red toes)
        for k, (z0, z1) in enumerate(((-1.62, -1.2), (-1.0, -.7), (-.4, -.1))):
            u = min(1.0, math.sqrt(1 - ((max(abs(z0 + .45), abs(z1 + .45)) - .12) / 1.35) ** 2))
            c = GREEN if k else RED
            legs += [(x - .97 * u, .02, z0 - (.24 if k == 0 else 0), x + .97 * u, .52 * u + .02, z1, c), (x - .74 * u, .02, z0 - (.24 if k == 0 else 0), x + .74 * u, .84 * u, z1, c)]
    big, chest = ((0, 4.9, 0), (2.45, 2.75, 1.95)), ((0, 6.7, 0), (2.0, 1.5, 1.6))
    body = lump(*big, FUR, YR, cuts=5) + lump(*chest, FUR, YR, cuts=5, low=6.0)
    body = in_blocks(body + drawn(body, lambda x, y: BELLY if (x / 1.5) ** 2 + ((y - 4.6) / 1.75) ** 2 < 1 else None, YR, side=-1), YR)
    body += grey(*big, 150, (.15, .2, .15), lambda x, y, z: y > 2.4 and (z > -.5 or (x / 1.8) ** 2 + ((y - 4.6) / 2.05) ** 2 > 1)) + grey(*chest, 80, (.15, .2, .15), lambda x, y, z: y > 6.6)
    skull = ((0, 8.9, -.15), (1.75, 1.75, 1.5))
    head = lump(*skull, FUR, YR, cuts=5)
    for s in (-1, 1):
        head += lump((s * 1.75, 9.0, -.1), (.4, .5, .3), SKIN, YR, cuts=2)
    # the face: a lighter patch, a big blue nose, rosy cheeks
    patch = drawn(head, lambda x, y: BELLY if (x / 1.25) ** 2 + ((y - 8.75) / 1.05) ** 2 < 1 else None, YR, side=-1)
    front = head + patch
    cheeks = drawn(front, lambda x, y: PINK if any(math.hypot(x - s * .95, (y - 8.35) * 1.2) < .27 for s in (-1, 1)) else None, YR, side=-1)

    def eyes(x, y, wide=False):
        for s in (-1, 1):
            r = .42 if wide else .36
            if math.hypot(x - s * .55, y - 9.2 - (.2 if wide else 0)) < r * .55:
                return INK
            if math.hypot(x - s * .55, y - 9.2) < r:
                return WHITE
        return None

    def smile(x, y):
        d = math.hypot(x, y - 8.6)
        if y < 8.35 and d < .85:
            return WHITE if y > 8.17 and .15 < abs(x) < .42 else INK if d > .68 or y > 8.17 else RED
        return None

    def oops(x, y):
        d = math.hypot(x, y - 8.0)
        return INK if d < .3 else SKIN if d < .42 else None
    face = lambda e, m: in_blocks(drawn(front, lambda x, y: e(x, y) or m(x, y), YR, side=-1), YR)
    happy, whoops = face(eyes, smile), face(lambda x, y: eyes(x, y, True), oops)
    head = (in_blocks(front + cheeks + lump((0, 8.75, -1.85), (.36, .3, .35), BLUE, YR, h=1, cuts=3), YR)
            + grey(*skull, 70, (.13, .18, .13), lambda x, y, z: z > -.6 and 7.6 < y < 9.7))
    # the green bobble hat
    c = (0, 10.0, -.1)
    hat = in_blocks(lump(c, (1.6, 1.35, 1.4), lambda y: GREEN if int(y / .34) % 2 else shade(GREEN, -28), YR, h=1, cuts=4, low=10.33)
                    + lump(c, (1.82, .42, 1.62), WHITE, YR, h=1, cuts=5), YR)
    for i in range(20):                     # (the ribs of its brim)
        a = rad(i * 18 + 9)
        x, z = 1.76 * cos(a), -.1 + 1.56 * sin(a)
        hat.append((x - .1, 9.8, z - .1, x + .1, 10.2, z + .1, hexc("bfe6c6")))
    hat += in_blocks(lump((0, 11.7, -.1), .55, YELLOW, YR, h=1, cuts=4), YR) + tufts((0, 11.7, -.1), (.55, .55, .55), 22, (.1, .1, .1), [WHITE, shade(YELLOW, -25)])
    bones = [bone("root"), bone("legs", "root", boxes=legs), bone("body", "root", (0, 3.0, 0), boxes=body),
             bone("head", "body", (0, 7.7, 0), boxes=head), bone("hat", "head", (0, 7.7, 0), boxes=hat),
             bone("face_happy", "head", (0, 7.7, 0), boxes=happy), bone("face_oops", "head", (0, 7.7, 0), boxes=whoops)]
    for name, s in (("arm_l", 1), ("arm_r", -1)):
        x = s * Y["side"]
        top, end = sh + .5, sh - L + .25
        arm = lump((x, top - .6, 0), (.62, .6, .62), FUR, YR, h=1, cuts=4, low=top - .6)
        for i in range(4):
            w = .64 - .035 * i
            arm += tin((x, 0), w, end + (top - .6 - end) * (3 - i) / 4, end + (top - .6 - end) * (4 - i) / 4, FUR, YR, 4)
        arm += lump((x, sh - L + .2, 0), (.55, .55, .6), SKIN, YR, h=1, cuts=4)
        fur = tufts((x, (top + end) / 2, 0), (.6, .01, .6), 50, (.12, .17, .12), F)
        fur = [(b[0], b[1] + d, b[2], b[3], b[4] + d, b[5], b[6]) for i, b in enumerate(fur) for d in [(i / 49 - .5) * (top - end - 1.1)]]
        bones.append(bone(name, "body", (x, sh, 0), boxes=in_blocks(arm, YR) + fur))
    return bones


def yeti_moves(c, a, look=0.0, turn=0.0):
    """His bones' moves for the picture: c = how far down he sits (blocks), a = his arms (degrees, + toward the front)."""
    return {"body": {"y": -c}, "arm_l": {"r": (a, 0, 0)}, "arm_r": {"r": (a, 0, 0)}, "head": {"r": (look, turn, 0)}}


YETI_ANIM = {"loop": True, "bones": {
    "body": {"position": [0, "-16 * v.cr + math.sin(q.life_time * 90) * 0.6", 0]},
    "arm_l": {"rotation": ["v.ar", 0, 0]}, "arm_r": {"rotation": ["v.ar", 0, 0]},
    "head": {"rotation": ["v.lo", "math.sin(q.life_time * 40) * 9 * (1 - v.bz)", "math.sin(q.life_time * 27) * 5 * (1 - v.bz)"]},
    "hat": {"rotation": [0, 0, "math.sin(q.life_time * 70) * 2"]}}}

BASKET = {"r": 1.35, "high": 1.0, "seats": 6, "ring": .76, "bench": .35}


def basket_bones():
    """A round wicker basket (the middle of its bottom at 0) with a bench round it and a ribbon."""
    v = {}
    R, H = BASKET["r"], BASKET["high"]
    weave = lambda x, y, z: hexc("d9a45a") if (int((math.degrees(math.atan2(z, x)) % 360) / 12) + int(y / .16)) % 2 else hexc("b67f3c")
    disc(v, (0, 0), R - .1, 0, .125, hexc("9a6a30"), 8)
    disc(v, (0, 0), R, .1, H, weave, 8, r_in=R - .16)
    disc(v, (0, 0), R + .04, H - .12, H + .06, RED, 8, r_in=R - .2)
    disc(v, (0, 0), R - .1, .125, BASKET["bench"], hexc("8a5a2c"), 8, r_in=.52)
    for s in (-1, 1):                       # two handles where his hands hold it
        for y in range(4):
            box(v, (min(s * (R - .1), s * (R + .1)), H + y * .125, -.12, max(s * (R - .1), s * (R + .1)), H + (y + 1) * .125, .12), WOOD_D, 8)
    return [bone("root", vox=v, res=8)]


def basket_seats():
    """[x, y, z from the basket's bottom, own yaw]: everybody looks out."""
    out = []
    for i in range(BASKET["seats"]):
        b = 30 + i * 360 / BASKET["seats"]
        x, z = cos(rad(b)), sin(rad(b))
        out.append([round(BASKET["ring"] * x, 3), BASKET["bench"], round(BASKET["ring"] * z, 3), round(math.degrees(math.atan2(-x, z)), 1)])
    return out


# ================================================================ Human Curling: the teapots, the rings, the arrow, the sweepers
POT_R = .86
POT_COLOURS = [("e8463c", "fbfdff"), ("3f8fe0", "ffd23f"), ("3fae4a", "fbfdff"), ("ff7fc0", "9a6ae0"), ("ffd23f", "e8463c")]
POT_BENCH = .4


def pot_bones():
    """A giant teapot looking at +z (its spout in front); you sit inside. Colour keys A and B are filled in by its picture."""
    v = {}
    R = 12

    def pot(x, y, z):
        d = math.hypot(x, z)
        r = .62 + .24 * sin(math.pi * min(1, (y + .12) / 1.05))
        if d > r or (y > .3 and d < r - .13):
            return None
        a = (math.degrees(math.atan2(z, x)) % 60) / 60
        dot = math.hypot((a - .5) * .9, y - .5) < .15
        return "W" if y > .86 or y < .08 else "B" if dot else "A"
    box(v, (-.9, 0, -.9, .9, 1.0, .9), pot, R)
    box(v, (-.4, .2, -.5, .4, POT_BENCH, .1), "S", R)
    line(v, (0, .4, .8), (0, .62, 1.02), .13, "A", R)
    line(v, (0, .62, 1.02), (0, .98, 1.16), .09, "A", R)
    box(v, (-.13, .98, 1.05, .13, 1.06, 1.3), "W", R)
    for a in range(-80, 81, 8):
        line(v, (0, .52 + .32 * sin(rad(a)), -.82 - .36 * cos(rad(a))), (0, .52 + .32 * sin(rad(a)), -.82 - .36 * cos(rad(a))), .065, "B", R)
    # its lid stands up behind you, like the back of a chair
    def lid(x, y, z):
        d = math.hypot(x, y - 1.22)
        return None if d > .5 else "W" if d > .42 else "A" if d > .16 else "B"
    box(v, (-.5, .72, -.8, .5, 1.75, -.7), lid, R)
    ball(v, (0, 1.22, -.88), .1, "B", R)
    return [bone("root"), bone("pot", "root", vox=v, res=R)]


def pot_colours(a, b):
    out = {}
    for k, c in (("A", hexc(a)), ("B", hexc(b)), ("W", hexc("fff6dc")), ("S", hexc("8a5a34"))):
        out.update({k + "t": shade(c, 14), k + "s": c, k + "b": shade(c, -40)})
    return out


RINGS = [(.55, GOLD), (1.15, RED), (1.8, WHITE), (2.6, BLUE)]       # how far out each colour goes


def rings_bones():
    cells = {}
    r8 = 6
    for i in range(-16, 16):
        for k in range(-16, 16):
            d = math.hypot((i + .5) / r8, (k + .5) / r8)
            c = next((c for r, c in RINGS if d < r), None)
            if c:
                cells[(i, k)] = c
    from .slides_models import merge
    return [bone("root", boxes=[(x0 / r8, 0, z0 / r8, x1 / r8, .03, z1 / r8, c) for x0, z0, x1, z1, c in merge(cells)])]


def arrow_bones():
    """A flat arrow along +z from 1.2 to 4.2 (made longer and shorter by its bone's size)."""
    cells = {}
    for i in range(-8, 8):
        for k in range(0, 24):
            x, z = (i + .5) / 8, k / 8
            half = .22 if z < 2 else .75 * (3 - z)
            if abs(x) < half:
                cells[(i, k)] = [hexc("7af06a"), YELLOW, ORANGE, RED][min(3, k // 6)]
    from .slides_models import merge
    return [bone("root"), bone("arrow", "root", (0, 0, 1.2), boxes=[(x0 / 8, 0, 1.2 + z0 / 8, x1 / 8, .05, 1.2 + z1 / 8, c) for x0, z0, x1, z1, c in merge(cells)])]


def sweeper_bones():
    """A penguin with a broom and a stripy scarf; it looks at +z."""
    b, h, br = {}, {}, {}
    ball(b, (0, .5, 0), (.36, .46, .3), lambda x, y, z: WHITE if z > .1 and abs(x) < .24 else INK, SR)
    draw_on(b, lambda x, y: WHITE if (x / .24) ** 2 + ((y - .44) / .34) ** 2 < 1 else None, SR)
    disc(b, (0, 0), .3, .82, .95, lambda x, y, z: RED if int((math.degrees(math.atan2(z, x)) % 360) / 30) % 2 else YELLOW, SR)
    for s in (-1, 1):
        box(b, (s * .17 - .12, 0, -.05, s * .17 + .12, .08, .35), ORANGE, SR)
    ball(h, (0, 1.15, 0), (.28, .27, .28), INK, SR)
    draw_on(h, lambda x, y: INK if any(math.hypot(x - s * .11, y - 1.2) < .05 for s in (-1, 1)) else WHITE if (x / .2) ** 2 + ((y - 1.13) / .16) ** 2 < 1 else None, SR)
    box(h, (-.08, 1.05, .24, .08, 1.14, .44), ORANGE, SR)
    line(br, (0, .95, .2), (0, .16, .75), .04, WOOD, SR)
    box(br, (-.3, 0, .66, .3, .17, .84), lambda x, y, z: GOLD if int((x + 3) / .083) % 2 else hexc("e0a83a"), SR)
    wing = {}
    for s in (-1, 1):
        line(wing, (s * .34, .78, 0), (s * .1, .6, .4), .07, INK, SR)
    return [bone("root"), bone("body", "root", (0, 0, 0), vox=b, res=SR), bone("head", "body", (0, .95, 0), vox=h, res=SR),
            bone("broom", "body", (0, .8, 0), vox={**br, **wing}, res=SR)]


SWEEPER_ANIM = {"loop": True, "bones": {
    "body": {"rotation": [0, 0, "math.sin(q.life_time * (v.bz > 0.5 ? 900 : 160)) * (3 + 9 * v.bz)"],
             "position": [0, "math.abs(math.sin(q.life_time * (v.bz > 0.5 ? 700 : 120))) * (0.4 + 1.6 * v.bz)", 0]},
    "head": {"rotation": [0, "math.sin(q.life_time * 60) * 25 * (1 - v.bz)", 0]},
    "broom": {"rotation": [0, "math.sin(q.life_time * 1100) * 38 * v.bz + math.sin(q.life_time * 80) * 6", 0]}}}


def random_look(n):
    r = random.Random(n)
    return dict(hat=r.randint(1, 5), nose=r.randint(1, 6), scarf=r.randint(1, 5), arms=r.randint(1, 5))
