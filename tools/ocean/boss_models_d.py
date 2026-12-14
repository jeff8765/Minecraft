"""Boss models (d): "The Foggy Dutchman", an old wrecked ghost ship that sails by itself. Built natively BIG, same
rules as dive_models.py: sizes in model pixels (16 = one block), the BOW points to -z, y = 0 is the keel, centred on
x = 0 and z = 0; the -x side is the ship's right (bones ending _r), +x its left (_l).

    MODELS["boss_ship"]() -> {"bones": [...], "anims": {name: animation body}}
    GLOW["boss_ship"]     -> True (ghostly green GLOW_ALPHA pixels: render it with entity_emissive)
    TEXTURE_WIDTH[...]    -> 512 (hand it to blocks.texture(cubes, width=...))

Sizes: hull 208 px long (z -104 .. 104; the stem post, figurehead and bowsprit poke a little further forward, the
rudder a little further back), 72 px wide amidships, keel at y = 0, WATERLINE at y = 24, main deck at y = 64,
forecastle deck 72, stern castle deck 88, mast tops 178 (fore) and 186 (main).

Bones worth knowing:
  root           the whole ship (pivot on the waterline in the middle): sink / rise / rocking / listing move it
  hull           everything else hangs on it (shudders and the broadside's kick)
  lids_r, lids_l the three cannon-port lids of each side (hinged along their top edge; open = turned up and out)
  cannons_r/_l   the three cannons of each side (roll OUT by a position move; hidden inside the hull at rest)
  sail_fore, sail_fore_top, sail_main, sail_main_top   the four tattered sails (pivot on their yard: they swing,
                 billow and droop by scaling y)
  lantern_bow, lantern_mast, lantern_stern             the three glowing lanterns (pivot where they hang)
  flag           the ragged flag at the main mast top; wheel: the ship's wheel on the stern castle (turns about z)
  figurehead     the fish under the bowsprit (has a rest turn: never animate it)

Cannon muzzles when rolled out (model px): x = -47 (right side) / +47 (left side), y = 48, z = -24, 4 and 32.

`python tools/preview_ocean_boss_d.py <folder> [<scratch folder>]` draws it in its key poses and checks it.
"""
import math

from .common import mix, shade
from .dive_models import Model, GLOW_ALPHA
from .dive_models_floor import hashed

# ================================================================ colours
WOOD = (84, 68, 52)
WOOD_D = (56, 45, 36)
WOOD_DD = (32, 27, 24)
WOOD_L = (122, 104, 80)
WOOD_G = (78, 84, 64)          # old, damp, greyish-green boards
DECK_C = (100, 86, 66)
SLIME = (46, 72, 56)
WEED = (56, 120, 62)
WEED_D = (34, 80, 46)
BARN = (198, 194, 178)
BARN_D = (112, 108, 98)
IRON = (52, 56, 60)
IRON_L = (96, 102, 106)
RUST = (124, 76, 46)
ROPE = (106, 94, 70)
SAIL = (158, 168, 148)
SAIL_D = (118, 130, 112)
SAIL_L = (186, 194, 174)
LID_IN = (128, 46, 40)         # gun-port lids are red inside (shows when they open)
GHOST = (110, 255, 150)
GHOST_L = (205, 255, 220)
GHOST_D = (44, 168, 96)
FLAG_C = (30, 30, 36)
BONE = (228, 224, 202)
GILT = (156, 132, 66)


def S(c):
    return (c[0], c[1], c[2], 255)


def G(c):
    return (c[0], c[1], c[2], GLOW_ALPHA)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


SIDES = ("side_a", "side_b")

# ================================================================ the ship's measurements
WL = 24                       # the waterline
DECK = 64                     # main deck
FC = 72                       # forecastle deck
CASTLE = 88                   # stern castle deck
FORE_Z, MAIN_Z = -46, 8       # the masts
FORE_TOP, MAIN_TOP = 178, 186
PORT_Z = (-24, 4, 32)         # cannon ports (the same on both sides)
PORT_Y = (44, 52)             # the opening, bottom .. top
HINGE_Y = 53                  # the lids' hinge line
HW_MID = 36                   # half the width amidships
ROLL_OUT = 12                 # how far the cannons roll out

# hull sections: (z from, z to, half width, lowest y, deck y)
SECTIONS = [(-104, -97, 6, 44, FC), (-97, -90, 12, 32, FC), (-90, -82, 17, 20, FC), (-82, -72, 22, 9, FC),
            (-72, -60, 27, 2, DECK), (-60, -48, 31, 0, DECK), (-48, -36, 34, 0, DECK),
            (-36, -6, 36, 0, DECK), (-6, 24, 36, 0, DECK), (24, 60, 36, 0, DECK),
            (60, 80, 35, 0, CASTLE), (80, 94, 33, 0, CASTLE), (94, 104, 30, 3, CASTLE)]
# the stepped round bottom: (y from, y to, share of the half width)
LAYERS = [(0, 5, None), (5, 16, 0.6), (16, 30, 0.86), (30, None, 1.0)]

# missing planks (a green glow inside): (side, z middle, y bottom, half length, plank rows)
HOLES = [(-1, -55, 36, 5, 2), (-1, 15, 32, 5, 1), (-1, 47, 36, 6, 1), (-1, 88, 60, 4, 1), (-1, -78, 52, 3, 1),
         (1, -42, 40, 5, 1), (1, 18, 36, 6, 2), (1, 72, 64, 4, 1), (1, -64, 32, 5, 1), (1, 46, 28, 4, 1)]
CASTLE_WINDOWS = (70, 87)     # side windows of the stern castle (z middles)
STERN_WINDOWS = (-20, -7, 7, 20)


def half_width(z):
    for z0, z1, hw, base, top in SECTIONS:
        if z0 <= z < z1:
            return hw
    return 30


# ================================================================ a painter that knows where each pixel is
def at(origin, size, fn):
    """A painter handing fn(face, X, Y, Z, i, j) the MODEL position of each pixel, laid out the way the game's box UV
    is (ants/bosses_gen.face_frames: side_a is the -x side; on top and bottom the first row is the back end)."""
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


def wb(m, bone, origin, size, fn, rotation=None, pivot=None):
    m.box(bone, origin, size, at(origin, size, fn), rotation=rotation, pivot=pivot)


# ================================================================ painters
def boards(u, Y, salt, length=22, rows=4):
    """Weathered planks running along u, `rows` pixels high: seams, staggered board ends, light worn and damp
    green-grey boards, grain speckles."""
    row = math.floor(Y / rows)
    off = hashed(row, salt, 3) % length
    board = math.floor((u + off) / length)
    k = hashed(row, board, salt)
    base = WOOD_L if k < 12 else WOOD_G if k < 26 else WOOD_D if k < 36 else WOOD
    if Y % rows < 1:
        return shade(base, -30)
    if (u + off) % length < 1:
        return shade(base, -28)
    n = hashed(int(u * 2), int(Y * 2), salt, 7)
    if n < 7:
        return shade(base, -14)
    if n > 95:
        return shade(base, 12)
    return base


def hole_at(side, Z, Y):
    """-> None, "edge" or "in" for a missing plank."""
    for s, zc, y0, hl, n in HOLES:
        if s != side or not (y0 <= Y < y0 + 4 * n):
            continue
        h = hl + hashed(int(Y), zc, 5) % 3 - 1
        d = abs(Z - zc)
        if d < h:
            if d > h - 1 or Y < y0 + 0.6 or Y > y0 + 4 * n - 0.6:
                return "edge"
            return "in"
    return None


def ghost_glow(Z, Y, salt=0):
    """The green light inside a hole: mostly mid green, brighter flecks."""
    k = hashed(int(Z * 2), int(Y * 2), salt, 13)
    return G(GHOST_L) if k < 10 else G(GHOST) if k < 70 else G(GHOST_D)


def window(du, dv, hw, hh):
    """A glowing window: du, dv from its middle. -> colour or None (outside)."""
    if abs(du) > hw or abs(dv) > hh:
        return None
    if abs(du) > hw - 1 or abs(dv) > hh - 1:
        return S(WOOD_DD)
    if abs(du) < 0.5 or abs(dv) < 0.5:
        return S(shade(WOOD_DD, 8))                       # the window bars
    return G(GHOST_L) if abs(du) < hw * 0.45 and abs(dv) < hh * 0.45 else G(GHOST)


def hull_paint(top):
    def fn(face, X, Y, Z, i, j):
        if face == "bottom":
            return S(SLIME if hashed(i, j, 3) > 12 else shade(SLIME, -16))
        if face == "top":
            return deck_paint(X, Y, Z, i, j)
        side = -1 if face == "side_a" else 1 if face == "side_b" else 0
        u = Z if side else X
        # glowing things first: ports, holes, windows
        if side:
            if -36 < Z < 60:
                for pz in PORT_Z:
                    if abs(Z - pz) < 6 and PORT_Y[0] - 1 <= Y < PORT_Y[1] + 1:
                        if abs(Z - pz) > 5 or Y < PORT_Y[0] or Y >= PORT_Y[1]:
                            return S(WOOD_DD)
                        d = max(abs(Z - pz) / 5, abs(Y - 48) / 4)
                        return G(GHOST_L) if d < 0.45 else G(GHOST) if d < 0.8 else G(GHOST_D)
            hole = hole_at(side, Z, Y)
            if hole == "edge":
                return S(WOOD_DD)
            if hole == "in":
                return ghost_glow(Z, Y, side)
            if Z > 60 and 68 <= Y < 82:
                for wz in CASTLE_WINDOWS:
                    c = window(Z - wz, Y - 75, 4, 6)
                    if c:
                        return c
        if face == "back" and Z > 103 and 66 <= Y < 82:
            for wx in STERN_WINDOWS:
                c = window(X - wx, Y - 74, 5, 7)
                if c:
                    return c
        if face == "front" and 59 < Z < 61 and Y >= DECK:
            # the front of the stern castle (the steps go up in the middle): two windows
            for wx in (-20, 20):
                c = window(X - wx, Y - 77, 4, 5)
                if c:
                    return c
        if face == "back" and -73 < Z < -71 and Y >= DECK and abs(X) < 5:
            return S(WOOD_DD if abs(X) > 4 or Y > DECK + 7 else shade(WOOD_D, -10))   # forecastle door
        base = boards(u, Y, side + 2)
        # the wale (a thick dark band under the deck) and the lighter capping along the top
        if 56 <= Y < 59:
            base = WOOD_DD if Y < 58 else shade(WOOD_D, 10)
            if side and int(Z) % 16 == 0:
                base = IRON_L                                   # bolt heads
        elif Y > top - 1.2:
            base = WOOD_L
        # low down: slime, seaweed and barnacles
        if Y < WL + 6:
            t = clamp((WL + 6 - Y) / 6) * 0.45 if Y >= WL else 0.55 + 0.35 * clamp((WL - Y) / WL)
            base = mix(base, SLIME, t)
            c = math.floor(u / 2)
            n = hashed(c, side, 77)
            if n < 26:
                L = 4 + hashed(c, side, 78) % 14
                if WL + 3 - L < Y < WL + 3:
                    return S(WEED if int(Y) % 3 else WEED_D)
            if 10 < Y < 30:
                cu, cv = math.floor(u / 3), math.floor(Y / 3)
                if hashed(cu, cv, side, 41) < 9:
                    du, dv = u - 3 * cu, Y - 3 * cv
                    if 1 < du < 2 and 1 < dv < 2:
                        return S(BARN_D)
                    if not ((du < 1 or du > 2) and (dv < 1 or dv > 2)):
                        return S(BARN)
        return S(base)
    return fn


def deck_paint(X, Y, Z, i, j):
    """Deck boards running fore and aft, a few missing (a green glow from the hold below)."""
    col = math.floor((X + 100) / 5)
    off = hashed(col, 5) % 26
    board = math.floor((Z + off) / 26)
    k = hashed(col, board, int(Y))
    if abs(Y - DECK) < 0.5 and k < 3 and abs(X) < 26 and abs(Z - MAIN_Z) > 10 and abs(Z - FORE_Z) > 10:
        if (X + 100) % 5 < 1 or (Z + off) % 26 < 2 or (Z + off) % 26 > 24:
            return S(WOOD_DD)
        return ghost_glow(X, Z, 3)
    base = WOOD_L if k < 14 else WOOD_G if k < 30 else shade(DECK_C, -10) if k < 45 else DECK_C
    if (X + 100) % 5 < 1:
        return S(shade(base, -34))
    if (Z + off) % 26 < 1:
        return S(shade(base, -30))
    n = hashed(int(X * 2), int(Z * 2), 9)
    if n < 6:
        return S(shade(base, -16))
    if (int(Z) + col) % 9 == 0 and int(X * 2) % 5 == 0:
        return S(IRON_L)                                        # nail heads
    return S(base)


def rail_paint(height_top, balusters=False):
    """A bulwark / rail: planks, a light capping rail on top, dark gaps between balusters (castle rails)."""
    def fn(face, X, Y, Z, i, j):
        if face == "top":
            return S(WOOD_L if hashed(i, j, 4) > 10 else shade(WOOD_L, -14))
        if face == "bottom":
            return S(WOOD_D)
        u = Z if face in SIDES else X
        if Y > height_top - 1.5:
            return S(shade(WOOD_L, -8))
        if balusters and Y > height_top - 6 and (u + 100) % 4 >= 2:
            return S(WOOD_DD)
        return S(boards(u, Y, 9, 16, 3))
    return fn


def mast_paint(face, X, Y, Z, i, j):
    if face in ("top", "bottom"):
        return S(WOOD_L if (i + j) % 3 else WOOD)
    if Y % 18 < 1.5:
        return S(IRON if Y % 18 < 1 else IRON_L)
    u = Z if face in SIDES else X
    k = hashed(int((u + 20) * 2), 3)
    return S(shade(WOOD, -14) if k < 22 else shade(WOOD, 10) if k > 90 else WOOD)


def yard_paint(face, X, Y, Z, i, j):
    if abs(X) % 12 < 1.2:
        return S(ROPE)                                          # lashings
    k = hashed(int(Y * 2), int(Z * 2), 8)
    return S(shade(WOOD_D, 10) if k < 30 else WOOD_D if k < 60 else WOOD)


def rope_paint(face, x, y, w, h):
    return S(shade(ROPE, -16) if y % 3 == 0 else ROPE)


def sail_paint(bottom, holes, salt):
    """A tattered grey-green sail: seams, stains, a patch, holes (dark, with a ghostly green rim), a frayed hem."""
    def fn(face, X, Y, Z, i, j):
        if face not in ("front", "back"):
            return S(SAIL_D)
        for hx, hy, r in holes:
            d = math.hypot(X - hx, (Y - hy) * 1.15)
            if d < r - 1:
                return S((36, 44, 40))
            if d < r:
                return G(GHOST_D) if hashed(int(X * 2), int(Y * 2), salt) < 45 else S((88, 92, 76))
        if Y < bottom + 2:
            return S(shade(SAIL_D, -24)) if (i + int(Y)) % 2 else S(SAIL_D)   # frayed hem
        base = mix(SAIL_L, SAIL, 0.6)
        base = mix(base, SAIL_D, clamp((140 - Y) / 80) * 0.5)
        blot = hashed(math.floor(X / 6), math.floor(Y / 6), salt)
        if blot < 18:
            base = mix(base, SAIL_D, 0.55)
        elif blot > 92:
            base = mix(base, (130, 116, 84), 0.4)                         # old brown stains
        if (X + 64) % 9 < 1:
            base = shade(base, -18)                                         # seams between the cloths
        n = hashed(i, j, salt, 2)
        if n < 6:
            base = shade(base, -12)
        return S(base)
    return fn


def lantern_glass(face, x, y, w, h):
    if face in ("top", "bottom"):
        return S(IRON)
    if x in (0, w - 1) or y in (0, h - 1):
        return S(IRON)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    if abs(x - cx) < w * 0.25 and abs(y - cy) < h * 0.3:
        return G(GHOST_L)
    return G(GHOST)


def iron_paint(face, x, y, w, h):
    k = hashed(x, y, w, h, len(face))
    return S(RUST if k < 18 else IRON_L if k > 88 else IRON)


def cannon_paint(sign):
    """A cannon barrel lying along x; its outer end (sign: -1 = the -x end) is the muzzle with a dark bore."""
    def fn(face, X, Y, Z, i, j):
        outer = (face == "side_a" and sign < 0) or (face == "side_b" and sign > 0)
        if outer:
            if any(math.hypot(Z - pz, Y - 48) < 1.6 for pz in PORT_Z):
                return S((14, 14, 16))                          # the bore
            return S(IRON_L)
        if face == "top":
            return S(IRON_L if hashed(i, j, 2) > 30 else IRON)
        k = hashed(i, j, len(face), 6)
        return S(RUST if k < 10 else IRON)
    return fn


def lid_paint(sign):
    """A gun-port lid on the -x (sign -1) or +x side: dark planks and iron hinge straps outside, red inside."""
    def fn(face, X, Y, Z, i, j):
        outer = (face == "side_a" and sign < 0) or (face == "side_b" and sign > 0)
        inner = face in SIDES and not outer
        if inner:
            return S(shade(LID_IN, -20) if (i in (0,) or j in (0,)) else LID_IN)
        if not outer:
            return S(WOOD_D)
        if abs(Y - (HINGE_Y - 2)) < 1 or abs(Y - (PORT_Y[0] + 1.5)) < 1:
            return S(IRON if int(Z) % 4 else IRON_L)
        k = hashed(math.floor(Z / 3), 11)
        b = WOOD_D if k < 50 else shade(WOOD_D, 10)
        return S(shade(b, -18) if Z % 3 < 0.8 else b)
    return fn


def flag_paint(face, X, Y, Z, i, j):
    """A ragged black flag with a pale fish skeleton on it (and a glowing eye)."""
    if face not in SIDES:
        return S(FLAG_C)
    z0 = MAIN_Z + 4                       # the flag starts just behind the mast
    dz, y = Z - z0, Y - 176
    if dz > 30 and (i + j) % 2:
        return S((52, 52, 58))            # frayed end
    if 4 < dz < 9 and abs(y) < 3:          # the head
        if 5.5 < dz < 7 and 0.5 < y < 2:
            return G(GHOST)
        return S(BONE)
    if 9 <= dz < 25 and abs(y) < 0.6:      # the spine
        return S(BONE)
    if 9 <= dz < 23 and int(dz) % 3 == 1 and abs(y) < 3.5 - (dz - 9) * 0.1:
        return S(BONE)                     # ribs
    if 25 <= dz < 28 and abs(abs(y) - (dz - 25)) < 0.8:
        return S(BONE)                     # the tail
    return S(FLAG_C if hashed(i, j, 31) > 8 else (46, 46, 52))


def fish_paint(face, X, Y, Z, i, j):
    """The figurehead: an old carved fish, grey-green wood with gilding worn away, glowing eyes."""
    if face == "front" and Z < -124.5:
        if abs(abs(X) - 2) < 1.1 and abs(Y - 59) < 1.1:
            return G(GHOST_L)
        if abs(Y - 55.5) < 0.6:
            return S(WOOD_DD)                                   # the mouth
    if face in SIDES and Z < -118:
        if abs(Z + 122.5) < 1.6 and abs(Y - 59) < 1.6:
            return G(GHOST_L if abs(Z + 122.5) < 0.8 and abs(Y - 59) < 0.8 else GHOST)
        if abs(Y - 55.5) < 0.6 and Z < -121:
            return S(WOOD_DD)
        if abs(Z + 118.6) < 0.5:
            return S(shade(GILT, -50))                          # the gill line
    if face == "bottom" or (face in SIDES and Y < 54.5):
        return S(mix(GILT, BONE, 0.45))                         # pale belly
    if face in SIDES and Z > -117 and int(Z) % 3 == 0 and int(Y) % 3 != 0:
        return S(shade(GILT, -34))                              # rows of scales
    k = hashed(i, j, len(face), 3)
    return S(shade(GILT, -12) if k < 20 else GILT)


def fin_paint(face, x, y, w, h):
    return S(shade(GILT, -30) if x % 2 else mix(GILT, WOOD_G, 0.5))


def wheel_paint(face, x, y, w, h):
    k = hashed(x, y, w, h, len(face))
    return S(WOOD_L if k > 40 else shade(WOOD_L, -18))


def hub_paint(face, x, y, w, h):
    return S(GILT if (x + y) % 3 else shade(GILT, -30))


def weed_paint(face, x, y, w, h):
    return S(WEED_D if (x + y // 3) % 3 == 0 else WEED)


def barnacle_paint(face, x, y, w, h):
    if face in ("side_a", "side_b") and abs(x - (w - 1) / 2) < 0.8 and abs(y - (h - 1) / 2) < 0.8:
        return S(BARN_D)
    k = hashed(x, y, w, len(face))
    return S(shade(BARN, -26 if k < 25 else 8 if k > 85 else 0))


def barrel_paint(face, x, y, w, h):
    if face in ("top", "bottom"):
        return S(WOOD_D if x % 2 else WOOD)
    if y in (1, h - 2):
        return S(IRON)
    return S(shade(WOOD, -18) if x % 3 == 0 else WOOD_G)


def crate_paint(face, x, y, w, h):
    if x in (0, w - 1) or y in (0, h - 1) or (face != "top" and abs(x - y * w / h) < 0.8):
        return S(WOOD_D)
    return S(WOOD_L if (y // 2) % 2 else shade(WOOD_L, -12))


def grate_paint(face, X, Y, Z, i, j):
    if face == "top":
        if (X + 100) % 3 < 1 or (Z + 100) % 3 < 1:
            return S(WOOD_D)
        return G(GHOST_D)                                       # the hold glows below the grating
    return S(WOOD_D)


def rudder_paint(face, X, Y, Z, i, j):
    if Y % 12 < 1.5:
        return S(IRON)
    base = boards(Z if face in SIDES else X, Y, 19, 30, 5)
    if Y < WL:
        base = mix(base, SLIME, 0.6)
    return S(base)


# ================================================================ building
SAILS = ("sail_fore", "sail_fore_top", "sail_main", "sail_main_top")
LANTERNS = ("lantern_bow", "lantern_mast", "lantern_stern")


def lantern(m, name, at_, size=6.0, chain=4.0):
    """A hanging lantern on its own bone (pivot = where it hangs): a chain, a cap, the glowing glass, a base."""
    x, y, z = at_
    m.bone(name, "hull", at_)
    s = size
    m.box(name, (x - 0.5, y - chain, z - 0.5), (1, chain, 1), lambda f, *a: S(IRON))
    m.box(name, (x - s / 2 - 0.5, y - chain - 2, z - s / 2 - 0.5), (s + 1, 2, s + 1), iron_paint)
    m.box(name, (x - s / 2, y - chain - 2 - s * 1.3, z - s / 2), (s, s * 1.3, s), lantern_glass)
    m.box(name, (x - s / 2 - 0.5, y - chain - 3.5 - s * 1.3, z - s / 2 - 0.5), (s + 1, 1.5, s + 1), iron_paint)


def sail(m, name, mast_z, yard_y, half, height, holes, salt, ragged):
    """A sail hanging from its yard: vertical strips of cloth (ragged bottom: each its own length), the middle ones
    bellied forward a little."""
    z = mast_z - 4
    m.bone(name, "hull", (0, yard_y, z))
    n = len(ragged)
    w = 2 * half / n
    for k, cut in enumerate(ragged):
        x0 = -half + k * w
        xc = x0 + w / 2
        belly = -2.5 * (1 - (xc / half) ** 2)
        h = height - cut
        o = (x0, yard_y - h, z - 0.5 + belly)
        wb(m, name, o, (w, h, 1), sail_paint(yard_y - h, holes, salt + k))


def mast(m, z, top, lower_w=7.0, upper_w=5.0):
    wb(m, "hull", (-lower_w / 2, 60, z - lower_w / 2), (lower_w, 92, lower_w), mast_paint)
    wb(m, "hull", (-upper_w / 2, 148, z - upper_w / 2), (upper_w, top - 150, upper_w), mast_paint)
    m.box("hull", (-3.5, top - 2, z - 3.5), (7, 2.5, 7), iron_paint)              # the cap


def yard(m, z, y, half):
    wb(m, "hull", (-half, y, z - 5.5), (2 * half, 3, 3), yard_paint)


def shrouds(m, z, top_y):
    """Three rope lines a side from the bulwark up to the mast (behind the sails)."""
    for s in (-1, 1):
        for dz in (2, 5, 8):
            zz = z + dz
            sx = s * (half_width(zz) - 0.8)
            dx, dy = abs(sx) - 3, top_y - 70
            L = math.hypot(dx, dy)
            ang = math.degrees(math.atan2(dx, dy))
            m.box("hull", (sx - 0.3, 70, zz - 0.3), (0.6, L, 0.6), rope_paint,
                  rotation=(0, 0, round(-s * ang, 2)), pivot=(sx, 70, zz))


def stay(m, a, b):
    """A rope from point a up to point b (both at x = 0, b higher and further back)."""
    dz, dy = b[2] - a[2], b[1] - a[1]
    L = math.hypot(dz, dy)
    ang = math.degrees(math.atan2(dz, dy))
    m.box("hull", (-0.3, a[1], a[2] - 0.3), (0.6, L, 0.6), rope_paint, rotation=(round(-ang, 2), 0, 0), pivot=a)


def boss_ship():
    m = Model()
    m.bone("root", None, (0, WL, 0))
    m.bone("hull", "root", (0, WL, 0))

    # ---- the hull: sections along z, each a stack of layers getting narrower toward the keel
    for z0, z1, hw, base, top in SECTIONS:
        for y0, y1, share in LAYERS:
            y1 = top if y1 is None else y1
            y0 = max(y0, base)
            if y1 - y0 < 1:
                continue
            h = 3.0 if share is None else round(hw * share * 2) / 2
            zz1 = z1 if not (z1 == 104 and y1 <= 30) else 100           # (the stern's bottom is cut back)
            wb(m, "hull", (-h, y0, z0), (2 * h, y1 - y0, zz1 - z0), hull_paint(top))

    # ---- bulwarks and rails
    for k, (z0, z1, hw, base, top) in enumerate(SECTIONS):
        tall = 7 if top == DECK else 6 if top == FC else 7
        fancy = top != DECK
        for s in (-1, 1):
            x0 = hw - 2 if s > 0 else -hw
            wb(m, "hull", (x0, top, z0), (2, tall, z1 - z0), rail_paint(top + tall, fancy))
        if k + 1 < len(SECTIONS):                                         # join the steps
            nz0, nz1, nhw, nbase, ntop = SECTIONS[k + 1]
            if ntop == top and nhw != hw:
                a, b = sorted((hw, nhw))
                for s in (-1, 1):
                    x0 = a - 2 if s > 0 else -b
                    wb(m, "hull", (x0, top, z1 - 1), (b - a + 2, tall, 2), rail_paint(top + tall, fancy))
    # the forecastle's back edge, the castle's front (a gap for the steps) and its stern rail
    wb(m, "hull", (-20, FC, -74), (40, 5, 2), rail_paint(FC + 5, True))
    for s in (-1, 1):
        x0 = 8 if s > 0 else -33
        wb(m, "hull", (x0, CASTLE, 60), (25, 7, 2), rail_paint(CASTLE + 7, True))
    wb(m, "hull", (-28, CASTLE, 102), (56, 7, 2), rail_paint(CASTLE + 7, True))
    # the steps up to the castle
    for k in range(4):
        wb(m, "hull", (-6, DECK, 44 + 4 * k), (12, 6 * (k + 1), 4), rail_paint(DECK + 6 * (k + 1)))

    # ---- stem post, bowsprit and the rudder
    wb(m, "hull", (-2, 42, -106), (4, 40, 4), mast_paint)
    m.box("hull", (-2, 72, -136), (4, 4, 34), at((-2, 72, -136), (4, 4, 34), yard_paint),
          rotation=(-18, 0, 0), pivot=(0, 74, -102))
    wb(m, "hull", (-2, 4, 100), (4, 42, 8), rudder_paint)

    # ---- the figurehead: a carved fish leaping forward from the stem
    m.bone("figurehead", "hull", (0, 58, -106), rotation=(-25, 0, 0))
    wb(m, "figurehead", (-4, 52, -118), (8, 11, 13), fish_paint)                  # body
    wb(m, "figurehead", (-3.5, 53, -125), (7, 9, 7), fish_paint)                  # head
    m.box("figurehead", (-0.5, 63, -117), (1, 5, 10), fin_paint)                  # back fin
    m.box("figurehead", (-0.5, 47, -112), (1, 5, 6), fin_paint)                   # belly fin
    for s in (-1, 1):                                                              # side fins
        m.box("figurehead", (4 if s > 0 else -8, 55, -117), (4, 1, 6), fin_paint,
              rotation=(0, s * 20, -s * 25), pivot=(s * 4, 55.5, -117))

    # ---- masts, yards, crow's nest, rigging
    mast(m, FORE_Z, FORE_TOP, 7, 5)
    mast(m, MAIN_Z, MAIN_TOP, 8, 5)
    yard(m, FORE_Z, 126, 32)
    yard(m, FORE_Z, 162, 25)
    yard(m, MAIN_Z, 134, 35)
    yard(m, MAIN_Z, 172, 27)
    wb(m, "hull", (-8, 140, MAIN_Z - 8), (16, 7, 16), lambda f, X, Y, Z, i, j: S(
        WOOD_L if f == "top" and (i + j) % 4 == 0 else boards(Z if f in SIDES else X, Y, 21, 9, 2.5)))
    m.box("hull", (-9, 146.5, MAIN_Z - 9), (18, 1.5, 18), lambda f, x, y, w, h: S(WOOD_D if (x + y) % 2 else WOOD))
    shrouds(m, FORE_Z, 124)
    shrouds(m, MAIN_Z, 132)
    stay(m, (0, 82, -130), (0, FORE_TOP - 4, FORE_Z))
    stay(m, (0, 140, FORE_Z + 3), (0, MAIN_TOP - 6, MAIN_Z - 3))

    # ---- the sails (holes: (x, y, radius) in model px)
    sail(m, "sail_fore", FORE_Z, 126, 30, 44, [(-14, 104, 4), (12, 112, 3), (3, 92, 2.5)], 40, (0, 5, 1, 7, 3))
    sail(m, "sail_fore_top", FORE_Z, 162, 23, 30, [(9, 146, 3.5), (-12, 154, 2)], 50, (2, 0, 6, 1))
    sail(m, "sail_main", MAIN_Z, 134, 33, 48, [(16, 106, 4.5), (-18, 118, 3), (-4, 98, 3), (22, 124, 2)], 60,
         (3, 0, 6, 2, 0, 8))
    sail(m, "sail_main_top", MAIN_Z, 172, 25, 22, [(-10, 162, 3), (11, 157, 2.5)], 70, (0, 4, 1, 3))

    # ---- the flag (three ragged strips)
    m.bone("flag", "hull", (0, MAIN_TOP - 4, MAIN_Z + 3))
    for k, (L, y0) in enumerate(((27, 178), (23, 174), (30, 170))):
        wb(m, "flag", (-0.5, y0, MAIN_Z + 3), (1, 4, L), flag_paint)

    # ---- lanterns: on the bowsprit, behind the main mast, over the stern
    lantern(m, "lantern_bow", (0, 81, -131), 5, 3)
    m.box("hull", (-1, 116, MAIN_Z + 4), (2, 2, 10), iron_paint)                    # the mast lantern's arm
    lantern(m, "lantern_mast", (0, 116, MAIN_Z + 12), 6, 3)
    wb(m, "hull", (-1.5, CASTLE, 99), (3, 22, 3), mast_paint)                       # the stern lantern's post
    m.box("hull", (-1, 108, 99), (2, 2, 12), iron_paint)
    lantern(m, "lantern_stern", (0, 108, 109), 8, 3)

    # ---- the ship's wheel (turns about z) on its stand
    wb(m, "hull", (-2, CASTLE, 72), (4, 12, 3), mast_paint)
    m.bone("wheel", "hull", (0, 101, 70.5))
    m.box("wheel", (-2, 99, 69), (4, 4, 3), hub_paint)
    for a in (0, 45, 90, 135):
        m.box("wheel", (-0.75, 88, 70), (1.5, 26, 1.5), wheel_paint, rotation=(0, 0, a), pivot=(0, 101, 70.5))
    for a in (0, 45, 90, 135, 180, 225, 270, 315):
        m.box("wheel", (-4, 109.5, 69.75), (8, 1.5, 2), wheel_paint, rotation=(0, 0, a), pivot=(0, 101, 70.5))

    # ---- cannon ports: lids (hinged along the top) and the cannons inside, three a side
    for s, side in ((-1, "r"), (1, "l")):
        hx = s * (HW_MID + 1.5)
        m.bone(f"lids_{side}", "hull", (hx, HINGE_Y, 0))
        m.bone(f"cannons_{side}", "hull", (s * 26, 48, 0))
        for pz in PORT_Z:
            x0 = HW_MID if s > 0 else -HW_MID - 1.5
            wb(m, f"lids_{side}", (x0, PORT_Y[0] - 1, pz - 6), (1.5, HINGE_Y - PORT_Y[0] + 1, 12), lid_paint(s))
            # the barrel (back end deep inside the hull) and its swelled muzzle, just inside the hull side
            bx0 = HW_MID - 17 if s > 0 else -HW_MID + 1
            wb(m, f"cannons_{side}", (bx0, 46, pz - 2), (16, 4, 4), cannon_paint(s))
            mx0 = HW_MID - 3 if s > 0 else -HW_MID + 1
            wb(m, f"cannons_{side}", (mx0, 45, pz - 3), (2, 6, 6), cannon_paint(s))

    # ---- odds and ends: anchors, seaweed, barnacles, deck clutter
    for s in (-1, 1):
        # an anchor hanging on each bow (on the 22-wide section, z -82 .. -72)
        ax = 22 if s > 0 else -23.5
        m.box("hull", (ax, 40, -79), (1.5, 24, 2), iron_paint)            # shank
        m.box("hull", (ax, 62, -84), (1.5, 2, 12), iron_paint)            # stock
        m.box("hull", (ax, 38, -81.5), (1.5, 3, 7), iron_paint)           # crown
        m.box("hull", (ax, 38, -82), (1.5, 7, 2), iron_paint)             # arms
        m.box("hull", (ax, 38, -76), (1.5, 7, 2), iron_paint)
        # seaweed hanging off the hull round the waterline
        for k, (z, L) in enumerate(((-66, 12), (-30, 16), (-8, 10), (20, 18), (50, 12), (84, 14))):
            hw = half_width(z)
            z = z + (3 if s > 0 else 0)
            top = WL + 4 - (k % 3)
            xo = hw if s > 0 else -hw - 0.6
            m.box("hull", (xo, top - L, z), (0.6, L, 2.5), weed_paint)
        for z, y in ((-40, 20), (10, 26), (-16, 18), (40, 22)):
            hw = half_width(z)
            xo = hw if s > 0 else -hw - 1.5
            m.box("hull", (xo, y, z + s * 3), (1.5, 3, 3), barnacle_paint)
    wb(m, "hull", (-8, DECK, -24), (16, 1.5, 12), grate_paint)
    m.box("hull", (14, DECK, 24), (7, 9, 7), barrel_paint)
    m.box("hull", (22, DECK, 30), (6, 8, 6), barrel_paint)
    m.box("hull", (-24, DECK, -34), (9, 8, 9), crate_paint)
    m.box("hull", (-22, DECK + 8, -32), (6, 5, 6), crate_paint)
    m.box("hull", (-4, DECK, 34), (8, 7, 8), barrel_paint)                          # the capstan

    m.anims = ship_anims()
    return m.done()


# ================================================================ animations
def oneshot(length, frames):
    """A hold-on-last-frame animation from {time: pose}; every frame names the same bones and channels."""
    bones = {}
    for t in sorted(frames):
        for b, chans in frames[t].items():
            for ch, v in chans.items():
                bones.setdefault(b, {}).setdefault(ch, {})[str(round(float(t), 3))] = v
    return {"loop": "hold_on_last_frame", "animation_length": length, "bones": bones}


def r1(v):
    return round(v, 2)


def sw(speed, amp, phase=0, base=0, t="q.life_time"):
    return f"{base} + math.sin({t} * {speed} + {phase}) * {amp}"


DOWN = -208                  # how far under the sea it hides
LIDS_OPEN = 105              # degrees


def pose(y=0.0, pitch=0.0, roll=0.0, jolt=(0, 0, 0), lids=0.0, guns=0.0, sails=(0.0, 1.0), lanterns=(0.0, 0.0),
         flag=(0.0, 0.0), wheel=0.0):
    """A whole pose. y, pitch (+ = bow down), roll (+ = left side down) move the root; jolt = (pitch, roll, lift)
    shakes the hull; lids: degrees open; guns: px rolled out; sails = (swing, height share); lanterns = (swing fore
    and aft, swing sideways); flag = (droop, sideways)."""
    p = {"root": {"position": [0, r1(y), 0], "rotation": [r1(pitch), 0, r1(roll)]},
         "hull": {"position": [0, r1(jolt[2]), 0], "rotation": [r1(jolt[0]), 0, r1(jolt[1])]},
         "lids_r": {"rotation": [0, 0, r1(lids)]}, "lids_l": {"rotation": [0, 0, r1(-lids)]},
         # (the game's animation x is mirrored: + moves the right-side (-x) cannons out to -x)
         "cannons_r": {"position": [r1(guns), 0, 0]}, "cannons_l": {"position": [r1(-guns), 0, 0]},
         "flag": {"rotation": [r1(flag[0]), r1(flag[1]), 0]},
         "wheel": {"rotation": [0, 0, r1(wheel)]}}
    for k, s in enumerate(SAILS):
        p[s] = {"rotation": [r1(sails[0] * (1 - 0.15 * k)), 0, 0], "scale": [1, r1(sails[1]), 1]}
    for l in LANTERNS:
        p[l] = {"rotation": [r1(lanterns[0]), 0, r1(lanterns[1])]}
    return p


def ship_anims():
    t = "q.life_time"
    A = {}

    # ---- sail: rocking on the swell, sails billowing, lanterns swinging, flag waving, the wheel turning to and fro
    sl = {"root": {"position": [0, sw(70, 1.5), 0], "rotation": [sw(50, 2, 60), 0, sw(36, 3)]},
          "flag": {"rotation": [sw(160, 6, 30, 4), sw(210, 16), 0]},
          "wheel": {"rotation": [0, 0, sw(28, 50)]}}
    for k, s in enumerate(SAILS):
        sl[s] = {"rotation": [sw(90, 3, k * 50, -4), 0, sw(60, 1.5, k * 70)],
                 "scale": [1, sw(90, 0.02, k * 50 + 90, 1), 1]}
    for k, l in enumerate(LANTERNS):
        sl[l] = {"rotation": [sw(50, 7, 60 + 180 + k * 20), 0, sw(36, 9, 180 + k * 25)]}
    A["sail"] = {"loop": True, "bones": sl}

    # ---- aim (1.0 s): both sides' port lids flip open, the cannons roll out, a shudder: here comes a broadside!
    ready = dict(lids=LIDS_OPEN, guns=ROLL_OUT, sails=(-4, 1))
    A["aim"] = oneshot(1.0, {
        0.0: pose(sails=(-4, 1)),
        0.2: pose(lids=40, sails=(-4, 1), lanterns=(0, 3)),
        0.38: pose(lids=LIDS_OPEN + 8, guns=1, sails=(-4, 1), lanterns=(0, -2)),
        0.46: pose(lids=LIDS_OPEN, guns=3, sails=(-4, 1)),
        0.6: pose(**ready),
        0.68: pose(jolt=(0.8, 1.6, 0.6), lanterns=(4, 6), **ready),
        0.76: pose(jolt=(-0.8, -1.6, -0.4), lanterns=(-4, -6), **ready),
        0.84: pose(jolt=(0.6, 1.3, 0.5), lanterns=(3, 5), **ready),
        0.92: pose(jolt=(-0.4, -1.0, -0.3), lanterns=(-2, -3), **ready),
        1.0: pose(**ready)})

    # ---- fire (0.5 s): BOOM - the cannons kick back in, the ship heels over sharply and rocks back
    A["fire"] = oneshot(0.5, {
        0.0: pose(**ready),
        0.05: pose(lids=LIDS_OPEN, guns=2, roll=5, jolt=(-1.5, 0, 1.5), sails=(-10, 1), lanterns=(-6, -14),
                   flag=(10, 0)),
        0.18: pose(lids=LIDS_OPEN, guns=4, roll=-3, jolt=(0.8, 0, -0.5), sails=(2, 1), lanterns=(4, 12), flag=(0, 10)),
        0.32: pose(lids=LIDS_OPEN, guns=5, roll=1.5, sails=(-6, 1), lanterns=(-2, -7), flag=(6, -6)),
        0.5: pose(lids=LIDS_OPEN, guns=6, sails=(-4, 1), lanterns=(0, 2))})

    # ---- sink (1.5 s): the bow tips down and the whole ship slides under, 13 blocks down; level again at the end
    A["sink"] = oneshot(1.5, {
        0.0: pose(sails=(-4, 1)),
        0.3: pose(y=-8, pitch=14, roll=-3, sails=(2, 1), lanterns=(14, 0), flag=(-10, 0)),
        0.55: pose(y=-40, pitch=25, roll=-4, sails=(12, 1), lanterns=(28, 4), flag=(-30, 10)),
        1.0: pose(y=-130, pitch=25, roll=-2, sails=(18, 0.9), lanterns=(30, 0), flag=(-50, 0)),
        1.3: pose(y=-190, pitch=10, sails=(10, 0.95), lanterns=(14, 0), flag=(-30, 0)),
        1.5: pose(y=DOWN, sails=(4, 1), lanterns=(4, 0), flag=(-10, 0))})

    # ---- under: held 13 blocks down (the script moves it under a player), swaying slowly
    un = {"root": {"position": [0, sw(40, 2, 0, DOWN), 0], "rotation": [sw(30, 2), 0, sw(24, 3, 90)]},
          "flag": {"rotation": [sw(60, 8, 0, -10), sw(45, 12), 0]},
          "wheel": {"rotation": [0, 0, sw(20, 30)]}}
    for k, s in enumerate(SAILS):
        un[s] = {"rotation": [sw(40, 6, k * 60, 2), 0, sw(30, 3, k * 40)]}
    for k, l in enumerate(LANTERNS):
        un[l] = {"rotation": [sw(35, 10, k * 50), 0, sw(28, 10, 90 + k * 50)]}
    A["under"] = {"loop": True, "bones": un}

    # ---- rise (1.2 s): BURSTS up bow first, flies 20 px too high, crashes down, rocks, settles
    A["rise"] = oneshot(1.2, {
        0.0: pose(y=DOWN, pitch=-15, sails=(14, 0.9), lanterns=(-10, 0), flag=(-40, 0)),
        0.15: pose(y=-150, pitch=-30, sails=(22, 0.85), lanterns=(-25, 0), flag=(-55, 0)),
        0.4: pose(y=-8, pitch=-30, sails=(24, 0.85), lanterns=(-30, 0), flag=(-50, 0)),
        0.55: pose(y=20, pitch=-20, roll=2, sails=(10, 1.0), lanterns=(-20, 4), flag=(-20, 0)),
        0.75: pose(y=-8, pitch=7, roll=-3, jolt=(1, 0, -1), sails=(-14, 1.05), lanterns=(25, -8), flag=(20, 0)),
        0.9: pose(y=3, pitch=-3, roll=4, sails=(4, 1), lanterns=(-12, 10), flag=(-6, 10)),
        1.05: pose(y=-1, pitch=1.5, roll=-2, sails=(-6, 1), lanterns=(6, -5), flag=(4, -6)),
        1.2: pose(sails=(-4, 1))})

    # ---- tired: waterlogged - listing hard to its left, rocking slowly, low in the water, sails hanging limp,
    # the flag drooping half way down the mast, the lids flopping, lanterns swinging loosely, the wheel spinning
    ti = {"root": {"position": [0, sw(40, 1, 0, -6), 0], "rotation": [sw(30, 2, 90), 0, sw(40, 3, 0, 18)]},
          "lids_r": {"rotation": [0, 0, sw(60, 8, 0, 35)]}, "lids_l": {"rotation": [0, 0, sw(60, 8, 90, -20)]},
          "flag": {"rotation": [sw(50, 4, 0, -72), sw(40, 5), 0], "position": [0, -6, 0]},
          "wheel": {"rotation": [0, 0, f"{t} * 70"]}}
    for k, s in enumerate(SAILS):
        ti[s] = {"rotation": [sw(40, 3, k * 60, 4), 0, sw(40, 3, k * 40, -6)],
                 "scale": [1, 0.55 if k % 2 == 0 else 0.6, 1]}
    for k, l in enumerate(LANTERNS):
        ti[l] = {"rotation": [sw(45, 14, k * 70), 0, sw(40, 18, k * 50, -18)]}
    A["tired"] = {"loop": True, "bones": ti}
    return A


MODELS = {"boss_ship": boss_ship}
GLOW = {"boss_ship": True}
TEXTURE_WIDTH = {"boss_ship": 512}
