"""Shapes, models and pictures for the module `more` (tools/park/things/more.py): the walk-in places, the food
stands and the decorations.

    Canvas      a plan drawn square by square (balls, discs, pictures), then turned into plan.py boxes
    walk_check  can guests really walk where a thing's nodes and links say?
    counters    the four food counters, the foam cannon, the bubble machine, the shiny gold block
    friends     mobs that only look nice: penguins, reef fish, a mermaid
    particles   party foam, soap bubbles, snow, sparkles, firework bursts
    treats      popcorn, cotton candy, a smoothie, a donut (items)

Block models are little boxes in pixels (x and z -8..8, y 0..16, the front toward -z): see tools/park/blocks.py.
"""
import math

from PIL import Image

from . import blocks
from .common import grid, hexc, outline, shade
from .plan import AIR, WATER

POPCORN_CART, COTTON_CART = "park:popcorn_cart", "park:cotton_candy_cart"
SMOOTHIE_BAR, DONUT_BAR = "park:smoothie_counter", "park:donut_counter"
CANNON_ID, MACHINE_ID, GOLD_ID = "park:foam_cannon", "park:bubble_machine", "park:shiny_gold"
POPCORN, COTTON, SMOOTHIE, DONUT = "park:popcorn", "park:cotton_candy", "park:smoothie", "park:donut"
PENGUIN, FISH, MERMAID = "park:penguin", "park:reef_fish", "park:mermaid"
P_FOAM, P_FALL, P_SOAP, P_SNOW, P_SPARK, P_BURST, P_TRAIL, P_CONFETTI, P_GLOW = (
    "park:more_foam", "park:more_foam_fall", "park:more_soap", "park:more_snow", "park:more_sparkle", "park:more_burst",
    "park:more_trail", "park:more_confetti", "park:more_glow")


# ================================================================ drawing a plan square by square
def _name(b):
    return b if isinstance(b, str) else b["id"]


ATTACHED = ("ladder", "_sign", "lantern", "carpet", "ride_sign", "sprinkler", "poppy", "dandelion", "cornflower", "allium",
            "azure_bluet", "oxeye_daisy", "tulip", "fence")


def _phase(b):
    n = _name(b)
    if n == "minecraft:sea_lantern":
        return 0
    return 1 if n == WATER else 2 if any(a in n for a in ATTACHED) else 0


class Canvas:
    """{square: block}. Later squares win. boxes() gives the plan: walls first, then water, then what hangs on them."""

    def __init__(self, w, d):
        self.w, self.d, self.c = w, d, {}

    def put(self, b, x, y, z):
        if 0 <= x < self.w and 0 <= z < self.d:
            self.c[(x, y, z)] = b

    def box(self, b, x0, y0, z0, x1, y1, z1):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    self.put(b, x, y, z)

    def cut(self, x0, y0, z0, x1, y1, z1):
        """Take squares away (y 1 and up is air already)."""
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    self.c.pop((x, y, z), None)

    def disc(self, b, cx, y, cz, r, inner=-1.0, y1=None):
        """A round slab (or a ring, with inner) of squares whose middle is within r of (cx, cz)."""
        for yy in range(y, (y if y1 is None else y1) + 1):
            for x in range(self.w):
                for z in range(self.d):
                    if inner < math.hypot(x - cx, z - cz) <= r:
                        self.put(b, x, yy, z)

    def ball(self, b, cx, cy, cz, rx, ry=None, rz=None, low=1):
        ry, rz = ry or rx, rz or rx
        for x in range(self.w):
            for y in range(max(low, int(cy - ry) - 1), int(cy + ry) + 2):
                for z in range(self.d):
                    if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2 <= 1:
                        self.put(b(x, y, z) if callable(b) else b, x, y, z)

    def picture(self, rows, pal, x0, y_top, z):
        """Pixel art standing up, seen from the front: rows from the top down."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in pal:
                    self.put(pal[ch], x0 + i, y_top - j, z)

    def boxes(self):
        kinds = {}
        for k, b in self.c.items():
            kinds.setdefault(repr(sorted(b.items())) if isinstance(b, dict) else b, (b, set()))[1].add(k)
        out = []
        for b, cells in kinds.values():
            left = set(cells)
            for c in sorted(cells, key=lambda k: (k[1], k[2], k[0])):
                if c not in left:
                    continue
                x0, y0, z0 = c
                x1 = x0
                while (x1 + 1, y0, z0) in left:
                    x1 += 1
                z1 = z0
                while all((x, y0, z1 + 1) in left for x in range(x0, x1 + 1)):
                    z1 += 1
                y1 = y0
                while all((x, y1 + 1, z) in left for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)):
                    y1 += 1
                left -= {(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)}
                out.append((b, x0, y0, z0, x1, y1, z1))
        out.sort(key=lambda q: (_phase(q[0]), q[2]))
        return out


def speck(x, y, z, salt=0):
    """A steady 'random' number 0..1 for a square."""
    n = (x * 374761393 + y * 668265263 + z * 2147483647 + salt * 144665) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535


# ---------------------------------------------------------------- checks made on every build
def cells_of(t):
    out = {}
    for b, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    out[(x, y, z)] = _name(b)
    return out


OPEN = ("carpet", "ride_sign", "_sign", "sprinkler", "poppy", "dandelion", "cornflower", "allium", "azure_bluet",
        "oxeye_daisy", "tulip", "ladder")
HOLED = OPEN + ("stairs", "slab", "fence", "lantern", "pane", "leaves", "wall")


def _specs(t):
    out = {}
    for b, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    out[(x, y, z)] = b
    return out


def _solid(c, x, y, z):
    """The block that fills this point, if it is a solid one (a stair fills its lower half and its high side)."""
    b = c.get((math.floor(x), math.floor(y), math.floor(z)))
    if b is None:
        return "ground" if y < 1 and math.floor(y) <= 0 else None
    n = _name(b)
    if n in (AIR, WATER) or n != "minecraft:sea_lantern" and any(o in n for o in OPEN):
        return None
    if isinstance(b, dict) and b["k"] == "slab":
        return n if (y % 1 >= 0.5) == b["top"] else None
    if isinstance(b, dict) and b["k"] == "stairs" and not b["top"] and y % 1 >= 0.5:
        u = (x if b["dir"][1] == "x" else z) % 1
        return n if (u >= 0.5) == (b["dir"][0] == "+") else None
    return n


def walk_check(t):
    """Every link between a thing's nodes (and the way in) must be free for a guest: nothing solid at the feet, the
    middle or the head all along it, and something to stand on. -> a list of what is wrong"""
    c, bad = _specs(t), []
    n = t["nodes"]
    ex, ez = t["enter"]
    legs = [((ex + 0.5, 1, ez + 0.5), n[0], None)] + [(n[ln[0]], n[ln[1]], ln[2] if len(ln) > 2 else None) for ln in t["links"]]
    for a, b, pose in legs:
        flat = abs(a[1] - b[1]) < 0.01
        steps = max(1, int(math.dist(a, b) / 0.08))
        for i in range(steps + 1):
            x, y, z = (a[k] + (b[k] - a[k]) * i / steps for k in range(3))
            wide = [(dx, dz) for dx in (-0.28, 0.28) for dz in (-0.28, 0.28)]
            for up, around in ((0.03 if flat else 0.12, wide if flat else [(0, 0)]), (0.9, wide), (1.75, wide)):
                for dx, dz in around:
                    q = _solid(c, x + dx, y + up, z + dz)
                    if q and (flat or math.floor(y + up) > 0):          # (stepping off a pool's edge brushes it)
                        bad.append(f"{t['key']}: {q} in the way at {math.floor(x + dx)},{math.floor(y + up)},{math.floor(z + dz)} going {a} -> {b}")
            if flat and not _solid(c, x, y - 0.05, z) and pose != "swim":
                bad.append(f"{t['key']}: nothing to stand on at {x:.1f},{y:.1f},{z:.1f} going {a} -> {b}")
    return sorted(set(bad))


def water_check(t):
    c, bad = cells_of(t), []
    for (x, y, z), b in c.items():
        if b != WATER:
            continue
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0)):
            q = c.get((x + dx, y + dy, z + dz))
            inside = 0 <= x + dx < t["size"][0] and 0 <= z + dz < t["size"][1]
            if q == WATER or (q is None and y + dy <= 0 and inside):
                continue
            if q in (None, AIR) or (q != "minecraft:sea_lantern" and any(h in q for h in HOLED)):
                bad.append(f"{t['key']}: water at {x},{y},{z} can run out to {x + dx},{y + dy},{z + dz} ({q})")
    return bad


# ================================================================ block models
def _flat(c):
    c = hexc(c) if isinstance(c, str) else c
    return lambda face, x, y, w, h: c


def _edge(c, k=-26):
    c = hexc(c) if isinstance(c, str) else c
    return lambda face, x, y, w, h: shade(c, k) if x in (0, w - 1) or y in (0, h - 1) else c


def _stripes(a, b, wide=2):
    a, b = hexc(a), hexc(b)

    def paint(face, x, y, w, h):
        if face in ("top", "bottom"):
            return b
        return a if (x // wide) % 2 == 0 else b
    return paint


def _pop(face, x, y, w, h):
    return [hexc("fff6d8"), hexc("ffe9a0"), hexc("ffffff"), hexc("f4d070")][(x * 5 + y * 3 + (x * y) % 3) % 4]


def _wheel(face, x, y, w, h):
    r = math.hypot(x + 0.5 - w / 2, y + 0.5 - h / 2)
    if face in ("front", "back", "top", "bottom"):
        return hexc("6a4020")
    if r > w / 2 + 0.2:
        return (0, 0, 0, 0)
    return hexc("ffd23f") if r > w / 2 - 1.2 or x == w // 2 or y == h // 2 or r < 1.2 else (0, 0, 0, 0)


def popcorn_boxes():
    gold, red = "ffd23f", "e8463c"
    out = [{"origin": (-7, 3, -6), "size": (14, 6, 12), "paint": _stripes(red, "fbfbf4")},
           {"origin": (-8, 9, -7), "size": (16, 1, 14), "paint": _flat(gold)},
           {"origin": (-6, 10, -5), "size": (12, 5, 10), "paint": _pop},
           {"origin": (-4, 15, -3), "size": (8, 2, 6), "paint": _pop},
           {"origin": (-8, 21, -7), "size": (16, 1, 14), "paint": _flat(red)},
           {"origin": (-6, 22, -5), "size": (12, 1, 10), "paint": _flat(gold)}]
    out += [{"origin": (x, 10, z), "size": (1, 11, 1), "paint": _flat(gold)} for x in (-7.5, 6.5) for z in (-6.5, 5.5)]
    out += [{"origin": (x, 0, z), "size": (1, 6, 6), "paint": _wheel} for x in (-8, 7) for z in (-6, 0)]
    return out


def cotton_boxes():
    out = [{"origin": (-7, 3, -6), "size": (14, 6, 12), "paint": _stripes("f7a8c8", "a8dcf8")},
           {"origin": (-8, 9, -7), "size": (16, 1, 14), "paint": _flat("fbfbf4")},
           {"origin": (-5, 10, -5), "size": (10, 2, 10), "paint": _edge("b8c0c8")},           # the spinning bowl
           {"origin": (-4, 12, -4), "size": (8, 1, 8), "paint": _puff("f7a8c8")}]
    for x, z, c in ((-6.5, 3, "f7a8c8"), (5.5, 3, "a8dcf8"), (-0.5, 4.5, "d8b0f0")):
        out += [{"origin": (x, 10, z), "size": (1, 6, 1), "paint": _flat("fbfbf4")},
                {"origin": (x - 1.5, 15, z - 1.5), "size": (4, 5, 4), "paint": _puff(c)}]
    out += [{"origin": (x, 0, z), "size": (1, 6, 6), "paint": _wheel} for x in (-8, 7) for z in (-6, 0)]
    return out


def _puff(c):
    c = hexc(c)
    return lambda face, x, y, w, h: shade(c, [0, 14, -12, 6][(x * 3 + y * 5 + (x * y) % 5) % 4])


def _fruit_front(face, x, y, w, h):
    if face != "front":
        return hexc("e8c878") if y % 4 else hexc("c9a050")
    if y in (0, h - 1):
        return hexc("8a5a2c")
    return [hexc("ff8a2a"), hexc("ffd23f"), hexc("7ccf3a"), hexc("ff6fa5")][(x // 4) % 4] if 2 < y < h - 2 else hexc("fbfbf4")


def smoothie_boxes():
    out = [{"origin": (-8, 0, -6), "size": (16, 11, 12), "paint": _fruit_front},
           {"origin": (-8, 11, -7), "size": (16, 1, 14), "paint": _edge("d8a860")}]
    for x, c in ((-6, "ff6fa5"), (-1.5, "ff9a2a"), (3, "7ccf3a")):                        # three cups with straws
        out += [{"origin": (x, 12, -4), "size": (3, 5, 3), "paint": _cup(c)},
                {"origin": (x + 1.6, 17, -3), "size": (0.6, 3, 0.6), "paint": _flat("e8463c")}]
    out += [{"origin": (-6, 12, 2), "size": (4, 2, 4), "paint": _flat("3a3a44")},         # the mixer
            {"origin": (-5.5, 14, 2.5), "size": (3, 6, 3), "paint": _cup("c070e0")},
            {"origin": (2, 12, 2), "size": (3, 3, 3), "paint": _flat("ff9a2a")},           # an orange, a pineapple top
            {"origin": (5.2, 12, 2), "size": (2.5, 3.5, 2.5), "paint": _edge("f0c030", -40)},
            {"origin": (5.7, 15.5, 2.5), "size": (1.5, 2, 1.5), "paint": _flat("3fae4a")}]
    return out


def _cup(c):
    c = hexc(c)
    return lambda face, x, y, w, h: hexc("ffffff") if y == 0 and face not in ("top", "bottom") else c


def _donut_side(c):
    dough, ic = hexc("d89a50"), hexc(c)
    dots = [hexc("ffffff"), hexc("ffd23f"), hexc("6fc8ff"), hexc("7ccf3a")]

    def paint(face, x, y, w, h):
        if face == "top":
            return hexc("7a4a20") if x == w // 2 and y == h // 2 else dots[(x + y) % 4] if (x * 3 + y * 5) % 7 == 0 else ic
        return ic if y == 0 and face != "bottom" else dough
    return paint


def donut_boxes():
    out = [{"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _stripes("f58fc0", "fff3e0", 4)},
           {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _flat("8a5230")},
           {"origin": (-7.5, 16, -5), "size": (15, 0.5, 9), "paint": _flat("d8f0f8")}]
    out += [{"origin": (x, 11, z), "size": (0.5, 5, 0.5), "paint": _flat("b8c0c8")} for x in (-7.5, 7) for z in (-5, 3.5)]
    cols = ("ff6fb5", "7a4a24", "ffffff", "8fd8ff", "ffd23f", "ff6fb5")
    for i, c in enumerate(cols):
        out.append({"origin": (-7 + 5 * (i % 3), 11, -4.5 + 4.5 * (i // 3)), "size": (4, 2, 4), "paint": _donut_side(c)})
    out += [{"origin": (-6 + 5 * i, 16.5, -3), "size": (4, 2, 4), "paint": _donut_side(cols[i + 2])} for i in range(3)]
    return out


def cannon_boxes():
    """The foam cannon: a fat blue barrel on a yellow stand, a ring of foam at its mouth (it points to the front)."""
    tilt = {"rotation": [28, 0, 0], "pivot": [0, 8, 2]}
    return [{"origin": (-6, 0, -4), "size": (12, 3, 11), "paint": _edge("ffd23f")},
            {"origin": (-7, 3, -1), "size": (2, 7, 5), "paint": _flat("ffb020")},
            {"origin": (5, 3, -1), "size": (2, 7, 5), "paint": _flat("ffb020")},
            {"origin": (-5, 4, -4), "size": (10, 10, 12), "paint": _stripes("2f9fe0", "6fc8ff", 3), **tilt},
            {"origin": (-6, 3, -7), "size": (12, 12, 3), "paint": _edge("ff6fb5"), **tilt},
            {"origin": (-4, 5, -8), "size": (8, 8, 1), "paint": _puff("ffffff"), **tilt}]


def machine_boxes():
    """The bubble machine: a round purple pot with rings on top."""
    return [{"origin": (-6, 0, -6), "size": (12, 3, 12), "paint": _edge("ffd23f")},
            {"origin": (-7, 3, -7), "size": (14, 8, 14), "paint": _dots("9a6ae0", "ffffff")},
            {"origin": (-5, 11, -5), "size": (10, 2, 10), "paint": _edge("6fc8ff")},
            {"origin": (-1, 13, -1), "size": (2, 4, 2), "paint": _flat("fbfbf4")},
            {"origin": (-4, 17, -0.5), "size": (8, 1.5, 1), "paint": _flat("ff6fb5")},
            {"origin": (-4, 23.5, -0.5), "size": (8, 1.5, 1), "paint": _flat("ff6fb5")},
            {"origin": (-5, 18, -0.5), "size": (1.5, 6, 1), "paint": _flat("ff6fb5")},
            {"origin": (3.5, 18, -0.5), "size": (1.5, 6, 1), "paint": _flat("ff6fb5")}]


def _dots(a, b):
    a, b = hexc(a), hexc(b)
    return lambda face, x, y, w, h: b if (x % 5 in (1, 2)) and (y % 4 in (1, 2)) and face not in ("top", "bottom") else a


def _gold(face, x, y, w, h):
    base = hexc("ffd23f")
    if x == 0 or y == 0:
        return hexc("fff2a8")
    if x == w - 1 or y == h - 1:
        return hexc("d89a18")
    return hexc("fff6c8") if (x + y) % 11 == 0 else shade(base, 8 - (y // 4) * 6)


# ================================================================ the friends (mobs that only look nice)
def _box(bone, origin, size, paint, **more):
    return dict(bone=bone, origin=origin, size=size, paint=paint, **more)


def penguin_model(look=0):
    black, white, orange = "26303e", "fbfbf4", "ff9a2a"

    def body(face, x, y, w, h):
        return hexc(white) if face == "front" and 1 <= x < w - 1 and y > 0 else hexc(black)

    def head(face, x, y, w, h):
        if face == "front" and y >= 2 and 1 <= x < w - 1:
            return hexc("101018") if y == 3 and x in (1, w - 2) else hexc(white)
        return hexc(black)
    bones = {"root": (None, (0, 0, 0)), "body": ("root", (0, 1, 0)), "head": ("body", (0, 11, 0)),
             "wing_r": ("body", (-4, 10, 0)), "wing_l": ("body", (4, 10, 0))}
    scarf = ["e8463c", "3fa8e8", "7ccf3a"][look % 3]
    return bones, [
        _box("body", (-4, 1, -3), (8, 10, 7), body), _box("body", (-4.5, 10, -3.5), (9, 1.5, 8), _flat(scarf)),
        _box("body", (-1.5, 1, 4), (3, 2, 2), _flat(black)),
        _box("head", (-3, 11, -3), (6, 6, 6), head), _box("head", (-1, 12.5, -5), (2, 1.5, 2), _flat(orange)),
        _box("wing_r", (-5, 3, -1.5), (1, 7, 4), _flat(black)), _box("wing_l", (4, 3, -1.5), (1, 7, 4), _flat(black)),
        _box("root", (-3.5, 0, -4), (3, 1, 4), _flat(orange)), _box("root", (0.5, 0, -4), (3, 1, 4), _flat(orange))]


PENGUIN_ANIM = {"loop": True, "bones": {
    "body": {"rotation": [0, 0, "math.sin(q.life_time * 420) * 6"]},
    "head": {"rotation": ["math.sin(q.life_time * 90) * 5", "math.sin(q.life_time * 50) * 22", 0]},
    "wing_r": {"rotation": [0, 0, "18 + math.sin(q.life_time * 420) * 16"]},
    "wing_l": {"rotation": [0, 0, "-18 - math.sin(q.life_time * 420) * 16"]}}}

FISH_LOOKS = [("ff8a2a", "ffffff", "3a2a20"), ("ffd23f", "3f7fe0", "2a3a6a"), ("ff6fb5", "ffe36e", "8a3a70"),
              ("4fc8d8", "f6f6ff", "1f5f8a")]


def fish_model(look=0):
    a, b, dark = FISH_LOOKS[look % len(FISH_LOOKS)]

    def side(face, x, y, w, h):
        if face in ("top", "bottom", "front", "back"):
            return hexc(a)
        u = x if face == "side_b" else w - 1 - x                # 0 = at the nose, both sides
        if u == 1 and y == 2:
            return hexc("101018")
        return hexc(b) if u in (3, 4, 8, 9) else hexc(a)
    bones = {"root": (None, (0, 6, 0)), "tail": ("root", (0, 6, 6))}
    return bones, [
        _box("root", (-1.5, 2, -6), (3, 8, 12), side), _box("root", (-1, 3.5, -8), (2, 5, 2), _flat(a)),
        _box("root", (-0.5, 10, -3), (1, 3, 7), _flat(dark)), _box("root", (-0.5, 0, -1), (1, 2, 5), _flat(dark)),
        _box("root", (-3.5, 4, -2), (2, 1, 3), _flat(b)), _box("root", (1.5, 4, -2), (2, 1, 3), _flat(b)),
        _box("tail", (-0.5, 4.5, 6), (1, 3, 2), _flat(a)), _box("tail", (-0.5, 1.5, 8), (1, 9, 4), _flat(b))]


FISH_ANIM = {"loop": True, "bones": {
    "root": {"rotation": [0, "math.sin(q.life_time * 300) * 7", 0], "position": [0, "math.sin(q.life_time * 70) * 2", 0]},
    "tail": {"rotation": [0, "math.sin(q.life_time * 300 + 70) * 24", 0]}}}


def mermaid_model(look=0):
    skin, hair, scale, top = "f0c4a0", "e8463c", "23c2a4", "9a6ae0"

    def face_(face, x, y, w, h):
        if face == "front":
            if y == 4 and x in (1, 6):
                return hexc("2a6a4a")
            if y == 4 and x in (2, 5):
                return hexc("ffffff")
            if y == 6 and 3 <= x <= 4:
                return hexc("d8506a")
            if y == 5 and x in (1, 6):
                return hexc("f4a8a0")
            return hexc(hair) if y < 2 else hexc(skin)
        return hexc(hair)

    def scales(face, x, y, w, h):
        return shade(hexc(scale), 22 if (x + (y // 2) * 2) % 4 == 0 else -14 if y % 2 else 0)
    bones = {"root": (None, (0, 0, 0)), "body": ("root", (0, 5, 0)), "head": ("body", (0, 15, 0)),
             "arm_r": ("body", (-5, 14, 0)), "arm_l": ("body", (5, 14, 0)), "tail": ("root", (0, 3, -2)),
             "fin": ("tail", (0, 2, -14))}
    return bones, [
        _box("body", (-3.5, 5, -2), (7, 10, 4), lambda f, x, y, w, h: hexc(top) if y > 1 else hexc(skin)),
        _box("head", (-4, 15, -4), (8, 8, 8), face_), _box("head", (-4.5, 9, 2.2), (9, 13, 2.2), _puff(hair)),
        _box("head", (-4.6, 13, -2), (1.2, 9, 5), _puff(hair)), _box("head", (3.4, 13, -2), (1.2, 9, 5), _puff(hair)),
        _box("head", (-3, 23, -3), (6, 1.5, 6), _flat("ffd23f")), _box("head", (-1, 24.5, -3), (2, 1.5, 1), _flat("ff6fb5")),
        _box("arm_r", (-5.5, 6, -1.5), (2, 9, 3), _flat(skin)), _box("arm_l", (3.5, 6, -1.5), (2, 9, 3), _flat(skin)),
        _box("root", (-4, 0, -3), (8, 5, 6), scales), _box("tail", (-3, 0.5, -10), (6, 4, 8), scales),
        _box("tail", (-2, 1, -15), (4, 3, 5), scales),
        _box("fin", (-7, 1.5, -20), (6, 1.5, 6), _edge("7af0d8")), _box("fin", (1, 1.5, -20), (6, 1.5, 6), _edge("7af0d8"))]


MERMAID_ANIM = {"loop": True, "bones": {
    "body": {"rotation": ["math.sin(q.life_time * 60) * 2", 0, 0]},
    "head": {"rotation": [0, "math.sin(q.life_time * 40) * 25", 0]},
    "arm_r": {"rotation": [-20, 0, 8]},
    "arm_l": {"rotation": [0, 0, "-140 + math.sin(q.life_time * 260) * 18"]},
    "tail": {"rotation": ["6 + math.sin(q.life_time * 80) * 8", 0, 0]},
    "fin": {"rotation": ["math.sin(q.life_time * 80 + 60) * 22", 0, 0]}}}
FRIENDS = {  # short: (name, model, how many looks, animation, size of its box)
    "penguin": ("Penguin", penguin_model, 3, PENGUIN_ANIM), "reef_fish": ("Reef Fish", fish_model, 4, FISH_ANIM),
    "mermaid": ("Mermaid", mermaid_model, 1, MERMAID_ANIM)}


def build_friend(pack, short):
    name, model, looks, anim = FRIENDS[short]
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(looks):
        bones, boxes = model(i)
        img, width, height = blocks.texture(boxes, width=64)
        img.save(folder / f"{short}_{i}.png")
    out = []
    for bone, (parent, pivot) in bones.items():
        cubes = [{"origin": [float(v) for v in b["origin"]], "size": [float(v) for v in b["size"]], "uv": b["uv"]}
                 for b in boxes if b["bone"] == bone]
        out.append({"name": bone, "pivot": list(pivot), **({"parent": parent} if parent else {}), "cubes": cubes})
    ident = f"park:{short}"
    pack.json(pack.rp / f"models/entity/{short}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.park.{short}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]},
        "bones": out}]})
    pack.json(pack.rp / f"animations/{short}.animation.json", {"format_version": "1.8.0", "animations": {
        f"animation.park.{short}.move": anim}})
    pack.json(pack.rp / f"render_controllers/{short}.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        f"controller.render.park.{short}": {
            "arrays": {"textures": {"Array.skins": [f"Texture.look{i}" for i in range(looks)]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.skins[math.clamp(q.property('park:look'), 0, {looks - 1})]"]}}})
    pack.json(pack.rp / f"entity/{short}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ident, "materials": {"default": "entity_alphatest"},
        "textures": {f"look{i}": f"textures/park/entity/{short}_{i}" for i in range(looks)},
        "geometry": {"default": f"geometry.park.{short}"}, "render_controllers": [f"controller.render.park.{short}"],
        "animations": {"move": f"animation.park.{short}.move"}, "scripts": {"animate": ["move"]}}}})
    pack.json(pack.bp / f"entities/{short}.json", {"format_version": "1.21.40", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True,
                        "properties": {"park:look": {"type": "int", "range": [0, max(1, looks - 1)], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["park_friend"]},
            "minecraft:collision_box": {"width": 0.4, "height": 0.6},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True},
            "minecraft:persistent": {}}}})
    pack.lang(f"entity.{ident}.name", name)


# ================================================================ particles
def _tex(rows, pal, size=8):
    return grid(rows, pal, size)


def soap_texture():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y in range(16):
        for x in range(16):
            r = math.hypot(x - 7.5, y - 7.5)
            if r <= 7.6:
                px[x, y] = (255, 255, 255, 235) if r > 6.4 else (255, 255, 255, 60)
    for x, y in ((4, 4), (5, 4), (4, 5), (5, 3)):
        px[x, y] = (255, 255, 255, 255)
    return img


def star_texture():
    return _tex(["...w....", "...w....", "..www...", "wwwwwww.", "..www...", "...w....", "...w....", "........"], {"w": "ffffff"})


def _particle(identifier, components, texture):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": identifier, "basic_render_parameters": {
            "material": "particles_blend" if texture == "soap" else "particles_alpha", "texture": f"textures/park/particle/more_{texture}"}},
        "components": {"minecraft:emitter_lifetime_once": {"active_time": 0.1}, **components}}}


def _board(size, px=8):
    return {"size": [size, size], "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": px, "texture_height": px, "uv": [0, 0], "uv_size": [px, px]}}


PASTEL = ["0.80 + v.particle_random_2 * 0.20", "0.86 + v.particle_random_3 * 0.14", "0.94 + v.particle_random_4 * 0.06", 0.95]
BRIGHT = [f"0.55 + 0.45 * math.sin(v.particle_random_2 * 360 + {k})" for k in (0, 120, 240)] + [1.0]


def particles():
    """Everything here is only a picture: no fire, no harm."""
    fall = {"minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -0.6, 0], "linear_drag_coefficient": 0.8}}
    return [
        _particle(P_FOAM, {                                    # out of the cannon: v.dx, v.dz = the way it points
            "minecraft:emitter_rate_instant": {"num_particles": 14},
            "minecraft:emitter_shape_sphere": {"radius": 0.25, "direction": [
                "v.dx + math.random(-0.22, 0.22)", "0.8 + math.random(-0.15, 0.2)", "v.dz + math.random(-0.22, 0.22)"]},
            "minecraft:particle_initial_speed": "math.random(4.0, 7.0)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -6.0, 0], "linear_drag_coefficient": 0.6},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.2, 2.0)"},
            "minecraft:particle_appearance_billboard": _board("0.16 + v.particle_random_1 * 0.16"),
            "minecraft:particle_appearance_tinting": {"color": PASTEL}}, "puff"),
        _particle(P_FALL, {
            "minecraft:emitter_rate_instant": {"num_particles": 5},
            "minecraft:emitter_shape_box": {"half_dimensions": [3, 0.3, 3], "direction": [0, -1, 0]},
            "minecraft:particle_initial_speed": 0.6, **fall,
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(2.5, 4.0)"},
            "minecraft:particle_appearance_billboard": _board("0.14 + v.particle_random_1 * 0.14"),
            "minecraft:particle_appearance_tinting": {"color": PASTEL}}, "puff"),
        _particle(P_SOAP, {
            "minecraft:emitter_rate_instant": {"num_particles": 3},
            "minecraft:emitter_shape_box": {"half_dimensions": [0.4, 0.2, 0.4], "direction": ["math.random(-1, 1)", 1.2, "math.random(-1, 1)"]},
            "minecraft:particle_initial_speed": "math.random(0.7, 1.4)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.12, 0], "linear_drag_coefficient": 0.25},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(3.0, 5.0)"},
            "minecraft:particle_appearance_billboard": _board("0.12 + v.particle_random_1 * 0.22", 16),
            "minecraft:particle_appearance_tinting": {"color": [
                "0.75 + v.particle_random_2 * 0.25", "0.80 + v.particle_random_3 * 0.20", 1.0, 0.8]}}, "soap"),
        _particle(P_SNOW, {
            "minecraft:emitter_rate_instant": {"num_particles": 8},
            "minecraft:emitter_shape_box": {"half_dimensions": [8, 0.5, 6], "direction": ["math.random(-0.4, 0.4)", -1, "math.random(-0.4, 0.4)"]},
            "minecraft:particle_initial_speed": "math.random(1.0, 1.6)",
            "minecraft:particle_motion_dynamic": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(4.0, 6.0)"},
            "minecraft:particle_motion_collision": {"collision_radius": 0.05, "expire_on_contact": True},
            "minecraft:particle_appearance_billboard": _board("0.06 + v.particle_random_1 * 0.05"),
            "minecraft:particle_appearance_tinting": {"color": [1.0, 1.0, 1.0, 0.95]}}, "puff"),
        _particle(P_SPARK, {
            "minecraft:emitter_rate_instant": {"num_particles": 4},
            "minecraft:emitter_shape_box": {"half_dimensions": [2.5, 1.5, 2.5], "direction": [0, 1, 0]},
            "minecraft:particle_initial_speed": 0.25, "minecraft:particle_motion_dynamic": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.6)"},
            "minecraft:particle_appearance_billboard": _board("0.13 * math.sin(v.particle_age / v.particle_lifetime * 180)"),
            "minecraft:particle_appearance_tinting": {"color": ["0.7 + v.particle_random_2 * 0.3", 1.0, "0.8 + v.particle_random_3 * 0.2", 1.0]}}, "star"),
        _particle(P_BURST, {                                   # one firework: v.r, v.g, v.b = its colour
            "minecraft:emitter_rate_instant": {"num_particles": 70},
            "minecraft:emitter_shape_sphere": {"radius": 0.3, "direction": "outwards"},
            "minecraft:particle_initial_speed": "math.random(5.0, 7.5)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -1.8, 0], "linear_drag_coefficient": 1.5},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.2, 2.2)"},
            "minecraft:particle_appearance_billboard": _board("0.22 * (1 - v.particle_age / v.particle_lifetime * 0.7)"),
            "minecraft:particle_appearance_tinting": {"color": ["v.r", "v.g", "v.b", 1.0]}}, "star"),
        _particle(P_TRAIL, {
            "minecraft:emitter_rate_instant": {"num_particles": 3},
            "minecraft:emitter_shape_sphere": {"radius": 0.08, "direction": "outwards"},
            "minecraft:particle_initial_speed": 0.3,
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -1.0, 0]},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.3, 0.6)"},
            "minecraft:particle_appearance_billboard": _board("0.1"),
            "minecraft:particle_appearance_tinting": {"color": [1.0, 0.92, 0.6, 1.0]}}, "star"),
        _particle(P_GLOW, {                                    # one dot of the lighthouse's beam
            "minecraft:emitter_rate_instant": {"num_particles": 1},
            "minecraft:emitter_shape_point": {},
            "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": 0.35},
            "minecraft:particle_appearance_billboard": _board("0.28 * (1 - v.particle_age / v.particle_lifetime * 0.6)"),
            "minecraft:particle_appearance_tinting": {"color": [1.0, 0.96, 0.7, 0.8]}}, "puff"),
        _particle(P_CONFETTI, {
            "minecraft:emitter_rate_instant": {"num_particles": 40},
            "minecraft:emitter_shape_sphere": {"radius": 0.4, "direction": ["math.random(-1, 1)", 1.4, "math.random(-1, 1)"]},
            "minecraft:particle_initial_speed": "math.random(2.5, 5.0)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -2.4, 0], "linear_drag_coefficient": 0.9},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(2.5, 4.0)"},
            "minecraft:particle_appearance_billboard": _board("0.1"),
            "minecraft:particle_appearance_tinting": {"color": BRIGHT}}, "puff"),
    ]


# ================================================================ pictures
PAL = {"R": "e8463c", "O": "ff8a2a", "Y": "ffd23f", "G": "5fbf4a", "g": "2f8a3a", "B": "3fa8e8", "b": "8fd4f8", "N": "2f5fc0",
       "P": "9a6ae0", "M": "e060c0", "K": "f7a8c8", "W": "ffffff", "w": "e4e8ee", "S": "ecd9a0", "s": "c8b070", "T": "8a5a34",
       "t": "5a3820", "D": "3a3a46", "X": "1c1c26", "A": "9aa4ab", "C": "23c2b4", "c": "a8f0e4", "H": "f2cfae", "L": "c9a46a",
       "l": "e8d0a0"}
PICTURES = {
    "foam_party": ["................", "...........WKW..", ".........WWWWbW.", "........WbWWWW..", ".......WWWKWW...",
                   ".....PPWWW......", "....PPPP..W.....", "...BBBPP........", "..BBBBB...W..K..", "..BBBB..W.......",
                   "...YYY.....WWK..", "..YYYYY..WWWWWW.", ".WWWKWWWWWbWWWKW", "WWbWWWWKWWWWWbWW", "WWWWWbWWWWWKWWWW", "................"],
    "bubble_garden": ["................", ".....bbbb.......", "....bWW..b...KK.", "...bW.....b.K..K", "...b......b.K..K",
                      "...b......b..KK.", "....b....b......", ".YY..bbbb....CC.", "Y..Y........C..C", "Y..Y..PPPP..C..C",
                      ".YY..PPPPPP..CC.", ".....PWPPWP.....", ".R.Y.PPPPPP.M.Y.", ".g.g.YYYYYY.g.g.", "GGGGGGGGGGGGGGGG", "................"],
    "pirate_playground": ["......X.........", "......XXX.......", "......T.........", "...WWWWWWW......", "...RRRRRRR......",
                          "...WWWWWWW..T...", "...RRRRRRR.WWW..", "...WWWWWWW.RRR..", "......T....WWW..", "T.....T.....T..T",
                          "TT....T.....T.TT", ".TTTTTTTTTTTTTT.", ".TYTTYTTYTTYTT..", "..TTTTTTTTTTT...", "bBBbBBbBBbBBbBBb", "BBBBBBBBBBBBBBBB"],
    "ice_world": ["................", "......XXXX......", ".....XXXXXX.....", ".....XWXXWX.....", ".....XWOOWX.....",
                  "......WOOW......", "....RRRRRRRR....", "....XXWWWWXX....", "...XXWWWWWWXX...", "...XXWWWWWWXX...",
                  "...X.WWWWWW.X...", ".....WWWWWW.....", "....OOO..OOO....", "bbWbbbbbbbbbWbbb", "WbbbbWbbbWbbbbbW", "................"],
    "mermaid_grotto": ["................", "..CC........CC..", ".CCCC......CCCC.", ".CCCCC....CCCCC.", "..CCCCC..CCCCC..",
                       "....CCCCCCCC....", "......CCCC......", "......CcCc......", ".....cCcCcC.....", ".....CcCcCc.....",
                       "....PPPPPPPP....", "....KKPKKPKK....", ".....KKPPKK.....", "......KKKK......", "................", "................"],
    "sea_tunnel": ["................", "BBBBBBBBBBBBBBBB", "BBBOBBBBBBBBBBBB", "BOOWOOBwwwwBBBBB", "OBOWOObbbbbwBMMB",
                   "BOOWObb....bwMMM", "BBBBbb......bwBM", "BGBbb........bwB", "BGBb..........bB", "BGGb....HH....bB",
                   "BBGb....RR....bB", "BGGb....RR....bG", "BGBb....NN....bG", "SSSbYYYYYYYYYYbS", "SSSYYYYYYYYYYYYS", "................"],
    "rainbow_castle": ["..R....Y.....P..", "..R....Y.....P..", ".RRR..YYY...PPP.", ".RRR..YYY...PPP.", "RRRRRYYYYY.PPPPP",
                       ".WWW.GGGGG..WWW.", ".WBW.WWWWW..WBW.", ".WWW.WWBWW..WWW.", ".WWWWWWWWWWWWWW.", ".WWWRRRRRRRRWWW.",
                       ".WWROOOOOOOORWW.", ".WROYYYYYYYYORW.", ".WROYGGGGGGYORW.", ".WROYGTTTTGYORW.", ".WROYGTttTGYORW.", "................"],
    "popcorn": ["................", "......lW........", "....WllWlW......", "...lWWlWWlW.....", "...WlWWlWWlW....",
                "..RWWRRWWRRWW...", "..RWWRRWWRRWW...", "...RWWRWWRWW....", "...RWWRWWRWW....", "...RWWRWWRWW....",
                "...RWWRWWRWW....", "....RWWRWRW.....", "....RWWRWRW.....", "....RWWRWRW.....", "................", "................"],
    "cotton_candy": ["................", ".....KKKKK......", "....KKKKKKKK....", "...KKWKKKKKK....", "...KWKKKKbKKK...",
                     "...KKKKKKKKKK...", "...KKKKbKKKKK...", "....KKKKKKKK....", "....KbKKKKK.....", ".....KKKKK......",
                     "......WW........", "......WW........", "......LW........", "......WW........", "......W.........", "................"],
    "smoothie": ["................", ".........RR.....", "........RR......", "........R.......", "...WWWWWRWWW....",
                 "...WMMMMMMMW....", "...WMMMMMMMWO...", "...WOOOOOOOWOO..", "...WOOOOOOOWO...", "....WYYYYYW.....",
                 "....WYYYYYW.....", "....WYYYYYW.....", ".....WGGGW......", ".....WWWWW......", "................", "................"],
    "donuts": ["................", ".....KKKKKK.....", "...KKWKKYKKKK...", "..KKKKKKKKKBKK..", "..KBKKKKKKKKKK..",
               ".KKKKKLLLKKKKYK.", ".KKYKLt..tLKKKK.", ".KKKKL....LKWKK.", ".KKKKL....LKKKK.", ".KWKKKt..tKKKKK.",
               ".LKKKKKLLKKYKKL.", "..LKKYKKKKKKKL..", "..LLKKKKKBKKLL..", "...LLLKKKKLLL...", ".....LLLLLL.....", "................"],
    "sandcastle": ["................", ".....R..........", ".....RRR........", ".....T..........", ".S.S.S.S.S......",
                   ".SSS.SSSSS.S.S..", ".SSS.SSsSS.SSS..", ".SsS.SSSSS.SsS..", ".SSSSSSSSSSSSS..", ".SSSSSSSSSSSSS..",
                   ".SsSSSTTTSSSsS..", ".SSSSTTTTTSSSS..", ".SSSSTTTTTSSSS..", "ssssssssssssssss", "bbBbbbBBbbbBbbbb", "................"],
    "big_duck": ["................", "...YYYYY........", "..YYYYYYY.......", "..YYXYYYY.......", "OOYYYYYYY.......",
                 "OOOYYYYYY.....Y.", "...YYYYY.....YY.", "...YYYYYYYYYYYY.", "..YYYYYYYYYYYYY.", ".YYYYYlllllYYYY.",
                 ".YYYYYYllllYYY..", ".YYYYYYYYYYYYY..", "..YYYYYYYYYYY...", "bbbYYYYYYYYYbbbb", "BbbbbbBBbbbbbBBb", "................"],
    "dolphin_statue": ["................", ".......BB.......", "......BBB.......", "....BBBBBBBB....", "...BBBBBBBBBB...",
                       "..BXBBBBBBBBBB..", "bBBBBWWWWBBBBB..", "bbbWWWW.WWBBBBB.", "...WNN....WBBBB.", "....NN.....BBBB.",
                       "............BBB.", "..W...W....BBBBB", ".WbWWWbWW.BBB.BB", "WbbbbbbbbWBB...B", "QQQQQQQQQQQQQQQQ".replace("Q", "A"), "................"],
    "lighthouse": ["................", "......RRRR......", ".....RRRRRR.....", "YY....YWWY....YY", ".YYYYYYWWYYYYYY.",
                   "YY....YWWY....YY", ".....DDDDDD.....", "......RRRR......", "......RRRR......", "......WWWW......",
                   ".....WWWWWW.....", ".....RRRRRR.....", ".....RRRRRR.....", "....WWWTTWWW....", "..AAAAATTAAAAA..", "................"],
    "fireworks": ["....R...R.......", ".....R.R....Y...", "..RR.WWW.RR.Y...", ".....R.R..YYWYY.", "....R...R...Y...",
                  "............Y...", "..B..B..B.......", "...B.B.B....l...", "....BWB....l....", "..BBWWWBB..l....",
                  "....BWB...l.....", "...B.B.B..l.....", "......l...RR....", ".....l....WW....", "..NNNNNNNNRRNN..", "................"],
    "gold_statue": ["................", "...YYYYYYYYYY...", "...YlYYYYYYYY...", ".YYYlYYWYYYYYYY.", ".Y.YlYWWWYYYY.Y.",
                    ".Y.YlYYWYYYYY.Y.", ".Y.YlYYYYYYYY.Y.", "..YYYlYYYYYYYY..", "....YYYYYYYY....", "......YYYY......",
                    ".......YY.......", ".......YY.......", ".....YYYYYY.....", "...NNNNNNNNNN...", "...NNNWWWWNNN...", "................"],
}


def rainbow_icon():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y in range(1, 14):
        for x in range(16):
            r = math.hypot(x - 7.5, y - 12.5) if y <= 12 else abs(x - 7.5)
            k = int(8 - r)
            if 0 <= k < 5 and r <= 8.2:
                px[x, y] = hexc(PAL["ROYGP"[k] if k < 5 else "P"])
    for x, y in ((0, 12), (1, 12), (2, 12), (0, 13), (1, 13), (2, 13), (3, 13), (4, 13), (1, 11), (3, 12)):
        px[x, y] = px[15 - x, y] = hexc("ffffff")
    return outline(img)


def icon(key):
    return rainbow_icon() if key == "rainbow_arch" else outline(grid(PICTURES[key], PAL))


# (the treats: the popcorn box, the candy, the cup and the donut, drawn a little different from their stands' kits)
def treat_icon(key):
    if key == POPCORN:
        rows = ["................", "....W.lW..W.....", "...WWlWWlWWl....", "..lWWWlWWWlWW...", "..WWlWWWWlWWW...", "..RRRRRRRRRRR...",
                "..RYYRYYYRYYR...", "..RYYRYYYRYYR...", "...RYRYYYRYR....", "...RYRYYYRYR....", "...RYRYYYRYR....", "...RYRYYYRYR....",
                "....RRRRRRR.....", "................", "................", "................"]
    elif key == COTTON:
        rows = ["................", "......bbb.......", "....bbbbbbb.....", "...bbWbbbKKb....", "...bWbbbKKKK....", "...bbbbKKKKK....",
                "...bbbKKKKKK....", "....bKKKKKK.....", ".....KKKKK......", "......WWW.......", "......RW........", "......WW........",
                "......WR........", "......WW........", ".......W........", "................"]
    elif key == SMOOTHIE:
        rows = ["................", "..........GG....", ".........GG.....", ".........G......", "....WWWWWGWW....", "....WPPPPPPW....",
                "....WPPPPPPW....", "....WKKKKKKW....", "....WKKKKKKW....", ".....WOOOOW.....", ".....WOOOOW.....", ".....WYYYYW.....",
                ".....WYYYYW.....", "......WWWW......", "................", "................"]
    else:
        rows = ["................", "................", ".....tttttt.....", "...tttYttttW....", "..ttBttttttttt..", "..tttttLLttRtt..",
                ".ttRttL..LttttW.", ".tttttL..Lttttt.", "..ttYttLLttBtt..", "..LtttttttttttL.", "...LLttWttttLL..", ".....LLLLLLL....",
                "................", "................", "................", "................"]
    return outline(grid(rows, PAL))


# ================================================================ everything
def build_food(pack):
    """The counters and treats of the Cafeteria's add-ons (the Trampoline Park sells them too: tools/make_bounce.py)."""
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    for ident, name, boxes in ((POPCORN_CART, "Popcorn Cart", popcorn_boxes()), (COTTON_CART, "Cotton Candy Cart", cotton_boxes()),
                               (SMOOTHIE_BAR, "Smoothie Bar Counter", smoothie_boxes()), (DONUT_BAR, "Donut Counter", donut_boxes())):
        blocks.add(pack, ident, name, boxes, turn=True, category="none", components=tap)
    for ident, name, food, secs, drink in ((POPCORN, "Popcorn", 4, 1.4, False), (COTTON, "Cotton Candy", 3, 1.2, False),
                                           (SMOOTHIE, "Fruit Smoothie", 5, 1.4, True), (DONUT, "Donut", 6, 1.5, False)):
        comp = pack.food(food, saturation=0.5, seconds=secs, always=True)
        if drink:
            comp["minecraft:use_animation"] = "drink"
        pack.item(ident, name, icon=treat_icon(ident), stack=16, components=comp)


def build(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    build_food(pack)
    blocks.add(pack, CANNON_ID, "Foam Cannon", cannon_boxes(), turn=True, category="none", components=tap)
    blocks.add(pack, MACHINE_ID, "Bubble Machine", machine_boxes(), category="none", components=tap)
    blocks.add(pack, GOLD_ID, "Shiny Gold", [{"origin": (-8, 0, -8), "size": (16, 16, 16), "paint": _gold}], category="none",
               light=5, sound="metal", components=tap)
    for short in FRIENDS:
        build_friend(pack, short)
    folder = pack.rp / "textures/park/particle"
    folder.mkdir(parents=True, exist_ok=True)
    soap_texture().save(folder / "more_soap.png")
    star_texture().save(folder / "more_star.png")
    _tex(["..WWWW..", ".WWWWWW.", "WWWWWWWW", "WWWWWWWW", "WWWWWWWW", "WWWWWWWW", ".WWWWWW.", "..WWWW.."], {"W": "ffffff"}).save(folder / "more_puff.png")
    for p in particles():
        short = p["particle_effect"]["description"]["identifier"].split(":")[1]
        pack.json(pack.rp / f"particles/{short}.json", p)
