"""The Sock Shop, the park's own decorations, and the plain ones it shares with the Water Park (flowers, lamps, hedges...).
How a thing is written: tools/park/plan.py."""
import copy

from park.more_models import Canvas
from park.plan import lantern, sign, stairs, thing
from park.things import pools as PO
from park.things import starter as ST

from . import parts as B
from .things import C, FENCE, HALF, PUFF, SIGN, facing, icon


def look(key, name, price, stars, beauty, size, cv, says, rows, **more):
    return thing(key, name, "decor", price, size, cv.boxes() if hasattr(cv, "boxes") else cv, says, icon=icon(rows), stars=stars, beauty=beauty, **more)


def sock(c, x0, y0, z, a, b):
    """A giant sock standing up, 5 wide and 8 high, seen from the front."""
    rows = ["bbb..", "aaa..", "bbb..", "aaa..", "aaa..", "aaaa.", "aaaaa", "bbaab"]
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                c.put(PUFF(a if ch == "a" else b), x0 + i, y0 + 7 - j, z), c.put(PUFF(a if ch == "a" else b), x0 + i, y0 + 7 - j, z + 1)


def sock_shop():
    c = Canvas(7, 5)
    c.box(C("pink"), 0, 0, 0, 6, 0, 4)
    c.box(C("white"), 0, 1, 4, 6, 3, 4), c.box(C("white"), 0, 1, 3, 0, 3, 3), c.box(C("white"), 6, 1, 3, 6, 3, 3)
    for x in range(7):
        c.box(f"minecraft:{'pink' if x % 2 else 'yellow'}_wool", x, 4, 0, x, 4, 4)
    c.box(FENCE, 0, 1, 0, 0, 3, 0), c.box(FENCE, 6, 1, 0, 6, 3, 0)
    c.box(facing(B.SOCK_STAND, "-z"), 2, 1, 1, 4, 1, 1), c.put(SIGN, 1, 1, 0)
    c.put(lantern(True), 1, 3, 1), c.put(lantern(True), 5, 3, 1)
    sock(c, 1, 5, 3, "pink", "yellow")
    return thing("sock_shop", "Sock Shop", "shops", 180, (7, 5), c.boxes(), "Everybody needs grip socks! Guests buy a pair, and you get your own Bouncy Socks for free: put them on and "
                 "jump higher everywhere.", icon=B.sock_icon(), brain="socks", high=13, ticket=3, fun=5, cap=1, time=(2, 3), mobs=[ST.staff(3.5, 2.7)], says_key="socks", SHOP=True)


def giant_sock():
    c = Canvas(5, 3)
    c.box(C("white"), 0, 0, 0, 4, 0, 2)
    sock(c, 0, 1, 1, "lime", "purple")
    return look("giant_sock", "Giant Sock", 400, 3, 8, (5, 3), c, "A sock as big as a house. Nobody knows where the other one is.",
                ["", "...vvvvv", "...ggggg", "...vvvvv", "...ggggg", "...ggggg", "...gggggg", "...gggggggg", "...ggggggggg", "...vvggggggvv", "....vvvvvvvvv"], high=9)


def beanbags():
    c = Canvas(5, 3)
    c.box("minecraft:purple_carpet", 0, 1, 0, 4, 1, 2)
    for x, col in ((0, "pink"), (2, "lime"), (4, "blue")):
        c.put(HALF(col), x, 1, 1), c.put(PUFF(col), x, 1, 2)
    return look("beanbags", "Bean Bags", 40, 0, 3, (5, 3), c, "Three big squashy bean bags. Tired guests flop down for a rest, then stay for another ride.",
                ["", "", "", "", "....pppp", "...pppppp", "..pppppppp", "..ppppppppbbb", ".pppppppppbbbb", ".ppppppppbbbbbb", ".pppppppbbbbbbb", "..ppppppbbbbbb"], brain="rest", fun=2, high=2, cap=3,
                time=(8, 14), spots=[(.5, 1.5, 1.4), (2.5, 1.5, 1.4), (4.5, 1.5, 1.4)], pose={"kid": "sit", "big": "sit"}, spot_yaw=180, says_key="rest")


def balloon_tree():
    c = Canvas(3, 3)
    c.box("minecraft:birch_fence", 1, 1, 1, 1, 4, 1)
    for x, y, z, col in ((0, 5, 1, "red"), (1, 6, 1, "yellow"), (2, 5, 1, "blue"), (1, 5, 0, "lime"), (1, 5, 2, "pink"), (0, 6, 0, "purple"), (2, 6, 2, "orange"), (1, 7, 1, "teal"), (1, 5, 1, "white")):
        c.put(PUFF(col), x, y, z)
    return look("balloon_tree", "Balloon Tree", 80, 1, 5, (3, 3), c, "It looks like a tree, but it grows balloons.",
                ["......yyy", "...rrryyybbb", "...rrryyybbb", ".gggrrpppbbvv", ".ggg..ppp..vv", ".....s.s.s", "......sss", ".......s", ".......s", ".......s", ".......s", ".....sssss"], high=8)


def spring_statue():
    c = Canvas(5, 5)
    c.box("minecraft:smooth_quartz", 0, 0, 0, 4, 0, 4)
    path = [(1, 1), (2, 1), (3, 1), (3, 2), (3, 3), (2, 3), (1, 3), (1, 2)]
    for i in range(33):
        x, z = path[i % 8]
        c.put("minecraft:iron_block" if i % 2 else C("light_gray"), x, 1 + i // 4, z)
    c.box(PUFF("orange"), 1, 10, 1, 3, 10, 3), c.box(PUFF("yellow"), 1, 11, 1, 3, 13, 3)
    c.put(C("black"), 1, 12, 0), c.put(C("black"), 3, 12, 0), c.box(PUFF("red"), 1, 11, 0, 3, 11, 0)
    return look("spring_statue", "Springy the Spring", 1200, 6, 10, (5, 5), c, "Your park's mascot: a smiling spring as tall as a tree.",
                ["....yyyyyy", "....yyyyyy", "....ydyydy", "....yyyyyy", "....yrrrry", "....oooooo", "...ssssssss", "..........s", "...ssssssss", "...s", "...ssssssss", "..........s", "...ssssssss", "..wwwwwwwwww"], high=14)


def bounce_arch():
    c = Canvas(11, 3)
    c.box("minecraft:smooth_quartz", 0, 0, 0, 10, 0, 2)
    cols = ["red", "orange", "yellow", "lime", "blue", "purple"]
    import math
    for x in range(11):
        for y in range(1, 8):
            r = math.hypot(x - 5, y - 1)
            if 3.4 < r <= 5.5:
                c.box(PUFF(cols[int((math.atan2(y - 1, x - 5) / math.pi) * 5.99)]), x, y, 1, x, y, 1)
    return look("bounce_arch", "Rainbow Balloon Arch", 2500, 9, 12, (11, 3), c, "A blow-up arch in every colour. Guests walk right under it!",
                ["", "", ".....yyyy", "...oyyyygg", "..oooyyyggg", ".rroo....ggb", ".rrr......bb", "rrr........bbb", "rrr........vvv", "rrr........vvv", "rrr........vvv"], high=7, walk=[(3, 0, 7, 2)])


def gold_shoe():
    c = Canvas(7, 5)
    g = "minecraft:gold_block"
    c.box("minecraft:smooth_quartz", 0, 0, 0, 6, 0, 4), c.box(C("purple"), 1, 1, 1, 5, 1, 3)
    c.box(g, 3, 2, 2, 3, 3, 2), c.box(g, 1, 4, 1, 5, 4, 3), c.box(g, 1, 5, 1, 1, 7, 3), c.box(g, 5, 5, 1, 5, 7, 3), c.box(g, 2, 5, 3, 4, 7, 3), c.box(g, 2, 5, 1, 4, 7, 1)
    c.cut(2, 6, 2, 4, 7, 2), c.box(g, 0, 5, 2, 0, 7, 2), c.box(g, 6, 5, 2, 6, 7, 2), c.put(PUFF("yellow"), 3, 8, 2)
    c.put(sign("-z", "\u00a7lBEST\nBOUNCE PARK\nin the\nwhole world!"), 3, 1, 0)
    return look("gold_cup", "Golden Bounce Cup", 14000, 19, 25, (7, 5), c, "A giant golden cup for the best trampoline park in the whole world. That's yours!",
                ["", "..GGGGGGGGGG", ".GGGGGGGGGGGG", ".G.GGGGGGGG.G", ".G.GGGGGGGG.G", ".GGGGGGGGGGGG", "...GGGGGGGG", "....GGGGGG", "......GG", "......GG", "....vvvvvv", "...vvvvvvvv", "...wwwwwwww"], high=9)


def disco_dome():
    c = Canvas(5, 5)
    c.box(C("black"), 0, 0, 0, 4, 0, 4), c.box("minecraft:iron_bars", 2, 1, 2, 2, 5, 2)
    c.ball(lambda x, y, z: "minecraft:sea_lantern" if (x + y + z) % 2 else "minecraft:light_blue_stained_glass", 2, 7, 2, 2.3)
    return look("mirror_ball", "Giant Mirror Ball", 5000, 14, 15, (5, 5), c, "A sparkling mirror ball on a pole. It makes the whole park feel like a party.",
                [".....cccc", "...cbcbcbc", "..cbcbcbcbc", "..bcbcbcbcb", "..cbcbcbcbc", "..bcbcbcbcb", "...bcbcbcb", ".....cbcb", "......ss", "......ss", "......ss", "......ss", "....dddddd"], high=10)


def slide_rocket():
    c = Canvas(5, 5)
    c.box("minecraft:smooth_quartz", 0, 0, 0, 4, 0, 4)
    for y in range(3, 12):
        c.disc(PUFF("white"), 2, y, 2, 1.5)
    c.box(PUFF("red"), 1, 12, 1, 3, 12, 3), c.put(PUFF("red"), 2, 13, 2), c.put(PUFF("red"), 2, 14, 2)
    c.put(PUFF("blue"), 2, 9, 1), c.put(PUFF("blue"), 2, 6, 1)
    for x, z in ((0, 2), (4, 2), (2, 0), (2, 4)):
        c.box(PUFF("red"), x, 1, z, x, 4, z)
    c.box(PUFF("orange"), 1, 1, 1, 3, 1, 3), c.box(PUFF("yellow"), 1, 2, 1, 3, 2, 3)
    return look("puff_rocket", "Balloon Rocket", 7000, 16, 17, (5, 5), c, "A rocket made of air. It never takes off, but everybody takes a picture with it.",
                ["......rr", ".....rrrr", "....wwwwww", "....wwbbww", "....wwbbww", "....wwwwww", "....wwbbww", "....wwwwww", "...rwwwwwwr", "..rrwwwwwwrr", "..rr.oooo.rr", "..r...yy...r"], high=15)


def clown():
    c = Canvas(3, 3)
    c.box(C("yellow"), 0, 0, 0, 2, 0, 2), c.box(PUFF("red"), 0, 1, 0, 2, 1, 2), c.box(PUFF("yellow"), 0, 2, 0, 2, 2, 2), c.box(PUFF("red"), 0, 3, 0, 2, 3, 2), c.box(PUFF("white"), 0, 4, 0, 2, 6, 2)
    c.put(C("black"), 0, 6, 0), c.put(C("black"), 2, 6, 0), c.put(PUFF("red"), 1, 5, 0), c.put(PUFF("blue"), 1, 7, 1), c.put(PUFF("orange"), 1, 8, 1)
    return look("wobbly_clown", "Wobbly Clown", 2800, 12, 12, (3, 3), c, "You push him, he comes back up. That's his whole job, and he loves it.",
                ["......o", ".....bbb", "....wwwww", "...wdwwwdw", "...wwwrwww", "....wwwww", "...rrrrrrr", "..yyyyyyyyy", "..rrrrrrrrr", "...yyyyyyy", "....rrrrr"], high=9)


def _again(t, **new):
    """A thing of the Water Park with other words or blocks."""
    t = copy.copy(t)
    t.update(new)
    return t


THINGS = [sock_shop(), ST.FLOWERS, ST.LAMP, beanbags(), PO.HEDGE, PO.BENCH, PO.FLAGS, balloon_tree(),
          _again(PO.ARCH, _blocks=[("minecraft:orange_concrete" if b[0] == "minecraft:cyan_concrete" else b[0], *b[1:]) for b in PO.ARCH["_blocks"]]),
          giant_sock(), spring_statue(), bounce_arch(), clown(), disco_dome(), slide_rocket(), gold_shoe()]
assert stairs
