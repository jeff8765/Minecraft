"""The rooms and tubes. A room is a box of SIZE x SIZE blocks (x and z 0..10) and 7 high: y 0 = floor, 1..5 = inside, 6 = roof.

    x 4..6 and z 4..6 are the two lanes from hatch to hatch: keep them free (y 1 and up).
    corner A = x 1..3, z 1..3    corner B = x 7..9, z 1..3    corner C = x 1..3, z 7..9    for the furniture
    corner D = x 7..9, z 7..9    stays empty: the ladder of the tube that goes up is there

spots: where hamsters do things: (x, y, z, yaw, what). yaw 0 looks toward +z, 90 toward -x, 180 toward -z, -90 toward +x.
bowls: food bowls (the block, and where the hamster stands).   grow: blocks that give food: (x, y, z, what).
Order counts: a later block replaces an earlier one.
"""
SIZE, HIGH, STEP, UP = 11, 7, 16, 10      # STEP: from room to room; UP: from floor to floor
M = "minecraft:"
H = "hamster:"
A, B, C = (1, 1), (7, 1), (1, 7)


def shell(color, floor, floor2=None, lamp="sea_lantern", glass=None):
    glass = glass or color
    out = [(f"{M}{floor}", 0, 0, 0, 10, 0, 10)]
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


ROOMS = []


def room(key, name, price, pay, need, color, floor, what, blocks, spots, floor2=None, lamp="sea_lantern", glass=None, bowls=(), grow=(), props=(), joy=6, beds=2, **more):
    ROOMS.append(dict(key=key, name=name, price=price, pay=pay, need=need, color=color, what=what, blocks=shell(color, floor, floor2, lamp, glass) + list(blocks),
                      spots=[dict(x=x, y=y, z=z, yaw=yaw, do=do) for x, y, z, yaw, do in spots], bowls=[dict(at=b[:3], x=b[3], z=b[4], yaw=b[5]) for b in bowls],
                      grow=[dict(at=g[:3], what=g[3]) for g in grow], props=[dict(id=H + p[0], x=p[1], y=p[2], z=p[3], yaw=p[4]) for p in props], joy=joy, beds=beds, **more))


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
      box("sand", 1, 0, 7, 3, 0, 9), box("smooth_sandstone_slab", 1, 1, 9, 3, 1, 9), box("smooth_sandstone_slab", 1, 1, 7, 1, 1, 8)],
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
room("pool", "Splash Pool", 3200, 74, 22, "cyan", "sand", "Three warm pools under the palm trees. Hamsters come out clean, too!",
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

RAINBOW = ["red", "orange", "yellow", "lime", "light_blue"]
TUBES = [       # five slices from room to room; glass: the color of each slice; floor, lamp: blocks
    dict(key="clear", name="Clear Tube", price=25, pay=1, need=0, glass=["glass"] * 5, floor="white_concrete", what="See your hamsters zoom through!"),
    dict(key="candy", name="Candy Cane Tube", price=100, pay=3, need=4, glass=["red_stained_glass", "white_stained_glass"] * 2 + ["red_stained_glass"], floor="white_concrete", what="Red and white stripes. Please don't lick it."),
    dict(key="glow", name="Glow Tube", price=250, pay=6, need=8, glass=["light_blue_stained_glass"] * 5, floor="sea_lantern", what="The floor glows in the dark."),
    dict(key="rainbow", name="Rainbow Tube", price=600, pay=13, need=14, glass=[f"{c}_stained_glass" for c in RAINBOW], floor="pearlescent_froglight", what="Every color of the rainbow."),
    dict(key="gold", name="Golden Tube", price=1500, pay=30, need=24, glass=["yellow_stained_glass", "gold_block"] * 2 + ["yellow_stained_glass"], floor="gold_block", what="The fanciest tube money can buy."),
]


def check():
    for r in ROOMS:
        for name, x0, y0, z0, x1, y1, z1 in r["blocks"]:
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        assert 0 <= x < SIZE and 0 <= y < HIGH and 0 <= z < SIZE, (r["key"], name)
                        inside = 0 < x < 10 and 0 < z < 10 and 0 < y < 6
                        solid = "carpet" not in str(name) and "disco_ball" not in str(name)
                        assert not (inside and solid and (4 <= x <= 6 or 4 <= z <= 6)), f"{r['key']}: {name} stands in a lane at {x} {y} {z}"
                        assert not (inside and x >= 7 and z >= 7), f"{r['key']}: {name} stands in the ladder's corner"
        cells = {(x, y, z): n for n, x0, y0, z0, x1, y1, z1 in r["blocks"] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)}
        for b in r["bowls"]:
            assert cells[tuple(b["at"])] == H + "bowl", r["key"]
        for g in r["grow"]:
            n = cells[tuple(g["at"])]
            assert (n if isinstance(n, str) else n["id"]) == H + GROW[g["what"]], (r["key"], g)
        assert r["spots"], r["key"]


GROW = {"veg": "veg_patch", "fruit": "berry_patch", "nut": "nut_branch", "cheese": "cheese_maker"}      # (ready: the block's name + "_ripe")


def table():
    """What the scripts get: the rooms with a palette, so that the file stays small."""
    palette, rooms = [], []
    for r in ROOMS:
        rows = []
        for spec, *at in r["blocks"]:
            spec = {"id": spec} if isinstance(spec, str) else spec
            if spec not in palette:
                palette.append(spec)
            rows.append([palette.index(spec), *at])
        rooms.append({**r, "blocks": rows})
    return palette, rooms
