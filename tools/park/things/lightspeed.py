"""The Lightspeed Water Coaster: a rocket train that does not climb a lift. It rolls out of the station and round a bend,
stops in front of a glowing tunnel, counts down 3, 2, 1... and is shot through it, faster than anything else in the
park; the speed alone carries it up a hill 16 high. Then a turn in the sky, the drop, two hills, a dip, a turn and a
splash through the pool in front of the station.

It is played by the coasters' own brain (scripts/brains/coasters.js) through its table (COASTERS.lightspeed); the
countdown, the sparks and the sounds are scripts/brains/lightspeed.js. Needs the modules `slides` and `coasters`.
How a thing is written: tools/park/plan.py. Paths, physics, track and cars: tools/park/coasters_models.py (its ride()
knows "LAUNCH_AT", a stop and a push). Numbers for the script -> scripts/lightspeed_table.js.
Notes: ParkAddon/design/lightspeed.md.
"""
import json
import math

from .. import blocks
from .. import coasters_models as CM
from .. import slides_models as SM
from .. import thrill_models as M
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID
from ..plan import WATER, facing, thing
from . import coasters as CO
from . import slides as SL

BRAINS = ["brains/lightspeed.js"]
IDS = {"car": "park:light_car", "track_a": "park:light_track_a", "track_b": "park:light_track_b"}
NEON = {"neon_white": ("Neon Light", "f4fbff"), "neon_cyan": ("Cyan Neon Light", "3ff0ff"), "neon_blue": ("Blue Neon Light", "3f7bff"),
        "neon_purple": ("Purple Neon Light", "a04aff"), "neon_pink": ("Pink Neon Light", "ff4ad0")}
QUARTZ, WHITE_C, POOL_FLOOR, WATER_TOP = SL.QUARTZ, SL.WHITE_C, SL.POOL_FLOOR, SL.WATER_TOP
BLACK = "minecraft:black_concrete"
SIZE = (37, 19)

# ================================================================ the line (seen from above: x across, z front to back)
# The front car stops at x 27, z 2, facing +x. Right round the right end to z 8, where the train waits (HOLD_X) with its
# nose in the tunnel's mouth; the launch goes toward -x.
_HP = math.pi / 2
START_X, HOLD_X, UP_X, F = 27.0, 30.0, 16.0, 1.25
_IN = (32.0 - START_X) + 3.0 * 2 * _HP                    # from the station to the end of the first bend
PIECES = [
    {"kind": "plan", "segs": [("line", (START_X, 2.0), (32.0, 2.0)), ("arc", (32.0, 5.0), 3.0, -_HP, _HP)], "h": [(0.0, F, 0.0), (_IN, F, 0.0)]},
    {"kind": "plan", "segs": [("line", (32.0, 8.0), (UP_X, 8.0))], "h": [(0.0, F, 0.0), (32.0 - UP_X, F, 0.0)],
     "marks": [(32.0 - HOLD_X, 32.0 - UP_X, "launch")]},
    # up on speed alone, round in the sky, down the drop and over two hills
    {"kind": "plan", "segs": [("line", (UP_X, 8.0), (5.5, 8.0))], "h": [(0.0, F, 0.0), (6.0, 9.4, 1.75), (10.5, 16.0, 0.6)]},
    {"kind": "plan", "segs": [("arc", (5.5, 12.5), 4.5, -_HP, -3 * _HP)], "h": [(0.0, 16.0, 0.6), (3.5, 17.0, 0.0), (9 * _HP, 15.2, -0.5)], "bank": 25},
    {"kind": "plan", "segs": [("line", (5.5, 17.0), (32.0, 17.0))],
     "h": [(0.0, 15.2, -0.5), (10.0, 1.7, 0.0), (18.5, 8.6, 0.0), (26.5, 5.6, 0.0)]},
    {"kind": "plan", "segs": [("arc", (32.0, 14.0), 3.0, _HP, -_HP)], "h": [(0.0, 5.6, 0.0), (6 * _HP, 4.6, -0.3)], "bank": 40},
    {"kind": "plan", "segs": [("line", (32.0, 11.0), (6.5, 11.0))], "h": [(0.0, 4.6, -0.3), (7.0, 2.4, 0.0), (15.0, 6.0, 0.0), (25.5, 4.6, -0.2)]},
    {"kind": "plan", "segs": [("arc", (6.5, 6.5), 4.5, _HP, 3 * _HP)], "h": [(0.0, 4.6, -0.2), (9 * _HP, 1.9, -0.35)], "bank": 30},
    # splash, out of the water and into the station
    {"kind": "plan", "segs": [("line", (6.5, 2.0), (START_X, 2.0))], "h": [(0.0, 1.9, -0.35), (3.0, 0.5, 0.0), (11.0, 0.5, 0.0), (13.5, F, 0.0), (START_X - 6.5, F, 0.0)],
     "marks": [(1.9, 11.6, "bare"), (10.5, START_X - 6.5, "push")]},
]
PHYS = {"G": 9.8, "F": 0.15, "D": 0.004, "WATER": 3.0, "WATER_D": 0.10, "LIFT": 3.0, "LAUNCH": 2.6, "VMIN": 2.4, "VMAX": 24.0, "PUSH": 3.2, "IN": 1.8,
        "BRAKE": 4.0, "BRAKE_LEN": 5.0, "CRAWL": 0.8, "water_top": WATER_TOP,
        # stand still at s for so many ticks, then push at a (blocks/s^2) up to v, until `end`
        "LAUNCH_AT": {"s": _IN + 32.0 - HOLD_X, "ticks": 66, "a": 18.0, "v": 22.0, "end": _IN + 32.0 - UP_X}}
_C1, _C2, _WALL, _POST = hexc("7a3cff"), hexc("ff4ad0"), hexc("3ff0ff"), hexc("3a3f55")
TRACK = {"hw": 0.65, "th": 0.19, "rw": 0.13, "rh": 0.38, "post_gap": 2.4, "post_size": 2, "post_colour": _POST, "origin": (18.5, 1.5, 4.5),
         "split": lambda x, y, z: 0 if x < 17.2 else 1,
         "colour": lambda kind, s, tags: _WALL if kind == "wall" else (hexc("fbfbf4") if int(s * 2) % 4 == 0 else hexc("2a2f66")) if "launch" in tags
         else (_C1 if int(s / 2) % 2 else _C2)}
GO = {"car": "car", "cars": 4, "rows": 1, "gap": 1.9,
      "colours": [("f4fbff", "3ff0ff", "7a3cff"), ("3ff0ff", "fbfbf4", "ff4ad0"), ("ff4ad0", "fbfbf4", "3ff0ff"), ("7a3cff", "ffd23f", "3ff0ff")],
      "queue": [[x + .5, 1, 0.5] for x in (22, 23, 24, 25, 26, 21, 20, 27)],
      "exit": [27.5, 1, 0.5], "platform": [24.5, 1, 0.5], "box": [0, SIZE[0], 0, SIZE[1]]}
# a rocket's bits on the boat: a nose, two fins, a fiery thruster (f0, f1, l0, l1, u0, u1, colour)
ROCKET = [(0.65, 0.80, -0.32, 0.32, 0.12, 0.56, "B"), (0.80, 0.92, -0.18, 0.18, 0.2, 0.46, "G"),
          (-0.70, -0.20, 0.5, 0.58, 0.25, 0.60, "B"), (-0.70, -0.40, 0.5, 0.58, 0.60, 0.95, "B"),
          (-0.70, -0.20, -0.58, -0.5, 0.25, 0.60, "B"), (-0.70, -0.40, -0.58, -0.5, 0.60, 0.95, "B"),
          (-0.78, -0.65, -0.3, 0.3, 0.12, 0.44, "D"), (-0.90, -0.78, -0.2, 0.2, 0.18, 0.38, "G")]
SOUNDS = {"tick": ["note.pling", 1.0, 1.0], "launch": ["firework.launch", 0.8, 1.2], "boom": ["firework.blast", 0.7, 0.9]}
SAYS = {"count": ["§b§l3", "§d§l2", "§e§l1"], "ready": "§7Hold on tight...", "go": "§f§lLIGHTSPEED!", "cheer": ["LIGHTSPEED!", "WOOOOOSH!", "AAAAAAH!", "So fast!", "My hair!"]}

_CACHE = {}


def path():
    if "path" not in _CACHE:
        _CACHE["path"] = CM.build_path(PIECES)
    return _CACHE["path"]


def ride():
    """The same numbers as coasters.ride() gives. lift: none; drop: the tick of the launch."""
    if "ride" not in _CACHE:
        P = path()
        svals, speeds = CM.ride(P, PHYS)
        at = PHYS["LAUNCH_AT"]["s"]
        launch = next(k for k, s in enumerate(svals) if s >= at) + PHYS["LAUNCH_AT"]["ticks"]
        frames = CM.car_frames(P, svals, GO["cars"], GO["gap"], CM.HP)
        splash = [[next(k for k, s in enumerate(svals) if k > launch and CM.frame_at(P, s - c * GO["gap"])["p"][1] < WATER_TOP), c] for c in range(GO["cars"])]
        _CACHE["ride"] = {"s": svals, "speeds": speeds, "frames": frames, "lift": [-1, -1], "drop": launch, "ring": None, "splash": splash}
    return _CACHE["ride"]


# ================================================================ the blocks
def _ball(cx, cy, cz, r, paint):
    """A planet: a ball of blocks round the middle of square (cx, cy, cz)."""
    cells = {}
    n = math.ceil(r)
    for x in range(-n, n + 1):
        for y in range(-n, n + 1):
            for z in range(-n, n + 1):
                if x * x + y * y + z * z <= r * r + .3:
                    cells[(cx + x, cy + y, cz + z)] = paint(x, y, z)
    return [(b, x, y, z, x, y, z) for (x, y, z), b in cells.items()]


def _plan():
    w, d = SIZE
    out = [(BLACK, 0, 0, 0, w - 1, 0, d - 1), (QUARTZ, 0, 0, 0, w - 1, 0, 0)]
    # stars in the dark floor
    for x in range(w):
        for z in range(4, d):
            n = (x * 73 + z * 151 + x * z * 7) % 61
            if n < 3:
                out.append((("minecraft:sea_lantern", "minecraft:white_concrete", "minecraft:light_blue_concrete")[n], x, 0, z, x, 0, z))
    # the splash pool (2 deep)
    out += [(WHITE_C, 7, -1, 0, 18, 0, 3), (POOL_FLOOR, 8, -2, 1, 17, -2, 2), (WATER, 8, -1, 1, 17, 0, 2)]
    # the station: x 19..28
    out += CO._station(19, 28, 4, "minecraft:purple_wool")
    # the light tunnel over the launch (z 8; its walls on z 6 and z 9, the roof at y 5)
    hoop = ["neon_white", "neon_cyan", "neon_blue", "neon_purple", "neon_pink"]
    glass = "minecraft:black_stained_glass"
    for i, x in enumerate(range(17, 30)):
        b = f"park:{hoop[(i // 2) % 5]}" if i % 2 == 0 else glass
        out += [(b, x, 1, 6, x, 5, 6), (b, x, 1, 9, x, 5, 9), (b, x, 5, 7, x, 5, 8)]
    # two planets in the middle: a red one, and one with a ring
    out.append(("minecraft:quartz_pillar", 14, 1, 14, 14, 2, 14))
    out += _ball(14, 5, 14, 2, lambda x, y, z: "minecraft:orange_concrete" if (y + z) % 3 == 0 else "minecraft:red_concrete")
    out.append(("minecraft:quartz_pillar", 25, 1, 14, 25, 2, 14))
    out += _ball(25, 4, 14, 1, lambda x, y, z: "minecraft:yellow_concrete")
    out += [("park:neon_purple", 23, 4, 13, 23, 4, 15), ("park:neon_purple", 27, 4, 13, 27, 4, 15),
            ("park:neon_purple", 24, 4, 12, 26, 4, 12), ("park:neon_purple", 24, 4, 16, 26, 4, 16)]
    return out + [(facing(SIGN_ID, "-z"), 36, 1, 0, 36, 1, 0)]


def icon():
    return outline(grid([
        "..w.......w.....",
        ".....CCCC....w..",
        "....C....C......",
        ".w.C......C.....",
        "...C.......C....",
        "..C.........C...",
        "..C....w.....C..",
        ".C............CC",
        "CwBPMwBPM.......",
        "PPPPPPPPPP..KK..",
        "wBPMwRRRRWWWWWK.",
        "PPPPYRRRRWkkWWWK",
        "wBPMwRRRRWWWWWK.",
        "PPPPPPPPPP..KK..",
        "bbwbbbbwbbbwbbbb",
        "bbbbbbbbbbbbbbbb",
    ], {"w": "ffffff", "C": "3ff0ff", "B": "3f7bff", "P": "3a2f7a", "M": "ff4ad0", "K": "3ff0ff", "W": "f4fbff", "R": "7a3cff", "Y": "ffd23f",
        "k": "23232e", "b": "3fa8e8"}))


LIGHTSPEED = thing(
    "lightspeed", "Lightspeed Water Coaster", "rides", 16000, SIZE, _plan(),
    "3... 2... 1... LIGHTSPEED! A train of rocket boats waits at a tunnel of light, and then it SHOOTS through: the fastest ride in "
    "the park! Up into the sky, over the hills, round the planets and SPLASH. Tap a rocket boat to ride.",
    icon=icon(), brain="coaster", high=20, stars=15, ticket=12, fun=38, cap=6, time=(28, 40), says_key="ride", enter=(22, -1),
    mobs=[{"id": IDS["track_a"], "at": TRACK["origin"], "yaw": 0}, {"id": IDS["track_b"], "at": TRACK["origin"], "yaw": 0}])
THINGS = [LIGHTSPEED]


# ---------------------------------------------------------------- what must hold whatever the numbers
def check():
    from .thrill import _free
    P, R = path(), ride()
    assert math.dist(P[0]["p"], P[-1]["p"]) < 1e-3
    assert max(R["speeds"]) > 19.5, max(R["speeds"])                       # (the fastest ride in the park)
    top = max(range(len(R["s"])), key=lambda k: R["frames"][k][0][1])
    assert R["speeds"][top] > 5, ("too slow over the top", R["speeds"][top])
    for c in range(GO["cars"]):
        at = [f[c][:3] for f in R["frames"]]
        assert max(math.dist(a, b) for a, b in zip(at, at[1:])) < 1.25
        _free(LIGHTSPEED, [(x, y + .1, z) for x, y, z in at], tall=1.6, name="the Lightspeed Water Coaster")
    assert not M.tight_places(P), M.tight_places(P)[:5]


# ---------------------------------------------------------------- the game files
def build(pack):
    check()
    for short, (name, c) in NEON.items():
        base, edge = hexc(c), tuple((v + 255) // 2 for v in hexc(c)[:3]) + (255,)
        paint = lambda f, x, y, w, h, base=base, edge=edge: edge if x in (0, w - 1) or y in (0, h - 1) or 5 < x < 10 and 5 < y < 10 else base
        blocks.add(pack, f"park:{short}", name, [{"origin": (-8, 0, -8), "size": (16, 16, 16), "paint": paint}], sound="glass", category="none",
                   light=15, material="opaque")
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    plain, ctrl = "controller.render.park.light_plain", "controller.render.park.light_car"
    pal, sizes = SM.Palette(), {}
    for i, key in enumerate(("track_a", "track_b")):
        short = IDS[key].split(":")[1]
        geo, sizes[short] = M.track_model(f"geometry.park.{short}", path(), TRACK, pal, part=(i, 2))
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        pack.json(pack.bp / f"entities/{short}.json", CO._mob(IDS[key], (0.1, 0.1)))
        pack.json(pack.rp / f"entity/{short}.entity.json", CO._client(IDS[key], {"default": "textures/park/entity/light_track"}, f"geometry.park.{short}", plain))
        pack.lang(f"entity.{IDS[key]}.name", "Lightspeed Water Coaster")
    pal.image().save(folder / "light_track.png")
    cp = SM.Palette()
    geo, sizes["light_car"] = CM.car_model("geometry.park.light_car", GO["rows"], cp, extra=ROCKET)
    pack.json(pack.rp / "models/entity/light_car.geo.json", geo)
    n = len(GO["colours"])
    for i, (hull, trim, seat) in enumerate(GO["colours"]):
        cols = {**CM.car_colours(hull, trim, seat), "Gt": hexc("fff2a0"), "Gs": hexc("ffd23f"), "Gb": hexc("ff9a2e")}
        cp.image(lambda k: cols[k]).save(folder / f"light_car_{i}.png")
    seats, _ = CM.car_seats(GO["rows"])
    pack.json(pack.bp / "entities/light_car.json", CO._mob(IDS["car"], (1.1, 0.8), seats=seats, interact="action.park.coaster", props={
        "park:colour": {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True},
        "park:pitch": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
        "park:roll": {"type": "float", "range": [-90.0, 90.0], "default": 0.0, "client_sync": True}}))
    pack.json(pack.rp / "entity/light_car.entity.json", CO._client(
        IDS["car"], {f"c{i}": f"textures/park/entity/light_car_{i}" for i in range(n)}, "geometry.park.light_car", ctrl,
        anims={"tilt": "animation.park.light_car.tilt"}, scripts={"animate": ["tilt"]}))
    pack.lang(f"entity.{IDS['car']}.name", "Rocket Boat")
    pack.json(pack.rp / "animations/lightspeed.animation.json", {"format_version": "1.8.0", "animations": {"animation.park.light_car.tilt": CM.car_animation()}})
    base = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}]}
    pack.json(pack.rp / "render_controllers/lightspeed.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        plain: {**base, "textures": ["Texture.default"]},
        ctrl: {**base, "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}},
               "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"]}}})
    print("lightspeed: model boxes", sizes, "top speed", round(max(ride()["speeds"]), 1), "ticks", len(ride()["s"]))


def table_js():
    R, G = ride(), GO
    _, places = CM.car_seats(G["rows"])
    light = {"car": IDS["car"], "cars": G["cars"], "per_car": len(places), "places": places, "colours": len(G["colours"]), "queue": G["queue"],
             "exit": G["exit"], "platform": G["platform"], "box": G["box"], "lift": R["lift"], "drop": R["drop"], "ring": None, "splash": R["splash"],
             "ticks": len(R["frames"]), "frames": R["frames"]}
    return ("// MADE BY tools/make_park.py from tools/park/things/lightspeed.py - change it there, not here.\n"
            f"export const LIGHT_SOUNDS = {json.dumps(SOUNDS)};\nexport const LIGHT_SAYS = {json.dumps(SAYS)};\n"
            f"export const LIGHT = {json.dumps(light, separators=(',', ':'))};\n")
