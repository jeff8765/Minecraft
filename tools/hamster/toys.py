"""The Grand Playroom: a hall under the habitat (43 x 43 blocks, 8 high inside), and the toys that players buy for it.

The hall hangs under the first room, like a room at cell [0, -1, 0]: its middle is the middle of that cell (x 5, z 5), and a ladder leads up.
It has STATIONS, places of 5 x 5 blocks for one toy each. A toy is described for a station in the north half: x -2..2 and z -2..2 round its
middle, y 1 = on the floor; its front, where hamsters come from, is +z. In the south half it is mirrored (z -> -z).

spots: (x, y, z, yaw, what they do, more). what: any pose, or "bounce" (up and down), or "loop": round and round the points in more["loop"]
       (the first one is the lowest) with more["speed"] blocks a second, in the pose more["pose"].
"""
import math

from .rooms import H, M, box, ours

HALF = 21                                     # from the middle to the walls
LOW, TOP = 5 - HALF, 5 + HALF
HIGH = 10                                     # floor and roof included; the roof is right under the ground floor


def hall_blocks():
    b = []
    add = lambda name, *at: b.append(box(name, *at))
    add("light_blue_concrete", LOW, 0, LOW, TOP, 0, TOP)
    for s in stations():
        x, z = 5 + s["x"], 5 + s["z"]
        add("yellow_concrete", x - 3, 0, z - 3, x + 3, 0, z + 3)
        add("white_concrete", x - 2, 0, z - 2, x + 2, 0, z + 2)
    for k, name in ((0, "purple_concrete"), (1, "purple_concrete"), (2, "pink_concrete"), (3, "orange_concrete"), (4, "yellow_concrete"), (5, "lime_concrete"), (6, "light_blue_concrete"), (7, "light_blue_concrete"), (8, "purple_concrete")):
        for z in (LOW, TOP):
            add(name, LOW, k, z, TOP, k, z)
        for x in (LOW, TOP):
            add(name, x, k, LOW, x, k, TOP)
    add("white_concrete", LOW, 9, LOW, TOP, 9, TOP)
    lamps = range(LOW + 3, TOP, 6)
    b += [box("sea_lantern", x, 9, z) for x in lamps for z in lamps] + [box("sea_lantern", x, 0, z) for x in (5 - 11, 5 + 11) for z in (5 - 11, 5, 5 + 11)]
    # the snack corner in the middle
    b += [box(H + "bowl", 2, 1, 2), box(H + "bowl", 2, 1, 8), box("red_wool", 1, 1, 1), box("lime_wool", 1, 1, 9), box("light_blue_wool", 8, 1, 1), box("pink_carpet", 7, 1, 2, 8, 1, 3)]
    return b


def stations():
    """x, z: from the middle of the hall. via: the way there from the middle, along the aisles, to the front of the station."""
    out = []
    for sz in (-1, 1):
        for x in (-15, -8, 8, 15):
            out.append(dict(x=x, z=8 * sz, via=[(x, 0), (x, 4.6 * sz)]))
            side = 11.5 * (1 if x > 0 else -1)
            out.append(dict(x=x, z=15 * sz, via=[(side, 0), (side, 11.5 * sz), (x, 11.5 * sz)]))
        out.append(dict(x=0, z=15 * sz, via=[(0, 11.5 * sz)]))
    out.sort(key=lambda s: (abs(s["z"]) + abs(s["x"]), s["x"], s["z"]))      # (the first toys stand near the middle)
    return out


def hall():
    return dict(key="playroom", name="Grand Playroom", price=10000, pay=250, need=20, color="purple", what="A gigantic hall under your habitat, with a ladder down from the Cozy Home. There is space for 18 toys: trampolines, arcade games, wheels, rides...",
                blocks=hall_blocks(), box=[LOW, LOW, TOP, TOP, HIGH], joy=8, beds=10, grow=[], props=[],
                spots=[dict(x=8, y=1.1, z=3, yaw=-135, do="sit"), dict(x=3.4, y=1, z=3.6, yaw=45, do="happy"), dict(x=3.4, y=1, z=7.4, yaw=135, do="dance")],
                bowls=[dict(at=(2, 1, 2), x=3.3, z=2.6, yaw=90), dict(at=(2, 1, 8), x=3.3, z=8.4, yaw=90)], stations=stations())


TOYS = []


def toy(key, name, price, pay, what, blocks, spots, props=(), joy=14, **more):
    TOYS.append(dict(key=key, name=name, price=price, pay=pay, what=what, blocks=list(blocks), joy=joy, props=[dict(id=H + p[0], x=p[1], y=p[2], z=p[3], yaw=p[4]) for p in props],
                     spots=[{**dict(x=s[0], y=s[1], z=s[2], yaw=s[3], do=s[4]), **(s[5] if len(s) > 5 else {})} for s in spots], **more))


def riders(points, n, speed, pose="sit"):
    """n hamsters one behind the other on the same loop. (each starts at the lowest point: they set off one after another)"""
    low = min(range(len(points)), key=lambda i: points[i][1])
    points = [tuple(round(v, 2) for v in p) for p in points[low:] + points[:low]]
    return [(*points[0], 0, "loop", dict(loop=points, speed=round(speed * (1 + .07 * i), 2), pose=pose)) for i in range(n)]


def circle(r, y, n=12):
    return [(r * math.sin(2 * math.pi * i / n), y, r * math.cos(2 * math.pi * i / n)) for i in range(n)]


SQUARE = [(-2, 2), (-2, 0), (-2, -2), (0, -2), (2, -2), (2, 0), (2, 2), (0, 2)]
toy("trampoline", "Trampoline", 300, 8, "Boing! Boing! You can jump on it, too.",
    [box("blue_concrete", -2, 1, -2, 2, 1, 2), box("slime", -1, 1, -1, 1, 1, 1)], [(-.9, 2, -.8, 0, "bounce"), (.9, 2, -.2, 0, "bounce"), (-.3, 2, 1, 0, "bounce")])
toy("arcade", "Arcade Games", 500, 12, "Three machines: Nut Invaders, Cheese Racer and Whack-a-Robber.",
    [ours("arcade", x, 1, -1) for x in (-2, 0, 2)] + [box("purple_carpet", -2, 1, 0, 2, 1, 1)], [(x, 1.1, .3, 180, "play", dict(pose="happy" if x else "dance")) for x in (-2, 0, 2)])
toy("wheels", "Giant Wheels", 900, 20, "Two big wheels. Every runner makes 3 extra dollars!", [box("lime_carpet", -2, 1, 2, 2, 1, 2)],
    [(-1.3, 1.32, 0, 0, "run"), (1.3, 1.32, 0, 0, "run")], props=[("wheel", -1.3, 1, 0, 180), ("wheel", 1.3, 1, 0, 0)])
toy("ballpool", "Ball Pool", 1400, 30, "Five times five blocks of soft balls. Dive in!",
    [box(H + "balls", -2, 1, -2, 2, 1, 2), *[box(f"{k}_wool", x, 1, z, x, 2, z) for k, x, z in (("red", -2, -2), ("yellow", 2, -2))]], [(-1, 1.3, 0, 20, "swim"), (1, 1.3, -1, -40, "swim"), (.6, 1.3, 1.2, 100, "swim"), (-.8, 1.3, 1.4, 200, "swim")])
toy("slide", "Giant Slide", 2500, 50, "Up the tower and wheeee, down again!",
    [box("red_concrete", -2, 1, -2, -2, 3, -1), box("yellow_concrete", -1, 1, -2, -1, 3, -1), box("orange_concrete", 0, 1, -2, 0, 2, -1), box("lime_concrete", 1, 1, -2, 1, 1, -1), box("light_blue_carpet", 2, 1, -2, 2, 1, -1), box("pink_wool", -2, 1, 1)],
    riders([(2, 1.1, .6), (-1.9, 1, .6), (-2, 4, -.3), (-2, 4, -1), (-1, 4, -1), (0, 3, -1), (1, 2, -1), (2, 1.1, -1)], 3, 3.4, "happy"), joy=15)
toy("stage", "Dance Stage", 4000, 75, "A stage that glows. Tonight: The Squeakers, live!",
    [box("verdant_froglight", -2, 1, -2, 2, 1, 1), *[box("pearlescent_froglight", x, 1, z) for x in range(-2, 3) for z in range(-2, 2) if (x + z) % 2], box("jukebox", -2, 2, -2), box("jukebox", 2, 2, -2), box("noteblock", -2, 3, -2), box("noteblock", 2, 3, -2)],
    [(-1.4, 2, .2, 0, "dance"), (0, 2, -.6, 0, "dance"), (1.4, 2, .2, 0, "dance"), (0, 2, 1, 0, "dance")], joy=15)
toy("carousel", "Merry-Go-Round", 7000, 125, "Round and round under the striped roof.",
    [box("white_concrete", -2, 1, -2, 2, 1, 2), box("gold_block", 0, 2, 0, 0, 4, 0), *[box(f"{'red' if (x + z) % 2 else 'white'}_wool", x, 5, z) for x in range(-2, 3) for z in range(-2, 3)], box("yellow_wool", 0, 6, 0)],
    riders(circle(1.6, 2.1), 3, 2.6), joy=16)
toy("tower", "Climbing Tower", 12000, 200, "Who is first at the top?",
    [box("oak_log", 0, 1, 0, 0, 5, 0), *[box(f"{k}_wool", x, 1, z, x, h, z) for k, x, z, h in (("red", -1, 1, 1), ("orange", -1, 0, 1), ("yellow", -1, -1, 2), ("lime", 0, -1, 3), ("light_blue", 1, -1, 3), ("purple", 1, 0, 4))], box("magenta_carpet", 0, 6, 0)],
    riders([(-1, 1, 2), (-1, 2, 1), (-1, 2, 0), (-1, 3, -1), (0, 4, -1), (1, 4, -1), (1, 5, 0), (0, 6.1, 0), (0, 5.4, 1.3), (.6, 1, 2)], 3, 2.2, "walk"), joy=16)
toy("bubbles", "Bubble Pool", 18000, 290, "A pool full of bubbles. Hamsters come out squeaky clean.",
    [box("quartz_slab", -2, 1, -2, 2, 1, 2), box(H + "bubbles", -1, 1, -1, 1, 1, 1), box("sea_lantern", -2, 1, -2), box("sea_lantern", 2, 1, -2)], [(-.7, 1.15, -.5, 0, "bath"), (.8, 1.15, 0, 60, "bath"), (0, 1.15, .8, 180, "bath")], joy=16, wash=True)
toy("train", "Hamster Train", 30000, 460, "All aboard! Next stop: right here.",
    [*[box("gray_carpet", x, 1, z) for x in range(-2, 3) for z in range(-2, 3) if 2 in (abs(x), abs(z))], box("brick_block", -1, 1, -1, 1, 1, 0), box("red_wool", -1, 2, -1, 1, 2, -1), box("lantern", 0, 2, 0)],
    riders([(x, 1.1, z) for x, z in SQUARE], 4, 3.2), joy=17)
toy("castle", "Bouncy Castle", 50000, 720, "The bounciest castle in the kingdom. Jump on, there is space for you!",
    [box("pink_wool", -2, 1, -2, 2, 1, 2), box("slime", -1, 1, -1, 1, 1, 1), *[box("purple_wool", x, 2, z, x, 4, z) for x in (-2, 2) for z in (-2, 2)], box("magenta_wool", -1, 2, -2, 1, 2, -2), *[box("yellow_wool", x, 5, z) for x in (-2, 2) for z in (-2, 2)]],
    [(-1, 2, -.8, 0, "bounce"), (1, 2, -.8, 0, "bounce"), (-.8, 2, 1, 0, "bounce"), (1, 2, .9, 0, "bounce")], joy=17)
toy("ferris", "Ferris Wheel", 120000, 1600, "Up, up, up! From the top you can see all the other toys.",
    [box("white_concrete", 0, 1, -2, 0, 4, -2), box("gold_block", 0, 4, -1), *[box(f"{k}_stained_glass", x, y, -1) for k, x, y in (("red", 2, 4), ("yellow", -2, 4), ("lime", 0, 6), ("light_blue", 0, 2), ("magenta", 1, 5), ("orange", -1, 5), ("purple", 1, 3), ("pink", -1, 3))]],
    riders([(2 * math.sin(2 * math.pi * i / 16), 3.9 - 2.8 * math.cos(2 * math.pi * i / 16), .4) for i in range(16)], 4, 1.7), joy=18)
toy("rocket", "Rocket Ride", 250000, 3100, "Three, two, one... SQUEAK-OFF!",
    [box("white_concrete", 0, 1, -1, 0, 5, -1), box("red_concrete", 0, 6, -1), box("red_concrete", -1, 1, -1), box("red_concrete", 1, 1, -1), box("light_blue_stained_glass", 0, 4, -1), box("orange_carpet", -1, 1, 0, 1, 1, 1)],
    [s for x in (-1, 1) for s in riders([(x, 1.2, .6), (x * .8, 3, .5), (x * .6, 6.4, .3), (x * 1.6, 6.6, .8), (x * 1.9, 3.5, 1.2)], 1, 3.6 + x * .3, "float")], joy=18)
toy("coaster", "Roller Coaster", 600000, 6800, "Hold on to your whiskers!",
    [*[box(f"{k}_concrete", x, 1, z, x, h, z) for k, x, z, h in (("red", -2, -2, 5), ("orange", 0, -2, 3), ("yellow", 2, -2, 4), ("lime", 2, 0, 2), ("purple", -2, 0, 3))], box("gray_carpet", -2, 1, 2, 2, 1, 2), box("sea_lantern", 0, 1, 0)],
    riders([(-2, 1.1, 2), (-2, 4, 0), (-2, 6, -2), (-1, 5.2, -2), (0, 4, -2), (1, 4.4, -2), (2, 5, -2), (2, 3, 0), (2, 1.1, 2), (0, 1.1, 2)], 4, 5.0), joy=20)
toy("ufo", "Flying Saucer", 1500000, 15000, "It beams hamsters up, flies them round and puts them back. Mostly.",
    [box("light_gray_concrete", -2, 5, -2, 2, 5, 2), box("lime_stained_glass", -1, 6, -1, 1, 6, 1), box("verdant_froglight", 0, 5, 0), *[box("sea_lantern", x, 5, z) for x in (-2, 2) for z in (-2, 2)], box("lime_concrete", -1, 0, -1, 1, 0, 1)],
    [s for i in range(4) for s in riders([(.9 * math.cos(i * 1.57), 1, .9 * math.sin(i * 1.57)), (.7 * math.cos(i * 1.57 + 1), 2.6, .7 * math.sin(i * 1.57 + 1)), (.9 * math.cos(i * 1.57 + 2), 4, .9 * math.sin(i * 1.57 + 2)), (1.2 * math.cos(i * 1.57 + 3.2), 2.6, 1.2 * math.sin(i * 1.57 + 3.2))], 1, 2, "float")], joy=22)


def check():
    st = stations()
    assert len(st) == 18
    busy = {}
    for s in st:
        for x in range(s["x"] - 2, s["x"] + 3):
            for z in range(s["z"] - 2, s["z"] + 3):
                assert (x, z) not in busy and max(abs(x), abs(z)) < HALF - 1, s
                busy[x, z] = s
    for s in st:            # the way to a station crosses no other one (nor the ladder)
        at = (0, 0)
        for to in s["via"]:
            for i in range(41):
                x, z = (at[k] + (to[k] - at[k]) * i / 40 for k in (0, 1))
                assert (round(x), round(z)) not in busy, (s, x, z)
                assert not (2.6 < x < 5.5 and 1.6 < z < 5.5), (s, "ladder")
            at = to
    for t in TOYS:
        for spec, x0, y0, z0, x1, y1, z1 in t["blocks"]:
            assert -2 <= x0 <= x1 <= 2 and -2 <= z0 <= z1 <= 2 and 0 <= y0 <= y1 <= 7, (t["key"], spec)
            name = (spec if isinstance(spec, str) else spec["id"]).split(":")[1]
            assert name not in ("sand", "gravel", "carved_pumpkin") and "powder" not in name
        for s in t["spots"]:
            for x, y, z in s.get("loop", [(s["x"], s["y"], s["z"])]):
                assert abs(x) <= 2.5 and abs(z) <= 2.5 and 1 <= y <= 7.6, (t["key"], s)
