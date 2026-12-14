"""The Aquarium's new floors (Aquarium Desk upgrades; 2026-12-12, the young designer: "add second and third floors as
well as a basement"): the Play Floor upstairs, the Sky Gallery on top and the Deep Sea Room under the water, joined by
a stairwell on the aquarium's +x side. Loaded at the very end of shack.py: it adds its parts to shack.PARTS / LOOSE /
STILTS and its tanks and places to shack.AQUARIUM_SPOTS (the aquarium script reads them as PLAN).

Storeys, in the plan's y (each one 6 high):   floor block   you stand at   the room
    Deep Sea Room (key "basement")                -6             -5          -5..-1  (its ceiling is the ground floor)
    the ground floor (the aquarium, "ground")      0              1           1..5
    Play Floor ("floor2")                          6              7           7..11
    Sky Gallery ("floor3")                        12             13          13..17  (a glass roof at 18, a dome at 19)

The stairwell: x -9..-7, z 17..23 (inside x -9..-8, z 18..22), over the water just past the deck's corner, with a
doorway into every storey through the aquarium's wall x -10 at z 18. From a storey whose floor block is F, real stairs
go up: three steps along x -8 toward +z, a landing at z 22, three steps back along x -9, and you come out on
(-9..-8, 18), one storey up. Below the waterline it is watertight. It only goes as far up and down as the floors bought.

Parts, in the order they are built (and built again when the aquarium is mended); each one puts back what an earlier
part's AIR wiped, and no part's AIR reaches another part's blocks that come later:
    aq_stairs_0      the stairwell's ground storey (built with the first of the Play Floor / Deep Sea Room)
    aq_stairs_down   stairs down to the Deep Sea Room (under water: the shell first, then the air inside)
    aq_basement      the Deep Sea Room (dark and glowing, glass walls looking out into the real sea)
    aq_stairs_up1    stairs up to the Play Floor, and the Play Floor's storey of the stairwell
    aq_floor2        the Play Floor (the Rainbow Tank; the rest is room for the kids' rides: tools/ocean/rides_plan.py)
    aq_stairs_up2    stairs up to the Sky Gallery, and its storey of the stairwell
    aq_floor3        the Sky Gallery (two tanks, glass walls and roof)
Mending: the ground floor's own part starts by clearing y 1..6, which would let the Play Floor's tank water fall
through for a moment: with the Play Floor bought, mending builds "aq_ground_mend" instead (the same part, clearing only
y 1..5; SPARE: not part of the finished building).
"""
from . import shack
from .shack import AIR, AQ_GLASS, AQ_TRIM, AQ_WALL, AX0, AX1, AZ0, AZ1, lantern, sign, stairs

STAIR = "minecraft:dark_prismarine_stairs"
SAND = "minecraft:sandstone"
# Under the water, the inside is filled with glass before it is made air. Kelp and sea grass hold water in a
# second layer: a script turning them straight into air leaves that water behind, and it floods the room (found
# on a copy of the real world, 2026-12-13). Glass holds no water, and nobody chokes in it if a mend catches them.
PLUG = "minecraft:glass"

# The storeys: key -> name and the plan y you stand at (the floor block is one lower). ORDER: bottom to top.
FLOORS = {
    "basement": {"name": "Deep Sea Room", "y": -5},
    "ground": {"name": "Ground Floor", "y": 1},
    "floor2": {"name": "Play Floor", "y": 7},
    "floor3": {"name": "Sky Gallery", "y": 13},
}
ORDER = ["basement", "ground", "floor2", "floor3"]

# The stairwell's places: the doorway in the aquarium's wall, the square inside it, the square you start from going
# up ("up_at") or down ("down_at") (and arrive on coming down / up), and the way up the stairs from a storey whose floor
# block is F: points of the plan with fractions [x, height above F, z] (a square (x, z) runs from x to x + 1); the way
# down is the same backwards.
STAIRS = {
    "door": [AX1, 18], "inside": [AX1 - 1, 18], "up_at": [-8, 18], "down_at": [-9, 18],
    "up": [[-7.5, 1, 18.5], [-7.5, 2, 19.5], [-7.5, 3, 20.5], [-7.5, 4, 21.5], [-7.5, 4, 22.5],
           [-8.5, 4, 22.5], [-8.5, 5, 21.5], [-8.5, 6, 20.5], [-8.5, 7, 19.5], [-8.5, 7, 18.5]],
    # the stairs that join two storeys: the lower storey -> the part that builds them, and the floor they lead to
    # (they are there while that floor is bought)
    "parts": {"basement": "aq_stairs_down", "ground": "aq_stairs_up1", "floor2": "aq_stairs_up2"},
    "leads_to": {"basement": "basement", "ground": "floor2", "floor2": "floor3"},
    # the stair blocks of one flight [x, height above F, z] (the script looks at them: broken stairs, nobody goes up)
    "blocks": [[-8, 1, 19], [-8, 2, 20], [-8, 3, 21], [-9, 4, 21], [-9, 5, 20], [-9, 6, 19]],
}

# The new floors' tanks (like shack.AQ_TANKS: the water x0, x1, z0, z1 - always three high on its floor, under a glass
# lid - and the squares visitors stand on to look in). What they hold: aquarium_gen.HOLDS.
FLOOR_TANKS = [
    {"key": "rainbow", "name": "Rainbow Tank", "floor": "floor2", "water": (-21, -20, 20, 22),
     "spots": [(-18, 20, "-x"), (-18, 21, "-x"), (-18, 22, "-x")]},
    {"key": "sky", "name": "Sky Tank", "floor": "floor3", "water": (-21, -20, 14, 18),
     "spots": [(-18, 15, "-x"), (-18, 17, "-x")]},
    {"key": "reef", "name": "Sunny Reef Tank", "floor": "floor3", "water": (-17, -13, 22, 22),
     "spots": [(-17, 20, "+z"), (-15, 20, "+z"), (-13, 20, "+z")]},
    {"key": "abyss", "name": "Abyss Tank", "floor": "basement", "water": (-18, -13, 14, 14),
     "spots": [(-17, 16, "-z"), (-14, 16, "-z")]},
    {"key": "glow", "name": "Glow Tank", "floor": "basement", "water": (-17, -14, 19, 19),
     "spots": [(-16, 17, "+z"), (-14, 17, "+z"), (-16, 21, "-z"), (-14, 21, "-z")]},
]
# The Deep Sea Room's windows on the real sea: squares where visitors stand to look out (x, z, the way they look)
SEA_WINDOWS = [(-21, 15, "-x"), (-21, 18, "-x"), (-21, 21, "-x"), (-16, 22, "+z"), (-12, 22, "+z")]
# The sea floor outside the long window may be high in a shallow sea: this strip of it (on the -x side only - nothing
# else is ever built there) is turned into water so the window is never buried (scripts/aquarium.js; plan x0, x1,
# z0, z1, y0, y1; only natural ground is changed).
WINDOW_STRIP = (AX0 - 3, AX0 - 1, AZ0, AZ1, -5, -1)
# Kept free on the Play Floor for the kids' rides (rides_plan.py builds them): nothing of ours stands there at y 7..8.
RIDES_ROOM = [(-20, -16, 14, 18), (-14, -12, 14, 16), (-16, -14, 21, 22), (-13, -11, 17, 22), (-18, -11, 19, 19)]
RIDES_WALL = (-15, -11)         # ...and the Play Floor's +z wall stays plain between these x


def ring(block, x0, z0, x1, z1, y0, y1):
    """The four walls of a box (x0..x1, z0..z1), from y0 to y1."""
    return [(block, x0, y0, z0, x1, y1, z0), (block, x0, y0, z1, x1, y1, z1),
            (block, x0, y0, z0, x0, y1, z1), (block, x1, y0, z0, x1, y1, z1)]


def corners(block, y0, y1):
    """The aquarium's four corners, solid from y0 to y1."""
    return [(block, x, y0, z, x, y1, z) for x in (AX0, AX1) for z in (AZ0, AZ1)]


def annex(block, y0, y1):
    """The stairwell's own three walls (the fourth is the aquarium's wall x -10), from y0 to y1."""
    return [(block, -9, y0, 17, -7, y1, 17), (block, -9, y0, 23, -7, y1, 23), (block, -7, y0, 17, -7, y1, 23)]


def flight(F):
    """The stairs from a storey whose floor block is F up to the next one (and the square you come out on)."""
    return [
        (stairs(STAIR, "+z"), -8, F + 1, 19, -8, F + 1, 19),
        (stairs(STAIR, "+z"), -8, F + 2, 20, -8, F + 2, 20),
        (stairs(STAIR, "+z"), -8, F + 3, 21, -8, F + 3, 21),
        (AQ_TRIM, -9, F + 3, 22, -8, F + 3, 22),                      # the landing
        (stairs(STAIR, "-z"), -9, F + 4, 21, -9, F + 4, 21),
        (stairs(STAIR, "-z"), -9, F + 5, 20, -9, F + 5, 20),
        (stairs(STAIR, "-z"), -9, F + 6, 19, -9, F + 6, 19),
        (AQ_TRIM, -9, F + 6, 18, -8, F + 6, 18),                      # where you come out, one storey up
        (AQ_TRIM, -9, F + 1, 22, -8, F + 1, 22),                      # a rail: the floor here is open over the landing below
    ]


def tank(key, bottom=SAND):
    """A tank's glass box (with its lid), its sandy bottom and its water, on its own floor."""
    t = next(t for t in FLOOR_TANKS if t["key"] == key)
    x0, x1, z0, z1 = t["water"]
    y = FLOORS[t["floor"]]["y"]
    return [(AQ_GLASS, x0 - 1, y, z0 - 1, x1 + 1, y + 3, z1 + 1),
            (bottom, x0, y - 1, z0, x1, y - 1, z1),
            ("minecraft:water", x0, y, z0, x1, y + 2, z1)]


def dots(block, y, squares):
    return [(block, x, y, z, x, y, z) for x, z in squares]


# ------------------------------------------------------------------------------------------ the stairwell
# Its ground storey: walls, a floor at deck height, a roof, and a doorway in the aquarium's wall (the aquarium's
# windows on that side become wall: the stairwell stands right in front of them).
AQ_STAIRS_0 = [
    (AIR, -9, 1, 18, -8, 5, 22),
    (AQ_TRIM, -9, 0, 17, -7, 0, 23),
    *annex(AQ_TRIM, 1, 1), *annex(AQ_WALL, 2, 4), *annex(AQ_TRIM, 5, 5),
    (AQ_TRIM, -7, 1, 17, -7, 5, 17), (AQ_TRIM, -7, 1, 23, -7, 5, 23),
    (AQ_GLASS, -7, 2, 19, -7, 3, 21),                                 # a window toward the dock
    ("minecraft:sea_lantern", -7, 4, 18, -7, 4, 18), ("minecraft:sea_lantern", -7, 4, 22, -7, 4, 22),
    (AQ_WALL, AX1, 2, 17, AX1, 3, 21),                                # the aquarium's windows here become wall...
    (AIR, AX1, 1, 18, AX1, 2, 18),                                    # ...with a doorway into the stairwell
    (sign("-x", "Stairs\nto more\nfloors!"), AX1 - 1, 3, 18, AX1 - 1, 3, 18),
    (AQ_TRIM, -9, 6, 17, -7, 6, 23),                                  # the roof
]

# Down to the Deep Sea Room: under the water, so the shell comes first (floor and walls, all solid), then the air
# inside, then the stairs. The hole in the ground storey's floor is cut last of all.
AQ_STAIRS_DOWN = [
    (AQ_TRIM, AX1, -6, 17, -7, -6, 23),
    (AQ_TRIM, AX1, -5, 17, -7, -1, 17), (AQ_TRIM, AX1, -5, 23, -7, -1, 23),
    (AQ_TRIM, -7, -5, 17, -7, -1, 23), (AQ_TRIM, AX1, -5, 17, AX1, -1, 23),
    (AQ_GLASS, -7, -4, 19, -7, -2, 21),                               # a window into the sea
    ("minecraft:sea_lantern", -7, -3, 18, -7, -3, 18), ("minecraft:sea_lantern", -7, -3, 22, -7, -3, 22),
    (PLUG, -9, -5, 18, -8, -1, 22),                                   # (see PLUG)
    (AIR, -9, -5, 18, -8, -1, 22),
    *flight(-6),
    (AIR, -9, 0, 20, -9, 0, 21),
    (AIR, -9, 0, 22, -8, 0, 22),                                      # head room over the landing (to turn onto the stairs)
    (AQ_TRIM, -9, 1, 22, -8, 1, 22),                                  # ...and a rail beside that gap
]

STAIRS_UP = {}
for _F, _bright in ((0, False), (6, True)):
    _T = _F + 6                     # the storey above: its floor block
    _part = [
        (AIR, -9, _F + 1, 19, -8, _T, 22),                            # room for the stairs (through the roof below)
        *annex(AQ_TRIM, _T, _T + 1),
        *annex(AQ_GLASS if _bright else AQ_WALL, _T + 2, _T + 4),
        *annex(AQ_TRIM, _T + 5, _T + 5),
        (AQ_TRIM, -7, _T, 17, -7, _T + 5, 17), (AQ_TRIM, -7, _T, 23, -7, _T + 5, 23),
        (AIR, -9, _T + 1, 18, -8, _T + 5, 22),
        *flight(_F),
        (AQ_TRIM, -8, _T, 19, -8, _T, 21),                            # a floor beside the stairs coming up
        (AQ_TRIM, -9, _T + 1, 22, -8, _T + 1, 22),                    # a rail by the gap over the landing (head room to turn there)
        ("minecraft:sea_lantern", -7, _T + 4, 18, -7, _T + 4, 18), ("minecraft:sea_lantern", -7, _T + 4, 22, -7, _T + 4, 22),
    ]
    if not _bright:
        _part.append((AQ_GLASS, -7, _T + 2, 19, -7, _T + 3, 21))
    _part.append((AQ_TRIM, -9, _T + 6, 17, -7, _T + 6, 23))          # the roof
    if _bright:
        _part.append(("minecraft:glass", -9, _T + 6, 18, -8, _T + 6, 22))
    STAIRS_UP[_T] = _part
AQ_STAIRS_UP1, AQ_STAIRS_UP2 = STAIRS_UP[6], STAIRS_UP[12]

# ------------------------------------------------------------------------------------------ the Deep Sea Room
# Under the aquarium, under the water: dark, with glowing lights, and glass walls on three sides looking out into the
# real sea (a long panorama window on the -x side). Two tanks: the Abyss Tank along the land-side window (its back is
# that window) and the Glow Tank in the middle (look in from both sides). The shell first, then the air.
DEEP_FLOOR = "minecraft:black_concrete"
GLOW = ["minecraft:pearlescent_froglight", "minecraft:verdant_froglight", "minecraft:sea_lantern"]
AQ_BASEMENT = [
    (AQ_TRIM, AX0, -6, AZ0, AX1, -6, AZ1),                            # the floor...
    *ring(AQ_TRIM, AX0, AZ0, AX1, AZ1, -5, -1),                       # ...the walls...
    (AQ_GLASS, AX0, -4, AZ0 + 1, AX0, -1, AZ1 - 1),                   # ...glass: the long window on the -x side...
    (AQ_GLASS, AX0 + 1, -4, AZ0, AX1 - 1, -1, AZ0),                   # ...the land side...
    (AQ_GLASS, AX0 + 1, -4, AZ1, AX1 - 1, -1, AZ1),                   # ...and the far side
    (PLUG, AX0 + 1, -5, AZ0 + 1, AX1 - 1, -1, AZ1 - 1),               # (see PLUG)
    (AIR, AX0 + 1, -5, AZ0 + 1, AX1 - 1, -1, AZ1 - 1),                # then the air inside
    (DEEP_FLOOR, AX0 + 1, -6, AZ0 + 1, AX1 - 1, -6, AZ1 - 1),
    *tank("abyss"), *tank("glow"),
    # glowing things in the tanks' bottoms and in the floor
    ("minecraft:sea_lantern", -16, -6, 14, -16, -6, 14), ("minecraft:pearlescent_froglight", -13, -6, 14, -13, -6, 14),
    ("minecraft:verdant_froglight", -18, -6, 14, -18, -6, 14),
    ("minecraft:pearlescent_froglight", -17, -6, 19, -17, -6, 19), ("minecraft:sea_lantern", -15, -6, 19, -15, -6, 19),
    ("minecraft:ochre_froglight", -14, -6, 19, -14, -6, 19),
    *[(GLOW[i % 3], x, -6, z, x, -6, z) for i, (x, z) in enumerate(((-20, 16), (-20, 20), (-12, 16), (-12, 20), (-18, 22), (-16, 15)))],
    # signs: the room's name over the door, the tanks' names, and one in the big window
    (sign("-x", "Deep Sea\nRoom"), AX1 - 1, -3, 18, AX1 - 1, -3, 18),
    (sign("+z", "Abyss\nTank"), -15, -2, 16, -15, -2, 16),
    (sign("-z", "Glow\nTank"), -15, -2, 17, -15, -2, 17), (sign("+z", "Glow\nTank"), -15, -2, 21, -15, -2, 21),
    (sign("+x", "The real sea!\nLook out!"), AX0 + 1, -1, 18, AX0 + 1, -1, 18),
    (AIR, AX1, -5, 18, AX1, -4, 18),                                  # the doorway to the stairs (last: both sides are dry)
]

# ------------------------------------------------------------------------------------------ the Play Floor
# Over the ground floor (its floor is where the ground floor's skylight was). The Rainbow Tank in the far corner; the
# rest is open floor for the kids' rides (RIDES_ROOM, built by rides_plan.py). Its roof is a skylight like the ground
# floor's was (the Sky Gallery's floor takes its place when that is bought).
_RAINBOW = ["minecraft:red_stained_glass", "minecraft:orange_stained_glass", "minecraft:yellow_stained_glass",
            "minecraft:lime_stained_glass", "minecraft:light_blue_stained_glass"]
AQ_FLOOR2 = [
    (AIR, AX0, 7, AZ0, AX1, 11, AZ1),
    (AQ_TRIM, AX0, 6, AZ0, AX1, 6, AZ1),
    ("minecraft:light_blue_concrete", AX0 + 1, 6, AZ0 + 1, AX1 - 1, 6, AZ1 - 1),
    *dots("minecraft:sea_lantern", 6, ((-21, 16), (-17, 20), (-15, 19), (-11, 19))),
    *ring(AQ_TRIM, AX0, AZ0, AX1, AZ1, 7, 7), *ring(AQ_WALL, AX0, AZ0, AX1, AZ1, 8, 10), *ring(AQ_TRIM, AX0, AZ0, AX1, AZ1, 11, 11),
    *corners(AQ_TRIM, 7, 11),
    (AQ_GLASS, AX0, 8, 14, AX0, 9, 17), (AQ_GLASS, -20, 8, AZ0, -12, 9, AZ0), (AQ_GLASS, AX1, 8, 14, AX1, 9, 16),
    (AQ_GLASS, -18, 8, AZ1, -16, 9, AZ1),
    *tank("rainbow"),
    ("minecraft:fire_coral_block", -21, 6, 20, -21, 6, 20), ("minecraft:horn_coral_block", -20, 6, 21, -20, 6, 21),
    ("minecraft:tube_coral_block", -21, 6, 22, -21, 6, 22), ("minecraft:sea_lantern", -20, 6, 20, -20, 6, 20),
    ("minecraft:bubble_coral_block", -20, 6, 22, -20, 6, 22),
    *[(_RAINBOW[i], AX0, 10, z, -19, 10, z) for i, z in enumerate(range(19, 24))],    # a rainbow lid
    (sign("+x", "Rainbow\nTank"), -18, 10, 21, -18, 10, 21),
    (sign("-x", "Play\nFloor"), AX1 - 1, 9, 18, AX1 - 1, 9, 18),
    (AIR, AX1, 7, 18, AX1, 8, 18),                                    # the doorway from the stairs
    (AQ_TRIM, AX0, 12, AZ0, AX1, 12, AZ1),                            # the roof: a skylight with lights in it
    ("minecraft:light_blue_stained_glass", AX0 + 1, 12, AZ0 + 1, AX1 - 1, 12, AZ1 - 1),
    *dots("minecraft:sea_lantern", 12, ((-19, 16), (-13, 16), (-19, 20), (-13, 20))),
]

# ------------------------------------------------------------------------------------------ the Sky Gallery
# On top: glass walls all round (but on the stairwell's side) and a glass roof with a little dome, so it is full of
# daylight. The Sky Tank along the far wall, the Sunny Reef Tank along the sea-side wall (both with glass backs).
AQ_FLOOR3 = [
    (AIR, AX0, 13, AZ0, AX1, 17, AZ1),
    (AQ_TRIM, AX0, 12, AZ0, AX1, 12, AZ1),
    ("minecraft:smooth_quartz", AX0 + 1, 12, AZ0 + 1, AX1 - 1, 12, AZ1 - 1),
    *dots("minecraft:sea_lantern", 12, ((-19, 16), (-13, 16), (-19, 20), (-13, 20))),   # (they light the Play Floor too)
    *ring(AQ_TRIM, AX0, AZ0, AX1, AZ1, 13, 13), *ring(AQ_GLASS, AX0, AZ0, AX1, AZ1, 14, 16), *ring(AQ_TRIM, AX0, AZ0, AX1, AZ1, 17, 17),
    *corners(AQ_TRIM, 13, 17),
    (AQ_WALL, AX1, 14, 17, AX1, 16, AZ1 - 1),                         # (the stairwell is on this side)
    *tank("sky"), *tank("reef"),
    ("minecraft:brain_coral_block", -21, 12, 15, -21, 12, 15), ("minecraft:sea_lantern", -20, 12, 17, -20, 12, 17),
    ("minecraft:tube_coral_block", -21, 12, 18, -21, 12, 18),
    ("minecraft:fire_coral_block", -17, 12, 22, -17, 12, 22), ("minecraft:horn_coral_block", -15, 12, 22, -15, 12, 22),
    ("minecraft:sea_lantern", -14, 12, 22, -14, 12, 22), ("minecraft:bubble_coral_block", -13, 12, 22, -13, 12, 22),
    (sign("+x", "Sky\nTank"), -18, 16, 16, -18, 16, 16),
    (sign("-z", "Sunny Reef\nTank"), -15, 16, 20, -15, 16, 20),
    (sign("-x", "Sky\nGallery"), AX1 - 1, 15, 18, AX1 - 1, 15, 18),
    (AIR, AX1, 13, 18, AX1, 14, 18),                                  # the doorway from the stairs
    # the roof: glass, with a little glass dome in the middle and lights in its corners
    (AQ_TRIM, AX0, 18, AZ0, AX1, 18, AZ1),
    ("minecraft:glass", AX0 + 1, 18, AZ0 + 1, AX1 - 1, 18, AZ1 - 1),
    (AIR, -19, 18, 16, -13, 18, 20),
    ("minecraft:glass", -19, 19, 16, -13, 19, 20),
    *dots("minecraft:sea_lantern", 18, ((AX0 + 1, AZ0 + 1), (AX1 - 1, AZ0 + 1), (AX0 + 1, AZ1 - 1), (AX1 - 1, AZ1 - 1))),
    (lantern(True), -20, 17, 21, -20, 17, 21), (lantern(True), -12, 17, 15, -12, 17, 15),
]

# Mending with the Play Floor bought: the ground floor's part, clearing only y 1..5 (see above).
assert shack.AQUARIUM[0] == (AIR, AX0, 1, AZ0, AX1, 6, AZ1), "the ground floor's part must start by clearing y 1..6"
AQ_GROUND_MEND = [(AIR, AX0, 1, AZ0, AX1, 5, AZ1)] + shack.AQUARIUM[1:]

# ------------------------------------------------------------------------------------------ into the shack's plan
BUILD_ORDER = ["aq_stairs_0", "aq_stairs_down", "aq_basement", "aq_stairs_up1", "aq_floor2", "aq_stairs_up2", "aq_floor3"]
shack.PARTS["aq_ground_mend"] = AQ_GROUND_MEND
for _name, _boxes in zip(BUILD_ORDER, (AQ_STAIRS_0, AQ_STAIRS_DOWN, AQ_BASEMENT, AQ_STAIRS_UP1, AQ_FLOOR2, AQ_STAIRS_UP2, AQ_FLOOR3)):
    shack.PARTS[_name] = _boxes
for _name in ["aq_ground_mend", *BUILD_ORDER]:
    shack.LOOSE.add(_name)
shack.SPARE = getattr(shack, "SPARE", set()) | {"aq_ground_mend"}   # parts that are not part of the finished building
# (the Deep Sea Room needs no posts of its own: the aquarium's posts, built first, go on down under its floor)
shack.STILTS["aq_stairs_0"] = [(-7, 17), (-7, 23), (-9, 23)]

# The aquarium script's places: every tank says which floor it is on (and the y you stand at to look in it); the
# floors, the stairs and the Deep Sea Room's windows.
for _t in shack.AQUARIUM_SPOTS["tanks"]:
    _t.setdefault("floor", "ground")
    _t.setdefault("y", FLOORS["ground"]["y"])
shack.AQUARIUM_SPOTS["tanks"] += [{"key": t["key"], "name": t["name"], "floor": t["floor"], "y": FLOORS[t["floor"]]["y"],
                                   "water": list(t["water"]), "spots": [list(s) for s in t["spots"]]} for t in FLOOR_TANKS]
shack.AQUARIUM_SPOTS["floors"] = {k: {"name": v["name"], "y": v["y"]} for k, v in FLOORS.items()}
shack.AQUARIUM_SPOTS["floor_order"] = ORDER
shack.AQUARIUM_SPOTS["stairs"] = STAIRS
shack.AQUARIUM_SPOTS["sea_windows"] = [list(w) for w in SEA_WINDOWS]
shack.AQUARIUM_SPOTS["window_strip"] = list(WINDOW_STRIP)
shack.AQUARIUM_SPOTS["floor_parts"] = BUILD_ORDER
# the Big Signs' old places (taken away once in worlds that had them) and new ones
shack.AQUARIUM_SPOTS["sign_old"] = [list(p) for p in shack.AQ_SIGN_OLD]
shack.AQUARIUM_SPOTS["sign_new"] = [[b[1], b[2], b[3]] for b in shack.AQ_SIGN]
