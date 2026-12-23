"""The big moving rides, for a park with many stars (5 and up):

    pirate_ship     Swinging Pirate Ship: a ship on four long arms swings higher and higher over a little pool.
    bumper_boats    Bumper Boats: round boats drift about a pool and bump each other softly.
    drop_tower      Splash Drop Tower: a ring of seats climbs a tall tower, stops, drops, and slows down softly just
                    over the pool.
    volcano_slide   Volcano Slide: climb up inside a volcano and slide down round it into a pool. It rumbles and puffs
                    orange sparkles now and then. (The "slide" brain of scripts/brains/slides.js does the sliding.)
    octopus_ride    Spinning Octopus: a big friendly octopus, a tub on each arm; it spins and its arms go up and down.
    sky_coaster     Sky Coaster: bigger and longer than the Tall Water Coaster, played by the coasters' own brain
                    (scripts/brains/coasters.js) through its table. Needs the modules `slides` and `coasters`.

Guests and players ride them all: tap a seat (or a boat, a tub, a coaster boat; or step onto the volcano's top); sneak
to get off; nobody is ever hurt by a fall.

How a thing is written: tools/park/plan.py. Models and motions: tools/park/thrill_models.py. What the parts do:
scripts/brains/thrill.js. Numbers for the script -> scripts/thrill_table.js. Notes: ParkAddon/design/thrill.md.
"""
import json
import math

from PIL import Image

from .. import coasters_models as CM
from .. import slides_models as SM
from .. import thrill_models as M
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID
from ..plan import AIR, WATER, facing, ladder, lantern, slab, thing
from . import coasters as CO
from . import slides as SL

IDS = {"seat": "park:thrill_seat", "ship": "park:pirate_ship", "frame": "park:pirate_frame", "ring": "park:drop_ring", "octopus": "park:ride_octopus",
       "boat": "park:bumper_boat", "chute": "park:volcano_chute", "sky_a": "park:sky_track_a", "sky_b": "park:sky_track_b"}
PUFF = "park:volcano_puff"
BRAINS = ["brains/thrill.js"]

QUARTZ, WHITE_C, POOL_FLOOR, FENCE = SL.QUARTZ, SL.WHITE_C, SL.POOL_FLOOR, SL.FENCE
WATER_TOP = SL.WATER_TOP
C = lambda name: f"minecraft:{name}_concrete"
SIGN = lambda x, z=0: (facing(SIGN_ID, "-z"), x, 1, z, x, 1, z)

# ---- the script's numbers
TH = {
    "WAIT": 60,              # ticks a ride waits once somebody sits in it (others may still get in)...
    "HOLD": 160,             # ...and at most this many more for guests on their way to a seat
    "CLOSE": 14,             # no guest sets off for a seat in the last this many ticks before it starts
    "WALK": 3.0,             # guests walk this fast on a ride (blocks a second)
    "SAFE_FALL": 2.5,        # a player who gets off higher than this floats down (Slow Falling)
    "AGAIN": 30,             # ticks after a ride before you can get on again
    "SEAT_DOWN": 0.12,       # a player's seat is this far under the top of the bench (guests sit on its top)
    "RUMBLE": [500, 900],    # the volcano rumbles after this many ticks (shortest, longest)
}
SEAT = [0.0, -TH["SEAT_DOWN"], 0.0]
SOUNDS = {"go": ["note.bell", 1.2, 0.8], "whoosh": ["mob.bat.takeoff", 0.7, 0.8], "clack": ["random.click", 1.5, 0.35],
          "wheee": ["mob.bat.takeoff", 1.1, 0.9], "splash": ["random.splash", 0.8, 1.0], "tune": ["note.flute", 1.0, 0.5],
          "land": ["random.pop", 1.2, 0.7], "bump": ["mob.slime.small", 1.2, 0.6], "rumble": ["random.explode", 0.5, 0.22],
          "bubble": ["liquid.lavapop", 0.8, 0.8]}
SAYS = {
    "on": "§bAll aboard!§r It starts in a moment... §7(sneak to get off)",
    "go": "§eHere we go!§r §7(sneak to get off)",
    "busy": "§7It is moving - wait for it to stop!",
    "landed": ["§aWhat a ride!§r Tap a seat to go again.", "§bWOW!§a That was AWESOME!", "§aAgain! Again!"],
    "wait": ["Here we go!", "Hold on tight!", "I'm so excited!", "Is it starting?"],
    "count": ["§e3...", "§62...", "§c1...", "§b§lWHEEEEE!"],
    "boat": "§bBumper Boats!§r Look where you want to go. §7(sneak to get off)",
    "bump": ["Bump!", "Boing!", "Hee hee!", "Got you!", "Excuse me!", "Bumpity bump!"],
    "rumble": "§6Rumble, rumble...§r the volcano is awake!",
    "cheer": {
        "pirate_ship": ["Ahoy!", "Arrr!", "Yo ho ho!", "Higher! Higher!", "Wheee!", "Ship ahoy!"],
        "drop_tower": ["WHEEEE!", "AAAAH!", "Woo-hoo!", "My tummy!", "Again!"],
        "octopus_ride": ["Round and round!", "Hello, octopus!", "Up we go!", "Wheee!", "So many arms!"],
    },
}


def _cells_to_boxes(cells):
    """{(x, y, z): block id} -> plan boxes (a block nobody can see may be any of them, or left out)."""
    return [(c, x0, y0, z0, x1 - 1, y1 - 1, z1 - 1) for x0, y0, z0, x1, y1, z1, c in M.boxes_of(cells)]


def _lamp(x, z, wool=None):
    return [(FENCE, x, 1, z, x, 2, z), ("minecraft:sea_lantern" if not wool else wool, x, 3, z, x, 3, z)]


# ================================================================ the Swinging Pirate Ship (21 x 9)
# The axle is over square (10, 5), 11 up, on a frame (a model: park:pirate_frame) with legs at z 3.5 and z 7.5; the ship
# hangs over a pool (x 6..14, z 4..6) and swings along x. In front of it a step up (z 2, 3) and the way in.
FRAME_AT = (10.5, 6.0, 2.0)            # where the frame's mob stands (in the open air in front of it)


def _ship_blocks():
    wood = "minecraft:spruce_planks"
    out = [("minecraft:smooth_sandstone", 0, 0, 0, 20, 0, 8), ("minecraft:cyan_terracotta", 9, 0, 0, 11, 0, 1),
           (WHITE_C, 5, -1, 3, 15, -1, 7), (POOL_FLOOR, 6, -1, 4, 14, -1, 6), (WATER, 6, 0, 4, 14, 0, 6),
           (wood, 6, 1, 3, 14, 1, 3), (slab("minecraft:spruce_slab"), 6, 1, 2, 14, 1, 2)]
    out.append(SIGN(0))
    out += _lamp(1, 0) + _lamp(19, 0)
    return out


def _ship_seats():
    px, _, _ = M.SHIP["pivot"]
    out = []
    for x, _, z, _ in M.ship_seats():
        X = round(px + x, 3)
        out.append([[X, 1, 1.5], [X, 1.5, 2.5], [X, 2, 3.5]])
    return out


# ================================================================ the Splash Drop Tower (13 x 15)
# The tower is 3 x 3 (x 5..7, z 7..9), 24 high, in a pool of 7 x 7; the ring of seats goes up and down round it.
def _tower_blocks():
    out = [(QUARTZ, 0, 0, 0, 12, 0, 14), (C("yellow"), 3, 0, 0, 9, 0, 1), (C("light_blue"), 1, 0, 3, 11, 0, 13),
           (WHITE_C, 2, -1, 4, 10, 0, 12), (POOL_FLOOR, 3, -2, 5, 9, -2, 11), (WATER, 3, -1, 5, 9, 0, 11),
           (WHITE_C, 5, -1, 7, 7, 23, 9)]
    for i, c in enumerate(["red", "orange", "yellow", "lime", "light_blue", "purple"]):
        y = 1 + i * 4
        top = min(23, y + 2)
        out += [(C(c), 6, y, 7, 6, top, 7), (C(c), 6, y, 9, 6, top, 9), (C(c), 5, y, 8, 5, top, 8), (C(c), 7, y, 8, 7, top, 8)]
        if top < 23:
            for x, z in ((6, 7), (6, 9), (5, 8), (7, 8)):
                out.append(("minecraft:sea_lantern", x, y + 3, z, x, y + 3, z))
    out += [(C("yellow"), 4, 24, 6, 8, 24, 10), (C("light_blue"), 5, 25, 7, 7, 25, 9), (C("light_blue"), 6, 26, 8, 6, 26, 8),
            ("minecraft:sea_lantern", 6, 27, 8, 6, 27, 8), SIGN(0)]
    return out + _lamp(12, 0)


def _tower_seats():
    cx, cz = M.TOWER["centre"]
    out = []
    for i, (dx, _, dz, _) in enumerate(M.ring_seats()):
        x, z = round(cx + dx, 3), round(cz + dz, 3)
        side = i // 3
        if side == 0:
            legs = [[x, 1, 3.5], [x, 1, 4.6]]
        elif side == 2:
            s = 11.5 if x >= cx else 1.5
            legs = [[s, 1, 3.5], [s, 1, 13.5], [x, 1, 13.5], [x, 1, 12.4]]
        else:
            s = 11.5 if side == 1 else 1.5
            legs = [[s, 1, 3.5], [s, 1, z], [10.4 if side == 1 else 2.6, 1, z]]
        out.append(legs)
    return out


# ================================================================ the Spinning Octopus (19 x 21)
# The octopus stands in a round pool in the middle (9.5, 11.5); its tubs come down on a ring of coloured floor; guests
# walk round the outside to their tub.
def _octo_blocks():
    cx, cz = M.OCTO["centre"]
    out = [(QUARTZ, 0, 0, 0, 18, 0, 20), (C("yellow"), 6, 0, 0, 12, 0, 1)]
    cells, water = {}, []
    names = ["red", "orange", "yellow", "lime", "cyan", "light_blue", "purple", "pink"]
    for x in range(19):
        for z in range(21):
            r = math.hypot(x + .5 - cx, z + .5 - cz)
            if r < 3.2:
                water.append((x, z))
            elif r < 4.3:
                cells[(x, 0, z)] = WHITE_C
            elif r < 7.9:
                a = math.degrees(math.atan2(z + .5 - cz, x + .5 - cx))
                cells[(x, 0, z)] = C(names[int(((a + 22.5) % 360) // 45)])
    out += _cells_to_boxes(cells)
    out += _cells_to_boxes({(x, -1, z): POOL_FLOOR for x, z in water}) + _cells_to_boxes({(x, 0, z): WATER for x, z in water})
    out += [SIGN(0)] + _lamp(1, 1) + _lamp(17, 1) + _lamp(1, 19) + _lamp(17, 19)
    return out


def _octo_seats():
    cx, cz = M.OCTO["centre"]
    out = []
    for a, _ in M.octo_seats():
        want = ((a * 45 + 90 + 180) % 360) - 180            # how far round from the front (-90 degrees)
        n = max(1, math.ceil(abs(want) / 22.5))
        legs = []
        for i in range(n + 1):
            b = math.radians(-90 + want * i / n)
            legs.append([round(cx + 8.7 * math.cos(b), 2), 1, round(cz + 8.7 * math.sin(b), 2)])
        b = math.radians(a * 45)
        legs.append([round(cx + 7.8 * math.cos(b), 2), 1, round(cz + 7.8 * math.sin(b), 2)])
        out.append(legs)
    return out


# ================================================================ Bumper Boats (17 x 14)
# A pool (water x 1..15, z 3..12, one deep) with a dock along its front (z 0..2).
BUMPER = {
    "boats": 7, "R": M.BOAT_R, "bench": M.BOAT_BENCH, "top": WATER_TOP, "seat_down": TH["SEAT_DOWN"],
    "box": [1.0, 16.0, 3.0, 13.0],              # the water (x0, x1, z0, z1)
    "docks": [[4.5, 4.0], [8.5, 4.0], [12.5, 4.0]],   # where a boat stops to let a guest on or off...
    "stand": [[4.5, 1, 2.5], [8.5, 1, 2.5], [12.5, 1, 2.5]],  # ...and where the guest stands
    "queue": [[2.5, 1, 1.0], [6.5, 1, 1.0], [10.5, 1, 1.0], [14.5, 1, 1.0], [3.5, 1, 0.5], [13.5, 1, 0.5]],
    "DRIFT": 0.45, "GUEST": 1.9, "PLAYER": 3.2, "DOCK": 1.8,   # how fast a boat likes to go (blocks a second)
    "PULL": 3.2,                                # how quickly it gets there (blocks a second, each second)
    "BOUNCE": 0.85, "PUSH": 0.9,                # what is left of the speed after a bump; a little extra push
    "TURN": 110,                                # it turns to the way it goes at most this fast (degrees a second)
    "GIVE_UP": 240,                             # a boat that can't get to the dock in this many ticks: the guest swims
    "colours": len(M.BOAT_COLOURS),
}


def _bumper_blocks():
    out = [(QUARTZ, 0, 0, 0, 16, 0, 13), (C("yellow"), 0, 0, 1, 16, 0, 1),
           (WHITE_C, 0, -1, 2, 16, 0, 13), (POOL_FLOOR, 1, -1, 3, 15, -1, 12), (WATER, 1, 0, 3, 15, 0, 12)]
    for x, _ in BUMPER["docks"]:
        out.append((C("lime"), int(x), 0, 2, int(x), 0, 2))
    wools = ["red", "blue", "yellow", "lime"]
    for i, (x, z) in enumerate(((0, 2), (16, 2), (0, 13), (16, 13))):
        out += [(FENCE, x, 1, z, x, 3, z), (f"minecraft:{wools[i]}_wool", x, 4, z, x, 4, z)]
    for i, x in enumerate(range(3, 15, 2)):                                        # little flags along the back
        out += [(FENCE, x, 1, 13, x, 1, 13), (f"minecraft:{wools[i % 4]}_wool", x, 2, 13, x, 2, 13)]
    return out + [SIGN(0)]


# ================================================================ the Volcano Slide (26 x 20)
# The hill's middle is (9.5, 9.5). A tunnel (x 9) leads in from the front to a ladder up the middle; you come out in
# the crater (you stand at y 13). The chute starts at the crater's right edge, winds one and three quarter times round
# the hill, wider and wider, and runs along the back into a pool at the right (water x 19..24, z 16..18).
V_C = (9.5, 9.5)
_VR = [3.8, 5.2, 6.6, 8.0]                                  # the four bends: front half, back half, front half, back quarter
_VX = [9.5, 10.9, 9.5, 10.9]
_PI = math.pi
VOLCANO_SEGS = [("arc", (_VX[0], V_C[1]), _VR[0], 0.0, -_PI), ("arc", (_VX[1], V_C[1]), _VR[1], _PI, 0.0),
                ("arc", (_VX[2], V_C[1]), _VR[2], 0.0, -_PI), ("arc", (_VX[3], V_C[1]), _VR[3], _PI, _PI / 2),
                ("line", (_VX[3], 17.5), (19.0, 17.5))]
_VB = (_VR[0] + _VR[1] + _VR[2]) * _PI + _VR[3] * _PI / 2
_VL = _VB + 19.0 - _VX[3]
VOLCANO_KEYS = [(0.0, 13.0, -0.165), (_VB, 2.75, -0.19), (_VL, 0.95, 0.0)]
VOLCANO_CHUTE = {"line": VOLCANO_SEGS + [("line", (19.0, 17.5), (24.3, 17.5))], "chute_len": _VL,
                 "H": SM.hermite(VOLCANO_KEYS), "water_top": WATER_TOP}
VOLCANO_TRACK = {"hw": 0.62, "th": 0.19, "rw": 0.13, "rh": 0.35, "origin": (9.5, 14.5, 9.5),
                 "colour": lambda kind, s, tags: hexc("fff1c4") if kind == "wall" else hexc("ffd23f") if int(s / 1.5) % 2 else hexc("ff9a2e")}
VOLCANO_GO = {
    "queue": [[7.5, 1, 0.5], [11.5, 1, 0.5], [6.5, 1, 0.5], [12.5, 1, 0.5]],
    "in": [[9.5, 1, 0.5, "walk", "WALK"], [9.5, 1, 8.5, "walk", "WALK"], [9.5, 1, 9.5, "walk", "WALK"],
           [9.5, 13, 9.5, "climb", "CLIMB"], [12.3, 13, 9.5, "walk", "WALK"]],
    "wait_yaw": -90,
    "out": [[21.5, 0.35, 16.6, "swim", "SWIM"], [21.5, 1, 14.5, "walk", "WALK"], [21.5, 1, 0.5, "walk", "WALK"]],
    "start": [12.85, 14.1, 8.6, 10.4, 12.7, 13.8],
    "box": [0, 26, 0, 20],
}


def _volcano_top(r):
    """How high the hill is (the top block's y) this far from its middle."""
    keys = [(0, 12), (3.25, 12), (4.4, 10), (5.8, 7), (7.2, 4), (8.3, 2), (9.1, 1), (9.4, 0)]
    for (r0, h0), (r1, h1) in zip(keys, keys[1:]):
        if r <= r1:
            return h0 + (h1 - h0) * (r - r0) / (r1 - r0)
    return 0


def _volcano_columns():
    """{(x, z): top block's y} of the hill, with a ledge for the chute."""
    tops = {}
    for x in range(0, 20):
        for z in range(1, 20):
            h = round(_volcano_top(math.hypot(x + .5 - V_C[0], z + .5 - V_C[1])))
            if h >= 1:
                tops[(x, z)] = h
    H, L = VOLCANO_CHUTE["H"], VOLCANO_CHUTE["chute_len"]
    under = {}
    n = int(L * 10)
    for i in range(n + 1):
        s = L * i / n
        (px, pz), _ = CM.RP.point_at(VOLCANO_SEGS, s)
        for x in range(math.floor(px - .75), math.floor(px + .75) + 1):
            for z in range(math.floor(pz - .75), math.floor(pz + .75) + 1):
                d = math.hypot(px - min(x + 1, max(x, px)), pz - min(z + 1, max(z, pz)))
                if d < .64:
                    t = math.floor(H(s) - .19 - .02) - 1
                    under[(x, z)] = min(t, under.get((x, z), 99))
    for c, t in under.items():
        if t >= 1:
            tops[c] = t
        else:
            tops.pop(c, None)
    tops[(12, 9)] = 12                                      # the step from the crater onto the chute
    return tops


def _volcano_blocks():
    tops = _volcano_columns()
    cells = {}
    flows = [-2.55, -0.75, 0.35, 1.25, 2.3]                # five orange streaks down the sides (painted: no lava)
    for (x, z), top in tops.items():
        dx, dz = x + .5 - V_C[0], z + .5 - V_C[1]
        r, a = math.hypot(dx, dz), math.atan2(dz, dx)
        for y in range(1, top + 1):
            n = (x * 73 + y * 37 + z * 179) % 11
            c = "minecraft:brown_terracotta" if n < 5 else "minecraft:gray_terracotta" if n < 8 else "minecraft:packed_mud"
            if y >= 9 and n < 9:
                c = "minecraft:blackstone" if n < 5 else "minecraft:gray_terracotta"
            if top <= 2 and n < 9:
                c = "minecraft:moss_block" if n % 2 or y < top else "minecraft:grass_block"
            for f in flows:
                w = abs((a - f - .13 * math.sin(r * 1.6) + math.pi) % (2 * math.pi) - math.pi) * r
                if r > 2.6 and w < .75 and top > 2:
                    c = C("yellow") if w < .3 and n < 6 else C("orange")
            if r < 3.25 and y == 12:
                c = "minecraft:shroomlight" if n in (1, 4, 8) else C("orange")
            cells[(x, y, z)] = c
    # the crater's rim, open toward the chute
    for x in range(5, 14):
        for z in range(5, 14):
            r = math.hypot(x + .5 - V_C[0], z + .5 - V_C[1])
            if 1.9 < r < 2.7 and not (x >= 11 and z in (8, 9, 10)):
                for y in range(13, 14 + ((x * 5 + z * 3) % 3 == 0)):
                    cells[(x, y, z)] = "minecraft:blackstone" if (x + z) % 3 else C("orange")
    # the tunnel and the shaft; lights over the tunnel
    for z in range(0, 9):
        for y in (1, 2):
            cells.pop((9, y, z), None)
    for y in range(1, 13):
        cells.pop((9, y, 9), None)
        cells[(9, y, 10)] = C("orange")                      # (the ladder's wall)
    for z in (4, 7):
        cells[(9, 3, z)] = "minecraft:shroomlight"
    for x, y in ((8, 1), (10, 1), (8, 2), (10, 2), (8, 3), (9, 3), (10, 3)):
        cells[(x, y, 1)] = C("orange") if (x + y) % 2 else C("yellow")               # the painted door
    # (grass with a block on it withers to dirt: so dirt is put under the hill and the palms from the start)
    out = [("minecraft:grass_block", 0, 0, 0, 25, 0, 19), *_cells_to_boxes({(x, 0, z): "minecraft:dirt" for x, z in tops}),
           ("minecraft:dirt", 23, 0, 3, 23, 0, 3), ("minecraft:dirt", 23, 0, 11, 23, 0, 11), (QUARTZ, 0, 0, 0, 25, 0, 0), (C("orange"), 9, 0, 0, 9, 0, 9),
           (QUARTZ, 20, 0, 1, 22, 0, 14),
           (WHITE_C, 18, -1, 15, 25, 0, 19), (POOL_FLOOR, 19, -2, 16, 24, -2, 18), (WATER, 19, -1, 16, 24, 0, 18)]
    out += _cells_to_boxes(cells) + [(ladder("-z"), 9, 1, 9, 9, 12, 9)]
    out += SL._palm(23, 3, 5) + SL._palm(23, 11, 4)
    return out + [SIGN(0)]


# ================================================================ the Sky Coaster (31 x 21)
# The station at the front (the front boat stops at x 11.5, z 2, facing +x). The lift climbs along the front, round the
# right front corner and up the right side to 26; at the back right corner the big drop starts, along the back; a
# hill, two turns at the left, a dip and a hill along the middle, round and round (one and a half turns), a splash
# through the long pool (z 6.5), and a turn back into the station.
_SX = 11.5
_HP = math.pi / 2
_LIFT1, _LIFT2, _LIFT3 = 25.5 - _SX, 3 * _HP, 10.5
_LIFTL = _LIFT1 + _LIFT2 + _LIFT3
_LH = [(0.0, 1.25, 0.0), (1.0, 1.25, 0.0), (4.5, 3.6, 0.95), (_LIFTL - 3.0, 24.7, 0.85), (_LIFTL, 26.0, 0.0)]


def _shift(keys, by):
    """Height keys for a piece that starts `by` along a longer line of keys: its value and slope at both ends."""
    H = SM.hermite(keys)
    slope = lambda s: (H(s + 1e-4) - H(s - 1e-4)) / 2e-4

    def piece(length):
        inner = [(s - by, h, m) for s, h, m in keys if by + 1e-6 < s < by + length - 1e-6]
        return [(0.0, H(by), slope(by)), *inner, (length, H(by + length), slope(by + length))]
    return piece


SKY_PIECES = [
    {"kind": "plan", "segs": [("line", (_SX, 2.0), (25.5, 2.0))], "h": _shift(_LH, 0.0)(_LIFT1), "marks": [(0.9, _LIFT1, "lift")]},
    {"kind": "plan", "segs": [("arc", (25.5, 5.0), 3.0, -_HP, 0.0)], "h": _shift(_LH, _LIFT1)(_LIFT2), "marks": [(0, _LIFT2, "lift")]},
    {"kind": "plan", "segs": [("line", (28.5, 5.0), (28.5, 15.5))], "h": _shift(_LH, _LIFT1 + _LIFT2)(_LIFT3), "marks": [(0, _LIFT3 - .3, "lift")]},
    {"kind": "plan", "segs": [("arc", (25.5, 15.5), 3.0, 0.0, _HP)], "h": [(0.0, 26.0, 0.0), (3 * _HP, 25.0, -0.45)], "bank": 15},
    # the big drop, and up a hill
    {"kind": "plan", "segs": [("line", (25.5, 18.5), (5.0, 18.5))],
     "h": [(0.0, 25.0, -0.45), (10.0, 2.2, 0.0), (17.5, 8.8, 0.55), (20.5, 9.8, 0.0)]},
    {"kind": "plan", "segs": [("arc", (5.0, 16.0), 2.5, _HP, 2 * _HP)], "h": [(0.0, 9.8, 0.0), (2.5 * _HP, 9.0, -0.4)], "bank": 35},
    {"kind": "plan", "segs": [("line", (2.5, 16.0), (2.5, 13.0))], "h": [(0.0, 9.0, -0.4), (3.0, 6.6, -0.8)]},
    {"kind": "plan", "segs": [("arc", (5.0, 13.0), 2.5, 2 * _HP, 3 * _HP)], "h": [(0.0, 6.6, -0.8), (2.5 * _HP, 4.2, -0.4)], "bank": 35},
    # a dip and a hill along the middle, then round and round
    {"kind": "plan", "segs": [("line", (5.0, 10.5), (20.0, 10.5))],
     "h": [(0.0, 4.2, -0.4), (3.5, 3.2, 0.0), (10.5, 7.1, 0.25), (15.0, 7.4, -0.15)]},
    {"kind": "plan", "segs": [("arc", (20.0, 7.0), 3.5, _HP, -3 * _HP)], "h": [(0.0, 7.4, -0.15), (3.5 * 4 * _HP, 4.4, -0.1)], "bank": 30},
    {"kind": "plan", "segs": [("arc", (20.0, 8.5), 2.0, _HP, -_HP)], "h": [(0.0, 4.4, -0.1), (2.0 * 2 * _HP, 3.8, -0.2)], "bank": 30},
    # down into the long pool, splash, out of it and round into the station
    {"kind": "plan", "segs": [("line", (20.0, 6.5), (4.25, 6.5))],
     "h": [(0.0, 3.8, -0.2), (6.0, 0.5, 0.0), (12.5, 0.5, 0.0), (15.75, 1.25, 0.0)], "marks": [(5.0, 13.5, "bare"), (12.0, 15.75, "push")]},
    {"kind": "plan", "segs": [("arc", (4.25, 4.25), 2.25, _HP, 3 * _HP)], "h": [(0.0, 1.25, 0.0), (2.25 * 2 * _HP, 1.25, 0.0)],
     "marks": [(0.0, 9.0, "push")]},
    {"kind": "plan", "segs": [("line", (4.25, 2.0), (_SX, 2.0))], "h": [(0.0, 1.25, 0.0), (_SX - 4.25, 1.25, 0.0)],
     "marks": [(0.0, _SX, "push")]},
]
SKY_PHYS = {"G": 9.8, "F": 0.15, "D": 0.018, "WATER": 3.0, "WATER_D": 0.12, "LIFT": 3.6, "LAUNCH": 2.2, "VMIN": 2.2,
            "VMAX": 15.0, "PUSH": 3.2, "IN": 1.8, "BRAKE": 4.0, "BRAKE_LEN": 5.0, "CRAWL": 0.8, "water_top": WATER_TOP}
_BOW = [hexc(c) for c in ("ff5f57", "ff9a2e", "ffd23f", "6fdc5a", "3fd0d4", "5a8cf0", "a77af0")]
SKY_TRACK = {"hw": 0.65, "th": 0.19, "rw": 0.13, "rh": 0.38, "post_gap": 2.6, "post_size": 2, "post_colour": hexc("e8eef2"),
             "origin": (14.5, 1.5, 12.5), "split": lambda x, y, z: 0 if x < 21.2 else 1,
             "colour": lambda kind, s, tags: hexc("fbfbf4") if kind == "wall" else (hexc("8a96a3") if int(s * 2) % 2 else hexc("5d6873"))
             if kind == "lift" else _BOW[int(s / 4) % 7]}
SKY_GO = {"car": "car", "cars": 5, "rows": 1, "gap": 1.45,
          "queue": [[5.5, 1, 0.5], [6.5, 1, 0.5], [7.5, 1, 0.5], [8.5, 1, 0.5], [9.5, 1, 0.5], [10.5, 1, 0.5], [11.5, 1, 0.5], [12.5, 1, 0.5]],
          "exit": [12.5, 1, 0.5], "platform": [9.5, 1, 0.5], "box": [0, 31, 0, 21]}


def _sky_blocks():
    out = [(QUARTZ, 0, 0, 0, 30, 0, 3), ("minecraft:grass_block", 0, 0, 4, 30, 0, 20), (QUARTZ, 0, 0, 4, 16, 0, 8),
           (WHITE_C, 5, -1, 4, 16, -1, 8), (POOL_FLOOR, 6, -2, 5, 15, -2, 7), (WATER, 6, -1, 5, 15, 0, 7)]
    out += CO._station(5, 12, 4, "minecraft:light_blue_wool")
    out += [("minecraft:dirt", 12, 0, 14, 12, 0, 14)] + SL._palm(12, 14, 4)
    return out + [SIGN(30)]


# ================================================================ pictures for the kits
_ICON = {"W": "fbfbf4", "R": "e8463c", "Y": "ffd23f", "O": "ff8a2a", "b": "3fa8e8", "w": "ffffff", "B": "8a5426", "D": "5e3a1c",
         "Q": "f4f1e6", "P": "9a6ae0", "p": "b98df0", "k": "23232e", "G": "6fe06a", "g": "3fa83a", "C": "3fd0d4", "m": "6b4a35",
         "n": "4a3a30", "s": "ff8fb8", "e": "c8ccd2"}


def _icon(*rows):
    return outline(grid(list(rows), _ICON))


ICONS = {
    "pirate_ship": _icon(
        ".......DD.......",
        "......D..D......",
        ".....D.kkk......",
        ".....D.kwk......",
        "....DWWWWWWW....",
        "....DRRRRRRR....",
        "....DWWWWWWW....",
        "...D.RRRRRRR....",
        "...D....D...D...",
        ".YY.....D...DYY.",
        ".YRR....D...RRY.",
        "..RRRRRRRRRRRR..",
        "..BBYBBYBBYBB...",
        "...BBBBBBBBB....",
        "bwb.DDDDDDD.bwbb",
        "bbbbbbbbbbbbbbbb"),
    "bumper_boats": _icon(
        "................",
        "....k...........",
        "...RRRR.........",
        "..RWkkWR........",
        ".RWkkkkWR.......",
        ".WRkkkkRW.k.....",
        ".RWRkkRWRYYYY...",
        "..RRWWRRYbkkbY..",
        "bw.RRRRYbkkkkbYb",
        "bbbbbbbbYkkkkYbb",
        "bbwwbbbYbYkkYbYb",
        "bbbbbbbbYYbbYYbb",
        "bbbbbwwbbYYYYbbb",
        "bbbbbbbbbbbbbbbb",
        "QQQQQQQQQQQQQQQQ",
        "................"),
    "drop_tower": _icon(
        ".......YY.......",
        "......YYYY......",
        "......WRRW......",
        "......WRRW......",
        "..RRYYWOOWGGPP..",
        "..RRYYWOOWGGPP..",
        "..kkkkkkkkkkkk..",
        "......WYYW......",
        ".e..e.WYYW.e..e.",
        "......WGGW......",
        ".e..e.WGGW.e..e.",
        "......WCCW......",
        "..w...WCCW...w..",
        ".bwbb.WPPW.bbwb.",
        "bbbbbbbbbbbbbbbb",
        "QQQQQQQQQQQQQQQQ"),
    "volcano_slide": _icon(
        "....O..Y..O.....",
        "......O..Y......",
        "...Y..OYO.......",
        ".....nOYOn......",
        "....nnOOOnn.....",
        "....mnnOnnYY....",
        "...YYYYYYYOm....",
        "...mmnOmnnmm....",
        "..mnnmOOmnmmm...",
        "..mOOOOYYYYYYY..",
        ".YYYYYYmnmmmmm..",
        ".mnmmOOmnmnnmYY.",
        "gmmnkkkmmYYYYYbb",
        "ggmmkkkYYYmmbwbb",
        "gggmkkkmmgggbbbb",
        "................"),
    "octopus_ride": _icon(
        ".....WWWWW......",
        "....CCCCCCC.....",
        "....PPPPPPP.....",
        "...PPPPPPPPP....",
        "...PwwPPPwwP....",
        "...PwkPPPkwP....",
        "RRRPwkPPPkwPYYY.",
        "RRRPPPPPPPPPYYY.",
        ".P.sPkPPPkPs.P..",
        ".PPPPPkkkPPPPP..",
        "...PPPPPPPPP....",
        "..PP.PP.PP.PP...",
        "GGP..P...P..PCCC",
        "GGG.OOO.sss.CCCC",
        "....OOO.sss.....",
        "QQQQQQQQQQQQQQQQ"),
    "sky_coaster": _icon(
        "........RRR...ww",
        ".......R...R.www",
        "......O.....R...",
        ".ww...O.....R...",
        "www..Y.e....O...",
        ".....Y.e....O...",
        "....G..e.GG.Y...",
        "....G..eG..GY...",
        "...C...e...eG...",
        "...C...C...e.G..",
        "..b...be...e.G..",
        "..b..b.e...e..C.",
        ".PRYYP.e...e..bb",
        "PPPPPP.e...e.bwb",
        "QQQQQQQQQQQbbbbb",
        "................"),
}

# ================================================================ the things
SHIP_T = thing(
    "pirate_ship", "Swinging Pirate Ship", "rides", 4500, (21, 9), _ship_blocks(),
    "Ahoy! A real pirate ship that swings to and fro, higher and higher, and splashes through the water on the way. "
    "Six rows of seats, and the captain waves from the flag. Tap a seat to sail along; sneak to get off.",
    icon=ICONS["pirate_ship"], brain="thrill", high=14, stars=5, ticket=7, fun=22, cap=10, time=(32, 45), says_key="ride",
    mobs=[{"id": IDS["frame"], "at": FRAME_AT, "yaw": 0}])
BUMPER_T = thing(
    "bumper_boats", "Bumper Boats", "rides", 5000, (17, 14), _bumper_blocks(),
    "Seven round rubber boats in a big pool. BUMP! Boing! Nobody gets hurt, everybody giggles. Tap a boat to hop in, then "
    "look where you want to go; sneak to get off.",
    icon=ICONS["bumper_boats"], brain="bumper", high=5, stars=6, ticket=7, fun=22, cap=6, time=(18, 28), says_key="ride")
TOWER_T = thing(
    "drop_tower", "Splash Drop Tower", "rides", 7000, (13, 15), _tower_blocks(),
    "Up, up, UP a tower as tall as a castle... you can see the whole park... 3, 2, 1... WHEEEE! Down you drop, and it "
    "slows down softly just over the splash pool. Tap a seat to ride; sneak to get off.",
    icon=ICONS["drop_tower"], brain="thrill", high=28, stars=8, ticket=8, fun=26, cap=10, time=(20, 35), says_key="ride")
VOLCANO_T = thing(
    "volcano_slide", "Volcano Slide", "rides", 10000, (26, 20), _volcano_blocks(),
    "A volcano you can climb INSIDE, and then slide down all the way round the outside into a pool! It rumbles and puffs "
    "orange sparkles, but do not worry: it is only pretend. Step onto the top of the slide to have a go.",
    icon=ICONS["volcano_slide"], brain="volcano", high=17, stars=11, ticket=9, fun=30, cap=5, time=(26, 40), says_key="ride",
    enter=(9, -1), mobs=[{"id": IDS["chute"], "at": VOLCANO_TRACK["origin"], "yaw": 0}])
OCTO_T = thing(
    "octopus_ride", "Spinning Octopus", "rides", 14000, (19, 21), _octo_blocks(),
    "Say hello to Otto the giant octopus! Sit in a tub at the end of one of his eight arms. Round and round he spins, "
    "and his arms go up and down like waves. Tap a tub to ride; sneak to get off.",
    icon=ICONS["octopus_ride"], brain="thrill", high=12, stars=14, ticket=10, fun=34, cap=12, time=(30, 45), says_key="ride")
SKY_T = thing(
    "sky_coaster", "Sky Coaster", "rides", 22000, (31, 21), _sky_blocks(),
    "The tallest and longest ride of all! A train of five boats climbs right up into the sky, zooms down the "
    "GIANT drop, over the hills, round and round and SPLASH through the long pool. Tap a boat to ride.",
    icon=ICONS["sky_coaster"], brain="coaster", high=30, stars=18, ticket=14, fun=42, cap=8, time=(35, 50), says_key="ride",
    enter=(8, -1), mobs=[{"id": IDS["sky_a"], "at": SKY_TRACK["origin"], "yaw": 0}, {"id": IDS["sky_b"], "at": SKY_TRACK["origin"], "yaw": 0}])
THINGS = [SHIP_T, BUMPER_T, TOWER_T, VOLCANO_T, OCTO_T, SKY_T]
THING = {t["key"]: t for t in THINGS}

# ================================================================ the rides, tick by tick
_CACHE = {}


def cached(name, make):
    if name not in _CACHE:
        _CACHE[name] = make()
    return _CACHE[name]


def sky_path():
    return cached("sky", lambda: CM.build_path(SKY_PIECES))


def volcano_path():
    return cached("volcano", lambda: CM.build_path([{"kind": "plan", "segs": VOLCANO_SEGS, "h": VOLCANO_KEYS}]))


def volcano_track():
    def make():
        pts, speeds, hit = SM.slide_track(VOLCANO_CHUTE, CO.SPIRAL_PHYS)
        return {"pts": pts, "speeds": speeds, "hit": hit}
    return cached("volcano_ride", make)


def sky_ride():
    """The same numbers as coasters.ride() gives, for the Sky Coaster."""
    def make():
        P, G = sky_path(), SKY_GO
        svals, speeds = CM.ride(P, SKY_PHYS)
        frames = CM.car_frames(P, svals, G["cars"], G["gap"], CM.HP)
        tags = [CM.frame_at(P, s)["tags"] for s in svals]
        lift = [k for k, t in enumerate(tags) if "lift" in t]
        top = lift[-1]
        drop = next(k for k in range(top, len(svals)) if speeds[k] > 6.0)
        splash = []
        for c in range(G["cars"]):
            splash.append([next(k for k, s in enumerate(svals) if k > top and CM.frame_at(P, s - c * G["gap"])["p"][1] < WATER_TOP), c])
        return {"s": svals, "speeds": speeds, "frames": frames, "lift": [lift[0], top], "drop": drop, "ring": None, "splash": splash}
    return cached("sky_ride", make)


def motion(key):
    """-> (rows, events [[tick, name]]) of one of the three "thrill" rides."""
    def make():
        ev = []
        if key == "pirate_ship":
            rows = M.ship_motion()
            for k in range(1, len(rows)):
                a, b = rows[k - 1][0], rows[k][0]
                if a * b <= 0 and abs(b - a) > 1.6:                 # through the bottom, fast
                    ev += [[k, "whoosh"], [k, "splash"]]
            big = [k for k in range(1, len(rows) - 1) if abs(rows[k][0]) > 44 and abs(rows[k][0]) >= abs(rows[k - 1][0]) and abs(rows[k][0]) > abs(rows[k + 1][0])]
            ev += [[k, "cheer"] for k in big]
        elif key == "drop_tower":
            rows, at = M.tower_motion()
            drop = at["drop"]
            ev = [[k, "clack"] for k in range(6, len(rows)) if rows[k][0] < M.TOWER["top"] - .1 and k < drop and k % 6 == 0]
            ev += [[drop - 40, "count0"], [drop - 26, "count1"], [drop - 12, "count2"], [drop, "count3"], [drop, "wheee"], [drop + 4, "cheer"]]
            ev += [[k, "splash"] for k in at["wet"]]
        else:
            rows = M.octo_motion()
            ev = [[k, "tune"] for k in range(40, len(rows) - 60, 8)]
            ev += [[k, "squirt"] for k in range(120, len(rows) - 100, 90)] + [[k, "cheer"] for k in (130, 250, 370)]
        return rows, sorted(ev)
    return cached("m_" + key, make)


def seat_track(key, i):
    """Where place i is on every tick."""
    return [M.seat_at(key, row, i) for row in motion(key)[0]]


# ---------------------------------------------------------------- what must hold whatever the numbers
def _solid(t):
    """The plan's solid blocks: {(x, y, z)}."""
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        bid = spec if isinstance(spec, str) else spec["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = bid
    return {c for c, b in cells.items() if b not in (AIR, WATER) and "ladder" not in b}


def _free(t, places, grow=0.3, tall=1.3, name=""):
    """No rider ever goes through a block."""
    solid = _solid(t)
    w, d = t["size"]
    for x, y, z in places:
        assert 0 <= x <= w and 0 <= z <= d and y + tall < t["high"] + 1, (t["key"], name, "leaves its box", x, y, z)
        for a in (-grow, grow):
            for b in (-grow, grow):
                for h in (0.05, tall):
                    c = (math.floor(x + a), math.floor(y + h), math.floor(z + b))
                    assert c not in solid or c[1] <= 0, (t["key"], name, "a rider hits a block", c, (x, y, z))


def check():
    for key, model, mid in (("pirate_ship", M.ship_model, None), ("drop_tower", M.ring_model, None), ("octopus_ride", M.octo_model, None)):
        t = THING[key]
        n = len(SEATS[key])
        for i in range(n):
            tr = seat_track(key, i)
            assert math.dist(tr[0][:3], tr[-1][:3]) < 1e-6, key
            assert max(math.dist(a[:3], b[:3]) for a, b in zip(tr, tr[1:])) < 0.8, (key, "too fast")
            _free(t, [p[:3] for p in tr], name=f"place {i}")
        assert t["cap"] < n, key                                           # (always room for a player)
    # the ship's own boxes never touch a block or the ground (its frame's legs are further to the front and back)
    assert max(abs(v) for b in cached("ship_bones", M.ship_model) for q in b["boxes"] for v in (q[2], q[5])) < 1.7
    solid = _solid(SHIP_T)
    corners = [(q, c) for b in cached("ship_bones", M.ship_model) for q in b["boxes"] for c in [(q[0], q[1], q[2]), (q[3], q[1], q[5]), (q[0], q[4], q[2]), (q[3], q[4], q[5])]]
    px, py, pz = M.SHIP["pivot"]
    for phi in range(-int(M.SHIP["amp"]) - 1, int(M.SHIP["amp"]) + 2, 3):
        a = math.radians(phi)
        for q, (x, y, z) in corners:
            d = M.SHIP["R"] - y
            if d < 1.6:
                continue                                                   # (the wheels round the axle)
            X, Y, Z = px + d * math.sin(a) + x * math.cos(a), py - d * math.cos(a) + x * math.sin(a), pz + z
            assert 0 < X < SHIP_T["size"][0], ("the ship leaves its box", phi, X)
            z_in = Z - 1e-6 if z > 0 else Z + 1e-6
            c = (math.floor(X), math.floor(Y), math.floor(z_in))
            assert c not in solid, ("the ship hits a block", phi, c)
    # the volcano: down all the way, over the hill, nothing in the rider's way
    tr = volcano_track()
    pts = tr["pts"]
    assert max(math.dist(a, b) for a, b in zip(pts, pts[1:])) < 0.45
    assert all(b[1] <= a[1] + 1e-6 for a, b in zip(pts, pts[1:])) and pts[-1][1] < WATER_TOP
    _free(VOLCANO_T, [(x, y + .1, z) for x, y, z in pts[2:]], tall=1.5, name="the slide")
    # the Sky Coaster: closed, no jumps, never through itself or a block
    P, R = sky_path(), sky_ride()
    assert math.dist(P[0]["p"], P[-1]["p"]) < 1e-3
    for c in range(SKY_GO["cars"]):
        at = [f[c][:3] for f in R["frames"]]
        assert max(math.dist(a, b) for a, b in zip(at, at[1:])) < 0.85, ("sky", max(math.dist(a, b) for a, b in zip(at, at[1:])))
        _free(SKY_T, [(x, y + .1, z) for x, y, z in at], tall=1.6, name="the Sky Coaster")
    assert not M.tight_places(P), M.tight_places(P)[:5]


SEATS = {"pirate_ship": _ship_seats(), "drop_tower": _tower_seats(), "octopus_ride": _octo_seats()}
GO = {
    "pirate_ship": {"mob": IDS["ship"], "platform": [10.5, 1, 1.0], "box": [0, 21, 0, 9],
                    "queue": [[x + .5, 1, z] for z in (0.5, 1.4) for x in (10, 8, 12, 6, 14)],
                    "splash": [[8.5, 0.9, 5.5], [10.5, 0.9, 5.5], [12.5, 0.9, 5.5]]},
    "drop_tower": {"mob": IDS["ring"], "platform": [6.5, 1, 1.5], "box": [0, 13, 0, 15],
                   "queue": [[x + .5, 1, z] for z in (1.5, 0.5) for x in (6, 4, 8, 2, 10)],
                   "splash": [[x, 0.9, z] for x, z in ((4, 6), (6.5, 5.6), (9, 6), (9.4, 8.5), (9, 11), (6.5, 11.4), (4, 11), (3.6, 8.5))]},
    "octopus_ride": {"mob": IDS["octopus"], "platform": [9.5, 1, 1.5], "box": [0, 19, 0, 21],
                     "queue": [[x + .5, 1, z] for z in (1.5, 0.5) for x in (9, 7, 11, 5, 13, 3)],
                     "splash": [[9.5, 10.4, 11.5]]},
}
# where a model's mob stands, measured from the model's middle point (in the open air, for its light)
ORIGIN = {"drop_tower": (0.0, 0.0, -2.9), "octopus_ride": (0.0, 1.5, -1.6)}


def mob_at(key, row):
    """Where the ride's own mob stands on a tick (the thing's own squares; it always looks to the back)."""
    if key == "pirate_ship":
        a = math.radians(row[0])
        px, py, pz = M.SHIP["pivot"]
        return px + M.SHIP["R"] * math.sin(a), py - M.SHIP["R"] * math.cos(a), pz
    ox, oy, oz = ORIGIN[key]
    if key == "drop_tower":
        cx, cz = M.TOWER["centre"]
        return cx + ox, M.TOWER["rest"] + row[0] + oy, cz + oz
    cx, cz = M.OCTO["centre"]
    return cx + ox, 1.0 + oy, cz + oz


# ================================================================ the mobs' files
def _float(lo, hi):
    return {"type": "float", "range": [float(lo), float(hi)], "default": 0.0, "client_sync": True}


# The game gets a new angle 20 times a second; v.x runs after it smoothly, about as far behind as the game's own
# smoothing of a moving mob, so that seats and riders stay together.
_EASE = "math.min(1, q.delta_time * 10)"
_ROUND = lambda v, p: f"{v} = math.mod({v} + (math.mod(q.property('{p}') - {v} + 540, 360) - 180) * {_EASE} + 360, 360);"
_PLAIN = lambda v, p: f"{v} = {v} + (q.property('{p}') - {v}) * {_EASE};"


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    plain = "controller.render.park.thrill_plain"
    controllers = {plain: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}
    anims, sizes = {}, {}
    pal = SM.Palette()
    ride_text = "action.park.thrill"

    def put(key, geo_n, box, seats=None, props=None, anim=None, pre=None, first=None, textures=None, controller=plain):
        short = IDS[key].split(":")[1]
        geo, n = geo_n
        sizes[short] = n
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        pack.json(pack.bp / f"entities/{short}.json", SL._mob(IDS[key], box, seats=seats, props=props, interact=ride_text if seats else None))
        kw = {}
        if anim:
            anims[f"animation.park.{short}.move"] = anim
            kw = {"anims": {"move": f"animation.park.{short}.move"}, "scripts": {"initialize": first, "pre_animation": pre, "animate": ["move"]}}
        pack.json(pack.rp / f"entity/{short}.entity.json", CO._client(IDS[key], textures or {"default": "textures/park/entity/thrill"},
                                                                      f"geometry.park.{short}", controller, **kw))

    R = M.SHIP["R"]
    put("ship", M.model("geometry.park.pirate_ship", cached("ship_bones", M.ship_model), pal, reach=(6.0, -5.5, R + 1.5)), (0.3, 0.3),
        props={"park:swing": _float(-90, 90)}, anim={"loop": True, "bones": {"swing": {"rotation": [0, 0, "-v.sw"]}}},
        first=["v.sw = 0;"], pre=[_PLAIN("v.sw", "park:swing")])
    put("frame", M.model("geometry.park.pirate_frame", cached("frame_bones", M.frame_model), pal,
                         origin=(FRAME_AT[0] - M.SHIP["pivot"][0], FRAME_AT[1] - 1, FRAME_AT[2] - M.SHIP["pivot"][2])), (0.1, 0.1))
    put("ring", M.model("geometry.park.drop_ring", cached("ring_bones", M.ring_model), pal, origin=ORIGIN["drop_tower"]), (0.3, 0.3))
    put("octopus", M.model("geometry.park.ride_octopus", cached("octo_bones", M.octo_model), pal, origin=ORIGIN["octopus_ride"], reach=(10.5, -4.0, 9.0)),
        (0.3, 0.3), props={"park:spin": _float(0, 360), "park:lift": _float(0, 1), "park:wave": _float(0, 360)},
        anim=M.octo_anim(), first=["v.sp = 0; v.bl = 0; v.ph = 0;"],
        pre=[_ROUND("v.sp", "park:spin"), _PLAIN("v.bl", "park:lift"), _ROUND("v.ph", "park:wave")])
    put("chute", M.track_model("geometry.park.volcano_chute", volcano_path(), VOLCANO_TRACK, pal), (0.1, 0.1))
    for i, k in enumerate(("sky_a", "sky_b")):
        put(k, M.track_model(f"geometry.park.sky_track_{'ab'[i]}", sky_path(), SKY_TRACK, pal, part=(i, 2)), (0.1, 0.1))
    # the seat: nothing to see (what you tap to sit down)
    put("seat", (SM.empty_model("geometry.park.thrill_seat"), 0), (0.75, 0.9), seats=[SEAT])
    pal.image().save(folder / "thrill.png")
    # the boats: one model, a picture for each colour
    bp = SM.Palette()
    n = len(M.BOAT_COLOURS)
    geo = M.model("geometry.park.bumper_boat", cached("boat_bones", M.boat_model), bp, colour_keys=M.boat_keys)
    for i, (a, b) in enumerate(M.BOAT_COLOURS):
        cols = M.boat_colours(a, b)
        bp.image(lambda k: cols[k]).save(folder / f"bumper_boat_{i}.png")
    ctrl = "controller.render.park.bumper_boat"
    controllers[ctrl] = {"arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}}, "geometry": "Geometry.default",
                         "materials": [{"*": "Material.default"}], "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"]}
    put("boat", geo, (1.5, 0.8), seats=[[0.0, round(M.BOAT_BENCH - TH["SEAT_DOWN"], 3), -0.2]],
        props={"park:colour": {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True}},
        textures={f"c{i}": f"textures/park/entity/bumper_boat_{i}" for i in range(n)}, controller=ctrl)
    pack.json(pack.rp / "render_controllers/thrill.render_controllers.json", {"format_version": "1.8.0", "render_controllers": controllers})
    pack.json(pack.rp / "animations/thrill.animation.json", {"format_version": "1.8.0", "animations": anims})
    for k, name in (("seat", "Seat"), ("ship", "Pirate Ship"), ("frame", "Pirate Ship"), ("ring", "Splash Drop Tower"), ("octopus", "Otto the Octopus"),
                    ("boat", "Bumper Boat"), ("chute", "Volcano Slide"), ("sky_a", "Sky Coaster"), ("sky_b", "Sky Coaster")):
        pack.lang(f"entity.{IDS[k]}.name", name)
    pack.lang(ride_text, "Ride")
    return sizes


def build_particles(pack):
    """The volcano's puff: orange and yellow sparkles that fly up out of the crater for two seconds and fall."""
    img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    for x in range(8):
        for y in range(8):
            d = math.hypot(x - 3.5, y - 3.5)
            if d < 3.6:
                img.putpixel((x, y), (255, 255, 255, 255 if d < 2.2 else 150))
    path = pack.rp / "textures/park/particle/spark.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    pack.json(pack.rp / "particles/volcano_puff.json", {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": PUFF, "basic_render_parameters": {"material": "particles_blend", "texture": "textures/park/particle/spark"}},
        "components": {
            "minecraft:emitter_rate_steady": {"spawn_rate": 45, "max_particles": 160},
            "minecraft:emitter_lifetime_once": {"active_time": 2.0},
            "minecraft:emitter_shape_disc": {"radius": 1.6, "direction": ["math.random(-0.45, 0.45)", 1.0, "math.random(-0.45, 0.45)"]},
            "minecraft:particle_initial_speed": "math.random(4.5, 8.0)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -6.0, 0], "linear_drag_coefficient": 0.4},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.4, 2.4)"},
            "minecraft:particle_appearance_billboard": {
                "size": ["0.14 * (1.2 - v.particle_age / v.particle_lifetime)", "0.14 * (1.2 - v.particle_age / v.particle_lifetime)"],
                "facing_camera_mode": "lookat_xyz", "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_tinting": {"color": [1.0, "0.45 + 0.45 * v.particle_random_1", "0.1 + 0.15 * v.particle_random_2",
                                                                "1 - 0.6 * v.particle_age / v.particle_lifetime"]}}}})


def build(pack):
    check()
    sizes = build_mobs(pack)
    build_particles(pack)
    print("thrill: model boxes", sizes)


# ---------------------------------------------------------------- the table for the script
def table_js():
    check()
    rides = {}
    for key, G in GO.items():
        rows, events = motion(key)
        rides[key] = {**G, "ticks": len(rows), "rows": rows, "events": events, "legs": SEATS[key], "at": [round(v, 3) for v in mob_at(key, rows[0])]}
    o = M.OCTO
    rides["pirate_ship"].update(pivot=M.SHIP["pivot"], R=M.SHIP["R"], seats=M.ship_seats())
    rides["drop_tower"].update(centre=M.TOWER["centre"], rest=M.TOWER["rest"], seats=M.ring_seats())
    rides["octopus_ride"].update(centre=o["centre"], seats=M.octo_seats(),
                                 arm={k: o[k] for k in ("r0", "h0", "L", "e0", "em", "ea", "side", "up", "arms")})
    tr = volcano_track()
    slide = {**VOLCANO_GO, "track": tr["pts"], "hit": tr["hit"], "land": tr["pts"][-1], "ticks": len(tr["pts"])}
    R, G = sky_ride(), SKY_GO
    _, places = CM.car_seats(G["rows"])
    sky = {"car": CO.IDS[G["car"]], "cars": G["cars"], "per_car": len(places), "places": places, "colours": 3,
           "queue": G["queue"], "exit": G["exit"], "platform": G["platform"], "box": G["box"], "lift": R["lift"], "drop": R["drop"],
           "ring": None, "splash": R["splash"], "ticks": len(R["frames"]), "frames": R["frames"]}
    small = lambda v: json.dumps(v, separators=(",", ":"))
    return ("// MADE BY tools/make_park.py from tools/park/things/thrill.py - change it there, not here.\n"
            f"export const TH = {json.dumps(TH)};\n"
            f"export const IDS = {json.dumps(IDS)};\n"
            f"export const PUFF = {json.dumps(PUFF)};\n"
            f"export const SOUNDS = {json.dumps(SOUNDS)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const RIDES = {small(rides)};\n"
            f"export const BUMPER = {json.dumps(BUMPER)};\n"
            f"export const VOLCANO = {small(slide)};\n"
            f"export const VOLCANO_TOP = {json.dumps([V_C[0], 13.2, V_C[1]])};\n"
            f"export const SKY = {small(sky)};\n")
