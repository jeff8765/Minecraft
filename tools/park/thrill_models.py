"""The big moving rides' looks and motions (tools/park/things/thrill.py has the plans, numbers and words; what the parts
DO is in ParkAddon/behavior_pack/scripts/brains/thrill.js).

Every model is made of little cubes (VR to a block), painted by a function and merged into as few boxes as can be.
A model is written in the THING's own directions (x across, y up, z toward the back), measured from a middle point of
its own; `origin` says where, from that point, its mob stands (in the open air: a mob is lit where it stands).
In the game's model space x stays x and z turns round (see tools/park/slides_models.py: to_model).

Bones that turn, the way the game turns them (measured on the game's dolphin; the Ferris wheel uses the same):
    rotation z = +a dips the +x end by a degrees;   rotation y = +a carries +x toward the thing's +z (its back)
No bone is ever turned round x here. `turned()` does the same sums for the picture.

Motions are worked out here once, a row for every tick:
    pirate_ship    [phi]                the swing, degrees; + = toward +x.  Middle point at pivot + R (sin, -cos)
    drop_tower     [up]                 how far the ring is above its place at the bottom
    octopus_ride   [spin, blend, phase] spin degrees; an arm's lift = E0 + blend * (EM + EA * sin(phase + 90 * arm))
The script works out where every seat is from these numbers (seat_at here and seatAt in thrill.js are the same sums).
"""
import math

from . import coasters_models as CM
from . import slides_models as SM
from .common import hexc, shade

VR = 8
PX = 16
sin, cos, rad = math.sin, math.cos, math.radians


# ---------------------------------------------------------------- little cubes -> boxes
def paint_box(vox, box, colour, res=VR):
    """Fill a box (x0, y0, z0, x1, y1, z1 in blocks) with a colour, or with colour(x, y, z) (None: leave it out)."""
    lo = [round(v * res) for v in box[:3]]
    hi = [round(v * res) for v in box[3:]]
    for i in range(lo[0], hi[0]):
        for j in range(lo[1], hi[1]):
            for k in range(lo[2], hi[2]):
                c = colour((i + .5) / res, (j + .5) / res, (k + .5) / res) if callable(colour) else colour
                if c is not None:
                    vox[(i, j, k)] = c


def paint_line(vox, a, b, half, colour, res=VR):
    """A thick straight line from a to b (half = half its thickness, in blocks)."""
    n = max(1, int(math.dist(a, b) * res * 2))
    for t in range(n + 1):
        p = [a[i] + (b[i] - a[i]) * t / n for i in range(3)]
        lo = [round((v - half) * res) for v in p]
        m = max(1, round(2 * half * res))
        for i in range(m):
            for j in range(m):
                for k in range(m):
                    vox[(lo[0] + i, lo[1] + j, lo[2] + k)] = colour


def boxes_of(vox):
    """Little cubes -> [(x0, y0, z0, x1, y1, z1, colour)] in cubes: greedy. A cube with a neighbour on every side can't
    be seen, so it may join a box of any colour."""
    around = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    hidden = {p for p in vox if all((p[0] + a, p[1] + b, p[2] + c) in vox for a, b, c in around)}
    left = set(vox)
    out = []
    for p in sorted(vox, key=lambda q: (q[1], q[2], q[0])):
        if p not in left or p in hidden:
            continue
        c = vox[p]
        ok = lambda x, y, z: (x, y, z) in left and ((x, y, z) in hidden or vox[(x, y, z)] == c)
        x0, y0, z0 = p
        best = None
        for order in ("xzy", "yxz", "zyx"):
            hi = [x0 + 1, y0 + 1, z0 + 1]
            for axis in order:
                a = "xyz".index(axis)
                while True:
                    rng = [range((x0, y0, z0)[i], hi[i]) for i in range(3)]
                    rng[a] = range(hi[a], hi[a] + 1)
                    if all(ok(x, y, z) for x in rng[0] for y in rng[1] for z in rng[2]):
                        hi[a] += 1
                    else:
                        break
            n = (hi[0] - x0) * (hi[1] - y0) * (hi[2] - z0)
            if best is None or n > best[0]:
                best = (n, hi)
        hi = best[1]
        for x in range(x0, hi[0]):
            for y in range(y0, hi[1]):
                for z in range(z0, hi[2]):
                    left.discard((x, y, z))
        out.append((x0, y0, z0, *hi, c))
    return out


def bone(name, parent=None, pivot=(0, 0, 0), rot=(0, 0, 0), vox=None, boxes=None):
    """pivot in blocks from the model's middle point; rot degrees, the game's way; boxes (blocks) instead of cubes."""
    if boxes is None:
        boxes = [(*(v / VR for v in b[:6]), b[6]) for b in boxes_of(vox)] if vox else []
    return {"name": name, "parent": parent, "pivot": tuple(pivot), "rot": tuple(rot), "boxes": boxes}


def model(identifier, bones, palette, origin=(0, 0, 0), reach=None, colour_keys=None):
    """-> (geometry json, number of boxes). colour_keys(colour) -> (top, side, bottom) keys (left out: shades)."""
    keys_of = colour_keys or SM.faces_of
    n = 0
    far, lo, hi = 0.0, 0.0, 0.0
    for b in bones:
        for q in b["boxes"]:
            for k in keys_of(q[6]):
                palette(k)
            n += 1
            for v in (q[0], q[3]):
                for w in (q[2], q[5]):
                    far = max(far, math.hypot(v - origin[0], w - origin[2]))
            lo, hi = min(lo, q[1] - origin[1]), max(hi, q[4] - origin[1])
    w, h = palette.size()
    if reach:                                       # a model whose parts turn: how far they get
        far, lo, hi = reach
    out = []
    P = lambda p: [round((p[0] - origin[0]) * PX, 3), round((p[1] - origin[1]) * PX, 3), round(-(p[2] - origin[2]) * PX, 3)]
    for b in bones:
        jb = {"name": b["name"], "pivot": P(b["pivot"])}
        if b["parent"]:
            jb["parent"] = b["parent"]
        if any(b["rot"]):
            jb["rotation"] = list(b["rot"])
        cubes = []
        for q in b["boxes"]:
            o, size = SM.to_model(origin, q[:6])
            top, side, bottom = keys_of(q[6])
            f = lambda k: {"uv": palette.uv(k), "uv_size": [2, 2]}
            cubes.append({"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in size],
                          "uv": {"north": f(side), "south": f(side), "east": f(side), "west": f(side), "up": f(top),
                                 "down": f(bottom)}})
        if cubes:
            jb["cubes"] = cubes
        out.append(jb)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": w, "texture_height": h,
                        "visible_bounds_width": round(2 * far + 2, 2), "visible_bounds_height": round(hi - lo + 2, 2),
                        "visible_bounds_offset": [0, round((hi + lo) / 2, 2), 0]},
        "bones": out}]}, n


def turned(bones, moves=None):
    """The model's boxes as eight corners each, with every bone turned the way the game turns it. moves: {bone: (ry, rz)
    added to its own rotation}. -> [([8 corners], colour)] from the model's middle point, corners in x, y, z order."""
    moves = moves or {}
    by = {b["name"]: b for b in bones}

    def apply(b, p):
        ry, rz = moves.get(b["name"], (0, 0))
        ry, rz = rad(ry + b["rot"][1]), rad(rz + b["rot"][2])
        x, y, z = (p[i] - b["pivot"][i] for i in range(3))
        x, y = x * cos(rz) + y * sin(rz), -x * sin(rz) + y * cos(rz)
        x, z = x * cos(ry) - z * sin(ry), x * sin(ry) + z * cos(ry)
        q = tuple(v + b["pivot"][i] for i, v in enumerate((x, y, z)))
        return apply(by[b["parent"]], q) if b["parent"] else q
    out = []
    for b in bones:
        for x0, y0, z0, x1, y1, z1, c in b["boxes"]:
            out.append(([apply(b, (x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], c))
    return out


# ================================================================ the Swinging Pirate Ship
# Its middle point is the top of the benches in the middle of the ship (what swings on the end of the arms).
SHIP = {
    "pivot": (10.5, 11.5, 5.5), "R": 9.6,       # the axle, and how far under it the middle point hangs
    "amp": 52.0, "period": 5.4,                 # the biggest swing (degrees), seconds for one there-and-back
    "swings": [2.25, 1.5, 2.25],                # swings getting bigger, big ones, getting smaller
    "rows": [-2.9, -2.0, -1.1, 1.1, 2.0, 2.9], "side": 0.42,
}
WOOD_A, WOOD_B, WOOD_D = hexc("9a6232"), hexc("865227"), hexc("5e3a1c")
GOLD, RED, CREAM, INK = hexc("ffcf3a"), hexc("d8392f"), hexc("fbf5e2"), hexc("23232e")

# the flag: a smiling round face with an eye patch (each letter one little cube; drawn as seen from the front)
_FACE = [
    "...RRRRRRRR...",
    "..RRRRRRRRRR..",
    "..RwRRwRRwRR..",
    "..WWWWWWWWWWr.",
    ".WKKKKKWWWWWrr",
    ".WWKKKWWWKWWW.",
    ".WWKKKWWWKWWW.",
    ".WpWWWWWWWWpW.",
    ".WWKWWWWWWKWW.",
    "..WWKKKKKKWW..",
    "...WWWWWWWW...",
]


def ship_model():
    v = {}
    R = SHIP["R"]
    low = lambda x: R - math.sqrt(10.95 ** 2 - x * x) + 0.055 * x * x
    rail = lambda x: 0.38 + 0.075 * x * x + (0.5 if x < -3.1 else 0.0)

    def beam(x):
        t = abs(x) / 4.6
        return 1.2 * math.sqrt(max(0.0, 1 - (t ** 3 if x > 0 else t ** 7)))
    n = int(4.4 * VR)
    for i in range(-n, n):
        x = (i + .5) / VR
        b0, top, bot = beam(x), rail(x), low(x)
        for j in range(math.floor(bot * VR), math.ceil(top * VR)):
            y = (j + .5) / VR
            b = b0 * (0.5 + 0.5 * min(1.0, (y - bot + 0.12) / 0.8))
            for k in range(-12, 12):
                z = (k + .5) / VR
                if abs(z) > b:
                    continue
                inside = y > -0.45 and abs(z) < b - 0.16 and -4.2 < x < 4.0 and beam(min(4.4, abs(x) + .15) * (1 if x > 0 else -1)) > abs(z) + .12
                if inside:
                    continue
                if y > top - 0.14:
                    c = GOLD
                elif y > top - 0.42:
                    c = RED
                elif y < bot + 0.3:
                    c = WOOD_D
                elif y > -0.45 and abs(z) < b - 0.16:
                    c = WOOD_B
                else:
                    c = WOOD_A if (j // 2) % 2 else WOOD_B
                if x < -4.2 and abs(z) < 0.5 and 0.3 < y < 0.9 and abs(z) > 0.1:
                    c = hexc("ffe98a")                       # the captain's windows
                v[(i, j, k)] = c
    # round windows along the side
    for x in (-2.45, -1.55, 0.0, 1.55, 2.45):
        b = beam(x)
        for (i, j, k) in [p for p in v if abs((p[0] + .5) / VR - x) < .16 and abs((p[1] + .5) / VR + 0.32) < .16]:
            if abs((k + .5) / VR) > b * .8:
                v[(i, j, k)] = GOLD
    # the bow: a spar, and a golden star at its end;  the stern: a lantern on a post
    paint_line(v, (4.2, 1.45, 0), (5.0, 1.95, 0), 0.07, WOOD_D)
    paint_box(v, (4.85, 1.65, -.13, 5.25, 2.3, .13), lambda x, y, z: GOLD if abs(x - 5.05) + abs(y - 1.98) < .32 else None)
    paint_box(v, (-4.35, 1.9, -.07, -4.2, 2.75, .07), WOOD_D)
    paint_box(v, (-4.5, 2.75, -.2, -4.1, 3.15, .2), hexc("ffe98a"))
    paint_box(v, (-4.55, 3.15, -.25, -4.05, 3.27, .25), GOLD)
    # benches (their tops at 0) with backs toward the ends of the ship
    for r, x in enumerate(SHIP["rows"]):
        c = hexc(("e8463c", "ffd23f", "3f8fe0")[r % 3 if r < 3 else 2 - r % 3])
        s = 1 if x > 0 else -1
        half = min(0.88, beam(x) - .17)
        paint_box(v, (x - .22, -.45, -half, x + .22, 0, half), c)
        a, b = sorted((x + s * .22, x + s * .36))
        paint_box(v, (a, -.45, -half, b, .5, half), shade(c, -18))
    # the mast, the black sail with a big smiling face on it (broadside to the front) and a striped flag over it
    paint_box(v, (-.13, -.45, -.13, .13, 8.35, .13), WOOD_D)
    for y, w in ((2.0, 2.2), (6.05, 1.95)):
        paint_box(v, (-w, y, -.13, w, y + .2, .13), WOOD_D)
    paint_box(v, (-2.2, 2.2, -.07, 2.2, 6.05, .07), lambda x, y, z: INK if abs(x) < 2.05 - .05 * (y - 2.2) - .12 * sin(math.pi * (y - 2.2) / 3.85) else None)
    paint_box(v, (-1.0, 6.6, -.07, 1.0, 7.9, .07), lambda x, y, z: RED if int((y - 6.6) / .33) % 2 == 0 else CREAM)
    pal = {"R": RED, "w": CREAM, "W": CREAM, "K": INK, "r": RED, "p": hexc("ff9db0")}
    for k in (-1, 0):
        for r, row in enumerate(_FACE):
            for q, ch in enumerate(row):
                if ch in pal:
                    for a in (0, 1):
                        for b in (0, 1):
                            i = (q - 7) * 2 + a
                            v[(i if k == -1 else -1 - i, 45 - 2 * r - b, k)] = pal[ch]
    # the four arms it hangs on, and a golden wheel round the axle at each side
    for z in (-1.25, 1.25):
        for s in (-1, 1):
            paint_line(v, (s * 2.45, 0.6, z), (s * 0.4, R - .45, z), 0.1, hexc("3f8fe0"))
        paint_box(v, (-1, R - 1, z - .13, 1, R + 1, z + .13), lambda x, y, zz: GOLD if math.hypot(x, y - R) < .82 else None)
    return [bone("root"), bone("swing", "root", vox=v)]


def frame_model():
    """What the ship hangs from: two pairs of legs (in front of and behind the ship) and the axle. Its middle point is on
    the ground's top under the axle."""
    v = {}
    top = SHIP["pivot"][1] - 1
    for z in (-2.0, 2.0):
        for s in (-1, 1):
            paint_line(v, (s * 6.4, 0.2, z), (s * 0.25, top + .1, z), 0.2, WOOD_D)
            paint_box(v, (s * 6.4 - .4, 0, z - .4, s * 6.4 + .4, .35, z + .4), GOLD)
            paint_line(v, (s * 3.3, top * .5, z), (0, top * .5, z), 0.12, WOOD_B) if z > 0 else None
        paint_box(v, (-1, top - 1, z - .22, 1, top + 1, z + .22), lambda x, y, zz: (RED if math.hypot(x, y - top) < .35 else GOLD) if math.hypot(x, y - top) < .7 else None)
    paint_box(v, (-.3, top - .3, -2.2, .3, top + .3, 2.2), lambda x, y, z: hexc("8a96a3") if math.hypot(x, y - top) < .3 else None)
    return [bone("root", vox=v)]


def ship_seats():
    """[x, y, z from the ship's middle point, the way you look (own yaw)]: rows across the ship, looking at the mast."""
    return [[x, 0.0, s * SHIP["side"], 90 if x > 0 else -90] for x in SHIP["rows"] for s in (-1, 1)]


def ship_motion():
    T = SHIP["period"]
    a, b, c = (n * T for n in SHIP["swings"])
    out = []
    for k in range(int(round((a + b + c) * 20)) + 1):
        t = k / 20
        env = CM.smooth(t / a) if t < a else 1.0 if t < a + b else CM.smooth((a + b + c - t) / c)
        out.append([round(SHIP["amp"] * env * sin(2 * math.pi * t / T), 3)])
    out[-1] = [0.0]
    return out


# ================================================================ the Splash Drop Tower
# The ring's middle point is on the tower's middle line, at the height of the seats.
TOWER = {"centre": (6.5, 8.5), "rest": 1.8, "top": 19.0, "out": 2.32, "gap": 0.95,
         "climb": 3.6, "wait": 2.6, "pull": 18.0, "vmax": 14.0, "brake": 14.0, "bounce": 5.0}
_SEATS = ["e8463c", "ff8a2a", "ffd23f", "6fe06a", "3fd0d4", "3f8fe0", "9a6ae0", "ff6fb5"]
SIDES = [((0, -1), 180), ((1, 0), -90), ((0, 1), 0), ((-1, 0), 90)]      # each side's way out, and its yaw


def ring_model():
    v = {}
    a, b = 1.62, 2.0
    ring = lambda x, z, lo, hi: lo <= max(abs(x), abs(z)) < hi
    paint_box(v, (-b, -.45, -b, b, 1.0, b), lambda x, y, z: (CREAM if y < .75 else GOLD) if ring(x, z, a, b) else None)
    paint_box(v, (-b - .12, -.5, -b - .12, b + .12, -.25, b + .12), lambda x, y, z: hexc("3f8fe0") if ring(x, z, a, b + .12) else None)
    i = 0
    for (dx, dz), _ in SIDES:
        for o in (-1, 0, 1):
            c = hexc(_SEATS[i % 8])
            i += 1
            m = o * TOWER["gap"]

            def at(o0, o1, l0, l1, y0, y1, col):
                """out o0..o1, sideways l0..l1"""
                xs = [dx * o0 - dz * l0, dx * o1 - dz * l1]
                zs = [dz * o0 + dx * l0, dz * o1 + dx * l1]
                paint_box(v, (min(xs), y0, min(zs), max(xs), y1, max(zs)), col)
            at(b, 2.62, m - .4, m + .4, -.25, 0.0, c)                      # the seat
            at(b, b + .13, m - .4, m + .4, 0.0, 1.15, shade(c, 12))        # its back
            for s in (-1, 1):
                at(b, 2.5, *sorted((m + s * .42, m + s * .3)), 0.0, .32, shade(c, -30))
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * 1.95, sz * 1.95
            paint_box(v, (x - .2, 1.0, z - .2, x + .2, 1.4, z + .2), hexc("fff2a8"))
    return [bone("root", vox=v)]


def ring_seats():
    out = []
    for (dx, dz), yaw in SIDES:
        for o in (-1, 0, 1):
            m = o * TOWER["gap"]
            out.append([round(dx * TOWER["out"] - dz * m, 3), 0.0, round(dz * TOWER["out"] + dx * m, 3), yaw])
    return out


def ease(d, v, a):
    """Going a distance d, starting and stopping gently (speed v, push a): a place every tick."""
    v = min(v, math.sqrt(d * a))
    t0 = v / a
    t1 = (d - v * t0) / v
    out, t = [], 0.05
    while t < 2 * t0 + t1:
        out.append(a * t * t / 2 if t < t0 else v * t0 / 2 + v * (t - t0) if t < t0 + t1 else d - a * (2 * t0 + t1 - t) ** 2 / 2)
        t += 0.05
    return out + [d]


def tower_motion():
    """-> (rows, {"drop": tick, "wet": [ticks]})"""
    T = TOWER
    H = T["top"]
    y = [0.0] + ease(H, T["climb"], 2.0)
    y += [H] * int(T["wait"] * 20)
    drop = len(y)
    # falling, then the soft brakes, a stop just over the pool
    here, v, dt = H, 0.0, 0.05 / 20
    while here > 1e-3:
        for _ in range(20):
            if v * v / (2 * T["brake"]) >= here:
                v = max(0.25, v - T["brake"] * dt)
            else:
                v = min(T["vmax"], v + T["pull"] * dt)
            here = max(0.0, here - v * dt)
        y.append(here)
    wet = [len(y) - 6]
    y += [0.0] * 6
    B = T["bounce"]                                  # a little hop up again, and gently down
    y += ease(B, 4.5, 6.0) + [B] * 8 + [B - q for q in ease(B, 4.0, 4.0)]
    wet.append(len(y) - 4)
    y += [0.0] * 6
    return [[round(q, 3)] for q in y], {"drop": drop, "wet": wet}


# ================================================================ the Spinning Octopus
# Its middle point is on the ground's top in the middle of the ride; it stands in a little round pool.
OCTO = {"centre": (9.5, 11.5), "r0": 1.5, "h0": 3.425, "L": 6.0,       # an arm's shoulder (out, up) and its length
        "e0": -31.5, "em": 35.0, "ea": 20.0,                          # lift of an arm at rest; in the middle; up and down
        "side": 0.36, "up": 0.5, "arms": 8,                           # a tub's two places, the bench over the arm's end
        "turns": 5, "secs": 27.0, "wave": 4.0}
SKIN, SKIN_L, SUCKER = hexc("9a6ae0"), hexc("b98df0"), hexc("ffb7d2")


def octo_model():
    O = OCTO
    body = {}
    # a pillar in the pool, a round skirt where the arms start, and the big round head
    paint_box(body, (-1.2, 0, -1.2, 1.2, 3.6, 1.2), lambda x, y, z: (hexc("3fd0d4") if int(y / .45) % 2 else CREAM) if math.hypot(x, z) < 1.05 else None)

    def skin(x, y, z):
        spot = [(1.5, 7.6, .9), (-1.3, 8.1, .8), (.2, 8.0, 1.6), (1.9, 6.4, 1.0), (-1.9, 6.6, .9), (.3, 6.3, 2.1), (-.7, 7.3, 1.9)]
        return SKIN_L if any(math.dist((x, y, z), s) < .5 for s in spot) else SKIN

    def lump(x, y, z):
        if ((x / 2.25) ** 2 + ((y - 6.6) / 2.5) ** 2 + (z / 2.1) ** 2) < 1:
            return skin(x, y, z)
        if ((x / 2.0) ** 2 + ((y - 4.3) / 1.0) ** 2 + (z / 2.0) ** 2) < 1:
            return SKIN if y > 3.9 else SUCKER
        return None
    paint_box(body, (-2.4, 3.2, -2.4, 2.4, 9.3, 2.4), lump)
    # the face looks at the front (-z): paint the front-most cubes
    front = {}
    for (i, j, k) in body:
        if (i, j) not in front or k < front[(i, j)]:
            front[(i, j)] = k
    WHITE = hexc("ffffff")

    def face(x, y):
        for s in (-1, 1):
            ex, ey = s * .85, 6.9
            if math.hypot(x - ex + s * .1 - .09, y - ey - .2) < .13:
                return WHITE                                                    # the shine in the eye
            if math.hypot(x - ex + s * .1, y - ey + .02) < .37:
                return INK
            if math.hypot((x - ex) / .62, (y - ey) / .72) < 1:
                return WHITE
            if math.hypot((x - s * 1.45) / .34, (y - 5.75) / .22) < 1:
                return hexc("ff8fb8")                                           # rosy cheeks
        d = math.hypot(x, y - 6.1)
        if y < 5.95 and d < .82 and d > .6:
            return INK                                                          # a big smile
        if y < 5.95 and d <= .6:
            return hexc("ff5f7a")
        return None
    bulge = {}
    for (i, j), k in front.items():
        c = face((i + .5) / VR, (j + .5) / VR)
        if c:
            body[(i, j, k)] = c
            if c in (WHITE, INK) and j / VR > 6.1:
                bulge[(i, j, k - 1)] = c                                        # eyes that stand out a little
    body.update(bulge)
    # a sailor's hat
    paint_box(body, (-1.3, 8.75, -1.3, 1.3, 9.15, 1.3), lambda x, y, z: hexc("3f8fe0") if y < 8.9 else CREAM if math.hypot(x, z) < 1.25 else None)
    for p in [p for p, c in body.items() if p[1] >= 70 and math.hypot(p[0] + .5, p[2] + .5) / VR >= 1.25]:
        if p[1] < 72 and math.hypot(p[0] + .5, p[2] + .5) / VR > 1.3:
            body.pop(p)
    paint_box(body, (-1, 9.15, -1, 1, 9.75, 1), lambda x, y, z: CREAM if math.hypot(x, z) < .8 else None)
    paint_box(body, (-.2, 9.75, -.2, .2, 10.0, .2), RED)
    body = {(i, j - 7, k): c for (i, j, k), c in body.items()}     # (its foot stands on the pool's floor)
    bones = [bone("root"), bone("spin", "root", vox=body)]
    # an arm, level, along +x: fat at the shoulder, thin at the end, arched, with pink suckers under it
    arm = {}
    L, r0, h0 = O["L"], O["r0"], O["h0"]
    n = int((L + .3) * VR)
    for i in range(-3, n):
        t = (i + .5) / VR
        u = min(1.0, max(0.0, t / L))
        rr = .52 - .27 * u
        mid = h0 + .55 * sin(math.pi * u) - .06
        for j in range(math.floor((mid - rr) * VR), math.ceil((mid + rr) * VR)):
            for k in range(-5, 5):
                y, z = (j + .5) / VR, (k + .5) / VR
                if math.hypot(y - mid, z) >= rr:
                    continue
                under = y < mid - rr * .45
                c = SUCKER if under and i % 4 < 2 else SKIN_L if under else SKIN
                arm[(i + round(r0 * VR), j, k)] = c
    arm_boxes = bone("x", vox=arm)["boxes"]
    for a in range(O["arms"]):
        bones.append(bone(f"arm{a}", "spin", rot=(0, a * 360 / O["arms"], 0)))
        bones.append(bone(f"lift{a}", f"arm{a}", pivot=(r0, h0, 0), boxes=arm_boxes))
        bones.append(bone(f"tub{a}", f"lift{a}", pivot=(r0 + L, h0, 0), boxes=_tub(hexc(_SEATS[a]), (r0 + L, h0))))
    return bones


def _tub(colour, at):
    """A round tub on the end of an arm: two places side by side (nearer the octopus and farther out), looking the way
    the ride goes round (+z)."""
    v = {}
    X, Y = at
    X = round(X * VR) / VR
    y0 = round((Y + .13) * VR) / VR                 # the tub's bottom
    y1 = y0 + .95
    bench = Y + OCTO["up"]

    def shell(x, y, z):
        r = math.hypot(x - X, z)
        R = .78 + .12 * min(1.0, (y - y0) / .6)
        if r > R:
            return None
        if y > y0 + .15 and r < R - .16:
            return None
        if y > y1 - .15:
            return CREAM
        return colour if y > y0 + .15 or r < R else colour
    paint_box(v, (X - 1, y0, -1, X + 1, y1, 1), shell)
    top = round(bench * VR) / VR
    paint_box(v, (X - .72, y0 + .12, -.5, X + .72, top, .02), lambda x, y, z: shade(colour, -45) if math.hypot(x - X, z) < .74 else None)
    return bone("x", vox=v)["boxes"]


def octo_lift(row, arm):
    spin, blend, phase = row
    return OCTO["e0"] + blend * (OCTO["em"] + OCTO["ea"] * sin(rad(phase + 90 * arm)))


def octo_seats():
    """[arm, -1 inner / 1 outer place]"""
    return [[a, s] for a in range(OCTO["arms"]) for s in (-1, 1)]


def octo_motion():
    """It lifts its arms, spins up, waves them, slows down and puts them down: a whole number of turns."""
    O = OCTO
    n = int(O["secs"] * 20)
    lift, up, down = 40, 70, 90                      # ticks: arms up before it spins; spinning up; slowing down
    w = []
    for k in range(n + 1):
        t = k - lift
        end = n - 45                                 # (it stands still while the arms go down)
        w.append(0.0 if t <= 0 or k >= end else min(CM.smooth(t / up), CM.smooth((end - k) / down)))
    whole = sum(w)
    out, s, ph = [], 0.0, 0.0
    for k in range(n + 1):
        s += w[k] / whole * 360 * O["turns"]
        blend = min(CM.smooth(k / 60), CM.smooth((n - k) / 60))
        ph += 360 / (O["wave"] * 20)
        out.append([round(s % 360, 3), round(blend, 4), round(ph % 360, 2)])
    out[-1] = [0.0, 0.0, out[-1][2]]
    out[0] = [0.0, 0.0, 0.0]
    return out


def octo_anim():
    """The arms' lift (rotation z = -lift: + dips the +x end) and the tubs' turn back to level."""
    O = OCTO
    bones = {"spin": {"rotation": [0, "v.sp", 0]}}
    for a in range(O["arms"]):
        e = f"({O['e0']} + v.bl * ({O['em']} + {O['ea']} * math.sin(v.ph + {90 * a})))"
        bones[f"lift{a}"] = {"rotation": [0, 0, f"-{e}"]}
        bones[f"tub{a}"] = {"rotation": [0, 0, e]}
    return {"loop": True, "bones": bones}


# ---------------------------------------------------------------- where a seat is (the same sums as thrill.js seatAt)
def seat_at(key, row, i):
    """-> (x, y, z, own yaw) of place i (the top of its bench) in the thing's own squares."""
    if key == "pirate_ship":
        lx, ly, lz, yaw = ship_seats()[i]
        a = rad(row[0])
        px, py, pz = SHIP["pivot"]
        d = SHIP["R"] - ly
        return px + d * sin(a) + lx * cos(a), py - d * cos(a) + lx * sin(a), pz + lz, yaw
    if key == "drop_tower":
        lx, ly, lz, yaw = ring_seats()[i]
        cx, cz = TOWER["centre"]
        return cx + lx, TOWER["rest"] + row[0] + ly, cz + lz, yaw
    a, s = octo_seats()[i]
    O = OCTO
    e = rad(octo_lift(row, a))
    r = O["r0"] + O["L"] * cos(e) + s * O["side"]
    b = rad(row[0] + a * 360 / O["arms"])
    cx, cz = O["centre"]
    # going round from +x to +z: at angle b you look along (-sin b, cos b), which is own yaw b (0 = +z, 90 = -x)
    yaw = ((math.degrees(b) + 180) % 360) - 180
    return cx + r * cos(b), 1.0 + O["h0"] + O["L"] * sin(e) + O["up"], cz + r * sin(b), yaw


# ================================================================ a bumper boat
# Its middle point floats on the water's top. Colour keys "A" (the rubber bumper) and "B" (its stripes) are filled
# in for every boat by its picture, like the Lazy River's rings.
BOAT_R = 0.88                 # how far its bumper reaches (blocks)
BOAT_BENCH = 0.2              # the top of its seat over the water
BOAT_COLOURS = [("e8463c", "fbfbf4"), ("ffd23f", "3f8fe0"), ("6fe06a", "fbfbf4"), ("ff8a2a", "fff1b8"),
                ("b07ae8", "fbfbf4"), ("3fd0d4", "fbfbf4"), ("ff6fb5", "ffd23f")]


def boat_model():
    """In 1-pixel cubes (16 to a block), so it looks round. The boat's front is the mob's front (own +z)."""
    v = {}
    for i in range(-15, 15):
        for k in range(-15, 15):
            x, z = i + .5, k + .5
            r = math.hypot(x, z)
            d = abs(r - 10.2)
            if d <= 3.9:                                           # the fat rubber ring
                h = max(1, round(math.sqrt(3.95 ** 2 - d * d)))
                stripe = int((math.atan2(z, x) + math.pi) / (math.pi / 6)) % 3 == 0
                for j in range(-h + 1, h + 2):
                    v[(i, j, k)] = "B" if stripe else "A"
            if r < 9:
                for j in range(-1, 1):
                    v[(i, j, k)] = "D"                             # the floor
            if abs(x) < 5.5 and -8.5 < z < -1:
                for j in range(1, round(BOAT_BENCH * 16)):
                    v[(i, j, k)] = "S"                             # the seat, its back behind it
            if abs(x) < 5.5 and -9.5 < z < -7.5:
                for j in range(1, 10):
                    v[(i, j, k)] = "S"
            if abs(x) < 1 and 4.5 < z < 6.5:
                for j in range(1, 7):
                    v[(i, j, k)] = "D"                             # the steering post and wheel
            if abs(z - 5) < 1 and 1.5 < math.hypot(x, 0) < 3.5:
                for j in range(6, 8):
                    v[(i, j, k)] = "W"
            if abs(z - 5) < 1 and abs(x) < 3.5:
                v[(i, 7, k)] = "W"
    # a little star of a headlight at the front
    for i in range(-2, 2):
        for j in range(4, 7):
            v[(i, j, 11)] = "Y"
    return [bone("root", boxes=[(*(q / 16 for q in b[:6]), b[6]) for b in boxes_of(v)])]


def boat_keys(k):
    return (k + "t", k + "s", k + "b")


def boat_colours(a, b):
    out = {}
    for k, c in (("A", hexc(a)), ("B", hexc(b)), ("S", hexc("3a4a66")), ("D", hexc("5a636e")), ("W", hexc("2a2f38")),
                 ("Y", hexc("fff2a8"))):
        out.update({k + "t": shade(c, 14), k + "s": c, k + "b": shade(c, -40)})
    return out


# ================================================================ tracks (the Volcano Slide's chute, the Sky Coaster)
def add_posts(vox, path, spec, clear=1.0):
    """Posts under a track, like coasters_models.add_posts, but never one that would stand on (or in the way of) a lower
    bit of track: riders would go through it."""
    size, colour, th = spec["post_size"], spec["post_colour"], spec["th"]
    L = path[-1]["s"]
    line = [CM.frame_at(path, i * .25)["p"] for i in range(int(L / .25))]
    ground = round(spec.get("ground", 1.0) * VR)
    s, n = spec["post_gap"] / 2, 0
    while s < L:
        fr = CM.frame_at(path, s)
        s += spec["post_gap"]
        x, y, z = fr["p"]
        if fr["tags"] & {"bare", "noposts"} or fr["u"][1] < 0.7:
            continue
        under = y - th / fr["u"][1]
        if under < 1.5 or any(q[1] < y - 1.5 and math.hypot(q[0] - x, q[2] - z) < clear for q in line):
            continue
        cx, cz = math.floor(x * VR), math.floor(z * VR)
        for i in range(size):
            for k in range(size):
                for j in range(ground, math.floor(under * VR)):
                    vox.setdefault((cx + i - size // 2, j, cz + k - size // 2), (0, colour))
        n += 1
    return n


def track_model(identifier, path, spec, palette, part=None):
    """The track as a model. part (i, n): only piece i of n along the way (a long track is several mobs, so that none
    has too many boxes for the game). -> (geometry, boxes)"""
    vox = CM.track_voxels(path, spec)
    if spec.get("post_gap"):
        add_posts(vox, path, spec)
    if part:
        i, n = part
        keep = spec["split"]
        vox = {k: c for k, c in vox.items() if keep(k[0] / VR, k[1] / VR, k[2] / VR) == i}
    boxes = [(*(q / VR for q in b[:6]), b[6]) for b in boxes_of({k: c for k, (_, c) in vox.items()})]
    return model(identifier, [bone("root", boxes=boxes)], palette, origin=spec["origin"])


def tight_places(path, wide=1.35, tall=2.4, apart=3.0):
    """Places where a rider would pass through another bit of the track: [(s, s2, gap up)] (there should be none)."""
    L = path[-1]["s"]
    pts = [(i * .25, CM.frame_at(path, i * .25)["p"]) for i in range(int(L / .25))]
    out = []
    for i, (s, p) in enumerate(pts):
        for t, q in pts[i + 1:]:
            d = min(t - s, L - (t - s))
            if d > apart and math.hypot(p[0] - q[0], p[2] - q[2]) < wide and abs(p[1] - q[1]) < tall:
                out.append((s, t, round(abs(p[1] - q[1]), 2)))
    return out

