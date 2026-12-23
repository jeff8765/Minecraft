"""Blocky swimming models for the fish that used to be catch items only (the rod / net / trap fish in catches.py),
drawn by code from their colours, in the same style and with the same contract as dive_models.py:

    model = MODELS["sailfish"](colours)   -> {"bones": [...], "anims": {...}}

Sizes are model pixels (16 = one block); the head points to -z; y = 0 is the bottom of the creature (every model is
lifted so its lowest point sits on 0). Turned boxes follow dive_models' sign rules (+x tips a box's top toward the
head; +z tips a fin on the +x side down). A bone with a rest rotation is never animated (none here have one).

INFO has my suggestion for how each one behaves (collision box, speed, shoal / glow flags, group size) for
dive_gen.SWIMMERS. Models with glow=True use only opaque pixels plus GLOW_ALPHA ones (entity_emissive); the others
may use see-through pixels (alpha 0) for ragged fin edges and the barreleye's glass head.
"""
import math

from .common import hexc, shade
from .dive_models import (CLEAR, GLOW_ALPHA, INK, WHITE, Model, eye_box, fin, flat, front_of, skin, wave,
                          wiggle)

SIDES = ("side_a", "side_b")


def glowing(c):
    return (c[0], c[1], c[2], GLOW_ALPHA)


# ---------------------------------------------------------------- putting it on the ground
def _rot(rx, ry, rz):
    """The game's turn (same maths as the preview's picture maker)."""
    ax, ay, az = math.radians(-rx), math.radians(ry), math.radians(-rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    X = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Y = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Z = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    mul = lambda A, B: [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(Z, mul(Y, X))


def _turn(p, rotation, pivot):
    R = _rot(*rotation)
    q = [p[i] - pivot[i] for i in range(3)]
    return [sum(R[i][k] * q[k] for k in range(3)) + pivot[i] for i in range(3)]


def corners(m):
    """Every box corner where it ends up (box and bone turns applied) - for the lowest point and for checks."""
    by = {b["name"]: b for b in m.bones}
    out = []
    for b in m.bones:
        for c in b["cubes"]:
            o, s = c["origin"], c["size"]
            for dx in (0, 1):
                for dy in (0, 1):
                    for dz in (0, 1):
                        p = [o[0] + dx * s[0], o[1] + dy * s[1], o[2] + dz * s[2]]
                        if "rotation" in c:
                            p = _turn(p, c["rotation"], c["pivot"])
                        bone = b
                        while bone:
                            if "rotation" in bone:
                                p = _turn(p, bone["rotation"], bone["pivot"])
                            bone = by.get(bone.get("parent"))
                        out.append(p)
    return out


def ground(m):
    """Lift (or lower) the whole model so its lowest point is at y = 0."""
    dy = -min(p[1] for p in corners(m))
    for b in m.bones:
        b["pivot"][1] += dy
        for c in b["cubes"]:
            c["origin"][1] += dy
            if "pivot" in c:
                c["pivot"][1] += dy
    return m


def finish(m, scale=1.0):
    return ground(m).done(scale)


# ---------------------------------------------------------------- painters
def hide(top, belly, split=0.55, off=0, stripe=None, bars=None, spots=None, spots_low=False, shine=False,
         eye=None, gills=(), mouth=False, bar_every=4):
    """A fish's skin for one box of a body made of several boxes. off = how far this box starts behind the front
    of the body, so bars and spots run on from box to box. eye = (pixels from this box's front, row)."""
    def paint(face, x, y, w, h):
        if face == "top":
            d = y + off
            if bars and d % bar_every == 2:
                return bars
            if spots and (d * 5 + x * 3) % 7 == 0:
                return spots
            return shade(top, -12) if (x + y) % 5 == 0 else top
        if face == "bottom":
            return belly
        v = (y + 0.5) / h
        col = top if v < split else belly
        if face == "front":
            if mouth and y == max(0, int(h * 0.62)) and 0 < x < w - 1:
                return shade(belly, -80)
            return col
        if face == "back":
            return col
        d = front_of(face, x, w)
        dg = d + off
        if stripe and h >= 3 and y == max(0, int(h * split) - 1):
            col = stripe
        if bars and v < split + 0.12 and dg % bar_every == 2:
            col = bars
        if spots and (v < split or spots_low) and (dg * 5 + y * 3) % 7 == 0:
            col = spots
        if shine and (dg * 7 + y * 11) % 13 == 0:
            col = shade(col, 55)
        if d in gills and 0.2 < v < 0.85:
            col = shade(col, -45)
        if mouth and d == 0 and y == max(0, int(h * 0.62)):
            col = shade(belly, -80)
        if eye and d == eye[0] and y == eye[1]:
            col = INK
        elif eye and d == eye[0] and y == eye[1] - 1 and h > 4:
            col = WHITE
        return col
    return paint


def edge_fin(colour, edge, where="top", rows=1):
    """A fin with a dark edge along its top (back fins) or its bottom (belly fins)."""
    def paint(face, x, y, w, h):
        if face in SIDES or face in ("front", "back"):
            if (where == "top" and y < rows) or (where == "bottom" and y >= h - rows):
                return edge
        if face == ("top" if where == "top" else "bottom"):
            return edge
        return colour
    return paint


def round_fin(colour, dots=None):
    """A paddle-shaped fin: the far corners cut round (see-through), a darker rim."""
    dark = shade(colour, -30)

    def paint(face, x, y, w, h):
        if face in SIDES:
            far = w - 1 - front_of(face, x, w)
            if (far == 0 and (y < h * 0.22 or y >= h * 0.78)) or (far == 1 and h > 4 and y in (0, h - 1)):
                return CLEAR
            if far == 0 or y in (0, h - 1):
                return dark
            if dots and (x + 2 * y) % 4 == 0:
                return dots
        return colour
    return paint


def lobe_fin(colour, base="bottom"):
    """A tall fin that narrows to a point and sweeps back (base = the end joined to the body: "bottom" for a fin on
    top of a fish, "top" for one underneath). See-through outside the shape."""
    dark = shade(colour, -30)

    def span(t, w):                     # (t: 0 at the base, 1 at the tip) -> the part of the fin's length that is there
        return t * w * 0.5, w - t * w * 0.15

    def paint(face, x, y, w, h):
        t = ((h - 1 - y) if base == "bottom" else y) / max(1, h - 1)
        if face in SIDES:
            d = front_of(face, x, w)
            lo, hi = span(t, w)
            if d + 0.5 < lo or d + 0.5 > hi:
                return CLEAR
            return dark if d - 0.5 < lo or d + 1.5 > hi else colour
        if face in ("front", "back"):
            return colour if t < 0.1 else CLEAR
        if face == ("top" if base == "bottom" else "bottom"):
            lo, hi = span(1.0, h)
            return dark if lo <= y + 0.5 <= hi else CLEAR
        return colour
    return paint


def oval_plate(colour, rim):
    """A thin flat plate cut to an oval (the flounder's frilly fin all round): rim stripes near the edge."""
    def paint(face, x, y, w, h):
        if face in ("top", "bottom"):
            r = ((x + 0.5) / w * 2 - 1) ** 2 + ((y + 0.5) / h * 2 - 1) ** 2
            if r > 1.0:
                return CLEAR
            return rim if r > 0.55 and (x + y) % 2 == 0 else colour
        return colour if abs((x + 0.5) / w * 2 - 1) < 0.3 else CLEAR
    return paint


def sail_fin(colour, shape, rib=None, spots=None):
    """A long back fin painted to a shape (it must be a flat, zero-thick box): 'sail' (sailfish: tall almost to
    the back), 'marlin' (a tall point at the front, low behind), 'long' (mahi-mahi: the same height all along)."""
    dark = shade(colour, -35)

    def frac(t):
        if shape == "sail":
            return 0.7 + 0.3 * t / 0.12 if t < 0.12 else 1.0 if t < 0.62 else max(0.25, 1 - 0.8 * (t - 0.62) / 0.38)
        if shape == "marlin":
            return 1.0 if t < 0.14 else max(0.28, 1 - (t - 0.14) * 2.6)
        return 0.75 + 0.25 * t / 0.1 if t < 0.1 else 1.0 if t < 0.8 else max(0.3, 1 - (t - 0.8) * 3.5)

    def paint(face, x, y, w, h):
        if face not in SIDES:
            return colour
        d = front_of(face, x, w)
        cut = h - max(1, round(h * frac((d + 0.5) / w)))
        if y < cut:
            return CLEAR
        if y == cut:
            return dark
        if spots and (d * 3 + y * 5) % 9 == 0 and y > cut + 1:
            return spots
        if rib and d % 3 == 1:
            return rib
        return colour
    return paint


# ---------------------------------------------------------------- an ordinary fish, in three parts
def finfish(c, L, H, W, head=0.3, blunt=False, jaw=False, lobed=False, sail=0.0, sail_shape="sail", bill=0,
            bill_w=0.8, tail=None, dorsal=0.5, eye_size=0.0, mouth=False, fin_t=None):
    """A fish of body length L, height H, width W (pixels): head, a deep middle and a narrower back part, a snout
    (or a blunt forehead), a bill or a jutting jaw, back fin or sail, belly fins, side fins, and a tail on its own
    bone. Patterns come from the colours (stripe, bars, spots, shine). -> (Model, sizes) - call finish(m) after
    adding anything else."""
    body, belly, fin_c = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    pat = dict(stripe=hexc(c["stripe"]) if c.get("stripe") else None, bars=hexc(c["bars"]) if c.get("bars") else None,
               spots=hexc(c["spots"]) if c.get("spots") else None, shine=bool(c.get("shine")), spots_low=lobed)
    tail = tail or c.get("tail", "fork")
    t = fin_t if fin_t is not None else (0 if W <= 3 else 0.8)
    m = Model()
    m.bone("body", None, (0, H / 2, 0))
    z0 = -L / 2
    hl = max(2, round(L * head))
    ml = max(2, round(L * 0.42))
    rl = max(2, L - hl - ml)
    zm, zr = z0 + hl, z0 + hl + ml
    # the deep middle and the narrower back part
    m.box("body", (-W / 2, 0, zm), (W, H, ml), hide(body, belly, off=hl, **pat))
    rh, rw = H * 0.64, W * 0.72
    m.box("body", (-rw / 2, (H - rh) / 2, zr), (rw, rh, rl + 0.5), hide(body, belly, off=hl + ml, **pat))
    # the head
    hh, hw = H * (0.97 if blunt else 0.82), W * (0.9 if blunt else 0.84)
    hy = H - hh if blunt else (H - hh) * 0.45
    eye_d, eye_row = max(1, round(hl * 0.32)), max(1, int(hh * 0.32))
    m.box("body", (-hw / 2, hy, z0), (hw, hh, hl),
          hide(body, belly, eye=None if eye_size else (eye_d, eye_row), gills=(hl - 1,) if hl > 3 else (),
               mouth=blunt or mouth, **pat))
    front = z0
    if not blunt:
        sl = max(1, round(L * 0.08))
        sw, sh = max(0.8, hw * 0.66), max(1, hh * 0.56)
        sy = hy + hh * 0.12
        m.box("body", (-sw / 2, sy, z0 - sl), (sw, sh, sl), hide(body, belly, split=0.5, mouth=True))
        front = z0 - sl
        if jaw:    # the barracuda's jutting lower jaw, with teeth
            def jaw_p(face, x, y, w, h):
                if face == "top" or (face in SIDES and y == 0):
                    return WHITE if (x + y) % 2 == 0 else shade(belly, -30)
                return belly
            m.box("body", (-sw * 0.42, sy - 0.4, front - 1.5), (sw * 0.84, max(0.8, sh * 0.42), sl + 2), jaw_p)
            front -= 1.5
        if bill:
            m.box("body", (-bill_w / 2, sy + sh * 0.45, front - bill), (bill_w, max(0.5, bill_w * 0.7), bill + 0.5),
                  flat(shade(body, -28)))
    if eye_size:
        e = eye_size
        m.box("body", (-hw / 2 - 0.3, hy + hh * 0.5, z0 + eye_d - e / 2), (hw + 0.6, e, e), eye_box(WHITE))
    # back fin (or the sail)
    if sail:
        zs, ze = z0 + hl * 0.55, zr + rl * (0.75 if sail_shape != "marlin" else 0.6)
        m.box("body", (0, H - 0.4, zs), (0, sail, ze - zs),
              sail_fin(fin_c, sail_shape, rib=shade(fin_c, -22), spots=pat["bars"] if sail_shape == "sail" else None))
    else:
        fh, fl = max(1.5, H * dorsal), max(2, round(L * 0.24))
        m.box("body", (-t / 2, H - 0.4, zm - 0.5), (t, fh, fl), fin(fin_c), rotation=(-25, 0, 0),
              pivot=(0, H - 0.4, zm - 0.5))
    if L >= 16:   # a little second back fin and its partner underneath
        m.box("body", (-t / 2, (H + rh) / 2 - 0.3, zr + rl * 0.45), (t, max(1, H * 0.2), 2), fin(fin_c))
    # belly fins
    ph = max(1, H * 0.3)
    lobe = flat(shade(body, -10)) if lobed else None
    if lobed:     # the coelacanth's fins sit on little fleshy 'legs'
        for x0 in (-1.2, 0.2):
            m.box("body", (x0, -1.2, zm + 1), (1, 1.6, 1.6), lobe)
        m.box("body", (-0.5, (H + rh) / 2 - 0.3, zr), (1, 1.6, 1.8), lobe)
        m.box("body", (-0.5, (H - rh) / 2 - 1.2, zr), (1, 1.6, 1.8), lobe)
        m.box("body", (-t / 2, (H + rh) / 2 + 1.0, zr + 0.4), (t, ph * 1.1, 2.5), fin(fin_c), rotation=(-30, 0, 0),
              pivot=(0, (H + rh) / 2 + 1.0, zr + 0.4))
        m.box("body", (-t / 2, (H - rh) / 2 - 1.1 - ph * 1.1, zr + 0.4), (t, ph * 1.1, 2.5), fin(fin_c),
              rotation=(30, 0, 0), pivot=(0, (H - rh) / 2 - 1.1, zr + 0.4))
    m.box("body", (-t / 2, -ph + 0.3 - (1.1 if lobed else 0), zm + 0.8), (t, ph, max(1.5, round(L * 0.12))),
          fin(fin_c), rotation=(25, 0, 0), pivot=(0, 0.3 - (1.1 if lobed else 0), zm + 0.8))
    if not lobed:
        ah = max(1, H * 0.24)
        m.box("body", (-t / 2, (H - rh) / 2 - ah + 0.3, zr + 0.3), (t, ah, max(1.5, round(L * 0.13))), fin(fin_c),
              rotation=(20, 0, 0), pivot=(0, (H - rh) / 2 + 0.3, zr + 0.3))
    # side fins
    fw, fl = max(1, round(W * 0.55 + (1 if lobed else 0))), max(1.5, round(L * 0.16))
    py, pt = H * 0.36, (0.8 if lobed else 0)
    m.box("body", (W / 2, py, zm - 0.5), (fw, pt, fl), fin(fin_c), rotation=(0, -25, 20), pivot=(W / 2, py, zm - 0.5))
    m.box("body", (-W / 2 - fw, py, zm - 0.5), (fw, pt, fl), fin(fin_c), rotation=(0, 25, -20),
          pivot=(-W / 2, py, zm - 0.5))
    # the tail
    m.bone("tail", "body", (0, H / 2, zr + rl))
    s_w, s_h, s_l = max(0.8, W * 0.42), max(1, H * 0.32), max(1.5, round(L * 0.11))
    zt = zr + rl
    m.box("tail", (-s_w / 2, H / 2 - s_h / 2, zt), (s_w, s_h, s_l), hide(body, belly, split=0.6))
    end = zt + s_l
    tt = t if t else 0
    if tail == "round":
        th, tl = H * 0.85, max(2, round(L * 0.2))
        m.box("tail", (-tt / 2, H / 2 - th / 2, end - 0.5), (tt, th, tl), round_fin(fin_c, pat["spots"] if lobed else None))
        if lobed:   # the coelacanth's little extra middle lobe
            m.box("tail", (-tt / 2, H / 2 - 0.8, end + tl - 0.8), (tt, 1.6, 2.5), round_fin(fin_c))
    else:
        lunate = tail == "lunate"
        lb, dp, ang = (H * 0.85, max(1.5, round(L * 0.09)), 52) if lunate else (max(2, H * 0.62), max(1.5, round(L * 0.12)), 38)
        m.box("tail", (-tt / 2, H / 2, end - 1), (tt, lb, dp), fin(fin_c), rotation=(-ang, 0, 0), pivot=(0, H / 2, end - 0.5))
        m.box("tail", (-tt / 2, H / 2 - lb, end - 1), (tt, lb, dp), fin(fin_c), rotation=(ang, 0, 0), pivot=(0, H / 2, end - 0.5))
    return m, dict(H=H, W=W, L=L, z0=z0, zm=zm, zr=zr, zt=zt, end=end, front=front, fin=fin_c, body=body, belly=belly)


def swim(m, speed, sway, extra=None):
    m.anims = wiggle(speed, sway, sway / 8, extra)
    return m


# ---------------------------------------------------------------- the kind-"fish" rows
def sardine(c):
    m, _ = finfish(c, L=9, H=3, W=2)
    return finish(swim(m, 950, 26))


def herring(c):
    m, _ = finfish(c, L=10, H=3.2, W=2.2)
    return finish(swim(m, 900, 25))


def mackerel(c):
    m, _ = finfish(c, L=12, H=3.6, W=2.6)
    return finish(swim(m, 850, 24))


def arctic_char(c):
    m, _ = finfish(c, L=13, H=4.4, W=3)
    return finish(swim(m, 700, 22))


def red_snapper(c):
    m, _ = finfish(c, L=13, H=5.8, W=3.2, dorsal=0.45, mouth=True)
    return finish(swim(m, 650, 20))


def barracuda(c):
    m, _ = finfish(c, L=20, H=3.6, W=3, head=0.3, jaw=True, dorsal=0.6)
    return finish(swim(m, 700, 16))


def mahi_mahi(c):
    m, _ = finfish(c, L=20, H=7, W=3.6, head=0.24, blunt=True, sail=3.2, sail_shape="long", tail="fork")
    return finish(swim(m, 620, 20))


def goliath_grouper(c):
    m, _ = finfish(c, L=28, H=12, W=10, head=0.34, eye_size=2.2, dorsal=0.3, mouth=True)
    return finish(swim(m, 260, 12))


def coelacanth(c):
    m, _ = finfish(c, L=24, H=8, W=6, head=0.28, lobed=True, eye_size=2.0, dorsal=0.55)
    return finish(swim(m, 300, 12))


def swordfish(c):
    m, _ = finfish(c, L=26, H=7, W=6, head=0.28, bill=12, bill_w=1.6, eye_size=2.0, dorsal=1.0)
    return finish(swim(m, 520, 16))


def golden_marlin(c):
    m, _ = finfish(c, L=28, H=8, W=6, head=0.27, bill=11, bill_w=1.0, eye_size=2.0, sail=7, sail_shape="marlin")
    return finish(swim(m, 500, 16))


def sailfish(c):
    m, _ = finfish(c, L=26, H=7, W=5, head=0.27, bill=10, bill_w=0.9, eye_size=1.8, sail=12, sail_shape="sail")
    return finish(swim(m, 520, 16))


def flyingfish_model(c, glow=True):
    """A flying fish with its big wing fins spread wide. glow: the wings' back edges glow like the sunrise (the
    Sunrise Flying Fish - a glow model); without it they are only pale (the ordinary Flying Fish)."""
    c2 = dict(c, tail="fork")
    m, s = finfish(c2, L=14, H=3.6, W=3, head=0.26)
    wing = s["fin"]
    glow = glowing(hexc(c["glow"])) if glow else shade(wing, 45)

    def wing_p(face, x, y, w, h):
        if face in ("top", "bottom"):          # (rows run front to back, columns out to the tip)
            if y == h - 1:
                return glow
            out = x if face == "top" else w - 1 - x
            if out % 3 == 2:
                return shade(wing, -45)
            return wing if face == "top" else shade(wing, 30)
        return shade(wing, -30)
    zw, yw = s["zm"] - 1, s["H"] * 0.72
    anims = {}
    for side, name in ((1, "wing_r"), (-1, "wing_l")):
        m.bone(name, "body", (side * s["W"] / 2, yw, zw))
        x0 = s["W"] / 2 if side > 0 else -s["W"] / 2 - 12
        m.box(name, (x0, yw, zw), (12, 0, 9), wing_p, rotation=(0, side * -16, side * -8), pivot=(side * s["W"] / 2, yw, zw))
        x1 = s["W"] / 2 - 0.5 if side > 0 else -s["W"] / 2 + 0.5 - 5
        m.box("body", (x1, 0.4, s["zr"]), (5, 0, 4), wing_p, rotation=(0, side * -20, side * 12),
              pivot=(side * (s["W"] / 2 - 0.5), 0.4, s["zr"]))
        anims[name] = {"rotation": [0, 0, f"{side} * ({wave(400, 6)})"]}
    return finish(swim(m, 800, 14, anims))


def sunrise_flyingfish(c):
    return flyingfish_model(c)


# ---------------------------------------------------------------- reef fish
def angelfish(c):
    """Tall and flat as a coin, with blue bars, a tall back fin and belly fin both sweeping back."""
    yellow, bars, fin_c = hexc(c["body"]), hexc(c["bars"]), hexc(c["fin"])

    def side(face, x, y, w, h):
        d = front_of(face, x, w)
        if d is None:
            return yellow
        if d in (1, 5):
            return bars
        return yellow

    m = Model()
    m.bone("body", None, (0, 8, 0))
    m.box("body", (-1, 4, -4), (2, 8, 8), side)
    m.box("body", (-0.9, 5.5, -6), (1.8, 5, 2), hide(yellow, yellow, eye=(1, 1)))
    m.box("body", (-0.6, 6.8, -6.8), (1.2, 1.4, 0.8), flat(shade(yellow, -20)))
    m.box("body", (-0.4, 11.4, -3), (0.8, 7, 4.5), fin(fin_c, bars, 1), rotation=(-38, 0, 0), pivot=(0, 11.4, -3))
    m.box("body", (-0.4, 4.6 - 7, -3), (0.8, 7, 4.5), fin(fin_c), rotation=(38, 0, 0), pivot=(0, 4.6, -3))
    m.box("body", (0, 1.2, -3.5), (0, 3.5, 0.8), fin(fin_c), rotation=(25, 0, 0), pivot=(0, 4.5, -3.5))
    m.box("body", (1, 7, -3), (1.5, 0, 2), fin(fin_c), rotation=(0, -25, 20), pivot=(1, 7, -3))
    m.box("body", (-2.5, 7, -3), (1.5, 0, 2), fin(fin_c), rotation=(0, 25, -20), pivot=(-1, 7, -3))
    m.bone("tail", "body", (0, 8, 4))
    m.box("tail", (-0.6, 6.5, 4), (1.2, 3, 1.2), flat(yellow))
    m.box("tail", (0, 5, 5), (0, 6, 3), fin(fin_c))
    m.anims = wiggle(700, 20, 3)
    return finish(m)


def blue_tang(c):
    """An oval blue fish with the black 'painter's palette' mark on its side and a yellow tail."""
    blue, mark, yellow = hexc(c["body"]), hexc(c["mark"]), hexc(c["tail"])

    def side(face, x, y, w, h):
        if face == "bottom":
            return shade(blue, 25)
        d = front_of(face, x, w)
        if d is None:
            return blue
        if (y == 1 and 0 <= d <= 7) or (d in (7, 8) and 1 <= y <= 4) or (y == 4 and 3 <= d <= 8) or (d == 3 and y == 3):
            return mark
        return blue

    m = Model()
    m.bone("body", None, (0, 4.5, 0))
    m.box("body", (-1.2, 1, -4.5), (2.4, 7, 9), side)
    m.box("body", (-1, 2, -6.5), (2, 5, 2), hide(blue, blue, eye=(1, 1)))
    m.box("body", (-0.6, 3.4, -7.2), (1.2, 1.4, 0.7), flat(shade(blue, -25)))
    m.box("body", (-0.3, 7.6, -4), (0.6, 1.6, 8.5), edge_fin(blue, mark, "top"))
    m.box("body", (-0.3, -0.2, -2.5), (0.6, 1.6, 6.5), edge_fin(blue, mark, "bottom"))
    m.box("body", (1.2, 3.6, -3.5), (1.6, 0, 2.2), fin(yellow), rotation=(0, -25, 20), pivot=(1.2, 3.6, -3.5))
    m.box("body", (-2.8, 3.6, -3.5), (1.6, 0, 2.2), fin(yellow), rotation=(0, 25, -20), pivot=(-1.2, 3.6, -3.5))
    m.bone("tail", "body", (0, 4.5, 4.5))
    m.box("tail", (-0.7, 3.3, 4.4), (1.4, 2.4, 1.4), flat(yellow))
    m.box("tail", (0, 1.8, 5.8), (0, 5.4, 2.6), edge_fin(yellow, mark, "top"))
    m.anims = wiggle(800, 22, 4)
    return finish(m)


def lionfish(c):
    """Red and cream stripes, a crown of long striped spines on its back and big fan fins spreading below."""
    red, cream, fin_c = hexc(c["body"]), hexc(c["stripe"]), hexc(c["fin"])

    def stripes(face, x, y, w, h):
        d = front_of(face, x, w)
        if d is None:
            return cream if (y if face == "top" else x) % 2 == 0 else red
        return cream if d % 2 == 1 else red

    def head_p(face, x, y, w, h):
        d = front_of(face, x, w)
        if d == 1 and y == 1:
            return INK
        if face == "front" and y == h - 2:
            return shade(red, -60)
        return stripes(face, x, y, w, h)

    banded = lambda face, x, y, w, h: cream if y % 2 == 0 else red

    def fan(face, x, y, w, h):   # (flat in y: the picture is on top / bottom; columns run out from the body)
        out = x if face == "top" else w - 1 - x
        if face in ("top", "bottom"):
            if out >= w - 2 and (y % 2 == 1 or out == w - 1 and y % 3 != 0):
                return CLEAR       # ragged, spiky far edge
            return cream if y % 2 == 0 else fin_c
        return fin_c

    m = Model()
    m.bone("body", None, (0, 7, 0))
    m.box("body", (-1.5, 4.5, -4), (3, 5.5, 8.5), stripes)
    m.box("body", (-1.3, 5, -7), (2.6, 4.6, 3), head_p)
    for i in range(7):
        z = -4.2 + i * 1.3
        h = 7 - abs(i - 2) * 0.9
        m.box("body", (-0.25, 9.6, z), (0.5, h, 0.5), banded, rotation=(-28, 0, 0), pivot=(0, 9.8, z))
    anims = {}
    for side, name in ((1, "fan_r"), (-1, "fan_l")):
        m.bone(name, "body", (side * 1.5, 6, -2.5))
        x0 = 1.5 if side > 0 else -1.5 - 7
        m.box(name, (x0, 6, -2.5), (7, 0, 6), fan, rotation=(0, side * -25, side * 55), pivot=(side * 1.5, 6, -2.5))
        anims[name] = {"rotation": [0, f"{side} * ({wave(160, 8)})", f"{side} * ({wave(160, 6, 40)})"]}
        m.box("body", (side * 0.6 - 0.15, 1.2, -3), (0.3, 3.5, 0.3), banded, rotation=(25, 0, 0), pivot=(0, 4.7, -3))
    m.box("body", (-0.25, 2.6, 2), (0.5, 2.2, 2.5), fin(fin_c), rotation=(20, 0, 0), pivot=(0, 4.8, 2))
    m.bone("tail", "body", (0, 7, 4.5))
    m.box("tail", (-0.7, 6, 4.4), (1.4, 2.4, 1.2), stripes)
    m.box("tail", (0, 4.6, 5.6), (0, 5, 3), lambda face, x, y, w, h: cream if (x + y) % 3 == 0 else fin_c)
    m.anims = wiggle(380, 12, 2, anims)
    return finish(m)


# ---------------------------------------------------------------- flat fish and rays
def flounder(c):
    """A flatfish lying on its side: a flat speckled oval with a frilly fin all round, both eyes on top."""
    body, dark, edge, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c["edge"]), hexc(c["eye"])

    def back(face, x, y, w, h):
        if face == "top":
            return dark if (x * 3 + y * 5) % 9 == 0 or (x * 5 + y * 2) % 13 == 0 else body
        if face == "bottom":
            return WHITE
        return shade(body, -15)

    def frill(face, x, y, w, h):
        if face in ("top", "bottom"):
            return shade(edge, -25) if (x + y) % 2 == 0 else edge
        return edge

    m = Model()
    m.bone("body", None, (0, 1, 0))
    m.box("body", (-6.5, 0.7, -8.5), (13, 0.6, 17), oval_plate(edge, shade(edge, -35)))
    m.box("body", (-4, 0.2, -5), (8, 1.8, 10), back)
    m.box("body", (-2.8, 0.3, -7), (5.6, 1.6, 14), back)
    m.box("body", (-1.2, 0.5, -7.6), (2.4, 0.8, 0.6), flat(shade(body, -40)))
    m.box("body", (-2.0, 1.9, -5.6), (1.3, 1, 1.3), eye_box(edge, eye))
    m.box("body", (0.4, 1.9, -4.6), (1.3, 1, 1.3), eye_box(edge, eye))
    m.bone("tail", "body", (0, 1, 7))
    m.box("tail", (-1.5, 0.5, 6.8), (3, 1, 1.6), back)
    m.box("tail", (-3, 0.75, 8.2), (6, 0.5, 4), frill)
    m.anims = {"swim": {"tail": {"rotation": [wave(300, 14), 0, 0]},
                        "body": {"rotation": [wave(300, 3, -60), 0, 0], "position": [0, wave(150, 0.3), 0]}}}
    return finish(m)


def stingray(c):
    """A flat diamond from above, wings that ripple, eyes on top and a long thin tail with a spine."""
    body, spots, belly = hexc(c["body"]), hexc(c["spots"]), hexc(c["belly"])

    def top_p(face, x, y, w, h):
        if face == "top":
            return spots if (x * 3 + y * 5) % 8 == 0 else body
        if face == "bottom":
            return belly
        return shade(body, -18)

    m = Model()
    m.bone("body", None, (0, 1.2, 0))
    m.box("body", (-5, 0, -7), (10, 2.4, 14), top_p)
    m.box("body", (-3, 0.3, -9.5), (6, 1.8, 2.5), top_p)
    m.box("body", (-1.5, 0.5, -10.7), (3, 1.2, 1.2), top_p)
    for x in (-2.6, 1.4):
        m.box("body", (x, 2.2, -5.5), (1.2, 0.9, 1.4), eye_box(shade(body, -25)))
    anims = {}
    for side, name in ((1, "wing_r"), (-1, "wing_l")):
        m.bone(name, "body", (side * 5, 1.2, 0))
        m.box(name, (5 if side > 0 else -9, 0.5, -5.5), (4, 1.4, 11), top_p)
        m.box(name, (9 if side > 0 else -12, 0.8, -2.5), (3, 0.9, 6), top_p)
        m.box(name, (12 if side > 0 else -13.5, 1.0, -0.5), (1.5, 0.6, 2.5), top_p)
        anims[name] = {"rotation": [0, 0, f"{side} * ({wave(260, 12)})"]}
    m.bone("tail", "body", (0, 1.2, 7))
    m.box("tail", (-0.4, 0.8, 7), (0.8, 0.8, 16), flat(shade(body, -30)))
    m.box("tail", (-0.2, 1.6, 9), (0.4, 0.4, 3), flat(belly))
    anims["tail"] = {"rotation": [0, wave(150, 8), 0]}
    anims["body"] = {"position": [0, wave(130, 0.4), 0]}
    m.anims = {"swim": anims}
    return finish(m)


def manta(c):
    """A manta ray: wide pointed wings that flap slowly, two horn fins in front of the wide mouth, pale shoulder
    patches and a white belly. With "stars" in the colours (the Nebula Ray) its back is covered in glowing stars."""
    top, patch, dark = hexc(c["body"]), hexc(c["patch"]), hexc(c["dark"])
    star = glowing(hexc(c["stars"])) if c.get("stars") else None

    def starry(x, y, col):
        if star and (x * 7 + y * 3) % 13 == 0:
            return star
        return col

    def back(face, x, y, w, h):
        if face == "top":
            if 2 <= y <= 4 and (1 <= x <= 3 or w - 4 <= x <= w - 2):
                return patch                  # the shoulder patches
            return starry(x, y, shade(top, -10) if (x + y) % 6 == 0 else top)
        if face == "bottom":
            return dark if (x * 5 + y * 3) % 13 == 0 else patch
        if face == "front":
            return INK if y == h // 2 else top
        return top

    def wing(face, x, y, w, h):
        if face == "top":
            return starry(x + 3 * y, y, top)
        if face == "bottom":
            return patch if (x + y) % 9 else dark
        return dark

    m = Model()
    m.bone("body", None, (0, 2, 0))
    m.box("body", (-6, 0, -8), (12, 4, 16), back)
    m.box("body", (-5, 0.5, -11), (10, 3, 3), back)
    m.box("body", (-0.3, 3.8, 4), (0.6, 1.6, 2.5), flat(dark))
    for side in (1, -1):
        m.box("body", (3.4 if side > 0 else -5.0, 0.4, -16), (1.6, 2.8, 5), flat(dark), rotation=(0, side * 12, 0),
              pivot=(side * 4.2, 1.8, -11))
    anims = {}
    for side, name in ((1, "wing_r"), (-1, "wing_l")):
        m.bone(name, "body", (side * 6, 2, -1))
        for x0, w, y0, hgt, z0, l in ((6, 7, 1.2, 1.6, -8, 15), (13, 6, 1.4, 1.2, -5, 11), (19, 4, 1.6, 0.8, -1.5, 5.5)):
            m.box(name, (x0 if side > 0 else -x0 - w, y0, z0), (w, hgt, l), wing)
        anims[name] = {"rotation": [0, 0, f"{side} * ({wave(150, 18)})"]}
    m.bone("tail", "body", (0, 2, 8))
    m.box("tail", (-0.4, 1.6, 8), (0.8, 0.8, 11), flat(dark))
    anims["tail"] = {"rotation": [0, wave(120, 6), 0]}
    anims["body"] = {"position": [0, wave(150, 0.8, 90), 0]}
    m.anims = {"swim": anims}
    return finish(m)


# ---------------------------------------------------------------- big ones
def hammerhead(c):
    """A grey shark with the wide, flat hammer head (an eye at each end) and a very tall back fin."""
    body, belly, dark = hexc(c["body"]), hexc(c["belly"]), hexc(c["dark"])
    L, W, H = 32, 8, 8
    m = Model()
    m.bone("body", None, (0, H / 2, 0))
    z0 = -L / 2
    m.box("body", (-W / 2, 0, z0), (W, H, L), skin(body, belly, split=0.58, gills=(1, 3, 5)))
    m.box("body", (-(W - 2) / 2, 1.2, z0 - 5), (W - 2, H - 2.6, 5), skin(body, belly, split=0.55))

    def hammer(face, x, y, w, h):
        if face in SIDES:
            if y == h // 2 and x == w // 2:
                return INK
            if y == h // 2 - 1 and x == w // 2:
                return WHITE
            return body if y < h * 0.6 else belly
        if face == "top":
            return shade(body, -10) if y == 0 else body
        if face == "bottom":
            return INK if y == 1 and w * 0.3 < x < w * 0.7 else belly
        return body if y < h * 0.6 else belly
    m.box("body", (-12, 3.2, z0 - 9), (24, 2.8, 5), hammer)
    m.box("body", (-0.6, H - 0.5, z0 + L * 0.3), (1.2, H * 1.4, 6), fin(dark), rotation=(-25, 0, 0),
          pivot=(0, H - 0.5, z0 + L * 0.3))
    m.box("body", (-0.5, H - 0.5, z0 + L * 0.78), (1, 2.5, 2), fin(dark))
    m.box("body", (-0.5, -2, z0 + L * 0.72), (1, 2.5, 2), fin(dark))
    pw, pl = 7, 5
    m.box("body", (W / 2 - 0.5, H * 0.25, z0 + L * 0.14), (pw, 1, pl), fin(dark), rotation=(0, -30, 25),
          pivot=(W / 2 - 0.5, H * 0.25, z0 + L * 0.14))
    m.box("body", (-W / 2 + 0.5 - pw, H * 0.25, z0 + L * 0.14), (pw, 1, pl), fin(dark), rotation=(0, 30, -25),
          pivot=(-W / 2 + 0.5, H * 0.25, z0 + L * 0.14))
    m.bone("tail", "body", (0, H / 2, L / 2))
    tW, tH, tL = 4, 4, 9
    m.box("tail", (-tW / 2, H * 0.35, L / 2), (tW, tH, tL), skin(body, belly, split=0.6))
    end = L / 2 + tL
    m.box("tail", (-0.5, H * 0.55, end - 2), (1, 11, 3), fin(dark), rotation=(-50, 0, 0), pivot=(0, H * 0.55, end - 1))
    m.box("tail", (-0.5, H * 0.55 - 5, end - 2), (1, 5, 3), fin(dark), rotation=(40, 0, 0), pivot=(0, H * 0.55, end - 1))
    m.anims = wiggle(300, 15, 2.5)
    return finish(m)


def ocean_sunfish(c):
    """A huge, round, flat fish: very tall fins on top and underneath that flap side to side, a frilly back edge
    instead of a tail."""
    body, belly, fin_c = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])

    def sk(face, x, y, w, h):
        if face == "top":
            return body
        if face == "bottom":
            return belly
        v = (y + 0.5) / h
        col = body if v < 0.6 else belly
        return shade(col, -10) if (x * 3 + y * 7) % 11 == 0 else col

    def frill(face, x, y, w, h):
        if face in SIDES and front_of(face, x, w) == w - 1 and y % 3 == 0:
            return CLEAR
        return fin_c if (y // 2) % 2 else shade(fin_c, 15)

    W = 5
    m = Model()
    m.bone("body", None, (0, 20, 0))
    m.box("body", (-W / 2, 13, -8), (W, 14, 16), sk)
    m.box("body", (-W / 2 + 0.2, 11, -4), (W - 0.4, 18, 9), sk)
    m.box("body", (-W / 2 + 0.5, 15, -10), (W - 1, 10, 2), sk)
    m.box("body", (-0.8, 17.2, -10.8), (1.6, 1.6, 0.8), flat(shade(belly, -60)))
    m.box("body", (-W / 2 - 0.3, 21.5, -8), (W + 0.6, 2.2, 2.2), eye_box(WHITE))
    m.box("body", (W / 2, 18, -3), (3, 0, 3), fin(fin_c), rotation=(0, -25, 20), pivot=(W / 2, 18, -3))
    m.box("body", (-W / 2 - 3, 18, -3), (3, 0, 3), fin(fin_c), rotation=(0, 25, -20), pivot=(-W / 2, 18, -3))
    m.bone("fin_top", "body", (0, 28.5, 3))
    m.box("fin_top", (-0.6, 28, 0), (1.2, 13, 7), lobe_fin(fin_c, "bottom"), rotation=(-12, 0, 0), pivot=(0, 28, 0))
    m.bone("fin_bottom", "body", (0, 11.5, 3))
    m.box("fin_bottom", (-0.6, -1, 0), (1.2, 13, 7), lobe_fin(fin_c, "top"), rotation=(12, 0, 0), pivot=(0, 12, 0))
    m.bone("tail", "body", (0, 20, 8))
    m.box("tail", (-1, 12, 8), (2, 16, 3.5), frill)
    m.anims = {"swim": {"fin_top": {"rotation": [0, 0, wave(200, 20)]},
                        "fin_bottom": {"rotation": [0, 0, wave(200, 20)]},
                        "tail": {"rotation": [0, wave(200, 6, 90), 0]},
                        "body": {"rotation": [0, wave(200, 2, 180), 0]}}}
    return finish(m)


def moonfish(c):
    """The moonfish (opah): a round silver disc with glowing moon-white spots and bright red fins."""
    body, spots, fin_c, glow = hexc(c["body"]), hexc(c["spots"]), hexc(c["fin"]), hexc(c["glow"])

    def sk(face, x, y, w, h):
        if face == "bottom":
            return shade(body, 18)
        if face == "top":
            return glowing(glow) if (x * 3 + y * 5) % 11 == 0 else shade(body, -22)
        d = front_of(face, x, w) if face in SIDES else x
        v = (y + 0.5) / h
        if (d * 5 + y * 7) % 9 == 0:
            return glowing(glow)
        if (d * 3 + y * 4) % 13 == 0:
            return spots
        return shade(body, -22) if v < 0.3 else body if v < 0.7 else shade(body, 18)

    m = Model()
    m.bone("body", None, (0, 9, 0))
    m.box("body", (-1.75, 2, -7), (3.5, 13, 14), sk)
    m.box("body", (-1.6, 0.5, -4), (3.2, 16, 9), sk)
    m.box("body", (-1.5, 4.5, -9), (3, 8.5, 2), sk)
    m.box("body", (-0.8, 6, -9.8), (1.6, 1.4, 0.8), flat(fin_c))
    m.box("body", (-1.95, 9.5, -7.8), (3.9, 2.2, 2.2), eye_box(shade(fin_c, 40)))
    m.box("body", (-0.4, 15.5, -4.5), (0.8, 9, 4), fin(fin_c), rotation=(-40, 0, 0), pivot=(0, 15.5, -4.5))
    m.box("body", (-0.3, 14.2, 1), (0.6, 2, 6), fin(fin_c))
    m.box("body", (-0.3, 1.2 - 2, 1), (0.6, 2, 5), fin(fin_c))
    m.box("body", (-0.3, 1.5 - 5, -3), (0.6, 5, 2), fin(fin_c), rotation=(30, 0, 0), pivot=(0, 1.5, -3))
    m.box("body", (1.75, 8, -3.5), (6, 0.6, 2), fin(fin_c), rotation=(0, -30, 10), pivot=(1.75, 8.3, -3.5))
    m.box("body", (-7.75, 8, -3.5), (6, 0.6, 2), fin(fin_c), rotation=(0, 30, -10), pivot=(-1.75, 8.3, -3.5))
    m.bone("tail", "body", (0, 8.5, 6.5))
    m.box("tail", (-1, 7, 6.5), (2, 3, 2.5), sk)
    m.box("tail", (-0.4, 8.5, 8), (0.8, 6, 2), fin(fin_c), rotation=(-45, 0, 0), pivot=(0, 8.5, 8.5))
    m.box("tail", (-0.4, 8.5 - 6, 8), (0.8, 6, 2), fin(fin_c), rotation=(45, 0, 0), pivot=(0, 8.5, 8.5))
    m.anims = wiggle(380, 14, 2)
    return finish(m)


# ---------------------------------------------------------------- long ones (several bones that wave)
def eel_model(c, n, seg, W, H, head, moray=False, speed=240, amp=14):
    body, belly, fin_c = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    spots = hexc(c["spots"]) if c.get("spots") else None
    m = Model()
    total = head + n * seg
    z = -total / 2
    m.bone("body", None, (0, H / 2, z + head))
    anims = {"body": {"rotation": [0, wave(speed, amp * 0.4, 60), 0]}}
    if moray:
        m.box("body", (-W * 0.48, H * 0.3, z), (W * 0.96, H * 0.72, head),
              hide(body, belly, split=0.7, spots=spots, eye=(2, 1), mouth=True))
        m.bone("jaw", "body", (0, H * 0.32, z + head * 0.9))
        m.box("jaw", (-W * 0.42, 0, z + 0.3), (W * 0.84, H * 0.32, head * 0.6), hide(belly, belly))

        def teeth(face, x, y, w, h):
            return WHITE if (x + y) % 2 == 0 else shade(belly, -50)
        m.box("body", (-W * 0.38, H * 0.18, z + 0.4), (W * 0.76, 0.3, head * 0.5), teeth)
        anims["jaw"] = {"rotation": [wave(90, 9, 0, 9), 0, 0]}
    else:
        m.box("body", (-W * 0.45, 0.1, z), (W * 0.9, H * 0.9, head), hide(body, belly, eye=(1, 1), mouth=True))
    zc = z + head
    prev = "body"
    for i in range(n):
        name = f"seg{i}"
        m.bone(name, prev, (0, H / 2, zc))
        f = 1 - 0.5 * (i / max(1, n - 1)) ** 1.4
        w, h = W * f, H * f
        m.box(name, (-w / 2, (H - h) / 2, zc), (w, h, seg + 0.4), hide(body, belly, split=0.6, off=i * seg, spots=spots))
        m.box(name, (0, (H + h) / 2 - 0.2, zc), (0, max(0.8, H * 0.28), seg + 0.4), fin(fin_c))
        if i >= n // 2:
            m.box(name, (0, (H - h) / 2 - max(0.8, H * 0.25) + 0.2, zc), (0, max(0.8, H * 0.25), seg + 0.4), fin(fin_c))
        anims[name] = {"rotation": [0, wave(speed, amp, -(i + 1) * 55), 0]}
        prev, zc = name, zc + seg
    m.box(prev, (0, H / 2 - h * 0.9, zc), (0, h * 1.8, 2.5), fin(fin_c))
    m.anims = {"swim": anims}
    return finish(m)


def eel(c):
    return eel_model(c, n=6, seg=4.2, W=2.2, H=2.6, head=3.5, speed=260, amp=16)


def moray_eel(c):
    return eel_model(c, n=6, seg=5, W=3.2, H=4, head=5.5, moray=True, speed=200, amp=13)


def serpent_model(c, n, seg, W, H, head, taper=0.6, horns=False, glow_eye=False, flippers=False, speed=110, amp=9):
    """A long sea snake: a big head with a jaw that opens, a body in n bones that wave like a snake, and either a
    red crest and fin ridge (the sea serpent) or horns, back spikes, flippers and a tail fin (the Leviathan)."""
    body, belly, fin_c, eye_c = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"]), hexc(c["eye"])
    eye_px = glowing(eye_c) if glow_eye else eye_c

    def sk(off=0):
        def paint(face, x, y, w, h):
            if face == "bottom":
                return shade(belly, -18) if (y + off) % 3 == 0 else belly
            if face == "top":
                return shade(body, -14) if (x + y + off) % 4 == 0 else body
            v = (y + 0.5) / h
            if v >= 0.62:
                d = front_of(face, x, w) if face in SIDES else x
                return shade(belly, -18) if (d + off) % 3 == 0 else belly
            return shade(body, -14) if (x * 3 + y * 5 + off) % 9 == 0 else body
        return paint

    def eye_p(face, x, y, w, h):
        if face in SIDES and x == w // 2 and (h < 3 or 0 < y < h - 1):
            return INK                         # a slit pupil
        return eye_px if face in SIDES else shade(body, -30)

    def teeth(face, x, y, w, h):
        return WHITE if (x + y) % 2 == 0 else shade(belly, -60)

    def crest(face, x, y, w, h):   # a spiky red ridge (see-through notches between the spikes)
        if face in SIDES:
            d = front_of(face, x, w)
            if y < h - 2 and d % 3 != 0 and y < (d % 3) * h / 3:
                return CLEAR
            return shade(fin_c, -30) if y == h - 1 else fin_c
        return fin_c

    m = Model()
    total = head + n * seg
    zs = -total / 2
    m.bone("body", None, (0, H / 2, zs + head))
    anims = {"body": {"rotation": [0, wave(speed, amp * 0.5, 60), 0]}}
    hw = W * 1.2
    # the head (bigger than the neck): skull, upper jaw with teeth, lower jaw on its own bone, big eyes
    m.box("body", (-hw / 2, H * 0.1, zs + head * 0.38), (hw, H * 1.05, head * 0.62), sk())
    m.box("body", (-W * 0.45, H * 0.36, zs), (W * 0.9, H * 0.55, head * 0.42), sk())
    m.box("body", (-W * 0.25, H * 0.7, zs - 0.4), (W * 0.5, H * 0.14, 0.6), flat(shade(body, -40)))   # nostrils
    m.box("body", (-W * 0.4, H * 0.3, zs + 0.4), (W * 0.8, max(0.6, H * 0.08), head * 0.4), teeth)
    m.bone("jaw", "body", (0, H * 0.34, zs + head * 0.66))
    m.box("jaw", (-W * 0.4, H * 0.06, zs + 0.6), (W * 0.8, H * 0.28, head * 0.66), sk(1))
    anims["jaw"] = {"rotation": [wave(70, 7, 0, 7), 0, 0]}
    e = max(1.6, H * 0.26)
    m.box("body", (-hw / 2 - 0.3, H * 0.66, zs + head * 0.42), (hw + 0.6, e, e * 1.2), eye_p)
    if horns:
        for side in (1, -1):
            x0 = side * W * 0.3 - W * 0.07
            m.box("body", (x0, H * 1.05, zs + head * 0.5), (W * 0.14, W * 0.14, head * 0.75), fin(fin_c),
                  rotation=(28, side * -12, 0), pivot=(side * W * 0.3, H * 1.1, zs + head * 0.5))
    else:
        m.box("body", (0, H * 1.1, zs + head * 0.45), (0, H * 0.9, head * 0.6), crest, rotation=(-25, 0, 0),
              pivot=(0, H * 1.1, zs + head * 0.45))
        for side in (1, -1):     # little fins behind the head, like gills
            m.box("body", (side * hw / 2, H * 0.35, zs + head * 0.85), (0, H * 0.55, head * 0.3),
                  fin(fin_c), rotation=(0, side * 30, 0), pivot=(side * hw / 2, H * 0.35, zs + head * 0.85))
    # the body
    zc, prev, h = zs + head, "body", H
    for i in range(n):
        name = f"seg{i}"
        m.bone(name, prev, (0, H / 2, zc))
        f = 1 - taper * (i / max(1, n - 1)) ** 1.2
        w, h = W * f, H * f
        m.box(name, (-w / 2, (H - h) / 2, zc), (w, h, seg + 0.5), sk(i * 2))
        if horns:
            sp = max(1.5, h * 0.55)
            m.box(name, (-0.5, (H + h) / 2 - 0.5, zc + seg * 0.2), (1, sp, max(2, seg * 0.45)), fin(fin_c),
                  rotation=(-30, 0, 0), pivot=(0, (H + h) / 2 - 0.5, zc + seg * 0.2))
        else:
            m.box(name, (0, (H + h) / 2 - 0.3, zc), (0, max(1.5, H * 0.4), seg + 0.5), crest)
        if flippers and i in (0, n // 2):
            size = (W * 0.75, 1, seg * 0.6) if i == 0 else (W * 0.5, 1, seg * 0.45)
            for side in (1, -1):
                fname = f"flip{i}_{'r' if side > 0 else 'l'}"
                px = side * w / 2
                m.bone(fname, name, (px, H * 0.35, zc + 1))
                m.box(fname, (px if side > 0 else px - size[0], H * 0.35, zc + 1), size, fin(fin_c),
                      rotation=(0, side * -30, side * 22), pivot=(px, H * 0.35, zc + 1))
                anims[fname] = {"rotation": [0, 0, f"{side} * ({wave(speed * 1.5, 14, i * 40)})"]}
        anims[name] = {"rotation": [wave(speed, amp * 0.2, -(i + 1) * 45), wave(speed, amp, -(i + 1) * 50), 0]}
        prev, zc = name, zc + seg
    # the tail end
    if horns:
        lb = H * 0.9
        m.box(prev, (-0.6, H / 2, zc - 1.5), (1.2, lb, seg * 0.45), fin(fin_c), rotation=(-50, 0, 0), pivot=(0, H / 2, zc - 1))
        m.box(prev, (-0.6, H / 2 - lb, zc - 1.5), (1.2, lb, seg * 0.45), fin(fin_c), rotation=(50, 0, 0), pivot=(0, H / 2, zc - 1))
    else:
        m.box(prev, (0, H / 2 - h * 1.2, zc - 0.5), (0, h * 2.4, 3.5), fin(fin_c))
    m.anims = {"swim": anims}
    return finish(m)


def sea_serpent(c):
    return serpent_model(c, n=8, seg=9.5, W=7, H=7, head=13, taper=0.55, speed=120, amp=9)


def leviathan(c):
    return serpent_model(c, n=6, seg=15, W=19, H=17, head=28, taper=0.62, horns=True, glow_eye=True, flippers=True,
                         speed=70, amp=6)


# ---------------------------------------------------------------- seahorse and sea dragon (upright)
def seahorse_model(c, leaves=False):
    body, dark = hexc(c["body"]), hexc(c["dark"])
    eye = hexc(c["eye"]) if c.get("eye") else INK
    leaf = hexc(c["leaf"]) if c.get("leaf") else None

    def ridged(face, x, y, w, h):
        if face in ("top", "bottom"):
            return dark if (x + y) % 3 == 0 else body
        return dark if y % 2 == 1 and (x % 2 == 0 or leaves) else body

    def head_p(face, x, y, w, h):
        d = front_of(face, x, w)
        if d == 1 and y == 1:
            return eye
        return shade(body, 15) if face == "front" else body

    def leaf_p(face, x, y, w, h):
        if face in SIDES and front_of(face, x, w) == w - 1 and (y == 0 or y == h - 1):
            return CLEAR
        if face in ("top", "bottom") and x in (0, w - 1) and y in (0, h - 1):
            return CLEAR
        return shade(leaf, -30) if (x + y) % 4 == 0 else leaf

    m = Model()
    m.bone("body", None, (0, 6, 0))
    m.box("body", (-0.6, 1.4, 0.8), (1.2, 2.8, 1.3), ridged)
    m.box("body", (-0.55, 0.2, -0.8), (1.1, 1.2, 2.6), ridged)
    m.box("body", (-0.5, 1.2, -1.6), (1, 1.2, 1), ridged)
    m.box("body", (-0.45, 2.2, -1.1), (0.9, 0.8, 0.9), ridged)
    m.box("body", (-1.2, 4, -1), (2.4, 4, 3), ridged)
    m.box("body", (-1, 4.4, -2), (2, 3, 1), flat(shade(body, 22)))
    m.box("body", (-1, 7.6, -0.3), (2, 2, 2.2), ridged)
    m.box("body", (-1.1, 9.2, -1.3), (2.2, 2.2, 2.6), head_p)
    snout = 3.2 if leaves else 2.4
    m.box("body", (-0.5, 9.5, -1.3 - snout), (1, 1, snout), flat(shade(body, -10)))
    m.box("body", (-0.5, 11.4, -0.4), (1, 0.9, 1.4), ridged)
    m.bone("fin", "body", (0, 6, 2))
    m.box("fin", (0, 5, 2), (0, 2, 1.3), fin(shade(body, 35)))
    anims = {"fin": {"rotation": [0, wave(900, 35), 0]},
             "body": {"position": [0, wave(110, 0.6), 0], "rotation": [wave(80, 4), 0, 0]}}
    if leaves:
        # leafy flaps on head, neck, back, belly and tail, each on its own little bone so they sway
        spots = [((0, 11.8, 0.4), (-25, 0, 0), 2.6), ((0, 9.2, 1.8), (-60, 0, 0), 2.4), ((0, 7.6, 2.0), (-80, 0, 0), 3.0),
                 ((1.2, 6.2, 1.2), (0, -40, 70), 3.2), ((-1.2, 6.2, 1.2), (0, 40, -70), 3.2),
                 ((0, 4.6, -2.0), (70, 0, 0), 2.6), ((0.6, 2.8, 2.0), (-100, 0, -20), 2.2), ((0, 1.0, 1.6), (-130, 0, 0), 2.0)]
        for i, (p, rot, size) in enumerate(spots):
            name = f"leaf{i}"
            m.bone(name, "body", p)
            m.box(name, (p[0], p[1], p[2]), (0, size, size * 0.8), leaf_p, rotation=rot, pivot=p)
            anims[name] = {"rotation": [wave(140 + 13 * i, 10, i * 50), 0, wave(120 + 9 * i, 8, i * 70)]}
    m.anims = {"swim": anims}
    return finish(m, 1.3 if leaves else 1.0)


def seahorse(c):
    return seahorse_model(c)


def golden_sea_dragon(c):
    return seahorse_model(c, leaves=True)


# ---------------------------------------------------------------- tiny ones
def baby_fish(c):
    """Three tiny, pale, see-through-looking baby fish with big dark eyes and a yolk sac, swimming together."""
    body, dark, yolk = hexc(c["body"]), hexc(c["dark"]), hexc(c["yolk"])

    def fry(face, x, y, w, h):
        if face == "top":
            return dark
        if face in SIDES:
            if y == 0:
                return dark
            if y == h // 2 and x % 2 == 0:
                return shade(dark, 10)       # the backbone, showing through
        return body

    m = Model()
    m.bone("body", None, (0, 3, 0))
    anims = {}
    for i, (x, y, z) in enumerate(((-2.4, 3.6, -1.8), (2.4, 1.6, 0.2), (-0.2, 0.6, 2.8))):
        name = f"fry{i}"
        m.bone(name, "body", (x, y + 0.7, z))
        m.box(name, (x - 0.5, y, z - 1.6), (1, 1.4, 3.6), fry)
        m.box(name, (x - 0.7, y + 0.45, z - 1.8), (1.4, 0.9, 0.9), flat(INK))
        m.box(name, (x - 0.45, y - 0.6, z - 0.9), (0.9, 0.7, 1.2), flat(yolk))
        m.box(name, (x, y + 0.1, z + 2.0), (0, 1.3, 1.4), fin(dark))
        anims[name] = {"rotation": [0, wave(700 + i * 90, 18, i * 70), 0],
                       "position": [wave(60 + 11 * i, 0.5, i * 90), wave(50 + 7 * i, 0.4, i * 60), wave(40 + 5 * i, 0.5)]}
    m.anims = {"swim": anims}
    return finish(m)


def fish_eggs(c):
    """A little clump of round eggs, each with a tiny baby fish's dark eye inside, drifting and slowly turning."""
    body, light, eye = hexc(c["body"]), hexc(c["light"]), hexc(c["eye"])

    def egg(with_eye):
        def paint(face, x, y, w, h):
            if x == 0 and y == 0:
                return light
            if with_eye and face in SIDES and x == w // 2 and y == h // 2:
                return eye
            return body if (x + y) % 3 else shade(body, 14)
        return paint

    spots = [(0, 0, 0), (2.1, 0.1, 0.4), (-2.1, 0.2, 0.5), (0.8, 0, 2.1), (-1, 0.3, -2), (1.2, 1.9, -0.9),
             (-1, 2, 0.9), (0.3, 1.8, 2.0), (0.2, 3.6, 0.1), (2.2, 1.7, 1.4), (-2.3, 1.6, -1.3), (1.2, 0.1, -2.0)]
    m = Model()
    m.bone("body", None, (0, 2.5, 0))
    m.bone("wobble", "body", (0, 2.5, 0))
    for i, (x, y, z) in enumerate(spots):
        m.box("body" if i % 3 else "wobble", (x - 1.2, y, z - 1.2), (2.4, 2.4, 2.4), egg(i % 2 == 0))
    m.anims = {"swim": {"body": {"rotation": [0, "q.life_time * 25", 0], "position": [0, wave(80, 0.6), 0]},
                        "wobble": {"rotation": [wave(120, 5), 0, wave(100, 5, 90)]}}}
    return finish(m)


# ---------------------------------------------------------------- the super-rare little ones
def comet_fish(c):
    """A little star-spotted navy fish with a long glowing comet tail streaming behind it."""
    body, spots, tail_c, glow = hexc(c["body"]), hexc(c["spots"]), hexc(c["tail"]), hexc(c["glow"])

    def starry(eye=None):
        def paint(face, x, y, w, h):
            d = front_of(face, x, w)
            if eye and d == eye[0] and y == eye[1]:
                return INK
            if eye and d == eye[0] and y == eye[1] - 1:
                return WHITE
            if (x * 3 + y * 5) % 7 == 0:
                return spots
            return shade(body, 20) if face == "bottom" else body
        return paint

    def streak(face, x, y, w, h):
        return glowing(glow) if (x + y) % 3 == 0 else glowing(tail_c)

    m = Model()
    m.bone("body", None, (0, 2.5, 0))
    m.box("body", (-1.25, 0.5, -3), (2.5, 4, 6.5), starry())
    m.box("body", (-1, 1, -5), (2, 3, 2), starry(eye=(1, 1)))
    m.box("body", (-0.2, 4.3, -1.5), (0.4, 1.4, 3), fin(tail_c))
    m.box("body", (-0.2, -0.6, 0), (0.4, 1.2, 2.5), fin(tail_c))
    m.box("body", (1.25, 2, -2.5), (1.4, 0, 2), fin(tail_c), rotation=(0, -25, 20), pivot=(1.25, 2, -2.5))
    m.box("body", (-2.65, 2, -2.5), (1.4, 0, 2), fin(tail_c), rotation=(0, 25, -20), pivot=(-1.25, 2, -2.5))
    m.bone("tail", "body", (0, 2.5, 3.5))
    m.box("tail", (-0.6, 1.7, 3.4), (1.2, 1.6, 1.3), starry())
    m.box("tail", (0, 0.5, 4.6), (0, 4, 2.2), streak)
    anims = {}
    for i, (x, y, l, yaw) in enumerate(((-0.4, 1.4, 9, 7), (-0.4, 2.2, 13, 0), (-0.4, 3.0, 10, -7))):
        name = f"streak{i}"
        m.bone(name, "tail", (0, y + 0.4, 5.5))
        m.box(name, (x, y, 5.5), (0.8, 0.8, l), streak, rotation=(yaw * 0.5, yaw, 0), pivot=(0, y + 0.4, 5.5))
        anims[name] = {"rotation": [wave(150, 5, i * 80), wave(190, 9, i * 100), 0]}
    m.anims = wiggle(950, 22, 3, anims)
    return finish(m)


def barreleye(c):
    """A dark little deep-sea fish with a see-through glass dome of a head and its green eyes inside it."""
    body, head_c, eye_c, fin_c = hexc(c["body"]), hexc(c["head"]), hexc(c["eye"]), hexc(c["fin"])

    def dome(face, x, y, w, h):
        edge = x in (0, w - 1) or y in (0, h - 1)
        if face == "bottom":
            return head_c
        if edge:
            return head_c
        return WHITE if x == y else CLEAR          # glass: see through, with a glint

    def eye_p(face, x, y, w, h):
        return shade(eye_c, -90) if face == "top" else eye_c

    m = Model()
    m.bone("body", None, (0, 3.5, 0))
    m.box("body", (-1.5, 1.5, -4), (3, 3.6, 9), hide(body, shade(body, 15), split=0.7))
    m.box("body", (-1.3, 1.8, -6), (2.6, 3.2, 2), hide(body, shade(body, 15), split=0.7, mouth=True))
    m.box("body", (-1.4, 5.1, -6), (2.8, 2.8, 5), dome)
    for x in (-1.0, 0.2):
        m.box("body", (x, 5.1, -4.8), (0.8, 1.8, 1.3), eye_p)
    m.box("body", (-0.2, 5.1, 1.5), (0.4, 1.4, 2.5), fin(fin_c))
    for side in (1, -1):
        m.box("body", (1.5 if side > 0 else -4.5, 2.6, -3), (3, 0, 3.5), fin(fin_c), rotation=(0, side * -25, side * 25),
              pivot=(side * 1.5, 2.6, -3))
        m.box("body", (side * 0.6 - 0.2, -1.2, -1), (0.4, 2.8, 3), fin(fin_c), rotation=(30, 0, 0),
              pivot=(side * 0.6, 1.6, -1))
    m.bone("tail", "body", (0, 3.3, 5))
    m.box("tail", (-0.6, 2.5, 5), (1.2, 1.6, 1.5), flat(body))
    m.box("tail", (-0.2, 3.3, 6), (0.4, 2.6, 1.6), fin(fin_c), rotation=(-35, 0, 0), pivot=(0, 3.3, 6.3))
    m.box("tail", (-0.2, 3.3 - 2.6, 6), (0.4, 2.6, 1.6), fin(fin_c), rotation=(35, 0, 0), pivot=(0, 3.3, 6.3))
    m.anims = wiggle(500, 14, 2)
    return finish(m)


# ---------------------------------------------------------------- the creatures, by catch key
MODELS = {
    "sardine": sardine, "mackerel": mackerel, "arctic_char": arctic_char, "swordfish": swordfish,
    "golden_marlin": golden_marlin, "herring": herring, "barracuda": barracuda, "red_snapper": red_snapper,
    "goliath_grouper": goliath_grouper, "mahi_mahi": mahi_mahi, "sailfish": sailfish, "coelacanth": coelacanth,
    "angelfish": angelfish, "blue_tang": blue_tang, "lionfish": lionfish, "flounder": flounder, "stingray": stingray,
    "hammerhead": hammerhead, "ocean_sunfish": ocean_sunfish, "manta_ray": manta, "nebula_ray": manta, "eel": eel,
    "moray_eel": moray_eel, "seahorse": seahorse, "baby_fish": baby_fish, "fish_eggs": fish_eggs,
    "comet_fish": comet_fish, "barreleye": barreleye, "moonfish": moonfish, "sunrise_flyingfish": sunrise_flyingfish,
    "sea_serpent": sea_serpent, "leviathan": leviathan, "golden_sea_dragon": golden_sea_dragon,
}

# How each behaves (for dive_gen.SWIMMERS; "lives" and "weight" are left to the spawn table).
# box (width, height) in blocks, speed = minecraft:underwater_movement, group = how many come together,
# most = at most this many around one spot; small: swims in a shoal; shark: swims along with divers; glow: glowing pixels
INFO = {
    "sardine":            dict(box=(0.45, 0.35), speed=0.11, group=(3, 6), most=8, small=True),
    "herring":            dict(box=(0.5, 0.35), speed=0.11, group=(3, 6), most=8, small=True),
    "mackerel":           dict(box=(0.6, 0.4), speed=0.12, group=(2, 4), most=6, small=True),
    "arctic_char":        dict(box=(0.65, 0.45), speed=0.09, group=(1, 3), most=4),
    "red_snapper":        dict(box=(0.7, 0.6), speed=0.08, group=(1, 3), most=4),
    "barracuda":          dict(box=(0.9, 0.4), speed=0.13, group=(1, 2), most=3),
    "mahi_mahi":          dict(box=(1.0, 0.65), speed=0.13, group=(1, 2), most=3),
    "goliath_grouper":    dict(box=(1.5, 1.0), speed=0.04, group=(1, 1), most=1),
    "coelacanth":         dict(box=(1.3, 0.75), speed=0.04, group=(1, 1), most=1),
    "swordfish":          dict(box=(1.6, 0.75), speed=0.14, group=(1, 1), most=2),
    "golden_marlin":      dict(box=(1.6, 0.9), speed=0.14, group=(1, 1), most=1),
    "sailfish":           dict(box=(1.5, 0.9), speed=0.15, group=(1, 2), most=2),
    "angelfish":          dict(box=(0.5, 0.8), speed=0.06, group=(2, 3), most=4, small=True),
    "blue_tang":          dict(box=(0.55, 0.5), speed=0.07, group=(2, 4), most=6, small=True),
    "lionfish":           dict(box=(0.7, 0.65), speed=0.04, group=(1, 1), most=2),
    "flounder":           dict(box=(0.8, 0.25), speed=0.05, group=(1, 2), most=2),
    "stingray":           dict(box=(1.3, 0.35), speed=0.06, group=(1, 1), most=2),
    "hammerhead":         dict(box=(1.8, 0.8), speed=0.11, group=(1, 3), most=3, shark=True),
    "ocean_sunfish":      dict(box=(1.4, 2.0), speed=0.04, group=(1, 1), most=1),
    "manta_ray":          dict(box=(2.6, 0.5), speed=0.07, group=(1, 1), most=1),
    "nebula_ray":         dict(box=(2.6, 0.5), speed=0.08, group=(1, 1), most=1, glow=True),
    "eel":                dict(box=(1.0, 0.3), speed=0.06, group=(1, 1), most=2),
    "moray_eel":          dict(box=(1.2, 0.45), speed=0.05, group=(1, 1), most=2),
    "seahorse":           dict(box=(0.35, 0.7), speed=0.03, group=(1, 2), most=3),
    "baby_fish":          dict(box=(0.5, 0.45), speed=0.05, group=(2, 4), most=6, small=True),
    "fish_eggs":          dict(box=(0.45, 0.4), speed=0.02, group=(1, 3), most=4),
    "comet_fish":         dict(box=(0.5, 0.4), speed=0.13, group=(1, 1), most=1, glow=True),
    "barreleye":          dict(box=(0.5, 0.5), speed=0.04, group=(1, 1), most=1),
    "moonfish":           dict(box=(1.0, 1.1), speed=0.08, group=(1, 1), most=1, glow=True),
    "sunrise_flyingfish": dict(box=(0.9, 0.4), speed=0.15, group=(1, 1), most=1, glow=True),
    "sea_serpent":        dict(box=(3.0, 0.6), speed=0.08, group=(1, 1), most=1),
    "leviathan":          dict(box=(3.0, 1.4), speed=0.07, group=(1, 1), most=1, glow=True),
    "golden_sea_dragon":  dict(box=(0.5, 0.9), speed=0.03, group=(1, 1), most=1),
}
