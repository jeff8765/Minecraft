"""Two rides for Shiverpop Valley, the winter park (ParkAddon/design/winter.md):

    husky_sled   Husky Sled Dash: two teams of huskies race three rounds of a snowy track with a tunnel and two bumps; the third racer is
                 a penguin on his tummy. Whoever sits in front steers by looking: dog biscuits make the huskies fly, snow heaps go POOF.
                 At the end: a silly place, and a treat for the huskies. Tap a husky to pet it.
    snow_flyer   Snowflake Flyer: chairs on chains under a giant snowflake that climbs an icicle tower and turns; the chairs swing out. Look up
                 or down to fly a little higher or lower. At the top it snows glitter.

How a thing is written: tools/park/plan.py. Models and ways: tools/park/winter_sky_models.py. Numbers and words for the script ->
scripts/winter_sky_table.js; the script: brains/winter_sky.js (steering by looking: brains/look.js). Needs only the module `starter`.
Notes: ParkAddon/design/winter_sky.md.
"""
import json
import math

from PIL import Image

from .. import slides_models as SM
from .. import thrill_models as M
from .. import winter_sky_models as S
from ..common import grid, outline
from ..core_gen import SIGN_ID
from ..plan import facing, lantern, leaves, slab, stairs, thing
from . import coasters as CO
from . import slides as SL
from .thrill import _cells_to_boxes, _free, _solid

BRAINS = ["brains/winter_sky.js"]
IDS = {k: f"park:{v}" for k, v in {"course": "sled_course", "goodies": "sled_goodies", "sled": "husky_sleigh", "team": "husky_team", "penguin": "racing_penguin",
                                   "flake": "flyer_flake", "chair": "flyer_chair"}.items()}
FX = {"poof": "park:sled_poof", "dust": "park:sled_dust", "crumbs": "park:sled_crumbs", "glitter": "park:flyer_glitter", "heart": "minecraft:heart_particle", "confetti": "park:confetti"}
TAPPED = "park:husky_tapped"

SNOW, PACKED, BLUE, LAMP = "minecraft:snow", "minecraft:packed_ice", "minecraft:blue_ice", "minecraft:sea_lantern"
PLANK, FENCE, LOG, PINE = "minecraft:spruce_planks", "minecraft:spruce_fence", "minecraft:spruce_log", leaves("minecraft:spruce_leaves")
RED_C, WHITE_C = "minecraft:red_concrete", "minecraft:white_concrete"
WOOL = lambda c: f"minecraft:{c}_wool"
SIGN = lambda x, z=0: (facing(SIGN_ID, "-z"), x, 1, z, x, 1, z)


def _pine(x, z, high=4):
    """A thin pine: its trunk's own square, one more all round from y 3 up, snow on top."""
    out = [(LOG, x, 1, z, x, high, z)]
    for y in range(3, high + 1, 2):
        out += [(PINE, x - 1, y, z, x + 1, y, z), (PINE, x, y, z - 1, x, y, z + 1), (LOG, x, y, z, x, y, z)]
    return out + [(PINE, x, high + 1, z, x, high + 1, z), (SNOW, x, high + 2, z, x, high + 2, z)]


def _candy(x, z, y0, y1):
    return [(RED_C if (y - y0) % 2 == 0 else WHITE_C, x, y, z, x, y, z) for y in range(y0, y1 + 1)]


# ================================================================ the script's numbers and words
SK = {
    "SAFE_FALL": 2.5, "AGAIN": 30, "WALK": 2.6,
    "WAIT": 70,              # ticks until it starts once somebody sits...
    "HOLD": 160,             # ...and at most this many more for guests on their way to a seat
    "CLOSE": 14,
    "TAP_REST": 14,          # ticks between two pets
}
DASH_GO = {
    "laps": 3, "lap": round(S.LAP, 4), "off": S.DASH["OFF"], "slots": S.SLOT_AT, "bench": S.SLED["bench"], "places": S.SLED["places"],
    "V": 4.9,                # blocks a second along the middle line
    "BOOST": [1.38, 26],     # a biscuit: this much faster, for this many ticks
    "SLOW": [0.5, 22],       # a snow heap: this much slower, for this many ticks
    "PULL": [0.02, 0.11],    # whoever is behind gets a little faster (for every block, at most)
    "SIDE": 3.0,             # how fast a team moves over (blocks a second)
    "CATCH": 0.5,            # a biscuit or heap within this much of the team's middle counts
    "LOOK": 1.6,             # "straight on" is toward the middle of the lane this far ahead...
    "STEER": {"dead": 10, "full": 36},      # ...give or take: so both looking along the sled and looking at the huskies is straight on, in bends too
    "FIN": 5.8,              # the sled is this far from its stopping place when the huskies' noses cross the finish
    "GUEST": 0.72,           # how often a guest steers the right way
    "COUNT": 14, "TREAT": 74,
    "REFILL": 9,             # what lies on the track is laid out anew when a sled is this far past it
    "NAP": [0.5, 46],        # the penguin nods off (how likely in the last round, for how many ticks)
    "queue": [[x + .5, 1, .6] for x in (14, 15, 16, 17, 18, 13)],
    "legs": [[[12.4, 1, 1.6], [12.4, 1, 2.9]], [[10.9, 1, 1.6], [10.9, 1, 5.75], [12.2, 1, 5.75]]],
    "exit": [[12.8, 1, 1.4], [11.6, 1, 1.4], [14.0, 1, 1.4], [10.4, 1, 1.4]],
    "colours": 2, "box": [0, 27, 0, 19],
}
FLYER_GO = {
    "centre": S.FLYER["centre"], "r": round(S.FLYER["r"], 4), "L": S.FLYER["L"], "rest": S.FLYER["rest"], "UP": S.FLYER["UP"], "DOWN": S.FLYER["DOWN"], "angles": S.SEAT_ANGLES,
    "queue": [[x + .5, 1, z] for z in (.5, 1.3) for x in (7, 5, 9, 3, 11)], "platform": [7.5, 1, .9], "box": [0, 15, 0, 15], "colours": len(S.CHAIRS),
    "WISH": 0.09,            # how quickly a chair follows its rider's look
}
SOUNDS = {
    "bark": ["mob.wolf.bark", 1.25, 0.9], "yip": ["mob.wolf.bark", 1.6, 0.7], "pant": ["mob.wolf.panting", 1.1, 0.8], "whine": ["mob.wolf.whine", 1.3, 0.7], "poof": ["dig.snow", 0.7, 1.0], "poof2": ["mob.snowgolem.shoot", 0.6, 0.7],
    "munch": ["random.eat", 1.2, 0.8], "tick": ["note.hat", 1.2, 1.0], "go": ["note.bell", 1.3, 1.0], "swish": ["step.snow", 1.4, 0.4], "win": ["random.levelup", 1.2, 0.8], "tada": ["note.pling", 1.5, 0.9],
    "snore": ["mob.fox.sleep", 0.9, 1.0], "wheee": ["mob.bat.takeoff", 1.2, 0.6], "pop": ["random.pop", 1.2, 0.8], "chime": ["note.chime", 0.7, 0.8], "bell": ["note.iron_xylophone", 1.0, 0.7], "twinkle": ["firework.twinkle", 1.3, 0.7],
}
SAYS = {
    "busy": "§7It is moving - wait for it to stop!",
    "sled_on": "§bHold on tight!§r The huskies start in a moment. §7(sneak to get off)",
    "sled_how": "§bLook left or right§r to steer. Get the dog biscuits!",
    "count": ["§e3", "§62", "§c1"], "go": "§b§lMUSH!", "go2": "§7(that is husky for: run!)",
    "lap": ["", "§eRound 2!", "§6§lLAST ROUND!"],
    "biscuit": ["§6Crunch!", "§6Yum!", "§6Woof!", "§6Biscuit!"], "heap": "§f§lPOOF!",
    "teams": ["Waffles and Pancake", "Button and Boots"], "penguin": "Flops",
    "nap": "§7Flops the penguin has nodded off...",
    # by place: big words, small words
    "place": [["§6§lTOP DOGS!", "You are first! The huskies want a parade."], ["§b§lSUPER SECOND!", "The very first one after the first!"],
              ["§d§lFLUFFIEST THIRD!", "Beaten by a penguin on his tummy. He is so proud."]],
    "treat": "§eTreats for everybody!§r Good huskies! §7Biscuits:",
    "off": ["§bWoof!§r That is husky for: again!", "§bThe huskies licked your mittens.", "§bYour nose is a snowball now."],
    "sled_wait": ["Hello, fluffy!", "Which one is the fastest?", "Mush! Mush! ...No?", "He licked my ear!"],
    "sled_g": ["Go, Waffles, go!", "FASTER!", "I can smell biscuits!", "My hat! Never mind!", "Woo-hoo-hoo!"],
    "sled_heap": ["POOF!", "Snow in my teeth!", "Who put that there?"],
    "sled_end": ["Good dogs!", "Again! Again!", "Can we keep them?", "That penguin cheated!"],
    "pet": [["Waffles", "Pancake"], ["Button", "Boots"]],
    "pet_say": ["%s wants more ear scratches!", "%s says: woof! (That means thank you.)", "%s gives you a snowy paw.", "%s licked your mitten. Now it is wet.", "%s is the best dog. The other one too!"],
    "fly_on": "§bUp we go in a moment!§r §7(sneak to get off)",
    "fly_go": "§bWheee!§r Look §eup§r to fly higher, §edown§r to fly lower.",
    "fly_top": ["§b§lGLITTER SNOW!", "§7Catch some on your tongue!"],
    "fly_off": ["§bYou have glitter in your eyebrows.", "§bSoft landing!§r Tap a chair to fly again.", "§bThe ground is still turning a bit."],
    "fly_wait": ["Is that snowflake real?", "My feet don't touch the ground!", "Hold on to your hats!"],
    "fly_g": ["I can see the Lodge!", "I'm a snowflake!", "Wheeeee!", "Hello, clouds!", "My scarf is flying too!"],
    "fly_glitter": ["It's glitter!", "Ooooooh!", "I ate one! It tickles!"],
    "low": "§7low", "high": "§7high",
}
# a little tune for the flyer: [ticks after the last one, half tones]; it goes round and round while the snowflake turns
TUNE = [[0, 0], [8, 7], [8, 12], [8, 11], [8, 7], [8, 4], [16, 2], [8, 5], [8, 9], [8, 12], [8, 9], [8, 5], [16, 4], [8, 7], [8, 12], [8, 16], [8, 14], [8, 12], [16, 11], [8, 9], [8, 7], [8, 5], [8, 4], [8, 2], [16, 0]]

# ================================================================ Husky Sled Dash (27 x 19)
DASH_SIZE = (27, 19)
COURSE_AT, GOODIES_AT = (13.5, 3.5, 9.4), (13.5, 3.5, 11.6)     # in the open air, for their light
TUNNEL = (-42, 78)                      # the tunnel covers the right bend from here to here (degrees; 0 = the far right)
_CACHE = {}


def cached(name, make):
    if name not in _CACHE:
        _CACHE[name] = make()
    return _CACHE[name]


def lanes():
    return cached("lanes", lambda: [S.lane_rows(n) for n in range(3)])


def _tunnel_cells():
    """The snow hill over the right bend: walls outside the track, a pillar inside it, a roof from y 4 up."""
    cells, D = {}, S.DASH
    edge = D["R"][0] + D["half"] + .08
    for x in range(16, 27):
        for z in range(3, 19):
            X, Z = x + .5 - D["xb"], z + .5 - D["cz"]
            r, a = math.hypot(X, Z), math.degrees(math.atan2(Z, X))
            if not TUNNEL[0] <= a <= TUNNEL[1] or r > 8.75 or X < -.6:
                continue
            near = math.hypot(max(abs(X) - .5, 0), max(abs(Z) - .5, 0))
            far = math.hypot(abs(X) + .5, abs(Z) + .5)
            wall = near >= edge or far <= D["R"][2] - .5
            n = (x * 73 + z * 151 + x * z * 7) % 13
            top = round(6.9 - (r / 9) ** 2 * 2.3 - (n % 3 == 0) * .5)
            for y in range(1 if wall else 4, top + 1):
                m = (x * 5 + y * 11 + z * 7) % 17
                cells[(x, y, z)] = SNOW if y >= top - 1 and y > 4 else (LAMP if m in (0, 9) and y in (2, 4) else BLUE if m % 3 else PACKED)
    # both ends: no single block hanging at the edge of the roof
    for p in [p for p in cells if p[1] >= 4 and sum((p[0] + a, p[1], p[2] + b) in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) < 2]:
        cells.pop(p)
    return cells


def _dash_blocks():
    out = [(SNOW, 0, 0, 0, 26, 0, 18), (PLANK, 0, 0, 0, 26, 0, 1), (PLANK, 9, 0, 2, 15, 0, 2)]
    out += _cells_to_boxes(cached("tunnel", _tunnel_cells))
    # the gate at the finish: candy canes and a chequered beam
    out += _candy(9, 2, 1, 5) + _candy(9, 10, 1, 5)
    out += [(WOOL("black") if z % 2 else WOOL("white"), 9, 6, z, 9, 6, z) for z in range(2, 11)]
    out += [(lantern(True), 9, 5, z, 9, 5, z) for z in (4, 7)]
    # the huskies' hut at the front right, with their names in wool; a lamp; pines in the corners
    out += [(PLANK, 21, 1, 1, 25, 2, 1), (PLANK, 21, 1, 0, 21, 2, 0), (PLANK, 23, 1, 0, 23, 2, 0), (PLANK, 25, 1, 0, 25, 2, 0),
            (slab("minecraft:spruce_slab"), 21, 3, 0, 25, 3, 0), (SNOW, 21, 3, 1, 25, 3, 1), (WOOL("red"), 22, 0, 0, 22, 0, 0), (WOOL("blue"), 24, 0, 0, 24, 0, 0)]
    for x in (2, 19):
        out += [(LOG, x, 1, 0, x, 2, 0), (lantern(), x, 3, 0, x, 3, 0)]
    out += [(LOG, 17, 1, 10, 17, 2, 10), (lantern(), 17, 3, 10, 17, 3, 10)]
    out += _pine(1, 4, 5) + _pine(1, 17, 7) + _pine(4, 1, 4)
    out += [(stairs("minecraft:spruce_stairs", "-z"), x, 1, 0, x, 1, 0) for x in (6, 7)]          # a bench to watch from
    return out + [SIGN(10)]


# ================================================================ Snowflake Flyer (15 x 15)
FLYER_SIZE = (15, 15)
FLAKE_OFF = (0.0, 1.3, -2.9)            # where the flake's mob stands, from the flake's middle point (the open air in front of the tower)


def _flyer_blocks():
    out = [(SNOW, 0, 0, 0, 14, 0, 14), (PLANK, 0, 0, 0, 14, 0, 1)]
    floor = {}
    for x in range(15):                                          # a snowflake on the ground, in pale blue
        for z in range(2, 15):
            X, Z = x - 7, z - 7
            r = math.hypot(X, Z)
            if r < 6.9:
                a = (math.degrees(math.atan2(Z, X)) + 30) % 60 - 30
                off = abs(r * math.sin(math.radians(a)))
                floor[(x, 0, z)] = WOOL("light_blue") if off < .55 or (abs(r - 4.2) < .5 and off < 1.6) else WHITE_C
    out += _cells_to_boxes(floor)
    # the tower: a thick foot of ice, a slim cross up to y 20, thinner and thinner to its tip
    ice = {}
    for x in range(4, 11):
        for z in range(4, 11):
            r = math.hypot(x - 7, z - 7)
            for y in range(1, 24):
                if r <= (2.3 if y == 1 else 1.5 if y == 2 else 1.1 if y <= 21 else .4):
                    n = (x * 7 + z * 3 + y * 5) % 11
                    ice[(x, y, z)] = LAMP if (y % 5 == 3 and r > .5 and (x + 2 * z + y // 5) % 2 == 0) or y == 23 else BLUE if n < 4 else PACKED
    out += _cells_to_boxes(ice) + [(BLUE, 7, 24, 7, 7, 24, 7)]
    for x, z, h in ((1, 13, 5), (13, 13, 6)):
        out += _pine(x, z, h)
    for x in (1, 13):
        out += _candy(x, 2, 1, 2) + [(lantern(), x, 3, 2, x, 3, 2)]
    return out + [SIGN(2)]


def flyer_rows():
    return cached("flyer", S.flyer_motion)


def _chair_legs():
    """How a guest walks to each chair: round the outside, then in."""
    cx, cz = S.FLYER["centre"]
    out = []
    for a in S.SEAT_ANGLES:
        want = ((a + 90 + 180) % 360) - 180                      # how far round from the front (-90 degrees)
        n = max(1, math.ceil(abs(want) / 20))
        legs = [[round(cx + 6.4 * math.cos(math.radians(-90 + want * i / n)), 2), 1, round(cz + 6.4 * math.sin(math.radians(-90 + want * i / n)), 2)] for i in range(n + 1)]
        legs.append([round(cx + 5.6 * math.cos(math.radians(a)), 2), 1, round(cz + 5.6 * math.sin(math.radians(a)), 2)])
        out.append(legs)
    return out


# ================================================================ pictures for the kits
_P = {"w": "ffffff", "s": "dcebf8", "g": "6d7686", "d": "4a5261", "k": "1c1c24", "b": "3f8fe0", "r": "e23b3b", "y": "ffd23f", "p": "ff8fa8", "i": "8fcbf2", "l": "c8e8fb", "t": "a86b38", "o": "ff8a2a", "n": "3fae4a", "v": "b07ae8"}
_icon = lambda *rows: outline(grid(list(rows), _P))
ICONS = {
    "husky_sled": _icon("................", "..gg......gg....", "..gpg....gpg....", "..gggggggggg....", "..gggggggggg....", "..gwwggggwwg....", "..wbkwggwbkw....", "..wwwwwwwwww....",
                        "..wwwwkkwwww....", "...wwwwwwww..tt.", "....wkkkkw..tyyt", ".....wppw...tyyt", "..rrrrpprrr..tt.", "..ryyrrryyr.....", "..ssssssssss....", "................"),
    "snow_flyer": _icon(".......ll.......", "...i...ll...i...", "....i..ll..i....", ".wwwwwwwwwwwwww.", "..iiiiiiiiiiii..", ".d.d...ll...d.d.", ".d.d...ii...d.d.", ".d.d...ll...d.d.",
                        "rr.oo..ll..yy.nn", "rrrooo.ii.yyynnn", ".......ll.......", ".......ii.......", "......llll......", ".....liiiil.....", "ssssssssssssssss", "................"),
}

# ================================================================ the things
HUSKY_SLED = thing(
    "husky_sled", "Husky Sled Dash", "rides", 800, DASH_SIZE, _dash_blocks(),
    "Fluffy huskies pull the sleds three times round a snowy track, through a tunnel and over two bumps. Tap a sled and sit in front: LOOK left or "
    "right to catch dog biscuits. Woof! But who is that penguin? (Tap a husky to pet it.)",
    icon=ICONS["husky_sled"], brain="husky_sled", high=10, over=1, stars=2, ticket=6, fun=15, cap=6, time=(40, 55), says_key="ride", zone="winter",
    mobs=[{"id": IDS["course"], "at": COURSE_AT, "yaw": 0}])
SNOW_FLYER = thing(
    "snow_flyer", "Snowflake Flyer", "rides", 1800, FLYER_SIZE, _flyer_blocks(),
    "A giant snowflake climbs an icicle tower and turns, and the chairs swing out on their chains! Tap a chair. Look up to fly higher, look down to "
    "fly lower. At the very top it snows glitter.",
    icon=ICONS["snow_flyer"], brain="snow_flyer", high=24, over=1, stars=3, ticket=8, fun=20, cap=8, time=(30, 45), says_key="ride", zone="winter")
THINGS = [HUSKY_SLED, SNOW_FLYER]
THING = {t["key"]: t for t in THINGS}


# ================================================================ what must hold whatever the numbers
def _corners(p, half, z0, z1):
    """The four corners (x, z) of something at p = [x, y, z, yaw, ...], this wide and long."""
    a = math.radians(p[3])
    return [(p[0] - math.sin(a) * f - math.cos(a) * s, p[2] + math.cos(a) * f - math.sin(a) * s) for f in (z0, z1) for s in (-half, half)]


def _from_line(lane, x, z):
    """How far a point is from the middle of a lane."""
    D = S.DASH
    mx = min(D["xb"], max(D["xa"], x))
    return abs(math.hypot(x - mx, z - D["cz"]) - D["R"][lane])


def check():
    D, L = S.DASH, lanes()
    assert 3 * D["half"] - D["half"] >= 0 and abs(D["R"][0] - D["R"][1] - 2 * D["half"]) < 1e-9
    solid = _solid(HUSKY_SLED)
    for n, rows in enumerate(L):
        N = len(rows)
        at = [S.row_at(rows, i * S.LAP / N) for i in range(N)]
        step = max(math.dist(a[:3], b[:3]) for a, b in zip(at, at[1:] + at[:1]))
        assert step < .16, (n, "a jump in the way", step)
        assert max(abs(((b[3] - a[3] + 540) % 360) - 180) for a, b in zip(at, at[1:] + at[:1])) < 4.5, n
        room = D["half"] - .1 if n < 2 else .42                  # (the low walls between the lanes are .2 wide, everything over them is free)
        for i, p in enumerate(at):
            for off in ((-D["OFF"], 0, D["OFF"]) if n < 2 else (0,)):
                q = S.row_at(rows, i * S.LAP / N, off)
                # neither the sled nor the huskies ever leave their own lane
                for half, z0, z1 in (((.475, -1.0, .98), (S.TEAM_X + .235, -.68, .87)) if n < 2 else ((.34, -.5, .55),)):
                    for x, z in _corners(q, half, z0, z1):
                        assert _from_line(n, x, z) < D["half"] - .005 or n == 2 and _from_line(n, x, z) < .42, (n, off, "over the edge of its lane", x, z, _from_line(n, x, z))
                if n < 2:
                    for z in S.SLED["places"]:                   # who sits on it never meets a block
                        a = math.radians(q[3])
                        _free(HUSKY_SLED, [(q[0] - math.sin(a) * z, q[1] + S.SLED["bench"], q[2] + math.cos(a) * z)], grow=.4, tall=1.45, name=f"lane {n}")
            for k in range(-10, 11):                             # no block stands in a lane
                q = S.row_at(rows, i * S.LAP / N, k / 10 * room)
                for y in (1.05, 2.05, 3.05):
                    assert (math.floor(q[0]), math.floor(y), math.floor(q[2])) not in solid, (n, "a block in the lane", q)
            # the huskies are where the sled's front is, all the way round
            dogs = S.row_at(rows, i * S.LAP / N + rows[i][5])
            assert 1.85 < math.dist(p[:3], dogs[:3]) < 2.35, (n, i, math.dist(p[:3], dogs[:3]))
    assert all(a + 3.5 < b for a, b in zip(S.SLOT_AT, S.SLOT_AT[1:])) and S.SLOT_AT[-1] + 3 < S.LAP
    for legs in DASH_GO["legs"]:                                 # nobody walks through a waiting sled or a block
        for x, _, z in legs:
            assert (math.floor(x), 1, math.floor(z)) not in solid
            assert not (11.3 < x < 15.8 and 3.6 < z < 5.2)
    # the ways between the entrance, the queues and the seats never lead through a block (or the sign)
    for t, go, legs in ((HUSKY_SLED, DASH_GO, DASH_GO["legs"]), (SNOW_FLYER, FLYER_GO, _chair_legs())):
        blocks = _solid(t)
        door = [t["enter"][0] + .5, 1, t["enter"][1] + .5]
        for a, b in [(door, q) for q in go["queue"]] + [(q, w[0]) for q in go["queue"] for w in legs] + [(door, w[0]) for w in legs] + [(p, q) for w in legs for p, q in zip(w, w[1:])]:
            for i in range(41):
                x, z = a[0] + (b[0] - a[0]) * i / 40, a[2] + (b[2] - a[2]) * i / 40
                assert (math.floor(x), 1, math.floor(z)) not in blocks and (math.floor(x), 2, math.floor(z)) not in blocks, (t["key"], a, b, "leads through", (math.floor(x), math.floor(z)))
    # ---- the flyer
    F, rows = S.FLYER, flyer_rows()
    assert rows[0] == rows[-1] == [0, 0, 0, 0] and max(r[2] for r in rows) < 36, max(r[2] for r in rows)
    seats = len(S.SEAT_ANGLES)
    assert SNOW_FLYER["cap"] < seats                              # (always room for a player)
    for own in (-1, 0, 1):
        for i in range(seats):
            tr = [S.flyer_seat(r, i, own) for r in rows]
            assert max(math.dist(a[:3], b[:3]) for a, b in zip(tr, tr[1:])) < .42, "too fast"
            assert math.dist(tr[0][:3], tr[-1][:3]) < 1e-6
            _free(SNOW_FLYER, [p[:3] for p in tr], grow=.5, tall=1.4, name=f"chair {i}")
            for r, p in zip(rows, tr):
                hang = F["rest"] + F["L"] + r[1] - p[1]                # how far the seat is under the flake
                assert p[1] > 1.3 and hang > 1.62, ("a head bumps the snowflake", hang)
                assert .8 < math.hypot(p[0] - F["centre"][0], p[2] - F["centre"][1]) - 2.6 and math.hypot(p[0] - F["centre"][0], p[2] - F["centre"][1]) < 6.95
    for r in rows[::4]:                                           # neighbours never meet, whatever each of them wants
        for i in range(seats):
            for u in (-1, 0, 1):
                for v in (-1, 0, 1):
                    a, b = S.flyer_seat(r, i, u), S.flyer_seat(r, (i + 1) % seats, v)
                    assert math.hypot(a[0] - b[0], a[2] - b[2]) > 1.0, (i, u, v)
    top = max(r[1] for r in rows)
    solid = _solid(SNOW_FLYER)                                   # the flake's ring goes up round the tower without touching it
    for x, y, z in solid:
        if F["rest"] + F["L"] - .3 <= y <= F["rest"] + F["L"] + top + 1 and math.hypot(x - 7, z - 7) < 5:
            assert max(math.hypot(x + a - 7.5, z + b - 7.5) for a in (0, 1) for b in (0, 1)) < 1.66, (x, y, z)
    tall = F["rest"] + F["L"] + top
    assert tall + 1 < 22, tall


# ================================================================ the game files
def _float(lo, hi, default=0.0):
    return {"type": "float", "range": [float(lo), float(hi)], "default": float(default), "client_sync": True}


def _int(hi):
    return {"type": "int", "range": [0, hi], "default": 0, "client_sync": True}


_EASE = "math.min(1, q.delta_time * 12)"
_FOLLOW = lambda v, p: f"{v} = {v} + (q.property('{p}') - {v}) * {_EASE};"
_ROUND = lambda v, p: f"{v} = math.mod({v} + (math.mod(q.property('{p}') - {v} + 540, 360) - 180) * {_EASE} + 360, 360);"


def models(pal=None):
    """{key: (geometry, boxes)} of everything that is painted from one picture."""
    pal = pal or SM.Palette()
    g = lambda k: f"geometry.park.{IDS[k].split(':')[1]}"
    out = {"course": M.model(g("course"), S.course(), pal, origin=COURSE_AT), "goodies": M.model(g("goodies"), S.goodies(lanes()), pal, origin=GOODIES_AT),
           "penguin": M.model(g("penguin"), S.penguin(), pal, reach=(1.4, -.5, 1.8)), "flake": M.model(g("flake"), S.flake(), pal, origin=FLAKE_OFF, reach=(9.0, -3.0, 1.5))}
    for geo, _ in out.values():                                  # (one picture for all: it grew while they were made)
        geo["minecraft:geometry"][0]["description"].update(zip(("texture_width", "texture_height"), pal.size()))
    return out, pal


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    base = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}]}
    plain = "controller.render.park.sky_plain"
    controllers = {plain: {**base, "textures": ["Texture.default"]}}
    anims, actrl, sizes = {}, {}, {}
    geos, pal = models()
    names = {"course": "Husky Sled Dash", "goodies": "Dog Biscuits", "sled": "Husky Sled", "team": "Huskies", "penguin": "Flops the Penguin", "flake": "Snowflake Flyer", "chair": "Flying Chair"}

    def skins(name, key, colours, palette):
        """One picture for each colour; the mob's park:colour picks it."""
        short = IDS[key].split(":")[1]
        for i, cols in enumerate(colours):
            palette.image(lambda k: cols[k]).save(folder / f"{short}_{i}.png")
        n = len(colours)
        controllers[name] = {**base, "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}}, "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"]}
        return {"controller": name, "textures": {f"c{i}": f"textures/park/entity/{short}_{i}" for i in range(n)}, "props": {"park:colour": _int(n - 1)}}

    def put(key, geo, box=(.1, .1), seats=None, props=None, textures=None, controller=plain, anim=None, states=None, interact=None, first=None, pre=None, tap=None):
        """anim: animations that always play; states: animations of which park:act picks one."""
        short = IDS[key].split(":")[1]
        gj, sizes[short] = geo
        pack.json(pack.rp / f"models/entity/{short}.geo.json", gj)
        if states:
            props = {**(props or {}), "park:act": _int(len(states) - 1)}
        mob = SL._mob(IDS[key], box, seats=seats, props=props, interact=interact)
        if tap:
            e = mob["minecraft:entity"]
            e["components"]["minecraft:interact"] = {"interactions": [{"on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": TAPPED, "target": "self"},
                                                                       "swing": True, "interact_text": tap}]}
            e["events"] = {TAPPED: {}}
        pack.json(pack.bp / f"entities/{short}.json", mob)
        used, always = {}, []
        for name, a in {**(anim or {}), **(states or {})}.items():
            anims[f"animation.park.{short}.{name}"] = a
            used[name] = f"animation.park.{short}.{name}"
        always += list(anim or {})
        if states:
            used["acts"] = f"controller.animation.park.{short}"
            always.append("acts")
            keys = list(states)
            actrl[used["acts"]] = {"initial_state": keys[0], "states": {a: {"animations": [a], "blend_transition": .25, "transitions": [{b: f"q.property('park:act') == {j}"} for j, b in enumerate(keys) if b != a]} for a in keys}}
        scripts = {**({"initialize": first} if first else {}), **({"pre_animation": pre} if pre else {}), "animate": always} if used else None
        pack.json(pack.rp / f"entity/{short}.entity.json", CO._client(IDS[key], textures or {"default": "textures/park/entity/winter_sky"}, f"geometry.park.{short}", controller, anims=used or None, scripts=scripts))
        pack.lang(f"entity.{IDS[key]}.name", names[key])

    put("course", geos["course"])
    anim, pre = S.goodies_anim()
    put("goodies", geos["goodies"], props={f"park:g{i}": _int(7 ** 5 - 1) for i in range(4)}, anim={"lie": anim}, pre=pre)
    p = SM.Palette()
    geo = M.model("geometry.park.husky_sleigh", S.sled(), p, colour_keys=M.boat_keys, reach=(2.0, -.5, 2.4))
    look = skins("controller.render.park.husky_sleigh", "sled", [S.team_colours(k) for k in (0, 1)], p)
    put("sled", geo, (1.1, .8), seats=[[0.0, S.SLED["bench"] - .12, z] for z in S.SLED["places"]], interact="action.park.sled", textures=look["textures"], controller=look["controller"],
        props={**look["props"], "park:pitch": _float(-60, 60), "park:lean": _float(-30, 30), "park:rope": _float(-60, 60)},
        anim={"move": {"loop": True, "bones": {"tilt": {"rotation": ["-v.pt", 0, 0]}, "lean": {"rotation": [0, 0, "v.ln"]}, "rope": {"rotation": [0, "v.rp", 0]}}}},
        first=["v.pt = 0; v.ln = 0; v.rp = 0;"], pre=[_FOLLOW("v.pt", "park:pitch"), _FOLLOW("v.ln", "park:lean"), _FOLLOW("v.rp", "park:rope")])
    p = SM.Palette()
    geo = M.model("geometry.park.husky_team", S.huskies(), p, colour_keys=M.boat_keys, reach=(1.6, -.5, 1.8))
    look = skins("controller.render.park.husky_team", "team", [S.team_colours(k) for k in (0, 1)], p)
    put("team", geo, (1.2, 1.0), textures=look["textures"], controller=look["controller"], props={**look["props"], "park:pitch": _float(-60, 60), "park:run": _float(0, 2)}, tap="action.park.pet",
        anim={"slope": {"loop": True, "bones": {"root": {"rotation": ["-v.pt", 0, 0]}}}}, states=S.husky_anims(),
        first=["v.pt = 0; v.run = 0; v.ph = 0;"], pre=[_FOLLOW("v.pt", "park:pitch"), _FOLLOW("v.run", "park:run"), "v.ph = math.mod(v.ph + q.delta_time * 760 * v.run, 360);"])
    put("penguin", geos["penguin"], (.6, .8), states=S.penguin_anims(), props={"park:pitch": _float(-60, 60)}, first=["v.pt = 0;"], pre=[_FOLLOW("v.pt", "park:pitch")],
        anim={"slope": {"loop": True, "bones": {"root": {"rotation": ["-v.pt", 0, 0]}}}})
    put("flake", geos["flake"], props={"park:spin": _float(0, 360)}, anim={"turn": S.flake_anim()}, first=["v.sp = 0;"], pre=[_ROUND("v.sp", "park:spin")])
    p = SM.Palette()
    geo = M.model("geometry.park.flyer_chair", S.flyer_chair(), p, colour_keys=M.boat_keys, reach=(3.5, -1.0, 5.0))
    look = skins("controller.render.park.flyer_chair", "chair", [S.chair_colours(k) for k in range(len(S.CHAIRS))], p)
    put("chair", geo, (.8, .9), seats=[[0.0, -.12, 0.0]], interact="action.park.fly", textures=look["textures"], controller=look["controller"], props={**look["props"], "park:swing": _float(-10, 70), "park:len": _float(1, 6, S.FLYER["L"])},
        anim={"hang": S.chair_anim()}, first=[f"v.sw = 0; v.ln = {S.FLYER['L']};"], pre=[_FOLLOW("v.sw", "park:swing"), _FOLLOW("v.ln", "park:len")])
    pal.image().save(folder / "winter_sky.png")
    pack.json(pack.rp / "render_controllers/winter_sky.render_controllers.json", {"format_version": "1.8.0", "render_controllers": controllers})
    pack.json(pack.rp / "animations/winter_sky.animation.json", {"format_version": "1.8.0", "animations": anims})
    pack.json(pack.rp / "animation_controllers/winter_sky.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": actrl})
    pack.lang("action.park.sled", "Hop on")
    pack.lang("action.park.pet", "Pet")
    pack.lang("action.park.fly", "Take a seat")
    return sizes


def build_particles(pack):
    img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    for x in range(8):
        for y in range(8):
            d = math.hypot(x - 3.5, y - 3.5)
            if d < 3.9:
                img.putpixel((x, y), (255, 255, 255, 255 if d < 2.7 else 170))
    star = grid(["...w....", "...w....", "..www...", "wwwwwww.", "..www...", "...w....", "...w....", "........"], {"w": "ffffff"}, size=8)
    for name, im in (("sled_puff", img), ("flyer_star", star)):
        p = pack.rp / f"textures/park/particle/{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        im.save(p)

    def fx(key, count, shape, speed, life, size, colour, accel=(0, -4.5, 0), drag=1.2, texture="sled_puff"):
        pack.json(pack.rp / f"particles/{FX[key].split(':')[1]}.json", {"format_version": "1.10.0", "particle_effect": {
            "description": {"identifier": FX[key], "basic_render_parameters": {"material": "particles_blend", "texture": f"textures/park/particle/{texture}"}},
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": count}, "minecraft:emitter_lifetime_once": {"active_time": 0.1}, **shape,
                "minecraft:particle_initial_speed": speed, "minecraft:particle_motion_dynamic": {"linear_acceleration": list(accel), "linear_drag_coefficient": drag},
                "minecraft:particle_lifetime_expression": {"max_lifetime": life},
                "minecraft:particle_appearance_billboard": {"size": [size, size], "facing_camera_mode": "lookat_xyz", "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
                "minecraft:particle_appearance_tinting": {"color": colour}}}})
    fade = "1 - 0.9 * v.particle_age / v.particle_lifetime"
    ball = lambda r: {"minecraft:emitter_shape_sphere": {"radius": r, "direction": "outwards"}}
    fx("poof", 34, ball(.4), "math.random(1.5, 4.5)", "math.random(0.6, 1.2)", "0.08 + 0.13 * v.particle_random_1", [1.0, 1.0, 1.0, fade])
    fx("dust", 6, ball(.4), "math.random(0.4, 1.6)", "math.random(0.4, 0.8)", "0.06 + 0.08 * v.particle_random_1", [1.0, 1.0, 1.0, fade], accel=(0, -1.5, 0))
    fx("crumbs", 12, ball(.15), "math.random(1.0, 2.8)", "math.random(0.4, 0.8)", "0.03 + 0.04 * v.particle_random_1", [0.94, 0.70, 0.35, 1.0], accel=(0, -7, 0))
    # glitter: gold, pink and blue twinkles that sink slowly
    fx("glitter", 16, {"minecraft:emitter_shape_box": {"half_dimensions": [6.0, 0.4, 6.0], "direction": [0, -1, 0]}}, "math.random(0.2, 0.8)", "math.random(2.5, 4.5)",
       "0.11 * math.abs(math.sin(v.particle_age * 300 + 360 * v.particle_random_2))", ["0.65 + 0.35 * math.sin(360 * v.particle_random_1)", "0.75 + 0.25 * math.sin(360 * v.particle_random_1 + 120)", "0.8 + 0.2 * math.sin(360 * v.particle_random_1 + 240)", 1.0],
       accel=(0, -.5, 0), drag=.5, texture="flyer_star")


def build(pack):
    check()
    sizes = build_mobs(pack)
    build_particles(pack)
    print("winter_sky: model boxes", sizes, "| plan boxes", [len(t["_blocks"]) for t in THINGS], "| a round", round(S.LAP, 1), "blocks | flight", len(flyer_rows()), "ticks")


# ================================================================ the table for the script
def table_js():
    small = lambda v: json.dumps(v, separators=(",", ":"))
    dash = {**DASH_GO, "rows": [[[round(v, 3) for v in r] for r in rows] for rows in lanes()]}
    fly = {**FLYER_GO, "legs": _chair_legs(), "off": FLAKE_OFF, "rows": flyer_rows(), "tune": TUNE}
    return ("// MADE BY tools/make_park.py from tools/park/things/winter_sky.py - change it there, not here.\n"
            f"export const SK = {json.dumps(SK)};\nexport const IDS = {json.dumps(IDS)};\nexport const FX = {json.dumps(FX)};\nexport const TAPPED = {json.dumps(TAPPED)};\n"
            f"export const SOUNDS = {json.dumps(SOUNDS)};\nexport const SAYS = {json.dumps(SAYS, indent=1)};\nexport const GOODIES_AT = {small(GOODIES_AT)};\n"
            f"export const DASH = {small(dash)};\nexport const FLYER = {small(fly)};\n")
