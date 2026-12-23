"""The kids' rides: the five rides of the Fishing Shack's Aquarium (tools/ocean/rides_*.py) made into things you buy
and build anywhere, turned any of four ways.

    trampoline      Jelly Trampoline: pink jelly pads in a little fenced square. Kids hop; a player who stands on a
                    pad is thrown up (about 2.5 blocks: never hurt). Sneak to stop.
    rocking_whales  Rocking Whales: two smiley whales on a mat that rock to and fro while somebody sits on them.
                    Tap a whale to sit on it.
    carousel        Seahorse Carousel: a striped pole and canopy; four seahorses go round and bob up and down to a
                    music box tune while anybody rides. Tap a seahorse.
    kiddie_slide    Playground Slide: a little tower with two ladders and two yellow lanes onto a soft mat.
    rainbow_slide   Rainbow Slide: a tall tower and a long rainbow chute on posts, round a level U-turn and down
                    onto a rainbow mat.

Kid guests (and grown-ups on the carousel and the Rainbow Slide) ride them; so does the player. What they do:
ParkAddon/behavior_pack/scripts/brains/kids.js (numbers and places -> scripts/kids_table.js). The seahorse, the
whale, the jelly pad and the pole are the Aquarium's own models (tools/ocean/rides_models.py); the chutes are made
like the slides module's (tools/park/slides_models.py: a mob whose model is the chute, a path worked out tick by
tick). Notes: ParkAddon/design/kids.md.

Every place is in the thing's OWN squares (tools/park/plan.py: x across, z from the front row to the back, y 0 the
ground's top layer, you stand at y 1).
"""
import json
import math

from ocean import rides_gen as OG
from ocean import rides_models as RM

from .. import blocks
from .. import slides_models as M
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID
from ..plan import facing, ladder, lantern, ring, boxes, thing

ENTITY_FORMAT = "1.21.40"
BRAINS = ["brains/kids.js"]
IDS = {"seat": "park:kids_seat", "seahorse": "park:seahorse_ride", "whale": "park:rocking_whale",
       "kiddie_chute": "park:kiddie_chute", "rainbow_chute": "park:rainbow_chute",
       "pad": "park:jelly_pad", "pole": "park:carousel_pole"}
RIDE_TEXT = "action.park.kids_ride"

WHITE_C, YELLOW_C, LBLUE_C, PINK_C, LIME_C = ("minecraft:white_concrete", "minecraft:yellow_concrete",
                                              "minecraft:light_blue_concrete", "minecraft:pink_concrete",
                                              "minecraft:lime_concrete")
QUARTZ = "minecraft:smooth_quartz"
FENCE = "minecraft:birch_fence"
MAT_TOP = 1 + 1 / 16        # the top of a carpet at y 1 (a slide's mat)
PAD_TOP = 1 + RM.PAD_HIGH / 16

# ---------------------------------------------------------------- the numbers the brain uses (-> kids_table.js)
K = {
    # ---- Jelly Trampoline (the Aquarium's numbers)
    "BOUNCE": OG.R["BOUNCE"],          # how hard a pad throws a player up (about 2.5 blocks: under 3, so no bump)
    "BOUNCE_EVERY": OG.R["BOUNCE_EVERY"],   # ticks between two bounces at most
    "HOPS": OG.R["HOPS"],              # a kid's go: this many hops...
    "HOP_HIGH": OG.R["HOP_HIGH"],      # ...this high (blocks)...
    "HOP_TIME": OG.R["HOP_TIME"],      # ...this long each (seconds)
    # ---- Seahorse Carousel
    "SPIN": OG.R["SPIN"],              # degrees a second at full speed
    "SPIN_UP": OG.R["SPIN_UP"],        # speeding up and slowing down (degrees a second, each second)
    "BOB": OG.R["BOB"],                # how far the seahorses bob up and down (blocks)
    "ROUNDS": OG.R["ROUNDS"],          # a guest's go: this many times round
    "NOTE_EVERY": OG.R["NOTE_EVERY"],  # ticks between the music box's notes
    "HOP_ON": 3.0,                     # a guest steps onto their seahorse this fast (blocks a second)
    # ---- Rocking Whales
    "ROCK": OG.R["ROCK"],              # how far a whale tips (degrees)...
    "ROCK_TIME": OG.R["ROCK_TIME"],    # ...seconds to rock forward and back
    "KID_ROCK": OG.R["KID_ROCK"],      # a kid's go (seconds)
    # ---- the slides
    "SEAT_UP": 0.0,                    # a slide rider's seat is this far above the chute's top
    "GAP": 24,                         # ticks between two riders starting down the same lane
    "AGAIN": 30,                       # ticks after a ride before stepping onto the top sits you down again
    "SAFE_FALL": 2.0,                  # a player who gets off higher than this floats down (Slow Falling)
    "WALK": 2.2,                       # guests walk this fast on a ride (blocks a second)...
    "CLIMB": 1.6,                      # ...and climb a ladder this fast
    "LAND": 1.2,                       # seconds a guest sits on the mat at the bottom, cheering
}
MUSIC = OG.MUSIC          # Twinkle Twinkle Little Star (note block steps, None = a rest)
SOUNDS = {**OG.SOUNDS}
SAYS = {
    "boing": OG.SAYS["boing"],
    "on_whale": OG.SAYS["on_whale"],
    "on_carousel": OG.SAYS["on_carousel"],
    "on_kiddie": OG.SAYS["on_slide"],
    "on_rainbow": OG.SAYS["on_giant"],
    "landed": OG.SAYS["landed"],
    "taken": "§7Somebody is riding that one - try another!",
    "busy": "§7Wait a moment - somebody is going down the slide!",
    "kid_bounce": OG.SAYS["kid_bounce"],
    "kid_whale": OG.SAYS["kid_whale"],
    "kid_carousel": OG.SAYS["kid_carousel"],
    "big_carousel": ["Round and round!", "How lovely!", "Just like when I was little!", "Wheee!"],
    "kid_slide": OG.SAYS["kid_slide"],
    "kid_rainbow": OG.SAYS["kid_giant"],
    "kid_climb": OG.SAYS["kid_climb"],
    "kid_land": OG.SAYS["kid_land"],
}


def _sign(x, z):
    return (facing(SIGN_ID, "-z"), x, 1, z, x, 1, z)


# ================================================================ Jelly Trampoline (5 x 5)
# A white floor, 3 x 3 jelly pads (x 1..3, z 1..3) inside a little fence with a gap at the front (x 2).
TRAMP = {"pads": [[x, z] for x in range(1, 4) for z in range(1, 4)], "top": PAD_TOP,
         "box": [1.0, 4.0, 1.0, 4.0],          # x0, x1, z0, z1 where a player's feet bounce
         "gate": [2.5, 1, 0.5]}                # guests come in (and go out) through the gap in the fence
_tr = [
    (WHITE_C, 0, 0, 0, 4, 0, 4),
    (PINK_C, 1, 0, 1, 3, 0, 3),
    (IDS["pad"], 1, 1, 1, 3, 1, 3),
    *boxes(FENCE, [(0, 1, 0, 4), (4, 1, 4, 4), (1, 4, 3, 4), (0, 0, 1, 0), (3, 0, 3, 0)], 1),
    (FENCE, 0, 2, 4, 0, 2, 4), (FENCE, 4, 2, 4, 4, 2, 4),
    (lantern(), 0, 3, 4, 0, 3, 4), (lantern(), 4, 3, 4, 4, 3, 4),
    ("minecraft:pink_carpet", 2, 1, 0, 2, 1, 0),
    _sign(4, 0),
]
TRAMPOLINE = thing(
    "trampoline", "Jelly Trampoline", "rides", 200, (5, 5), _tr,
    "Wobbly pink jelly pads in a little fence. Kids hop up and down - BOING! Stand on a pad yourself and up you go, "
    "again and again (you never get hurt). Hold sneak to stop.",
    brain="trampoline", high=5, stars=0, ticket=1, fun=5, cap=3, time=(6, 10), who="kids", says_key="ride")

# ================================================================ Rocking Whales (5 x 5)
# Two whales (x 1.5 and 3.5, z 2.5) on blue mats, looking at the front. A kid climbs on from the side.
WHALES = {"whales": [[1.5, 1.0, 2.5, 180.0], [3.5, 1.0, 2.5, 180.0]],      # x, y, z, yaw (180: looking at the front)
          "sides": [[0.5, 1, 2.5], [4.5, 1, 2.5]],                         # where a kid climbs on and off
          "kid_up": RM.WHALE_KID}
_wh = [
    (LBLUE_C, 0, 0, 0, 4, 0, 4),
    (WHITE_C, 1, 0, 1, 1, 0, 3), (WHITE_C, 3, 0, 1, 3, 0, 3),
    ("minecraft:blue_carpet", 1, 1, 1, 1, 1, 3), ("minecraft:blue_carpet", 3, 1, 1, 3, 1, 3),
    ("minecraft:yellow_carpet", 2, 1, 0, 2, 1, 4),
    (FENCE, 0, 1, 4, 0, 1, 4), (FENCE, 4, 1, 4, 4, 1, 4),
    (lantern(), 0, 2, 4, 0, 2, 4), (lantern(), 4, 2, 4, 4, 2, 4),
    _sign(4, 0),
]
ROCKING_WHALES = thing(
    "rocking_whales", "Rocking Whales", "rides", 250, (5, 5), _wh,
    "Two smiley blue whales on a soft mat. They rock to and fro while somebody sits on them - rock-a-bye whale! "
    "Tap a whale to climb on; sneak to get off.",
    brain="whales", high=3, stars=0, ticket=1, fun=5, cap=2, time=(6, 10), who="kids", says_key="ride")

# ================================================================ Seahorse Carousel (7 x 7)
# The striped pole in the middle (x 3, z 3), a red and white canopy on top (y 5), a round floor of carpets and a
# little fence with a gap at the front (x 3). Four seahorses go round the pole (radius 1.6).
CAROUSEL = {"centre": [3.5, 3.5], "radius": 1.6, "base": 1.5, "n": len(RM.SEAHORSE_COLOURS),
            "kid_up": RM.SEAHORSE_KID, "gate": [3.5, 1, 0.6], "music": [3.5, 3.5, 3.5]}


def _carousel():
    out = [(WHITE_C, 0, 0, 0, 6, 0, 6)]
    cx, cz = CAROUSEL["centre"]
    for x in range(7):
        for z in range(7):
            d = math.hypot(x + 0.5 - cx, z + 0.5 - cz)
            if (x, z) == (3, 3) or d > 2.6:
                continue
            out.append(("minecraft:white_carpet" if d < 1.2 else "minecraft:light_blue_carpet", x, 1, z, x, 1, z))
    out.append((IDS["pole"], 3, 1, 3, 3, 4, 3))
    for x in range(1, 6):
        for z in range(1, 6):
            if (x, z) == (3, 3):
                out.append(("minecraft:gold_block", 3, 5, 3, 3, 5, 3))
                continue
            a = math.atan2(z + 0.5 - cz, x + 0.5 - cx)
            red = int((a + math.pi) / (math.pi / 4)) % 2 == 0
            out.append(("minecraft:red_wool" if red else "minecraft:white_wool", x, 5, z, x, 5, z))
    out += [(lantern(True), x, 4, z, x, 4, z) for x in (1, 5) for z in (1, 5)]
    out += boxes(FENCE, [(0, 1, 0, 6), (6, 1, 6, 6), (1, 6, 5, 6), (1, 0, 2, 0), (4, 0, 6, 0)], 1)
    out.append(_sign(0, 0))
    return out


SEAHORSE_CAROUSEL = thing(
    "carousel", "Seahorse Carousel", "rides", 700, (7, 7), _carousel(),
    "Four happy seahorses go round and round under a striped roof, bobbing up and down to a music box tune. "
    "Tap a seahorse to ride it; sneak to get off.",
    brain="carousel", high=6, stars=1, ticket=3, fun=9, cap=4, time=(12, 20), says_key="ride")

# ================================================================ Playground Slide (4 x 8)
# A little tower (x 1..2, z 1; you stand on it at y 3) with a ladder up each lane's front (x 1 and x 2, z 0), two
# yellow lanes with red rails (x 1.5 and x 2.5) down to a soft blue mat (z 5..7).
KIDDIE_CHUTE = {
    "line": [("line", (1.5, 2.0), (1.5, 7.5))],     # (past the chute's end the line runs on over the mat)
    "chute_len": 3.0,
    "H": M.hermite([(0.0, 3.0, 0.0), (3.0, MAT_TOP, 0.0)]),
    "width": 1.0, "rail_w": 2, "rail_h": 4, "floor": 3, "ground": 1.0, "solid_below": 3.0,   # (solid to the ground)
    "posts": [],
    "origin": (2.0, 2.5, 6.5),                      # where its mob stands (in the open air over the mat)
    "water_top": MAT_TOP,                           # (the mat: slide_track's "water" is where you coast to a stop)
    "colour": lambda kind, u: hexc("ffd23f") if kind == "floor" else hexc("e8463c"),
    "post_colour": hexc("e8eef2"),
}
KIDDIE_LANES = [0.0, 1.0]      # lane 2 is lane 1 moved this far along x
_kd = [
    (WHITE_C, 0, 0, 0, 3, 0, 7),
    (LIME_C, 0, 0, 2, 0, 0, 7), (LIME_C, 3, 0, 2, 3, 0, 7),
    (LBLUE_C, 1, 1, 1, 2, 1, 1), (YELLOW_C, 1, 2, 1, 2, 2, 1),
    (ladder("-z"), 1, 1, 0, 2, 2, 0),
    (FENCE, 0, 3, 1, 0, 3, 1), (FENCE, 3, 3, 1, 3, 3, 1),          # railings beside the top (you walk under them)
    (lantern(), 0, 4, 1, 0, 4, 1), (lantern(), 3, 4, 1, 3, 4, 1),
    ("minecraft:blue_carpet", 1, 1, 5, 2, 1, 7),
    _sign(3, 0),
]
KIDDIE_SLIDE = thing(
    "kiddie_slide", "Playground Slide", "rides", 180, (4, 8), _kd,
    "A little tower with two ladders and two sunny yellow slides side by side - race your friend! You land on a "
    "soft mat (no water). Climb up and step onto the top to go down yourself.",
    brain="kidslide", high=5, stars=0, ticket=1, fun=5, cap=4, time=(6, 12), who="kids", says_key="ride",
    mobs=[{"id": IDS["kiddie_chute"], "at": KIDDIE_CHUTE["origin"], "yaw": 0}])

# ================================================================ Rainbow Slide (6 x 12)
# The tower (x 1..2, z 1..2) is 6 blocks high (you stand on it at y 7), its ladder on the front (x 1, z 0) and a
# striped roof on two posts. The chute starts at the tower's back (z 3) along x 1.5, goes round a level U-turn at the
# back (centre (2.5, 10.5), 1 block out, height 3.5) and comes back along x 3.5 down onto a rainbow mat (x 3, z 0..5).
RB_TURN = 3.5
RB_L1, RB_L3 = 7.5, 5.0                  # the first straight's length; the last straight's chute (then the mat)
RB_LEN = RB_L1 + math.pi + RB_L3
RAINBOW_CHUTE = {
    "line": [("line", (1.5, 3.0), (1.5, 10.5)), ("arc", (2.5, 10.5), 1.0, math.pi, 0.0), ("line", (3.5, 10.5), (3.5, 0.6))],
    "chute_len": RB_LEN,
    "H": M.hermite([(0.0, 7.0, -0.3), (RB_L1, RB_TURN, 0.0), (RB_L1 + math.pi, RB_TURN, 0.0), (RB_LEN, MAT_TOP, 0.0)]),
    "width": 1.0, "rail_w": 2, "rail_h": 5, "floor": 3, "ground": 1.0, "solid_below": 1.15,
    "posts": [(x, z) for z in (4.5, 6.5, 8.5, 10.2) for x in (1.06, 1.94)]
             + [(2.5 + math.cos(a), 10.5 + math.sin(a)) for a in (3 * math.pi / 4, math.pi / 2, math.pi / 4)]
             + [(x, z) for z in (9.5, 7.5) for x in (3.06, 3.94)],
    "origin": (2.5, 1.5, 6.5),               # (in the open air between the two straights)
    "water_top": MAT_TOP,
    "colour": lambda kind, u: hexc("fbfbf4") if kind == "rail" else M.rainbow(math.floor(u * 14) / 14),
    "post_colour": hexc("e8eef2"),
}
RAINBOW_MAT = ["minecraft:purple_carpet", "minecraft:light_blue_carpet", "minecraft:lime_carpet",
               "minecraft:yellow_carpet", "minecraft:orange_carpet", "minecraft:red_carpet"]   # z 0 .. 5
_rb = [
    (QUARTZ, 0, 0, 0, 5, 0, 11),
    ("minecraft:cyan_terracotta", 1, 0, 0, 1, 0, 0),
    # the tower: white with coloured bands, a ladder on the front
    (WHITE_C, 1, 1, 1, 2, 6, 2),
    ("minecraft:light_blue_concrete", 1, 2, 1, 2, 2, 2), ("minecraft:yellow_concrete", 1, 4, 1, 2, 4, 2),
    ("minecraft:pink_concrete", 1, 6, 1, 2, 6, 2),
    (ladder("-z"), 1, 1, 0, 1, 6, 0),
    # two posts on the right and a striped roof (you stand on the left half, under the roof)
    (FENCE, 2, 7, 1, 2, 8, 2),
    *[("minecraft:magenta_wool" if (x + z) % 2 else "minecraft:white_wool", x, 9, z, x, 9, z) for x in (1, 2) for z in (1, 2)],
    (lantern(), 2, 10, 1, 2, 10, 1),
    # the rainbow mat at the bottom
    *[(c, 3, 1, z, 3, 1, z) for z, c in enumerate(RAINBOW_MAT)],
    _sign(5, 0),
]
RAINBOW_SLIDE = thing(
    "rainbow_slide", "Rainbow Slide", "rides", 1500, (6, 12), _rb,
    "The big one! Climb a tall tower and whizz down a long rainbow slide, round a big U-turn and down onto a rainbow "
    "mat. Step onto the top of the tower to go down yourself.",
    brain="kidslide", high=10, stars=2, ticket=4, fun=13, cap=4, time=(10, 18), says_key="ride", enter=(3, -1),
    mobs=[{"id": IDS["rainbow_chute"], "at": RAINBOW_CHUTE["origin"], "yaw": 0}])

THINGS = [TRAMPOLINE, ROCKING_WHALES, SEAHORSE_CAROUSEL, KIDDIE_SLIDE, RAINBOW_SLIDE]

# ---- how riders go down the chutes (tools/park/slides_models.slide_track; "water" here is the mat)
PHYS = {
    "kiddie_slide": {"G": 11.0, "F": 1.6, "V0": 0.8, "VMIN": 0.5, "VMAX": 5.0, "START": 0.1,
                     "WATER_F": 7.0, "SINK": 0.0, "SINK_LEN": 1.0, "STOP": 0.3},
    "rainbow_slide": {"G": 11.0, "F": 1.3, "V0": 1.0, "VMIN": 0.6, "VMAX": 6.5, "START": 0.1,
                      "WATER_F": 6.0, "SINK": 0.0, "SINK_LEN": 1.0, "STOP": 0.3},
}
CHUTES = {"kiddie_slide": KIDDIE_CHUTE, "rainbow_slide": RAINBOW_CHUTE}


def _lane(chute, dx):
    line = []
    for seg in chute["line"]:
        if seg[0] == "line":
            line.append(("line", (seg[1][0] + dx, seg[1][1]), (seg[2][0] + dx, seg[2][1])))
        else:
            line.append(("arc", (seg[1][0] + dx, seg[1][1]), *seg[2:]))
    return dict(chute, line=line)


# Guests' ways round each slide: [x, y, z, pose, speed name] legs (see brains/kids.js)
GO = {
    "kiddie_slide": {
        "queue": [[0.5, 1, 0.5], [3.5, 1, 0.5], [1.5, 1, -0.6]],
        "lanes": [
            {"in": [[x, 1, 0.5, "walk", "WALK"], [x, 3, 0.5, "climb", "CLIMB"], [x, 3, 1.5, "walk", "WALK"]],
             "out": [[side, 1, 6.6, "walk", "WALK"], [side, 1, 0.5, "walk", "WALK"]],
             "start": [x - 0.5, x + 0.5, 1.0, 2.2, 2.7, 3.7]}
            for x, side in ((1.5, 0.5), (2.5, 3.5))],
        "box": [0, 4, 0, 8],
    },
    "rainbow_slide": {
        "queue": [[0.5, 1, 0.5], [2.5, 1, 0.5], [0.5, 1, -0.6]],
        "lanes": [{"in": [[1.5, 1, 0.5, "walk", "WALK"], [1.5, 7, 0.5, "climb", "CLIMB"], [1.5, 7, 1.5, "walk", "WALK"],
                          [1.5, 7, 2.5, "walk", "WALK"]],
                   "out": [[4.5, 1, 2.5, "walk", "WALK"], [4.5, 1, 0.5, "walk", "WALK"]],
                   "start": [1.0, 2.0, 1.8, 3.2, 6.7, 7.7]}],
        "box": [0, 6, 0, 12],
    },
}


def tracks():
    """{key: [{"pts", "speeds", "hit"} for each lane]}"""
    out = {}
    for key, chute in CHUTES.items():
        lanes = KIDDIE_LANES if key == "kiddie_slide" else [0.0]
        out[key] = []
        for dx in lanes:
            pts, speeds, hit = M.slide_track(_lane(chute, dx), PHYS[key])
            out[key].append({"pts": pts, "speeds": speeds, "hit": hit})
    return out


# ---------------------------------------------------------------- pictures for the kits
def icon_trampoline():
    return outline(grid([
        "................",
        ".......kk.......",
        ".......kk.......",
        "......aSSa......",
        ".......SS.......",
        "......l..l......",
        "................",
        "....w.......w...",
        "...w..w...w..w..",
        "................",
        ".FPPPPPPPPPPPPF.",
        ".FPpPPPpPPPpPPF.",
        ".FddddddddddddF.",
        ".F............F.",
        ".F............F.",
        "................",
    ], {"k": "f2c49a", "a": "f2c49a", "S": "3fa8e8", "l": "f2c49a", "w": "ffffff", "F": "d8c48a",
        "P": "ff7ad1", "p": "fff0fa", "d": "c2508e"}))


def icon_whales():
    return outline(grid([
        "................",
        "........c.c.....",
        ".........c......",
        "....BBBBBBBB....",
        "...BBBBBBBBBB...",
        "..BBeBBBBBBBBB.f",
        "..BBBBBBBBBBBBff",
        "..BkkkkBBBBBBBB.",
        "..WWWWWWWWWWWW..",
        "...WWWWWWWWWW...",
        "..R..........R..",
        "...RRRRRRRRRR...",
        "................",
        ".mmmmmmmmmmmmmm.",
        ".mmmmmmmmmmmmmm.",
        "................",
    ], {"B": "3d8fe0", "W": "e8f2fb", "e": "1d1d24", "k": "1d1d24", "c": "9fd8ff", "f": "2f70b8",
        "R": "b07a44", "m": "3f8fe0"}))


def icon_carousel():
    return outline(grid([
        ".......GG.......",
        "....RWRWRWRW....",
        "..RWRWRWRWRWRW..",
        ".RRWWRRWWRRWWRR.",
        "...y...P...y....",
        "...y...P...y....",
        "..pp...P...yy...",
        ".ppp...P..yyy...",
        "..pp...P...yy...",
        "...p...P....y...",
        "...y...P...y....",
        "...y...P...y....",
        ".bbbbbbbbbbbbbb.",
        "..bbbbbbbbbbbb..",
        "................",
        "................",
    ], {"G": "f2c230", "R": "e8463c", "W": "fbfbf4", "y": "f2c230", "P": "e8463c", "p": "ff6fb5",
        "b": "6fc8f0"}))


def icon_kiddie():
    return outline(grid([
        "................",
        "................",
        "..TT............",
        "..TTYY..........",
        "..TLTYY.........",
        "..TLT.YYr.......",
        "..TLT..YYr......",
        "..TLT...YYr.....",
        "..TLT....YYr....",
        "..TLT.....YYYr..",
        "..TLT......YYYY.",
        "..TLT...........",
        "..TLT..mmmmmmmm.",
        "gggggggggggggggg",
        "................",
        "................",
    ], {"T": "6fc8f0", "L": "9a6a3c", "Y": "ffd23f", "r": "e8463c", "m": "3f6fe0", "g": "6fe06a"}))


def icon_rainbow():
    return outline(grid([
        ".MWMW...........",
        ".P..P...........",
        ".TTTTr..........",
        ".TLTT.ro........",
        ".TLTT..oy.......",
        ".TLTT...yg...bb.",
        ".TLTT....gb.b..p",
        ".TLTT.....bb...p",
        ".TLTT.........p.",
        ".TLTT........p..",
        ".TLTT......pp...",
        ".TLTT...pp......",
        ".TLTTpppp.......",
        "QQQQQQQQQQQQQQQQ",
        "................",
        "................",
    ], {"M": "d84fd8", "W": "fbfbf4", "P": "d8c48a", "T": "fbfbf4", "L": "9a6a3c", "r": "e8463c", "o": "ff8a2a",
        "y": "ffd23f", "g": "6fe06a", "b": "3fa8e8", "p": "b07ae8", "Q": "f4f1e6"}))


TRAMPOLINE["_icon"] = icon_trampoline()
ROCKING_WHALES["_icon"] = icon_whales()
SEAHORSE_CAROUSEL["_icon"] = icon_carousel()
KIDDIE_SLIDE["_icon"] = icon_kiddie()
RAINBOW_SLIDE["_icon"] = icon_rainbow()


# ---------------------------------------------------------------- plans as cells (tests)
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


# ---------------------------------------------------------------- checks
def check():
    for key, lanes in tracks().items():
        for tr in lanes:
            pts = tr["pts"]
            steps = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
            assert max(steps) < 0.45, (key, max(steps))                          # (no jumps)
            assert all(b[1] <= a[1] + 1e-6 for a, b in zip(pts, pts[1:])), key    # (never up)
            assert abs(pts[-1][1] - MAT_TOP) < 1e-3, (key, pts[-1])                # (it ends on the mat)
            w, d = next(t for t in THINGS if t["key"] == key)["size"]
            assert all(0 < p[0] < w and 0 < p[2] < d for p in pts), key           # (inside its own squares)
    # the Rainbow Slide's end is on the mat (x 3, z 0..5); the Playground Slide's on its mat (z 5..7)
    for tr in tracks()["rainbow_slide"]:
        x, _, z = tr["pts"][-1]
        assert 3 <= x < 4 and 0 <= z < 6, tr["pts"][-1]
    for tr in tracks()["kiddie_slide"]:
        assert 5 <= tr["pts"][-1][2] < 8, tr["pts"][-1]
    # a bounce stays under 3 blocks (no bump); the seahorses stay inside the canopy and the fence
    assert K["BOUNCE"] <= 0.62
    r = CAROUSEL["radius"]
    assert 3.5 - r - 0.6 > 1 and 3.5 + r + 0.6 < 6
    assert all(m is None or 0 <= m <= 24 for m in MUSIC)


# ---------------------------------------------------------------- the mobs and blocks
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


def _client(identifier, textures, geometry, controller, anims=None):
    desc = {"identifier": identifier, "materials": {"default": "entity_alphatest"}, "textures": textures,
            "geometry": {"default": geometry}, "render_controllers": [controller]}
    if anims:
        desc["animations"] = anims
        desc["scripts"] = {"animate": list(anims)}
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": desc}}


SLIDE_SEAT = [0.0, -0.2, 0.0]            # where a player sits on a slide's seat (the seat is ON the chute; UNSEEN)


def kiddie_geometry(palette):
    """Both lanes of the Playground Slide in one model: lane 1's chute, and a copy one block over."""
    geo, n = M.chute_model("geometry.park.kiddie_chute", KIDDIE_CHUTE, palette)
    g = geo["minecraft:geometry"][0]
    cubes = g["bones"][0]["cubes"]
    for dx in KIDDIE_LANES[1:]:
        cubes += [dict(c, origin=[c["origin"][0] + dx * 16, c["origin"][1], c["origin"][2]]) for c in cubes[:n]]
    g["description"]["visible_bounds_width"] = round(g["description"]["visible_bounds_width"] + 2 * max(KIDDIE_LANES), 2)
    return geo, len(cubes)


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    plain = "controller.render.park.kids_plain"
    controllers = {plain: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                           "textures": ["Texture.default"]}}
    anims = {}
    sizes = {}
    # ---- the chutes (one mob each; the Playground Slide's has both lanes)
    palette = M.Palette()
    geos = {"kiddie_chute": kiddie_geometry(palette),
            "rainbow_chute": M.chute_model("geometry.park.rainbow_chute", RAINBOW_CHUTE, palette)}
    palette.image().save(folder / "kids_chutes.png")
    for short, (geo, n) in geos.items():
        # (each model was made while the palette was still growing: give them all the finished picture's size)
        desc = geo["minecraft:geometry"][0]["description"]
        desc["texture_width"], desc["texture_height"] = palette.size()
        sizes[short] = n
        ident = IDS[short]
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        pack.json(pack.bp / f"entities/{short}.json", _mob(ident, (0.1, 0.1)))
        pack.json(pack.rp / f"entity/{short}.entity.json",
                  _client(ident, {"default": "textures/park/entity/kids_chutes"}, f"geometry.park.{short}", plain))
    # ---- the carousel's seahorses: one model, four skins (park:colour) - the Aquarium's
    n = len(RM.SEAHORSE_COLOURS)
    geo = None
    for i, colours in enumerate(RM.SEAHORSE_COLOURS):
        g, image = RM.geometry("geometry.park.seahorse_ride", RM.seahorse(colours), bounds=(3, 6, 1.5))
        geo = geo or g
        image.save(folder / f"kids_seahorse_{i}.png")
    pack.json(pack.rp / "models/entity/seahorse_ride.geo.json", geo)
    for name, a in RM.anim_json(RM.seahorse(RM.SEAHORSE_COLOURS[0])).items():
        anims[f"animation.park.seahorse_ride.{name}"] = a
    pack.json(pack.bp / "entities/seahorse_ride.json", _mob(IDS["seahorse"], (0.8, 1.5), seats=[RM.SEAHORSE_SEAT], interact=RIDE_TEXT,
                                                            props={"park:colour": {"type": "int", "range": [0, n - 1], "default": 0,
                                                                                   "client_sync": True}}))
    controllers["controller.render.park.kids_seahorse"] = {
        "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}},
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"]}
    pack.json(pack.rp / "entity/seahorse_ride.entity.json",
              _client(IDS["seahorse"], {f"c{i}": f"textures/park/entity/kids_seahorse_{i}" for i in range(n)},
                      "geometry.park.seahorse_ride", "controller.render.park.kids_seahorse",
                      {"alive": "animation.park.seahorse_ride.alive"}))
    # ---- the Rocking Whale - the Aquarium's
    model = RM.whale()
    g, image = RM.geometry("geometry.park.rocking_whale", model, bounds=(3, 3, 0.8))
    image.save(folder / "kids_whale.png")
    pack.json(pack.rp / "models/entity/rocking_whale.geo.json", g)
    for name, a in RM.anim_json(model).items():
        anims[f"animation.park.rocking_whale.{name}"] = a
    pack.json(pack.bp / "entities/rocking_whale.json", _mob(IDS["whale"], (1.0, 1.2), seats=[RM.WHALE_SEAT], interact=RIDE_TEXT))
    pack.json(pack.rp / "entity/rocking_whale.entity.json",
              _client(IDS["whale"], {"default": "textures/park/entity/kids_whale"}, "geometry.park.rocking_whale", plain,
                      {"rock": "animation.park.rocking_whale.rock", "alive": "animation.park.rocking_whale.alive"}))
    # ---- a slide rider's seat: nothing to see
    pack.json(pack.rp / "models/entity/kids_seat.geo.json", M.empty_model("geometry.park.kids_seat"))
    from PIL import Image
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(folder / "kids_seat.png")
    pack.json(pack.bp / "entities/kids_seat.json", _mob(IDS["seat"], (0.3, 0.3), seats=[SLIDE_SEAT], persistent=False))
    pack.json(pack.rp / "entity/kids_seat.entity.json",
              _client(IDS["seat"], {"default": "textures/park/entity/kids_seat"}, "geometry.park.kids_seat", plain))
    pack.json(pack.rp / "render_controllers/kids.render_controllers.json", {"format_version": "1.8.0",
                                                                            "render_controllers": controllers})
    pack.json(pack.rp / "animations/kids.animation.json", {"format_version": "1.8.0", "animations": anims})
    for key, name in (("seat", "Slide"), ("seahorse", "Carousel Seahorse"), ("whale", "Rocking Whale"),
                      ("kiddie_chute", "Playground Slide"), ("rainbow_chute", "Rainbow Slide")):
        pack.lang(f"entity.{IDS[key]}.name", name)
    pack.lang(RIDE_TEXT, "Ride")
    return sizes


def build_blocks(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0}}
    blocks.add(pack, IDS["pad"], "Jelly Trampoline", RM.pad_boxes(), sound="slime", category="none", components=tap,
               collision={"origin": [-8, 0, -8], "size": [16, RM.PAD_HIGH, 16]})
    blocks.add(pack, IDS["pole"], "Carousel Pole", RM.pole_boxes(), category="none", sound="metal", components=tap)


def build(pack):
    check()
    build_blocks(pack)
    sizes = build_mobs(pack)
    print("kids: model boxes", sizes)


# ---------------------------------------------------------------- the table for the script
def table_js():
    check()
    tr = tracks()
    slides = {}
    for key, g in GO.items():
        lanes = []
        for lane, t in zip(g["lanes"], tr[key]):
            lanes.append({**lane, "track": t["pts"], "hit": t["hit"], "land": t["pts"][-1]})
        slides[key] = {"queue": g["queue"], "box": g["box"], "lanes": lanes}
    return ("// MADE BY tools/make_park.py from tools/park/things/kids.py - change it there, not here.\n"
            f"export const K = {json.dumps(K)};\n"
            f"export const IDS = {json.dumps(IDS)};\n"
            f"export const SOUNDS = {json.dumps(SOUNDS)};\n"
            f"export const MUSIC = {json.dumps(MUSIC)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const TRAMP = {json.dumps(TRAMP)};\n"
            f"export const WHALES = {json.dumps(WHALES)};\n"
            f"export const CAROUSEL = {json.dumps(CAROUSEL)};\n"
            f"export const SLIDES = {json.dumps(slides)};\n")
