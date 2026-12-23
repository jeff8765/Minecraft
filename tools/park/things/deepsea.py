"""The Deep Sea Coaster: an underwater coaster. A train of little submarines climbs up beside a giant glass aquarium,
drops over its back edge and SPLASHES right down into it, swoops round the coral, through a rock arch, round and round
over a treasure chest, and a jet of bubbles shoots it up out of the water, over the front wall and into the pool.

It is played by the coasters' own brain (scripts/brains/coasters.js) through its table (COASTERS.deep_sea); what is
special under water (bubbles, breathing, a player who gets off inside the tank) is scripts/brains/deepsea.js. The fish
are the Undersea Tunnel's, moved by scripts/brains/more.js. Needs the modules `slides`, `coasters`, `thrill`, `more`.
How a thing is written: tools/park/plan.py. Paths, physics, track, cars: tools/park/coasters_models.py (the tag "sea").
The tank stands ON the ground (nothing is dug deeper than the pool), so it also fits a thin flat world.
Numbers for the script -> scripts/deepsea_table.js. Notes: ParkAddon/design/deepsea.md.
"""
import json
import math

from .. import coasters_models as CM
from .. import more_models as MM
from .. import slides_models as SM
from .. import thrill_models as M
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID
from ..plan import WATER, facing, thing
from . import coasters as CO
from . import slides as SL

BRAINS = ["brains/deepsea.js"]
IDS = {"car": "park:sub_car", "track_a": "park:sea_track_a", "track_b": "park:sea_track_b"}
QUARTZ, WHITE_C, POOL_FLOOR, WATER_TOP = SL.QUARTZ, SL.WHITE_C, SL.POOL_FLOOR, SL.WATER_TOP
C = lambda name: f"minecraft:{name}_concrete"
SIZE = (38, 21)
# the tank: its glass stands on x 0 and 32, z 4 and 20; water y 1..8, the glass and its rim one higher
TANK = {"x": (0, 32), "z": (4, 20), "water": 8, "rim": 9}
SEA_TOP = TANK["water"] + WATER_TOP
F = 1.25

# ================================================================ the line (x across, z front to back; you stand at y 1)
# The front boat stops at x 27, z 2, facing +x. The lift: round the front right corner, up the right side (x 36) and
# round the back right corner; then along the back (z 18) down into the tank.
_HP = math.pi / 2
_L1, _L2, _L3 = 33.0 - 27.0, 3 * _HP, 10.0
_LH = [(0.0, F, 0.0), (1.0, F, 0.0), (3.8, 3.0, 0.9), (_L1 + _L2 + _L3 - 2.0, 14.6, 0.6), (_L1 + _L2 + _L3, 15.2, 0.0)]


def _cut(keys, by):
    """Height keys of a piece that starts `by` along a longer line of keys."""
    H = SM.hermite(keys)
    slope = lambda s: (H(s + 1e-4) - H(s - 1e-4)) / 2e-4 if s > 1e-3 else 0.0
    return lambda n: [(0.0, H(by), slope(by)), *[(s - by, h, m) for s, h, m in keys if by + 1e-6 < s < by + n - 1e-6],
                      (n, H(by + n), 0.0 if by + n >= keys[-1][0] - 1e-6 else slope(by + n))]


_LOOP = (15.0, 13.5, 2.5)                                  # round and round over the treasure: middle x, z, radius
PIECES = [
    {"kind": "plan", "segs": [("line", (27.0, 2.0), (33.0, 2.0))], "h": _cut(_LH, 0.0)(_L1), "marks": [(0.9, _L1, "lift")]},
    {"kind": "plan", "segs": [("arc", (33.0, 5.0), 3.0, -_HP, 0.0)], "h": _cut(_LH, _L1)(_L2), "marks": [(0.0, _L2, "lift")]},
    {"kind": "plan", "segs": [("line", (36.0, 5.0), (36.0, 15.0))], "h": _cut(_LH, _L1 + _L2)(_L3), "marks": [(0.0, _L3 - .3, "lift")]},
    {"kind": "plan", "segs": [("arc", (33.0, 15.0), 3.0, 0.0, _HP)], "h": [(0.0, 15.2, 0.0), (_L2, 14.2, -0.5)], "bank": 15},
    # the big drop into the tank, along the back, and a hill under water
    {"kind": "plan", "segs": [("line", (33.0, 18.0), (8.0, 18.0))],
     "h": [(0.0, 14.2, -0.5), (12.0, 2.3, 0.0), (18.5, 5.4, 0.0), (25.0, 3.0, -0.2)], "marks": [(5.6, 25.0, "sea")]},
    {"kind": "plan", "segs": [("arc", (8.0, 14.5), 3.5, _HP, 3 * _HP)], "h": [(0.0, 3.0, -0.2), (7 * _HP, 1.9, 0.0)], "bank": 30, "marks": [(0, 99, "sea")]},
    {"kind": "plan", "segs": [("line", (8.0, 11.0), (15.0, 11.0))], "h": [(0.0, 1.9, 0.0), (7.0, 2.1, 0.1)], "marks": [(0, 99, "sea")]},
    {"kind": "plan", "segs": [("arc", _LOOP[:2], _LOOP[2], -_HP, 3 * _HP)], "h": [(0.0, 2.1, 0.1), (_LOOP[2] * 4 * _HP, 5.2, 0.15)], "bank": 25,
     "marks": [(0, 99, "sea")]},
    # over the rest of the reef, round, and up out of the water on a jet of bubbles
    {"kind": "plan", "segs": [("line", (15.0, 11.0), (25.0, 11.0))], "h": [(0.0, 5.2, 0.15), (3.5, 5.2, -0.2), (10.0, 2.6, -0.1)], "marks": [(0, 99, "sea")]},
    {"kind": "plan", "segs": [("arc", (25.0, 8.6), 2.4, _HP, -_HP)], "h": [(0.0, 2.6, -0.1), (4.8 * _HP, 2.6, 0.1)], "bank": 25, "marks": [(0, 99, "sea")]},
    {"kind": "plan", "segs": [("line", (25.0, 6.2), (7.0, 6.2))], "h": [(0.0, 2.6, 0.1), (15.5, 11.7, 0.55), (18.0, 12.4, 0.0)], "marks": [(0, 99, "sea"), (2.0, 15.0, "jet")]},
    # over the front wall, down, splash, and into the station
    {"kind": "plan", "segs": [("arc", (7.0, 4.1), 2.1, _HP, 3 * _HP)], "h": [(0.0, 12.4, 0.0), (4.2 * _HP, 11.4, -0.6)], "bank": 15},
    {"kind": "plan", "segs": [("line", (7.0, 2.0), (27.0, 2.0))],
     "h": [(0.0, 11.4, -0.6), (8.5, 0.5, 0.0), (13.0, 0.5, 0.0), (15.0, F, 0.0), (20.0, F, 0.0)], "marks": [(7.7, 13.4, "bare"), (12.0, 20.0, "push")]},
]
PHYS = {"G": 9.8, "F": 0.15, "D": 0.02, "WATER": 4.0, "WATER_D": 0.22, "LIFT": 3.4, "LAUNCH": 2.2, "VMIN": 2.2, "VMAX": 15.0, "PUSH": 3.2, "IN": 1.8,
        "BRAKE": 4.0, "BRAKE_LEN": 5.0, "CRAWL": 0.8, "water_top": WATER_TOP,
        "SEA": 0.05, "CURRENT": 5.6}                      # in the tank: the water's drag (x v^2), and the current that carries the boats along
_TEAL, _BLUE = hexc("1fb8a8"), hexc("2f7fe0")
TRACK = {"hw": 0.65, "th": 0.19, "rw": 0.13, "rh": 0.38, "post_gap": 2.6, "post_size": 2, "post_colour": hexc("e8eef2"), "origin": (18.5, 10.5, 2.5),
         "split": lambda x, y, z: 0 if x < 17.5 else 1,
         "colour": lambda kind, s, tags: hexc("ffd23f") if kind == "wall" else (hexc("8a96a3") if int(s * 2) % 2 else hexc("5d6873")) if kind == "lift"
         else (hexc("fbfbf4") if int(s * 1.5) % 2 else hexc("8fe8ff")) if "jet" in tags else (_TEAL if int(s / 3) % 2 else _BLUE)}
GO = {"car": "car", "cars": 4, "rows": 1, "gap": 1.7,
      "colours": [("ffd23f", "e8463c", "3f8fe0"), ("ff8a2a", "fbfbf4", "23c2b4"), ("ffd23f", "3f8fe0", "e8463c"), ("ff8a2a", "3fae4a", "ffd23f")],
      "queue": [[x + .5, 1, 0.5] for x in (23, 24, 25, 26, 22, 27)],
      "exit": [27.5, 1, 0.5], "platform": [24.5, 1, 0.5], "box": [0, SIZE[0], 0, SIZE[1]]}
# a submarine's bits on the boat: a round nose with a lamp, portholes, side fins, a periscope at the back, a propeller
SUB = [(0.65, 0.78, -0.36, 0.36, 0.08, 0.54, "A"), (0.78, 0.86, -0.12, 0.12, 0.22, 0.42, "G"),
       (-0.12, 0.10, 0.5, 0.54, 0.2, 0.40, "G"), (-0.12, 0.10, -0.54, -0.5, 0.2, 0.40, "G"),
       (0.32, 0.50, 0.5, 0.54, 0.2, 0.40, "G"), (0.32, 0.50, -0.54, -0.5, 0.2, 0.40, "G"),
       (-0.62, -0.30, 0.5, 0.74, 0.12, 0.18, "B"), (-0.62, -0.30, -0.74, -0.5, 0.12, 0.18, "B"),
       (-0.64, -0.55, -0.05, 0.05, 0.5, 1.25, "D"), (-0.64, -0.42, -0.07, 0.07, 1.25, 1.38, "D"),
       (-0.74, -0.65, -0.28, 0.28, 0.24, 0.34, "D"), (-0.74, -0.65, -0.05, 0.05, 0.02, 0.56, "D")]
SOUNDS = {"dive": ["random.splash", 0.6, 1.2], "bubble": ["bubble.up", 1.0, 0.7], "jet": ["liquid.lavapop", 0.7, 1.0]}
SAYS = {"dive": "§b§lDIVE! DIVE!", "out": "§eThe diver brought you back up. Tap a submarine to ride again!",
        "cheer": ["Glub glub!", "Look, a fish!", "Bubbles!", "I see treasure!", "Wow, coral!", "Hello, fishy!"]}

_CACHE = {}


def path():
    if "path" not in _CACHE:
        _CACHE["path"] = CM.build_path(PIECES)
    return _CACHE["path"]


def ride():
    """The same numbers as coasters.ride() gives, and "sea": [the tick the front boat dives in, the tick it comes out]."""
    if "ride" not in _CACHE:
        P = path()
        svals, speeds = CM.ride(P, PHYS)
        frames = CM.car_frames(P, svals, GO["cars"], GO["gap"], CM.HP)
        lift = [k for k, s in enumerate(svals) if "lift" in CM.frame_at(P, s)["tags"]]
        top = lift[-1]
        x1, z0 = TANK["x"][1], TANK["z"][0]
        splash, sea = [], []
        for c in range(GO["cars"]):
            wet = [k for k in range(top, len(svals)) if frames[k][c][1] < SEA_TOP and frames[k][c][0] < x1 and frames[k][c][2] > z0]
            assert all(b == a + 1 for a, b in zip(wet, wet[1:])), "in and out of the sea more than once"
            sea.append([wet[0], wet[-1]])
            splash += [[wet[0], c], [wet[-1] + 1, c], [next(k for k in range(wet[-1] + 5, len(svals)) if frames[k][c][1] < WATER_TOP), c]]
        drop = next(k for k in range(top, len(svals)) if speeds[k] > 6.0)
        _CACHE["ride"] = {"s": svals, "speeds": speeds, "frames": frames, "lift": [lift[0], top], "drop": drop, "ring": None, "splash": sorted(splash), "sea": sea}
    return _CACHE["ride"]


# ================================================================ the blocks
def _near_line():
    """Squares the boats (and their riders' heads) need: {(x, y, z)}."""
    out = set()
    for q in path()[::8]:
        x, y, z = q["p"]
        for a in (-0.95, -0.4, 0.4, 0.95):
            for b in (-0.95, -0.4, 0.4, 0.95):
                for h in (-0.4, 0.3, 1.1, 1.9, 2.2):
                    out.add((math.floor(x + a), math.floor(y + h), math.floor(z + b)))
    return out


def _plan():
    w, d = SIZE
    c = MM.Canvas(w, d)
    (x0, x1), (z0, z1), top, rim = TANK["x"], TANK["z"], TANK["water"], TANK["rim"]
    glass, frame, sand = "minecraft:glass", "minecraft:dark_prismarine", "minecraft:smooth_sandstone"
    c.box(QUARTZ, 0, 0, 0, w - 1, 0, d - 1)
    c.box(sand, x0, 0, z0, x1, 0, z1)
    c.box(glass, x0, 1, z0, x1, rim, z1)
    c.box(WATER, x0 + 1, 1, z0 + 1, x1 - 1, top, z1 - 1)
    c.cut(x0 + 1, rim, z0 + 1, x1 - 1, rim, z1 - 1)
    for x in range(x0, x1 + 1, 8):
        c.box(frame, x, 1, z0, x, rim, z0), c.box(frame, x, 1, z1, x, rim, z1)
    for z in range(z0, z1 + 1, 8):
        c.box(frame, x0, 1, z, x0, rim, z), c.box(frame, x1, 1, z, x1, rim, z)
    for a, b, e, f in ((x0, z0, x1, z0), (x0, z1, x1, z1), (x0, z0, x0, z1), (x1, z0, x1, z1)):
        c.box(frame, a, rim, b, e, rim, f), c.box("minecraft:prismarine_bricks", a, 0, b, e, 0, f)
    # what grows and lies in the sea (never in the boats' way)
    busy = _near_line()
    sea = lambda x, y, z: c.c.get((x, y, z)) == WATER and (x, y, z) not in busy

    def sea_box(b, *q):
        for x in range(q[0], q[3] + 1):
            for y in range(q[1], q[4] + 1):
                for z in range(q[2], q[5] + 1):
                    if sea(x, y, z):
                        c.put(b, x, y, z)
    kinds = [("lime", 5), ("green", 6), ("pink", 2), ("orange", 3), ("magenta", 3), ("yellow", 2), ("purple", 3)]
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            s = MM.speck(x, 0, z, 77)
            if s < 0.19:
                col, h = kinds[int(MM.speck(x, 0, z, 78) * 7)]
                for y in range(1, h + 1):
                    if not sea(x, y, z):
                        break
                    c.put(C(col), x, y, z)
            if s < 0.05 or 0.5 < s < 0.53:
                c.put("minecraft:sea_lantern", x, 0, z)
    # the treasure in the middle of the loop, on a rock; a sunken ship at the front right; the arch over the back run
    lx, lz = int(_LOOP[0]), int(_LOOP[1])
    sea_box("minecraft:mossy_cobblestone", lx, 1, lz, lx, 1, lz)
    sea_box("minecraft:gold_block", lx, 2, lz, lx, 2, lz)
    wood = "minecraft:spruce_planks"
    sea_box(wood, 18, 1, 14, 27, 1, 14), sea_box(wood, 18, 2, 13, 28, 2, 15), sea_box(wood, 26, 3, 13, 28, 3, 15)
    sea_box("minecraft:stripped_spruce_log", 23, 3, 14, 23, 7, 14), sea_box("minecraft:white_wool", 21, 5, 14, 25, 6, 14)
    rock = "minecraft:tuff"
    for z in (16, 19):
        sea_box(rock, 15, 1, z, 16, 8, z)
    sea_box(rock, 15, 8, 16, 16, 8, 19)
    boxes_ = c.boxes()
    # the front pool (2 deep) and the station
    boxes_ += [(WHITE_C, 14, -1, 0, 21, 0, 3), (POOL_FLOOR, 15, -2, 1, 20, -2, 2), (WATER, 15, -1, 1, 20, 0, 2)]
    boxes_ += CO._station(22, 28, 4, "minecraft:cyan_wool")
    return boxes_ + [(facing(SIGN_ID, "-z"), 37, 1, 0, 37, 1, 0)]


def icon():
    return outline(grid([
        "............YY..",
        "..........YY..Y.",
        ".........Y....Y.",
        "gggggggggYggg.Y.",
        "gbwbbbbbYbbbg.Y.",
        "gbbbbbbbYbbbg.Y.",
        "gbbbkkbYbbObg.Y.",
        "gbbbkbYbbOOOO.Y.",
        "gbYYYYYbbbObg.Y.",
        "gYYwYwYRbbbbg.Y.",
        "gYYYYYYRbbbbg.Y.",
        "gbYYYYYbbPbbg.Y.",
        "gbbbbbbbbPPbg.Y.",
        "gGbbPbbbPPbbg.Y.",
        "gGGPPbGbbPGbgYY.",
        "QQQQQQQQQQQQQQQQ",
    ], {"Y": "ffd23f", "g": "d8f4fa", "b": "2f8fe0", "w": "ffffff", "O": "ff8a2a", "k": "23232e", "R": "e8463c", "P": "ff6fb5", "G": "3fae4a", "Q": "f4f1e6"}))


def _fish():
    """Loops for the reef fish: over, under and round the track, inside the glass."""
    o = lambda y, m: [(m, y, 4 + m), (32 - m, y, 4 + m), (32 - m, y, 20 - m), (m, y, 20 - m)]
    return [o(7.6, 2.4), o(6.9, 3.2)[::-1], o(7.9, 6.5), [(3, 2.5, 8), (3, 4.5, 14), (3, 6.5, 8)], [(28, 5.5, 8), (30, 3.5, 13), (28, 2.5, 9)],
            [(19, 7.6, 8.6), (27, 7.4, 8.6), (27, 7.4, 13), (19, 7.6, 12.6)], [(8, 6.8, 13.5), (12, 7.2, 14.5), (8, 7.6, 15.5)], [(20, 3.6, 16.4), (24, 4.0, 16.4)]]


_MOBS = [{"id": IDS["track_a"], "at": TRACK["origin"], "yaw": 0}, {"id": IDS["track_b"], "at": TRACK["origin"], "yaw": 0}]
DEEP_SEA = thing(
    "deep_sea", "Deep Sea Coaster", "rides", 19000, SIZE, _plan(),
    "DIVE! DIVE! A train of submarines climbs up high and splashes right down into a giant aquarium. Zoom under water past the coral, the "
    "fish and a sunken ship, round the treasure, and whoosh out again on a jet of bubbles! Tap a submarine to ride. You can breathe down there.",
    icon=icon(), brain="coaster", high=18, stars=17, ticket=13, fun=40, cap=6, time=(35, 48), says_key="ride", enter=(24, -1),
    mobs=_MOBS + [{"id": MM.FISH, "at": p[0], "yaw": 0, "props": {"park:look": i % 4}} for i, p in enumerate(_fish())],
    friends=[{"mob": len(_MOBS) + i, "path": p, "speed": 0.9 + 0.13 * (i % 5)} for i, p in enumerate(_fish())])
THINGS = [DEEP_SEA]


# ---------------------------------------------------------------- what must hold whatever the numbers
def check():
    from .thrill import _free
    P, R = path(), ride()
    assert math.dist(P[0]["p"], P[-1]["p"]) < 1e-3
    for c in range(GO["cars"]):
        at = [f[c][:3] for f in R["frames"]]
        assert max(math.dist(a, b) for a, b in zip(at, at[1:])) < 0.85
        _free(DEEP_SEA, [(x, y + .1, z) for x, y, z in at], tall=1.6, name="the Deep Sea Coaster")
        a, b = R["sea"][c]
        assert b - a > 8 * 20, ("too short under water", (b - a) / 20)
    assert not M.tight_places(P), M.tight_places(P)[:5]
    # the tank holds its water: every water square of it has glass, frame, floor, water or a plant on all sides but the top
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in DEEP_SEA["_blocks"]:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = spec
    for (x, y, z), b in cells.items():
        if b == WATER:
            for n in ((x - 1, y, z), (x + 1, y, z), (x, y, z - 1), (x, y, z + 1), (x, y - 1, z)):
                assert n in cells, ("the water would run out at", n)


# ---------------------------------------------------------------- the game files
def build(pack):
    check()
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    plain, ctrl = "controller.render.park.sea_plain", "controller.render.park.sub_car"
    pal, sizes = SM.Palette(), {}
    for i, key in enumerate(("track_a", "track_b")):
        short = IDS[key].split(":")[1]
        geo, sizes[short] = M.track_model(f"geometry.park.{short}", path(), TRACK, pal, part=(i, 2))
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        pack.json(pack.bp / f"entities/{short}.json", CO._mob(IDS[key], (0.1, 0.1)))
        pack.json(pack.rp / f"entity/{short}.entity.json", CO._client(IDS[key], {"default": "textures/park/entity/sea_track"}, f"geometry.park.{short}", plain))
        pack.lang(f"entity.{IDS[key]}.name", "Deep Sea Coaster")
    pal.image().save(folder / "sea_track.png")
    cp = SM.Palette()
    geo, sizes["sub_car"] = CM.car_model("geometry.park.sub_car", GO["rows"], cp, extra=SUB)
    pack.json(pack.rp / "models/entity/sub_car.geo.json", geo)
    n = len(GO["colours"])
    for i, (hull, trim, seat) in enumerate(GO["colours"]):
        cols = {**CM.car_colours(hull, trim, seat), "Gt": hexc("e8fbff"), "Gs": hexc("bff0ff"), "Gb": hexc("8fd8f0")}
        cp.image(lambda k: cols[k]).save(folder / f"sub_car_{i}.png")
    seats, _ = CM.car_seats(GO["rows"])
    pack.json(pack.bp / "entities/sub_car.json", CO._mob(IDS["car"], (1.1, 0.8), seats=seats, interact="action.park.coaster", props={
        "park:colour": {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True},
        "park:pitch": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
        "park:roll": {"type": "float", "range": [-90.0, 90.0], "default": 0.0, "client_sync": True}}))
    pack.json(pack.rp / "entity/sub_car.entity.json", CO._client(
        IDS["car"], {f"c{i}": f"textures/park/entity/sub_car_{i}" for i in range(n)}, "geometry.park.sub_car", ctrl,
        anims={"tilt": "animation.park.sub_car.tilt"}, scripts={"animate": ["tilt"]}))
    pack.lang(f"entity.{IDS['car']}.name", "Submarine")
    pack.json(pack.rp / "animations/deepsea.animation.json", {"format_version": "1.8.0", "animations": {"animation.park.sub_car.tilt": CM.car_animation()}})
    base = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}]}
    pack.json(pack.rp / "render_controllers/deepsea.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        plain: {**base, "textures": ["Texture.default"]},
        ctrl: {**base, "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}},
               "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"]}}})
    R = ride()
    print("deepsea: model boxes", sizes, "top speed", round(max(R["speeds"]), 1), "ticks", len(R["s"]), "under water", R["sea"][0])


def table_js():
    R, G = ride(), GO
    _, places = CM.car_seats(G["rows"])
    sea = {"car": IDS["car"], "cars": G["cars"], "per_car": len(places), "places": places, "colours": len(G["colours"]), "queue": G["queue"],
           "exit": G["exit"], "platform": G["platform"], "box": G["box"], "lift": R["lift"], "drop": R["drop"], "ring": None, "splash": R["splash"],
           "ticks": len(R["frames"]), "frames": R["frames"], "sea": R["sea"]}
    tank = [TANK["x"][0] + 1, TANK["x"][1], TANK["z"][0] + 1, TANK["z"][1], SEA_TOP]
    return ("// MADE BY tools/make_park.py from tools/park/things/deepsea.py - change it there, not here.\n"
            f"export const SEA_SOUNDS = {json.dumps(SOUNDS)};\nexport const SEA_SAYS = {json.dumps(SAYS)};\nexport const TANK = {json.dumps(tank)};\n"
            f"export const SEA = {json.dumps(sea, separators=(',', ':'))};\n")
