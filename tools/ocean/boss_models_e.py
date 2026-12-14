"""Boss models (e): STORMCOIL, the sea serpent - the last and hardest boss. It is THREE models that the fight script
strings along the head's path every tick: one head, ten body pieces (24 px = 1.5 blocks apart) and one tail. Same
rules as dive_models.py: sizes in model pixels (16 = one block), each piece faces -z, y = 0 is its bottom, it is
centred on x = 0 and z = 0, +x is its LEFT side, and a bone with a rest `rotation` is never animated (a child is).

Look: deep navy / teal scales, a pale plated belly, electric-blue GLOWING fin edges and a glowing zig-zag lightning
stripe along each side (it repeats every 24 px along z, so it runs on unbroken from piece to piece), yellow glowing
eyes. All three skins have GLOW_ALPHA pixels (render them with entity_emissive).

    MODELS[key]()     -> {"bones": [...], "anims": {name: animation body}}
    GLOW[key]         -> True (all three glow)
    TEXTURE_WIDTH[key]-> the width to hand blocks.texture(cubes, width=...)

Where the pieces go (the script): head at its own place; body piece k (k = 0..9) centred NECK_GAP + 24 * k behind the
head along the path; the tail TAIL_GAP behind the last body piece. Pieces overlap (a body piece is 32 long, so
neighbours overlap 8 px) and their ends are stepped in, so no gaps show at bends. The head's neck reaches back to
z = +22, the first body piece's front end is at NECK_GAP - 16 = +14.

Every model's bone tree starts root -> pitch: `pitch` (pivot in the middle of the body, on the spine line) is never
animated here - the generator turns it to tip the piece up / down along the path.

Bones worth knowing:
  boss_serpent: neck (the static neck slice that the first body piece overlaps), head (the moving head: pivot at the
                back of the skull), jaw (pivot at the back of the mouth; +x opens it), tongue (hidden INSIDE the lower
                jaw at rest; tired lolls it out), pupil_r / pupil_l (slits on the eyes' outer sides: move them to roll
                the eyes), lid_r / lid_l (hidden under the brows at rest; tired drops them over the eyes), crest (the
                spiny fin on top: scale y flares / flattens it), frill_r / frill_l (the gill fins; +y on frill_l /
                -y on frill_r fans them forward, +z on frill_l / -z on frill_r droops them), whisker_r1 -> whisker_r2,
                whisker_l1 -> whisker_l2 (the two whiskers).
  serpent_body: body (the slice: scales when it breathes), fin (the dorsal fin: +z flops it over to the left),
                fin1 .. fin3 (the fin's three spines, front to back: they ripple).
  serpent_tail: tail1 .. tail4 (front to back, each turning about its front end), fan (the tail fin).

Acts: boss_serpent swim, windup (one-shot 0.9 s), lunge, tired, roar, coil; serpent_body / serpent_tail swim, tired.

`python tools/preview_ocean_boss_e.py <out_folder>` draws them all, in their poses, and the whole serpent laid out.
"""
import math

from .common import mix, shade
from .dive_models import Model, GLOW_ALPHA
from .dive_models_floor import hashed

NECK_GAP = 30          # px from the head's middle to the first body piece's middle (1.875 blocks)
SPACING = 24           # px between body pieces (1.5 blocks)
TAIL_GAP = 24          # px from the last body piece's middle to the tail's (1.5 blocks)
SPINE_Y = 14           # the spine line (the middle of the body's round slice)

NAVY = (22, 38, 78)
NAVY_D = (12, 22, 50)
TEAL = (30, 106, 124)
TEAL_L = (70, 164, 172)
BELLY = (208, 224, 206)
BELLY_D = (160, 184, 172)
GLOWC = (90, 220, 255)
GLOWW = (214, 250, 255)
EYE = (255, 222, 60)
EYE_RIM = (236, 140, 30)
INK = (16, 14, 24)
MOUTH = (96, 22, 46)
MOUTH_D = (56, 10, 28)
GUM = (166, 62, 88)
TONGUE = (214, 86, 124)
TOOTH = (248, 246, 236)
TOOTH_D = (204, 200, 184)
HORN = (222, 214, 190)
HORN_D = (122, 120, 128)
FIN = (32, 92, 120)
FIN_D = (16, 46, 76)


def S(c):
    return (c[0], c[1], c[2], 255)


def G(c):
    return (c[0], c[1], c[2], GLOW_ALPHA)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


SIDES = ("side_a", "side_b")

# ---------------------------------------------------------------- painting by place
# Each face of a box in the game's box-UV layout: (corner, step across, step down) in "box units" (0..1). Checked
# against the game (ants/bosses_gen.face_frames): side_a is the box's -x side, side_b its +x side.
FRAMES = {"side_a": ((0, 1, 1), (0, 0, -1), (0, -1, 0)), "front": ((0, 1, 0), (1, 0, 0), (0, -1, 0)),
          "side_b": ((1, 1, 0), (0, 0, 1), (0, -1, 0)), "back": ((1, 1, 1), (-1, 0, 0), (0, -1, 0)),
          "top": ((0, 1, 1), (1, 0, 0), (0, 0, -1)), "bottom": ((0, 0, 1), (1, 0, 0), (0, 0, -1))}


def at(origin, size, fn):
    """A painter that hands fn(face, X, Y, Z, i, j) the MODEL position of each pixel's middle (before any turn), so
    patterns (scales, the lightning stripe) run on across boxes and from piece to piece."""
    def paint(face, x, y, w, h):
        corner, du, dv = FRAMES[face]
        p = [origin[k] + (corner[k] + (x + 0.5) / w * du[k] + (y + 0.5) / h * dv[k]) * size[k] for k in range(3)]
        return fn(face, p[0], p[1], p[2], x, y)
    return paint


def pbox(m, bone, origin, size, fn, rotation=None, pivot=None):
    m.box(bone, origin, size, at(origin, size, fn), rotation=rotation, pivot=pivot)


def mx(s, x0, w):
    """The x origin of a box at x0 .. x0 + w on the +x side (s = 1), or its mirror image on the -x side (s = -1)."""
    return x0 if s > 0 else -x0 - w


# ---------------------------------------------------------------- the skin
def bolt_y(z):
    """The lightning stripe's height at z on a body piece: a zig-zag that climbs slowly and drops sharply, repeating
    every 24 px (the piece spacing) so it lines up from piece to piece."""
    u = z % SPACING
    return 10 + 8 * u / 16 if u < 16 else 18 - 8 * (u - 16) / 8


def bolt_slope(z):
    return 0.5 if z % SPACING < 16 else -1.0


def scale_mark(a, b, s):
    """Overlapping scales: rows s px long along the body (a = z), each scale rooted at its front with its round free
    edge toward the tail, every other row shifted half a scale round the body (b). -> ("edge" | "shine" | None, id)"""
    k = math.floor(a / s)
    la = a - k * s
    off = s / 2 if k % 2 else 0.0
    mcol = math.floor((b - off) / s)
    lb = (b - off) - mcol * s - s / 2
    edge = s * 0.5 + s * 0.5 * math.sqrt(max(0.0, 1 - (2 * lb / s) ** 2))
    if la > edge - 1.0:
        return "edge", (k, mcol)
    if 0.8 < la < 2.4 and abs(lb) < 1.2:
        return "shine", (k, mcol)
    return None, (k, mcol)


def belly(Z, i, j, edge=False):
    """The pale belly plates: a dark line every 4 px along z."""
    if edge:
        return S(BELLY_D)
    if (Z % 4) < 0.9:
        return S(BELLY_D)
    return S(BELLY if hashed(i, j, int(Z)) > 6 else shade(BELLY, -10))


def hide(phase=0.0, s=6.0, belly_y=6.5, stripe=None, top_y=28.0, low_y=0.0):
    """The serpent's scaly skin (a fn for at()): navy on top, teal on the flanks, the pale belly underneath and on
    the sides low down; overlapping scales; on the sides the glowing lightning stripe. phase: how far this model's z
    is from a body piece's own (so the stripe and scales line up); stripe(Z) -> (strength 0..1, height scale) or
    None for no stripe."""
    def fn(face, X, Y, Z, i, j):
        a = Z - phase
        if face == "bottom":
            return belly(a, i, j)
        if Y < belly_y and face != "top":
            return belly(a, i, j, edge=Y > belly_y - 1.0)
        t = clamp((Y - belly_y) / max(1.0, top_y - 4 - belly_y))
        if face == "top":
            base = mix(NAVY, TEAL, 0.12)
            b = X
        else:
            base = mix(TEAL, NAVY, t ** 0.8)
            b = Y if face in SIDES else X
            if face in ("front", "back"):
                a = Y                                          # (the ends: scales in rows across, not stripes)
        if face in SIDES and stripe:
            strength, amp = stripe(Z)
            if strength > 0.02:
                yc = SPINE_Y + (bolt_y(a) - SPINE_Y) * amp
                d = abs(Y - yc) / math.sqrt(1 + (bolt_slope(a) * amp) ** 2)
                if d < 0.7:
                    return G(GLOWW) if strength > 0.55 else S(mix(base, GLOWW, strength * 1.3))
                if d < 1.35:
                    return G(GLOWC) if strength > 0.45 else S(mix(base, GLOWC, strength * 1.4))
                if d < 2.2:
                    base = mix(base, GLOWC, 0.32 * strength)
        mark, sid = scale_mark(a, b, s)
        if hashed(sid[0], sid[1], int(X > 0), len(face)) < 9:
            base = mix(base, TEAL_L, 0.35)                     # (a few lighter scales here and there)
        if mark == "edge":
            return S(shade(base, -26))
        if mark == "shine":
            return S(shade(base, 16))
        return S(base)
    return fn


def fin_plate(face, x, y, w, h):
    """A fin's membrane: dark teal with darker rays, its top edge glowing electric blue."""
    if face == "top":
        return G(GLOWC)
    if face == "bottom":
        return S(FIN_D)
    if y == 0:
        return G(GLOWC)
    if y == 1 and h > 3:
        return S(mix(FIN, GLOWC, 0.45))
    if face in ("front", "back"):
        return S(FIN_D)
    return S(FIN_D if x % 3 == 1 else FIN)


def spine_paint(face, x, y, w, h):
    """A fin spine: dark navy, its tip glowing."""
    if face == "top" or y < 2:
        return G(GLOWW) if y == 0 or face == "top" else G(GLOWC)
    return S(FIN_D if (x + y) % 4 else NAVY_D)


# ---------------------------------------------------------------- a round slice of serpent
def octa(m, bone, z0, z1, hw, hh, fn, ends=(True, True), cy=SPINE_Y):
    """Three boxes that make a round-ish (octagon) slice hw wide / hh high either side of the spine, z0 .. z1; the
    wider boxes stop short of a rounded end (ends: (front, back) rounded)."""
    for wf, hf, inset in ((0.72, 1.0, 0.0), (0.93, 0.86, 0.6), (1.0, 0.64, 1.8)):
        w, h = round(2 * hw * wf * 2) / 2, round(2 * hh * hf * 2) / 2
        a = z0 + (inset * hw / 14 if ends[0] else 0)
        b = z1 - (inset * hw / 14 if ends[1] else 0)
        o = (-w / 2, cy - h / 2, round(a, 2))
        pbox(m, bone, o, (w, h, round(b - a, 2)), fn)


def dorsal(m, bone, z0, length, tall, y0, spine=True):
    """A stretch of dorsal fin from z0 back: a spine leaning back at the front, the membrane stepping down behind."""
    m.box(bone, (-0.6, y0, z0), (1.2, tall, length / 2), fin_plate)
    m.box(bone, (-0.6, y0, z0 + length / 2), (1.2, max(1.5, tall * 0.62), length / 2), fin_plate)
    if spine:
        m.box(bone, (-0.8, y0, z0 - 0.8), (1.6, tall + 3, 1.6), spine_paint, rotation=(-24, 0, 0),
              pivot=(0, y0, z0))


# ================================================================ the head
def boss_serpent():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    m.bone("pitch", "root", (0, 15, 0))
    phase = NECK_GAP                                   # (the neck's stripe lines up with the first body piece's)

    def neck_stripe(Z):
        return (1.0, 1.0) if Z > 3 else (0.0, 1.0)

    # ---- the neck: a static slice the first body piece overlaps (and the head slides in and out of)
    m.bone("neck", "pitch", (0, SPINE_Y, 12))
    octa(m, "neck", 2, 22, 14, 14, hide(phase, stripe=neck_stripe), ends=(False, True))
    dorsal(m, "neck", 9, 8, 6, 27.5)
    dorsal(m, "neck", 17, 6, 4.5, 27.5, spine=False)

    # ---- the head
    m.bone("head", "pitch", (0, 15, 6))
    cheek_bolt = [(-8.5, 23.0), (-4.5, 18.5), (-1.5, 21.0), (6.0, bolt_y(6 - phase))]

    def head_skin(face, X, Y, Z, i, j):
        if face == "bottom" and 11.5 < Y < 13.5 and abs(X) < 9.8 and Z < -6.8:
            # the roof of the mouth: dark red with ridges, gums along the edge
            if abs(X) > 8.4 or Z < -29:
                return S(GUM)
            return S(MOUTH_D if int(Z) % 3 == 0 else MOUTH)
        if face == "front" and abs(Z + 7) < 0.3 and Y < 12.2:
            if abs(X) < 8.5 and Y > 3:                        # the throat, seen when the jaws open
                return S(INK if abs(X) < 3.5 and 5 < Y < 10 else MOUTH_D)
        if face in SIDES and abs(X) > 14.5 and -10 < Z < 6.5:
            for (z0, y0), (z1, y1) in zip(cheek_bolt, cheek_bolt[1:]):   # a lightning mark behind the eye
                if min(z0, z1) <= Z <= max(z0, z1):
                    yc = y0 + (y1 - y0) * (Z - z0) / (z1 - z0)
                    d = abs(Y - yc) / math.hypot(1, (y1 - y0) / (z1 - z0))
                    if d < 0.7:
                        return G(GLOWW)
                    if d < 1.3:
                        return G(GLOWC)
        if face == "top" and 19.5 < Y < 21.5 and Z < -28.2:
            if abs(abs(X) - 3.5) < 1.2 and Z > -30.8:             # nostrils
                return S(INK)
        if face == "front" and Z < -30.5 and 17.5 < Y < 20.5 and abs(abs(X) - 3.5) < 1.3:
            return S(INK if Y > 18.5 else NAVY_D)
        return skin(face, X, Y, Z, i, j)

    skin = hide(phase, s=4.0, belly_y=7.5, top_y=30)
    H = "head"
    pbox(m, H, (-15, 12, -14), (30, 16, 20), head_skin)                 # the skull
    pbox(m, H, (-12.5, 28, -13), (25, 2, 18), head_skin)                # its rounded top
    pbox(m, H, (-17, 12, -12), (34, 7, 14), head_skin)                  # the cheeks (34 across)
    pbox(m, H, (-13, 2, -7), (26, 10, 15), head_skin)                   # under the skull: the throat
    pbox(m, H, (-12, 3, 0), (24, 24, 12), head_skin)                    # the back of the head (inside the neck)
    pbox(m, H, (-10, 12, -28), (20, 9, 14), head_skin)                  # the snout
    pbox(m, H, (-8, 12.5, -31), (16, 7.5, 3), head_skin)                # its blunt nose
    pbox(m, H, (-8, 20, -27), (16, 4, 13), head_skin, rotation=(10, 0, 0), pivot=(0, 24, -14))   # the sloping ridge

    # upper teeth: a row each side hanging outside the lower jaw (a toothy grin even with the mouth shut), two long
    # fangs at the front and little front teeth between them
    for z in (-26.5, -22.5, -18.5, -14.5, -10.5):
        for s in (-1, 1):
            m.box(H, (mx(s, 8.7, 1.4), 9.4, z), (1.4, 2.7, 1.5), tooth_down)
    for s in (-1, 1):
        m.box(H, (mx(s, 6.3, 1.9), 8.2, -29.8), (1.9, 4.4, 1.9), tooth_down)
        m.box(H, (mx(s, 6.7, 1.1), 4.6, -29.4), (1.1, 3.8, 1.1), tooth_down)
        m.box(H, (mx(s, 2.2, 1.5), 10.2, -30.6), (1.5, 2.4, 1.4), tooth_down)

    # eyes: a dark socket, the big glowing eye, a slit pupil on its outer side (rolls), a lid under the heavy brow
    for s, side in ((-1, "r"), (1, "l")):
        m.box(H, (mx(s, 12.8, 2.6), 19.4, -15.0), (2.6, 6.2, 6.6), socket_paint)
        m.box(H, (mx(s, 13.2, 2.6), 20.0, -15.3), (2.6, 5.0, 6.2), eye_paint)
        m.bone(f"pupil_{side}", H, (s * 16.0, 22.5, -12.2))
        m.box(f"pupil_{side}", (mx(s, 15.75, 0.5), 20.9, -12.85), (0.5, 3.2, 1.3), pupil_paint)
        m.bone(f"lid_{side}", H, (s * 14.6, 26.5, -12))
        m.box(f"lid_{side}", (mx(s, 12.6, 3.7), 25.9, -15.7), (3.7, 1.8, 7.0), lid_paint)
        m.box(H, (mx(s, 9.0, 8.4), 25.4, -16.2), (8.4, 3.2, 9.4), brow_paint,
              rotation=(0, 0, -s * 12), pivot=(s * 13, 26.8, -11.5))
        # the horns: swept back and up, spreading apart (held by turned bones that are never animated)
        hx = s * 8.5
        m.bone(f"horn_{side}", H, (hx, 28.6, -3), rotation=(30, s * 14, 0))
        m.box(f"horn_{side}", (hx - 1.9, 26.7, -3.5), (3.8, 3.8, 11), horn_paint(0))
        m.bone(f"horn_{side}2", f"horn_{side}", (hx, 28.6, 7), rotation=(22, s * 6, 0))
        m.box(f"horn_{side}2", (hx - 1.3, 27.3, 6.5), (2.6, 2.6, 9), horn_paint(1))
        m.box(f"horn_{side}2", (hx - 0.65, 27.95, 15.5), (1.3, 1.3, 4), horn_paint(2))

    # the crest: a spiny fin along the top of the skull (scale y flares it up / lays it flat)
    m.bone("crest", H, (0, 29.5, -9))
    for k, (tall, z0) in enumerate(((7, -11), (10, -7), (11, -3), (9, 1), (6, 5))):
        m.box("crest", (-0.6, 29.5, z0), (1.2, tall, 4.2), fin_plate)
        m.box("crest", (-0.85, 29.5, z0 - 0.85), (1.7, tall + 3.5, 1.7), spine_paint, rotation=(-22, 0, 0),
              pivot=(0, 29.5, z0))

    # the frills: fans of glowing-edged gill fins at the back of the head, swept back (a turned holder bone that is
    # never animated; the frill bone inside it is)
    for s, side in ((-1, "r"), (1, "l")):
        piv = (s * 15.5, 19.0, 3.0)
        m.bone(f"frill_{side}_set", H, piv, rotation=(0, -s * 38, 0))
        f = m.bone(f"frill_{side}", f"frill_{side}_set", piv)
        px, py, pz = piv
        for (x0, x1, h0, h1) in ((0, 5, 3.0, 3.0), (4, 9, 5.0, 5.5), (8, 12.5, 6.5, 7.5)):
            o = (mx(s, abs(px) + x0, x1 - x0), py - h0, pz - 0.4)
            pbox(m, f, o, (x1 - x0, h0 + h1, 0.8), frill_membrane(s, piv))
        for a in (-30, 0, 30):
            o = (mx(s, abs(px), 14), py - 0.7, pz - 0.7)
            pbox(m, f, o, (14, 1.4, 1.4), frill_ray(piv), rotation=(0, 0, a * s), pivot=piv)

    # whiskers: long barbels from the sides of the snout, trailing back (2-bone chains on turned holders)
    for s, side in ((-1, "r"), (1, "l")):
        p1 = (s * 9.6, 15.5, -26.0)
        m.bone(f"whisker_{side}", H, p1, rotation=(-8, s * 42, 0))
        w1 = m.bone(f"whisker_{side}1", f"whisker_{side}", p1)
        m.box(w1, (p1[0] - 0.6, p1[1] - 0.6, p1[2]), (1.2, 1.2, 13), whisker_paint(False))
        p2 = (p1[0], p1[1], p1[2] + 12.5)
        m.bone(f"whisker_{side}2_set", w1, p2, rotation=(-14, -s * 30, 0))
        w2 = m.bone(f"whisker_{side}2", f"whisker_{side}2_set", p2)
        m.box(w2, (p2[0] - 0.5, p2[1] - 0.5, p2[2]), (1.0, 1.0, 13), whisker_paint(True))
        m.box(H, (mx(s, 9.4, 1.6), 14.3, -27.2), (1.6, 2.4, 2.4), skin_nub)

    # ---- the lower jaw (+x drops it open), its teeth, and the tongue hidden inside it
    m.bone("jaw", H, (0, 11, -6.5))

    def jaw_skin(face, X, Y, Z, i, j):
        if face == "top":
            if abs(X) > 7.2 or Z < -29.2:
                return S(GUM)
            if abs(X) < 2.0 and Z > -26:
                return S(shade(TONGUE, -40) if int(Z) % 4 else MOUTH_D)   # (the groove the tongue lies in)
            return S(MOUTH)
        return jaw_hide(face, X, Y, Z, i, j)

    jaw_hide = hide(phase, s=4.0, belly_y=6.8, top_y=14)
    pbox(m, "jaw", (-8.5, 4, -27), (17, 8, 20.5), jaw_skin)
    pbox(m, "jaw", (-6.5, 4.5, -30), (13, 7, 3), jaw_skin)
    pbox(m, "jaw", (-7.5, 3, -24), (15, 1, 16), jaw_skin)                # a rounded chin underneath
    for z in (-25.5, -21.5, -17.5, -13.5):
        for s in (-1, 1):
            m.box("jaw", (mx(s, 6.0, 1.4), 12, z), (1.4, 2.2, 1.4), tooth_up)
    for s in (-1, 1):
        m.box("jaw", (mx(s, 1.4, 1.4), 11.5, -29.7), (1.4, 1.9, 1.3), tooth_up)
        m.box("jaw", (mx(s, 4.3, 1.5), 11.5, -29.4), (1.5, 2.6, 1.5), tooth_up)
    m.bone("tongue", "jaw", (0, 10.2, -9))
    m.box("tongue", (-1.8, 9.0, -24), (3.6, 1.6, 15.5), tongue_paint)        # (19 long: it can hang well out)
    for s in (-1, 1):
        m.box("tongue", (mx(s, 0.4, 1.5), 9.2, -28), (1.5, 1.3, 4.3), tongue_paint)

    m.anims = head_anims()
    return m.done()


# ---- head painters
def tooth_down(face, x, y, w, h):
    if face in ("top", "bottom"):
        return S(TOOTH)
    return S(TOOTH_D if y == h - 1 or (x == 0 and face in SIDES) else TOOTH)


def tooth_up(face, x, y, w, h):
    if face in ("top", "bottom"):
        return S(TOOTH)
    return S(TOOTH_D if y == h - 1 else TOOTH)


def socket_paint(face, x, y, w, h):
    return S(shade(NAVY_D, -6 if (x + y) % 3 else -12))


def eye_paint(face, x, y, w, h):
    """The big glowing eye (front and both sides glow): an orange rim, a bright middle, a white glint."""
    if face in ("top", "bottom"):
        return S(NAVY_D)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    e = ((x - cx) / (w / 2)) ** 2 + ((y - cy) / (h / 2)) ** 2
    if e > 0.78:
        return G(EYE_RIM)
    if y == 1 and x in (1, 2) and face in SIDES:
        return G((255, 255, 240))
    return G(mix(EYE, (255, 250, 210), 0.6 * (1 - e)))


def pupil_paint(face, x, y, w, h):
    return S(INK)


def lid_paint(face, x, y, w, h):
    if face in SIDES or face == "front":
        if y == h - 1:
            return S(INK)                                       # the lash line
        return S(shade(NAVY, -4 if (x + y) % 3 else 8))
    return S(NAVY_D)


def brow_paint(face, x, y, w, h):
    """A heavy brow ridge: dark navy plates, a darker overhang underneath."""
    if face == "bottom":
        return S(shade(NAVY_D, -8))
    if face == "top":
        return S(shade(NAVY, 10) if (x // 2 + y // 2) % 2 else NAVY)
    if y == h - 1:
        return S(shade(NAVY_D, -6))
    return S(NAVY if (x // 2 + y) % 3 else shade(NAVY, 12))


def horn_paint(part):
    """Ivory horns with ridges, darkening toward the tip (part 0 = base, 2 = tip)."""
    def fn(face, x, y, w, h):
        base = mix(HORN, HORN_D, (0.0, 0.35, 0.75)[part])
        if face in ("front", "back"):
            return S(shade(base, -10))
        along = x
        if face in SIDES:
            along = x if face == "side_b" else w - 1 - x
        if face in ("top", "bottom"):
            along = h - 1 - y
        if along % 2 == 1:
            return S(shade(base, -22))
        return S(base)
    return fn


def frill_membrane(s, piv):
    """A frill's fan: dark teal, rays, and a glowing outer edge (r = the distance out from the frill's root)."""
    def fn(face, X, Y, Z, i, j):
        r = math.hypot(abs(X - piv[0]), (Y - piv[1]) * 0.8)
        if r > 11.0 or abs(X - piv[0]) > 11.6:
            return G(GLOWC)
        if r > 9.6:
            return S(mix(FIN, GLOWC, 0.45))
        if face in ("top", "bottom") and abs(Y - piv[1]) > 4:
            return G(GLOWC)
        return S(FIN if hashed(i, j, int(r)) > 10 else FIN_D)
    return fn


def frill_ray(piv):
    """A frill's spine (a fn for at()): dark, its outer end glowing."""
    def fn(face, X, Y, Z, i, j):
        out = abs(X - piv[0])
        if out > 12 or (face in SIDES and abs(X) > abs(piv[0]) + 1):
            return G(GLOWW)
        return S(FIN_D if int(out) % 3 else NAVY_D)
    return fn


def whisker_paint(tip):
    def fn(face, x, y, w, h):
        if face in ("front", "back"):
            return G(GLOWC) if tip and face == "back" else S(NAVY_D)
        along = (x if face == "side_b" else w - 1 - x) if face in SIDES else (h - 1 - y)
        n = w if face in SIDES else h
        if tip and along >= n - 3:
            return G(GLOWC if along < n - 1 else GLOWW)
        return S(TEAL if along % 3 else shade(TEAL, -20))
    return fn


def skin_nub(face, x, y, w, h):
    return S(NAVY)


def tongue_paint(face, x, y, w, h):
    if face == "bottom":
        return S(shade(TONGUE, -30))
    return S(TONGUE if (x + y) % 5 else shade(TONGUE, 18))


# ---- head animations
def sw(speed, amp, phase=0, base=0):
    """A Molang sine wave on q.life_time (Molang's math.sin takes degrees)."""
    return f"{base} + math.sin(q.life_time * {speed} + {phase}) * {amp}"


def oneshot(length, frames):
    """A hold-on-last-frame animation from {time: pose}; every pose names the same bones and channels."""
    bones = {}
    for t in sorted(frames):
        for b, chans in frames[t].items():
            for ch, v in chans.items():
                bones.setdefault(b, {}).setdefault(ch, {})[str(round(float(t), 3))] = v
    return {"loop": "hold_on_last_frame", "animation_length": length, "bones": bones}


def head_pose(pos=(0, 0, 0), rot=(0, 0, 0), jaw=8, crest=0, crest_up=1.0, frill_y=0, frill_z=0, whisk1=(0, 0),
              whisk2=(0, 0), tongue_pos=(0, 0, 0), tongue_rot=(0, 0, 0), lids=0):
    """A whole head pose (for the one-shot): frill_y + fans the frills forward, frill_z + droops them; whisk = (x, y)
    turns of the whisker bones (y + swings the left whisker outward, the right one is mirrored)."""
    def r(v):
        return [round(c, 2) if isinstance(c, (int, float)) else c for c in v]
    return {"head": {"position": r(pos), "rotation": r(rot)},
            "jaw": {"rotation": [jaw, 0, 0]},
            "crest": {"rotation": [crest, 0, 0], "scale": [1, crest_up, 1]},
            "frill_l": {"rotation": [0, frill_y, frill_z]}, "frill_r": {"rotation": [0, -frill_y, -frill_z]},
            "whisker_l1": {"rotation": [whisk1[0], whisk1[1], 0]}, "whisker_r1": {"rotation": [whisk1[0], -whisk1[1], 0]},
            "whisker_l2": {"rotation": [whisk2[0], whisk2[1], 0]}, "whisker_r2": {"rotation": [whisk2[0], -whisk2[1], 0]},
            "tongue": {"position": r(tongue_pos), "rotation": r(tongue_rot)},
            "lid_l": {"position": [0, lids, 0]}, "lid_r": {"position": [0, lids, 0]}}


def mirror_pair(bones, left, right, chans):
    """Copies the left bone's channels to the right one, mirrored (y and z turns flip sign)."""
    out = {}
    for ch in chans:
        v = bones[left][ch]
        out[ch] = [v[0], f"-({v[1]})" if isinstance(v[1], str) else -v[1], f"-({v[2]})" if isinstance(v[2], str) else -v[2]]
    bones[right] = out


def head_anims():
    A = {}
    # ---- swim: jaw a little open and working, frills fanning slowly, whiskers waving, the head weaving
    sp = 70
    swim = {"head": {"rotation": [sw(sp * 2, 2), sw(sp, 5), sw(sp, 2.5, 90)]},
            "jaw": {"rotation": [sw(120, 5, 0, 9), 0, 0]},
            "crest": {"rotation": [sw(60, 3), 0, 0], "scale": [1, sw(60, 0.06, 90, 1), 1]},
            "frill_l": {"rotation": [0, sw(80, 9), sw(80, 6, 70)]},
            "whisker_l1": {"rotation": [sw(100, 7), sw(80, 9, 40), 0]},
            "whisker_l2": {"rotation": [sw(100, 12, -60), sw(80, 14, -30), 0]},
            "pupil_l": {"position": [0, 0, sw(35, 0.6)]}, "pupil_r": {"position": [0, 0, sw(35, 0.6)]}}
    mirror_pair(swim, "frill_l", "frill_r", ["rotation"])
    mirror_pair(swim, "whisker_l1", "whisker_r1", ["rotation"])
    mirror_pair(swim, "whisker_l2", "whisker_r2", ["rotation"])
    A["swim"] = {"loop": True, "bones": swim}

    # ---- windup (0.9 s): pulls back and lifts, jaws wide, crest and frills flare, a shake at the end
    back = dict(pos=(0, 5, 12), jaw=45, crest=8, crest_up=1.4, frill_y=24, frill_z=-10, whisk1=(14, 12), whisk2=(10, 8))
    A["windup"] = oneshot(0.9, {
        0.0: head_pose(jaw=9),
        0.45: head_pose(rot=(-14, 0, 0), **back),
        0.55: head_pose(rot=(-15, 0, 0), **back),
        0.62: head_pose(rot=(-14, 5, 4), **back),
        0.69: head_pose(rot=(-15, -5, -4), **back),
        0.76: head_pose(rot=(-14, 5, 4), **back),
        0.83: head_pose(rot=(-15, -5, -4), **back),
        0.9: head_pose(rot=(-14, 0, 0), **back)})

    # ---- lunge: stretched forward, jaws wide, crest and frills flat back, whiskers streaming, a fast small shake
    lunge = {"head": {"position": [0, 0, -8], "rotation": [sw(1300, 2), sw(1700, 3), sw(1100, 2.5)]},
             "jaw": {"rotation": [sw(1400, 3, 0, 44), 0, 0]},
             "crest": {"rotation": [-22, 0, 0], "scale": [1, 0.42, 1]},
             "frill_l": {"rotation": [0, -32, sw(1500, 3, 0, -4)]},
             "whisker_l1": {"rotation": [sw(1600, 3, 0, 10), -38, 0]},
             "whisker_l2": {"rotation": [sw(1600, 4, 60, 12), sw(1600, 4, 0, 26), 0]}}
    mirror_pair(lunge, "frill_l", "frill_r", ["rotation"])
    mirror_pair(lunge, "whisker_l1", "whisker_r1", ["rotation"])
    mirror_pair(lunge, "whisker_l2", "whisker_r2", ["rotation"])
    A["lunge"] = {"loop": True, "bones": lunge}

    # ---- tired: head hanging nose-down and rolled, jaw slack, tongue lolling, eyes rolling under drooping lids
    tired = {"head": {"position": [0, -3, 0], "rotation": [sw(45, 2, 0, 15), sw(30, 5), sw(45, 2, 90, 12)]},
             "jaw": {"rotation": [sw(50, 3, 0, 24), 0, 0]},
             "tongue": {"position": [0, 3.2, -7], "rotation": [sw(50, 5, 40, 42), sw(35, 4, 0, -44), 0]},
             "crest": {"rotation": [-14, 0, 0], "scale": [1, 0.55, 1]},
             "frill_l": {"rotation": [0, -18, sw(40, 4, 0, 32)]},
             "whisker_l1": {"rotation": [sw(40, 3, 0, -42), -14, 0]},
             "whisker_l2": {"rotation": [sw(40, 4, 50, -26), -6, 0]},
             "lid_l": {"position": [0, -2.6, 0]}, "lid_r": {"position": [0, -2.4, 0]},
             "pupil_l": {"position": [0, "math.cos(q.life_time * 330) * 1.0", "math.sin(q.life_time * 330) * 1.6"]},
             "pupil_r": {"position": [0, "math.cos(q.life_time * 330 + 180) * 1.0",
                                      "math.sin(q.life_time * 330 + 180) * 1.6"]}}
    mirror_pair(tired, "frill_l", "frill_r", ["rotation"])
    mirror_pair(tired, "whisker_l1", "whisker_r1", ["rotation"])
    mirror_pair(tired, "whisker_l2", "whisker_r2", ["rotation"])
    A["tired"] = {"loop": True, "bones": tired}

    # ---- roar: head thrown up, jaws as wide as they go, crest and frills fully flared and shaking
    roar = {"head": {"position": [0, 6, 5], "rotation": [sw(900, 2, 0, -50), sw(700, 3), sw(1100, 3)]},
            "jaw": {"rotation": [sw(1300, 2.5, 0, 56), 0, 0]},
            "tongue": {"position": [0, 1.8, -2], "rotation": [sw(800, 4, 0, -10), 0, 0]},
            "crest": {"rotation": [sw(1500, 4, 0, 10), 0, 0], "scale": [1, sw(1500, 0.06, 90, 1.45), 1]},
            "frill_l": {"rotation": [0, sw(1200, 5, 0, 30), sw(1000, 8, 0, -16)]},
            "whisker_l1": {"rotation": [sw(800, 8, 0, 22), sw(900, 8, 0, 14), 0]},
            "whisker_l2": {"rotation": [sw(800, 10, 70, 16), sw(900, 10, 70, 10), 0]}}
    mirror_pair(roar, "frill_l", "frill_r", ["rotation"])
    mirror_pair(roar, "whisker_l1", "whisker_r1", ["rotation"])
    mirror_pair(roar, "whisker_l2", "whisker_r2", ["rotation"])
    A["roar"] = {"loop": True, "bones": roar}

    # ---- coil: head turned 25 degrees to its LEFT (+x: -y turns the nose that way), banked into the turn, jaws
    # snapping open and shut, crest half up
    snap = "math.max(0, math.sin(q.life_time * 540)) * 34 + 3"
    coil = {"head": {"rotation": [sw(90, 2), sw(70, 3, 0, -25), 8]},
            "jaw": {"rotation": [snap, 0, 0]},
            "crest": {"rotation": [-6, 0, 0], "scale": [1, 0.8, 1]},
            "frill_l": {"rotation": [0, sw(140, 6, 0, 8), sw(140, 4, 60)]},
            "whisker_l1": {"rotation": [sw(120, 5), sw(110, 8, 0, -8), 0]},
            "whisker_l2": {"rotation": [sw(120, 8, -60), sw(110, 12, -40), 0]},
            "pupil_l": {"position": [0, 0, -1.2]}, "pupil_r": {"position": [0, 0, -1.2]}}
    mirror_pair(coil, "frill_l", "frill_r", ["rotation"])
    mirror_pair(coil, "whisker_l1", "whisker_r1", ["rotation"])
    mirror_pair(coil, "whisker_l2", "whisker_r2", ["rotation"])
    A["coil"] = {"loop": True, "bones": coil}
    return A


# ================================================================ one body piece
def serpent_body():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    m.bone("pitch", "root", (0, SPINE_Y, 0))
    m.bone("body", "pitch", (0, SPINE_Y, 0))
    octa(m, "body", -16, 16, 14, 14, hide(0, stripe=lambda Z: (1.0, 1.0)))
    m.bone("fin", "body", (0, 27.5, 0))
    for k in range(3):
        z0 = -12 + 8 * k
        b = m.bone(f"fin{k + 1}", "fin", (0, 27.5, z0 + 1))
        dorsal(m, b, z0, 8, 8, 27.5)
    m.anims = body_anims()
    return m.done()


def body_anims():
    A = {}
    swim = {"body": {"scale": [sw(100, 0.025, 0, 1), sw(100, 0.025, 0, 1), 1]},
            "fin": {"rotation": [0, 0, sw(110, 3)]}}
    for k in range(3):
        swim[f"fin{k + 1}"] = {"rotation": [sw(220, 4, -k * 60), 0, sw(220, 9, -k * 60)]}
    A["swim"] = {"loop": True, "bones": swim}
    tired = {"body": {"position": [0, sw(35, 0.7, 0, -1.5), 0], "rotation": [0, 0, sw(35, 1.5, 90, 4)],
                      "scale": [1.02, 0.97, 1]},
             "fin": {"rotation": [0, 0, sw(40, 4, 0, 62)]}}
    for k in range(3):
        tired[f"fin{k + 1}"] = {"rotation": [0, 0, sw(40, 3, -k * 50, 4)]}
    A["tired"] = {"loop": True, "bones": tired}
    return A


# ================================================================ the tail
# sections: (bone, pivot z, [(z0, z1, half width)], dorsal fin (z0, length, tall) or None)
TAIL = [("tail1", -10, [(-16, 2, 14.0), (0, 14, 12.0)], [(-12, 8, 7), (-4, 8, 5.5), (4, 8, 4)]),
        ("tail2", 12, [(12, 28, 9.5)], [(12, 8, 3.5), (20, 8, 2.5)]),
        ("tail3", 26, [(26, 42, 7.0)], [(28, 8, 2)]),
        ("tail4", 40, [(40, 54, 4.5)], None)]
FAN_Z = 49            # where the tail fan's rays start
FAN_R = 30            # how far they reach
FAN_HALF = 52         # the fan's half angle (degrees)


def tail_stripe(Z):
    """The stripe fades out along the tail and closes in on the spine as the tail narrows."""
    return clamp(1 - (Z + 4) / 34), clamp(1 - (Z + 10) / 70, 0.35, 1.0)


def serpent_tail():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    m.bone("pitch", "root", (0, SPINE_Y, 0))
    skin = hide(0, stripe=tail_stripe)
    parent = "pitch"
    for bone, pz, secs, fins in TAIL:
        m.bone(bone, parent, (0, SPINE_Y, pz))
        for n, (z0, z1, hw) in enumerate(secs):
            octa(m, bone, z0, z1, hw, hw, skin, ends=(bone == "tail1" and n == 0, True))
        for (z0, length, tall) in fins or ():
            top = SPINE_Y + max(hw for a, b, hw in secs if a <= z0 + 2 <= b) - 0.5
            dorsal(m, bone, z0, length, tall, top, spine=tall > 3)
        parent = bone
    # the fan: stepped plates make a wide round fan, glowing rays and a glowing rim
    m.bone("fan", "tail4", (0, SPINE_Y, FAN_Z))
    step = 3
    for k in range(FAN_R // step):
        a, b = k * step, (k + 1) * step
        mid = min(b, FAN_R - 0.5)
        hh = min(math.tan(math.radians(FAN_HALF)) * (mid + 1.5), math.sqrt(max(0.0, FAN_R ** 2 - a ** 2)))
        hh = max(hh, 3.0)
        o = (-0.7, SPINE_Y - hh, FAN_Z + a - 0.5)
        pbox(m, "fan", o, (1.4, 2 * hh, step + 0.5), fan_paint)
    for ang in (-44, -22, 0, 22, 44):
        m.box("fan", (-1.0, SPINE_Y - 1.0, FAN_Z - 1), (2.0, 2.0, FAN_R + 0.5), fan_ray,
              rotation=(ang, 0, 0), pivot=(0, SPINE_Y, FAN_Z))
    m.anims = tail_anims()
    return m.done()


def fan_paint(face, X, Y, Z, i, j):
    dz, dy = Z - FAN_Z, Y - SPINE_Y
    r = math.hypot(dz, dy)
    if r > FAN_R - 1.6:
        return G(GLOWW if r > FAN_R - 0.6 else GLOWC)
    ang = math.degrees(math.atan2(dy, max(0.01, dz)))
    if abs(ang) > FAN_HALF - 4 and r > 6:
        return G(GLOWC)                                         # (the fan's upper and lower edges)
    k = (ang + 11) % 22
    if abs(k - 11) > 8.5 and r > 4:
        return S(mix(FIN, GLOWC, 0.35))                         # (between the rays: lighter streaks)
    return S(FIN if hashed(i, j, int(r)) > 8 else FIN_D)


def fan_ray(face, x, y, w, h):
    if face in ("front", "back"):
        return G(GLOWW) if face == "back" else S(FIN_D)
    along = (x if face == "side_b" else w - 1 - x) if face in SIDES else (h - 1 - y)
    n = w if face in SIDES else h
    if along >= n - 4:
        return G(GLOWC)
    return S(FIN_D if along % 4 else NAVY_D)


def tail_anims():
    A = {}
    sp = 130
    swim = {"tail1": {"rotation": [0, sw(sp, 5), 0]},
            "tail2": {"rotation": [0, sw(sp, 9, -50), 0]},
            "tail3": {"rotation": [0, sw(sp, 13, -100), 0]},
            "tail4": {"rotation": [0, sw(sp, 16, -150), 0]},
            "fan": {"rotation": [0, sw(sp, 14, -200), 0]}}
    A["swim"] = {"loop": True, "bones": swim}
    sp = 35
    tired = {"tail1": {"rotation": [-3, sw(sp, 3), 0]},
             "tail2": {"rotation": [-7, sw(sp, 4, -40), 0]},
             "tail3": {"rotation": [-10, sw(sp, 5, -80), 0]},
             "tail4": {"rotation": [-12, sw(sp, 6, -120), 0]},
             "fan": {"rotation": [-10, sw(sp, 6, -160), sw(sp, 4, -100, 14)]}}
    A["tired"] = {"loop": True, "bones": tired}
    return A


MODELS = {"boss_serpent": boss_serpent, "serpent_body": serpent_body, "serpent_tail": serpent_tail}
GLOW = {"boss_serpent": True, "serpent_body": True, "serpent_tail": True}
TEXTURE_WIDTH = {"boss_serpent": 256, "serpent_body": 128, "serpent_tail": 256}
