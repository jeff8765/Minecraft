"""The 3D models, skins and animations of every boat (used by boat_gen.py).

Model space: 16 pixels = 1 block, y up, the bow (front) points to -z (the game turns the model so it faces the way
the boat goes). Each boat is a list of little boxes on named bones; every box has a painter
    paint(face, x, y, w, h) -> (r, g, b, a)      (a = 0 leaves a hole, e.g. in a net)
and blocks.texture() lays them all out on one skin.

MODELS[key]() -> {"cubes": [(bone, box)], "bones": {name: (parent, pivot)}, "anims": {name: {bone: {...}}}}
Animations use v.row (0 standing still .. 1 going at speed, set from q.ground_speed in the client entity).
"""
import random

from .common import hexc, shade, mix

CLEAR = (0, 0, 0, 0)


# ================================================================ painters
def planks(base, seed, rows=3, along="x", patch=None, wear=True, stripe=None):
    """Boards with dark seams. wear: grain, sun-bleached streaks, green slime low down, nails.
    patch: (board, start, length) a reddish board nailed on. stripe: (board, colour) a painted band."""
    rnd = random.Random(seed)
    tones = [shade(base, rnd.randint(-14, 10) if wear else rnd.randint(-4, 4)) for _ in range(12)]
    streaks = {(rnd.randint(0, 40), rnd.randint(0, 12)) for _ in range(6)} if wear else set()

    def paint(face, x, y, w, h):
        u, v = (x, y) if along == "x" else (y, x)
        span = w if along == "x" else h
        board = v // rows
        k = tones[board % len(tones)]
        if stripe and board == stripe[0] and face not in ("top", "bottom"):
            k = stripe[1]
        if v % rows == rows - 1:
            k = shade(k, -26 if wear else -14)
        if wear and (u * 5 + board * 11) % 13 == 0:
            k = shade(k, -10)
        if (u % 40, board) in streaks:
            k = mix(k, hexc("b7ae9c"), 0.45)
        if wear and (face == "bottom" or (face != "top" and y >= h - 1 and h > 3)):
            k = mix(k, hexc("3f5a2a"), 0.35)
        if patch and board == patch[0] and patch[1] <= u < patch[1] + patch[2]:
            k = shade(hexc("8a4b32"), -8 if v % rows == rows - 1 else 0)
            if u in (patch[1], patch[1] + patch[2] - 1) and v % rows == 1:
                k = hexc("2a2a2a")
        if wear and (u in (1, span - 2)) and v % rows == 1:
            k = hexc("4a4a4a")
        if not wear and face == "top" and v % rows == 0:
            k = shade(k, 14)                       # a shine along each board
        return k
    return paint


def solid(colour, dark=-20):
    def paint(face, x, y, w, h):
        return shade(colour, dark) if x in (0, w - 1) or y in (0, h - 1) else colour
    return paint


def shiny(colour, stripe=None, bottom=None):
    """Fresh paint: a light shine on top, an optional white band and a darker bottom (antifouling)."""
    def paint(face, x, y, w, h):
        k = colour
        if face == "top":
            return shade(colour, 18) if (x + y) % 9 else shade(colour, 34)
        if face == "bottom":
            return bottom or shade(colour, -30)
        if bottom and y >= h - 2:
            k = bottom
        if stripe and h > 4 and y in (1, 2):
            k = stripe
        if x in (0, w - 1):
            k = shade(k, -12)
        if y == 0 and k == colour:
            k = shade(k, 22)
        return k
    return paint


def lamp(glow="ffd65a", frame="2f2f33"):
    def paint(face, x, y, w, h):
        if face in ("top", "bottom") or x in (0, w - 1) or y in (0, h - 1):
            return hexc(frame)
        return hexc(glow) if (x + y) % 3 else shade(hexc(glow), -30)
    return paint


def light(colour):
    def paint(face, x, y, w, h):
        return shade(hexc(colour), 40) if (x, y) == (0, 0) else hexc(colour)
    return paint


def log(seed):
    """A log lying along z: bark all round, rings on the ends."""
    rnd = random.Random(seed)
    bark, ring, core = hexc("5b4126"), hexc("b08a5a"), hexc("8a6a40")

    def paint(face, x, y, w, h):
        if face in ("front", "back"):
            d = max(abs(x - (w - 1) / 2), abs(y - (h - 1) / 2))
            return ring if d >= min(w, h) / 2 - 1 else (core if int(d) % 2 else shade(core, -14))
        k = shade(bark, -16) if (x * 3 + y * 7 + seed) % 5 == 0 else bark
        if rnd.random() < 0.04:
            k = mix(k, hexc("4f6b2a"), 0.5)       # moss
        return k
    return paint


def rope(face, x, y, w, h):
    base = hexc("c8b07a")
    return shade(base, -28) if (x + y) % 3 == 0 else base


def barrel(face, x, y, w, h):
    if face in ("top", "bottom"):
        return hexc("6e5032") if (x + y) % 4 else hexc("5a4128")
    if y in (1, h - 2):
        return hexc("55585c")                     # iron hoops
    return hexc("7d5a36") if x % 3 else hexc("5f4429")


def life_ring(first_orange):
    """Half orange, half white along its length (four boxes make the ring)."""
    def paint(face, x, y, w, h):
        long_side = max(w, h)
        i = x if w >= h else y
        orange = (i < long_side / 2) == first_orange
        return hexc("f26b1d") if orange else hexc("f4f1ea")
    return paint


def net(colour, holes=0.0, seed=0, floats=None):
    """A fishing net: a grid of cord with see-through holes; torn = big ragged holes and a frayed bottom edge."""
    rnd = random.Random(seed)
    tears = [(rnd.randint(0, 30), rnd.randint(2, 14), rnd.randint(2, 5)) for _ in range(int(holes * 10))]

    def paint(face, x, y, w, h):
        if face not in ("side_a", "side_b", "front", "back"):
            return hexc(colour)
        u, v = (x, y) if face in ("side_a", "side_b") else (x, y)
        for tx, ty, r in tears:
            if (u - tx) ** 2 + (v - ty) ** 2 < r * r:
                return CLEAR
        if holes and v > h - 3 and (u * 7 + v) % 3:
            return CLEAR                           # frayed bottom
        if floats and v == 0:
            return hexc(floats) if u % 4 == 1 else hexc(colour)
        if u % 2 == 0 or v % 2 == 0:
            return shade(hexc(colour), -10 if (u + v) % 4 else 0)
        return CLEAR
    return paint


def wheel(face, x, y, w, h):
    if face in ("front", "back"):
        if x in (0, w - 1) or y in (0, h - 1) or x == y or x == w - 1 - y:
            return hexc("6b4a2a")
        return CLEAR
    return hexc("6b4a2a")


def window_frame(colour):
    def paint(face, x, y, w, h):
        return shade(hexc(colour), -24) if x in (0, w - 1) or y in (0, h - 1) else hexc(colour)
    return paint


HULL, LIGHT, DARK = hexc("7a5a36"), hexc("9a7650"), hexc("5a4128")
SWAY = {"hull": {"rotation": [0, 0, "math.sin(q.life_time * 50) * 1.5"]}}


class Model:
    def __init__(self):
        self.cubes, self.bones, self.anims = [], {}, {}

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        self.bones[name] = (parent, pivot)

    def box(self, bone, origin, size, paint):
        self.cubes.append((bone, {"origin": origin, "size": size, "paint": paint}))

    def done(self):
        return {"cubes": self.cubes, "bones": self.bones, "anims": self.anims}


# ================================================================ the Old Boat (4 seats, the port's own boat)
# "Fix Up the Old Boat" (a Boat Upgrade) gives it levels 1-6, shown by the client entity property ocean:level:
#   1 as it always was (oars, an old sooty lantern)   2 a rusty little motor + propeller at the back
#   3 a lamp on the post that lights up at night (property ocean:lamp)   4 the propeller is clean shiny metal
#   5 the whole boat is clean: fresh varnished wood with a white band (the second skin, made with clean=True)
#   6 a clean net on a boom that dunks into the water, and two steel propellers
# SHOW: which bones show at which level (Molang for the render controller's part_visibility).
_LV = "q.property('ocean:level')"
OLD_BOAT_SHOW = {
    "lantern": f"{_LV} <= 2",
    "lamp": f"{_LV} >= 3",
    "lamp_off": f"{_LV} >= 3 && !q.property('ocean:lamp')",
    "lamp_on": f"{_LV} >= 3 && q.property('ocean:lamp')",
    "motor_rust": f"{_LV} >= 2 && {_LV} <= 3", "prop_rust": f"{_LV} >= 2 && {_LV} <= 3",
    "motor_clean": f"{_LV} >= 4 && {_LV} <= 5", "prop_clean": f"{_LV} >= 4 && {_LV} <= 5",
    "motor_l": f"{_LV} >= 6", "prop_l": f"{_LV} >= 6", "motor_r": f"{_LV} >= 6", "prop_r": f"{_LV} >= 6",
    "boom": f"{_LV} >= 6", "net": f"{_LV} >= 6",
}
OLD_BOAT_GLOW = ["lamp_on"]        # drawn with the glowing (emissive) material


def rust(seed):
    """Old rusty iron: brown-orange with darker pits and bright orange flakes."""
    rnd = random.Random(seed)
    spots = {(rnd.randint(0, 14), rnd.randint(0, 14)): rnd.choice(["5e3320", "c27a3c", "4a2a18"]) for _ in range(14)}

    def paint(face, x, y, w, h):
        if (x, y) in spots:
            return hexc(spots[(x, y)])
        k = hexc("8a4b2a") if (x * 3 + y * 5 + seed) % 4 else hexc("a5582c")
        return shade(k, -14) if x in (0, w - 1) or y in (0, h - 1) else k
    return paint


def metal(colour="b8bcc0"):
    """Clean shiny metal: a bright shine along the top edge and a darker rim."""
    def paint(face, x, y, w, h):
        k = hexc(colour)
        if face == "top" or y == 0:
            return shade(k, 34)
        if (x + y) % 5 == 0:
            k = shade(k, 18)
        return shade(k, -22) if x in (0, w - 1) or y == h - 1 else k
    return paint


def lamp_glass(colour, glow=False, frame="2f2f33"):
    """The new lamp's glass panes with a dark frame. glow: the glass has alpha 0, which the glowing material
    (entity_emissive_alpha) draws at full brightness - it is not see-through."""
    def paint(face, x, y, w, h):
        if face in ("top", "bottom") or x == 0 or y in (0, h - 1):
            return hexc(frame)
        c = hexc(colour) if (x + y) % 3 else shade(hexc(colour), 26)
        return c[:3] + (0,) if glow else c
    return paint


def _motor(m, name, prop, x, paint, blades):
    """A little outboard motor on the stern at side offset x, with a propeller (spins while moving)."""
    m.bone(name, "hull", (x, 8, 22))
    m.box(name, (x - 2, 6, 20), (4, 3, 2), paint)            # clamp on the stern
    m.box(name, (x - 2.5, 8, 21), (5, 5, 4), paint)          # the engine
    m.box(name, (x - 0.75, -6, 22.5), (1.5, 14, 1.5), paint)  # the leg down into the water
    m.bone(prop, name, (x, -5, 25))
    m.box(prop, (x - 3.5, -5.5, 24.5), (7, 1, 1), blades)
    m.box(prop, (x - 0.5, -8.5, 24.5), (1, 7, 1), blades)


def old_boat(clean=False):
    """clean=False: the weathered skin (levels 1-4); True: the same boxes painted fresh (levels 5-6)."""
    m = Model()
    for name, parent, pivot in [("hull", None, (0, 0, 0)), ("oar_l", "hull", (10.5, 8.5, -1)),
                                ("oar_r", "hull", (-10.5, 8.5, -1)), ("pole", "hull", (6.5, 8, -17.5)),
                                ("lantern", "pole", (6.5, 21, -21.5)), ("lamp", "pole", (6.5, 22, -17.5)),
                                ("lamp_off", "lamp", (6.5, 25, -17.5)), ("lamp_on", "lamp", (6.5, 25, -17.5))]:
        m.bone(name, parent, pivot)
    b = m.box
    if clean:   # fresh varnished boards; the sides get a white band
        fresh = hexc("8a5f34")
        side = lambda seed, patch=None: planks(fresh, seed, wear=False, stripe=(1, hexc("f4f1ea")))
        wood = lambda base, seed, **kw: planks(shade(base, 8), seed, wear=False, **{k: v for k, v in kw.items() if k != "patch"})
    else:
        side = lambda seed, patch=None: planks(HULL, seed, patch=patch)
        wood = lambda base, seed, **kw: planks(base, seed, **kw)
    b("hull", (-9, 0, -16), (18, 2, 34), wood(DARK, 1, rows=3, along="y"))
    b("hull", (9, 0, -16), (2, 8, 34), side(2, patch=(1, 10, 6)))
    b("hull", (-11, 0, -16), (2, 8, 34), side(3, patch=(0, 20, 5)))
    b("hull", (-11, 0, 18), (22, 8, 2), side(4))
    b("hull", (-9, 1, -19), (18, 7, 3), side(5))
    b("hull", (-6, 2, -22), (12, 7, 3), side(6))
    b("hull", (-2, 3, -24), (4, 7, 2), wood(DARK, 7))
    b("hull", (9, 8, -16), (2, 1, 34), wood(LIGHT, 8, rows=8))
    b("hull", (-11, 8, -16), (2, 1, 34), wood(LIGHT, 9, rows=8))
    b("hull", (-9, 5, -13), (18, 1, 3), wood(LIGHT, 10))
    b("hull", (-9, 5, -2), (18, 1, 4), wood(LIGHT, 11))
    b("hull", (-9, 5, 11), (18, 1, 4), wood(LIGHT, 12))
    oar, blade = ("a07a4a", "c0965e") if clean else ("8c6a40", "a88456")
    b("oar_l", (10, 8, -1.5), (16, 1, 1), solid(hexc(oar)))
    b("oar_l", (21, 6.5, -1.5), (6, 3, 1), solid(hexc(blade)))
    b("oar_r", (-26, 8, -1.5), (16, 1, 1), solid(hexc(oar)))
    b("oar_r", (-27, 6.5, -1.5), (6, 3, 1), solid(hexc(blade)))
    b("pole", (6, 8, -18), (1, 14, 1), solid(hexc("6b4a2a" if clean else "4a3622")))
    b("pole", (6, 21, -22), (1, 1, 4), solid(hexc("6b4a2a" if clean else "4a3622")))
    # level 1-2: an old sooty lantern that doesn't work
    b("lantern", (6, 19, -22), (1, 2, 1), solid(hexc("3a3a3a")))
    b("lantern", (5, 15, -23), (3, 4, 3), lamp(glow="6b6248", frame="2a2a2a"))
    # level 3+: a proper lamp on top of the post: dark glass by day, glowing at night
    b("lamp", (5.5, 22, -18.5), (2, 1, 2), metal("55585c"))
    b("lamp", (4, 28, -20), (5, 1, 5), metal("2f6f4a"))
    b("lamp", (5.5, 29, -18.5), (2, 1, 2), metal("2f6f4a"))
    b("lamp_off", (4.5, 23, -19.5), (4, 5, 4), lamp_glass("8f9a96"))
    b("lamp_on", (4.5, 23, -19.5), (4, 5, 4), lamp_glass("ffd65a", glow=True))
    # level 2-3 rusty motor, level 4-5 clean motor, level 6 two steel motors
    _motor(m, "motor_rust", "prop_rust", 0, rust(3), rust(5))
    _motor(m, "motor_clean", "prop_clean", 0, metal("8d9399"), metal("d6dade"))
    _motor(m, "motor_l", "prop_l", 5, metal("9aa3ab"), metal("dfe4e8"))
    _motor(m, "motor_r", "prop_r", -5, metal("9aa3ab"), metal("dfe4e8"))
    # level 6: a clean green net with yellow floats on a boom over the side; it dunks into the water and comes up
    m.bone("boom", "hull", (-11, 10, 12.5))
    b("boom", (-18, 9.5, 12), (7, 1, 1), metal("8d9399"))
    m.bone("net", "boom", (-17.5, 10, 12.5))
    b("net", (-18, -4, 8), (1, 14, 9), net("2f8a4a", floats="f2c53d"))
    stroke = "q.life_time * 300"
    m.anims["row"] = {
        "oar_l": {"rotation": [0, f"-20 + v.row * math.sin({stroke}) * 30", f"16 - v.row * math.cos({stroke}) * 10"]},
        "oar_r": {"rotation": [0, f"20 - v.row * math.sin({stroke}) * 30", f"-16 + v.row * math.cos({stroke}) * 10"]}}
    m.anims["sway"] = {"lantern": {"rotation": ["math.sin(q.life_time * 110) * 9", 0, "math.cos(q.life_time * 80) * 6"]},
                       **SWAY}
    spin = {"rotation": [0, 0, "q.life_time * 1800 * v.run"]}
    m.anims["props"] = {p: spin for p in ("prop_rust", "prop_clean", "prop_l", "prop_r")}
    # the net: down into the water and back up every 4 seconds
    m.anims["dunk"] = {"net": {"position": [0, "-6 * (0.5 - 0.5 * math.cos(q.life_time * 90))", 0],
                               "rotation": ["math.sin(q.life_time * 60) * 3", 0, 0]}}
    out = m.done()
    out["show"], out["glow"] = OLD_BOAT_SHOW, OLD_BOAT_GLOW
    return out


# ================================================================ canoes (2 seats, narrow)
def _canoe(m, half, side_paint, floor_paint, end_paint, seat_paint):
    b = m.box
    b("hull", (-5, 0, -half), (10, 1, 2 * half), floor_paint)
    b("hull", (5, 0, -half), (2, 6, 2 * half), side_paint(1))
    b("hull", (-7, 0, -half), (2, 6, 2 * half), side_paint(2))
    for sign in (-1, 1):                       # pointed bow and stern
        z1 = half if sign > 0 else -half - 3
        b("hull", (-5, 1, z1), (10, 5, 3), end_paint)
        z2 = half + 3 if sign > 0 else -half - 6
        b("hull", (-3, 2, z2), (6, 4, 3), end_paint)
        z3 = half + 6 if sign > 0 else -half - 8
        b("hull", (-1, 3, z3), (2, 4, 2), end_paint)
    b("hull", (-5, 3, -11), (10, 1, 3), seat_paint)
    b("hull", (-5, 3, 8), (10, 1, 3), seat_paint)


def _paddle(m, name, pivot, shaft, blade):
    m.bone(name, "hull", pivot)
    x, y, z = pivot
    m.box(name, (x - 0.5, y - 13, z - 0.5), (1, 14, 1), solid(hexc(shaft)))
    m.box(name, (x - 0.5, y - 18, z - 1.5), (1, 5, 3), solid(hexc(blade)))


def old_canoe():
    m = Model()
    m.bone("hull")
    _canoe(m, 20, lambda s: planks(HULL, 20 + s, patch=(s, 8 + 10 * s, 6)), planks(DARK, 23, along="y"),
           planks(DARK, 24), planks(LIGHT, 25))
    # patches: a reddish board and a tin patch nailed over holes
    m.box("hull", (7, 2, -8), (1, 3, 6), solid(hexc("8a4b32")))
    m.box("hull", (-8, 1, 4), (1, 2, 5), solid(hexc("8d9296")))
    _paddle(m, "paddle", (8, 11, -9), "8c6a40", "a88456")
    stroke = "q.life_time * 260"
    m.anims["paddle"] = {"paddle": {"rotation": [f"-10 + v.row * math.sin({stroke}) * 35", 0, f"12 + v.row * math.cos({stroke}) * 6"]},
                         **SWAY}
    return m.done()


def new_canoe():
    m = Model()
    m.bone("hull")
    red, white = hexc("c8282c"), hexc("f4f1ea")
    _canoe(m, 22, lambda s: shiny(red, stripe=white), planks(hexc("c99a5e"), 30, along="y", wear=False),
           shiny(red), planks(hexc("d9ad72"), 31, wear=False))
    m.box("hull", (5, 6, -22), (2, 1, 44), planks(hexc("d9ad72"), 32, rows=8, wear=False))   # varnished trim
    m.box("hull", (-7, 6, -22), (2, 1, 44), planks(hexc("d9ad72"), 33, rows=8, wear=False))
    _paddle(m, "paddle_f", (8, 11, -10), "d9ad72", "1d1d22")
    _paddle(m, "paddle_b", (-8, 11, 10), "d9ad72", "1d1d22")
    stroke = "q.life_time * 400"
    m.anims["paddle"] = {
        "paddle_f": {"rotation": [f"-10 + v.row * math.sin({stroke}) * 35", 0, "12"]},
        "paddle_b": {"rotation": [f"-10 - v.row * math.sin({stroke}) * 35", 0, "-12"]}, **SWAY}
    return m.done()


# ================================================================ rafts (4 seats, steady)
def _raft(m):
    m.bone("hull")
    for i, x in enumerate([-20, -12, -4, 4, 12]):
        m.box("hull", (x, 0, -22), (8, 6, 44), log(i))
    for z in (-17, -1, 15):                    # rope lashings
        m.box("hull", (-21, -0.5, z), (42, 7, 2), rope)
    for x, z in [(-23, -21), (17, -21), (-23, 15), (17, 15)]:   # barrels underneath, to float on
        m.box("hull", (x, -3, z), (6, 7, 6), barrel)


def raft():
    m = Model()
    _raft(m)
    m.box("hull", (-18, 6, 10), (6, 5, 6), barrel)      # a barrel to sit on at the back
    m.anims["bob"] = {"hull": {"rotation": ["math.sin(q.life_time * 40) * 0.6", 0, "math.cos(q.life_time * 33) * 0.6"]}}
    return m.done()


def motor_raft():
    m = Model()
    _raft(m)
    m.bone("motor", "hull", (0, 8, 24))
    m.box("motor", (-4, 6, 20), (8, 2, 4), planks(DARK, 40))              # mount
    m.box("motor", (-3, 8, 22), (6, 6, 5), solid(hexc("c8282c")))          # engine cover
    m.box("motor", (-3, 14, 22), (6, 1, 5), solid(hexc("55585c")))
    m.box("motor", (-0.5, 11, 15), (1, 1, 7), solid(hexc("1d1d22")))       # tiller
    m.box("motor", (-1, -6, 25), (2, 14, 2), solid(hexc("55585c")))        # leg down into the water
    m.bone("prop", "motor", (0, -5, 28))
    m.box("prop", (-4, -5.5, 27.5), (8, 1, 1), solid(hexc("b8b8b8")))
    m.box("prop", (-0.5, -9, 27.5), (1, 8, 1), solid(hexc("b8b8b8")))
    m.anims["motor"] = {
        "prop": {"rotation": [0, 0, "q.life_time * 1800 * v.run"]},
        "motor": {"position": [0, "math.sin(q.life_time * 3000) * 0.15 * v.run", 0]}}
    return m.done()


def rescue_raft():
    m = Model()
    _raft(m)
    m.box("hull", (14, 6, 15), (2, 16, 2), solid(hexc("4a3622")))           # post
    m.bone("ring", "hull", (15, 21, 14))
    m.box("ring", (9, 17, 13), (10, 2, 2), life_ring(True))
    m.box("ring", (9, 7, 13), (10, 2, 2), life_ring(False))
    m.box("ring", (9, 9, 13), (2, 8, 2), life_ring(True))
    m.box("ring", (17, 9, 13), (2, 8, 2), life_ring(False))
    m.box("hull", (-16, 6, 12), (6, 2, 6), rope)                            # coiled rope
    m.box("hull", (-10, 6, 14.5), (24, 1, 1), rope)
    m.anims["ring"] = {"ring": {"rotation": ["math.sin(q.life_time * 70) * 5", 0, "math.cos(q.life_time * 55) * 4"]},
                       "hull": {"rotation": ["math.sin(q.life_time * 40) * 0.6", 0, 0]}}
    return m.done()


# ================================================================ fishing boats (6 seats, a wheelhouse, a net)
def _fishing(m, new):
    m.bone("hull")
    m.bone("cabin", "hull", (0, 6, 18))
    if new:
        side = lambda s: shiny(hexc("f4f1ea"), stripe=hexc("1f5fa8"), bottom=hexc("a8282c"))
        deck = planks(hexc("c99a5e"), 50, along="y", wear=False)
        cabin, roof, trim = shiny(hexc("f4f1ea")), shiny(hexc("1f5fa8")), solid(hexc("1f5fa8"))
        dark = shiny(hexc("a8282c"))
    else:
        side = lambda s: planks(hexc("4f6f86"), 50 + s, patch=(s + 1, 12 * s, 7))   # faded blue paint
        deck = planks(LIGHT, 53, along="y")
        cabin, roof, trim = planks(hexc("8a7a62"), 54), planks(DARK, 55), solid(hexc("5a4128"))
        dark = planks(DARK, 56)
    b = m.box
    b("hull", (-16, 0, -34), (32, 4, 68), dark)                    # the bottom
    b("hull", (-18, 4, -36), (36, 2, 72), deck)                     # the deck
    b("hull", (18, 0, -36), (2, 12, 72), side(1))
    b("hull", (-20, 0, -36), (2, 12, 72), side(2))
    b("hull", (-20, 0, 36), (40, 12, 2), side(3))                   # stern
    b("hull", (-18, 1, -40), (36, 11, 4), side(4))                  # bow
    b("hull", (-14, 2, -44), (28, 10, 4), side(5))
    b("hull", (-9, 3, -48), (18, 9, 4), side(6))
    b("hull", (-4, 4, -51), (8, 8, 3), side(7))
    b("hull", (18, 12, -36), (2, 1, 72), trim)                      # rails
    b("hull", (-20, 12, -36), (2, 1, 72), trim)
    # the wheelhouse: walls, a big front window, a roof; the captain stands inside at the wheel
    b("cabin", (-12, 6, 28), (24, 24, 2), cabin)
    b("cabin", (-12, 6, 8), (2, 24, 20), cabin)
    b("cabin", (10, 6, 8), (2, 24, 20), cabin)
    b("cabin", (-12, 6, 8), (24, 10, 2), cabin)
    b("cabin", (-12, 16, 8), (4, 10, 2), window_frame("f4f1ea" if new else "8a7a62"))
    b("cabin", (8, 16, 8), (4, 10, 2), window_frame("f4f1ea" if new else "8a7a62"))
    b("cabin", (-12, 26, 8), (24, 4, 2), cabin)
    b("cabin", (-14, 30, 6), (28, 2, 26), roof)
    b("cabin", (-4, 6, 10), (8, 8, 3), solid(hexc("3a3a3a")))       # the wheel's stand
    m.bone("wheel", "cabin", (0, 17, 11.5))
    b("wheel", (-3, 14, 11), (6, 6, 1), wheel)
    # the net hanging off the right side from a pole
    m.bone("net", "hull", (21, 14, -17))
    b("hull", (19, 13, -32 if new else -30), (2, 2, 30 if new else 26), solid(hexc("8c8c8c" if new else "5f4a33")))
    if new:
        b("net", (21, -4, -31), (1, 17, 28), net("2f8a4a", floats="f2c53d"))
    else:
        b("net", (21, -1, -29), (1, 14, 24), net("6f6a52", holes=0.4, seed=7, floats="b8743a"))
    if new:
        m.bone("mast", "cabin", (0, 32, 23))
        b("mast", (-1, 32, 22), (2, 18, 2), solid(hexc("b8b8b8")))
        b("mast", (-6, 46, 22.5), (12, 1, 1), solid(hexc("b8b8b8")))
        m.bone("top_light", "mast", (0, 51, 23))
        b("top_light", (-1.5, 50, 21.5), (3, 2, 3), light("ff3030"))
        b("cabin", (-14, 32, 8), (2, 2, 2), light("ff3030"))       # red to the left, green to the right
        b("cabin", (12, 32, 8), (2, 2, 2), light("30e060"))
        b("cabin", (-2, 32, 7), (4, 3, 3), lamp("fff8d8", "55585c"))   # searchlight
        m.anims["lights"] = {"top_light": {"scale": "math.mod(q.life_time, 1.2) < 0.6 ? 1 : 0"}}
    else:
        b("cabin", (-1, 32, 9), (2, 3, 2), lamp())                    # an old lantern on the roof
        b("hull", (-18, 6, -30), (5, 5, 5), barrel)                   # an old barrel and a tyre
        b("hull", (14, 6, 24), (4, 2, 4), solid(hexc("1d1d22")))
    m.anims["net"] = {"net": {"rotation": [f"math.sin(q.life_time * 60) * 4 - v.row * 10", 0,
                                           f"math.cos(q.life_time * 45) * 3 + v.row * 8"]}, **SWAY}


def old_fishing_boat():
    m = Model()
    _fishing(m, False)
    return m.done()


def new_fishing_boat():
    m = Model()
    _fishing(m, True)
    return m.done()


MODELS = {
    "old_boat": old_boat, "old_canoe": old_canoe, "new_canoe": new_canoe, "raft": raft, "motor_raft": motor_raft,
    "rescue_raft": rescue_raft, "old_fishing_boat": old_fishing_boat, "new_fishing_boat": new_fishing_boat,
}
