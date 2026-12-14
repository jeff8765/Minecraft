"""Blocky models of the sea-floor creatures and drifters (crabs, shells, starfish, jellyfish and other oddities),
drawn by code from their colours in catches.py. Same rules as dive_models.py (read its docstring first): sizes in
model pixels (16 = one block), the head points to -z, y = 0 is the creature's bottom (for crawlers: where their
feet or shell touch the sea floor), and a bone with a rest `rotation` is never animated (its child is).

    model = MODELS["crab"](colours)   -> {"bones": [...], "anims": {...}}
    INFO["crab"]                      -> how it lives: box, speed, crawler, glow, small, group, most

Glow models (INFO glow=True) use the entity_emissive material: their glowing pixels have alpha GLOW_ALPHA and every
other pixel is fully opaque. The others never use GLOW_ALPHA (it would be a hole there).

Turned boxes, as in dive_models.py: +x tips a box's top toward the head (-z), so a box lying along -z with a
NEGATIVE x lifts its front end; +y swings a box lying along +x toward -z; +z tips a box on the +x side down.
"""
import math

from .common import hexc, shade
from . import dive_models as dm
from .dive_models import Model, GLOW_ALPHA, INK, WHITE, flat, fin, wave

BLACK = hexc("1b1b1b")


# ---------------------------------------------------------------- painters
def glow(c):
    """The same colour, glowing (only in glow models)."""
    return (c[0], c[1], c[2], GLOW_ALPHA)


def solid(c):
    return (c[0], c[1], c[2], 255)


def front_end(face, x, w):
    """Is this side pixel in the front (head) column of its box?"""
    return dm.front_of(face, x, w) == 0


def hashed(*v):
    """A steady 'random' number 0..99 from some numbers (for speckles that don't change between runs)."""
    h = 2166136261
    for k in v:
        h = ((h ^ (int(k) & 0xffff)) * 16777619) & 0xffffffff
    return h % 100


def where(origin, size, fn):
    """A painter that hands fn the MODEL position of each pixel: fn(face, X, Y, Z, i, j) -> colour, where i, j are
    the pixel's column and row on that face (for speckles). Patterns that run across several boxes line up.
    (x on the top, bottom, front and back faces may come out mirrored in the game: keep such patterns symmetric.)"""
    ox, oy, oz = origin
    sx, sy, sz = size

    def paint(face, x, y, w, h):
        u, v = (x + 0.5) / w, (y + 0.5) / h
        if face == "top":
            X, Y, Z = ox + u * sx, oy + sy, oz + v * sz
        elif face == "bottom":
            X, Y, Z = ox + u * sx, oy, oz + v * sz
        elif face == "front":
            X, Y, Z = ox + u * sx, oy + sy - v * sy, oz
        elif face == "back":
            X, Y, Z = ox + sx - u * sx, oy + sy - v * sy, oz + sz
        elif face == "side_a":
            X, Y, Z = ox + sx, oy + sy - v * sy, oz + (1 - u) * sz
        else:
            X, Y, Z = ox, oy + sy - v * sy, oz + u * sz
        return fn(face, X, Y, Z, x, y)
    return paint


def wbox(m, bone, origin, size, fn, rotation=None, pivot=None):
    """A box painted with a where() painter."""
    m.box(bone, origin, size, where(origin, size, fn), rotation=rotation, pivot=pivot)


def sparkle(model, every=17):
    """A few bright pixels on the top faces (shiny catches: the golden lobster, Neptune's crown)."""
    for b in model["bones"]:
        for cu in b["cubes"]:
            old = cu["paint"]

            def paint(face, x, y, w, h, old=old):
                col = old(face, x, y, w, h)
                if face in ("top", "front", "side_a", "side_b") and col[3] == 255 and hashed(x, y, w, h, len(face)) % every == 0:
                    return (255, 252, 220, 255)
                return col
            cu["paint"] = paint
    return model


def rescale(model, s):
    """A finished model (what Model.done() returns) made s times as big."""
    for b in model["bones"]:
        b["pivot"] = [round(v * s, 3) for v in b["pivot"]]
        for cu in b["cubes"]:
            for k in ("origin", "size", "pivot"):
                if k in cu:
                    cu[k] = [round(v * s, 3) for v in cu[k]]
    for anim in model["anims"].values():
        for bone in anim.values():
            if "position" in bone:
                bone["position"] = [f"({v}) * {s}" if isinstance(v, str) else v * s for v in bone["position"]]
    return model


# ---------------------------------------------------------------- building blocks
def leg(m, parent, name, side, hip, yaw, up_len, up_ang, thick, paint_up, paint_low, low_ang=20.0, foot_y=0.0):
    """A jointed leg on the +x (side 1) or -x (side -1) side: an upper part going out and up from the hip, a lower
    part from the knee down to the floor (foot_y). yaw fans it forward (+) or back (-) on the +x side (mirror it for
    -x). Returns the moving bone's name (animate that one; `name` only holds the fan turn)."""
    hx, hy, hz = hip
    t = thick
    m.bone(name, parent, hip, rotation=(0, yaw, 0) if yaw else None)
    mv = m.bone(name + "_m", name, hip)
    x0 = hx if side > 0 else hx - up_len
    m.box(mv, (x0, hy - t / 2, hz - t / 2), (up_len, t, t), paint_up, rotation=(0, 0, -side * up_ang), pivot=(hx, hy, hz))
    a = math.radians(up_ang)
    kx, ky = hx + side * up_len * math.cos(a), hy + up_len * math.sin(a)
    b = math.radians(low_ang)
    L = (ky - foot_y) / math.cos(b)
    m.box(mv, (kx - t / 2, ky - L, hz - t / 2), (t, L, t), paint_low, rotation=(0, 0, -side * low_ang), pivot=(kx, ky, hz))
    return mv


def chain(m, parent, name, pivot, segs, paints, way="down"):
    """A bendy thing (tentacle, tendril) made of segments, each on its own bone. segs: [(length, (w, h) or t,
    rest turn (rx, ry, rz))]: the rest turn bends the chain at that joint (it goes on a holding bone). way: "down"
    (hangs down) or "fwd" (lies along -z). paints: one painter, or one per segment. Returns the moving bones."""
    moving = []
    px, py, pz = pivot
    prev = parent
    for j, (L, t, turn) in enumerate(segs):
        tw, th = (t, t) if not isinstance(t, tuple) else t
        hold = m.bone(f"{name}_{j}", prev, (px, py, pz), rotation=turn if any(turn) else None)
        mv = m.bone(f"{name}_{j}m", hold, (px, py, pz))
        paint = paints[j] if isinstance(paints, (list, tuple)) else paints
        if way == "down":
            m.box(mv, (px - tw / 2, py - L, pz - th / 2), (tw, L, th), paint)
            py -= L
        else:
            m.box(mv, (px - tw / 2, py - th / 2, pz - L), (tw, th, L), paint)
            pz -= L
        moving.append(mv)
        prev = mv
    return moving


# ---------------------------------------------------------------- crabs
def crab(c, scale=1.0, paddles=False):
    """A crab: a wide shell on jointed legs (long=True: long spidery legs, high up), two claws in front, eyes on
    stalks; spikes=True: pale spikes on its shell; crown + jewel: a golden crown on its shell (Neptune's crab)."""
    body, dark, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c.get("eye", "1b1b1b"))
    long_, spikes = c.get("long"), c.get("spikes")
    spider = c.get("spider")             # a spider crab: a small, narrow shell high up on very long, thin legs
    W, D = (7, 8) if spider else (10, 8) if long_ else (10, 7)
    hb = 6.0 if spider else 3.2 if long_ else 1.4           # how high the shell's underside is
    spots = hexc(c["spots"]) if c.get("spots") else None    # pale blotches (the Japanese spider crab)
    H = 3.0
    light = shade(body, 22)

    def shell(face, X, Y, Z, i, j):
        if face == "bottom":
            return dark
        if face == "top":
            if spots and hashed(i + 3, j + 5) < 22:
                return spots
            if hashed(i, j) < 10:
                return shade(body, -16)
            return light if abs(X) < W * 0.22 and Z < 0 else body
        if face == "front" and Y < hb + 1.0 and abs(X) < 2.2:
            return dark                                      # the mouth
        if Y < hb + 0.6:
            return shade(body, -22)                          # the rim underneath
        return body

    m = Model()
    m.bone("body", None, (0, hb + 1.5, 0))
    wbox(m, "body", (-W / 2, hb, -D / 2), (W, H, D), shell)
    wbox(m, "body", (-(W - 2.5) / 2, hb + H, -(D - 2) / 2), (W - 2.5, 1, D - 2), shell)
    for s in (-1, 1):                                         # eyes on stalks
        m.box("body", (s * 1.4 - 0.3, hb + H, -D / 2 + 0.4), (0.6, 1.6, 0.6), flat(dark))
        m.box("body", (s * 1.4 - 0.5, hb + H + 1.6, -D / 2 + 0.2), (1, 1, 1), flat(eye))
    anims = {"body": {"position": [0, wave(90, 0.15), 0]}}
    if spikes:
        spike = lambda face, x, y, w, h: shade(body, 70) if y < 1 or face == "top" else shade(body, 40)
        for k, (sx, sz) in enumerate(((-2.5, -1.5), (0, -2), (2.5, -1.5), (-2, 1), (2, 1), (0, 1.8), (-4, 0), (4, 0))):
            sx *= W / 10                                      # (a narrow shell: the spikes move in with it)
            m.box("body", (sx - 0.4, hb + H + (1 if abs(sx) < W * 0.3 else 0), sz - 0.4), (0.8, 1.2, 0.8), spike)
    if c.get("crown"):
        gold, jewel = hexc(c["crown"]), hexc(c.get("jewel", "ff3a5a"))
        top = hb + H + 1
        def gp(face, x, y, w, h):
            if face in ("front", "back", "side_a", "side_b") and y == h - 1:
                return shade(gold, -40)
            return (255, 252, 220, 255) if (x * 3 + y * 5 + len(face)) % 7 == 0 else gold
        m.box("body", (-2.75, top, -2.25), (5.5, 1.5, 4.5), gp)
        for px_, pz_ in ((-2.75, -2.25), (1.55, -2.25), (-2.75, 1.05), (1.55, 1.05), (-0.6, -2.25)):
            m.box("body", (px_, top + 1.5, pz_), (1.2, 1.6 if px_ == -0.6 else 1.2, 1.2), gp)
        m.box("body", (-0.7, top + 0.2, -2.65), (1.4, 1.1, 0.4), flat(jewel))        # the jewel in front
        m.box("body", (-0.5, top + 3.1, -2.15), (1, 1, 1), flat(jewel))             # and one on the top point
    # claws: an arm from each front corner going forward and out, a big pincer turned in toward the middle, its
    # upper finger snapping open and shut
    pal = lambda face, x, y, w, h: dark if face == "bottom" else light if face == "top" and (x + y) % 3 == 0 else body
    tip = lambda face, x, y, w, h: dark if (face == "front" or (face != "back" and (x == 0 if face == "side_b" else
                                                                                   x == w - 1 if face == "side_a" else y == 0))) else body
    for s in (-1, 1):
        n = "claw_r" if s > 0 else "claw_l"
        px_, py_, pz_ = s * (W / 2 - 1.5), hb + 1.4, -D / 2 + 0.5
        m.bone(n, "body", (px_, py_, pz_))
        La, ang = (4.6, 30) if spider else (3.4, 42)       # a spider crab's claws are long and slim
        m.box(n, (px_ - 0.7, py_ - 0.7, pz_ - La), (1.4, 1.4, La), flat(shade(body, -10)), rotation=(0, -s * ang, 0),
              pivot=(px_, py_, pz_))
        ex, ey, ez = px_ + s * La * math.sin(math.radians(ang)), py_ + 0.4, pz_ - La * math.cos(math.radians(ang))
        hold = m.bone(n + "_turn", n, (ex, ey, ez), rotation=(0, s * 28, 0))
        if spider:
            m.box(hold, (ex - 1.0, ey - 0.9, ez - 3.0), (2.0, 1.8, 3.4), pal)                  # the palm
            m.box(hold, (ex - 0.5, ey - 0.9, ez - 5.4), (1.0, 0.8, 2.4), tip)                  # the lower, fixed finger
        else:
            m.box(hold, (ex - 1.7, ey - 1.4, ez - 3.2), (3.4, 2.8, 3.8), pal)                    # the palm
            m.box(hold, (ex - 0.75, ey - 1.4, ez - 5.6), (1.5, 1.1, 2.4), tip)                 # the lower, fixed finger
        f = "pinch_r" if s > 0 else "pinch_l"
        m.bone(f, hold, (ex, ey + (0.8 if spider else 1.2), ez - 3.2))
        if spider:
            m.box(f, (ex - 0.5, ey + 0.1, ez - 5.4), (1.0, 0.8, 2.4), tip)                    # the upper finger: it snaps
        else:
            m.box(f, (ex - 0.75, ey + 0.2, ez - 5.6), (1.5, 1.1, 2.4), tip)                   # the upper finger: it snaps
        anims[n] = {"rotation": [wave(70, 3, 50 * s), f"{s} * ({wave(55, 5, 0)})", 0]}
        anims[f] = {"rotation": [wave(140, 9, 30 * s, -9), 0, 0]}
    # legs: four each side
    if spider:
        up_len, up_ang, thick, low_ang = 9.0, 30, 0.7, 30
    elif long_:
        up_len, up_ang, thick, low_ang = 6.0, 32, 0.9, 24
    else:
        up_len, up_ang, thick, low_ang = 3.4, 25, 1.0, 22
    upper = lambda face, x, y, w, h: shade(body, -12)
    lower = lambda face, x, y, w, h: dark if (face in ("side_a", "side_b", "front", "back") and y >= h - 1) else shade(body, -28)
    for s in (-1, 1):
        for i in range(4):
            z = -D / 2 + 1.3 + i * (D - 2.6) / 3
            yaw = s * ((34, 12, -12, -34) if spider else (22, 7, -8, -24))[i]
            mv = leg(m, "body", f"leg{'r' if s > 0 else 'l'}{i}", s, (s * (W / 2 - 0.6), hb + 1.1, z), yaw, up_len, up_ang,
                     thick, upper, lower, low_ang)
            ph = i * 90 + (0 if s > 0 else 45)
            anims[mv] = {"rotation": [0, wave(110, 5, ph), f"{s} * ({wave(110, 2, ph + 90, -2)})"]}
            if paddles and i == 3:     # the blue crab's back legs end in flat paddles
                a = math.radians(up_ang)
                kx = s * (W / 2 - 0.6) + s * up_len * math.cos(a)
                m.box(mv, (kx + s * 1.2 - 0.9, 0.0, z - 0.1), (1.8, 0.4, 1.5), flat(dark))
    m.anims = {"walk": anims}
    out = m.done(scale)
    return sparkle(out, 11) if c.get("shine") else out


# ---------------------------------------------------------------- hermit crab
def hermit_crab(c):
    shell_c, swirl, body = hexc(c["shell"]), hexc(c["swirl"]), hexc(c["body"])
    legc = shade(body, -50)

    def shell(face, X, Y, Z, i, j):
        if face == "front" and Z < -0.5 and Y < 5.6 and abs(X) < 2.2:
            return shade(swirl, -70)                         # the dark opening
        if face == "bottom":
            return shade(shell_c, -20)
        band = (Y * 0.9 + Z * 0.7 + X * 0.25) % 3.2
        return swirl if band < 1.0 else shade(shell_c, 12) if band > 2.6 else shell_c

    m = Model()
    m.bone("body", None, (0, 2, 0))
    m.bone("shell", "body", (0, 2, 0))
    # a big round whorl, and the spire coiling off backwards and up
    wbox(m, "shell", (-3.2, 0.5, -1), (6.4, 5.6, 6.2), shell)
    wbox(m, "shell", (-2.0, 3.4, 4.6), (4.8, 4.0, 3.4), shell)
    wbox(m, "shell", (-1.0, 5.4, 7.4), (3.4, 3.0, 2.6), shell)
    wbox(m, "shell", (-0.1, 6.6, 9.4), (1.9, 2.0, 1.8), shell)
    wbox(m, "shell", (0.4, 7.4, 10.8), (1.0, 1.2, 1.0), shell)
    # the crab, poking out of the front
    bp = lambda face, x, y, w, h: shade(body, -25) if face == "bottom" else body
    m.box("body", (-1.8, 0.9, -3.0), (3.6, 2.4, 2.4), bp)
    for s in (-1, 1):
        m.box("body", (s * 0.8 - 0.3, 3.3, -2.8), (0.6, 1.3, 0.6), flat(body))
        m.box("body", (s * 0.8 - 0.45, 4.6, -2.95), (0.9, 0.9, 0.9), flat(INK))
    anims = {"body": {"position": [0, wave(100, 0.15), 0]}}
    # a big claw on the left, a little one on the right
    for s, big in ((-1, True), (1, False)):
        n = "claw_l" if s < 0 else "claw_r"
        m.bone(n, "body", (s * 1.2, 1.6, -3))
        if big:
            m.box(n, (-2.4, 0.4, -5.6), (2.4, 2.2, 2.8), bp)
            m.box(n, (-2.4, 0.6, -6.6), (1, 1.4, 1), flat(shade(body, -30)))
        else:
            m.box(n, (0.5, 0.6, -4.8), (1.4, 1.3, 1.9), bp)
        anims[n] = {"rotation": [wave(80, 6, 0 if big else 90, -2), 0, 0]}
    for s in (-1, 1):
        for i in range(2):
            mv = leg(m, "body", f"leg{'r' if s > 0 else 'l'}{i}", s, (s * 1.6, 1.6, -2.4 + i * 1.2), s * (15, -10)[i],
                     1.8, 20, 0.6, flat(legc), flat(legc), 18)
            anims[mv] = {"rotation": [0, wave(130, 6, i * 120 + s * 45), 0]}
    m.anims = {"walk": anims}
    return m.done(0.85)


# ---------------------------------------------------------------- shrimp (swims) and pistol shrimp (one giant claw)
def shrimp_model(c, pistol=False):
    body, dark = hexc(c["body"]), hexc(c["dark"])
    claw_c = hexc(c.get("claw", c["body"]))

    def seg(face, X, Y, Z, i, j):
        if face == "bottom":
            return shade(body, 18)
        if face == "top" and int((Z + 10) * 1.0) % 2 == 0:
            return dark
        if face in ("side_a", "side_b") and int(Z + 10) % 2 == 0 and Y > 1.2:
            return dark                                      # the stripes across its back
        return body

    m = Model()
    m.bone("body", None, (0, 2, 0))
    wbox(m, "body", (-1.25, 1.0, -4), (2.5, 2.6, 4), seg)                   # head and carapace
    m.box("body", (-0.25, 2.8, -5.8), (0.5, 0.5, 2.0), flat(dark))          # the pointy nose
    for s in (-1, 1):
        m.box("body", (s * 1.25 - 0.4, 2.5, -3.9), (0.8, 0.8, 0.8), flat(INK))
    anims = {}
    # long feelers
    m.bone("feelers", "body", (0, 3, -3.5))
    for s in (-1, 1):
        m.box("feelers", (s * 0.6 - 0.15, 2.85, -11.5), (0.3, 0.3, 8), flat(dark), rotation=(-20, -s * 14, 0),
              pivot=(s * 0.6, 3, -3.5))
    anims["feelers"] = {"rotation": [wave(200, 5), wave(150, 6, 40), 0]}
    # little legs underneath
    m.bone("legs", "body", (0, 1, -2))
    for k in range(4):
        for s in (-1, 1):
            m.box("legs", (s * 0.8 - 0.2, 0, -3.6 + k * 0.9), (0.4, 1.1, 0.4), flat(dark))
    anims["legs"] = {"rotation": [wave(300 if not pistol else 160, 10), 0, 0]}
    # the tail: four segments, getting smaller and lower, and the fan
    m.bone("tail", "body", (0, 2.2, 0))
    for k, (w, h, l, y) in enumerate(((2.3, 2.4, 1.7, 1.0), (2.0, 2.1, 1.6, 0.8), (1.7, 1.8, 1.5, 0.6), (1.3, 1.4, 1.3, 0.5))):
        z = sum((1.7, 1.6, 1.5, 1.3)[:k])
        wbox(m, "tail", (-w / 2, y, z), (w, h, l), seg)
    m.box("tail", (-1.6, 0.4, 6.1), (3.2, 0.4, 1.8), fin(dark))
    anims["tail"] = {"rotation": [wave(160 if not pistol else 90, 7, 0, 3), 0, 0]}
    if pistol:
        # one GIANT snapping claw on the right, a tiny one on the left
        m.bone("claw", "body", (1.2, 1.8, -3.5))
        m.box("claw", (0.9, 1.4, -6.0), (0.8, 0.8, 2.6), flat(claw_c))

        def cp(face, x, y, w, h):
            if face == "bottom" or (face not in ("top", "bottom") and y == h - 1):
                return shade(claw_c, -35)
            return shade(claw_c, 25) if face == "top" and (x + y) % 3 == 0 else claw_c
        tipp = lambda face, x, y, w, h: dark if face == "front" or (face in ("side_a", "side_b") and front_end(face, x, w)) else claw_c
        m.box("claw", (0.3, 0.8, -10.0), (3.6, 3.0, 4.2), cp)                      # the giant claw
        m.box("claw", (1.1, 0.8, -12.4), (2.0, 1.2, 2.4), tipp)                    # its lower finger
        m.bone("snap", "claw", (2.1, 3.8, -10.0))
        m.box("snap", (1.0, 2.4, -12.6), (2.2, 1.4, 2.8), tipp)                   # the snapper, on top
        m.box("body", (-1.6, 1.2, -5.0), (0.6, 0.6, 1.6), flat(body))
        anims["claw"] = {"rotation": [wave(60, 3), wave(45, 4), 0]}
        anims["snap"] = {"rotation": [f"math.max(0, {wave(240, 18)})", 0, 0]}
    m.anims = {"swim": anims}
    return m.done(0.85 if not pistol else 0.7)


# ---------------------------------------------------------------- starfish
def starfish_model(c, stars=False):
    body, dark, dots = hexc(c["body"]), hexc(c["dark"]), hexc(c["dots"])
    dot_c = glow(dots) if stars else dots

    def skin(face, X, Y, Z, i, j):
        if face == "bottom":
            return shade(body, 25)
        if face == "top":
            if abs(X) < 0.5 and int(-Z) % 2 == 0 and 2 < -Z < 8:
                return dot_c                                  # a row of dots down each arm
            if stars and hashed(i, j, int(X * 3), int(Z * 3)) < 6:
                return glow(WHITE)
            return body
        return shade(body, -25) if not stars else dark

    m = Model()
    m.bone("body", None, (0, 1, 0))
    wbox(m, "body", (-2.5, 0, -2.5), (5, 1.6, 5), skin)
    wbox(m, "body", (-1.5, 1.6, -1.5), (3, 0.5, 3),
         lambda face, X, Y, Z, i, j: dot_c if face == "top" and i == 1 and j == 1 else skin(face, X, Y, Z, i, j))
    anims = {}
    for k in range(5):
        m.bone(f"arm{k}", "body", (0, 0, 0), rotation=(0, 72 * k, 0) if k else None)
        a = m.bone(f"arm{k}a", f"arm{k}", (0, 0.2, -2))
        wbox(m, a, (-1.4, 0, -6), (2.8, 1.4, 4), skin)
        wbox(m, a, (-0.9, 0, -8.4), (1.8, 1.0, 2.4), skin)
        wbox(m, a, (-0.45, 0, -9.4), (0.9, 0.7, 1.0), skin)
        anims[a] = {"rotation": [wave(40, 3, k * 72, -3), 0, 0]}
    m.anims = {"crawl": anims}
    return m.done(0.85)


# ---------------------------------------------------------------- shells
def ridged(body, dark, hinge_z, light=None):
    """Clam skin: growth ridges in rings round the hinge (top), lines along the sides."""
    light = light or shade(body, 20)

    def paint(face, X, Y, Z, i, j):
        if face == "top" or face == "bottom":
            d = math.hypot(X * 0.9, Z - hinge_z)
            r = int(d * 1.2)
            return dark if r % 3 == 0 else light if r % 3 == 1 and d < 3 else body
        return dark if j % 2 == 1 and face != "front" else body
    return paint


def clam(c):
    body, dark = hexc(c["body"]), hexc(c["dark"])
    skin = ridged(body, dark, 3.5)
    seam = lambda face, X, Y, Z, i, j: shade(dark, -40) if face != "top" and face != "bottom" and (
        (j == 0 and i % 3) or (j == 1 and i % 3 == 0)) else skin(face, X, Y, Z, i, j)
    m = Model()
    m.bone("body", None, (0, 2, 0))
    wbox(m, "body", (-3, 0, -2.5), (6, 1, 4.5), skin)
    wbox(m, "body", (-4.5, 1, -2.6), (9, 1.5, 5.2), skin)          # (two crossed boxes: a rounder shell)
    wbox(m, "body", (-3.4, 1.1, -3.6), (6.8, 1.3, 7.2), skin)
    m.bone("lid", "body", (0, 2.5, 3.5))
    wbox(m, "lid", (-4.5, 2.5, -2.6), (9, 1.5, 5.2), seam)
    wbox(m, "lid", (-3.4, 2.6, -3.6), (6.8, 1.3, 7.2), seam)
    wbox(m, "lid", (-3, 4, -2.5), (6, 1, 4.5), skin)
    wbox(m, "lid", (-1.5, 5, 0.5), (3, 0.6, 2.5), skin)                     # the bump by the hinge
    m.anims = {"breathe": {"lid": {"rotation": [wave(30, 1.5, 0, -1.5), 0, 0]}}}
    return m.done(0.9)


def pearl_clam(c):
    body, dark, inside, pearl = hexc(c["body"]), hexc(c["dark"]), hexc(c["inside"]), hexc(c["pearl"])
    skin = ridged(body, dark, 3.5)

    def lower(face, X, Y, Z, i, j):
        if face == "top":
            return shade(inside, -25) if abs(X) > 3.6 or abs(Z) > 2.7 or (abs(X) > 2.6 and abs(Z) > 1.8) else inside
        return skin(face, X, Y, Z, i, j)

    def upper(face, X, Y, Z, i, j):
        if face == "bottom":
            return shade(inside, -25) if abs(X) > 3.6 or abs(Z) > 2.7 or (abs(X) > 2.6 and abs(Z) > 1.8) else shade(inside, 8)
        return skin(face, X, Y, Z, i, j)

    def pearl_p(face, x, y, w, h):
        if face in ("top", "front", "side_a", "side_b") and x == 0 and y == 0:
            return WHITE
        if face == "top" and x <= 1 and y <= 1:
            return (255, 255, 255, 255)
        if face == "bottom" or (face != "top" and y == h - 1):
            return shade(pearl, -40)
        return pearl

    m = Model()
    m.bone("body", None, (0, 2, 0))
    wbox(m, "body", (-3, 0, -2.5), (6, 1, 4.5), skin)
    wbox(m, "body", (-4.5, 1, -2.6), (9, 1.5, 5.2), lower)
    wbox(m, "body", (-3.4, 1.1, -3.6), (6.8, 1.3, 7.2), lower)
    m.box("body", (-1.6, 2.5, -1.9), (3.2, 3.2, 3.2), pearl_p)
    m.bone("lid", "body", (0, 2.5, 3.5))
    turn, piv = (-58, 0, 0), (0, 2.5, 3.5)
    wbox(m, "lid", (-4.5, 2.5, -2.6), (9, 1.5, 5.2), upper, rotation=turn, pivot=piv)
    wbox(m, "lid", (-3.4, 2.6, -3.6), (6.8, 1.3, 7.2), upper, rotation=turn, pivot=piv)
    wbox(m, "lid", (-3, 4, -2.5), (6, 1, 4.5), skin, rotation=turn, pivot=piv)
    m.anims = {"breathe": {"lid": {"rotation": [wave(45, 4), 0, 0]}}}
    return m.done(0.9)


def oyster(c):
    body, light, dark = hexc(c["body"]), hexc(c["light"]), hexc(c["dark"])
    pearly, meat = hexc(c["pearly"]), hexc(c["meat"])

    def rough(face, X, Y, Z, i, j):
        return (body, light, dark, body)[hashed(i, j, int(X * 2), int(Z * 2)) % 4]

    def lower(face, X, Y, Z, i, j):
        if face == "top":
            if abs(X) > 3.6 or Z < -2.6 or Z > 3.2:
                return rough(face, X, Y, Z, i, j)
            return pearly if (i + j) % 4 else shade(pearly, -25)
        return rough(face, X, Y, Z, i, j)

    def lid_p(face, X, Y, Z, i, j):
        if face == "bottom":
            return pearly if (i + j) % 4 else shade(pearly, -25)
        return rough(face, X, Y, Z, i, j)

    def meat_p(face, X, Y, Z, i, j):
        edge = face == "top" and (i in (0,) or j in (0,) or abs(X) > 2.0 or abs(Z + 0.3) > 1.6)
        return shade(meat, -45) if edge or face != "top" else meat

    m = Model()
    m.bone("body", None, (0, 2, 0))
    wbox(m, "body", (-4.5, 0, -3.5), (9, 1.8, 7.5), lower)
    wbox(m, "body", (-5.3, 0.2, -2), (0.8, 1.2, 3.5), rough)
    wbox(m, "body", (4.5, 0.3, -1), (0.7, 1.0, 3), rough)
    wbox(m, "body", (-2, 0.2, -4.2), (3.5, 1.2, 0.7), rough)
    wbox(m, "body", (-2.5, 1.8, -2.1), (5, 0.6, 4), meat_p)
    m.bone("lid", "body", (0, 1.8, 4))
    turn, piv = (-20, 0, 0), (0, 1.8, 4)
    wbox(m, "lid", (-4.3, 1.8, -3.0), (8.6, 1.2, 7.0), lid_p, rotation=turn, pivot=piv)
    wbox(m, "lid", (-3.0, 3.0, -1.5), (3.2, 0.7, 2.6), rough, rotation=turn, pivot=piv)
    wbox(m, "lid", (0.6, 3.0, 0.3), (2.8, 0.6, 2.6), rough, rotation=turn, pivot=piv)
    m.anims = {"breathe": {"lid": {"rotation": [wave(35, 4, 0, 2), 0, 0]}}}
    return m.done(0.9)


def scallop(c):
    body, dark, light = hexc(c["body"]), hexc(c["dark"]), hexc(c["light"])
    eye = hexc("3a7ae8")
    HZ = 3.5     # the hinge, at the back

    def ribs(face, X, Y, Z, i, j):
        ang = math.degrees(math.atan2(X, HZ + 1.5 - Z))
        k = (ang + 70) / 10
        if face == "top":
            return dark if k % 1 < 0.22 else light if int(k) % 2 else body
        if face == "bottom":
            return shade(light, 10)
        if face == "front" and j == (0 if Y > 2 else 99):
            return eye if i % 2 == 0 else body                # little blue eyes along the edge
        return dark if i % 2 == 0 else body

    def lower(face, X, Y, Z, i, j):
        if face == "top":
            return shade(light, 15)
        if face == "front" and j == 0:
            return eye if i % 2 == 1 else body
        return ribs(face, X, Y, Z, i, j)

    m = Model()
    m.bone("body", None, (0, 1, 0))
    rows = ((-4.2, 3.2, 9.0), (-1.0, 2.6, 7.0), (1.6, 1.9, 4.0))   # (front z, length, width): a fan, wide in front
    for z, l, w in rows:
        wbox(m, "body", (-w / 2, 0, z), (w, 1.2, l), lower)
    wbox(m, "body", (-3, 0, HZ - 1.2), (6, 1.5, 1.6), ribs)                  # the ears at the hinge
    m.bone("lid", "body", (0, 1.2, HZ))
    turn, piv = (-12, 0, 0), (0, 1.2, HZ)
    for z, l, w in rows:
        wbox(m, "lid", (-w / 2, 1.2, z), (w, 1.4 if w > 5 else 1.7, l), ribs, rotation=turn, pivot=piv)
    m.anims = {"clap": {"lid": {"rotation": [wave(150, 9), 0, 0]}}}
    return m.done()


def sea_urchin(c):
    body, spine, tip = hexc(c["body"]), hexc(c["spine"]), hexc(c["tip"])
    bp = lambda face, x, y, w, h: shade(body, 25) if (x + y) % 4 == 0 else body
    sp = lambda face, x, y, w, h: tip if face == "top" or (face != "bottom" and y < 2) else spine
    m = Model()
    m.bone("body", None, (0, 3, 0))
    m.box("body", (-3, 0, -3), (6, 5.6, 6), bp)
    m.box("body", (-3.6, 1.3, -2.2), (7.2, 3.4, 4.4), bp)
    m.box("body", (-2.2, 1.3, -3.6), (4.4, 3.4, 7.2), bp)
    m.box("body", (-2.0, 5.6, -2.0), (4, 0.6, 4), bp)
    m.bone("spines", "body", (0, 3, 0))
    m.box("spines", (-0.25, 3, -0.25), (0.5, 6.5, 0.5), sp)
    for k in range(8):
        n = m.bone(f"spines{k}", "spines", (0, 3, 0), rotation=(0, 45 * k + 10, 0))
        for t in ((30, 75) if k % 2 == 0 else (52, 100)):
            m.box(n, (-0.25, 3, -0.25), (0.5, 6.5, 0.5), sp, rotation=(t, 0, 0), pivot=(0, 3, 0))
    m.anims = {"wiggle": {"spines": {"rotation": [wave(50, 3), wave(37, 4, 60), wave(43, 3, 120)]}}}
    return m.done(0.9)


def sand_dollar(c):
    body, dark = hexc(c["body"]), hexc(c["dark"])

    def skin(face, X, Y, Z, i, j):
        r = math.hypot(X, Z)
        if face == "bottom":
            return shade(body, -10)
        if face != "top":
            return shade(body, -22)
        if r < 0.7:
            return shade(dark, -20)
        for k in range(5):                            # five petals, one pointing forward
            a = math.radians(-90 + 72 * k)
            along = X * math.cos(a) + Z * math.sin(a)
            perp = -X * math.sin(a) + Z * math.cos(a)
            if 1.1 < along < 3.9 and 0.4 < abs(perp) < 0.4 + 1.0 * math.sin(math.pi * (along - 1.1) / 2.8):
                return dark
        if r > 4.4:
            return shade(body, -18)
        return shade(body, 10) if hashed(i, j) < 12 else body

    m = Model()
    m.bone("body", None, (0, 0.5, 0))
    wbox(m, "body", (-4, 0, -4), (8, 1.0, 8), skin)
    wbox(m, "body", (-5, 0, -2.8), (10, 0.8, 5.6), skin)
    wbox(m, "body", (-2.8, 0, -5), (5.6, 0.8, 10), skin)
    m.anims = {"turn": {"body": {"rotation": [0, wave(20, 6), 0]}}}
    return m.done()


# ---------------------------------------------------------------- horseshoe crab
def horseshoe_crab(c):
    body, dark, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c["eye"])
    mid = shade(body, -12)

    def shell(face, X, Y, Z, i, j):
        if face == "bottom":
            return shade(dark, -10)
        if face == "top":
            if abs(X) < 0.6:
                return dark                                  # the ridge down the middle
            if abs(abs(X) - 2.6) < 0.5 and abs(Z + 3.5) < 0.6 and 2 < Y < 3:
                return eye                                   # the two eyes on the dome
            return body if hashed(i, j) > 8 else shade(body, 14)
        return shade(body, -18)

    def back(face, X, Y, Z, i, j):
        if face == "top" and abs(X) < 0.6:
            return dark
        return mid if face == "top" else shade(mid, -15)

    m = Model()
    m.bone("body", None, (0, 1, 0))
    # the helmet: rounded in front (steps getting narrower), with a dome on top and points at the back corners
    wbox(m, "body", (-5, 0, -5.5), (10, 1.5, 6), shell)
    wbox(m, "body", (-4.2, 0, -6.7), (8.4, 1.4, 1.2), shell)
    wbox(m, "body", (-3.0, 0, -7.7), (6, 1.3, 1.0), shell)
    wbox(m, "body", (-1.7, 0, -8.3), (3.4, 1.2, 0.6), shell)
    wbox(m, "body", (-3.5, 1.5, -6.0), (7, 1.3, 5.6), shell)
    wbox(m, "body", (-2.2, 2.8, -5.0), (4.4, 0.5, 3.6), shell)
    for s in (-1, 1):
        m.box("body", (s * 4.4 - 0.6, 0, 0.5), (1.2, 0.9, 2.0), flat(body))    # the back points of the helmet
    wbox(m, "body", (-3.4, 0.1, 0.5), (6.8, 1.3, 2.6), back)
    wbox(m, "body", (-2.6, 0.15, 3.1), (5.2, 1.2, 1.9), back)
    for s in (-1, 1):
        for k in range(3):
            m.box("body", (s * (3.4 - k * 0.4) + (0 if s > 0 else -0.8), 0.4, 1.0 + k * 1.3), (0.8, 0.4, 0.5), flat(dark))
    m.bone("tail", "body", (0, 0.7, 5))
    m.box("tail", (-0.4, 0.3, 5), (0.8, 0.8, 9), flat(dark), rotation=(6, 0, 0), pivot=(0, 0.7, 5))
    m.anims = {"crawl": {"tail": {"rotation": [wave(60, 3, 0, 2), wave(45, 9), 0]},
                         "body": {"position": [0, wave(80, 0.1), 0]}}}
    return m.done(0.85)


# ---------------------------------------------------------------- sea bunny
def sea_bunny(c):
    body, dark, ear = hexc(c["body"]), hexc(c["dark"]), hexc(c["ear"])

    def fluff(face, X, Y, Z, i, j):
        h = hashed(i, j, len(face), int(Y * 4), int(Z * 4))
        if h < 9 and face != "bottom":
            return dark                                      # black speckles
        return shade(body, -14) if h % 5 == 0 else body

    m = Model()
    m.bone("body", None, (0, 1.5, 0))
    wbox(m, "body", (-2, 0, -3), (4, 3, 6.5), fluff)
    wbox(m, "body", (-1.5, 3, -2.5), (3, 0.8, 5.4), fluff)
    wbox(m, "body", (-1.5, 0.3, -4), (3, 2.4, 1), fluff)
    m.box("body", (-1.2, 1.4, 3.5), (2.4, 1.6, 1), lambda f, x, y, w, h: ear if (x + y) % 2 else shade(ear, -25))
    anims = {}
    for s in (-1, 1):
        n = "ear_r" if s > 0 else "ear_l"
        m.bone(n, "body", (s * 0.8, 3.6, -1.8))
        m.box(n, (s * 0.8 - 0.45, 3.6, -2.25), (0.9, 2.2, 0.9), lambda f, x, y, w, h: shade(ear, -15) if y == 0 else ear)
        anims[n] = {"rotation": [wave(90, 8, 0 if s > 0 else 70), 0, f"{s} * ({wave(70, 7, 20, -4)})"]}
    anims["body"] = {"position": [0, wave(60, 0.1), 0]}
    m.anims = {"crawl": anims}
    return m.done()


# ---------------------------------------------------------------- sea pig
def sea_pig(c):
    body, dark, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c["eye"])
    light = shade(body, 30)

    def skin(face, X, Y, Z, i, j):
        if face == "bottom":
            return shade(body, -20)
        if face in ("side_a", "side_b") and abs(Z + 4.3) < 0.5 and abs(Y - 3.6) < 0.5:
            return eye
        if face in ("side_a", "side_b") and abs(Z + 3.4) < 0.9 and abs(Y - 4.2) < 0.5:
            return light
        return shade(body, -10) if hashed(i, j) < 10 else body

    m = Model()
    m.bone("body", None, (0, 3, 0))
    wbox(m, "body", (-2.5, 1.2, -5), (5, 3.6, 10), skin)
    wbox(m, "body", (-2, 4.8, -4.5), (4, 0.8, 9), skin)
    wbox(m, "body", (-2, 1.5, -5.8), (4, 3, 0.8), skin)
    for k, x in enumerate((-1.2, 0, 1.2)):
        m.box("body", (x - 0.3, 1.4, -6.4), (0.6, 0.6, 0.8), flat(dark))     # little feeding tentacles round the mouth
    anims = {"body": {"position": [0, wave(110, 0.2), 0]}}
    # feelers on its back: a big front pair, two smaller pairs behind
    for k, (z, h) in enumerate(((-3.2, 3.2), (-1.4, 2.2), (0.6, 1.6))):
        for s in (-1, 1):
            n = f"feeler{k}{'r' if s > 0 else 'l'}"
            m.bone(n, "body", (s * 1.2, 5.4, z))
            m.box(n, (s * 1.2 - 0.35, 5.4, z - 0.35), (0.7, h, 0.7), lambda f, x, y, w, hh: shade(dark, -15) if y == 0 else dark,
                  rotation=(18, 0, -s * 15), pivot=(s * 1.2, 5.4, z))
            anims[n] = {"rotation": [wave(80, 10, k * 60 + s * 30), 0, 0]}
    # little legs along both sides
    for i in range(5):
        for s in (-1, 1):
            n = f"leg{i}{'r' if s > 0 else 'l'}"
            z = -3.8 + i * 1.9
            m.bone(n, "body", (s * 2.0, 1.5, z))
            m.box(n, (s * 2.0 - 0.4, 0, z - 0.4), (0.8, 1.6, 0.8), flat(dark))
            anims[n] = {"rotation": [wave(160, 18, i * 70 + (0 if s > 0 else 180)), 0, 0]}
    m.anims = {"walk": anims}
    return m.done(0.95)


# ---------------------------------------------------------------- nautilus (swims shell first)
def nautilus(c):
    body, stripe, dark, skin_c = hexc(c["body"]), hexc(c["stripe"]), hexc(c["dark"]), hexc(c["skin"])
    CY, CZ = 5.0, -1.0       # the middle of the coil

    def shell(face, X, Y, Z, i, j):
        dy, dz = Y - CY, Z - CZ
        r = math.hypot(dy, dz)
        if face in ("side_a", "side_b"):
            ang = math.atan2(dy, -dz)
            spiral = 1.0 + ((ang + math.pi) / (2 * math.pi)) * 2.4
            if r < 1.0 or abs(r - spiral) < 0.45:
                return dark
            if dy > 0.3 and r > 2.6 and int((ang + math.pi) / 0.4) % 2 == 0:
                return stripe
            return body
        if face == "bottom":
            return shade(body, -15)
        # top, front and back: stripes that wrap over the top of the shell
        if Y > CY and int((math.atan2(dy, -dz) + math.pi) / 0.4) % 2 == 0:
            return stripe
        return body

    def hood(face, X, Y, Z, i, j):
        if face in ("side_a", "side_b") and abs(Y - 3.6) < 0.5 and abs(Z - 4.6) < 0.5:
            return INK
        if face == "top":
            return dark if (i + j) % 3 == 0 else shade(skin_c, -30)
        return skin_c if hashed(i, j) > 20 else WHITE

    m = Model()
    m.bone("body", None, (0, CY, 0))
    m.bone("shell", "body", (0, CY, 0))
    wbox(m, "shell", (-3, 0, CZ - 3), (6, 10, 6), shell)
    wbox(m, "shell", (-2.8, CY - 3, CZ - 5), (5.6, 6, 10), shell)
    wbox(m, "shell", (-2.9, CY - 4.2, CZ - 4.2), (5.8, 8.4, 8.4), shell)
    wbox(m, "body", (-2.5, 1.4, 3.2), (5, 4, 2.6), hood)
    anims = {"body": {"position": [0, wave(70, 0.5), 0], "rotation": [wave(70, 3, 90), 0, 0]}}
    # lots of little arms poking out behind
    m.bone("arms", "body", (0, 2.5, 5.6))
    arm = lambda face, x, y, w, h: shade(skin_c, -25) if x % 2 else skin_c
    for k in range(9):
        ax, ay = -1.6 + (k % 3) * 1.6, 1.4 + (k // 3) * 1.0
        m.box("arms", (ax - 0.3, ay - 0.3, 5.6), (0.6, 0.6, 3.2 + (k % 2) * 0.8), arm)
    anims["arms"] = {"rotation": [wave(130, 8), wave(100, 8, 50), 0]}
    m.anims = {"swim": anims}
    return m.done()


# ---------------------------------------------------------------- jellyfish
def jellyfish_model(c, kind="plain", big=False):
    """kind: plain (lilac moon jelly), glow (all of it glows), stars (dark, glowing stars and yellow arms).
    big: the lion's mane (a big bell and a thick mane of long tentacles)."""
    body, dark, gl = hexc(c["body"]), hexc(c["dark"]), hexc(c["glow"])
    star = hexc(c.get("stars", "ffffff"))
    G = (lambda col: glow(col)) if kind == "glow" else (lambda col: solid(col))
    R = 7 if big else 4
    Yb = 15 if big else 8           # the bell's underside (the tentacles hang down below it)
    hb = (3.5, 2.0, 1.0) if big else (3.0, 1.5, 0.8)

    def bell(face, X, Y, Z, i, j):
        if kind == "stars" and face != "bottom" and hashed(i, j, int(X * 2), int(Z * 2), len(face)) < 9:
            return glow(star)
        if face == "bottom":
            return G(shade(body, -30)) if math.hypot(X, Z) > R * 0.45 else (glow(gl) if kind != "plain" else gl)
        if face == "top":
            if not big and kind == "plain":
                for qx, qz in ((-1.2, -1.2), (1.2, -1.2), (-1.2, 1.2), (1.2, 1.2)):   # moon jelly's four rings
                    if 0.4 < math.hypot(X - qx, Z - qz) < 1.1:
                        return gl
            return G(gl) if X < -R * 0.2 and Z < -R * 0.2 else G(body)
        if Y < Yb + 0.7:
            return G(dark)                                    # the scalloped rim
        if face == "front" and X < 0 and Y > Yb + hb[0] - 1.2:
            return G(gl)                                       # shine
        return G(body)

    def rim(face, X, Y, Z, i, j):
        if kind == "stars" and face != "bottom" and hashed(i, j) < 8:
            return glow(star)
        return G(dark) if (i % 3 != 1 or face in ("top", "bottom")) else G(body)

    m = Model()
    m.bone("body", None, (0, Yb, 0))
    m.bone("bell", "body", (0, Yb, 0))
    wbox(m, "bell", (-R - 0.4, Yb - 0.7, -R - 0.4), (2 * R + 0.8, 0.9, 2 * R + 0.8), rim)
    wbox(m, "bell", (-R, Yb, -R), (2 * R, hb[0], 2 * R), bell)
    r2 = R * 0.75
    wbox(m, "bell", (-r2, Yb + hb[0], -r2), (2 * r2, hb[1], 2 * r2), bell)
    r3 = R * 0.45
    wbox(m, "bell", (-r3, Yb + hb[0] + hb[1], -r3), (2 * r3, hb[2], 2 * r3), bell)
    pulse = "math.sin(q.life_time * 160)"
    anims = {"bell": {"scale": [f"1 + {pulse} * 0.07", f"1 - {pulse} * 0.08", f"1 + {pulse} * 0.07"]},
             "body": {"position": [0, "math.sin(q.life_time * 160 - 70) * 0.5", 0]}}
    # tentacles round the rim, trailing a little behind
    if big:
        ring = [(5.8, 22.5 + 30 * k) for k in range(12)]
        segs_of = lambda k: [(5.2, 1.0, (8, 0, 0)), (5.2, 1.0, (8, 0, 0)), (4.8, 0.8, (6, 0, 0))]
    else:
        ring = [(3.4, 22.5 + 45 * k) for k in range(8)]
        segs_of = lambda k: [(4.0, 0.5, (8, 0, 0)), (4.0, 0.5, (8, 0, 0))]
    tent_cols = [dark, body, gl] if big else [dark]
    for k, (rad, deg) in enumerate(ring):
        a = math.radians(deg)
        x, z = rad * math.cos(a), rad * math.sin(a)
        col = tent_cols[k % len(tent_cols)]
        if kind == "stars":
            paints = [flat(solid(dark)), lambda f, xx, yy, w, h: glow(gl) if yy >= h - 1 else solid(dark)]
        else:
            paints = flat(G(col))
        segs = segs_of(k)
        for j, mv in enumerate(chain(m, "body", f"tent{k}", (x, Yb - 0.2, z), segs, paints)):
            anims[mv] = {"rotation": [wave(120 - 10 * j, 6 + 5 * j, k * 47 + j * 50), 0,
                                      wave(95 - 10 * j, 5 + 4 * j, k * 71 + j * 40)]}
    # frilly mouth arms in the middle
    oral = gl if kind != "plain" else shade(body, 18)
    frill = lambda f, xx, yy, w, h: (glow(oral) if kind != "plain" else oral) if (xx + yy) % 3 else G(shade(oral, -30))
    n_oral, t_oral = (4, 1.8) if big else (4, 1.0)
    for k in range(n_oral):
        a = math.radians(45 + 90 * k)
        x, z = R * 0.22 * math.cos(a), R * 0.22 * math.sin(a)
        segs = [(Yb * 0.35, t_oral, (5, 0, 0)), (Yb * 0.3, t_oral * 0.8, (6, 0, 0))]
        for j, mv in enumerate(chain(m, "body", f"arm{k}", (x, Yb, z), segs, frill)):
            anims[mv] = {"rotation": [wave(90, 5 + 3 * j, k * 90 + j * 60), 0, wave(70, 4 + 3 * j, k * 60)]}
    m.anims = {"drift": anims}
    return m.done()


# ---------------------------------------------------------------- baby kraken (swims)
def baby_kraken(c):
    body, dark, eye, gl = hexc(c["body"]), hexc(c["dark"]), hexc(c["eye"]), hexc(c["glow"])

    def head(face, X, Y, Z, i, j):
        h = hashed(i, j, len(face), int(X * 2), int(Y * 2))
        if face != "bottom" and face != "front" and h < 7:
            return glow(gl)                                    # glowing spots
        if face == "front" and Y > 13.5 and h < 12:
            return glow(gl)
        if face == "bottom":
            return solid(dark)
        return solid(shade(body, -12)) if h % 9 == 0 else solid(body)

    def eye_p(face, x, y, w, h):
        if face == "front" and x == w // 2 + 1 and 0 < y < h - 1:
            return INK                                         # a slit pupil
        if face == "front" and x == 0 and y == 0:
            return WHITE
        return solid(eye) if face == "front" else solid(dark)

    m = Model()
    m.bone("body", None, (0, 10, 0))
    wbox(m, "body", (-5, 7, -4.5), (10, 8, 9), head)
    wbox(m, "body", (-4, 15, -3.5), (8, 1.5, 7.5), head)
    wbox(m, "body", (-4, 8, 4.5), (8, 6.5, 1.5), head)
    wbox(m, "body", (-4, 6.2, -3.8), (8, 0.8, 7.6), head)
    for s in (-1, 1):
        wbox(m, "body", (s * 5.3 - 0.3, 8.2, -3.5), (0.6, 5.6, 7), head)                   # rounder at the sides
        m.box("body", (s * 2.2 - 1.5, 9.2, -5.1), (3, 3, 0.6), eye_p)
        m.box("body", (s * 2.2 - 1.6, 12.2, -4.9), (3.2, 0.6, 0.4), flat(solid(dark)))   # brows
    anims = {"body": {"position": [0, wave(90, 0.6), 0], "rotation": [wave(90, 3, 60), 0, 0]}}
    tent = lambda f, x, y, w, h: solid(shade(dark, 25)) if f == "front" and (y % 2) else solid(dark)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        ox, oz = math.cos(a), math.sin(a)
        x, z = ox * 3.0, oz * 2.8
        # curl outward: each joint bends the tip further out (rz moves a hanging tip toward -x, rx toward +z)
        segs = []
        for j, (L, t, bend) in enumerate(((3.6, 1.6, 22), (3.4, 1.2, 32), (3.0, 0.8, 48))):
            segs.append((L, t, (round(bend * oz + (12 if j == 0 else 0), 1), 0, round(-bend * ox, 1))))
        for j, mv in enumerate(chain(m, "body", f"tent{k}", (x, 6.6, z), segs, tent)):
            anims[mv] = {"rotation": [wave(110 - 15 * j, 7 + 4 * j, k * 45 + j * 50), 0, wave(90, 5 + 3 * j, k * 60 + j * 30)]}
    m.anims = {"swim": anims}
    return m.done()


# ---------------------------------------------------------------- glowing mermaid's purse
def mermaids_purse(c):
    body, gl, light = hexc(c["body"]), hexc(c["glow"]), hexc(c["light"])

    def case(face, X, Y, Z, i, j):
        if face == "top":
            if abs(X) < 1.9 and abs(Z) < 1.2:
                return glow(light) if not (abs(X + 0.4) < 0.6 and abs(Z) < 0.5) else glow(shade(gl, -60))  # baby inside
            if abs(X) < 3.0 and abs(Z) < 2.2:
                return glow(gl)
            return solid(body)
        if face == "bottom":
            return solid(shade(body, -20))
        if abs(X) < 3.0 and abs(Z) < 2.2 and Y > 1.2 and Y < 2.2:
            return glow(gl)
        return solid(body)

    m = Model()
    m.bone("body", None, (0, 1, 0))
    wbox(m, "body", (-4, 0, -3), (8, 2.4, 6), case)
    wbox(m, "body", (-3, 2.4, -2), (6, 0.6, 4), case)
    anims = {"body": {"position": [0, wave(60, 0.12), 0]}}
    tend = lambda f, x, y, w, h: solid(shade(body, -15)) if (x + y) % 2 else solid(body)
    for k, (sx, sz) in enumerate(((1, -1), (-1, -1), (1, 1), (-1, 1))):
        yaw = math.degrees(math.atan2(-sx, -sz))       # point out from the corner
        cx, cz = sx * 3.5, sz * 2.5
        curl = -sx * sz * 45
        segs = [(2.4, (0.8, 0.6), (0, yaw, 0)), (2.0, (0.7, 0.5), (0, curl, 0)), (1.6, (0.6, 0.5), (0, curl, 0)),
                (1.2, (0.5, 0.5), (0, curl, 0))]
        for j, mv in enumerate(chain(m, "body", f"tendril{k}", (cx, 0.5, cz), segs, tend, way="fwd")):
            anims[mv] = {"rotation": [0, wave(50, 4 + 3 * j, k * 90 + j * 40), 0]}
    m.anims = {"rest": anims}
    return m.done()


# ---------------------------------------------------------------- the ones built from dive_models.py
def golden_lobster(c):
    return sparkle(dm.lobster(c), 13)


def ghost_octopus(c):
    return rescale(dm.octopus(c), 0.42)       # a little one: about a block from arm tip to arm tip


# ---------------------------------------------------------------- the creatures, by catch key
MODELS = {
    "crab": lambda c: crab(c, 0.8),
    "blue_crab": lambda c: crab(c, 0.8, paddles=True),
    "snow_crab": lambda c: crab(c, 0.85),
    "king_crab": lambda c: crab(c, 1.05),
    "neptunes_crab": lambda c: crab(c, 1.25),
    "spider_crab": lambda c: crab(c, 0.8),
    "japanese_spider_crab": lambda c: crab(c, 1.7),
    "golden_lobster": golden_lobster,
    "ghost_octopus": ghost_octopus,
    "hermit_crab": hermit_crab,
    "shrimp": lambda c: shrimp_model(c),
    "pistol_shrimp": lambda c: shrimp_model(c, pistol=True),
    "starfish": lambda c: starfish_model(c),
    "constellation_starfish": lambda c: starfish_model(c, stars=True),
    "clam": clam,
    "oyster": oyster,
    "scallop": scallop,
    "pearl_clam": pearl_clam,
    "sea_urchin": sea_urchin,
    "sand_dollar": sand_dollar,
    "horseshoe_crab": horseshoe_crab,
    "sea_bunny": sea_bunny,
    "sea_pig": sea_pig,
    "nautilus": nautilus,
    "jellyfish": lambda c: jellyfish_model(c),
    "glow_jellyfish": lambda c: jellyfish_model(c, "glow"),
    "lions_mane": lambda c: jellyfish_model(c, big=True),
    "starlight_jellyfish": lambda c: jellyfish_model(c, "stars"),
    "baby_kraken": baby_kraken,
    "glowing_mermaids_purse": mermaids_purse,
}

# How each one lives (to merge into dive_gen.SWIMMERS; see the notes there). crawler: lives on the sea floor.
INFO = {
    "crab":           dict(box=(0.7, 0.35), speed=0.05, crawler=True, group=(1, 3), most=4),
    "blue_crab":      dict(box=(0.7, 0.35), speed=0.06, crawler=True, group=(1, 3), most=4),
    "snow_crab":      dict(box=(0.9, 0.5), speed=0.05, crawler=True, group=(1, 3), most=3),
    "king_crab":      dict(box=(1.1, 0.6), speed=0.04, crawler=True, group=(1, 2), most=2),
    "neptunes_crab":  dict(box=(1.3, 0.75), speed=0.04, crawler=True, group=(1, 1), most=1),
    "spider_crab":    dict(box=(1.1, 0.8), speed=0.04, crawler=True, group=(1, 1), most=1),
    "japanese_spider_crab": dict(box=(2.2, 1.6), speed=0.035, crawler=True, group=(1, 1), most=1),
    "golden_lobster": dict(box=(0.6, 0.35), speed=0.05, crawler=True, group=(1, 1), most=1),
    "ghost_octopus":  dict(box=(0.6, 0.4), speed=0.04, crawler=True, group=(1, 1), most=1),
    "hermit_crab":    dict(box=(0.5, 0.5), speed=0.03, crawler=True, group=(1, 3), most=3),
    "shrimp":         dict(box=(0.4, 0.3), speed=0.07, group=(3, 5), most=6, small=True),
    "pistol_shrimp":  dict(box=(0.4, 0.25), speed=0.04, crawler=True, group=(1, 1), most=2),
    "starfish":       dict(box=(0.7, 0.2), speed=0.01, crawler=True, group=(1, 2), most=3),
    "constellation_starfish": dict(box=(0.7, 0.2), speed=0.01, crawler=True, glow=True, group=(1, 1), most=1),
    "clam":           dict(box=(0.5, 0.3), speed=0.01, crawler=True, group=(1, 3), most=4),
    "oyster":         dict(box=(0.55, 0.3), speed=0.01, crawler=True, group=(2, 4), most=5),
    "scallop":        dict(box=(0.5, 0.25), speed=0.02, crawler=True, group=(1, 3), most=4),
    "pearl_clam":     dict(box=(0.55, 0.45), speed=0.01, crawler=True, group=(1, 1), most=1),
    "sea_urchin":     dict(box=(0.6, 0.5), speed=0.01, crawler=True, group=(1, 3), most=4),
    "sand_dollar":    dict(box=(0.6, 0.2), speed=0.01, crawler=True, group=(1, 3), most=4),
    "horseshoe_crab": dict(box=(0.6, 0.25), speed=0.04, crawler=True, group=(1, 2), most=2),
    "sea_bunny":      dict(box=(0.35, 0.35), speed=0.02, crawler=True, group=(1, 2), most=2),
    "sea_pig":        dict(box=(0.4, 0.4), speed=0.02, crawler=True, group=(1, 3), most=3),
    "nautilus":       dict(box=(0.6, 0.7), speed=0.04, group=(1, 1), most=2),
    "jellyfish":      dict(box=(0.6, 0.8), speed=0.03, group=(1, 3), most=4),
    "glow_jellyfish": dict(box=(0.6, 0.8), speed=0.03, glow=True, group=(1, 2), most=3),
    "lions_mane":     dict(box=(1.0, 1.3), speed=0.025, group=(1, 1), most=1),
    "starlight_jellyfish": dict(box=(0.6, 0.8), speed=0.03, glow=True, group=(1, 1), most=1),
    "baby_kraken":    dict(box=(0.8, 1.1), speed=0.06, glow=True, group=(1, 1), most=1),
    "glowing_mermaids_purse": dict(box=(0.5, 0.25), speed=0.01, crawler=True, glow=True, group=(1, 1), most=1),
}
