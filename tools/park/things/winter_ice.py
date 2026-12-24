"""Two rides on the ice for Shiverpop Valley, the winter park (ParkAddon/design/winter.md):

    ice_fishing   Penguin Fishing Holes: six holes in a frozen pond, a rod and a stool at each. When the float dips: PULL! Up comes a
                  boot, one of Mittens' mittens, a very small shark in a hat... All ten kinds found: a golden fish to keep.
    disco_rink    Penguin Disco Rink: step on the ice and you sit in a giant ice skate; it glides where you look. Penguins dance and
                  spin when you bump them, and now and then everybody has to FOLLOW THE PENGUIN.

How a thing is written: tools/park/plan.py. Looks: tools/park/winter_ice_models.py. What the parts do: scripts/brains/winter_ice.js.
Numbers for the script -> scripts/winter_ice_table.js. Notes: ParkAddon/design/winter_ice.md.
"""
import json
import math

from PIL import Image

from .. import blocks
from .. import slides_models as SM
from .. import thrill_models as TM
from .. import winter_ice_models as M
from ..common import grid, hexc, outline, shade
from ..core_gen import SIGN_ID
from ..plan import AIR, facing, lantern, leaves, thing
from . import coasters as CO
from . import slides as SL

BRAINS = ["brains/winter_ice.js"]
IDS = {"penguin": "park:rink_penguin", "skate": "park:giant_skate", "lights": "park:disco_lights", "rod": "park:ice_rod", "catch": "park:ice_catch", "seat": "park:ice_seat",
       "ice": "park:rink_ice", "hole": "park:ice_hole", "stool": "park:fish_stool", "trophy": "park:golden_fish"}
FX = {"puff": "park:ice_puff", "drops": "park:ice_drops", "twinkle": "park:ice_twinkle", "confetti": "park:confetti"}
TAPPED = "park:ice_tapped"
SNOWB, FENCE, PLANKS = "minecraft:snow", "minecraft:spruce_fence", "minecraft:spruce_planks"
C = lambda name: f"minecraft:{name}_concrete"
WOOL = lambda name: f"minecraft:{name}_wool"
FROG = lambda name: f"minecraft:{name}_froglight"
SIGN = (facing(SIGN_ID, "-z"), 0, 1, 0, 0, 1, 0)
SEAT_DOWN = 0.12                    # a player's seat is this far under the top of a bench (guests sit on its top)

SOUNDS = {                          # [sound, pitch, volume]
    "cast": ["random.pop", 0.7, 0.6], "plop": ["random.splash", 1.5, 0.35], "bite": ["note.bell", 1.5, 1.0], "land": ["random.pop", 1.3, 0.9], "new": ["random.levelup", 1.4, 0.7],
    "got": ["random.orb", 1.0, 0.7], "miss": ["note.flute", 0.7, 0.5], "early": ["random.pop", 1.7, 0.5], "all": ["random.levelup", 0.8, 1.0], "clap": ["random.pop", 1.6, 0.4],
    "on": ["random.pop", 1.0, 0.8], "bump": ["mob.slime.small", 1.4, 0.7], "wall": ["step.snow", 0.8, 0.6], "whee": ["note.flute", 1.6, 0.6], "star": ["note.bell", 1.0, 0.8],
    "horn": ["note.flute", 1.0, 0.9], "cheer": ["random.levelup", 1.1, 0.8], "swap": ["random.pop", 1.5, 0.6],
    "tune": ["note.pling", 0.75, 0.45], "bass": ["note.bass", 0.75, 0.5], "kick": ["note.bd", 0.9, 0.4], "hat": ["note.hat", 1.2, 0.15],
}


def _tree(x, z, high=4):
    L = leaves("minecraft:spruce_leaves")
    return [(L, x - 1, 2, z - 1, x + 1, 2, z + 1), (L, x, 3, z, x, high, z), (L, x - 1, 3, z, x + 1, 3, z), (L, x, 3, z - 1, x, 3, z + 1), ("minecraft:spruce_log", x, 1, z, x, 3, z)]


# ================================================================ Penguin Fishing Holes (15 x 13)
# Holes at the left (0, 1, 2 from the front) and at the right (3, 4, 5); everybody sits on the inner side and looks outward; a
# penguin on the outer side of each three. Down the middle runs the way in.
_ROWS = [3.5, 6.5, 9.5]
POND = {
    "holes": [[3.5, z] for z in _ROWS] + [[11.5, z] for z in _ROWS],
    "stools": [[5.5, z] for z in _ROWS] + [[9.5, z] for z in _ROWS],
    "bench": 0.5,                           # how high a stool is
    "aisle": 7.5, "gate": [7.5, 1, 1.0],
    "lanes": [2.15, 12.85],                 # where the two penguins walk up and down
    "captain": [7.5, 1, 10.3],
    "kinds": len(M.CATCHES),                # the last one is the King Fish: he comes when all the others were found
    "NEW": 0.75, "SURE": 3,                 # how likely a kind you don't have yet; the first so many are always new
    "WAIT": [50, 100], "FIRST": [30, 60],   # ticks until the float dips (the very first time sooner)
    "DIP": 50, "HELP": 20, "LATE": 8,       # ticks to pull; so many more after each miss (up to four times); a tap this late still counts
    "SHOW": 60,                             # ticks it hangs over the hole for everybody to see
    "FAR": 6.5,                             # who walks further from the hole than this stops fishing
    "GUEST_WAIT": [60, 130], "GUEST_DIP": 22, "GUEST_GOES": [1, 2],
    "PRIZE": 25,                            # W$ for the valley when somebody has found all of them (once a player)
    "KEY": "park:icefish",
}


def _pond_blocks():
    out = [(SNOWB, 0, 0, 0, 14, 0, 12), (C("light_blue"), 6, 0, 0, 8, 0, 0), (IDS["ice"], 1, 0, 2, 13, 0, 10)]
    for x, z in ((1, 2), (13, 2), (1, 10), (13, 10), (2, 2), (12, 2)):                              # round corners
        out.append((SNOWB, x, 0, z, x, 0, z))
    for x, z in POND["holes"]:
        out.append((IDS["hole"], int(x), 0, int(z), int(x), 0, int(z)))
    for x, z in POND["stools"]:
        out.append((IDS["stool"], int(x), 1, int(z), int(x), 1, int(z)))
    out += [(FENCE, 0, 1, 1, 0, 1, 12), (FENCE, 14, 1, 0, 14, 1, 12), (FENCE, 0, 1, 12, 14, 1, 12), (FENCE, 1, 1, 0, 4, 1, 0), (FENCE, 10, 1, 0, 14, 1, 0)]
    out += [(lantern(), x, 2, z, x, 2, z) for x, z in ((4, 0), (10, 0), (0, 6), (14, 6))]
    # the fishing hut
    out += [(PLANKS, 5, 1, 12, 9, 2, 12), (PLANKS, 5, 1, 11, 5, 2, 11), (PLANKS, 9, 1, 11, 9, 2, 11), (C("red"), 4, 3, 11, 10, 3, 12), (SNOWB, 5, 4, 12, 9, 4, 12),
            ("minecraft:barrel", 6, 1, 11, 6, 1, 11), (lantern(True), 8, 2, 11, 8, 2, 11)]
    return out + _tree(1, 11) + _tree(13, 11) + [SIGN]


# ================================================================ Penguin Disco Rink (21 x 17)
# The ice is x 1..20, z 2..16 (its middle: MID); the penguin DJ stands on a little stage in the middle, everybody skates round it.
MID = [10.5, 9.0]
RINK = {
    "mid": MID, "ice": [1.0, 20.0, 2.0, 16.0],
    "R": M.SKATE_R, "edge": 0.8,            # how near the edge a skate's middle may come
    "island": 2.2,                          # nobody comes nearer to the middle than this (and half their own width)
    "racks": [[2.3, 3.0], [4.3, 3.0], [16.7, 3.0], [18.7, 3.0]],
    "bench": M.SKATE_BENCH,
    # a player's skate (blocks a second)
    "SPEED": 3.8, "FAST": 5.4, "SLOW": 1.2, "GRIP": 0.065,      # GRIP: how much of the way to where you look it takes each tick (the rest is momentum)
    "BRAKE": 50,                            # looking down more than this: it stops softly
    "BOUNCE": 0.5,                          # what is left after the edge
    # everybody who goes round by himself: ellipses round the stage, lane 0 (inner) .. 1 (outer)
    "inner": [3.9, 3.4], "outer": [8.3, 5.7],
    "penguins": [{"kind": 0, "lane": .15, "speed": 2.0, "a": 40}, {"kind": 1, "lane": .55, "speed": 2.5, "a": 110}, {"kind": 2, "lane": .85, "speed": 2.8, "a": 190},
                 {"kind": 3, "lane": .35, "speed": 2.2, "a": 250}, {"kind": 4, "lane": .95, "speed": 2.6, "a": 320}],
    "leader": {"kind": M.LEADER, "lane": .5, "speed": 2.4, "a": 0},
    "dj": [10.5, 2, 9.6],
    "GUEST": [2.0, 2.9],                    # how fast guests skate
    "in": [[11.4, 1, 0.5], [11.4, 1, 2.6]], "out": [[9.6, 1, 2.6], [9.6, 1, 0.5]], "leave_at": -101,      # (degrees round the stage: just before the gate)
    "OOPS": 0.0016,                         # how often a guest sits down on his bottom (each tick)
    "BUMP": 0.42, "TWIRL": 26,              # how far off somebody's middle is from their edge; ticks a twirl lasts
    # follow the penguin
    "FIRST": 260, "EVERY": [560, 900], "QUIET": 1500,           # ticks before the first, between two, and between two when only guests are there
    "CONGA": 340, "GAP": 1.25, "WIGGLE": .36, "LOBES": 3, "PACE": 2.5,
    "NEAR": 3.4, "STARS": 5, "STAR": 44, "PULL": 0.55,          # so near to your place counts; stars to get; ticks near for each; how much it helps
    "CHEER": 70,
    "BEAT": 5,                              # ticks a step of the tune
}
_ = None
TUNES = [                                   # half tones over the first note; 32 steps each
    [0, _, 4, 7, _, 7, 9, 7, 4, _, 0, 2, 4, _, _, _, 0, _, 4, 7, _, 7, 12, 9, 7, _, 4, 2, 0, _, _, _],
    [7, 7, _, 9, 7, _, 4, _, 5, 5, _, 7, 5, _, 2, _, 4, 4, _, 5, 4, _, 0, _, 2, 4, 5, 7, _, 11, 12, _],
    [0, 0, 3, _, 5, 5, 3, _, 0, 0, 3, 5, 7, _, _, _, 10, _, 7, _, 5, _, 3, _, 5, 3, 0, _, 0, _, _, _],
]
BASS = [[0, 0, 5, 7], [0, 5, 0, 7], [0, 0, 5, 0]]           # one for every eight steps
TUNE_NAMES = ["Waddle Waddle", "Hop on One Flipper", "The Sneaky Slide"]


def track(a, lane):
    """A place on the ice: a degrees round the stage (0 = +x, 90 = the back), lane 0..1."""
    ax, az = (i + (o - i) * lane for i, o in zip(RINK["inner"], RINK["outer"]))
    return MID[0] + ax * math.cos(math.radians(a)), MID[1] + az * math.sin(math.radians(a))


def _rink_blocks():
    out = [(SNOWB, 0, 0, 0, 20, 0, 16), (C("light_blue"), 9, 0, 0, 11, 0, 1), (IDS["ice"], 1, 0, 2, 19, 0, 15)]
    cols = ["pink", "light_blue", "white", "purple", "light_blue", "white"]
    ring = [(x, 1) for x in range(0, 21) if not 9 <= x <= 11] + [(20, z) for z in range(2, 17)] + [(x, 16) for x in range(19, -1, -1)] + [(0, z) for z in range(15, 1, -1)]
    for i, (x, z) in enumerate(ring):
        out.append((C(cols[(i // 3) % len(cols)]), x, 1, z, x, 1, z))
    for x, z in ((0, 1), (20, 1), (0, 16), (20, 16), (8, 1), (12, 1), (6, 16), (14, 16)):
        out += [(FENCE, x, 2, z, x, 2, z), (lantern(), x, 3, z, x, 3, z)]
    # two posts and a beam: the ball hangs from it
    for x in (0, 20):
        out += [(C("purple"), x, 1, 9, x, 7, 9), (C("white"), x, 3, 9, x, 3, 9), (C("white"), x, 6, 9, x, 6, 9), (FROG("ochre"), x, 9, 9, x, 9, 9)]
    out += [(C("purple"), 0, 8, 9, 20, 8, 9), (C("white"), 4, 8, 9, 4, 8, 9), (C("white"), 16, 8, 9, 16, 8, 9), (FROG("pearlescent"), 5, 7, 9, 5, 7, 9), (FROG("verdant"), 15, 7, 9, 15, 7, 9)]
    # the DJ's stage
    out += [(C("purple"), 9, 1, 8, 11, 1, 10)] + [(FROG("pearlescent"), x, 1, z, x, 1, z) for x in (9, 11) for z in (8, 10)]
    out += [("minecraft:noteblock", 9, 2, 8, 9, 2, 8), ("minecraft:noteblock", 11, 2, 8, 11, 2, 8), ("minecraft:jukebox", 10, 2, 8, 10, 2, 8)]
    return out + [SIGN]


# ================================================================ words
SAYS = {
    "names": ["an old boot", "one of Mittens' mittens", "a rubber duck", "a very small shark in a hat", "a sleepy fish", "one of Socks' socks", "an alarm clock", "a cold pizza", "a penguin in the bath",
              "THE KING FISH"],
    "short": ["Boot", "Mitten", "Duck", "Tiny shark", "Sleepy fish", "Stripy sock", "Alarm clock", "Cold pizza", "Bathing penguin", "King Fish"],
    "what": ["Somebody has a wet foot.", "It is as big as you are!", "Quack!", "How do you do?", "Shhh. Five more minutes...", "Phew! Put it back!", "RRRING! Good morning, fish!", "Extra cold, please.", "Do you MIND? I'm in the bath!",
             "He bows to you."],
    "tap": "§eTap to fish!", "pull": "§c§lPULL!", "pull_small": "Tap the float!",
    "cast": "§bPlop!§r Wait until the float dips... then tap!", "wait": "§7Not yet... wait for the dip!", "sat": "§bComfy!§r Watch the float. When it dips, tap it! §7(sneak to get up)",
    "miss": ["§eIt wriggled off!§r Here comes another one...", "§eSo close!§r The next one is hungrier.", "§eOops!§r The penguin tells the fish to hold on tighter."],
    "new": "§a§lNEW!§r §f{n} of {all} found", "again": "§7{n} of {all} found", "king_next": "§6§lSomething BIG and golden is down there now...",
    "all": "§6§lYOU FOUND THEM ALL!", "all_small": "The golden fish is yours to keep", "prize": "§6The penguins give you a golden fish!§r Put it wherever you like. The valley gets ",
    "busy": "§7Somebody is fishing here. Try another hole!", "bye": "§7You pack up your rod.",
    "captain": "§bCaptain Fishbeard:§r ", "captain_none": "Nothing yet? Tap a hole and wait for the dip!", "captain_some": "You have found {n} of {all}: {list}. Still down there: {rest} more!",
    "captain_king": "Only the King Fish is left. Go and get him!", "captain_all": "You have found EVERYTHING! Even my old boot.",
    "captain_says": ["Arrr! I mean... quack.", "Fish like jokes. Tell them one.", "I once caught a fish THIS big!", "Shhh. They can hear us."],
    "guest_cast": ["Here, fishy fishy!", "Do fish like cocoa?", "My bottom is cold!", "Shhh..."],
    "guest_got": ["A BOOT?!", "Whose mitten is THAT?", "Quack quack!", "It has a HAT on!", "Aww, he's asleep.", "Pooh! A sock!", "RRRING!", "Yum, cold pizza!", "Oh! Excuse me, sir!", "Your Majesty!"],
    "guest_moved": ["You have a go!", "I've saved you a warm seat!"], "cheers": ["Well done!", "Flap flap!", "Bravo!", "Yum!"], "look": ["It's dipping!", "PULL!", "NOW!"],
    "trophy": "§6The King Fish!§r You found every single thing in the pond.",
    "on": "§bYou're skating!§r It glides where you look. §7(sneak to get off)", "off": "§7Tap the ice to skate again.", "full": "§7All the skates are out. Wait for one to come back!",
    "drive": "§7Look where you want to go. Look down to stop.",
    "bump": ["Wheeee!", "Again! Again!", "I'm a spinning top!", "Hee hee!", "Boing!", "Pardon my flippers!"], "bump_guest": ["Oops! Hee hee!", "Bumpity!", "Beep beep!", "Watch my toes!"],
    "oops": ["Oof! My bottom!", "I meant to do that.", "The ice is slippy!"], "skating": ["Wheeee!", "Look, one leg!", "I can't stop!", "La la la!", "Disco penguins!"],
    "conga": "§d§lFOLLOW THE PENGUIN!", "conga_small": "The one with the crown and the star glasses", "conga_bar": "§dFollow the penguin!§r ", "conga_near": "§aRight behind!§r ",
    "conga_guests": ["Conga!", "Follow that penguin!", "Left foot, right foot!"], "done": ["§a§lWHAT A DANCE!", "§a§lLOVELY WADDLING!", "§6§lPENGUIN CHAMPION!"], "done_small": "The penguins clap for you",
    "lead": ["Follow meeee!", "Waddle, waddle, HOP!", "Conga time!"], "cheer": ["Hooray!", "Flap flap!", "Yippee!", "Bravo!"], "dj": "§dDJ Flippers plays:§r ",
}

# ================================================================ pictures for the kits
_ICON = {"W": "fbfdff", "w": "d6e6f2", "R": "e8463c", "Y": "ffd23f", "O": "ff9a2a", "b": "bfe3f7", "B": "3f8fe0", "D": "1f4f8a", "k": "2c3550", "G": "3fae4a", "T": "a8683a", "P": "9a6ae0", "p": "ff7fc0", "s": "c9d6e2"}
_icon = lambda *rows: outline(grid(list(rows), _ICON))
ICONS = {
    "ice_fishing": _icon("..........TT....", "........TT.W....", "......TT...W....", "...kk.T....W....", "..kkkk.....W....", "..kWkO.....W....", "..RRRR....RRR...", ".kkWWkT...RWR...",
                         ".kWWWk....WWW...", "bbbbbbbbbDDDDDbb", "bWbbbbbbDDBBBDDb", "bbbbbWbbDBBBBBDb", "wwbbbbbbbDDDDDbw", ".wwwwwwwwwwwwww.", "................", "................"),
    "disco_rink": _icon(".......ss.......", ".....pYbGp......", "....YsPsYsb.....", "....bGsYsPs.....", "....sPsbsGs.....", ".....YsPsY......", "..Y...........p.", "......YYYY......",
                        "..p...kkkk...Y..", ".....kYkYkk.....", ".....kkOOkk.....", "....kkWWWWkk....", "bbbk.kWWWWk.kbbb", "bpbbbbWWWWbbbbYb", "bbbYbOObbOObpbbb", ".bbbbbbbbbbbbbb."),
}

# ================================================================ the things
POND_T = thing(
    "ice_fishing", "Penguin Fishing Holes", "rides", 40, (15, 13), _pond_blocks(),
    "Tap a hole in the ice and wait. The float dips? PULL! Up comes an old boot, a rubber duck or a very small shark in a hat. Find all ten kinds and the penguins "
    "give you a golden fish!",
    icon=ICONS["ice_fishing"], brain="ice_fishing", high=5, stars=0, ticket=2, fun=5, cap=4, time=(12, 24), says_key="ride", zone="winter")
RINK_T = thing(
    "disco_rink", "Penguin Disco Rink", "rides", 160, (21, 17), _rink_blocks(),
    "Step on the ice and skate with the dancing penguins! You glide where you look. Bump a penguin and it spins like a top. And when DJ Flippers calls: FOLLOW THE "
    "PENGUIN!",
    icon=ICONS["disco_rink"], brain="disco_rink", high=9, stars=1, ticket=3, fun=9, cap=6, time=(24, 40), says_key="ride", zone="winter")
THINGS = [POND_T, RINK_T]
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


def _free(t, places, grow=0.3, tall=1.7, skip="ride_sign"):
    """Nobody goes through a block or out of the thing's box."""
    solid = {c for c, b in _cells(t).items() if skip not in b}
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
    assert len(SAYS["names"]) == len(SAYS["short"]) == len(SAYS["what"]) == len(SAYS["guest_got"]) == POND["kinds"] == len(M.CATCHES)
    # the pond: the way to every stool, the penguins' lanes
    pts = [POND["gate"], [7.5, 1, -.5], POND["captain"]]
    for x, z in POND["stools"]:
        for p in between(POND["gate"], [POND["aisle"], 1, z]):
            pts.append(p)
    _free(POND_T, pts)
    _free(POND_T, [[x, 1 + POND["bench"], z] for x, z in POND["stools"]], grow=.2, skip="fish_stool")
    _free(POND_T, [p for x in POND["lanes"] for p in between([x, 1, _ROWS[0]], [x, 1, _ROWS[-1]])], tall=1.45)
    for (hx, hz), (sx, sz) in zip(POND["holes"], POND["stools"]):
        assert hz == sz and abs(hx - sx) == 2 and math.dist((hx, hz), (sx, sz)) < POND["FAR"] - 1
    # the rink: all who go round stay on the ice, off the stage, and clear of the waiting skates
    x0, x1, z0, z1 = RINK["ice"]
    r = RINK["BUMP"]
    for a in range(0, 360, 3):
        for lane in (-.02, 0, .5, 1, 1.1):
            x, z = track(a, lane)
            assert x0 + r < x < x1 - r and z0 + r < z < z1 - r, ("off the ice", a, lane, x, z)
            assert math.dist((x, z), MID) > RINK["island"] + r, ("on the stage", a, lane)
            for q in RINK["racks"]:
                assert math.dist((x, z), q) > r + RINK["R"], ("through a waiting skate", a, lane, q)
        lane = .5 + RINK["WIGGLE"] * math.sin(math.radians(a * RINK["LOBES"]))
        assert 0 <= lane <= 1
    _free(RINK_T, [[x / 2, 1, z / 2] for x in range(3, 39) for z in range(5, 31) if math.dist((x / 2, z / 2), MID) > RINK["island"] + .35])
    _free(RINK_T, [p for way in (RINK["in"], RINK["out"]) for p in between(*way)])
    _free(RINK_T, [RINK["dj"]], tall=1.45)
    s = RINK["edge"]
    for i, q in enumerate(RINK["racks"]):
        assert x0 + s <= q[0] <= x1 - s and z0 + s <= q[1] <= z1 - s and all(math.dist(q, o) > 2 * RINK["R"] for o in RINK["racks"][i + 1:])
    # gentle lights: they stay on the ice, never lie in one plane with another, and grow and fade slowly
    assert M.PERIOD >= 8 and max(abs(v) for v in (M.TURN, M.SIDE_TURN, M.BALL_TURN)) <= 20
    for i, (n, x, z) in enumerate(M.spots()):
        d = math.hypot(x, z) + M.SPOT_R
        cx = MID[0] + M.CLUSTERS[n][0]
        assert d <= min(cx - x0, x1 - cx, MID[1] - z0), ("a spot leaves the ice", n, x, z)
        for m, a, b in M.spots()[i + 1:]:
            assert m != n or math.dist((x, z), (a, b)) > 2 * M.SPOT_R * .9, "two spots over each other"
        assert max(abs(M.spot_size(i, t / 20) - M.spot_size(i, (t + 1) / 20)) for t in range(int(M.PERIOD * 20))) < .03, "too fast a light"
    assert all(len(t) == 32 for t in TUNES) and len(TUNES) == len(BASS) == len(TUNE_NAMES)


# ================================================================ the mobs' files
_float = lambda lo, hi, d=0.0: {"type": "float", "range": [float(lo), float(hi)], "default": float(d), "client_sync": True}
_int = lambda hi, d=0: {"type": "int", "range": [0, hi], "default": d, "client_sync": True}
_EASE = "math.min(1, q.delta_time * {})"
_SOFT = lambda v, want, k=6: f"{v} = {v} + (({want}) - {v}) * {_EASE.format(k)};"
_ROUND = lambda v, p: f"{v} = math.mod({v} + (math.mod(q.property('{p}') - {v} + 540, 360) - 180) * {_EASE.format(10)} + 360, 360);"


def _tappable(mob, words):
    c = mob["minecraft:entity"]
    c["components"]["minecraft:interact"] = {"interactions": [{"on_interact": {
        "filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": TAPPED, "target": "self"}, "swing": True, "interact_text": words}]}
    c["events"] = {TAPPED: {}}
    return mob


def _named(mob):
    mob["minecraft:entity"]["components"]["minecraft:nameable"] = {"always_show": True, "allow_name_tag_renaming": False}
    return mob


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    pal = SM.Palette()
    plain = "controller.render.park.winter_ice"
    base = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
    ctrls, anims, sizes = {plain: base}, {}, {}

    def put(key, geo_n, box, name, props=None, anim=None, first=None, pre=None, show=None, textures=None, skins=0, seats=None, sit=None, words=None, named=False):
        short = IDS[key].split(":")[1]
        geo, sizes[short] = geo_n
        pack.json(pack.rp / f"models/entity/{short}.geo.json", geo)
        mob = SL._mob(IDS[key], box, seats=seats, props=props, interact=sit)
        if words:
            _tappable(mob, words)
        if named:
            _named(mob)
        pack.json(pack.bp / f"entities/{short}.json", mob)
        ctrl = plain
        if show or skins:
            ctrl = f"controller.render.park.{short}"
            ctrls[ctrl] = dict(base)
            if show:
                ctrls[ctrl]["part_visibility"] = [{"*": True}, *show]
            if skins:
                ctrls[ctrl].update(arrays={"textures": {"Array.skins": [f"Texture.c{i}" for i in range(skins)]}}, textures=[f"Array.skins[math.clamp(q.property('park:colour'), 0, {skins - 1})]"])
        kw = {}
        if anim:
            anims[f"animation.park.{short}.move"] = anim
            scripts = {"animate": ["move"]}
            if first:
                scripts["initialize"] = first
            if pre:
                scripts["pre_animation"] = pre
            kw = {"anims": {"move": f"animation.park.{short}.move"}, "scripts": scripts}
        pack.json(pack.rp / f"entity/{short}.entity.json", CO._client(IDS[key], textures or {"default": "textures/park/entity/winter_ice"}, f"geometry.park.{short}", ctrl, **kw))
        pack.lang(f"entity.{IDS[key]}.name", name)
    G = lambda key, bones, reach=None, p=pal, **kw: TM.model(f"geometry.park.{IDS[key].split(':')[1]}", bones, p, reach=reach, **kw)
    is_ = lambda p, n: f"q.property('park:{p}') == {n}"

    bones = M.penguin_bones()
    put("penguin", G("penguin", bones, reach=(1.2, 0, 2.6)), (0.6, 1.4), "Penguin", words="action.park.ice_boop", named=True,
        props={"park:kind": _int(len(M.KINDS) - 1), "park:do": _int(4)}, show=[{b["name"]: is_("kind", b["name"][-1])} for b in bones if b["name"][-1].isdigit()],
        anim=M.PENGUIN_ANIM, first=["v.g = 0; v.d = 0; v.c = 0; v.j = 0;"], pre=[_SOFT(f"v.{v}", is_("do", n)) for n, v in ((1, "g"), (2, "d"), (3, "c"), (4, "j"))])
    # the giant skates: one model, a picture for each colour; it turns inside its mob (never the view of who sits in it)
    pp, n = SM.Palette(), len(M.SKATE_COLOURS)
    geo = G("skate", M.skate_bones(), p=pp, colour_keys=lambda k: (k + "t", k + "s", k + "b"), reach=(1.4, 0, 1.8))
    for i, (a, b) in enumerate(M.SKATE_COLOURS):
        cols = M.skate_colours(a, b)
        pp.image(lambda k: cols[k]).save(folder / f"giant_skate_{i}.png")
    put("skate", geo, (1.4, 1.2), "Giant Skate", seats=[[0.0, round(M.SKATE_BENCH - SEAT_DOWN, 3), -0.12]], sit="action.park.ice_skate", skins=n,
        textures={f"c{i}": f"textures/park/entity/giant_skate_{i}" for i in range(n)}, props={"park:colour": _int(n - 1), "park:spin": _float(0, 360), "park:lean": _float(-1, 1)},
        anim={"loop": True, "bones": {"skate": {"rotation": [0, "v.sp", "v.le * 9"]}}}, first=["v.sp = 0; v.le = 0;"], pre=[_ROUND("v.sp", "park:spin"), _SOFT("v.le", "q.property('park:lean')")])
    put("lights", G("lights", M.lights_bones(), reach=(9.5, 0, 7.2)), (0.1, 0.1), "Disco Lights", anim=M.lights_anim())
    put("rod", G("rod", M.rod_bones(), reach=(1.8, -1, 2.0)), (1.1, 1.5), "Fishing Rod", words="action.park.ice_pull", named=True, props={"park:state": _int(2)},
        show=[{"splash": is_("state", 2)}], anim=M.ROD_ANIM, first=["v.w = 0; v.p = 0;"], pre=[_SOFT("v.w", "q.property('park:state') > 0"), _SOFT("v.p", is_("state", 2), 12)])
    put("catch", G("catch", M.catch_bones(), reach=(1.0, -1, 1.2)), (0.1, 0.1), "Catch", named=True, props={"park:kind": _int(len(M.CATCHES) - 1)},
        show=[{f"kind{i}": is_("kind", i)} for i in range(len(M.CATCHES))], anim=M.CATCH_ANIM)
    put("seat", (SM.empty_model("geometry.park.ice_seat"), 0), (0.8, 0.9), "Stool", seats=[[0.0, -SEAT_DOWN, 0.0]], sit="action.park.ice_sit")
    pal.image().save(folder / "winter_ice.png")
    pack.json(pack.rp / "render_controllers/winter_ice.render_controllers.json", {"format_version": "1.8.0", "render_controllers": ctrls})
    pack.json(pack.rp / "animations/winter_ice.animation.json", {"format_version": "1.8.0", "animations": anims})
    for k, w in (("ice_boop", "Boop!"), ("ice_skate", "Skate!"), ("ice_pull", "Fish / Pull!"), ("ice_sit", "Sit down and fish")):
        pack.lang(f"action.park.{k}", w)
    return sizes


def build_blocks(pack):
    ice, dark, water = hexc("cfeaf8"), hexc("a9d3ec"), hexc("1f4f8a")

    def rink(face, x, y, w, h):
        if face in ("top", "bottom"):
            if (x - y) % 16 in (3, 4) and 2 < x < 9 or (x - y) % 16 == 11 and x > 9:       # long soft streaks
                return hexc("e8f6fd")
            return shade(ice, 5) if (x * 7 + y * 5) % 23 == 0 else ice
        return shade(dark, -8 if y > 12 else 0)

    def rim(face, x, y, w, h):
        if face in ("top", "bottom"):
            return hexc("f4fbff") if (x * 5 + y * 3) % 7 else hexc("dceef8")
        return dark

    def wet(face, x, y, w, h):
        return hexc("3f7fc0") if (x + 2 * y) % 9 == 0 else hexc("2a62a4") if (x * 3 + y) % 7 == 0 else water

    def stool(face, x, y, w, h):
        return hexc("e8463c") if face == "top" and 1 < x < w - 2 and 1 < y < h - 2 else hexc("ff8f88") if face == "top" else hexc("c8342c")
    full = {"origin": (-8, 0, -8), "size": (16, 16, 16)}
    comp = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    blocks.add(pack, IDS["ice"], "Rink Ice", [{**full, "paint": rink}], components=comp, category="none", material="opaque", sound="glass", light=6)
    # a hole: a rim of ice round dark water (painted: it cannot flow or freeze; you can walk over it)
    q = lambda o, s, p: {"origin": o, "size": s, "paint": p}
    blocks.add(pack, IDS["hole"], "Ice Hole", [q((-8, 0, -8), (16, 16, 3), rim), q((-8, 0, 5), (16, 16, 3), rim), q((-8, 0, -5), (3, 16, 10), rim), q((5, 0, -5), (3, 16, 10), rim), q((-5, 0, -5), (10, 12, 10), wet)],
               collision=full, selection=full, components=comp, category="none", material="opaque", sound="glass", light=5)
    wood = blocks.wood(hexc("a8683a"))
    legs = [q((x, 0, z), (2, 6, 2), wood) for x in (-5, 3) for z in (-5, 3)]
    blocks.add(pack, IDS["stool"], "Fishing Stool", [q((-6, 6, -6), (12, 2, 12), stool), *legs], components=comp, category="none", material="opaque")
    # the prize: it can be put down and taken up again (it drops itself)
    loot = "loot_tables/park/golden_fish.json"
    pack.json(pack.bp / loot, {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": IDS["trophy"]}]}]})
    blocks.add(pack, IDS["trophy"], "Golden Fish", M.trophy_boxes(), components={"minecraft:loot": loot, "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.2}}, category="none", material="opaque",
               turn=True, light=8, sound="metal")


def build_particles(pack):
    img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    for x in range(8):
        for y in range(8):
            d = math.hypot(x - 3.5, y - 3.5)
            if d < 3.8:
                img.putpixel((x, y), (255, 255, 255, 255 if d < 2.4 else 150))
    path = pack.rp / "textures/park/particle/ice_dot.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)

    def particle(key, comps):
        short = FX[key].split(":")[1]
        pack.json(pack.rp / f"particles/{short}.json", {"format_version": "1.10.0", "particle_effect": {
            "description": {"identifier": FX[key], "basic_render_parameters": {"material": "particles_blend", "texture": "textures/park/particle/ice_dot"}},
            "components": {"minecraft:emitter_lifetime_once": {"active_time": 0.1}, **comps}}})
    look = lambda size: {"size": [size, size], "facing_camera_mode": "lookat_xyz", "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}}
    fade = "math.clamp(3 - 3 * v.particle_age / v.particle_lifetime, 0, 0.95)"
    fall = lambda g, drag: {"linear_acceleration": [0, g, 0], "linear_drag_coefficient": drag}
    particle("puff", {                                                  # ice dust under a skate
        "minecraft:emitter_rate_instant": {"num_particles": 7},
        "minecraft:emitter_shape_sphere": {"radius": 0.3, "direction": "outwards"},
        "minecraft:particle_initial_speed": "math.random(0.6, 1.6)", "minecraft:particle_motion_dynamic": fall(-2.5, 1.6),
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.4, 0.8)"},
        "minecraft:particle_appearance_billboard": look("0.05 + v.particle_random_1 * 0.05"), "minecraft:particle_appearance_tinting": {"color": [1.0, 1.0, 1.0, fade]}})
    particle("drops", {                                                 # a splash out of the hole
        "minecraft:emitter_rate_instant": {"num_particles": 18},
        "minecraft:emitter_shape_disc": {"radius": 0.25, "direction": ["math.random(-0.5, 0.5)", "math.random(1.2, 2)", "math.random(-0.5, 0.5)"]},
        "minecraft:particle_initial_speed": "math.random(1.4, 3.4)", "minecraft:particle_motion_dynamic": fall(-7.5, 0.4),
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.9)"},
        "minecraft:particle_appearance_billboard": look("0.05 + v.particle_random_1 * 0.05"), "minecraft:particle_appearance_tinting": {"color": [0.55, 0.8, 1.0, fade]}})
    # little lights that float down from the disco ball: each one comes up softly, keeps its colour and goes softly (nothing blinks)
    hue = lambda i: "0.72 + 0.28 * math.sin(v.particle_random_1 * 360 + " + str(120 * i) + ")"
    particle("twinkle", {
        "minecraft:emitter_rate_instant": {"num_particles": 5},
        "minecraft:emitter_shape_sphere": {"radius": 1.6, "direction": "outwards"},
        "minecraft:particle_initial_speed": "math.random(0.4, 1.3)", "minecraft:particle_motion_dynamic": fall(-0.3, 0.3),
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(4, 6)"},
        "minecraft:particle_appearance_billboard": look("0.06 + v.particle_random_2 * 0.05"),
        "minecraft:particle_appearance_tinting": {"color": [hue(0), hue(1), hue(2), "0.85 * math.sin(180 * v.particle_age / v.particle_lifetime)"]}})


def build(pack):
    check()
    sizes = build_mobs(pack)
    build_blocks(pack)
    build_particles(pack)
    print("winter_ice: model boxes", sizes)


def table_js():
    small = lambda v: json.dumps(v, separators=(",", ":"))
    return ("// MADE BY tools/make_park.py from tools/park/things/winter_ice.py - change it there, not here.\n"
            f"export const IDS = {small(IDS)};\nexport const FX = {small(FX)};\nexport const TAPPED = {json.dumps(TAPPED)};\n"
            f"export const SOUNDS = {small(SOUNDS)};\nexport const SAYS = {json.dumps(SAYS, indent=1)};\nexport const POND = {small(POND)};\nexport const RINK = {small(RINK)};\n"
            f"export const TUNES = {small(TUNES)};\nexport const BASS = {small(BASS)};\nexport const TUNE_NAMES = {small(TUNE_NAMES)};\n")
