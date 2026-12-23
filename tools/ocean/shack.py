"""The Fishing Shack's building plan: a wooden shack on stilts over the sea, with a dock out the back.
The Lighthouse is an extra PART built when you buy that upgrade. (So was the Bunk Room: it is not sold any more -
workers need a Fishing Kit now, not a bed - but a world that bought it keeps it, so its plan stays here.)

Coordinates are the shack's own, in blocks:  x = across (-x is the lighthouse side, +x the bunk room side),
y = up from the deck (the deck floor is y 0, you stand at y 1), z = out to sea (z 0 is the deck's edge
nearest the land; the bridge to the land runs the other way, toward -z, and is laid out by the script).
Directions in the plan are written "+x", "-x", "+z", "-z" and turned with the shack.

Every part is a list of boxes: (block, x0, y0, z0, x1, y1, z1). A block is a game block id, or one of:
    stairs(id, high)          stairs whose HIGH side faces `high`
    stand(id, facing)         a block with a front (ours, a chest, a furnace), its front facing `facing`
    bed(head)                 a red bed whose pillow end is toward `head` (give the FOOT square)
    log(id, axis)             a log lying along "x" or "z" ("y" = standing up: just give the id)
    slab(id, top=False)
    lantern(hanging)
    ladder(facing)            a ladder on a wall, facing away from the wall toward `facing`
    sign(facing, text)        a wall sign that faces `facing` (put it in front of a wall)
    barrel()                  a barrel with its lid on top
    door(facing)              a spruce door facing `facing` (the way out; give the bottom square)
STILTS[part] = [(x, z), ...]: posts that go from under the deck down to the sea floor.
SPOTS = places the scripts need (where things are, where you stand when you arrive, where workers fish).
OPEN_SEA = where the sea must be open for the shack to go there; YARD = the land cleared by the bridge.
"""

PLANKS = "minecraft:spruce_planks"
LOG = "minecraft:spruce_log"
FENCE = "minecraft:spruce_fence"
ROOF = "minecraft:dark_oak_planks"
ROOF_STAIRS = "minecraft:dark_oak_stairs"
ROOF_SLAB = "minecraft:dark_oak_slab"
GLASS = "minecraft:glass_pane"
AIR = "minecraft:air"


def stairs(id_, high, top=False):
    return ("stairs", id_, high, top)


def stand(id_, facing):
    return ("face", id_, facing)


def bed(head):
    return ("bed", "minecraft:bed", head)


def log(id_, axis):
    return ("log", id_, axis)


def slab(id_, top=False):
    return ("slab", id_, top)


def lantern(hanging=False):
    return ("lantern", "minecraft:lantern", hanging)


def ladder(facing):
    return ("ladder", "minecraft:ladder", facing)


def sign(facing, text):
    return ("sign", "minecraft:spruce_wall_sign", facing, text)


def barrel():
    return ("barrel", "minecraft:barrel")


def door(facing):
    """A spruce door (give its BOTTOM square; the top half goes above it), facing `facing` (the way out)."""
    return ("door", "minecraft:spruce_door", facing)


def gable(x0, x1, z0, z1, y0, roof=ROOF, roof_stairs=ROOF_STAIRS, roof_slab=ROOF_SLAB):
    """A pointed roof whose ridge runs along z, starting at height y0 over x0..x1 (an odd width)."""
    out, y, a, b = [], y0, x0, x1
    while a < b:
        out.append((stairs(roof_stairs, "+x"), a, y, z0, a, y, z1))
        out.append((stairs(roof_stairs, "-x"), b, y, z0, b, y, z1))
        if a + 1 <= b - 1:
            out.append((roof, a + 1, y, z0, b - 1, y, z1))
        a, b, y = a + 1, b - 1, y + 1
    if a == b:
        out.append((slab(roof_slab), a, y, z0, a, y, z1))
    return out


# ------------------------------------------------------------------------------------------ the shack itself
# The deck is 19 x 17 (x -9..9, z 0..16). The cabin on it is 13 x 11 outside (x -6..6, z 3..13), so the room
# inside is 11 x 9. The dock is 5 wide and 16 long (x -2..2, z 17..32), with a Boat Port off its side.
BASE = [
    # make room: nothing in the way above the deck and dock
    (AIR, -9, 1, 0, 9, 12, 16),
    (AIR, -2, 1, 17, 2, 3, 32),
    # the deck and the dock
    (PLANKS, -9, 0, 0, 9, 0, 16),
    (PLANKS, -2, 0, 17, 2, 0, 32),
    # railings along the sides of the deck, with lanterns on the corner posts
    (FENCE, -9, 1, 0, -9, 1, 16),
    (FENCE, 9, 1, 0, 9, 1, 16),
    (lantern(), -9, 2, 0, -9, 2, 0), (lantern(), 9, 2, 0, 9, 2, 0),
    (lantern(), -9, 2, 16, -9, 2, 16), (lantern(), 9, 2, 16, 9, 2, 16),
    # posts and lanterns at the end of the dock
    (FENCE, -2, 1, 32, -2, 1, 32), (FENCE, 2, 1, 32, 2, 1, 32),
    (lantern(), -2, 2, 32, -2, 2, 32), (lantern(), 2, 2, 32, 2, 2, 32),
    # the cabin: plank walls, log corners
    (PLANKS, -6, 1, 3, 6, 3, 3),
    (PLANKS, -6, 1, 13, 6, 3, 13),
    (PLANKS, -6, 1, 3, -6, 3, 13),
    (PLANKS, 6, 1, 3, 6, 3, 13),
    (LOG, -6, 1, 3, -6, 3, 3), (LOG, 6, 1, 3, 6, 3, 3), (LOG, -6, 1, 13, -6, 3, 13), (LOG, 6, 1, 13, 6, 3, 13),
    # doorways: to the bridge (land side) and to the dock (sea side)
    (AIR, 0, 1, 3, 0, 2, 3),
    (AIR, 0, 1, 13, 0, 2, 13),
    # ...with doors, so drowned and zombies stay outside
    (door("-z"), 0, 1, 3, 0, 1, 3),
    (door("+z"), 0, 1, 13, 0, 1, 13),
    # windows
    (GLASS, -6, 2, 5, -6, 2, 6), (GLASS, -6, 2, 10, -6, 2, 11),
    (GLASS, 6, 2, 5, 6, 2, 6), (GLASS, 6, 2, 10, 6, 2, 11),
    (GLASS, -4, 2, 3, -2, 2, 3), (GLASS, 2, 2, 3, 4, 2, 3),
    (GLASS, -4, 2, 13, -2, 2, 13), (GLASS, 2, 2, 13, 4, 2, 13),
    # the roof
    *gable(-7, 7, 2, 14, 4),
    # inside, along the lighthouse wall: a crafting table and a furnace, the Tool Stand, the Fish Crate and the
    # Crew Barrel; along the other wall the Shack Desk and a bed; two chests by the dock door; three lanterns
    ("minecraft:crafting_table", -5, 1, 4, -5, 1, 4),
    (stand("minecraft:furnace", "+z"), -4, 1, 4, -4, 1, 4),
    (stand("ocean:tool_stand", "+x"), -5, 1, 6, -5, 1, 6),
    (stand("ocean:fish_crate", "+x"), -5, 1, 8, -5, 1, 8),
    (barrel(), -5, 1, 9, -5, 1, 9),
    (stand("minecraft:chest", "-z"), -4, 1, 12, -4, 1, 12),
    (stand("minecraft:chest", "-z"), -2, 1, 12, -2, 1, 12),
    (stand("ocean:shack_desk", "-x"), 5, 1, 5, 5, 1, 5),
    (bed("+z"), 5, 1, 10, 5, 1, 10),
    (lantern(True), 0, 3, 8, 0, 3, 8), (lantern(True), -3, 3, 6, -3, 3, 6), (lantern(True), 3, 3, 10, 3, 3, 10),
    # outside: the name over the door, and crates of gear by the dock door
    (sign("-z", "Fishing\nShack"), 0, 3, 2, 0, 3, 2),
    (barrel(), -3, 1, 14, -3, 1, 14), (barrel(), 3, 1, 14, 3, 1, 14),
]

# ------------------------------------------------------------------------------------------ Bunk Room (upgrade)
# Next to the deck on the +x side; you go out of the cabin's side door, across the deck and in.
BUNKS = [
    (AIR, 10, 1, 2, 15, 6, 14),
    (PLANKS, 10, 0, 3, 15, 0, 13),
    (PLANKS, 10, 1, 3, 15, 3, 3),
    (PLANKS, 10, 1, 13, 15, 3, 13),
    (PLANKS, 10, 1, 3, 10, 3, 13),
    (PLANKS, 15, 1, 3, 15, 3, 13),
    (LOG, 10, 1, 3, 10, 3, 3), (LOG, 15, 1, 3, 15, 3, 3), (LOG, 10, 1, 13, 10, 3, 13), (LOG, 15, 1, 13, 15, 3, 13),
    (GLASS, 15, 2, 5, 15, 2, 6), (GLASS, 15, 2, 10, 15, 2, 11),
    (ROOF, 10, 4, 2, 15, 4, 14),
    (slab(ROOF_SLAB), 11, 5, 2, 14, 5, 14),
    (AIR, 6, 1, 8, 6, 2, 8),            # a side door in the cabin's wall
    (AIR, 9, 1, 8, 9, 1, 8),            # a gap in the deck's railing
    (AIR, 10, 1, 8, 10, 2, 8),          # the Bunk Room's door
    (door("+x"), 6, 1, 8, 6, 1, 8),
    (door("-x"), 10, 1, 8, 10, 1, 8),
    (lantern(True), 12, 3, 8, 12, 3, 8),
    (barrel(), 11, 1, 12, 11, 1, 12),
]
BUNK_BEDS = [   # one more bed for each level of the Bunk Room upgrade
    [(bed("+x"), 13, 1, 5, 13, 1, 5)],
    [(bed("+x"), 13, 1, 11, 13, 1, 11)],
    [(bed("+x"), 13, 1, 8, 13, 1, 8)],
]

# ------------------------------------------------------------------------------------------ Lighthouse (upgrade)
# On its own little platform next to the deck on the -x side.
LH_X0, LH_X1, LH_Z0, LH_Z1 = -15, -11, 6, 10       # the tower's outside walls
LH_X, LH_Z = (LH_X0 + LH_X1) // 2, (LH_Z0 + LH_Z1) // 2
LIGHTHOUSE = [
    (AIR, -16, 1, 5, -10, 20, 11),
    (PLANKS, -16, 0, 5, -10, 0, 11),
    (AIR, -9, 1, LH_Z - 1, -9, 1, LH_Z + 1),          # a gap in the railing to walk across
]
for _y in range(1, 13):
    _band = "minecraft:red_concrete" if (_y - 1) // 3 % 2 else "minecraft:white_concrete"
    LIGHTHOUSE += [(_band, LH_X0, _y, LH_Z0, LH_X1, _y, LH_Z1), (AIR, LH_X0 + 1, _y, LH_Z0 + 1, LH_X1 - 1, _y, LH_Z1 - 1)]
LIGHTHOUSE += [
    (AIR, LH_X1, 1, LH_Z, LH_X1, 2, LH_Z),               # the door, facing the shack
    (door("+x"), LH_X1, 1, LH_Z, LH_X1, 1, LH_Z),
    (ladder("+x"), LH_X0 + 1, 1, LH_Z, LH_X0 + 1, 13, LH_Z),    # up the inside of the far wall
    ("minecraft:white_concrete", LH_X0, 13, LH_Z0, LH_X1, 13, LH_Z1),
    (ladder("+x"), LH_X0 + 1, 13, LH_Z, LH_X0 + 1, 13, LH_Z),   # the hole in the floor at the top of the ladder
    ("minecraft:glass", LH_X0, 14, LH_Z0, LH_X1, 15, LH_Z1),
    (AIR, LH_X0 + 1, 14, LH_Z0 + 1, LH_X1 - 1, 15, LH_Z1 - 1),
    ("minecraft:sea_lantern", LH_X1 - 1, 14, LH_Z, LH_X1 - 1, 14, LH_Z),
    ("minecraft:glowstone", LH_X1 - 1, 15, LH_Z, LH_X1 - 1, 15, LH_Z),
    ("minecraft:red_concrete", LH_X0, 16, LH_Z0, LH_X1, 16, LH_Z1),
    ("minecraft:red_concrete", LH_X0 + 1, 17, LH_Z0 + 1, LH_X1 - 1, 17, LH_Z1 - 1),
    ("minecraft:red_concrete", LH_X, 18, LH_Z, LH_X, 18, LH_Z),
    ("minecraft:lightning_rod", LH_X, 19, LH_Z, LH_X, 19, LH_Z),
]

# ------------------------------------------------------------------------------------------ Fish Restaurant (upgrade)
# An open deck under a striped awning, off the deck's sea-side corner on the +x side (past the Bunk Room). You walk
# in from the deck through a gap in its railing. Tables and chairs fill the middle; the kitchen is a row of cooking
# stations along the far (+x) edge, their fronts facing the cook. The script (scripts/restaurant.js) runs the
# cooking and the customers; RESTAURANT_SPOTS says where things are.
RX0, RX1, RZ0, RZ1 = 10, 22, 15, 27
SEAT = "minecraft:spruce_stairs"
TABLE = "minecraft:spruce_slab"
# (x, z, the way the customer looks): two chairs at each of four tables
SEATS = [(12, 18, "+x"), (14, 18, "-x"), (16, 18, "+x"), (18, 18, "-x"),
         (12, 22, "+x"), (14, 22, "-x"), (16, 22, "+x"), (18, 22, "-x")]
TABLES = [(13, 18), (17, 18), (13, 22), (17, 22)]
STATIONS = {"kitchen_rack": (RX1, 1, 17), "cutting_board": (RX1, 1, 19), "fish_grill": (RX1, 1, 21),
            "sandwich_board": (RX1, 1, 23), "soup_pot": (RX1, 1, 25)}
_BACK = {"+x": "-x", "-x": "+x", "+z": "-z", "-z": "+z"}
RESTAURANT = [
    (AIR, RX0, 1, RZ0, RX1, 5, RZ1),
    (PLANKS, RX0, 0, RZ0, RX1, 0, RZ1),
    (AIR, 9, 1, RZ0, 9, 1, RZ0),                           # a gap in the deck's railing: the way in
    # the railing (not across the way in - the two squares at x RX0 and RX0 + 1, z RZ0 - and not where the kitchen
    # stands)
    (FENCE, RX0 + 2, 1, RZ0, RX1, 1, RZ0),
    (FENCE, RX0, 1, RZ0 + 3, RX0, 1, RZ1),
    (FENCE, RX0, 1, RZ1, RX1, 1, RZ1),
    (FENCE, RX1, 1, RZ0, RX1, 1, RZ1),
    # the posts that hold the awning up
    *[(LOG, x, 1, z, x, 3, z) for x, z in ((RX0, RZ0 + 1), (RX1, RZ0), (RX0, RZ1), (RX1, RZ1), (16, RZ0), (16, RZ1),
                                             (RX0, 21))],
    # the awning: red and white stripes
    *[("minecraft:red_wool" if (x - RX0) % 2 == 0 else "minecraft:white_wool", x, 4, RZ0, x, 4, RZ1)
      for x in range(RX0, RX1 + 1)],
    (sign("-x", "Fish\nRestaurant"), 9, 3, RZ0 + 1, 9, 3, RZ0 + 1),
    (stand("ocean:open_sign", "-x"), RX0, 1, RZ0 + 2, RX0, 1, RZ0 + 2),
    # tables (a slab up high) with a chair on each side
    *[(slab(TABLE, top=True), x, 1, z, x, 1, z) for x, z in TABLES],
    *[(stairs(SEAT, _BACK[look]), x, 1, z, x, 1, z) for x, z, look in SEATS],
    # the kitchen
    *[(stand(f"ocean:{name}", "-x"), x, y, z, x, y, z) for name, (x, y, z) in STATIONS.items()],
    (barrel(), 11, 1, RZ1 - 1, 11, 1, RZ1 - 1), (barrel(), 12, 1, RZ1 - 1, 12, 1, RZ1 - 1),
    (lantern(True), 13, 3, 20, 13, 3, 20), (lantern(True), 17, 3, 20, 17, 3, 20),
    (lantern(True), 21, 3, 18, 21, 3, 18), (lantern(True), 21, 3, 24, 21, 3, 24),
    (lantern(True), 12, 3, RZ0 + 1, 12, 3, RZ0 + 1),
]
# Places the restaurant script needs: where customers sit (and which way they look), the cooking stations, the
# OPEN / CLOSED sign, the way in.
RESTAURANT_SPOTS = {"seats": [list(q) for q in SEATS], "stations": {k: list(v) for k, v in STATIONS.items()},
                    "sign": [RX0, 1, RZ0 + 2], "door": [RX0, 1, RZ0], "cook": [RX1 - 1, 1, 21],
                    "box": [RX0, RX1, RZ0, RZ1]}

PARTS = {"base": BASE, "bunks": BUNKS, "bunk_bed_1": BUNK_BEDS[0], "bunk_bed_2": BUNK_BEDS[1],
         "bunk_bed_3": BUNK_BEDS[2], "lighthouse": LIGHTHOUSE, "restaurant": RESTAURANT}
# Parts that are NOT sure to stand over open sea (they were added after worlds already had a shack, so the place is
# not looked at when the shack's site is chosen; whatever is in the way is cleared when they are built).
LOOSE = {"restaurant"}

# Ladders down into the water on both sides of the dock, so you can climb out after a swim or getting out of a
# boat. Each one hangs on a stilt (STILTS["base"] has posts at x -2 and 2, z 20 and 24); built after the stilts.
LADDERS = [(ladder(look), x, -1, z, x, 0, z) for x, look in ((-3, "-x"), (3, "+x")) for z in (20, 24)]

PARTS["ladders"] = LADDERS

STILTS = {
    "base": [(x, z) for x in (-9, -3, 3, 9) for z in (0, 8, 16)] + [(x, z) for x in (-2, 2) for z in (20, 24, 28, 32)],
    "bunks": [(15, 3), (15, 8), (15, 13), (10, 3), (10, 13)],
    "lighthouse": [(-16, 5), (-16, 11), (-10, 5), (-10, 11)],
    "restaurant": [(RX0, RZ0), (RX1, RZ0), (RX0, RZ1), (RX1, RZ1), (16, RZ0), (16, RZ1), (RX0, 21), (RX1, 21)],
}

# ------------------------------------------------------------------------------------------ Aquarium (upgrade)
# A glass-tank hall off the deck's sea-side corner on the -x side (the mirror image of the Fish Restaurant). You walk
# in from the deck through a gap in its railing and a doorway in its wall. Three tanks of real glass and sea water:
# the Big Blue Tank along the far wall, the Coral Tank along the land-side wall (both with glass backs, so you see
# daylight through them) and the Window Tank in the middle, which you can look into from both sides. The Aquarium
# Desk stands by the door. In the sea-side corner is the kids' play corner: a tower with a ladder, a copper slide
# and a soft, colourful mat. scripts/aquarium.js runs the visitors and the creatures you see swimming in the tanks;
# AQUARIUM_SPOTS says where things are; what the tanks hold and how much visitors like it: tools/ocean/aquarium_gen.py.
AX0, AX1, AZ0, AZ1 = -22, -10, 13, 23
AQ_WALL, AQ_TRIM, AQ_GLASS = "minecraft:prismarine_bricks", "minecraft:dark_prismarine", "minecraft:glass"
# the tanks: the water inside (x0, x1, z0, z1; always y 1..3, under a glass lid at y 4) and the squares visitors
# stand on to look in (x, z, the way they look)
AQ_TANKS = [
    {"key": "big", "name": "Big Blue Tank", "water": (-21, -20, 14, 22),
     "spots": [(-18, 16, "-x"), (-18, 18, "-x"), (-18, 20, "-x")]},
    {"key": "coral", "name": "Coral Tank", "water": (-17, -13, 14, 14),
     "spots": [(-17, 16, "-z"), (-15, 16, "-z"), (-13, 16, "-z")]},
    {"key": "window", "name": "Window Tank", "water": (-16, -14, 18, 18),
     "spots": [(-16, 16, "+z"), (-14, 16, "+z"), (-16, 20, "-z"), (-14, 20, "-z")]},
]
SLIDE = "minecraft:waxed_cut_copper"
AQUARIUM = [
    (AIR, AX0, 1, AZ0, AX1, 6, AZ1),
    (AQ_TRIM, AX0, 0, AZ0, AX1, 0, AZ1),                        # the floor
    # the walls: a dark band at the bottom and the top, prismarine bricks between
    *[(b, x0, y0, z0, x1, y1, z1) for x0, z0, x1, z1 in ((AX0, AZ0, AX1, AZ0), (AX0, AZ1, AX1, AZ1), (AX0, AZ0, AX0, AZ1), (AX1, AZ0, AX1, AZ1))
      for b, y0, y1 in ((AQ_TRIM, 1, 1), (AQ_WALL, 2, 4), (AQ_TRIM, 5, 5))],
]
for _t in AQ_TANKS:
    _x0, _x1, _z0, _z1 = _t["water"]
    AQUARIUM += [(AQ_GLASS, _x0 - 1, 1, _z0 - 1, _x1 + 1, 4, _z1 + 1),          # a glass box with a lid...
                 ("minecraft:sandstone", _x0, 0, _z0, _x1, 0, _z1),          # ...a sandy bottom...
                 ("minecraft:water", _x0, 1, _z0, _x1, 3, _z1)]              # ...full of sea water
AQUARIUM += [
    # in the tanks: coral and lights on the bottom
    ("minecraft:sea_lantern", -20, 0, 17, -20, 0, 17), ("minecraft:sea_lantern", -21, 0, 20, -21, 0, 20),
    ("minecraft:tube_coral_block", -21, 0, 15, -21, 0, 15), ("minecraft:brain_coral_block", -21, 0, 18, -21, 0, 18),
    ("minecraft:fire_coral_block", -21, 0, 22, -21, 0, 22), ("minecraft:horn_coral_block", -20, 0, 20, -20, 0, 20),
    ("minecraft:bubble_coral_block", -20, 0, 15, -20, 0, 15),
    ("minecraft:sea_lantern", -15, 0, 14, -15, 0, 14), ("minecraft:brain_coral_block", -17, 0, 14, -17, 0, 14),
    ("minecraft:horn_coral_block", -13, 0, 14, -13, 0, 14), ("minecraft:tube_coral_block", -14, 0, 14, -14, 0, 14),
    ("minecraft:sea_lantern", -15, 0, 18, -15, 0, 18), ("minecraft:fire_coral_block", -16, 0, 18, -16, 0, 18),
    ("minecraft:bubble_coral_block", -14, 0, 18, -14, 0, 18),
    # the corners stay solid; windows to the deck and over the play corner
    *[(AQ_TRIM, x, 1, z, x, 5, z) for x in (AX0, AX1) for z in (AZ0, AZ1)],
    (AQ_GLASS, AX1, 2, 17, AX1, 3, 21), (AQ_GLASS, -17, 3, AZ1, -13, 4, AZ1),
    # the roof: a sky-blue glass skylight with sea lanterns in it
    (AQ_TRIM, AX0, 6, AZ0, AX1, 6, AZ1),
    ("minecraft:light_blue_stained_glass", AX0 + 1, 6, AZ0 + 1, AX1 - 1, 6, AZ1 - 1),
    *[("minecraft:sea_lantern", x, 6, z, x, 6, z) for x in (-19, -13) for z in (16, 20)],
    # the way in: a gap in the deck's railing, a doorway, the name over it; the Aquarium Desk just inside
    (AIR, -9, 1, 15, -9, 1, 15), (AIR, AX1, 1, 15, AX1, 2, 15),
    (sign("+x", "Aquarium"), -9, 3, 15, -9, 3, 15),
    (stand("ocean:aquarium_desk", "+z"), -11, 1, 14, -11, 1, 14),
    # the tanks' names (on their glass lids)
    (sign("+x", "Big Blue\nTank"), -18, 4, 18, -18, 4, 18), (sign("+z", "Coral\nTank"), -13, 4, 16, -13, 4, 16),
    (sign("-z", "Window\nTank"), -15, 4, 16, -15, 4, 16), (sign("+z", "Window\nTank"), -15, 4, 20, -15, 4, 20),
    # the play corner: a tower (ladder up its front), a copper slide down to a soft, colourful mat
    ("minecraft:red_concrete", -12, 1, 21, -11, 1, 22), ("minecraft:yellow_concrete", -12, 2, 21, -11, 2, 22),
    (ladder("-z"), -11, 1, 20, -11, 2, 20),
    (SLIDE, -14, 1, 21, -13, 1, 22), (slab(SLIDE + "_slab"), -13, 2, 21, -13, 2, 22), (slab(SLIDE + "_slab"), -15, 1, 21, -15, 1, 22),
    *[(c, x, 1, z, x, 1, z) for (x, z), c in zip(((-18, 21), (-17, 21), (-16, 21), (-18, 22), (-17, 22), (-16, 22)),
                                                 ("minecraft:red_carpet", "minecraft:yellow_carpet", "minecraft:light_blue_carpet",
                                                  "minecraft:lime_carpet", "minecraft:magenta_carpet", "minecraft:orange_carpet"))],
]
# Places the aquarium script needs. Points with a fraction ("start" ...) are places in the plan, not squares: the
# square (x, z) runs from x to x + 1 and from z to z + 1. The slide: a kid stands on the ladder's square ("foot"),
# climbs to "up", steps onto the tower ("top"), sits at "start", slides past "bend" to "end", lands on the mat
# ("land") and gets up on the square "out". "solid": blocks that must be there for the slide to work.
AQUARIUM_SPOTS = {
    "box": [AX0, AX1, AZ0, AZ1], "door": [AX1, 15], "inside": [AX1 - 1, 15], "deck": [-8, 15],
    "desk": [-11, 1, 14], "sign": [-9, 3, 15], "mid": [-16, 18],
    "tanks": [{"key": t["key"], "name": t["name"], "water": list(t["water"]), "spots": [list(s) for s in t["spots"]]}
              for t in AQ_TANKS],
    "slide": {"foot": [-11, 20], "up": 3.0, "top": [-10.5, 3.0, 21.5], "start": [-12.0, 3.0, 22.0],
              "bend": [-15.0, 1.5, 22.0], "end": [-16.0, 1.0, 22.0], "land": [-16.5, 1.0, 22.0], "out": [-17, 21],
              "solid": [[-12, 2, 21], [-11, 2, 22], [-13, 2, 21], [-14, 1, 22], [-15, 1, 21]],
              "room": [[-11, 3, 21], [-11, 4, 21], [-12, 3, 22], [-12, 4, 22]], "ladder": [[-11, 1, 20], [-11, 2, 20]]},
}
PARTS["aquarium"] = AQUARIUM
LOOSE.add("aquarium")

# The Aquarium's own upgrades (bought at the Aquarium Desk: aquarium_gen.AQ_UPGRADES), each built as a part of its own
# after the aquarium (scripts/aquarium.js builds them again after the aquarium is mended).
# Sea Decorations: kelp and sea grass in the tanks' water (both hold water, so the tanks stay full), more coral and
# lights in their sandy bottoms.
AQ_DECOR = [
    ("minecraft:kelp", -21, 1, 16, -21, 2, 16), ("minecraft:kelp", -21, 1, 21, -21, 3, 21), ("minecraft:kelp", -20, 1, 14, -20, 2, 14),
    ("minecraft:seagrass", -21, 1, 14, -21, 1, 14), ("minecraft:seagrass", -21, 1, 18, -21, 1, 19),
    ("minecraft:seagrass", -20, 1, 22, -20, 1, 22), ("minecraft:seagrass", -20, 1, 17, -20, 1, 17),
    ("minecraft:kelp", -17, 1, 14, -17, 2, 14), ("minecraft:seagrass", -15, 1, 14, -15, 1, 14), ("minecraft:seagrass", -13, 1, 14, -13, 1, 14),
    ("minecraft:seagrass", -16, 1, 18, -16, 1, 18), ("minecraft:seagrass", -14, 1, 18, -14, 1, 18),
    ("minecraft:sea_lantern", -21, 0, 14, -21, 0, 14), ("minecraft:sea_lantern", -20, 0, 22, -20, 0, 22),
    ("minecraft:fire_coral_block", -20, 0, 19, -20, 0, 19), ("minecraft:tube_coral_block", -21, 0, 17, -21, 0, 17),
    ("minecraft:bubble_coral_block", -16, 0, 14, -16, 0, 14), ("minecraft:sea_lantern", -13, 0, 14, -13, 0, 14),
]
# Gift Shop: a barrel of toys in front of the slide's tower, its sign on the tower; visitors stand in front of it
AQ_GIFT = [(barrel(), -12, 1, 20, -12, 1, 20), (sign("-z", "Gift Shop\nToy fish!"), -12, 2, 20, -12, 2, 20)]
# Big Signs: on the aquarium's wall, facing the deck (by its door: until 2026-12-12 they were at z 17, 19, 21, where
# the stairwell to the new floors stands now - aquarium.js moves them once in worlds that had them there: AQ_SIGN_OLD)
AQ_SIGN = [(sign("+x", "SHARKS!\nOCTOPUSES!\nJELLYFISH!"), -9, 4, 14, -9, 4, 14),
           (sign("+x", "Come and see\nthe AQUARIUM!"), -9, 4, 15, -9, 4, 15),
           (sign("+x", "Kids: try\nthe SLIDE!"), -9, 4, 16, -9, 4, 16)]
AQ_SIGN_OLD = [(-9, 4, 17), (-9, 4, 19), (-9, 4, 21)]
for _name, _part in (("aq_decor", AQ_DECOR), ("aq_gift", AQ_GIFT), ("aq_sign", AQ_SIGN)):
    PARTS[_name] = _part
    LOOSE.add(_name)
AQUARIUM_SPOTS["gift"] = {"block": [-12, 1, 20], "stand": [-12, 19, "+z"]}
STILTS["aquarium"] = [(AX0, AZ0), (AX1, AZ0), (AX0, AZ1), (AX1, AZ1), (-16, AZ0), (-16, AZ1), (AX0, 18), (AX1, 19)]

# The Boat Port that comes with the shack: an old dock 3 wide going `long` squares out from the dock's side, its
# first square at (x, z), toward `out`. The Old Boat waits past its end (scripts/boat.js builds it, post and all).
BOAT_PORT = {"x": -3, "z": 28, "out": "-x", "long": 3}
BOAT_ROOM = (-13, -6, 26, 30)       # where the boats wait (the biggest boat, moored past the end of the port's dock)

# Where the sea must be open (water, all at one height) for the shack to go there: (x0, x1, z0, z1) boxes.
# Under the deck, the dock, the Bunk Room, the Lighthouse, the Boat Port and its boat, and room for boats ahead.
OPEN_SEA = [
    (-10, 10, 0, 17),        # the deck
    (-3, 3, 17, 33),         # the dock
    (10, 16, 2, 14),         # the Bunk Room
    (-17, -10, 4, 12),       # the Lighthouse
    (-13, -3, 25, 31),       # the Boat Port and its boat
    (-6, 6, 34, 45),         # open water in front of the dock: room to sail
]
# Everything any part may cover, and the open sea around it (x0, x1, z0, z1).
FOOTPRINT = (min(min(b[0] for b in OPEN_SEA), AX0), max(max(b[1] for b in OPEN_SEA), RX1), min(b[2] for b in OPEN_SEA), max(b[3] for b in OPEN_SEA))
BRIDGE = {"half_width": 2, "longest": 12}     # the walkway to the land, laid out by the script
# The yard: the land where the bridge comes ashore is cleared and made flat at the deck's height, `half` blocks
# either side of the bridge and `deep` blocks inland. A column is left alone if it would need digging down more
# than `cut` blocks or filling up more than `fill` (a hill, a hole), or if it is water or something built.
YARD = {"half": 7, "deep": 15, "cut": 6, "fill": 4}

SPOTS = {
    "arrive": (0, 1, 7),                 # where you stand when you come to the shack (in the middle of the cabin)
    "tool_stand": (-5, 1, 6),
    "fish_crate": (-5, 1, 8),
    "shack_desk": (5, 1, 5),
    "dock_end": (0, 1, 32),
    "crew_barrel": (-5, 1, 9),           # the barrel in the cabin where hired workers put their catch
    # where hired workers stand to fish: (x, y, z, the way they look)
    # (along the dock's sides, the dock's end, then the deck's sea edge either side of the dock)
    "fishing": [(-2, 1, 19, "-x"), (2, 1, 19, "+x"), (-2, 1, 23, "-x"), (2, 1, 23, "+x"), (2, 1, 27, "+x"),
                (0, 1, 32, "+z"), (2, 1, 31, "+x"), (-1, 1, 32, "+z"), (1, 1, 32, "+z"),
                (-4, 1, 16, "+z"), (4, 1, 16, "+z"), (-6, 1, 16, "+z"), (6, 1, 16, "+z"), (2, 1, 29, "+x"), (8, 1, 16, "+z")],
    # (the 14th was (-8, 1, 16, "+z") until 2026-12-12: the Aquarium's stairwell stands in front of it now. Workers
    # remember their spot by its place in this list, so it was swapped in place for one on the dock.)
    "bunk_room": (12, 1, 8),
    "lighthouse_top": (LH_X, 14, LH_Z0 + 1),
}


# ------------------------------------------------------------------------------------------ more parts
# Each of these modules adds its own parts to PARTS / LOOSE / STILTS when it is loaded (they are loaded here, at the
# very end, so they can use everything above):
#   aquarium_floors   the Aquarium's stairwell, Play Floor, Sky Gallery and Deep Sea Room (Aquarium Desk upgrades)
#   rides_plan        the kids' rides in and around the Aquarium (the smooth slide, the Giant Slide, ...)
#   building_plan     upgrades of the other buildings (the cabin, the Lighthouse, the Fish Restaurant)
from . import aquarium_floors, rides_plan, building_plan  # noqa: E402,F401
from . import cafe_plan  # noqa: E402,F401  (the Aquarium Café: an Aquarium Desk upgrade, cafe_plan.py)
from . import waterpark_plan  # noqa: E402,F401  (the Water Park: a Shack Desk upgrade, waterpark_plan.py)
