"""The rooms and tubes. A room is a box of SIZE x SIZE blocks (x and z 0..10) and 7 high: y 0 = floor, 1..5 = inside, 6 = roof.

    x 4..6 and z 4..6 are the two lanes from hatch to hatch: keep them free (y 1 and up).
    corner A = x 1..3, z 1..3    corner B = x 7..9, z 1..3    corner C = x 1..3, z 7..9    for the furniture
    corner D = x 7..9, z 7..9    stays empty: the ladder of the tube that goes up is there

spots: where hamsters do things: (x, y, z, yaw, what[, {"time": seconds, "bowl": True}]). yaw 0 looks toward +z, 90 toward -x, 180 toward -z, -90 toward +x.
bowls: food bowls (the block, and where the hamster stands).   grow: blocks that give food: (x, y, z, what[, side it faces]).
A ride: "loop" with more["loop"] = the points it goes round, more["speed"] and more["pose"] (made by riders()). "bounce": up and down, 2 blocks high.
Order counts: a later block replaces an earlier one.
"""
import math

SIZE, HIGH, STEP, UP = 11, 7, 16, 10      # STEP: from room to room; UP: from floor to floor
M = "minecraft:"
H = "hamster:"
A, B, C = (1, 1), (7, 1), (1, 7)


def shell(color, floor, floor2=None, lamp="sea_lantern", glass=None):
    glass = glass or color
    out = [(floor if ":" in floor else f"{M}{floor}", 0, 0, 0, 10, 0, 10)]
    if floor2:
        out += [(f"{M}{floor2}", x, 0, z, x, 0, z) for x in range(1, 10) for z in range(1, 10) if (x + z) % 2]
    out += [(f"{M}{color}_concrete", 0, 0, z, 10, 0, z) for z in (0, 10)] + [(f"{M}{color}_concrete", x, 0, 0, x, 0, 10) for x in (0, 10)]
    # the tray, the clear walls, the posts, the roof with its lamps
    out += [(f"{M}{color}_concrete", 0, 1, z, 10, 1, z) for z in (0, 10)] + [(f"{M}{color}_concrete", x, 1, 0, x, 1, 10) for x in (0, 10)]
    out += [(f"{M}glass", 0, 2, z, 10, 5, z) for z in (0, 10)] + [(f"{M}glass", x, 2, 0, x, 5, 10) for x in (0, 10)]
    out += [(f"{M}{color}_concrete", x, 1, z, x, 5, z) for x in (0, 10) for z in (0, 10)]
    out += [(f"{M}{color}_concrete", 0, 6, 0, 10, 6, 10), (f"{M}{glass}_stained_glass", 1, 6, 1, 9, 6, 9)]
    out += [(f"{M}{lamp}", x, 6, z, x, 6, z) for x in (3, 7) for z in (3, 7)]
    return out


def box(name, x0, y0, z0, x1=None, y1=None, z1=None):
    name = name if ":" in name else M + name
    return (name, x0, y0, z0, x0 if x1 is None else x1, y0 if y1 is None else y1, z0 if z1 is None else z1)


def st(name, x, y, z, **states):
    """One block with states. (a double underscore in a name stands for a colon: minecraft__cardinal_direction)"""
    return ({"id": name if ":" in name else M + name, "st": {k.replace("__", ":"): v for k, v in states.items()}}, x, y, z, x, y, z)


def ours(name, x, y, z, side="south"):
    return st(H + name, x, y, z, minecraft__cardinal_direction=side)


def nest(x, z):
    return box(H + "nest", x, 1, z)


def riders(points, n, speed, pose="sit", spread=False):
    """n hamsters one behind the other on the same loop. Each starts at the lowest point (they set off one after another);
    spread: each somewhere else on a loop that is flat."""
    low = min(range(len(points)), key=lambda i: points[i][1])
    points = [tuple(round(v, 2) for v in p) for p in points[low:] + points[:low]]
    out = []
    for i in range(n):
        k = i * len(points) // n if spread else 0
        mine = points[k:] + points[:k]
        out.append((*mine[0], 0, "loop", dict(loop=mine, speed=round(speed * (1 + .07 * i), 2), pose=pose)))
    return out


def track(wide=3.0):
    """Twelve points once round a room, on its floor, not through the ladder's corner."""
    a, b, c = 5.6 - wide, 5.4 + wide, 1.0
    return [(x, 1.0, z) for x, z in ((5.5, a), (a + c, a), (a, a + c), (a, 5.5), (a, b - c), (a + c, b), (5.5, b), (6.6, 7.6), (7.6, 6.6), (b, 5.5), (b, a + c), (b - c, a))]


ROOMS = []


def spot_more(s):
    more = dict(s[5]) if len(s) > 5 else {}
    if "loop" in more:
        more["loop"] = [dict(x=x, y=y, z=z) for x, y, z in more["loop"]]
    return more


def room(key, name, price, pay, need, color, floor, what, blocks, spots, floor2=None, lamp="sea_lantern", glass=None, bowls=(), grow=(), props=(), joy=6, beds=2, **more):
    ROOMS.append(dict(key=key, name=name, price=price, pay=pay, need=need, color=color, what=what, blocks=shell(color, floor, floor2, lamp, glass) + list(blocks),
                      spots=[dict(x=s[0], y=s[1], z=s[2], yaw=s[3], do=s[4], **spot_more(s)) for s in spots], bowls=[dict(at=b[:3], x=b[3], z=b[4], yaw=b[5]) for b in bowls],
                      grow=[dict(at=g[:3], what=g[3], **({"side": g[4]} if len(g) > 4 else {})) for g in grow], props=[dict(id=H + p[0], x=p[1], y=p[2], z=p[3], yaw=p[4]) for p in props], joy=joy, beds=beds, **more))


room("home", "Cozy Home", 0, 3, 0, "orange", "birch_planks", "Where it all begins: a food bowl, two nests, the Habitat Computer and the front door.",
     [box("yellow_carpet", 1, 1, 7, 3, 1, 9), ours("computer", 2, 1, 1), box("barrel", 1, 1, 1), box("hay_block", 3, 1, 1), nest(8, 2), nest(9, 3), box("lantern", 9, 1, 1),
      box(H + "bowl", 2, 1, 8), ours("bottle", 1, 1, 8, "east")],
     [(8.5, 1.25, 2.5, 45, "sleep"), (9.4, 1.25, 3.5, 90, "sleep"), (3.3, 1, 7.4, 135, "sit"), (3, 1, 3.2, -45, "sit")],
     bowls=[(2, 1, 8, 3.3, 8.5, 90)], joy=3)
room("kitchen", "Snack Kitchen", 60, 3, 0, "red", "white_concrete", "Three big food bowls, a fridge and a cake. The fuller the bowls, the longer everybody stays happy.",
     [box("smooth_quartz", 1, 1, 1, 3, 1, 1), box("cake", 2, 2, 1), box("furnace", 1, 1, 1), box("iron_block", 9, 1, 1, 9, 2, 1), box("smooth_quartz", 7, 1, 1, 8, 1, 1), st("flower_pot", 8, 2, 1),
      box("melon_block", 1, 1, 9), box("pumpkin", 2, 1, 9), box("hay_block", 1, 1, 8), box(H + "bowl", 2, 1, 2), box(H + "bowl", 8, 1, 2), box(H + "bowl", 2, 1, 8)],
     [(4.2, 1, 3.2, 90, "sit"), (6.9, 1, 3.4, -135, "sit")], floor2="red_concrete",
     bowls=[(2, 1, 2, 3.3, 3.1, 135), (8, 1, 2, 7.6, 3.2, -135), (2, 1, 8, 3.3, 8.2, 90)], joy=5)
room("bath", "Bath Room", 90, 4, 0, "light_blue", "white_concrete", "A bubble tub, a shower and a sand bath. Dirty hamsters come here by themselves and leave squeaky clean!",
     [box(H + "bubbles", 1, 1, 1, 2, 1, 2), box("quartz_slab", 3, 1, 1, 3, 1, 3), box("quartz_slab", 1, 1, 3, 2, 1, 3), box("light_blue_wool", 1, 2, 3), box("light_blue_wool", 7, 1, 1), box("pink_wool", 7, 2, 1),
      box("light_blue_concrete", 9, 1, 1, 9, 4, 1), box(H + "shower", 8, 4, 2), box(H + "puddle", 8, 1, 2), box(H + "puddle", 9, 1, 2), box(H + "puddle", 8, 1, 3),
      box("smooth_sandstone", 1, 0, 7, 3, 0, 9), box("smooth_sandstone_slab", 1, 1, 9, 3, 1, 9), box("smooth_sandstone_slab", 1, 1, 7, 1, 1, 8)],
     [(2, 1.15, 2, -45, "bath"), (2.9, 1.15, 1.6, 90, "bath"), (8.6, 1, 2.9, 180, "bath"), (2.6, 1, 8.2, 90, "dig"), (3.3, 1, 8.7, 0, "dig")], floor2="light_blue_concrete", joy=8, wash=True)
room("burrow", "Sleepy Burrow", 120, 5, 2, "brown", "brown_wool", "Six soft nests, books and little lanterns. Four extra hamsters can live here!",
     [nest(1, 1), nest(3, 1), nest(7, 1), nest(9, 1), nest(1, 9), nest(3, 9), box("bookshelf", 2, 1, 1), box("lantern", 2, 2, 1), box("bookshelf", 8, 1, 1), box("lantern", 8, 2, 1), box("bookshelf", 2, 1, 9),
      box("lantern", 2, 2, 9), box("purple_carpet", 4, 1, 4, 6, 1, 6)],
     [(1.5, 1.25, 1.6, 0, "sleep"), (3.5, 1.25, 1.6, 0, "sleep"), (7.5, 1.25, 1.6, 0, "sleep"), (9.5, 1.25, 1.6, 0, "sleep"), (1.5, 1.25, 9.4, 180, "sleep"), (3.5, 1.25, 9.4, 180, "sleep")],
     lamp="ochre_froglight", joy=5, beds=6)
room("wheel", "Wheel Room", 180, 7, 3, "blue", "light_gray_concrete", "Three giant hamster wheels. Every hamster that runs in one makes electricity: 3 extra dollars at each pay-day!",
     [], [(2.5, 1.32, 2.5, 0, "run"), (8.5, 1.32, 2.5, 0, "run"), (2.5, 1.32, 8.5, 180, "run")],
     floor2="light_blue_concrete", props=[("wheel", 2.5, 1, 2.5, 0), ("wheel", 8.5, 1, 2.5, 180), ("wheel", 2.5, 1, 8.5, 0)], joy=9, extra=3)
room("ballpit", "Ball Pit", 280, 10, 5, "yellow", "yellow_wool", "Hundreds of soft, bright balls. Jump in!",
     [box(H + "balls", 1, 1, 1, 3, 1, 3), box(H + "balls", 7, 1, 1, 9, 1, 3), box(H + "balls", 1, 1, 7, 3, 1, 9), box("lime_wool", 1, 1, 1, 1, 2, 1), box("red_wool", 9, 1, 1, 9, 2, 1), box("light_blue_wool", 1, 1, 9, 1, 2, 9)],
     [(2.6, 1.3, 2.6, -45, "swim"), (8.2, 1.3, 2.6, 45, "swim"), (2.6, 1.3, 8.2, -135, "swim"), (3.4, 1.3, 1.8, 0, "swim"), (7.6, 1.3, 1.7, 0, "swim")], joy=10)
room("garden", "Veggie Garden", 400, 13, 7, "lime", "grass_block", "Vegetables and fruit grow here. Tap a ripe patch to pick free food!",
     [box(H + "veg_patch", 1, 1, 1, 2, 1, 2), box(H + "berry_patch", 8, 1, 1, 9, 1, 2), box("moss_carpet", 1, 1, 7, 3, 1, 9), box("azalea", 1, 1, 9), box("flowering_azalea", 1, 1, 7), box("dandelion", 3, 1, 9),
      box("poppy", 3, 1, 1), box("cornflower", 7, 1, 1), box("oak_log", 2, 1, 9)],
     [(3.3, 1, 2.8, 135, "dig"), (7.5, 1, 2.8, -135, "eat"), (2.8, 1, 8, 90, "dig"), (3.4, 1, 7.4, 0, "sit")],
     grow=[(1, 1, 1, "veg"), (2, 1, 1, "veg"), (1, 1, 2, "veg"), (2, 1, 2, "veg"), (8, 1, 1, "fruit"), (9, 1, 1, "fruit"), (8, 1, 2, "fruit"), (9, 1, 2, "fruit")], joy=8)
room("nuttree", "Nut Tree House", 550, 17, 9, "green", "oak_planks", "A real tree in a room! Tap the branches when nuts have grown on them.",
     [box("oak_log", 1, 1, 1, 1, 4, 1), st("oak_leaves", 1, 5, 1, persistent_bit=True), *[st("oak_leaves", x, 4, z, persistent_bit=True) for x, z in ((2, 1), (3, 1), (1, 2), (1, 3), (2, 2))],
      box(H + "nut_branch", 2, 3, 1), box(H + "nut_branch", 1, 3, 2), box("oak_log", 9, 1, 1, 9, 4, 1), *[st("oak_leaves", x, 4, z, persistent_bit=True) for x, z in ((8, 1), (7, 1), (9, 2), (9, 3), (8, 2))],
      box(H + "nut_branch", 8, 3, 1), box(H + "nut_branch", 9, 3, 2), box("oak_planks", 1, 1, 8, 2, 1, 9), box("oak_planks", 1, 2, 9), box("barrel", 3, 1, 9)],
     [(2.6, 1, 2.6, 135, "eat"), (8.2, 1, 2.6, -135, "eat"), (2.2, 2, 8.6, -135, "sit"), (3.4, 1, 7.6, -45, "sit")],
     grow=[(2, 3, 1, "nut"), (1, 3, 2, "nut"), (8, 3, 1, "nut"), (9, 3, 2, "nut")], joy=9)
room("playground", "Playground", 750, 22, 11, "magenta", "pink_concrete", "Steps, a tower and soft blocks to climb. King of the castle!",
     [box("yellow_wool", 3, 1, 1), box("orange_wool", 2, 1, 1, 2, 2, 1), box("red_wool", 1, 1, 1, 1, 3, 1), box("light_blue_wool", 1, 1, 2, 1, 2, 2), box("lime_wool", 1, 1, 3),
      box("purple_wool", 9, 1, 1, 9, 2, 1), box("magenta_wool", 8, 1, 1), box("magenta_wool", 9, 1, 2), box("lime_wool", 1, 1, 9, 1, 3, 9), box("yellow_wool", 2, 1, 9, 2, 2, 9), box("light_blue_wool", 3, 1, 9), box("orange_wool", 1, 1, 8, 1, 2, 8)],
     [(1.5, 4, 1.5, -45, "dance"), (9.5, 3, 1.5, 45, "happy"), (1.5, 4, 9.5, -135, "dance"), (3.4, 2, 1.5, 0, "happy"), (3.4, 2, 9.4, 180, "happy")], floor2="magenta_concrete", joy=11)
room("cheese", "Cheese Cellar", 1000, 28, 13, "yellow", "spruce_planks", "Two cheese makers and a mountain of cheese. Tap a cheese maker when it blinks for free cheese!",
     [ours("cheese_maker", 2, 1, 1), ours("cheese_maker", 8, 1, 1), box(H + "cheese_block", 1, 1, 7, 2, 1, 9), box(H + "cheese_block", 1, 2, 8, 1, 2, 9), box(H + "cheese_block", 1, 3, 9), box("barrel", 1, 1, 1), box("barrel", 9, 1, 1),
      box("lantern", 1, 2, 1), box("lantern", 9, 2, 1)],
     [(3.5, 1, 8.4, 90, "eat"), (2.5, 2, 7.5, 90, "eat"), (2.5, 1, 2.8, 180, "sit"), (8.5, 1, 2.8, 180, "sit")], lamp="ochre_froglight", glass="orange",
     grow=[(2, 1, 1, "cheese"), (8, 1, 1, "cheese")], joy=10)
room("disco", "Disco Den", 1500, 39, 16, "purple", "magenta_concrete", "Lights, music, and a floor that glows. Look at them dance!",
     [box("verdant_froglight", 4, 0, 4), box("pearlescent_froglight", 6, 0, 4), box("pearlescent_froglight", 4, 0, 6), box("verdant_froglight", 6, 0, 6), box("ochre_froglight", 5, 0, 5), box("jukebox", 1, 1, 1), box("noteblock", 1, 2, 1),
      box("noteblock", 2, 1, 1), box("jukebox", 9, 1, 1), box("noteblock", 9, 2, 1), box("noteblock", 8, 1, 1), box("jukebox", 1, 1, 9), box("noteblock", 1, 2, 9), box("noteblock", 2, 1, 9), box(H + "disco_ball", 5, 5, 5)],
     [(3.6, 1, 3.6, -45, "dance"), (7.4, 1, 3.6, 45, "dance"), (3.6, 1, 7.4, -135, "dance"), (2.6, 1, 2.8, -45, "dance"), (8.4, 1, 2.8, 45, "dance"), (2.8, 1, 8.4, -135, "dance")],
     floor2="purple_concrete", lamp="pearlescent_froglight", joy=12, music=True)
room("movie", "Movie Theater", 2200, 54, 19, "gray", "red_wool", "Tonight: 'The Great Seed Chase'. Five stars, says every hamster.",
     [box("black_concrete", 1, 1, 1, 3, 1, 1), ours("big_screen", 2, 2, 1), box("black_concrete", 7, 1, 1, 9, 1, 1), ours("big_screen", 8, 2, 1), box("red_wool", 1, 1, 7, 3, 1, 7), box("red_wool", 1, 1, 9, 3, 2, 9), box("gold_block", 1, 1, 8), box("cake", 1, 2, 8)],
     [(1.8, 1, 3.4, 180, "sit"), (3.1, 1, 3.4, 180, "sit"), (7.8, 1, 3.4, 180, "sit"), (9.1, 1, 3.4, 180, "sit"), (2, 2, 7.5, 180, "sit"), (3.3, 2, 7.5, 180, "sit")], lamp="ochre_froglight", glass="black", joy=12)
room("pool", "Splash Pool", 3200, 74, 22, "cyan", "smooth_sandstone", "Three warm pools under the palm trees. Hamsters come out clean, too!",
     [*[b for x, z in (A, B, C) for b in (box(H + "puddle", x, 1, z, x + 2, 1, z + 2),)], box("cyan_concrete", 1, 0, 1, 3, 0, 3), box("cyan_concrete", 7, 0, 1, 9, 0, 3), box("cyan_concrete", 1, 0, 7, 3, 0, 9),
      box("jungle_log", 1, 1, 1, 1, 3, 1), st("jungle_leaves", 1, 4, 1, persistent_bit=True), st("jungle_leaves", 2, 4, 1, persistent_bit=True), st("jungle_leaves", 1, 4, 2, persistent_bit=True),
      box("yellow_concrete", 9, 1, 1, 9, 3, 1), box("yellow_concrete", 8, 1, 1, 8, 2, 1), box("orange_wool", 1, 1, 9)],
     [(2.6, 1.05, 2.6, -45, "swim"), (8.2, 1.05, 2.8, 45, "swim"), (2.8, 1.05, 8.2, -135, "swim"), (3.3, 1.05, 1.8, 0, "swim"), (9.5, 4, 1.5, 45, "happy"), (3.6, 1, 7.4, 0, "sit")], joy=13, wash=True)
room("castle", "Hamster Castle", 4800, 105, 25, "light_gray", "stone_bricks", "Two towers and a golden throne. Long live King Hamster!",
     [box("stone_bricks", 1, 1, 1, 3, 2, 3), box("stone_brick_slab", 1, 3, 1), box("stone_brick_slab", 3, 3, 1), box("stone_brick_slab", 1, 3, 3), box("red_carpet", 2, 3, 2), box("stone_bricks", 7, 1, 1, 9, 2, 3), box("stone_brick_slab", 7, 3, 1),
      box("stone_brick_slab", 9, 3, 1), box("stone_brick_slab", 9, 3, 3), box("blue_carpet", 8, 3, 2), box("gold_block", 1, 1, 8), box("gold_block", 1, 1, 9, 1, 3, 9), box("gold_block", 2, 1, 9), box("red_carpet", 2, 1, 8, 3, 1, 8),
      box("lantern", 3, 1, 9)],
     [(2.5, 3.1, 2.5, -45, "happy"), (8.5, 3.1, 2.5, 45, "happy"), (1.6, 2, 8.5, -90, "sit"), (3.4, 1.1, 8.2, 90, "dance"), (4.3, 1, 3.8, 0, "sit")], floor2="polished_andesite", joy=14)
room("space", "Space Station", 7500, 155, 28, "black", "black_concrete", "No gravity in here! One small step for a hamster...",
     [box("white_concrete", 2, 1, 1, 2, 3, 1), box("red_concrete", 2, 4, 1), box("red_concrete", 1, 1, 1), box("red_concrete", 3, 1, 1), box("light_blue_stained_glass", 2, 3, 1), box("end_stone", 7, 1, 1, 9, 1, 2), box("end_stone", 8, 2, 1, 9, 2, 1), box("end_rod", 7, 2, 1),
      box("magenta_concrete", 1, 2, 8, 2, 3, 9), box("purple_concrete", 1, 2, 9, 1, 2, 9), box("end_rod", 3, 1, 9), box("sea_lantern", 5, 0, 5)],
     [(3, 2.6, 3, -45, "float"), (8.2, 2.9, 3, 45, "float"), (3.2, 2.4, 7.8, -135, "float"), (4.6, 3, 4.4, 0, "float"), (8.5, 3, 1.6, 0, "happy")], floor2="blue_concrete", glass="purple", joy=15)
room("palace", "Golden Palace", 12000, 235, 30, "yellow", "gold_block", "Gold, gold and more gold, with statues of the most famous hamster ever. The best room in the world!",
     [ours("statue", 2, 2, 2, "south"), box("quartz_block", 2, 1, 2), ours("statue", 8, 2, 2, "south"), box("quartz_block", 8, 1, 2), box("gold_block", 1, 1, 1, 1, 4, 1), box("gold_block", 9, 1, 1, 9, 4, 1), box("gold_block", 1, 1, 9, 1, 4, 9),
      nest(2, 8), nest(3, 9), box("emerald_block", 1, 1, 8), box("diamond_block", 2, 1, 9), box("red_carpet", 4, 1, 4, 6, 1, 6)],
     [(3.4, 1, 3.6, 135, "happy"), (7.6, 1, 3.6, -135, "happy"), (2.5, 1.25, 8.5, 180, "sleep"), (3.5, 1.25, 9.4, 180, "sleep"), (4.4, 1.1, 5.2, 0, "dance"), (6.6, 1.1, 5.8, 180, "dance")], floor2="quartz_block", glass="white", joy=16, beds=4)

# (a pumpkin on two blocks of real snow comes to life and walks away: the snowman is made of wool)
# more rooms (2026-12-29): in between the others, and two beyond the palace
room("library", "Story Corner", 220, 8, 4, "green", "oak_planks", "Shelves full of hamster stories. Shh! Somebody is reading.",
     [box("bookshelf", 1, 1, 1, 3, 3, 1), box("bookshelf", 1, 1, 2, 1, 2, 3), box("red_carpet", 2, 1, 2, 3, 1, 3), box("bookshelf", 7, 1, 1, 9, 3, 1), box("bookshelf", 9, 1, 2, 9, 2, 3), box("blue_carpet", 7, 1, 2, 8, 1, 3),
      box("bookshelf", 1, 1, 7, 1, 3, 9), box("lantern", 3, 1, 9), nest(2, 8)],
     [(3, 1.1, 3, 135, "sit"), (8, 1.1, 3, -135, "sit"), (2.5, 1.25, 8.5, -90, "sleep"), (3.6, 1, 7.4, 45, "sit")], lamp="ochre_froglight", joy=8)
room("candy", "Candy Shop", 340, 11, 6, "pink", "pink_concrete", "Giant lollipops, cakes and gumballs. Smells delicious!",
     [box("smooth_quartz", 1, 1, 1, 3, 1, 1), box("cake", 1, 2, 1), box("cake", 3, 2, 1), box("white_concrete", 7, 1, 1, 7, 2, 1), box("red_wool", 7, 3, 1), box("white_concrete", 9, 1, 1, 9, 2, 1), box("lime_wool", 9, 3, 1),
      box("white_concrete", 9, 1, 3), box("yellow_wool", 9, 2, 3), box(H + "balls", 1, 1, 7, 2, 1, 9), box("magenta_wool", 1, 1, 9, 1, 2, 9), box("light_blue_wool", 3, 1, 9)],
     [(2.5, 1, 2.8, 180, "eat"), (8.4, 1, 2.8, 180, "happy"), (2.5, 1.3, 8, -90, "swim"), (3.6, 1, 3.6, -45, "dance")], floor2="white_concrete", joy=10)
room("art", "Art Studio", 480, 15, 8, "white", "white_concrete", "Paint pots everywhere, and masterpieces made with tiny paws.",
     [box("white_wool", 1, 2, 1, 3, 4, 1), box("birch_planks", 1, 1, 1, 3, 1, 1), box("red_wool", 1, 4, 1), box("yellow_wool", 2, 3, 1), box("light_blue_wool", 3, 2, 1), box("lime_wool", 3, 4, 1),
      box("birch_planks", 7, 1, 1, 9, 1, 1), box("light_blue_wool", 7, 2, 1, 9, 4, 1), box("orange_wool", 8, 3, 1), box("green_wool", 7, 2, 1, 9, 2, 1),
      box("red_concrete", 1, 1, 9), box("yellow_concrete", 2, 1, 9), box("blue_concrete", 3, 1, 9), box("lime_concrete", 1, 1, 8), box("magenta_concrete", 1, 1, 7),
      box("red_carpet", 2, 1, 3), box("yellow_carpet", 8, 1, 3), box("light_blue_carpet", 3, 1, 7)],
     [(2.5, 1, 2.8, 180, "happy"), (8.5, 1, 2.8, 180, "happy"), (2.6, 1, 8.2, 90, "dig"), (3.7, 1, 7.6, 0, "sit")], joy=10)
room("music", "Music Room", 650, 19, 10, "blue", "birch_planks", "Drums, a piano and a singing hamster band. One, two, squeak!",
     [box("black_concrete", 1, 1, 1, 3, 1, 1), box("quartz_slab", 1, 1, 2, 3, 1, 2), box("black_concrete", 1, 2, 1, 3, 2, 1), box("noteblock", 7, 1, 1), box("noteblock", 9, 1, 1), box("red_wool", 8, 1, 1), box("gold_block", 7, 2, 1), box("gold_block", 9, 2, 1),
      box("jukebox", 1, 1, 9), box("noteblock", 1, 2, 9), box("noteblock", 2, 1, 9), box("purple_carpet", 7, 1, 2, 9, 1, 3)],
     [(2.5, 1, 3.4, 180, "sit"), (8.5, 1.1, 2.6, 0, "dance"), (3, 1, 8.2, -135, "dance"), (3.7, 1, 3.7, -45, "dance")], floor2="light_blue_concrete", joy=11, music=True)
room("snow", "Snow Cabin", 850, 25, 12, "light_blue", "snow", "Let's build a snowman! And then warm up in a cozy nest.",
     [box("white_wool", 1, 1, 1, 1, 2, 1), box("carved_pumpkin", 1, 3, 1), box("snow", 3, 1, 1), box("packed_ice", 2, 0, 2, 3, 0, 3), box("spruce_log", 8, 1, 1), *[st("spruce_leaves", x, y, z, persistent_bit=True) for x, y, z in ((7, 2, 1), (8, 2, 1), (9, 2, 1), (8, 2, 2), (8, 3, 1))],
      box("sea_lantern", 8, 4, 1), box("spruce_planks", 1, 1, 7, 1, 2, 9), box("spruce_planks", 1, 1, 9, 3, 1, 9), nest(2, 8), box("lantern", 3, 2, 9)],
     [(2.8, 1, 2.8, 135, "happy"), (8.5, 1, 3.2, 180, "happy"), (2.5, 1.25, 8.5, -90, "sleep"), (3.6, 1, 3.8, -45, "dig")], floor2="packed_ice", joy=11)
room("jungle", "Jungle Room", 1250, 33, 15, "green", "moss_block", "Vines, melons and secret paths. Did something just roar? No, that was Peanut.",
     [box("jungle_log", 1, 1, 1, 1, 4, 1), *[st("jungle_leaves", x, y, z, persistent_bit=True) for x, y, z in ((2, 4, 1), (3, 4, 1), (1, 4, 2), (1, 4, 3), (2, 4, 2), (9, 4, 2), (8, 4, 1), (9, 1, 3), (1, 2, 9))],
      box("melon_block", 2, 1, 1), box("jungle_log", 9, 1, 1, 9, 4, 1), box("melon_block", 8, 1, 1), box("flowering_azalea", 7, 1, 1), box("azalea", 1, 1, 7), box("jungle_log", 1, 1, 9), box("jungle_planks", 2, 1, 9, 3, 1, 9), box("moss_carpet", 2, 1, 7, 3, 1, 8)],
     [(2.8, 1, 2.8, 135, "dig"), (8, 1, 2.8, -135, "eat"), (2.6, 2, 9.5, 180, "happy"), (3, 1.1, 7.8, 90, "sit"), (7.6, 1, 3.4, 0, "sit")], floor2="grass_block", joy=12)
room("arcade", "Arcade", 1800, 46, 18, "purple", "black_concrete", "Three games: Nut Invaders, Super Hamster Bros and Cheese Racer. New high score!",
     [box("purple_concrete", 1, 1, 1, 3, 1, 1), ours("big_screen", 2, 2, 1), box("magenta_concrete", 7, 1, 1, 9, 1, 1), ours("big_screen", 8, 2, 1), box("yellow_concrete", 1, 1, 7, 1, 3, 7), box("lime_concrete", 1, 1, 8, 1, 2, 8), box("orange_concrete", 1, 1, 9, 1, 3, 9),
      box("pearlescent_froglight", 1, 3, 8), box("gold_block", 3, 1, 9)],
     [(1.9, 1, 2.8, 180, "happy"), (3.2, 1, 2.8, 180, "dance"), (7.8, 1, 2.8, 180, "dance"), (9.1, 1, 2.8, 180, "happy"), (2.6, 1, 8.4, 90, "dance")], floor2="blue_concrete", lamp="pearlescent_froglight", glass="magenta", joy=13)
room("pirate", "Pirate Ship", 2700, 63, 21, "brown", "spruce_planks", "Arrr! Set sail for the treasure of Captain Fluff!",
     [box("oak_planks", 1, 1, 1, 3, 1, 3), box("oak_log", 1, 2, 1, 1, 5, 1), box("white_wool", 2, 3, 1, 3, 4, 1), box("black_wool", 1, 4, 2, 1, 5, 3), box("oak_planks", 7, 1, 1, 9, 2, 1), box("barrel", 9, 1, 3), box("black_concrete", 7, 3, 1), box("black_concrete", 9, 3, 1),
      box("smooth_sandstone", 1, 0, 7, 3, 0, 9), box("gold_block", 1, 1, 9), box("gold_block", 2, 1, 9), box("barrel", 1, 1, 8), box("emerald_block", 3, 1, 9), box("lantern", 1, 2, 9)],
     [(2.6, 2, 2.6, -45, "happy"), (8.5, 3, 1.5, 0, "happy"), (2.8, 1, 8.3, 90, "dig"), (7.8, 1, 2.8, -90, "sit"), (3.6, 1, 7.4, 0, "dance")], lamp="ochre_froglight", glass="light_blue", joy=13)
room("sea", "Under the Sea", 4000, 88, 24, "blue", "prismarine", "Swim between glowing towers. Dirty hamsters come out clean!",
     [box(H + "puddle", 1, 1, 1, 3, 1, 3), box("dark_prismarine", 1, 1, 1, 1, 4, 1), box("sea_lantern", 1, 5, 1), box("pink_wool", 3, 1, 1, 3, 2, 1), box(H + "puddle", 7, 1, 1, 9, 1, 3), box("dark_prismarine", 9, 1, 1, 9, 3, 1), box("sea_lantern", 9, 4, 1), box("orange_wool", 7, 1, 1),
      box("sponge", 1, 1, 9), box("dark_prismarine", 1, 1, 7, 1, 2, 7), box("sea_lantern", 1, 3, 7), box("magenta_wool", 3, 1, 9, 3, 2, 9), box(H + "puddle", 2, 1, 7, 3, 1, 8)],
     [(2.6, 1.05, 2.8, -45, "swim"), (8.2, 1.05, 2.8, 45, "swim"), (2.8, 1.05, 7.8, -135, "swim"), (7.6, 1.05, 2, 0, "swim"), (3, 2.4, 4, 0, "float")], floor2="blue_concrete", glass="cyan", joy=14, wash=True)
room("volcano", "Volcano Cave", 6000, 128, 27, "red", "blackstone", "The floor is lava! (Don't worry, it is only paint.)",
     [box("orange_concrete", 1, 0, 1, 3, 0, 3), box("blackstone", 1, 1, 1, 3, 1, 1), box("blackstone", 1, 2, 1, 2, 3, 1), box("blackstone", 1, 1, 2, 1, 2, 2), box("shroomlight", 1, 4, 1), box("red_concrete", 2, 4, 1), box("orange_concrete", 3, 2, 1),
      box("orange_concrete", 7, 0, 1, 9, 0, 3), box("blackstone", 8, 1, 1, 9, 1, 2), box("shroomlight", 9, 2, 1), box("orange_concrete", 1, 0, 7, 3, 0, 9), box("blackstone", 1, 1, 9, 1, 3, 9), box("shroomlight", 1, 1, 8), box("blackstone", 3, 1, 9)],
     [(2.8, 1, 2.8, -45, "dance"), (8.5, 2, 2.5, 45, "happy"), (3.5, 2, 9.5, 180, "happy"), (2.8, 1, 7.8, 0, "dance"), (7.6, 1, 3.4, 0, "dance")], floor2="red_concrete", lamp="shroomlight", glass="orange", joy=14)
room("gym", "Hamster Gym", 9500, 190, 29, "orange", "light_gray_concrete", "Two more giant wheels (3 extra dollars for every runner) and weights for strong little paws.",
     [box("black_concrete", 1, 1, 8), box("iron_block", 2, 1, 8), box("black_concrete", 3, 1, 8), box("red_wool", 1, 1, 9, 1, 3, 9), box("blue_carpet", 2, 1, 7, 3, 1, 7)],
     [(2.5, 1.32, 2.5, 0, "run"), (8.5, 1.32, 2.5, 0, "run"), (2.6, 2, 8.5, 180, "happy"), (3, 1.1, 7.5, 0, "dance")], floor2="orange_concrete",
     props=[("wheel", 2.5, 1, 2.5, 0), ("wheel", 8.5, 1, 2.5, 180)], joy=15)
room("cloud", "Cloud Nine", 18000, 340, 34, "white", "white_wool", "Float between the clouds, right over the rainbow.",
     [box("white_wool", 1, 1, 1, 3, 1, 2), box("white_wool", 1, 2, 1, 2, 2, 1), box("white_wool", 7, 3, 1, 9, 3, 2), box("white_wool", 1, 2, 8, 2, 2, 9), nest(2, 7),
      *[box(f"{c}_wool", 7 + i % 3, 1 + i // 3, 1) for i, c in enumerate(("red", "orange", "yellow", "lime", "light_blue", "purple"))], box("pearlescent_froglight", 5, 0, 5)],
     [(3, 2.8, 3.2, -45, "float"), (8.2, 4.1, 2, 45, "float"), (3.4, 3, 7.6, -135, "float"), (4.8, 3.2, 4.4, 0, "float"), (2.5, 1.25, 7.5, -90, "sleep")], floor2="light_blue_wool", lamp="pearlescent_froglight", glass="light_blue", joy=17, beds=4)
room("moon", "Cheese Moon", 25000, 460, 38, "yellow", H + "cheese_block", "The moon IS made of cheese! One giant nibble for hamsterkind.",
     [box(H + "cheese_block", 1, 1, 1, 3, 1, 2), box(H + "cheese_block", 1, 2, 1, 2, 2, 1), ours("statue", 1, 3, 1), box("white_concrete", 8, 1, 1, 8, 3, 1), box("red_concrete", 8, 4, 1), box("red_concrete", 7, 1, 1), box("red_concrete", 9, 1, 1),
      ours("cheese_maker", 2, 1, 9, "north"), box("end_rod", 1, 1, 9), box("end_rod", 3, 1, 9), box(H + "cheese_block", 1, 1, 7)],
     [(3.4, 2.4, 3.4, -45, "float"), (8.2, 2.8, 3.2, 45, "float"), (2.6, 2, 2.4, -45, "eat"), (2.5, 1, 8.2, 0, "eat"), (4.6, 3, 7.4, 0, "float")], floor2="end_stone", glass="black", joy=18, beds=4,
     grow=[(2, 1, 9, "cheese", "north")])
# rooms into the millions (2026-12-30). (No pumpkin on iron or copper blocks, and copper only waxed: those come to life or turn green)
room("bowling", "Bowling Alley", 5500, 118, 26, "red", "cyan_concrete", "Two real lanes with ten pins each. Roll the ball, knock them all down... STRIKE!",
     [*[b for x in (1, 7) for b in (box("black_concrete", x, 0, 1, x + 2, 0, 6), box("birch_planks", x + 1, 0, 1, x + 1, 0, 6), box("red_concrete", x, 2, 1, x + 2, 2, 1), box("black_concrete", x, 3, 1, x + 2, 4, 1),
                                    ours("big_screen", x + 1, 3, 2))],
      box("red_wool", 1, 1, 7, 1, 1, 9), box("white_wool", 1, 1, 8), box("smooth_quartz", 2, 1, 9, 3, 1, 9), box("cake", 3, 2, 9), box("lime_carpet", 2, 1, 7, 3, 1, 8), box(H + "disco_ball", 5, 5, 5)],
     [(2.5, 1, 6.6, 180, "happy", {"time": 16, "bowl": True}), (8.5, 1, 6.6, 180, "happy", {"time": 16, "bowl": True}), (1.5, 2, 7.5, -90, "sit"), (1.5, 2, 8.5, -90, "sit"), (3.4, 1.1, 7.6, 160, "dance")],
     floor2="white_concrete", lamp="ochre_froglight", glass="light_blue", props=[("lane", 2.5, 1, 3.85, 180), ("lane", 8.5, 1, 3.85, 180)], joy=15)
room("pizza", "Pizza Place", 160, 6, 3, "red", "white_concrete", "Hamster-size pizza with extra cheese, fresh from the oven.",
     [box("red_concrete", 1, 1, 1, 3, 1, 1), box("orange_concrete", 1, 2, 1), box(H + "cheese_block", 2, 2, 1), box("furnace", 9, 1, 1), box("brick_block", 8, 1, 1, 8, 2, 1), box("brick_block", 9, 2, 1, 9, 4, 1), box("barrel", 1, 1, 9), box("red_carpet", 2, 1, 7, 3, 1, 8), box("lantern", 1, 2, 9)],
     [(2.5, 1, 2.8, 180, "eat"), (8.5, 1, 2.8, 180, "sit"), (2.8, 1.1, 7.8, 90, "eat"), (3.6, 1, 3.6, -45, "happy")], floor2="lime_concrete", lamp="ochre_froglight", joy=8)
room("lab", "Science Lab", 1500, 40, 17, "cyan", "white_concrete", "Professor Nibbles mixes something green. It bubbles! Stand back!",
     [box("iron_block", 1, 1, 1, 3, 1, 1), box("lime_stained_glass", 1, 2, 1), box("magenta_stained_glass", 2, 2, 1), box("yellow_stained_glass", 3, 2, 1), box("white_concrete", 7, 1, 1, 9, 1, 1), ours("big_screen", 8, 2, 1), box("lime_wool", 1, 1, 7), box("lime_stained_glass", 1, 1, 9, 1, 3, 9),
      box("sea_lantern", 1, 4, 9), box("iron_block", 2, 1, 9)],
     [(2.5, 1, 2.8, 180, "happy"), (8.4, 1, 2.8, 180, "sit"), (2.8, 1, 8, 90, "dance"), (3.6, 1, 3.8, -45, "sit")], floor2="light_gray_concrete", joy=12)
room("museum", "Dinosaur Museum", 3600, 82, 23, "gray", "smooth_sandstone", "The Nibblesaurus lived a very long time ago. Look at those teeth!",
     [box("bone_block", 1, 1, 1, 1, 3, 1), box("bone_block", 2, 3, 1, 3, 3, 1), box("bone_block", 3, 1, 1, 3, 2, 1), box("bone_block", 1, 4, 1), box("bone_block", 1, 4, 2), box("stone_bricks", 7, 1, 1, 9, 1, 1), box("bone_block", 8, 2, 1), box("glass", 7, 2, 1), box("glass", 9, 2, 1),
      box("smooth_sandstone_slab", 1, 1, 7, 3, 1, 9), box("bone_block", 1, 1, 9), box("red_carpet", 8, 1, 3)],
     [(2.6, 1, 2.8, 180, "scared"), (8.5, 1.1, 3.3, 180, "sit"), (2.8, 1.5, 7.8, 135, "dig"), (3.7, 1, 3.7, -45, "happy")], floor2="polished_andesite", joy=13)
room("ice", "Ice Palace", 40000, 700, 42, "light_blue", "packed_ice", "Towers of blue ice, and a slide for brave little bottoms.",
     [box("blue_ice", 1, 1, 1, 1, 5, 1), box("blue_ice", 2, 1, 1, 2, 3, 1), box("blue_ice", 1, 1, 2, 1, 3, 2), box("sea_lantern", 2, 4, 1), box("blue_ice", 9, 1, 1, 9, 5, 1), box("blue_ice", 8, 1, 1, 8, 2, 1), box("blue_ice", 9, 1, 2, 9, 2, 2), box("sea_lantern", 8, 3, 1),
      box("diamond_block", 1, 1, 9), box("blue_ice", 1, 2, 9, 1, 4, 9), box("light_blue_carpet", 2, 1, 7, 3, 1, 8), box("snow", 3, 1, 9)],
     [(2.8, 1, 2.8, -45, "dance"), (8.2, 1, 2.9, 45, "happy"), (2.8, 1.1, 7.8, -135, "sit"), (3.8, 1, 3.4, 0, "dance")], floor2="blue_ice", glass="white", joy=18, beds=4)
room("dragon", "Dragon's Lair", 65000, 1050, 46, "red", "polished_blackstone", "A friendly dragon guards the gold. He only breathes warm air.",
     [box("red_wool", 1, 1, 1, 3, 2, 2), box("red_wool", 2, 3, 1, 3, 4, 2), box("yellow_wool", 2, 5, 1), box("yellow_wool", 3, 5, 1), box("black_concrete", 3, 4, 2), box("orange_wool", 3, 3, 2), box("yellow_wool", 1, 3, 1),
      box("gold_block", 7, 1, 1, 9, 1, 2), box("gold_block", 8, 2, 1, 9, 2, 1), box("emerald_block", 9, 3, 1), box("gold_block", 1, 1, 8, 2, 1, 9), box("shroomlight", 1, 2, 9), box("raw_gold_block", 3, 1, 9)],
     [(8.4, 2, 2.5, 45, "happy"), (2.6, 2, 8.4, -135, "sit"), (3.4, 1, 3.6, 135, "scared"), (7.6, 1, 3.4, 0, "dance")], floor2="blackstone", lamp="shroomlight", glass="orange", joy=18, beds=4)
room("race", "Race Track", 100000, 1500, 50, "white", "black_concrete", "Three wheels, one winner! Every runner makes 3 extra dollars.",
     [], [(2.5, 1.32, 2.5, 0, "run"), (8.5, 1.32, 2.5, 0, "run"), (2.5, 1.32, 8.5, 180, "run"), (4.6, 1, 4.6, -45, "happy"), (6.4, 1, 6.4, 135, "dance")], floor2="white_concrete", glass="red",
     props=[("wheel", 2.5, 1, 2.5, 0), ("wheel", 8.5, 1, 2.5, 180), ("wheel", 2.5, 1, 8.5, 0)], joy=19, beds=4)
room("wizard", "Wizard Tower", 160000, 2200, 55, "purple", "purpur_block", "Books of spells and a bubbling pot. Abra-ca-SQUEAK!",
     [box("bookshelf", 1, 1, 1, 3, 4, 1), box("bookshelf", 1, 1, 2, 1, 3, 2), box("amethyst_block", 1, 4, 2), box("obsidian", 8, 1, 1, 9, 1, 2), box("purple_stained_glass", 8, 2, 1), box("lime_stained_glass", 9, 2, 1), box("end_rod", 9, 2, 2), box("crying_obsidian", 1, 1, 9, 1, 2, 9), box("end_rod", 1, 3, 9),
      box("purple_carpet", 2, 1, 7, 3, 1, 8), box("lantern", 3, 1, 9)],
     [(3.2, 2.4, 3.2, -45, "float"), (8.2, 1, 3.3, 180, "dance"), (2.8, 1.1, 7.8, -135, "sit"), (4.6, 2.8, 7, 0, "float")], floor2="purple_concrete", lamp="pearlescent_froglight", glass="magenta", joy=20, beds=4)
room("crystal", "Crystal Cave", 250000, 3200, 60, "magenta", "calcite", "Everything glitters. The crystals hum when a hamster walks by.",
     [box("amethyst_block", 1, 1, 1, 1, 4, 1), box("amethyst_block", 2, 1, 1, 2, 2, 1), box("amethyst_block", 1, 1, 2, 1, 2, 2), box("magenta_stained_glass", 1, 5, 1), box("magenta_stained_glass", 2, 3, 1), box("magenta_stained_glass", 1, 3, 2), box("amethyst_block", 9, 1, 1, 9, 3, 1),
      box("light_blue_stained_glass", 9, 4, 1), box("diamond_block", 8, 1, 1), box("light_blue_stained_glass", 8, 2, 1), box("amethyst_block", 1, 1, 9, 1, 2, 9), box("pink_stained_glass", 1, 3, 9), box("emerald_block", 2, 1, 9), box("lime_stained_glass", 2, 2, 9), box("pearlescent_froglight", 5, 0, 5)],
     [(3, 1, 2.8, -45, "happy"), (8.2, 1, 2.8, 45, "dance"), (2.8, 1, 8, -135, "dig"), (3.8, 1, 7.2, 0, "sit")], floor2="amethyst_block", lamp="pearlescent_froglight", glass="purple", joy=20, beds=4)
room("robot", "Robot Factory", 400000, 4700, 66, "light_gray", "iron_block", "Beep boop squeak! These robots brush, tickle and dance.",
     [box("light_gray_concrete", 2, 1, 1, 2, 2, 1), box("iron_block", 1, 3, 1, 3, 3, 1), box("cyan_concrete", 2, 4, 1), box("redstone_block", 2, 5, 1), box("light_gray_concrete", 8, 1, 1, 8, 2, 1), box("waxed_copper", 7, 3, 1, 9, 3, 1), box("lime_concrete", 8, 4, 1), box("sea_lantern", 8, 5, 1),
      box("yellow_concrete", 1, 1, 9), box("black_concrete", 2, 1, 9), box("yellow_concrete", 3, 1, 9), box("waxed_copper", 1, 1, 7), box("redstone_block", 1, 2, 9)],
     [(2.5, 1, 2.8, 0, "dance"), (8.5, 1, 2.8, 0, "dance"), (2.8, 1, 7.8, 0, "happy"), (3.7, 1, 3.7, -45, "sit")], floor2="gray_concrete", glass="cyan", joy=21, beds=4)
room("vault", "Treasure Vault", 650000, 7000, 72, "black", "polished_deepslate", "Mountains of gold and jewels. Even the Robber King only dreams of this.",
     [box("gold_block", 1, 1, 1, 3, 1, 3), box("gold_block", 1, 2, 1, 2, 2, 2), box("gold_block", 1, 3, 1), box("diamond_block", 3, 2, 1), box("diamond_block", 7, 1, 1, 9, 1, 2), box("diamond_block", 8, 2, 1, 9, 2, 1), box("emerald_block", 9, 3, 1),
      box("emerald_block", 1, 1, 8, 2, 1, 9), box("lapis_block", 1, 2, 9), box("redstone_block", 3, 1, 9), box("gold_block", 5, 0, 5)],
     [(2.6, 2, 3.4, -45, "dig"), (8.4, 2, 2.5, 45, "happy"), (2.6, 2, 8.5, -135, "happy"), (3.7, 1, 7.4, 0, "dance")], floor2="gold_block", lamp="ochre_froglight", glass="yellow", joy=22, beds=4)
room("rainbow", "Rainbow Kingdom", 1000000, 10000, 80, "pink", "white_wool", "ONE MILLION DOLLARS! At the end of the rainbow live the happiest hamsters.",
     [*[box(f"{c}_wool", 1, 1 + i, 1, 3, 1 + i, 1) for i, c in enumerate(("purple", "light_blue", "lime", "yellow", "red"))], *[box(f"{c}_wool", 7, 1 + i, 1, 9, 1 + i, 1) for i, c in enumerate(("purple", "light_blue", "lime", "yellow", "red"))],
      *[box(f"{c}_wool", 1, 1 + i, 9) for i, c in enumerate(("purple", "light_blue", "lime", "yellow", "red"))], box("gold_block", 2, 1, 9), box("pearlescent_froglight", 3, 1, 9), box("pearlescent_froglight", 5, 0, 5)],
     [(3, 2.6, 3.2, -45, "float"), (8, 2.8, 3.2, 45, "float"), (2.8, 1, 7.8, -135, "dance"), (3.8, 1, 3.8, -45, "happy"), (7.2, 1, 3.8, 45, "happy")], floor2="pink_wool", lamp="pearlescent_froglight", glass="light_blue", joy=24, beds=6)
room("alien", "Alien Planet", 2500000, 20000, 90, "lime", "warped_wart_block", "Greetings, Earth hamster! We come in peace. Do you have cheese?",
     [box("light_gray_concrete", 1, 3, 1, 3, 3, 3), box("lime_stained_glass", 2, 4, 2), box("lime_stained_glass", 2, 1, 2, 2, 2, 2), box("lime_concrete", 8, 1, 1, 8, 2, 1), box("lime_concrete", 7, 3, 1, 9, 4, 1), box("black_concrete", 7, 4, 1), box("black_concrete", 9, 4, 1), box("verdant_froglight", 8, 5, 1),
      box("purple_wool", 1, 1, 9, 1, 2, 9), box("shroomlight", 1, 3, 9), box("magenta_wool", 3, 1, 9), box("verdant_froglight", 5, 0, 5)],
     [(3.4, 1.8, 3.6, -45, "float"), (8.4, 1, 2.8, 180, "happy"), (2.8, 1, 7.8, 0, "dance"), (4.8, 3, 7.2, 0, "float")], floor2="purple_concrete", lamp="verdant_froglight", glass="green", joy=25, beds=6)
room("time", "Time Machine", 5000000, 35000, 100, "blue", "waxed_copper", "Back to the dinosaurs, or off to the year 3000? Tick, tock, squeak!",
     [box("gold_block", 1, 1, 1, 3, 1, 1), box("white_concrete", 1, 2, 1, 3, 4, 1), box("black_concrete", 2, 3, 1), box("black_concrete", 2, 4, 1), box("gold_block", 1, 5, 1, 3, 5, 1), box("light_blue_stained_glass", 7, 1, 1, 9, 4, 1), box("sea_lantern", 8, 1, 1, 8, 4, 1), box("gold_block", 7, 5, 1, 9, 5, 1),
      box("waxed_copper", 1, 1, 9), box("redstone_block", 2, 1, 9), box("end_rod", 1, 2, 9), box("lapis_block", 3, 1, 9)],
     [(2.5, 1, 2.8, 180, "sit"), (8.2, 2.4, 3.2, 180, "float"), (2.8, 1, 7.8, 0, "happy"), (4.6, 2.8, 4.6, 0, "float")], floor2="blue_concrete", glass="light_blue", joy=26, beds=6)
room("diamond", "Diamond Palace", 10000000, 60000, 115, "cyan", "diamond_block", "TEN MILLION DOLLARS! Every single floor tile is a diamond.",
     [ours("statue", 2, 3, 2, "south"), box("diamond_block", 2, 1, 2, 2, 2, 2), box("diamond_block", 1, 1, 1, 1, 5, 1), ours("statue", 8, 3, 2, "south"), box("diamond_block", 8, 1, 2, 8, 2, 2), box("diamond_block", 9, 1, 1, 9, 5, 1), box("diamond_block", 1, 1, 9, 1, 5, 9),
      nest(2, 8), nest(3, 9), box("blue_carpet", 4, 1, 4, 6, 1, 6)],
     [(3.6, 1, 3.6, 135, "happy"), (7.4, 1, 3.6, -135, "happy"), (2.5, 1.25, 8.5, 180, "sleep"), (3.5, 1.25, 9.4, 180, "sleep"), (4.4, 1.1, 5.2, 0, "dance"), (6.6, 1.1, 5.8, 180, "dance")], floor2="quartz_block", glass="white", joy=28, beds=8)
room("legend", "Hall of Legends", 25000000, 130000, 130, "white", "quartz_block", "TWENTY-FIVE MILLION! Only the greatest hamster keepers of all time have ever seen this room.",
     [*[b for x, z in ((2, 2), (8, 2)) for b in (box("gold_block", x, 1, z), box("diamond_block", x, 2, z), ours("statue", x, 3, z, "south"))], box("emerald_block", 1, 1, 1, 1, 5, 1), box("emerald_block", 9, 1, 1, 9, 5, 1), box("netherite_block", 3, 1, 1), box("netherite_block", 7, 1, 1),
      box("gold_block", 2, 1, 8), ours("statue", 2, 2, 8, "east"), box("emerald_block", 1, 1, 9, 1, 5, 9), nest(3, 9), box("red_carpet", 4, 1, 1, 6, 1, 9), box("gold_block", 5, 0, 5)],
     [(3.7, 1, 3.7, 135, "happy"), (7.3, 1, 3.7, -135, "happy"), (3.8, 1, 7.4, 90, "dance"), (3.5, 1.25, 9.4, 180, "sleep"), (4.8, 3, 5.4, 0, "float"), (6.3, 1.1, 6.2, 180, "dance")], floor2="gold_block", lamp="pearlescent_froglight", glass="yellow", joy=30, beds=8)
# ---- 30 more (2026-12-29): many with rides. A hamster on a ride goes round and round its points, and gets off where it got on.
room("icecream", "Ice Cream Parlor", 140, 5, 3, "pink", "white_concrete", "Seed swirl, carrot crunch or double cheese? One lick of each, please!",
     [box("hay_block", 2, 1, 1), box("pink_wool", 1, 2, 1, 3, 2, 1), box("white_wool", 1, 3, 1, 3, 3, 1), box("red_wool", 2, 4, 1), box("smooth_quartz", 7, 1, 1, 9, 1, 1), box("magenta_wool", 7, 2, 1), box("lime_wool", 8, 2, 1), box("brown_wool", 9, 2, 1),
      box("smooth_quartz", 1, 1, 9), box("cake", 1, 2, 9), box("pink_carpet", 2, 1, 7, 3, 1, 8), box("light_blue_wool", 1, 1, 7)],
     [(2.5, 1, 2.8, 180, "eat"), (8.5, 1, 2.8, 180, "eat"), (2.8, 1.1, 7.8, 45, "sit"), (3.6, 1, 3.6, -45, "happy")], floor2="light_blue_concrete", joy=8)
room("camp", "Camping Trip", 250, 9, 5, "green", "grass_block", "A tent, a warm glow and scary stories. Who brought the marshmallows?",
     [box("orange_wool", 1, 1, 1, 1, 1, 3), box("orange_wool", 3, 1, 1, 3, 1, 3), box("orange_wool", 2, 2, 1, 2, 2, 3), nest(2, 2), box("shroomlight", 8, 1, 2), box("oak_log", 7, 1, 1), box("oak_log", 9, 1, 1), box("oak_log", 9, 1, 3),
      box("spruce_log", 1, 1, 9), *[st("spruce_leaves", x, y, z, persistent_bit=True) for x, y, z in ((1, 2, 9), (2, 2, 9), (1, 2, 8), (1, 3, 9))], box("poppy", 3, 1, 9), box("dandelion", 1, 1, 7)],
     [(2.5, 1.25, 2.4, 0, "sleep"), (8.5, 1, 3.5, 180, "sit"), (7.3, 1, 2.6, -90, "eat"), (3, 1, 7.8, -135, "happy"), (3.8, 1, 7, 0, "dance")], floor2="moss_block", lamp="ochre_froglight", joy=9)
room("school", "Hamster School", 370, 12, 7, "yellow", "birch_planks", "Today's lesson: two nuts plus two nuts is... all gone!",
     [box("oak_planks", 1, 1, 1, 3, 1, 1), box("green_concrete", 1, 2, 1, 3, 3, 1), box("white_concrete", 1, 3, 1), box("white_concrete", 3, 2, 1), box("oak_planks", 7, 1, 1), box("oak_planks", 9, 1, 1), box("red_carpet", 7, 1, 2), box("blue_carpet", 9, 1, 2),
      box("spruce_log", 1, 1, 9), box("blue_wool", 1, 2, 9), box("bookshelf", 2, 1, 9, 3, 1, 9), box("lime_carpet", 2, 1, 8)],
     [(2.5, 1, 2.8, 0, "happy"), (7.5, 1.1, 2.6, 180, "sit"), (9.4, 1.1, 2.6, 180, "sit"), (2.8, 1.1, 7.9, 0, "sit"), (3.8, 1, 3.8, -45, "dance")], floor2="oak_planks", joy=9)
room("bounce", "Bounce Room", 600, 18, 10, "lime", "light_blue_concrete", "The floor goes BOING! You can jump on it, too.",
     [box("slime", 1, 1, 1, 3, 1, 3), box("slime", 7, 1, 1, 9, 1, 3), box("slime", 1, 1, 7, 3, 1, 9), box("red_wool", 1, 1, 1, 1, 3, 1), box("yellow_wool", 9, 1, 1, 9, 3, 1), box("magenta_wool", 1, 1, 9, 1, 3, 9)],
     [(3, 2, 1.8, 0, "bounce"), (1.8, 2, 3, 0, "bounce"), (7.7, 2, 1.8, 0, "bounce"), (8.9, 2, 3, 0, "bounce"), (1.8, 2, 7.8, 0, "bounce"), (3, 2, 8.9, 0, "bounce")], floor2="white_concrete", joy=11)
room("beach", "Sunny Beach", 900, 26, 13, "light_blue", "smooth_sandstone", "Warm water, a sandcastle and a parasol. Hamsters come out clean, too!",
     [box("light_blue_concrete", 1, 0, 1, 3, 0, 3), box(H + "puddle", 1, 1, 1, 3, 1, 3), box("smooth_sandstone", 7, 1, 1, 9, 1, 1), box("smooth_sandstone", 7, 2, 1), box("smooth_sandstone", 9, 2, 1), box("red_wool", 8, 2, 1), box("smooth_sandstone", 9, 1, 2),
      box("birch_log", 1, 1, 9, 1, 3, 9), *[box(f"{'red' if x % 2 else 'white'}_wool", x, 4, 7, x, 4, 9) for x in (1, 2, 3)], box("yellow_carpet", 2, 1, 7, 3, 1, 8), box("melon_block", 3, 1, 9)],
     [(2.6, 1.05, 2.8, -45, "swim"), (3.3, 1.05, 1.7, 0, "swim"), (8, 1, 2.9, 180, "dig"), (2.9, 1.1, 7.8, -135, "sit"), (3.8, 1, 3.9, -45, "dance")], joy=11, wash=True)
room("honey", "Honey House", 1100, 30, 14, "yellow", "honeycomb_block", "Buzz buzz! A very big, very friendly bee lives here. The honey is delicious.",
     [box("honeycomb_block", 1, 1, 1, 3, 1, 1), box("honeycomb_block", 1, 2, 1, 2, 2, 1), box("honey_block", 3, 2, 1), box("honey_block", 1, 3, 1), box("grass_block", 7, 0, 1, 9, 0, 3), box("poppy", 7, 1, 1), box("cornflower", 9, 1, 1), box("dandelion", 8, 1, 1),
      box("yellow_wool", 7, 3, 1), box("black_wool", 8, 3, 1), box("yellow_wool", 9, 3, 1), box("white_wool", 8, 4, 1), box("orange_concrete", 1, 1, 9), box("honey_block", 1, 2, 9), box("orange_concrete", 3, 1, 9), box("honey_block", 3, 2, 9)],
     [(2.5, 1, 2.8, 180, "eat"), (8.5, 1, 2.9, 180, "happy"), (2.6, 1, 7.9, 0, "eat"), (3.8, 1, 3.8, -45, "dance")], floor2="orange_concrete", lamp="ochre_froglight", glass="orange", joy=11)
room("orchard", "Fruit Orchard", 1350, 35, 15, "red", "grass_block", "Berries and nuts grow side by side. Tap what is ripe and fill your basket!",
     [box("oak_log", 1, 1, 1, 1, 4, 1), *[st("oak_leaves", x, 4, z, persistent_bit=True) for x, z in ((2, 1), (3, 1), (1, 2), (1, 3), (2, 2))], st("oak_leaves", 1, 5, 1, persistent_bit=True), box("red_wool", 2, 5, 1), box("red_wool", 1, 5, 2), box(H + "nut_branch", 2, 3, 1), box(H + "nut_branch", 1, 3, 2),
      *[box(H + "berry_patch", x, 1, z) for x, z in ((7, 1), (8, 1), (9, 1), (9, 2), (1, 9), (2, 9))], box("barrel", 1, 1, 7), box("red_wool", 1, 2, 7), box("hay_block", 3, 1, 9)],
     [(2.8, 1, 2.8, 135, "eat"), (8, 1, 2.9, -135, "dig"), (2.4, 1, 8, 0, "eat"), (3.7, 1, 7.4, 45, "sit")], floor2="moss_block", joy=12,
     grow=[(2, 3, 1, "nut"), (1, 3, 2, "nut"), *[(x, 1, z, "fruit") for x, z in ((7, 1), (8, 1), (9, 1), (9, 2), (1, 9), (2, 9))]])
room("kart", "Go-Kart Track", 2500, 59, 20, "red", "gray_concrete", "Every hamster has a kart of its own. Ready... steady... VROOOM!",
     [box("lime_concrete", 4, 0, 4, 6, 0, 6), *[box(f"{'white' if (x + z) % 2 else 'black'}_concrete", x, 0, z) for x in (5, 6) for z in (1, 2, 3)], box("black_concrete", 1, 1, 1, 1, 2, 1), box("yellow_wool", 2, 1, 1), box("black_concrete", 3, 1, 1),
      box("white_concrete", 7, 1, 1), box("gold_block", 8, 1, 1, 8, 2, 1), box("orange_concrete", 9, 1, 1), box("black_concrete", 1, 1, 9), box("yellow_wool", 2, 1, 9), box("black_concrete", 3, 1, 9, 3, 2, 9)],
     [*riders(track(), 4, 4.5, "drive", spread=True), (8.5, 3, 1.5, 0, "happy"), (5.5, 1, 5.5, 0, "dance")], glass="white", joy=13)
room("spa", "Bubble Spa", 2900, 68, 22, "white", "smooth_quartz", "Two bubble tubs, soft towels and quiet music. Ahhhh. Everybody comes out clean.",
     [box(H + "bubbles", 1, 1, 1, 2, 1, 2), box("quartz_slab", 3, 1, 1, 3, 1, 3), box("quartz_slab", 1, 1, 3, 2, 1, 3), box(H + "bubbles", 8, 1, 1, 9, 1, 2), box("quartz_slab", 7, 1, 1, 7, 1, 3), box("quartz_slab", 8, 1, 3, 9, 1, 3), nest(1, 8), nest(2, 9),
      box("pink_wool", 1, 1, 9, 1, 2, 9), box("light_blue_wool", 3, 1, 9), box("lantern", 3, 2, 9), box("azalea", 1, 1, 7)],
     [(2, 1.15, 2, -45, "bath"), (2.9, 1.15, 1.6, 90, "bath"), (9, 1.15, 2, 45, "bath"), (8.1, 1.15, 1.6, -90, "bath"), (1.6, 1.25, 8.5, -90, "sleep"), (3.4, 1, 7.6, 45, "sit")], floor2="pink_concrete", glass="pink", joy=13, wash=True)
room("skate", "Skate Park", 4400, 96, 25, "orange", "light_gray_concrete", "Up the ramp, a bit of air, and down again. Totally radical, dude!",
     [box("smooth_quartz", 1, 1, 2, 3, 1, 2), box("smooth_quartz", 1, 1, 1, 3, 2, 1), box("smooth_quartz", 1, 1, 8, 3, 1, 8), box("smooth_quartz", 1, 1, 9, 3, 2, 9), box("red_concrete", 7, 1, 1, 9, 1, 1), box("magenta_concrete", 7, 2, 1), box("lime_concrete", 9, 2, 1), box("yellow_concrete", 9, 3, 1),
      *[box(f"{c}_concrete", x, 0, z) for c, x, z in (("magenta", 4, 5), ("lime", 6, 4), ("yellow", 5, 6), ("light_blue", 8, 3))]],
     [s for x, v in ((1.8, 4.6), (3.3, 5.2)) for s in riders([(x, 1, 5.5), (x, 1, 3.4), (x, 2, 3.05), (x, 3, 2.05), (x, 4.2, 1.7), (x, 3, 2.05), (x, 2, 3.05), (x, 1, 3.4), (x, 1, 7.6), (x, 2, 7.95), (x, 3, 8.95), (x, 4.2, 9.3), (x, 3, 8.95), (x, 2, 7.95), (x, 1, 7.6)], 1, v, "board")]
     + [(8.5, 2, 1.5, 0, "happy"), (7.7, 1, 3.4, 45, "dance")], glass="light_blue", joy=14)
room("fire", "Fire Station", 5000, 108, 26, "red", "white_concrete", "Ding ding ding! Up the steps and down the pole. The fire truck is ready.",
     [box("red_concrete", 3, 1, 1), box("red_concrete", 2, 1, 1, 2, 2, 1), box("red_concrete", 1, 1, 1, 1, 3, 1), box("iron_bars", 1, 1, 3, 1, 5, 3), box("red_concrete", 7, 1, 1, 9, 1, 2), box("red_concrete", 7, 2, 1), box("light_blue_stained_glass", 8, 2, 1), box("white_concrete", 9, 2, 1),
      box("blue_concrete", 7, 3, 1), box("black_concrete", 7, 1, 2), box("black_concrete", 9, 1, 2), nest(1, 8), nest(2, 9), box("red_wool", 1, 1, 9), box("yellow_wool", 3, 1, 9), box("light_blue_wool", 1, 1, 7)],
     riders([(4.2, 1, 2.8), (4.15, 1, 1.5), (4.05, 2, 1.5), (3.05, 3, 1.5), (2.05, 4, 1.5), (1.5, 4, 1.5), (1.6, 4, 2.6), (1.6, 1, 2.6)], 2, 2.8, "happy") + [(8.5, 2, 2.5, 0, "happy"), (1.6, 1.25, 8.5, -90, "sleep"), (3.4, 1, 7.6, 45, "dance")], floor2="light_gray_concrete", joy=14)
room("spooky", "Spooky House", 7000, 146, 28, "black", "polished_blackstone", "Whoooo! The ghosts are friendly. They only want to play hide and squeak.",
     [box("white_concrete", 1, 1, 1, 3, 4, 1), box("black_concrete", 1, 3, 1), box("black_concrete", 3, 3, 1), box("black_concrete", 2, 2, 1), box("lit_pumpkin", 7, 1, 1), box("lit_pumpkin", 9, 1, 1), box("hay_block", 8, 1, 1), box("lit_pumpkin", 8, 2, 1), box("web", 9, 4, 1),
      box("bookshelf", 1, 1, 9, 2, 2, 9), box("web", 1, 4, 9), box("lantern", 1, 3, 9), box("purple_carpet", 2, 1, 7, 3, 1, 8)],
     [(3, 2.4, 3.2, -45, "float"), (8, 1, 3, 180, "scared"), (3.2, 2.6, 7.4, -135, "float"), (2.7, 1.1, 7.6, 180, "scared"), (4.2, 1, 4.2, -45, "dance")], floor2="purple_concrete", lamp="ochre_froglight", glass="purple", joy=15)
room("circus", "Hamster Circus", 8500, 172, 29, "red", "yellow_concrete", "Ladies and gentlehamsters! See the great Squeakini jump through the hoop!",
     [box("slime", 1, 1, 1, 3, 1, 3), box("blue_wool", 1, 1, 1, 1, 2, 1), *[box(f"{'white' if x % 2 else 'red'}_wool", x, 5, 1) for x in (1, 2, 3, 7, 8, 9)], box("blue_concrete", 7, 1, 1, 9, 1, 1), box("yellow_concrete", 8, 1, 2), box("red_wool", 7, 2, 1),
      box("orange_wool", 2, 1, 7, 2, 1, 9), box("orange_wool", 2, 3, 7, 2, 3, 9), box("yellow_wool", 2, 2, 7), box("yellow_wool", 2, 2, 9)],
     [(1.8, 2, 2.9, 0, "bounce"), (3.1, 2, 2.4, 0, "bounce"), *riders([(4.7, 1, 8.5), (4.1, 1.4, 8.5), (3.3, 2.05, 8.5), (1.5, 2.05, 8.5), (1.5, 1.4, 8.5), (1.5, 2.05, 8.5), (3.3, 2.05, 8.5), (4.1, 1.4, 8.5)], 1, 3.4, "run"), (8.5, 2, 2.5, 0, "dance"), (4.6, 1, 4.6, -45, "happy")],
     floor2="red_concrete", glass="yellow", joy=15, music=True)
room("santa", "Santa's Workshop", 15000, 285, 32, "red", "spruce_planks", "It is always Christmas in here. Ho ho ho! I mean: squeak squeak squeak!",
     [box("spruce_log", 2, 1, 2), *[st("spruce_leaves", x, 2, z, persistent_bit=True) for x in (1, 2, 3) for z in (1, 2, 3)], *[st("spruce_leaves", x, 3, z, persistent_bit=True) for x, z in ((2, 1), (1, 2), (2, 2), (3, 2), (2, 3))], st("spruce_leaves", 2, 4, 2, persistent_bit=True), box("gold_block", 2, 5, 2),
      box("red_wool", 3, 2, 3), box("light_blue_wool", 1, 2, 3), box("yellow_wool", 3, 2, 1), box("red_wool", 7, 1, 1), box("lime_wool", 8, 1, 1), box("light_blue_wool", 9, 1, 1), box("magenta_wool", 8, 2, 1), box("yellow_wool", 9, 1, 2),
      box("red_concrete", 1, 1, 8, 3, 1, 8), box("red_concrete", 1, 2, 8), box("gold_block", 1, 1, 9, 3, 1, 9), box("snow", 1, 1, 7)],
     [(7.8, 1, 2.8, 180, "happy"), (2.8, 2, 8.5, -90, "sit"), (4.2, 1, 3.9, 45, "dance"), (3.6, 1, 7.2, 45, "dig"), (6.6, 1, 6.4, 135, "dance")], floor2="white_wool", lamp="ochre_froglight", glass="green", joy=16, beds=4)
room("surf", "Surf Club", 32000, 570, 40, "cyan", "light_blue_concrete", "Surf's up! Hop on a board and ride the giant wave. Swimmers come out clean.",
     [box(H + "puddle", 1, 1, 1, 3, 1, 3), box(H + "puddle", 7, 1, 1, 9, 1, 3), box(H + "puddle", 1, 1, 7, 3, 1, 9), *[box(f"{'light_blue' if n % 2 else 'blue'}_stained_glass", x, 1, 1, x, h, 1) for n, (x, h) in enumerate(((1, 4), (2, 3), (3, 2), (7, 2), (8, 3), (9, 4)))],
      box("white_wool", 1, 5, 1), box("white_wool", 9, 5, 1), box("blue_stained_glass", 1, 1, 9, 1, 3, 9), box("white_wool", 1, 4, 9)],
     riders([(5.5, 1.1, 2.7), (3.6, 1.6, 2.7), (2.6, 2.6, 3.4), (2.6, 1.5, 5.4), (2.6, 2.6, 7.4), (3.8, 1.6, 8.3), (5.5, 1.2, 7.4), (6.7, 1.6, 6.3), (8.1, 2.4, 5), (8.2, 2.8, 3.4), (7.2, 1.7, 2.7)], 3, 4, "board") + [(3, 1.05, 8.8, 0, "swim"), (8.6, 1.05, 2.4, 45, "swim")],
     glass="light_blue", joy=17, beds=4, wash=True)
room("zipline", "Treetop Zip Line", 50000, 840, 44, "green", "moss_block", "Climb the tree, grab the line and... wheeeeee! Right across the jungle.",
     [box("jungle_log", 1, 1, 1, 1, 5, 1), box("jungle_planks", 1, 2, 1, 3, 2, 2), box("jungle_log", 1, 1, 1, 1, 5, 1), box("jungle_log", 9, 1, 1, 9, 5, 1), box("iron_bars", 2, 5, 2, 8, 5, 2), *[st("jungle_leaves", x, y, z, persistent_bit=True) for x, y, z in ((2, 5, 1), (1, 5, 2), (8, 5, 1), (9, 5, 2), (8, 4, 1), (9, 4, 2), (8, 1, 1), (9, 1, 2))],
      box("jungle_planks", 1, 1, 9, 1, 2, 9), box("jungle_planks", 1, 3, 7, 2, 3, 9), nest(2, 8), box("lantern", 3, 1, 9), box("melon_block", 1, 1, 7)],
     riders([(4.3, 1, 3.3), (4.2, 3, 2.7), (3, 3.05, 2.5), (3.5, 3.7, 2.5), (7.4, 3.5, 2.5), (8.2, 2.9, 2.6), (8.1, 1, 3.6), (7, 1, 3.9)], 3, 3.6, "carried") + [(2.6, 1.25, 8.4, -90, "sleep"), (3.8, 1, 7.4, 45, "happy")], floor2="grass_block", joy=17, beds=4)
room("slide", "Water Slide", 80000, 1250, 48, "light_blue", "white_concrete", "The longest slide in hamster history, and a pool at the end of it. SPLASH!",
     [box("red_concrete", 1, 1, 1, 1, 3, 2), box("orange_concrete", 2, 1, 1, 2, 2, 2), box("yellow_concrete", 3, 1, 1, 3, 1, 2), box("lime_wool", 1, 4, 1), box("light_blue_concrete", 7, 0, 1, 9, 0, 3), box(H + "puddle", 7, 1, 1, 9, 1, 3), box("red_wool", 9, 1, 1, 9, 2, 1),
      box("light_blue_concrete", 1, 0, 7, 3, 0, 9), box(H + "puddle", 1, 1, 7, 3, 1, 9), box("jungle_log", 1, 1, 9, 1, 3, 9), *[st("jungle_leaves", x, 4, z, persistent_bit=True) for x, z in ((1, 9), (2, 9), (1, 8))], *[box("light_blue_carpet", x, 1, 2) for x in (4, 5, 6)]],
     riders([(4.4, 1, 3.7), (1.6, 1, 3.6), (1.5, 4, 3.1), (1.5, 4.05, 2.2), (2.05, 4.05, 2.1), (3.05, 3.05, 2.1), (4.05, 2.05, 2.1), (4.7, 1.15, 2.2), (7.4, 1.1, 2.2), (8.5, 1.05, 2.7), (7.2, 1.05, 3.5)], 4, 4.4, "happy") + [(2.8, 1.05, 7.9, -135, "swim"), (3.4, 1.05, 8.8, 0, "swim")],
     floor2="cyan_concrete", glass="cyan", joy=19, beds=4, wash=True)
room("ninja", "Ninja Dojo", 130000, 1850, 52, "black", "bamboo_planks", "Ninja Nutmeg teaches here. Quick paws, quiet paws. HI-YA!",
     [box("red_concrete", 1, 1, 1, 1, 4, 1), box("red_concrete", 3, 1, 1, 3, 4, 1), box("red_concrete", 1, 5, 1, 3, 5, 1), box("black_concrete", 2, 4, 1), box("hay_block", 7, 1, 1, 7, 2, 1), box("white_wool", 7, 3, 1), box("hay_block", 9, 1, 1, 9, 2, 1), box("white_wool", 9, 3, 1), box("red_wool", 8, 1, 1),
      st("cherry_log", 1, 1, 9), st("cherry_log", 1, 2, 9), *[st("cherry_leaves", x, y, z, persistent_bit=True) for x, y, z in ((1, 3, 9), (2, 3, 9), (1, 3, 8), (1, 4, 9))], box("red_carpet", 2, 1, 8, 3, 1, 8), box("lantern", 3, 1, 9)],
     [*riders(track(), 2, 6, "run", spread=True), (7.5, 1, 2.6, 180, "bonk"), (9.3, 1, 2.6, 180, "bonk"), (2.5, 1, 2.4, 0, "happy"), (2.8, 1.1, 8.4, -135, "sit")], glass="red", joy=19, beds=4)
room("submarine", "Yellow Submarine", 200000, 2700, 57, "yellow", "iron_block", "Dive, dive, dive! Is that a whale? No, it's Biscuit, waving.",
     [box("blue_concrete", 1, 1, 1, 3, 4, 1), box("light_blue_stained_glass", 1, 2, 1, 3, 3, 1), box("orange_wool", 2, 3, 1), box("iron_block", 7, 1, 1, 9, 1, 1), ours("big_screen", 8, 2, 1), box("red_concrete", 7, 1, 2), box("lime_concrete", 9, 1, 2), box("iron_bars", 3, 2, 3, 3, 5, 3),
      box("waxed_copper", 1, 1, 9, 1, 2, 9), box("redstone_block", 2, 1, 9), box("waxed_copper", 3, 1, 9), box("sea_lantern", 1, 3, 9), box("waxed_copper", 1, 1, 7)],
     [(2.4, 1, 2.8, 180, "happy"), (8.5, 1, 2.8, 180, "sit"), (2.8, 1, 7.8, 0, "dig"), (3.7, 1, 4.4, 180, "sit"), (6.6, 1, 6.4, 135, "dance")], floor2="light_gray_concrete", glass="blue", joy=20, beds=4)
room("skydive", "Sky Diving Tunnel", 320000, 3900, 63, "light_blue", "white_concrete", "Three giant fans blow hamsters right up into the air. Look, no paws!",
     [*[b for x, z in (A, B, C) for b in (box("gray_concrete", x, 0, z, x + 2, 0, z + 2), box("sea_lantern", x + 1, 0, z + 1), *[box(f"{c}_stained_glass", x + i, 1, z + k, x + i, 5, z + k) for c, i, k in (("light_blue", 0, 0), ("white", 2, 0), ("white", 0, 2))])], box("yellow_concrete", 5, 0, 5)],
     [s for i, (x, z) in enumerate(((2.5, 2.5), (8.5, 2.5), (2.5, 8.5))) for s in riders([(x, 1.1, z), (x - .2, 4.4, z + .1), (x + .2, 2.7, z - .1), (x, 4.6, z + .2), (x + .1, 2.2, z)], 1, 2.2 + .3 * i, "fly")] + [(4.7, 1, 4.7, 135, "happy"), (6.4, 1, 6.4, 135, "dance")], floor2="light_blue_concrete", glass="white", joy=21, beds=4)
room("hero", "Superhero HQ", 500000, 5700, 69, "blue", "white_concrete", "Is it a bird? Is it a plane? No, it's SUPER HAMSTER! Capes for everybody.",
     [box("gray_concrete", 1, 1, 1, 3, 1, 1), ours("statue", 2, 2, 1), box("red_concrete", 1, 2, 1, 1, 4, 1), box("yellow_concrete", 3, 2, 1, 3, 4, 1), box("black_concrete", 7, 1, 1, 9, 1, 1), ours("big_screen", 8, 2, 1), box("black_concrete", 1, 1, 8, 3, 1, 8), box("light_blue_stained_glass", 2, 2, 8),
      box("black_concrete", 1, 1, 9, 1, 2, 9), box("yellow_concrete", 3, 1, 9), box("yellow_concrete", 5, 0, 5)],
     [*riders([(p[0], y, p[2]) for p, y in zip(track(), (1.2, 2.4, 3.2, 3.6, 3.8, 3.4, 3.2, 3.6, 3.9, 3.4, 2.4, 1.6))], 3, 4.4, "fly"), (8.5, 1, 2.8, 180, "sit"), (4.6, 1, 4.6, 135, "happy")], floor2="red_concrete", glass="red", joy=21, beds=4)
room("factory", "Cheese Factory", 800000, 8400, 76, "yellow", "light_gray_concrete", "Three cheese makers and a snack belt that never stops. Tap a machine when it blinks!",
     [ours("cheese_maker", 2, 1, 1), ours("cheese_maker", 8, 1, 1), ours("cheese_maker", 2, 1, 9, "north"), box(H + "cheese_block", 1, 1, 1, 1, 2, 1), box(H + "cheese_block", 9, 1, 1, 9, 3, 1), box(H + "cheese_block", 1, 1, 9), box("waxed_copper", 3, 1, 1, 3, 3, 1), box("waxed_copper", 7, 1, 1), box("redstone_block", 7, 2, 1), box("waxed_copper", 3, 1, 9, 3, 2, 9),
      box("black_carpet", 2, 1, 2, 8, 1, 2), box("black_carpet", 2, 1, 3, 2, 1, 8), box("black_carpet", 8, 1, 3, 8, 1, 6), box("black_carpet", 3, 1, 8, 6, 1, 8), box("black_carpet", 6, 1, 6, 7, 1, 6), box("black_carpet", 6, 1, 7)],
     [*riders([(5.5, 1.1, 2.6), (2.6, 1.1, 2.6), (2.6, 1.1, 5.5), (2.6, 1.1, 8.5), (6.5, 1.1, 8.5), (6.5, 1.1, 6.5), (8.5, 1.1, 6.5), (8.5, 1.1, 2.6)], 4, 1.8, "eat", spread=True), (4.6, 1, 4.6, 0, "happy"), (6.2, 1, 5.2, 0, "dance")],
     floor2="white_concrete", lamp="ochre_froglight", glass="orange", joy=22, beds=4, grow=[(2, 1, 1, "cheese"), (8, 1, 1, "cheese"), (2, 1, 9, "cheese", "north")])
room("stadium", "Hamster Stadium", 1750000, 15500, 85, "white", "green_concrete", "The Hamster Games! Four runners, one gold medal, and the crowd goes squeak.",
     [box("orange_concrete", 2, 0, 2, 8, 0, 8), box("lime_concrete", 4, 0, 4, 6, 0, 6), box("white_concrete", 5, 0, 2, 5, 0, 3), box("blue_wool", 1, 1, 1, 3, 1, 1), box("white_concrete", 7, 1, 1), box("gold_block", 8, 1, 1), box("orange_concrete", 9, 1, 1), ours("big_screen", 8, 3, 1),
      box("red_wool", 1, 1, 7, 1, 1, 9), box("yellow_wool", 2, 1, 9, 3, 1, 9)],
     [*riders(track(), 4, 5, "run", spread=True), (1.6, 2, 1.5, 0, "happy"), (3.3, 2, 1.5, 0, "dance"), (1.5, 2, 8.4, -90, "happy"), (3.4, 2, 9.4, 180, "sit"), (5.5, 1, 5.5, 0, "happy")], floor2="lime_concrete", glass="light_blue", joy=25, beds=6)
room("atlantis", "Lost City of Atlantis", 3500000, 26500, 95, "cyan", "dark_prismarine", "The golden city at the bottom of the sea. Found by a hamster who only wanted a drink.",
     [box(H + "puddle", 1, 1, 1, 3, 1, 3), box("quartz_block", 1, 1, 1, 1, 3, 1), box("quartz_block", 3, 1, 1, 3, 3, 1), box("quartz_block", 1, 4, 1, 3, 4, 1), box("gold_block", 2, 5, 1), box("gold_block", 2, 1, 1), ours("statue", 2, 2, 1), box(H + "puddle", 7, 1, 1, 9, 1, 3), box("quartz_block", 9, 1, 1, 9, 4, 1), box("sea_lantern", 9, 5, 1),
      box("quartz_block", 7, 1, 1, 7, 2, 1), box("sea_lantern", 7, 3, 1), box("pink_wool", 8, 1, 1), box(H + "puddle", 1, 1, 7, 3, 1, 9), box("gold_block", 1, 1, 9), box("emerald_block", 2, 1, 9), box("sea_lantern", 1, 2, 9), box("orange_wool", 1, 1, 7, 1, 2, 7)],
     [(2.6, 1.05, 2.8, -45, "swim"), (8.2, 1.05, 2.8, 45, "swim"), (2.8, 1.05, 7.9, -135, "swim"), *riders([(p[0], y, p[2]) for p, y in zip(track(), (1.5, 2.2, 2.8, 3.2, 3.0, 2.6, 2.4, 2.8, 3.2, 3.4, 2.8, 2))], 2, 2.4, "swim")], floor2="prismarine", glass="blue", joy=26, beds=6, wash=True)
room("galaxy", "Galaxy Room", 7500000, 48000, 108, "black", "black_concrete", "Float past the planets, all the way round the stars. Next stop: the Milky Whey!",
     [box("orange_wool", 1, 2, 1, 3, 4, 1), box("yellow_wool", 1, 3, 1, 3, 3, 1), box("orange_wool", 1, 2, 2, 1, 3, 2), box("blue_wool", 7, 3, 1, 9, 5, 1), box("lime_wool", 8, 4, 1, 9, 4, 1), box("lime_wool", 7, 5, 1), box("end_stone", 1, 1, 8, 2, 2, 9), box("end_rod", 3, 1, 9), box("end_rod", 7, 1, 1), box("end_rod", 3, 1, 1),
      box(H + "disco_ball", 5, 5, 5), *[box("sea_lantern", x, 0, z) for x, z in ((2, 2), (8, 3), (4, 7), (6, 5), (3, 5))]],
     [s for i, a in enumerate((0, 2.1, 4.2)) for s in riders([(5.5 + 2.6 * math.sin(a + k * .5236), 2.7 + 1.4 * math.cos(k * .5236), 5.3 + 2.4 * math.cos(a + k * .5236)) for k in range(12)], 1, 2 + .2 * i, "float")] + [(3.4, 2.4, 7.4, -135, "float"), (4.6, 1, 4.6, 135, "happy")],
     floor2="blue_concrete", lamp="pearlescent_froglight", glass="purple", joy=27, beds=6)
room("skycastle", "Castle in the Clouds", 15000000, 85000, 122, "white", "white_wool", "So high up that only flying hamsters can visit. Luckily, all of yours can.",
     [box("quartz_block", 1, 1, 1, 2, 3, 2), box("gold_block", 1, 4, 1), box("light_blue_stained_glass", 2, 2, 2), box("quartz_block", 8, 1, 1, 9, 3, 2), box("gold_block", 9, 4, 1), box("light_blue_stained_glass", 8, 2, 2), box("quartz_block", 3, 1, 1), box("quartz_block", 7, 1, 1),
      box("diamond_block", 1, 1, 8, 1, 3, 8), box("gold_block", 2, 1, 8), box("gold_block", 1, 1, 9), box("gold_block", 1, 1, 7), nest(3, 9), box("light_blue_carpet", 4, 1, 4, 6, 1, 6)],
     [*riders([(p[0], y, p[2]) for p, y in zip(track(), (1.3, 2.6, 3.4, 3.9, 4.1, 3.6, 3.2, 3.6, 4.1, 4.0, 3.2, 2))], 3, 3.8, "fly"), (2.5, 2, 8.5, -90, "sit"), (3.5, 1.25, 9.4, 180, "sleep"), (5.5, 1.1, 5.5, 0, "dance"), (1.6, 4, 2.5, -45, "happy")], floor2="light_blue_wool", lamp="pearlescent_froglight", glass="light_blue", joy=29, beds=8)
room("cheeseverse", "Cheese Universe", 50000000, 240000, 138, "orange", H + "cheese_block", "FIFTY MILLION! Cheese stars, cheese planets, cheese everything. Bring crackers.",
     [ours("cheese_maker", 2, 1, 1), ours("cheese_maker", 8, 1, 1), ours("cheese_maker", 2, 1, 9, "north"), box(H + "cheese_block", 1, 3, 1, 3, 5, 1), box(H + "cheese_block", 1, 4, 2), box("gold_block", 2, 4, 1), box(H + "cheese_block", 7, 3, 1, 9, 4, 1), box("gold_block", 8, 5, 1), box(H + "cheese_block", 1, 1, 7, 1, 3, 7), box("gold_block", 1, 4, 7),
      box("end_rod", 1, 1, 1), box("end_rod", 3, 1, 1), box("end_rod", 7, 1, 1), box("end_rod", 9, 1, 1), box("ochre_froglight", 5, 0, 5)],
     [s for i, a in enumerate((0, 3.1)) for s in riders([(5.5 + 2.5 * math.sin(a + k * .5236), 2.8 + 1.5 * math.cos(k * .5236), 5.4 + 2.3 * math.cos(a + k * .5236)) for k in range(12)], 1, 2.2 + .2 * i, "eat")] + [(2.6, 1, 2.9, 180, "eat"), (8.4, 1, 2.9, 180, "eat"), (2.8, 1, 7.9, 0, "eat"), (4.6, 1, 4.6, 135, "happy")],
     floor2="yellow_concrete", lamp="ochre_froglight", glass="yellow", joy=31, beds=8, grow=[(2, 1, 1, "cheese"), (8, 1, 1, "cheese"), (2, 1, 9, "cheese", "north")])
room("dream", "Dream World", 100000000, 440000, 146, "magenta", "pink_wool", "ONE HUNDRED MILLION! What do hamsters dream about? This. Exactly this.",
     [*[nest(x, z) for x, z in ((1, 2), (3, 2), (1, 8), (3, 8))], box("purple_wool", 1, 1, 1, 3, 2, 1), box("white_wool", 2, 1, 2), box("yellow_wool", 8, 2, 1, 8, 5, 1), box("yellow_wool", 7, 2, 1), box("yellow_wool", 7, 5, 1), box("white_wool", 7, 1, 1, 9, 1, 3), box("light_blue_wool", 1, 1, 9, 3, 2, 9), box("white_wool", 2, 1, 8),
      box("ochre_froglight", 1, 5, 1), box("ochre_froglight", 3, 4, 1), box("ochre_froglight", 9, 4, 1), box("ochre_froglight", 1, 4, 9), box("pearlescent_froglight", 5, 0, 5)],
     [(1.5, 1.25, 2.6, 0, "sleep"), (3.5, 1.25, 2.6, 0, "sleep"), (1.5, 1.25, 8.4, 180, "sleep"), (3.5, 1.25, 8.4, 180, "sleep"), (7.8, 2, 2.9, 0, "bounce"), (9, 2, 2.6, 0, "bounce"),
      *[s for i, a in enumerate((1, 4)) for s in riders([(5.5 + 2.2 * math.sin(a + k * .5236), 2.9 + 1.5 * math.cos(k * .5236), 5.5 + 2 * math.cos(a + k * .5236)) for k in range(12)], 1, 1.7 + .2 * i, "float")]], floor2="purple_wool", lamp="pearlescent_froglight", glass="pink", joy=33, beds=10)
room("coaster", "Super Mega Coaster", 250000000, 1000000, 154, "purple", "black_concrete", "A QUARTER OF A BILLION! The biggest ride ever built for anybody this small.",
     [*[box(f"{c}_concrete", x, 1, z, x, h, z) for c, x, z, h in (("red", 1, 2, 3), ("orange", 1, 1, 4), ("yellow", 3, 1, 2), ("lime", 7, 1, 2), ("light_blue", 9, 1, 4), ("magenta", 9, 3, 3), ("red", 1, 7, 3), ("yellow", 1, 9, 4), ("lime", 3, 9, 2))], box("pearlescent_froglight", 1, 5, 1), box("pearlescent_froglight", 9, 5, 1), box("pearlescent_froglight", 1, 5, 9),
      *[box(f"{c}_concrete", x, 0, z) for c, x, z in (("red", 5, 2), ("yellow", 5, 3), ("lime", 2, 5), ("light_blue", 8, 5), ("magenta", 5, 8), ("orange", 4, 8))], box("gold_block", 5, 0, 5)],
     [*riders([(5.5, 1.05, 2.8), (4, 1.4, 2.8), (2.8, 4.3, 3.2), (2.7, 4.4, 4), (2.7, 1.8, 5.5), (2.7, 3.8, 7.4), (3.2, 4.2, 8.2), (5, 2, 8.2), (6.4, 1.5, 6.8), (8, 2.6, 5.6), (8.3, 4.4, 4), (7.8, 4.3, 2.9), (6.8, 1.6, 2.8)], 4, 5.5, "drive"), (5.5, 1, 5.5, 0, "happy"), (4.5, 1, 6.2, 0, "dance")], floor2="purple_concrete", lamp="pearlescent_froglight", glass="magenta", joy=35, beds=10)
room("universe", "Center of the Universe", 1000000000, 3500000, 165, "black", "diamond_block", "ONE BILLION DOLLARS! Everything goes round and round. In the middle of it all: a hamster.",
     [*[b for x, z, side in ((2, 2, "south"), (8, 2, "south"), (2, 8, "east")) for b in (box("netherite_block", x, 1, z), box("gold_block", x, 2, z), ours("statue", x, 3, z, side))], *[box("pearlescent_froglight", x, 1, z, x, 5, z) for x, z in ((1, 1), (9, 1), (1, 9))], box("emerald_block", 3, 1, 1), box("lapis_block", 7, 1, 1), box("redstone_block", 3, 1, 9),
      box(H + "disco_ball", 5, 5, 5), box("gold_block", 4, 0, 4, 6, 0, 6), box("sea_lantern", 5, 0, 5), nest(1, 7), nest(3, 7)],
     [*[s for i, a in enumerate((0, 1.57, 3.14, 4.71)) for s in riders([(5.4 + 1.9 * math.sin(a + k * .5236), 2.8 + 1.5 * math.cos(k * .5236), 5.4 + 1.9 * math.cos(a + k * .5236)) for k in range(12)], 1, 2.6 + .1 * i, "fly")], (5.5, 1, 5.5, 0, "dance"), (1.5, 1.25, 7.5, -90, "sleep"), (3.5, 1.25, 7.5, -90, "sleep"), (4.4, 1, 3.4, -45, "happy")],
     floor2="black_concrete", lamp="pearlescent_froglight", glass="purple", joy=38, beds=12)
ROOMS.sort(key=lambda r: r["price"])      # (the shop's order)

RAINBOW = ["red", "orange", "yellow", "lime", "light_blue"]


def tube(key, name, price, pay, need, glass, floor, slab, what, **more):
    """glass: the colors of the slices, over and over ("glass" = clear; a block's name = that block). floor, slab: one, or a list to go through.
    zoom: this many times as fast in it.  wash: hamsters who run through come out clean.  notes: every step plays a note.  fx: a particle at every step."""
    slices = [glass[i % len(glass)] for i in range(5)]
    return dict(key=key, name=name, price=price, pay=pay, need=need, glass=[f"{g}_stained_glass" if g in DYES else g for g in slices], floor=floor, slab=slab, what=what, **more)


DYES = ("white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black")
TUBES = [       # five slices from room to room, the cheapest tube first
    tube("clear", "Clear Tube", 25, 1, 0, ["glass"], "white_concrete", "quartz_slab", "See your hamsters zoom through!"),
    tube("leaf", "Leafy Tube", 50, 2, 2, ["green", "glass", "lime", "glass", "green"], "moss_block", "mossy_cobblestone_slab", "Soft moss under little feet."),
    tube("candy", "Candy Cane Tube", 100, 3, 4, ["red", "white"], "white_concrete", "crimson_slab", "Red and white stripes. Please don't lick it."),
    tube("bee", "Bumblebee Tube", 150, 4, 6, ["yellow", "black"], "honeycomb_block", "bamboo_slab", "Bzzzz! Yellow and black stripes, and no stings."),
    tube("glow", "Glow Tube", 250, 6, 8, ["light_blue"], "sea_lantern", "prismarine_slab", "The floor glows in the dark."),
    tube("melon", "Watermelon Tube", 320, 7, 10, ["green", "red", "red", "red", "green"], "lime_concrete", "crimson_slab", "Green outside, red inside. No seeds!"),
    tube("ocean", "Ocean Tube", 450, 10, 12, ["blue", "cyan", "light_blue", "cyan", "blue"], "prismarine", "dark_prismarine_slab", "Like running along the bottom of the sea."),
    tube("rainbow", "Rainbow Tube", 600, 13, 14, RAINBOW, "pearlescent_froglight", "purpur_slab", "Every color of the rainbow."),
    tube("cheese", "Cheese Tube", 850, 18, 17, ["yellow", "orange"], "hamster:cheese_block", "bamboo_slab", "A tube right through a giant cheese!"),
    tube("bubble", "Bubble Tube", 1200, 24, 21, ["light_blue", "white", "pink", "white", "light_blue"], "light_blue_concrete", "quartz_slab", "Hamsters who run through it come out squeaky clean!", wash=True, fx="hamster:bubble"),
    tube("gold", "Golden Tube", 1500, 30, 24, ["yellow", "gold_block"], "gold_block", "bamboo_slab", "Solid gold rings, all the way through."),
    tube("piano", "Piano Tube", 2500, 48, 28, ["white", "glass"], ["white_concrete", "black_concrete"], ["quartz_slab", "polished_blackstone_slab"], "Every step plays a note. Run and make a song!", notes=True),
    tube("cherry", "Cherry Blossom Tube", 4000, 70, 32, ["pink", "white", "magenta", "white", "pink"], "cherry_planks", "cherry_slab", "Pink as spring. Hearts float up wherever they run.", fx="minecraft:heart_particle"),
    tube("frozen", "Frozen Tube", 7000, 115, 36, ["light_blue", "white", "blue_ice", "white", "light_blue"], "blue_ice", "diorite_slab", "Real ice on the floor. Wheee, it's slippery!"),
    tube("lava", "Lava Tube", 12000, 185, 41, ["orange", "red", "yellow", "red", "orange"], "shroomlight", "red_nether_brick_slab", "Looks super hot. It isn't.", fx="minecraft:basic_flame_particle"),
    tube("turbo", "Turbo Tube", 25000, 350, 47, ["lime", "black", "lime", "black", "lime"], ["yellow_concrete", "black_concrete"], ["bamboo_slab", "polished_blackstone_slab"], "ZOOOOM! Everybody runs three times as fast in it. You too!", zoom=3, fx="minecraft:basic_crit_particle"),
    tube("spooky", "Spooky Tube", 45000, 580, 53, ["purple", "orange", "black", "orange", "purple"], "polished_blackstone", "polished_blackstone_slab", "Woooooo! Only for brave hamsters."),
    tube("crystal", "Crystal Tube", 80000, 950, 60, ["purple", "amethyst_block", "magenta", "amethyst_block", "purple"], "amethyst_block", "purpur_slab", "It sparkles with every step.", fx="minecraft:endrod"),
    tube("disco", "Disco Tube", 150000, 1600, 68, ["magenta", "cyan", "yellow", "purple", "lime"], ["pearlescent_froglight", "magenta_concrete", "verdant_froglight", "blue_concrete", "ochre_froglight"], ["purpur_slab", "prismarine_slab"], "A dance floor from room to room, with music!", notes=True),
    tube("emerald", "Emerald Tube", 300000, 2800, 76, ["lime", "emerald_block", "green", "emerald_block", "lime"], "emerald_block", "dark_prismarine_slab", "Greener than the greenest lettuce.", fx="minecraft:villager_happy"),
    tube("diamond", "Diamond Tube", 750000, 6000, 85, ["light_blue", "diamond_block", "white", "diamond_block", "light_blue"], "diamond_block", "warped_slab", "Diamonds, diamonds, diamonds!"),
    tube("galaxy", "Galaxy Tube", 2000000, 13000, 96, ["black", "purple", "blue", "purple", "black"], "crying_obsidian", "end_stone_brick_slab", "A walk among the stars.", fx="minecraft:endrod"),
    tube("royal", "Royal Tube", 8000000, 40000, 112, ["red", "gold_block", "purple", "gold_block", "red"], ["red_concrete", "gold_block"], "crimson_slab", "Make way for Her Fluffiness, the Hamster Queen!", notes=True),
    tube("rocket", "Rocket Tube", 30000000, 120000, 130, ["white", "red", "glass", "red", "white"], ["iron_block", "red_concrete"], "quartz_slab", "Three, two, one... FIVE times as fast!", zoom=5, fx="minecraft:basic_flame_particle"),
    tube("wonder", "Tube of Wonders", 100000000, 330000, 150, ["pink", "light_blue", "pearlescent_froglight", "yellow", "lime"], ["diamond_block", "gold_block", "emerald_block"], ["purpur_slab", "prismarine_slab", "bamboo_slab"], "It zooms, it sings, it sparkles AND it washes. The best tube in the world!", zoom=3, wash=True, notes=True, fx="minecraft:endrod"),
]


FALLS = ("sand", "red_sand", "gravel", "suspicious_sand", "suspicious_gravel", "dragon_egg", "scaffolding", "pointed_dripstone")


def check():
    for a, b in zip(TUBES, TUBES[1:]):
        assert a["price"] < b["price"] and a["pay"] < b["pay"] and a["need"] < b["need"] and a["price"] / a["pay"] <= b["price"] / b["pay"] * 1.1, (a["key"], b["key"])
    for r in ROOMS:
        for name, x0, y0, z0, x1, y1, z1 in r["blocks"]:
            short = (name if isinstance(name, str) else name["id"]).split(":")[1]
            assert short not in FALLS and "powder" not in short and "anvil" not in short, f"{r['key']}: {short} falls down when the room is upstairs"
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        assert 0 <= x < SIZE and 0 <= y < HIGH and 0 <= z < SIZE, (r["key"], name)
                        inside = 0 < x < 10 and 0 < z < 10 and 0 < y < 6
                        solid = "carpet" not in str(name) and "disco_ball" not in str(name) and not (short == "iron_bars" and y == 5)      # (a rail under the roof)
                        assert not (inside and solid and (4 <= x <= 6 or 4 <= z <= 6)), f"{r['key']}: {name} stands in a lane at {x} {y} {z}"
                        assert not (inside and x >= 7 and z >= 7), f"{r['key']}: {name} stands in the ladder's corner"
        cells = {(x, y, z): n for n, x0, y0, z0, x1, y1, z1 in r["blocks"] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)}
        for b in r["bowls"]:
            assert cells[tuple(b["at"])] == H + "bowl", r["key"]
        for g in r["grow"]:
            n = cells[tuple(g["at"])]
            assert (n if isinstance(n, str) else n["id"]) == H + GROW[g["what"]], (r["key"], g)
        assert r["spots"], r["key"]
        soft = ("carpet", "nest", "puddle", "bubbles", "balls", "slab", "poppy", "dandelion", "cornflower")

        def free(x, y, z, s):               # (nobody sits inside a block, nor rides through one; soft and low things are fine)
            n = cells.get((int(x), int(y + .3), int(z)))
            n = "" if n is None else n if isinstance(n, str) else n["id"]
            assert not n or any(k in n for k in soft), (r["key"], s["do"], (round(x, 2), round(y, 2), round(z, 2)), n)
        for s in r["spots"]:
            free(s["x"], s["y"], s["z"], s)
            loop = s.get("loop", [])
            for p, q in zip(loop, loop[1:] + loop[:1]):
                for i in range(21):
                    x, y, z = (p[k] + (q[k] - p[k]) * i / 20 for k in "xyz")
                    assert 1.4 <= x <= 9.4 and 1.4 <= z <= 9.4 and 1 <= y <= 4.7 and not (x > 7.4 and z > 7.4), (r["key"], "out of the room", x, y, z)
                    free(x, y, z, s)


GROW = {"veg": "veg_patch", "fruit": "berry_patch", "nut": "nut_branch", "cheese": "cheese_maker"}      # (ready: the block's name + "_ripe")


def table(*more):
    """What the scripts get: the rooms (and other lists of things with blocks) with one palette, so that the file stays small."""
    palette, out = [], []
    for things in (ROOMS, *more):
        out.append([])
        for r in things:
            rows = []
            for spec, *at in r["blocks"]:
                spec = {"id": spec} if isinstance(spec, str) else spec
                if spec not in palette:
                    palette.append(spec)
                rows.append([palette.index(spec), *at])
            out[-1].append({**r, "blocks": rows})
    return palette, *out
