"""The big rides: the Splash Pad, the Big Splash Bucket, the Dolphin Lagoon and the Ferris Wheel. They are the Fishing
Shack water park's rides (tools/ocean/waterpark_*.py: its models, its dolphins' loop, its sprinklers) made into
things you buy and build anywhere, turned any of four ways. How a thing is written: tools/park/plan.py.

What guests (and players) do on them: ParkAddon/behavior_pack/scripts/brains/big.js (numbers: BIG, -> big_table.js).
Their models: tools/park/big_models.py. Notes: ParkAddon/design/big_rides.md.

Every place below is in the thing's OWN squares (x across, z from the front row to the back, y up from the ground:
y 0 is the ground's top layer, you stand at y 1, the ground's top is at height 1.0).
"""
import json
import math

from ocean import waterpark_gen as og
from ocean import waterpark_models as om
from ocean import waterpark_plan as OP

from .. import big_models as bm
from ..common import grid, outline
from ..core_gen import SIGN_ID, SPRINKLER_ID
from ..plan import AIR, WATER, boxes, facing, ladder, lantern, ring, thing

BRAINS = ["brains/big.js"]

WHITE_C, CYAN_C, LBLUE_C, YELLOW_C, LIME_C, RED_C, BLUE_C = (
    "minecraft:white_concrete", "minecraft:cyan_concrete", "minecraft:light_blue_concrete", "minecraft:yellow_concrete",
    "minecraft:lime_concrete", "minecraft:red_concrete", "minecraft:blue_concrete")
QUARTZ = "minecraft:smooth_quartz"
DECK = "minecraft:birch_planks"
POST = "minecraft:birch_fence"
TILES = [YELLOW_C, LBLUE_C, WHITE_C, LIME_C]       # the Fishing Shack's Splash Pad colours

# ---------------------------------------------------------------- the numbers the brains use (-> big_table.js)
BIG = {
    # ---- the Ferris wheel
    "REV": 32,              # seconds for one turn of the wheel (not counting the stops to let guests in and out)
    "SPIN_UP": 2.0,         # seconds to get going
    "HOLD": 1.5,            # seconds it stands at a stop before it goes on (and while a guest steps in or out)
    "SPRAY": 45,            # ticks between little sprays from a ridden gondola's sprinklers
    "TOP": 20,              # within this many degrees of the top, the sprinklers give a big shower
    "SAVE": 100,            # ticks between saves of the wheel's angle while it turns
    # ---- the Dolphin Lagoon
    "BREATHE": 15,          # seconds of water breathing (riding a dolphin, in the lagoon), given again every 2 s
    # ---- the Splash Pad
    "PAD_EVERY": 6,         # ticks between jets
    "PAD_JETS": 2,          # jets at once (they take turns round the pad)
    # ---- the Big Splash Bucket
    "BUCKET_EVERY": 30,     # seconds between tips when nobody waits under it
    "BUCKET_SOON": 6,       # ...and at most this long after a guest comes to wait under it
    "BUCKET_WARN": 3,       # it wobbles and rings this long before it tips
    "BUCKET_TIP": 0.6,      # seconds to tip over
    "BUCKET_HOLD": 1.2,     # ...pouring
    "BUCKET_BACK": 2.0,     # ...and to come back up
    "BUCKET_WAIT": 40,      # a guest waits under it at most this long for a SPLOOSH
}
SAYS = {
    "wheel": ["Up we go!", "I can see the whole park!", "Wheee, so high!", "Hello down there!", "I'm on top of the world!"],
    "spray": ["SPLASH! Hee hee!", "The sprinkler got me!", "Ooh, cold water!", "I'm all wet!"],
    "out": ["Again! Again!", "That was the best!", "What a view!"],
    "dolphin": ["Look at the dolphins!", "A dolphin jumped!", "Wow, so high!", "Hello, dolphin!", "They're so fast!"],
    "hoop": ["Right through the hoop!", "Did you see that jump?!", "Again! Again!"],
    "wait": ["Here it comes!", "It's going to tip!", "Fill up, bucket!"],
    "bucket": ["SPLOOOSH!", "I'm SOAKED!", "Again, again!", "Hee hee, so wet!"],
}


# ================================================================ the Splash Pad (7 x 7)
PAD_NOZZLES = [(1, 1), (3, 1), (5, 1), (2, 3), (4, 3), (1, 5), (3, 5), (5, 5)]   # in the order they take turns
PAD_SPOTS = [(2.5, 1, 2.5), (4.5, 1, 2.5), (1.5, 1, 3.5), (3.5, 1, 3.5), (5.5, 1, 3.5), (2.5, 1, 4.5),
             (4.5, 1, 4.5), (3.5, 1, 4.5)]
_pad = [*boxes(CYAN_C, ring(0, 0, 6, 6), 0)]
_pad += [(TILES[(x + 2 * z) % 4], x, 0, z, x, 0, z) for x in range(1, 6) for z in range(1, 6)]
_pad += [(SPRINKLER_ID, x, 1, z, x, 1, z) for x, z in PAD_NOZZLES]
_pad += [(facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0),
         (POST, 6, 1, 0, 6, 2, 0), (lantern(), 6, 3, 0, 6, 3, 0),
         (POST, 0, 1, 6, 0, 2, 6), (lantern(), 0, 3, 6, 0, 3, 6), (POST, 6, 1, 6, 6, 2, 6), (lantern(), 6, 3, 6, 6, 3, 6)]


def icon_pad():
    return outline(grid([
        "................",
        "..w.....w.....w.",
        ".www...www...www",
        "..w.....w.....w.",
        "..w.....w.....w.",
        "..w..w..w..w..w.",
        "..w.www.w.www.w.",
        "..w..w..w..w..w.",
        "..G..w..G..w..G.",
        ".....G.....G....",
        "YYBBWWLLYYBBWWLL",
        "BBWWLLYYBBWWLLYY",
        "WWLLYYBBWWLLYYBB",
        "LLYYBBWWLLYYBBWW",
        "CCCCCCCCCCCCCCCC",
        "................",
    ], {"w": "6fc8ff", "G": "9aa4ab", "Y": "ffd23f", "B": "6fc8ff", "W": "fbfbf4", "L": "8ee05a", "C": "3fd0d4"}))


SPLASH_PAD = thing(
    "splash_pad", "Splash Pad", "rides", 300, (7, 7), _pad,
    "A bright tiled play floor. Water jets shoot up out of the ground, one after another. Guests run about and get "
    "soaked!",
    icon=icon_pad(), brain="splashpad", high=3, stars=1, ticket=2, fun=7, cap=6, time=(8, 13), spots=PAD_SPOTS,
    pose={"kid": "splash", "big": "splash"}, says_key="water")

# ================================================================ the Big Splash Bucket (7 x 7)
BUCKET_HINGE = (3.5, 8.9, 3.5)
BUCKET_POSTS = [(1, 1), (5, 1), (1, 5), (5, 5)]
BUCKET_SPOTS = [(x + 0.5, 1, z + 0.5) for z in (2, 3, 4) for x in (2, 3, 4)]
_bk = [*boxes(CYAN_C, ring(0, 0, 6, 6), 0)]
_bk += [((LBLUE_C if (x + z) % 2 else WHITE_C), x, 0, z, x, 0, z) for x in range(1, 6) for z in range(1, 6)]
for _x, _z in BUCKET_POSTS:
    _bk += [((YELLOW_C if y % 3 == 0 else WHITE_C), _x, y, _z, _x, y, _z) for y in range(1, 10)]
_bk += [(RED_C, 1, 10, 1, 1, 10, 5), (RED_C, 5, 10, 1, 5, 10, 5), (RED_C, 2, 10, 3, 4, 10, 3),
        (facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0),
        (lantern(True), 1, 9, 0, 1, 9, 0), (lantern(True), 5, 9, 0, 5, 9, 0)]
# (the hanging lanterns sit under nothing: put a beam end over each)
_bk += [(RED_C, 1, 10, 0, 1, 10, 0), (RED_C, 5, 10, 0, 5, 10, 0)]


def icon_bucket():
    return outline(grid([
        "................",
        ".RRRRRRRRRRRRRR.",
        ".W..RRRRRR....W.",
        ".W..RYYYYR....W.",
        ".Y..RRRRRRbb..Y.",
        ".W..RRRRRbbbb.W.",
        ".W...RRRR.bbb.W.",
        ".Y.........bb.Y.",
        ".W.........bb.W.",
        ".W........bbb.W.",
        ".Y.......bbbb.Y.",
        ".W......bbbbbbW.",
        ".W.....bbbbbbbW.",
        "BBBBBBBBBBBBBBBB",
        "bBBBbBBBbBBBbBBB",
        "................",
    ], {"R": "e8463c", "Y": "ffd23f", "W": "fbfbf4", "b": "6fc8ff", "B": "3fd0d4"}))


SPLASH_BUCKET = thing(
    "splash_bucket", "Big Splash Bucket", "rides", 1000, (7, 7), _bk,
    "A giant bucket high up on a frame. It fills up, rings a bell... and tips a huge SPLOOSH of water on everyone "
    "waiting under it!",
    icon=icon_bucket(), brain="bucket", high=10, stars=2, ticket=3, fun=10, cap=6, time=(6, 12),
    spots=BUCKET_SPOTS, pose={"kid": "splash", "big": "look"}, says_key="water")

# ================================================================ the Dolphin Lagoon (21 x 16)
# The Fishing Shack's lagoon (17 x 12 water, 4 deep, white walls, a quartz rim, four ladders) moved so its water is
# x 2..18, z 2..13 here: everything of the Shack's plan shifts by (LX, LZ).
LX, LZ = 2 - OP.POOL[0], 2 - OP.POOL[2]
POOL = (2, 18, 2, 13)                                  # the water: x0, x1, z0, z1
POOL_Y = (-5, -4, -1)                                  # its floor, the lowest and the highest water
LAGOON_W, LAGOON_D = 21, 16
px0, px1, pz0, pz1 = POOL
LADDERS = [(px0, 7, "+x"), (px1, 7, "-x"), (10, pz0, "+z"), (10, pz1, "-z")]
EXITS = [(1.5, 1, 7.5), (19.5, 1, 7.5), (10.5, 1, 1.5), (10.5, 1, 14.5)]    # the rim square behind each ladder
HOOPS = [(h[0] + LX, h[1] + LZ) for h in OP.HOOPS]
_lg = [(DECK, 0, 0, 0, LAGOON_W - 1, 0, LAGOON_D - 1)]
_lg += [(LBLUE_C, px0, POOL_Y[0], pz0, px1, POOL_Y[0], pz1)]
_lg += [(BLUE_C, x, POOL_Y[0], pz0 + 2, x, POOL_Y[0], pz1 - 2) for x in (6, 10, 14)]     # lane lines
_lg += boxes(WHITE_C, ring(px0 - 1, pz0 - 1, px1 + 1, pz1 + 1), POOL_Y[0], -1)
_lg += boxes(QUARTZ, ring(px0 - 1, pz0 - 1, px1 + 1, pz1 + 1), 0)
_lg += [(WATER, px0, POOL_Y[1], pz0, px1, POOL_Y[2], pz1), (AIR, px0, 0, pz0, px1, 0, pz1)]
_lg += [(ladder(look), x, POOL_Y[1], z, x, 0, z) for x, z, look in LADDERS]
_lg += [(facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0)]
for _x, _z in ((LAGOON_W - 1, 0), (0, LAGOON_D - 1), (LAGOON_W - 1, LAGOON_D - 1), (0, 8), (LAGOON_W - 1, 8)):
    _lg += [(POST, _x, 1, _z, _x, 2, _z), (lantern(), _x, 3, _z, _x, 3, _z)]
_lg += [("minecraft:flower_pot", x, 1, LAGOON_D - 1, x, 1, LAGOON_D - 1) for x in (5, 15)]


def _watch_spots():
    """Where guests stand on the rim to watch: (x, z, yaw (the thing's own: 0 = toward the back), the way there
    along the rim from the front middle)."""
    F, FL, FR, BL, BR = (10.5, 1.5), (1.5, 1.5), (19.5, 1.5), (1.5, 14.5), (19.5, 14.5)
    out = []
    for x in (3, 6, 14, 17):
        out.append((x + 0.5, 1.5, 0, [F, (x + 0.5, 1.5)]))
    for z in (4, 10):
        out.append((1.5, z + 0.5, -90, [F, FL, (1.5, z + 0.5)]))
        out.append((19.5, z + 0.5, 90, [F, FR, (19.5, z + 0.5)]))
    for x in (4, 7):
        out.append((x + 0.5, 14.5, 180, [F, FL, BL, (x + 0.5, 14.5)]))
    for x in (13, 16):
        out.append((x + 0.5, 14.5, 180, [F, FR, BR, (x + 0.5, 14.5)]))
    return out


WATCH = _watch_spots()


def dolphin_loop():
    """One lap of the Fishing Shack's dolphin loop (with hoops), a row a tick, moved into this lagoon:
    [x, y, z, heading (0 = +x, 90 = +z), pitch (+ = nose up)]."""
    return [[round(x + LX, 3), y, round(z + LZ, 3), h, p] for x, y, z, h, p in OP.dolphin_track(True)]


def icon_lagoon():
    return og.dolphin_icon()


DOLPHIN_LAGOON = thing(
    "dolphin_lagoon", "Dolphin Lagoon", "rides", 2000, (LAGOON_W, LAGOON_D), _lg,
    "A big pool with two friendly dolphins, Bubbles and Pearl. They swim round and leap through the hoops! Guests "
    "watch from the edge. Tap a dolphin to ride it (you can breathe under water in the lagoon).",
    icon=icon_lagoon(), brain="lagoon", high=4, stars=3, ticket=5, fun=15, cap=10, time=(8, 13))

# ================================================================ the Ferris Wheel (19 x 10)
# The Fishing Shack's wheel (radius 7, the axle 11.1 up, eight gondolas hanging 3 under the rim) with its axle over
# square (9, 5). The boarding platform is in front (z 0..3); the gondolas swing through z 4..6.
WHEEL_W, WHEEL_D = 19, 10
WHEEL = {
    "axle": [9.5, OP.WHEEL["axle"], 5.5], "radius": OP.WHEEL["radius"], "hang": OP.WHEEL["hang"], "n": OP.WHEEL["gondolas"],
    "board": [9.5, 1, 3.5],             # where you stand to get on (in front of the lowest gondola)
    "out": [11.5, 1, 3.5],              # where you are put when you get off
    "gondola_yaw": 180,                 # the gondolas face the platform (their open front toward it)
    # where a waiting guest stands, the first in the line nearest the gondola
    "line": [[9.5, 1, 3.5], [8.5, 1, 2.5], [10.5, 1, 2.5], [7.5, 1, 1.5], [11.5, 1, 1.5], [9.5, 1, 1.5], [8.5, 1, 0.5], [10.5, 1, 0.5]],
}
# a guest sits on the bench (the gondola's back), in the middle; the gondola faces -z, so its back is +z
WHEEL["seat"] = [0.0, om.GONDOLA_KID, -om.GONDOLA_SEATS[0][2]]
# the sprinkler heads (model pixels, the model's front is -z) for a gondola facing the thing's -z: x and z turn round
WHEEL["nozzles"] = [[round(-x / 16, 3), round(y / 16, 3), round(z / 16, 3)] for x, y, z in om.NOZZLES]
_wh = [(QUARTZ, 0, 0, 0, WHEEL_W - 1, 0, WHEEL_D - 1),
       (LBLUE_C, 1, 0, 4, WHEEL_W - 2, 0, 6)]                                 # under the wheel
_wh += [((CYAN_C if (x // 2) % 2 == 0 else WHITE_C), x, 0, 0, x, 0, 3) for x in range(5, 14)]   # the platform
_wh += [(YELLOW_C, 9, 0, 3, 9, 0, 3)]                                        # stand here to get on
_wh += [(POST, 5, 1, 1, 5, 1, 3), (POST, 13, 1, 1, 13, 1, 3)]                  # little railings either side
for _x, _z in ((4, 0), (14, 0), (0, WHEEL_D - 1), (WHEEL_W - 1, WHEEL_D - 1)):
    _wh += [(POST, _x, 1, _z, _x, 2, _z), (lantern(), _x, 3, _z, _x, 3, _z)]
for _x0 in (1, 15):
    _wh += [("minecraft:grass_block", _x0, 0, 8, _x0 + 2, 0, 9)]
    _wh += [(f, _x0 + i, 1, 8 + j, _x0 + i, 1, 8 + j) for i, f in enumerate(("minecraft:poppy", "minecraft:dandelion", "minecraft:cornflower"))
            for j in (0, 1)]
_wh += [(facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0)]


def icon_wheel():
    return om.park_icon()


FERRIS_WHEEL = thing(
    "ferris_wheel", "Ferris Wheel", "rides", 3000, (WHEEL_W, WHEEL_D), _wh,
    "A giant Ferris wheel with eight gondolas. Over every seat there is a sprinkler, and near the top you get a big "
    "shower! Guests ride it right round. Tap the gondola at the bottom to ride; sneak to get off.",
    icon=icon_wheel(), brain="wheel", high=20, stars=4, ticket=6, fun=20, cap=8, time=(30, 40))

THINGS = [SPLASH_PAD, SPLASH_BUCKET, DOLPHIN_LAGOON, FERRIS_WHEEL]


# ================================================================ checks
def _cells(t):
    """The plan as {(x, y, z): block id} (the last box wins)."""
    out = {}
    for b in t["_blocks"]:
        spec, x0, y0, z0, x1, y1, z1 = b
        sid = spec if isinstance(spec, str) else spec["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    out[(x, y, z)] = sid
    return out


def count(t, block):
    """How many of a block the plan has (for tests)."""
    return sum(1 for v in _cells(t).values() if v == block)


def check():
    """Things that must hold whatever the numbers: the gondolas never touch a block or a person at the platform; the
    lagoon is whole; the dolphins stay in its water; the spots are free to stand on."""
    soft = (AIR, WATER, SPRINKLER_ID, SIGN_ID)
    # ---- the wheel
    cells = _cells(FERRIS_WHEEL)
    solid = lambda p: cells.get(p, AIR) not in soft
    ax, ay, az = WHEEL["axle"]
    for k in range(720):
        a = math.radians(k / 2)
        gx, gy = ax + WHEEL["radius"] * math.cos(a), ay + WHEEL["radius"] * math.sin(a) - WHEEL["hang"]
        assert gy >= 1.05, "the lowest gondola is under the ground"
        for x in range(int(math.floor(gx - 0.9)), int(math.floor(gx + 0.9)) + 1):
            for y in range(int(math.floor(gy)), int(math.floor(gy + 2.8)) + 1):
                for z in range(int(math.floor(az - 0.8)), int(math.floor(az + 0.8)) + 1):
                    assert not solid((x, y, z)), f"a gondola hits {cells[(x, y, z)]} at {(x, y, z)}"
                    assert 0 <= x < WHEEL_W and y <= FERRIS_WHEEL["high"], ("a gondola leaves the wheel's box", x, y)
        for sx, sy, sz in WHEEL["line"] + [WHEEL["out"]]:
            near = abs(gx - sx) < 0.9 + 0.3 and abs(az - sz) < 0.8 + 0.3
            assert not (near and gy < 1 + 1.85), f"a gondola swings through someone standing at {(sx, sz)}"
    assert ay + WHEEL["radius"] + 1 <= FERRIS_WHEEL["high"]
    for sx, sy, sz in WHEEL["line"] + [WHEEL["out"], WHEEL["board"]]:
        c = (int(sx), 0, int(sz))
        assert solid(c) and not solid((c[0], 1, c[2])) and not solid((c[0], 2, c[2])), ("nobody can stand at", c)
    # ---- the lagoon
    cells = _cells(DOLPHIN_LAGOON)
    for x in range(px0, px1 + 1):
        for z in range(pz0, pz1 + 1):
            assert cells.get((x, POOL_Y[0], z)) in (LBLUE_C, BLUE_C), (x, z)
            for y in range(POOL_Y[1], POOL_Y[2] + 1):
                assert cells.get((x, y, z)) in (WATER, "minecraft:ladder"), f"no water in the lagoon at {(x, y, z)}"
            assert cells.get((x, 0, z)) in (AIR, "minecraft:ladder"), (x, z)
    for x in range(px0 - 1, px1 + 2):
        for z in range(pz0 - 1, pz1 + 2):
            if px0 <= x <= px1 and pz0 <= z <= pz1:
                continue
            for y in range(POOL_Y[0], 1):
                assert cells.get((x, y, z)) not in (None, AIR, WATER), f"a hole in the lagoon's wall at {(x, y, z)}"
    for x, y, z, h, p in dolphin_loop():
        assert px0 + 0.9 <= x <= px1 + 1 - 0.9 and pz0 + 0.9 <= z <= pz1 + 1 - 0.9, ("a dolphin leaves the water", x, z)
        assert y >= POOL_Y[0] + 1.3, ("too deep", y)
    for hx, hz in HOOPS:
        assert px0 < hx < px1 + 1 and pz0 < hz < pz1 + 1
    for x, z, yaw, path in WATCH:
        for wx, wz in path:
            assert cells.get((int(wx), 0, int(wz))) == QUARTZ and cells.get((int(wx), 1, int(wz))) is None, ("not on the rim", wx, wz)
        for (ax_, az_), (bx_, bz_) in zip(path, path[1:]):
            assert ax_ == bx_ or az_ == bz_, ("the way along the rim turns a corner between points", path)
    for x, y, z in EXITS:
        assert cells.get((int(x), 0, int(z))) == QUARTZ
    # ---- the pad and the bucket: spots free to stand on, not on a nozzle or a post
    for t, spots in ((SPLASH_PAD, PAD_SPOTS), (SPLASH_BUCKET, BUCKET_SPOTS)):
        cells = _cells(t)
        for x, y, z in spots:
            assert cells.get((int(x), 1, int(z))) is None and cells.get((int(x), 0, int(z))) not in (None, AIR), (t["key"], x, z)
    return True


# ================================================================ the game files
def table_js():
    check()
    gondola = {"colours": bm.GONDOLA_COLOURS}
    lagoon = {"pool": list(POOL), "pool_y": list(POOL_Y), "exits": [list(e) for e in EXITS], "hoops": [list(h) for h in HOOPS],
              "watch": [[x, z, yaw, [list(p) for p in path]] for x, z, yaw, path in WATCH], "middle": [10.5, 0, 8.0]}
    pad = {"nozzles": [list(n) for n in PAD_NOZZLES]}
    bucket = {"hinge": list(BUCKET_HINGE), "under": [2.0, 5.0, 2.0, 5.0]}     # x0, x1, z0, z1: soaked if you stand there
    return ("// MADE BY tools/make_park.py from tools/park/things/big.py - change it there, not here.\n"
            "// Every place is in a thing's own squares (x across, y up from the ground, z front to back).\n"
            f"export const BIG = {json.dumps(BIG, indent=1)};\n"
            f"export const IDS = {json.dumps(bm.IDS)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const WHEEL = {json.dumps(WHEEL)};\n"
            f"export const GONDOLA = {json.dumps(gondola)};\n"
            f"export const LAGOON = {json.dumps(lagoon)};\n"
            f"export const PAD = {json.dumps(pad)};\n"
            f"export const BUCKET = {json.dumps(bucket)};\n"
            f"export const DOLPHIN_NAMES = {json.dumps(bm.DOLPHIN_NAMES)};\n"
            "// one lap of the dolphins' loop, a row a tick: [x, y, z, heading (0 = +x, 90 = +z), pitch (+ = nose up)]\n"
            f"export const LOOP = {json.dumps(dolphin_loop())};\n")


def build(pack):
    bm.build(pack)
