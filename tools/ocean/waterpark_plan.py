"""The Water Park (2026-12-18, the family: "a water park you can purchase with a Ferris wheel with a sprinkler above
each seat ... upgradable like the aquarium and have a dolphin swim"): where everything is built. Loaded at the very
end of shack.py: it adds its parts to shack.PARTS / LOOSE / STILTS (and shack.WIDE: parts that may stand outside the
shack's FOOTPRINT), and the places the script needs to SPOTS (-> scripts/waterpark_table.js).

Coordinates are the shack's own (see shack.py): x across, y up from the deck (you stand at y 1), z out to sea.
Heights given with fractions (the wheel, the tracks) are plan heights: the deck's top is 1.0, the water's top 0.

WHERE: out to sea past the Fish Restaurant, on the +x side. Nothing of the shack is there, nothing the shack does
needs that water, and it is not where boats go:
  - a boardwalk, ONE square wide, leaves the dock's side at (3, 25) and runs to x 9, then along x 9 (beside the
    restaurant's railing) to the park. z 25 is the one row of the dock's side that no worker fishes across (the
    spots at z 23 and z 27 cast over z 22..24 and z 26..28, six squares out), and x 9 is past their lines;
  - the park: x 9..34, z 27..60 (the restaurant's railing at z 27 closes its land side up to x 22). The Crew Boat
    rows straight out from (4, 36) (x 2..6): the park keeps clear of x 8 and less.
The real world has deep sea there (more than 50 blocks deep 32 blocks out): the posts may not reach the bottom, as
the restaurant's don't. Everything is LOOSE: whatever is in the way (land in some worlds) is cleared when it is built.

THE BASE PARK (wp_walk + wp_base, bought at the Shack Desk):
  - the way in: the boardwalk, an arch with the name, the ticket booth with the Water Park Desk (10, 1, 33);
  - the Ferris wheel: a mob (ocean:park_wheel, the frame and the turning wheel) with its axle at (24.5, 11.1, 31.5),
    8 gondolas (ocean:park_gondola, two seats each, a sprinkler over each seat) hanging WHEEL["hang"] under the rim
    (radius WHEEL["radius"]); you get on from the boarding square (24, 28) in front of the lowest gondola; the air
    the gondolas swing through (x 15..33, y 1..20, z 30..32) is kept empty;
  - the Dolphin Lagoon: a pool of sea water, x 13..29, z 39..50, 4 deep (floor y -5 of concrete - not sand, so the
    deep-sea digging leaves it alone), white walls, a rim you jump in from and four ladders out; the dolphins
    (ocean:park_dolphin) swim a loop in it (DOLPHIN_TRACK) and jump; tap one to ride it.
UPGRADES (Water Park Desk; prices and words: waterpark_gen.WP_UPGRADES):
  wp_lights   Wheel Lights: lanterns round the park, sea lanterns in the platform (and the wheel's bulbs light up)
  (dolphins)  More Dolphins: a second dolphin, then a baby (mobs only)
  (hoops)     Dolphin Hoops: two big hoops over the lagoon the dolphins jump through (ocean:park_hoop mobs)
  wp_splash   Splash Pad: a bright floor with splash nozzles, x 11..21, z 55..59
  wp_slide    Water Slide: a tower (x 25..27, z 56..58) and its chute (ocean:park_slide) down into the lagoon
  wp_bucket   Big Splash Bucket: a frame over the Splash Pad; the bucket (ocean:park_bucket) tips every so often
"""
import math

from . import shack
from .shack import AIR, FENCE, LOG, stairs, stand, slab, lantern, sign, ladder

DESK_ID = "ocean:waterpark_desk"
NOZZLE_ID = "ocean:park_nozzle"
DECK = "minecraft:birch_planks"
DECK_DARK = "minecraft:stripped_birch_log"
RIM = "minecraft:smooth_quartz"
POOL_WALL = "minecraft:white_concrete"
POOL_FLOOR = "minecraft:light_blue_concrete"
POOL_LINE = "minecraft:blue_concrete"
PLAT_A, PLAT_B = "minecraft:cyan_concrete", "minecraft:white_concrete"
WATER = "minecraft:water"
POST = "minecraft:birch_fence"
FRAME = "minecraft:white_concrete"
STRIPE_A, STRIPE_B = "minecraft:light_blue_wool", "minecraft:white_wool"

# ---------------------------------------------------------------- where
WALK = [(3, 25), (4, 25), (5, 25), (6, 25), (7, 25), (8, 25), (9, 25), (9, 26), (9, 27)]   # the boardwalk, in order
PARK = (9, 34, 27, 60)                  # x0, x1, z0, z1 of the park (the boardwalk is outside it)
BOX = (3, 34, 25, 60)                   # everything (the boardwalk too): shack.WIDE, the script's own walking box
POOL = (13, 29, 39, 50)                 # the lagoon's water: x0, x1, z0, z1 (walls one square outside; y -4..-1)
POOL_Y = (-5, -4, -1)                   # its floor, the lowest and the highest water
WHEEL = {"centre": (24.5, 31.5), "axle": 11.1, "radius": 7.0, "hang": 3.0, "gondolas": 8,
         "sweep": (15, 33, 30, 32),     # x0, x1, z0, z1 of the air the gondolas swing through (y 1..20)
         "board": (24, 28), "out": (26, 28),   # where you stand to get on (in front of the lowest gondola), get off
         "legs": 2.4, "foot": 5.0}      # the frame's legs: this far either side of the wheel (z), feet this far out (x)
DESK = (10, 1, 33)                      # the Water Park Desk (faces +x: you stand at (11, 33))
GATE = (10, 31)                         # the square just inside the arch
TOWER = (25, 27, 56, 58)                # the Water Slide's tower: x0, x1, z0, z1; its top is y 5 (you stand at y 6)
SLIDE_X = 26.5                          # the chute runs down along this x, toward -z, from the tower into the lagoon
SLIDE_TOP = (26, 6, 56)                 # step here (on top of the tower, at the chute's end) to slide
LADDER_FOOT = (26, 59)                  # the tower's ladder (on its +z side), from y 1 to y 5
PAD = (11, 21, 55, 59)                  # the Splash Pad
BUCKET = (16.5, 8.9, 57.5)              # the Big Splash Bucket's hinge (a frame of posts round it)
HOOPS = [(21.5, 42.0), (21.5, 48.0)]    # the dolphins' hoops (in the middle of the loop's straight sides)

# ---------------------------------------------------------------- the parts
def _ring(x0, x1, z0, z1):
    """The four sides of a rectangle of squares, as (x0, z0, x1, z1) strips."""
    return [(x0, z0, x1, z0), (x0, z1, x1, z1), (x0, z0 + 1, x0, z1 - 1), (x1, z0 + 1, x1, z1 - 1)]


px0, px1, pz0, pz1 = POOL
WP_WALK = [
    (AIR, 3, 1, 25, 9, 3, 25), (AIR, 9, 1, 26, 9, 3, 27),
    (DECK, 3, 0, 25, 9, 0, 25), (DECK, 9, 0, 26, 9, 0, 27),
]

WP_BASE = []
# clear the air over the whole park (rows, so no single fill is big), and the gondolas' sweep up high
for _z in range(PARK[2], PARK[3] + 1):
    WP_BASE.append((AIR, PARK[0] if _z >= 28 else 23, 1, _z, PARK[1], 4, _z))
_sx0, _sx1, _sz0, _sz1 = WHEEL["sweep"]
WP_BASE.append((AIR, _sx0, 5, _sz0, _sx1, 20, _sz1))
# the deck, round the lagoon (the lagoon's rim is the top of its walls)
WP_BASE += [
    (DECK, 23, 0, 27, PARK[1], 0, 27),                          # (x 10..22 at z 27 is the restaurant)
    (DECK, PARK[0], 0, 28, PARK[1], 0, pz0 - 2),                # north of the lagoon (the wheel, the plaza)
    (DECK, PARK[0], 0, pz0 - 1, px0 - 2, 0, pz1 + 1),           # west of it
    (DECK, px1 + 2, 0, pz0 - 1, PARK[1], 0, pz1 + 1),           # east of it
    (DECK, PARK[0], 0, pz1 + 2, PARK[1], 0, PARK[3]),           # south of it
    # dark boards along the walkways (just looks)
    (DECK_DARK, 10, 0, 28, 10, 0, 35), (DECK_DARK, 11, 0, 29, 33, 0, 29),
]
# the Dolphin Lagoon: floor, walls (their top is the white rim), water in rows, four ladders
WP_BASE += [
    (POOL_FLOOR, px0, POOL_Y[0], pz0, px1, POOL_Y[0], pz1),
    *[(POOL_LINE, x, POOL_Y[0], pz0 + 2, x, POOL_Y[0], pz1 - 2) for x in (17, 21, 25)],   # lane lines on the floor
    *[(POOL_WALL, a, POOL_Y[0], b, c, -1, d) for a, b, c, d in _ring(px0 - 1, px1 + 1, pz0 - 1, pz1 + 1)],
    *[(RIM, a, 0, b, c, 0, d) for a, b, c, d in _ring(px0 - 1, px1 + 1, pz0 - 1, pz1 + 1)],
    *[(WATER, px0, POOL_Y[1], z, px1, POOL_Y[2], z) for z in range(pz0, pz1 + 1)],
    *[(AIR, px0, 0, z, px1, 4, z) for z in range(pz0, pz1 + 1)],
]
POOL_LADDERS = [(px0, 44, "+x"), (px1, 44, "-x"), (21, pz0, "+z"), (21, pz1, "-z")]
WP_BASE += [(ladder(look), x, POOL_Y[1], z, x, 0, z) for x, z, look in POOL_LADDERS]
# the Ferris wheel's platform (stripes), where you get on
WP_BASE += [((PLAT_A if (x // 2) % 2 == 0 else PLAT_B), x, 0, 28, x, 0, 34) for x in range(20, 30)]
# railings: the sea sides (the restaurant's own railing closes the park's land side from x 10 to 22)
WP_BASE += [
    (FENCE, 23, 1, 27, PARK[1], 1, 27),
    (FENCE, PARK[1], 1, 28, PARK[1], 1, PARK[3]),
    (FENCE, PARK[0], 1, PARK[3], PARK[1], 1, PARK[3]),
    (FENCE, PARK[0], 1, 36, PARK[0], 1, PARK[3]),
    (lantern(), PARK[1], 2, 27, PARK[1], 2, 27), (lantern(), PARK[1], 2, PARK[3], PARK[1], 2, PARK[3]),
    (lantern(), PARK[0], 2, PARK[3], PARK[0], 2, PARK[3]), (lantern(), PARK[0], 2, 36, PARK[0], 2, 36),
    (lantern(), 23, 2, 27, 23, 2, 27),
]
# the way in: an arch with the name over it, and the ticket booth with the Water Park Desk under a striped roof
WP_BASE += [
    (FRAME, 9, 1, 30, 9, 3, 30), (FRAME, 12, 1, 30, 12, 3, 30),
    ("minecraft:light_blue_concrete", 9, 4, 30, 12, 4, 30),
    (sign("-z", "~ WATER ~"), 10, 4, 29, 10, 4, 29), (sign("-z", "~ PARK ~"), 11, 4, 29, 11, 4, 29),
    (lantern(), 9, 5, 30, 9, 5, 30), (lantern(), 12, 5, 30, 12, 5, 30),
    (LOG, 9, 1, 32, 9, 3, 32), (LOG, 9, 1, 34, 9, 3, 34),
    *[((STRIPE_A if z % 2 == 0 else STRIPE_B), 9, 4, z, 11, 4, z) for z in range(32, 35)],
    (stand(DESK_ID, "+x"), DESK[0], DESK[1], DESK[2], DESK[0], DESK[1], DESK[2]),
    (sign("+x", "Tickets!\nTap the desk"), 9, 2, 33, 9, 2, 33),
    (lantern(True), 10, 3, 33, 10, 3, 33),
    # benches by the lagoon and flowers by the arch (just looks)
    (stairs("minecraft:birch_stairs", "-x"), 9, 1, 37, 9, 1, 37),
    (stairs("minecraft:birch_stairs", "+x"), PARK[1] - 1, 1, 40, PARK[1] - 1, 1, 40),
    (stairs("minecraft:birch_stairs", "+x"), PARK[1] - 1, 1, 48, PARK[1] - 1, 1, 48),
    ("minecraft:flower_pot", 13, 1, 30, 13, 1, 30),
]

# ---- upgrades
# Wheel Lights: lanterns on posts round the lagoon and the platform, sea lanterns set in the platform
WP_LIGHTS = []
for _x, _z in ((px0 - 2, pz0 - 2), (px1 + 2, pz0 - 2), (px0 - 2, pz1 + 2), (px1 + 2, pz1 + 2), (px0 - 2, 44), (px1 + 2, 44),
               (19, 28), (30, 28), (19, 34), (30, 34)):
    WP_LIGHTS += [(POST, _x, 1, _z, _x, 2, _z), (lantern(), _x, 3, _z, _x, 3, _z)]
WP_LIGHTS += [("minecraft:sea_lantern", x, 0, z, x, 0, z) for x in (21, 23, 26, 28) for z in (30, 33)]
WP_LIGHTS += [("minecraft:sea_lantern", x, 0, z, x, 0, z) for x, z in ((4, 25), (7, 25), (9, 27))]

# Splash Pad: a bright tiled floor with nozzles set in it (the script makes them spray)
PAD_COLOURS = ["minecraft:yellow_concrete", "minecraft:light_blue_concrete", "minecraft:white_concrete", "minecraft:lime_concrete"]
# (none at the Big Splash Bucket's posts: x 14 / 18, z 55 / 59)
NOZZLES = [(12, 56), (12, 58), (14, 57), (15, 55), (15, 59), (16, 56), (16, 58), (17, 55), (17, 59), (18, 57), (20, 56), (20, 58)]
WP_SPLASH = [(AIR, PAD[0], 1, PAD[2], PAD[1], 3, PAD[3])]
for _x in range(PAD[0], PAD[1] + 1):
    for _z in range(PAD[2], PAD[3] + 1):
        WP_SPLASH.append((PAD_COLOURS[(_x + 2 * _z) % len(PAD_COLOURS)], _x, 0, _z, _x, 0, _z))
WP_SPLASH += [(NOZZLE_ID, x, 1, z, x, 1, z) for x, z in NOZZLES]

# Water Slide: the tower (stripes), a railed walk on top to the chute's end, a ladder up its back
tx0, tx1, tz0, tz1 = TOWER
WP_SLIDE = [(AIR, tx0, 1, tz0, tx1, 8, tz1 + 1)]
for _y in range(1, 6):
    WP_SLIDE.append((("minecraft:light_blue_concrete" if _y % 2 else "minecraft:white_concrete"), tx0, _y, tz0, tx1, _y, tz1))
WP_SLIDE += [
    ("minecraft:yellow_concrete", tx0, 5, tz0, tx1, 5, tz1),
    (FENCE, tx0, 6, tz0, tx0, 6, tz1), (FENCE, tx1, 6, tz0, tx1, 6, tz1),
    (ladder("+z"), LADDER_FOOT[0], 1, LADDER_FOOT[1], LADDER_FOOT[0], 5, LADDER_FOOT[1]),
    (sign("-x", "WATER\nSLIDE!"), tx0 - 1, 3, tz0 + 1, tx0 - 1, 3, tz0 + 1),
    (lantern(), tx0, 7, tz1, tx0, 7, tz1), (lantern(), tx1, 7, tz1, tx1, 7, tz1),
]

# Big Splash Bucket: four posts and beams round the bucket, over the Splash Pad
_bx, _by, _bz = BUCKET
BUCKET_POSTS = [(14, 55), (18, 55), (14, 59), (18, 59)]
WP_BUCKET = [(FRAME, x, 1, z, x, 9, z) for x, z in BUCKET_POSTS]
WP_BUCKET += [("minecraft:red_concrete", 14, 10, 55, 14, 10, 59), ("minecraft:red_concrete", 18, 10, 55, 18, 10, 59),
              ("minecraft:red_concrete", 15, 10, 57, 17, 10, 57)]

WP_PARTS = {"wp_walk": WP_WALK, "wp_base": WP_BASE, "wp_lights": WP_LIGHTS, "wp_splash": WP_SPLASH,
            "wp_slide": WP_SLIDE, "wp_bucket": WP_BUCKET}
BASE_PARTS = ["wp_walk", "wp_base"]

# posts under the decks (every few squares; not under the lagoon, which stands on its own walls)
_posts = set(WALK[1::3])
for _x in range(PARK[0], PARK[1] + 1, 5):
    for _z in range(28, PARK[3] + 1, 5):
        if not (px0 - 1 <= _x <= px1 + 1 and pz0 - 1 <= _z <= pz1 + 1):
            _posts.add((_x, _z))
_posts |= {(PARK[1], PARK[3]), (PARK[0], PARK[3]), (PARK[1], 27), (23, 27)}
_posts |= {(px0 - 1, pz0 - 1), (px1 + 1, pz0 - 1), (px0 - 1, pz1 + 1), (px1 + 1, pz1 + 1)}
WP_STILTS = {"wp_walk": sorted(p for p in _posts if p[1] <= 27 and p[0] <= 9),
             "wp_base": sorted(p for p in _posts if not (p[1] <= 27 and p[0] <= 9))}

for _name, _boxes in WP_PARTS.items():
    shack.PARTS[_name] = _boxes
    shack.LOOSE.add(_name)
shack.STILTS.update(WP_STILTS)
# (shack_gen.check: these parts may stand outside the shack's FOOTPRINT, inside this box: x0, x1, z0, z1)
if not hasattr(shack, "WIDE"):
    shack.WIDE = {}
for _name in WP_PARTS:
    shack.WIDE[_name] = (BOX[0], BOX[1], BOX[2], BOX[3])


# ---------------------------------------------------------------- the dolphins' loop
# A stadium (two straight sides along x, round ends) in the middle of the lagoon; a dolphin swims it at the top of the
# water, its back just out, and leaps in the middle of each straight side (through the hoops, if there are hoops).
LOOP = {"centres": (17.5, 25.5), "z": 45.0, "radius": 3.0,
        "speed": 3.6,           # blocks a second
        "swim": -0.55,          # the dolphin's belly at the top of the water (the water's top is 0)
        "dip": -1.7,            # ...how deep it dives before a leap
        "leap": 1.2,            # ...its belly at the top of a leap (no hoops)
        "hoop_leap": 2.3,       # ...through a hoop (the hoop's middle: HOOP["middle"])
        "half": 2.2,            # half the length of a leap (blocks along the straight)
        "run_in": 1.8}          # the dive before a leap starts this far before it
HOOP = {"middle": 3.1, "radius": 2.0}   # the hoops' middle (height above the water's top) and size (blocks)


def loop_length():
    L = LOOP
    return 2 * (L["centres"][1] - L["centres"][0]) + 2 * math.pi * L["radius"]


def loop_point(s):
    """(x, z, heading) at s blocks round the loop (0 = the start of the -z straight side going +x; heading in
    degrees of the plan: 0 = +x, 90 = +z)."""
    L = LOOP
    c0, c1 = L["centres"]
    r, zc = L["radius"], L["z"]
    straight = c1 - c0
    s %= loop_length()
    if s < straight:                                    # along z - r, going +x
        return c0 + s, zc - r, 0.0
    s -= straight
    arc = math.pi * r
    if s < arc:                                         # round the +x end
        a = -math.pi / 2 + s / r
        return c1 + r * math.cos(a), zc + r * math.sin(a), math.degrees(a) + 90
    s -= arc
    if s < straight:                                    # along z + r, going -x
        return c1 - s, zc + r, 180.0
    s -= straight
    a = math.pi / 2 + s / r                             # round the -x end
    return c0 + r * math.cos(a), zc + r * math.sin(a), math.degrees(a) + 90


def _height(s, hoops):
    """The dolphin's belly height at s blocks round the loop."""
    L = LOOP
    straight = L["centres"][1] - L["centres"][0]
    total = loop_length()
    top = L["hoop_leap"] if hoops else L["leap"]
    s %= total
    bob = 0.08 * math.sin(2 * math.pi * s / total * 6)      # (a gentle up and down all the way round)
    for mid in (straight / 2, straight + math.pi * L["radius"] + straight / 2):    # the middles of the straights
        d = s - mid
        if abs(d) <= L["half"]:                         # in the air: a parabola out of the water and back in
            u = d / L["half"]
            return L["swim"] + (top - L["swim"]) * (1 - u * u) + bob
        if L["half"] < abs(d) <= L["half"] + L["run_in"]:   # diving down before the leap (and after the splash)
            u = (abs(d) - L["half"]) / L["run_in"]          # 0 at the water .. 1 back at the top
            return L["swim"] + (L["dip"] - L["swim"]) * math.sin(math.pi * u) + bob
    return L["swim"] + bob


def dolphin_track(hoops):
    """One lap, a row per tick: [x, y, z, yaw_heading, pitch] in plan numbers (heading: plan degrees, 0 = +x;
    pitch: degrees, + nose up). Smooth enough to teleport along every tick."""
    total = loop_length()
    n = int(round(total / LOOP["speed"] * 20))
    rows = []
    for i in range(n):
        s = total * i / n
        x, z, heading = loop_point(s)
        y = _height(s, hoops)
        ds = total / n
        y2 = _height(s + ds, hoops)
        pitch = math.degrees(math.atan2(y2 - y, ds))
        rows.append([round(x, 3), round(y, 3), round(z, 3), round(heading, 1), round(pitch, 1)])
    return rows


# ---------------------------------------------------------------- the Water Slide's chute
# Down along x = SLIDE_X toward -z: from the top of the tower (z 56, height 6) into the lagoon (the water at z 47.5),
# steepest in the middle, then a skim over the water and a splash.
CHUTE = {"start_z": 56.0, "end_z": 47.4, "top": 6.0, "bottom": 0.15, "width": 1.1,
         "g": 7.0, "friction": 0.1, "v0": 1.2, "skim": 2.6, "skim_slow": 14.0, "sink": 0.9}


def chute_height(z):
    """The height of the chute's floor at z (between its two ends)."""
    C = CHUTE
    u = (C["start_z"] - z) / (C["start_z"] - C["end_z"])
    u = max(0.0, min(1.0, u))
    smooth = u * u * (3 - 2 * u)
    return C["top"] + (C["bottom"] - C["top"]) * smooth


def chute_track():
    """A slide down the chute, one row a tick: [x, y, z]; then the skim over the water and the splash. -> (rows,
    the tick the rider hits the water)."""
    C = CHUTE
    z, v = C["start_z"] - 0.3, C["v0"]
    rows, dt = [], 1 / 20
    while z > C["end_z"]:
        h = chute_height(z)
        dz = 0.05
        slope = (chute_height(z - dz) - h) / dz      # (negative: it goes down toward -z)
        ang = math.atan(-slope)
        v += (C["g"] * math.sin(ang) - C["friction"] * C["g"] * math.cos(ang)) * dt
        v = max(v, 0.8)
        step = v * dt * math.cos(ang)
        rows.append([SLIDE_X, round(h, 3), round(z, 3)])
        z -= step
    hit = len(rows)
    # skimming over the water, slowing, sinking a little
    y = C["bottom"]
    while v > 0.6 and len(rows) < hit + 40:
        rows.append([SLIDE_X, round(max(y, -C["sink"]), 3), round(z, 3)])
        v -= C["skim_slow"] * dt
        z -= max(0.0, v) * dt
        y -= C["sink"] / 12
    return rows, hit


def chute_segments():
    """The chute's shape for its model: [(z0, h0, z1, h1)] a segment at a time, from the top to the water."""
    C = CHUTE
    zs = []
    z = C["start_z"]
    while z > C["end_z"] + 1e-6:
        zs.append(z)
        z -= 0.5
    zs.append(C["end_z"])
    return [(a, chute_height(a), b, chute_height(b)) for a, b in zip(zs, zs[1:])]


# ---------------------------------------------------------------- the places the script needs
def _rim_spots():
    """Squares on the lagoon's rim where visitors stand to watch the dolphins: (x, z, look)."""
    out = []
    for z in range(41, 49, 2):
        out += [(px0 - 2, z, "+x"), (px1 + 2, z, "-x")]
    for x in range(15, 28, 3):
        out += [(x, pz0 - 2, "+z"), (x, pz1 + 2, "-z")]
    return out


SPOTS = {
    "box": list(BOX), "park": list(PARK), "pool": list(POOL), "pool_y": list(POOL_Y),
    "walk": [list(p) for p in WALK], "dock": [2, 25], "gate": list(GATE), "desk": list(DESK),
    "mid": [20, 44],                    # the middle of the park (who is near, who is far)
    "wheel": WHEEL,
    "rim": [list(s) for s in _rim_spots()],
    "pool_exits": [[x - (1 if look == "+x" else -1 if look == "-x" else 0), z - (1 if look == "+z" else -1 if look == "-z" else 0), look]
                   for x, z, look in POOL_LADDERS],      # the rim square behind each ladder (where you come out)
    "ladders": [list(p) for p in POOL_LADDERS],
    "pad": list(PAD), "nozzles": [list(p) for p in NOZZLES], "bucket": list(BUCKET),
    "slide_top": list(SLIDE_TOP), "ladder_foot": list(LADDER_FOOT), "tower": list(TOWER), "slide_x": SLIDE_X,
    "hoops": [list(h) for h in HOOPS], "hoop": HOOP,
}


def check():
    """Things that must hold whatever the numbers: the gondolas never touch a block or a person standing at the
    boarding square; nothing of the park is in the fishing lines, the Crew Boat's lane or the restaurant; the lagoon
    is whole; the loop and the slide stay in the water."""
    full = {}
    for name in ["wp_walk", "wp_base", "wp_lights", "wp_splash", "wp_slide", "wp_bucket"]:
        for spec, x0, y0, z0, x1, y1, z1 in WP_PARTS[name]:
            sid = spec if isinstance(spec, str) else spec[1]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        full[(x, y, z)] = sid
    solid = lambda p: full.get(p, AIR) != AIR and full.get(p) != WATER
    bx0, bx1, bz0, bz1 = BOX
    for (x, y, z), sid in full.items():
        assert bx0 <= x <= bx1 and bz0 <= z <= bz1, f"water park block outside its box: {(x, y, z)}"
        assert -9 <= y <= 24, (x, y, z)
    # the fishing lines (1-6 squares out, one either side) and the Crew Boat's lane: none of ours
    step = {"+x": (1, 0), "-x": (-1, 0), "+z": (0, 1), "-z": (0, -1)}
    lines = set()
    for x, y, z, look in shack.SPOTS["fishing"]:
        dx, dz = step[look]
        lines |= {(x + dx * k + dz * s, z + dz * k + dx * s) for k in range(1, 7) for s in (-1, 0, 1)}
    ours = {(x, z) for (x, y, z), sid in full.items() if sid != AIR}
    assert not ours & lines, f"the water park is in a worker's fishing line at {sorted(ours & lines)[:4]}"
    assert all(x >= 8 or z <= 27 for x, z in ours), "the water park is in the Crew Boat's lane"
    # ...or the restaurant (x 10..22, z 15..27) or any other part of the shack
    others = set()
    for name, boxes in shack.PARTS.items():
        if name.startswith("wp_"):
            continue
        for spec, x0, y0, z0, x1, y1, z1 in boxes:
            others |= {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
    assert not ours & others, f"the water park is on top of the shack at {sorted(ours & others)[:4]}"
    # the gondolas: wherever they are round the wheel, no block where a gondola is (they are 1.8 wide, 1.6 deep and
    # 2.6 high, hanging `hang` under the rim) and none where a person stands at the boarding square
    W = WHEEL
    cx, cz = W["centre"]
    for k in range(720):
        a = math.radians(k / 2)
        px, py = cx + W["radius"] * math.cos(a), W["axle"] + W["radius"] * math.sin(a) - W["hang"]
        for x in range(int(math.floor(px - 0.9)), int(math.floor(px + 0.9)) + 1):
            for y in range(int(math.floor(py)), int(math.floor(py + 2.6)) + 1):
                for z in range(int(math.floor(cz - 0.8)), int(math.floor(cz + 0.8)) + 1):
                    assert not solid((x, y, z)), f"a gondola hits {full[(x, y, z)]} at {(x, y, z)}"
        assert py >= 1.0, "the lowest gondola is under the platform"
        for sx, sz in (W["board"], W["out"]):
            near = abs(px - (sx + 0.5)) < 0.9 + 0.3 and abs(cz - (sz + 0.5)) < 0.8 + 0.3
            assert not (near and py < 1 + 1.85), f"a gondola swings through someone standing at {(sx, sz)}"
    # standing squares: deck under, room above
    stand_ok = lambda x, z: solid((x, 0, z)) and not solid((x, 1, z)) and not solid((x, 2, z))
    for x, z in [W["board"], W["out"], GATE, (DESK[0] + 1, DESK[2])] + [s[:2] for s in SPOTS["rim"]] + [s[:2] for s in SPOTS["pool_exits"]]:
        assert stand_ok(x, z), f"nobody can stand at {(x, z)}"
    # the lagoon: water everywhere inside, walls and floor round it, air above
    for x in range(px0, px1 + 1):
        for z in range(pz0, pz1 + 1):
            assert solid((x, POOL_Y[0], z)), (x, z)
            for y in range(POOL_Y[1], POOL_Y[2] + 1):
                assert full.get((x, y, z)) in (WATER, "minecraft:ladder"), f"no water in the lagoon at {(x, y, z)}"
            assert not solid((x, 0, z)) or full.get((x, 0, z)) == "minecraft:ladder"
    for x, z in [(x, z) for x in range(px0 - 1, px1 + 2) for z in (pz0 - 1, pz1 + 1)] + [(x, z) for x in (px0 - 1, px1 + 1) for z in range(pz0, pz1 + 1)]:
        for y in range(POOL_Y[0], 1):
            assert solid((x, y, z)), f"a hole in the lagoon's wall at {(x, y, z)}"
    # the dolphins' loop stays inside the water with room to spare, and its leaps go through the hoops' middles
    for hoops in (False, True):
        for x, y, z, h, p in dolphin_track(hoops):
            assert px0 + 0.9 <= x <= px1 + 1 - 0.9 and pz0 + 0.9 <= z <= pz1 + 1 - 0.9, (x, z)
            assert y >= POOL_Y[0] + 1.3, ("too deep", y)
    for hx, hz in HOOPS:
        assert any(abs(x - hx) < 0.15 and abs(z - hz) < 0.01 and abs(y + 0.4 - HOOP["middle"]) < 0.6 for x, y, z, h, p in dolphin_track(True)), (hx, hz)
    # the slide: steps a tick never more than 0.45 blocks; it ends in the lagoon's water; the tower top is standable
    rows, hit = chute_track()
    steps = [math.dist(a, b) for a, b in zip(rows, rows[1:])]
    assert max(steps) < 0.45, max(steps)
    x, y, z = rows[-1]
    assert px0 <= x <= px1 + 1 and pz0 + 1 <= z <= pz1, (x, z)
    assert solid((SLIDE_TOP[0], SLIDE_TOP[1] - 1, SLIDE_TOP[2])) and not solid(SLIDE_TOP), "the slide's top"
    # under the chute where it passes over the deck, a grown-up can walk (its floor more than 2 above the deck)
    for z in range(pz1 + 2, int(CHUTE["start_z"]) - 1):
        assert chute_height(z + 0.5) > 2.9 or z >= TOWER[2] - 1, ("the chute is too low to walk under at z", z)
    return True
