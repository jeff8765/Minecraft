"""The Parking Lot, in three levels (Parking Lot -> Big Parking Lot -> Parking Lot and Bus Stop, bought at its own page:
`up`). It lets more guests be in the park at once, and families come in cars (scripts/brains/parking.js moves them).
How a thing is written: tools/park/plan.py. What the script reads:

    PARKING {"room":  how many more guests fit in the park because of it (park.js mostGuests)
             "bays":  [[x of a bay's middle, -1 (front row) | 1 (back row)], ...]
             "lane":  z of the middle of the lane;  "from", "to": x where cars come out of a tunnel and go into the other
             "R":     how wide a turn into a bay is;  "stop": how far from the lane a parked car's middle is
             "doors": {row: z where people get in and out};  "goals": {row: the square they walk back to}
             "bus":   {"z", "from", "to", "stop": x where it stops, "door": z of the pavement} (the last level)}
    ONLY    a park has one parking lot

A lot, from the front: pavement (z 0-1), a row of bays (2-6), the lane (7-9, one way, toward +x, a tunnel at each end), a
second row of bays (10-14), its own pavement (15-16), the bus lane (17-19). Guests only walk on the pavements (`walk`),
so they never cross in front of a car. The back pavement is open at both ends.
"""
import json
import math

from PIL import Image

from .. import slides_models as SM
from .. import thrill_models as TM
from ..common import grid, hexc, outline, shade
from ..core_gen import SIGN_ID
from ..plan import facing, lantern, leaves, sign, thing
from . import slides as SL

BRAINS = ["brains/parking.js"]
IDS = {"car": "park:car", "bus": "park:bus"}
GO = {
    "FAST": 4.6, "BACK": 2.4,       # blocks a second: driving, backing out of a bay
    "GAP": 4.4,                     # how close a car may come to the one in front (middle to middle)
    "BY_CAR": 0.65,                 # how many of the guests come by car when there is a free bay
    "FAMILY": [2, 4],               # people in a car
    "WAIT": 160,                    # ticks a car waits (and beeps) for a player who stands in its way
    "BUS_EVERY": [40, 60],          # seconds between buses
    "BUS": [3, 6],                  # people on a bus
    "BUS_STAY": 50,                 # ticks it stands at the stop when everybody is out
}
SAYS = {"out": ["We're here!", "Out we get!", "I can see the slides!", "Are we there yet? YES!", "Everybody out!"],
        "home": ["Seatbelts on!", "Bye bye, water park!", "Can we come again tomorrow?", "Back to the car!"],
        "beep": ["Beep beep!", "Honk honk!", "Toot toot!"]}

ROAD, KERB, WHITE = "minecraft:gray_concrete", "minecraft:light_gray_concrete", "minecraft:white_concrete"
BLUE, YELLOW, BLACK = "minecraft:blue_concrete", "minecraft:yellow_concrete", "minecraft:black_concrete"
BRICK, GRASS, FENCE, LIGHT = "minecraft:stone_bricks", "minecraft:grass_block", "minecraft:birch_fence", "minecraft:sea_lantern"
QUARTZ = "minecraft:smooth_quartz"
HEDGE, FLOWERS = leaves("minecraft:azalea_leaves"), leaves("minecraft:azalea_leaves_flowered")
END = 4            # squares at each end of the lot: a tunnel, and flowers beside it
BUS_END = 6
R = 2.5
P_SHAPE = ["###", "#.#", "###", "#..", "#.."]


def tunnel(x0, x1, z, dark):
    """A tunnel under a little hill: the road (3 squares wide, its middle at z) goes in on one side and ends in the dark."""
    return [(BRICK, x0, 1, z - 2, x1, 3, z - 2), (BRICK, x0, 1, z + 2, x1, 3, z + 2),
            (BLACK, dark, 1, z - 1, dark, 3, z + 1), (GRASS, x0, 4, z - 2, x1, 4, z + 2),
            (FLOWERS, x0, 5, z - 2, x1, 5, z - 2), (FLOWERS, x0, 5, z + 2, x1, 5, z + 2)]


def lot(level):
    """-> (size, blocks, walk, PARKING)"""
    per_row = 6 if level == 3 else 4
    w = 2 * END + 3 * per_row
    rows = [-1] if level == 1 else [-1, 1]
    d = {1: 11, 2: 17, 3: 21}[level]
    pave = QUARTZ if level == 3 else KERB
    lines = [END + 3 * i for i in range(per_row + 1)]
    b = [(GRASS, 0, 0, 0, w - 1, 0, d - 1), (pave, 0, 0, 0, w - 1, 0, 1), (ROAD, 0, 0, 7, w - 1, 0, 9)]
    for row in rows:
        z0, z1 = (2, 6) if row < 0 else (10, 14)
        head = z0 if row < 0 else z1
        b.append((ROAD, END, 0, z0, w - 1 - END, 0, z1))
        b += [(WHITE, x, 0, z0, x, 0, z1) for x in lines]
        # a lamp at every other line's head (between the cars, off the pavement)
        for x in lines[1:-1:2] if level < 3 else lines[::2]:
            b += [(FENCE, x, 1, head, x, 3, head), (LIGHT, x, 4, head, x, 4, head)]
        # flowers in the corners
        for x0, x1 in ((0, END - 1), (w - END + 1, w - 1)):
            b += [(HEDGE, x0, 1, z0 + (row > 0), x1, 1, z0 + (row > 0)), (FLOWERS, x0, 1, head, x1, 1, head)]
    for x in range(END + 1, w - END - 1, 3):                                 # arrows down the lane: which way to drive
        b.append((WHITE, x + 1, 0, 8, x + 1, 0, 8))
    b += tunnel(0, END - 1, 8, 0) + tunnel(w - END, w - 1, 8, w - 1)
    b += [(sign("+x", "\u00a7lWelcome!"), END, 4, 8, END, 4, 8), (sign("-x", "\u00a7lBye bye!"), w - END - 1, 4, 8, w - END - 1, 4, 8)]
    if level == 1:
        b += [(HEDGE, END, 1, 10, w - 1 - END, 1, 10)]
        b += [(FENCE, 1, 1, 3, 1, 3, 3), (BLUE, 1, 4, 3, 1, 5, 3), (sign("-z", "\u00a7l\u00a7fPARKING"), 1, 5, 2, 1, 5, 2)]
    else:
        # a big blue board with a white P on the hill
        b += [(BLUE, 0, 5, 6, 4, 11, 6)] + [(WHITE, 1 + i, 10 - j, 6, 1 + i, 10 - j, 6)
                                            for j, line in enumerate(P_SHAPE) for i, c in enumerate(line) if c == "#"]
        b += [(LIGHT, 0, 12, 6, 0, 12, 6), (LIGHT, 4, 12, 6, 4, 12, 6)]
        b.append((pave, 0, 0, 15, w - 1, 0, 16))
    walk = [(0, 0, w - 1, 1)]
    park = {"room": {1: 6, 2: 14, 3: 26}[level], "bays": [[x + 2, row] for row in rows for x in lines[:-1]], "lane": 8.5,
            "from": 2.4, "to": w - 2.4, "R": R, "stop": 4.0, "doors": {"-1": 1.5, "1": 15.5},
            "goals": {"-1": [w // 2, -1], "1": [w // 2, 15]}}
    if level == 2:
        walk.append((0, 15, w - 1, 16))
    if level == 3:
        b += [(ROAD, 0, 0, 17, w - 1, 0, 19), (HEDGE, BUS_END, 1, 20, w - 1 - BUS_END, 1, 20)]
        b += tunnel(0, BUS_END - 1, 18, 0) + tunnel(w - BUS_END, w - 1, 18, w - 1)
        b += [(YELLOW, BUS_END + 3, 0, 16, w - BUS_END - 4, 0, 16)]           # the yellow kerb where the bus stops
        b += [(FENCE, BUS_END, 1, 16, BUS_END, 2, 16), (YELLOW, BUS_END, 3, 16, BUS_END, 4, 16),
              (sign("-z", "\u00a7lBUS STOP"), BUS_END, 4, 15, BUS_END, 4, 15)]
        walk += [(0, 15, w - 1, 15), (BUS_END + 1, 16, w - BUS_END - 1, 16)]
        park["bus"] = {"z": 18.5, "from": 3.4, "to": w - 3.4, "stop": w / 2, "door": 15.5}
    b.append((facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0))
    return (w, d), b, walk, park


# ---------------------------------------------------------------- pictures for the kits
_PAL = {"B": "2c5fd0", "b": "1f489f", "W": "fbfbf4", "R": "e8463c", "r": "b8322a", "L": "a9e4ff", "K": "2a2f38", "Y": "ffd23f",
        "y": "d8a520", "G": "6a727c", "S": "9aa4ab"}


def _icon(rows):
    return outline(grid(rows, _PAL))


ICONS = {1: _icon([
    "................", "..BBBBBBBBBBBB..", "..BBBWWWWWBBBB..", "..BBBWWWWWWBBB..", "..BBBWWBBWWBBB..", "..BBBWWBBWWBBB..",
    "..BBBWWWWWWBBB..", "..BBBWWWWWBBBB..", "..BBBWWBBBBBBB..", "..BBBWWBBBBBBB..", "..bbbbbbbbbbbb..", ".......SS.......",
    ".......SS.......", ".......SS.......", "......SSSS......", "................"]), 2: _icon([
    "................", ".BBBBBBB........", ".BWWWWBB........", ".BWBBWBB........", ".BWWWWBB........", ".BWBBBBB........",
    ".BBBBBBB........", "....S..RRRRR....", "....S.RLLRLLR...", "....S.RLLRLLR...", "...RRRRRRRRRRRR.", "...RRRRRRRRRRRY.",
    "...rrKKrrrrKKrr.", ".....KK....KK...", "................", "................"]), 3: _icon([
    "................", "................", ".YYYYYYYYYYYYYY.", ".YYYYYYYYYYYYYY.", ".YLLYLLYLLYLLLY.", ".YLLYLLYLLYLLLY.",
    ".YLLYLLYLLYLLLY.", ".YYYYYYYYYYYYYY.", ".WWWWWWWWWWWWWW.", ".YYYYYYYYYYYYYW.", ".yyKKyyyyyyKKyy.", "...KK......KK...",
    "................", "................", "................", "................"])}

_SAYS = {
    1: "Families can come by car! They park, have fun, and drive home again. 6 more guests fit in your park. Leave room behind "
       "it: the better ones are bigger.",
    2: "Two rows of parking and a great big P. 14 more guests fit in your park!",
    3: "Room for twelve cars, and a big yellow bus full of guests. 26 more guests fit in your park!"}


def _lot(level, name, group, price, high, beauty, **more):
    size, blocks, walk, park = lot(level)
    return thing(f"parking{level}", name, group, price, size, blocks, _SAYS[level], icon=ICONS[level], brain="parking", high=high,
                 beauty=beauty, walk=walk, PARKING=park, ONLY="parking", **more)


THINGS = [_lot(1, "Parking Lot", "safety", 500, 6, 3, stars=2, up={"key": "parking2", "price": 2500}),
          _lot(2, "Big Parking Lot", "start", 2500, 12, 6, up={"key": "parking3", "price": 9000}),
          _lot(3, "Parking Lot and Bus Stop", "start", 9000, 12, 10)]


# ---------------------------------------------------------------- the cars and the bus
# A model's front is the mob's front (own +z); its middle is on the ground between the wheels. Little cubes, 8 to a block.
CAR_COLOURS = [("e8463c", "fbfbf4"), ("3f8fe0", "fbfbf4"), ("ffd23f", "fbfbf4"), ("6fcf5a", "fbfbf4"), ("ff8a2a", "fff1b8"),
               ("b07ae8", "fbfbf4"), ("3fd0d4", "fbfbf4"), ("ff7fb8", "fbfbf4")]
FIXED = {"L": "bfe9ff", "K": "24272e", "H": "d5dade", "Y": "fff2a8", "R": "ff4a3a", "O": "ff8a2a", "W": "fbfbf4", "T": "20b8b0",
         "N": "a86a3a", "n": "6fb04a"}
EXTRAS = ["none", "ring", "board", "bags"]        # what is tied on the roof (park:load)


def _put(v, x0, y0, z0, x1, y1, z1, c):
    for x in range(x0, x1):
        for y in range(y0, y1):
            for z in range(z0, z1):
                v[(x, y, z)] = c


def _wheels(v, half, zs, r=2.3):
    for z0 in zs:
        for y in range(0, 5):
            for z in range(-3, 4):
                if math.hypot(y + .5 - 2.3, z) <= r + .2:
                    for x in (-half, -half + 1, half - 2, half - 1):
                        v[(x, y, z0 + z)] = "H" if math.hypot(y + .5 - 2.3, z) < 1 and x in (-half, half - 1) else "K"


def car_bones():
    v = {}
    _put(v, -7, 2, -13, 7, 6, 13, "A")                       # the body, its nose and tail rounded off
    _put(v, -7, 4, -13, 7, 5, 13, "B")                       # a light stripe all round
    for x in (-7, 6):
        for z in (-13, 12):
            for y in range(2, 6):
                v.pop((x, y, z), None)
    _put(v, -6, 6, -9, 6, 11, 5, "L")                        # the cabin: windows...
    for x in (-6, 5):
        for z in (-9, -3, 4):
            _put(v, x, 6, z, x + 1, 11, z + 1, "A")          # ...with posts between them
    for z in (-9, 4):
        for x in (-6, 5):
            _put(v, x, 6, z, x + 1, 11, z + 1, "A")
    _put(v, -6, 11, -9, 6, 12, 5, "A")
    _put(v, -5, 12, -8, 5, 13, 4, "A")
    for x in (-5, 3):
        _put(v, x, 4, 12, x + 2, 6, 13, "Y")                 # lamps
        _put(v, x, 4, -13, x + 2, 6, -12, "R")
    _put(v, -2, 3, 12, 2, 4, 13, "K")                        # a little smile of a grille
    _wheels(v, 7, (-8, 8))
    ring, board, bags = {}, {}, {}
    for x in range(-6, 6):
        for z in range(-8, 4):
            r = math.hypot(x + .5, z + 2.5)
            if 2.4 <= r <= 5.4:
                for y in (13, 14, 15):
                    if y == 14 or 3 <= r <= 4.8:
                        ring[(x, y, z)] = "O" if int((math.atan2(z + 2.5, x + .5) + math.pi) / (math.pi / 4)) % 2 else "W"
    for z in range(-12, 9):
        half = 3 if -10 <= z <= 5 else 2 if z <= 7 else 1
        _put(board, -half, 14, z, half, 15, z + 1, "Y" if z % 7 == 0 else "T")
    _put(board, -4, 13, -6, 4, 14, -5, "K")
    _put(board, -4, 13, 1, 4, 14, 2, "K")
    _put(bags, -4, 13, -7, 4, 16, -3, "N")
    _put(bags, -4, 13, -2, 1, 15, 3, "n")
    _put(bags, 1, 13, -2, 4, 17, 2, "O")
    return [TM.bone("body", vox=v), *[TM.bone(f"load_{k}", vox=q) for k, q in (("ring", ring), ("board", board), ("bags", bags))]]


def bus_bones():
    v = {}
    _put(v, -9, 3, -18, 9, 21, 18, "A")
    _put(v, -9, 9, -18, 9, 10, 18, "B")
    _put(v, -8, 21, -17, 8, 22, 17, "B")
    for z in (-16, -10, 5, 11):                              # windows on both sides...
        for x in (-9, 8):
            _put(v, x, 11, z, x + 1, 18, z + 5, "L")
    for x in (-9, 8):                                        # ...and a door in the middle
        _put(v, x, 4, -3, x + 1, 18, 3, "L")
        _put(v, x, 4, 0, x + 1, 18, 1, "K")
    _put(v, -7, 11, 17, 7, 18, 18, "L")
    _put(v, -6, 12, -18, 6, 18, -17, "L")
    _put(v, -5, 19, 17, 5, 21, 18, "K")                      # the board over the windscreen
    _put(v, -4, 19, 17, 4, 20, 18, "Y")
    for x in (-8, 5):
        _put(v, x, 5, 17, x + 3, 8, 18, "Y")
        _put(v, x, 5, -18, x + 3, 8, -17, "R")
    _put(v, -4, 4, 17, 4, 6, 18, "K")
    _wheels(v, 9, (-11, 11), 2.6)
    return [TM.bone("body", vox=v)]


keys = TM.boat_keys


def colours(a, b):
    out = {}
    for k, c in {"A": a, "B": b, **FIXED}.items():
        c = hexc(c)
        out.update({k + "t": shade(c, 12), k + "s": c, k + "b": shade(c, -40)})
    return out


BUS_COLOURS = ("ffc928", "fbfbf4")


def check():
    for t in THINGS:
        P = t["PARKING"]
        w, d = t["size"]
        roads = [(x, z) for b in t["_blocks"] if b[0] in (ROAD, WHITE) for x in range(b[1], b[4] + 1) for z in range(b[3], b[6] + 1)]
        walk = {(x, z) for x0, z0, x1, z1 in t["walk"] for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
        assert not walk & set(roads), f"{t['key']}: guests would walk on the road"
        for bx, row in P["bays"]:
            assert P["from"] <= bx - R and (bx - 1, 8.5 + row * P["stop"] - .5) in set((x, z) for x, z in roads), (t["key"], bx)
            assert (math.floor(bx), math.floor(P["doors"][str(row)])) in walk, (t["key"], bx)
        # nothing stands where people walk (two blocks of air over the pavement)
        for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
            if y1 >= 1 and y0 <= 2 and not (isinstance(spec, dict) and (spec["id"] == SIGN_ID or spec["k"] == "sign")):
                assert not walk & {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}, (t["key"], spec, x0, z0)


def build(pack):
    check()
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    n = len(CAR_COLOURS)
    ctrl = "controller.render.park.car"
    controllers = {ctrl: {
        "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}}, "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}], "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"],
        "part_visibility": [{f"load_{k}": f"q.property('park:load') == {i}"} for i, k in enumerate(EXTRAS) if i]},
        "controller.render.park.bus": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}
    num = lambda hi: {"type": "int", "range": [0, hi], "default": 0, "client_sync": True}
    for key, bones, box, props, name in (
            ("car", car_bones(), (1.9, 1.5), {"park:colour": num(n - 1), "park:load": num(len(EXTRAS) - 1)}, "Car"),
            ("bus", bus_bones(), (2.4, 2.7), None, "Park Bus")):
        pal = SM.Palette()
        geo, boxes = TM.model(f"geometry.park.{key}", bones, pal, colour_keys=keys)
        pack.json(pack.rp / f"models/entity/{key}.geo.json", geo)
        mob = SL._mob(IDS[key], box, props=props)
        mob["minecraft:entity"]["components"]["minecraft:interact"] = {"interactions": [{
            "on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": "park:tapped", "target": "self"},
            "interact_text": "action.park.beep", "swing": True}]}
        mob["minecraft:entity"]["events"] = {"park:tapped": {}}
        pack.json(pack.bp / f"entities/{key}.json", mob)
        if key == "car":
            textures = {f"c{i}": f"textures/park/entity/car_{i}" for i in range(n)}
            for i, (a, b) in enumerate(CAR_COLOURS):
                cols = colours(a, b)
                pal.image(lambda k: cols[k]).save(folder / f"car_{i}.png")
        else:
            textures = {"default": "textures/park/entity/bus"}
            cols = colours(*BUS_COLOURS)
            pal.image(lambda k: cols[k]).save(folder / "bus.png")
        pack.json(pack.rp / f"entity/{key}.entity.json", SL._client(IDS[key], textures, f"geometry.park.{key}", f"controller.render.park.{key}"))
        pack.lang(f"entity.{IDS[key]}.name", name)
        print(f"parking: {key} {boxes} boxes")
    pack.json(pack.rp / "render_controllers/parking.render_controllers.json", {"format_version": "1.8.0", "render_controllers": controllers})
    pack.lang("action.park.beep", "Beep!")


def table_js():
    return ("// MADE BY tools/make_park.py from tools/park/things/parking.py - change it there, not here.\n"
            f"export const IDS = {json.dumps(IDS)};\nexport const GO = {json.dumps(GO)};\nexport const COLOURS = {len(CAR_COLOURS)};\n"
            f"export const LOADS = {len(EXTRAS)};\nexport const SAYS = {json.dumps(SAYS, indent=1)};\n")
