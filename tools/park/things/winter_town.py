"""The winter town: the Lodge with Mittens' bed (three levels), three food places and six decorations of the winter park
(design/winter.md, notes: design/winter_town.md). Shapes, models, pictures: tools/park/winter_town_models.py. What moves:
scripts/brains/winter_town.js; the snow, the snowball fights, the Snowman Who Isn't and the Runaway Snowball:
scripts/brains/winter_magic.js. How a thing is written: tools/park/plan.py.

A Lodge says about Mittens (points of its own squares):
    mittens  {"sleep", "sit", "beside": where he is on stage 0-1, 2, and 3 and up; "stroll": the round he walks with a rider;
              "admire": where guests may stand}
    gate     what goes over the Lodge's front door (only a picture)
A food place (brain "snack") says where guests walk with nodes and links as things/more.py does, and
    orders   where they order: {"n": node}      eats   where they eat: {"n": node, "sit": point on a seat or None, "yaw"}
Anything may have
    town     its effects: {"k": "puff", "id", "at", "every", "dir", "sound"} (brains/winter_town.js)
"""
import json
import math

from .. import more_models as MM, winter_town_models as M
from ..core_gen import SIGN_ID
from ..plan import facing, lantern, leaves, log, sign, slab, stairs, thing

BRAINS = ["brains/winter_town.js", "brains/winter_magic.js"]
mc = lambda n: f"minecraft:{n}"
SNOW, ICE, BLUE = mc("snow"), mc("packed_ice"), mc("blue_ice")
PLANK, DARK, LOG, STRIP, FENCE = mc("spruce_planks"), mc("dark_oak_planks"), mc("spruce_log"), mc("stripped_spruce_log"), mc("spruce_fence")
STONE, GLOW, YELLOW, QUARTZ = mc("stone_bricks"), mc("shroomlight"), mc("yellow_stained_glass"), mc("smooth_quartz")
RED, WHITE, SKY, BLUEW = mc("red_wool"), mc("white_wool"), mc("light_blue_wool"), mc("blue_wool")
SIGN = facing(SIGN_ID, "-z")
WALL_SIGN = "minecraft:spruce_wall_sign"
LAMP = lantern()


def heap(c, x, z, h):
    for y in range(1, h + 1):
        c.put(SNOW, x, y, z)


def fireplace(c, x0, x1, z, top, back=1):
    """A big stone hearth in the back wall (front at z), pretend fire in it, its chimney up to `top`."""
    c.box(STONE, x0, 1, z, x1, 3, z + back)
    c.box(M.FIRE_ID, x0 + 1, 1, z, x1 - 1, 1, z)
    c.cut(x0 + 1, 2, z, x1 - 1, 2, z)
    c.box(mc("smooth_quartz"), x0, 3, z, x1, 3, z)
    mid = (x0 + x1) // 2
    c.box(STONE, mid, 4, z + back, mid + (x1 - x0) % 2, top, z + back)


def gable(c, x0, x1, z0, z1, y, wall, trim, front):
    """A steep roof of snow over x0..x1 (ridge from front to back); the gables filled with `wall`."""
    i = 0
    while x0 + i <= x1 - i:
        a, b, yy = x0 + i, x1 - i, y + i
        for x in {a, b}:
            c.box(SNOW, x, yy, z0, x, yy, z1)
            c.put(trim, x, yy, z0)
        if b - a > 1:
            c.box(wall, a + 1, yy, front, b - 1, yy, front)
            c.box(wall, a + 1, yy, z1, b - 1, yy, z1)
        i += 1
    return y + i - 1


def bed(c, x0, z0, w, d, frame, blanket, heaps):
    """Mittens' bed: a frame w wide and d deep with its foot at z0, a blanket, a pillow, a name on it and snow heaped round."""
    x1, z1 = x0 + w - 1, z0 + d - 1
    c.box(frame, x0, 1, z0, x1, 1, z1)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1):
            c.put(blanket[(x + z) % len(blanket)], x, 1, z)
    c.box(WHITE, x0, 1, z1 - 1, x1, 1, z1 - 1)
    c.box(frame, x0, 1, z1, x1, 4, z1)
    c.box(SNOW, x0, 5, z1, x1, 5, z1)
    c.box(SNOW, x0 + 1, 6, z1, x1 - 1, 6, z1)
    c.put(sign("-z", "Mittens'\nBed\n(shhh!)", WALL_SIGN), x0 + w // 2 - 1, 1, z0 - 1)
    for x, z, h in heaps:
        heap(c, x, z, h)


def stroll_check(t, r=1.15, high=4):
    """The stroll must be free: nothing in the way of a big yeti (r blocks round him) or of the head of who rides on him."""
    c, bad = MM.cells_of(t), []
    m = t["mittens"]
    legs = list(zip(m["stroll"], m["stroll"][1:] + m["stroll"][:1])) + [(m["beside"], m["stroll"][0])]
    w, d = t["size"]
    for a, b in legs:
        n = max(1, int(math.dist(a, b) / .2))
        for i in range(n + 1):
            x, z = a[0] + (b[0] - a[0]) * i / n, a[2] + (b[2] - a[2]) * i / n
            if not (r <= x <= w - r and r <= z <= d - r):
                bad.append(f"{t['key']}: the stroll leaves the footprint at {x:.1f},{z:.1f}")
            for (bx, by, bz), q in c.items():
                if 1 <= by <= high + 2 and "sign" not in q and "carpet" not in q:
                    dx, dz = max(bx - x, 0, x - bx - 1), max(bz - z, 0, z - bz - 1)
                    if math.hypot(dx, dz) < r - .02:
                        bad.append(f"{t['key']}: {q} at {bx},{by},{bz} is in the way of the stroll")
    return sorted(set(bad))


def lodge(key, name, price, size, c, says, mittens, clerk, level, up=None, **more):
    t = thing(key, name, "start", price, size, c.boxes(), says, icon=M.icon(key), brain="lodge", zone="winter", ONLY="lodge", enter=(size[0] // 2, -1),
              mobs=[{"id": M.MITTENS, "at": mittens["sleep"], "yaw": 180}, {"id": M.PENGUIN, "at": clerk, "yaw": 180, "props": {"park:look": 2}}],
              mittens=mittens, level=level, **({"up": up} if up else {}), **more)
    bad = stroll_check(t)
    for p in mittens["admire"] + [mittens["beside"]]:
        if any((math.floor(p[0]), y, math.floor(p[2])) in MM.cells_of(t) for y in (1, 2)):
            bad.append(f"{key}: something stands at {p}")
        a, solid = (size[0] // 2 + .5, 1, -.5), MM.cells_of(t)                # guests walk there in a straight line from the door
        for i in range(101):
            x, z = a[0] + (p[0] - a[0]) * i / 100, a[2] + (p[2] - a[2]) * i / 100
            for dx in (-.28, .28):
                q = next((solid[k] for y in (1, 2) if (k := (math.floor(x + dx), y, math.floor(z))) in solid), None)
                if q and "sign" not in q:
                    bad.append(f"{key}: {q} is in the way to {p}")
    assert not bad, "\n".join(sorted(set(bad))[:10])
    return t


# ================================================================ level 1: the Winter Lodge (a warming hut), 15 x 13
def lodge1():
    c = MM.Canvas(15, 13)
    c.box(SNOW, 0, 0, 0, 14, 0, 12)
    c.box(PLANK, 0, 0, 5, 7, 0, 12)
    for y in (1, 2, 3):                                                       # log walls
        c.box(log(LOG, "x"), 0, y, 5, 7, y, 5), c.box(log(LOG, "x"), 0, y, 12, 7, y, 12)
        c.box(log(LOG, "z"), 0, y, 6, 0, y, 11), c.box(log(LOG, "z"), 7, y, 6, 7, y, 11)
    for x, z in ((0, 5), (3, 5), (7, 5), (0, 12), (7, 12)):
        c.box(STRIP, x, 1, z, x, 3, z)
    c.cut(1, 1, 5, 2, 2, 5), c.cut(4, 1, 5, 6, 3, 5)                          # the desk's window, the open front
    c.put(facing(M.DESK_ID, "-z"), 1, 1, 5), c.put(facing(M.DESK_ID, "-z"), 2, 1, 5)
    c.box(YELLOW, 0, 2, 8, 0, 2, 9), c.put(YELLOW, 7, 2, 8)
    fireplace(c, 3, 6, 11, 9)
    c.box(mc("red_carpet"), 3, 1, 7, 6, 1, 9)
    c.put(facing(M.SEAT_ID, "+x"), 1, 1, 9), c.put(facing(M.MUG_ID, "-z"), 1, 1, 10)
    c.box(DARK, 0, 4, 5, 7, 4, 5), c.box(DARK, 0, 4, 12, 7, 4, 12)
    gable(c, 0, 7, 4, 12, 4, PLANK, mc("dark_oak_planks"), 5)
    c.box(YELLOW, 3, 5, 5, 4, 5, 5)
    c.box(STONE, 4, 5, 12, 5, 9, 12), c.box(SNOW, 4, 10, 12, 5, 10, 12)
    c.put(facing(M.PILE_ID, "-z"), 3, 1, 4)
    c.put(LAMP, 0, 1, 4), c.put(LAMP, 7, 1, 4)
    heaps = [(9, 12, 3), (9, 11, 2), (9, 10, 1), (8, 12, 4), (8, 11, 3), (8, 10, 2), (8, 9, 1), (14, 12, 4), (14, 11, 3), (14, 10, 2), (14, 9, 1), (14, 8, 1)]
    bed(c, 10, 8, 4, 5, PLANK, [RED, RED, WHITE], heaps)
    c.put(SIGN, 14, 1, 0)
    m = {"sleep": (12, 2, 10), "sit": (12, 2, 9.2), "beside": (11.5, 1, 5.9), "stroll": [(12.5, 1, 4), (12.4, 1, 1.4), (7, 1, 1.25), (1.8, 1, 1.4), (1.8, 1, 2.6), (8.4, 1, 2.65), (10.6, 1, 4)],
         "admire": [(9.2, 1, 6.3), (9.2, 1, 4.6), (10.6, 1, 3.4), (12.2, 1, 3), (13.7, 1, 4)]}
    return lodge("lodge1", "Winter Lodge", 0, (15, 13), c, "A warm hut with a big fireplace. And who is snoring in that snow hill next door?", m, (2, 1, 6.6), 1,
                 up={"key": "lodge2", "price": 400}, high=11, town=[{"k": "puff", "id": M.P_STEAM, "at": (5, 10.6, 12.5), "every": 16}, {"k": "puff", "id": M.P_EMBER, "at": (5, 1.9, 11.4), "every": 14}])


# ================================================================ level 2: the Ski Lodge, 19 x 15
def lodge2():
    c = MM.Canvas(19, 15)
    c.box(SNOW, 0, 0, 0, 18, 0, 14)
    c.box(PLANK, 0, 0, 5, 10, 0, 14)
    c.box(STONE, 0, 1, 5, 10, 1, 14), c.cut(1, 1, 6, 9, 1, 13)
    for y in range(2, 7):
        w = log(LOG, "x") if y != 4 else log(mc("stripped_spruce_log"), "x")
        s = log(LOG, "z") if y != 4 else log(mc("stripped_spruce_log"), "z")
        c.box(w, 0, y, 5, 10, y, 5), c.box(w, 0, y, 14, 10, y, 14), c.box(s, 0, y, 6, 0, y, 13), c.box(s, 10, y, 6, 10, y, 13)
    for x, z in ((0, 5), (4, 5), (10, 5), (0, 14), (10, 14)):
        c.box(STRIP, x, 1, z, x, 6, z)
    c.cut(1, 1, 5, 3, 2, 5), c.cut(5, 1, 5, 9, 3, 5)
    for x in (1, 2, 3):
        c.put(facing(M.DESK_ID, "-z"), x, 1, 5)
    c.box(YELLOW, 1, 5, 5, 3, 5, 5), c.box(YELLOW, 6, 5, 5, 8, 5, 5)          # upstairs windows
    for z in (7, 8, 11, 12):
        c.put(YELLOW, 0, 2, z), c.put(YELLOW, 10, 2, z), c.put(YELLOW, 0, 5, z), c.put(YELLOW, 10, 5, z)
    fireplace(c, 5, 9, 13, 13)
    c.box(mc("red_carpet"), 5, 1, 8, 9, 1, 11)
    c.put(facing(M.SEAT_ID, "+x"), 5, 1, 9), c.put(facing(M.SEAT_ID, "-x"), 9, 1, 9), c.put(facing(M.MUG_ID, "-z"), 5, 1, 11), c.put(facing(M.MUG_ID, "-z"), 9, 1, 11)
    c.put(GLOW, 7, 6, 9)
    c.box(PLANK, 0, 7, 5, 10, 7, 14)
    c.box(DARK, 0, 4, 4, 10, 4, 4)                                            # the balcony with its rail
    for x in range(0, 11):
        c.put(FENCE, x, 5, 4)
    gable(c, 0, 10, 4, 14, 7, PLANK, DARK, 5)
    c.box(YELLOW, 4, 8, 5, 6, 9, 5), c.put(BLUEW, 5, 10, 5)
    c.box(STONE, 7, 4, 14, 7, 13, 14), c.put(SNOW, 7, 14, 14)
    c.put(facing(M.PILE_ID, "-z"), 10, 1, 4), c.put(LAMP, 0, 1, 4)
    heaps = [(11, 14, 5), (12, 14, 4), (11, 13, 4), (12, 13, 3), (11, 12, 3), (12, 12, 2), (12, 11, 2), (11, 11, 2), (11, 10, 1), (12, 10, 1), (18, 14, 5), (18, 13, 4), (18, 12, 3), (18, 11, 2), (18, 10, 1),
             (13, 14, 5), (17, 14, 5)]
    bed(c, 13, 9, 5, 6, PLANK, [BLUEW, SKY, WHITE], heaps)
    c.put(SIGN, 18, 1, 0)
    m = {"sleep": (15.5, 2, 11.4), "sit": (15.5, 2, 10.4), "beside": (15, 1, 6.6),
         "stroll": [(16.6, 1, 4.6), (16.5, 1, 1.4), (9, 1, 1.25), (1.7, 1, 1.4), (1.7, 1, 2.7), (11.6, 1, 2.7), (13.6, 1, 4.6)],
         "admire": [(12.6, 1, 7.2), (12.2, 1, 5.6), (13.6, 1, 3.8), (15.4, 1, 3.4), (17.3, 1, 3.9), (17.6, 1, 6)]}
    return lodge("lodge2", "Ski Lodge", 0, (19, 15), c, "Two floors of logs, a balcony and an even bigger fireplace. Mittens has a new blue blanket!", m, (2.5, 1, 6.6), 2,
                 up={"key": "lodge3", "price": 2000}, high=14, town=[{"k": "puff", "id": M.P_STEAM, "at": (7.5, 14.8, 14.5), "every": 16}, {"k": "puff", "id": M.P_EMBER, "at": (7.5, 1.9, 13.4), "every": 14}])


# ================================================================ level 3: the Grand Ice Lodge, 23 x 17
def lodge3():
    c = MM.Canvas(23, 17)
    c.box(SNOW, 0, 0, 0, 22, 0, 16)
    c.box(QUARTZ, 0, 0, 5, 13, 0, 16)
    PALE = mc("light_blue_stained_glass")
    c.box(ICE, 0, 1, 5, 13, 7, 16), c.cut(1, 1, 6, 12, 7, 15)                 # the great hall
    for x in range(0, 14):
        c.put(BLUE if x % 2 else SNOW, x, 8, 5), c.put(BLUE if x % 2 else SNOW, x, 8, 16)
    for z in range(5, 17):
        c.put(BLUE if z % 2 else SNOW, 0, 8, z), c.put(BLUE if z % 2 else SNOW, 13, 8, z)
    c.box(SNOW, 1, 7, 6, 12, 7, 15)
    for i in range(4):                                                        # a stepped snow dome with a star
        c.box(SNOW, 3 + i, 8 + i, 7 + i, 10 - i, 8 + i, 14 - i)
    c.box(GLOW, 6, 12, 10, 7, 12, 11), c.box(mc("gold_block"), 6, 13, 10, 7, 13, 11)
    for x0 in (0, 11):                                                        # two towers with blue tips
        c.box(BLUE, x0, 1, 5, x0 + 2, 9, 7), c.cut(x0 + 1, 2, 6, x0 + 1, 8, 6)
        c.put(PALE, x0 + 1, 7, 5), c.put(PALE, x0 + 1, 6, 5)
        c.box(SNOW, x0, 10, 5, x0 + 2, 10, 7), c.box(BLUEW, x0, 11, 5, x0 + 2, 11, 7)
        c.put(BLUEW, x0 + 1, 12, 6), c.put(BLUEW, x0 + 1, 13, 6), c.put(GLOW, x0 + 1, 14, 6)
        for dx, dz in ((0, 1), (2, 1), (1, 0), (1, 2)):
            c.put(BLUEW, x0 + dx, 12, 5 + dz)
    c.cut(3, 1, 5, 5, 2, 5)
    for x in (3, 4, 5):
        c.put(facing(M.DESK_ID, "-z"), x, 1, 5)
    c.cut(7, 1, 5, 10, 4, 5), c.cut(8, 5, 5, 9, 5, 5)                         # the great door
    c.box(PALE, 3, 4, 5, 5, 6, 5), c.put(BLUE, 4, 5, 5)
    c.box(SKY, 6, 1, 5, 6, 6, 5)
    for z in (9, 12):
        c.box(PALE, 0, 2, z, 0, 5, z + 1), c.box(PALE, 13, 2, z, 13, 5, z + 1)
    fireplace(c, 5, 10, 15, 4)
    c.box(mc("light_blue_carpet"), 6, 1, 8, 10, 1, 13)
    for z in (9, 11):
        c.put(facing(M.SEAT_ID, "+x"), 6, 1, z), c.put(facing(M.SEAT_ID, "-x"), 10, 1, z)
    c.put(facing(M.MUG_ID, "-z"), 6, 1, 13), c.put(facing(M.MUG_ID, "-z"), 10, 1, 13)
    for x, z in ((2, 9), (2, 13), (11, 9), (11, 13)):
        c.box(BLUE, x, 1, z, x, 5, z), c.put(GLOW, x, 6, z)
    c.put(facing(M.PILE_ID, "-z"), 6, 1, 4), c.put(LAMP, 1, 1, 4), c.put(LAMP, 12, 1, 4)
    heaps = [(14, 16, 6), (15, 16, 5), (14, 15, 5), (15, 15, 4), (14, 14, 4), (15, 14, 3), (14, 13, 3), (15, 13, 2), (14, 12, 2), (15, 12, 2), (14, 11, 1), (15, 11, 1), (22, 16, 6), (22, 15, 5),
             (22, 14, 4), (22, 13, 2), (22, 12, 2), (22, 11, 1)]
    bed(c, 16, 10, 6, 7, ICE, [mc("purple_wool"), mc("magenta_wool"), WHITE], heaps)
    for x in (16, 21):                                                        # a canopy at the head of the bed
        c.box(BLUE, x, 1, 16, x, 8, 16)
    c.box(mc("purple_wool"), 16, 9, 15, 21, 9, 16), c.box(SNOW, 17, 10, 15, 20, 10, 16), c.box(GLOW, 18, 11, 16, 19, 11, 16)
    c.put(SIGN, 22, 1, 0)
    m = {"sleep": (19, 2, 12.9), "sit": (19, 2, 11.6), "beside": (18.4, 1, 7.4),
         "stroll": [(20.6, 1, 5.4), (20.4, 1, 1.4), (11, 1, 1.25), (1.7, 1, 1.4), (1.7, 1, 2.7), (14.2, 1, 2.75), (15.8, 1, 4.6)],
         "admire": [(15.6, 1, 7.2), (15.4, 1, 5.6), (16.6, 1, 4.4), (18.6, 1, 3.8), (20.6, 1, 4.6), (21.4, 1, 7)]}
    return lodge("lodge3", "Grand Ice Lodge", 0, (23, 17), c, "A palace of ice with towers, a great hall and a bed fit for the biggest yeti of all.", m, (4.5, 1, 6.6), 3,
                 high=15, town=[{"k": "puff", "id": M.P_GLOW, "at": (7, 14.2, 11), "every": 12, "rgb": [1, .85, .3]}, {"k": "puff", "id": M.P_EMBER, "at": (8, 1.9, 15.4), "every": 14}])


# ================================================================ food
def snack(key, name, stars, price, ticket, fun, size, c, says, nodes, links, orders, eats, treats, **more):
    names = list(nodes)
    num = {n: i for i, n in enumerate(names)}
    t = thing(key, name, "food", price, size, c.boxes(), says, icon=M.icon(key), brain="snack", zone="winter", stars=stars, ticket=ticket, fun=fun, food=True, enter=(size[0] // 2, -1),
              nodes=[list(map(float, nodes[n])) for n in names], links=[[num[a], num[b]] for a, b in links], orders=[num[n] for n in orders],
              eats=[dict(e, n=num[e["n"]]) for e in eats], treats=treats, cap=len(eats), says_key="eat", **more)
    bad = MM.walk_check(t)
    assert not bad, "\n".join(bad[:12])
    return t


def cocoa_cabin():
    c = MM.Canvas(9, 9)
    c.box(SNOW, 0, 0, 0, 8, 0, 8), c.box(PLANK, 1, 0, 4, 7, 0, 8), c.box(mc("spruce_planks"), 3, 0, 0, 5, 0, 3)
    for y in (1, 2, 3):
        c.box(log(LOG, "x"), 1, y, 8, 7, y, 8), c.box(log(LOG, "z"), 1, y, 5, 1, y, 7), c.box(log(LOG, "z"), 7, y, 5, 7, y, 7)
    for x in (1, 7):
        c.box(STRIP, x, 1, 4, x, 3, 4), c.box(STRIP, x, 1, 8, x, 3, 8), c.put(YELLOW, x, 2, 6)
    for x in range(2, 7):
        c.put(facing(M.COCOA_BAR, "-z") if x in (3, 5) else PLANK, x, 1, 4)
    c.box(SNOW, 1, 4, 4, 7, 4, 8)
    for x in range(1, 8):
        c.put(mc("red_wool") if x % 2 else WHITE, x, 4, 3)
    CUP, CREAM, CHOC = mc("red_concrete"), mc("white_wool"), mc("brown_concrete")       # the giant mug on the roof
    c.box(CUP, 2, 5, 5, 5, 7, 8), c.box(CHOC, 3, 7, 6, 4, 7, 7), c.cut(2, 8, 5, 5, 8, 8)
    c.put(mc("white_concrete"), 3, 6, 5), c.put(mc("white_concrete"), 4, 6, 5)
    c.put(CUP, 6, 7, 6), c.put(CUP, 7, 7, 6), c.put(CUP, 7, 6, 6), c.put(CUP, 7, 5, 6), c.put(CUP, 6, 5, 6)
    c.put(CREAM, 3, 8, 6), c.put(mc("pink_wool"), 4, 8, 7), c.put(CREAM, 4, 8, 6)
    c.put(facing(M.SEAT_ID, "+x"), 0, 1, 2), c.put(facing(M.SEAT_ID, "-x"), 8, 1, 2)
    c.put(facing(M.MUG_ID, "-z"), 0, 1, 1), c.put(facing(M.MUG_ID, "-z"), 8, 1, 1)
    c.put(LAMP, 0, 1, 3), c.put(LAMP, 8, 1, 3), c.put(SIGN, 0, 1, 0)
    nodes = {"in": (4.5, 1, .5), "mid": (4.5, 1, 1.9), "o0": (3.5, 1, 3.45), "o1": (5.5, 1, 3.45), "e0": (1.6, 1, 2.5), "e1": (7.4, 1, 2.5), "e2": (2.4, 1, 1), "e3": (6.6, 1, 1)}
    links = [("in", "mid"), ("mid", "o0"), ("mid", "o1"), ("mid", "e0"), ("mid", "e1"), ("in", "e2"), ("in", "e3"), ("mid", "e2"), ("mid", "e3")]
    eats = [{"n": "e0", "sit": [.62, 1.54, 2.5], "yaw": -90}, {"n": "e1", "sit": [8.38, 1.54, 2.5], "yaw": 90}, {"n": "e2", "yaw": 140}, {"n": "e3", "yaw": 220}]
    return snack("cocoa_cabin", "Cocoa Cabin", 0, 80, 2, 4, (9, 9), c, "Hot cocoa out of a giant mug! Marshmallows, rainbow cream or a tiny snowman on top?", nodes, links, ["o0", "o1"], eats,
                 M.COCOA, counter=M.COCOA_BAR, menu="cocoa", high=9, time=(4, 7), mobs=[{"id": M.PENGUIN, "at": (4.5, 1, 5.6), "yaw": 180, "props": {"park:look": 3}}],
                 town=[{"k": "puff", "id": M.P_STEAM, "at": (4, 8.9, 7), "every": 12}], lines="cocoa")


def snow_cone():
    c = MM.Canvas(9, 9)
    c.box(SNOW, 0, 0, 0, 8, 0, 8)
    c.box(mc("light_blue_concrete"), 3, 0, 0, 5, 0, 3)
    for x in range(2, 7):                                                     # the ice bar
        c.put(facing(M.CONE_BAR, "-z") if x in (3, 5) else ICE, x, 1, 4)
    c.box(ICE, 1, 1, 4, 1, 4, 4), c.box(ICE, 7, 1, 4, 7, 4, 4), c.put(LAMP, 1, 5, 4), c.put(LAMP, 7, 5, 4)
    # Scoops' own snow pile: a heap with coloured spots
    c.ball(lambda x, y, z: [SNOW, SNOW, SNOW, mc("pink_wool"), SNOW, SKY][int(MM.speck(x, y, z, 6) * 6)], 1.4, 1, 7.4, 2.1, 2.6)
    # the giant cone
    CONE = mc("orange_terracotta")
    for y, r in ((1, .5), (2, .5), (3, 1.0), (4, 1.5)):
        c.disc(CONE if y % 2 else mc("yellow_terracotta"), 6, y, 6, r)
    col = [mc("red_wool"), mc("yellow_wool"), mc("light_blue_wool")]
    c.ball(lambda x, y, z: col[0 if x + z < 11 else 1 if x + z < 14 else 2], 6, 6.6, 6, 2.3, 2.2)
    c.cut(4, 5, 4, 8, 5, 4)
    c.put(WHITE, 6, 9, 6)
    c.put(SIGN, 0, 1, 0), c.put(ICE, 0, 1, 2), c.put(ICE, 8, 1, 2)
    nodes = {"in": (4.5, 1, .5), "mid": (4.5, 1, 1.9), "o0": (3.5, 1, 3.45), "o1": (5.5, 1, 3.45), "e0": (1.7, 1, 2.6), "e1": (7.3, 1, 2.6), "e2": (2.2, 1, 1.1), "e3": (6.8, 1, 1.1)}
    links = [("in", "mid"), ("mid", "o0"), ("mid", "o1"), ("mid", "e0"), ("mid", "e1"), ("in", "e2"), ("in", "e3"), ("mid", "e2"), ("mid", "e3")]
    eats = [{"n": "e0", "yaw": -110}, {"n": "e1", "yaw": 110}, {"n": "e2", "yaw": 200}, {"n": "e3", "yaw": 160}]
    return snack("snow_cone", "Snow Cone Yeti", 2, 350, 4, 7, (9, 9), c, "Scoops the little yeti digs cones out of his own snow pile. Blue ones make your breath sparkle!", nodes, links, ["o0", "o1"], eats,
                 M.CONES, counter=M.CONE_BAR, high=10, time=(4, 7), mobs=[{"id": M.SCOOPS, "at": (4.3, 1, 5.9), "yaw": 180}], lines="cone")


def pancakes():
    c = MM.Canvas(11, 11)
    c.box(SNOW, 0, 0, 0, 10, 0, 10), c.box(mc("white_concrete"), 2, 0, 5, 8, 0, 10)
    for x in range(4, 7):
        for z in range(0, 5):
            c.put([mc("purple_concrete"), mc("white_concrete")][(x + z) % 2], x, 0, z)
    for x in range(2, 9):                                                     # the counter; Grandma flips behind it, under the open sky
        c.put(facing(M.PANCAKE_BAR, "-z") if x in (4, 6) else PLANK, x, 1, 5)
    c.box(PLANK, 2, 1, 8, 8, 3, 10), c.cut(3, 1, 8, 7, 3, 9)                  # her kitchen, its roof a stack of pancakes
    c.box(YELLOW, 4, 2, 10, 6, 2, 10), c.put(YELLOW, 2, 2, 9), c.put(YELLOW, 8, 2, 9)
    c.put(facing(mc("smoker"), "-z"), 3, 1, 9), c.put(mc("barrel"), 7, 1, 9)
    A, B, SYR = mc("yellow_terracotta"), mc("orange_terracotta"), mc("brown_terracotta")
    for y, dx in ((4, 0), (5, 0), (6, 0), (7, 0)):
        c.disc(A if y % 2 else B, 5 + dx, y, 8, 3.2)
    c.disc(SYR, 5, 8, 8, 2.3), c.put(SYR, 3, 7, 6), c.put(SYR, 3, 6, 6), c.put(SYR, 5, 7, 5), c.put(SYR, 5, 6, 5), c.put(SYR, 5, 5, 5), c.put(SYR, 7, 7, 6), c.put(SYR, 8, 7, 8), c.put(SYR, 8, 6, 8)
    c.box(mc("yellow_wool"), 4, 9, 8, 5, 9, 9)
    c.cut(2, 4, 4, 8, 9, 6)
    for x, z in ((1, 3), (9, 3), (1, 1), (9, 1)):                             # stools and tables
        c.put(facing(M.SEAT_ID, "+x" if x == 1 else "-x"), x, 1, z)
    for x in (0, 10):
        c.put(facing(M.MUG_ID, "-z"), x, 1, 2), c.put(LAMP, x, 1, 4)
    c.put(SIGN, 0, 1, 0)
    nodes = {"in": (5.5, 1, .5), "mid": (5.5, 1, 2.4), "o0": (4.5, 1, 4.45), "o1": (6.5, 1, 4.45), "e0": (2.4, 1, 3.5), "e1": (8.6, 1, 3.5), "e2": (2.4, 1, 1.5), "e3": (8.6, 1, 1.5), "e4": (3.6, 1, 2.5), "e5": (7.4, 1, 2.5)}
    links = [("in", "mid"), ("mid", "o0"), ("mid", "o1")] + [("mid", f"e{i}") for i in range(6)]
    eats = [{"n": f"e{i}", "sit": [1.6 if i % 2 == 0 else 9.4, 1.54, 3.5 if i < 2 else 1.5], "yaw": -90 if i % 2 == 0 else 90} for i in range(4)] + [{"n": "e4", "yaw": 0}, {"n": "e5", "yaw": 0}]
    return snack("pancakes", "Grandma Penguin's Pancakes", 3, 1000, 6, 12, (11, 11), c, "Grandma flips them much too high. Look out below... flop, on her head again!", nodes, links, ["o0", "o1"], eats,
                 [M.PANCAKES], counter=M.PANCAKE_BAR, high=10, time=(5, 8), mobs=[{"id": M.PENGUIN, "at": (5.5, 1, 6.6), "yaw": 180, "props": {"park:look": 1}}], lines="pancake")


# ================================================================ decorations
def decor(key, name, stars, price, beauty, size, c, says, **more):
    return thing(key, name, "decor", price, size, c.boxes(), says, icon=M.icon(key), zone="winter", stars=stars, beauty=beauty, enter=(size[0] // 2, -1), **more)


def singing_pine():
    c = MM.Canvas(7, 7)
    c.box(SNOW, 0, 0, 0, 6, 0, 6)
    c.box(LOG, 3, 1, 3, 3, 2, 3)
    cells = M.pine_cells()
    for (x, y, z) in cells:
        c.put(leaves(mc("spruce_leaves")), 3 + x, y, 3 + z)
        if (x, y + 1, z) not in cells and MM.speck(x, y, z, 2) < .5:
            c.put(SNOW, 3 + x, y, 3 + z)
    for x, z, b in ((1, 1, RED), (5, 1, SKY), (1, 5, mc("yellow_wool")), (5, 5, mc("lime_wool"))):
        c.put(b, x, 1, z)                                                     # presents
    return decor("singing_pine", "Singing Pine", 0, 10, 2, (7, 7), c, "Tap the tree: it lights up and sings a jingle!", high=11, mobs=[{"id": M.LIGHTS, "at": (3.5, 1, 3.5), "yaw": 180}])


def penguin_sign():
    c = MM.Canvas(4, 3)
    c.box(SNOW, 0, 0, 0, 3, 0, 2)
    c.put(SNOW, 1, 1, 2), c.put(facing(M.POST_ID, "-z"), 1, 1, 1), c.put(SNOW, 0, 1, 2), c.put(LAMP, 3, 1, 2)
    return decor("penguin_sign", "Penguin Signpost", 0, 20, 3, (4, 3), c, "It points three ways at once. Everybody gets lost and nobody minds.", high=4,
                 mobs=[{"id": M.PENGUIN, "at": (2.9, 1, 1), "yaw": 180, "props": {"park:look": 0}}])


def campfire():
    c = MM.Canvas(7, 6)
    c.box(SNOW, 0, 0, 0, 6, 0, 5)
    c.disc(mc("spruce_planks"), 3, 0, 3, 1.5)
    c.put(M.FIRE_ID, 3, 1, 3)
    for x, z, f in ((1, 2, "+x"), (1, 4, "+x"), (5, 2, "-x"), (5, 4, "-x")):
        c.put(facing(M.SEAT_ID, f), x, 1, z)
    c.put(LAMP, 3, 1, 5), c.put(SNOW, 0, 1, 5), c.put(SNOW, 6, 1, 5), c.put(SNOW, 1, 1, 5), c.put(facing(M.MUG_ID, "-z"), 5, 1, 5)
    return decor("campfire", "Pretend Campfire", 0, 40, 4, (7, 6), c, "Orange glass and a lantern: it glows, but it is only pretend. Guests sit down for a rest.", high=4, brain="rest", fun=2, cap=4, time=(8, 14),
                 spots=[(1.62, 1.54, 2.5), (1.62, 1.54, 4.5), (5.38, 1.54, 2.5), (5.38, 1.54, 4.5)], pose={"kid": "sit", "big": "sit"}, says_key="rest",
                 town=[{"k": "puff", "id": M.P_EMBER, "at": (3.5, 1.9, 3.5), "every": 8}])


def snow_cannon():
    c = MM.Canvas(5, 5)
    c.box(SNOW, 0, 0, 0, 4, 0, 4), c.box(SNOW, 1, 1, 2, 3, 1, 4), c.box(SNOW, 2, 1, 1, 2, 1, 1), c.box(SNOW, 1, 2, 4, 3, 2, 4), c.put(SNOW, 2, 3, 4)
    c.put(facing(M.CANNON_ID, "-z"), 2, 2, 2), c.put(SNOW, 0, 1, 4), c.put(SNOW, 4, 1, 4), c.put(SNOW, 4, 1, 3)
    return decor("snow_cannon", "Snow Cannon", 1, 150, 5, (5, 5), c, "Pfff! It puffs soft drifting snow over the valley, all day long.", high=5,
                 town=[{"k": "puff", "id": M.P_DRIFT, "at": (2.5, 3.1, 1.9), "every": 9, "dir": [0, -.9], "sound": ["random.fizz", .12, .6, 5]}])


def ice_dragon():
    c = MM.Canvas(9, 7)
    c.box(SNOW, 0, 0, 0, 8, 0, 6), c.box(SNOW, 1, 1, 2, 7, 1, 4), c.put(SNOW, 1, 1, 5), c.put(SNOW, 6, 1, 5)
    GLASS = mc("light_blue_stained_glass")
    for x, z in ((3, 2), (3, 4), (6, 2), (6, 4)):                             # legs with blue feet, a fat body with a pale belly
        c.put(BLUE, x, 1, z), c.put(ICE, x, 2, z)
    c.box(ICE, 3, 3, 2, 6, 4, 4), c.box(ICE, 4, 5, 2, 6, 5, 4), c.box(SNOW, 4, 3, 2, 5, 3, 4), c.box(SNOW, 2, 3, 3, 2, 4, 3)
    c.put(ICE, 7, 4, 3), c.put(ICE, 7, 3, 3), c.put(ICE, 8, 3, 3), c.put(ICE, 8, 4, 3), c.put(BLUE, 8, 5, 3)          # the tail curls up
    c.box(ICE, 2, 5, 3, 3, 6, 3), c.put(ICE, 2, 4, 3)                         # the neck
    c.box(ICE, 1, 7, 1, 3, 8, 3), c.box(SNOW, 1, 7, 0, 3, 7, 0), c.put(BLUE, 2, 7, 0)                                 # the head, its snout toward you with a blue nose
    c.put(mc("black_concrete"), 1, 8, 1), c.put(mc("black_concrete"), 3, 8, 1)                                       # eyes
    c.put(BLUE, 1, 9, 3), c.put(BLUE, 3, 9, 3), c.put(BLUE, 1, 10, 3), c.put(BLUE, 3, 10, 3)                          # horns
    for x, y in ((4, 6), (6, 6)):                                             # spikes down its back
        c.put(BLUE, x, y, 3)
    for z in (1, 5):                                                          # wings held up
        c.put(ICE, 5, 5, z), c.box(GLASS, 5, 6, z, 7, 6, z), c.box(GLASS, 6, 7, z, 8, 7, z), c.box(GLASS, 7, 8, z, 8, 8, z), c.put(BLUE, 8, 9, z)
    return decor("ice_dragon", "Ice Dragon Statue", 2, 400, 8, (9, 7), c, "A dragon of ice with a cold. Now and then it sneezes a cloud of snowflakes. Bless you!", high=11,
                 town=[{"k": "sneeze", "id": M.P_FLAKE, "at": (2, 7.4, -.3), "every": 190, "dir": [0, -1]}])


def aurora_arch():
    c = MM.Canvas(15, 5)
    c.box(SNOW, 0, 0, 0, 14, 0, 4), c.box(mc("light_blue_concrete"), 3, 0, 1, 11, 0, 3), c.box(mc("white_concrete"), 3, 0, 2, 11, 0, 2)
    for x in range(15):
        for y in range(1, 8):
            r = math.hypot(x + .5 - 7.5, y + .5 - 1)
            if 4.55 <= r <= 5.75:
                c.box(ICE if (x + y) % 3 else SNOW, x, y, 2, x, y, 2)
                if y <= 2:
                    c.box(SNOW, x, y, 1, x, 1, 3) if y == 1 else None
    for x in (1, 13):
        c.box(BLUE, x, 1, 1, x, 1, 3)
    c.put(LAMP, 0, 1, 0), c.put(LAMP, 14, 1, 0)
    return decor("aurora_arch", "Aurora Arch", 4, 1500, 14, (15, 5), c, "The northern lights, caught in an arch. Walk through and watch the colours ripple!", high=9, walk=[(4, 0, 10, 4)],
                 mobs=[{"id": M.AURORA, "at": (7.5, 1, 2.5), "yaw": 180}])


THINGS = [lodge1(), lodge2(), lodge3(), cocoa_cabin(), snow_cone(), pancakes(), singing_pine(), penguin_sign(), campfire(), snow_cannon(), ice_dragon(), aurora_arch()]


def build(pack):
    M.build(pack)


def table_js():
    out = {"MITTENS": M.MITTENS, "SCOOPS": M.SCOOPS, "PENGUIN": M.PENGUIN, "SNOWMAN": M.SNOWMAN, "BALL": M.BALL, "LIGHTS": M.LIGHTS, "PILE": M.PILE_ID, "DESK": M.DESK_ID,
           "COCOA": M.COCOA, "CONES": M.CONES, "PANCAKES": M.PANCAKES, "NAMES": M.NAMES,
           "P": {"snow": M.P_SNOW, "breath": M.P_BREATH, "shine": M.P_SHINE, "puff": M.P_PUFF, "zzz": M.P_ZZZ, "flake": M.P_FLAKE, "drift": M.P_DRIFT, "glow": M.P_GLOW, "steam": M.P_STEAM, "ember": M.P_EMBER}}
    return "// MADE BY tools/park/things/winter_town.py: names the winter town's scripts need.\nexport const TOWN = " + json.dumps(out, indent=1) + ";\n"
