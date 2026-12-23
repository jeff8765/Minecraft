"""The Giant Slide Tower: a very tall tower of coloured slats with FOUR water slides, after a photo in the son's school
magazine (the Icarus slide tower at Mt. Olympus Water & Theme Park in Wisconsin; asked for 2026-12-21).

    sun    from the very top (28 blocks up): orange turning to yellow, twice round the tower, once more in a wide
           loop, then out at the front into the left pool
    drop   blue, from the middle floor: almost straight down into the right pool
    left, right   teal, from the lowest floor: a loop out to each side, then into the pools

Each slide is a lane played by the "slide" brain of scripts/brains/slides.js; brains/tower.js picks a lane for each guest.
A player climbs the ladder and steps onto any of the four. How a thing is written: tools/park/plan.py.
"""
import json
import math

from .. import coasters_models as CM
from .. import slides_models as SM
from .. import thrill_models as TM
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID
from ..plan import AIR, WATER, facing, ladder, thing
from . import coasters as CO
from . import slides as SL

BRAINS = ["brains/tower.js"]
IDS = {"sun_a": "park:tower_sun_a", "sun_b": "park:tower_sun_b", "drop": "park:tower_drop", "left": "park:tower_left",
       "right": "park:tower_right"}
W, D, HIGH = 31, 22, 35
CX, CZ = 15.5, 14.5                 # the middle of the tower (its 5 x 5: x 13..17, z 12..16)
LOW, MID, TOP = 9, 14, 28           # where you stand on its three floors
PI = math.pi
WATER_TOP = SL.WATER_TOP
END_Z, POOL_Z = 4.6, 1.45           # a chute ends over the pool; a rider stops before its front wall

# ---------------------------------------------------------------- the four slides
R1, R2 = 4.3, 6.5
RM = (R1 + R2) / 2
_two = 4 * PI * R1
SUN = [("arc", (CX, CZ), R1, 0.0, 4 * PI), ("arc", (CX + R1 - RM, CZ), RM, 0.0, PI), ("arc", (CX, CZ), R2, PI, 2 * PI),
       ("arc", (CX + R2 - RM, CZ), RM, 0.0, PI), ("line", (CX - R1, CZ), (CX - R1, END_Z))]
_s = [_two, _two + PI * RM, _two + PI * (RM + R2), _two + PI * (2 * RM + R2)]
SUN_L = _s[3] + CZ - END_Z
SUN_H = [(0.0, TOP, -0.17), (_s[0], 18.4, -0.18), (_s[1], 15.3, -0.18), (_s[2], 11.6, -0.26), (_s[3], 5.4, -0.44), (SUN_L, 0.95, 0.0)]

DROP_X = 17.5
DROP = [("line", (DROP_X, 11.5), (DROP_X, END_Z))]
DROP_L = 11.5 - END_Z
DROP_H = [(0.0, MID, -0.5), (1.2, 12.4, -2.2), (3.2, 7.8, -2.4), (5.0, 3.3, -2.0), (DROP_L, 0.95, 0.0)]

LC, LR = (5.5, 11.5), 3.0
SIDE = [("line", (13.0, CZ), (LC[0], CZ)), ("arc", LC, LR, PI / 2, 3 * PI), ("line", (LC[0] - LR, LC[1]), (LC[0] - LR, END_Z))]
SIDE_B = 13.0 - LC[0] + 2.5 * PI * LR
SIDE_L = SIDE_B + LC[1] - END_Z
SIDE_H = [(0.0, LOW, -0.2), (SIDE_B, 2.5, -0.25), (SIDE_L, 0.95, 0.0)]


def mirror(segs):
    m = lambda p: (W - p[0], p[1])
    return [("line", m(s[1]), m(s[2])) if s[0] == "line" else ("arc", m(s[1]), s[2], PI - s[3], PI - s[4]) for s in segs]


SUN_COL = [hexc(c) for c in ("ff5a1f", "ff7420", "ff8f22", "ffa824", "ffc02a", "ffd23f")]


def _sun(kind, s, tags):
    c = SUN_COL[min(5, int(6 * s / SUN_L))]
    return SM.shade(c, -26) if kind == "wall" or int(s) % 6 == 5 else c       # (a darker ring at every joint)


def _plain(a, wall):
    return lambda kind, s, tags: hexc(wall) if kind == "wall" or int(s) % 6 == 5 else hexc(a)


_LOOK = {"hw": 0.62, "th": 0.19, "rw": 0.13, "rh": 0.45, "post_size": 2, "post_colour": hexc("8a939c"), "ground": 1.0}
LANES = {
    "sun": {"segs": SUN, "h": SUN_H, "L": SUN_L, "colour": _sun, "origin": (15.5, 30.5, 10.5), "posts": 9.0, "floor": TOP,
            "phys": {"VMAX": 9.0},
            "off": [[16.6, TOP, 14.5, "walk", "WALK"], [19.8, TOP, 14.3, "walk", "WALK"]], "wait_yaw": 0,
            "start": [19.0, 20.6, 13.0, 15.0]},
    "drop": {"segs": DROP, "h": DROP_H, "L": DROP_L, "colour": _plain("2f6fe0", "1f4fb0"), "origin": (17.5, 15.5, 9.5), "posts": 0, "floor": MID,
             "phys": {"VMAX": 11.0, "WATER_F": 12.0},
             "off": [[16.5, MID, 13.5, "walk", "WALK"], [16.5, MID, 11.6, "walk", "WALK"], [17.4, MID, 11.6, "walk", "WALK"]], "wait_yaw": 180,
             "start": [16.6, 18.2, 11.0, 12.0]},
    "left": {"segs": SIDE, "h": SIDE_H, "L": SIDE_L, "colour": _plain("2fb5b0", "1d8486"), "origin": (5.5, 9.5, 10.5), "posts": 5.0, "floor": LOW,
             "phys": {}, "off": [[13.3, LOW, 14.5, "walk", "WALK"]], "wait_yaw": 90, "start": [12.2, 13.6, 14.0, 15.0]},
    "right": {"segs": mirror(SIDE), "h": SIDE_H, "L": SIDE_L, "colour": _plain("2fb5b0", "1d8486"), "origin": (25.5, 9.5, 10.5), "posts": 5.0, "floor": LOW,
              "phys": {}, "off": [[17.7, LOW, 14.5, "walk", "WALK"]], "wait_yaw": -90, "start": [17.4, 18.8, 14.0, 15.0]},
}
_CACHE = {}


def path(k):
    """The chute's centre line. No post stands where guests walk (x 13.5 .. 17.5 in front of the tower)."""
    if ("p", k) not in _CACHE:
        p = CM.build_path([{"kind": "plan", "segs": LANES[k]["segs"], "h": LANES[k]["h"]}])
        for q in p:
            x, _, z = q["p"]
            if 12.6 < x < 18.4 or z < 6:
                q["tags"] = q["tags"] | {"noposts"}
        _CACHE["p", k] = p
    return _CACHE["p", k]


def spec(k):
    L = LANES[k]
    return {**_LOOK, "colour": L["colour"], "origin": L["origin"], "post_gap": L["posts"],
            "split": lambda x, y, z: 0 if y >= 17 else 1}


def track(k):
    if ("t", k) not in _CACHE:
        L = LANES[k]
        (x0, z0) = L["segs"][-1][2]
        chute = {"line": L["segs"] + [("line", (x0, z0), (x0, POOL_Z))], "chute_len": L["L"], "H": SM.hermite(L["h"]), "water_top": WATER_TOP}
        pts, speeds, hit = SM.slide_track(chute, {**CO.SPIRAL_PHYS, "SINK_LEN": 1.0, **L["phys"]})
        _CACHE["t", k] = {"pts": pts, "speeds": speeds, "hit": hit}
    return _CACHE["t", k]


# ---------------------------------------------------------------- the tower (31 x 22)
WHITE, FLOOR = "minecraft:white_concrete", "minecraft:light_blue_concrete"
STEEL = "minecraft:light_gray_concrete"
BANDS = [(10, "minecraft:blue_concrete"), (16, "minecraft:red_concrete"), (22, "minecraft:orange_concrete"), (99, "minecraft:yellow_concrete")]
band = lambda y: next(b for top, b in BANDS if y <= top)
BIRD = ["#...#", "##.##", "#####", ".###.", "..#..", ".#.#."]       # from y 31 down, on the front


def _blocks():
    out = [("minecraft:smooth_quartz", 0, 0, 0, W - 1, 0, D - 1),
           ("minecraft:cyan_terracotta", 14, 0, 0, 16, 0, 11),
           (FLOOR, 5, 0, 10, 6, 0, 12), (FLOOR, 24, 0, 10, 25, 0, 12)]
    # two splash pools along the front, two deep
    for x0, x1 in ((1, 12), (18, 29)):
        out += [(WHITE, x0 - 1, -1, 0, x1 + 1, -1, 5), (FLOOR, x0, -2, 1, x1, -2, 4), (WATER, x0, -1, 1, x1, 0, 4)]
    out += [(FLOOR, 17, -2, 1, 17, -2, 4), (WHITE, 16, -1, 0, 16, -1, 5), (WATER, 17, -1, 1, 17, 0, 4), (WHITE, 16, -2, 1, 16, -2, 4)]
    # the tower: four posts, a core with the ladder on it, slats of colour with gaps between
    for x in (13, 17):
        for z in (12, 16):
            out.append((STEEL, x, 1, z, x, 33, z))
    for y in range(3, 32):
        c = band(y)
        if y % 2 == 0:
            continue
        a, b = (13, 15) if y % 4 == 1 else (15, 17)
        out += [(c, a, y, 12, b, y, 12), (c, 30 - b, y, 16, 30 - a, y, 16)]
        a, b = (12, 14) if y % 4 == 1 else (14, 16)
        out += [(c, 13, y, a, 13, y, b), (c, 17, y, 28 - b, 17, y, 28 - a)]
    # three floors, a rail round the top one
    for y in (LOW, MID, TOP):
        out.append((WHITE, 14, y - 1, 13, 16, y - 1, 15))
    for x0, z0, x1, z1 in ((14, 12, 16, 12), (14, 16, 16, 16), (13, 13, 13, 15), (17, 13, 17, 13), (17, 15, 17, 15)):
        out.append((band(TOP), x0, TOP, z0, x1, TOP, z1))
    # the ways out onto the slides, each with a landing
    out += [(AIR, 17, TOP, 14, 17, TOP + 2, 14), (WHITE, 17, TOP - 1, 13, 20, TOP - 1, 14), (AIR, 18, TOP, 13, 20, TOP + 3, 15),
            ("minecraft:birch_fence", 18, TOP, 12, 20, TOP, 12), (WHITE, 18, TOP - 1, 12, 20, TOP - 1, 12),
            (AIR, 16, MID, 12, 16, MID + 2, 12), (WHITE, 16, MID - 1, 11, 16, MID - 1, 12), (AIR, 16, MID, 10, 17, MID + 2, 11),
            (STEEL, 17, 1, 12, 17, 33, 12),
            (AIR, 13, LOW, 14, 13, LOW + 2, 14), (WHITE, 13, LOW - 1, 14, 13, LOW - 1, 14),
            (AIR, 17, LOW, 14, 17, LOW + 2, 14), (WHITE, 17, LOW - 1, 14, 17, LOW - 1, 14)]
    # the core and its ladder, the door
    out += [(STEEL, 15, 1, 15, 15, TOP - 1, 15), (ladder("-z"), 15, 1, 14, 15, TOP - 1, 14),
            (AIR, 14, 1, 12, 16, 3, 12), ("minecraft:cyan_terracotta", 14, 0, 12, 16, 0, 14)]
    # the big bird on the front, gold on top
    for i, row in enumerate(BIRD):
        for j, ch in enumerate(row):
            out.append(("minecraft:black_concrete" if ch == "#" else "minecraft:yellow_concrete", 13 + j, 32 - i, 12, 13 + j, 32 - i, 12))
    out += [("minecraft:yellow_concrete", 13, 33, 12, 17, 33, 12),
            *[("minecraft:gold_block", x, 34, z, x, 34, z) for x in (13, 17) for z in (12, 16)],
            *[("minecraft:sea_lantern", x, y - 1, 13, x, y - 1, 13) for x in (14,) for y in (LOW, MID, TOP)],
            (facing(SIGN_ID, "-z"), 13, 1, 0, 13, 1, 0)]
    return out


def _icon():
    return outline(grid([
        ".....KYYK.......",
        ".....KKKK..oo...",
        ".....YKKYoo..o..",
        ".....OYYO...oo..",
        "...oooooooo.....",
        "..o..OYOO..o....",
        "...ooooooooo....",
        ".....RORR.......",
        ".yyyyyyyyyyy....",
        "y....RROR...y...",
        ".yyy.BBRB.yyy...",
        "tttt.BRBBb.tttt.",
        "t..t.BBBBb.t..t.",
        ".tt..yBBBb..tt..",
        "wtwwwywwwbwwwtww",
        ".wwwwwwwwwwwwww.",
    ], {"K": "2a2a2e", "Y": "ffd23f", "O": "ff8f22", "R": "d8402c", "B": "3558c8", "o": "ff7420", "y": "ffc02a", "t": "2fb5b0",
        "b": "2f8ff0", "w": "8fd8ff"}))


GIANT_SLIDES = thing(
    "giant_slides", "Giant Slide Tower", "rides", 12000, (W, D), _blocks(),
    "The tallest tower in the park, with FOUR water slides! Whizz round and round from the very top, drop down the steep "
    "blue one, or loop the loop on the teal ones. Climb the ladder and step onto the slide you like best.",
    icon=_icon(), brain="tower", high=HIGH, stars=10, ticket=9, fun=34, cap=10, time=(20, 40), says_key="ride",
    enter=(15, -1), mobs=[{"id": IDS[m], "at": LANES[k]["origin"] if m != "sun_b" else (10.5, 12.5, 7.5), "yaw": 0}
                          for m, k in (("sun_a", "sun"), ("sun_b", "sun"), ("drop", "drop"), ("left", "left"), ("right", "right"))])
THINGS = [GIANT_SLIDES]


# ---------------------------------------------------------------- checks
def solid_blocks():
    out = {}
    for b, x0, y0, z0, x1, y1, z1 in GIANT_SLIDES["_blocks"]:
        i = b if isinstance(b, str) else b["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    out[(x, y, z)] = i
    return {k: v for k, v in out.items() if v not in (AIR, WATER, "minecraft:ladder")}


def check():
    solid = solid_blocks()
    for k, L in LANES.items():
        pts = track(k)["pts"]
        assert max(math.dist(a, b) for a, b in zip(pts, pts[1:])) < 0.62, (k, "too fast")
        assert all(b[1] <= a[1] + 1e-6 for a, b in zip(pts, pts[1:])), (k, "goes up")
        assert pts[-1][1] < WATER_TOP and 1.2 < pts[-1][2] < 3.6, (k, "ends", pts[-1])
        for x, y, z in pts:
            assert 0.6 <= x <= W - 0.6 and z <= D - 0.6, (k, "leaves its box", x, z)
            for h in (0.1, 1.3):
                for a in (-.35, .35):
                    for b in (-.35, .35):
                        c = (math.floor(x + a), math.floor(y + h), math.floor(z + b))
                        assert c not in solid or c[1] <= 0 or y > L["floor"] - 0.3, (k, "a rider hits", c, solid.get(c))
    # riders keep clear of the other chutes (and of the turns above on their own)
    lines = {k: [(i, CM.frame_at(path(k), i * .25)["p"]) for i in range(int(path(k)[-1]["s"] / .25))] for k in LANES}
    for k in LANES:
        for m in LANES:
            for i, p in lines[k]:
                for j, q in lines[m]:
                    if k == m and abs(i - j) < 16:
                        continue
                    if math.hypot(p[0] - q[0], p[2] - q[2]) < 1.25:
                        assert abs(p[1] - q[1]) > 2.2, (k, m, "too close", [round(v, 1) for v in p], [round(v, 1) for v in q])
    # nothing hangs low over the walkway
    for k in LANES:
        for _, (x, y, z) in lines[k]:
            assert not (14.0 < x < 17.0 and z < 12) or y > 3.4, (k, "over the walkway", x, y, z)


# ---------------------------------------------------------------- the models, the table for the script
def build(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    pal, sizes = SM.Palette(), {}
    for m, ident in IDS.items():
        k = m.split("_")[0]
        sp = spec(k)
        if m == "sun_b":
            sp["origin"] = (10.5, 12.5, 7.5)
        short = ident.split(":")[1]
        geo, n = TM.track_model(f"geometry.park.{short}", path(k), sp, pal, part=((m == "sun_b") * 1, 2) if k == "sun" else None)
        sizes[short] = n
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        pack.json(pack.bp / f"entities/{short}.json", SL._mob(ident, (0.1, 0.1)))
        pack.json(pack.rp / f"entity/{short}.entity.json", CO._client(ident, {"default": "textures/park/entity/tower"}, f"geometry.park.{short}",
                                                                      "controller.render.park.tower"))
        pack.lang(f"entity.{ident}.name", "Giant Slide Tower")
    pal.image().save(folder / "tower.png")
    pack.json(pack.rp / "render_controllers/tower.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.park.tower": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    print("tower: model boxes", sizes)


# each lane's guests wait on their own spots along the walkway
QUEUE = {"sun": [[14.5, 1, 1.5], [14.5, 1, 3.0]], "drop": [[16.5, 1, 1.5], [16.5, 1, 3.0]],
         "left": [[14.5, 1, 5.0], [14.5, 1, 6.5]], "right": [[16.5, 1, 5.0], [16.5, 1, 6.5]]}


def table_js():
    check()
    lanes = {}
    for k, L in LANES.items():
        tr = track(k)
        x = tr["pts"][-1][0]
        f = L["floor"]
        lanes[k] = {"queue": QUEUE[k],
                    "in": [[15.5, 1, 0.5, "walk", "WALK"], [15.5, 1, 13.5, "walk", "WALK"], [15.5, 1, 14.3, "walk", "WALK"],
                           [15.5, f, 14.3, "climb", "TOWER_CLIMB"], *L["off"]],
                    "wait_yaw": L["wait_yaw"],
                    "out": [[x, 0.35, 1.4, "swim", "SWIM"], [x, 1, 0.5, "walk", "WALK"], [15.5, 1, 0.5, "walk", "WALK"]],
                    "start": [*L["start"], f - 0.4, f + 0.9], "box": [0, W, 0, D],
                    "track": tr["pts"], "hit": tr["hit"], "land": tr["pts"][-1], "ticks": len(tr["pts"])}
    return ("// MADE BY tools/make_park.py from tools/park/things/tower.py - change it there, not here.\n"
            f"export const TOWER = {json.dumps({'CLIMB': 4.5})};\n"
            f"export const LANES = {json.dumps(lanes, separators=(',', ':'))};\n")
