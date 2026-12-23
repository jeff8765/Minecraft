"""Four silly rides for Shiverpop Valley, the winter park (ParkAddon/design/winter.md):

    snowman_yard    Build-a-Snowman Yard: tap the snow heap three times, dress him at the little snow stumps, tap the heart:
                    he wakes up, says something silly, dances and stays (six of them; remembered).
    curling         Human Curling: you sit in a giant teapot and ARE the curling stone. Penguins sweep in front.
    snow_globe      Shake-Me Snow Globe: tap its foot and everybody inside floats up among huge snowflakes.
    yeti_toss       Yeti Toss: Socks the yeti throws a basket of guests up high, catches it... and once behind his back.

How a thing is written: tools/park/plan.py. Looks: tools/park/winter_play_models.py. What the parts do:
scripts/brains/winter_play.js. Numbers for the script -> scripts/winter_play_table.js. Notes: ParkAddon/design/winter_play.md.
"""
import json
import math

from PIL import Image

from .. import blocks
from .. import slides_models as SM
from .. import winter_play_models as M
from ..common import grid, hexc, outline, shade
from ..core_gen import SIGN_ID
from ..plan import AIR, facing, lantern, leaves, stairs, thing
from . import coasters as CO
from . import slides as SL

BRAINS = ["brains/winter_play.js"]
IDS = {"seat": "park:play_seat", "snowman": "park:play_snowman", "choice": "park:snow_choice", "village": "park:globe_village",
       "flakes": "park:globe_flakes", "yeti": "park:yeti_socks", "basket": "park:toss_basket", "pot": "park:teapot",
       "rings": "park:curl_rings", "arrow": "park:curl_arrow", "sweeper": "park:sweeper", "base": "park:globe_base", "button": "park:globe_button"}
FX = {"snow": "park:play_snow", "puff": "park:play_puff", "confetti": "park:confetti", "heart": "minecraft:heart_particle"}
SNOWB = "minecraft:snow"
FENCE = "minecraft:spruce_fence"
C = lambda name: f"minecraft:{name}_concrete"
WOOL = lambda name: f"minecraft:{name}_wool"
SIGN = lambda x, z=0: (facing(SIGN_ID, "-z"), x, 1, z, x, 1, z)

SEAT_DOWN = 0.12              # a player's seat is this far under the top of a bench (guests sit on its top)
SOUNDS = {
    "puff": ["dig.snow", 0.8, 1.0], "pop": ["random.pop", 1.2, 0.8], "swap": ["random.pop", 1.7, 0.6], "wake": ["random.levelup", 1.3, 0.7],
    "tune": ["note.flute", 1.0, 0.6], "drum": ["note.bd", 1.0, 0.4], "tick": ["note.hat", 1.0, 1.0], "whoosh": ["mob.bat.takeoff", 0.8, 0.9],
    "clink": ["note.bell", 1.6, 0.8], "bump": ["mob.slime.small", 1.2, 0.7], "sweep": ["step.snow", 1.4, 0.5], "land": ["random.pop", 0.8, 0.8],
    "bullseye": ["random.levelup", 1.0, 0.8], "cheer": ["random.orb", 1.2, 0.7], "shake": ["note.bell", 0.8, 0.9], "twinkle": ["note.bell", 1.9, 0.25],
    "yeti": ["mob.polarbear_baby.idle", 0.6, 1.0], "throw": ["mob.bat.takeoff", 0.6, 1.0], "oops": ["note.flute", 0.6, 0.9], "tada": ["random.levelup", 0.9, 0.9],
}

# ================================================================ Build-a-Snowman Yard (15 x 13)
YARD = {
    "work": [7.5, 1, 6.4],                    # where a player builds
    "choices": [[5.3, 1, 5.4], [6.1, 1, 4.3], [8.9, 1, 4.3], [9.7, 1, 5.4], [7.5, 1, 3.7]],   # hat, nose, scarf, arms, heart
    "men": [[2.4, 1, 8.8], [4.4, 1, 9.9], [6.5, 1, 10.4], [8.6, 1, 10.4], [10.7, 1, 9.9], [12.7, 1, 8.8]],
    "guests": [{"man": [2.2, 1, 3.0], "stand": [3.7, 1, 3.0]}, {"man": [2.2, 1, 6.0], "stand": [3.7, 1, 6.0]},
               {"man": [12.8, 1, 3.0], "stand": [11.3, 1, 3.0]}, {"man": [12.8, 1, 6.0], "stand": [11.3, 1, 6.0]}],
    "gate": [7.5, 1, 1.6], "aisle": 1.6, "SMALL": 0.62,
    "most": [len(M.HATS), len(M.NOSES), len(M.SCARVES), len(M.ARMS)],
    "BUILD": [26, 44],                        # ticks a guest needs for each ball of snow
    "DANCE": 200, "HOP": 70, "TALK": 70,      # ticks: a party when one wakes up; hopping to his place; his words stay
    "DANCES": 3,
}


def _tree(x, z, high=4):
    return [(leaves("minecraft:spruce_leaves"), x - 1, 2, z - 1, x + 1, 2, z + 1), (leaves("minecraft:spruce_leaves"), x, 3, z, x, high, z),
            (leaves("minecraft:spruce_leaves"), x - 1, 3, z, x + 1, 3, z), (leaves("minecraft:spruce_leaves"), x, 3, z - 1, x, 3, z + 1),
            ("minecraft:spruce_log", x, 1, z, x, 3, z)]


def _yard_blocks():
    out = [(SNOWB, 0, 0, 0, 14, 0, 12), (C("light_blue"), 6, 0, 0, 8, 0, 0)]
    out += [(FENCE, 0, 1, 1, 0, 1, 12), (FENCE, 14, 1, 0, 14, 1, 12), (FENCE, 0, 1, 12, 14, 1, 12), (FENCE, 1, 1, 0, 4, 1, 0), (FENCE, 10, 1, 0, 14, 1, 0)]
    for x, z in ((4, 0), (10, 0), (14, 7), (0, 7)):
        out.append((lantern(), x, 2, z, x, 2, z))
    for x, h in ((4, 1), (5, 2), (6, 1), (8, 1), (9, 2), (10, 2)):       # drifts of snow along the back
        out.append((SNOWB, x, 1, 12, x, h, 12))
    return out + _tree(1, 11) + _tree(13, 11) + [SIGN(0)]


# ================================================================ Human Curling (30 x 9)
# The sheet of ice is x 1..28, z 2..7; a walk of snow along the front. Teapots wait at the left, slide to the right.
CURL = {
    "R": M.POT_R, "bench": M.POT_BENCH, "pots": len(M.POT_COLOURS),
    "rack": [[2.0, 3.0], [2.0, 5.0], [2.0, 7.0], [3.95, 4.0], [3.95, 6.0]],     # where the teapots wait
    "hack": [6.3, 5.0], "goal": [23.5, 5.0], "box": [5.0, 29.0, 2.0, 8.0],
    "rings": [r for r, _ in M.RINGS],
    "SLOW": 1.25,                             # the ice slows a teapot down this much (blocks a second, each second)
    "BOUNCE": 0.8, "WALL": 0.6,               # what is left of the speed after teapot against teapot, and against the edge
    "FAR": [8.0, 26.5],                       # the weakest and the strongest push would slide this far
    "EVEN": 7,                                # this many degrees about level are all just right
    "PITCH": [30, 5, -20],                    # looking down, level and up: weakest, just right, strongest
    "TURN": 14,                               # the most a teapot can be aimed sideways (degrees)
    "AIM": 110, "AIM_GUEST": 46,              # ticks to aim (a player, a guest)
    "NEXT": 34, "END": 50, "WAIT": 60, "HOLD": 200, "GO": 3.2, "BACK": 7.0,
    "queue": [[6.5, 1, 0.6], [7.9, 1, 0.6], [9.3, 1, 0.6], [10.7, 1, 0.6], [12.1, 1, 0.6], [13.5, 1, 0.6]],
    "front": 1.3,                             # the walk along the front (z) where people hop in and out
    "sweepers": [[8.6, 2.9], [8.6, 7.1]],     # where the penguins wait
}


def _curl_blocks():
    out = [(SNOWB, 0, 0, 0, 29, 0, 8), ("minecraft:packed_ice", 1, 0, 2, 28, 0, 7), (C("light_blue"), 0, 0, 1, 29, 0, 1),
           (C("red"), 7, 0, 2, 7, 0, 7), (C("light_blue"), 5, 0, 0, 7, 0, 0),
           (SNOWB, 0, 1, 2, 0, 1, 8), (SNOWB, 0, 1, 8, 29, 1, 8), (SNOWB, 29, 1, 2, 29, 2, 8), (WOOL("red"), 29, 3, 3, 29, 3, 6), (WOOL("white"), 29, 3, 4, 29, 3, 5)]
    for i, x in enumerate(range(2, 28, 4)):
        out += [(FENCE, x, 2, 8, x, 2, 8), (WOOL(["red", "yellow", "lime", "light_blue"][i % 4]), x, 3, 8, x, 3, 8)]
    out += [(FENCE, 0, 2, 8, 0, 2, 8), (lantern(), 0, 3, 8, 0, 3, 8), (lantern(), 29, 3, 8, 29, 3, 8), (lantern(), 29, 3, 2, 29, 3, 2)]
    return out + [SIGN(0)]


# ================================================================ the Shake-Me Snow Globe (13 x 13)
# A ball of glass round (6.5, 7.5, 6.5) on a round foot; inside you stand at y 3, and walk round the little village.
G_C, G_R, G_FLOOR = (6.5, 7.5, 6.5), 6.5, 3
GLOBE = {
    "mid": [6.5, G_FLOOR, 6.5], "ring": 3.1,  # people stand and float in this ring round the village
    "way": [[6.5, 1.5, 0.5], [6.5, 2.5, 1.5], [6.5, 3, 2.5], [6.5, 3, 3.4]],     # in through the door
    "UP": [2.2, 4.0, 5.8],                    # how high the snow and the people fly for 1, 2 and 3 taps
    "RISE": 0.06, "SINK": 0.05,               # blocks a tick, at most
    "LAST": [130, 90],                        # ticks a shake lasts, and this many more for each more tap
    "SPIN": 1.5,                              # degrees a tick when it is wild
    "AUTO": 170,                              # guests inside: it is shaken by itself after so many quiet ticks
    "INSIDE": 4.3, "seats": 4,
}


def _globe_blocks():
    cx, cy, cz = G_C
    inside = lambda x, y, z: math.dist((x + .5, y + .5, z + .5), G_C) < G_R
    out = []
    for z in range(13):                                                  # the foot: two rounds, the upper one smaller
        for y, r in ((1, 6.5), (2, 6.05)):
            xs = [x for x in range(13) if math.hypot(x + .5 - cx, z + .5 - cz) < r]
            if xs:
                out.append((IDS["base"], xs[0], y, z, xs[-1], y, z))
    for z in range(13):
        xs = [x for x in range(13) if math.hypot(x + .5 - cx, z + .5 - cz) < 5.0]
        if xs:
            out.append((SNOWB, xs[0], G_FLOOR - 1, z, xs[-1], G_FLOOR - 1, z))
    cells = {}
    for x in range(13):
        for y in range(G_FLOOR, 14):
            for z in range(13):
                if inside(x, y, z) and not all(inside(x + a, y + b, z + c) for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                    cells[(x, y, z)] = "minecraft:glass"
    out += [(c, x0, y0, z0, x1 - 1, y1 - 1, z1 - 1) for x0, y0, z0, x1, y1, z1, c in _solid_boxes(cells)]
    # the way in: two steps and a door
    out += [(AIR, 5, 1, 0, 7, 5, 0), (AIR, 5, 2, 1, 7, 5, 1), (AIR, 5, 3, 2, 7, 5, 2),
            (stairs("minecraft:spruce_stairs", "+z"), 5, 1, 0, 7, 1, 0), (stairs("minecraft:spruce_stairs", "+z"), 5, 2, 1, 7, 2, 1),
            (SNOWB, 5, 2, 2, 7, 2, 2)]
    for x, z, d in ((4, 0, "-z"), (8, 0, "-z"), (0, 6, "-x"), (12, 6, "+x"), (6, 12, "+z")):
        out.append((facing(IDS["button"], d), x, 1, z, x, 1, z))
    return out + [(C("yellow"), 6, 14, 6, 6, 14, 6), SIGN(0)]


def _solid_boxes(cells):
    """{(x, y, z): block} -> boxes that hold only cells of it (nothing hidden is filled in)."""
    left, out = dict(cells), []
    for p in sorted(cells):
        if p not in left:
            continue
        c, hi = left[p], [q + 1 for q in p]
        for a in range(3):
            while True:
                rng = [range(p[i], hi[i]) for i in range(3)]
                rng[a] = range(hi[a], hi[a] + 1)
                if all(left.get((x, y, z)) == c for x in rng[0] for y in rng[1] for z in rng[2]):
                    hi[a] += 1
                else:
                    break
        for x in range(p[0], hi[0]):
            for y in range(p[1], hi[1]):
                for z in range(p[2], hi[2]):
                    del left[(x, y, z)]
        out.append((*p, *hi, c))
    return out


# ================================================================ Yeti Toss (15 x 15)
Y = M.YETI
TOSS = {
    "at": list(Y["at"]), "shoulder": Y["shoulder"], "arm": Y["arm"], "hang": Y["hang"],
    "seats": M.basket_seats(),
    "SIT": Y["crouch"], "DIP": 1.0,           # how far his body goes down: at rest; when he catches
    "LOW": 50, "HIGH": 80,                    # his arms (degrees from hanging down) at the bottom and when he lets go
    "G": 0.0225,                              # how the basket falls (blocks a tick, each tick)
    "UP": [11.0, 16.0, 23.0],                 # how high the basket's bottom gets: gentle, usual, wild
    "OVER": [17.0, 19.0, 23.0],               # ...and when it flies over his head
    "BACK": 17.5,                             # ...and home again to the front
    "LIFT": 34, "SWING": 8, "CATCH": 11, "PAUSE": 16, "LAUGH": 46, "DOWN": 44,   # ticks
    "WAIT": 60, "HOLD": 160, "platform": [7.5, 1, 1.6],
    "queue": [[7.5, 1, 1.5], [6.0, 1, 1.5], [9.0, 1, 1.5], [4.5, 1, 1.2], [10.5, 1, 1.2]],
    "hop": [7.5, 1, 3.3],                     # where people hop in from
}


def held(c, a):
    """Where the basket's bottom is in his hands: (y, z) in the thing's squares, his body c down, his arms at a degrees."""
    return (Y["at"][1] + Y["shoulder"] - c - Y["arm"] * math.cos(math.radians(a)) - Y["hang"], Y["at"][2] - Y["arm"] * math.sin(math.radians(a)))


def flight(top, a0, a1):
    """The basket flies from his hands at a0 up to `top` and into them at a1: [(y, z)] for every tick."""
    (y0, z0), (_, z1) = held(0, a0), held(0, a1)
    v = math.sqrt(2 * TOSS["G"] * (top - y0))
    n = round(2 * v / TOSS["G"])
    v = TOSS["G"] * n / 2
    return [(y0 + v * k - TOSS["G"] * k * k / 2, z0 + (z1 - z0) * k / n) for k in range(n + 1)]


def _toss_blocks():
    out = [(SNOWB, 0, 0, 0, 14, 0, 14), (C("light_blue"), 6, 0, 0, 8, 0, 1)]
    for x, z, h in ((0, 13, 2), (0, 14, 3), (1, 14, 2), (14, 13, 2), (14, 14, 3), (13, 14, 1), (2, 14, 1), (0, 12, 1), (14, 12, 1)):
        out.append((SNOWB, x, 1, z, x, h, z))
    for x, z in ((0, 4), (14, 4), (14, 0)):
        out += [(FENCE, x, 1, z, x, 2, z), (lantern(), x, 3, z, x, 3, z)]
    return out + _tree(1, 9) + _tree(13, 9) + [SIGN(0)]


# ================================================================ words
SAYS = {
    "stage": ["§bOne!§r A fat snow tummy. Tap again!", "§bTwo!§r Tap once more for his head!", "§bThree!§r Now dress him: tap the hat, nose, scarf and arms. Then tap the §cheart§r!"],
    "first": "§bTap the snow heap first!§r Three balls of snow, and he is ready to dress.",
    "belly": "§7He giggles in his sleep.§r Tap the big red §cheart§r to wake him up!",
    "hats": ["top hat", "bobble hat", "golden crown", "teapot hat", "flower pot hat"],
    "noses": ["carrot nose", "banana nose", "fish nose", "clown nose", "pickle nose", "ice cream nose"],
    "scarves": ["red scarf", "green scarf", "blue scarf", "pink scarf", "tiger scarf"],
    "arms": ["stick arms", "mitten arms", "fork and spoon arms", "wobbly tentacles", "butterfly wings"],
    "awake": "§a§lHE'S ALIVE!§r§a He says: §r",
    "choices": ["Hat", "Nose", "Scarf", "Arms", "Wake him up!"],
    "wake": ["Whoa! I have a tummy!", "Is it summer yet? ...No? PHEW!", "Hello! Who sneezed?", "I dreamed I was a puddle!", "Ta-daa! It's ME!", "Do I smell cocoa? Keep it AWAY from me!"],
    "nose": ["Something smells like carrots...", "My nose is a-PEEL-ing!", "My nose wants to go swimming!", "Honk honk! Excuse my nose!", "I'm kind of a big dill!", "Nobody lick my nose!"],
    "man": ["Freeze! Hee hee, get it?", "I'm snow happy!", "Ice to meet you!", "My bottom is freezing. So is my top!", "I had a brrr-ito for lunch!", "Dance like a snowflake!",
            "I can't feel my feet. Oh, I have none!", "Hug me! ...Not too long.", "Who turned the sun on?", "I'm the coolest!", "What do snowmen eat? Ice-bergers!"],
    "bye": "§7The oldest snowman waved goodbye and went to visit the North Pole.",
    "builder": ["He needs a bigger tummy!", "Is that his head or his bottom?", "Don't sneeze, snowman!", "He looks like my uncle!", "I made a friend!"],
    "sit": "§bYou are a teapot!§r Wait for your turn... §7(sneak to get off)",
    "aim": "Look §eleft or right§r to aim, §eup§r for more push, §edown§r for less",
    "count": ["§e3...", "§62...", "§c1..."], "go": "§b§lWHOOOOSH!",
    "score": ["§6§lBULLSEYE!", "§a§lSo close!", "§bGood slide!", "§eOn the edge!", "§fA lovely ride!"],
    "score_small": ["You are the best teapot in the world!", "One more little push!", "The penguins clap.", "A toe in the ring!", "The tea is still warm."],
    "bump": ["Pardon me!", "Clink!", "More tea?", "Bumpity!", "Hee hee!", "I'm spilling!"],
    "slide": ["I'm a little teapot!", "Sweep, penguins, sweep!", "Wheeee!", "Faster!", "Mind the tea!"],
    "busy": "§7This teapot is on its way. Wait for it to come back!",
    "shake": ["§bShake...§r Again!", "§bShake, shake!§r One more!", "§b§lSNOWSTORM!"],
    "float": "§bYou float!§r Look at all those snowflakes. §7(sneak to come down)",
    "floating": ["I'm a snowflake!", "Wheee!", "Which way is up?", "My hat! Come back!", "Hello up there!", "Tickly snow!", "I'm flying!"],
    "onb": "§bAll aboard!§r Socks is warming up his arms... §7(sneak to get off)",
    "look": "§eLook UP for a higher throw§r, §bdown for a gentle one",
    "threw": ["§bA gentle one!", "§aUp you go!", "§6§lSOOO HIGH!"],
    "oops": "§c§lOOPS!§r§7 He missed...?", "tada": "§a§lTA-DAA!§r Behind his back!",
    "bye_toss": "§aThank you, Socks!§r Tap the basket to fly again.",
    "yeti": ["Up you go!", "Hup!", "Wheee!"], "yeti_oops": "Oh dear. Where did they go?", "yeti_tada": "TA-DAA! Got you!", "yeti_idle": ["Who wants to fly?", "Socks catch! Socks good at catch!", "My socks are itchy."],
    "fly": ["AGAIN!", "My tummy is still up there!", "I can see my house!", "WAAAAH!", "Don't drop us!", "Hello, birds!"],
    "busy_toss": "§7The basket is flying. Wait for it to come down!",
}

# ================================================================ pictures for the kits
_ICON = {"W": "fbfdff", "w": "d6e6f2", "R": "e8463c", "Y": "ffd23f", "O": "ff8a2a", "b": "bfe3f7", "B": "3f8fe0", "k": "23232e", "G": "3fae4a", "D": "6b4426",
         "F": "7f9cc4", "L": "cfdcee", "P": "ff7fc0", "T": "d9a45a", "t": "b67f3c"}
_icon = lambda *rows: outline(grid(list(rows), _ICON))
ICONS = {
    "snowman_yard": _icon("................", ".....kkkkk......", ".....kRRRk......", "....kkkkkkk.....", ".....WWWWW......", ".....kWWkW......", ".....WWOOOOO....", ".....WWWWW......",
                          "....RRRRRRR..D..", ".D..WWWWRWW.DD..", "..DDWWRRWWWD....", "....WWRRWWW.....", "...WWWWWWWWW....", "...WWWWWWWWW....", "...wWWWWWWWw....", "................"),
    "curling": _icon("................", ".....YY.........", "....RRRR........", "..RRRRRRRR...R..", ".RRYRRYRRYR.RR..", "RR.RRRRRRRRRR...", "R..RRRRRRRRR....", "RR.RRYRRYRRR....",
                     "..RRRRRRRRRR....", "....RRRRRR......", "..BBBBBBBBBBBB..", ".BWWWWWWWWWWWWB.", "BWWWRRRRRRRRWWWB", "BWWWRRYYYYRRWWWB", ".BWWWWWWWWWWWWB.", "..BBBBBBBBBBBB.."),
    "snow_globe": _icon("................", ".....bbbbbb.....", "...bbW....bbb...", "..bW...W....Wb..", "..b..W....W..b..", ".bW....RR..W..b.", ".b...WRRRR.....b", ".b.W.RRRRRR..W.b",
                        ".b....YDYY..G..b", ".bWWWWYDYYWGGGWb", "..bWWWWWWWWWWWb.", "...bbWWWWWWbb...", "...tTTTTTTTTt...", "..tTTTTYYTTTTt..", "..tttttttttttt..", "................"),
    "yeti_toss": _icon("......GWG.......", ".....GGGGG...YY.", "....WWWWWWW.R..Y", "....FLLLLLF.....", "F...FkLLkLF...F.", "FF..FLBBLLF..FF.", ".FF.FLkkLLF.FF..", "..FFFFLLLFFFF...",
                       "...FFFFFFFFF....", "....FLLLLLF.....", "....FLLLLLF.....", "....FFFFFFF.....", "....GG...GG.....", "....WW...WW.....", "...GGG...GGG....", "................"),
}

# ================================================================ the things
YARD_T = thing(
    "snowman_yard", "Build-a-Snowman Yard", "rides", 120, (15, 13), _yard_blocks(),
    "Tap the snow heap three times and choose a silly hat, a banana nose, a scarf and tentacle arms. Then tap the heart... and he WAKES UP and dances! "
    "Six snowmen can live here.",
    icon=ICONS["snowman_yard"], brain="snowman_yard", high=5, stars=1, ticket=3, fun=8, cap=4, time=(12, 20), says_key="ride", zone="winter")
CURL_T = thing(
    "curling", "Human Curling", "rides", 250, (30, 9), _curl_blocks(),
    "Hop into a giant teapot and slide over the ice! Look left and right to aim, up for more push. Penguins sweep like mad. Can you stop on the golden middle?",
    icon=ICONS["curling"], brain="curling", high=4, stars=1, ticket=4, fun=11, cap=4, time=(25, 45), says_key="ride", zone="winter", enter=(6, -1))
GLOBE_T = thing(
    "snow_globe", "Shake-Me Snow Globe", "rides", 500, (13, 13), _globe_blocks(),
    "A snow globe so big that you can walk inside. Tap its foot to shake it: everybody floats up and turns among huge snowflakes! More taps, wilder snow.",
    icon=ICONS["snow_globe"], brain="snow_globe", high=15, stars=2, ticket=5, fun=13, cap=6, time=(18, 28), says_key="ride", zone="winter",
    mobs=[{"id": IDS["village"], "at": GLOBE["mid"], "yaw": 0}])
TOSS_T = thing(
    "yeti_toss", "Yeti Toss", "rides", 2500, (15, 15), _toss_blocks(),
    "Meet Socks, the friendliest yeti in the snow. He throws a basket of guests up, up, UP and always catches it. Look up for a higher throw! "
    "(Oops... did he miss? No! Behind his back!)",
    icon=ICONS["yeti_toss"], brain="yeti_toss", high=26, stars=4, ticket=10, fun=24, cap=4, time=(25, 40), says_key="ride", zone="winter")
THINGS = [YARD_T, CURL_T, GLOBE_T, TOSS_T]
THING = {t["key"]: t for t in THINGS}


# ---------------------------------------------------------------- what must hold whatever the numbers
def _cells(t):
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        bid = spec if isinstance(spec, str) else spec["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = bid
    return {c: b for c, b in cells.items() if b != AIR}


def _free(t, places, grow=0.3, tall=1.7, skip=("stairs", "ride_sign")):
    """Nobody goes through a block or out of the thing's box."""
    solid = {c for c, b in _cells(t).items() if not any(s in b for s in skip)}
    w, d = t["size"]
    for x, y, z in places:
        assert 0 <= x <= w and -.6 <= z <= d and y + tall < t["high"] + 1, (t["key"], "leaves its box", x, y, z)
        for a in (-grow, grow):
            for b in (-grow, grow):
                for h in (0.06, 1.0, tall):
                    c = (math.floor(x + a), math.floor(y + h), math.floor(z + b))
                    assert c not in solid, (t["key"], "a block in the way", c, (x, y, z))


def between(a, b, step=.25):
    n = max(1, math.ceil(math.dist(a, b) / step))
    return [[p + (q - p) * i / n for p, q in zip(a, b)] for i in range(n + 1)]


def check():
    pts = []
    for g in YARD["guests"]:
        x, _, z = g["stand"]
        way = [YARD["gate"], [x, 1, YARD["aisle"]], [x, 1, z]]
        pts += [p for a, b in zip(way, way[1:]) for p in between(a, b)] + [g["man"]]
    _free(YARD_T, pts + YARD["men"] + [YARD["work"]] + YARD["choices"])
    b = CURL["box"]
    _free(CURL_T, [[x / 2, 1, z / 2] for x in range(3, 58) for z in range(5, 16)] + [[x / 2, 1, CURL["front"]] for x in range(2, 59)] + CURL["queue"])
    for i, p in enumerate(CURL["rack"]):
        assert all(math.dist(p, q) > 2 * CURL["R"] for q in CURL["rack"][i + 1:]) and p[0] - CURL["R"] > 1 and b[2] <= p[1] - CURL["R"] + 1
    m = GLOBE["mid"]
    ring = [[m[0] + GLOBE["ring"] * math.cos(a / 10), y, m[2] + GLOBE["ring"] * math.sin(a / 10)] for a in range(63) for y in (m[1], m[1] + 3, m[1] + GLOBE["UP"][-1] + .5)]
    _free(GLOBE_T, ring)
    _free(GLOBE_T, [[x, y + .55, z] for a, q in zip(GLOBE["way"], GLOBE["way"][1:]) for x, y, z in between(a, q)], tall=1.3)      # (up the steps)
    # the yeti: the basket never touches a block, the ground, him or the edge
    r = M.BASKET["r"]
    T = TOSS
    y, z = held(T["SIT"], T["LOW"])
    assert 1.0 <= y < 1.05 and z + r < Y["at"][2] - 1.9, (y, z)
    fl = [flight(T["UP"][2], T["HIGH"], T["HIGH"]), flight(T["OVER"][0], T["HIGH"], -T["HIGH"]), flight(T["OVER"][2], T["HIGH"], -T["HIGH"]), flight(T["BACK"], -T["HIGH"], T["HIGH"])]
    for f in fl:
        assert max(math.dist(p, q) for p, q in zip(f, f[1:])) < .95, max(math.dist(p, q) for p, q in zip(f, f[1:]))
        for y, z in f:
            assert r <= z <= TOSS_T["size"][1] - r and y + M.BASKET["bench"] + 1.7 <= TOSS_T["high"], ("the basket leaves the box", y, z)
            off = abs(z - Y["at"][2])
            # his head (he ducks DUCK blocks while it flies over him)
            assert off > 1.85 + r or y > Y["at"][1] + (11.6 if off < r + .6 else 10.4) - 1.4, ("the basket hits his head", y, z)


# ================================================================ the mobs' files
_float = lambda lo, hi, d=0.0: {"type": "float", "range": [float(lo), float(hi)], "default": float(d), "client_sync": True}
_int = lambda hi, d=0: {"type": "int", "range": [0, hi], "default": d, "client_sync": True}
_EASE = "math.min(1, q.delta_time * 10)"
_PLAIN = lambda v, p, e=_EASE: f"{v} = {v} + (q.property('{p}') - {v}) * {e};"
_ROUND = lambda v, p: f"{v} = math.mod({v} + (math.mod(q.property('{p}') - {v} + 540, 360) - 180) * {_EASE} + 360, 360);"
TAPPED = "park:play_tapped"


def _tappable(mob, words):
    c = mob["minecraft:entity"]
    c["components"]["minecraft:interact"] = {"interactions": [{"on_interact": {
        "filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": TAPPED, "target": "self"}, "swing": True, "interact_text": words}]}
    c["components"]["minecraft:nameable"] = {"always_show": True, "allow_name_tag_renaming": False}
    c["events"] = {TAPPED: {}}
    return mob


def snowman_anim():
    """v.a, v.b, v.c: how big his three balls are (0..1); v.d: how much he dances; v.k: which dance."""
    t = "q.life_time"
    beat = f"math.sin({t} * 540)"
    return {"loop": True, "bones": {
        "root": {"scale": "v.sz"},
        "heap": {"scale": "v.h"},
        "low": {"scale": "v.a"}, "mid": {"scale": "v.b"}, "head": {
            "scale": "v.c", "rotation": [f"math.sin({t} * 50) * 4 * v.aw", f"math.sin({t} * 35) * 16 * v.aw", f"{beat} * 14 * v.d"]},
        "dance": {"rotation": [0, f"v.k == 1 ? {t} * 300 * v.d : 0", f"v.k == 0 ? {beat} * 13 * v.d : 0"],
                  "position": [0, f"math.abs(math.sin({t} * 540)) * (v.k == 2 ? 9 : 4) * v.d", 0]},
        "heart": {"scale": f"1 + 0.18 * math.sin({t} * 420)"},
        "arm_l": {"rotation": [0, 0, f"-(8 + math.sin({t} * 80) * 6) * v.aw - (18 + {beat} * 34) * v.d"]},
        "arm_r": {"rotation": [0, 0, f"(8 + math.sin({t} * 80 + 60) * 6) * v.aw + (18 - {beat} * 34) * v.d"]}}}


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    pal = SM.Palette()
    plain = "controller.render.park.winter_play"
    base = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
    ctrls, anims, sizes = {plain: base}, {}, {}

    def put(key, geo_n, box, name, props=None, anim=None, first=None, pre=None, controller=plain, textures=None, seats=None, words=None):
        short = IDS[key].split(":")[1]
        geo, n = geo_n
        sizes[short] = n
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        mob = SL._mob(IDS[key], box, seats=seats, props=props, interact="action.park.play_ride" if seats else None)
        if words:
            _tappable(mob, words)
        pack.json(pack.bp / f"entities/{short}.json", mob)
        kw = {}
        if anim:
            anims[f"animation.park.{short}.move"] = anim
            scripts = {"animate": ["move"]}
            if first:
                scripts["initialize"] = first
            if pre:
                scripts["pre_animation"] = pre
            kw = {"anims": {"move": f"animation.park.{short}.move"}, "scripts": scripts}
        pack.json(pack.rp / f"entity/{short}.entity.json", CO._client(IDS[key], textures or {"default": "textures/park/entity/winter_play"}, f"geometry.park.{short}", controller, **kw))
        pack.lang(f"entity.{IDS[key]}.name", name)
    G = lambda key, bones, reach=None, p=pal, **kw: TMmodel(f"geometry.park.{IDS[key].split(':')[1]}", bones, p, reach=reach, **kw)

    # a snowman: which hat, nose, scarf and arms he shows, asleep or awake
    ctrl = "controller.render.park.play_snowman"
    show = [{"*": True}, {"heap": "v.h > 0.02"}, {"heart": "q.property('park:mood') > 0"}, {"eyes_open": "q.property('park:mood') > 0"}, {"eyes_shut": "q.property('park:mood') == 0"}]
    for b, prop, n in (("hat", "hat", 5), ("nose", "nose", 6), ("scarf", "scarf", 5), ("arm_l", "arms", 5), ("arm_r", "arms", 5)):
        show += [{f"{b}{i}": f"q.property('park:{prop}') == {i}"} for i in range(1, n + 1)]
    ctrls[ctrl] = {**base, "part_visibility": show}
    slow = "math.min(1, q.delta_time * 7)"
    put("snowman", G("snowman", M.snowman_bones(), reach=(2.0, 0, 4.6)), (1.4, 2.9), "Snowman", controller=ctrl, words="action.park.play_snow",
        props={"park:stage": _int(3), "park:hat": _int(5), "park:nose": _int(6), "park:scarf": _int(5), "park:arms": _int(5), "park:mood": _int(2), "park:dance": _int(2),
               "park:size": _float(0.3, 1.5, 1.0)},
        anim=snowman_anim(), first=["v.a = 0; v.b = 0; v.c = 0; v.h = 1; v.d = 0; v.k = 0; v.aw = 0; v.sz = 1;"],
        pre=[f"v.a = v.a + ((q.property('park:stage') > 0) - v.a) * {slow};", f"v.b = v.b + ((q.property('park:stage') > 1) - v.b) * {slow};",
             f"v.c = v.c + ((q.property('park:stage') > 2) - v.c) * {slow};", f"v.h = v.h + ((q.property('park:stage') < 3) * (1 - 0.25 * q.property('park:stage')) - v.h) * {slow};",
             f"v.d = v.d + ((q.property('park:mood') == 2) - v.d) * {slow};", "v.aw = q.property('park:mood') > 0;", "v.k = q.property('park:dance');", "v.sz = q.property('park:size');"])
    ctrl = "controller.render.park.snow_choice"
    ctrls[ctrl] = {**base, "part_visibility": [{"*": True}] + [{f"item{i}": f"q.property('park:kind') == {i}"} for i in range(5)]}
    put("choice", G("choice", M.choice_bones(), reach=(1.0, 0, 2.0)), (0.95, 1.7), "Snow Stump", controller=ctrl, words="action.park.play_choose", props={"park:kind": _int(4)},
        anim={"loop": True, "bones": {"item": {"rotation": [0, "math.sin(q.life_time * 60) * 35 + 180", 0], "position": [0, "math.sin(q.life_time * 120) * 1.2", 0],
                                               "scale": "1 + 0.06 * math.sin(q.life_time * 240)"}}})
    put("village", G("village", M.village_bones()), (3.0, 2.6), "Snow Globe Village", words="action.park.play_shake")
    put("flakes", G("flakes", M.flake_bones(), reach=(5.0, 0, 9.0)), (0.1, 0.1), "Snowflakes", props={"park:up": _float(0, 8), "park:turn": _float(0, 360)},
        anim=M.flake_anim(), first=["v.up = 0; v.tw = 0;"], pre=[_PLAIN("v.up", "park:up"), _ROUND("v.tw", "park:turn")])
    ctrl = "controller.render.park.yeti_socks"
    ctrls[ctrl] = {**base, "part_visibility": [{"*": True}, {"face_happy": "q.property('park:face') == 0"}, {"face_oops": "q.property('park:face') == 1"}]}
    put("yeti", G("yeti", M.yeti_bones(), reach=(5.5, -1, 13.5)), (0.3, 0.3), "Socks the Yeti", controller=ctrl,
        props={"park:crouch": _float(0, 4, M.YETI["crouch"]), "park:arm": _float(-180, 180, TOSS["LOW"]), "park:look": _float(-90, 90), "park:busy": _float(0, 1), "park:face": _int(1)},
        anim=M.YETI_ANIM, first=[f"v.cr = {M.YETI['crouch']}; v.ar = {TOSS['LOW']}; v.lo = 0; v.bz = 0;"],
        pre=[_PLAIN("v.cr", "park:crouch"), _PLAIN("v.ar", "park:arm"), _PLAIN("v.lo", "park:look"), _PLAIN("v.bz", "park:busy")])
    named = pack.bp / "entities/yeti_socks.json"
    mob = json.loads(named.read_text(encoding="utf-8"))
    mob["minecraft:entity"]["components"]["minecraft:nameable"] = {"always_show": True, "allow_name_tag_renaming": False}
    pack.json(named, mob)
    put("basket", G("basket", M.basket_bones()), (0.3, 0.3), "Basket")
    put("seat", (SM.empty_model("geometry.park.play_seat"), 0), (0.8, 0.9), "Seat", seats=[[0.0, -SEAT_DOWN, 0.0]])
    # the teapots: one model, a picture for each colour; it turns inside its mob (under a player only the pot turns, never the view)
    pp, n = SM.Palette(), len(M.POT_COLOURS)
    geo = TMmodel("geometry.park.teapot", M.pot_bones(), pp, colour_keys=lambda k: (k + "t", k + "s", k + "b"), reach=(1.6, 0, 2.0))
    for i, (a, b) in enumerate(M.POT_COLOURS):
        cols = M.pot_colours(a, b)
        pp.image(lambda k: cols[k]).save(folder / f"teapot_{i}.png")
    ctrl = "controller.render.park.teapot"
    ctrls[ctrl] = {"arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}}, "geometry": "Geometry.default",
                   "materials": [{"*": "Material.default"}], "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"]}
    put("pot", geo, (1.5, 1.1), "Teapot", controller=ctrl, seats=[[0.0, round(M.POT_BENCH - SEAT_DOWN, 3), -0.15]], textures={f"c{i}": f"textures/park/entity/teapot_{i}" for i in range(n)},
        props={"park:colour": _int(n - 1), "park:spin": _float(0, 360)}, anim={"loop": True, "bones": {"pot": {"rotation": [0, "v.sp", 0]}}}, first=["v.sp = 0;"],
        pre=[_ROUND("v.sp", "park:spin")])
    put("rings", G("rings", M.rings_bones()), (0.1, 0.1), "Rings")
    put("arrow", G("arrow", M.arrow_bones(), reach=(6.0, 0, 1)), (0.1, 0.1), "Arrow", props={"park:power": _float(0, 1)},
        anim={"loop": True, "bones": {"arrow": {"scale": [1, 1, "0.35 + 1.1 * v.pw"]}}}, first=["v.pw = 0.5;"], pre=[_PLAIN("v.pw", "park:power")])
    put("sweeper", G("sweeper", M.sweeper_bones(), reach=(1.2, 0, 1.8)), (0.4, 1.0), "Sweeping Penguin", props={"park:busy": _float(0, 1)},
        anim=M.SWEEPER_ANIM, first=["v.bz = 0;"], pre=[_PLAIN("v.bz", "park:busy")])
    pal.image().save(folder / "winter_play.png")
    pack.json(pack.rp / "render_controllers/winter_play.render_controllers.json", {"format_version": "1.8.0", "render_controllers": ctrls})
    pack.json(pack.rp / "animations/winter_play.animation.json", {"format_version": "1.8.0", "animations": anims})
    for k, w in (("play_ride", "Ride"), ("play_snow", "Pat the snow"), ("play_choose", "Choose"), ("play_shake", "Shake!")):
        pack.lang(f"action.park.{k}", w)
    return sizes


def TMmodel(*a, **kw):
    return M.TM.model(*a, **kw)


def build_blocks(pack):
    wood, dark, gold = hexc("a8683a"), hexc("7c4a26"), hexc("ffcf3a")

    def base(face, x, y, w, h):
        if face in ("top", "bottom"):
            return wood if (x + y) % 5 else shade(wood, -10)
        if y in (0, 1, h - 1):
            return gold if y < 2 else dark
        return shade(wood, -14 if x % 8 == 0 else 6 if (x * 5 + y * 3) % 9 == 0 else 0)

    def button(face, x, y, w, h):
        if face != "front":
            return base(face, x, y, w, h)
        d = math.hypot(x - 7.5, y - 7.5)
        if 6.2 < d < 7.6:
            return gold
        if d <= 6.2:                                                     # a snow globe with wiggle lines: "shake me"
            if math.hypot(x - 7.5, y - 6.5) < 3.2:
                return hexc("fbfdff") if y > 7 or (x * 3 + y * 5) % 7 == 0 else hexc("3f8fe0")
            if 9 < y < 12 and abs(x - 7.5) < 3:
                return hexc("e8463c")
            return hexc("fff2a8") if abs(x - 7.5) > 4.2 and abs(y - 7) < 2 and int(abs(x - 7.5)) % 2 else hexc("ff7fc0")
        return base(face, x, y, w, h)
    full = lambda paint: [{"origin": (-8, 0, -8), "size": (16, 16, 16), "paint": paint}]
    comp = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    blocks.add(pack, IDS["base"], "Snow Globe Foot", full(base), components=comp, category="none", material="opaque")
    blocks.add(pack, IDS["button"], "Shake Me!", full(button), components=comp, category="none", material="opaque", turn=True, light=6)


def build_particles(pack):
    img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    for x in range(8):
        for y in range(8):
            d = math.hypot(x - 3.5, y - 3.5)
            if d < 3.8:
                img.putpixel((x, y), (255, 255, 255, 255 if d < 2.4 else 150))
    path = pack.rp / "textures/park/particle/play_flake.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)

    def particle(key, comps):
        short = FX[key].split(":")[1]
        pack.json(pack.rp / f"particles/{short}.json", {"format_version": "1.10.0", "particle_effect": {
            "description": {"identifier": FX[key], "basic_render_parameters": {"material": "particles_blend", "texture": "textures/park/particle/play_flake"}},
            "components": {"minecraft:emitter_lifetime_once": {"active_time": 0.1}, **comps}}})
    look = lambda size: {"size": [size, size], "facing_camera_mode": "lookat_xyz", "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}}
    fade = {"color": [1.0, 1.0, 1.0, "math.clamp(3 - 3 * v.particle_age / v.particle_lifetime, 0, 0.95)"]}
    particle("snow", {                                                  # inside the globe: it whirls about and sinks
        "minecraft:emitter_rate_instant": {"num_particles": 16},
        "minecraft:emitter_shape_sphere": {"radius": 3.7, "direction": ["math.random(-1, 1)", "math.random(-0.6, 0.6)", "math.random(-1, 1)"]},
        "minecraft:particle_initial_speed": "math.random(0.3, 1.1)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": ["math.sin(v.particle_age * 200 + v.particle_random_1 * 360) * 1.2", -0.35, "math.cos(v.particle_age * 200 + v.particle_random_1 * 360) * 1.2"],
                                              "linear_drag_coefficient": 0.6},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.2, 2.2)"},
        "minecraft:particle_appearance_billboard": look("0.05 + v.particle_random_2 * 0.07"), "minecraft:particle_appearance_tinting": fade})
    particle("puff", {                                                  # a soft puff of snow
        "minecraft:emitter_rate_instant": {"num_particles": 22},
        "minecraft:emitter_shape_sphere": {"radius": 0.5, "direction": "outwards"},
        "minecraft:particle_initial_speed": "math.random(1.2, 3.2)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -4.0, 0], "linear_drag_coefficient": 1.6},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 1.1)"},
        "minecraft:particle_appearance_billboard": look("0.08 + v.particle_random_1 * 0.09"), "minecraft:particle_appearance_tinting": fade})


def build(pack):
    check()
    sizes = build_mobs(pack)
    build_blocks(pack)
    build_particles(pack)
    print("winter_play: model boxes", sizes)


def table_js():
    small = lambda v: json.dumps(v, separators=(",", ":"))
    return ("// MADE BY tools/make_park.py from tools/park/things/winter_play.py - change it there, not here.\n"
            f"export const IDS = {small(IDS)};\nexport const FX = {small(FX)};\nexport const TAPPED = {json.dumps(TAPPED)};\n"
            f"export const SOUNDS = {small(SOUNDS)};\nexport const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const YARD = {small(YARD)};\nexport const CURL = {small(CURL)};\nexport const GLOBE = {small(GLOBE)};\nexport const TOSS = {small(TOSS)};\n")
