"""Pictures of the hotel (tools/park/things/hotel.py), drawn from its own plan and models by our own code (not the game), the
right way round (as you see it standing in front of it: the plan's x runs to the left).

    python tools/preview_park_hotel.py            -> ParkAddon/design/hotel_preview.png   the three levels from outside
                                                     ParkAddon/design/hotel_inside.png    lobby, a floor, the suite, the roof
                                                     ParkAddon/design/hotel_models.png    beds, desk, Quackers, treats, kits
    python tools/preview_park_hotel.py --out <folder> [part ...]   single pictures (parts: out in models)
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean import restaurant_models as rm  # noqa: E402
from ocean import workers_gen as wg  # noqa: E402
from park import blocks, people  # noqa: E402
from park import hotel_models as M  # noqa: E402
from park.common import hexc, shade  # noqa: E402
from park.things import hotel as H  # noqa: E402

DESIGN = Path(__file__).resolve().parent.parent / "ParkAddon" / "design"
CONCRETE = {"white": "d4dadb", "orange": "e06100", "magenta": "a9309f", "light_blue": "2489c7", "yellow": "f0af15", "lime": "5ea818", "pink": "d5658e", "cyan": "157788",
            "purple": "641f9c", "blue": "2c2e8f", "red": "8e2020", "black": "101216"}
WOOL = {"white": "eceff0", "orange": "f07613", "light_blue": "3aafd9", "yellow": "f8c627", "lime": "70b919", "pink": "ed8dac", "purple": "792aac", "red": "a12722",
        "blue": "35399d", "cyan": "158991", "magenta": "bd44b3"}
COL = {"smooth_quartz": "ece6df", "grass_block": "6aa84a", "sea_lantern": "dcf0ea", "ochre_froglight": "fdf3b8", "pale_oak_fence": "e6dcd6", "birch_planks": "c9b780", "gold_block": "f8d33c",
       "azalea_leaves_flowered": "b884b8", "oak_leaves": "4a8a2a", "lantern": "ffd060", "cherry_stairs": "e8b4ae", "cherry_planks": "e8b4ae", "quartz_stairs": "ebe6e0", "birch_wall_sign": "d8c48a",
       "flower_pot": "8a4a3a", "water": "3f8fe8", "ride_sign": "2f7fd0"}
CUSTOM = {}
for _c in M.BED_COLOURS:
    for _s in M.BED_STATES:
        CUSTOM[M.bed_id("head", _c, _s)] = M.bed_head(_c, _s)
        CUSTOM[M.bed_id("foot", _c, _s)] = M.bed_foot(_c, _s)
CUSTOM.update({M.DESK: M.desk_boxes(), M.BELL: M.desk_boxes(True), M.KEYS: M.keys_boxes(), M.PHONE: M.phone_boxes(), M.LAMP: M.lamp_boxes(), M.PILLOWS: M.pillows_boxes(), M.LUGGAGE: M.luggage_boxes()})
YAW = {"-z": 180, "+z": 0, "+x": -90, "-x": 90}


def colour(n):
    n = n.split(":")[-1]
    for end, table in (("_concrete", CONCRETE), ("_wool", WOOL), ("_carpet", WOOL), ("_stained_glass", WOOL)):
        if n.endswith(end):
            return hexc(table[n[:-len(end)]])
    return hexc(COL.get(n, "ff00ff"))


class View:
    """A flat picture (parallel lines stay parallel) with a depth buffer. turn: degrees round the house (0 = straight on
    from the front), tilt: degrees looking down. Points are given in the plan's own squares."""

    def __init__(self, turn, tilt, scale, box, bg=(190, 226, 244)):
        a, b = math.radians(turn), math.radians(tilt)
        self.right = np.array([-math.cos(a), 0, math.sin(a)])                    # (the plan's +x is on the left)
        self.fwd = np.array([math.sin(a) * math.cos(b), -math.sin(b), math.cos(a) * math.cos(b)])
        self.up = np.cross(self.right, self.fwd)
        if self.up[1] < 0:
            self.up = -self.up
        c = np.array([[x, y, z] for x in (box[0], box[3]) for y in (box[1], box[4]) for z in (box[2], box[5])], float)
        u, v = c @ self.right, c @ self.up
        self.k, self.u0, self.v1 = scale, u.min() - .3, v.max() + .3
        self.w, self.h = int((u.max() - u.min() + .6) * scale), int((v.max() - v.min() + .6) * scale)
        self.img = np.zeros((self.h, self.w, 3), np.float32)
        self.img[:] = bg
        self.z = np.full((self.h, self.w), 1e9)
        self.sun = np.array([.35, .8, -.5]) / np.linalg.norm([.35, .8, -.5])

    def quad(self, p, col, alpha=1.0, lit=True):
        p = np.asarray(p, float)
        n = np.cross(p[1] - p[0], p[3] - p[0])
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            return
        n = n / ln
        if n @ self.fwd > 0:
            n = -n
        light = .74 + .3 * max(-.3, float(n @ self.sun)) if lit else 1.0
        c = np.clip(np.array(col[:3], float) * light, 0, 255)
        x, y, d = (p @ self.right - self.u0) * self.k, (self.v1 - p @ self.up) * self.k, p @ self.fwd
        for t in ((0, 1, 2), (0, 2, 3)):
            ax, bx, cx = x[list(t)]
            ay, by, cy = y[list(t)]
            area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(area) < 1e-9:
                continue
            x0, x1 = max(0, math.floor(min(ax, bx, cx))), min(self.w - 1, math.ceil(max(ax, bx, cx)))
            y0, y1 = max(0, math.floor(min(ay, by, cy))), min(self.h - 1, math.ceil(max(ay, by, cy)))
            if x0 > x1 or y0 > y1:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            wb = ((X - ax) * (cy - ay) - (cx - ax) * (Y - ay)) / area
            wc = ((bx - ax) * (Y - ay) - (X - ax) * (by - ay)) / area
            e = -1e-6 if t[1] == 1 else 1e-6                       # (the shared edge is drawn once: see-through faces show no seam)
            inside = (wb >= (-1e-6)) & (wc >= (e if t[1] == 2 else -1e-6)) & (wb + wc <= 1 + 1e-6)
            D = d[t[0]] + wb * (d[t[1]] - d[t[0]]) + wc * (d[t[2]] - d[t[0]])
            Z = self.z[y0:y1 + 1, x0:x1 + 1]
            hit = inside & (D < Z - 1e-5)
            part = self.img[y0:y1 + 1, x0:x1 + 1]
            if alpha >= 1:
                Z[hit] = D[hit]
                part[hit] = c
            else:
                part[hit] = part[hit] * (1 - alpha) + c * alpha

    def picture(self):
        return Image.fromarray(np.clip(self.img, 0, 255).astype(np.uint8))


FACES = (((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))), ((1, 0, 0), ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0))),
         ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))), ((0, 1, 0), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1))),
         ((0, 0, -1), ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0))), ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))))


def rot(v, yaw):
    """A step (right hand side... x, y, z in blocks, for somebody looking to the back) turned to look along an own yaw."""
    a = math.radians(yaw)
    return v[0] * math.cos(a) - v[2] * math.sin(a), v[1], v[0] * math.sin(a) + v[2] * math.cos(a)


def model_point(at, yaw, p, scale=1 / 16):
    """A point of a model (pixels, front toward -z) standing at `at`, looking along an own yaw."""
    q = rot((p[0] * scale, p[1] * scale, -p[2] * scale), yaw)
    return at[0] + q[0], at[1] + q[1], at[2] + q[2]


def cube_quads(c, put, texel):
    """The pixels of a box: put(point in pixels) -> a point; texel(face, i, j, w, h) -> its colour."""
    o, s = c["origin"], c["size"]
    for face, _, _, nu, nv, corner, du, dv in wg.face_frames({**c, "uv": (0, 0)}):
        name = {"right": "side_a", "left": "side_b"}.get(face, face)
        for i in range(nu):
            for j in range(nv):
                k = texel(name, i, j, nu, nv)
                if len(k) > 3 and k[3] == 0:
                    continue
                pts = [put([o[m] + (corner[m] + a * du[m] + b * dv[m]) * s[m] for m in range(3)]) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                yield pts, k


def cube_turn(c):
    if "rotation" not in c:
        return lambda p: p
    R = wg._rot(*c["rotation"]) if not isinstance(wg._rot(0, 0, 0), dict) else None
    pv = c["pivot"]
    return lambda p: [pv[i] + sum(R[i][k] * (p[k] - pv[k]) for k in range(3)) for i in range(3)]


def draw_boxes(v, boxes, at, yaw):
    for c in boxes:
        t = cube_turn(c)
        paint = c["paint"] if callable(c["paint"]) else (lambda f, x, y, w, h, k=c["paint"]: k)
        for q, k in cube_quads(c, lambda p: model_point(at, yaw, t(p)), paint):
            v.quad(q, k)


def draw_bones(v, bones, at, yaw, pose=None, hide=()):
    """A mob whose cubes have painters (Quackers)."""
    by = {b["name"]: b for b in bones}
    for b in bones:
        if b["name"] in hide:
            continue
        for c in b["cubes"]:
            paint = c["paint"] if callable(c["paint"]) else (lambda f, x, y, w, h, k=c["paint"]: k)
            for q, k in cube_quads(c, lambda p, n=b["name"]: model_point(at, yaw, rm._transform(by, n, p, pose)), paint):
                v.quad(q, k)


_people = {}


def draw_person(v, look, at, yaw, pose, t=.5):
    """One of the park's people; pose "sleep" is hotel_models.sleep_anim on top of standing."""
    if not _people:
        _people["m"] = people.model()
    bones, _, skins = _people["m"]
    lk = people.LOOKS[look]
    by = {b["name"]: b for b in bones}
    if pose == "sleep":
        ps = people.pose_at(lk, "stand", t)
        for bone, ch in rm._pose_at([M.sleep_anim()], t).items():
            for c, vec in ch.items():
                old = ps.setdefault(bone, {}).get(c, (0, 0, 0))
                ps[bone][c] = tuple(a + b for a, b in zip(old, vec))
    else:
        ps = people.pose_at(lk, pose, t)
    hide = people.hidden(lk)
    px = skins[look].load()

    def gone(b):
        while b:
            if b["name"] in hide:
                return True
            b = by.get(b["parent"])
        return False
    for b in bones:
        if gone(b):
            continue
        for c in b["cubes"]:
            fr = {("side_a" if f[0] == "right" else "side_b" if f[0] == "left" else f[0]): f for f in wg.face_frames(c)}
            for q, k in cube_quads(c, lambda p, n=b["name"]: model_point(at, yaw, rm._transform(by, n, p, ps)), lambda f, i, j, w, h: px[fr[f][1] + i, fr[f][2] + j]):
                v.quad(q, k)


THIN = {"lantern": (.32, 0, .32, .68, .56, .68), "flower_pot": (.3, 0, .3, .7, .9, .7)}


def draw_house(v, t, keep=lambda x, y, z: True, fine=True, swap=None):
    """The plan's blocks (only those keep() says yes to). fine: our own blocks pixel by pixel."""
    c = {}
    for b, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    c[(x, y, z)] = b
    c.update(swap or {})
    name = lambda b: b if isinstance(b, str) else b["id"]
    c = {p: b for p, b in c.items() if name(b) != "minecraft:air" and keep(*p)}
    part = lambda n: "glass" in n or n == "minecraft:water" or n in CUSTOM or any(q in n for q in ("carpet", "_sign", "fence", "stairs", "flower_pot", ":lantern"))
    clear = []
    for (x, y, z), b in c.items():
        n = name(b)
        if n in CUSTOM:
            yaw = YAW[b["dir"]] if isinstance(b, dict) else 180
            if fine:
                draw_boxes(v, CUSTOM[n], (x + .5, y, z + .5), yaw)
            continue
        short = n.split(":")[1]
        col = colour(n)
        boxes_ = [(0, 0, 0, 1, 1, 1)]
        if short in THIN:
            boxes_ = [THIN[short]]
        elif "carpet" in short:
            boxes_ = [(0, 0, 0, 1, .07, 1)]
        elif "fence" in short:
            same = lambda dx, dz: name(c.get((x + dx, y, z + dz), "")) == n
            boxes_ = [(.38, 0, .38, .62, 1, .62)]
            for h0, h1 in ((.38, .56), (.75, .94)):
                boxes_ += [(.62, h0, .44, 1, h1, .56)] * same(1, 0) + [(0, h0, .44, .38, h1, .56)] * same(-1, 0) + [(.44, h0, .62, .56, h1, 1)] * same(0, 1) + [(.44, h0, 0, .56, h1, .38)] * same(0, -1)
        elif "stairs" in short:
            boxes_ = [(0, 0, 0, 1, .5, 1), {"+x": (.5, .5, 0, 1, 1, 1), "-x": (0, .5, 0, .5, 1, 1), "+z": (0, .5, .5, 1, 1, 1), "-z": (0, .5, 0, 1, 1, .5)}[b["dir"]]]
        elif "wall_sign" in short:
            boxes_ = [(0, .28, .87, 1, .78, 1) if b["dir"] == "-z" else (0, .28, 0, 1, .78, .13)]
        elif short == "ride_sign":
            boxes_ = [(.15, .45, .4, .85, .95, .5), (.45, 0, .45, .55, .5, .55)]
        elif short == "water":
            boxes_ = [(0, 0, 0, 1, 1 if name(c.get((x, y + 1, z), "")) == n else .88, 1)]
        whole = boxes_ == [(0, 0, 0, 1, 1, 1)]
        k = shade(col, (6 if (x + y + z) % 2 else -2)) if whole else col
        see = "glass" in n or short == "water"
        for bx in boxes_:
            for (dx, dy, dz), f in FACES:
                if whole or see:
                    o = c.get((x + dx, y + dy, z + dz))
                    if o is not None and (name(o) == n if see else not part(name(o))) or see and o is not None and not part(name(o)):
                        continue
                q = [(x + bx[0] + p[0] * (bx[3] - bx[0]), y + bx[1] + p[1] * (bx[4] - bx[1]), z + bx[2] + p[2] * (bx[5] - bx[2])) for p in f]
                if see:
                    clear.append((q, hexc("8ad4f2") if "glass" in n else col, .3 if "glass" in n else .55))
                else:
                    v.quad(q, k, lit=short not in ("ochre_froglight", "sea_lantern"))
    return clear


def finish(v, clear):
    for q, k, a in sorted(clear, key=lambda r: -float(np.mean(np.array(r[0]) @ v.fwd))):
        v.quad(q, k, a)


def label(img, text):
    dr = ImageDraw.Draw(img)
    dr.text((6, 4), text, fill=(20, 20, 40))
    return img


def ground(v, t):
    w, d = t["size"]
    v.quad([(-2, 0.99, -3), (w + 2, 0.99, -3), (w + 2, 0.99, d + 2), (-2, 0.99, d + 2)], hexc("7ab050"))


# ---------------------------------------------------------------- the pictures
def outside(level, turn, tilt=14, scale=16):
    t = H.THINGS[level - 1]
    v = View(turn, tilt, scale, (-1, 0, -2, 18, t["high"] + 1, 16))
    ground(v, t)
    clear = draw_house(v, t, fine=False)
    if turn < 90 or turn > 270:
        for i, (x, z, pose) in enumerate(((8.5, -.8, "walk"), (10.6, -1.4, "look"), (3.4, -1.2, "happy"))):
            draw_person(v, (6, 15, 3)[i], (x, 1, z), (0, -40, 150)[i], pose)
    finish(v, clear)
    return label(v.picture(), f"{t['name']}   17 x 15, {t['high']} high   ${t['price'] or H.LEVELS['hotel%d' % (level - 1)]['up'] if level > 1 else t['price']}, ticket ${t['ticket']}")


def guests_in(v, t, n, who):
    """Sleeping guests in some of the beds of storey n: who = {place in the list of that storey's beds: look}"""
    hot, s = t["HOTEL"], t["HOTEL"]["slabs"][n]
    beds = [b for b in hot["beds"] if b["at"][1] == s + 1]
    for i, look in who.items():
        x, y, z = beds[i]["at"]
        size = people.KID_SIZE if people.LOOKS[look].get("kid") else 1
        draw_person(v, look, (x + .5, y + M.MATTRESS / 16 + 2 / 16 * size, z + M.SLEEP['end'] - M.SLEEP['head'] * size), 180, "sleep")
    return beds


def in_bed(beds, full=(), messy=()):
    out = {}
    for i, state in [(i, "full") for i in full] + [(i, "messy") for i in messy]:
        (x, y, z), c = beds[i]["at"], beds[i]["colour"]
        out[(x, y, z)] = {"id": M.bed_id("foot", c, state), "dir": "-z"}
        out[(x, y, z + 1)] = {"id": M.bed_id("head", c, state), "dir": "-z"}
    return out


def floor(level, n, turn=20, tilt=52, scale=46, who=None, messy=()):
    t = H.THINGS[level - 1]
    s = t["HOTEL"]["slabs"][n]
    beds = [b for b in t["HOTEL"]["beds"] if b["at"][1] == s + 1]
    who = who or {}
    v = View(turn, tilt, scale, (0, s, 0, 17, s + 3, 15), bg=(236, 240, 242))
    # (walls cut off low, so the rooms can be seen)
    clear = draw_house(v, t, keep=lambda x, y, z: s <= y <= s + 1 or (y == s + 2 and (x, 7) != (x, z) and z not in (2, 7, 10, 14) and x not in (0, 16, 3, 13) or y == s + 2 and z in (8, 9)), swap=in_bed(beds, who, messy))
    guests_in(v, t, n, who)
    if t["HOTEL"]["suite"]["y"] == s + 1:
        px, py, pz = t["HOTEL"]["suite"]["serve"]
        draw_bones(v, M.duck_bones(), (px, py, pz), 90, rm._pose_at([M.duck_anims()["quack"]], .1))
        for e in t["HOTEL"]["extras"]:
            x, y, z = e["at"]
            if e["k"] == "bed":
                draw_boxes(v, [M.B((-8, 3, -24), (16, 6, 32), hexc("a12722")), M.B((-8, 3, 0), (16, 6.2, 8), hexc("eceff0"))], (x + .5, y, z + .5), 180)
            else:
                draw_boxes(v, [M.B((-8, 0, 6), (16, 20, 2), hexc("e8b4ae"))], (x + .5, y, z + .5), 180)
    draw_person(v, 16, (6.0, s + 1, 8.6), -90, "walk", .2)
    finish(v, clear)
    return label(v.picture(), f"{t['name']}: floor {n} (the walls are cut off)")


def lobby(level=1, turn=16, tilt=40, scale=46):
    t = H.THINGS[level - 1]
    v = View(turn, tilt, scale, (0, 0, 0, 17, 4, 15), bg=(236, 240, 242))
    clear = draw_house(v, t, keep=lambda x, y, z: y < 5 and not (z < 3 and y > 1) and not (x in (0, 16) and y > 1) and not (y == 4))
    draw_person(v, people.STAFF_LOOK, (8.5, 1, 10.6), 180, "happy")
    for i, (x, z, yaw, pose) in enumerate(((8.5, 8.3, 0, "point"), (8.5, 7.2, 0, "look"), (6.5, 8.3, 0, "point"), (12.8, 4.2, 160, "walk"))):
        draw_person(v, (15, 4, 11, 13)[i], (x, 1, z), yaw, pose, .2)
    for i, y in enumerate((1.6, 3.6)):
        draw_person(v, (3, 17)[i], (2.0, y, 12.2), 180, "happy")
    x, y, z = t["HOTEL"]["duck"]
    draw_bones(v, M.duck_bones(), (x, y, z), 180, None, ("tray",))
    finish(v, clear)
    return label(v.picture(), f"{t['name']}: the lobby")


def rooftop(turn=112, tilt=40, scale=40):
    t = H.THINGS[2]
    d = t["HOTEL"]["pool"]["deck"]
    v = View(turn, tilt, scale, (0, d - 3, 0, 17, d + 8, 15))
    clear = draw_house(v, t, keep=lambda x, y, z: y >= d - 3)
    for i, (x, z) in enumerate(t["HOTEL"]["pool"]["spots"][:4]):
        draw_person(v, (3, 16, 6, 17)[i], (x, t["HOTEL"]["pool"]["swim"], z), (40, -100, 160, 20)[i], "swim", .3 * i)
    draw_person(v, 15, (3.4, d, 7.6), -90, "happy")
    finish(v, clear)
    return label(v.picture(), "Royal Splash Resort: the rooftop pool")


def models():
    pics = []

    def one(name, draw, box, turn=28, tilt=24, scale=120):
        v = View(turn, tilt, scale, box, bg=(226, 234, 238))
        clear = draw(v)
        finish(v, clear or [])
        pics.append(label(v.picture(), name))

    def bed(colour, state, look=None):
        def draw(v):
            draw_boxes(v, M.bed_foot(colour, state), (.5, 0, .5), 180)
            draw_boxes(v, M.bed_head(colour, state), (.5, 0, 1.5), 180)
            if look is not None:
                size = people.KID_SIZE if people.LOOKS[look].get("kid") else 1
                draw_person(v, look, (.5, M.MATTRESS / 16 + 2 / 16 * size, M.SLEEP['end'] - M.SLEEP['head'] * size), 180, "sleep")
        return draw
    room = (-.1, 0, -.1, 1.1, 1.1, 2.1)
    one("a tidy bed", bed("blue", "tidy"), room)
    one("asleep (a grown-up)", bed("pink", "full", 15), room)
    one("asleep (a kid)", bed("blue", "full", 4), room)
    one("a messy bed: tidy it", bed("pink", "messy"), room)
    single = (0, 0, 0, 1, 1.2, 1)
    for name, b in (("Reception Bell", M.desk_boxes(True)), ("Reception", M.desk_boxes()), ("Room Keys", M.keys_boxes()), ("Duck Telephone", M.phone_boxes()), ("Bedside Lamp", M.lamp_boxes()),
                    ("Pile of Pillows", M.pillows_boxes()), ("Suitcases", M.luggage_boxes())):
        one(name, lambda v, b=b: draw_boxes(v, b, (.5, 0, .5), 180), single)
    for name, pose, t, hide in (("Quackers", "idle", 1.0, ("tray",)), ("...with room service", "roll", .12, ()), ("...Quack!", "quack", .1, ())):
        one(name, lambda v, p=pose, t=t, h=hide: draw_bones(v, M.duck_bones(), (.5, 0, .5), 180, rm._pose_at([M.duck_anims()[p]], t), h), (-.1, 0, -.1, 1.1, 1.2, 1.1), scale=150)
    icons = [M.pillow_icon(), M.pancakes_icon(), M.cocoa_icon(), M.cookie_icon()] + [t["_icon"] for t in H.THINGS]
    strip = Image.new("RGB", (len(icons) * 104, 118), (226, 234, 238))
    for i, ic in enumerate(icons):
        big = ic.resize((96, 96), Image.NEAREST)
        strip.paste(big, (i * 104 + 4, 18), big)
        label_ = ("pillow", "pancakes", "cocoa", "duck cookie", *[t["key"] for t in H.THINGS])[i]
        ImageDraw.Draw(strip).text((i * 104 + 6, 4), label_, fill=(20, 20, 40))
    return pics + [strip]


def sheet(pics, width):
    rows, row = [], []
    for p in pics:
        if row and sum(q.width + 6 for q in row) + p.width > width:
            rows.append(row)
            row = []
        row.append(p)
    rows.append(row)
    out = Image.new("RGB", (max(sum(p.width + 6 for p in r) for r in rows), sum(max(p.height for p in r) + 6 for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        x = 0
        for p in r:
            out.paste(p, (x, y + max(q.height for q in r) - p.height))
            x += p.width + 6
        y += max(p.height for p in r) + 6
    return out


PARTS = {
    "out": lambda: [outside(1, 24), outside(2, 24), outside(3, 24), outside(1, 205), outside(3, 205)],
    "in": lambda: [lobby(1), floor(1, 1, who={0: 15, 1: 4, 4: 16, 6: 3}, messy=(2,)), floor(1, 2, who={0: 13}), floor(3, 5), rooftop()],
    "models": models,
}
SHEETS = {"out": ("hotel_preview.png", 2600), "in": ("hotel_inside.png", 2100), "models": ("hotel_models.png", 1500)}


def main():
    args = sys.argv[1:]
    folder = None
    if "--out" in args:
        i = args.index("--out")
        folder = Path(args[i + 1])
        folder.mkdir(parents=True, exist_ok=True)
        del args[i:i + 2]
    for part in args or PARTS:
        pics = PARTS[part]()
        if folder:
            sheet(pics, SHEETS[part][1]).save(folder / f"{part}.png")
            for n, p in enumerate(pics):
                p.save(folder / f"{part}_{n}.png")
        else:
            sheet(pics, SHEETS[part][1]).save(DESIGN / SHEETS[part][0])
        print("drawn:", part, flush=True)


if __name__ == "__main__":
    main()
