"""The slides' and the Lazy River's looks and paths: the two chutes (one mob each, a model made of 1-pixel columns,
so a curve needs no turned boxes), the rubber-ring tubes, the invisible seat a player rides a slide on, and the
paths riders follow (one place for every tick, worked out here once).

Used by tools/park/things/slides.py (the plans, numbers and words) - what the parts DO is in
ParkAddon/behavior_pack/scripts/brains/slides.js.

A thing's own coordinates (tools/park/plan.py): x across, z from the front to the back, y up (you stand at y 1).
A centre line is the Fishing Shack's kind (tools/ocean/rides_plan.py): [("line", (x0, z0), (x1, z1)) |
("arc", (cx, cz), r, a0, a1)], an arc's point at angle a being (cx + r cos a, cz + r sin a).

A mob's model, seen from the thing: the mob stands at the thing's point O looking toward the thing's back (yaw 0),
and then the model's x is the thing's x and the model's z is the thing's -z (16 pixels a block). (A mob's model front
is -z; the game draws a model's x mirrored, which is why x is NOT turned round - see tools/ocean/waterpark_models.py.)
Faces are coloured from a small palette picture (per-face UV), so there is no box-UV layout to get wrong.
"""
import colorsys
import math

from PIL import Image

from ocean import rides_plan as RP

from .common import hexc, shade

PX = 16


# ---------------------------------------------------------------- the palette (one colour = a 4 x 4 cell)
class Palette:
    CELL, PER_ROW = 4, 16

    def __init__(self):
        self.keys = []
        self.index = {}

    def __call__(self, key):
        """The cell number of a colour key (anything hashable: a colour, or a name a variant fills in)."""
        if key not in self.index:
            self.index[key] = len(self.keys)
            self.keys.append(key)
        return self.index[key]

    def uv(self, key):
        i = self(key)
        return [(i % self.PER_ROW) * self.CELL + 1, (i // self.PER_ROW) * self.CELL + 1]

    def size(self):
        rows = max(1, math.ceil(len(self.keys) / self.PER_ROW))
        h = 16
        while h < rows * self.CELL:
            h *= 2
        return self.PER_ROW * self.CELL, h

    def image(self, colour_of=lambda k: k):
        w, h = self.size()
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        px = img.load()
        for i, key in enumerate(self.keys):
            c = colour_of(key)
            x0, y0 = (i % self.PER_ROW) * self.CELL, (i // self.PER_ROW) * self.CELL
            for y in range(self.CELL):
                for x in range(self.CELL):
                    px[x0 + x, y0 + y] = tuple(c[:3]) + (255,)
        return img


def faces_of(colour):
    """Colour keys for (top, sides, bottom) of a box of this colour."""
    return colour, shade(colour, -24), shade(colour, -52)


def geometry(identifier, cubes, palette, bounds):
    """cubes: [(origin, size, (top, side, bottom) colour keys)] in model pixels. -> geometry json.
    bounds: (visible width, height, y offset) in blocks."""
    w, h = palette.size()
    out = []
    for origin, size, (top, side, bottom) in cubes:
        f = lambda k: {"uv": palette.uv(k), "uv_size": [2, 2]}
        out.append({"origin": [round(float(v), 4) for v in origin], "size": [round(float(v), 4) for v in size],
                    "uv": {"north": f(side), "south": f(side), "east": f(side), "west": f(side), "up": f(top),
                           "down": f(bottom)}})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": w, "texture_height": h,
                        "visible_bounds_width": round(bounds[0], 2), "visible_bounds_height": round(bounds[1], 2),
                        "visible_bounds_offset": [0, round(bounds[2], 2), 0]},
        "bones": [{"name": "root", "pivot": [0, 0, 0], "cubes": out}]}]}


def merge(cols):
    """{(px, pz): value} -> rectangles [(px0, pz0, px1, pz1, value)] (ends excluded) of equal values, few of them."""
    left = dict(cols)
    out = []
    for (x, z) in sorted(cols, key=lambda p: (p[1], p[0])):
        if (x, z) not in left:
            continue
        v = left[(x, z)]
        x1 = x + 1
        while left.get((x1, z)) == v:
            x1 += 1
        z1 = z + 1
        while all(left.get((i, z1)) == v for i in range(x, x1)):
            z1 += 1
        for i in range(x, x1):
            for j in range(z, z1):
                del left[(i, j)]
        out.append((x, z, x1, z1, v))
    return out


def to_model(origin_pt, box):
    """A box in the thing's own blocks (x0, y0, z0, x1, y1, z1) -> (model origin, size) for a mob standing at
    origin_pt (x, y, z) looking toward the thing's back."""
    ox, oy, oz = origin_pt
    x0, y0, z0, x1, y1, z1 = box
    return ((x0 - ox) * PX, (y0 - oy) * PX, -(z1 - oz) * PX), ((x1 - x0) * PX, (y1 - y0) * PX, (z1 - z0) * PX)


# ---------------------------------------------------------------- centre lines
def sub_line(line, s_a, s_b):
    """The piece of a centre line from distance s_a to s_b along it."""
    out, start = [], 0.0
    for seg in line:
        n = RP.seg_length(seg)
        a, b = max(s_a, start), min(s_b, start + n)
        if b > a + 1e-9:
            t0, t1 = a - start, b - start
            if seg[0] == "line":
                (x0, z0), (x1, z1) = seg[1], seg[2]
                ux, uz = (x1 - x0) / n, (z1 - z0) / n
                out.append(("line", (x0 + ux * t0, z0 + uz * t0), (x0 + ux * t1, z0 + uz * t1)))
            else:
                c, r, a0, a1 = seg[1], seg[2], seg[3], seg[4]
                sign = 1 if a1 > a0 else -1
                out.append(("arc", c, r, a0 + sign * t0 / r, a0 + sign * t1 / r))
        start += n
    return out


def hermite(keys):
    """A height along a line from keys [(s, h, slope)]: smooth, no flat spots between the keys."""
    def h(s):
        if s <= keys[0][0]:
            return keys[0][1]
        for (s0, h0, m0), (s1, h1, m1) in zip(keys, keys[1:]):
            if s <= s1:
                L = s1 - s0
                t = (s - s0) / L
                return ((2 * t ** 3 - 3 * t ** 2 + 1) * h0 + (t ** 3 - 2 * t ** 2 + t) * m0 * L
                        + (-2 * t ** 3 + 3 * t ** 2) * h1 + (t ** 3 - t ** 2) * m1 * L)
        return keys[-1][1]
    return h


# ---------------------------------------------------------------- a chute's model
def chute_columns(slide):
    """Every pixel column of a chute: [(px, pz, bottom, top, kind, s)] (pixels in the thing's own space, y x 16).
    The centre line is cut into pieces that do not pass over themselves (a helix's turns lie over each other), and
    each piece claims the pixels nearest to it."""
    line, H, L = slide["line"], slide["H"], slide["chute_len"]
    half = slide["width"] / 2
    rail = slide["rail_w"] / PX
    cuts = slide.get("cuts") or [L]
    out = []
    s_a = 0.0
    for s_b in cuts:
        part = sub_line(line, s_a, min(s_b, L))
        total = RP.line_length(part)
        pts = [RP.point_at(part, total * i / 40)[0] for i in range(41)]
        x0 = math.floor((min(p[0] for p in pts) - half) * PX)
        x1 = math.ceil((max(p[0] for p in pts) + half) * PX)
        z0 = math.floor((min(p[1] for p in pts) - half) * PX)
        z1 = math.ceil((max(p[1] for p in pts) + half) * PX)
        for px in range(x0, x1):
            for pz in range(z0, z1):
                s, d = RP.nearest(part, (px + 0.5) / PX, (pz + 0.5) / PX)
                if d >= half or s <= 1e-6 or s >= total - 1e-6:
                    continue
                S = s_a + s
                top = round(H(S) * PX)
                bottom = top - slide["floor"]
                if top / PX - slide["ground"] < slide["solid_below"]:
                    bottom = round(slide["ground"] * PX)       # low down: solid to the ground
                if d >= half - rail:
                    out.append((px, pz, bottom, top + slide["rail_h"], "rail", S))
                else:
                    out.append((px, pz, bottom, top, "floor", S))
        s_a = s_b
        if s_a >= L:
            break
    return out


def chute_posts(slide, cols):
    """Posts under the chute at the points slide["posts"] lists ((x, z) in blocks): from each layer of chute down to the
    one below it (or the ground). -> [(px, pz, bottom, top)]"""
    out = []
    for x, z in slide.get("posts", []):
        px, pz = math.floor(x * PX), math.floor(z * PX)
        here = sorted({(b, t) for (cx, cz, b, t, k, s) in cols if abs(cx - px) <= 1 and abs(cz - pz) <= 1}, reverse=True)
        tops = [t for b, t in here]
        for b, t in here:
            below = [u for u in tops if u < b]
            low = max(below) if below else round(slide["ground"] * PX)
            if b - low >= 4:
                out.append((px, pz, low, b))
    return out


def chute_model(identifier, slide, palette):
    """-> (geometry json, number of cubes)."""
    cols = chute_columns(slide)
    L = slide["chute_len"]
    colour = slide["colour"]
    grid_ = {}
    for px, pz, b, t, kind, s in cols:
        key = (b, t, colour(kind, s / L))
        # (two turns of a helix over each other: both columns stay, one above the other)
        grid_.setdefault((px, pz), []).append(key)
    layers = {}
    for p, keys in grid_.items():
        for i, k in enumerate(sorted(set(keys))):
            layers.setdefault(i, {})[p] = k
    O = slide["origin"]
    cubes = []
    for cells in layers.values():
        for x0, z0, x1, z1, (b, t, c) in merge(cells):
            o, size = to_model(O, (x0 / PX, b / PX, z0 / PX, x1 / PX, t / PX, z1 / PX))
            cubes.append((o, size, faces_of(c)))
    post_c = slide["post_colour"]
    for px, pz, b, t in chute_posts(slide, cols):
        o, size = to_model(O, ((px - 1) / PX, b / PX, (pz - 1) / PX, (px + 1) / PX, t / PX, (pz + 1) / PX))
        cubes.append((o, size, faces_of(post_c)))
    for keys in [k for _, _, k in cubes]:
        for k in keys:
            palette(k)
    # how far the model reaches from its mob (so the game draws it whenever any of it is in sight)
    xs = [c[0][0] for c in cubes] + [c[0][0] + c[1][0] for c in cubes]
    zs = [c[0][2] for c in cubes] + [c[0][2] + c[1][2] for c in cubes]
    ys = [c[0][1] for c in cubes] + [c[0][1] + c[1][1] for c in cubes]
    reach = max(max(abs(v) for v in xs), max(abs(v) for v in zs)) / PX
    lo, hi = min(ys) / PX, max(ys) / PX
    return geometry(identifier, cubes, palette, (2 * reach + 2, hi - lo + 2, (hi + lo) / 2)), len(cubes)


def rainbow(s):
    r, g, b = colorsys.hsv_to_rgb(min(0.83, max(0.0, s * 0.83)), 0.72, 1.0)
    return (int(r * 255), int(g * 255), int(b * 255), 255)


# ---------------------------------------------------------------- a ride down a chute, tick by tick
def slide_track(slide, ph):
    """Where a rider is on every tick ([x, y, z] in the thing's own space, y = the chute's top under them), then the
    skim over the water and the slow sink. -> (points, speeds, the tick they hit the water)."""
    line, H, L = slide["line"], slide["H"], slide["chute_len"]
    total = RP.line_length(line)
    water = slide["water_top"]
    s, v = ph["START"], ph["V0"]
    dt = 0.05 / 10
    pts, speeds = [], []
    hit = None

    def place(s):
        (x, z), _ = RP.point_at(line, min(s, total))
        if s <= L:
            y = H(s)
        else:   # on the water: sinking in a little as you slow down
            y = water - min(ph["SINK"], (s - L) * ph["SINK"] / ph["SINK_LEN"])
        return [round(x, 3), round(y, 3), round(z, 3)]
    pts.append(place(s))
    speeds.append(v)
    for _ in range(4000):
        for _ in range(10):
            if s < L:
                dh = (H(min(L, s + 0.01)) - H(max(0.0, s - 0.01))) / 0.02
                cos, sin = 1 / math.sqrt(1 + dh * dh), -dh / math.sqrt(1 + dh * dh)
                v = min(ph["VMAX"], max(ph["VMIN"], v + (ph["G"] * sin - ph["F"]) * dt))
                s += v * cos * dt
            else:
                v -= ph["WATER_F"] * dt
                s += max(0.0, v) * dt
        if hit is None and s >= L:
            hit = len(pts)
        pts.append(place(s))
        speeds.append(round(v, 3))
        if (s >= L and v <= ph["STOP"]) or s >= total - 0.05:
            break
    return pts, speeds, hit if hit is not None else len(pts) - 1


def loop_track(line, speed):
    """A ride round a closed centre line at an even speed: one [x, z, yaw] a tick (yaw in the thing's own turn: 0 = toward
    its back, 90 = toward -x)."""
    total = RP.line_length(line)
    n = round(total / (speed / 20))
    out = []
    for i in range(n):
        (x, z), (dx, dz) = RP.point_at(line, total * i / n)
        yaw = math.degrees(math.atan2(-dx, dz))
        out.append([round(x, 3), round(z, 3), round(yaw, 1)])
    return out


# ---------------------------------------------------------------- a rubber ring (park:tube)
TUBE_R, TUBE_FAT = 8.0, 3.2              # the ring's middle (pixels from its centre) and how fat it is


def tube_model(identifier, palette):
    """A rubber ring lying flat, its middle on the mob's origin (which floats on the water's top). Colour keys "A" and
    "B" (stripes) are filled in per tube by the picture."""
    cols = {}
    lim = int(TUBE_R + TUBE_FAT) + 1
    for px in range(-lim, lim):
        for pz in range(-lim, lim):
            r = math.hypot(px + 0.5, pz + 0.5)
            dr = abs(r - TUBE_R)
            if dr > TUBE_FAT:
                continue
            h = max(1, round(math.sqrt(TUBE_FAT ** 2 - dr * dr)))
            a = math.atan2(pz + 0.5, px + 0.5)
            stripe = "A" if int((a + math.pi) / (math.pi / 4)) % 2 == 0 else "B"
            cols[(px, pz)] = (-h, h, stripe)
    cubes = []
    for x0, z0, x1, z1, (b, t, k) in merge(cols):
        cubes.append(((x0, b, z0), (x1 - x0, t - b, z1 - z0), (k + "top", k + "side", k + "bottom")))
    for keys in [k for _, _, k in cubes]:
        for k in keys:
            palette(k)
    return geometry(identifier, cubes, palette, (2, 1, 0)), len(cubes)


def tube_colours(a, b):
    """The colour of each of a tube's palette keys, for one tube."""
    A, B = hexc(a), hexc(b)
    out = {}
    for name, c in (("A", A), ("B", B)):
        t, s, d = faces_of(c)
        out.update({name + "top": shade(c, 14), name + "side": c, name + "bottom": d})
    return out


def empty_model(identifier):
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": 16, "texture_height": 16,
                        "visible_bounds_width": 1, "visible_bounds_height": 1, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": "root", "pivot": [0, 0, 0]}]}]}
