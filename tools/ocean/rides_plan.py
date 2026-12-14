"""The kids' rides in and around the Aquarium: where they are built (parts added to shack.PARTS / LOOSE / STILTS) and
the exact shape of the two slides, worked out to the pixel.

Plan coordinates as in shack.py: x across, y up from the deck (the ground floor's floor block is y 0, you stand at
y 1; the Play Floor's floor block is y 6, you stand at y 7), z out to sea. A square (x, z) runs from x to x + 1.

    ride_slide       the smooth slide in the kids' corner (free: every aquarium gets it, old worlds too). It takes the
                     place of the copper staircase: two lanes side by side (z 21 and z 22), each a yellow chute with red
                     rails, curving from the tower's top (y 3) down to the mat (y 1.06) over x -12 .. -15.
    ride_trampoline  Jelly Trampoline: 3 x 3 jelly pads on the Play Floor (x -14..-12, z 14..16)
    ride_carousel    Seahorse Carousel: the striped pole, the canopy and the round floor (x -20..-16, z 14..18); the four
                     seahorses are mobs moved by the script (scripts/rides.js)
    ride_whale       Rocking Whales: a blue mat under each whale (squares x -16 and x -14, z 21..22); the whales are mobs
    ride_giant       Giant Slide: a door in the Play Floor's sea-side wall (x -13, z 23, y 7..8), a little platform
                     outside, then a rainbow chute along the aquarium's +z wall, round a U-turn at the far end and back
                     down to a landing deck at ground-floor height (the annex x -22..-12, z 24..26), with a back door
                     into the ground floor by the mat (x -17, z 23, y 1..2).

A slide is a centre line (straight pieces and arcs, seen from above) and a height for every point along it
(`keys`: (distance along, height) pairs, eased in and out between them). Every pixel column of the chute (16 to a
block) gets the height of the nearest point of the centre line, so the chute is made of 1-pixel steps: no turned
boxes anywhere. rides_gen.py turns each different block-sized piece into a custom block and works out how a rider
moves down the same centre line.

This is a light module (plain data and a little arithmetic): shack.py loads it at its very end.
"""
import math

from . import shack
from .shack import AIR, stand, lantern, door

PX = 16                     # pixels in a block

# ------------------------------------------------------------------------------------------ the slides' shapes
BOTTOM = 1 + 1 / PX         # the end of a slide: one pixel above the floor (level with a carpet)
LITTLE_LANES = [21, 22]     # the smooth slide's two lanes (rows of the plan); each lane is a chute of its own
GIANT_TURN = 3.5            # the Giant Slide's U-turn is level, this high

SLIDES = {
    # the smooth slide: from the tower's edge (x -12, y 3) to the mat's edge (x -15, y 1.06); a rider carries on over
    # the mat to x -16.4 (`ride_to`). Solid down to the floor (a slide you can't crawl under), rails 4 px high.
    "little": {
        "lines": {z: [("line", (-12.0, z + 0.5), (-15.0, z + 0.5))] for z in LITTLE_LANES},
        "keys": [(0.0, 3.0), (3.0, BOTTOM)],
        "width": 1.0, "rail_w": 2, "rail_h": 4, "floor": None, "base": 1.0,
        "ride_from": 0.15, "ride_to": 4.4, "prefix": "slide_s",
    },
    # the Giant Slide: from the platform outside the Play Floor's door (x -13, y 7) along z 24.5 to x -20.5, round a
    # level U-turn (centre x -20.5, z 25.5, 1 block out) and back along z 26.5 to x -13 (the last 3.5 blocks level on
    # the landing deck). A chute 3 px thick with rails 5 px high, on posts.
    "giant": {
        "lines": {0: [("line", (-13.0, 24.5), (-20.5, 24.5)),
                      ("arc", (-20.5, 25.5), 1.0, -math.pi / 2, -3 * math.pi / 2),
                      ("line", (-20.5, 26.5), (-13.0, 26.5))]},
        "keys": [(0.0, 7.0), (7.5, GIANT_TURN), (7.5 + math.pi, GIANT_TURN), (11.5 + math.pi, BOTTOM),
                 (15.0 + math.pi, BOTTOM)],
        "width": 1.0, "rail_w": 2, "rail_h": 5, "floor": 3, "base": 1.0,
        "ride_from": 0.3, "ride_to": 14.45 + math.pi, "prefix": "slide_g",
    },
}


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def height_at(keys, s):
    """The slide's height at distance s along it (eased in and out between the keys)."""
    if s <= keys[0][0]:
        return keys[0][1]
    for (s0, h0), (s1, h1) in zip(keys, keys[1:]):
        if s <= s1:
            return h0 + (h1 - h0) * smooth((s - s0) / (s1 - s0)) if s1 > s0 else h1
    return keys[-1][1]


def seg_length(seg):
    if seg[0] == "line":
        (x0, z0), (x1, z1) = seg[1], seg[2]
        return math.hypot(x1 - x0, z1 - z0)
    return abs(seg[4] - seg[3]) * seg[2]


def line_length(line):
    return sum(seg_length(g) for g in line)


def point_at(line, s):
    """(x, z) of the centre line at distance s along it, and the way it goes there (dx, dz)."""
    for seg in line:
        n = seg_length(seg)
        if s <= n or seg is line[-1]:
            if seg[0] == "line":
                (x0, z0), (x1, z1) = seg[1], seg[2]
                ux, uz = (x1 - x0) / n, (z1 - z0) / n
                return (x0 + ux * s, z0 + uz * s), (ux, uz)
            (cx, cz), r, a0, a1 = seg[1], seg[2], seg[3], seg[4]
            sign = 1 if a1 > a0 else -1
            a = a0 + sign * s / r
            return (cx + r * math.cos(a), cz + r * math.sin(a)), (-sign * math.sin(a), sign * math.cos(a))
        s -= n
    raise ValueError(s)


def nearest(line, x, z):
    """The point of the centre line nearest to (x, z): (distance along the line, how far away)."""
    best, start = (None, 1e9), 0.0
    for seg in line:
        n = seg_length(seg)
        if seg[0] == "line":
            (x0, z0), (x1, z1) = seg[1], seg[2]
            ux, uz = (x1 - x0) / n, (z1 - z0) / n
            t = min(n, max(0.0, (x - x0) * ux + (z - z0) * uz))
            cand = (start + t, math.hypot(x - x0 - ux * t, z - z0 - uz * t))
        else:
            (cx, cz), r, a0, a1 = seg[1], seg[2], seg[3], seg[4]
            sign = 1 if a1 > a0 else -1
            rel = ((math.atan2(z - cz, x - cx) - a0) * sign) % (2 * math.pi)
            if rel <= abs(a1 - a0):
                cand = (start + rel * r, abs(math.hypot(x - cx, z - cz) - r))
            else:
                ends = [(0.0, a0), (n, a1)]
                cand = min(((start + t, math.hypot(x - cx - r * math.cos(a), z - cz - r * math.sin(a))) for t, a in ends),
                           key=lambda c: c[1])
        if cand[1] < best[1] - 1e-9:
            best = cand
        start += n
    return best


def _columns(slide, line):
    """Every pixel column of one chute: {(x, z, u, w): (bottom, top, kind)} in pixels (absolute plan height x 16);
    (x, z) the square, (u, w) the pixel in it along x and along z; kind "floor" or "rail"."""
    half = slide["width"] / 2
    rail = slide["rail_w"] / PX
    xs = [p for seg in line for p in ([seg[1][0], seg[2][0]] if seg[0] == "line" else [seg[1][0] - seg[2], seg[1][0] + seg[2]])]
    zs = [p for seg in line for p in ([seg[1][1], seg[2][1]] if seg[0] == "line" else [seg[1][1] - seg[2], seg[1][1] + seg[2]])]
    out = {}
    total = line_length(line)
    for x in range(math.floor(min(xs) - half), math.ceil(max(xs) + half)):
        for z in range(math.floor(min(zs) - half), math.ceil(max(zs) + half)):
            for u in range(PX):
                for w in range(PX):
                    s, d = nearest(line, x + (u + 0.5) / PX, z + (w + 0.5) / PX)
                    # (nothing past either end: the chute stops square, it does not go round its own ends)
                    if d >= half or s <= 1e-6 or s >= total - 1e-6:
                        continue
                    top = round(height_at(slide["keys"], s) * PX)
                    base = round(slide["base"] * PX)
                    bottom = base if slide["floor"] is None else max(base, top - slide["floor"])
                    if d >= half - rail:
                        out[(x, z, u, w)] = (bottom, top + slide["rail_h"], "rail", s)
                    else:
                        out[(x, z, u, w)] = (bottom, top, "floor", s)
    return out


def _boxes(cols):
    """Pixel columns of one block -> as few boxes as it takes: [(u0, u1, w0, w1, bottom, top, kind, s)] (ends excluded)."""
    runs = []
    for u in range(PX):
        w = 0
        while w < PX:
            c = cols.get((u, w))
            if not c:
                w += 1
                continue
            w1 = w + 1
            while w1 < PX and cols.get((u, w1)) and cols[(u, w1)][:3] == c[:3]:
                w1 += 1
            runs.append([u, u + 1, w, w1, c[0], c[1], c[2], c[3]])
            w = w1
    out = []
    for r in runs:
        prev = next((b for b in out if b[1] == r[0] and b[2:7] == r[2:7]), None)
        if prev:
            prev[1] = r[1]
            prev[7] = (prev[7] + r[7]) / 2
        else:
            out.append(r)
    return [(b[0], b[1], b[2], b[3], b[4], b[5], b[6], round(b[7], 1)) for b in out]


def pieces(key):
    """The blocks a slide is made of: ({(x, y, z): piece name}, {piece name: {"boxes": [...], "floor_top": px}}).
    A piece's boxes are in pixels inside its block: (u0, u1, w0, w1, bottom, top, kind, s) with u along the plan's x,
    w along its z, heights 0..16 (s: how far along the slide, for its colour). Identical blocks share a name."""
    slide = SLIDES[key]
    cells = {}
    for line in slide["lines"].values():
        for (x, z, u, w), (b, t, kind, s) in _columns(slide, line).items():
            for y in range(b // PX, (t - 1) // PX + 1):
                lb, lt = max(b, y * PX) - y * PX, min(t, y * PX + PX) - y * PX
                if lt > lb:
                    cells.setdefault((x, y, z), {})[(u, w)] = (lb, lt, kind, round(s, 2))
    where, kinds = {}, {}
    for cell in sorted(cells, key=lambda c: (-c[0], c[2], c[1])):
        boxes = tuple(_boxes(cells[cell]))
        name = kinds.get(boxes)
        if not name:
            name = kinds[boxes] = f"{slide['prefix']}{len(kinds) + 1}"
        where[cell] = name
    info = {name: {"boxes": list(boxes), "floor_top": max([b[5] for b in boxes if b[6] == "floor"] or [0])}
            for boxes, name in kinds.items()}
    return where, info


def slide_part(key):
    """The part that builds a slide: each piece faces the plan's -x (rides_gen draws them that way)."""
    where, _ = pieces(key)
    return [(stand(f"ocean:{name}", "-x"), x, y, z, x, y, z) for (x, y, z), name in sorted(where.items())]


# ------------------------------------------------------------------------------------------ the other rides
PLAY = 7                    # you stand at y 7 on the Play Floor (its floor block is y 6)
TRAMPOLINE = (-14, -12, 14, 16)                    # x0, x1, z0, z1: the jelly pads
CAROUSEL = {"box": (-20, -16, 14, 18), "pole": (-18, 16), "centre": (-17.5, 16.5), "radius": 1.6, "base": PLAY + 0.5,
            "seahorses": 4}
WHALES = [(-15.5, 21.8, "-z"), (-13.5, 21.8, "-z")]   # where each Rocking Whale stands (x, z) and the way it looks (its tail clears the wall)

PAD = "ocean:jelly_pad"
POLE = "ocean:carousel_pole"


def _canopy():
    """The carousel's canopy (y 11): red and white stripes going out from a gold middle."""
    out = []
    x0, x1, z0, z1 = CAROUSEL["box"]
    cx, cz = CAROUSEL["centre"]
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, z) == CAROUSEL["pole"]:
                out.append(("minecraft:gold_block", x, PLAY + 4, z, x, PLAY + 4, z))
                continue
            a = math.atan2(z + 0.5 - cz, x + 0.5 - cx)
            red = int((a + math.pi) / (math.pi / 4)) % 2 == 0
            out.append(("minecraft:red_wool" if red else "minecraft:white_wool", x, PLAY + 4, z, x, PLAY + 4, z))
    return out


def _carousel_floor():
    out = []
    x0, x1, z0, z1 = CAROUSEL["box"]
    cx, cz = CAROUSEL["centre"]
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            d = math.hypot(x + 0.5 - cx, z + 0.5 - cz)
            if (x, z) == CAROUSEL["pole"] or d > 2.5:
                continue
            out.append(("minecraft:white_carpet" if d < 1.2 else "minecraft:light_blue_carpet", x, PLAY, z, x, PLAY, z))
    return out


RIDE_TRAMPOLINE = [(PAD, TRAMPOLINE[0], PLAY, TRAMPOLINE[2], TRAMPOLINE[1], PLAY, TRAMPOLINE[3])]
RIDE_CAROUSEL = [(POLE, CAROUSEL["pole"][0], PLAY, CAROUSEL["pole"][1], CAROUSEL["pole"][0], PLAY + 3, CAROUSEL["pole"][1])]
RIDE_CAROUSEL += _canopy() + _carousel_floor()
x0_, x1_, z0_, z1_ = CAROUSEL["box"]
RIDE_CAROUSEL += [(lantern(True), x, PLAY + 3, z, x, PLAY + 3, z) for x in (x0_, x1_) for z in (z0_, z1_)]
RIDE_WHALE = [("minecraft:light_blue_carpet", math.floor(x), PLAY, 21, math.floor(x), PLAY, 22) for x, z, _ in WHALES]

# ---- the Giant Slide's own bits: the landing deck (the annex), its posts, the platform at the top, the doors.
# The annex leaves out the two squares (-13, 26) and (-12, 26): they are where the biggest boat waits (shack.BOAT_ROOM).
ANNEX = [(-22, -12, 24, 25), (-22, -14, 26, 26)]          # x0, x1, z0, z1 (floor y 0)
POST = "minecraft:birch_fence"
RIDE_GIANT = [(AIR, x0, 1, z0, x1, 12, z1) for x0, x1, z0, z1 in ANNEX]
RIDE_GIANT += [("minecraft:spruce_planks", x0, 0, z0, x1, 0, z1) for x0, x1, z0, z1 in ANNEX]
RIDE_GIANT += [
    # posts under the chute and under the platform
    (POST, -15, 1, 24, -15, 5, 24), (POST, -19, 1, 24, -19, 2, 24), (POST, -22, 1, 24, -22, 2, 24),
    (POST, -22, 1, 26, -22, 2, 26),
    ("minecraft:spruce_log", -12, 1, 24, -12, 5, 24), ("minecraft:spruce_log", -12, 1, 25, -12, 5, 25),
    # the platform outside the Play Floor's door (floor y 6), with a railing and a lantern
    ("minecraft:spruce_planks", -13, 6, 24, -12, 6, 24), ("minecraft:spruce_planks", -14, 6, 25, -12, 6, 25),
    ("minecraft:spruce_fence", -12, 7, 24, -12, 7, 24), ("minecraft:spruce_fence", -14, 7, 25, -12, 7, 25),
    (lantern(), -12, 8, 25, -12, 8, 25),
    # the landing deck's railing on the boats' side
    ("minecraft:spruce_fence", -13, 1, 25, -13, 1, 25),
    # the doors: out of the Play Floor onto the platform, and back into the ground floor by the mat
    (AIR, -13, 7, 23, -13, 8, 23), (door("+z"), -13, 7, 23, -13, 7, 23),
    (AIR, -17, 1, 23, -17, 2, 23), (door("+z"), -17, 1, 23, -17, 1, 23),
]
RIDE_GIANT += slide_part("giant")

RIDE_PARTS = {"ride_slide": slide_part("little"), "ride_trampoline": RIDE_TRAMPOLINE, "ride_carousel": RIDE_CAROUSEL,
              "ride_whale": RIDE_WHALE, "ride_giant": RIDE_GIANT}
for _name, _part in RIDE_PARTS.items():
    shack.PARTS[_name] = _part
    shack.LOOSE.add(_name)
shack.STILTS["ride_giant"] = [(-22, 24), (-22, 26), (-17, 26), (-14, 26), (-12, 24), (-12, 25), (-17, 24)]

# Places scripts/rides.js needs (copied into rides_table.js by rides_gen.py).
#   start: where stepping in sits you on the slide (x0, x1, z0, z1, y0, y1 of your feet); off: where you get up
#   board: the square a kid walks to before their turn (floor: "ground" or "floor2"); after: where they stand after it
SPOTS = {
    "slide": {"start": [-13.0, -12.0, 21.0, 23.0, 2.6, 3.5], "board": {"floor": "ground", "x": -11, "z": 20},
              "after": {"floor": "ground", "x": -17, "z": 21}, "tower": [-11.5, 3.0], "lanes": [z + 0.5 for z in LITTLE_LANES]},
    "giant": {"start": [-14.0, -13.0, 24.0, 25.0, 6.6, 7.5], "board": {"floor": "floor2", "x": -13, "z": 22},
              "door": [-12.5, PLAY, 24.5], "off": [-13.5, 1.0, 25.5],
              "after": {"floor": "ground", "x": -17, "z": 22}, "back_door": [-17, 1, 23], "play_door": [-13, PLAY, 23]},
    "trampoline": {"box": list(TRAMPOLINE), "top": PLAY + 5 / PX, "board": {"floor": "floor2", "x": -13, "z": 17},   # (top: rides_models.PAD_HIGH)
                   "after": {"floor": "floor2", "x": -13, "z": 17}},
    "carousel": {**{k: (list(v) if isinstance(v, tuple) else v) for k, v in CAROUSEL.items()},
                 "board": {"floor": "floor2", "x": -17, "z": 19}, "after": {"floor": "floor2", "x": -17, "z": 19}},
    "whale": {"whales": [list(w) for w in WHALES], "y": PLAY, "board": {"floor": "floor2", "x": -15, "z": 21},
              "after": {"floor": "floor2", "x": -15, "z": 20}},
}
