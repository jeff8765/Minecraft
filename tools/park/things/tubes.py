"""Tube slides: nine closed pipes to slide through (asked for on 2026-12-23: "a bunch of tube slides", "a sewer slide, like you're going in a
sewer pipe", "and a bunch more").

    wiggle_tube  a caterpillar for the little ones       tube_slide   once and a half round a tower
    racing_tubes three side by side: look DOWN to go faster          snake_slide  you come out of its mouth
    sewer_slide  down a manhole into a real, dark brick sewer: rats, slime and Chompy the alligator
    big_flush    a giant toilet: round and round the bowl, and down the drain
    twin_tubes   two tubes winding round each other      black_hole   a black funnel full of stars
    shark_tube   through a glass tunnel in a shark tank

Every tube is a LANE that the "slide" brain of scripts/brains/slides.js plays (like the Giant Slide Tower's); scripts/brains/tubes.js shares the
guests out over the lanes and does the races. What happens on the way (sounds, words, sparkles) is written here: "cues".
How a thing is written: tools/park/plan.py. The pipes' looks: tools/park/tube_models.py. Notes: ParkAddon/design/tubes.md.
"""
import json
import math

from .. import coasters_models as CM
from .. import slides_models as SM
from .. import tube_models as M
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID
from ..plan import AIR, WATER, facing, ladder, lantern, sign, thing
from . import coasters as CO
from . import slides as SL

BRAINS = ["brains/tubes.js"]
PI = math.pi
WATER_TOP = SL.WATER_TOP
END_Z, POOL_Z = 4.6, 1.45                   # every tube ends over a pool at the front; a rider stops before its front wall
mc = lambda n: "minecraft:" + n
WHITE, QUARTZ, BLUE, FENCE = mc("white_concrete"), mc("smooth_quartz"), mc("light_blue_concrete"), mc("birch_fence")
PATHWAY = mc("cyan_terracotta")
PHYS = {**CO.SPIRAL_PHYS, "SINK_LEN": 1.0, "VMAX": 8.5}
IDS = {}


# ================================================================ helpers for the plans
def pool(x0, x1, floor=BLUE, wall=WHITE):
    """A splash pool along the front, two deep (water x0..x1, z 1..4)."""
    return [(wall, x0 - 1, -1, 0, x1 + 1, -1, 5), (floor, x0, -2, 1, x1, -2, 4), (WATER, x0, -1, 1, x1, 0, 4)]


def tower(x, z, top, colours, roof=None, every=3):
    """A 3 x 3 tower round (x, z), door at the front, a ladder up the middle to a floor you stand on at `top`."""
    out = [(colours[y // every % len(colours)], x - 1, y, z - 1, x + 1, y, z + 1) for y in range(1, top)]
    out += [(AIR, x, 1, z - 1, x, 2, z - 1), (AIR, x, 1, z, x, top - 1, z), (ladder("-z"), x, 1, z, x, top - 1, z),
            *[(FENCE, a, top, b, a, top + 1, b) for a in (x - 1, x + 1) for b in (z - 1, z + 1)]]
    if roof:
        out += [(roof[(a + b) % 2], a, top + 2, b, a, top + 2, b) for a in range(x - 1, x + 2) for b in range(z - 1, z + 2)]
        out += [(roof[0], x, top + 3, z, x, top + 3, z)]
    return out


def go_in(ex, tx, tz, top, *off):
    """A guest's way: from the entrance to the tower's door, up its ladder, then `off` to the tube."""
    mid = [[tx + .5, 1, .5, "walk", "WALK"]] if ex != tx else []
    return [[ex + .5, 1, .5, "walk", "WALK"], *mid, [tx + .5, 1, tz - .6, "walk", "WALK"], [tx + .5, 1, tz + .5, "walk", "WALK"],
            [tx + .5, top, tz + .5, "climb", "TUBE_CLIMB"], *[[*p, "walk", "WALK"] for p in off]]


def halves(cx, cz, turns, r, start=0.0):
    """Round and round (angle going up): from `start`, `turns` half turns."""
    return [("arc", (cx, cz), r, start, start + turns * PI)]


def solid_of(blocks):
    out = {}
    for b, x0, y0, z0, x1, y1, z1 in blocks:
        i = b if isinstance(b, str) else b["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    out[(x, y, z)] = i
    return {k: v for k, v in out.items() if v not in (AIR, WATER, mc("ladder")) and "sign" not in v}


def merge_air(cells):
    """Single squares of air -> few boxes (rows along x, then equal rows along z)."""
    rows, out = {}, []
    for x, y, z in sorted(cells, key=lambda c: (c[1], c[2], c[0])):
        r = rows.setdefault((y, z), [])
        if r and r[-1][1] == x - 1:
            r[-1][1] = x
        else:
            r.append([x, x])
    done = set()
    for (y, z), rs in sorted(rows.items()):
        for a, b in rs:
            if (y, z, a, b) in done:
                continue
            z1 = z
            while [a, b] in rows.get((y, z1 + 1), []):
                z1 += 1
                done.add((y, z1, a, b))
            out.append((AIR, a, y, z, b, y, z1))
    return out


stripe = lambda *cs: (lambda n, u: ((hexc(cs[n % len(cs)]),) * 2))
rainbow = lambda n, u: (SM.rainbow(math.floor(u * 14) / 14),) * 2
full = lambda n, u, f: "hoop" if n % 6 == 0 else "full"


def windows(n, u, f):
    """A joint now and then, and side windows, so that everybody can see who whizzes by."""
    return "hoop" if n % 6 == 0 else "window" if n % 6 in (2, 3, 4) else "full"


T = {}          # key -> {"lanes": {name: {...}}, "thing": thing, ...}


def add(key, name, price, size, blocks, says, icon, lanes, *, high, stars, ticket, fun, cap, time, enter, extra=(), post=None, who="all", keep_off=None, **more):
    mobs = [{"id": f"park:{key}_{k}", "at": L["origin"], "yaw": 0} for k, L in lanes.items()] + [{"id": f"park:{i}", "at": at, "yaw": yaw} for i, at, yaw, _ in extra]
    T[key] = {"lanes": lanes, "extra": extra, "post": post or hexc("e8eef2"), "keep_off": keep_off or (lambda x, z: z < 5.6), "thing": thing(
        key, name, "rides", price, size, blocks, says, icon=icon, brain="tubes", high=high, stars=stars, ticket=ticket, fun=fun, cap=cap, time=time,
        says_key="ride", enter=enter, who=who, mobs=mobs, **more)}


def icon(rows, colours):
    return outline(grid(rows, colours))


# ================================================================ 1. the Wiggle Worm Tube (9 x 12): small and cheap
_wx, _wz = 2, 9
add("wiggle_tube", "Wiggle Worm Tube", 240, (9, 12), [
    (mc("lime_concrete"), 0, 0, 0, 8, 0, 11), (PATHWAY, 2, 0, 0, 2, 0, 7), *pool(5, 7),
    *tower(_wx, _wz, 5, [mc("yellow_concrete"), mc("lime_concrete")], (mc("lime_wool"), mc("yellow_wool")), 1),
    (facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0)],
    "A chubby green caterpillar that is hollow inside! Climb in at the tail, wiggle through its tummy... and plop out of its smile. Just right for "
    "little ones. Step into the tube to slide yourself.",
    icon(["................", "..YGYG..........", "..P..P..........", "..TTTTgg........", "..TLTT.gGg......", "..TLTT..GgG.....", "..TLTT...gGg....", "..TLTT....GgG...",
          "..TLTT.....gGw..", "..TLTT.....wKwK.", "..TLTT....gGgGgG", "..TLTT....GgRRRg", "..TTTTQQQQQgGgGQ", "ssssssQbbwbbbwbQ", "ssssssQQQQQQQQQQ", "................"],
         {"Y": "ffd23f", "G": "5fce4a", "g": "3fa838", "P": "d8c48a", "T": "fff1b8", "L": "9a6a3c", "w": "ffffff", "K": "23232e", "R": "e8463c", "Q": "f4f1e6", "b": "3fa8e8", "s": "a8e08a"}),
    {"main": {"segs": [("line", (4.0, 9.5), (4.5, 9.5)), ("arc", (4.5, 7.5), 2.0, PI / 2, 0.0), ("line", (6.5, 7.5), (6.5, END_Z))],
              "h": [(0.0, 5.0, -.35), (3.6, 3.3, -.62), (6.54, .95, -.2)], "origin": (4.5, 6.5, 4.5), "posts": 0, "floor": 5,
              "look": {"colour": stripe("5fce4a", "3fa838"), "kind": lambda n, u, f: "window" if n % 4 == 2 else "full"},
              "head": lambda: M.head(hexc("5fce4a"), hexc("d9f29a"), hexc("23232e"), feelers=hexc("ff4f6f")),
              "phys": {"VMAX": 5.5}, "start": [3.4, 4.6, 9.0, 10.0], "yaw": -90,
              "queue": [[1.5, 1, .5], [3.5, 1, .5]], "in": go_in(2, 2, 9, 5, [3.8, 5, 9.5]), "say": "§aWiggle, wiggle, wiggle!§r §7(sneak to get off)",
              "cues": [(.5, {"s": ["random.burp", 1.4, .6], "a": "§aThe caterpillar giggles: that tickles!"})]}},
    high=8, stars=0, ticket=2, fun=6, cap=4, time=(8, 14), enter=(2, -1))
T["wiggle_tube"]["thing"]["_blocks"] += [(mc("yellow_concrete"), 3, 4, 9, 3, 4, 9)]

# ================================================================ 2. the Twisty Tube Slide (9 x 12)
add("tube_slide", "Twisty Tube Slide", 650, (9, 12), [
    (QUARTZ, 0, 0, 0, 8, 0, 11), (PATHWAY, 4, 0, 0, 4, 0, 5), *pool(1, 2),
    *tower(4, 7, 9, [mc("yellow_concrete"), WHITE], (mc("red_wool"), mc("white_wool"))),
    (AIR, 5, 9, 6, 5, 10, 6), (mc("red_concrete"), 6, 8, 6, 7, 8, 7), (facing(SIGN_ID, "-z"), 6, 1, 0, 6, 1, 0)],
    "A real tube slide! It is closed all the way round, with windows to peek out of. Once and a half round the tower and... SPLASH! Climb the ladder "
    "and step into the red tube.",
    icon(["................", ".....RWRW.......", ".....P..P.......", "...rrTTTTrr.....", "..rr.TTTT.rr....", "..ryrTTTTryr....", "...rryrryrr.....", ".....TTTT.......",
          "...rryrryrr.....", "..rr.TTTT.rr....", "..rr.TTTT.rr....", "..yrrTTTTry.....", "..rr.rryrr......", "QrrrQQTTTTQQQQ..", "QbbwQQTTTTQQQQ..", "................"],
         {"R": "e8463c", "W": "fbfbf4", "P": "d8c48a", "T": "ffd23f", "r": "e8463c", "y": "8fd8ff", "Q": "f4f1e6", "b": "3fa8e8", "w": "ffffff"}),
    {"main": {"segs": halves(4.5, 7.5, 3, 3.0) + [("line", (1.5, 7.5), (1.5, END_Z))],
              "h": [(0.0, 9.0, -.2), (14.1, 5.3, -.25), (28.27, 1.95, -.28), (31.17, .95, -.1)], "origin": (4.5, 13.0, 3.5), "posts": 6.0, "floor": 9,
              "look": {"colour": lambda n, u: (hexc("ffd23f" if n % 6 == 0 else "e8463c"),) * 2, "kind": windows},
              "phys": {}, "start": [6.4, 8.1, 6.2, 7.9], "yaw": 0, "queue": [[3.5, 1, .5], [5.5, 1, .5]], "in": go_in(4, 4, 7, 9, [5.5, 9, 6.6], [7.4, 9, 6.8]),
              "say": "§cWHOOOOSH!§r §7(sneak to get off)", "cues": []}},
    high=12, stars=1, ticket=3, fun=10, cap=4, time=(12, 20), enter=(4, -1), keep_off=lambda x, z: z < 5.6 or 3.3 < x < 5.7)

# ================================================================ 3. the Racing Tubes (11 x 22)
_race = {}
for _i, (_n, _a, _b) in enumerate((("red", "e8463c", "b8322a"), ("yellow", "ffd23f", "e0a81f"), ("blue", "3f8fe0", "2a68b0"))):
    _x = 1.5 + 2 * _i
    _race[_n] = {"segs": [("line", (_x, 17.6), (_x, END_Z))],
                 "h": [(0.0, 9.0, -.2), (2.4, 7.5, -1.05), (4.4, 6.1, -.22), (6.6, 5.0, -.95), (8.6, 3.7, -.22), (10.8, 2.5, -.85), (13.0, .95, -.1)],
                 "origin": (_x, 10.5, 11.5), "posts": 4.6, "floor": 9, "look": {"colour": stripe(_a, _a, _b), "kind": windows}, "phys": {"V0": 1.5},
                 "start": [_x - .7, _x + .7, 17.2, 18.6], "yaw": 180, "queue": [[8.5, 1, .8 + 1.1 * _i], [9.5, 1, .8 + 1.1 * _i]],
                 "in": [[8.5, 1, .5, "walk", "WALK"], [8.5, 1, 16.4, "walk", "WALK"], [8.5, 9, 16.4, "climb", "TUBE_CLIMB"], [8.5, 9, 18.6, "walk", "WALK"],
                        [_x, 9, 18.9, "walk", "WALK"]],
                 "say": "§eRACE! §fLook DOWN to go faster!§r §7(sneak to get off)", "cues": [], "lean": True}
add("racing_tubes", "Racing Tubes", 1900, (11, 22), [
    (QUARTZ, 0, 0, 0, 10, 0, 21), (PATHWAY, 8, 0, 0, 8, 0, 16), *pool(1, 5),
    *[(mc(c), x, y, 17, x + 1, y, 20) for x, c in ((0, "red_concrete"), (2, "yellow_concrete"), (4, "blue_concrete")) for y in (8,)], (WHITE, 6, 8, 17, 9, 8, 20),
    *[(WHITE, x, 1, z, x, 7, z) for x in (0, 6, 9) for z in (17, 20)], (WHITE, 8, 1, 17, 8, 8, 17), (ladder("-z"), 8, 1, 16, 8, 8, 16),
    *[(FENCE, x, 9, 20, x, 9, 20) for x in range(0, 10)], *[(FENCE, 9, 9, z, 9, 9, z) for z in range(17, 20)], (FENCE, 6, 9, 17, 6, 9, 17),
    *[(FENCE, x, 9, z, x, 12, z) for x in (0, 9) for z in (17, 20)],
    *[(mc("black_wool" if (x + z) % 2 else "white_wool"), x, 13, z, x, 13, z) for x in range(0, 10) for z in range(17, 21)],
    *[(mc("black_concrete" if (x + z) % 2 else "white_concrete"), x, 0, z, x, 0, z) for x in range(1, 6) for z in (5,)],
    (facing(SIGN_ID, "-z"), 10, 1, 0, 10, 1, 0)],
    "On your marks, get set... GO! Three bumpy tubes side by side. Step into one and the others race you: guests, or a rubber ring if nobody is there. "
    "Look DOWN to whizz faster. Who splashes first?",
    icon(["................", ".........WKWKWK.", ".........P....P.", ".........QQQQQQ.", ".......rryybbLQ.", "......rryybb.LQ.", ".....rryybb..LQ.", ".....rryybb..LQ.",
          "....rryybb...LQ.", "...rryybb....LQ.", "...rryybb....LQ.", "..rryybb.....LQ.", ".rryybb......LQ.", "QKWKWKWQQQQQQQQQ", "QbbwbbbQQQQQQQQQ", "................"],
         {"W": "fbfbf4", "K": "23232e", "P": "d8c48a", "Q": "e4e8ec", "r": "e8463c", "y": "ffd23f", "b": "3f8fe0", "L": "9a6a3c", "w": "ffffff"}),
    _race, high=13, stars=2, ticket=4, fun=15, cap=6, time=(10, 16), enter=(8, -1))

# ================================================================ 4. the Giant Snake Slide (12 x 15)
def _scales(n, u):
    return (hexc("ffd23f"),) * 2 if n % 5 == 0 else (hexc("46b04a" if n % 2 else "2f8f3c"),) * 2


add("snake_slide", "Giant Snake Slide", 2600, (12, 15), [
    (mc("sandstone"), 0, 0, 0, 11, 0, 14), (PATHWAY, 6, 0, 0, 6, 0, 7), *pool(1, 4, wall=mc("smooth_sandstone")),
    *tower(6, 9, 14, [mc("sandstone"), mc("smooth_sandstone"), mc("orange_terracotta")], (mc("orange_wool"), mc("yellow_wool"))),
    (AIR, 7, 14, 8, 7, 15, 8), (mc("smooth_sandstone"), 8, 13, 8, 10, 13, 9), (facing(SIGN_ID, "-z"), 8, 1, 0, 8, 1, 0)],
    "Sssssss! A giant snake has wound itself round a desert tower. Climb up to its tail, slide right through its long, long tummy and shoot out of its "
    "mouth. Don't worry, it only eats cookies.",
    icon(["................", ".....OYOY.......", ".....P..P..gg...", "...ggTTTTggg....", "..gg.TTTT.gg....", "..gYgggggYg.....", ".....TTTT.gg....", "...gYgggYgg.....",
          "..gg.TTTT.......", "..ggYgggYgg.....", ".....TTTT.gg....", "..wwgggYggg.....", ".wKwKTTTT.......", ".ggggTTTT.......", ".gRRgsTTTssssss.", "rr.bbwssssssss.."],
         {"O": "ff8a2a", "Y": "ffd23f", "P": "d8c48a", "T": "e6cf96", "g": "46b04a", "w": "ffffff", "K": "23232e", "R": "8a1f2a", "r": "ff4f6f", "b": "3fa8e8", "s": "ecd9a0"}),
    {"main": {"segs": halves(6.5, 9.5, 5, 4.0) + [("line", (2.5, 9.5), (2.5, END_Z))],
              "h": [(0.0, 14.0, -.18), (43.98, 5.4, -.19), (62.83, 2.3, -.18), (67.73, .95, -.1)], "origin": (6.5, 17.5, 3.5), "posts": 9.0, "floor": 14,
              "look": {"colour": _scales, "kind": lambda n, u, f: "window" if n % 5 == 3 else "full"},
              "head": lambda: M.head(hexc("46b04a"), hexc("f2e6a0"), hexc("23232e"), fangs=True, tongue=hexc("ff4f6f")),
              "phys": {}, "start": [9.4, 11.1, 8.2, 9.9], "yaw": 0, "queue": [[5.5, 1, .5], [7.5, 1, .5]], "in": go_in(6, 6, 9, 14, [7.5, 14, 8.6], [10.4, 14, 8.8]),
              "say": "§aSssssslide!§r §7(sneak to get off)",
              "cues": [(.03, {"s": ["mob.cat.hiss", .8, .5], "a": "§aSsssss... you are inside a snake!"}), (.55, {"s": ["random.burp", .6, .9], "a": "§aBuuurp! §7Excuse the snake."})]}},
    high=17, stars=3, ticket=6, fun=17, cap=5, time=(16, 24), enter=(6, -1), keep_off=lambda x, z: z < 5.6 or 5.3 < x < 7.7)

# ================================================================ 5. the Sewer Slide (17 x 21)
# A block of brick with a street on its roof. Its front has a ladder and a round pipe that spits you into a lime green pool. The manhole in the
# street (2.5, 12) is the way in: the pipe goes round inside the block once and a half (a lap is 39.7 long) in a tunnel 3 wide and 3 high.
SR, SX0, SX1, SZ0, SZ1 = 2.5, 2.5, 14.5, 8.5, 18.5
_c = lambda x, z, a, b: ("arc", (x, z), SR, a, b)
_left, _back = ("line", (SX0, SZ0 + SR), (SX0, SZ1 - SR)), ("line", (SX0 + SR, SZ1), (SX1 - SR, SZ1))
_corner1, _corner2 = _c(SX0 + SR, SZ1 - SR, PI, PI / 2), _c(SX1 - SR, SZ1 - SR, PI / 2, 0.0)
SEWER = [("line", (SX0, 11.6), (SX0, SZ1 - SR)), _corner1, _back, _corner2, ("line", (SX1, SZ1 - SR), (SX1, SZ0 + SR)), _c(SX1 - SR, SZ0 + SR, 0.0, -PI / 2),
         ("line", (SX1 - SR, SZ0), (SX0 + SR, SZ0)), _c(SX0 + SR, SZ0 + SR, -PI / 2, -PI), _left, _corner1, _back, _corner2, ("line", (SX1, SZ1 - SR), (SX1, END_Z))]
ROOF = 13                                       # you stand on the street here
SEWER_H = [(0.0, ROOF - .1, -1.0), (3.4, 10.2, -.35), (24.0, 7.35, -.16), (43.0, 5.35, -.12), (56.0, 3.8, -.13), (63.0, 2.8, -.16), (67.4, 1.95, -.26), (70.36, .95, -.1)]


def _sewer_line():
    H = SM.hermite(SEWER_H)
    from ocean import rides_plan as RP
    L = RP.line_length(SEWER)
    return [(*RP.point_at(SEWER, L * i / 900)[0], H(L * i / 900), L * i / 900) for i in range(901)]


def _sewer():
    brick, moss, crack = mc("stone_bricks"), mc("mossy_stone_bricks"), mc("cracked_stone_bricks")
    out = [(mc("gray_concrete"), 0, 0, 0, 16, 0, 20), (PATHWAY, 3, 0, 0, 3, 0, 5), *pool(12, 15, mc("lime_concrete"), brick),
           (brick, 0, 1, 6, 16, ROOF - 2, 20), (mc("gray_concrete"), 0, ROOF - 1, 6, 16, ROOF - 1, 20)]
    # the brick walls: moss low down, cracks here and there
    for i in range(70):
        x, y, z = (i * 7) % 17, 1 + (i * 5) % 11, 6 + (i * 11) % 15
        w = [(x, y, 6), (0, y, z), (16, y, z), (x, y, 20)][i % 4]
        out.append((moss if i % 3 else crack, *w, *w))
    # the front: a big round pipe's mouth, slime running down the wall, two barred windows with green light behind them
    pipe = mc("polished_deepslate")
    out += [(pipe, x0, y0, 6, x1, y1, 6) for x0, y0, x1, y1 in ((12, 1, 12, 5), (16, 1, 16, 5), (13, 6, 15, 6))]
    out += [(mc("lime_concrete"), x, y0, 6, x, y1, 6) for x, y0, y1 in ((13, 7, 9), (15, 7, 8), (6, 2, 5), (9, 3, 4), (7, 4, 5), (10, 8, 10))]
    out += [(b, x, 8, z, x + 1, 9, z) for x in (5, 8) for b, z in ((mc("verdant_froglight"), 6), (mc("iron_bars"), 5))]
    # the tunnel
    cells, line = set(), _sewer_line()
    for x, z, y, s in line:
        narrow = s < 1.6 or z < 7.4
        r = .45 if narrow else 1.0
        for dx in (-r, 0, r):
            for dz in (-r, 0, r):
                for h in (0.02, 1.0, 1.9, 2.4):
                    c = (math.floor(x + dx), math.floor(y + h), math.floor(z + dz))
                    if c[1] <= ROOF and 6 <= c[2] <= 19 and 1 <= c[0] <= 15:
                        cells.add(c)
    # the way in: a hole in the street; Chompy's corner and the two rats' corners, beside the tunnel
    cells |= {(2, y, z) for y in (ROOF - 1, ROOF - 2) for z in (11, 12)}
    cells |= {(x, y, z) for x in range(6, 11) for y in (6, 7, 8) for z in range(10, 13)}
    cells |= {(x, y, z) for x in range(11, 13) for y in (9, 10) for z in (14, 15)} | {(x, y, z) for x in (4, 5) for y in (5, 6) for z in (14, 15)}
    out += merge_air(cells)
    out += [(mc("lime_concrete"), 6, 5, 10, 10, 5, 12), (mc("slime"), 6, 5, 11, 10, 5, 11)]
    # green lamps and mossy bits in the tunnel's walls, on the outer side
    walls = [(0, 8), (0, 15), (16, 10), (16, 15), (5, 20), (12, 20)]
    lamp = mc("verdant_froglight")
    H = {}
    for x, z, y, s in line:
        for (a, b) in walls:
            if math.hypot(x - a - .5, z - b - .5) < 2.7:
                H.setdefault((a, b), set()).add(math.floor(y) + 1)
    for (a, b), ys in sorted(H.items()):
        for y in sorted({min(ys), max(ys)}):
            x, z = min(15, max(1, a)), min(19, max(7, b))
            if (x, y, z) not in cells:
                out.append((lamp, x, y, z, x, y, z))
    out += [(lamp, 8, 9, 11, 8, 9, 11), (lamp, 12, 8, 15, 12, 8, 15), (lamp, 4, 4, 15, 4, 4, 15)]
    # the street: a yellow line, a kerb, lamps, the manhole's rim, a red hydrant, a fence round the edge (open at the ladder)
    out += [(mc("yellow_concrete"), 8, ROOF - 1, z, 8, ROOF - 1, z + 1) for z in (7, 10, 13, 16)]
    out += [(mc("smooth_stone"), x0, ROOF - 1, z0, x1, ROOF - 1, z1) for x0, z0, x1, z1 in ((1, 10, 1, 13), (3, 10, 3, 13), (2, 10, 2, 10), (2, 13, 2, 13))]
    out += [(mc("polished_deepslate"), 4, ROOF, 13, 5, ROOF, 14)]                                       # (its lid, put aside)
    out += [(mc("red_concrete"), 12, ROOF, 9, 12, ROOF, 9), (mc("red_wool"), 12, ROOF + 1, 9, 12, ROOF + 1, 9)]
    out += [(mc("iron_bars"), x0, ROOF, z0, x1, ROOF, z1) for x0, z0, x1, z1 in ((0, 6, 2, 6), (4, 6, 16, 6), (0, 20, 16, 20), (0, 7, 0, 19), (16, 7, 16, 19))]
    for x, z in ((14, 17), (6, 8)):
        out += [(mc("cobblestone_wall"), x, ROOF, z, x, ROOF + 2, z), (lantern(), x, ROOF + 3, z, x, ROOF + 3, z)]
    out += [(ladder("-z"), 3, 1, 5, 3, ROOF - 1, 5), (sign("-z", "THE SEWER\nwatch your\nstep!"), 2, 2, 5, 2, 2, 5),
            (sign("-z", "Slime only!\n(it is clean)"), 10, 2, 5, 10, 2, 5), (facing(SIGN_ID, "-z"), 5, 1, 0, 5, 1, 0)]
    return out


def _sewer_kind(n, u, f):
    """Between the tunnel's bends you sit in an open gutter of slime and can look round; pipes join the bits."""
    if f["p"][2] < 7.6 or u > .93:
        return "hoop" if n % 4 == 0 else "full"
    return "hoop" if n % 9 == 0 else "full" if n % 9 in (1, 2) and u > .08 else "open"


add("sewer_slide", "Sewer Slide", 3800, (17, 21), _sewer(),
    "Hop down the manhole into a real, dark sewer pipe! Slip along on slippery green slime, say hello to the rats, duck under Chompy the alligator's "
    "nose... and the big pipe spits you out. (It is perfectly clean slime. Promise.)",
    icon(["................", "..LL.....KKKK...", "DDDDDDDDK....KDD", "BBBBBBBBBBBBBBBB", "BMBBBKKKKKKBBBMB", "BBBKKggggggKKBBB", "BBKKggggggggKKBB", "BBKgwwggggwwgKBB",
          "BBKgwKggggwKgKBB", "BBKggggggggggKBB", "MBKKgWgWgWgWKKBB", "BBBKKggggggKKBBB", "BMBBKggggggKBBMB", "BBBBBgg.gg.BBBBB", "bbbbbgbbgbbbbbbb", "bbwbbbbbbbbbwbbb"],
         {"L": "ffd23f", "K": "2b2f33", "D": "5a5f66", "B": "8a8d90", "M": "6f8a55", "g": "7fd83f", "w": "ffffff", "W": "fbfbf4", "b": "6fe06a"}),
    {"main": {"segs": SEWER, "h": SEWER_H, "origin": (14.5, 15.0, 3.5), "posts": 0, "floor": ROOF,
              "look": {"colour": lambda n, u: (hexc("7fd83f" if n % 2 else "6cc833"), hexc("6f7a72" if n % 9 else "4f5a54")), "kind": _sewer_kind},
              "phys": {"VMAX": 7.2, "VMIN": 3.2}, "start": [2.0, 3.0, 11.0, 13.0], "yaw": 0, "queue": [[2.5, 1, .5], [4.5, 1, .5], [1.5, 1, .5]],
              "in": [[3.5, 1, .5, "walk", "WALK"], [3.5, 1, 5.4, "walk", "WALK"], [3.5, ROOF, 5.4, "climb", "TUBE_CLIMB"], [3.5, ROOF, 8.5, "walk", "WALK"],
                     [2.5, ROOF, 10.4, "walk", "WALK"]],
              "say": "§2Down the drain!§r §7(sneak to get off)",
              "cues": [(.02, {"s": ["ambient.cave", 1.2, .5], "t": "§2Into the sewer..."}), (.13, {"s": ["mob.slime.big", .8, .8]}),
                       (.24, {"s": ["mob.bat.idle", 1.1, .6], "a": "§7Squeak! §fThe rats are having pizza."}), (.36, {"s": ["cauldron.fillwater", .7, .7]}),
                       (.46, {"s": ["mob.ravager.bite", 1.2, .9], "t": "§aCHOMP!", "a": "§aChompy the alligator only wanted to say hello."}),
                       (.62, {"s": ["mob.slime.small", .7, .9]}), (.72, {"s": ["mob.bat.idle", .9, .6], "a": "§7Squeak squeak! §fMind the cheese!"}),
                       (.93, {"s": ["mob.bat.takeoff", .8, .9], "t": "§eDaylight!"})]}},
    high=ROOF + 4, stars=4, ticket=7, fun=23, cap=5, time=(24, 36), enter=(3, -1),
    extra=[("sewer_gator", (8.5, 6.0, 11.6), 180, ("Chompy", M.gator, {"head": (0, 0)})),
           ("sewer_rat_a", (12.0, 9.0, 15.0), -45, ("Cheddar the Rat", lambda: M.rat(hexc("23232e")), {})),
           ("sewer_rat_b", (5.0, 5.0, 15.0), 45, ("Brie the Rat", lambda: M.rat(hexc("6a3fb0")), {}))])

# ================================================================ 6. the Big Flush (15 x 20): a giant toilet
FX, FZ, FT = 7.5, 11.5, 13                       # the bowl's middle; where you stand on the tank
_right, _left_, FLUSH = [4.2, 3.4, 2.4, 1.4], [3.9, 2.9, 1.9], [("line", (FX + 4.2, 17.4), (FX + 4.2, FZ))]
for _i in range(3):
    for _a, _b, _s in ((_right[_i], _left_[_i], 0), (_left_[_i], _right[_i + 1], 1)):
        _r = (_a + _b) / 2
        FLUSH.append(("arc", (FX + (_a - _r if _s == 0 else _r - _a), FZ), _r, 0.0 if _s == 0 else -PI, -PI if _s == 0 else -2 * PI))
FLUSH.append(("line", (FX + 1.4, FZ), (FX + 1.4, END_Z)))
_f1 = 5.9
_f2 = _f1 + PI * sum((a + b) / 2 for a, b in zip([4.2, 3.9, 3.4, 2.9, 2.4, 1.9], [3.9, 3.4, 2.9, 2.4, 1.9, 1.4]))
FLUSH_H = [(0.0, FT, -.6), (_f1, 9.2, -.06), (_f2 - 4, 6.5, -.07), (_f2, 5.9, -.35), (_f2 + 2.0, 4.6, -1.1), (_f2 + 4.6, 1.9, -.75), (_f2 + 6.9, .95, -.1)]


def _toilet():
    china, water = mc("quartz_block"), mc("light_blue_concrete")
    out = [(mc("smooth_quartz"), 0, 0, 0, 14, 0, 19), *[(mc("light_blue_terracotta"), x, 0, z, x, 0, z) for x in range(15) for z in range(6, 20) if (x + z) % 2],
           (PATHWAY, 1, 0, 0, 1, 0, 16), *pool(7, 10)]
    rows = {}
    for x in range(0, 15):
        for z in range(5, 17):
            r = math.hypot(x + .5 - FX, z + .5 - FZ)
            for y in range(1, 11):
                top = y + 1
                bowl = r <= 6.35 and top <= max(5.0, r + 4.3) and top > r + 2.0 and top <= 10
                rim = 5.25 < r <= 6.4 and y in (9, 10)
                foot = r <= (3.4 if y == 1 else 2.7) and top <= 5
                if rim or bowl or foot:
                    b = mc("white_wool") if rim and y == 10 else water if bowl and r < 3.4 and top > r + 3.2 else china
                    rows.setdefault((b, y, z), []).append(x)
    for (b, y, z), xs in sorted(rows.items(), key=str):
        a = xs[0]
        for p, q in zip(xs, xs[1:] + [None]):
            if q != p + 1:
                out.append((b, a, y, z, p, y, z))
                a = q
    # the tank, its lid's rim, the golden handle, and the seat's lid standing up against it
    out += [(china, 1, 1, 17, 13, FT - 1, 19), (mc("smooth_quartz"), 1, FT - 1, 17, 13, FT - 1, 19), (mc("gold_block"), 3, FT - 3, 16, 3, FT - 3, 16), (mc("gold_block"), 4, FT - 3, 16, 5, FT - 3, 16)]
    for y in range(FT, FT + 7):
        w = math.sqrt(max(0, 13.5 - (y - FT - 2.7) ** 2))
        a, b = math.ceil(FX - w - .5), math.floor(FX + w - .5)
        if b >= a:
            out.append((mc("white_wool"), a, y, 18, b, y, 18))
    out += [(ladder("-z"), 1, 1, 16, 1, FT - 1, 16), (facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0)]
    # the drain: through the foot and out at the front
    cells = set()
    pts = CM.build_path([{"kind": "plan", "segs": FLUSH, "h": FLUSH_H}])
    s0 = pts[-1]["s"] - 13.0
    for q in pts[::6]:
        x, y, z = q["p"]
        if q["s"] > s0 or z > 15:
            for dx in (-.8, 0, .8):
                for h in (0.0, .9, 1.7):
                    for dz in (-.4, .4):
                        c = (math.floor(x + dx), math.floor(y + h), math.floor(z + dz))
                        if c[1] >= 1 and z < 16.9 and c[2] < 17 and (q["s"] > s0 and (math.hypot(x - FX, z - FZ) < 2.6 or z < FZ) or z > 15):
                            cells.add(c)
        elif z < 16.9:
            for h in (.05, .9, 1.4):
                for dx in (-.36, .36):
                    for dz in (-.36, .36):
                        cells.add((math.floor(x + dx), math.floor(y + h), math.floor(z + dz)))
    return out + merge_air(cells)


def _flush_kind(n, u, f):
    return "open" if u < .87 else "hoop" if n % 4 == 0 else "full"


add("big_flush", "The Big Flush", 5200, (15, 20), _toilet(),
    "The world's biggest toilet! Climb up to the tank, slide into the bowl, whirl round and round and round... and FLUUUSH, down the drain you go. "
    "Everybody giggles. Please wash your hands afterwards.",
    icon(["....WWWWWW......", "...WWWWWWWW.....", "...WWWWWWWW.....", "...WWWWWWWW.....", "..QQQQQQQQQQ....", "..QYYQQQQQQQ....", "..QQQQQQQQQQ....", ".WWWWWWWWWWWW...",
          "WbbbbbbbbbbbbW..", "WbwwwwbbbwwbbW..", ".QbbbwwwwbbbQ...", "..QQbbwwbbQQ....", "...QQQQQQQQ.....", "....QQbbQQ......", "...QQQbbQQQ.....", "..bbbwbbbbbw...."],
         {"W": "ffffff", "Q": "dfe6ea", "Y": "ffcf3a", "b": "3fa8e8", "w": "c8f0ff"}),
    {"main": {"segs": FLUSH, "h": FLUSH_H, "origin": (FX, 12.5, 6.5), "posts": 0, "floor": FT,
              "look": {"colour": lambda n, u: (hexc("6fd0f8" if n % 2 else "4fbcf0"), hexc("8fdcff" if u < .87 else "f4f8fa")), "kind": _flush_kind},
              "phys": {"VMAX": 8.0, "VMIN": 5.0, "V0": 1.5}, "start": [FX + 3.5, FX + 4.9, 17.0, 18.0], "yaw": 180, "queue": [[2.5, 1, .5], [.5, 1, 1.5], [3.5, 1, .5]],
              "in": [[1.5, 1, .5, "walk", "WALK"], [1.5, 1, 16.4, "walk", "WALK"], [1.5, FT, 16.4, "climb", "TUBE_CLIMB"], [1.5, FT, 17.5, "walk", "WALK"],
                     [2.5, FT, 19.4, "walk", "WALK"], [11.7, FT, 19.4, "walk", "WALK"], [11.7, FT, 18.0, "walk", "WALK"]],
              "say": "§bGeronimoooo!§r §7(sneak to get off)",
              "cues": [(.12, {"s": ["bucket.empty_water", .6, 1.0], "t": "§bRound and round..."}), (.45, {"s": ["cauldron.fillwater", .6, 1.0], "a": "§b...and round and round and round..."}),
                       (.8, {"s": ["cauldron.takewater", .5, 1.0], "t": "§b§lFLUUUSH!"}), (.86, {"s": ["random.burp", .5, 1.0]})]}},
    high=FT + 7, stars=6, ticket=8, fun=26, cap=5, time=(24, 36), enter=(1, -1))

# ================================================================ 7. the Double Twister Tubes (18 x 17)
DR, DX, DZ, DT = 4.3, 6.5, 10.5, 21
_d1 = 5 * PI * DR
_dh = [(0.0, DT, -.2), (_d1, 4.0, -.26)]
_dl = _d1 + DZ - END_Z
_dr2 = 2.2
_dm = _d1 + PI * _dr2
add("twin_tubes", "Double Twister Tubes", 9500, (18, 17), [
    (QUARTZ, 0, 0, 0, 17, 0, 16), (PATHWAY, 6, 0, 0, 6, 0, 8), *pool(1, 3), *pool(14, 16),
    *tower(6, 10, DT, [mc("purple_concrete"), mc("magenta_concrete"), WHITE], (mc("purple_wool"), mc("white_wool")), 2),
    (AIR, 7, DT, 9, 7, DT + 1, 9), (AIR, 5, DT, 11, 5, DT + 1, 11), (WHITE, 8, DT - 1, 9, 11, DT - 1, 10), (WHITE, 1, DT - 1, 10, 4, DT - 1, 11),
    (facing(SIGN_ID, "-z"), 8, 1, 0, 8, 1, 0)],
    "TWO long tubes, a pink one and a green one, wound round each other like a twisty straw. Up there they start back to back, and they splash down side "
    "by side. Climb the ladder and pick your colour!",
    icon(["......VWVW......", "......P..P......", "..pppPTTTTggg...", ".pp...TTTT..gg..", ".gpp..TTTT.ppg..", ".gggppggggppg...", "..pppggggggpp...", ".pp...TTTT..pp..",
          ".gpp..TTTT.ggp..", ".gggppggggppg...", "..pppggggggpp...", ".pp...TTTT..ggg.", ".pp...TTTT....g.", ".pp...TTTT...gg.", "QppQQQTTTTQQQggQ", "QbbQQQQQQQQQQbbQ"],
         {"V": "8a3fd0", "W": "fbfbf4", "P": "d8c48a", "T": "c86fe8", "p": "ff5fa8", "g": "5fd86a", "Q": "f4f1e6", "b": "3fa8e8"}),
    {"pink": {"segs": halves(DX, DZ, 5, DR) + [("line", (DX - DR, DZ), (DX - DR, END_Z))], "h": _dh + [(_dl, .95, -.1)], "origin": (6.5, 24.5, 4.5), "posts": 11.0, "floor": DT,
              "look": {"colour": lambda n, u: (hexc("ffffff" if n % 6 == 0 else "ff5fa8"),) * 2, "kind": windows}, "phys": {"VMAX": 9.0},
              "start": [10.0, 11.6, 9.2, 10.9], "yaw": 0, "queue": [[5.5, 1, .5], [5.5, 1, 1.6]], "in": go_in(6, 6, 10, DT, [7.5, DT, 9.6], [10.7, DT, 9.8]),
              "say": "§dWHEEEEEE!§r §7(sneak to get off)", "cues": [(.5, {"s": ["note.chime", 1.2, .8]}), (.55, {"s": ["note.chime", 1.5, .8]})]},
     "green": {"segs": halves(DX, DZ, 5, DR, PI) + [("arc", (DX + DR + _dr2, DZ), _dr2, PI, 0.0), ("line", (DX + DR + 2 * _dr2, DZ), (DX + DR + 2 * _dr2, END_Z))],
               "h": _dh + [(_dm, 2.55, -.2), (_dm + DZ - END_Z, .95, -.2)], "origin": (6.5, 24.5, 5.5), "posts": 11.0, "floor": DT,
               "look": {"colour": lambda n, u: (hexc("ffffff" if n % 6 == 0 else "4fcf5a"),) * 2, "kind": windows}, "phys": {"VMAX": 9.0},
               "start": [1.4, 3.0, 10.1, 11.8], "yaw": 180, "queue": [[7.5, 1, .5], [7.5, 1, 1.6]], "in": go_in(6, 6, 10, DT, [5.5, DT, 11.4], [2.3, DT, 11.2]),
               "say": "§aWHEEEEEE!§r §7(sneak to get off)", "cues": [(.5, {"s": ["note.chime", 1.2, .8]}), (.55, {"s": ["note.chime", 1.5, .8]})]}},
    high=DT + 4, stars=9, ticket=9, fun=31, cap=8, time=(24, 36), enter=(6, -1), keep_off=lambda x, z: z < 5.6 or 5.3 < x < 7.7)

# ================================================================ 8. the Black Hole (17 x 19): a funnel, wide at the top
HX, HZ, HT = 8.0, 11.5, 19
_hr, _hl = [6.5, 5.0, 4.0, 3.0], [6.5, 5.5, 4.5, 3.5]
HOLE = [("line", (HX + 6.5, 7.2), (HX + 6.5, HZ))]
_ends = [6.5, -6.5, 5.0, -5.5, 4.0, -4.5, 3.0, -3.5]
for _i, (_a, _b) in enumerate(zip(_ends, _ends[1:])):
    HOLE.append(("arc", (HX + (_a + _b) / 2, HZ), abs(_a - _b) / 2, _i * PI, (_i + 1) * PI))
HOLE.append(("line", (HX - 3.5, HZ), (HX - 3.5, END_Z)))
_h1 = HZ - 7.2 + PI * sum(abs(a - b) / 2 for a, b in zip(_ends, _ends[1:]))


def _stars(n, u, half):
    """Little lights inside the black pipe (they stand out of its walls a tiny bit)."""
    cs = [hexc(c) for c in ("ffffff", "ffe98a", "9fd8ff", "ff9ff0")]
    out = []
    for i in range(3):
        s, y, z = (-1 if (n * 5 + i * 3) % 7 < 3 else 1), .5 + ((n * 37 + i * 53) % 80) / 100, -half * .7 + ((n * 29 + i * 41) % 90) / 90 * half * 1.3
        x = s * (M.IN - .012)
        out.append((min(x, x + s * .02), y, z, max(x, x + s * .02), y + .07, z + .07, cs[(n + i) % 4]))
    return out


add("black_hole", "Black Hole Slide", 7200, (17, 19), [
    (mc("black_concrete"), 0, 0, 0, 16, 0, 18), *[(mc("purple_concrete"), x, 0, z, x, 0, z) for x, z in ((1, 8), (6, 17), (10, 9), (3, 14), (12, 14), (15, 11), (8, 13), (9, 17), (14, 17))],
    (PATHWAY, 14, 0, 0, 14, 0, 3), *pool(3, 6, mc("purple_concrete"), mc("black_concrete")),
    *tower(14, 5, HT, [mc("black_concrete"), mc("purple_concrete"), mc("black_concrete"), mc("blue_concrete")], (mc("purple_wool"), mc("black_wool"))),
    (WHITE, 14, HT - 1, 7, 14, HT - 1, 7), (mc("sea_lantern"), 13, HT - 1, 4, 13, HT - 1, 4), (mc("sea_lantern"), 15, HT - 1, 4, 15, HT - 1, 4),
    # the planet with a ring in the funnel's middle
    (mc("purple_concrete"), 7, 14, 10, 9, 16, 12), (mc("magenta_concrete"), 7, 15, 10, 9, 15, 12),
    *[(mc("gold_block"), *b) for b in ((6, 15, 9, 10, 15, 9), (6, 15, 13, 10, 15, 13), (6, 15, 10, 6, 15, 12), (10, 15, 10, 10, 15, 12))],
    (mc("light_gray_concrete"), 8, 1, 11, 8, 13, 11), (facing(SIGN_ID, "-z"), 12, 1, 0, 12, 1, 0)],
    "Nobody knows what is inside a black hole... until now! A pitch-black tube full of little stars winds round a purple planet, tighter and tighter and "
    "tighter. Hold on to your swimsuit!",
    icon(["..kkkkkkkkkkkk..", ".kksskkkkkkskkk.", "kk............kk", "kkkkskkkkkskkkk.", "..kk..PPPP..kk..", "..kskkMMMMkkkk..", ".YYYYYYYYYYYYYY.", "...kk.MMMM.kk...",
          "...kkskPPkskk...", "....kk.LL.kk....", "....kkskkkkk....", ".....kkLLkk.....", ".....kkkskk.....", ".....kkLL.......", "ssPPPkkLLssssss.", "PPPbbwbPPPPPPPP."],
         {"k": "23232e", "s": "ffffff", "P": "8a3fd0", "M": "d84fd8", "Y": "ffcf3a", "L": "8a939c", "b": "6a4fe0", "w": "ffffff"}),
    {"main": {"segs": HOLE, "h": [(0.0, HT, -.12), (_h1 - 30, 7.6, -.17), (_h1, 2.5, -.19), (_h1 + HZ - END_Z, .95, -.15)], "origin": (8.5, 21.5, 8.5), "posts": 12.0, "floor": HT,
              "look": {"colour": lambda n, u: ((hexc("ff5ff0") if n == 0 else hexc("5a3fb0") if n % 8 == 0 else hexc("1c1a2c" if n % 2 else "161424")),) * 2,
                       "kind": lambda n, u, f: "hoop" if n % 8 == 0 else "full", "dots": _stars},
              "phys": {"VMAX": 9.5, "VMIN": 3.0, "F": .7}, "start": [13.8, 15.2, 6.6, 8.0], "yaw": 0, "queue": [[13.5, 1, .5], [15.5, 1, .5]], "in": go_in(14, 14, 5, HT, [14.5, HT, 6.9]),
              "say": "§5Three... two... one...§r §7(sneak to get off)",
              "cues": [(.02, {"s": ["portal.travel", 1.6, .25], "t": "§5Into the black hole!"}), (.3, {"s": ["note.chime", .8, .8], "a": "§d* §fTwinkle, twinkle §d*"}),
                       (.6, {"s": ["note.chime", 1.2, .8], "a": "§bA star waves at you."}), (.9, {"s": ["random.explode", 1.6, .4], "t": "§e§lWHOOOSH!"})]}},
    high=HT + 4, stars=7, ticket=8, fun=28, cap=6, time=(26, 40), enter=(14, -1), post=hexc("5a3fb0"))

# ================================================================ 9. the Shark Tank Tube (11 x 23)
GLASS = mc("glass")
add("shark_tube", "Shark Tank Tube", 8200, (11, 23), [
    (mc("prismarine"), 0, 0, 0, 10, 0, 22), (PATHWAY, 0, 0, 0, 0, 0, 21), *pool(4, 6),
    # the tank: sand, water, glass all round; a glass tunnel through the middle of it
    (mc("smooth_sandstone"), 1, 1, 6, 9, 1, 16), (GLASS, 1, 2, 6, 9, 9, 16), (WATER, 2, 2, 7, 8, 8, 15), (AIR, 2, 9, 7, 8, 9, 15),
    (mc("dark_prismarine"), 1, 9, 6, 9, 9, 6), (mc("dark_prismarine"), 1, 9, 16, 9, 9, 16), (mc("dark_prismarine"), 1, 9, 7, 1, 9, 15), (mc("dark_prismarine"), 9, 9, 7, 9, 9, 15),
    (GLASS, 4, 2, 6, 6, 5, 16), (mc("sea_lantern"), 5, 2, 7, 5, 2, 7), (mc("sea_lantern"), 5, 2, 11, 5, 2, 11), (mc("sea_lantern"), 5, 2, 15, 5, 2, 15), (AIR, 5, 3, 6, 5, 4, 16), (AIR, 5, 5, 16, 5, 5, 16),
    *[(mc(c), x, 2, z, x, 2, z) for c, x, z in (("tube_coral_block", 2, 8), ("fire_coral_block", 8, 9), ("horn_coral_block", 3, 13), ("bubble_coral_block", 8, 14), ("brain_coral_block", 2, 15))],
    (mc("fire_coral_block"), 2, 3, 15, 2, 3, 15),
    # the tower behind it, its ladder on the side
    *[(mc("cyan_concrete") if y % 3 else WHITE, 4, y, 20, 6, y, 22) for y in range(1, 9)], (ladder("-x"), 3, 1, 21, 3, 8, 21),
    (WHITE, 4, 8, 19, 6, 8, 19), *[(FENCE, x, 9, 22, x, 9, 22) for x in (4, 5, 6)], *[(FENCE, 6, 9, z, 6, 9, z) for z in (20, 21)], *[(FENCE, x, 9, z, x, 10, z) for x in (4, 6) for z in (20, 22)],
    *[(mc("cyan_wool" if (x + z) % 2 else "white_wool"), x, 11, z, x, 11, z) for x in range(4, 7) for z in range(20, 23)], (facing(SIGN_ID, "-z"), 2, 1, 0, 2, 1, 0)],
    "Whoosh down... and straight through a tank full of water, in a glass tunnel! Sally the shark and her friends swim all round you. She has already "
    "had lunch. Look up, look left, look right!",
    icon(["................", "...........CWC..", "...........P.P..", "...........CCC..", ".........yyWWW..", "DDDDDDDDyy.CCC..", "GbbbbbbyyG.CCC..", "GbggbbbbbG.WWW..",
          "GggggggbbG.CCC..", "GbbggbKbbG.CCC..", "WWWWWWWWWyyWWW..", "WRwBBwBBwyyCCC..", "WWWWWWWWWW.CCC..", "GbobbbbybG.WWW..", "GssssssssG.CCC..", "PPPPPPPPPPPPPPP."],
         {"C": "2fb5c0", "W": "e8f6fa", "P": "d8c48a", "y": "ffd23f", "D": "2f6a60", "G": "bfe8f4", "b": "2f8ff0", "g": "6f8fae", "K": "23232e", "R": "e8463c", "w": "f0d0b0", "B": "3f58c8", "o": "ff8a2a", "s": "ecd9a0"}),
    {"main": {"segs": [("line", (5.5, 19.8), (5.5, END_Z))], "h": [(0.0, 9.0, -.8), (1.2, 7.3, -2.2), (2.4, 4.6, -1.6), (3.1, 3.75, -.5), (4.2, 3.5, -.06), (14.2, 3.02, -.08), (15.2, .95, -.9)],
              "origin": (5.5, 12.5, 17.8), "posts": 0, "floor": 9,
              "look": {"colour": stripe("ffd23f", "ffb52f"), "kind": lambda n, u, f: "open" if 6.0 < f["p"][2] < 17.0 else windows(n, u, f)},
              "phys": {"VMAX": 5.0, "VMIN": 2.6, "F": 3.0}, "start": [4.6, 6.4, 19.4, 20.4], "yaw": 180, "queue": [[1.5, 1, .5], [.5, 1, 1.6], [.5, 1, 2.8]],
              "in": [[.5, 1, .5, "walk", "WALK"], [.5, 1, 21.5, "walk", "WALK"], [3.3, 1, 21.5, "walk", "WALK"], [3.3, 9, 21.5, "climb", "TUBE_CLIMB"], [5.4, 9, 21.4, "walk", "WALK"],
                     [5.5, 9, 20.3, "walk", "WALK"]],
              "say": "§bHold your breath!§r §7(sneak to get off)",
              "cues": [(.24, {"s": ["ambient.underwater.enter", 1.0, .8], "t": "§bUnder the water!"}), (.5, {"s": ["random.pop", .6, .8], "a": "§bSally the shark smiles at you. §7(Lots of teeth!)"})]}},
    high=12, stars=8, ticket=8, fun=27, cap=5, time=(18, 28), enter=(0, -1),
    extra=[("tube_sharks", (5.5, 10.5, 11.0), 0, ("Sally the Shark", None, {}))])

THINGS = [v["thing"] for v in T.values()]


# ================================================================ paths, checks
_CACHE = {}


def path(key, k):
    if ("p", key, k) not in _CACHE:
        L = T[key]["lanes"][k]
        _CACHE["p", key, k] = CM.build_path([{"kind": "plan", "segs": L["segs"], "h": L["h"]}])
    return _CACHE["p", key, k]


def flat_len(segs):
    from ocean import rides_plan as RP
    return RP.line_length(segs)


def track(key, k):
    if ("t", key, k) not in _CACHE:
        L = T[key]["lanes"][k]
        n = flat_len(L["segs"])
        assert abs(L["h"][-1][0] - n) < .1, (key, k, "the heights end at", L["h"][-1][0], "the way at", n)
        (x0, z0) = L["segs"][-1][2]
        chute = {"line": L["segs"] + [("line", (x0, z0), (x0, POOL_Z))], "chute_len": n, "H": SM.hermite(L["h"]), "water_top": WATER_TOP}
        pts, speeds, hit = SM.slide_track(chute, {**PHYS, **L["phys"]})
        _CACHE["t", key, k] = {"pts": pts, "speeds": speeds, "hit": hit}
    return _CACHE["t", key, k]


def check():
    bad = []
    for key, V in T.items():
        t, solid = V["thing"], solid_of(V["thing"]["_blocks"])
        w, d = t["size"]
        for k, L in V["lanes"].items():
            pts = track(key, k)["pts"]
            say = lambda *a: bad.append((key, k, *a))
            if max(math.dist(a, b) for a, b in zip(pts, pts[1:])) > .62:
                say("too fast")
            up = [i for i, (a, b) in enumerate(zip(pts, pts[1:])) if b[1] > a[1] + 1e-6]
            if up:
                say("goes up at", pts[up[0]])
            if not (pts[-1][1] < WATER_TOP and 1.2 < pts[-1][2] < 3.6):
                say("ends", pts[-1])
            hits = {}
            for i, (x, y, z) in enumerate(pts):
                if not (.35 <= x <= w - .35 and z <= d - .35):
                    say("leaves its box", x, z)
                    break
                for h in (.1, .7, 1.2):
                    for a in (-.3, .3):
                        for b in (-.3, .3):
                            c = (math.floor(x + a), math.floor(y + h), math.floor(z + b))
                            if c in solid and c[1] > 0 and i > 4 and not (i < 14 and c[1] < L["floor"]):      # (at first you still sit on the landing)
                                hits.setdefault(c, (i, solid[c]))
            if hits:
                say("a rider hits", len(hits), sorted(hits.items(), key=lambda q: q[1])[:3])
        lines = {k: [CM.frame_at(path(key, k), i * .25)["p"] for i in range(int(path(key, k)[-1]["s"] / .25))] for k in V["lanes"]}
        for k in lines:
            near = [(round(abs(p[1] - q[1]), 2), [round(v, 1) for v in p]) for m in lines for i, p in enumerate(lines[k]) for j, q in enumerate(lines[m])
                    if (k != m or j - i > 16) and (p[0] - q[0]) ** 2 + (p[2] - q[2]) ** 2 < (2 * M.OUT - .05 if key != "racing_tubes" else 1.6) ** 2 and abs(p[1] - q[1]) < M.HI + 2 * M.TH
                    and not (key == "big_flush")]
            if near:
                bad.append((key, k, "tubes touch", len(near), min(near)))
            # nothing hangs low over the way in
            for a, b in zip(V["lanes"][k]["in"], V["lanes"][k]["in"][1:]):
                if a[1] == 1 and b[1] == 1:
                    for x, y, z in (p for ln in lines.values() for p in ln):
                        lo, hi = sorted((a[0], b[0])), sorted((a[2], b[2]))
                        if lo[0] - .9 < x < lo[1] + .9 and hi[0] - .9 < z < hi[1] + .5 and y < 3.0:
                            bad.append((key, k, "over the way in", [round(v, 1) for v in (x, y, z)]))
                            break
    assert not bad, "\n".join(map(str, bad))


# ================================================================ the models
def lane_bones(key, k):
    V = T[key]
    L, p = V["lanes"][k], path(key, k)
    bones = M.tube_bones(p, L["look"])
    paths = {m: path(key, m) for m in V["lanes"]}
    if L["posts"]:
        solid = {c for c in solid_of(V["thing"]["_blocks"]) if c[1] > 0}
        bones.append({"name": "posts", "parent": None, "pivot": (0, 0, 0), "rot": (0, 0, 0), "boxes": M.posts(paths, k, L["posts"], V["post"], solid, V["keep_off"])})
    if L.get("head"):
        bones.append(M.at_end(p, L["head"]()))
    return bones


EXTRA_ANIM = {
    "sewer_gator": {"head": {"rotation": ["-26 * math.pow(math.max(0, math.sin(q.life_time * 140)), 2)", 0, 0]}, "jaw": {"rotation": ["7 * math.pow(math.max(0, math.sin(q.life_time * 140)), 2)", 0, 0]},
                    "body": {"position": [0, "math.sin(q.life_time * 90) * 0.6", 0]}},
    "sewer_rat_a": {"body": {"rotation": [0, "math.sin(q.life_time * 80) * 8", 0]}, "food": {"position": [0, "math.abs(math.sin(q.life_time * 400)) * 1.6", 0]}},
    "tube_sharks": {n: {"rotation": [0, f"q.life_time * {v} + {a}", 0], "position": [0, f"{base} + math.abs(math.sin(q.life_time * {v} + {a})) * {lift} * 16", 0]}
                    for n, v, a, base, lift in (("shark", 34, 0, -96, 2.6), ("f0", -52, 80, -104, 3.4), ("f1", 45, 200, -88, 2.3), ("f2", -40, 300, -92, 2.6))},
}
EXTRA_ANIM["sewer_rat_b"] = EXTRA_ANIM["sewer_rat_a"]


def build(pack):
    check()
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    pal, made, sizes, plain = SM.Palette(), [], {}, "controller.render.park.tubes"
    for key, V in T.items():
        for k, L in V["lanes"].items():
            made.append((f"{key}_{k}", V["thing"]["name"], lane_bones(key, k), L["origin"], None))
        for ident, at, _, (name, bones, _) in V["extra"]:
            made.append((ident, name, (bones or M.sharks)(), (0, 0, 0), EXTRA_ANIM[ident]))
    models = []
    for ident, name, bones, origin, anim in made:                   # (twice: the picture's size is only known when every colour is in it)
        M.model(f"geometry.park.{ident}", bones, pal, origin)
    for ident, name, bones, origin, anim in made:
        geo, n = M.model(f"geometry.park.{ident}", bones, pal, origin)
        if anim:                                                    # (its parts move about: always draw it when it may be in sight)
            geo["minecraft:geometry"][0]["description"].update(visible_bounds_width=14, visible_bounds_height=24, visible_bounds_offset=[0, 0, 0])
        sizes[ident] = n
        pack.json(pack.rp / f"models/entity/{ident}.geo.json", geo)
        pack.json(pack.bp / f"entities/{ident}.json", SL._mob(f"park:{ident}", (.1, .1)))
        client = CO._client(f"park:{ident}", {"default": "textures/park/entity/tubes"}, f"geometry.park.{ident}", plain,
                            anims={"move": f"animation.park.{ident}"} if anim else None, scripts={"animate": ["move"]} if anim else None)
        pack.json(pack.rp / f"entity/{ident}.entity.json", client)
        pack.lang(f"entity.park:{ident}.name", name)
        if anim:
            pack.json(pack.rp / f"animations/{ident}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.park.{ident}": {"loop": True, "bones": anim}}})
    pal.image().save(folder / "tubes.png")
    pack.json(pack.rp / "render_controllers/tubes.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        plain: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    print("tubes: model boxes", sizes)


# ================================================================ the table for the script
def table_js():
    check()
    out = {}
    for key, V in T.items():
        w, d = V["thing"]["size"]
        lanes = out[key] = {}
        ex = V["thing"]["enter"][0] + .5
        for k, L in V["lanes"].items():
            tr = track(key, k)
            n = len(tr["pts"])
            x, f = tr["pts"][-1][0], L["floor"]
            cues = {str(max(2, round(u * n))): c for u, c in L["cues"]}
            lanes[k] = {"queue": L["queue"], "in": L["in"], "wait_yaw": L["yaw"],
                        "out": [[x, .35, 1.4, "swim", "SWIM"], [x, 1, .5, "walk", "WALK"], [ex, 1, .5, "walk", "WALK"]],
                        "start": [*L["start"], f - .6, f + .9], "box": [0, w, 0, d], "say": L["say"], "cues": cues, "lean": bool(L.get("lean")),
                        "track": tr["pts"], "hit": tr["hit"], "land": tr["pts"][-1], "ticks": n}
    numbers = {"CLIMB": 4.0, "RACE": 50}        # how fast guests climb these ladders; tubes started within so many ticks race each other
    return ("// MADE BY tools/make_park.py from tools/park/things/tubes.py - change it there, not here.\n"
            f"export const TUBE = {json.dumps(numbers)};\n"
            f"export const LANES = {json.dumps(out, separators=(',', ':'), ensure_ascii=True)};\n")
