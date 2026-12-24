"""Slides and the Lazy River for the Water Park: three rides with moving parts.

    little_slide   Little Slide: a small tower with a ladder, a sunny yellow chute down into a splash pool.
    twister_slide  Twister Slide: a tall tower (you climb a ladder inside it) with a rainbow chute that winds round
                   it one and a quarter times, then shoots out into a splash pool. The big one kids save up for.
    lazy_river     Lazy River: a ring of water round a little island with two palm trees; rubber rings float round
                   and round it all the time. Hop in at the dock.

Guests and players both ride them (scripts/brains/slides.js: brains "slide" and "river"). A player steps onto a
slide's top and sits down on an invisible seat that the script moves down the chute every tick; on the river a
player taps a rubber ring. Sneak to get off; nobody can be hurt by a fall.

How a thing is written: tools/park/plan.py. The chutes' models and the paths riders follow: tools/park/slides_models.py.
Numbers for the script (paths, speeds, words) -> scripts/slides_table.js. Notes: ParkAddon/design/slides.md.
"""
import json
import math

from .. import slides_models as M
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID, SPRINKLER_ID
from ..plan import AIR, WATER, facing, ladder, lantern, leaves, thing

ENTITY_FORMAT = "1.21.40"
IDS = {"seat": "park:slide_seat", "tube": "park:tube", "little_chute": "park:little_chute",
       "twister_chute": "park:twister_chute"}
BRAINS = ["brains/slides.js"]

QUARTZ = "minecraft:smooth_quartz"
WHITE_C = "minecraft:white_concrete"
POOL_FLOOR = "minecraft:light_blue_concrete"
FENCE = "minecraft:birch_fence"
WATER_TOP = 0.88            # the top of a water block at y 0 (you float here)

# ---- how riders go down the chutes (blocks, seconds), worked out once into a place for every tick:
#   G pull of the slope, F rubbing, V0 the push at the top, VMIN/VMAX slowest/fastest on the chute,
#   WATER_F how fast the water stops you, SINK how far you sink in (over SINK_LEN blocks), STOP the end of the ride
PHYS = {
    "little_slide": {"G": 11.0, "F": 1.6, "V0": 0.8, "VMIN": 0.5, "VMAX": 5.5, "START": 0.1,
                     "WATER_F": 9.0, "SINK": 0.45, "SINK_LEN": 1.0, "STOP": 0.5},
    "twister_slide": {"G": 11.0, "F": 1.25, "V0": 1.0, "VMIN": 0.6, "VMAX": 7.0, "START": 0.1,
                      "WATER_F": 8.0, "SINK": 0.5, "SINK_LEN": 1.2, "STOP": 0.5},
}

# ---- the script's other numbers
SL = {
    "SEAT_UP": 0.0,          # a slide's seat is this far above the chute's top (blocks)
    "GAP": 24,               # ticks between two riders starting down the same chute
    "AGAIN": 30,             # ticks after a ride before stepping onto the top sits you down again
    "LEAN": 25,              # on a slide where looking down makes you faster: so many degrees down
    "SAFE_FALL": 2.5,        # a player falling from higher than this inside a slide floats down (Slow Falling)
    "WALK": 2.4,             # guests walk this fast on a ride (blocks a second)...
    "CLIMB": 1.6,            # ...climb a ladder this fast...
    "SWIM": 1.3,             # ...and swim this fast
    "SPLASH": 22,            # ticks a guest bobs in the water after landing
    "RIVER_SPEED": 1.4,      # the Lazy River's rings float this fast (blocks a second)
    "LAPS_GUEST": 1,         # a guest goes round this many times...
    "LAPS_PLAYER": 2,        # ...a player this many (then they are put on the dock)
    "BOARD": 14,             # a guest at the dock steps toward a ring this many ticks before it gets there
    "TUBE_UP": 0.08,         # a guest sits this far above the water's top in a ring
}
SOUNDS = {"wheee": ["mob.bat.takeoff", 1.3, 0.7], "splash": ["random.splash", 1.0, 0.8], "land": ["random.pop", 1.2, 0.7]}
SAYS = {
    "on_little": "§eWheee!§r §7(sneak to get off)",
    "on_twister": "§dWHEEEEEE!§r §7(sneak to get off)",
    "busy": "§7Wait a moment - somebody is going down the slide!",
    "landed": ["§bSPLASH! §aAgain! Again!", "§bSPLASH! §aThat was fun!", "§bSPLASH! §aBest slide ever!"],
    "on_river": "§bRound and round you float...§r §7(sneak to get off)",
    "river_done": "§aBack at the dock!§r Tap a ring to go round again.",
    "river_taken": "§7Somebody is sitting in that ring - try the next one!",
    "climb": ["Up I go!", "Me first!", "Climb, climb, climb..."],
    "slide": ["Wheee!", "WHOOSH!", "Yaaay!", "Here I gooo!"],
    "splash": ["SPLASH!", "Again! Again!", "That was fast!", "Best slide ever!"],
    "river": ["So relaxing...", "Ahh, lovely.", "Round and round!", "Wheee, a wave!", "I could do this all day!"],
}

COLOURS = {"yellow": hexc("ffd23f"), "red": hexc("e8463c"), "white": hexc("fbfbf4"), "post": hexc("e8eef2")}
TUBE_COLOURS = [("ff4f6f", "fbfbf4"), ("ffd23f", "3f8fe0"), ("6fe06a", "fbfbf4"), ("ff8a2a", "fff1b8"),
                ("b07ae8", "fbfbf4")]

# ================================================================ the Little Slide (5 x 11)
# The tower (x 1..3, z 1..2) is 3 blocks high (you stand on it at y 4), its ladder on the front (x 2, z 0).
# The chute runs straight back along x 2.5 from the tower (z 3) into the pool (water x 1..3, z 6..9, 2 deep).
LITTLE_CHUTE = {
    "line": [("line", (2.5, 3.0), (2.5, 9.7))],     # (past the chute's end the line runs on over the water)
    "chute_len": 4.6,
    "H": M.hermite([(0.0, 4.0, 0.0), (4.6, 0.95, 0.0)]),
    "width": 1.0, "rail_w": 2, "rail_h": 4, "floor": 3, "ground": 1.0, "solid_below": 0.0,
    "posts": [(2.06, 4.5), (2.94, 4.5)],
    "origin": (0.5, 2.0, 5.5),                      # where its mob stands (in the open air: a mob is lit where it stands)
    "water_top": WATER_TOP,
    "colour": lambda kind, u: COLOURS["yellow"] if kind == "floor" else COLOURS["red"],
    "post_colour": COLOURS["post"],
}
LITTLE_GO = {
    "queue": [[1.5, 1, 0.5], [3.5, 1, 0.5]],        # waiting for a turn on the ladder
    "in": [[2.5, 1, 0.5, "walk", "WALK"], [2.5, 4, 0.5, "climb", "CLIMB"], [2.5, 4, 1.5, "walk", "WALK"],
           [2.5, 4, 2.4, "walk", "WALK"]],
    "wait_yaw": 0,                                  # (looking down the chute: toward the back)
    "out": [[1.5, 0.35, 8.5, "swim", "SWIM"], [0.5, 1, 8.5, "walk", "WALK"], [0.5, 1, 0.5, "walk", "WALK"]],
    "start": [2.0, 3.0, 2.0, 3.0, 3.7, 4.7],        # x0, x1, z0, z1, y0, y1 of a player's feet: sits you on the slide
    "box": [0, 5, 0, 11],                           # (the thing's own squares: a falling player in here floats down)
}
_ROOF = [("minecraft:red_wool" if (x + z) % 2 else "minecraft:white_wool", x, 6, z, x, 6, z) for x in range(1, 4) for z in (1, 2)]
LITTLE_SLIDE = thing(
    "little_slide", "Little Slide", "rides", 350, (5, 11), [
        (QUARTZ, 0, 0, 0, 4, 0, 10),
        # the splash pool: white walls, a blue floor, two deep
        (WHITE_C, 0, -1, 5, 4, -1, 10),
        (POOL_FLOOR, 1, -2, 6, 3, -2, 9),
        (WATER, 1, -1, 6, 3, 0, 9),
        ("minecraft:cyan_terracotta", 2, 0, 0, 2, 0, 0),
        # the tower and its ladder, a railing and a stripy roof on top
        (WHITE_C, 1, 1, 1, 3, 3, 2),
        ("minecraft:light_blue_concrete", 1, 2, 1, 3, 2, 2),
        ("minecraft:yellow_concrete", 1, 3, 1, 3, 3, 2),
        (ladder("-z"), 2, 1, 0, 2, 3, 0),
        *[(FENCE, x, 4, z, x, 5, z) for x in (1, 3) for z in (1, 2)],
        *_ROOF,
        (facing(SIGN_ID, "-z"), 4, 1, 0, 4, 1, 0),
    ],
    "A little tower with a ladder and a sunny yellow slide down into a splash pool. Climb up, sit down... "
    "wheee... SPLASH! Step onto the top to have a go yourself.",
    brain="slide", high=6, stars=1, ticket=2, fun=8, cap=3, time=(8, 14), says_key="ride",
    mobs=[{"id": IDS["little_chute"], "at": LITTLE_CHUTE["origin"], "yaw": 0}])

# ================================================================ the Twister Slide (13 x 10)
# The tower (x 7..9, z 3..5) is 8 blocks high (you stand on it at y 9); its door is at the front (x 8, z 3) and the
# ladder goes up inside it (x 8, z 4) to a hole in the top. The chute starts at the tower's right side (a little
# landing at x 10, z 4), winds round the tower one and a quarter times (radius 2.75 round (8.5, 4.5)), comes out at
# the back and shoots off toward -x into the pool (water x 1..5, z 6..8, 2 deep).
TW_C, TW_R = (8.5, 4.5), 2.75
TW_HELIX = 2.5 * math.pi * TW_R
TWISTER_CHUTE = {
    "line": [("arc", TW_C, TW_R, -2 * math.pi, math.pi / 2), ("line", (8.5, 7.25), (1.2, 7.25))],
    "chute_len": TW_HELIX + 3.5,
    "H": M.hermite([(0.0, 9.0, -0.3), (TW_HELIX, 2.0, -0.3), (TW_HELIX + 3.5, 0.95, 0.0)]),
    "cuts": [k * math.pi * TW_R for k in (1, 2)] + [TW_HELIX, TW_HELIX + 3.5],   # (no piece passes over itself)
    "width": 1.0, "rail_w": 2, "rail_h": 5, "floor": 3, "ground": 1.0, "solid_below": 1.15,
    "posts": [(TW_C[0] + 2.62 * math.cos(a), TW_C[1] + 2.62 * math.sin(a)) for a in (math.pi / 4, 3 * math.pi / 4, -3 * math.pi / 4, -math.pi / 4)],
    "origin": (3.5, 2.5, 2.5),
    "water_top": WATER_TOP,
    "colour": lambda kind, u: COLOURS["white"] if kind == "rail" else M.rainbow(math.floor(u * 14) / 14),
    "post_colour": COLOURS["post"],
}
TWISTER_GO = {
    "queue": [[7.5, 1, 0.5], [9.5, 1, 0.5], [6.5, 1, 0.5]],
    "in": [[8.5, 1, 2.5, "walk", "WALK"], [8.5, 1, 3.5, "walk", "WALK"], [8.5, 1, 4.5, "walk", "WALK"],
           [8.5, 9, 4.5, "climb", "CLIMB"], [9.6, 9, 4.5, "walk", "WALK"]],
    "wait_yaw": -90,                                # (looking toward +x, at the chute's start)
    "out": [[1.5, 0.35, 7.5, "swim", "SWIM"], [0.5, 1, 7.5, "walk", "WALK"], [0.5, 1, 0.5, "walk", "WALK"]],
    "start": [9.0, 11.0, 4.0, 5.0, 8.7, 9.7],
    "box": [0, 13, 0, 10],
}
_TW_BANDS = [("minecraft:light_blue_concrete", 3), ("minecraft:cyan_concrete", 6), ("minecraft:yellow_concrete", 8)]
_TW_ROOF = [("minecraft:magenta_wool" if (x + z) % 2 else "minecraft:white_wool", x, 11, z, x, 11, z)
            for x in range(7, 10) for z in range(3, 6)]
TWISTER_SLIDE = thing(
    "twister_slide", "Twister Slide", "rides", 1800, (13, 10), [
        (QUARTZ, 0, 0, 0, 12, 0, 9),
        ("minecraft:cyan_terracotta", 8, 0, 0, 8, 0, 2),
        # the splash pool
        (WHITE_C, 0, -1, 5, 6, -1, 9),
        (POOL_FLOOR, 1, -2, 6, 5, -2, 8),
        (WATER, 1, -1, 6, 5, 0, 8),
        # the tower: white with coloured bands, a door at the front, a ladder up the middle
        (WHITE_C, 7, 1, 3, 9, 8, 5),
        *[(b, 7, y, 3, 9, y, 5) for b, y in _TW_BANDS],
        (AIR, 8, 1, 3, 8, 2, 3),
        (AIR, 8, 1, 4, 8, 8, 4),
        (ladder("-z"), 8, 1, 4, 8, 8, 4),
        ("minecraft:yellow_concrete", 10, 8, 4, 10, 8, 4),          # the landing at the chute's start
        # the railing round the top, corner posts and a stripy roof
        *[(FENCE, x, 9, z, x, 9, z) for x, z in ((8, 3), (7, 4), (8, 5), (10, 3))],
        *[(FENCE, x, 9, z, x, 10, z) for x in (7, 9) for z in (3, 5)],
        *_TW_ROOF,
        (lantern(True), 8, 10, 3, 8, 10, 3),
        (facing(SIGN_ID, "-z"), 12, 1, 0, 12, 1, 0),
    ],
    "The big one! Climb the ladder inside a tall tower, then whizz round and round a rainbow slide, faster and "
    "faster... and SPLASH into the pool. Kids save up for this one. Step onto the top to ride it yourself.",
    brain="slide", high=11, stars=3, ticket=5, fun=16, cap=4, time=(12, 20), says_key="ride", enter=(8, -1),
    mobs=[{"id": IDS["twister_chute"], "at": TWISTER_CHUTE["origin"], "yaw": 0}])

# ================================================================ the Lazy River (11 x 11)
# A channel two wide (water x 1..9, z 1..9, one deep) round an island (x 3..7, z 3..7) with two palm trees and a
# little fountain. The rings float round the middle of the channel (2 and 9 from the edges), anticlockwise seen
# from above with the front at the bottom... starting at the dock (5.5, 2.0) and going toward +x.
RIVER_LINE = [("line", (5.5, 2.0), (8.0, 2.0)), ("arc", (8.0, 3.0), 1.0, -math.pi / 2, 0.0),
              ("line", (9.0, 3.0), (9.0, 8.0)), ("arc", (8.0, 8.0), 1.0, 0.0, math.pi / 2),
              ("line", (8.0, 9.0), (3.0, 9.0)), ("arc", (3.0, 8.0), 1.0, math.pi / 2, math.pi),
              ("line", (2.0, 8.0), (2.0, 3.0)), ("arc", (3.0, 3.0), 1.0, math.pi, 1.5 * math.pi),
              ("line", (3.0, 2.0), (5.5, 2.0))]
RIVER_GO = {
    "dock": [5.5, 1, 0.5],          # where guests wait for a ring (and where a player is put after a ride)
    "board": [5.5, WATER_TOP + SL["TUBE_UP"], 2.0],
    "tubes": 5,
}


def _palm(x, z, high):
    top = high + 1
    return [("minecraft:jungle_log", x, 1, z, x, high, z),
            (leaves(), x - 2, top, z, x + 2, top, z), (leaves(), x, top, z - 2, x, top, z + 2),
            (leaves(), x - 1, top, z - 1, x + 1, top, z + 1),
            (leaves(), x - 2, high, z, x - 2, high, z), (leaves(), x + 2, high, z, x + 2, high, z),
            (leaves(), x, high, z - 2, x, high, z - 2), (leaves(), x, high, z + 2, x, high, z + 2),
            (leaves(), x, top + 1, z, x, top + 1, z)]


LAZY_RIVER = thing(
    "lazy_river", "Lazy River", "rides", 1200, (11, 11), [
        (QUARTZ, 0, 0, 0, 10, 0, 10),
        (POOL_FLOOR, 1, -1, 1, 9, -1, 9),
        (WATER, 1, 0, 1, 9, 0, 9),
        # the island
        ("minecraft:sand", 3, 0, 3, 7, 0, 7),
        ("minecraft:grass_block", 4, 0, 4, 6, 0, 6),
        *_palm(4, 4, 5), *_palm(6, 6, 4),
        (SPRINKLER_ID, 5, 1, 5, 5, 1, 5),
        # the dock: wooden boards, two lamp posts
        ("minecraft:birch_planks", 4, 0, 0, 6, 0, 0),
        (FENCE, 4, 1, 0, 4, 1, 0), (FENCE, 6, 1, 0, 6, 1, 0),
        (lantern(), 4, 2, 0, 4, 2, 0), (lantern(), 6, 2, 0, 6, 2, 0),
        (facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0),
    ],
    "A gentle river that goes round and round an island with palm trees. Guests float along in rubber rings and "
    "relax. Tap a ring to float round it yourself!",
    brain="river", high=8, stars=2, ticket=4, fun=12, cap=4, time=(20, 30), says_key="water",
    fx=[{"id": "park:fountain", "at": (5.5, 1.2, 5.5), "every": 14}])

THINGS = [LITTLE_SLIDE, TWISTER_SLIDE, LAZY_RIVER]
CHUTES = {"little_slide": LITTLE_CHUTE, "twister_slide": TWISTER_CHUTE}
GO = {"little_slide": LITTLE_GO, "twister_slide": TWISTER_GO}


# ---------------------------------------------------------------- pictures for the kits
def icon_little():
    return outline(grid([
        "................",
        "..RWRW..........",
        "..RWRW..........",
        "..P..P..........",
        "..TTTTYY........",
        "..TLTT.YY.......",
        "..TLTT..YY......",
        "..TLTT...YY.....",
        "..TLTT....YY....",
        "..TLTT.....YY...",
        "..TLTT......YYw.",
        "..TLTT..QQQQQwwQ",
        "..TLTT..QbbbbbbQ",
        "..TTTT..QbbwbbbQ",
        "ssssssssQQQQQQQQ",
        "................",
    ], {"R": "e8463c", "W": "fbfbf4", "P": "d8c48a", "T": "fbfbf4", "L": "9a6a3c", "Y": "ffd23f",
        "Q": "f4f1e6", "b": "3fa8e8", "w": "ffffff", "s": "f4f1e6"}))


def icon_twister():
    return outline(grid([
        "......MWMW......",
        "......P..P......",
        ".....rTTTTo.....",
        "....r.TTTT.o....",
        "....yTTTTTTy....",
        ".....gTTTTg.....",
        "......TTTTb.....",
        ".....bTTTT.p....",
        "....p.TTTTp.....",
        "....rTTTTTo.....",
        ".....oTTTTy.....",
        "......TTTTg.....",
        "QQQQQQTTTTbb....",
        "QbbwbbbbbbbbQ...",
        "QQQQQQQQQQQQQ...",
        "................",
    ], {"M": "d84fd8", "W": "fbfbf4", "P": "d8c48a", "T": "fbfbf4", "r": "e8463c", "o": "ff8a2a",
        "y": "ffd23f", "g": "6fe06a", "b": "3fa8e8", "p": "b07ae8", "Q": "f4f1e6", "w": "ffffff"}))


def icon_river():
    return outline(grid([
        "................",
        ".QQQQQQQQQQQQQQ.",
        ".QbbbbbbbbbbbbQ.",
        ".QbRWbbbbbbbbbQ.",
        ".QbWRssGGssbbbQ.",
        ".QbbssGGTGGsbbQ.",
        ".QbbsGG.TGGsbbQ.",
        ".QbbssssTsssbbQ.",
        ".QbbsssTTssswbQ.",
        ".QbbsssssssYBbQ.",
        ".QbwbbbbbbbBYbQ.",
        ".QbbbbbbbbbbbbQ.",
        ".QbbbbbwbbbbbbQ.",
        ".QQQQQPPPQQQQQQ.",
        "................",
        "................",
    ], {"Q": "f4f1e6", "b": "3fa8e8", "w": "ffffff", "R": "ff4f6f", "W": "fbfbf4", "s": "ecd9a0", "G": "3fae4a",
        "T": "9a6a3c", "Y": "ffd23f", "B": "3f8fe0", "P": "d8b47a"}))


LITTLE_SLIDE["_icon"] = icon_little()
TWISTER_SLIDE["_icon"] = icon_twister()
LAZY_RIVER["_icon"] = icon_river()


# ---------------------------------------------------------------- the paths (one place a tick)
def tracks():
    out = {}
    for key, chute in CHUTES.items():
        pts, speeds, hit = M.slide_track(chute, PHYS[key])
        out[key] = {"pts": pts, "speeds": speeds, "hit": hit}
    return out


def river_track():
    return M.loop_track(RIVER_LINE, SL["RIVER_SPEED"])


def check():
    for key, tr in tracks().items():
        pts = tr["pts"]
        steps = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
        assert max(steps) < 0.45, (key, max(steps))                     # (no jumps)
        assert all(b[1] <= a[1] + 1e-6 for a, b in zip(pts, pts[1:])), key   # (never up)
        assert pts[-1][1] < WATER_TOP, key                               # (it ends in the water)
    t = river_track()
    assert max(math.dist((a[0], a[1]), (b[0], b[1])) for a, b in zip(t, t[1:] + t[:1])) < 0.1


# ---------------------------------------------------------------- the mobs
def _mob(identifier, box, seats=None, props=None, persistent=True, interact=None):
    desc = {"identifier": identifier, "is_spawnable": False, "is_summonable": True}
    if props:
        desc["properties"] = props
    comp = {
        "minecraft:type_family": {"family": ["park_ride", "inanimate"]},
        "minecraft:collision_box": {"width": box[0], "height": box[1]},
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:damage_sensor": {"triggers": [{"cause": "void", "deals_damage": "yes"},
                                                 {"cause": "all", "deals_damage": "no"}]},
        "minecraft:fire_immune": {},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True,
                                 "breathes_solids": True},
        "minecraft:conditional_bandwidth_optimization": {},
    }
    if seats:
        ride = {"seat_count": len(seats), "family_types": ["player"], "pull_in_entities": False,
                "crouching_skip_interact": True,
                "seats": [{"position": s, "min_rider_count": 0, "max_rider_count": len(seats)} for s in seats]}
        if interact:
            ride["interact_text"] = interact
        comp["minecraft:rideable"] = ride
    if persistent:
        comp["minecraft:persistent"] = {}
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {"description": desc, "components": comp}}


def _client(identifier, textures, geometry, controller):
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": identifier, "materials": {"default": "entity_alphatest"}, "textures": textures,
        "geometry": {"default": geometry}, "render_controllers": [controller]}}}


SLIDE_SEAT = [0.0, -0.2, 0.0]        # where a player sits on a slide's seat (the seat is ON the chute; UNSEEN)
TUBE_SEAT = [0.0, 0.2, 0.0]          # ...and in a rubber ring (the ring's middle is on the water's top; UNSEEN)


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    plain = "controller.render.park.ride_plain"
    controllers = {plain: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                           "textures": ["Texture.default"]}}
    # the chutes
    palette = M.Palette()
    sizes = {}
    for key, chute in CHUTES.items():
        short = IDS[key.split("_")[0] + "_chute"].split(":")[1]
        geo, n = M.chute_model(f"geometry.park.{short}", chute, palette)
        sizes[key] = n
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
    palette.image().save(folder / "chutes.png")
    for key in CHUTES:
        ident = IDS[key.split("_")[0] + "_chute"]
        short = ident.split(":")[1]
        pack.json(pack.bp / f"entities/{short}.json", _mob(ident, (0.1, 0.1)))
        pack.json(pack.rp / f"entity/{short}.entity.json", _client(ident, {"default": "textures/park/entity/chutes"},
                                                                    f"geometry.park.{short}", plain))
    # the rubber rings: one model, a picture for each colour (park:colour)
    tp = M.Palette()
    geo, n = M.tube_model("geometry.park.tube", tp)
    sizes["tube"] = n
    pack.json(pack.rp / "models/entity/tube.geo.json", geo)
    for i, (a, b) in enumerate(TUBE_COLOURS):
        cols = M.tube_colours(a, b)
        tp.image(lambda k: cols[k]).save(folder / f"tube_{i}.png")
    nt = len(TUBE_COLOURS)
    pack.json(pack.bp / "entities/tube.json", _mob(IDS["tube"], (1.1, 0.5), seats=[TUBE_SEAT], interact="action.park.ride",
                                                   props={"park:colour": {"type": "int", "range": [0, nt - 1], "default": 0,
                                                                          "client_sync": True}}))
    controllers["controller.render.park.tube"] = {
        "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(nt)]}},
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {nt - 1})]"]}
    pack.json(pack.rp / "entity/tube.entity.json", _client(IDS["tube"], {f"c{i}": f"textures/park/entity/tube_{i}" for i in range(nt)},
                                                           "geometry.park.tube", "controller.render.park.tube"))
    # the slide seat: nothing to see
    pack.json(pack.rp / "models/entity/slide_seat.geo.json", M.empty_model("geometry.park.slide_seat"))
    from PIL import Image
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(folder / "slide_seat.png")
    pack.json(pack.bp / "entities/slide_seat.json", _mob(IDS["seat"], (0.3, 0.3), seats=[SLIDE_SEAT], persistent=False))
    pack.json(pack.rp / "entity/slide_seat.entity.json", _client(IDS["seat"], {"default": "textures/park/entity/slide_seat"},
                                                                 "geometry.park.slide_seat", plain))
    pack.json(pack.rp / "render_controllers/slides.render_controllers.json", {"format_version": "1.8.0",
                                                                               "render_controllers": controllers})
    for key, name in (("seat", "Slide"), ("tube", "Rubber Ring"), ("little_chute", "Little Slide"),
                      ("twister_chute", "Twister Slide")):
        pack.lang(f"entity.{IDS[key]}.name", name)
    pack.lang("action.park.ride", "Ride")
    return sizes


def build(pack):
    check()
    sizes = build_mobs(pack)
    print("slides: model boxes", sizes)


# ---------------------------------------------------------------- the table for the script
def table_js():
    check()
    tr = tracks()
    slides = {}
    for key in CHUTES:
        g = GO[key]
        slides[key] = {**g, "track": tr[key]["pts"], "hit": tr[key]["hit"], "land": tr[key]["pts"][-1],
                       "ticks": len(tr[key]["pts"])}
    rivers = {"lazy_river": {**RIVER_GO, "track": river_track()}}
    return ("// MADE BY tools/make_park.py from tools/park/things/slides.py - change it there, not here.\n"
            f"export const SL = {json.dumps(SL)};\n"
            f"export const IDS = {json.dumps(IDS)};\n"
            f"export const SOUNDS = {json.dumps(SOUNDS)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const TUBE_COLOURS = {len(TUBE_COLOURS)};\n"
            f"export const WATER_TOP = {WATER_TOP};\n"
            f"export const SLIDES = {json.dumps(slides)};\n"
            f"export const RIVERS = {json.dumps(rivers)};\n")
