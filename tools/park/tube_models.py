"""Closed tube slides: the pipe round a path, the posts under it, heads and creatures (tools/park/things/tubes.py has the plans).

A tube is a row of rings along a coasters_models.build_path line: each ring is one bone, turned round y (its way) and x (its slope), with up to
eight boxes: floor, roof, two walls, four corners. A rider sits on the line (the floor's top), so the inside is 1.44 wide and 1.65 high.
Bones, the way the game turns them: x first, then y. rotation y = +yaw carries the thing's +z (forward) to the way of that Minecraft yaw;
rotation x = MINUS the slope lifts the front (the coasters' cars do the same). `turned()` does the same sums for pictures and checks.
"""
import math

from . import coasters_models as CM
from . import thrill_models as TM
from .common import hexc, shade

IN, HI, TH, CUT = .72, 1.65, .13, .34          # half the inside's width, its height, how thick, the corners' size
OUT = IN + TH


def ring(a, b, floor, wall, kind="full", grow=0.0):
    """One ring's boxes, from a to b along its way. kind: full | window (no walls) | open (a gutter) | hoop (a fat joint)."""
    g = grow + (.07 if kind == "hoop" else 0)
    f0, w1, h1 = -TH - g, OUT + g, HI + TH + g
    out = [(-IN + CUT, f0, a, IN - CUT, 0, b, floor)]
    for s in (-1, 1):
        x = lambda p, q: (min(s * p, s * q), max(s * p, s * q))
        c = x(IN - CUT, w1 - .1)
        out.append((c[0], f0 + .1, a, c[1], CUT * .45, b, floor))
        if kind == "open":
            w = x(IN, w1)
            out.append((w[0], CUT * .45, a, w[1], .55, b, wall))
            continue
        if kind != "window":
            w = x(IN, w1)
            out.append((w[0], CUT * .45, a, w[1], HI - CUT * .45, b, wall))
        out.append((c[0], HI - CUT * .45, a, c[1], h1 - .1, b, wall))
    if kind != "open":
        out.append((-IN + CUT, HI, a, IN - CUT, h1, b, wall))
    return out


def cuts(path, step=1.0, most=17.0):
    """Where the rings meet: every `step` blocks, closer together in bends and where the slope changes."""
    s_end, out = path[-1]["s"], [0.0]
    at = lambda s: CM.frame_at(path, min(s, s_end - 1e-6))
    while out[-1] < s_end - 1e-6:
        a, d = at(out[-1]), step
        while d > .3:
            b = at(out[-1] + d)
            if abs((b["yaw"] - a["yaw"] + 180) % 360 - 180) <= most and abs(b["pitch"] - a["pitch"]) <= most:
                break
            d -= .1
        s = out[-1] + d
        out.append(s_end if s > s_end - .3 else s)
    return out


def tube_bones(path, look):
    """look: {"colour": f(ring number, share of the way 0..1) -> (floor, wall), "kind": f(n, share, frame) -> ring's kind, "dots": f(n, share) or None}"""
    marks, out = cuts(path), []
    L = path[-1]["s"]
    for n, (a, b) in enumerate(zip(marks, marks[1:])):
        f, u = CM.frame_at(path, (a + b) / 2), (a + b) / 2 / L
        p, q = CM.frame_at(path, a)["p"], CM.frame_at(path, min(b, L - 1e-6))["p"]
        d = [q[i] - p[i] for i in range(3)]
        flat = math.hypot(d[0], d[2])
        yaw, slope = CM.yaw_deg(d[0], d[2]), math.degrees(math.atan2(d[1], flat))
        turn = max(abs((CM.frame_at(path, max(0, a - .2))["yaw"] - CM.frame_at(path, min(L - 1e-6, b + .2))["yaw"] + 180) % 360 - 180), 0)
        half = math.dist(p, q) / 2
        lap = min(.22, .03 + OUT * math.tan(math.radians(turn) / 2) * .6)       # (the outside of a bend is longer: rings lap over)
        mid = tuple((p[i] + q[i]) / 2 for i in range(3))
        floor, wall = look["colour"](n, u)
        kind = look["kind"](n, u, f)
        boxes = ring(-half - lap, half + lap, floor, wall, kind, grow=.012 * (n % 2))
        if look.get("dots"):
            boxes += look["dots"](n, u, half)
        out.append({"name": f"r{n}", "parent": None, "pivot": mid, "rot": (-slope, yaw, 0), "boxes":
                    [(x0 + mid[0], y0 + mid[1], z0 + mid[2], x1 + mid[0], y1 + mid[1], z1 + mid[2], c) for x0, y0, z0, x1, y1, z1, c in boxes]})
    return out


def at_end(path, boxes, name="end", s=None, flat=True):
    """Boxes written round the path's end (x right.. of the way, y up from the floor, z forward) as one bone."""
    f = CM.frame_at(path, path[-1]["s"] - 1e-6 if s is None else s)
    m = f["p"]
    return {"name": name, "parent": None, "pivot": m, "rot": (0 if flat else -f["pitch"], f["yaw"], 0),
            "boxes": [(x0 + m[0], y0 + m[1], z0 + m[2], x1 + m[0], y1 + m[1], z1 + m[2], c) for x0, y0, z0, x1, y1, z1, c in boxes]}


def turned(bones):
    out = []
    for b in bones:
        rx, ry = (math.radians(v) for v in b["rot"][:2])
        px, py, pz = b["pivot"]

        def go(x, y, z):
            x, y, z = x - px, y - py, z - pz
            y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
            x, z = x * math.cos(ry) - z * math.sin(ry), x * math.sin(ry) + z * math.cos(ry)
            return x + px, y + py, z + pz
        for x0, y0, z0, x1, y1, z1, c in b["boxes"]:
            out.append(([go(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], c))
    return out


def posts(paths, k, gap, colour, solid, keep_off):
    """Posts under tube k: straight down to the ground, never through a tube, a block of the plan or a place where people walk."""
    if not gap:
        return []
    lines = {j: [CM.frame_at(p, i * .3)["p"] for i in range(int(p[-1]["s"] / .3))] for j, p in paths.items()}
    out, s, L = [], gap / 2, paths[k][-1]["s"]
    while s < L:
        for ds in (0, .6, -.6, 1.2, -1.2, 1.8, -1.8):
            if not 0 < s + ds < L:
                continue
            x, y, z = CM.frame_at(paths[k], s + ds)["p"]
            y -= TH
            if y < 1.5 or keep_off(x, z):
                continue
            if any(math.hypot(q[0] - x, q[2] - z) < 1.15 and q[1] < y - 1.0 for ln in lines.values() for q in ln):
                continue
            if any((math.floor(x + a), h, math.floor(z + b)) in solid for a in (-.15, .15) for b in (-.15, .15) for h in range(1, math.floor(y) + 1)):
                continue
            out.append((x - .13, 1, z - .13, x + .13, y, z + .13, colour))
            break
        s += gap
    return out


def model(identifier, bones, palette, origin):
    return TM.model(identifier, bones, palette, origin=origin)


# ---------------------------------------------------------------- a snake's or a worm's head: the rider comes out of its mouth
def head(skin, belly, eye, big=1.0, fangs=False, feelers=None, tongue=None):
    dark = shade(skin, -40)
    w, h, k = OUT + .22 * big, HI + TH + .3 * big, 1.15 * big
    b = [(-w, HI, -k, w, h, k * .8, skin), (-w * .8, h, -k * .8, w * .8, h + .16, k * .35, skin),
         (-w, -.34, -k, w, -TH, k * .9, belly)]
    for s in (-1, 1):
        x = lambda p, q: (min(s * p, s * q), max(s * p, s * q))
        a = x(IN + .02, w)
        b.append((a[0], -TH, -k, a[1], HI, k * .45, skin))
        e = x(w * .42, w * 1.04)
        b.append((e[0], h, -.1, e[1], h + .62 * big, .5 * big, hexc("ffffff")))
        p = x(w * .56, w * .9)
        b.append((p[0], h + .12, .5 * big, p[1], h + .46 * big, .54 * big, eye))
        n = x(.16, .32)
        b.append((n[0], HI + .12, k * .8, n[1], HI + .24, k * .83, dark))
        if fangs:
            t = x(.42, .58)
            b.append((t[0], HI - .34, k * .55, t[1], HI + .01, k * .72, hexc("fffdf0")))
        if feelers:
            t = x(.3, .42)
            b += [(t[0], h + .1, -.6, t[1], h + 1.1, -.48, dark), (t[0] - .08, h + 1.1, -.68, t[1] + .08, h + 1.38, -.4, feelers)]
    if tongue:
        b += [(-.16, -TH + .02, k * .8, .16, -.02, k * 1.5, tongue), (-.3, -TH + .02, k * 1.5, -.08, -.02, k * 1.85, tongue),
              (.08, -TH + .02, k * 1.5, .3, -.02, k * 1.85, tongue)]
    return b


# ---------------------------------------------------------------- who lives in the sewer, and in the tank (front = +z, y 0 = its feet)
def B(name, boxes, parent=None, pivot=(0, 0, 0)):
    return {"name": name, "parent": parent, "pivot": pivot, "rot": (0, 0, 0), "boxes": boxes}


def gator():
    """Chompy: a green alligator with a snorkel mask, half out of the slime."""
    g, d, y, w, k = hexc("4f9a3e"), hexc("3a7a30"), hexc("d9e08a"), hexc("fffdf0"), hexc("20242a")
    low = [(-.42, .1, .3, .42, .32, 1.7, y)] + [(x, .32, z, x + .1, .44, z + .1, w) for z in (.6, .95, 1.3, 1.55) for x in (-.4, .3)]
    top = [(-.45, .44, .3, .45, .78, 1.72, g), (-.36, .78, 1.45, -.14, .9, 1.68, d), (.14, .78, 1.45, .36, .9, 1.68, d)]
    top += [(x, .34, z, x + .1, .45, z + .1, w) for z in (.78, 1.12, 1.45) for x in (-.41, .31)]
    top += [(-.5, .74, .3, .5, 1.12, .62, hexc("ff8a2a")), (-.4, .8, .6, -.06, 1.06, .66, hexc("bfeaff")), (.06, .8, .6, .4, 1.06, .66, hexc("bfeaff")),
            (-.28, .88, .65, -.16, 1.0, .67, k), (.16, .88, .65, .28, 1.0, .67, k), (.5, .5, .3, .62, 1.7, .42, hexc("ffd23f")), (.5, 1.5, .3, .62, 1.72, .42, hexc("e8463c"))]
    body = [(-.6, 0, -1.6, .6, .62, .32, g), (-.5, .62, -1.5, .5, .72, .25, d)] + [(-.1, .72, z, .1, .92, z + .22, d) for z in (-1.4, -1.0, -.6, -.2)]
    body += [(s * .75 - .2, 0, z, s * .75 + .2, .22, z + .5, d) for s in (-1, 1) for z in (-1.3, -.2)]
    return [B("body", body), B("jaw", low, "body"), B("head", top, "body", (0, .44, .3))]


def rat(hat):
    f, p, k = hexc("8d8791"), hexc("f0a8b4"), hexc("20242a")
    b = [(-.2, 0, -.3, .2, .42, .22, f), (-.17, .34, .1, .17, .64, .44, f), (-.08, .38, .44, .08, .5, .56, f), (-.04, .44, .56, .04, .5, .6, p),
         (-.28, .58, .14, -.1, .78, .2, p), (.1, .58, .14, .28, .78, .2, p), (-.13, .52, .44, -.06, .59, .455, k), (.06, .52, .44, .13, .59, .455, k),
         (-.04, .04, -.9, .04, .12, -.3, p)]
    b += [(-.2, .64, .1, .2, .7, .42, hat), (-.12, .7, .16, .12, .98, .38, hat), (-.125, .72, .155, .125, .78, .385, hexc("e8463c"))]
    food = [(-.18, .2, .38, .18, .24, .66, hexc("ffc94a")), (-.18, .2, .34, .18, .3, .4, hexc("b9743a")), (-.1, .24, .46, 0, .26, .56, hexc("d8392f"))]
    return [B("body", b), B("food", food, "body", (0, .2, .3))]


def sharks():
    """One mob: a big friendly shark and three fish that swim round and round the glass tunnel (bones that turn round the middle)."""
    g, w, k = hexc("6f8fae"), hexc("eef3f6"), hexc("20242a")
    shark = lambda x: [(x - .32, -.3, -1.0, x + .32, .3, .9, g), (x - .33, -.34, -.9, x + .33, -.12, .85, w), (x - .22, -.2, .9, x + .22, .22, 1.35, g), (x - .2, -.24, .9, x + .2, -.12, 1.3, w),
                       (x - .05, .3, -.35, x + .05, .8, .15, g), (x - .12, -.14, -1.6, x + .12, .16, -1.0, g), (x - .05, -.4, -1.95, x + .05, .6, -1.55, g),
                       (x - .8, -.16, -.1, x - .32, -.08, .35, g), (x + .32, -.16, -.1, x + .8, -.08, .35, g),
                       (x - .34, .06, .6, x - .31, .2, .74, k), (x + .31, .06, .6, x + .34, .2, .74, k), (x - .16, -.13, 1.34, x + .16, -.07, 1.37, w)]
    fish = lambda x, c, e: [(x - .1, -.2, -.3, x + .1, .2, .3, c), (x - .105, -.21, -.02, x + .105, .21, .1, e), (x - .04, -.22, -.52, x + .04, .22, -.3, e),
                            (x - .115, .02, .16, x + .115, .1, .24, k)]
    return [B("shark", shark(-2.55)), B("f0", fish(2.6, hexc("ff8a2a"), hexc("ffffff"))), B("f1", fish(-2.2, hexc("ffd23f"), hexc("3f8fe0"))),
            B("f2", fish(2.3, hexc("d84fd8"), hexc("ffd23f")))]
