"""More places to walk into (Foam Party, Bubble Garden, Pirate Playground, Penguin Ice World, Mermaid Grotto,
Undersea Tunnel, Rainbow Castle), more food (Popcorn, Cotton Candy, Smoothies, Donuts) and decorations up to 19 stars.
How a thing is written: tools/park/plan.py. Shapes, models, pictures: tools/park/more_models.py. What moves:
scripts/brains/more.js. Notes: ParkAddon/design/more.md.

A walk-in place (brain "visit") says where guests walk with
    nodes    points of its own squares; node 0 is just inside the entrance
    links    (from, to[, pose[, speed[, one way]]]): straight walks between two nodes, checked by walk_check
    stops    what guests do where: {"n": node, "kid": pose, "big": pose, "yaw": the way to look (left out: ahead)}
    tour     True: the stops one after the other (a tunnel); else a few stops picked by chance
Anything may also have
    friends  mobs of `mobs` that wander: {"mob": which one, "path": points, "speed": blocks a second}
    shows    effects of brains/more.js: {"k": "puff" | "cannon" | "fireworks" | "beam", "at": point, "every": ticks...}
"""
import math

from .. import more_models as M
from ..core_gen import SIGN_ID, SPRINKLER_ID
from ..plan import ADDON_NOW, WATER, facing, ladder, lantern, leaves, log, sign, slab, stairs, thing
from .starter import staff, striped

BRAINS = ["brains/more.js"]


def C(colour):
    return f"minecraft:{colour}_concrete"


def W(colour):
    return f"minecraft:{colour}_wool"


def G(colour=None):
    return f"minecraft:{colour}_stained_glass" if colour else "minecraft:glass"


QUARTZ, PILLAR, LIGHT, FENCE = "minecraft:smooth_quartz", "minecraft:quartz_pillar", "minecraft:sea_lantern", "minecraft:birch_fence"
STONE, MOSS, GOLD = "minecraft:smooth_sandstone", "minecraft:moss_block", M.GOLD_ID
SNOW, ICE, BLUE_ICE = "minecraft:snow", "minecraft:packed_ice", "minecraft:blue_ice"
SIGN = facing(SIGN_ID, "-z")
RAINBOW = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple"]


def place(key, name, stars, price, ticket, fun, size, cv, says, nodes, links, stops, **more):
    """A walk-in place, checked: its paths are free and its water is shut in. nodes: {name: point}, the first one is
    just inside the entrance; links and stops use the names."""
    names = list(nodes)
    num = {n: i for i, n in enumerate(names)}
    t = thing(key, name, "rides", price, size, cv.boxes(), says, icon=M.icon(key), brain="visit", stars=stars, ticket=ticket,
              fun=fun, nodes=[list(map(float, nodes[n])) for n in names], links=[[num[a], num[b], *rest] for a, b, *rest in links],
              stops=[dict(s, n=num[s["n"]]) for s in stops], **more)
    bad = M.walk_check(t) + M.water_check(t)
    assert not bad, "\n".join(bad[:12])
    assert 1 <= t["cap"] <= len(stops), key
    return t


def stop(n, kid="happy", big="happy", **more):
    return {"n": n, "kid": kid, "big": big, **more}


def chain(*names):
    return [(a, b) for a, b in zip(names, names[1:])]


# ================================================================ 1 star: the Foam Party (9 x 9)
def foam_party():
    c = M.Canvas(9, 9)
    pastel = ["white", "pink", "light_blue"]
    for x in range(9):
        for z in range(9):
            c.put(C(pastel[(x + z) % 3]), x, 0, z)
    c.box(C("light_blue"), 0, 1, 8, 8, 4, 8)                                  # the back wall with bubbles on it
    for x, y in ((1, 2), (2, 4), (4, 4), (6, 3), (7, 1), (1, 4), (3, 1), (7, 4)):
        c.put(C("white"), x, y, 8)
    for x, y in ((0, 3), (5, 4), (8, 2), (2, 2)):
        c.put(C("pink"), x, y, 8)
    c.box(C("purple"), 3, 1, 7, 5, 1, 7)                                      # the cannon's stage
    c.put(facing(M.CANNON_ID, "-z"), 4, 2, 7)
    foam = [W("white"), W("white"), W("white"), W("pink"), W("light_blue")]
    for side in (0, 8):                                                       # heaps of foam round the floor
        for z, h in enumerate((2, 3, 1, 2, 3, 2, 1, 3)):
            for y in range(1, h + 1):
                c.put(foam[int(M.speck(side, y, z, 5) * 5)], side, y, z)
    for x, h in ((1, 2), (2, 1), (6, 1), (7, 2)):
        for y in range(1, h + 1):
            c.put(foam[int(M.speck(x, y, 0, 9) * 5)], x, y, 0)
    c.put(W("white"), 1, 1, 7), c.put(W("pink"), 7, 1, 7), c.put(W("white"), 7, 2, 7)
    c.box(W("white"), 0, 5, 8, 8, 5, 8), c.put(W("pink"), 2, 5, 8), c.put(W("light_blue"), 6, 5, 8)
    c.put(LIGHT, 0, 4, 1), c.put(LIGHT, 8, 4, 1)
    c.put(SIGN, 2, 2, 0)
    for x, z in ((2, 2), (6, 3), (3, 5), (1, 4), (5, 1), (7, 5)):
        c.put("minecraft:white_carpet", x, 1, z)
    nodes = {"in": (4.5, 1, 0.5), "mid": (4.5, 1, 3.6)}
    spots = [(2.4, 1, 2.4), (6.6, 1, 2.4), (1.6, 1, 4), (7.4, 1, 4), (2.6, 1, 5.7), (6.4, 1, 5.7), (4.5, 1, 5.6), (3.2, 1, 3.9), (5.9, 1, 4)]
    links = chain("in", "mid")
    stops = []
    for i, p in enumerate(spots):
        nodes[f"s{i}"] = p
        links.append(("mid", f"s{i}"))
        stops.append(stop(f"s{i}", "splash", "splash" if i % 2 else "happy"))
    return place("foam_party", "Foam Party", 1, 450, 2, 8, (9, 9), c,
                 "A foam cannon blows heaps of soft white foam. Everybody dances in it!", nodes, links, stops,
                 high=6, cap=8, time=(10, 16),
                 shows=[{"k": "cannon", "id": M.P_FOAM, "at": (4.5, 2.9, 6.4), "every": 7, "on": [70, 130],
                         "sound": ["random.fizz", 0.25, 1.5]},
                        {"k": "puff", "id": M.P_FALL, "at": (4.5, 5, 3.5), "every": 14}])


# ================================================================ 2 stars: the Bubble Garden (11 x 11)
def bubble_garden():
    c = M.Canvas(11, 11)
    c.box(MOSS, 0, 0, 0, 10, 0, 10)
    c.box(STONE, 4, 0, 0, 6, 0, 3)
    c.box(STONE, 3, 0, 3, 7, 0, 7)
    c.box(C("pink"), 4, 0, 4, 6, 0, 6)
    c.put(M.MACHINE_ID, 5, 1, 5)
    # giant glass bubbles on white stems
    for cx, cz, r, y, col in ((2, 8, 2.3, 5, "light_blue"), (8, 9, 1.8, 4, "pink"), (1, 2, 1.5, 4, "yellow"), (9, 3, 1.5, 5, "purple")):
        c.box(PILLAR, cx, 0, cz, cx, y - 2, cz)
        c.ball(G(col), cx, y, cz, r)
        c.put(LIGHT, cx, y, cz)
    c.put(G("light_blue"), 5, 1, 9), c.put(G("lime"), 9, 1, 6), c.put(G("pink"), 1, 1, 5), c.put(G("white"), 4, 1, 9), c.put(G("white"), 4, 2, 9)
    kinds = ["poppy", "dandelion", "cornflower", "allium", "azure_bluet", "oxeye_daisy", "pink_tulip"]
    for x in range(11):
        for z in range(11):
            if c.c.get((x, 0, z)) == MOSS and (x, 1, z) not in c.c and M.speck(x, 0, z, 3) < 0.45:
                c.put(f"minecraft:{kinds[int(M.speck(x, 1, z, 4) * 7)]}", x, 1, z)
    c.put(SIGN, 3, 1, 0)
    ring = [(3.5, 3.5), (5.5, 3.5), (7.5, 3.5), (7.5, 5.5), (7.5, 7.5), (5.5, 7.5), (3.5, 7.5), (3.5, 5.5)]
    nodes = {"in": (5.5, 1, 0.5), **{f"r{i}": (x, 1, z) for i, (x, z) in enumerate(ring)}}
    links = [("in", "r1")] + [(f"r{i}", f"r{(i + 1) % 8}") for i in range(8)]
    stops = [stop(f"r{i}", "splash" if i % 3 == 0 else "happy", "look" if i % 2 else "happy", mid=True) for i in range(8)]
    return place("bubble_garden", "Bubble Garden", 2, 800, 3, 10, (11, 11), c,
                 "A garden of flowers and giant glass bubbles. A machine blows real ones. Catch them!", nodes, links, stops,
                 high=8, cap=7, time=(12, 18),
                 shows=[{"k": "puff", "id": M.P_SOAP, "at": (5.5, 2.4, 5.5), "every": 5, "sound": ["bubble.pop", 0.35, 1.2, 24]},
                        {"k": "puff", "id": M.P_SOAP, "at": (2.5, 2.2, 5), "every": 23}, {"k": "puff", "id": M.P_SOAP, "at": (8.5, 2.2, 7), "every": 29}])


# ================================================================ 7 stars: the Pirate Playground (17 x 15)
def pirate_playground():
    c = M.Canvas(17, 15)
    dark, wood, deck = "minecraft:dark_oak_planks", "minecraft:spruce_planks", "minecraft:birch_planks"
    c.box(C("light_blue"), 0, -1, 0, 16, -1, 14)
    c.box(STONE, 0, 0, 0, 16, 0, 14)
    c.box(WATER, 1, 0, 1, 15, 0, 13)
    # the hull: the bow at the left, the stern at the right, 5 squares wide
    half = {2: 0, 3: 1, **{x: 2 for x in range(4, 15)}}
    for x, h in half.items():
        for z in range(8 - h, 9 + h):
            edge = abs(z - 8) == h or x in (2, 14)
            c.put(dark, x, 0, z), c.put(wood, x, 1, z)
            c.put(wood if edge else deck, x, 2, z)
            if edge:
                c.put(C("red"), x, 3, z)
    c.put(dark, 2, 4, 8), c.put(wood, 3, 4, 8)
    c.put(log("minecraft:dark_oak_log", "x"), 1, 5, 8), c.put(log("minecraft:dark_oak_log", "x"), 0, 5, 8), c.put(dark, 2, 5, 8)
    for x in (5, 8, 11):                                                       # round windows with gold rims
        c.put(C("yellow"), x, 1, 6), c.put(C("yellow"), x, 1, 10)
    # the high deck at the stern with a rail, two steps up to it
    c.box(wood, 11, 3, 6, 14, 3, 10), c.box(deck, 11, 4, 6, 14, 4, 10)
    c.cut(11, 4, 8, 11, 4, 8), c.cut(11, 3, 8, 11, 3, 8)
    c.put(wood, 11, 3, 8)
    c.put(stairs("minecraft:birch_stairs", "+x"), 10, 3, 8), c.put(stairs("minecraft:birch_stairs", "+x"), 11, 4, 8)
    for x in range(11, 15):
        c.put(C("red"), x, 5, 6), c.put(C("red"), x, 5, 10)
    for z in range(6, 11):
        c.put(C("red"), 14, 5, z)
    c.put(C("yellow"), 14, 6, 6), c.put(C("yellow"), 14, 6, 10)
    c.put(lantern(), 14, 7, 6), c.put(lantern(), 14, 7, 10)
    c.put(G("yellow"), 14, 3, 7), c.put(G("yellow"), 14, 3, 9), c.put(G("yellow"), 12, 3, 6), c.put(G("yellow"), 12, 3, 10)
    # masts, stripy sails, a pirate flag with a smile
    c.box("minecraft:dark_oak_log", 8, 3, 8, 8, 14, 8), c.box("minecraft:dark_oak_log", 4, 3, 8, 4, 10, 8)
    for y in range(7, 12):
        for x in range(6, 11):
            c.put(W("red" if y % 2 else "white"), x, y, 7)
    c.box(log("minecraft:dark_oak_log", "x"), 5, 12, 8, 11, 12, 8)
    for y in range(6, 9):
        for x in range(3, 6):
            c.put(W("white" if y % 2 else "red"), x, y, 7)
    c.box(log("minecraft:dark_oak_log", "x"), 2, 9, 8, 6, 9, 8)
    c.picture(["XXXXXXX", "XXWXWXX", "XXXXXXX", "XWXXXWX", "XXWWWXX"], {"X": W("black"), "W": W("white")}, 9, 17, 8)
    c.box("minecraft:dark_oak_log", 8, 15, 8, 8, 17, 8)
    # the gangplank from the edge up to the deck
    c.box(deck, 7, 0, 1, 9, 0, 2)
    c.box(deck, 7, 1, 3, 9, 1, 5), c.box(deck, 7, 2, 4, 9, 2, 5)
    c.box(stairs("minecraft:birch_stairs", "+z"), 7, 1, 3, 9, 1, 3), c.box(stairs("minecraft:birch_stairs", "+z"), 7, 2, 4, 9, 2, 4)
    c.cut(7, 3, 6, 9, 3, 6)
    # the yellow slide from the high deck into the water
    c.cut(13, 5, 6, 13, 5, 6)
    for k, (z, y) in enumerate(((5, 4), (4, 3), (3, 2), (2, 1))):
        c.put(stairs("minecraft:bamboo_stairs", "+z"), 13, y, z)
        for x in (12, 14):
            c.box(C("yellow"), x, max(1, y - 1), z, x, y + 1, z)
            if y - 1 > 1:
                c.put(C("orange"), x, y - 1, z)
        if y > 1:
            c.put(C("orange"), 13, y - 1, z)
    # treasure island
    c.box(STONE, 1, 0, 11, 4, 0, 13)
    c.box("minecraft:jungle_log", 2, 1, 12, 2, 5, 12)
    for x, z in ((0, 12), (1, 12), (3, 12), (4, 12), (2, 10), (2, 11), (2, 13), (2, 14), (1, 11), (3, 11), (1, 13), (3, 13)):
        c.put(leaves(), x, 6, z)
    c.put(leaves(), 2, 7, 12), c.put(leaves(), 0, 5, 12), c.put(leaves(), 4, 5, 12)
    c.put("minecraft:barrel", 4, 1, 13), c.put(GOLD, 3, 1, 13)
    c.put(SIGN, 6, 1, 0)
    nodes = {"in": (8.5, 1, 0.5), "foot": (8.5, 1, 2.4), "up": (8.5, 3, 4.5), "deck": (8.5, 3, 7.35),
             "deckf": (9.6, 3, 7.4), "bow": (5.4, 3, 7.4), "bowb": (5.4, 3, 9.4), "deckb": (9.4, 3, 9.4),
             "stair": (9.5, 3, 8.5), "poop": (11.6, 5, 8.5), "helm": (13.4, 5, 9.4), "topb": (13.4, 5, 8), "top": (13.5, 5, 5.6),
             "low": (13.5, 1.5, 1.98), "end": (13.5, 0, 1.45),
             "rimr": (11.4, 1, 0.5), "wr": (11.4, 0, 1.45), "r0": (15.5, 0, 1.45), "r1": (15.5, 0, 3), "r2": (15.5, 0, 5.4),
             "riml": (4.5, 1, 0.5), "wl": (4.5, 0, 1.6), "l1": (2.5, 0, 2.5), "l2": (5.4, 0, 3.4), "l3": (3.2, 0, 4.6)}
    links = chain("in", "foot", "up", "deck", "bow", "bowb", "deckb", "stair", "deckf", "deck") + chain("stair", "poop", "helm", "topb", "top") + \
        [("top", "low", "slide", 3.4, 1), ("low", "end", "splash", 2.0, 1)] + \
        chain("end", "wr", "rimr", "in", "riml", "wl", "l1", "l3") + [("wl", "l2")] + chain("end", "r0", "r1", "r2")
    stops = [stop("l1", "splash", "splash"), stop("l2", "splash", "happy"), stop("l3", "splash", "splash"),
             stop("r1", "splash", "splash"), stop("r2", "splash", "happy"), stop("wr", "splash", "splash"),
             stop("bow", "point", "look", yaw=90), stop("bowb", "happy", "point", yaw=90), stop("deckb", "happy", "look", yaw=0),
             stop("helm", "point", "point", yaw=-90), stop("end", "splash", "splash", yaw=180), stop("deckf", "happy", "look", yaw=180)]
    return place("pirate_playground", "Pirate Playground", 7, 6000, 7, 24, (17, 15), c,
                 "Ahoy! A pirate ship in a splashy pool. Climb aboard, steer it, and slide off into the water!", nodes, links, stops,
                 high=17, cap=10, time=(16, 24), says_key="ride", visits=[3, 5],
                 shows=[{"k": "puff", "id": "park:splash", "at": (13.5, 0.9, 1.5), "every": 60},
                        {"k": "puff", "id": "park:fountain", "at": (2.5, 3, 7.5), "every": 12}])


# ================================================================ 9 stars: Penguin Ice World (21 x 19)
def ice_world():
    c = M.Canvas(21, 19)
    c.box(SNOW, 0, 0, 0, 20, 0, 18)
    for x in range(21):                                                        # the skating rink
        for z in range(19):
            q = ((x - 12.5) / 7) ** 2 + ((z - 5) / 3.9) ** 2
            if q <= 1:
                c.put(ICE if q < 0.72 else BLUE_ICE, x, 0, z)
    c.box(C("light_blue"), 9, 0, 0, 11, 0, 1)

    def peak(cx, cz, h, r):
        for y in range(1, h + 1):
            c.disc(SNOW if y > h * 0.72 else (ICE if (y + cx) % 3 else BLUE_ICE), cx, y, cz, r * (1 - (y - 1) / h) + 0.2)
    for p in ((2, 16, 12, 2.8), (6, 17, 7, 1.7), (18, 16, 10, 2.6), (19, 11, 5, 1.6), (1, 11, 6, 1.7)):
        peak(*p)
    # the igloo: rows of snow bricks with ice between, a tunnel in front
    ix, iz = 12, 13
    for x in range(21):
        for z in range(19):
            for y in range(1, 6):
                r = math.sqrt((x - ix) ** 2 + (z - iz) ** 2 + (y - 0.5) ** 2 * 0.95)
                if 3.5 < r <= 4.5:
                    brick = y % 2 == 0 and (x + z) % 3 == 0 or y % 2 and (x + z) % 3 == 1
                    c.put(C("light_blue") if brick else SNOW, x, y, z)
                elif r <= 3.5:
                    c.cut(x, y, z, x, y, z)
                    c.put(C("white"), x, 0, z)
    for z in (8, 9):
        c.box(SNOW, 10, 1, z, 14, 4, z)
        c.put(ICE, 10, 4, z), c.put(ICE, 14, 4, z)
    c.cut(11, 1, 8, 13, 3, 10)
    c.put(LIGHT, 12, 4, 8)
    c.box(C("white"), 11, 0, 8, 13, 0, 10)
    c.put(LIGHT, 12, 4, 13), c.put(LIGHT, 9, 0, 13), c.put(LIGHT, 15, 0, 13)
    c.put(BLUE_ICE, 12, 1, 13)                                                 # a little ice table
    # a giant penguin
    px, pz = 3, 5
    X, Wh, O, Y = C("black"), C("white"), C("orange"), C("red")
    c.box(X, 1, 2, 4, 5, 5, 7), c.box(X, 2, 6, 4, 4, 8, 6), c.box(X, 2, 2, 8, 4, 2, 8)
    c.cut(1, 5, 4, 1, 5, 4), c.cut(5, 5, 4, 5, 5, 4)
    c.box(Wh, 2, 2, 4, 4, 5, 4), c.box(Wh, 2, 7, 4, 4, 7, 4), c.box(Wh, 2, 6, 4, 4, 6, 4)
    c.put(X, 2, 7, 4), c.put(X, 4, 7, 4), c.put(Wh, 3, 8, 4), c.put(X, 3, 8, 4)
    c.put(O, 3, 6, 3), c.put(O, 3, 6, 4)
    c.box(Y, 1, 5, 4, 5, 5, 7), c.box(Y, 1, 5, 3, 5, 5, 3), c.put(Y, 4, 4, 3)
    c.cut(1, 5, 3, 1, 5, 3), c.cut(5, 5, 3, 5, 5, 3)
    c.box(X, 0, 2, 5, 0, 4, 6), c.box(X, 6, 2, 5, 6, 4, 6)
    c.box(X, 1, 1, 4, 5, 1, 7), c.box(O, 1, 1, 3, 2, 1, 3), c.box(O, 4, 1, 3, 5, 1, 3), c.put(Wh, 3, 1, 4)
    # the way in: an arch of ice
    for x in (8, 12):
        c.box(ICE, x, 1, 0, x, 4, 0)
        c.put(SNOW, x, 6, 0)
    c.box(ICE, 8, 5, 0, 12, 5, 0), c.box(SNOW, 9, 6, 0, 11, 6, 0)
    c.put(BLUE_ICE, 9, 4, 0), c.put(BLUE_ICE, 11, 4, 0)
    c.put(SIGN, 7, 1, 0)
    for x, z in ((15, 0), (18, 1), (20, 7), (7, 9), (17, 10)):
        c.box(SNOW, x, 1, z, x, 1, z)
    nodes = {"in": (10.5, 1, 0.5), "gate": (10.5, 1, 2.0),
             "a": (8.4, 1, 3.2), "b": (7.7, 1, 5.5), "c": (9.6, 1, 7.4), "d": (12.5, 1, 7.6), "e": (15.6, 1, 7.4),
             "f": (18, 1, 5.5), "g": (15.8, 1, 2.8), "m": (12.5, 1, 4.8),
             "door": (12.5, 1, 9.5), "igl": (12.5, 1, 11.4), "i1": (10.4, 1, 12.4), "i2": (14.6, 1, 12.4), "i3": (10.6, 1, 14.6), "i4": (14.4, 1, 14.6)}
    skate = lambda *n: [(a, b, "happy", 3.6) for a, b in zip(n, n[1:])]
    links = [("in", "gate"), ("gate", "a"), ("gate", "g"), ("gate", "m")] + skate("a", "b", "c", "d", "e", "f", "g", "gate") + \
        skate("a", "m", "f") + skate("c", "m", "g") + [("d", "door"), ("door", "igl"), ("igl", "i1"), ("igl", "i2"), ("i1", "i3"), ("i2", "i4")]
    links = [ln for i, ln in enumerate(links) if ln[:2] != ("g", "gate")]
    stops = [stop("a", "point", "look", yaw=90), stop("b", "happy", "point", yaw=90), stop("c"), stop("e", "happy", "look"), stop("f"),
             stop("g"), stop("m"), stop("i1", "look", "happy", yaw=-60), stop("i2", "happy", "look", yaw=60),
             stop("i3", "happy", "eat", yaw=-130), stop("i4", "eat", "happy", yaw=130), stop("d", "happy", "look", yaw=180)]
    pen = lambda x, z, look: {"id": M.PENGUIN, "at": (x, 1, z), "yaw": 180, "props": {"park:look": look}}
    mobs = [pen(14, 1.2, 0), pen(18.6, 3.2, 1), pen(8, 11, 2), pen(17.5, 8.8, 0), pen(5.2, 9.5, 1), pen(3.4, 1.4, 2)]
    friends = [{"mob": 0, "path": [(14, 1, 1.2), (17, 1, 1.6), (17, 1, 2.6), (14, 1, 1.8)], "speed": 0.7},
               {"mob": 1, "path": [(18.8, 1, 3.2), (19.6, 1, 5.6), (19.4, 1, 8.4), (18.9, 1, 5.4)], "speed": 0.8},
               {"mob": 2, "path": [(7.4, 1, 11.2), (6.6, 1, 14), (5, 1, 13), (5.6, 1, 10.6)], "speed": 0.6},
               {"mob": 3, "path": [(17.4, 1, 9.2), (16, 1, 9.2), (15.6, 1, 8.7), (17, 1, 8.6)], "speed": 0.5},
               {"mob": 4, "path": [(5.4, 1, 9.4), (3.4, 1, 9.8), (3.6, 1, 13), (5.6, 1, 11)], "speed": 0.8},
               {"mob": 5, "path": [(3.4, 1, 1.3), (6, 1, 1.6), (6.4, 1, 2.6), (3.6, 1, 2)], "speed": 0.6}]
    return place("ice_world", "Penguin Ice World", 9, 8000, 8, 27, (21, 19), c,
                 "Brrr! Skate on the ice, peek into the igloo and wave at the waddling penguins.", nodes, links, stops,
                 high=13, cap=11, time=(18, 26), says_key="ride", visits=[4, 6], mobs=mobs, friends=friends,
                 shows=[{"k": "puff", "id": M.P_SNOW, "at": (10.5, 12, 8), "every": 8}])


# ================================================================ 12 stars: the Mermaid Grotto (21 x 17)
def mermaid_grotto():
    c = M.Canvas(21, 17)
    rock = ["minecraft:prismarine", "minecraft:prismarine", "minecraft:prismarine_bricks", "minecraft:dark_prismarine", C("cyan"), C("purple")]
    coral = [C("pink"), C("magenta"), C("orange"), C("yellow"), W("pink"), W("orange")]
    pick = lambda x, y, z: rock[int(M.speck(x // 2, y // 2, z // 2, 7) * 6)]
    c.box(STONE, 0, 0, 0, 20, 0, 16)
    cx, cz = 10, 9.2
    c.ball(pick, cx, 0, cz, 10.4, 10.4, 7.9)
    hollow = lambda x, y, z: ((x - cx) / 8.5) ** 2 + (y / 8.2) ** 2 + ((z - cz) / 6.1) ** 2 <= 1
    for k in [k for k in c.c if k[1] >= 1 and hollow(*k)]:
        del c.c[k]
    # coral and lights on the inside of the walls, coral lumps outside
    solid = set(k for k in c.c if k[1] >= 1)
    for x, y, z in sorted(solid):
        inside = any(hollow(x + a, y + b, z + d) for a, b, d in ((1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))
        s = M.speck(x, y, z, 21)
        if inside and s < 0.36:
            c.put(LIGHT if s < 0.07 else coral[int(M.speck(x // 2, y // 2, z // 2, 22) * 6)], x, y, z)
        elif not inside and s < 0.10:
            c.put(coral[int(M.speck(x // 2, y // 3, z // 2, 23) * 6)], x, y, z)
    # the lagoon with a rock for the mermaid
    for x in range(21):
        for z in range(17):
            q = ((x - 10) / 4.6) ** 2 + ((z - 9) / 2.7) ** 2
            if q <= 1.0:
                c.put(LIGHT if (x, z) in ((7, 9), (13, 9), (10, 7)) else C("cyan" if (x + z) % 3 else "light_blue"), x, -1, z)
                c.put(WATER, x, 0, z)
    c.box("minecraft:dark_prismarine", 9, 0, 9, 11, 0, 10), c.put("minecraft:prismarine_bricks", 10, 1, 9), c.put(C("pink"), 11, 1, 10)
    # the waterfall: water behind glass at the back
    c.box(pick(1, 1, 1), 7, 1, 14, 13, 8, 16)
    c.box("minecraft:prismarine_bricks", 7, 0, 14, 13, 0, 16)
    c.box(WATER, 8, 1, 15, 12, 7, 15)
    for x in range(8, 13):
        c.box(G("light_blue") if x % 2 else G(), x, 1, 14, x, 7, 14)
    c.box(C("white"), 8, 8, 14, 12, 8, 14)
    # the way in: a coral arch with a scallop shell on it
    for x in range(21):
        for y in range(1, 9):
            r = math.hypot(x - 10, (y - 2) if y > 2 else 0)
            for z in range(1, 6):
                if r <= 3.4:
                    c.cut(x, y, z, x, y, z)
                elif r <= 5.2 and z <= 3:
                    c.put(coral[int(M.speck(x // 2, y // 2, z, 31) * 6)] if r > 4.3 else C("pink" if (x + y) % 2 else "white"), x, y, z)
    c.box(coral[1], 7, 7, 2, 13, 8, 3)
    for x in range(21):                                                         # (the shell: a fan of pink and white rays)
        for y in range(8, 17):
            r, a = math.hypot(x - 10, y - 7.6), math.degrees(math.atan2(y - 7.6, x - 10))
            ray = int((a - 9) / 18)
            if 9 <= a < 171 and r <= (7.4 if ray % 2 == 0 else 6.6):
                c.put(C("pink") if ray % 2 == 0 else C("white"), x, y, 2)
    c.put(GOLD, 10, 8, 1), c.put(GOLD, 9, 8, 2), c.put(GOLD, 11, 8, 2)
    c.box(C("magenta"), 9, 9, 3, 11, 12, 3)
    # coral trees either side
    for tx, tz, h, col in ((1, 1, 4, "orange"), (3, 0, 3, "yellow"), (19, 1, 5, "magenta"), (17, 0, 3, "orange"), (0, 13, 3, "pink"), (20, 14, 4, "yellow")):
        c.box(C(col), tx, 1, tz, tx, h, tz)
        for a, b in ((1, h), (-1, h - 1)):
            if 0 <= tx + a <= 20:
                c.put(C(col), tx + a, b, tz)
                c.put(C(col), tx + a, b + 1, tz)
    c.put(SIGN, 6, 1, 0)
    nodes = {"in": (10.5, 1, 0.5), "mouth": (10.5, 1, 4.8), "fl": (6.5, 1, 5.4), "l": (4.4, 1, 8), "bl": (5, 1, 11.4), "bbl": (7.4, 1, 12.9),
             "b": (10.5, 1, 13.2), "bbr": (13.6, 1, 12.9), "br": (16, 1, 11.4), "r": (16.6, 1, 8), "fr": (14.5, 1, 5.4)}
    links = chain("in", "mouth", "fl", "l", "bl", "bbl", "b", "bbr", "br", "r", "fr", "mouth")
    stops = [stop(n, k, b, yaw=y) for n, k, b, y in (
        ("mouth", "happy", "look", 0), ("fl", "point", "look", -45), ("l", "look", "point", -90), ("bl", "happy", "look", -120),
        ("bbl", "splash", "happy", -60), ("b", "splash", "happy", 0), ("bbr", "happy", "splash", 60), ("br", "point", "look", 120),
        ("r", "happy", "look", 90), ("fr", "look", "point", 45))]
    return place("mermaid_grotto", "Mermaid Grotto", 12, 11500, 9, 31, (21, 17), c,
                 "A glowing coral cave with a lagoon and a waterfall. The mermaid waves at everybody!", nodes, links, stops,
                 high=16, cap=9, time=(18, 26), says_key="water", visits=[3, 5],
                 mobs=[{"id": M.MERMAID, "at": (10.5, 2, 9.6), "yaw": 180, "props": {}}],
                 shows=[{"k": "puff", "id": M.P_SPARK, "at": (10.5, 4, 9), "every": 9}, {"k": "puff", "id": M.P_SPARK, "at": (5.5, 3.5, 9), "every": 21},
                        {"k": "puff", "id": M.P_SPARK, "at": (15.5, 3.5, 9), "every": 23},
                        {"k": "puff", "id": "park:pour", "at": (9.2, 7, 13.7), "every": 5}, {"k": "puff", "id": "park:pour", "at": (11.8, 7, 13.7), "every": 5}])


# ================================================================ 16 stars: the Undersea Tunnel (21 x 19)
def sea_tunnel():
    c = M.Canvas(21, 19)
    frame, sand = "minecraft:dark_prismarine", STONE
    c.box(sand, 0, 0, 0, 20, 0, 18)
    c.box(G(), 0, 1, 0, 20, 6, 18)
    c.box(WATER, 1, 1, 1, 19, 6, 17)
    for x in (0, 5, 15, 20):                                                   # the tank's frame
        c.box(frame, x, 1, 0, x, 6, 0), c.box(frame, x, 1, 18, x, 6, 18)
    c.box(frame, 10, 1, 18, 10, 6, 18)
    for z in (0, 6, 12, 18):
        c.box(frame, 0, 1, z, 0, 6, z), c.box(frame, 20, 1, z, 20, 6, z)
    for x0, z0, x1, z1 in ((0, 0, 20, 0), (0, 18, 20, 18), (0, 1, 0, 17), (20, 1, 20, 17)):
        c.box(frame, x0, 7, z0, x1, 7, z1), c.box("minecraft:prismarine_bricks", x0, 0, z0, x1, 0, z1)
    # the tunnel: a glass tube, 3 wide, once round the reef in the middle
    walk = set()
    for x0, z0, x1, z1 in ((9, 0, 11, 6), (4, 4, 16, 6), (4, 4, 6, 14), (14, 4, 16, 14), (4, 12, 16, 14)):
        walk |= {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
    near = {(x + a, z + b) for x, z in walk for a in (-1, 0, 1) for b in (-1, 0, 1)} - walk
    for x, z in near:
        if 0 <= x <= 20 and 0 <= z <= 18 and c.c.get((x, 1, z)) != frame:
            c.box(G(), x, 1, z, x, 3, z)
    for x, z in walk | near:                                                   # the roof: glass, a little arch over the middle
        if 1 <= z <= 17:
            c.put(G("light_blue") if (x + z) % 4 == 0 else G(), x, 4, z)
    for x, z in walk:
        c.cut(x, 1, z, x, 3, z)
        mid = (x in (5, 15) and 5 <= z <= 13) or (z in (5, 13) and 5 <= x <= 15) or x == 10 and z < 5
        c.put(LIGHT if mid and (x + z) % 3 == 0 else C("blue" if mid else "light_blue"), x, 0, z)
    # sea plants and coral shapes in the water
    kinds = [("lime", 4), ("green", 5), ("pink", 2), ("orange", 3), ("magenta", 3), ("yellow", 2), ("purple", 3)]
    for x in range(1, 20):
        for z in range(1, 18):
            s = M.speck(x, 0, z, 41)
            if c.c.get((x, 1, z)) == WATER and s < 0.24:
                col, h = kinds[int(M.speck(x, 0, z, 42) * 7)]
                h = 1 if 8 <= x <= 12 and 8 <= z <= 10 else min(4, max(1, h - int(M.speck(x, 0, z, 43) * 2)))   # (fish swim over them)
                for y in range(1, h + 1):
                    if c.c.get((x, y, z)) == WATER:
                        c.put(C(col), x, y, z)
                c.put(LIGHT if s < 0.05 else sand, x, 0, z)
    # the front: a blue wave over the door and a big clownfish on top
    door = C("yellow")
    c.box(door, 8, 1, 0, 8, 4, 0), c.box(door, 12, 1, 0, 12, 4, 0), c.box(door, 8, 4, 0, 12, 5, 0), c.cut(9, 1, 0, 11, 3, 0)
    c.box(door, 8, 6, 0, 12, 6, 0)
    for x in range(21):
        c.put(C("blue"), x, 7, 0)
        c.put(C("light_blue" if x % 4 else "white"), x, 8 if x % 4 in (1, 2) else 7, 0)
    c.picture(["......OOO......", "....OOOOOOO....", "O..OOWOOOWOO...", "OO.OOWOOOWOOOO.", "OOOOWWOOWWOOXOO", "OOOOWWOOWWOOOOO",
               "OO.OOWOOOWOOOO.", "O..OOWOOOWOO...", "......OOO......"],
              {"O": C("orange"), "W": C("white"), "X": C("black")}, 3, 16, 0)
    c.box(C("blue"), 9, 7, 1, 11, 9, 1)                                         # (holds the fish up)
    ring = [("n0", 7.6, 5.5), ("nw", 5.5, 5.5), ("w", 5.5, 9.5), ("sw", 5.5, 13.5), ("s", 10.5, 13.5), ("se", 15.5, 13.5), ("e", 15.5, 9.5), ("ne", 15.5, 5.5), ("n1", 13.4, 5.5)]
    nodes = {"in": (10.5, 1, 0.5), "x": (10.5, 1, 5.5), **{n: (x, 1, z) for n, x, z in ring}}
    links = chain("in", "x", "n0", "nw", "w", "sw", "s", "se", "e", "ne", "n1", "x")
    stops = [stop(n, k, b, yaw=y) for n, k, b, y in (
        ("n0", "point", "look", 0), ("nw", "look", "point", 135), ("w", "happy", "look", 90), ("sw", "point", "look", 45), ("s", "look", "point", 180),
        ("se", "happy", "look", -45), ("e", "point", "happy", 90), ("ne", "look", "look", -135), ("n1", "happy", "point", 0))]
    fish = lambda x, y, z, look: {"id": M.FISH, "at": (x, y, z), "yaw": 0, "props": {"park:look": look}}
    out = lambda y, m: [(m, y, m), (21 - m, y, m), (21 - m, y, 19 - m), (m, y, 19 - m)]
    paths = [out(5.2, 2), out(5.4, 2.6)[::-1], out(4.9, 5), out(5.5, 5.6)[::-1],
             [(9, 3, 8.8), (12, 3, 8.8), (12, 3, 10.2), (9, 3, 10.2)], [(12.3, 2.1, 10.4), (8.8, 2.4, 10.4), (8.8, 2.4, 8.6), (12.3, 2.1, 8.6)],
             [(9, 5.6, 8.5), (12.6, 5.6, 9.5), (9, 5.6, 10.5)], [(2, 5.6, 9), (2.4, 5.6, 16.6), (10, 5.6, 17), (18.6, 5.6, 16.6), (18.6, 5.6, 9), (10, 5.6, 9)]]
    mobs = [fish(*p[0], i % 4) for i, p in enumerate(paths)]
    friends = [{"mob": i, "path": p, "speed": 0.9 + 0.12 * (i % 5)} for i, p in enumerate(paths)]
    return place("sea_tunnel", "Undersea Tunnel", 16, 17000, 11, 38, (21, 19), c,
                 "Walk through a glass tunnel at the bottom of the sea. Fish swim right over your head!", nodes, links, stops,
                 high=16, cap=9, time=(20, 30), says_key="water", tour=True, mobs=mobs, friends=friends,
                 shows=[{"k": "puff", "id": M.P_SOAP, "at": (10.5, 5.5, 9.5), "every": 15}, {"k": "puff", "id": M.P_SOAP, "at": (2, 5.5, 9.5), "every": 31}])


# ================================================================ 20 stars: the Rainbow Castle (25 x 21)
def rainbow_castle():
    c = M.Canvas(25, 21)
    white, trim = C("white"), QUARTZ
    c.box(QUARTZ, 0, 0, 0, 24, 0, 20)
    for i, col in enumerate(RAINBOW):                                           # the rainbow road
        c.box(C(col), 9 + i, 0, 0, 9 + i, 0, 12)

    def tower(cx, cz, col, top, r=2.5, cone=6, base=1):
        for y in range(base, top + 1):
            band = (y - base) % 5 == 4
            c.disc(white if band else C(col), cx, y, cz, r)
        c.disc(white, cx, top, cz, r + 0.6)
        for x in range(25):                                                     # battlements
            for z in range(21):
                q = math.hypot(x - cx, z - cz)
                if r - 0.4 < q <= r + 0.6 and (x + z) % 2 == 0:
                    c.put(white, x, top + 1, z)
        for k in range(cone):
            c.disc(W(col), cx, top + 1 + k, cz, max(0.4, (r - 0.2) * (1 - k / cone)))
        y = top + 1 + cone
        c.put(GOLD, cx, y, cz)
        return y

    def flag(cx, y, cz, col):
        if y + 2 <= 26:
            c.put(FENCE, cx, y + 1, cz), c.put(FENCE, cx, y + 2, cz)
            c.put(W(col), cx + 1, y + 2, cz)
    # walls round the yard
    for x in (1, 23):
        c.box(white, x, 1, 3, x, 5, 17)
        c.box(C("pink"), x, 4, 3, x, 4, 17)
        for z in range(3, 18, 2):
            c.put(white, x, 6, z)
    c.box(white, 3, 1, 19, 21, 5, 19)
    c.box(white, 3, 1, 2, 21, 5, 2), c.box(C("pink"), 3, 4, 2, 21, 4, 2)
    for x in range(3, 22, 2):
        c.put(white, x, 6, 2)
    # the keep: a great hall with a throne, a tall tower on its roof
    c.box(trim, 6, 1, 13, 18, 8, 19)
    c.cut(7, 1, 14, 17, 6, 18)
    c.box(white, 7, 7, 14, 17, 8, 18)
    for i, col in enumerate(RAINBOW):                                           # tall rainbow windows over the door
        c.box(G(col), 9 + i, 5, 13, 9 + i, 6, 13)
    c.box(C("pink"), 10, 1, 13, 14, 4, 13), c.cut(11, 1, 13, 13, 3, 13)
    c.box(C("red"), 11, 0, 13, 13, 0, 18)
    c.box(GOLD, 11, 1, 18, 13, 1, 18), c.box(W("purple"), 11, 2, 18, 13, 4, 18), c.put(GOLD, 12, 5, 18), c.put(GOLD, 11, 4, 18), c.put(GOLD, 13, 4, 18)
    c.box(stairs("minecraft:quartz_stairs", "+z"), 11, 1, 17, 13, 1, 17)
    for x, z in ((8, 15), (16, 15), (8, 17), (16, 17)):
        c.put(lantern(True), x, 6, z)
    for x in (6, 18):
        c.put(G("light_blue"), x, 3, 16), c.put(G("light_blue"), x, 4, 16)
    for x in range(6, 19, 2):
        c.put(white, x, 9, 13), c.put(white, x, 9, 19)
    y = tower(12, 16, "lime", 17, r=2.9, cone=6, base=9)
    flag(12, y, 16, "red")
    for cx, col in ((7, "yellow"), (17, "light_blue")):                         # two slim towers at the door
        for yy in range(1, 14):
            c.disc(white if yy % 5 == 0 else C(col), cx, yy, 12, 1.5)
        c.disc(white, cx, 13, 12, 2.0)
        for k, r in enumerate((1.5, 1.2, 1.0, 0.4, 0.4)):
            c.disc(W(col), cx, 14 + k, 12, r)
        c.put(GOLD, cx, 19, 12)
        c.put(G("white"), cx, 8, 11), c.put(G("white"), cx, 11, 11)
    for cx, cz, col, top in ((2, 2, "red", 10), (22, 2, "purple", 10), (2, 18, "orange", 13), (22, 18, "blue", 13)):
        y = tower(cx, cz, col, top)
        flag(cx if cx < 20 else cx, y, cz, col)
        front = -2 if cz == 2 else 0
        if front:
            c.put(G("yellow"), cx, 4, cz - 2), c.put(G("yellow"), cx, 8, cz - 2), c.put(G("yellow"), cx, 7, cz - 2)
    # the gate: a rainbow, red outside, purple inside, clouds at its feet
    gy = 3
    for x in range(25):
        for y in range(1, 13):
            r = math.hypot(x - 12, max(0, y - gy))
            if r <= 2.5:
                c.cut(x, y, 1, x, y, 3)
            elif r <= 9.4:
                k = int((9.4 - r) / 1.0)
                if k < 7:
                    c.put(C(RAINBOW[k]), x, y, 1), c.put(white, x, y, 2)
    for x, y in ((3, 1), (4, 1), (5, 1), (6, 1), (4, 2), (5, 2), (18, 1), (19, 1), (20, 1), (21, 1), (19, 2), (20, 2)):
        c.put(W("white"), x, y, 0)
    # two fountains in the yard
    for fx in (6, 18):
        c.box(trim, fx - 2, 1, 6, fx + 2, 1, 10)
        for a, b in ((-2, 6), (2, 6), (-2, 10), (2, 10)):
            c.cut(fx + a, 1, b, fx + a, 1, b)
            c.put("minecraft:flower_pot", fx + a, 1, b)
        c.box(WATER, fx - 1, 1, 7, fx + 1, 1, 9)
        c.box(LIGHT, fx - 1, 0, 7, fx + 1, 0, 9)
        c.box(PILLAR, fx, 1, 8, fx, 2, 8), c.put(GOLD, fx, 3, 8), c.put(SPRINKLER_ID, fx, 4, 8)
    c.put(SIGN, 8, 1, 0)
    nodes = {"in": (12.5, 1, 0.5), "y0": (12.5, 1, 4.5), "yl": (9.6, 1, 5.4), "yr": (15.4, 1, 5.4), "y1": (12.5, 1, 8.5),
             "fl": (9.5, 1, 8.5), "fr": (15.5, 1, 8.5), "cl": (5.2, 1, 5.5), "cr": (19.8, 1, 5.5), "cl2": (3, 1, 5.5), "cr2": (22, 1, 5.5), "l": (3, 1, 8.5), "r": (22, 1, 8.5),
             "y2": (12.5, 1, 11.4), "dl": (10, 1, 11.2), "dr": (15, 1, 11.2), "hall": (12.5, 1, 15), "hl": (8.6, 1, 15), "hr": (16.4, 1, 15),
             "hl2": (8.6, 1, 17.4), "hr2": (16.4, 1, 17.4), "throne": (12.5, 1, 16.3), "seat": (12.5, 1.5, 17.3)}
    links = chain("in", "y0", "y1", "y2", "hall", "throne") + chain("hl2", "hl", "hall", "hr", "hr2") + chain("y0", "yl", "cl", "cl2", "l") + \
        chain("y0", "yr", "cr", "cr2", "r") + chain("fl", "y1", "fr") + chain("dl", "y2", "dr") + [("throne", "seat", "walk", 1.5)]
    stops = [stop("yl"), stop("yr"), stop("fl", "splash", "look", yaw=90), stop("fr", "splash", "look", yaw=-90), stop("cl", "look", "point", yaw=0),
             stop("cr", "look", "point", yaw=0), stop("l", "splash", "happy", yaw=-90), stop("r", "splash", "happy", yaw=90),
             stop("dl", "point", "look", yaw=0), stop("dr", "point", "look", yaw=0), stop("hl", "happy", "look", yaw=-120), stop("hr", "happy", "look", yaw=120),
             stop("hl2", "happy", "happy", yaw=-90), stop("hr2", "happy", "happy", yaw=90), stop("seat", "sit", "sit", yaw=180), stop("y1", "happy", "look", yaw=0)]
    return place("rainbow_castle", "Rainbow Castle", 20, 30000, 16, 50, (25, 21), c,
                 "The grandest thing of all! Walk in under the rainbow, dance by the fountains and sit on the throne.", nodes, links, stops,
                 high=26, cap=15, time=(20, 30), says_key="ride", visits=[4, 6],
                 shows=[{"k": "puff", "id": "park:fountain", "at": (6.5, 4.2, 8.5), "every": 7}, {"k": "puff", "id": "park:fountain", "at": (18.5, 4.2, 8.5), "every": 7},
                        {"k": "puff", "id": M.P_CONFETTI, "at": (12.5, 13, 1.5), "every": 170, "sound": ["firework.twinkle", 0.4, 1.3]},
                        {"k": "puff", "id": M.P_CONFETTI, "at": (7.5, 20.5, 12.5), "every": 210}, {"k": "puff", "id": M.P_CONFETTI, "at": (17.5, 20.5, 12.5), "every": 230},
                        {"k": "puff", "id": M.P_SPARK, "at": (12.5, 4, 16), "every": 12}])


# ================================================================ food
def food(key, name, stars, price, ticket, fun, size, blocks, says, treat, at, **more):
    return thing(key, name, "start", price, size, blocks, says, icon=M.icon(key), brain="stall", stars=stars, ticket=ticket, fun=fun, cap=1,
                 time=(2, 3), food=True, treat=treat, mobs=[staff(*at)], says_key="food", retired=ADDON_NOW, **more)


def _posts(xs, zs, top=2):
    return [(FENCE, x, 1, z, x, top, z) for x in xs for z in zs]


POPCORN = food("popcorn", "Popcorn Cart", 3, 700, 5, 7, (3, 3), [
    (C("red"), 0, 0, 0, 2, 0, 2), (C("white"), 1, 0, 0, 1, 0, 2), (C("white"), 0, 0, 1, 2, 0, 1),
    *_posts((0, 2), (0,)), (W("red"), 0, 1, 2, 0, 1, 2), (W("white"), 2, 1, 2, 2, 1, 2),
    (facing(M.POPCORN_CART, "-z"), 1, 1, 0, 1, 1, 0),
    *striped(W("red"), W("white"), 0, 2, 3, 0, 2),
    (C("red"), 0, 4, 1, 0, 5, 1), (C("white"), 1, 4, 1, 1, 5, 1), (C("red"), 2, 4, 1, 2, 5, 1),          # a giant box of popcorn on top
    (W("yellow"), 0, 6, 1, 2, 6, 1), (W("white"), 1, 6, 1, 1, 6, 1), (W("white"), 0, 6, 1, 0, 6, 1), (W("white"), 2, 7, 1, 2, 7, 1), (W("yellow"), 1, 7, 1, 1, 7, 1),
], "Pop, pop, pop! Warm popcorn for hungry guests. Tap the cart to get a box yourself.", M.POPCORN, (1.5, 1.5), high=7)

COTTON = food("cotton_candy", "Cotton Candy Cart", 5, 1500, 6, 9, (3, 3), [
    (C("pink"), 0, 0, 0, 2, 0, 2), (C("light_blue"), 1, 0, 1, 1, 0, 1), (C("white"), 0, 0, 1, 0, 0, 1), (C("white"), 2, 0, 1, 2, 0, 1),
    *_posts((0, 2), (0,)), (W("pink"), 0, 1, 2, 0, 1, 2), (W("light_blue"), 2, 1, 2, 2, 1, 2),
    (facing(M.COTTON_CART, "-z"), 1, 1, 0, 1, 1, 0),
    *striped(W("pink"), W("light_blue"), 0, 2, 3, 0, 2),
    (PILLAR, 1, 4, 1, 1, 5, 1),                                                                            # a giant puff on a stick
    (W("pink"), 0, 6, 1, 2, 7, 1), (W("pink"), 1, 6, 0, 1, 7, 0), (W("pink"), 1, 6, 2, 1, 7, 2), (W("light_blue"), 0, 7, 1, 0, 7, 1), (W("pink"), 1, 8, 1, 1, 8, 1), (W("light_blue"), 1, 6, 0, 1, 6, 0),
], "Fluffy pink and blue clouds on a stick. Tap the cart to get one yourself.", M.COTTON, (1.5, 1.5), high=8)

SMOOTHIE = food("smoothie", "Smoothie Bar", 8, 3000, 8, 12, (5, 4), [
    ("minecraft:birch_planks", 0, 0, 0, 4, 0, 3),
    *[("minecraft:jungle_log", x, 1, z, x, 3, z) for x in (0, 4) for z in (0, 3)],
    (C("orange"), 1, 1, 0, 1, 1, 0), (C("lime"), 3, 1, 0, 3, 1, 0), (facing(M.SMOOTHIE_BAR, "-z"), 2, 1, 0, 2, 1, 0),
    ("minecraft:flower_pot", 1, 2, 0, 1, 2, 0),
    ("minecraft:birch_planks", 1, 1, 3, 3, 2, 3), (W("orange"), 1, 2, 3, 1, 2, 3), (W("yellow"), 2, 2, 3, 2, 2, 3), (W("lime"), 3, 2, 3, 3, 2, 3),
    *striped(W("orange"), W("yellow"), 0, 4, 4, 0, 3), (W("lime"), 0, 4, 0, 4, 4, 0),
    (lantern(True), 1, 3, 1, 1, 3, 1), (lantern(True), 3, 3, 1, 3, 3, 1),
    (C("yellow"), 1, 5, 1, 3, 5, 2), (C("orange"), 1, 6, 1, 3, 6, 2), (C("pink"), 1, 7, 1, 3, 7, 2), (C("white"), 1, 8, 1, 3, 8, 2),   # a giant cup
    (C("red"), 3, 9, 1, 3, 10, 1), (C("red"), 4, 10, 1, 4, 10, 1), (C("orange"), 0, 8, 1, 0, 8, 1),
], "Cold fruit smoothies in every colour. Tap the counter to drink one yourself.", M.SMOOTHIE, (2.5, 1.7), high=10)


def donuts():
    c = M.Canvas(7, 5)
    c.box(QUARTZ, 0, 0, 0, 6, 0, 4)
    c.box(C("white"), 0, 1, 4, 6, 3, 4), c.box(C("pink"), 0, 1, 1, 0, 3, 3), c.box(C("pink"), 6, 1, 1, 6, 3, 3)
    c.put(G(), 0, 2, 2), c.put(G(), 6, 2, 2), c.box(G("pink"), 2, 2, 4, 4, 2, 4)
    c.box(PILLAR, 0, 1, 0, 0, 3, 0), c.box(PILLAR, 6, 1, 0, 6, 3, 0)
    c.put(C("pink"), 1, 1, 0), c.put(C("pink"), 5, 1, 0), c.put(C("white"), 2, 1, 0), c.put(C("white"), 4, 1, 0)
    c.put(facing(M.DONUT_BAR, "-z"), 3, 1, 0)
    c.put("minecraft:barrel", 1, 1, 3), c.put("minecraft:barrel", 5, 1, 3)
    for x in range(7):
        c.box(W("pink" if x % 2 == 0 else "white"), x, 4, 0, x, 4, 4)
    c.put(lantern(True), 1, 3, 1), c.put(lantern(True), 5, 3, 1)
    c.picture([".PPPPP.", "PPWPPYP", "PBP.PPP", "PP...BP", "PPB.PPP", "DYPPPWD", ".DDDDD."],                                        # a giant donut
              {"P": C("magenta"), "W": C("white"), "Y": C("yellow"), "B": C("light_blue"), "D": "minecraft:stripped_oak_log"}, 0, 11, 2)
    c.picture([".DDDDD.", "DDDDDDD", "DDD.DDD", "DD...DD", "DDD.DDD", "DDDDDDD", ".DDDDD."], {"D": "minecraft:stripped_oak_log"}, 0, 11, 3)
    return food("donuts", "Donut Shop", 13, 6000, 10, 16, (7, 5), c.boxes(),
                "A shop with a giant donut on the roof. Ring donuts with sprinkles! Tap the counter to get one yourself.", M.DONUT, (3.5, 2),
                high=11)


# ================================================================ decorations
def decor(key, name, stars, price, beauty, size, cv, says, **more):
    return thing(key, name, "decor", price, size, cv.boxes(), says, icon=M.icon(key), stars=stars, beauty=beauty, **more)


def sandcastle():
    c = M.Canvas(5, 5)
    s, cut = "minecraft:sandstone", "minecraft:cut_sandstone"
    c.box(STONE, 0, 0, 0, 4, 0, 4)
    c.box(s, 1, 1, 1, 3, 2, 3)
    for x in (0, 4):
        for z in (0, 4):
            c.box(cut, x, 1, z, x, 2, z), c.put(slab("minecraft:sandstone_slab"), x, 3, z)
    for x in (1, 3):
        c.put(slab("minecraft:sandstone_slab"), x, 3, 1), c.put(slab("minecraft:sandstone_slab"), x, 3, 3)
    c.box(cut, 2, 3, 2, 2, 4, 2)
    c.put(FENCE, 2, 5, 2), c.put(W("red"), 2, 6, 2)
    c.put("minecraft:dark_oak_planks", 2, 1, 1)
    c.box(slab("minecraft:sandstone_slab"), 1, 1, 0, 1, 1, 0), c.box(slab("minecraft:sandstone_slab"), 3, 1, 0, 3, 1, 0)
    return decor("sandcastle", "Sand Castle", 0, 60, 4, (5, 5), c, "Somebody built a splendid sand castle. It even has a flag!", high=6)


def big_duck():
    c = M.Canvas(11, 7)
    c.box(C("light_blue"), 0, 0, 0, 10, 0, 6)
    for x in range(11):
        for z in range(7):
            if x in (0, 10) or z in (0, 6):
                c.put(C("white"), x, 0, z)
    y = C("yellow")
    c.ball(y, 5.2, 2.4, 3, 4.7, 2.6, 3.0)
    c.box(y, 2, 1, 1, 8, 1, 5)
    c.ball(y, 8.8, 4.3, 3, 1.7, 1.7, 1.6), c.put(y, 10, 5, 3)
    c.ball(y, 3.4, 7, 3, 2.6, 2.6, 2.5)
    c.box(C("orange"), 0, 6, 2, 0, 6, 4), c.box(C("orange"), 1, 6, 2, 1, 6, 4)
    for z in (1, 5):
        c.put(C("black"), 2, 8, z)
    for z in (0, 6):                                                                                     # the wings
        for x, yy in ((5, 3), (6, 3), (7, 3), (6, 2), (7, 2), (8, 3)):
            c.put(W("yellow"), x, yy, z)
    return decor("big_duck", "Giant Rubber Duck", 3, 500, 8, (11, 7), c, "Quack! A rubber duck as big as a house.", high=10)


def dolphin_statue():
    c = M.Canvas(13, 5)
    c.box(QUARTZ, 0, 0, 0, 12, 0, 4)
    blue, white = C("light_blue"), C("white")
    # the wave under it
    for x in range(13):
        h = 1 + round(1.2 * max(0, math.sin((x - 1) * 0.55)))
        for z in range(1, 4):
            for y in range(1, h + 1):
                c.put(C("blue") if y < h else (W("white") if (x + z) % 3 else C("cyan")), x, y, z)
    pts = []
    for i in range(61):                                                                                  # the back bends in an arc, nose to the left
        t = i / 60
        a = math.radians(158 - 132 * t)
        pts.append((7 + 5.1 * math.cos(a), 2.7 + 5.4 * math.sin(a), 0.55 + 1.35 * math.sin(math.pi * min(1, t * 0.85 + 0.17)) ** 0.8, t))
    for x in range(13):
        for y in range(3, 13):
            for z in range(5):
                hit = [(math.hypot(x - px, y - py) ** 2 + ((z - 2) * 1.15) ** 2 - r * r, px, py, t) for px, py, r, t in pts]
                d, px, py, t = min(hit)
                if d <= 0:
                    under = math.hypot(x - 7, y - 2.7) < 4.75 and t < 0.8
                    c.put(white if under else blue, x, y, z)
    for x, y in ((0, 3), (1, 3), (0, 4), (1, 4)):                                                               # the snout
        c.put(blue, x, y, 2)
    for x, y in ((7, 9), (8, 9), (8, 10), (9, 9), (9, 10)):                                                       # the fin on its back
        c.put(C("blue"), x, y, 2)
    for z in (0, 4):                                                                                    # flippers and tail
        c.put(C("blue"), 5, 5, z), c.put(C("blue"), 6, 4, z)
        c.put(C("blue"), 12, 4, z), c.put(C("blue"), 12, 3, z)
    c.box(C("blue"), 11, 4, 1, 12, 4, 3)
    for z in (0, 4):
        c.cut(3, 6, z, 3, 6, z)
    for z in (1, 3):
        c.put(C("black"), 3, 6, z)
    return decor("dolphin_statue", "Dolphin Statue", 6, 1200, 10, (13, 5), c, "A happy dolphin leaps over a wave. Guests love to take pictures here.", high=11,
                 shows=[{"k": "puff", "id": "park:fountain", "at": (3.5, 3, 2.5), "every": 14}, {"k": "puff", "id": "park:splash", "at": (10, 3, 2.5), "every": 50}])


def rainbow_arch():
    c = M.Canvas(17, 3)
    c.box(STONE, 0, 0, 0, 16, 0, 2)
    for x in range(17):
        for y in range(1, 11):
            r = math.hypot(x - 8, y - 1)
            k = int(8.6 - r)
            if 2.6 < r <= 8.6 and k < 6:
                c.put(C(["red", "orange", "yellow", "lime", "light_blue", "purple"][k]), x, y, 1)
    for side in (0, 1):                                                                                  # clouds at its feet
        for x, y, z in ((0, 1, 0), (1, 1, 0), (2, 1, 0), (3, 1, 0), (4, 1, 0), (1, 2, 0), (2, 2, 0), (3, 2, 0), (0, 1, 2), (1, 1, 2), (2, 1, 2), (3, 1, 2),
                        (4, 1, 2), (2, 2, 2), (3, 2, 2), (0, 2, 1)):
            c.put(W("white"), 16 - x if side else x, y, z)
    return decor("rainbow_arch", "Rainbow Arch", 10, 2500, 12, (17, 3), c, "A rainbow with clouds at its feet. Guests walk right under it!", high=10,
                 walk=[(6, 0, 10, 2)], shows=[{"k": "puff", "id": M.P_SPARK, "at": (8.5, 8, 1.5), "every": 18}])


def lighthouse():
    c = M.Canvas(7, 7)
    c.box(QUARTZ, 0, 0, 0, 6, 0, 6)
    c.disc("minecraft:stone_bricks", 3, 1, 3, 3.4)
    for y in range(2, 14):
        c.disc(C("red") if ((y - 2) // 3) % 2 == 0 else C("white"), 3, y, 3, 2.5 if y < 7 else 2.25 if y < 9 else 1.5)
    c.box("minecraft:dark_oak_planks", 3, 1, 0, 3, 2, 0), c.cut(3, 2, 0, 3, 2, 0)
    c.put("minecraft:dark_oak_planks", 3, 2, 1), c.put("minecraft:dark_oak_planks", 3, 3, 1)
    c.put(G("yellow"), 3, 6, 1), c.put(G("yellow"), 3, 10, 2)
    c.disc(C("black"), 3, 14, 3, 2.9)                                                                    # the gallery and its rail
    for x in range(7):
        for z in range(7):
            if 2.0 < math.hypot(x - 3, z - 3) <= 2.9:
                c.put(FENCE, x, 15, z)
    c.disc(G("yellow"), 3, 15, 3, 1.5, y1=16), c.box(LIGHT, 3, 15, 3, 3, 16, 3)
    c.disc(C("red"), 3, 17, 3, 2.3), c.disc(C("red"), 3, 18, 3, 1.5), c.put(C("red"), 3, 19, 3), c.put(GOLD, 3, 20, 3)
    return decor("lighthouse", "Lighthouse", 15, 5000, 15, (7, 7), c, "A tall lighthouse. Its light goes round and round, so nobody gets lost.", high=20,
                 shows=[{"k": "beam", "id": M.P_GLOW, "at": (3.5, 16, 3.5), "every": 4, "long": 14, "turn": 7}])


def fireworks():
    c = M.Canvas(5, 5)
    c.box(C("blue"), 0, 0, 0, 4, 0, 4)
    for x, z in ((0, 0), (4, 0), (0, 4), (4, 4), (2, 2)):
        c.put(C("yellow"), x, 0, z)
    c.box(C("purple"), 1, 1, 1, 3, 1, 3)
    for x, z, col, h in ((1, 1, "red", 3), (3, 1, "lime", 3), (1, 3, "orange", 3), (3, 3, "light_blue", 3), (2, 2, "magenta", 5)):
        c.box(C(col), x, 2, z, x, h, z), c.put(C("white"), x, h, z)
        c.put(slab("minecraft:smooth_quartz_slab"), x, h + 1, z)
    return decor("fireworks", "Fireworks Show", 17, 8000, 18, (5, 5), c, "Every little while: whoosh, pop, sparkle! Fireworks in every colour, high over your park.", high=6,
                 shows=[{"k": "fireworks", "at": [(1.5, 4.6, 1.5), (3.5, 4.6, 1.5), (1.5, 4.6, 3.5), (3.5, 4.6, 3.5), (2.5, 6.6, 2.5)], "first": 100,
                         "gap": [340, 520], "rockets": [5, 8], "high": [15, 22], "side": 6}])


def gold_statue():
    c = M.Canvas(7, 7)
    c.box(QUARTZ, 0, 0, 0, 6, 0, 6)
    c.box(C("blue"), 1, 1, 1, 5, 1, 5), c.box(C("blue"), 2, 2, 2, 4, 3, 4)
    c.box(C("white"), 3, 3, 2, 3, 3, 2), c.put(GOLD, 3, 2, 2)
    c.disc(GOLD, 3, 4, 3, 1.5), c.box(GOLD, 3, 5, 3, 3, 6, 3)
    for y, r in ((7, 1.5), (8, 2.3), (9, 2.3), (10, 2.3), (11, 2.3)):
        c.disc(GOLD, 3, y, 3, r, inner=(1.5 if y > 8 else -1))
    for x, y in ((0, 11), (0, 10), (0, 9), (6, 11), (6, 10), (6, 9)):
        c.put(GOLD, x, y, 3)
    for x, y in ((3, 10), (2, 10), (4, 10), (3, 11), (3, 9)):                                             # a white star on its front
        c.put(C("white"), x, y, 1)
    c.put(sign("-z", "\u00a7lBEST\nWATER PARK\nin the\nwhole world!"), 3, 1, 0)
    return decor("gold_statue", "Golden Trophy", 19, 15000, 25, (7, 7), c, "A giant golden cup for the best water park in the whole world. That's yours!", high=11,
                 shows=[{"k": "puff", "id": M.P_SPARK, "at": (3.5, 9, 3.5), "every": 16}])


THINGS = [foam_party(), bubble_garden(), pirate_playground(), ice_world(), mermaid_grotto(), sea_tunnel(), rainbow_castle(),
          POPCORN, COTTON, SMOOTHIE, donuts(),
          sandcastle(), big_duck(), dolphin_statue(), rainbow_arch(), lighthouse(), fireworks(), gold_statue()]


def build(pack):
    M.build(pack)
