"""Boss models (b): the Kraken's head and one of its arms, built natively BIG (same rules as dive_models.py: sizes in
model pixels, 16 = one block, the creature faces -z, y = 0 is its bottom, +x is its left side). The Kraken is the
grown-up baby_kraken (dive_models_floor.py): deep purple, pale belly and spots, glowing lilac spots, yellow eyes.

    MODELS["boss_kraken"]() -> {"bones": [...], "anims": {name: animation body}}
    GLOW[key]               -> True if the skin has GLOW_ALPHA pixels (render it with entity_emissive)
    TEXTURE_WIDTH[key]      -> the width to hand blocks.texture(cubes, width=...): the boxes are too big for its
                               default (at most 128 wide, and a wider box would not fit)

Bones worth knowing:
  boss_kraken: root (everything; rise/dizzy move it), body (head + face), mantle (the big round top; scales when
               it breathes / squirts ink), jaw, lid_r / lid_l (the heavy angry brows: they come down to half shut
               the eyes), pupil_r / pupil_l, fin_r / fin_l, siphon (the ink spout on its right side), stars (the
               dizzy stars: hidden INSIDE the mantle at rest; only `dizzy` lifts them out), stump<k>_<j>m (the
               skirt of arm stumps: k = 0..9 round the base, j = 0..2 from the root to the tip).
  kraken_arm:  root (rise/sink move it), seg0 .. seg6 (bottom to top; each turns about its bottom middle).

`python tools/preview_ocean_boss_b.py <out_folder>` draws both, in their key poses.
"""
import math

from .common import hexc, shade, mix
from .dive_models import Model, GLOW_ALPHA, INK, WHITE
from .dive_models_floor import hashed, wbox

BODY = hexc("6a2a8a")
DARK = hexc("3e1458")
EYE = hexc("f6e27a")
GLOWC = hexc("d27aff")
PALE = hexc("c99ad8")           # belly, spots, the sucker side of the arms
SUCK_RING = hexc("ecc4ee")
SUCK_EDGE = hexc("b884c8")
SUCK_IN = hexc("7a3492")
SCAR = hexc("dcaee6")
MOUTH = hexc("4a0c2e")
TOOTH = hexc("f4f0e4")
SHELL = hexc("d8d0c0")          # barnacles


def S(c):
    return (c[0], c[1], c[2], 255)


def G(c):
    return (c[0], c[1], c[2], GLOW_ALPHA)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


SIDES = ("side_a", "side_b")


# ---------------------------------------------------------------- painters
def plane(face, X, Y, Z):
    """The two in-plane model coordinates of a face pixel (+ a number per face direction), so spots on faces that
    lie in one plane line up across boxes."""
    if face in ("top", "bottom"):
        return X, Z, 1 if face == "top" else 2
    if face in ("front", "back"):
        return X, Y, 3
    return Z, Y, 4


def spot_at(u, v, cell, salt):
    """The spot (if any) under a pixel: (kind 0..69, distance / radius < 1), spots scattered on a jittered grid."""
    fu, fv = math.floor(u / cell), math.floor(v / cell)
    best = None
    for a in (fu - 1, fu, fu + 1):
        for b in (fv - 1, fv, fv + 1):
            kind = hashed(a, b, salt)
            if kind >= 70:
                continue                                       # (a third of the cells have no spot)
            cu = (a + 0.15 + 0.7 * hashed(a, b, salt, 1) / 100) * cell
            cv = (b + 0.15 + 0.7 * hashed(a, b, salt, 2) / 100) * cell
            r = cell * (0.15 + 0.22 * hashed(a, b, salt, 3) / 100)
            d = math.hypot(u - cu, v - cv) / r
            if d < 1 and (best is None or d < best[1]):
                best = (kind, d)
    return best


def seg_dist(u, v, a, b):
    """Distance from (u, v) to the line a-b, and how far along it the nearest point is."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = clamp(((u - a[0]) * dx + (v - a[1]) * dy) / L2)
    return math.hypot(u - a[0] - t * dx, v - a[1] - t * dy), t * math.sqrt(L2)


def hide(origin, size, belly=0.0, glow=True, scars=(), mouth=False, cell=9.0, top_y=80.0):
    """The Kraken's skin for one box (a where() painter): darker low down, a lighter top, a shadow line along the
    bottom of each side and a highlight along its top, pale and glowing spots, dark speckles. belly: how pale the
    front gets low down; scars: [(face, (u0, v0), (u1, v1), stitched)] in plane() coordinates; mouth: the open
    mouth (dark, a row of teeth along its top) painted behind the jaw."""
    oy, sy = origin[1], size[1]

    def fn(face, X, Y, Z, i, j):
        u, v, salt = plane(face, X, Y, Z)
        t = clamp((Y + 4) / top_y)
        base = mix(DARK, BODY, 0.42 + 0.58 * t)
        if face == "top":
            base = mix(BODY, PALE, 0.12)
        elif face == "bottom":
            base = mix(DARK, PALE, 0.22)
        if belly and face == "front":
            base = mix(base, PALE, belly * clamp((34 - Y) / 22))
        if face in SIDES or face in ("front", "back"):
            if Y < oy + 1:
                base = shade(base, -20)
            elif Y > oy + sy - 1:
                base = shade(base, 12)
        if mouth and face == "front" and abs(X) < 10 and 9 < Y < 15:
            if Y > 13:                                         # the top teeth: little triangles
                local = (X + 10) % 3.4
                if Y - 13 > abs(local - 1.7) * 0.75:
                    return S(TOOTH)
            return S(MOUTH)
        for (sf, a, b, stitched) in scars:
            if face != sf:
                continue
            d, along = seg_dist(u, v, a, b)
            if stitched and d < 2.1 and along % 3.6 < 1.0:
                return S(shade(DARK, -12))                     # the stitches across it
            if d < 0.8:
                return S(SCAR)
            if d < 1.6:
                base = shade(base, -12)
        sp = spot_at(u, v, cell, salt)
        if sp:
            kind, d = sp
            if glow and kind < 16:
                return G(GLOWC) if d < 0.62 else S(mix(base, GLOWC, 0.5))
            if kind < 52:
                return S(mix(base, PALE, 0.62 if d < 0.65 else 0.36))
            return S(shade(base, -24))
        n = hashed(i, j, salt, int(origin[0]) + 50, int(origin[2]) + 50)
        if n < 5:
            return S(shade(base, -18))
        if n > 96:
            return S(shade(base, 14))
        return S(base)
    return fn


def hbox(m, bone, origin, size, rotation=None, pivot=None, **kw):
    """A box painted with hide()."""
    wbox(m, bone, origin, size, hide(origin, size, **kw), rotation=rotation, pivot=pivot)


def eye_paint(face, x, y, w, h):
    """A big round glowing yellow eye (the pupil is a separate box, so it can roll): an orange rim, a bright
    middle, a white shine; the corners outside the round are dark socket."""
    if face != "front":
        return S(shade(DARK, -10))
    cx, cy = (w - 1) / 2, (h - 1) / 2
    e = ((x - cx) / (w / 2)) ** 2 + ((y - cy) / (h / 2)) ** 2
    if e > 1.02:
        return S(shade(DARK, -14))
    if e > 0.7:
        return G((236, 150, 40))
    if 2 <= x <= 3 and 2 <= y <= 3 or (x, y) == (4, 2):
        return G(WHITE)
    return G(mix(EYE, (255, 252, 214), 0.5 * (1 - e)))


def pupil_paint(face, x, y, w, h):
    if face == "front" and (y == 0 or y == h - 1) and x != w // 2:
        return G(shade(EYE, -20))                            # (round the slit's ends off)
    return S(INK)


def socket_paint(face, x, y, w, h):
    return S(shade(DARK, -18 if (x + y) % 5 else -26))


def lid_paint(face, x, y, w, h):
    """The heavy brow / eyelid: purple, a dark lash line along its bottom edge."""
    if face == "front" and y >= h - 1:
        return S(shade(DARK, -20))
    if face == "bottom":
        return S(shade(DARK, -20))
    if face == "top":
        return S(mix(BODY, PALE, 0.15))
    k = hashed(x, y, w, len(face))
    return S(shade(BODY, -8 if k < 12 else 0))


def jaw_paint(face, x, y, w, h):
    """The lower lip: a dark mouth line along its top with two fangs poking up; inside (top face) dark with teeth."""
    if face == "front":
        if y == 0:
            return S(TOOTH) if x in (4, 5, w - 6, w - 5) else S(MOUTH)
        if y == 1 and x in (3, 4, 5, 6, w - 7, w - 6, w - 5, w - 4):
            return S(TOOTH)
        if (y == 1 and (x < 3 or x > w - 4)) or (y == 2 and (x < 1 or x > w - 2)):
            return S(MOUTH)                                    # the corners turn down: a frown
        k = hashed(x, y, 7)
        return S(shade(mix(BODY, PALE, 0.3), -10 if k < 10 else 0))
    if face == "top":
        if y == 0 and x % 3 != 2:
            return S(TOOTH)
        return S(MOUTH)
    return S(mix(BODY, PALE, 0.2))


def fin_paint(sign):
    """A fin on the +x (sign 1) or -x side: ribs, and a glowing outer edge."""
    def fn(face, X, Y, Z, i, j):
        if abs(X) > 44.6 or (face in SIDES and abs(X) > 43):
            return G(GLOWC)
        base = mix(BODY, PALE, 0.18 if face == "top" else 0.32)
        if face in ("top", "bottom") and int(Z + 0.5 * abs(X)) % 5 == 0:
            return S(shade(base, -22))
        if face in ("top", "bottom") and abs(X) > 41.5:
            return S(mix(base, GLOWC, 0.5))
        return S(base)
    return fn


def barnacle_paint(top=False):
    def fn(face, x, y, w, h):
        if top and face == "top" and abs(x - (w - 1) / 2) < 0.8 and abs(y - (h - 1) / 2) < 0.8:
            return S((52, 40, 52))                             # the hole in the top
        k = hashed(x, y, w, len(face))
        if face in SIDES or face in ("front", "back"):
            if y == h - 1:
                return S(shade(SHELL, -60))
        return S(shade(SHELL, -30 if k < 25 else 10 if k > 85 else 0))
    return fn


def star_paint(face, x, y, w, h):
    return G((255, 236, 90))


def stump_paint(ox, oz, j):
    """A skirt stump hanging down: pale with suckers on the side facing the middle, purple outside, darker tips."""
    def fn(face, x, y, w, h):
        if face == "top":
            return S(BODY)
        if face == "bottom":
            return S(shade(mix(BODY, PALE, 0.4), -10))
        # (side_a is the box's -x side: the first side picture in the box UV, see ants/bosses_gen.face_frames)
        dot = {"front": -oz, "back": oz, "side_a": -ox, "side_b": ox}[face]
        tipward = (j + (y + 0.5) / h) / 3                     # 0 at the root .. 1 at the tip
        if dot < -0.36:
            base = mix(BODY, PALE, 0.55)
            per = max(4.0, w * 0.95)
            k = math.floor((y + 0.5) / per)
            cy, cx = (k + 0.5) * per - 0.5, (w - 1) / 2
            d = math.hypot(x - cx, y - cy) / max(1.6, w * 0.33)
            if d < 0.45:
                return S(SUCK_IN)
            if d < 0.85:
                return S(SUCK_RING)
            if d < 1.1:
                return S(SUCK_EDGE)
            return S(base)
        base = mix(BODY, DARK, 0.15 + 0.35 * tipward)
        if dot < 0.36:
            base = mix(base, PALE, 0.18)                       # the sides: a little paler
        k = hashed(x, y, w, len(face), int(ox * 10) + 20, int(oz * 10) + 20)
        if k < 4:
            return S(mix(base, PALE, 0.55))
        if k > 95:
            return S(shade(base, -18))
        return S(base)
    return fn


# ---------------------------------------------------------------- animation helpers
def oneshot(length, frames):
    """A hold-on-last-frame animation from {time: pose}, pose = {bone: {channel: value}} (every frame should name
    the same bones and channels: that makes each frame a complete pose)."""
    bones = {}
    for t in sorted(frames):
        for b, chans in frames[t].items():
            for ch, v in chans.items():
                bones.setdefault(b, {}).setdefault(ch, {})[str(round(float(t), 3))] = v
    return {"loop": "hold_on_last_frame", "animation_length": length, "bones": bones}


def r1(v):
    return round(v, 2)


# ---------------------------------------------------------------- the Kraken's head
STUMPS = 10


def boss_kraken():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 20, 0))
    # the head: a wide block with rounded-off sides, the face plate in front, a pale underside
    hbox(m, "body", (-26, 6, -22), (52, 28, 44), scars=[("side_a", (-10, 26), (6, 14), False),
                                                        ("side_a", (-7, 28), (9, 16), False)])
    hbox(m, "body", (-22, 8, -25), (44, 24, 3), belly=0.55, mouth=True, glow=False, cell=8)
    for s in (-1, 1):
        hbox(m, "body", (26 if s > 0 else -29, 9, -18), (3, 22, 36))
    hbox(m, "body", (-22, 9, 22), (44, 22, 3))
    hbox(m, "body", (-22, 3, -18), (44, 3, 36))
    # eyes: a dark socket, the big glowing eye, a slit pupil (rolls when dizzy), a heavy slanted brow-lid
    for s, side in ((-1, "r"), (1, "l")):
        ex = s * 11
        m.box("body", (ex - 8, 16, -26.2), (16, 14, 1.4), socket_paint)
        m.box("body", (ex - 7, 17, -27.2), (14, 12, 2.6), eye_paint)
        m.bone(f"pupil_{side}", "body", (ex, 23, -27.5))
        m.box(f"pupil_{side}", (ex - 1.25, 19.5, -27.8), (2.5, 7, 0.7), pupil_paint)
        m.bone(f"lid_{side}", "body", (ex, 29, -27.5))
        m.box(f"lid_{side}", (ex - 8.5, 28, -28.8), (17, 5, 2.4), lid_paint, rotation=(0, 0, -s * 14),
              pivot=(ex, 28, -27.5))
    # the jaw (a lower lip with fangs; it drops open to roar) and the ink spout on its right side
    m.bone("jaw", "body", (0, 15, -24.8))
    m.box("jaw", (-11, 9, -27), (22, 6, 2.4), jaw_paint)
    m.bone("siphon", "body", (-30, 15, 4))
    hbox(m, "siphon", (-34, 12, 0), (6, 6, 11), glow=False, cell=5)

    # the mantle: big round top, leaning back a little, with fins
    m.bone("mantle", "body", (0, 32, 2))
    scars = [("front", (6, 38), (17, 49), True), ("front", (9, 36), (12, 39), False)]
    hbox(m, "mantle", (-27, 32, -20), (54, 22, 44), scars=scars)
    for s in (-1, 1):
        hbox(m, "mantle", (27 if s > 0 else -29, 35, -16), (2, 16, 36))
        hbox(m, "mantle", (24 if s > 0 else -25.5, 56, -11), (1.5, 10, 32))
    hbox(m, "mantle", (-23, 34, -22), (46, 18, 2), scars=[("front", (6, 38), (17, 49), True)])
    hbox(m, "mantle", (-23, 34, 24), (46, 18, 2))
    hbox(m, "mantle", (-24, 54, -15), (48, 14, 40), scars=[("side_b", (2, 57), (16, 64), False)])
    hbox(m, "mantle", (-20, 55, -17), (40, 11, 2))                    # (rounding: the front and back bulge)
    hbox(m, "mantle", (-20, 55, 25), (40, 11, 2))
    hbox(m, "mantle", (-18, 68, -9), (36, 8, 32))
    for s in (-1, 1):
        hbox(m, "mantle", (18 if s > 0 else -20, 68.5, -6), (2, 6, 26))
    hbox(m, "mantle", (-14, 68.5, -11), (28, 6, 2))
    hbox(m, "mantle", (-11, 76, -2), (22, 4, 22))
    for s, side in ((-1, "r"), (1, "l")):
        m.bone(f"fin_{side}", "mantle", (s * 22, 66, 12))
        x0 = 22 if s > 0 else -36
        wbox(m, f"fin_{side}", (x0, 64.5, -1), (14, 3, 26), fin_paint(s), rotation=(0, 0, -s * 22), pivot=(s * 22, 66, 12))
        x1 = 36 if s > 0 else -45
        wbox(m, f"fin_{side}", (x1, 65, 3), (9, 2, 18), fin_paint(s), rotation=(0, 0, -s * 22),
             pivot=(s * 22, 66, 12))
    # barnacles: it is very, very old
    for (x, y, z), n in (((-29, 42, 6), "-x"), ((29, 38, -6), "+x"), ((19, 68, 2), "+y"), ((-7, 80, 6), "+y"),
                         ((10, 44, 26), "+z"), ((-14, 54, -19), "+y")):
        barnacle(m, "mantle", (x, y, z), n)
    # the dizzy stars: a ring of four, hidden inside the mantle until `dizzy` lifts them out over the head
    m.bone("stars", "mantle", (0, 44, 2))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        cx, cz = math.cos(a) * 12, 2 + math.sin(a) * 12
        m.box("stars", (cx - 5, 42.5, cz - 0.75), (10, 3, 1.5), star_paint)
        m.box("stars", (cx - 1.5, 39, cz - 0.75), (3, 10, 1.5), star_paint)
        m.box("stars", (cx - 3, 41, cz - 0.6), (6, 6, 1.2), star_paint)

    # the skirt: ten stubby arms round the underside, curling outward
    stumps = []
    for k in range(STUMPS):
        a = math.radians(36 * k)
        ox, oz = math.cos(a), math.sin(a)
        segs = [(12, 11, 26), (10, 8.5, 34), (8, 6, 44)]
        moving = stump_chain(m, "body", f"stump{k}", (ox * 19, 5, oz * 16 - 1), segs, ox, oz)
        stumps.append((ox, oz, moving))

    m.anims = kraken_anims(stumps)
    return m.done()


def barnacle(m, bone, at, normal):
    """A little barnacle: a flat base and a smaller top with a hole, on a face pointing `normal`."""
    x, y, z = at
    if normal == "+y":
        m.box(bone, (x - 2.5, y - 0.5, z - 2.5), (5, 2, 5), barnacle_paint())
        m.box(bone, (x - 1.5, y + 1.5, z - 1.5), (3, 1.2, 3), barnacle_paint(True))
    elif normal in ("+x", "-x"):
        s = 1 if normal == "+x" else -1
        m.box(bone, (x - 0.5 if s > 0 else x - 1.5, y - 2.5, z - 2.5), (2, 5, 5), barnacle_paint())
        m.box(bone, (x + 1.5 if s > 0 else x - 2.7, y - 1.5, z - 1.5), (1.2, 3, 3), barnacle_paint())
    else:
        m.box(bone, (x - 2.5, y - 2.5, z - 0.5), (5, 5, 2), barnacle_paint())
        m.box(bone, (x - 1.5, y - 1.5, z + 1.5), (3, 3, 1.2), barnacle_paint())


def stump_chain(m, parent, name, pivot, segs, ox, oz):
    """A hanging, outward-curling stump (like dive_models_floor.chain, way="down"), each piece reaching a little up
    into the one above so no gap opens at the bends. Returns the moving bones."""
    px, py, pz = pivot
    prev, moving = parent, []
    for j, (L, t, bend) in enumerate(segs):
        turn = (round(bend * oz, 1), 0, round(-bend * ox, 1))
        hold = m.bone(f"{name}_{j}", prev, (px, py, pz), rotation=turn)
        mv = m.bone(f"{name}_{j}m", hold, (px, py, pz))
        up = 0 if j == 0 else 2
        m.box(mv, (px - t / 2, py - L, pz - t / 2), (t, L + up, t), stump_paint(ox, oz, j))
        py -= L
        moving.append(mv)
        prev = mv
    return moving


def kraken_anims(stumps):
    SPLIT = (0.55, 0.3, 0.25)       # how a skirt flare is shared out along a stump, root to tip

    def flare_rot(ox, oz, f, g=0.0):
        """A stump bone's turn: f degrees outward (- = tucked in), g degrees sideways (round the head)."""
        return [r1(f * oz + g * ox), 0, r1(-f * ox + g * oz)]

    def pose(root_y=0, root_rot=(0, 0, 0), body_rot=(0, 0, 0), mantle=(1, 1, 1), jaw=0, lids=0, flare=0, fins=0,
             siphon=1, wobble=0):
        p = {"root": {"position": [0, root_y, 0], "rotation": list(root_rot)},
             "body": {"rotation": list(body_rot)},
             "mantle": {"scale": list(mantle)},
             "jaw": {"rotation": [jaw, 0, 0]},
             "lid_r": {"position": [0, lids, 0]}, "lid_l": {"position": [0, lids, 0]},
             "fin_r": {"rotation": [0, 0, fins]}, "fin_l": {"rotation": [0, 0, -fins]},
             "siphon": {"scale": [siphon, siphon, siphon]}}
        for k, (ox, oz, moving) in enumerate(stumps):
            for j, mv in enumerate(moving):
                g = wobble * math.sin(k * 1.7 + j)
                p[mv] = {"rotation": flare_rot(ox, oz, flare * SPLIT[j] * 3, g)}
        return p

    anims = {}
    # idle: bobbing, the mantle breathing, fins flapping, the skirt waving, eyes glaring (a little glance about)
    t = "q.life_time"
    idle = {"root": {"position": [0, f"math.sin({t} * 80) * 1.5", 0]},
            "body": {"rotation": [f"math.sin({t} * 80 + 90) * 2", f"math.sin({t} * 45) * 3", f"math.sin({t} * 60) * 1.5"]},
            "mantle": {"scale": [f"1 + math.sin({t} * 120) * 0.03", f"1 - math.sin({t} * 120) * 0.02",
                                 f"1 + math.sin({t} * 120) * 0.03"]},
            "jaw": {"rotation": [f"2.5 + math.sin({t} * 70) * 2.5", 0, 0]},
            "fin_r": {"rotation": [0, 0, f"4 + math.sin({t} * 140) * 10"]},
            "fin_l": {"rotation": [0, 0, f"-4 - math.sin({t} * 140) * 10"]},
            "pupil_r": {"position": [f"math.sin({t} * 35) * 1.2", 0, 0]},
            "pupil_l": {"position": [f"math.sin({t} * 35) * 1.2", 0, 0]}}
    for k, (ox, oz, moving) in enumerate(stumps):
        for j, mv in enumerate(moving):
            f = f"math.sin({t} * {100 - 12 * j} + {k * 36 + j * 40}) * {5 + 4 * j}"
            g = f"math.sin({t} * {70 - 8 * j} + {k * 61 + j * 30}) * {4 + 3 * j}"
            idle[mv] = {"rotation": [f"({f}) * {r1(oz)} + ({g}) * {r1(ox)}", 0, f"({f}) * {r1(-ox)} + ({g}) * {r1(oz)}"]}
    anims["idle"] = {"loop": True, "bones": idle}

    # rise: up from 6 blocks below, skirt trailing, a wobble at the top
    anims["rise"] = oneshot(2.0, {
        0.0: pose(root_y=-96, flare=-22, fins=-20, jaw=0),
        0.8: pose(root_y=-40, flare=-18, fins=-14),
        1.3: pose(root_y=5, root_rot=(-6, 0, 0), flare=16, fins=18, jaw=12, lids=1),
        1.65: pose(root_y=-2, root_rot=(4, 0, 2.5), flare=-6, fins=-4, jaw=4),
        2.0: pose()})

    # roar: rears back, mouth open, skirt and fins flared, shaking: calling a wave of arms
    wide = dict(root_y=3, jaw=40, lids=1.5, flare=20, fins=28, mantle=(1.08, 1.06, 1.08))
    anims["roar"] = oneshot(1.2, {
        0.0: pose(),
        0.3: pose(body_rot=(-16, 0, 0), **wide),
        0.45: pose(body_rot=(-17, 0, 2.5), wobble=4, **wide),
        0.6: pose(body_rot=(-16, 0, -2.5), wobble=-4, **wide),
        0.75: pose(body_rot=(-17, 0, 2.5), wobble=4, **wide),
        0.9: pose(body_rot=(-16, 0, 0), **wide),
        1.2: pose(body_rot=(-4, 0, 0), jaw=8, lids=0.5, flare=8, fins=8, mantle=(1.02, 1.01, 1.02))})

    # ink: the mantle squeezes in, then puffs out as the spout squirts (and the head jerks up a little)
    anims["ink"] = oneshot(1.0, {
        0.0: pose(),
        0.3: pose(root_y=-2, mantle=(0.84, 1.07, 0.84), flare=-14, lids=-1.5, siphon=0.8),
        0.45: pose(root_y=3, mantle=(1.15, 0.93, 1.15), flare=24, lids=1, siphon=1.7, jaw=6),
        0.7: pose(root_y=1, mantle=(0.97, 1.02, 0.97), flare=5, siphon=1.2),
        1.0: pose()})

    # dizzy: tilted and wobbling round in a circle, eyes half shut and rolling, mouth hanging open, stars
    dizzy = {"root": {"position": [0, f"-3 + math.sin({t} * 110) * 0.8", 0],
                      "rotation": [f"math.sin({t} * 110) * 8", f"math.sin({t} * 55) * 6", f"6 + math.cos({t} * 110) * 8"]},
             "body": {"rotation": [5, 0, 0]},
             "jaw": {"rotation": [f"20 + math.sin({t} * 90) * 4", 0, 0]},
             # (the lids come down AND tip the other way: droopy and sleepy, not angry)
             "lid_r": {"position": [0, -5.5, 0], "rotation": [0, 0, -24]},
             "lid_l": {"position": [0, -6, 0], "rotation": [0, 0, 24]},
             "pupil_r": {"position": [f"math.sin({t} * 400) * 3", f"math.cos({t} * 400) * 2.5", 0]},
             "pupil_l": {"position": [f"math.sin({t} * 400) * -3", f"math.cos({t} * 400) * 2.5", 0]},
             "fin_r": {"rotation": [0, 0, f"-22 + math.sin({t} * 60) * 4"]},
             "fin_l": {"rotation": [0, 0, f"22 - math.sin({t} * 60) * 4"]},
             "stars": {"position": [0, 46, 0], "rotation": [0, f"{t} * 140", 0]}}
    for k, (ox, oz, moving) in enumerate(stumps):
        for j, mv in enumerate(moving):
            f = f"-8 + math.sin({t} * 50 + {k * 36 + j * 30}) * {3 + 2 * j}"
            dizzy[mv] = {"rotation": [f"({f}) * {r1(oz)}", 0, f"({f}) * {r1(-ox)}"]}
    anims["dizzy"] = {"loop": True, "bones": dizzy}
    return anims


# ---------------------------------------------------------------- one of the Kraken's arms
ARM_L = (20, 20, 20, 20, 12, 10, 8)        # segment lengths, bottom to top (joints at 0 20 40 60 80 92 102)
ARM_T = (18, 16, 14, 12, 10, 8, 6)         # thickness
ARM_TOP = sum(ARM_L)                       # 110 (+ the little tip cap: 112)


def arm_skin(origin, size):
    """The arm's skin: purple, darker deep down, with pale spots; the -z side pale (the sucker side)."""
    fz, hw = origin[2], size[0] / 2

    def fn(face, X, Y, Z, i, j):
        t = clamp(Y / ARM_TOP)
        base = mix(DARK, BODY, 0.3 + 0.7 * t)
        if face == "front":
            b = mix(BODY, PALE, 0.58)
            if abs(X) > hw - 1:
                b = mix(base, PALE, 0.3)
            return S(shade(b, -10) if hashed(i, j, int(Y)) < 7 else b)
        if face == "bottom":
            return S(DARK)
        if face == "top":
            return S(mix(BODY, PALE, 0.25))
        if face in SIDES and Z < fz + 2.5:
            base = mix(base, PALE, 0.32 if Z < fz + 1.2 else 0.18)   # the pale belly shows round the edges
        u, v, salt = plane(face, X, Y, Z)
        sp = spot_at(u, v, 7.0, salt + 10)
        if sp:
            kind, d = sp
            if kind < 50:
                return S(mix(base, PALE, 0.55 if d < 0.6 else 0.3))
            return S(shade(base, -22))
        n = hashed(i, j, salt, int(Y))
        if n < 6:
            return S(shade(base, -16))
        return S(base)
    return fn


def sucker_paint(face, x, y, w, h):
    if face != "front":
        return S(SUCK_EDGE)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    d = math.hypot(x - cx, y - cy) / (w / 2)
    if d < 0.4:
        return S(SUCK_IN)
    if d < 0.62:
        return S(shade(SUCK_IN, 30))
    if d < 0.98:
        return S(SUCK_RING)
    return S(SUCK_EDGE)


def kraken_arm():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    prev, y = "root", 0
    for j, (L, t) in enumerate(zip(ARM_L, ARM_T)):
        b = m.bone(f"seg{j}", prev, (0, y, 0))
        up = 0 if j == 0 else 3                     # (reaches down into the piece below: no gaps at the bends)
        o, s = (-t / 2, y - up, -t / 2), (t, L + up, t)
        wbox(m, b, o, s, arm_skin(o, s))
        # suckers on the -z side: two per piece, a bit left and right of the middle in turn
        for k, at in enumerate((0.3, 0.75) if j < 6 else (0.45,)):
            sz = round(max(2.5, t * 0.46), 1)
            xo = (t * 0.12) * (1 if (2 * j + k) % 2 else -1)
            yc = y + L * at
            m.box(b, (xo - sz / 2, yc - sz / 2, -t / 2 - 1.4), (sz, sz, 1.8), sucker_paint)
        prev, y = b, y + L
    wbox(m, prev, (-2, y - 1, -2), (4, 3, 4), arm_skin((-2, y - 1, -2), (4, 3, 4)))       # the tip
    m.anims = arm_anims()
    return m.done()


# arm poses: a turn (degrees, +x = toward -z, the way it faces) for each of the 7 pieces, and the root's height
ARM_SWAY = (0, 2, 4, 8, 15, 22, 30)                    # the sway's middle pose: tip gently curled forward
ARM_COILED = (0, 10, 20, 30, 45, 55, 60)               # curled up tight
ARM_BALL = (10, 20, 30, 40, 55, 65, 70)                # curled up tighter still (beaten, sinking)
ARM_WINDUP = (-14, -14, -14, 8, 40, 55, 65)            # leaning back, the top hooked over like a scorpion's tail
WINDUP_LIFT = 16                                       # ...and lifted a block higher
ARM_WHIP = (8, 6, 4, -4, -14, -22, -26)                # halfway through the slam: upright, the tip trailing
ARM_SLAMMED = (30, 4, 3, 15, 30, 10, 5)                # lying along -z at the sea's surface
ARM_SLAM_OVER = (34, 6, 5, 18, 38, 18, 14)             # just overshooting (the tip slaps down into the water)


def arm_pose(angles, root_y=0, side=(0,) * 7):
    p = {"root": {"position": [0, root_y, 0]}}
    for j, (a, s) in enumerate(zip(angles, side)):
        p[f"seg{j}"] = {"rotation": [r1(a), 0, r1(s)]}
    return p


def blend(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def arm_anims():
    t = "q.life_time"
    anims = {}
    anims["rise"] = oneshot(1.0, {
        0.0: arm_pose(ARM_COILED, -112),
        0.55: arm_pose(blend(ARM_COILED, ARM_SWAY, 0.4), -10),
        0.75: arm_pose(blend(ARM_COILED, ARM_SWAY, 0.85), 4),
        1.0: arm_pose(ARM_SWAY, 0)})
    sway = {}
    for j in range(7):
        amp, side = (3, 4, 5, 6, 10, 14, 18)[j], (2, 3, 3, 4, 6, 8, 10)[j]
        sway[f"seg{j}"] = {"rotation": [f"{ARM_SWAY[j]} + math.sin({t} * 90 - {j * 35}) * {amp}", 0,
                                        f"math.sin({t} * 65 - {j * 30}) * {side}"]}
    anims["sway"] = {"loop": True, "bones": sway}
    shake = (3, 0, 0, 0, 0, 0, 6)               # (a rattle at the end: here it comes!)
    plus = tuple(a + s for a, s in zip(ARM_WINDUP, shake))
    minus = tuple(a - s for a, s in zip(ARM_WINDUP, shake))
    up = WINDUP_LIFT                             # (it also rears a block further out of the water: easy to see)
    anims["windup"] = oneshot(1.0, {
        0.0: arm_pose(ARM_SWAY),
        0.6: arm_pose(ARM_WINDUP, up),
        0.7: arm_pose(plus, up),
        0.8: arm_pose(minus, up),
        0.9: arm_pose(plus, up),
        1.0: arm_pose(ARM_WINDUP, up)})
    anims["slam"] = oneshot(0.4, {
        0.0: arm_pose(ARM_WINDUP, up),
        0.12: arm_pose(ARM_WHIP, up / 2),
        0.26: arm_pose(ARM_SLAM_OVER),
        0.4: arm_pose(ARM_SLAMMED)})
    anims["recover"] = oneshot(0.8, {
        0.0: arm_pose(ARM_SLAMMED),
        0.3: arm_pose((20, 6, 4, 10, 18, 12, 10)),
        0.55: arm_pose((-4, 0, 2, 6, 14, 20, 26)),
        0.8: arm_pose(ARM_SWAY)})
    anims["sink"] = oneshot(1.0, {
        0.0: arm_pose(ARM_SWAY),
        0.3: arm_pose(ARM_COILED, 4),
        0.6: arm_pose(ARM_BALL, -40),
        1.0: arm_pose(ARM_BALL, -128)})
    return anims


MODELS = {"boss_kraken": boss_kraken, "kraken_arm": kraken_arm}
GLOW = {"boss_kraken": True, "kraken_arm": False}
TEXTURE_WIDTH = {"boss_kraken": 512, "kraken_arm": 256}
