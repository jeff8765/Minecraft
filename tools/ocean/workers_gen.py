"""Hired workers for the Fishing Shack: everything the generator makes for them.

    the worker mob (ocean:worker): behavior file (can't be hurt, stays put while fishing, follows you when asked)
    its 3D model, a skin for each LOOK, animations (walk, idle, fishing, reeling one in, sitting in the boat),
        an animation controller and a render controller (which hat / beard / ponytail each look shows)
    the tools a worker can use (TOOLS: fishing rod, harpoon, crab trap): each has its own pieces on the model and
        its own poses; the script sets ocean:tool
    the Crew Boat (ocean:crew_boat): a rowing boat only workers sit in; the script rows it out to sea and back
    scripts/workers_table.js: the names and looks the script picks from when you hire someone, the tools, the boat

Everything is drawn here from little boxes: no game model is borrowed (a borrowed-model mob once turned invisible
in a real world). The script side is OceanAddon/behavior_pack/scripts/workers.js; notes: OceanAddon/design/workers.md.

Model space: 16 pixels = 1 block, y is up, the worker faces -z, its RIGHT side is at -x (the rod is in the right hand).
Bone turns, measured against the game for the Ant Colony add-on (tools/ants/model.py):
    world = Rz(-rz) * Ry(ry) * Rx(-rx)       so rotation x -90 swings an arm (or the rod) from hanging down to forward.
"""
import json
import math

from PIL import Image, ImageDraw

from . import boat_gen, boat_models
from .common import hexc, shade, mix

WORKER = "ocean:worker"
ENTITY_FORMAT = "1.21.40"
SKIN_W = 128

# ---------------------------------------------------------------- numbers to tweak
WALK_SPEED = 0.3          # minecraft:movement while following you (0.3 = about 3.6 blocks a second)
FOLLOW = {"start_distance": 4, "stop_distance": 2, "speed_multiplier": 1.2}

# ---------------------------------------------------------------- looks and names
# Each look is one skin plus which extra pieces show (hat, beard, ponytail, the long coat's skirt).
#   outfit: raincoat | stripes | captain | overalls | sweater      hat: souwester | sailor | captain | beanie | straw
LOOKS = [
    dict(key="yellow_raincoat", label="a yellow raincoat and sou'wester", outfit="raincoat", coat="f2c21b", hat="souwester",
         hat_colour="f2c21b", skin="f1c6a0", hair="7a4a24", trousers="4b5563", boots="f2c21b"),
    dict(key="sailor", label="a stripy sailor shirt", outfit="stripes", stripe="25407a", hat="sailor",
         skin="c98c5d", hair="2a1d14", trousers="25407a", boots="2b2b2b", scarf="d23b3b"),
    dict(key="old_captain", label="a captain's hat and a big white beard", outfit="captain", coat="1f2d4f", hat="captain",
         skin="eec3a2", hair="e8e8e4", beard="eeeeea", trousers="1f2d4f", boots="1a1a1a"),
    dict(key="overalls", label="orange fishing overalls", outfit="overalls", coat="ef7d1f", shirt="3f6fa8", hat="beanie",
         hat_colour="c62828", skin="7b4a2c", hair="1d1410", trousers="ef7d1f", boots="1d1d1d"),
    dict(key="sweater", label="a cosy knitted sweater and a ginger beard", outfit="sweater", coat="e8dcc0", hat="beanie",
         hat_colour="27406b", skin="f0c4a4", hair="b8542a", beard="b8542a", trousers="4a3b2a", boots="5a3a1e"),
    dict(key="green_raincoat", label="a green raincoat", outfit="raincoat", coat="3a9a4a", hat="souwester",
         hat_colour="3a9a4a", skin="a8693f", hair="1a120c", ponytail=True, trousers="3c3c46", boots="2e6e36"),
    dict(key="straw_hat", label="a straw hat and a red stripy shirt", outfit="stripes", stripe="d23b3b", hat="straw",
         skin="f2cfae", hair="e8c25a", ponytail=True, trousers="3b6aa0", boots="8a5a30"),
    dict(key="captain", label="a smart captain's jacket", outfit="captain", coat="1f2d4f", hat="captain",
         skin="5e3a24", hair="2b2420", ponytail=True, trousers="f2f2ee", boots="1a1a1a"),
]
# name -> look (two names for each look; hiring picks a name nobody at the shack has yet)
NAMES = [
    ("Salty Sam", 0), ("Sunny Sal", 0),
    ("Finn", 1), ("Splash", 1),
    ("Cap'n Cod", 2), ("Old Tom", 2),
    ("Rusty", 3), ("Big Bo", 3),
    ("Barnacle Bill", 4), ("Gus", 4),
    ("Marina", 5), ("Coral", 5),
    ("Skipper Sue", 6), ("Shelly", 6),
    ("Captain Pearl", 7), ("Captain Ruby", 7),
]
# what a worker might say when you tap them
SAYS = [
    "Ahoy there!", "The fish are biting today!", "I think I saw a whale out there!", "Smell that sea air!",
    "Shh... don't scare the fish!", "Best job in the world, this.", "One more cast, then a sandwich.",
    "I caught one THIS big yesterday!", "Watch out for the seagulls, they steal bait!", "What a lovely day for fishing!",
]
MODES = {"walk": 0, "fish": 1, "reel": 2, "follow": 3, "stroll": 4,   # ocean:mode (the script sets it)
         "serve": 5}                                               # (at the Aquarium Café's counter: cafe.js)

# ---------------------------------------------------------------- tools: what a worker fishes with
# ocean:tool on the worker (the script sets it). how: the "how" in catches.py their catch is rolled from.
# pace: how many times LONGER than a rod worker they wait between two catches (harpoon and trap catches are worth
#       more than what the rod brings up from the dock).   needs: the Shack Desk upgrade the shack must have.
TOOLS = [
    dict(key="rod", id=0, name="Fishing Rod", how="rod", pace=1.0, needs=None, icon="textures/items/fishing_rod_uncast",
         does="fishing", says="Fish with a rod, like always."),
    dict(key="harpoon", id=1, name="Harpoon", how="harpoon", pace=1.5, needs="harpoon", icon="textures/ocean/items/harpoon",
         does="harpooning", says="Spear the creatures that swim in the sea: tuna, sharks, octopuses..."),
    dict(key="trap", id=2, name="Crab Trap", how="trap", pace=1.5, needs="traps", icon="textures/ocean/items/crab_trap",
         does="crab trapping", says="Lower a crab trap on a rope: crabs, lobsters, clams..."),
]
TOOL_ID = {t["key"]: t["id"] for t in TOOLS}

# ---------------------------------------------------------------- the Crew Boat (the "Crew Boat" Shack Desk upgrade)
# Only workers sit in it. The script (workers.js) rows it from its mooring by the dock's end out to sea and back.
#   moor: where it waits, in the shack plan's own squares (x across, z out to sea; tools/ocean/shack.py)
#   out: how far out to sea it rows at most (blocks; it stops sooner where the water gets deep, or at land)
#   speed: blocks a second when rowing      board: a worker this close to it (blocks) can step in
CREW_BOAT = dict(id="ocean:crew_boat", key="crew_boat", name="Crew Boat", upgrade="crew_boat",
                 moor=[4, 36], out=18, speed=2.0, board=7.0, width=1.5, height=0.6,
                 back=2.3, front=2.7, half=0.85,
                 seats=[[-0.38, 0.0, 1.2], [0.38, 0.0, 1.2], [-0.38, 0.0, 0.0], [0.38, 0.0, 0.0],
                        [-0.38, 0.0, -1.2], [0.38, 0.0, -1.2]])


# ================================================================ the model
def _bone(bones, name, parent, pivot, rotation=(0, 0, 0), cubes=()):
    bones.append({"name": name, "parent": parent, "pivot": [float(v) for v in pivot],
                  "rotation": [float(v) for v in rotation], "cubes": [dict(c) for c in cubes]})


def _cube(origin, size, part):
    return {"origin": [float(v) for v in origin], "size": [float(v) for v in size], "part": part}


ARM_PIVOT_R = (-5.0, 22.0, 0.0)
HAND_R = (-5.5, 13.0, 0.0)       # the middle of the right hand (the rod's pivot)
ROD_LONG = 28.0
ROD_TIP = (-5.5, 13.0, -ROD_LONG + 2.0)
# the fishing pose (degrees): the right arm reaches forward, the rod points out over the water
FISH_ARM_R = (-50.0, 0.0, 0.0)
FISH_ROD = (25.0, 0.0, 0.0)
FISH_ARM_L = (-38.0, -18.0, 0.0)
BOBBER_Y = -17.0                 # where the bobber floats (pixels from the feet): the sea is about 1 block under the dock
# the harpoon: its point (model space, in the hand at rest), and the "ready to throw" pose
HARPOON_TIP = (-5.5, 13.0, -21.0)
SPEAR_ARM_R = (-150.0, 0.0, 0.0)  # the arm up and back...
SPEAR_SHAFT = (172.0, 0.0, 0.0)   # ...the harpoon level over the shoulder, its point a little down at the water
SPEAR_ARM_L = (-55.0, -12.0, 0.0)
# the crab trap's rope: it hangs just past the edge of the dock, from the hands down to the water
ROPE_Z = -10.0
ROPE_TOP = 18.0
POT_Y = 9.0                      # the bottom of the trap when it has been pulled all the way up
TRAP_ARMS = (-68.0, 0.0, 0.0)    # both arms out over the edge, holding the rope
SIT_DROP = -6.0                  # how far the whole worker sinks when sitting (so it sits on the boat's bench)


def worker_bones():
    """A friendly fisher: big head, chunky body, slim arms, a fishing rod in the right hand.
    Hats, beards, the ponytail and the coat's skirt are separate bones (the render controller shows the right ones)."""
    b = []
    _bone(b, "worker", None, (0, 0, 0))
    _bone(b, "body", "worker", (0, 12, 0), cubes=[_cube((-4, 12, -2), (8, 12, 4), "torso")])
    _bone(b, "coat_skirt", "body", (0, 12, 0), cubes=[_cube((-4.4, 7, -2.4), (8.8, 5, 4.8), "skirt")])
    _bone(b, "head", "body", (0, 24, 0), cubes=[_cube((-4, 24, -4), (8, 8, 8), "head"),
                                                _cube((-1, 26, -5), (2, 2, 1), "nose")])
    _bone(b, "beard", "head", (0, 26, -4), cubes=[_cube((-4, 23, -5), (8, 3.5, 1.2), "beard"),
                                                  _cube((-3, 21, -5), (6, 2, 1.2), "beard"),
                                                  _cube((-3, 26, -5.2), (6, 1, 1), "moustache")])
    _bone(b, "ponytail", "head", (0, 29, 4), (25, 0, 0), cubes=[_cube((-1.5, 23, 3.5), (3, 6, 2), "hair"),
                                                               _cube((-2, 28, 3.5), (4, 2, 1.5), "hair_band")])
    # hats
    _bone(b, "hat_souwester", "head", (0, 31, 0), cubes=[_cube((-5.5, 31, -5.5), (11, 1, 11), "hat_brim"),
                                                         _cube((-4.5, 32, -4.5), (9, 3, 9), "hat")])
    _bone(b, "souwester_flap", "hat_souwester", (0, 31.5, 5.5), (-20, 0, 0), cubes=[_cube((-5.5, 28, 4.5), (11, 3.5, 1), "hat_brim")])
    _bone(b, "hat_captain", "head", (0, 31, 0), cubes=[_cube((-4.5, 30.5, -4.5), (9, 2, 9), "cap_band"),
                                                      _cube((-5, 32.5, -5.5), (10, 2, 10.5), "cap_top")])
    _bone(b, "cap_visor", "hat_captain", (0, 31, -4.5), (20, 0, 0), cubes=[_cube((-4, 30.5, -7.5), (8, 0.75, 3), "visor")])
    _bone(b, "hat_beanie", "head", (0, 31, 0), cubes=[_cube((-4.4, 30, -4.4), (8.8, 3.5, 8.8), "beanie"),
                                                     _cube((-4.6, 29.5, -4.6), (9.2, 1.5, 9.2), "beanie_cuff"),
                                                     _cube((-3, 33.5, -3), (6, 1, 6), "beanie")])
    _bone(b, "hat_sailor", "head", (0, 31, 0), cubes=[_cube((-4.3, 31, -4.3), (8.6, 2.5, 8.6), "sailor_hat"),
                                                     _cube((-5, 30.5, -5), (10, 1.5, 10), "sailor_brim")])
    _bone(b, "hat_straw", "head", (0, 31, 0), cubes=[_cube((-7, 31, -7), (14, 0.75, 14), "straw"),
                                                    _cube((-4.3, 31.5, -4.3), (8.6, 3, 8.6), "straw"),
                                                    _cube((-4.4, 31.7, -4.4), (8.8, 1, 8.8), "ribbon")])
    # an apron (only while serving at the Aquarium Café's counter)
    _bone(b, "apron", "body", (0, 12, 0), cubes=[_cube((-3.5, 7.5, -2.7), (7, 13.5, 0.6), "apron")])
    # arms (3 pixels thin) and legs
    _bone(b, "arm_r", "body", ARM_PIVOT_R, cubes=[_cube((-7, 12, -1.5), (3, 12, 3), "arm")])
    _bone(b, "arm_l", "body", (5, 22, 0), cubes=[_cube((4, 12, -1.5), (3, 12, 3), "arm")])
    _bone(b, "leg_r", "worker", (-2, 12, 0), cubes=[_cube((-4, 0, -2), (4, 12, 4), "leg")])
    _bone(b, "leg_l", "worker", (2, 12, 0), cubes=[_cube((0, 0, -2), (4, 12, 4), "leg")])
    # the fishing rod: points forward out of the right hand (held up by the animations)
    hx, hy, hz = HAND_R
    _bone(b, "rod", "arm_r", HAND_R, cubes=[
        _cube((hx - 0.5, hy - 0.5, hz - 13), (1, 1, 16), "rod"),
        _cube((hx - 0.3, hy - 0.3, ROD_TIP[2]), (0.6, 0.6, 13.5), "rod_tip"),
        _cube((hx - 0.6, hy - 0.6, hz - 1), (1.2, 1.2, 4), "rod_handle"),
        _cube((hx - 1, hy - 2.2, hz - 4), (2, 1.6, 2), "reel")])
    # a fish on the line (only while reeling one in): hangs from the rod's tip
    tx, ty, tz = ROD_TIP
    _bone(b, "fish", "rod", ROD_TIP, cubes=[
        _cube((tx - 0.2, ty - 5, tz - 0.2), (0.4, 5, 0.4), "line"),
        _cube((tx - 0.6, ty - 10, tz - 1.2), (1.2, 5, 2.4), "fish"),
        _cube((tx - 0.5, ty - 12, tz - 1.6), (1, 2, 3.2), "fish_tail")])
    # the fishing line and its bobber hang straight down from where the rod's tip is in the fishing pose
    # (they belong to the whole worker, not the rod, so they stay straight)
    lx, ly, lz = fishing_tip(b)
    long = ly - BOBBER_Y
    _bone(b, "line", "worker", (lx, ly, lz), cubes=[_cube((lx - 0.2, BOBBER_Y, lz - 0.2), (0.4, long, 0.4), "line")])
    _bone(b, "bobber", "line", (lx, BOBBER_Y, lz), cubes=[_cube((lx - 0.8, BOBBER_Y - 0.8, lz - 0.8), (1.6, 1.6, 1.6), "bobber")])
    # ---- the harpoon (tool 1): a spear in the right hand instead of the rod; a fish on its point after a hit
    _bone(b, "harpoon", "arm_r", HAND_R, cubes=[
        _cube((hx - 0.5, hy - 0.5, hz - 17), (1, 1, 27), "harpoon_shaft"),
        _cube((hx - 0.3, hy - 0.3, HARPOON_TIP[2]), (0.6, 0.6, 4), "harpoon_tip"),
        _cube((hx - 1.5, hy - 0.3, hz - 18.5), (3, 0.6, 1.5), "harpoon_tip"),         # the barbs
        _cube((hx - 0.7, hy - 0.7, hz + 7), (1.4, 1.4, 2), "harpoon_grip")])
    px_, py_, pz_ = HARPOON_TIP
    _bone(b, "speared", "harpoon", HARPOON_TIP, cubes=[
        _cube((px_ - 0.6, py_ - 2.5, pz_ + 0.5), (1.2, 5, 2.4), "fish"),
        _cube((px_ - 0.5, py_ - 4.5, pz_ + 0.1), (1, 2, 3.2), "fish_tail")])
    # ---- the crab trap (tool 2): a rope from the hands down to a float on the water; the trap comes up on it
    _bone(b, "rope", "worker", (0, ROPE_TOP, ROPE_Z), cubes=[
        _cube((-0.3, BOBBER_Y, ROPE_Z - 0.3), (0.6, ROPE_TOP - BOBBER_Y, 0.6), "rope")])
    _bone(b, "buoy", "rope", (0, BOBBER_Y, ROPE_Z - 3), cubes=[
        _cube((-1.2, BOBBER_Y - 1, ROPE_Z - 4.2), (2.4, 2.4, 2.4), "buoy")])
    _bone(b, "pot", "worker", (0, POT_Y + 6, ROPE_Z), cubes=[
        _cube((-3.5, POT_Y, ROPE_Z - 3.5), (7, 6, 7), "cage"),
        _cube((-2, POT_Y + 1, ROPE_Z - 2), (4, 2, 4), "crab"),
        _cube((-0.3, POT_Y + 6, ROPE_Z - 0.3), (0.6, ROPE_TOP - POT_Y - 6, 0.6), "rope")])
    # (walking about with the trap: a small one carried in the right hand)
    _bone(b, "pot_carry", "arm_r", HAND_R, cubes=[_cube((hx - 2.5, hy - 6.5, hz - 2.5), (5, 5, 5), "cage"),
                                                  _cube((hx - 0.3, hy - 1.5, hz - 0.3), (0.6, 1.5, 0.6), "rope")])
    return b


# ---- working out where a point ends up when bones are turned (the same sums as tools/ants/model.py)
def _rot(rx, ry, rz):
    ax, ay, az = math.radians(-rx), math.radians(ry), math.radians(-rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    X = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Y = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Z = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    mul = lambda A, B: [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(Z, mul(Y, X))


def place(bones, bone_name, point, pose=None):
    """Where `point` (model space, belonging to bone_name) ends up with every bone turned (rest turn + pose)."""
    by = {b["name"]: b for b in bones}
    b, p = by[bone_name], list(point)
    while b:
        r = [a + e for a, e in zip(b["rotation"], (pose or {}).get(b["name"], (0, 0, 0)))]
        R, piv = _rot(*r), b["pivot"]
        q = [p[i] - piv[i] for i in range(3)]
        p = [sum(R[i][k] * q[k] for k in range(3)) + piv[i] for i in range(3)]
        b = by.get(b["parent"])
    return p


FISH_POSE = {"arm_r": FISH_ARM_R, "rod": FISH_ROD, "arm_l": FISH_ARM_L}


def fishing_tip(bones):
    return [round(v, 2) for v in place(bones, "rod", ROD_TIP, FISH_POSE)]


# ================================================================ the skins
def layout(bones, width=SKIN_W):
    """Give every cube a "uv" corner (box UV); returns the texture height."""
    cubes = [c for b in bones for c in b["cubes"]]
    order = sorted(cubes, key=lambda c: -(math.ceil(c["size"][1]) + math.ceil(c["size"][2])))
    x = y = row = 0
    for c in order:
        w, h, d = (int(math.ceil(v)) for v in c["size"])
        bw, bh = 2 * (w + d), d + h
        if x + bw > width:
            x, y, row = 0, y + row, 0
        c["uv"] = [x, y]
        x += bw
        row = max(row, bh)
    height = 32
    while height < y + row:
        height *= 2
    return height


def face_frames(c):
    """The six faces of a cube in the game's box-UV layout (checked against the player skin for the Ant Colony
    add-on): (face, texture x, y, pixels across, down, corner, step across, step down) in "cube units"."""
    u, v = c["uv"]
    w, h, d = (int(math.ceil(n)) for n in c["size"])
    return [
        ("right", u, v + d, d, h, (0, 1, 1), (0, 0, -1 / d), (0, -1 / h, 0)),          # the -x side
        ("front", u + d, v + d, w, h, (0, 1, 0), (1 / w, 0, 0), (0, -1 / h, 0)),
        ("left", u + d + w, v + d, d, h, (1, 1, 0), (0, 0, 1 / d), (0, -1 / h, 0)),     # the +x side
        ("back", u + 2 * d + w, v + d, w, h, (1, 1, 1), (-1 / w, 0, 0), (0, -1 / h, 0)),
        ("top", u + d, v, w, d, (0, 1, 1), (1 / w, 0, 0), (0, 0, -1 / d)),
        ("bottom", u + d + w, v, w, d, (0, 0, 1), (1 / w, 0, 0), (0, 0, -1 / d)),
    ]


def speck(a, b, c, salt=0):
    """A fixed "random" number 0..1 for a spot on the model (the same every build)."""
    n = (int(round(a * 2)) * 73856093) ^ (int(round(b * 2)) * 19349663) ^ (int(round(c * 2)) * 83492791) ^ (salt * 40503)
    n &= 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 0xffff


def paint(bones, height, colour):
    img = Image.new("RGBA", (SKIN_W, height), (0, 0, 0, 0))
    px = img.load()
    for b in bones:
        for c in b["cubes"]:
            o, size = c["origin"], c["size"]
            for face, fx, fy, nu, nv, corner, du, dv in face_frames(c):
                for i in range(nu):
                    for j in range(nv):
                        p = [o[k] + (corner[k] + (i + 0.5) * du[k] + (j + 0.5) * dv[k]) * size[k] for k in range(3)]
                        px[fx + i, fy + j] = colour(c["part"], face, p[0], p[1], p[2])
    return img


LIGHT = {"top": 12, "bottom": -18, "front": 0, "back": -8, "right": -4, "left": -4}
GOLD, WHITE, DARK = hexc("f2c230"), hexc("f4f4ef"), hexc("1d1a18")


def look_colour(look):
    """-> colour(part, face, x, y, z) for one look."""
    L = {k: (hexc(v) if isinstance(v, str) and len(v) == 6 and k not in ("key", "label", "outfit", "hat") else v)
         for k, v in look.items()}
    skin, hair = L["skin"], L["hair"]
    outfit = look["outfit"]
    L.setdefault("hat_colour", L.get("coat", hexc("27406b")))     # (every look's skin has every hat painted on it)
    L.setdefault("coat", L["trousers"])

    def grain(x, y, z, salt, amount=10):
        return (speck(x, y, z, salt) - 0.5) * amount

    def lit(k, face, x, y, z, salt=1, amount=8):
        return shade(k, LIGHT[face] + grain(x, y, z, salt, amount))

    def coat_at(face, x, y, z, sleeve=False):
        """The top half of the clothes at a spot."""
        if outfit == "raincoat":
            k = L["coat"]
            if face == "front" and abs(x) < 0.6 and not sleeve:
                return lit(shade(k, -40), face, x, y, z)                   # the fastening down the front
            if face == "front" and not sleeve and abs(abs(x) - 2) < 0.6 and int(y) in (19, 15):
                return lit(hexc("3a3a3a"), face, x, y, z, amount=2)        # toggles
            if not sleeve and y > 22.5:
                return lit(shade(k, -18), face, x, y, z)                   # the collar
            if sleeve and y < 15:
                return lit(shade(k, -22), face, x, y, z)                   # the cuffs
            return lit(k, face, x, y, z)
        if outfit == "stripes":
            k = WHITE if int(math.floor(y)) % 2 else L["stripe"]
            if not sleeve and y > 22.5 and face == "back":
                return lit(hexc("25407a"), face, x, y, z)                  # the sailor collar
            if not sleeve and "scarf" in L and face == "front" and y > 19 and abs(x) < (y - 19) * 0.9:
                return lit(L["scarf"], face, x, y, z)                      # a red neckerchief
            return lit(k, face, x, y, z, amount=5)
        if outfit == "captain":
            k = L["coat"]
            if sleeve:
                if 14 < y < 15.2:
                    return lit(GOLD, face, x, y, z, amount=4)              # gold stripes on the cuffs
                return lit(k, face, x, y, z)
            if face == "front":
                if y > 20 and abs(x) < (y - 20) * 0.8:
                    if abs(x) < 0.6 and y < 23.5:
                        return lit(hexc("15151a"), face, x, y, z, amount=2)    # a black tie
                    return lit(WHITE, face, x, y, z, amount=3)             # the white shirt
                if abs(abs(x) - 2.0) < 0.6 and int(y) in (13, 16, 19):
                    return lit(GOLD, face, x, y, z, amount=4)              # two rows of gold buttons
            return lit(k, face, x, y, z)
        if outfit == "overalls":
            shirt = L["shirt"]
            plaid = int(math.floor(x + 10)) % 3 == 0 or int(math.floor(y)) % 3 == 0
            k = shade(shirt, -22) if plaid else shirt                     # a checked shirt
            if sleeve:
                return lit(k, face, x, y, z, amount=4)
            bib = L["coat"]
            if y < 15:
                return lit(bib, face, x, y, z)                            # the overalls up to the waist
            if face == "front" and abs(x) < 2.6:
                if abs(x) < 1.2 and 18 < y < 20:
                    return lit(shade(bib, -35), face, x, y, z)            # a pocket on the bib
                return lit(bib, face, x, y, z)
            if face in ("front", "back") and abs(abs(x) - 2.0) < 0.7:
                return lit(bib, face, x, y, z)                            # the straps
            return lit(k, face, x, y, z, amount=4)
        if outfit == "sweater":
            k = L["coat"]
            if not sleeve and y > 22.5:
                return lit(shade(k, -12), face, x, y, z)                  # a roll neck
            rib = int(math.floor(x * 1 + z)) % 2 == 0 if face in ("front", "back") else int(math.floor(z + 10)) % 2 == 0
            if (sleeve and y < 14) or (not sleeve and y < 13.5):
                return lit(shade(k, -14 if rib else -6), face, x, y, z)   # ribbed cuffs and hem
            cable = face in ("front", "back") and abs(abs(x) - 1.5) < 0.6 and int(y) % 2 == 0
            return lit(shade(k, -16 if cable else 0), face, x, y, z)
        return lit(hexc("ff00ff"), face, x, y, z)

    def colour(part, face, x, y, z):
        ax = abs(x)
        if part == "head":
            if face == "front":
                if 27 < y < 29 and 1 < ax < 3:
                    if 28 < y < 29 and 1 < ax < 2:
                        return hexc("ffffff")                              # a sparkle in each eye
                    return hexc("1e1a2a")                                  # big round eyes
                if 29 < y < 30 and 1 < ax < 3 and "beard" in L:
                    return shade(L["beard"], -10)                          # bushy eyebrows
                if 25 < y < 26 and ax < 2 or 26 < y < 27 and 2 < ax < 3:
                    if "beard" not in L:
                        return hexc("9a3b32")                              # a smile
                if 26 < y < 27 and 3 < ax:
                    return mix(skin, hexc("f08c8c"), 0.45)                 # rosy cheeks
                if y > 30.5 and look["hat"] in ("beanie", "souwester", "straw"):
                    return lit(hair, face, x, y, z, 2, 8)                  # a fringe under the hat
                if y > 31:
                    return lit(hair, face, x, y, z, 2, 8)
                return lit(skin, face, x, y, z, 3, 5)
            if face == "top":
                return lit(hair, face, x, y, z, 2, 10)
            if face == "back" and y > 25:
                return lit(hair, face, x, y, z, 2, 10)
            if face in ("right", "left"):
                if y > 29 or (y > 25 and z > 1):
                    return lit(hair, face, x, y, z, 2, 10)
                if 27 < y < 29 and -1 < z < 1:
                    return lit(shade(skin, -12), face, x, y, z, 3, 3)      # ears
            return lit(skin, face, x, y, z, 3, 5)
        if part == "nose":
            return lit(shade(skin, -6), face, x, y, z, 3, 3)
        if part == "beard":
            return lit(L.get("beard", hair), face, x, y, z, 4, 16)
        if part == "moustache":
            return lit(shade(L.get("beard", hair), -8), face, x, y, z, 4, 10)
        if part == "hair":
            return lit(hair, face, x, y, z, 2, 12)
        if part == "hair_band":
            return lit(hexc("d23b3b"), face, x, y, z, 2, 6)
        if part == "torso":
            return coat_at(face, x, y, z)
        if part == "skirt":                                                # (only shown with a long coat)
            k = L.get("coat", L["trousers"])
            if face == "front" and abs(x) < 0.6:
                return lit(shade(k, -40 if outfit == "raincoat" else -10), face, x, y, z)
            if y < 8:
                return lit(shade(k, -12), face, x, y, z)                   # the hem
            return lit(k, face, x, y, z)
        if part == "arm":
            if y < 14 or (face == "bottom"):
                return lit(skin, face, x, y, z, 3, 5)                      # hands
            return coat_at(face, x, y, z, sleeve=True)
        if part == "leg":
            if y < 4 or face == "bottom":
                k = L["boots"]
                if 3 < y < 4:
                    k = shade(k, -25)                                      # the boot's top edge
                return lit(k, face, x, y, z, 5, 6)
            k = L["trousers"]
            if outfit == "overalls" and face == "front" and abs(abs(x) - 2) < 0.6 and 8 < y < 10:
                k = shade(k, -30)                                          # knee patches
            return lit(k, face, x, y, z, 6, 8)
        # hats
        if part in ("hat", "hat_brim"):
            k = L["hat_colour"]
            return lit(shade(k, -10 if part == "hat_brim" else 0), face, x, y, z, 7, 8)
        if part == "cap_band":
            if face == "front" and ax < 1.2:
                return lit(GOLD, face, x, y, z, 7, 4)                      # the captain's badge
            return lit(hexc("15151a"), face, x, y, z, 7, 4)
        if part == "cap_top":
            return lit(WHITE, face, x, y, z, 7, 5)
        if part == "visor":
            return lit(hexc("101014"), face, x, y, z, 7, 3)
        if part == "beanie":
            k = L["hat_colour"]
            return lit(shade(k, -10 if int(math.floor(x + z + 20)) % 2 else 4), face, x, y, z, 8, 4)
        if part == "beanie_cuff":
            return lit(shade(L["hat_colour"], -22), face, x, y, z, 8, 4)
        if part in ("sailor_hat", "sailor_brim"):
            return lit(WHITE if part == "sailor_hat" else hexc("e6e6e0"), face, x, y, z, 9, 4)
        if part == "straw":
            k = hexc("e3c46e")
            weave = (int(math.floor(x + 20)) + int(math.floor(z + 20))) % 2
            return lit(shade(k, -14 if weave else 0), face, x, y, z, 9, 8)
        if part == "ribbon":
            return lit(hexc("2b4f9e"), face, x, y, z, 9, 4)
        # the rod and what hangs from it
        if part == "apron":
            if face == "front" and (9 <= y <= 12 and ax < 2 or y > 19.5 or ax > 2.9):
                return lit(hexc("f49ac1"), face, x, y, z, 5, 4)             # pink edges and a pocket
            return lit(WHITE, face, x, y, z, 5, 4)
        if part == "rod":
            k = hexc("8a5a2b")
            if int(math.floor(-z)) % 5 == 0:
                k = hexc("2b2b2b")                                         # line guides
            return lit(k, face, x, y, z, 10, 6)
        if part == "rod_tip":
            return lit(hexc("a8783e"), face, x, y, z, 10, 6)
        if part == "rod_handle":
            return lit(hexc("c9a46a"), face, x, y, z, 10, 10)               # cork
        if part == "reel":
            return lit(hexc("9aa0a6"), face, x, y, z, 10, 8)
        if part == "line":
            return hexc("e8e8e8") if face != "bottom" else hexc("c8c8c8")
        if part == "bobber":
            return hexc("e23b2e") if y > BOBBER_Y else WHITE
        if part == "fish":
            if face in ("right", "left") and 8 < (ROD_TIP[1] - y) < 9:
                return hexc("1e1a2a")                                      # its eye
            return lit(hexc("8fb3cf"), face, x, y, z, 11, 18)
        if part == "fish_tail":
            return lit(hexc("5d86a8"), face, x, y, z, 11, 10)
        # the harpoon
        if part == "harpoon_shaft":
            return lit(hexc("7a5230"), face, x, y, z, 12, 8)
        if part == "harpoon_tip":
            return lit(hexc("c8ced4"), face, x, y, z, 12, 10)
        if part == "harpoon_grip":
            return lit(hexc("c8b07a") if int(math.floor(z * 2)) % 2 else hexc("9a8456"), face, x, y, z, 12, 4)    # rope binding
        # the crab trap, its rope and its float
        if part == "rope":
            return hexc("d9c79a") if int(math.floor(y)) % 2 else hexc("b29a68")
        if part == "buoy":
            return lit(hexc("f07a1a") if y > BOBBER_Y + 0.2 else WHITE, face, x, y, z, 13, 6)
        if part == "cage":
            # wooden slats with gaps you can see through (alpha 0 = a hole)
            a, bb = {"front": (x, y), "back": (x, y), "right": (z, y), "left": (z, y)}.get(face, (x, z))
            ia, ib = int(math.floor(a + 20)), int(math.floor(bb + 20))
            if ia % 2 == 0 or ib % 3 == 0:
                return lit(hexc("8a5f36"), face, x, y, z, 14, 12)
            return (0, 0, 0, 0)
        if part == "crab":
            if face == "top" and int(math.floor(x + 20)) % 2 == 0 and int(math.floor(z + 20)) % 3 == 0:
                return hexc("1b1b1b")
            return lit(hexc("d8452e"), face, x, y, z, 15, 14)
        return hexc("ff00ff")

    return colour


# ================================================================ game files
def geometry(bones, height):
    out = []
    for b in bones:
        jb = {"name": b["name"], "pivot": b["pivot"]}
        if b["parent"]:
            jb["parent"] = b["parent"]
        if any(b["rotation"]):
            jb["rotation"] = b["rotation"]
        if b["cubes"]:
            jb["cubes"] = [{"origin": c["origin"], "size": c["size"], "uv": c["uv"]} for c in b["cubes"]]
        out.append(jb)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.ocean.worker", "texture_width": SKIN_W, "texture_height": height,
                        "visible_bounds_width": 6, "visible_bounds_height": 5, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": out}]}


def _looks_with(test):
    """Molang: true for the looks where test(look) is true."""
    ids = [i for i, lk in enumerate(LOOKS) if test(lk)]
    if not ids:
        return "false"
    return " || ".join(f"q.property('ocean:look') == {i}" for i in ids)


def render_controller():
    mode = "q.property('ocean:mode')"
    show = [
        {"*": True},
        {"hat_souwester": _looks_with(lambda lk: lk["hat"] == "souwester")},
        {"souwester_flap": _looks_with(lambda lk: lk["hat"] == "souwester")},     # (not hidden with its hat)
        {"hat_captain": _looks_with(lambda lk: lk["hat"] == "captain")},
        {"cap_visor": _looks_with(lambda lk: lk["hat"] == "captain")},
        {"hat_beanie": _looks_with(lambda lk: lk["hat"] == "beanie")},
        {"hat_sailor": _looks_with(lambda lk: lk["hat"] == "sailor")},
        {"hat_straw": _looks_with(lambda lk: lk["hat"] == "straw")},
        {"beard": _looks_with(lambda lk: "beard" in lk)},
        {"ponytail": _looks_with(lambda lk: lk.get("ponytail"))},
        {"coat_skirt": _looks_with(lambda lk: lk["outfit"] in ("raincoat", "captain"))},
    ]
    tool = "q.property('ocean:tool')"
    rod, spear, trap = (f"{tool} == {TOOL_ID[k]}" for k in ("rod", "harpoon", "trap"))
    fishing, reeling = f"{mode} == {MODES['fish']}", f"{mode} == {MODES['reel']}"
    serving = f"{mode} == {MODES['serve']}"                     # (no rod or harpoon at the café's counter)
    show += [
        # the rod and what hangs from it
        {"rod": f"{rod} && !({serving})"},
        {"line": f"{rod} && {fishing}"},
        {"bobber": f"{rod} && {fishing}"},
        {"fish": f"{rod} && {reeling}"},
        # the harpoon, and the fish on its point after a hit
        {"harpoon": f"{spear} && !({serving})"},
        {"speared": f"{spear} && {reeling}"},
        # the crab trap: the rope and float while it is down, the trap itself when it is pulled up; carried otherwise
        {"rope": f"{trap} && ({fishing} || {reeling})"},
        {"buoy": f"{trap} && {fishing}"},
        {"pot": f"{trap} && {reeling}"},
        {"pot_carry": f"{trap} && !({fishing}) && !({reeling}) && !({serving})"},
        {"apron": serving},
    ]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.ocean.worker": {
        "arrays": {"textures": {"Array.skins": [f"Texture.look{i}" for i in range(len(LOOKS))]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": ["Array.skins[q.property('ocean:look')]"],
        "part_visibility": show}}}


def _keys(length, frames):
    """{part of the way (0..1): value} -> {"seconds": value}"""
    return {str(round(float(part * length), 3)): value for part, value in frames.items()}


# reeling one in: how the right arm and the body tilt (degrees about x) part of the way through
REEL_ARM = {0: FISH_ARM_R[0], 0.2: -125.0, 0.7: -115.0, 1: -60.0}
REEL_BODY = {0: 2.0, 0.2: -8.0, 1: 0.0}


def _at(keys, t):
    """A key-framed number part of the way through (straight lines between keys, like the game)."""
    ts = sorted(keys)
    for a, b in zip(ts, ts[1:]):
        if a <= t <= b:
            return keys[a] + (keys[b] - keys[a]) * (t - a) / (b - a)
    return keys[ts[-1]]


def _times(*keyss):
    return sorted({t for keys in keyss for t in keys})


def animations():
    swing = "math.cos(q.anim_time * 38.17) * 32"           # legs (the game's own walk: about 4 counts per block)
    tswing = "math.cos(q.life_time * 400) * 32"            # the same swing by the clock (walking by script)
    breathe = "math.sin(q.life_time * 90) * 1.5"
    carry_arm = [-25, 0, 0]                                 # the rod held up in front, like a flag
    carry_rod = [-65, 0, 0]
    ar, rd, al = list(FISH_ARM_R), list(FISH_ROD), list(FISH_ARM_L)
    reel_len = 1.5
    a = "animation.ocean.worker."
    return {"format_version": "1.8.0", "animations": {
        a + "look": {"loop": True, "bones": {"head": {"rotation": [
            "math.clamp(q.target_x_rotation, -35, 35)", "math.clamp(q.target_y_rotation, -60, 60)", 0]}}},
        # standing about (and following you): the rod held up, breathing
        a + "idle": {"loop": True, "bones": {
            "body": {"rotation": [f"{breathe} * 0.4", 0, 0]},
            "arm_r": {"rotation": carry_arm},
            "rod": {"rotation": carry_rod},
            "harpoon": {"rotation": carry_rod},
            "arm_l": {"rotation": [0, 0, f"-3 + {breathe}"]}}},
        # walking by itself (following you): legs by the distance walked
        a + "walk_legs": {"loop": True, "anim_time_update": "q.modified_distance_moved", "bones": {
            "leg_r": {"rotation": [swing, 0, 0]}, "leg_l": {"rotation": [f"-({swing})", 0, 0]},
            "arm_l": {"rotation": [f"({swing}) * 0.7", 0, 0]},
            "arm_r": {"rotation": [f"-({swing}) * 0.15", 0, 0]}}},
        # walking to the dock (the script moves the worker, so swing by the clock)
        a + "stroll": {"loop": True, "bones": {
            "leg_r": {"rotation": [tswing, 0, 0]}, "leg_l": {"rotation": [f"-({tswing})", 0, 0]},
            "arm_l": {"rotation": [f"({tswing}) * 0.7", 0, 0]},
            "arm_r": {"rotation": [f"{carry_arm[0]} - ({tswing}) * 0.15", 0, 0]},
            "rod": {"rotation": carry_rod},
            "harpoon": {"rotation": carry_rod},
            "worker": {"position": [0, f"math.abs(math.sin(q.life_time * 400)) * 0.6", 0]}}},
        # fishing: rod out over the water, the bobber bobbing, now and then a little twitch of the rod
        a + "fish": {"loop": True, "bones": {
            "arm_r": {"rotation": ar},
            "rod": {"rotation": rd},
            "arm_l": {"rotation": al},
            "body": {"rotation": [f"2 + {breathe} * 0.3", 0, 0]},
            "head": {"rotation": [12, 0, 0]},
            "bobber": {"position": [0, "math.sin(q.life_time * 120) * 0.35 - (math.sin(q.life_time * 23) > 0.97 ? 0.8 : 0)", 0]}}},
        # got one! the rod swings up and a fish wiggles on the line
        a + "reel": {"loop": True, "animation_length": reel_len, "bones": {
            "arm_r": {"rotation": _keys(reel_len, {t: [v, 0, 0] for t, v in REEL_ARM.items()})},
            "rod": {"rotation": rd},
            "arm_l": {"rotation": _keys(reel_len, {0: al, 0.2: [-100, -10, 0], 1: [-45, -15, 0]})},
            "body": {"rotation": _keys(reel_len, {t: [v, 0, 0] for t, v in REEL_BODY.items()})},
            # the fish hangs straight down whatever the rod does (it turns back by body + arm + rod), and wiggles
            "fish": {"rotation": _keys(reel_len, {t: [round(-(_at(REEL_ARM, t) + _at(REEL_BODY, t) + rd[0]), 2), 0,
                                                      "math.sin(q.life_time * 1100) * 25"] for t in _times(REEL_ARM, REEL_BODY)})}}},
        # ---- the harpoon: ready to throw, the harpoon level over the shoulder, watching the water
        a + "fish_harpoon": {"loop": True, "bones": {
            "arm_r": {"rotation": [f"{SPEAR_ARM_R[0]} + {breathe}", 0, 0]},
            "harpoon": {"rotation": list(SPEAR_SHAFT)},
            "arm_l": {"rotation": list(SPEAR_ARM_L)},
            "body": {"rotation": [f"-3 + {breathe} * 0.3", 0, 0]},
            "head": {"rotation": [14, 0, 0]}}},
        # got one! a quick jab down into the water, then the harpoon comes up with a fish on its point
        a + "reel_harpoon": {"loop": True, "animation_length": reel_len, "bones": {
            "arm_r": {"rotation": _keys(reel_len, {0: [SPEAR_ARM_R[0], 0, 0], 0.12: [-70, 0, 0], 0.4: [-70, 0, 0], 1: [-115, 0, 0]})},
            "harpoon": {"rotation": _keys(reel_len, {0: list(SPEAR_SHAFT), 0.12: [105, 0, 0], 0.4: [105, 0, 0], 1: [100, 0, 0]})},
            "arm_l": {"rotation": _keys(reel_len, {0: list(SPEAR_ARM_L), 0.12: [-20, 0, 0], 1: [-30, -10, 0]})},
            "body": {"rotation": _keys(reel_len, {0: [-6, 0, 0], 0.12: [14, 0, 0], 0.4: [12, 0, 0], 1: [0, 0, 0]})},
            "speared": {"scale": _keys(reel_len, {0: [0, 0, 0], 0.3: [0, 0, 0], 0.36: [1, 1, 1], 1: [1, 1, 1]}),
                        "rotation": [0, "math.sin(q.life_time * 1100) * 20", 0]}}},
        # ---- the crab trap: both hands on the rope, looking down at the float
        a + "fish_trap": {"loop": True, "bones": {
            "arm_r": {"rotation": [TRAP_ARMS[0], 22, 0]},
            "arm_l": {"rotation": [TRAP_ARMS[0], -22, 0]},
            "body": {"rotation": [f"8 + {breathe} * 0.3", 0, 0]},
            "head": {"rotation": [18, 0, 0]},
            "buoy": {"position": [0, "math.sin(q.life_time * 120) * 0.35", 0]}}},
        # got some! hand over hand on the rope, and the trap comes up out of the water with a crab in it
        a + "reel_trap": {"loop": True, "animation_length": reel_len, "bones": {
            "arm_r": {"rotation": [f"{TRAP_ARMS[0]} - 14 + math.sin(q.life_time * 900) * 16", 22, 0]},
            "arm_l": {"rotation": [f"{TRAP_ARMS[0]} - 14 - math.sin(q.life_time * 900) * 16", -22, 0]},
            "body": {"rotation": [6, 0, 0]},
            "head": {"rotation": [16, 0, 0]},
            "pot": {"position": _keys(reel_len, {0: [0, BOBBER_Y - POT_Y - 4, 0], 0.7: [0, 0, 0], 1: [0, 0, 0]}),
                    "rotation": [0, "math.sin(q.life_time * 500) * 6", 0]}}},
        # serving at the café's counter: both hands forward on it, swaying a little, a small bounce
        a + "serve": {"loop": True, "bones": {
            "arm_r": {"rotation": ["-42 + math.sin(q.life_time * 160) * 6", 8, 0]},
            "arm_l": {"rotation": ["-42 - math.sin(q.life_time * 160) * 6", -8, 0]},
            "body": {"rotation": [f"{breathe} * 0.4", 0, 0]},
            "worker": {"position": [0, "math.abs(math.sin(q.life_time * 90)) * 0.3", 0]}}},
        # sitting (in the Old Boat): legs forward, the whole worker lower so it sits on the bench
        a + "sit": {"loop": True, "bones": {
            "leg_r": {"rotation": [-85, 10, 0]}, "leg_l": {"rotation": [-85, -10, 0]},
            "worker": {"position": [0, SIT_DROP, 0]}}},
    }}


def animation_controllers():
    m = "q.property('ocean:mode')"
    walk_speed = "(q.is_riding ? 0 : q.modified_move_speed)"
    rod, spear, trap = (f"q.property('ocean:tool') == {TOOL_ID[k]}" for k in ("rod", "harpoon", "trap"))
    to = lambda state, cond: {state: cond}
    trans = [to("fish", f"{m} == {MODES['fish']}"), to("reel", f"{m} == {MODES['reel']}"),
             to("stroll", f"{m} == {MODES['stroll']}"), to("serve", f"{m} == {MODES['serve']}"), to("stand", f"{m} == {MODES['walk']} || {m} == {MODES['follow']}")]

    def state(anims, me):
        return {"animations": anims, "transitions": [t for t in trans if list(t)[0] != me], "blend_transition": 0.2}
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.ocean.worker": {"initial_state": "stand", "states": {
            "stand": state(["idle", {"walk_legs": walk_speed}], "stand"),
            "stroll": state(["stroll"], "stroll"),
            "fish": state([{"fish": rod}, {"fish_harpoon": spear}, {"fish_trap": trap}], "fish"),
            "reel": state([{"reel": rod}, {"reel_harpoon": spear}, {"reel_trap": trap}], "reel"),
            "serve": state(["serve"], "serve"),
        }}}}


def client_entity():
    a = "animation.ocean.worker."
    textures = {f"look{i}": f"textures/ocean/entity/worker_{i}" for i in range(len(LOOKS))}
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": WORKER,
        "materials": {"default": "entity_alphatest"},
        "textures": textures,
        "geometry": {"default": "geometry.ocean.worker"},
        "render_controllers": ["controller.render.ocean.worker"],
        "animations": {"look": a + "look", "idle": a + "idle", "walk_legs": a + "walk_legs", "stroll": a + "stroll",
                       "fish": a + "fish", "reel": a + "reel", "sit": a + "sit",
                       "fish_harpoon": a + "fish_harpoon", "reel_harpoon": a + "reel_harpoon",
                       "fish_trap": a + "fish_trap", "reel_trap": a + "reel_trap", "serve": a + "serve",
                       "moves": "controller.animation.ocean.worker"},
        "scripts": {"animate": ["look", "moves", {"sit": "q.is_riding"}]}}}}


def behavior():
    groups = {
        # at work: no wandering; the script keeps them on their spot, facing the sea
        "ocean:work": {"minecraft:behavior.random_look_around": {"priority": 9, "look_time": [2, 4]}},
        # "come with me": follows the player who asked (the script tames the worker to that player)
        "ocean:follow": {
            "minecraft:behavior.follow_owner": {"priority": 4, "can_teleport": True, **FOLLOW},
            "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 8.0, "probability": 0.03},
            "minecraft:behavior.random_look_around": {"priority": 8}},
    }
    comps = {
        "minecraft:type_family": {"family": ["ocean_worker", "fisher", "mob"]},
        "minecraft:collision_box": {"width": 0.6, "height": 1.9},
        "minecraft:health": {"value": 20, "max": 20},
        # nothing can hurt a worker (it's a kid's game); only falling out of the world counts (the script then
        # brings them back to the shack)
        "minecraft:damage_sensor": {"triggers": [{"cause": "void", "deals_damage": "yes"},
                                                 {"cause": "all", "deals_damage": "no"}]},
        "minecraft:fire_immune": {},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:physics": {},
        "minecraft:movement": {"value": WALK_SPEED},
        "minecraft:movement.basic": {},
        "minecraft:jump.static": {},
        "minecraft:navigation.walk": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True,
                                      "can_open_doors": True, "can_pass_doors": True},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
        "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
        "minecraft:persistent": {},
        # (no tame items: only the script tames a worker, to the player it should follow)
        "minecraft:tameable": {"probability": 1.0},
        "minecraft:interact": {"interactions": [{
            "on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"},
                            "event": "ocean:worker_tapped", "target": "self"},
            "interact_text": "action.ocean.worker", "swing": True}]},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:conditional_bandwidth_optimization": {},
    }
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": WORKER, "spawn_category": "creature", "is_spawnable": False, "is_summonable": True,
                        "properties": {
                            "ocean:look": {"type": "int", "range": [0, len(LOOKS) - 1], "default": 0, "client_sync": True},
                            "ocean:mode": {"type": "int", "range": [0, max(MODES.values())], "default": 0, "client_sync": True},
                            "ocean:tool": {"type": "int", "range": [0, len(TOOLS) - 1], "default": 0, "client_sync": True}}},
        "component_groups": groups,
        "components": comps,
        "events": {
            "minecraft:entity_spawned": {"add": {"component_groups": ["ocean:work"]}},
            "ocean:work": {"sequence": [{"remove": {"component_groups": ["ocean:follow"]}},
                                        {"add": {"component_groups": ["ocean:work"]}}]},
            "ocean:follow": {"sequence": [{"remove": {"component_groups": ["ocean:work"]}},
                                          {"add": {"component_groups": ["ocean:follow"]}}]},
            "ocean:worker_tapped": {},
        }}}


def table_js():
    looks = [{"key": lk["key"], "label": lk["label"]} for lk in LOOKS]
    names = [{"name": n, "look": i} for n, i in NAMES]
    return ("// MADE BY tools/make_ocean.py from tools/ocean/workers_gen.py - change it there, not here.\n"
            "// NAMES: who you can hire (and their look); LOOKS: the outfits (ocean:look on the worker); SAYS: what they say\n"
            f"export const NAMES = {json.dumps(names)};\n"
            f"export const LOOKS = {json.dumps(looks)};\n"
            f"export const SAYS = {json.dumps(SAYS)};\n"
            f"export const MODES = {json.dumps(MODES)};\n"
            "// TOOLS: what a worker can fish with (ocean:tool = id; how = the catch table's tool; pace = times longer\n"
            "// between catches; needs = the Shack Desk upgrade). CREW_BOAT: the workers' own rowing boat.\n"
            f"export const TOOLS = {json.dumps(TOOLS)};\n"
            f"export const CREW_BOAT = {json.dumps(dict(CREW_BOAT, seats=len(CREW_BOAT['seats'])))};\n")


# ================================================================ the Crew Boat
def crew_boat_model():
    """A sturdy blue-and-white rowing boat with three benches (six seats), two oars, and a lantern at the back."""
    from .boat_models import Model, planks, shiny, solid, lamp
    m = Model()
    m.bone("hull")
    m.bone("oar_l", "hull", (13.5, 8.5, -2))
    m.bone("oar_r", "hull", (-13.5, 8.5, -2))
    blue, white, deck, bench = hexc("2b5f9e"), hexc("f4f1ea"), hexc("b88a54"), hexc("d9ad72")
    b = m.box
    b("hull", (-12, 0, -30), (24, 2, 62), planks(deck, 51, along="y", wear=False))          # the floor
    b("hull", (12, 0, -30), (2, 8, 62), shiny(blue, stripe=white))                            # the sides
    b("hull", (-14, 0, -30), (2, 8, 62), shiny(blue, stripe=white))
    b("hull", (-14, 0, 32), (28, 8, 2), shiny(blue, stripe=white))                            # the flat back
    b("hull", (-12, 1, -34), (24, 7, 4), shiny(blue, stripe=white))                           # the pointed front
    b("hull", (-8, 2, -38), (16, 7, 4), shiny(blue))
    b("hull", (-3, 3, -41), (6, 7, 3), shiny(blue))
    b("hull", (12, 8, -30), (2, 1, 62), planks(bench, 52, rows=8, wear=False))                # varnished rails
    b("hull", (-14, 8, -30), (2, 1, 62), planks(bench, 53, rows=8, wear=False))
    for i, z in enumerate((-22, -3, 16)):                                                     # three benches
        b("hull", (-12, 5, z), (24, 1, 5), planks(bench, 54 + i, wear=False))
    b("hull", (-1, 8, 31), (2, 9, 2), solid(hexc("6b4a2a")))                                  # a post with a lantern
    b("hull", (-2, 17, 30), (4, 5, 4), lamp())
    b("hull", (-9, 2, -29), (6, 4, 6), solid(hexc("8a5f36")))                                 # a crate for the catch
    b("oar_l", (13, 8, -2.5), (18, 1, 1), solid(hexc("a07a4a")))
    b("oar_l", (30, 6.5, -2.5), (7, 3, 1), solid(hexc("c0965e")))
    b("oar_r", (-31, 8, -2.5), (18, 1, 1), solid(hexc("a07a4a")))
    b("oar_r", (-37, 6.5, -2.5), (7, 3, 1), solid(hexc("c0965e")))
    stroke = "q.life_time * 220"
    rowing = "q.property('ocean:rowing')"
    m.anims["row"] = {
        "oar_l": {"rotation": [0, f"{rowing} ? math.sin({stroke}) * 28 : 62", f"{rowing} ? 6 + math.cos({stroke}) * 9 : -14"]},
        "oar_r": {"rotation": [0, f"{rowing} ? -math.sin({stroke}) * 28 : -62", f"{rowing} ? -6 - math.cos({stroke}) * 9 : 14"]},
        "hull": {"rotation": [0, 0, "math.sin(q.life_time * 50) * 1.2"]}}
    return m.done()


def crew_boat_behavior():
    row = CREW_BOAT
    seats = [{"position": seat, "min_rider_count": 0, "max_rider_count": len(row["seats"])} for seat in row["seats"]]
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": row["id"], "is_spawnable": False, "is_summonable": True,
                        # (the script sets it while the boat is being rowed: the oars move)
                        "properties": {"ocean:rowing": {"type": "bool", "default": False, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["ocean_crew_boat", "inanimate"]},
            "minecraft:collision_box": {"width": row["width"], "height": row["height"]},
            "minecraft:physics": {},
            "minecraft:buoyant": {"liquid_blocks": ["minecraft:water", "minecraft:flowing_water"],
                                  "simulate_waves": False, "base_buoyancy": 1.0, "apply_gravity": True},
            # only the shack's workers sit in it (nobody steers: the script moves it)
            "minecraft:rideable": {"seat_count": len(seats), "family_types": ["ocean_worker"],
                                   "pull_in_entities": False, "seats": seats},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": [{"cause": "void", "deals_damage": "yes"},
                                                     {"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:persistent": {},
            "minecraft:conditional_bandwidth_optimization": {},
        }}}


def crew_boat(pack):
    """The Crew Boat's entity, model, skin, animation and its picture for the Shack Desk."""
    row = CREW_BOAT
    boat_models.MODELS[row["key"]] = crew_boat_model          # (boat_gen's model + client helpers look it up there)
    try:
        geo, image, model = boat_gen.boat_model(row)
        animations = boat_gen.boat_client(pack, row, geo, image, model)
    finally:
        del boat_models.MODELS[row["key"]]
    pack.json(pack.bp / f"entities/{row['key']}.json", crew_boat_behavior())
    pack.json(pack.rp / "animations/crew_boat.animation.json", {"format_version": "1.8.0", "animations": animations})
    pack.icon(row["key"], boat_gen.shop_picture(geo, image))
    pack.lang(f"entity.{row['id']}.name", row["name"])


def check():
    assert len({n for n, _ in NAMES}) == len(NAMES), "two workers with the same name"
    assert all(0 <= i < len(LOOKS) for _, i in NAMES)
    for lk in LOOKS:
        assert lk["hat"] in ("souwester", "sailor", "captain", "beanie", "straw"), lk
        assert lk["outfit"] in ("raincoat", "stripes", "captain", "overalls", "sweater"), lk
        if lk["outfit"] in ("raincoat", "captain", "overalls", "sweater"):
            assert "coat" in lk, lk
        if lk["hat"] in ("souwester", "beanie"):
            assert "hat_colour" in lk, lk


def model():
    """-> (bones, height, [skin per look])"""
    bones = worker_bones()
    height = layout(bones)
    return bones, height, [paint(bones, height, look_colour(lk)) for lk in LOOKS]


def build(pack):
    check()
    bones, height, skins = model()
    pack.json(pack.bp / "entities/worker.json", behavior())
    pack.json(pack.rp / "models/entity/worker.geo.json", geometry(bones, height))
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    for i, img in enumerate(skins):
        img.save(folder / f"worker_{i}.png")
    pack.json(pack.rp / "entity/worker.entity.json", client_entity())
    pack.json(pack.rp / "render_controllers/worker.render_controllers.json", render_controller())
    pack.json(pack.rp / "animations/worker.animation.json", animations())
    pack.json(pack.rp / "animation_controllers/worker.animation_controllers.json", animation_controllers())
    pack.text(pack.bp / "scripts/workers_table.js", table_js())
    pack.lang(f"entity.{WORKER}.name", "Fisher")
    pack.lang("action.ocean.worker", "Talk")
    crew_boat(pack)


# ================================================================ pictures without the game (for checking)
_FACES = [("top", (2, 3, 7, 6)), ("bottom", (0, 1, 5, 4)), ("front", (0, 2, 6, 4)), ("back", (1, 3, 7, 5)),
          ("right", (4, 5, 7, 6)), ("left", (0, 1, 3, 2))]


def render(bones, skin, pose=None, hide=(), yaw=35, pitch=20, size=420, zoom=7.0):
    """A rough picture of the model in a pose (faces drawn as flat average colours)."""
    by = {b["name"]: b for b in bones}

    def hidden(b):
        while b:
            if b["name"] in hide:
                return True
            b = by.get(b["parent"])
        return False
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def cam(p):
        x = p[0] * cy + p[2] * sy
        z = -p[0] * sy + p[2] * cy
        y = p[1] * cp + z * sp
        depth = -p[1] * sp + z * cp
        return (size / 2 + x * zoom, size * 0.62 - y * zoom, depth)
    spx = skin.load()
    polys = []
    for b in bones:
        if hidden(b):
            continue
        for c in b["cubes"]:
            o, s = c["origin"], c["size"]
            pts = [place(bones, b["name"], [o[0] + dx * s[0], o[1] + dy * s[1], o[2] + dz * s[2]], pose)
                   for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)]
            cps = [cam(p) for p in pts]
            frames = {f[0]: f for f in face_frames(c)}
            for name, idx in _FACES:
                _, fx, fy, fw, fh = frames[name][:5]
                cols = [spx[fx + i, fy + j] for i in range(fw) for j in range(fh)]
                cols = [k for k in cols if k[3]] or [(255, 0, 255, 255)]
                avg = tuple(sum(k[i] for k in cols) // len(cols) for i in range(3))
                q = [cps[i] for i in idx]
                polys.append((sum(p[2] for p in q) / 4, [(p[0], p[1]) for p in q], avg))
    img = Image.new("RGBA", (size, size), (190, 214, 232, 255))
    d = ImageDraw.Draw(img)
    for _, poly, col in sorted(polys, key=lambda t: -t[0]):
        d.polygon(poly, fill=col + (255,), outline=tuple(max(0, v - 45) for v in col) + (255,))
    return img


def preview(folder):
    """Pictures of every look (standing and fishing) and the skins, for checking without the game."""
    from pathlib import Path
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    bones, height, skins = model()
    hats = {"souwester": "hat_souwester", "sailor": "hat_sailor", "captain": "hat_captain", "beanie": "hat_beanie",
            "straw": "hat_straw"}
    out = []
    sheet = Image.new("RGBA", (420 * 4, 420 * 4), (255, 255, 255, 255))
    for i, (lk, skin) in enumerate(zip(LOOKS, skins)):
        hide = {h for k, h in hats.items() if k != lk["hat"]}
        if "beard" not in lk:
            hide.add("beard")
        if not lk.get("ponytail"):
            hide.add("ponytail")
        if lk["outfit"] not in ("raincoat", "captain"):
            hide.add("coat_skirt")
        stand = render(bones, skin, {"arm_r": (-25, 0, 0), "rod": (-65, 0, 0)}, hide | {"line", "bobber", "fish"})
        fish = render(bones, skin, FISH_POSE, hide | {"fish"}, yaw=-70, pitch=10)
        sheet.paste(stand, ((i % 2) * 840, (i // 2) * 420))
        sheet.paste(fish, ((i % 2) * 840 + 420, (i // 2) * 420))
        skin.resize((skin.width * 4, skin.height * 4), Image.NEAREST).save(folder / f"skin_{i}.png")
    sheet.save(folder / "workers.png")
    out.append(folder / "workers.png")
    return out
