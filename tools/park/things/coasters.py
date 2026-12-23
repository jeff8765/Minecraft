"""Coasters for the Water Park: a spiral slide and two water coasters.

    spiral_slide   Spiral Slide: a tall round tower with a slide that corkscrews round it three times, then shoots
                   into a splash pool. Played like the other slides (the "slide" brain of scripts/brains/slides.js):
                   guests climb and slide; a player steps onto the top.
    loop_coaster   Loop Coaster: a little boat car glides round a flat ring of track (a circle with a gap in it:
                   the track comes in at one side of the gap and leaves at the other), then goes up a lift hill,
                   down the other side with a splash, and back to the station.
    tall_coaster   Tall Water Coaster: the park's biggest ride: a train of three boats, a lift hill 15 blocks high, a
                   big drop, a hill, two banked turns, a big splash-down pool, back to the station.

Guests and players ride the coasters (scripts/brains/coasters.js, brain "coaster"): tap a car at the station to get
in; it leaves a moment later; sneak to get off (from up high you float down); at the end you are put on the
platform. A car nobody sits in waits at the station.

How a thing is written: tools/park/plan.py. Paths, physics, track and car models: tools/park/coasters_models.py
(the spiral's chute: tools/park/slides_models.py). Numbers for the script -> scripts/coasters_table.js.
Notes: ParkAddon/design/coasters.md.
"""
import json
import math

from .. import coasters_models as CM
from .. import slides_models as SM
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID
from ..plan import AIR, WATER, facing, ladder, lantern, thing
from . import slides as SL

IDS = {"spiral_chute": "park:spiral_chute", "loop_track": "park:loop_track", "tall_track": "park:tall_track",
       "raft": "park:coaster_raft", "car": "park:coaster_car"}
BRAINS = ["brains/coasters.js"]

QUARTZ = "minecraft:smooth_quartz"
WHITE_C = "minecraft:white_concrete"
POOL_FLOOR = "minecraft:light_blue_concrete"
FENCE = "minecraft:birch_fence"
WATER_TOP = SL.WATER_TOP

# ---- the script's numbers
CO = {
    "WAIT": 60,              # ticks a car waits at the station once somebody sits in it (others may still get in)
    "CLOSE": 14,             # ...guests stop getting in this many ticks before it goes
    "CLACK": 5,              # a clack on the lift every this many ticks
    "SAFE_FALL": 2.5,        # a player who gets off higher than this floats down (Slow Falling)
    "WALK": 2.4,             # guests walk this fast on a ride (blocks a second)
    "AGAIN": 20,             # ticks after a ride before you can get in again
    "SPLASH_N": 14,          # splash particles a splash-down makes
    "HP": CM.HP, "BENCH": CM.BENCH,
}
SOUNDS = {"clack": ["random.click", 1.6, 0.35], "go": ["note.bell", 1.2, 0.8], "wheee": ["mob.bat.takeoff", 1.0, 0.8],
          "splash": ["random.splash", 0.8, 1.0], "land": ["random.pop", 1.2, 0.7]}
SAYS = {
    "on": "§bAll aboard!§r It goes in a moment... §7(sneak to get off)",
    "go": "§eHere we go!§r §7(sneak to get off)",
    "busy": "§7The coaster is out on the track - wait for it to come back!",
    "landed": ["§aWhat a ride!§r Tap a car to go again.", "§bSPLASH!§a That was AWESOME!", "§aAgain! Again!"],
    "cheer": ["Wheee!", "AAAAH!", "Woo-hoo!", "Faster!", "Hands up!"],
    "ring": ["Round and round!", "Wheee, in a circle!", "Look, a palm tree!"],
    "splash": ["SPLASH!", "I'm soaked!", "Again! Again!", "Best ride ever!"],
    "wait": ["Here we go!", "I'm a bit scared...", "Front seat!", "Clack, clack, clack..."],
}

# ================================================================ the Spiral Slide (10 x 13)
# A round tower (5 x 5 without its corners, x 2..6, z 2..6, 12 high: you stand on it at y 13) with a door at the
# front (x 4, z 2) and a ladder up the middle (x 4, z 4). The chute starts on the tower's right side (x 8, z 4.5)
# heading toward the back, corkscrews round the tower three times (radius 3.5 round (4.5, 4.5); seen from above it
# turns toward the right), and its last bit runs straight back into the pool (water x 7..8, z 7..11).
SP_C, SP_R = (4.5, 4.5), 3.5
SP_TURNS = 3
SP_HELIX = SP_TURNS * 2 * math.pi * SP_R
SP_FRONT = SP_HELIX - 0.5 * math.pi * SP_R          # (the last time the chute passes over the door)
SP_EXIT = 3.0
SPIRAL_CHUTE = {
    "line": [("arc", SP_C, SP_R, -SP_TURNS * 2 * math.pi, 0.0), ("line", (8.0, 4.5), (8.0, 12.2))],
    "chute_len": SP_HELIX + SP_EXIT,
    "H": SM.hermite([(0.0, 13.0, -0.165), (SP_FRONT, 3.35, -0.2), (SP_HELIX, 2.0, -0.25), (SP_HELIX + SP_EXIT, 0.95, 0.0)]),
    "cuts": [k * math.pi * SP_R for k in range(1, 2 * SP_TURNS)] + [SP_HELIX, SP_HELIX + SP_EXIT],
    "width": 1.0, "rail_w": 2, "rail_h": 5, "floor": 3, "ground": 1.0, "solid_below": 1.15,
    "posts": [(SP_C[0] + (SP_R - 0.38) * math.cos(a), SP_C[1] + (SP_R - 0.38) * math.sin(a))
              for a in (math.pi / 4, 3 * math.pi / 4, -3 * math.pi / 4, -math.pi / 4)],
    "origin": (4.5, 13.5, 0.5),                     # (in the open air in front of the tower's top)
    "water_top": WATER_TOP,
    "colour": lambda kind, u: hexc("2fc4b2") if kind == "rail" else (hexc("ff8a2a") if math.floor(u * 40) % 2 else hexc("ffd23f")),
    "post_colour": hexc("e8eef2"),
}
SPIRAL_PHYS = {"G": 11.0, "F": 1.25, "V0": 1.0, "VMIN": 0.6, "VMAX": 7.0, "START": 0.1,
               "WATER_F": 8.0, "SINK": 0.5, "SINK_LEN": 1.2, "STOP": 0.5}
SPIRAL_GO = {
    "queue": [[3.5, 1, 0.5], [5.5, 1, 0.5], [2.5, 1, 0.5]],
    "in": [[4.5, 1, 0.5, "walk", "WALK"], [4.5, 1, 2.5, "walk", "WALK"], [4.5, 1, 3.5, "walk", "WALK"],
           [4.5, 1, 4.5, "walk", "WALK"], [4.5, 13, 4.5, "climb", "CLIMB"], [7.3, 13, 4.5, "walk", "WALK"]],
    "wait_yaw": -90,
    "out": [[7.5, 0.35, 10.5, "swim", "SWIM"], [9.5, 1, 10.5, "walk", "WALK"], [9.5, 1, 0.5, "walk", "WALK"]],
    "start": [7.0, 9.0, 4.0, 5.0, 12.7, 13.7],
    "box": [0, 10, 0, 13],
}
_ROUND = [(x, z) for x in range(2, 7) for z in range(2, 7) if (x in (2, 6)) + (z in (2, 6)) < 2]
_SP_BANDS = {3: "minecraft:cyan_concrete", 6: "minecraft:orange_concrete", 9: "minecraft:cyan_concrete",
             12: "minecraft:orange_concrete"}
_SP_TOP = [(x, z) for x, z in _ROUND if (x in (2, 6)) or (z in (2, 6))]


def _spiral_blocks():
    out = [(QUARTZ, 0, 0, 0, 9, 0, 12),
           ("minecraft:cyan_terracotta", 4, 0, 0, 4, 0, 1),
           # the splash pool (2 deep) at the back right
           (WHITE_C, 6, -1, 6, 9, -1, 12), (POOL_FLOOR, 7, -2, 7, 8, -2, 11), (WATER, 7, -1, 7, 8, 0, 11)]
    for y in range(1, 13):
        b = _SP_BANDS.get(y, WHITE_C)
        for x, z in _ROUND:
            out.append((b, x, y, z, x, y, z))
    out += [(AIR, 4, 1, 2, 4, 2, 3), (AIR, 4, 1, 4, 4, 12, 4), (ladder("-z"), 4, 1, 4, 4, 12, 4),
            ("minecraft:yellow_concrete", 7, 12, 4, 7, 12, 4)]
    # a railing round the top (open toward the chute), posts and a pointed roof
    for x, z in _SP_TOP:
        if (x, z) != (6, 4):
            out.append((FENCE, x, 13, z, x, 13, z))
    out += [(FENCE, 7, 13, 3, 7, 13, 3), (FENCE, 7, 13, 5, 7, 13, 5)]
    out += [(FENCE, x, 14, z, x, 14, z) for x, z in ((3, 3), (5, 3), (3, 5), (5, 5))]
    for x, z in _ROUND:
        out.append(("minecraft:orange_wool" if (x + z) % 2 else "minecraft:white_wool", x, 15, z, x, 15, z))
    out += [("minecraft:orange_wool", 3, 16, 3, 5, 16, 5), ("minecraft:white_wool", 4, 17, 4, 4, 17, 4),
            (lantern(True), 4, 14, 3, 4, 14, 3),
            (facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0)]
    return out


SPIRAL_SLIDE = thing(
    "spiral_slide", "Spiral Slide", "rides", 1400, (10, 13), _spiral_blocks(),
    "A tall round tower with a slide that corkscrews round and round it THREE times - you get dizzy just looking at "
    "it! Climb the ladder inside, then whizz all the way down into the pool. Step onto the top to have a go yourself.",
    brain="slide", high=17, stars=2, ticket=4, fun=13, cap=4, time=(14, 22), says_key="ride", enter=(4, -1),
    mobs=[{"id": IDS["spiral_chute"], "at": SPIRAL_CHUTE["origin"], "yaw": 0}])

# ================================================================ the Loop Coaster (15 x 13)
# Seen from above a letter C: a level ring of track (radius 3.25, 310 degrees of it) round a little palm island,
# with its gap at the front. The track comes into the gap's right end and leaves from its left end, each through a
# short curve the other way, so the two run out of the gap side by side (1.6 apart) and never cross. The ride: the
# station on the right side (the boat stops at x 11.75, z 4, facing the front), a U-turn into the gap, round the
# ring (a level, gentle glide), out along the front, up the left side and along the back (a long gentle lift to
# 6.6), over the top at the back right corner, down the right side with a splash through the water and into the
# station again.
RING_C, RING_R, RING_GAP = (6.5, 7.0), 3.25, math.radians(50)     # the ring: middle, radius, the gap (an angle)
_A0 = -math.pi / 2 + RING_GAP / 2                   # where the track comes into the ring (its front right)...
_A1 = 3 * math.pi / 2 - RING_GAP / 2                # ...and leaves it (front left), going round to the left
_RHO = 1.0                                          # the little curves the other way at the gap's two ends
_C2R = (RING_C[0] + (RING_R + _RHO) * math.cos(_A0), RING_C[1] + (RING_R + _RHO) * math.sin(_A0))
_C2L = (RING_C[0] + (RING_R + _RHO) * math.cos(_A1), RING_C[1] + (RING_R + _RHO) * math.sin(_A1))
_XIN, _XOUT = _C2R[0] - _RHO, _C2L[0] + _RHO          # the straights into and out of the gap
_ZG = _C2R[1]                                       # where they meet the little curves
_XS = 11.75                                         # the station's line (the car stops at z 4, facing the front)
_UC, _UR = ((_XS + _XIN) / 2, _ZG), (_XS - _XIN) / 2  # the U-turn from the station into the gap
_ZB = 11.85                                         # the back straight
_ZL = _ZB - 1.5
_FLAT = 1.25
_LIFT_LEN = (_ZL - 2.4) + 0.75 * math.pi + (_XS - 1.5 - 2.5)
LOOP_PIECES = [
    {"kind": "plan", "segs": [("line", (_XS, 4.0), (_XS, _ZG)), ("arc", _UC, _UR, 0.0, -math.pi)],
     "h": [(0.0, _FLAT, 0.0), (12.0, _FLAT, 0.0)]},
    {"kind": "plan", "segs": [("arc", _C2R, _RHO, math.pi, _A0 + math.pi)], "h": [(0.0, _FLAT, 0.0), (2.0, _FLAT, 0.0)]},
    {"kind": "plan", "segs": [("arc", RING_C, RING_R, _A0, _A1)],
     "h": [(0.0, _FLAT, 0.0), (20.0, _FLAT, 0.0)], "marks": [(0.0, RING_R * (_A1 - _A0), "ring")]},
    {"kind": "plan", "segs": [("arc", _C2L, _RHO, _A1 - math.pi, 0.0), ("line", (_XOUT, _ZG), (_XOUT, 2.4)),
                              ("arc", (_XOUT - 1.5, 2.4), 1.5, 0.0, -math.pi / 2), ("line", (_XOUT - 1.5, 0.9), (2.5, 0.9)),
                              ("arc", (2.5, 2.4), 1.5, -math.pi / 2, -math.pi)],
     "h": [(0.0, _FLAT, 0.0), (12.0, _FLAT, 0.0)]},
    # the lift: up the left side, round the back left corner and along the back
    {"kind": "plan", "segs": [("line", (1.0, 2.4), (1.0, _ZL)), ("arc", (2.5, _ZL), 1.5, math.pi, math.pi / 2),
                              ("line", (2.5, _ZB), (_XS - 1.5, _ZB))],
     "h": [(0.0, _FLAT, 0.0), (1.0, _FLAT, 0.0), (_LIFT_LEN, 6.6, 0.0)], "marks": [(0.9, _LIFT_LEN, "lift")]},
    {"kind": "plan", "segs": [("arc", (_XS - 1.5, _ZL), 1.5, math.pi / 2, 0.0)],
     "h": [(0.0, 6.6, 0.0), (0.75 * math.pi, 6.0, -0.6)], "bank": 15},
    # over the top and down the right side, splash, into the station
    {"kind": "plan", "segs": [("line", (_XS, _ZL), (_XS, 4.0))],
     "h": [(0.0, 6.0, -0.6), (3.5, 0.55, 0.0), (4.9, 0.55, 0.0), (_ZL - 4.0, _FLAT, 0.0)], "marks": [(3.0, 5.1, "bare")]},
]
LOOP_PHYS = {"G": 9.8, "F": 0.15, "D": 0.012, "WATER": 3.0, "WATER_D": 0.25, "LIFT": 3.0, "LAUNCH": 2.5, "VMIN": 1.2,
             "VMAX": 12.0, "PUSH": 2.6, "IN": 1.6, "BRAKE": 5.0, "BRAKE_LEN": 3.0, "CRAWL": 0.8, "water_top": WATER_TOP}
LOOP_TRACK = {"hw": 0.65, "th": 0.19, "rw": 0.13, "rh": 0.38, "post_gap": 1.6, "post_colour": hexc("e8eef2"),
              "origin": (6.5, 1.5, 4.6),
              "colour": lambda kind, s, tags: {"wall": hexc("ffd23f"), "lift": hexc("8a96a3") if int(s * 3) % 2 else hexc("5d6873"),
                                               "floor": hexc("3fb8e8")}[kind]}
LOOP_GO = {
    "car": "raft", "cars": 1, "rows": 2, "gap": 0.0, "colours": [("ff4f6f", "fbfbf4", "3f8fe0")],
    "queue": [[13.5, 1, 4.5], [13.5, 1, 3.5], [13.5, 1, 2.5], [13.5, 1, 1.5]],   # the platform: x 13
    "exit": [13.5, 1, 5.5],
    "platform": [13.5, 1, 4.0],         # where a player is put after a ride
    "box": [0, 15, 0, 13],
}

# ================================================================ the Tall Water Coaster (27 x 15)
# The station at the front (the front boat stops at x 8.5, z 2, facing +x), the lift hill along the front up to
# 15.5, a turn round the right end at the top, the big drop along z 8.5 (toward -x), a hill, a banked turn to the
# left, a banked U-turn to the right at the back left, a straight run toward the front through the big splash pool
# (x 1..4, z 5..10), a last turn and the station.
TALL_PIECES = [
    {"kind": "plan", "segs": [("line", (8.5, 2.0), (23.5, 2.0))],
     "h": [(0.0, 1.25, 0.0), (1.0, 1.25, 0.0), (15.0, 15.5, 0.0)], "marks": [(0.9, 15.0, "lift")]},
    {"kind": "plan", "segs": [("arc", (23.5, 5.25), 3.25, -math.pi / 2, math.pi / 2)],
     "h": [(0.0, 15.5, 0.0), (3.25 * math.pi, 14.4, -0.3)], "bank": 20},
    {"kind": "plan", "segs": [("line", (23.5, 8.5), (10.0, 8.5))],
     "h": [(0.0, 14.4, -0.3), (7.0, 1.8, 0.0), (10.5, 6.2, 0.0), (13.5, 3.2, 0.0)]},
    {"kind": "plan", "segs": [("arc", (10.0, 11.0), 2.5, -math.pi / 2, -math.pi)],
     "h": [(0.0, 3.2, 0.0), (2.5 * math.pi / 2, 4.4, 0.3)], "bank": 35},
    {"kind": "plan", "segs": [("arc", (5.0, 11.0), 2.5, 0.0, math.pi)],
     "h": [(0.0, 4.4, 0.3), (2.5, 5.0, 0.0), (2.5 * math.pi, 1.6, -0.5)], "bank": 35},
    {"kind": "plan", "segs": [("line", (2.5, 11.0), (2.5, 4.5))],
     "h": [(0.0, 1.6, -0.5), (2.0, 0.5, 0.0), (5.0, 0.5, 0.0), (6.5, 1.25, 0.0)],
     "marks": [(1.4, 5.6, "bare"), (5.0, 6.5, "push")]},
    {"kind": "plan", "segs": [("arc", (5.0, 4.5), 2.5, math.pi, 1.5 * math.pi)],
     "h": [(0.0, 1.25, 0.0), (2.5 * math.pi / 2, 1.25, 0.0)], "marks": [(0.0, 2.5 * math.pi / 2, "push")]},
    {"kind": "plan", "segs": [("line", (5.0, 2.0), (8.5, 2.0))], "h": [(0.0, 1.25, 0.0), (3.5, 1.25, 0.0)],
     "marks": [(0.0, 3.5, "push")]},
]
TALL_PHYS = {"G": 9.8, "F": 0.2, "D": 0.04, "WATER": 6.0, "WATER_D": 0.35, "LIFT": 3.0, "LAUNCH": 2.0, "VMIN": 1.2,
             "VMAX": 13.0, "PUSH": 3.0, "IN": 1.8, "BRAKE": 4.0, "BRAKE_LEN": 5.0, "CRAWL": 0.8, "water_top": WATER_TOP}
TALL_TRACK = {"hw": 0.65, "th": 0.19, "rw": 0.13, "rh": 0.38, "post_gap": 2.0, "post_size": 2, "post_colour": hexc("e8eef2"),
              "origin": (14.0, 1.5, 5.0),
              "colour": lambda kind, s, tags: {"wall": hexc("e8463c"), "lift": hexc("8a96a3") if int(s * 3) % 2 else hexc("5d6873"),
                                               "floor": hexc("3f8fe0")}[kind]}
TALL_GO = {
    "car": "car", "cars": 3, "rows": 1, "gap": 1.45,
    "colours": [("ffd23f", "fbfbf4", "e8463c"), ("6fe06a", "fbfbf4", "3f8fe0"), ("b07ae8", "fbfbf4", "ffd23f")],
    "queue": [[5.5, 1, 0.5], [6.5, 1, 0.5], [7.5, 1, 0.5], [8.5, 1, 0.5], [4.5, 1, 0.5], [9.5, 1, 0.5]],
    "exit": [9.5, 1, 0.5],
    "platform": [7.5, 1, 0.5],
    "box": [0, 27, 0, 15],
}

PATHS = {}


def path(key):
    if key not in PATHS:
        PATHS[key] = CM.build_path({"loop_coaster": LOOP_PIECES, "tall_coaster": TALL_PIECES}[key])
    return PATHS[key]


def _water_cells(key, size):
    """The squares of a coaster's water: under the track where it has no floor (it runs through the water)."""
    cells = set()
    w, d = size
    for q in path(key):
        if "bare" not in q["tags"]:
            continue
        x, _, z = q["p"]
        for bx in range(math.floor(x - 0.9), math.floor(x + 0.9) + 1):
            for bz in range(math.floor(z - 0.9), math.floor(z + 0.9) + 1):
                if 0 <= bx < w and 0 <= bz < d and math.hypot(bx + 0.5 - x, bz + 0.5 - z) < 0.95:
                    cells.add((bx, bz))
    return sorted(cells)


def _station(x0, x1, roof, wool):
    """A painted platform at the front (z 0) and a stripy roof on four posts over the station (x0..x1, z 0..3)."""
    out = [("minecraft:yellow_concrete", x0, 0, 0, x1, 0, 0)]
    for x in (x0, x1):
        for z in (0, 3):
            out.append((FENCE, x, 1, z, x, roof - 1, z))
    for x in range(x0, x1 + 1):
        for z in range(0, 4):
            out.append((wool if (x + z) % 2 else "minecraft:white_wool", x, roof, z, x, roof, z))
    out.append((lantern(True), (x0 + x1) // 2, roof - 1, 1, (x0 + x1) // 2, roof - 1, 1))
    return out


def _loop_blocks():
    out = [(QUARTZ, 0, 0, 0, 14, 0, 12)]
    # the island in the ring: grass, a palm, a ring of sand
    for x in range(3, 10):
        for z in range(3, 10):
            d = math.hypot(x + 0.5 - RING_C[0], z + 0.5 - RING_C[1])
            if d < 2.1:
                out.append(("minecraft:sand" if d > 1.3 else "minecraft:grass_block", x, 0, z, x, 0, z))
    out += SL._palm(6, 6 if RING_C[1] < 7 else 7, 4)
    for x, z in _water_cells("loop_coaster", (15, 13)):
        out += [(POOL_FLOOR, x, -1, z, x, -1, z), (WATER, x, 0, z, x, 0, z)]
    # the station: a painted platform on the right (x 13) and a stripy roof on four posts
    out.append(("minecraft:yellow_concrete", 13, 0, 0, 13, 0, 6))
    for x in (10, 14):
        for z in (3, 5):
            out.append((FENCE, x, 1, z, x, 3, z))
    for x in range(10, 15):
        for z in range(3, 6):
            out.append(("minecraft:red_wool" if (x + z) % 2 else "minecraft:white_wool", x, 4, z, x, 4, z))
    out.append((lantern(True), 12, 3, 4, 12, 3, 4))
    out.append((facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0))
    return out


def _tall_blocks():
    out = [(QUARTZ, 0, 0, 0, 26, 0, 3), (QUARTZ, 0, 0, 4, 5, 0, 14), (QUARTZ, 6, 0, 4, 26, 0, 14),
           ("minecraft:grass_block", 7, 0, 4, 20, 0, 6),
           # the splash pool (2 deep)
           (WHITE_C, 0, -1, 4, 5, -1, 11), (POOL_FLOOR, 1, -2, 5, 4, -2, 10), (WATER, 1, -1, 5, 4, 0, 10)]
    out += _station(4, 9, 4, "minecraft:blue_wool")
    out.append((facing(SIGN_ID, "-z"), 26, 1, 0, 26, 1, 0))
    return out


LOOP_COASTER = thing(
    "loop_coaster", "Loop Coaster", "rides", 2400, (15, 13), _loop_blocks(),
    "A little water coaster! The boat glides round and round a ring of water track (with a palm tree in the "
    "middle), then clack-clack-clacks up the hill, whooshes down the other side and SPLASH! Tap the boat to ride.",
    brain="coaster", high=10, stars=3, ticket=5, fun=17, cap=4, time=(15, 25), says_key="ride", enter=(13, -1),
    mobs=[{"id": IDS["loop_track"], "at": LOOP_TRACK["origin"], "yaw": 0}])

TALL_COASTER = thing(
    "tall_coaster", "Tall Water Coaster", "rides", 4000, (27, 15), _tall_blocks(),
    "The biggest ride in the park! A train of three boats goes up, up, UP a giant hill, then down the big drop, over "
    "a hill, round two leaning turns and into the splash pool with an enormous SPLASH. Tap a boat to ride.",
    brain="coaster", high=19, stars=4, ticket=7, fun=22, cap=6, time=(20, 32), says_key="ride", enter=(7, -1),
    mobs=[{"id": IDS["tall_track"], "at": TALL_TRACK["origin"], "yaw": 0}])

THINGS = [SPIRAL_SLIDE, LOOP_COASTER, TALL_COASTER]
GO = {"loop_coaster": LOOP_GO, "tall_coaster": TALL_GO}
PHYS = {"loop_coaster": LOOP_PHYS, "tall_coaster": TALL_PHYS}
TRACKS = {"loop_coaster": LOOP_TRACK, "tall_coaster": TALL_TRACK}


# ---------------------------------------------------------------- pictures for the kits
def icon_spiral():
    return outline(grid([
        "......OWOW......",
        "......P..P......",
        "...yyyTTTTyy....",
        "..o...TTTT..o...",
        "...ccyTTTTyy....",
        "......TTTT..o...",
        "...yyyTTTTyc....",
        "..o...TTTT..o...",
        "...ccyTTTTyy....",
        "......TTTT..o...",
        "...yyyTTTTyc....",
        "..o...TTTT..o...",
        "...ccyTTTTyyyy..",
        "QQQQQQTTTTQbbwbQ",
        "QQQQQQQQQQQQQQQQ",
        "................",
    ], {"O": "ff8a2a", "W": "fbfbf4", "P": "d8c48a", "T": "fbfbf4", "y": "ffd23f", "o": "ff8a2a", "c": "2fc4b2",
        "Q": "f4f1e6", "b": "3fa8e8", "w": "ffffff"}))


def icon_loop():
    return outline(grid([
        "...........Y....",
        "..........Y.Y...",
        ".........Y...Y..",
        ".........P...Y..",
        "...G.....P....Y.",
        "..GGG....P....Yw",
        ".GGTGG...P....bb",
        "..YTYYY..P...bbb",
        ".YYTbbYY.P..bbbb",
        "YYbTbbbYYPbbbbb.",
        "YbbbbbbbbYbbbb..",
        "YYbbbbbYY.......",
        ".YYYbYYYRR......",
        "...Y.Y.RRRR.....",
        "QQQQQQQQQQQQQQQQ",
        "................",
    ], {"Y": "ffd23f", "R": "ff4f6f", "P": "e8eef2", "b": "3fa8e8", "w": "ffffff", "Q": "f4f1e6", "G": "3fa83a",
        "T": "8a5a2b"}))


def icon_tall():
    return outline(grid([
        "..........RR....",
        ".........R..R...",
        "........R....R..",
        ".......R.P...R..",
        "......R..P....R.",
        ".....R...P....R.",
        "....R....P.....R",
        "...R.....P.RR..R",
        "..R......PR..R.R",
        ".R.......R...PRR",
        "R..yyg..RP...P.R",
        "RRRRRRRRRP...P..",
        "P..P...P.P..bwbb",
        "P..P...P.P.bbbbb",
        "QQQQQQQQQQQQQQQQ",
        "................",
    ], {"R": "e8463c", "P": "e8eef2", "y": "ffd23f", "g": "6fe06a", "b": "3fa8e8", "w": "ffffff", "Q": "f4f1e6"}))


SPIRAL_SLIDE["_icon"] = icon_spiral()
LOOP_COASTER["_icon"] = icon_loop()
TALL_COASTER["_icon"] = icon_tall()


# ---------------------------------------------------------------- the rides (one place a tick)
def spiral_track():
    pts, speeds, hit = SM.slide_track(SPIRAL_CHUTE, SPIRAL_PHYS)
    return {"pts": pts, "speeds": speeds, "hit": hit}


RIDES = {}


def ride(key):
    """-> {"s": front car's distance per tick, "speeds", "frames": [[x, y, z, yaw, pitch, roll] per car] per tick,
    "lift": [first, last tick on the lift], "drop": tick, "ring": [first, last tick in the ring] or None,
    "splash": [[tick, car]]}"""
    if key in RIDES:
        return RIDES[key]
    P = path(key)
    G = GO[key]
    svals, speeds = CM.ride(P, PHYS[key])
    frames = CM.car_frames(P, svals, G["cars"], G["gap"], CM.HP)
    tags = [CM.frame_at(P, s)["tags"] for s in svals]
    lift = [k for k, t in enumerate(tags) if "lift" in t]
    top = lift[-1] if lift else 0
    drop = next((k for k in range(top, len(svals)) if speeds[k] > 6.0), top + 10)
    ring = [k for k, t in enumerate(tags) if "ring" in t] or None
    splash = []
    for c in range(G["cars"]):
        wet = False
        for k, s in enumerate(svals):
            y = CM.frame_at(P, s - c * G["gap"])["p"][1]
            if not wet and y < WATER_TOP and k > top:
                splash.append([k, c])
                wet = True
    RIDES[key] = {"s": svals, "speeds": speeds, "frames": frames, "lift": [lift[0], lift[-1]] if lift else [0, 0],
                  "drop": drop, "ring": [ring[0], ring[-1]] if ring else None, "splash": splash}
    return RIDES[key]


def check():
    tr = spiral_track()
    pts = tr["pts"]
    assert max(math.dist(a, b) for a, b in zip(pts, pts[1:])) < 0.45
    assert all(b[1] <= a[1] + 1e-6 for a, b in zip(pts, pts[1:]))
    assert pts[-1][1] < WATER_TOP
    for key in GO:
        P = path(key)
        assert math.dist(P[0]["p"], P[-1]["p"]) < 1e-3, key                    # (the line closes)
        R = ride(key)
        lead = [f[0][:3] for f in R["frames"]]
        steps = [math.dist(a, b) for a, b in zip(lead, lead[1:])]
        assert max(steps) < 0.8, (key, max(steps))                            # (no jumps)
        assert math.dist(lead[0], lead[-1]) < 1e-3, key                       # (back where it started)
        assert min(R["speeds"][R["lift"][1]:-8]) >= PHYS[key]["VMIN"] - 1e-6


# ---------------------------------------------------------------- the mobs
def _mob(identifier, box, seats=None, props=None, persistent=True, interact=None):
    return SL._mob(identifier, box, seats=seats, props=props, persistent=persistent, interact=interact)


def _client(identifier, textures, geometry, controller, anims=None, scripts=None):
    out = SL._client(identifier, textures, geometry, controller)
    d = out["minecraft:client_entity"]["description"]
    if anims:
        d["animations"] = anims
    if scripts:
        d["scripts"] = scripts
    return out


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    plain = "controller.render.park.coaster_plain"
    controllers = {plain: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                           "textures": ["Texture.default"]}}
    sizes = {}
    palette = SM.Palette()
    # the spiral's chute (the slides' way) and the two coaster tracks (little cubes swept along the line)
    geos = {"spiral_chute": SM.chute_model("geometry.park.spiral_chute", SPIRAL_CHUTE, palette)}
    for key, tkey in (("loop_coaster", "loop_track"), ("tall_coaster", "tall_track")):
        spec = TRACKS[key]
        vox = CM.track_voxels(path(key), spec)
        CM.add_posts(vox, path(key), spec)
        geos[tkey] = CM.voxel_model(f"geometry.park.{tkey}", vox, spec["origin"], palette)
    for short, (geo, n) in geos.items():
        sizes[short] = n
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        ident = IDS[short]
        pack.json(pack.bp / f"entities/{short}.json", _mob(ident, (0.1, 0.1)))
        pack.json(pack.rp / f"entity/{short}.entity.json", _client(ident, {"default": "textures/park/entity/coaster_tracks"},
                                                                    f"geometry.park.{short}", plain))
    palette.image().save(folder / "coaster_tracks.png")
    # the cars: a model each kind, a picture each colour (park:colour), tipped by park:pitch / park:roll
    anims = {}
    for key, G in GO.items():
        short = IDS[G["car"]].split(":")[1]
        cp = SM.Palette()
        geo, n = CM.car_model(f"geometry.park.{short}", G["rows"], cp)
        sizes[short] = n
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        for i, (hull, trim, seat) in enumerate(G["colours"]):
            cols = CM.car_colours(hull, trim, seat)
            cp.image(lambda k: cols[k]).save(folder / f"{short}_{i}.png")
        nc = len(G["colours"])
        seats, _ = CM.car_seats(G["rows"])
        props = {"park:colour": {"type": "int", "range": [0, max(1, nc - 1)], "default": 0, "client_sync": True},
                 "park:pitch": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
                 "park:roll": {"type": "float", "range": [-90.0, 90.0], "default": 0.0, "client_sync": True}}
        pack.json(pack.bp / f"entities/{short}.json", _mob(IDS[G["car"]], (1.1, 0.8), seats=seats, props=props,
                                                           interact="action.park.coaster"))
        ctrl = f"controller.render.park.{short}"
        controllers[ctrl] = {
            "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(nc)]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {nc - 1})]"]}
        anims[f"animation.park.{short}.tilt"] = CM.car_animation()
        pack.json(pack.rp / f"entity/{short}.entity.json", _client(
            IDS[G["car"]], {f"c{i}": f"textures/park/entity/{short}_{i}" for i in range(nc)}, f"geometry.park.{short}", ctrl,
            anims={"tilt": f"animation.park.{short}.tilt"}, scripts={"animate": ["tilt"]}))
    pack.json(pack.rp / "animations/coasters.animation.json", {"format_version": "1.8.0", "animations": anims})
    pack.json(pack.rp / "render_controllers/coasters.render_controllers.json", {"format_version": "1.8.0",
                                                                                 "render_controllers": controllers})
    for key, name in (("spiral_chute", "Spiral Slide"), ("loop_track", "Loop Coaster"), ("tall_track", "Tall Water Coaster"),
                      ("raft", "Coaster Boat"), ("car", "Coaster Boat")):
        pack.lang(f"entity.{IDS[key]}.name", name)
    pack.lang("action.park.coaster", "Ride")
    return sizes


def build(pack):
    check()
    sizes = build_mobs(pack)
    print("coasters: model boxes", sizes)


# ---------------------------------------------------------------- the table for the script
def table_js():
    check()
    sp = spiral_track()
    spiral = {**SPIRAL_GO, "track": sp["pts"], "hit": sp["hit"], "land": sp["pts"][-1], "ticks": len(sp["pts"])}
    coasters = {}
    for key, G in GO.items():
        R = ride(key)
        _, places = CM.car_seats(G["rows"])
        coasters[key] = {"car": IDS[G["car"]], "cars": G["cars"], "per_car": len(places), "places": places,
                         "colours": len(G["colours"]), "queue": G["queue"], "exit": G["exit"], "platform": G["platform"],
                         "box": G["box"], "lift": R["lift"], "drop": R["drop"], "ring": R["ring"], "splash": R["splash"],
                         "ticks": len(R["frames"]), "frames": R["frames"]}
    return ("// MADE BY tools/make_park.py from tools/park/things/coasters.py - change it there, not here.\n"
            f"export const CO = {json.dumps(CO)};\n"
            f"export const IDS = {json.dumps(IDS)};\n"
            f"export const SOUNDS = {json.dumps(SOUNDS)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const WATER_TOP = {WATER_TOP};\n"
            f"export const SPIRAL = {json.dumps(spiral)};\n"
            f"export const COASTERS = {json.dumps(coasters, separators=(',', ':'))};\n")
