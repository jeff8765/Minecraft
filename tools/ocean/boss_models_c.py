"""Boss models (c): "Prickles", the giant pufferfish, plus the small things bosses shoot (a pufferfish spike, a
haunted cannonball) and the ghost ship's ghost-fish wisp. Same rules as dive_models.py: sizes in model pixels
(16 = one block), the creature faces -z, y = 0 is its bottom, it is centred on x = 0, z = 0, its RIGHT side is -x.

    MODELS[key]()      -> {"bones": [...], "anims": {name: animation body}}
    GLOW[key]          -> True if the skin has GLOW_ALPHA pixels (render it with entity_emissive)
    TEXTURE_WIDTH[key] -> the width to hand blocks.texture(cubes, width=...)

Bones worth knowing:
  boss_puffer: root (moves / tips the whole fish), body (the ball, centre y = 24: SCALE it to puff up; bounce turns
               it over about x), eyeframe_r / eyeframe_l (hold each eye turned outward: never animated),
               eye_r / eye_l (scale = bulge), pupil_r / pupil_l (move = look about / roll), brow_r / brow_l (the
               heavy brow + upper lid: move down to half shut the eye, turn to look angry or droopy),
               mouthframe (holds the mouth turned down a little: never animated), lips (the "o" mouth: move -z to
               push the lips out, scale y to gape), fin_r / fin_l (side fins), fin_top, fin_bot, tail,
               spike0 .. spikeN (one bone per spike, pivot at its root: scale 0.5 = short and relaxed,
               1 = standing right out, 0.3 = flat).
  boss_shot:   root, pitch (pivot at the middle, y = 4: the generator turns it; no animation touches it),
               spike (lies along z, point to -z), ball (the cannonball).
  boss_wisp:   root, body (centre y = 8: scale = flicker / pop), tail1, tail2.

Painting by model position: the painters here get the pixel's model position from place() below, which (unlike
dive_models_floor.where) puts side_a on the box's -x side, as the game's box UV does.

`python tools/preview_ocean_boss_c.py <out_folder>` draws all three in their key poses and checks them.
"""
import math
from functools import lru_cache

from .common import mix, shade
from .dive_models import Model, GLOW_ALPHA
from .dive_models_floor import hashed

INK = (24, 22, 34, 255)
WHITE = (248, 248, 242, 255)


def G(c):
    return (c[0], c[1], c[2], GLOW_ALPHA)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def r2(v):
    return round(v, 2)


# ================================================================ painting by model position
def place(origin, size, fn):
    """A painter that hands fn(face, X, Y, Z, i, j) the model position of each pixel's middle (side_a = -x)."""
    ox, oy, oz = origin
    sx, sy, sz = size

    def paint(face, x, y, w, h):
        u, v = (x + 0.5) / w, (y + 0.5) / h
        if face == "top":
            X, Y, Z = ox + u * sx, oy + sy, oz + sz - v * sz
        elif face == "bottom":
            X, Y, Z = ox + u * sx, oy, oz + sz - v * sz
        elif face == "front":
            X, Y, Z = ox + u * sx, oy + sy - v * sy, oz
        elif face == "back":
            X, Y, Z = ox + sx - u * sx, oy + sy - v * sy, oz + sz
        elif face == "side_a":
            X, Y, Z = ox, oy + sy - v * sy, oz + sz - u * sz
        else:
            X, Y, Z = ox + sx, oy + sy - v * sy, oz + u * sz
        return fn(face, X, Y, Z, x, y)
    return paint


def pbox(m, bone, origin, size, fn, rotation=None, pivot=None):
    m.box(bone, origin, size, place(origin, size, fn), rotation=rotation, pivot=pivot)


@lru_cache(maxsize=None)
def _spot_cell(a, b, c, salt, chance):
    k = hashed(a, b, c, salt)
    if k >= chance:
        return None
    j = [0.2 + 0.6 * hashed(a, b, c, salt, n) / 100 for n in (1, 2, 3)]
    return j, 0.16 + 0.16 * hashed(a, b, c, salt, 4) / 100, k


def spot3(X, Y, Z, cell, salt=0, chance=45):
    """The 3D spot (if any) a point is in: (distance / radius, kind 0..chance). Spots are little balls scattered on
    a jittered grid, so they line up across every box they touch."""
    f = (math.floor(X / cell), math.floor(Y / cell), math.floor(Z / cell))
    best = None
    for a in (f[0] - 1, f[0], f[0] + 1):
        for b in (f[1] - 1, f[1], f[1] + 1):
            for c in (f[2] - 1, f[2], f[2] + 1):
                s = _spot_cell(a, b, c, salt, chance)
                if not s:
                    continue
                j, r, k = s
                d = math.dist((X, Y, Z), ((a + j[0]) * cell, (b + j[1]) * cell, (c + j[2]) * cell)) / (r * cell)
                if d < 1 and (best is None or d < best[0]):
                    best = (d, k)
    return best


# ================================================================ PRICKLES (giant pufferfish)
SAND = (206, 166, 86, 255)
SAND_D = (164, 120, 56, 255)
SAND_L = (226, 194, 120, 255)
SPOT = (92, 60, 32, 255)
CREAM = (246, 236, 204, 255)
CREAM_D = (222, 206, 166, 255)
BROW = (78, 50, 28, 255)
LIP = (236, 150, 96, 255)
LIP_D = (196, 108, 66, 255)
MOUTH_IN = (66, 26, 30, 255)
FIN = (240, 206, 120, 255)
FIN_RIB = (196, 150, 70, 255)
SPIKE = (246, 238, 212, 255)
SPIKE_MID = (220, 196, 140, 255)
SPIKE_TIP = (72, 48, 30, 255)

CY = 24.0            # the ball's middle
RADIUS = 21.0        # the ball's radius at rest (42 across)
EDGES = (3.0, 8.5, 13.0, 16.5, 19.3, 21.0)   # the ball's slices (distance of each slice's top from the middle)


def ball_boxes():
    """The ball: slices stacked up (thicker in the middle), each slice a rounded octagon of three boxes whose corners
    sit on the circle. -> [(origin, size)]"""
    out = []
    spans = [(-EDGES[0], EDGES[0])]
    for a, b in zip(EDGES, EDGES[1:]):
        spans += [(a, b), (-b, -a)]
    for y0, y1 in spans:
        m = (abs(y0) + abs(y1)) / 2 if y0 * y1 > 0 else 0.0
        rho = math.sqrt(max(RADIUS ** 2 - m * m, 4.0)) * 1.06
        for th in (25, 45, 65):
            hx, hz = rho * math.cos(math.radians(th)), rho * math.sin(math.radians(th))
            hx, hz = round(hx * 2) / 2, round(hz * 2) / 2
            out.append(((-hx, CY + y0, -hz), (2 * hx, y1 - y0, 2 * hz)))
    return out


BALL = ball_boxes()


def surface(d):
    """How far from the ball's middle its surface is, going the way d (a unit vector)."""
    best = 0.0
    for (o, s) in BALL:
        lo, hi = (o[0], o[1] - CY, o[2]), (o[0] + s[0], o[1] - CY + s[1], o[2] + s[2])
        t = min((hi[i] if d[i] > 0 else lo[i]) / d[i] for i in range(3) if abs(d[i]) > 1e-6)
        best = max(best, t)
    return best


def unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def angle(a, b):
    return math.degrees(math.acos(clamp(sum(x * y for x, y in zip(a, b)), -1.0, 1.0)))


EYE_DIR = {s: unit((s * 0.45, 0.34, -0.83)) for s in (-1, 1)}
MOUTH_DIR = unit((0, -0.32, -0.95))
FIN_DIR = {s: unit((s, -0.05, 0.05)) for s in (-1, 1)}
TOP_DIR = unit((0, 0.62, 0.78))
BOT_DIR = unit((0, -0.62, 0.78))
TAIL_DIR = (0.0, 0.0, 1.0)


def puffer_skin(face, X, Y, Z, i, j):
    """Sandy back with dark spots, darker on top; a soft edge down to the pale cream belly; speckles."""
    d = unit((X, Y - CY, Z if abs(X) + abs(Y - CY) + abs(Z) > 0 else 1))
    ny, nz = d[1], d[2]
    belly_line = -0.18 - 0.12 * max(0.0, -nz)          # (the cream comes up higher under the face)
    h = hashed(i, j, int(X * 2) + 99, int(Y * 2), int(Z * 2) + 99)
    if ny < belly_line - 0.1:
        c = CREAM_D if h < 7 else CREAM
        sp = spot3(X, Y, Z, 5.5, 3, 12)               # a few faint freckles on the belly
        if sp and sp[0] < 0.8:
            c = CREAM_D
        return c
    c = mix(SAND, SAND_D, clamp((ny - 0.35) * 1.6))
    if ny < belly_line + 0.08:
        c = mix(c, CREAM, 0.5)                          # the soft edge
    elif ny < belly_line + 0.2:
        c = mix(c, SAND_L, 0.5)
    sp = spot3(X, Y, Z, 6.0, 1, 46)
    if sp and ny > belly_line + 0.08:
        return SPOT if sp[0] < 0.75 else mix(SPOT, c, 0.5)
    if h < 6:
        return shade(c, -18)
    if h > 95:
        return SAND_L
    return c


def eye_paint(face, x, y, w, h):
    """A big round cartoon eye: white, a dark rim, sandy eyelid skin in the corners and on the sides."""
    if face != "front":
        return SAND_D if face == "bottom" else SAND
    cx, cy = (w - 1) / 2, (h - 1) / 2
    e = ((x - cx) / (w / 2)) ** 2 + ((y - cy) / (h / 2)) ** 2
    if e > 1.05:
        return SAND
    if e > 0.72:
        return BROW
    if y >= h - 3 and e > 0.4:
        return (226, 226, 218, 255)                    # a little shadow low in the eye
    return WHITE


def pupil_paint(face, x, y, w, h):
    if face == "front" and x == 1 and y == 1:
        return WHITE                                   # the glint
    return INK


def brow_paint(face, x, y, w, h):
    """The heavy brow over the upper lid: dark brown brow on top, sandy lid, a dark lash line along the bottom."""
    if face == "front":
        if y < 2:
            return BROW if (x + y) % 5 else shade(BROW, 18)
        if y >= h - 1:
            return BROW
        return SAND_D if y == h - 2 else SAND
    if face == "top":
        return BROW
    if face == "bottom":
        return BROW
    return SAND_D


def lips_paint(mo):
    """The little "o" mouth (a place() painter round the mouth's middle mo): orange lips round a dark hole."""
    def fn(face, X, Y, Z, i, j):
        if face == "front":
            e = (X / 2.1) ** 2 + ((Y - mo[1]) / 2.2) ** 2
            if e < 1:
                return MOUTH_IN
            if e < 1.7:
                return LIP_D
            return LIP
        if face == "bottom":
            return LIP_D
        return LIP if (i + j) % 7 else LIP_D
    return fn


def fan_paint(ribs="y"):
    """A fin: pale yellow with darker ribs (rows across "y" or columns across "x")."""
    def paint(face, x, y, w, h):
        if face in ("top", "bottom") and min(w, h) <= 2:
            return FIN_RIB
        k = (x if ribs == "x" else y)
        return FIN_RIB if k % 3 == 1 else FIN
    return paint


def spike_paint(face, x, y, w, h):
    """A spike (the box stands along its own +y, the point at the top): pale, a dark point."""
    if face == "top":
        return SPIKE_TIP
    if face == "bottom":
        return SPIKE_MID
    return SPIKE_TIP if y < 2 else SPIKE if y < h - 1 else SPIKE_MID


def spike_base_paint(face, x, y, w, h):
    if face in ("top", "bottom"):
        return SPIKE_MID
    return SPIKE if y < h - 2 else SPIKE_MID


def frame_turn(n):
    """The (rx, ry) that turns a face looking -z to look along n (see the rotation signs in the docstring)."""
    return r2(-math.degrees(math.asin(n[1]))), r2(math.degrees(math.atan2(-n[0], -n[2])))


def spike_dirs():
    """Where the spikes stand: spread evenly over the ball (a golden-angle spiral), but not on the face, the fins or
    the tail. -> [unit vectors]"""
    keep, n = [], 108
    for k in range(n):
        y = 1 - 2 * (k + 0.5) / n
        r = math.sqrt(1 - y * y)
        a = k * math.pi * (3 - math.sqrt(5))
        d = (r * math.cos(a), y, r * math.sin(a))
        clear = (min(angle(d, EYE_DIR[s]) for s in (-1, 1)) > 27 and angle(d, MOUTH_DIR) > 22
                 and angle(d, (0, 0, -1)) > 24 and min(angle(d, FIN_DIR[s]) for s in (-1, 1)) > 22
                 and angle(d, TOP_DIR) > 17 and angle(d, BOT_DIR) > 17 and angle(d, TAIL_DIR) > 30)
        if clear:
            keep.append(d)
    return keep


SPIKES = spike_dirs()


def boss_puffer():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, CY, 0))
    for o, s in BALL:
        pbox(m, "body", o, s, puffer_skin)

    # ---- the eyes: turned to look out a little sideways; a heavy grumpy brow over each
    for s, side in ((-1, "r"), (1, "l")):
        n = EYE_DIR[s]
        r = surface(n)
        e = (n[0] * r, CY + n[1] * r, n[2] * r)
        rx, ry = frame_turn(n)
        m.bone(f"eyeframe_{side}", "body", e, rotation=(rx, ry, 0))
        m.bone(f"eye_{side}", f"eyeframe_{side}", e)
        m.box(f"eye_{side}", (e[0] - 5, e[1] - 5, e[2] - 2.5), (10, 10, 6), eye_paint)
        m.bone(f"pupil_{side}", f"eye_{side}", (e[0], e[1], e[2] - 2.5))
        m.box(f"pupil_{side}", (e[0] - 2, e[1] - 2.5, e[2] - 3.1), (4, 4.5, 0.8), pupil_paint)
        # (inner end lower: a cross look. +z turns the +x end down; the inner end of the right (-x) eye is its +x end)
        m.bone(f"brow_{side}", f"eyeframe_{side}", (e[0], e[1] + 5, e[2] - 2.5))
        m.box(f"brow_{side}", (e[0] - 6.5, e[1] + 3.2, e[2] - 4.2), (13, 5, 7), brow_paint,
              rotation=(-12, 0, -s * 16), pivot=(e[0], e[1] + 5, e[2] - 2.5))

    # ---- the little "o" mouth: two crossed boxes make a rounded pout; deep, so pushed out it leaves no gap
    r = surface(MOUTH_DIR)
    mo = (0.0, CY + MOUTH_DIR[1] * r, MOUTH_DIR[2] * r)
    rx, ry = frame_turn(MOUTH_DIR)
    m.bone("mouthframe", "body", mo, rotation=(rx, ry, 0))
    m.bone("lips", "mouthframe", (mo[0], mo[1], mo[2] - 1.5))
    for o, s in (((-4.5, mo[1] - 2.5, mo[2] - 3), (9, 5, 9)), ((-3, mo[1] - 4, mo[2] - 3), (6, 8, 9))):
        pbox(m, "lips", o, s, lips_paint(mo))

    # ---- fins: side fans, a top and a bottom fin leaning back, the tail fan (each a stepped fan of thin boxes)
    for s, side in ((-1, "r"), (1, "l")):
        r = surface(FIN_DIR[s])
        p = (s * (r - 1), CY - 1.5, 1.0)
        m.bone(f"fin_{side}", "body", p)
        for x_in, L, H in ((0, 5, 6), (4, 5, 9.5)):
            x0 = p[0] + x_in if s > 0 else p[0] - x_in - L
            m.box(f"fin_{side}", (x0, p[1] - H / 2, p[2] - 0.6), (L, H, 1.2), fan_paint("x"),
                  rotation=(0, -s * 25, 0), pivot=p)
    for name, n, sign in (("fin_top", TOP_DIR, 1), ("fin_bot", BOT_DIR, -1)):
        r = surface(n) - 1.5
        p = (0.0, CY + n[1] * r, n[2] * r)
        m.bone(name, "body", p)
        for up, L in ((0, 7), (5, 5)):
            H = 5 if up == 0 else 3.5
            y0 = p[1] - 1 + up if sign > 0 else p[1] + 1 - up - H
            m.box(name, (-0.6, y0, p[2] - 3 + up * 0.3), (1.2, H, L), fan_paint("y"),
                  rotation=(-sign * 32, 0, 0), pivot=p)
    tz = surface(TAIL_DIR) - 2
    m.bone("tail", "body", (0, CY, tz))
    pbox(m, "tail", (-3.5, CY - 4, tz - 2), (7, 8, 6), puffer_skin)
    for z0, H in ((tz + 3, 9), (tz + 6, 13), (tz + 9, 17)):
        m.box("tail", (-0.6, CY - H / 2, z0), (1.2, H, 3.5 if H < 17 else 3), fan_paint("y"))

    # ---- spikes: one bone each, its pivot at the spike's root (scale it: short, flat or standing out)
    spikes = []
    for k, d in enumerate(SPIKES):
        r = surface(d) - 2.2
        b = (r2(d[0] * r), r2(CY + d[1] * r), r2(d[2] * r))
        sd = unit((d[0], d[1], d[2] + 0.32))                 # (they lean back a little, as a fish's spines do)
        rx, rz = r2(math.degrees(math.asin(-sd[2]))), r2(math.degrees(math.atan2(sd[0], sd[1])))
        name = m.bone(f"spike{k}", "body", b)
        m.box(name, (b[0] - 1.5, b[1], b[2] - 1.5), (3, 6, 3), spike_base_paint, rotation=(rx, 0, rz), pivot=b)
        m.box(name, (b[0] - 0.75, b[1] + 6, b[2] - 0.75), (1.5, 5, 1.5), spike_paint, rotation=(rx, 0, rz), pivot=b)
        spikes.append((name, d))
    m.anims = puffer_anims(spikes)
    return m.done()


# ---------------------------------------------------------------- the pufferfish's moves
def oneshot(length, frames):
    """A hold-on-last-frame animation from {time: pose} (every pose names the same bones and channels)."""
    bones = {}
    for t in sorted(frames):
        for b, chans in frames[t].items():
            for ch, v in chans.items():
                bones.setdefault(b, {}).setdefault(ch, {})[str(round(float(t), 3))] = v
    return {"loop": "hold_on_last_frame", "animation_length": length, "bones": bones}


def neg(v):
    """Minus a number or a Molang expression."""
    return f"-({v})" if isinstance(v, str) else -v


def puffer_anims(spike_bones):
    t = "q.life_time"

    def sw(speed, amp, phase=0, base=0, tt=t):
        return f"{base} + math.sin({tt} * {speed} + {phase}) * {amp}"

    def pose(root=(0, 0, 0), root_rot=(0, 0, 0), body=1.0, body_rot=(0, 0, 0), eyes=1.0, look=(0, 0), look_l=None,
             brows=0, frown=0, lips_z=0, lips=(1, 1), fins=0, fin_droop=0, back_fins=0, tail=0, tail_x=0, spikes=0.5):
        """A whole pose. body: a number or (x, y, z) scale; look: the pupils' move (x, y), look_l for the left one
        if it differs; brows: the brows' move down (-) or up; frown: degrees more cross (+) or droopy (-);
        lips_z: lips pushed out (-); lips: (x, y) scale; fins: side fins swept back (+) degrees; spikes: a number
        or a function of the spike's number and direction."""
        bs = list(body) if isinstance(body, (tuple, list)) else [body] * 3
        ll = look_l if look_l is not None else look
        # (the right (-x) brow's inner end is its +x end, which +z turns down: the left one turns the other way;
        # the same for the side fins: +z dips the +x (left) fin down)
        p = {"root": {"position": list(root), "rotation": list(root_rot)},
             "body": {"scale": bs, "rotation": list(body_rot)},
             "eye_r": {"scale": [eyes] * 3}, "eye_l": {"scale": [eyes] * 3},
             "pupil_r": {"position": [look[0], look[1], 0]}, "pupil_l": {"position": [ll[0], ll[1], 0]},
             "brow_r": {"position": [0, brows, 0], "rotation": [0, 0, frown]},
             "brow_l": {"position": [0, brows, 0], "rotation": [0, 0, neg(frown)]},
             "lips": {"position": [0, 0, lips_z], "scale": [lips[0], lips[1], 1]},
             "fin_r": {"rotation": [0, fins, neg(fin_droop)]},
             "fin_l": {"rotation": [0, neg(fins), fin_droop]},
             "fin_top": {"rotation": [back_fins, 0, 0]}, "fin_bot": {"rotation": [neg(back_fins), 0, 0]},
             "tail": {"rotation": [tail_x, tail, 0]}}
        for k, (name, d) in enumerate(spike_bones):
            v = spikes(k, d) if callable(spikes) else spikes
            p[name] = {"scale": [v] * 3}
        return p

    # (a few named poses the moves start or end on)
    PUFF = 1.5
    puffed = dict(root=(0, 9, 0), body=PUFF, eyes=1.3, brows=1.2, frown=6, lips=(0.75, 0.75), fins=-15,
                  back_fins=-10, spikes=1.0)
    aim_end = dict(root=(0, 0, 1), root_rot=(-4, 0, 0), body=(1.15, 1.08, 1.12), eyes=1.08, brows=-1.2, frown=12,
                   lips_z=-3.5, lips=(0.8, 0.8), fins=-20, back_fins=-8, tail=0, spikes=0.75)

    A = {}
    # ---- swim: normal size, bobbing, fins fluttering, tail wagging, looking about
    A["swim"] = {"loop": True, "bones": pose(
        root=(0, sw(90, 1.5), 0), root_rot=(sw(90, 3, 90), sw(32, 7), sw(60, 2)),
        body=[sw(180, 0.015, 0, 1), sw(180, -0.012, 0, 1), sw(180, 0.015, 0, 1)],
        look=(sw(35, 1.6), sw(52, 0.7)), brows=sw(35, 0.3), frown=sw(23, 3, 0, 2),
        lips=(1, sw(220, 0.12, 0, 1)), fins=sw(560, 28, 0, 5), back_fins=sw(200, 6, 90),
        tail=sw(210, 18), spikes=0.62)}

    # ---- aim (0.9 s): shivers, cheeks swell, lips pushed out, spikes half out: "here come the spikes!"
    shiv = lambda a, sp=2600, ph=0: f"math.sin(q.anim_time * {sp} + {ph}) * {a}"
    shaky = dict(aim_end, root=(shiv(0.6), shiv(0.4, 2300, 50), 1), root_rot=(-4, 0, shiv(2.5, 2100, 30)))
    A["aim"] = oneshot(0.9, {
        0.0: pose(),
        0.3: pose(root=(0, 0, 1.5), root_rot=(-6, 0, 0), body=(1.1, 1.06, 1.08), eyes=1.06, brows=-1, frown=10,
                  lips_z=-2, lips=(0.85, 0.85), fins=-18, spikes=0.65),
        0.45: pose(**dict(shaky, fins=-26)),
        0.6: pose(**dict(shaky, fins=-14)),
        0.75: pose(**dict(shaky, fins=-26)),
        0.9: pose(**aim_end)})

    # ---- shoot (0.4 s): a sharp recoil backward and a squeeze, then back to its normal size
    A["shoot"] = oneshot(0.4, {
        0.0: pose(**aim_end),
        0.07: pose(root=(0, 0.5, 6), root_rot=(-9, 0, 0), body=(0.9, 0.95, 0.86), eyes=1.12, brows=0.8, frown=4,
                   lips_z=-4.5, lips=(1.35, 1.35), fins=30, back_fins=14, tail_x=-10, spikes=1.0),
        0.2: pose(root=(0, 0.3, 3), root_rot=(3, 0, 0), body=1.04, eyes=1.02, frown=6, lips_z=-1, lips=(1.05, 1.1),
                  fins=10, back_fins=4, spikes=0.6),
        0.4: pose(root=(0, 0, 1), frown=3, lips=(1, 1), fins=5, spikes=0.62)})

    # ---- puff (1.3 s): gulps and blows up in three jerks to 1.5x, spikes out, eyes bulging, wobbling
    def ripple(lo, hi, back_first=False):
        """Spikes part way between lo and hi: the front ones (or the back ones) first."""
        def f(k, d):
            w = clamp((d[2] + 1) / 2) if back_first else clamp((1 - d[2]) / 2)
            return r2(lo + (hi - lo) * (0.55 + 0.45 * w))
        return f
    def gulp(b, sp, **kw):
        """A gulp of water: the mouth wide open, the body taller for a moment."""
        return pose(body=b, lips=(1.3, 1.6), lips_z=-1, eyes=r2(1 + (b[0] - 1) * 0.6), spikes=sp, fins=-25, **kw)
    A["puff"] = oneshot(1.3, {
        0.0: pose(),
        0.12: gulp((0.96, 1.04, 0.96), 0.5, root=(0, 0, 0), brows=1, frown=-4),
        0.28: pose(root=(0, 2, 0), body=1.2, eyes=1.12, brows=1, frown=4, lips=(0.8, 0.8), fins=10, back_fins=-6,
                   spikes=ripple(0.5, 0.75)),
        0.42: gulp((1.17, 1.24, 1.17), ripple(0.5, 0.75), root=(0, 2, 0), brows=1, frown=-4),
        0.58: pose(root=(0, 4.5, 0), body=1.38, eyes=1.22, brows=1.2, frown=6, lips=(0.8, 0.8), fins=10, back_fins=-8,
                   spikes=ripple(0.75, 0.95)),
        0.72: gulp((1.35, 1.42, 1.35), ripple(0.75, 0.95), root=(0, 4.5, 0), brows=1.2, frown=-2),
        0.88: pose(**dict(puffed, body=1.56, eyes=1.38, root_rot=(0, 0, 7), fins=12)),
        1.0: pose(**dict(puffed, body=1.47, root_rot=(0, 0, -6), fins=-25)),
        1.12: pose(**dict(puffed, body=1.52, root_rot=(0, 0, 3.5), fins=8)),
        1.3: pose(**puffed)})

    # ---- burst (0.5 s): a sharp pop outward at 0.15 s (a ring of spikes flies off), then back to 1.5x
    A["burst"] = oneshot(0.5, {
        0.0: pose(**puffed),
        0.06: pose(**dict(puffed, body=1.46, eyes=1.25, spikes=0.85)),
        0.15: pose(**dict(puffed, root=(0, 9.5, 0), body=1.66, eyes=1.5, brows=2, frown=-2, lips=(1.3, 1.3),
                          fins=25, back_fins=16, spikes=1.18)),
        0.3: pose(**dict(puffed, body=1.47, eyes=1.25, spikes=0.95)),
        0.5: pose(**puffed)})

    # ---- bounce: fully puffed, tumbling forward over and over like a rolling ball, bouncing; angry eyes
    A["bounce"] = {"loop": True, "bones": pose(
        root=(0, f"9 + math.abs(math.sin({t} * 300)) * 9", 0), root_rot=(0, 0, sw(150, 5)),
        body=[sw(600, -0.04, 0, PUFF), sw(600, 0.05, 0, PUFF), sw(600, -0.04, 0, PUFF)],
        body_rot=(f"{t} * 300", 0, 0), eyes=1.3, look=(0, -0.6), brows=-1.8, frown=18,
        lips=(0.7, 0.7), fins=sw(900, 30), back_fins=sw(600, 10), tail=sw(800, 22), spikes=1.0)}

    # ---- tired: shrunk to 0.8x and saggy, spikes flat, eyes half shut and rolling, mouth hanging open, drifting
    # and slowly tipping from side to side
    A["tired"] = {"loop": True, "bones": pose(
        root=(sw(30, 2), sw(50, 1, 0, -5), sw(25, 1.5)), root_rot=(sw(50, 3, 90, 8), 0, sw(40, 14)),
        body=[sw(70, 0.02, 0, 0.92), sw(70, -0.03, 0, 0.68), sw(70, 0.02, 0, 0.88)],
        eyes=0.95, look=(f"math.sin({t} * 260) * 2.2", f"-0.8 + math.cos({t} * 260) * 1.6"),
        look_l=(f"-math.sin({t} * 260) * 2.2", f"-0.8 + math.cos({t} * 260) * 1.6"),
        brows=-4.8, frown=-24, lips_z=0.5, lips=(1.15, sw(60, 0.12, 0, 1.75)),
        fins=sw(40, 6, 0, 10), fin_droop=28, back_fins=sw(45, 4, 0, -12), tail=sw(55, 8), tail_x=-14,
        spikes=0.3)}
    return A


# ================================================================ boss_shot: a pufferfish spike / a haunted cannonball
SHOT_Y = 4.0
IRON = (62, 64, 72, 255)
IRON_L = (98, 102, 112, 255)
IRON_D = (40, 42, 48, 255)
RUST = (120, 76, 44, 255)
GHOST = (150, 255, 176)
GHOST_D = (96, 214, 140)


def shot_spike_paint(face, X, Y, Z, i, j):
    """Cream, the dark point at the -z end, a darker broken-off root at the back."""
    if Z < -4.0:
        return SPIKE_TIP if Z < -5.0 or face == "front" else mix(SPIKE_TIP, SPIKE_MID, 0.5)
    if face == "back":
        return SPIKE_MID
    if face == "bottom":
        return mix(SPIKE, SPIKE_MID, 0.5)
    return SPIKE if hashed(i, j, int(Z * 2) + 40) > 8 else mix(SPIKE, SPIKE_MID, 0.5)


CRACK_A = unit((0.55, 0.7, 0.45))                  # the crack runs round the ball across this axis (zigzagging)
CRACK_B = unit((0.8, -0.6, 0.0))
CRACK_C = tuple(CRACK_A[(i + 1) % 3] * CRACK_B[(i + 2) % 3] - CRACK_A[(i + 2) % 3] * CRACK_B[(i + 1) % 3] for i in range(3))


def cannon_paint(face, X, Y, Z, i, j):
    """Old iron, lighter on top, a few rust speckles, and one faint ghostly green crack zigzagging round it."""
    y = Y - SHOT_Y
    d = unit((X, y, Z)) if abs(X) + abs(y) + abs(Z) > 0 else (0, 1, 0)
    dot = lambda v: sum(p * q for p, q in zip(d, v))
    phi = math.atan2(dot(CRACK_B), dot(CRACK_C))
    k = abs(dot(CRACK_A) - 0.13 * math.sin(phi * 5))
    if k < 0.07 and math.sin(phi * 1.5 + 0.4) > -0.6:   # (the crack doesn't go all the way round)
        return G(GHOST)
    if k < 0.14 and math.sin(phi * 1.5 + 0.4) > -0.5:
        return G(GHOST_D) if (i + j) % 2 else shade(IRON_D, -8)
    h = hashed(i, j, int(X * 2) + 50, int(Y * 2), int(Z * 2) + 50)
    if h < 2:
        return G(GHOST_D)                               # a ghostly spark or two
    if h < 9:
        return RUST
    base = IRON_L if y > 2.6 else IRON_D if y < -2.6 else IRON
    return shade(base, -10) if h > 90 else base


def boss_shot():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    m.bone("pitch", "root", (0, SHOT_Y, 0))
    c = SHOT_Y
    m.bone("spike", "pitch", (0, c, 0))
    for o, s in (((-1.5, c - 1.5, 3.0), (3, 3, 4)), ((-1, c - 1, -2.0), (2, 2, 5)),
                 ((-0.5, c - 0.5, -7.0), (1, 1, 5))):
        pbox(m, "spike", o, s, shot_spike_paint)
    m.bone("ball", "pitch", (0, c, 0))
    ball = []                                       # (five slices, each a rounded octagon: round from every side)
    for y0, y1 in ((-1.5, 1.5), (1.5, 3.3), (-3.3, -1.5), (3.3, 4.5), (-4.5, -3.3)):
        mid = 0 if y0 < 0 < y1 else (abs(y0) + abs(y1)) / 2
        rho = math.sqrt(4.5 ** 2 - mid ** 2) * 1.06
        for th in (25, 45, 65):
            hx, hz = round(rho * math.cos(math.radians(th)) * 4) / 4, round(rho * math.sin(math.radians(th)) * 4) / 4
            ball.append(((-hx, c + y0, -hz), (2 * hx, y1 - y0, 2 * hz)))
    for o, s in ball:
        pbox(m, "ball", o, s, cannon_paint)
    t = "q.life_time"
    m.anims = {
        "spike": {"loop": True, "bones": {"spike": {"rotation": [0, 0, f"{t} * 240"], "scale": [1, 1, 1]},
                                          "ball": {"rotation": [0, 0, 0], "scale": [0, 0, 0]}}},
        "ball": {"loop": True, "bones": {"spike": {"rotation": [0, 0, 0], "scale": [0, 0, 0]},
                                         "ball": {"rotation": [f"{t} * 260", f"{t} * 140", 0], "scale": [1, 1, 1]}}}}
    return m.done()


# ================================================================ boss_wisp: a ghost-fish wisp
WISP = (176, 255, 196)
WISP_D = (112, 226, 152)
WISP_L = (228, 255, 234)
HOLE = (16, 44, 32, 255)


RIB = (52, 126, 84, 255)


def wisp_paint(face, X, Y, Z, i, j):
    """Pale glowing green, brighter on top: big dark eye holes (a glowing dot in each) and a mouth line on the
    head's sides, dim rib lines along the body, a spine down its back."""
    side = face in ("side_a", "side_b")
    if side and -3.6 < Z < -1.4 and 8.0 < Y < 10.6:
        return G(WISP_L) if (-2.6 < Z < -1.6 and 9.2 < Y < 10.2) else HOLE      # the eye holes
    if side and Z < -3.6 and 6.0 < Y < 6.9:
        return HOLE                                                              # the mouth
    if side and -0.5 < Z < 3.0 and Y < 10.5:
        return G(WISP_L) if i % 2 == 0 else RIB                                  # ribs, dim gaps between
    if face == "top":
        return G(WISP_D) if abs(X) < 0.5 and Z > -2 else G(WISP_L)              # (the spine)
    if face == "bottom":
        return G(WISP_D)
    return G(WISP_D) if hashed(i, j, int(Z * 2) + 30, int(Y * 2)) < 10 else G(WISP)


def wisp_fin_paint(face, X, Y, Z, i, j):
    """A wavy ghost-flame fin: pale stripes along it."""
    return G(WISP_L) if (int(Y * 2) + int(Z * 2)) % 4 == 0 else G(WISP)


def boss_wisp():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 8, 0))
    pbox(m, "body", (-1.5, 5.5, -6), (3, 4, 1.5), wisp_paint)              # the snout
    pbox(m, "body", (-2.5, 4.5, -4.5), (5, 7.5, 4), wisp_paint)            # the head (a little skull)
    pbox(m, "body", (-2, 5, -0.5), (4, 6.5, 3.5), wisp_paint)              # the ribcage
    pbox(m, "body", (-0.5, 12, -3), (1, 2, 4), wisp_fin_paint)            # a flickering flame crest
    pbox(m, "body", (-0.5, 14, -1.5), (1, 1.5, 2), wisp_fin_paint)
    for s in (-1, 1):                                                      # little side fins
        x0 = 2 if s > 0 else -4.5
        pbox(m, "body", (x0, 6, 0), (2.5, 0.6, 2.5), wisp_fin_paint, rotation=(0, -s * 20, s * 25),
             pivot=(2 * s, 6.3, 0))
    m.bone("tail1", "body", (0, 8, 3))
    pbox(m, "tail1", (-1.25, 6.5, 2.5), (2.5, 3, 3), wisp_paint)
    m.bone("tail2", "tail1", (0, 8, 5.5))
    pbox(m, "tail2", (-0.5, 4.5, 5), (1, 7, 2.5), wisp_fin_paint)
    pbox(m, "tail2", (-0.5, 3.5, 7.5), (1, 4, 1.2), wisp_fin_paint, rotation=(25, 0, 0), pivot=(0, 7.5, 7.5))
    pbox(m, "tail2", (-0.5, 8.5, 7.5), (1, 4, 1.2), wisp_fin_paint, rotation=(-25, 0, 0), pivot=(0, 8.5, 7.5))
    t = "q.life_time"
    flick = f"1 + math.sin({t} * 700) * 0.035 + math.sin({t} * 1130) * 0.025"
    m.anims = {
        "float": {"loop": True, "bones": {
            "root": {"position": [0, f"math.sin({t} * 160) * 1.2", 0], "rotation": [0, f"math.sin({t} * 60) * 8", 0]},
            "body": {"scale": [flick, flick, flick], "rotation": [f"math.sin({t} * 160 + 90) * 5", 0, 0]},
            "tail1": {"rotation": [0, f"math.sin({t} * 400) * 18", 0]},
            "tail2": {"rotation": [0, f"math.sin({t} * 400 - 70) * 26", 0]}}},
        "pop": oneshot(0.3, {
            0.0: {"root": {"position": [0, 0, 0], "rotation": [0, 0, 0]}, "body": {"scale": [1, 1, 1], "rotation": [0, 0, 0]},
                  "tail1": {"rotation": [0, 0, 0]}, "tail2": {"rotation": [0, 0, 0]}},
            0.12: {"root": {"position": [0, 1, 0], "rotation": [0, 0, 0]}, "body": {"scale": [1.4, 1.4, 1.4], "rotation": [-8, 0, 0]},
                   "tail1": {"rotation": [0, 20, 0]}, "tail2": {"rotation": [0, -30, 0]}},
            0.3: {"root": {"position": [0, 2, 0], "rotation": [0, 0, 0]}, "body": {"scale": [0, 0, 0], "rotation": [0, 0, 0]},
                  "tail1": {"rotation": [0, 0, 0]}, "tail2": {"rotation": [0, 0, 0]}}})}
    return m.done()


MODELS = {"boss_puffer": boss_puffer, "boss_shot": boss_shot, "boss_wisp": boss_wisp}
GLOW = {"boss_puffer": False, "boss_shot": True, "boss_wisp": True}
TEXTURE_WIDTH = {"boss_puffer": 256, "boss_shot": 64, "boss_wisp": 64}
