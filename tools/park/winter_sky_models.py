"""The looks and the ways of Husky Sled Dash and Snowflake Flyer (tools/park/things/winter_sky.py has the plans, numbers and words;
what the parts DO is in ParkAddon/behavior_pack/scripts/brains/winter_sky.js). Made with the helpers of thrill_models.py.

A model is written in the thing's own directions (x across, y up, z toward the back), measured from its mob's own point; a mob that
moves has its FRONT toward +z (then +x is its LEFT side). Bones that turn, the way the game turns them:
    rotation x = +a dips the front, and what stands up goes toward +z
    rotation y = +a carries +x toward +z (and +z toward -x: the same way round as a yaw)
    rotation z = +a dips the +x end, and what stands up goes toward +x
(An animation's `position` is in pixels and its z is the other way round: + is toward the BACK.)
"""
import math

from . import coasters_models as CM
from . import thrill_models as M
from .common import hexc, shade
from .winter_hills_models import penguin_boxes

sin, cos, rad = math.sin, math.cos, math.radians
WHITE, SNOW, SHADOW, ICE, DEEP = hexc("fbfdff"), hexc("f1f7ff"), hexc("d6e6f7"), hexc("a9d8f5"), hexc("5aa9e0")
RED, GOLD, INK, WOOD, WOOD_D = hexc("e23b3b"), hexc("ffd23f"), hexc("23232e"), hexc("a86b38"), hexc("6b4426")

# ================================================================ Husky Sled Dash: the track
# Seen from above: a flat ring of three lanes round (8.5 .. 18.5, 10.5). The start is on the front straight; everybody runs toward +x,
# round the right bend (through the snow tunnel), back along the back straight (two bumps) and round the left bend.
# "s" is the way along the MIDDLE line (radius RM) for all lanes: who has the same s is side by side. Lane 0 is the outer one (radius
# 6.1), lane 1 the inner one, lane 2 the penguin's narrow one.
DASH = {"xa": 8.5, "xb": 18.5, "cz": 10.5, "R": [6.1, 3.35, 1.65], "RM": 4.725, "half": 1.375, "x0": 12.6, "step": 0.1,
        "OFF": 0.76,                  # how far a team can be steered to each side
        "AHEAD": 2.2,                 # the huskies run this far in front of the sled's middle
        "bumps": [(11.2, 3.4, .5), (15.6, 3.4, .5)],     # on the back straight: middle x, length, height
        "ease": 1.6}
LAP = 2 * (DASH["xb"] - DASH["xa"]) + 2 * math.pi * DASH["RM"]


def bump(x):
    """The snow's height on the back straight at x."""
    h = 0.0
    for cx, w, top in DASH["bumps"]:
        d = abs(x - cx) / (w / 2)
        if d < 1:
            h += top * (.5 + .5 * cos(math.pi * d))
    return h


def _geo(lane, a):
    """The point at length a of a lane (from the start spot) -> x, y, z, yaw, pitch."""
    D = DASH
    R, xa, xb, cz = D["R"][lane], D["xa"], D["xb"], D["cz"]
    st = xb - xa
    a = (a + D["x0"] - xa) % (2 * st + 2 * math.pi * R)
    if a < st:
        return xa + a, 1.0, cz - R, -90.0, 0.0
    a -= st
    if a < math.pi * R:
        t = -math.pi / 2 + a / R
        return xb + R * cos(t), 1.0, cz + R * sin(t), CM.yaw_deg(-sin(t), cos(t)), 0.0
    a -= math.pi * R
    if a < st:
        x = xb - a
        return x, 1 + bump(x), cz + R, 90.0, math.degrees(math.atan2(bump(x - .55) - bump(x + .55), 1.1))
    a -= st
    t = math.pi / 2 + a / R
    return xa + R * cos(t), 1.0, cz + R * sin(t), CM.yaw_deg(-sin(t), cos(t)), 0.0


def lane_rows(lane):
    """One row every `step` of s: [x, y, z, yaw, pitch, da]: da = how much further along s the huskies are. (Speeds along a bend are
    another lane's times R / RM; that change is spread over `ease` blocks, so that nobody jerks.)"""
    D = DASH
    st, n = D["xb"] - D["xa"], round(LAP / D["step"])
    d = LAP / n
    R, k = D["R"][lane], D["R"][lane] / D["RM"]
    m = 10                                                     # (worked out in finer steps)
    N = n * m
    bend = math.pi * D["RM"]

    def f(s):
        s = (s + D["x0"] - D["xa"]) % LAP
        return k if st < s < st + bend or 2 * st + bend < s else 1.0
    raw = [f((i + .5) * d / m) for i in range(N)]
    w = round(D["ease"] / (d / m))
    acc = [0.0]
    for v in raw + raw + raw:
        acc.append(acc[-1] + v)
    soft = [(acc[N + i + w + 1] - acc[N + i - w]) / (2 * w + 1) for i in range(N)]
    total = 2 * st + 2 * math.pi * R
    fix = total / (sum(soft) * d / m)
    along = [0.0]
    for v in soft:
        along.append(along[-1] + v * fix * d / m)
    out, j = [], 0
    for i in range(n):
        a = along[i * m]
        j = max(j, i * m)
        while (along[j % N] + (total if j >= N else 0)) < a + D["AHEAD"]:
            j += 1
        out.append([*_geo(lane, a), (j - i * m) * d / m])
    return out


def row_at(rows, s, off=0.0):
    """Where somebody is at s, `off` to the right of the lane's middle -> [x, y, z, yaw, pitch]. (dashAt in winter_sky.js: the same sums.)"""
    n = len(rows)
    q = (s % LAP) / LAP * n
    i = math.floor(q)
    a, b, t = rows[i % n], rows[(i + 1) % n], q - i
    v = [a[c] + (b[c] - a[c]) * t for c in range(3)]
    yaw = a[3] + (((b[3] - a[3] + 540) % 360) - 180) * t
    pitch = a[4] + (b[4] - a[4]) * t
    return [v[0] - cos(rad(yaw)) * off, v[1], v[2] - sin(rad(yaw)) * off, ((yaw + 180) % 360) - 180, pitch]


SLOTS = 10
# where the biscuits and heaps lie along s (not over the start, where people get on)
SLOT_AT = [round(6.0 + i * (LAP - 9.0) / SLOTS, 2) for i in range(SLOTS)]


def arc_strip(name, cx, a0, a1, r, w, y0, y1, colours, n):
    """A ring's part made of n straight pieces (one bone each), from angle a0 to a1 (degrees; 0 = +x, 90 = +z) round (cx, cz)."""
    out = []
    cz = DASH["cz"]
    da = (a1 - a0) / n
    half = (r + w / 2) * math.tan(rad(da / 2)) + .01
    for i in range(n):
        out.append(M.bone(f"{name}{i}", "root", pivot=(cx, 0, cz), rot=(0, a0 + (i + .5) * da, 0),
                          boxes=[(cx + r - w / 2, y0, cz - half, cx + r + w / 2, y1, cz + half, colours[i % len(colours)])]))
    return out


def course():
    """What lies on the ground of the sled track and never moves: red and white kerbs, low walls of snow between the lanes, the tracks
    of runners, the two bumps, the line at the finish, and a big golden dog biscuit in the middle."""
    D = DASH
    xa, xb, cz, R, h = D["xa"], D["xb"], D["cz"], D["R"], D["half"]
    rims = [(R[0] + h, .22, .17, (RED, WHITE)), (R[0] - h, .16, .2, (ICE,)), (R[1] - h, .16, .2, (ICE,)), (R[2] - .42, .16, .17, (WHITE, RED))]
    flat, bones = [], [M.bone("root")]
    for i, (r, w, y, cols) in enumerate(rims):
        n = max(5, round(r * math.pi / 1.45))
        bones += arc_strip(f"r{i}_", xb, -90, 90, r, w, 1, 1 + y, cols, n) + arc_strip(f"l{i}_", xa, 90, 270, r, w, 1, 1 + y, cols, n)
        parts = 7 if len(cols) == 2 else 1
        for z, back in ((cz - r, False), (cz + r, True)):
            for k in range(parts):
                x0, x1 = xa + (xb - xa) * k / parts, xa + (xb - xa) * (k + 1) / parts
                if back:                                         # (over the bumps in steps)
                    lift = max(bump(x0), bump(x1), bump((x0 + x1) / 2)) if parts > 1 else 0
                    flat.append((x0, 1, z - w / 2, x1, 1 + y + lift, z + w / 2, cols[k % len(cols)]))
                else:
                    flat.append((x0, 1, z - w / 2, x1, 1 + y, z + w / 2, cols[k % len(cols)]))
    # the bumps, right across the three lanes: one box for every step of the height
    for cx, w, top in D["bumps"]:
        steps = round(top * 16)
        for j in range(1, steps + 1):
            y = (j - .5) / 16
            half = w / 2 * math.acos(max(-1, min(1, 2 * y / top - 1))) / math.pi
            flat.append((cx - half, 1 + (j - 1) / 16, cz + R[2] - .42, cx + half, 1 + j / 16, cz + R[0] + h, SNOW if j % 4 else SHADOW))
        for j in range(3):                                      # a blue stripe on top: here it goes hop
            flat.append((cx - .12, 1 + top, cz + R[j] - .7 + .4 * (j == 2), cx + .12, 1.02 + top, cz + R[j] + .7 - .4 * (j == 2), DEEP))
    # where runners went: thin blue lines along the straights
    for z in (cz - R[0], cz - R[1]):
        for dz in (-.36, .36):
            flat.append((xa, 1, z + dz - .04, xb, 1.025, z + dz + .04, ICE))
    # the finish: a chequered line over all the lanes
    for i in range(12):
        z = 3.05 + i * .52
        for k in (0, 1):
            flat.append((9.5 + k * .3, 1, z, 9.8 + k * .3, 1.035, z + .52, INK if (i + k) % 2 else WHITE))
    # the golden biscuit on its stand
    x, z = 14.0, 10.5
    flat += [(x - 1.0, 1, z - .4, x + 1.0, 1.5, z + .4, RED), (x - .9, 1.5, z - .35, x + .9, 1.62, z + .35, WHITE)]
    flat += [(x - .95, 2.32, z - .2, x + .95, 2.88, z + .2, GOLD)]
    for s in (-1, 1):
        a = x + s * 1.1
        flat += [(a - .33, 1.85, z - .24, a + .33, 2.55, z + .24, GOLD), (a - .33, 2.65, z - .24, a + .33, 3.35, z + .24, GOLD)]
    flat += [(x - .12, 1.62, z - .12, x + .12, 2.32, z + .12, WOOD)]
    bones[0] = M.bone("root", boxes=flat)
    return bones


# ================================================================ sleds, huskies, penguin
SLED = {"bench": .5, "places": [.18, -.6]}                       # the bench's top; where the two sit (toward the front)


def sled():
    """A wooden sled for two. Colour keys A, B are its team's (its picture). Bones: tilt (with the bumps) > lean > rope."""
    b = []
    for s in (-1, 1):
        x = s * .33
        b += [(x - .05, 0, -.95, x + .05, .07, .8, "M"), (x - .05, .05, .8, x + .05, .22, .92, "M"), (x - .05, .2, .9, x + .05, .42, .98, "M"),
              (x - .04, .07, -.7, x + .04, .24, -.6, "W"), (x - .04, .07, .35, x + .04, .24, .45, "W")]
        x = s * .42
        b.append((x - .04, .24, -.9, x + .04, .62, .72, "A"))
        b.append((x - .055, .6, -.92, x + .055, .68, .74, "B"))
    b += [(-.4, .24, -.95, .4, .33, .8, "W"), (-.38, .33, -.82, .38, .5, .42, "C"), (-.38, .5, -.235, .38, .535, -.185, "B")]
    b += [(-.44, .3, .7, .44, .72, .82, "A"), (-.44, .72, .74, .44, .84, .86, "B"), (-.12, .42, .82, .12, .64, .85, "B")]          # the front, turned up
    b += [(-.44, .3, -.98, .44, 1.0, -.88, "A"), (-.46, 1.0, -1.0, .46, 1.08, -.86, "B")]                                           # the back
    b += [(.38, 1.08, -.95, .43, 2.0, -.9, "W"), (.395, 1.62, -.9, .415, 1.98, -.35, "A"), (.39, 1.74, -.9, .42, 1.86, -.35, "B")]      # its flag
    rope = [(-.025, .34, .8, .025, .39, 1.72, "R"), (-.42, .34, 1.68, .42, .39, 1.73, "W")]
    return [M.bone("root"), M.bone("tilt", "root", pivot=(0, .1, 0)), M.bone("lean", "tilt", pivot=(0, 0, 0), boxes=b), M.bone("rope", "tilt", pivot=(0, .36, .8), boxes=rope)]


TEAM_X = .28                                                     # the two huskies run this far left and right of the middle


def huskies():
    """A team: two fluffy huskies side by side (their mob's point between them, on the snow). Colour keys: F fur, L its light part, A the
    team's colour. Bones of dog d (0 left, 1 right): d_dog > d_body (> d_head > d_tongue, d_tail), d_fl, d_fr, d_bl, d_br; d_bowl."""
    bones = [M.bone("root")]
    for d, x in enumerate((TEAM_X, -TEAM_X)):
        X = lambda bs: [(b[0] + x, b[1], b[2], b[3] + x, b[4], b[5], b[6]) for b in bs]
        body = [(-.2, .32, -.42, .2, .7, .34, "F"), (-.17, .27, -.36, .17, .36, .3, "L"), (-.22, .33, .16, .22, .68, .42, "L"), (-.225, .5, .02, .225, .74, .3, "F"),
                (-.235, .3, -.04, .235, .755, .05, "A")]
        head = [(-.2, .66, .28, .2, .98, .6, "F"), (-.215, .66, .34, .215, .82, .56, "L"), (-.16, .66, .6, .16, .8, .64, "L"), (-.1, .66, .62, .1, .79, .84, "L"), (-.055, .75, .82, .055, .81, .87, "K"),
                (-.13, .81, .59, -.05, .89, .62, "E"), (.05, .81, .59, .13, .89, .62, "E"), (-.12, .91, .59, -.05, .95, .615, "L"), (.05, .91, .59, .12, .95, .615, "L"),
                (-.19, .96, .36, -.07, 1.14, .45, "F"), (.07, .96, .36, .19, 1.14, .45, "F"), (-.16, .97, .44, -.1, 1.08, .46, "P"), (.1, .97, .44, .16, 1.08, .46, "P")]
        tail = [(-.075, .62, -.6, .075, .78, -.38, "F"), (-.085, .72, -.68, .085, .98, -.5, "F"), (-.075, .92, -.58, .075, 1.04, -.36, "L")]
        B = lambda n, p, pv, bs: M.bone(f"{d}_{n}", p if p == "root" else f"{d}_{p}", pivot=(pv[0] + x, pv[1], pv[2]), boxes=X(bs))
        bones += [B("dog", "root", (0, 0, 0), []), B("body", "dog", (0, .35, -.3), body), B("head", "body", (0, .72, .32), head),
                  B("tongue", "head", (0, .68, .7), [(-.045, .54, .7, .045, .67, .74, "P")]), B("tail", "body", (0, .64, -.4), tail)]
        for n, lx, lz in (("fl", .12, .24), ("fr", -.12, .24), ("bl", .12, -.3), ("br", -.12, -.3)):
            bones.append(B(n, "dog", (lx, .38, lz), [(lx - .065, 0, lz - .07, lx + .065, .38, lz + .07, "L")]))
        bones.append(B("bowl", "root", (0, 0, .98), [(-.17, 0, .82, .17, .14, 1.14, "A"), (-.12, .14, .87, .12, .19, 1.09, "W")]))
    return bones


def team_colours(k):
    """Colour key -> colour, for the sled and the huskies of team k."""
    a, b = (("e23b3b", "fbfbf4"), ("2f6fe0", "ffd23f"))[k]
    fur, light = (("5d6675", "f6f9fc"), ("a5643a", "fdf3e4"))[k]
    cols = {"A": a, "B": b, "C": ("f3c89a", "cfe4fb")[k], "M": "8d98a6", "W": "a86b38", "R": "6b4426", "F": fur, "L": light, "K": "1c1c24", "E": "3f9be8", "P": "ff8fa8"}
    out = {}
    for q, c in cols.items():
        c = hexc(c)
        out.update({q + "t": shade(c, 12), q + "s": c, q + "b": shade(c, -40)})
    return out


def husky_anims():
    """park:act: 0 sitting and waiting, 1 running (v.ph: the legs' round), 2 a treat out of a bowl, 3 being petted."""
    def each(fn):
        out = {}
        for d in (0, 1):
            for n, v in fn(d).items():
                out[f"{d}_{n}"] = v
        return out
    wag = lambda d, fast: [0, f"{30 if fast > 900 else 22} * math.sin(q.life_time * {fast} + {d * 130})", 0]
    pant = lambda d: {"scale": [1, f"1 + 0.25 * math.sin(q.life_time * 900 + {d * 70})", 1]}
    nobowl = {"bowl": {"scale": 0}}
    leg = lambda d, off: {"rotation": [f"math.sin(v.ph + {off + d * 140}) * 46", 0, 0]}
    return {
        # sitting: the back end goes down, the hind legs lie forward
        "sit": {"loop": True, "bones": each(lambda d: {**nobowl, "body": {"rotation": [-28, 0, 0], "position": [0, -2.6, 0]}, "head": {"rotation": [f"26 + 5 * math.sin(q.life_time * 80 + {d * 200})", f"22 * math.sin(q.life_time * 41 + {d * 170})", f"6 * math.sin(q.life_time * 60 + {d * 90})"]},
                                                       "bl": {"rotation": [-78, 0, 0], "position": [0, -4.6, 0]}, "br": {"rotation": [-78, 0, 0], "position": [0, -4.6, 0]}, "tail": {"rotation": wag(d, 520)}, "tongue": pant(d)})},
        "run": {"loop": True, "bones": each(lambda d: {**nobowl, "dog": {"position": [0, f"1.3 * math.abs(math.sin(v.ph + {d * 140})) * math.min(1, v.run)", 0]}, "body": {"rotation": [f"5 * math.sin(v.ph + {60 + d * 140})", 0, 0]},
                                                       "head": {"rotation": [f"-4 * math.sin(v.ph + {60 + d * 140})", 0, 0]}, "fl": leg(d, 0), "fr": leg(d, 35), "bl": leg(d, 190), "br": leg(d, 225),
                                                       "tail": {"rotation": [-18, f"10 * math.sin(v.ph + {d * 90})", 0]}, "tongue": pant(d)})},
        "eat": {"loop": True, "bones": each(lambda d: {"head": {"rotation": [f"52 + 9 * math.sin(q.life_time * 700 + {d * 120})", 0, 0], "position": [0, -3.4, -1.2]}, "body": {"rotation": [9, 0, 0]}, "tail": {"rotation": wag(d, 1100)}, "tongue": {"scale": 0}})},
        "pet": {"loop": True, "bones": each(lambda d: {**nobowl, "dog": {"position": [0, f"2.2 * math.abs(math.sin(q.life_time * 420 + {d * 90}))", 0]}, "head": {"rotation": [-16, 0, f"18 * math.sin(q.life_time * 300 + {d * 120})"]},
                                                       "fl": {"rotation": [f"-26 * math.abs(math.sin(q.life_time * 420 + {d * 90}))", 0, 0]}, "fr": {"rotation": [f"-26 * math.abs(math.sin(q.life_time * 420 + {d * 90}))", 0, 0]}, "tail": {"rotation": wag(d, 1300)}, "tongue": pant(d)})},
    }


def penguin():
    """The third racer: he slides on his tummy (bone lie: turned over by its animation)."""
    p = penguin_boxes(scarf="ffd23f", k=.95)
    cap = [(-.2, .93, -.16, .2, 1.05, .18, hexc("ff8a2a")), (-.06, 1.05, -.05, .06, 1.17, .07, WHITE), (-.23, .9, .16, .23, .96, .3, hexc("ff8a2a"))]
    return [M.bone("root"), M.bone("lie", "root", pivot=(0, .2, 0), boxes=p["body"] + p["wing"]), M.bone("head", "lie", pivot=(0, .6, 0), boxes=p["head"] + cap)]


def penguin_anims():
    """park:act: 0 he stands and hops, 1 he slides on his tummy, 2 he has nodded off."""
    return {"stand": {"loop": True, "bones": {"lie": {"position": [0, "1.4 * math.abs(math.sin(q.life_time * 300))", 0], "rotation": [0, 0, "7 * math.sin(q.life_time * 150)"]}, "head": {"rotation": [0, "28 * math.sin(q.life_time * 75)", 0]}}},
            "slide": {"loop": True, "bones": {"lie": {"rotation": [84, 0, "9 * math.sin(q.life_time * 420)"], "position": [0, 1.6, 5]}, "head": {"rotation": [-62, 0, 0]}}},
            "nap": {"loop": True, "bones": {"lie": {"rotation": [84, 0, 0], "position": [0, 1.6, 5], "scale": ["1 + 0.04 * math.sin(q.life_time * 120)", "1", "1 + 0.09 * math.sin(q.life_time * 120)"]}, "head": {"rotation": [-10, 24, 0]}}}}


def goodies(rows):
    """All the dog biscuits and snow heaps of the two sled lanes: one mob. Bone t<lane>_<slot> has its pivot in the middle of the lane and what
    lies there on its RIGHT; turned half round it is on the left. b = the biscuit, h = the heap. -> bones, from the thing's own (0, 0, 0)"""
    bones = [M.bone("root")]
    gold, dark = hexc("f0b35a"), hexc("d9923a")
    for lane in (0, 1):
        for i, s in enumerate(SLOT_AT):
            x, y, z, yaw, _ = row_at(rows[lane], s)
            a = rad(yaw)
            px, pz = x - cos(a) * DASH["OFF"], z - sin(a) * DASH["OFF"]
            for kind in "bh":
                bones.append(M.bone(f"{kind}{lane}_{i}", "root", pivot=(x, y, z)))
            q = .62 + y
            bones.append(M.bone(f"c{lane}_{i}", f"b{lane}_{i}", pivot=(px, q, pz), boxes=[(px - .2, q - .08, pz - .06, px + .2, q + .08, pz + .06, gold)]
                                + [(px + k - .11, q - .19, pz - .075, px + k + .11, q + .19, pz + .075, dark if k > 5 else gold) for k in (-.24, .24)]))
            bones.append(M.bone(f"p{lane}_{i}", f"h{lane}_{i}", pivot=(px, y, pz), boxes=[(px - .4, y, pz - .4, px + .4, y + .16, pz + .4, WHITE), (px - .3, y + .16, pz - .3, px + .3, y + .34, pz + .3, SNOW),
                                                                                             (px - .16, y + .34, pz - .16, px + .16, y + .48, pz + .16, WHITE)]))
    return bones


def goodies_anim():
    """What lies at every slot is a number 0..6 (nothing; biscuit left, right; heap left, right; biscuit left and heap right; the other way
    round), five of them in one property (park:g0 .. g3: lane 0 slots 0-4, 5-9, lane 1 ...)."""
    bones = {}
    for lane in (0, 1):
        for i in range(SLOTS):
            n = f"math.mod(math.floor(q.property('park:g{lane * 2 + i // 5}') / {7 ** (i % 5)} + 0.01), 7)"
            v = f"v.n{lane}_{i}"
            has = lambda *ks: "(" + " || ".join(f"math.abs({v} - {k}) < 0.5" for k in ks) + ")"
            bones[f"b{lane}_{i}"] = {"scale": f"{has(1, 2, 5, 6)} ? 1 : 0", "rotation": [0, f"{has(1, 5)} ? 180 : 0", 0]}
            bones[f"h{lane}_{i}"] = {"scale": f"{has(3, 4, 5, 6)} ? 1 : 0", "rotation": [0, f"{has(3, 6)} ? 180 : 0", 0]}
            bones[f"c{lane}_{i}"] = {"rotation": [0, f"q.life_time * 130 + {i * 36}", 0], "position": [0, f"1.6 * math.sin(q.life_time * 160 + {i * 50})", 0]}
            bones[f"b{lane}_{i}"]["_n"] = f"{v} = {n};"
    pre = [b.pop("_n") for b in bones.values() if "_n" in b]
    return {"loop": True, "bones": bones}, pre


# ================================================================ Snowflake Flyer
# The flake turns round the tower's middle line; two chairs hang from each of its six arms. A row of the ride for every tick:
# [spin, up, swing, free]: degrees, blocks above its place at rest, degrees outward, 0..1 how much a chair may go its own way.
FLYER = {"centre": (7.5, 7.5), "arm": 4.6, "side": .62, "L": 3.2, "rest": 1.5, "top": 14.6, "arms": 6, "secs": 27, "turns": 3,
         "UP": (11.0, -.85), "DOWN": (-5.0, .9)}                 # looking all the way up / down: more swing (degrees), longer chains (blocks)
FLYER["r"] = math.hypot(FLYER["arm"], FLYER["side"])
SEAT_ANGLES = [round(a * 360 / FLYER["arms"] + s * math.degrees(math.atan2(FLYER["side"], FLYER["arm"])), 3) for a in range(FLYER["arms"]) for s in (-1, 1)]


def flyer_motion():
    F = FLYER
    n = F["secs"] * 20
    lift = lambda k: min(CM.smooth((k - 24) / 170), CM.smooth((n - 24 - k) / 170))
    w = [min(CM.smooth(k / 150), CM.smooth((n - k) / 150)) for k in range(n + 1)]
    whole = sum(w)
    out, spin, swing = [], 0.0, 0.0
    for k in range(n + 1):
        per = w[k] / whole * 360 * F["turns"]                    # degrees this tick
        spin += per
        om = rad(per * 20)
        r = F["r"] + F["L"] * sin(rad(swing))
        swing += (math.degrees(math.atan(om * om * r / 9.8)) - swing) * .12
        up = F["top"] * lift(k)
        free = CM.smooth((up - 3) / 5)
        out.append([round(spin % 360, 2), round(up + .3 * free * sin(k / 13), 3), round(swing * min(1, up / 1.5), 2), round(free, 3)])
    out[0] = out[-1] = [0.0, 0.0, 0.0, 0.0]
    return out


def flyer_seat(row, i, own=0.0):
    """Where chair i is (the top of its seat): x, y, z, own yaw, swing, length of its chains. own -1..1: what its rider wants. (seatOf in
    winter_sky.js: the same sums.)"""
    F = FLYER
    spin, up, swing, free = row
    q = F["UP"] if own > 0 else F["DOWN"]
    th = swing + free * abs(own) * q[0]
    L = F["L"] + free * abs(own) * q[1]
    b = spin + SEAT_ANGLES[i]
    r = F["r"] + L * sin(rad(th))
    return [F["centre"][0] + r * cos(rad(b)), F["rest"] + F["L"] + up - L * cos(rad(th)), F["centre"][1] + r * sin(rad(b)), ((b + 180) % 360) - 180, th, L]


def flake():
    """The great snowflake, lying flat; its middle point is on the tower's middle line at the height the chains hang from."""
    F = FLYER
    bones = [M.bone("root"), M.bone("spin", "root")]
    for i in range(F["arms"]):
        a = i * 360 / F["arms"]
        e = F["arm"]
        boxes = [(1.72, .02, -1.04, 2.16, .46, 1.04, DEEP), (1.66, .46, -1.0, 2.24, .56, 1.0, WHITE), (2.1, .06, -.17, e + .75, .34, .17, WHITE), (2.2, .02, -.07, e + .6, .38, .07, ICE),
                 (e - .12, .0, -.95, e + .12, .26, .95, ICE), (e + .55, .0, -.3, e + .9, .4, .3, DEEP)]
        for s in (-1, 1):                                        # a snowball where the chains are tied (it hides their ends)
            z = s * F["side"]
            boxes.append((e - .24, -.24, z - .24, e + .24, .2, z + .24, WHITE))
        bones.append(M.bone(f"arm{i}", "spin", rot=(0, a, 0), boxes=boxes))
        for j, (x, ln, c) in enumerate(((2.75, 1.05, ICE), (3.65, .75, WHITE))):
            for s in (-1, 1):
                bones.append(M.bone(f"tw{i}_{j}{'ab'[s > 0]}", f"arm{i}", pivot=(x, 0, 0), rot=(0, s * 58, 0), boxes=[(x, .09, -.1, x + ln, .31, .1, c)]))
    return bones


def flake_anim():
    return {"loop": True, "bones": {"spin": {"rotation": [0, "v.sp", 0]}}}


CHAIRS = ["e23b3b", "ff8a2a", "ffd23f", "3fae4a", "3f8fe0", "b07ae8"]


def flyer_chair():
    """A chair on two chains; its mob's point is the middle of the seat's top, its front +z (the way it flies), outward +x. Bones: chain (leans
    in to the arm, gets longer and shorter), seat (leans half as much). Colour key A: the chair's."""
    seat = [(-.32, -.09, -.24, .32, 0, .26, "A"), (-.32, 0, -.32, .32, .62, -.24, "A"), (-.05, .2, -.35, .05, .52, -.32, "W"), (-.16, .32, -.35, .16, .4, -.32, "W")]
    for s in (-1, 1):
        x = s * .345
        seat += [(x - .035, -.05, -.32, x + .035, .34, -.25, "D"), (x - .035, .3, -.3, x + .035, .36, .28, "D")]
    chain = [(s * .345 - .025, .3, -.025, s * .345 + .025, 3.05, .025, "D") for s in (-1, 1)] + [(-.4, 3.0, -.05, .4, 3.12, .05, "D")]
    return [M.bone("root"), M.bone("seat", "root", boxes=seat), M.bone("chain", "root", boxes=chain)]


def chair_colours(k):
    out = {}
    for q, c in (("A", CHAIRS[k]), ("W", "fbfdff"), ("D", "66748a")):
        c = hexc(c)
        out.update({q + "t": shade(c, 12), q + "s": c, q + "b": shade(c, -40)})
    return out


def chair_anim():
    return {"loop": True, "bones": {"seat": {"rotation": [0, 0, "-0.4 * v.sw"]}, "chain": {"rotation": [0, 0, "-v.sw"], "scale": [1, f"v.ln / {FLYER['L']}", 1]}}}
