"""The trampolines. How a thing is written: tools/park/plan.py (its own squares: x across, z from the front to the back, you
stand on the ground at y 1). Two things are added here, both read by scripts/bounce.js:

LANES: what a guest does there, one list of steps for each place a guest can take. {"one": only one guest at a time in it,
"gap": ticks until the next may start, "legs": [...]}; the steps (W, J, H, S, P, D below) are worked out tick by tick by lanes().
PLAY: what happens to a PLAYER, as boxes in the thing's own squares:
    pads   [{"box": [x0, z0, x1, z1], "top": y of its top, "high": [first, step, most] blocks, "push": [x, z] or none,
             "wait": ticks you stand on it before it throws you}]          every bounce goes `step` higher, up to `most`
    foam   [[x0, y0, z0, x1, y1, z1], ...]       a soft landing
    stick  [{"box": [...6], "yaw": the way you look when you stick}]
    hoops  [[x, y, z], ...]                      the middle of the ring
    bells  [[x, y, z], ...]                      ring it by getting near it
    slow   [[...6], ...]                         you fall slowly in here (the Moon)
"""
import json
import math

from park.common import grid, outline
from park.core_gen import SIGN_ID
from park.more_models import Canvas
from park.plan import facing, ladder, lantern, sign, stairs, thing

from . import parts as B

G = 18.0                    # how hard guests are pulled down (blocks a second a second; the Moon has its own)
MAT, LOW, PUFF, HALF, GLOW = B.mat, B.low, B.puff, B.half, B.glow
C = lambda c: f"minecraft:{c}_concrete"
PANE, GLASS = (lambda c: f"minecraft:{c}_stained_glass_pane"), (lambda c: f"minecraft:{c}_stained_glass")
FENCE = "minecraft:birch_fence"
SIGN = facing(SIGN_ID, "-z")


# ---------------------------------------------------------------- a guest's steps
def W(x, y, z, speed=2.6, pose="walk"):
    return ("w", x, y, z, speed, pose)                      # walk (or climb) there


def J(x, y, z, high, pose="jump", snd="boing"):
    return ("j", x, y, z, high, pose, snd)                  # jump there, `high` blocks over the higher end


def H(n, lo, hi):
    return ("h", n, lo, hi)                                 # bounce on the spot n times, higher and higher, with tricks


def S(secs, pose, say=None, yaw=None):
    return ("s", secs, pose, say, yaw)                      # stay a while


def P(kind, x, y, z, snd=None):
    return ("p", kind, x, y, z, snd)                        # a puff of particles and a sound


def D(hoop):
    return ("d", hoop)                                      # dunk: a ball drops through that hoop


def lane(*legs, one=True, gap=40, g=G):
    """Work a lane out: how long every jump takes, from how high it goes."""
    out, at = [], None
    for q in legs:
        if q[0] == "j":
            _, x, y, z, high, pose, snd = q
            assert at is not None, "a lane starts with a walk"
            peak = max(at[1], y) + high
            up, down = math.sqrt(2 * (peak - at[1]) / g) * 20, math.sqrt(2 * (peak - y) / g) * 20
            out.append(["j", x, y, z, round(peak, 3), max(2, round(up)), max(2, round(down)), pose, snd])
            at = (x, y, z)
        elif q[0] == "h":
            _, n, lo, hi = q
            for i in range(n):
                high = lo + (hi - lo) * i / max(1, n - 1)
                t = max(3, round(math.sqrt(2 * high / g) * 20))
                out.append(["j", *at, round(at[1] + high, 3), t, t, "trick" if t >= 8 else "jump", "boing"])
        else:
            if q[0] == "w":
                at = q[1:4]
            out.append(list(q))
    return {"one": one, "gap": gap, "legs": out}


def ride(key, name, price, stars, fun, size, cv, says, ticket, cap, lanes, play, *, who="all", high=6, says_key="ride", rows=None, pal=None, **more):
    for ln in lanes:
        x, _, z = ln["legs"][0][1:4]
        assert -1 <= x <= size[0] + 1 and -1 <= z, key
    more.setdefault("brain", "bounce")
    return thing(key, name, "rides", price, size, cv if isinstance(cv, list) else cv.boxes(), says, icon=icon(rows, pal) if rows else None, stars=stars,
                 ticket=ticket, fun=fun, cap=cap, who=who, high=high, says_key=says_key, LANES=lanes, PLAY=play, **more)


PAL = {"k": "2a2c34", "K": "4a4e5a", "o": "ff8a2a", "y": "ffd23f", "b": "3f9be8", "B": "26304a", "g": "7be04a", "p": "ff6fb5", "v": "9a6ae0", "w": "ffffff", "r": "e8463c",
       "s": "9aa4ab", "t": "23c2b4", "n": "c98a4e", "N": "8a5a30", "f": "f2cfae", "c": "e8f0ff", "d": "15161c", "G": "ffcf2e"}


def icon(rows, pal=None):
    return outline(grid([r.ljust(16, ".") for r in rows] + ["." * 16] * (16 - len(rows)), {**PAL, **(pal or {})}))


def rim(c, colour, x0, z0, x1, z1, y=0, block=PUFF):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x1) or z in (z0, z1):
                c.put(block(colour[(x + z) % len(colour)] if isinstance(colour, (list, tuple)) else colour), x, y, z)


def net(c, colour, squares, y0=1, y1=2):
    for x, z in squares:
        c.box(PANE(colour), x, y0, z, x, y1, z)


def pad(x0, z0, x1, z1, high, top=1.0, **more):
    """squares x0..x1, z0..z1 (whole blocks)"""
    return {"box": [x0, z0, x1 + 1, z1 + 1], "top": top, "high": high, **more}


# ================================================================ the first ones
def mini_tramp():
    c = Canvas(5, 5)
    c.box(C("white"), 0, 0, 0, 4, 0, 4)
    rim(c, "blue", 0, 0, 4, 4, 1, HALF)
    c.box(LOW("black"), 1, 1, 1, 3, 1, 3)
    c.cut(0, 1, 0, 0, 1, 0), c.put(SIGN, 0, 1, 0)
    go = lambda x, z: lane(W(2.5, 1, -.4), W(2.5, 1.5, .5), W(x, 1.5, z), H(6, .5, 1.7), W(2.5, 1.5, .5), W(2.5, 1, -.4))
    return ride("mini_tramp", "Mini Trampoline", 120, 0, 5, (5, 5), c, "A little trampoline with a soft blue edge. Boing, boing! Step on it yourself: "
                "every bounce goes higher.", 1, 3, [go(1.5, 1.7), go(3.5, 1.7), go(2.5, 3.4)], {"pads": [pad(1, 1, 3, 3, [1.2, .5, 3], 1.5)]}, high=5,
                rows=["", "", "", "", "", "", "..bbbbbbbbbbbb", ".bbkkkkkkkkkkbb", ".bkkkkkkkkkkkkb", ".bbkkkkkkkkkkbb", "..bbbbbbbbbbbb", "..s..s....s..s", "..s..s....s..s"])


def bouncy_dots():
    c = Canvas(3, 9)
    c.box(C("white"), 0, 0, 0, 2, 0, 8)
    cols = ["pink", "lime", "blue", "orange"]
    for i, z in enumerate((1, 3, 5, 7)):
        c.put(LOW(cols[i]), 1, 1, z)
    c.put(SIGN, 0, 1, 0)
    hops = [J(1.5, 1.5, z + .5, 1.0) for z in (1, 3, 5, 7)]
    return ride("bouncy_dots", "Bouncy Dots", 60, 0, 4, (3, 9), c, "Four springy dots in a row. Hop from one to the next without touching the floor!", 1, 3,
                [lane(W(1.5, 1, .4), *hops, J(1.5, 1, 8.7, .8), W(2.6, 1, 8.5), W(2.6, 1, .4), one=False, gap=45)],
                {"pads": [pad(1, z, 1, z, [1.3, 0, 1.3], 1.5, push=[0, .28]) for z in (1, 3, 5, 7)]}, high=4,
                rows=["", "", "..pppp", ".pppppp", "..pppp..gggg", "........ggggg", "..bbbb...gggg", ".bbbbbb", "..bbbb..oooo", ".......oooooo", "........oooo"])


def bouncy_castle(key="bouncy_castle"):
    c = Canvas(9, 9)
    c.box(PUFF("purple"), 0, 0, 0, 8, 0, 8)
    c.box(MAT("purple"), 1, 0, 1, 7, 0, 7)
    for x in range(9):
        for z in range(9):
            if x in (0, 8) or z in (0, 8):
                c.box(PUFF("red" if (x + z) % 2 else "yellow"), x, 1, z, x, 2, z)
                if (x + z) % 2 == 0:
                    c.put(HALF("yellow"), x, 3, z)
    for x, z in ((0, 0), (8, 0), (0, 8), (8, 8)):
        c.box(PUFF("blue"), x, 1, z, x, 4, z), c.put(PUFF("red"), x, 5, z), c.put(FENCE, x, 6, z), c.put("minecraft:yellow_wool", x, 7, z)
    c.cut(3, 1, 0, 5, 3, 0)
    c.box(PUFF("yellow"), 2, 1, 0, 2, 3, 0), c.box(PUFF("yellow"), 6, 1, 0, 6, 3, 0), c.box(PUFF("red"), 2, 4, 0, 6, 4, 0)
    boxes = c.boxes() + [(sign("-z", "\u00a7lBOUNCY\nCASTLE"), 4, 4, -1, 4, 4, -1)]
    go = lambda x, z: lane(W(4.5, 1, .5), W(x, 1, z), H(4, .5, 1.4), J(9 - x, 1, 9 - z, 1.4), H(4, .7, 1.6), W(4.5, 1, .5))
    return ride(key, "Bouncy Castle", 250, 0, 6, (9, 9), boxes, "A blow-up castle with four towers and a bouncy floor. Kids love it, and you may come in too.", 1, 5,
                [go(2, 2.5), go(7, 2.5), go(2, 6.5), go(7, 6.5), go(4.5, 5.5)], {"pads": [pad(1, 1, 7, 7, [1, .3, 2.4])]}, who="kids", high=7, over=1,
                rows=["", ".y..........y", ".r..........r", ".rr........rr", ".bb.r.r.r..bb", ".bbrrrrrrrrbb", ".bbyryryryrbb", ".bbryryryrybb", ".bbyrkkkkyrbb", ".bbrykkkkrybb", ".bbyrkkkkyrbb",
                      ".vvvvvvvvvvvv"])


def big_tramp():
    c = Canvas(7, 7)
    rim(c, ["orange", "yellow"], 0, 0, 6, 6)
    c.box(MAT("black"), 1, 0, 1, 5, 0, 5)
    for x, z in ((0, 0), (6, 0), (0, 6), (6, 6)):
        c.box(FENCE, x, 1, z, x, 3, z), c.put(PUFF("orange"), x, 4, z)
    net(c, "light_blue", [(x, 6) for x in range(1, 6)] + [(0, z) for z in range(1, 6)] + [(6, z) for z in range(1, 6)], 1, 3)
    c.put(SIGN, 1, 1, 0)
    go = lambda x, z: lane(W(3.5, 1, .4), W(x, 1, z), H(8, .8, 3.2), W(3.5, 1, .4))
    return ride("big_tramp", "Big Trampoline", 350, 0, 7, (7, 7), c, "A big trampoline with a net round it. Up to five blocks high! Press jump in the air to do a flip.",
                1, 4, [go(2, 2.2), go(5, 2.2), go(2, 5), go(5, 5)], {"pads": [pad(1, 1, 5, 5, [1.5, .7, 5])]}, high=8, says_key="flip",
                rows=["", ".o..........o", ".s..........s", ".s.b.b.b.b..s", ".s..b.b.b.b.s", ".s.b.b.b.b..s", ".s..b.b.b.b.s", ".oyoyoyoyoyoo", ".okkkkkkkkkko", ".ykkkkkkkkkky", ".okkkkkkkkkko",
                      ".oyoyoyoyoyoo"])


# ================================================================ foam, flips and balls
def foam_box(c, x0, z0, x1, z1, y0=-1, y1=0):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(y0, y1 + 1):
                c.put(B.foam(x * 3 + z * 5 + y * 7), x, y, z)


def pit(c, x0, z0, x1, z1):
    """A pit two blocks deep, full of foam, with steps up and out at the far end (the last two rows)."""
    c.box(PUFF("blue"), x0 - 1, -2, z0 - 1, x1 + 1, -2, z1 + 1)
    c.box(PUFF("blue"), x0 - 1, -1, z0 - 1, x1 + 1, 0, z1 + 1)
    foam_box(c, x0, z0, x1, z1)
    c.box(stairs("minecraft:quartz_stairs", "+z"), x0, -1, z1 - 1, x1, -1, z1 - 1)
    c.box("minecraft:smooth_quartz", x0, -1, z1, x1, -1, z1), c.box(stairs("minecraft:quartz_stairs", "+z"), x0, 0, z1, x1, 0, z1)


def climb_out(x, z1, side):
    """Out of a pit whose last row is z1, and back to the front along the side."""
    return [W(x, -1, z1 - .8), W(x, 0, z1 + .4), W(x, 1, z1 + 1.5), W(side, 1, z1 + 1.5), W(side, 1, .5)]


def foam_pit():
    c = Canvas(7, 15)
    c.box(PUFF("orange"), 0, 0, 0, 6, 0, 14)
    c.box(MAT("blue"), 1, 0, 1, 5, 0, 4)
    pit(c, 1, 6, 5, 12)
    c.put(SIGN, 0, 1, 0)
    go = lambda x: lane(W(x, 1, .5), J(x, 1, 2.2, .7), J(x, 1, 4.2, 1.2), J(3.5 + (x - 3.5) * .5, -.5, 8.8, 3.0, "flip"), P("poof", 3.5, 1.2, 8.8, "foam"), S(1.6, "seat", "foam"),
                        *climb_out(x, 12, 6.5), one=False, gap=70)
    return ride("foam_pit", "Foam Pit", 500, 1, 9, (7, 15), c, "Run, bounce, flip... and dive into a pit full of soft foam cubes. POOF! There are steps at the far end.",
                2, 4, [go(2.3), go(4.7)], {"pads": [pad(1, 1, 5, 4, [1.6, .6, 3.6], push=[0, .32])], "foam": [[1, -1, 6, 6, 1.1, 13]]}, high=6, says_key="foam",
                rows=["", "", "....f", "...ooo", "..o.o.o", "", "bb..........bb", "bbog.pyo.gpbbb", "bboggpyoogppbb", "bbpyoogppyogbb", "bbbbbbbbbbbbbb"])


def tramp_court():
    c = Canvas(13, 13)
    rim(c, ["blue", "white"], 0, 0, 12, 12)
    for v in (4, 8):
        c.box(PUFF("blue"), v, 0, 0, v, 0, 12), c.box(PUFF("blue"), 0, 0, v, 12, 0, v)
    cols = ["black", "blue", "black", "pink", "black", "lime", "black", "orange", "black"]
    pads, lanes = [], []
    for j in range(3):
        for i in range(3):
            x0, z0 = 1 + i * 4, 1 + j * 4
            c.box(MAT(cols[j * 3 + i]), x0, 0, z0, x0 + 2, 0, z0 + 2)
            pads.append(pad(x0, z0, x0 + 2, z0 + 2, [1.4, .5, 4]))
            cx, cz, gx = x0 + 1.5, z0 + 1.5, (4.5 if i < 2 else 8.5)
            ox = cx + (4 if i < 2 else -4)
            lanes.append(lane(W(6.5, 1, .5), W(gx, 1, .5), W(gx, 1, cz), W(cx, 1, cz), H(5, .8, 2.4), J(ox, 1, cz, 1.8, "trick"), H(2, 1.4, 2), J(cx, 1, cz, 1.8, "trick"), H(3, 1.5, 2.6),
                              W(gx, 1, cz), W(gx, 1, .5), W(6.5, 1, .5)))
    for x, z in ((0, 0), (12, 0), (0, 12), (12, 12)):
        c.box(FENCE, x, 1, z, x, 4, z), c.put("minecraft:orange_wool", x, 5, z)
    net(c, "blue", [(x, 12) for x in range(1, 12)] + [(0, z) for z in range(1, 12)] + [(12, z) for z in range(1, 12)], 1, 2)
    c.put(SIGN, 1, 1, 0)
    return ride("tramp_court", "Trampoline Court", 750, 1, 10, (13, 13), c, "Nine trampolines side by side. Bounce from one to the next, all over the place!", 2, 8, lanes, {"pads": pads},
                high=7, says_key="flip", rows=["", ".bbbbbbbbbbbbb", ".bkkkbkkkbkkkb", ".bkkkbkkkbkkkb", ".bkkkbkkkbkkkb", ".bbbbbbbbbbbbb", ".bpppbkkkbgggb", ".bpppbkkkbgggb", ".bpppbkkkbgggb",
                                               ".bbbbbbbbbbbbb", ".bkkkbooobkkkb", ".bkkkbooobkkkb", ".bkkkbooobkkkb", ".bbbbbbbbbbbbb"])


def tumble_track():
    c = Canvas(6, 21)
    c.box(PUFF("purple"), 0, 0, 0, 5, 0, 20)
    for z in range(1, 19):
        c.box(MAT("black" if z % 6 else "pink"), 1, 0, z, 3, 0, z)
    c.box(PUFF("yellow"), 1, 1, 20, 3, 2, 20)
    c.put(SIGN, 0, 1, 0)
    hops = [J(2.5, 1, 2.0 + 3 * i, 1.7 + .12 * i, "backflip" if i % 2 else "flip") for i in range(1, 6)]
    return ride("tumble_track", "Tumble Track", 900, 2, 11, (6, 21), c, "A long, long trampoline. Guests do flip after flip after flip. How many can YOU do before the end?", 2, 4,
                [lane(W(3.5, 1, .4), W(2.5, 1, .8), J(2.5, 1, 2.2, .8), *hops, S(1.2, "happy", "flip", 180), W(4.7, 1, 18.6), W(4.7, 1, .5), one=False, gap=70)],
                {"pads": [pad(1, 1, 3, 15, [1.8, .3, 2.8], push=[0, .5]), pad(1, 16, 3, 18, [1.6, .2, 2.4])]}, high=7, says_key="flip",
                rows=["", "", ".......oo", "......o..o", "...oo......oo", "..o..o....o..o", ".............", "vvvvvvvvvvvvvvv", "kkkkkpkkkkpkkkk", "vvvvvvvvvvvvvvv"])


def hoop_wall(c, x, z, colour):
    """A backboard with a hoop in front of it; its ring's middle: (x + .5, 5.6, z - .5)."""
    c.box(C("white"), x - 1, 5, z, x + 1, 7, z), c.put(C(colour), x, 6, z)
    c.put(facing(B.HOOP, "+z"), x, 5, z - 1)
    return [x + .5, 5.6, z - .5]


def slam_dunk():
    c = Canvas(11, 9)
    c.box(PUFF("orange"), 0, 0, 0, 10, 0, 8)
    c.box(MAT("black"), 1, 0, 1, 4, 0, 6), c.box(MAT("black"), 6, 0, 1, 9, 0, 6)
    c.box(PUFF("blue"), 0, 1, 7, 10, 4, 7)
    h = [hoop_wall(c, 2, 7, "red"), hoop_wall(c, 8, 7, "blue")]
    c.put(SIGN, 0, 1, 0)
    go = lambda i, x: lane(W(5.5, 1, .4), W(x, 1, 1.4), J(x, 1, 3.2, 1.2), J(x, 1, 5.2, 2.2), J(h[i][0], 3.6, 6.1, .5, "throw"), D(i), J(x, 1, 4.6, .6, "star"), H(3, 1.2, 2),
                           J(x, 1, 5.4, 2.2), J(h[i][0], 3.6, 6.1, .5, "throw"), D(i), J(x, 1, 4.6, .6, "backflip"), W(5.5, 1, .4))
    return ride("slam_dunk", "Slam Dunk", 1100, 2, 12, (11, 9), c, "Two hoops, high up over the trampolines. Bounce, reach... SLAM DUNK! You can do it too: jump up under a hoop.", 2, 2,
                [go(0, 2.5), go(1, 8.5)], {"pads": [pad(1, 1, 4, 6, [2, .9, 5.2]), pad(6, 1, 9, 6, [2, .9, 5.2])], "hoops": h}, high=8, says_key="dunk",
                rows=[".wwwwwwwwwwww", ".wwwwrrrrwwww", ".wwwwrwwrwwww", ".wwwwrrrrwwww", ".wwoooooooooww", "...ow.w.w.wo", "....w.w.w.w", "....w.w.w.w", ".....rrrr", "....rrdrrr", "....rdddrr", "....rrdrrr", ".....rrrr"])


def dodgeball():
    c = Canvas(11, 17)
    c.box(PUFF("white"), 0, 0, 0, 10, 0, 16)
    c.box(MAT("orange"), 1, 0, 1, 9, 0, 7), c.box(MAT("blue"), 1, 0, 9, 9, 0, 15)
    for z in range(1, 17):
        for x in (0, 10):
            c.put(PUFF("orange" if z < 8 else "white" if z == 8 else "blue"), x, 1, z), c.put(PANE("white"), x, 2, z), c.put(PANE("white"), x, 3, z)
    c.box(PUFF("blue"), 0, 1, 16, 10, 2, 16)
    c.put(facing(B.RACK, "-z"), 2, 1, 0), c.put(facing(B.RACK, "-z"), 8, 1, 0), c.put(SIGN, 0, 1, 0)
    return ride("dodgeball", "Dodgeball Court", 1600, 3, 15, (11, 17), c, "Orange against blue! Everybody bounces, everybody throws. Tap the ball rack to get balls of your own: "
                "they work on guests anywhere in the park.", 3, 6, [], {"pads": [pad(1, 1, 9, 7, [1.3, .3, 2.4]), pad(1, 9, 9, 15, [1.3, .3, 2.4])]}, brain="dodgeball", time=(16, 24), high=5,
                says_key="throw", SIDES=[[[2.5, 1, 3], [5.5, 1, 4.5], [8.5, 1, 3]], [[2.5, 1, 13], [5.5, 1, 11.5], [8.5, 1, 13]]], DOOR=[5.5, 1, .5],
                rows=["", "", "....rrrr", "..rrrrrrrr", ".rrwwrrrrrr", ".rwwrrrrrrr...w", "rrrrrrrrrrrr..", "dddddddddddd.ww", "rrrrrrrrrrrr", ".rrrrrrrrrr...w", ".rrrrrrrrrr", "..rrrrrrrr", "....rrrr"])


# ================================================================ walls
def sticky_wall():
    c = Canvas(9, 9)
    c.box(PUFF("lime"), 0, 0, 0, 8, 0, 8)
    c.box(MAT("lime"), 1, 0, 1, 7, 0, 5)
    c.box(PUFF("lime"), 0, 1, 7, 8, 7, 7)
    c.box(B.FUZZ, 1, 2, 7, 7, 6, 7), c.box(PUFF("yellow"), 1, 1, 6, 7, 1, 6)
    c.box(PUFF("lime"), 0, 1, 6, 0, 3, 6), c.box(PUFF("lime"), 8, 1, 6, 8, 3, 6)
    c.put(SIGN, 0, 1, 0)
    go = lambda x, y: lane(W(4.5, 1, .4), W(x, 1, 1.5), J(x, 1, 2.6, .8), J(x, 1, 4.0, 1.6), J(x, y, 6.75, .7, "star", "stick"), S(3.2, "star", "stuck", 180), J(x, 1, 3.6, .3, "backflip", "peel"),
                           H(2, 1, .8), W(4.5, 1, .4))
    return ride("sticky_wall", "Sticky Wall", 1900, 4, 15, (9, 9), c, "Put on the fuzzy suit, bounce, and jump at the wall. SPLAT! You stick to it like a fly. Sneak to come off.", 3, 3,
                [go(2, 3.0), go(4.5, 4.0), go(7, 3.2)], {"pads": [pad(1, 1, 7, 5, [2, .6, 4.4])], "stick": [{"box": [1, 2.6, 6.2, 8, 6.6, 7.05], "yaw": 180}]}, high=8, says_key="stuck",
                rows=["gggggggggggggg", "gvvvvvvvvvvvvg", "gvvvvffvvvvvvg", "gvffvffvffvvvg", "gvvooooooovvvg", "gvvvvoovvvvvvg", "gvvvvbbvvvvvvg", "gvvvbvvbvvvvvg", "gvvyvvvvyvvvvg", "gvvvvvvvvvvvvg", "gggggggggggggg",
                      "gkkkkkkkkkkkkg", "gggggggggggggg"])


def wall_run():
    c = Canvas(9, 10)
    c.box(PUFF("teal"), 0, 0, 0, 8, 0, 9)
    c.box(MAT("black"), 1, 0, 1, 7, 0, 5)
    c.box(PUFF("yellow"), 0, 1, 7, 8, 5, 9)
    for y in range(1, 6):
        for x in range(9):
            if (x + y) % 3 == 0:
                c.put(PUFF("orange"), x, y, 7)
    c.box(FENCE, 0, 6, 9, 8, 6, 9)
    c.box(FENCE, 4, 6, 9, 4, 8, 9), c.put(B.BELL, 4, 8, 8), c.put("minecraft:birch_planks", 4, 9, 8), c.put("minecraft:birch_planks", 4, 9, 9)
    c.put(SIGN, 0, 1, 0)
    go = lambda x: lane(W(4.5, 1, .4), W(x, 1, 2), J(x, 1, 3.6, 1.4), J(x, 3.2, 6.6, .4, "jump"), J(x, 1, 3.8, .5, "backflip"), J(x, 4.4, 6.6, .4, "jump"), J(x, 1, 4, .5, "backflip"),
                        J(x, 6, 7.6, .9, "flip"), P("sparkle", 4.5, 8.2, 8.5, "bell"), S(1.6, "happy", "top", 180), J(x, 1, 3.8, .5, "star"), H(3, 2, .8), W(4.5, 1, .4))
    return ride("wall_run", "Wall Runner", 2600, 5, 17, (9, 10), c, "A tall wall with a trampoline in front. Bounce off it higher and higher until you land on top, and ring the bell!", 3, 2,
                [go(2.5), go(6.5)], {"pads": [pad(1, 1, 7, 5, [3, 1.2, 7])], "bells": [[4.5, 7.6, 8.5]]}, high=10, says_key="top",
                rows=["........G", ".......GGG", "......s...s", "yyyyyyyyyyyyyy", "yoyyoyyoyyoyyy", "yyoyyoyyoyyoyy", "yyyoyyoyyoyyoy", "yoyyoyyoyyoyyy", "yyoyyoyyoyyoyy", "yyyoyyoyyoyyoy", "tttttttttttttt",
                      "tkkkkkkkkkkkkt", "tttttttttttttt"])


# ================================================================ strange places
def moon_bounce():
    c = Canvas(13, 13)
    c.disc(PUFF("grey"), 6, 0, 6, 6.6), c.disc(MAT("grey"), 6, 0, 6, 5.3)
    for x, z in ((3, 4), (9, 8), (8, 3), (4, 9)):                                           # craters
        c.put(PUFF("grey"), x, 0, z)
    for x in range(13):
        for z in range(13):
            for y in range(1, 9):
                r = math.sqrt((x - 6) ** 2 + (z - 6) ** 2 + ((y - 1) * .82) ** 2)
                if 5.5 < r <= 6.5:
                    star = (x * 7 + y * 5 + z * 11) % 13 == 0
                    c.put("minecraft:sea_lantern" if star and y > 2 else GLASS("black" if y < 4 else "blue"), x, y, z)
    c.cut(5, 1, 0, 7, 3, 1)
    for x in (4, 8):
        c.box(PUFF("white"), x, 1, 0, x, 3, 0)
    c.box(PUFF("white"), 4, 4, 0, 8, 4, 0)
    c.put(SIGN, 3, 1, 0)
    moon = 5.0
    go = lambda x, z: lane(W(6.5, 1, .4), W(6.5, 1, 1.6), W(x, 1, z), H(3, 1, 3), J(13 - x, 1, 13 - z, 2.4, "star"), H(2, 2, 3.6), W(6.5, 1, 1.6), W(6.5, 1, .4), g=moon)
    return ride("moon_bounce", "Moon Bounce", 3500, 6, 20, (13, 13), c, "Under this dome you are on the Moon! You float up, up, up... and come down so slowly.", 4, 6,
                [go(4, 4.5), go(9, 4.5), go(3.4, 6.5), go(9.6, 6.5), go(5.5, 9), go(7.5, 8.8)], {"pads": [pad(1, 1, 11, 11, [2, .6, 4.5])], "slow": [[1, 1, 1, 12, 9, 12]]}, high=10, says_key="moon",
                rows=["......dddd", "....ddddwddd", "...dwdddddddd", "..dddddddddwdd", "..ddddddfddddd", "..dwddddwwdddd", ".dddddddwwddwdd", ".ddddddw..wdddd", ".dwdddddddddddd", ".ddddddddddddwd", ".cccccccccccccc", ".ccscccccccsccc",
                      ".cccccccccccccc"])


def big_blob():
    c = Canvas(9, 25)
    c.box(PUFF("white"), 0, 0, 0, 8, 0, 24)
    # Big Bob's tower (z 1-3), the blob (z 4-12), the foam (z 14-22)
    for x, z in ((3, 1), (5, 1), (3, 3), (5, 3)):
        c.box("minecraft:stripped_oak_log", x, 1, z, x, 7, z)
    c.box("minecraft:oak_planks", 3, 8, 1, 5, 8, 3)
    for y in range(1, 8):
        c.put("minecraft:stripped_oak_log", 4, y, 2)
        c.put(ladder("-z"), 4, y, 1)
    c.box(FENCE, 3, 9, 1, 3, 9, 3), c.box(FENCE, 5, 9, 1, 5, 9, 3)
    for z in range(4, 13):
        for x in range(1, 8):
            edge = min(x - 1, 7 - x, z - 4, 12 - z)
            c.box(PUFF(["red", "yellow", "blue"][(z - 4) // 3]), x, 1, z, x, 1 if edge == 0 else 2, z)
    pit(c, 1, 14, 7, 22)
    c.put(SIGN, 0, 1, 0)
    return ride("big_blob", "Big Blob", 4500, 7, 22, (9, 25), c, "A huge air cushion. You sit on the far end. Big Bob jumps off his tower onto the other end... and you FLY into the foam!", 5, 3,
                [], {"pads": [], "foam": [[1, -1, 14, 8, 1.1, 23]]}, brain="blob", high=10, says_key="blob",
                BLOB={"bob": [4.5, 9, 2.5], "hit": [4.5, 3, 5.5], "seat": [4.5, 3, 11.5], "end": [1, 9.5, 8, 13], "up": [[.5, 1, .5], [.5, 1, 12.5], [2.2, 2, 12.4], [4.5, 3, 11.5]],
                      "fly": lane(W(4.5, 3, 11.5), J(4.5, -.5, 18.5, 6, "flip"), P("poof", 4.5, 1.2, 18.5, "foam"), S(1.6, "seat", "foam"), *climb_out(4.5, 22, 8.5))["legs"],
                      "jump": lane(W(4.5, 9, 2.5), J(4.5, 3, 5.5, 1.2, "seat"), J(4.5, 9, 2.5, 1.0, "backflip"))["legs"][1:], "high": 7.5, "land": [4.5, -1, 18.5]},
                rows=["....rr", "....yy", "..ssssss", "...s..s......f", "...s..s.....ooo", "...s..s....", "...s..s", "...rrrrryyyybbb", "..rrrrrryyyybbbb", "..rrrrrryyyybbbb", "..wwwwwwwwwwwww"])


def glow_bounce():
    c = Canvas(13, 13)
    c.box(C("black"), 0, 0, 0, 12, 0, 12)
    cols = ["pink", "lime", "blue", "yellow"]
    pads, lanes = [], []
    for i in range(3):
        for j in range(3):
            x0, z0 = 1 + 4 * i, 1 + 4 * j
            for x in range(x0, x0 + 3):
                for z in range(z0, z0 + 3):
                    c.put(GLOW(cols[(i + 2 * j + (x + z)) % 4]), x, 0, z)
            pads.append(pad(x0, z0, x0 + 2, z0 + 2, [1.4, .4, 3.4]))
            if (i, j) != (1, 0):
                gx, cx, cz = (4.5 if i < 2 else 8.5), x0 + 1.5, z0 + 1.5
                lanes.append(lane(W(6.5, 1, .5), W(6.5, 1, 2), W(gx, 1, 2), W(gx, 1, cz), W(cx, 1, cz), H(5, .7, 2), S(1.5, "happy", "disco"), H(4, 1, 2.2), W(gx, 1, cz), W(gx, 1, 2), W(6.5, 1, 2), W(6.5, 1, .5)))
    for x in range(13):
        for z in range(13):
            if x in (0, 12) or z in (0, 12):
                c.box(C("black"), x, 1, z, x, 5, z)
                if (x + z) % 4 == 0:
                    c.put(GLOW(cols[(x + z) // 4 % 4]), x, 3, z)
            else:
                c.put(C("black"), x, 6, z)
    c.box(C("black"), 0, 6, 0, 12, 6, 0), c.box(C("black"), 0, 6, 12, 12, 6, 12), c.box(C("black"), 0, 6, 0, 0, 6, 12), c.box(C("black"), 12, 6, 0, 12, 6, 12)
    c.cut(5, 1, 0, 7, 3, 0)
    for x in (4, 8):
        c.box(GLOW("pink"), x, 1, 0, x, 3, 0)
    c.box(GLOW("pink"), 4, 4, 0, 8, 4, 0)
    c.put(GLOW("blue"), 6, 5, 6), c.put(GLOW("yellow"), 3, 5, 3), c.put(GLOW("lime"), 9, 5, 9)
    return ride("glow_bounce", "Glow Bounce", 5500, 8, 24, (13, 13), c, "A pitch-dark hall where everything glows, with a beat that makes you bounce. Disco!", 5, 8, lanes, {"pads": pads}, high=7,
                says_key="disco", BEAT=True,
                rows=["dddddddddddddd", "dpppppppppppdd", "dpddddddddddpd", "dpdgddddddbdpd", "dpddddffddddpd", "dpdddooooddddpd", "dpddddooddddpd", "dpddddbbddddpd", "dpdddyddyddddpd", "dppggbbyyppgpd", "dppggbbyyppgpd", "dddddddddddddd"])


def roo_ride():
    c = Canvas(15, 15)
    c.box("minecraft:grass_block", 0, 0, 0, 14, 0, 14)
    c.disc("minecraft:red_sand", 7, 0, 7, 6.8, inner=3.4), c.disc("minecraft:hardened_clay", 7, -1, 7, 6.8)
    c.disc("minecraft:grass_block", 7, 0, 7, 3.4)
    for x in range(15):
        for z in range(15):
            if x in (0, 14) or z in (0, 14):
                c.put("minecraft:acacia_fence", x, 1, z)
    c.cut(6, 1, 0, 8, 1, 0)
    c.box("minecraft:acacia_log", 7, 1, 7, 7, 4, 7)
    for x, z in ((7, 7), (6, 7), (8, 7), (7, 6), (7, 8), (5, 7), (9, 7), (7, 5), (7, 9), (6, 6), (8, 8), (6, 8), (8, 6)):
        c.put({"k": "leaves", "id": "minecraft:acacia_leaves"}, x, 5, z)
    c.put("minecraft:acacia_log", 7, 4, 7)
    c.put(lantern(), 0, 2, 0), c.put(lantern(), 14, 2, 0), c.put(SIGN, 5, 1, 0)
    c.put(sign("-z", "\u00a7lKANGAROO\nHOP"), 7, 3, 6)
    return ride("roo_ride", "Kangaroo Hop", 7000, 10, 28, (15, 15), c, "Four friendly kangaroos hop round and round a big tree, with a joey in every pouch. Tap a kangaroo to ride it!", 6, 4, [], {"pads": []},
                brain="roos", high=6, says_key="roo", ROOS={"n": 4, "mid": [7.5, 7.5], "r": 5.0, "gate": [7.5, 1, .5], "speed": 34.0, "rounds": 2, "hop": 1.1, "each": 14, "wait": 90, "sit": .72},
                rows=["......nn.n", "......nn.nn", ".......nnnn", ".......nnnnnn", ".......nnnn", "......nnnn", ".....nnnnnnn", "....nnnNNn", "....nnnNNn", "n..nnnnnnn", "nn.nnnnn", ".nnnnn.nn", "...nn..nn", "...NNN.NNN"])


# ================================================================ high ones
def bounce_tower():
    c = Canvas(11, 11)
    c.box(PUFF("purple"), 0, 0, 0, 10, 0, 10)
    spots = [((2, 2), 0), ((7, 2), 4), ((7, 7), 8), ((2, 7), 12), ((2, 2), 16), ((7, 2), 20)]
    cols = ["black", "blue", "lime", "orange", "pink", "purple"]
    pads = []
    for i, ((x, z), y) in enumerate(spots):
        c.box(MAT(cols[i]), x - 1, y, z - 1, x + 2, y, z + 2)
        if y:
            for a in range(x - 1, x + 3):
                for b in range(z - 1, z + 3):
                    if a in (0, 1, 9, 10) and b in (0, 1, 9, 10) and (a in (1, 9)) and (b in (1, 9)):
                        c.box("minecraft:quartz_pillar", a, 1, b, a, y - 1, b)
        last = i == len(spots) - 1
        pads.append(pad(x - 1, z - 1, x + 2, z + 2, [2, .5, 3] if last else [4, 1.4, 6.2], y + 1.0))
    # (the tall posts stand in the corners of the mats: put the mats back on top of them)
    for i, ((x, z), y) in enumerate(spots):
        c.box(MAT(cols[i]), x - 1, y, z - 1, x + 2, y, z + 2)
    for x in range(11):
        for z in range(11):
            if x in (0, 10) or z in (0, 10):
                corner = x in (0, 10) and z in (0, 10)
                if corner:
                    c.box(PUFF("orange"), x, 1, z, x, 23, z)
                else:
                    c.box(PANE("purple"), x, 1, z, x, 23, z)
                    for y in (4, 8, 12, 16, 20):
                        c.put(PUFF("yellow"), x, y, z)
    c.cut(4, 1, 0, 6, 3, 0)
    c.put(B.BELL, 8, 23, 3), c.box(PUFF("yellow"), 8, 24, 3, 8, 24, 3), c.box(PUFF("yellow"), 9, 24, 3, 10, 24, 3)
    mid = lambda i: (spots[i][0][0] + 1.0, spots[i][1] + 1.0, spots[i][0][1] + 1.0)
    up = []
    for i in range(1, 6):
        up += [J(*mid(i), .9, "flip" if i % 2 else "backflip"), J(*mid(i), 1.2)]
    down = [J(*mid(i), .7, "star" if i % 2 else "seat") for i in (4, 3, 2, 1, 0)]
    return ride("bounce_tower", "Bounce Tower", 9000, 11, 30, (11, 11), c, "Six trampolines, one above the other. Bounce from floor to floor all the way up and ring the golden bell. Then down again: wheee!", 7, 5,
                [lane(W(5.5, 1, .5), W(3, 1, 3), J(3, 1, 3, 1.2), J(3, 1, 3, 2.4, "trick"), *up, P("sparkle", 8.5, 23.2, 3.5, "bell"), S(1.6, "happy", "top", 180), *down, H(2, 1.4, .8), W(5.5, 1, .5),
                      one=False, gap=130)],
                {"pads": pads, "bells": [[8.5, 23, 3.5]]}, high=24, says_key="top",
                rows=["...G", "..GGG...ooooo", "..........ooo", "oo.......ooooo", "ooo.....", "ooooo...bbbbbb", ".........bbb", "gggggg", ".ggg.....", "......pppppp", ".......ppp", "kkkkkk", "vvvvvvvvvvvvvv", "vvvvvvvvvvvvvv"])


def cloud_hop():
    c = Canvas(17, 17)
    c.disc(PUFF("white"), 8, 0, 8, 8.4), c.disc("minecraft:grass_block", 8, 0, 8, 7.2)
    stops = [(8, 2, 0), (13, 4, 4), (14, 9, 8), (10, 14, 12), (5, 13, 16), (2, 8, 12), (3, 4, 8), (8, 8, 20)]
    pads = []
    for i, (x, z, y) in enumerate(stops):
        r = 1.9 if y else 1.5
        c.disc(B.CLOUD, x, y, z, r)
        if y:
            for a, b in ((x - 1, z), (x + 1, z), (x, z - 1)):
                c.put(B.CLOUD, a, y - 1, b)
        pads.append(pad(x - 1, z - 1, x + 1, z + 1, [2, 0, 2] if i == 7 else [5, .9, 7], y + 1.0))
    order = [0, 1, 2, 3, 4, 7]                                                                         # up to the top one, then down the other side
    top = lambda i: (stops[i][0] + .5, stops[i][2] + 1.0, stops[i][1] + .5)
    for k, col in enumerate(("red", "orange", "yellow", "lime", "light_blue", "purple")):               # a little rainbow over the top cloud
        for x in range(17):
            for y in range(21, 28):
                if abs(math.hypot(x - 8, y - 20) - (6.6 - .8 * k)) < .42 and x not in (7, 8, 9):
                    c.put(GLASS(col), x, y, 9)
    c.put(B.BELL, 8, 24, 8), c.put(B.CLOUD, 8, 25, 8)
    c.put(SIGN, 5, 1, 0)
    up = [q for i in order[1:] for q in (J(*top(i), 1.3, "flip" if i % 2 else "jump"), J(*top(i), 1.0))]
    down = [J(*top(i), .8, "star") for i in (4, 5, 6)]
    return ride("cloud_hop", "Cloud Hop", 12000, 13, 34, (17, 17), c, "Hop from cloud to cloud, higher and higher, to the rainbow at the top. If you fall off, you just float down.", 8, 5,
                [lane(W(8.5, 1, .4), W(8.5, 1, 2.5), J(*top(0), 1.5), *up, P("sparkle", 8.5, 24.2, 8.5, "bell"), S(1.6, "happy", "top", 180), *down, J(6, 1, 3, .6, "seat"), W(8.5, 1, .4), one=False, gap=130)],
                {"pads": pads, "bells": [[8.5, 24, 8.5]], "slow": [[-1, 1, -1, 18, 5, 18]]}, high=28, says_key="top",
                rows=["......rrrrrr", "....rroooorr", "...rooyyyyoor", "...royy..yyor", "...cc......cc", "..cccc....cccc", "", ".......ccc", "......ccccc", "", ".ccc", "ccccc.....ccc", ".........ccccc", "", "gggggggggggggg"])


def rocket_bounce():
    c = Canvas(9, 9)
    c.disc(PUFF("grey"), 4, 0, 4, 4.5), c.disc(PUFF("orange"), 4, 0, 4, 2.6), c.disc(MAT("orange"), 4, 0, 4, 1.5)
    for x, z in ((0, 4), (8, 4), (4, 8)):
        c.box("minecraft:iron_block", x, 1, z, x, 9, z)
        for y in range(2, 9, 2):
            c.put(C("red"), x, y, z)
        c.put(lantern(), x, 10, z)
    c.box("minecraft:iron_bars", 1, 1, 7, 1, 2, 7), c.box("minecraft:iron_bars", 7, 1, 7, 7, 2, 7)
    c.put(SIGN, 2, 1, 0)
    return ride("rocket_bounce", "Rocket Bounce", 15000, 15, 38, (9, 9), c, "Stand on the launch pad. 3... 2... 1... BLAST OFF! Up into the sky, high over your whole park, and back down on the mat.", 9, 1,
                [lane(W(4.5, 1, .4), W(4.5, 1, 4.5), S(1.9, "stand", "count", 180), P("blast", 4.5, 1.2, 4.5, "blast"), J(4.5, 1, 4.5, 24, "jump"), P("poof", 4.5, 1.2, 4.5, "boing"), J(4.5, 1, 4.5, 6, "trick"),
                      J(4.5, 1, 4.5, 2, "seat"), S(1, "happy", "ride", 180), W(4.5, 1, .4))],
                {"pads": [pad(3, 3, 5, 5, [26, 0, 26], wait=50)]}, high=11,
                rows=["......ww", ".....wwww", "....wwwwww", "....wwbbww", "....wbbbbw", "....wwbbww", "....wwwwww", "...rwwwwwwr", "..rrwwwwwwrr", "..rrwwwwwwrr", "..r..yyyy..r", ".....oyyo", "......oo", "......r"])


def dragon_castle():
    n = 17
    c = Canvas(n, n)
    c.box(PUFF("purple"), 0, 0, 0, 16, 0, 16), c.box(MAT("purple"), 1, 0, 1, 15, 0, 15)
    c.box(PUFF("purple"), 5, 0, 1, 5, 0, 11), c.box(PUFF("purple"), 11, 0, 1, 11, 0, 11)
    for x in range(n):
        for z in range(n):
            if x in (0, 16) or z in (0, 16):
                c.box(PUFF("purple" if (x + z) % 4 < 2 else "pink"), x, 1, z, x, 4, z)
                if (x + z) % 2 == 0:
                    c.put(PUFF("yellow"), x, 5, z)
    for x, z in ((0, 0), (14, 0), (0, 14), (14, 14)):
        c.box(PUFF("teal"), x, 1, z, x + 2, 7, z + 2)
        for k in range(3):
            if k < 2:
                c.box(PUFF("red"), x + (k > 0), 8 + k, z + (k > 0), x + 2 - (k > 0), 8 + k, z + 2 - (k > 0))
        c.put(FENCE, x + 1, 10, z + 1), c.put("minecraft:yellow_wool", x + 1, 11, z + 1)
    c.cut(6, 1, 0, 10, 4, 0)
    c.box(PUFF("yellow"), 5, 1, 0, 5, 5, 0), c.box(PUFF("yellow"), 11, 1, 0, 11, 5, 0), c.box(PUFF("yellow"), 5, 6, 0, 11, 6, 0)
    # steps of mats up to the balcony at the back
    c.box(MAT("lime"), 3, 1, 12, 5, 2, 14), c.box(MAT("lime"), 11, 1, 12, 13, 2, 14), c.box(MAT("lime"), 6, 1, 12, 10, 5, 15)
    # the dragon: she stands on the towers behind the balcony, three blocks of air under her belly, her head over the castle
    g, y = PUFF("lime"), PUFF("yellow")
    c.ball(g, 8, 12, 14.5, 4.4, 2.6, 2.0)
    c.ball(y, 8, 11, 13.6, 2.6, 1.6, 1.4)
    for x in (4, 12):
        c.box(g, x, 5, 15, x, 11, 15)
    c.box(g, 7, 13, 10, 9, 15, 13), c.box(g, 6, 14, 7, 10, 16, 10), c.box(g, 7, 14, 5, 9, 15, 6)
    for x in (6, 10):
        c.put(PUFF("white"), x, 16, 7), c.put(C("black"), x, 15, 7), c.box(y, x, 17, 10, x, 18, 10)
    for x in (7, 9):
        c.put(C("black"), x, 15, 5)
    for x, side in ((3, -1), (13, 1)):                                                       # wings
        for k in range(4):
            c.box(PUFF("orange"), x + side * k, 13 + k, 14, x + side * k, 15 + k, 15)
    top = 6.0
    pads = [pad(1, 1, 15, 11, [1.6, .6, 4.2]), pad(3, 12, 5, 14, [2.6, .5, 4], 3.0), pad(11, 12, 13, 14, [2.6, .5, 4], 3.0), pad(6, 12, 10, 14, [1.2, .2, 2], top)]
    lanes = []
    for x, z in ((2.5, 3.5), (3.5, 7.5), (2.5, 10.5), (8.5, 4.5), (8.5, 9), (13.5, 3.5), (12.5, 7.5), (14.5, 10.5)):
        lanes.append(lane(W(8.5, 1, .4), W(8.5, 1, 1.6), W(x, 1, z), H(4, .8, 2.2), J(17 - x if x != 8.5 else 6.5, 1, z, 2.0, "trick"), H(4, 1, 2.4), W(8.5, 1, 1.6), W(8.5, 1, .4)))
    for s, x in ((0, 4.5), (1, 12.5)):
        lanes.append(lane(W(8.5, 1, .4), W(8.5, 1, 1.6), W(x, 1, 10), H(2, 1, 2), J(x, 3, 13.5, 1.6, "jump"), J(x, 3, 13.5, 1.8), J(7.5 + 2 * s, top, 13.5, 1.2, "jump"), S(2, "happy", "ride", 180),
                          J(7.5 + 2 * s, 1, 9.5, .8, "flip"), H(3, 2, 1), W(8.5, 1, 1.6), W(8.5, 1, .4)))
    return ride("dragon_castle", "Dragon Castle", 21000, 17, 44, (n, n), c, "The biggest bouncy castle in the world, with a friendly green dragon asleep on top. Bounce up the green steps to her balcony!", 10, 10,
                lanes, {"pads": pads}, high=20, PUFFS=[[7.5, 14.5, 4.6], [9.5, 14.5, 4.6]],
                rows=["..........gg", ".........ggwg", "....o...gggggg", "...ooo.gggg", "..oooggggg", ".....gggggg.", ".r..gyyyyg..r", "rrr.gyyyyg.rrr", "ttt.vpvpvp.ttt", "tttvpvpvpvpttt", "tttpvkkkkvpttt", "tttvpkkkkpvttt", "vvvvvvvvvvvvvv"])


def mega_arena():
    c = Canvas(23, 25)
    c.box(PUFF("orange"), 0, 0, 0, 22, 0, 24)
    pads, lanes = [], []
    # the floor: a court of six, three on each side of the walk (z 1-11)
    cols = ["blue", "black", "pink", "black", "lime", "black"]
    for i, x0 in enumerate((1, 6, 13, 18)):
        for j, z0 in enumerate((1, 7)):
            c.box(MAT(cols[(i + j) % 6]), x0, 0, z0, x0 + 3, 0, z0 + 4)
            pads.append(pad(x0, z0, x0 + 3, z0 + 4, [1.6, .7, 5]))
            cx, cz, gx = x0 + 2, z0 + 2.5, 11.5
            lanes.append(lane(W(11.5, 1, .4), W(gx, 1, cz), W(cx, 1, cz), H(5, .8, 2.6), H(3, 2.6, 1.4), W(gx, 1, cz), W(11.5, 1, .4)))
    # behind it: foam in the middle (z 14-22), a hoop wall on the left, a tall wall with a bell on the right
    pit(c, 8, 14, 14, 21)
    lanes += [lane(W(11.5, 1, .4), W(x, 1, 11), J(x, -.5, 17, 3.4, k), P("poof", x, 1.2, 17, "foam"), S(1.4, "seat", "foam"), W(x, -1, 20.2), W(x, 0, 21.4), W(x, 1, 22.6), W(7.5, 1, 22.6), W(7.5, 1, 12.5), W(11.5, 1, 12), W(11.5, 1, .4),
                   one=False, gap=80) for x, k in ((10.5, "flip"), (12.5, "backflip"))]
    c.box(MAT("black"), 1, 0, 14, 5, 0, 21), c.box(PUFF("blue"), 0, 1, 22, 6, 4, 22)
    hoop = hoop_wall(c, 3, 22, "red")
    pads.append(pad(1, 14, 5, 21, [2, .9, 5.2]))
    lanes.append(lane(W(11.5, 1, .4), W(11.5, 1, 12.5), W(3.5, 1, 13), J(3.5, 1, 16, 1.4), J(3.5, 1, 20, 2.4, "flip"), J(3.5, 3.6, 21.1, .5, "throw"), D(0), J(3.5, 1, 19, .6, "star"), H(2, 1.6, 1), W(3.5, 1, 13), W(11.5, 1, 12.5),
                      W(11.5, 1, .4)))
    c.box(MAT("black"), 17, 0, 14, 21, 0, 19), c.box(PUFF("yellow"), 16, 1, 21, 22, 6, 23)
    c.put(B.BELL, 19, 9, 22), c.put("minecraft:birch_planks", 19, 10, 22), c.box(FENCE, 19, 7, 23, 19, 9, 23), c.put("minecraft:birch_planks", 19, 10, 23)
    pads.append(pad(17, 14, 21, 19, [3, 1.4, 8]))
    lanes.append(lane(W(11.5, 1, .4), W(11.5, 1, 12.5), W(19.5, 1, 13), J(19.5, 1, 16, 1.6), J(19.5, 3.5, 20.6, .4), J(19.5, 1, 17.4, .5, "backflip"), J(19.5, 7, 21.8, .9, "flip"), P("sparkle", 19.5, 9.2, 22.5, "bell"),
                      S(1.6, "happy", "top", 180), J(19.5, 1, 17, .5, "star"), H(2, 1.6, 1), W(19.5, 1, 13), W(11.5, 1, 12.5), W(11.5, 1, .4)))
    # flags, lights and a big gate
    for x in (0, 22):
        for z in range(0, 21, 5):
            c.box("minecraft:quartz_pillar", x, 1, z, x, 5, z), c.put("minecraft:sea_lantern", x, 6, z)
        for z in range(1, 20):
            if z % 5:
                c.put(PUFF("blue" if x else "red"), x, 1, z)
    for x in (8, 14):
        c.box("minecraft:quartz_pillar", x, 1, 0, x, 6, 0)
    for x in range(7, 16):
        c.put(PUFF(["red", "orange", "yellow", "lime", "blue", "purple", "pink"][x % 7]), x, 7, 0)
    c.put("minecraft:gold_block", 11, 8, 0)
    return ride("mega_arena", "Mega Bounce Arena", 30000, 20, 50, (23, 25), c, "The greatest trampoline hall in the whole world: eight big trampolines, a hoop, a foam pit, and a wall with a bell. All in one!", 12, 12,
                lanes, {"pads": pads, "foam": [[8, -1, 14, 15, 1.1, 22]], "hoops": [hoop], "bells": [[19.5, 8.6, 22.5]]}, high=11, says_key="flip",
                rows=[".rroyygbbvvpp", ".s....GG....s", ".s...GGGG...s", ".s....GG....s", ".s..........s", ".s.f......f.s", ".soo.o..o.oos", ".s.o.b..b.o.s", ".obbobkkbobbo", ".obbobkkbobbo", ".oooooooooooo", ".opgyopgyopgo", ".oooooooooooo"])


THINGS = [mini_tramp(), bouncy_dots(), bouncy_castle(), big_tramp(), foam_pit(), tramp_court(), tumble_track(), slam_dunk(), dodgeball(), sticky_wall(), wall_run(), moon_bounce(), big_blob(),
          glow_bounce(), roo_ride(), bounce_tower(), cloud_hop(), rocket_bounce(), dragon_castle(), mega_arena()]


# ---------------------------------------------------------------- for the scripts
def table_js():
    ids = {k: getattr(B, k) for k in ("BALL", "ROO", "SEAT", "DODGEBALL", "SOCKS", "HOOP", "RACK", "SOCK_STAND")}
    puffs = {"poof": B.POOF, "sparkle": B.SPARK, "blast": B.FLAME}
    sounds = {"boing": ["mob.slime.big", 1.25, .5], "foam": ["mob.sheep.shear", .6, .8], "bell": ["block.bell.hit", 1.2, 1.0], "stick": ["mob.slime.attack", .8, .9], "peel": ["mob.slime.squish", 1.3, .9],
              "blast": ["random.explode", 1.5, .5], "dunk": ["random.levelup", 1.6, .6], "bonk": ["random.pop", .7, .9], "throw": ["random.bow", 1.3, .5], "tick": ["note.pling", 1.0, .9], "flip": ["mob.bat.takeoff", 1.5, .5]}
    from .core import FLIP, bob_look
    return ("// MADE BY tools/make_bounce.py from tools/bounce/things.py - change it there, not here.\n"
            f"export const B_IDS = {json.dumps(ids)};\nexport const PUFFS = {json.dumps(puffs)};\nexport const SNDS = {json.dumps(sounds)};\n"
            f"export const FLIP = {round(FLIP * 20)};\nexport const BOB_LOOK = {bob_look()};\n"
            f"export const TRICKS = {json.dumps({'DOLLAR': 1, 'MOST': 6, 'REST': 40, 'RECORD': 2})};\n")
