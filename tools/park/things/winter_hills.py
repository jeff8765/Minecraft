"""Shiverpop Valley's snowy hills (the winter park: ParkAddon/design/winter.md): three rides.

    tube_hill    Tumble Tube Hill: up the steps, onto a rubber tube, down one of three lanes (smooth, bumpy, spinny) and PLOP into a
                 snow pile. At the top a player looks left or right to pick a lane, on the way down a look leans the tube.
    ski_slalom   Ski Lift & Slalom: chairs carry you up; then you ski through ten flag gates where you look, over a row of ducking
                 penguins, and see your score. Every gate you pass dings one note higher.
    avalanche    Avalanche Express, the finale: a train climbs a snowy mountain and stops beside a snoring yeti. ACHOO! A rolling
                 avalanche chases it down; at the fork you look left or right: Ice Cave or Big Jump. POOF.

How a thing is written: tools/park/plan.py. Models and paths: tools/park/winter_hills_models.py. Numbers and words for the script ->
scripts/winter_hills_table.js; the script: brains/winter_hills.js (steering by looking: brains/look.js). The avalanche's train is
played by the coasters' brain. Needs the modules `slides`, `coasters` and `thrill`. Notes: ParkAddon/design/winter_hills.md.
"""
import json
import math

from PIL import Image

from .. import coasters_models as CM
from .. import slides_models as SM
from .. import thrill_models as M
from .. import winter_hills_models as W
from ..common import grid, hexc, outline
from ..core_gen import SIGN_ID
from ..plan import AIR, facing, lantern, leaves, stairs, thing
from . import coasters as CO
from . import slides as SL
from .thrill import _cells_to_boxes, _shift

BRAINS = ["brains/winter_hills.js"]
IDS = {k: f"park:{v}" for k, v in {
    "tube_snow": "tube_hill_snow", "tube": "snow_tube", "ski_snow": "ski_hill_snow", "lift": "ski_lift", "chair": "ski_chair", "skis": "ski_set",
    "penguins": "penguin_row", "car": "avalanche_car", "track_a": "avalanche_track_a", "track_b": "avalanche_track_b", "track_c": "avalanche_track_c",
    "signs": "avalanche_signs", "yeti": "snoring_yeti", "avalanche": "rolling_avalanche", "coat": "snow_coat"}.items()}
FX = {"poof": "park:snow_poof", "boom": "park:snow_boom", "dust": "park:snow_dust", "glint": "park:ice_glint"}

SNOW = "minecraft:snow"
PACKED, BLUE = "minecraft:packed_ice", "minecraft:blue_ice"
PLANK, FENCE = "minecraft:spruce_planks", "minecraft:spruce_fence"
LOG, PINE = "minecraft:spruce_log", leaves("minecraft:spruce_leaves")
RED_C, WHITE_C = "minecraft:red_concrete", "minecraft:white_concrete"
SIGN = lambda x, z=0: (facing(SIGN_ID, "-z"), x, 1, z, x, 1, z)


def pine(x, z, high=4, y=1):
    """A thin pine that keeps to its own square (and one more all round from y 3 up), with snow on its top."""
    out = [(LOG, x, y, z, x, y + high - 1, z)]
    for k in range(2, high):
        if k % 2 == 0:
            out += [(PINE, x - 1, y + k, z, x + 1, y + k, z), (PINE, x, y + k, z - 1, x, y + k, z + 1), (LOG, x, y + k, z, x, y + k, z)]
    return out + [(PINE, x, y + high, z, x, y + high, z), (SNOW, x, y + high + 1, z, x, y + high + 1, z)]


def candy(x, z, y0, y1):
    return [(RED_C if (y - y0) % 2 == 0 else WHITE_C, x, y, z, x, y, z) for y in range(y0, y1 + 1)]


# ================================================================ the script's numbers and words
WH = {
    "SAFE_FALL": 2.5, "AGAIN": 30, "WALK": 2.4, "CLIMB": 1.9,
    "PICK": 34,              # ticks a player has at the top of the tube hill to look at a lane (switching starts it again, SWITCH times at most)
    "SWITCH": 4, "MOVE": 9,  # ...ticks a tube takes to move over to the next lane
    "GAP": 26,               # ticks between two tubes down one lane
    "SWAY": 0.27,            # how far a look leans a tube to the side (blocks)
    "PILE": 46,              # ticks a guest stays in the snow pile
    "TUBE_SEAT": 0.27,       # a guest sits this far above the snow in a tube
}
SOUNDS = {
    "wheee": ["mob.bat.takeoff", 1.3, 0.7], "poof": ["dig.snow", 0.7, 1.0], "poof2": ["mob.snowgolem.shoot", 0.6, 0.8], "pop": ["random.pop", 1.2, 0.8],
    "tick": ["note.hat", 1.2, 1.0], "go": ["note.bell", 1.2, 0.9], "swish": ["step.snow", 1.3, 0.5], "gate": ["note.pling", 1.0, 1.0], "duck": ["mob.parrot.idle", 1.6, 0.7],
    "chair": ["random.click", 1.4, 0.4], "bump": ["mob.slime.small", 1.2, 0.5], "win": ["random.levelup", 1.2, 0.8], "snore": ["mob.fox.sleep", 0.5, 1.2],
    "sniff": ["mob.panda.presneeze", 0.6, 1.4], "achoo": ["mob.panda.sneeze", 0.5, 2.0], "crack": ["random.glass", 0.6, 0.8], "roar": ["ambient.weather.thunder", 1.5, 0.6],
    "rumble": ["mob.ravager.step", 0.6, 0.8], "boom": ["firework.large_blast", 0.7, 1.0], "horn": ["raid.horn", 1.3, 0.6], "twinkle": ["firework.twinkle", 1.3, 0.8],
}
SAYS = {
    "tube_pick": ["§bSmooth", "§6Bumpy", "§dSpinny"],
    "tube_go": ["§bWheeeee!", "§6B-b-b-bumpy!", "§dRound and round!"],
    "tube_end": ["§aPLOP!§r Snow in your ears!", "§aPOOF!§r Where did you go?", "§aPLOP!§r You are a snowman now."],
    "tube_busy": "§7One tube at a time! Wait a moment...",
    "tube_wait": ["Bumpy! No, spinny!", "Is my tube on right?", "Brrr-illiant!"],
    "tube_wheee": [["Wheeee!", "Smooooth!"], ["B-b-b-b!", "My b-b-bottom!"], ["Round and round!", "Which way is up?"]],
    "tube_pile": ["Mmmf!", "Hello? It's dark!", "I found my hat!", "Brrrr!"],
    "tube_out": ["Again! Again!", "Snow in my socks!", "Is my nose still on?"],
    "chair": "§bUp we go!§r Enjoy the view. §7(sneak to get off)",
    "chair_g": ["I can see my house!", "Don't look down!", "My skis are so long!", "Swing, swing..."],
    "ski_ready": "§bLook left or right§r to steer. Ski between the flags!",
    "ski_count": ["§e3", "§62", "§c1"], "ski_go": "§b§lGO!",
    "ski_g": ["Pizza! French fries!", "Whoa, whoa, whoa!", "I meant to do that!", "Swish! Swish!"],
    "duck": "§eDUCK, penguins!",
    "ski_words": [[10, "§e§lPERFECT!", "The penguins clap their flippers!"], [8, "§a§lWOW!", "Champion skis!"], [5, "§b§lWELL DONE!", "Swish, swish!"],
                  [2, "§d§lNICE WIGGLE!", "Look at the next flag and you go there."], [0, "§d§lWHAT A STYLE!", "The penguins loved the falling-over part."]],
    "shh": ["§7Shhh... don't wake the yeti!", "§7Zzzzz... his nose is twitching...", "§eAh... aah... §lAAAH...", "§f§lA-CHOOOO!"],
    "run": "§c§lAVALANCHE!§r §eGo, go, go!",
    "ask": "§e§lWHICH WAY?", "ask2": "§bLOOK LEFT: Ice Cave§r   §6LOOK RIGHT: Big Jump",
    "way": {"left": "§b§lICE CAVE!", "right": "§6§lBIG JUMP!"},
    "hush": "§bOoooh, pretty...§r §7is it gone?", "crash": "§c§lNOPE! HERE IT COMES!", "fly": "§6§lWHEEEEEE!",
    "poof": "§f§lPOOF!", "poof2": "§7Everybody is a snowman!",
    "av_g": {"shh": ["Shhh!", "He's so fluffy!", "Is that a hill?"], "achoo": ["Bless you!", "BLESS YOU!", "Uh-oh..."], "run": ["AAAAAH!", "FASTER!", "Is that penguin surfing?!"],
             "ask": ["Left! No, right!", "That way!", "THE OTHER WAY!"], "left": ["Sparkly!", "Ooooh!"], "right": ["We're FLYING!", "WHEEEE!"], "poof": ["Mmmf!", "Brrrrr!", "I'm a snowman!", "Again!"]},
}

# ================================================================ Tumble Tube Hill (11 x 17)
TUBE_SIZE = (11, 17)
TUBE_ORIGIN = (5.5, 6.5, 6.5)          # where the snow's mob stands: in the open air over the lanes
_L = W.TUBE["lanes"]
TUBE_GO = {
    "lanes": _L, "deck": W.TUBE["deck"], "top_z": W.TUBE["top_z"], "yaw": 180,
    "queue": [[1.5, 1, 0.5], [2.5, 1, 0.5], [3.5, 1, 0.5], [4.5, 1, 0.5], [5.5, 1, 0.5], [6.5, 1, 0.5]],
    "up": [[0.5, 1, 0.5, "walk"], [0.5, 1, 7.25, "walk"], [0.5, 6, 12.4, "walk"], [0.5, 6, 15.0, "walk"]],
    "back_z": 15.0, "mouth": [12.95, 14.3], "pile": [W.TUBE["pile_z"], W.TUBE["pile_h"]], "out_z": 0.5, "box": [0, 11, 0, 17],
}


def _tube_blocks():
    out = [(SNOW, 0, 0, 0, 10, 0, 16), (PLANK, 0, 0, 0, 0, 0, 7), (PLANK, 0, 0, 0, 10, 0, 0)]
    for x in _L:                                             # the snow piles: a hole one deep, so that guests can sink in
        x = round(x)
        out += [(SNOW, x - 1, -1, 1, x, -1, 2), (AIR, x - 1, 0, 1, x, 0, 2)]
    for z in range(3, 13):                                   # the hill under the smooth snow
        h = W.tube_step(z)
        if h > 1:
            out.append((SNOW, 1, 1, z, 10, h - 1, z))
    out += [(SNOW, 0, 1, 13, 10, 5, 16), (PLANK, 0, 5, 13, 10, 5, 16)]
    for i in range(5):                                       # the steps
        z = 8 + i
        if i:
            out.append((SNOW, 0, 1, z, 0, i, z))
        out.append((stairs("minecraft:spruce_stairs", "+z"), 0, i + 1, z, 0, i + 1, z))
    # a railing, a gate of candy canes over the lanes with a colour for each, lamps, pines at the back
    out += [(FENCE, 0, 6, 16, 10, 6, 16), (FENCE, 10, 6, 13, 10, 6, 16)]
    for x in (1, 4, 7, 10):
        out += candy(x, 13, 6, 8)
    for x, wool in zip((2, 5, 8), ("light_blue", "yellow", "pink")):
        out.append((f"minecraft:{wool}_wool", x, 9, 13, x + 1, 9, 13))
    out += [(RED_C if x % 6 == 1 else WHITE_C, x, 9, 13, x, 9, 13) for x in (1, 4, 7, 10)]
    out += [(lantern(True), x, 8, 13, x, 8, 13) for x in (2, 6, 9)]
    out += [(LOG, 0, 6, 16, 0, 7, 16), (PINE, 0, 8, 16, 0, 9, 16), (SNOW, 0, 10, 16, 0, 10, 16)]
    out += [(LOG, 5, 6, 16, 5, 7, 16), (PINE, 5, 8, 16, 5, 9, 16), (SNOW, 5, 10, 16, 5, 10, 16)]
    return out + [SIGN(10)]


# ================================================================ Ski Lift & Slalom (36 x 18)
SKI_SIZE = (36, 18)
SKI_ORIGIN, LIFT_ORIGIN = (18.5, 12.5, 11.0), (15.0, 4.0, 0.4)
_S, _LI = W.SKI, W.LIFT
SKI_GO = {
    "yaw": 90, "deck": _S["deck"], "start": [_S["start_x"], _S["mid"]], "z": list(_S["z"]), "lip_x": _S["lip_x"], "land_x": _S["land_x"], "stop_x": _S["stop_x"],
    "gates": [[x, z] for x, z in zip(W.GATE_X, W.GATE_Z)], "half": _S["gate_half"], "penguin_x": _S["penguin_x"],
    "SPEED": 3.6, "TURN": 52, "HELP": 0.7, "G": 12.0, "JUMP": 4.6, "MISS": 0.13, "APART": 30, "COUNT": 12,
    "notes": [0, 2, 4, 5, 7, 9, 11, 12, 14, 16],
    "queue": [[2.6, 1, 4.6], [1.5, 1, 4.6], [1.5, 1, 3.5], [1.5, 1, 2.5], [1.5, 1, 1.5], [2.5, 1, 0.5]],
    "in": [[2.5, 1, 0.5], [1.5, 1, 2.0], [1.5, 1, 4.5]], "wait": [_LI["board_x"], 1, _LI["up_z"]], "mat": [5.8, 8.0, 3.0, 5.0],
    "board_x": _LI["board_x"], "off_x": _LI["off_x"], "up_z": _LI["up_z"], "chairs": _LI["chairs"], "places": W.CHAIR["places"],
    "off": [[_LI["off_x"], 13, 5.0], [31.2, 13, 9.0], [_S["start_x"], 13, _S["mid"]]], "start_box": [29.0, 31.2, 9.9, 12.1],
    "out": [[1.2, 1, 9.0], [1.0, 1, 0.5]], "land": [1.2, 1, 9.5], "box": [0, 36, 0, 18],
}


def _ski_blocks():
    out = [(SNOW, 0, 0, 0, 35, 0, 17), (PLANK, 0, 0, 0, 2, 0, 17), (PLANK, 3, 0, 4, 7, 0, 4), (PLANK, 3, 0, 0, 7, 0, 0),
           ("minecraft:red_wool", 6, 0, 3, 7, 0, 4)]
    cliff = lambda x, y, z: (PACKED, "minecraft:stone", SNOW, SNOW, SNOW, SNOW, SNOW)[(x * 7 + y * 13 + z * 5 + x * y) % 7]
    cells = {}
    for x in range(8, 36):
        h = W.ski_step(x)
        for z in range(5, 17):
            for y in range(1, h):
                cells[(x, y, z)] = SNOW if y >= h - 2 else cliff(x // 2, y // 2, z // 2)
    out += _cells_to_boxes(cells)
    # the deck: planks where you stand, the lift's platform on posts, railings, the start gate
    out += [(PLANK, 29, 12, 5, 35, 12, 16), (PLANK, 29, 12, 0, 35, 12, 4)]
    for x in (29, 32, 35):
        for z in (0, 4):
            out.append((LOG, x, 1, z, x, 11, z))
    out += [(FENCE, 35, 13, 0, 35, 13, 16), (FENCE, 29, 13, 0, 34, 13, 0), (FENCE, 29, 13, 16, 34, 13, 16), (FENCE, 29, 13, 5, 29, 13, 8), (FENCE, 29, 13, 14, 29, 13, 15)]
    out += candy(29, 9, 13, 16) + candy(29, 13, 13, 16)
    out += [("minecraft:red_wool" if z % 2 else "minecraft:white_wool", 29, 17, z, 29, 17, z) for z in range(9, 14)] + [(lantern(True), 29, 16, 10, 29, 16, 10), (lantern(True), 29, 16, 12, 29, 16, 12)]
    # the finish: a chequered line; pines along the back and beside the lift
    out += [("minecraft:black_concrete" if z % 2 else WHITE_C, 3, 0, z, 3, 0, z) for z in range(5, 17)]
    for x, h in ((4, 4), (9, 5), (13, 7), (17, 9), (21, 10), (25, 12), (32, 14)):
        out += pine(x, 17, h)
    for x in (11, 16, 22, 26):
        out += [(LOG, x, 1, 0, x, 1, 0), (PINE, x, 2, 0, x, 4, 0), (SNOW, x, 5, 0, x, 5, 0)]
    out += [(LOG, 8, 1, 0, 8, 3, 0), (lantern(), 8, 4, 0, 8, 4, 0)]
    return out + [SIGN(4)]


# ================================================================ Avalanche Express (38 x 21)
# Seen from above (x across, z front to back). The station at the front (the front car stops at x 12, z 2, facing +x). The lift climbs
# along the front, round the right front corner and onto the ledge at the top (y 21, z 9), where the train stops beside the yeti.
# Down the big drop toward -x, round the left end, slowly over a crest full of deep snow at the back (z 17) where the way forks at x 15:
#   left  (a): into the mountain, the Ice Cave (z 14), out at the right
#   right (b): along the back edge (z 19) and over the Big Jump
# The two meet at the right (x 33.5, z 10) and go back along the front of the mountain (z 6.5) over a hill, through the snow arch at
# the left (POOF) and into the station.
AV_SIZE = (38, 21)
_HP = math.pi / 2
TOP, STOP_X = 21.0, 27.0
_LK = [(0.0, 1.25, 0.0), (1.0, 1.25, 0.0), (4.5, 2.8, .62), (31.0, 19.7, .62), (34.0, TOP, 0.0), (36.0, TOP, 0.0)]
_L1, _L2 = 33.5 - 12.0, 3.5 * 2 * _HP
_ON = [(0.0, *(lambda k: (k[0][1], k[0][2]))(_shift(_LK, _L1 + _L2)(3.0))), (34.0 - _L1 - _L2, TOP, 0.0), (7.6, TOP, 0.0), (23.0, 4.6, 0.0), (26.5, 6.0, .55)]
_TA, _TB = math.acos(1 - 3 / 12), math.acos(1 - 2 / 12)
_XA, _XB = 15 + 12 * math.sin(_TA), 15 + 12 * math.sin(_TB)
_COMMON = [
    {"kind": "plan", "segs": [("line", (12.0, 2.0), (33.5, 2.0))], "h": _shift(_LK, 0.0)(_L1), "marks": [(0.9, _L1, "lift")]},
    {"kind": "plan", "segs": [("arc", (33.5, 5.5), 3.5, -_HP, _HP)], "h": _shift(_LK, _L1)(_L2), "marks": [(0, _L2, "lift")]},
    {"kind": "plan", "segs": [("line", (33.5, 9.0), (7.0, 9.0))], "h": _ON, "marks": [(0, 1.4, "lift"), (0, 14.0, "noposts")]},
    {"kind": "plan", "segs": [("arc", (7.0, 13.0), 4.0, -_HP, -3 * _HP)], "h": [(0.0, 6.0, .55), (8 * _HP, 10.8, .3)], "bank": 38},
    {"kind": "plan", "segs": [("line", (7.0, 17.0), (15.0, 17.0))], "h": [(0.0, 10.8, .3), (3.0, 11.8, .12), (8.0, 12.0, 0.0)], "marks": [(1.2, 8.0, "sea")]},
]
_WAY_A = [
    {"kind": "plan", "segs": [("arc", (15.0, 11.0), 6.0, _HP, _HP - _TA), ("arc", (_XA, 20.0), 6.0, -_HP - _TA, -_HP)],
     "h": [(0.0, 12.0, 0.0), (12 * _TA, 8.6, -.35)], "bank": 14, "marks": [(3.0, 20.0, "noposts")]},
    {"kind": "plan", "segs": [("line", (_XA, 14.0), (29.5, 14.0))], "h": [(0.0, 8.6, -.35), (29.5 - _XA, 6.9, -.3)], "marks": [(0.0, 5.0, "sea"), (0.0, 9.0, "noposts")]},
    {"kind": "plan", "segs": [("arc", (29.5, 10.0), 4.0, _HP, 0.0)], "h": [(0.0, 6.9, -.3), (4 * _HP, 4.4, -.35)], "bank": 25, "marks": [(0.0, 7.0, "noposts")]},
]
_WAY_B = [
    {"kind": "plan", "segs": [("arc", (15.0, 23.0), 6.0, -_HP, -_HP + _TB), ("arc", (_XB, 13.0), 6.0, _HP + _TB, _HP)],
     "h": [(0.0, 12.0, 0.0), (12 * _TB, 6.9, -.25)], "bank": 12},
    {"kind": "plan", "segs": [("line", (_XB, 19.0), (29.5, 19.0))], "h": [(0.0, 6.9, -.25), (1.6, 7.8, 1.0), (3.6, 9.5, 0.0), (6.6, 7.1, -1.2), (29.5 - _XB, 6.5, -.2)],
     "marks": [(1.65, 6.5, "bare")]},
    {"kind": "plan", "segs": [("arc", (29.5, 15.0), 4.0, _HP, 0.0)], "h": [(0.0, 6.5, -.2), (4 * _HP, 5.6, -.15)], "bank": 30},
    {"kind": "plan", "segs": [("line", (33.5, 15.0), (33.5, 10.0))], "h": [(0.0, 5.6, -.15), (5.0, 4.4, -.35)]},
]
_HOME = [
    {"kind": "plan", "segs": [("arc", (30.0, 10.0), 3.5, 0.0, -_HP)], "h": [(0.0, 4.4, -.35), (3.5 * _HP, 2.7, -.2)], "bank": 32},
    {"kind": "plan", "segs": [("line", (30.0, 6.5), (6.3, 6.5))], "h": [(0.0, 2.7, -.2), (3.0, 2.3, 0.0), (9.5, 5.6, 0.0), (16.5, 1.6, 0.0), (23.7, 1.25, 0.0)],
     "marks": [(16.5, 23.7, "push")]},
    {"kind": "plan", "segs": [("arc", (6.3, 4.25), 2.25, _HP, 3 * _HP)], "h": [(0.0, 1.25, 0.0), (4.5 * _HP, 1.25, 0.0)], "marks": [(0.0, 9.0, "push")]},
    {"kind": "plan", "segs": [("line", (6.3, 2.0), (12.0, 2.0))], "h": [(0.0, 1.25, 0.0), (5.7, 1.25, 0.0)], "marks": [(0.0, 5.7, "push")]},
]
WAYS = {"a": _COMMON + _WAY_A + _HOME, "b": _COMMON + _WAY_B + _HOME}
WAIT_TOP = 132                          # ticks the train stands beside the yeti
AV_PHYS = {"G": 9.8, "F": 0.15, "D": 0.004, "WATER": 3.0, "WATER_D": 0.1, "LIFT": 3.7, "LAUNCH": 3.7, "VMIN": 2.6, "VMAX": 15.6, "PUSH": 3.4, "IN": 1.8,
           "BRAKE": 4.0, "BRAKE_LEN": 5.0, "CRAWL": 0.8, "water_top": -5.0, "SEA": 0.55, "CURRENT": 2.7}
AV_GO = {"cars": 4, "rows": 1, "gap": 1.5,
         "colours": [("d8322f", "ffd23f", "2f6fe0"), ("2f8f4a", "fbfbf4", "d8322f"), ("2f6fe0", "fbfbf4", "ffd23f"), ("d8322f", "fbfbf4", "2f8f4a")],
         "queue": [[x + .5, 1, 0.5] for x in (8, 7, 9, 6, 10, 5, 11, 12)], "exit": [12.5, 1, 0.5], "platform": [9.5, 1, 0.5], "box": [0, AV_SIZE[0], 0, AV_SIZE[1]]}
# sledge runners and a lantern on every car (f0, f1, l0, l1, u0, u1, colour)
SLEDGE = [(-.7, .8, .4, .47, -.1, 0, "G"), (-.7, .8, -.47, -.4, -.1, 0, "G"), (.8, .87, .4, .47, -.06, .22, "G"), (.8, .87, -.47, -.4, -.06, .22, "G"),
          (.6, .74, -.07, .07, .7, .9, "G")]
AV_ORIGIN = (13.0, 9.5, 5.0)
_ICE_A, _ICE_B, _GREY_A, _GREY_B = hexc("9fd4f7"), hexc("cdeafd"), hexc("8a96a3"), hexc("5d6873")


def _track_colour(way):
    def colour(kind, s, tags):
        if kind == "wall":
            return hexc("e23b3b") if int(s / .5) % 2 else hexc("fbfbf4")          # candy canes
        if kind == "lift":
            return _GREY_A if int(s * 3) % 2 else _GREY_B
        if s > S_FORK() + 1 and "push" not in tags and way == "b":
            return hexc("ffb45a") if int(s / 1.5) % 2 else hexc("ffd79a")
        return _ICE_A if int(s / 1.5) % 2 else _ICE_B
    return colour


AV_TRACK = {w: {"hw": 0.65, "th": 0.19, "rw": 0.13, "rh": 0.36, "post_gap": 2.6, "post_size": 2, "post_colour": hexc("7a5230"), "colour": _track_colour(w)} for w in "ab"}
# where the parts stand
YETI_AT = (26.0, 21.0, 13.6)
SIGNS_AT = (18.2, 12.0, 17.0)

_CACHE = {}


def cached(name, make):
    if name not in _CACHE:
        _CACHE[name] = make()
    return _CACHE[name]


def av_path(way):
    return cached(f"path_{way}", lambda: CM.build_path(WAYS[way]))


def _s_where(way, test):
    return next(q["s"] for q in av_path(way) if test(q))


def S_FORK():
    return cached("fork", lambda: _s_where("a", lambda q: q["p"][0] >= 15 - 1e-6 and abs(q["p"][2] - 17) < 1e-6 and q["p"][1] > 11.9))


def av_rides():
    """Both ways worked out tick by tick, and put into one list of frames (the same up to the fork):
    {"frames", "ticks", "stop": the first tick beside the yeti, "go": it leaves, "ask": [first, last tick to choose], "fork": the tick after which the
    ways part, "b0": where way b goes on, "end_a": the last tick of way a, "poof": {way: tick}, "ava": [x, y, z, yaw, size] or 0 for every
    tick, "marks": {name: tick}}"""
    def make():
        s_stop = _s_where("a", lambda q: abs(q["p"][2] - 9) < 1e-6 and q["p"][0] <= STOP_X and q["p"][1] > 20.9)
        ph = {**AV_PHYS, "LAUNCH_AT": {"s": s_stop, "ticks": WAIT_TOP, "a": 9.0, "v": 6.0, "end": s_stop + 2.5}}
        ways = {}
        for w in "ab":
            sv, sp = CM.ride(av_path(w), ph)
            ways[w] = {"s": sv, "v": sp, "frames": CM.car_frames(av_path(w), sv, AV_GO["cars"], AV_GO["gap"], CM.HP)}
        A, B = ways["a"], ways["b"]
        fork = next(k for k, s in enumerate(A["s"]) if s >= S_FORK()) - 1
        assert all(abs(p - q) < 1e-9 for p, q in zip(A["s"][:fork + 1], B["s"][:fork + 1]))
        for w in "ab":
            ways[w]["ava"] = _avalanche_rows(w, ways[w], s_stop, fork)
        nA = len(A["s"])
        at = {"a": lambda k: k, "b": lambda k: k if k <= fork else k - fork - 1 + nA}
        rows = A["frames"] + B["frames"][fork + 1:]
        ava = A["ava"][0] + B["ava"][0][fork + 1:]
        # (the last row is the station again, for both)
        stop = next(k for k, s in enumerate(A["s"]) if s >= s_stop)
        tick = lambda w, test: next(k for k, s in enumerate(ways[w]["s"]) if k > fork and test(CM.frame_at(av_path(w), s)["p"]))
        marks = {"cave": tick("a", lambda p: p[0] > 19.5), "burst": A["ava"][1]["burst"], "cave_out": tick("a", lambda p: p[0] > 31.5),
                 "fly": at["b"](tick("b", lambda p: p[0] > _XB + 1.7)), "land": at["b"](tick("b", lambda p: p[0] > _XB + 6.5))}
        ask0 = next(k for k, s in enumerate(A["s"]) if k > stop + WAIT_TOP and CM.frame_at(av_path("a"), s)["p"][2] > 16.99)
        lift = [k for k, s in enumerate(A["s"][:stop + 1]) if "lift" in CM.frame_at(av_path("a"), s)["tags"]]
        return {"frames": rows, "ava": ava, "ticks": len(rows), "stop": stop, "go": stop + WAIT_TOP, "ask": [ask0, fork], "fork": fork, "b0": nA, "end_a": nA - 1,
                "poof": [at[w](ways[w]["ava"][1]["poof"]) for w in "ab"], "marks": marks, "lift": [lift[0], stop - 2], "ways": ways}
    return cached("rides", make)


def _avalanche_rows(w, R, s_stop, fork):
    """Where the avalanche is on every tick: it starts beside the yeti, rolls onto the track behind the train, and comes closer whenever the
    train is slow. -> (rows, {"burst", "poof"})"""
    P, sv = av_path(w), R["s"]
    tail = (AV_GO["cars"] - 1) * AV_GO["gap"] + .7
    stop = next(k for k, s in enumerate(sv) if s >= s_stop)
    born, go = stop + WAIT_TOP - 12, stop + WAIT_TOP
    L = P[-1]["s"]
    s_poof = next(q["s"] for q in reversed(P) if abs(q["p"][2] - 6.5) < 1e-6 and q["p"][0] >= 7.6)
    poof = next(k for k, s in enumerate(sv) if s >= s_poof)
    s_on = _s_where(w, lambda q: q["p"][1] > 19.5 and abs(q["p"][2] - 9) < .3 and q["p"][0] > 33)
    sfork = S_FORK()
    cave = [_s_where("a", lambda q: q["s"] > sfork and q["p"][0] > x) for x in (22.5, 28.5)] if w == "a" else None
    rows, burst = [], None
    s_av, v_av = s_on, 0.0
    for k, s in enumerate(sv):
        if k < born or k > poof + 14:
            rows.append(0)
            continue
        # how far behind the last car it wants to be
        since = k - go
        want = 6.5 if s < sfork - 8 else 2.4 if s < sfork else 5.5
        if cave and cave[0] < s < cave[1]:
            want = 6.0 if s < cave[0] + 3.4 else 1.9
            if want < 2 and burst is None:
                burst = k
        if s > s_poof - 12:
            want = max(-3.0, 2.6 * (s_poof - s) / 12)
        # it runs after that place with a speed of its own, never backward
        gap = (s - tail) - s_av
        v_want = max(0.0, min(17.0, (gap - want) * 3.0 + (R["v"][k] if since > 0 else 0)))
        v_av += max(-1.6, min(1.0, v_want - v_av))
        s_av = max(s_av, min(s_av + max(0, v_av) * .05, L - .01)) if since > 10 else s_av
        fr = CM.frame_at(P, s_av)
        p = list(fr["p"])
        size = .55 + .45 * CM.smooth((k - go) / 60)
        if since <= 10:                                          # rolling down from beside the yeti onto the track
            t = CM.smooth((k - born) / 22)
            q0 = (33.6, 21.0, 15.5)
            p = [a + (b - a) * t for a, b in zip(q0, p)]
            yaw = 180.0
            size = .25 + .3 * t
        else:
            yaw = fr["yaw"]
        if cave and s_av > cave[0] - 4 and s_av < cave[1] + 2:
            size = min(size, .8)                                 # (it squeezes itself through the cave)
        if k > poof - 30:
            size *= 1 + .25 * CM.smooth((k - poof + 30) / 30)
        if k > poof:
            size *= max(.05, 1 - (k - poof) / 14)
        rows.append([round(p[0], 2), round(p[1], 2), round(p[2], 2), round(((yaw + 180) % 360) - 180, 1), round(size, 2)])
    return rows, {"burst": burst, "poof": poof}


# ---------------------------------------------------------------- the mountain
def _track_top(x):
    """The height of the big drop's track at x (z 9)."""
    return SM.hermite(_ON)(33.5 - x)


def _mountain_cells():
    noise = lambda x, z: ((x * 73 + z * 151 + x * z * 7) % 13) / 13
    tops = {}
    for x in range(9, 38):
        for z in range(8, 21):
            X, Z = x + .5, z + .5
            if X >= 23.5:
                h = 20.0 if X < 34 else 20.0 - (X - 34) * 3.6 - 2 * noise(x, z)
            else:
                h = _track_top(X) - 1 + (1.6 * noise(x, z) if z > 10 else 0) - (.35 * max(0, Z - 14)) * 1.2
            if Z > 17.6:
                h = min(h, 1 + 2.4 * noise(x, z)) if x < 36 else min(h, 2)
            elif Z > 16.4 and X > 23.5:
                h -= 1 + 2 * noise(x, z)
            if X < 23.5 and Z > 15.4:
                h = min(h, 3 + 3 * noise(x, z) + max(0, X - 16) * 1.3)
            if h >= 1:
                tops[(x, z)] = math.floor(h)
    # room for the train (and for the avalanche behind it): every square near the track, cut away
    cut = set()
    cave = set()
    for w in "ab":
        P = av_path(w)
        for q in P[::6]:
            (px, py, pz) = q["p"]
            inside = w == "a" and q["s"] > S_FORK() + 3 and 18.0 < px < 31.5 and pz > 12.2 and py > 5
            r, up = (1.95, 3.3) if inside else (1.3, 2.7)
            for x in range(math.floor(px - r), math.floor(px + r) + 1):
                for z in range(math.floor(pz - r), math.floor(pz + r) + 1):
                    if math.hypot(max(x, min(px, x + 1)) - px, max(z, min(pz, z + 1)) - pz) > r - .02:
                        continue
                    for y in range(math.floor(py - .22), math.floor(py + up) + 1):
                        cut.add((x, y, z))
                        if inside:
                            cave.add((x, y, z))
    cells = {}
    for (x, z), h in tops.items():
        for y in range(1, h + 1):
            if (x, y, z) in cut:
                continue
            n = (x // 2 * 13 + y * 7 + z // 2 * 5 + (x // 3) * y) % 9
            c = SNOW if y >= h - 1 else "minecraft:stone" if n == 0 else "minecraft:andesite" if n == 4 else PACKED if n in (2,) else SNOW
            cells[(x, y, z)] = c
    # the cave's walls are blue ice, with lights in them
    for (x, y, z) in cave:
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            p = (x + dx, y + dy, z + dz)
            if p in cells:
                n = (p[0] * 5 + p[1] * 11 + p[2] * 7) % 13
                cells[p] = "minecraft:sea_lantern" if n in (0, 6) else BLUE if n < 9 else PACKED
    # nothing may hang in the air by itself: keep what is held up from below or beside
    ok, todo = set(), [p for p in cells if p[1] == 1]
    ok.update(todo)
    while todo:
        x, y, z = todo.pop()
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            p = (x + d[0], y + d[1], z + d[2])
            if p in cells and p not in ok:
                ok.add(p)
                todo.append(p)
    return {p: c for p, c in cells.items() if p in ok}


def _snowman(x, z, front="-z", y=1):
    """(its tummy is wool: a pumpkin on two blocks of snow comes alive as a snow golem and walks away)"""
    return [(SNOW, x, y, z, x, y, z), ("minecraft:white_wool", x, y + 1, z, x, y + 1, z), (facing("minecraft:carved_pumpkin", front), x, y + 2, z, x, y + 2, z)]


def _av_blocks():
    w, d = AV_SIZE
    out = [(SNOW, 0, 0, 0, w - 1, 0, d - 1), (PLANK, 0, 0, 0, 14, 0, 0), (PLANK, 5, 0, 1, 13, 0, 3)]
    out += _cells_to_boxes(cached("mountain", _mountain_cells))
    out += CO._station(5, 13, 4, "minecraft:red_wool")
    # the snow arch at the left: the train dives through it (z 5..7 open) and comes out white
    arch = {}
    for x in range(5, 10):
        for z in range(3, 11):
            for y in range(1, 7):
                r = ((z + .5 - 6.5) / 3.6) ** 2 + ((y - .5) / 5.4) ** 2 + ((x + .5 - 7.5) / 4.2) ** 2
                if r < 1 and not (5 <= z <= 7 and y <= 4) and not (z <= 3 and y <= 5) and not (z >= 8 and y >= 3):
                    arch[(x, y, z)] = SNOW if (x * 7 + y * 5 + z * 3) % 8 else WHITE_C
    out += _cells_to_boxes(arch)
    # pines, snowmen under the Big Jump (they look up and wave), lamps
    for x, z, h in ((1, 19, 5), (1, 11, 4), (12, 19, 5), (36, 19, 5), (1, 6, 3)):
        out += pine(x, z, h)
    for x in (24, 26, 28):
        out += _snowman(x, 20)
    out += _snowman(17, 4) + _snowman(25, 4)
    for x in (16, 21, 27, 33):
        out += [(LOG, x, 1, 0, x, 2, 0), (lantern(), x, 3, 0, x, 3, 0)]
    return out + [SIGN(14)]


# ================================================================ pictures for the kits
_P = {"w": "ffffff", "s": "dcebf8", "b": "3f8fe0", "r": "e23b3b", "y": "ffd23f", "k": "23232e", "g": "2f7a46", "o": "ff9a2e", "p": "ff6fb5", "t": "7a5230", "i": "8fcbf2", "d": "5aa9e0"}


def _icon(*rows):
    return outline(grid(list(rows), _P))


ICONS = {
    "tube_hill": _icon(
        "................", "............ggg.", "...........ggggg", "..........tttttt", ".........wwwwwww", "........wwwwwwww", "....yy.wwwwwwwww", "...rrrrwwwwwwwww",
        "..rrkkrrwwwwwwww", "..rrkkrrwwwwwwww", ".wwrrrrwwwwwwwww", "wwwwwwwwwwswwwww", "wswwwwwwwwwwwwsw", "wwwwswwwwwwwwwww", "wwwwwwwwwwwwwwww", "................"),
    "ski_slalom": _icon(
        "................", "......yyy.......", ".....yyyyy......", ".....ykkky......", "......ooo...rrrr", "....bbbbb...rwrr", "...bbbbbbb..rrrr", "..k.bbbb.ook....",
        "..k.bbbb..kk....", "..k.ddddd..k....", "ww..dd.dd..k....", "wwwwdd..dd.k....", "rrwwwdd..ddk...r", "wrrrrrrrrrrrrrrr", "wwwwwwwwwwwwwwww", "................"),
    "avalanche": _icon(
        "......ww..ww....", ".....wwwwwwww...", "....wwwiiiiww...", "....wwikiikiww..", "....wwiiddiiww..", "....wwwirriwww..", "...wwwwwwwwwwww.", "..wsww......wwww",
        ".wwwsww.rr..wwww", "wwswwwwrrrr.wwww", "wwwwswwyrry..www", "wswwwwwrrrrrr.ww", "wwwwwswkrrkrrk.w", ".wwswwwikiikiki.", "wwwwwwwwwwwwwwww", "................"),
}

# ================================================================ the things
TUBE_HILL = thing(
    "tube_hill", "Tumble Tube Hill", "rides", 60, TUBE_SIZE, _tube_blocks(),
    "Hop on a rubber tube and whoosh! Three snowy lanes: smooth, bumpy and spinny, and a big soft PLOP into a snow pile. Climb the steps "
    "and walk into a lane; look left or right to pick another one.",
    icon=ICONS["tube_hill"], brain="tube_hill", high=11, over=0, stars=0, ticket=2, fun=5, cap=6, time=(12, 18), says_key="ride", enter=(3, -1), zone="winter",
    mobs=[{"id": IDS["tube_snow"], "at": TUBE_ORIGIN, "yaw": 0}])
SKI_SLALOM = thing(
    "ski_slalom", "Ski Lift & Slalom", "rides", 1200, SKI_SIZE, _ski_blocks(),
    "Stand on the red mat and a chair scoops you up to the top. Then ski down through ten gates: you go where you LOOK, and every gate plays "
    "a note. At the end you jump over the penguins. Duck, penguins!",
    icon=ICONS["ski_slalom"], brain="ski_slalom", high=20, over=1, stars=3, ticket=7, fun=18, cap=7, time=(25, 35), says_key="ride", enter=(2, -1), zone="winter",
    mobs=[{"id": IDS["ski_snow"], "at": SKI_ORIGIN, "yaw": 0}, {"id": IDS["lift"], "at": LIFT_ORIGIN, "yaw": 0}])
AVALANCHE = thing(
    "avalanche", "Avalanche Express", "rides", 6000, AV_SIZE, _av_blocks(),
    "A train climbs the highest mountain and stops beside a snoring yeti. Shhh! ...Ah... AAH... ACHOO! Now an avalanche is rolling after "
    "you! Sit in the front and look left for the Ice Cave or right for the Big Jump. And then: POOF.",
    icon=ICONS["avalanche"], brain="avalanche", high=30, over=1, stars=5, ticket=15, fun=36, cap=6, time=(40, 55), says_key="ride", enter=(9, -1), zone="winter",
    mobs=[{"id": IDS[k], "at": AV_ORIGIN, "yaw": 0} for k in ("track_a", "track_b", "track_c")] + [{"id": IDS["signs"], "at": SIGNS_AT, "yaw": 0}])
THINGS = [TUBE_HILL, SKI_SLALOM, AVALANCHE]
THING = {t["key"]: t for t in THINGS}


# ================================================================ what must hold whatever the numbers
def lift_path():
    return cached("lift", W.lift_track)


def tube_tracks():
    return cached("tubes", lambda: [W.tube_track(n) for n in range(3)])


def check():
    from .thrill import _free
    # the tubes: down all the way in small steps, never through a block, the snow never under a block's top
    for n, tr in enumerate(tube_tracks()):
        x = _L[n]
        assert max(math.dist(a[:2], b[:2]) for a, b in zip(tr, tr[1:])) < .45, n
        _free(TUBE_HILL, [(x, y + .1, z) for z, y, _ in tr if z > W.TUBE["lip_z"]], grow=.6, tall=1.7, name=f"lane {n}")
        assert 40 < len(tr) < 110, len(tr)
    for x in range(8, 29):
        assert all(W.ski_step(x) <= W.ski_height(max(W.SKI["lip_x"] + .001, x + k / 8)) + .02 for k in range(8)), x
    # the chairs go round without touching anything, with somebody on them
    tr = lift_path()
    assert max(math.dist(a[:3], b[:3]) for a, b in zip(tr, tr[1:] + tr[:1])) < .2
    for side in (-.8, 0, .8):
        _free(SKI_SLALOM, [(x + math.cos(math.radians(yaw)) * side, y - .1, z + math.sin(math.radians(yaw)) * side) for x, y, z, yaw in tr], grow=.03, tall=2.4, name="a chair")
    for z in (W.SKI["z"][0], 11.0, W.SKI["z"][1]):
        _free(SKI_SLALOM, [(x / 10, W.ski_height(x / 10) + .35, z) for x in range(22, 303 if z == 11 else 283)], grow=.3, tall=1.9, name="skiing")
    # the train: both ways closed, the same up to the fork, no jumps, nobody through a block or another bit of track
    R = av_rides()
    for w in "ab":
        P = av_path(w)
        assert math.dist(P[0]["p"], P[-1]["p"]) < 1e-3, w
        assert not M.tight_places(P), (w, M.tight_places(P)[:6])
        fr = R["ways"][w]["frames"]
        for c in range(AV_GO["cars"]):
            at = [f[c][:3] for f in fr]
            assert max(math.dist(a, b) for a, b in zip(at, at[1:])) < .85
            _free(AVALANCHE, [(x, y + .1, z) for x, y, z in at], tall=1.6, name=f"the train, way {w}")
    assert max(R["ways"]["a"]["v"]) > 13
    # the avalanche chases the last car without touching it until just before the POOF
    for w in "ab":
        rows, info = R["ways"][w]["ava"]
        gaps = [math.dist(rows[k][:3], R["ways"][w]["frames"][k][-1][:3]) for k in range(R["go"], info["poof"] - 8)]
        assert min(gaps) > 2 and max(gaps) < 9, (w, min(gaps), max(gaps))


# ================================================================ the game files
def _float(lo, hi, default=0.0):
    return {"type": "float", "range": [float(lo), float(hi)], "default": float(default), "client_sync": True}


def _int(hi):
    return {"type": "int", "range": [0, hi], "default": 0, "client_sync": True}


_EASE = "math.min(1, q.delta_time * 12)"
_FOLLOW = lambda v, p: f"{v} = {v} + (q.property('{p}') - {v}) * {_EASE};"
_ROUND = lambda v, p: f"{v} = math.mod({v} + (math.mod(q.property('{p}') - {v} + 540, 360) - 180) * {_EASE} + 360, 360);"


def track_parts():
    """The forked track with its posts, cut into three by height and place. -> {short: [boxes]}"""
    def make():
        vox = W.fork_track(av_path("a"), av_path("b"), [AV_TRACK["a"], AV_TRACK["b"]], S_FORK())
        rock = {p for p in cached("mountain", _mountain_cells)}
        posts = {}
        for w in "ab":
            v = dict(vox)
            M.add_posts(v, av_path(w), {**AV_TRACK[w], "noposts_to": 0})
            for k, c in v.items():
                if k not in vox:
                    posts[k] = c
        for k, c in posts.items():                               # (no posts inside the mountain)
            if (k[0] // 8, k[1] // 8, k[2] // 8) not in rock:
                vox.setdefault(k, c)
        parts = {"track_a": {}, "track_b": {}, "track_c": {}}
        for k, (_, c) in vox.items():
            x, z = k[0] / 8, k[2] / 8
            parts["track_a" if z < 4.4 or (x > 33 and k[1] / 8 > 13) else "track_b" if z < 11.5 or x < 7.2 else "track_c"][k] = c
        return {n: [(*(q / 8 for q in b[:6]), b[6]) for b in M.boxes_of(v)] for n, v in parts.items()}
    return cached("track", make)


def sign_boxes():
    """Two boards at the fork, seen by whoever comes along the crest (looking +x): a snowflake on blue at the left (-z), an arrow
    that jumps up on orange at the right (+z). In blocks from SIGNS_AT."""
    flake = ["...w...", ".w.w.w.", "..www..", "wwwwwww", "..www..", ".w.w.w.", "...w..."]
    jump = ["....www", ".....ww", "....w.w", "...w...", "..w....", ".w.....", "w......"]
    out = []
    for z0, art, col in ((-3.3, flake, hexc("2f7fd0")), (1.35, jump, hexc("f07b18"))):
        out += [(-.06, .4, z0 - .1, .06, 2.35, z0 + 1.85, col), (-.09, .3, z0 - .2, .09, .42, z0 + 1.95, W.WHITE), (-.09, 2.33, z0 - .2, .09, 2.45, z0 + 1.95, W.WHITE)]
        for r, row in enumerate(art):
            for c, ch in enumerate(row):
                if ch == "w":
                    out.append((-.1, 2.2 - r * .25 - .25, z0 + c * .25, -.05, 2.2 - r * .25, z0 + c * .25 + .25, W.WHITE))
        out.append((-.06, -11 if z0 > 0 else -8, z0 + .8, .06, .3, z0 + .95, hexc("7a5230")))
    return out


def models(pal=None):
    """{key: (geometry, boxes)} of everything that is painted from one picture."""
    pal = pal or SM.Palette()
    g = lambda k: f"geometry.park.{IDS[k].split(':')[1]}"
    out = {"tube_snow": W.tube_hill_model(g("tube_snow"), pal, TUBE_ORIGIN), "ski_snow": W.ski_hill_model(g("ski_snow"), pal, SKI_ORIGIN),
           "lift": W.lift_model(g("lift"), pal, LIFT_ORIGIN), "chair": M.model(g("chair"), W.ski_chair(), pal), "skis": M.model(g("skis"), W.ski_set(), pal, reach=(2.0, -1.0, 2.0)),
           "penguins": M.model(g("penguins"), W.penguin_row(), pal), "signs": M.model(g("signs"), [M.bone("root", boxes=sign_boxes())], pal),
           "yeti": M.model(g("yeti"), cached("yeti", W.yeti), pal, reach=(4.0, -1.0, 7.0)), "avalanche": M.model(g("avalanche"), cached("ava_bones", W.avalanche), pal, reach=(4.0, -1.0, 7.0)),
           "coat": M.model(g("coat"), W.snow_coat(), pal)}
    for k, boxes in track_parts().items():
        out[k] = M.model(g(k), [M.bone("root", boxes=boxes)], pal, origin=AV_ORIGIN)
    for geo, _ in out.values():                              # (one picture for all: it grew while they were made)
        geo["minecraft:geometry"][0]["description"].update(zip(("texture_width", "texture_height"), pal.size()))
    return out, pal


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    plain = "controller.render.park.hills_plain"
    base = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}]}
    controllers = {plain: {**base, "textures": ["Texture.default"]}}
    geos, pal = models()
    anims, actrl, sizes = {}, {}, {}
    names = {"tube_snow": "Tumble Tube Hill", "tube": "Snow Tube", "ski_snow": "Ski Slalom", "lift": "Ski Lift", "chair": "Ski Lift", "skis": "Skis", "penguins": "Penguins", "car": "Avalanche Express",
             "track_a": "Avalanche Express", "track_b": "Avalanche Express", "track_c": "Avalanche Express", "signs": "Avalanche Express", "yeti": "Snoring Yeti", "avalanche": "Avalanche", "coat": "Snow"}

    def put(key, box=(.1, .1), seats=None, props=None, textures=None, controller=plain, anim=None, persistent=True, interact=None, first=None, pre=None, animate=None, geo=None):
        short = IDS[key].split(":")[1]
        gj, n = geo or geos[key]
        sizes[short] = n
        pack.json(pack.rp / f"models/entity/{short}.geo.json", gj)
        pack.json(pack.bp / f"entities/{short}.json", SL._mob(IDS[key], box, seats=seats, props=props, persistent=persistent, interact=interact))
        used, scripts = {}, {}
        for name, a in (anim or {}).items():
            anims[f"animation.park.{short}.{name}"] = a
            used[name] = f"animation.park.{short}.{name}"
        if anim:
            scripts = {**({"initialize": first} if first else {}), **({"pre_animation": pre} if pre else {}), "animate": animate or list(used)}
        if animate and animate[0] == "moves":
            used["moves"] = f"controller.animation.park.{short}"
        client = CO._client(IDS[key], textures or {"default": "textures/park/entity/winter_hills"}, f"geometry.park.{short}", controller, anims=used or None, scripts=scripts or None)
        pack.json(pack.rp / f"entity/{short}.entity.json", client)
        pack.lang(f"entity.{IDS[key]}.name", names[key])

    def skins(name, n):
        controllers[name] = {**base, "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}}, "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"]}
        return name

    for k in ("tube_snow", "ski_snow", "lift", "track_a", "track_b", "track_c", "signs"):
        put(k)
    # the snow tube: tips with the slope, spins
    tp = SM.Palette()
    geo = M.model("geometry.park.snow_tube", W.snow_tube(), tp, colour_keys=M.boat_keys, reach=(1.2, -.8, 1.2))
    for i, (a, b) in enumerate(W.TUBES):
        cols = W.tube_colours(a, b)
        tp.image(lambda k: cols[k]).save(folder / f"snow_tube_{i}.png")
    n = len(W.TUBES)
    put("tube", (.9, .5), seats=[[0.0, 0.32, 0.0]], persistent=False, geo=geo, textures={f"c{i}": f"textures/park/entity/snow_tube_{i}" for i in range(n)},
        controller=skins("controller.render.park.snow_tube", n), props={"park:colour": _int(n - 1), "park:pitch": _float(-90, 90), "park:spin": _float(0, 360)},
        anim={"move": {"loop": True, "bones": {"tilt": {"rotation": ["-v.pt", 0, 0]}, "spin": {"rotation": [0, "v.sp", 0]}}}},
        first=["v.pt = 0; v.sp = 0;"], pre=[_FOLLOW("v.pt", "park:pitch"), _ROUND("v.sp", "park:spin")])
    put("chair", (1.2, .8), seats=[[-W.CHAIR["places"][0], -.12, 0.0], [-W.CHAIR["places"][1], -.12, 0.0]], interact="action.park.chair")
    ctrl = "controller.render.park.ski_set"
    controllers[ctrl] = {**base, "textures": ["Texture.default"], "part_visibility": [{"*": True}, {"seat": "q.property('park:sit')"}]}
    put("skis", (.6, .5), seats=[[0.0, .32, -.05]], persistent=False, controller=ctrl, props={"park:sit": {"type": "bool", "default": False, "client_sync": True}, "park:pitch": _float(-90, 90), "park:lean": _float(-45, 45)},
        anim={"move": {"loop": True, "bones": {"tilt": {"rotation": ["-v.pt", 0, 0]}, "lean": {"rotation": [0, 0, "-v.ln"]}, "skis": {"rotation": [0, "v.ln * 0.9", 0]}}}},
        first=["v.pt = 0; v.ln = 0;"], pre=[_FOLLOW("v.pt", "park:pitch"), _FOLLOW("v.ln", "park:lean")])
    put("penguins", props={"park:duck": _float(0, 1)}, anim={"hop": W.penguin_row_anim()}, first=["v.d = 0;"], pre=[_FOLLOW("v.d", "park:duck")])
    acts = ["sleep", "tickle", "sneeze", "oops"]
    actrl["controller.animation.park.snoring_yeti"] = {"initial_state": "sleep", "states": {
        a: {"animations": [a], "blend_transition": 0.05 if a == "sneeze" else 0.3, "transitions": [{b: f"q.property('park:act') == {j}"} for j, b in enumerate(acts) if b != a]} for a in acts}}
    put("yeti", (3.0, 4.5), props={"park:act": _int(3)}, anim=W.yeti_anims(), animate=["moves"])
    put("avalanche", (.3, .3), persistent=False, props={"park:size": _float(.05, 2, .5)}, anim={"roll": W.avalanche_anim()}, first=["v.sz = 0.3;"], pre=[_FOLLOW("v.sz", "park:size")])
    put("coat", (.1, .1), persistent=False)
    pal.image().save(folder / "winter_hills.png")
    # the train's cars
    cp = SM.Palette()
    geo = CM.car_model("geometry.park.avalanche_car", AV_GO["rows"], cp, extra=SLEDGE)
    n = len(AV_GO["colours"])
    for i, (hull, trim, seat) in enumerate(AV_GO["colours"]):
        cols = {**CM.car_colours(hull, trim, seat), "Gt": hexc("ffe27a"), "Gs": hexc("ffd23f"), "Gb": hexc("d9a51f")}
        cp.image(lambda k: cols[k]).save(folder / f"avalanche_car_{i}.png")
    put("car", (1.1, .8), seats=CM.car_seats(AV_GO["rows"])[0], interact="action.park.coaster", geo=geo, textures={f"c{i}": f"textures/park/entity/avalanche_car_{i}" for i in range(n)},
        controller=skins("controller.render.park.avalanche_car", n), props={"park:colour": _int(n - 1), "park:pitch": _float(-180, 180), "park:roll": _float(-90, 90)}, anim={"tilt": CM.car_animation()})
    pack.json(pack.rp / "render_controllers/winter_hills.render_controllers.json", {"format_version": "1.8.0", "render_controllers": controllers})
    pack.json(pack.rp / "animations/winter_hills.animation.json", {"format_version": "1.8.0", "animations": anims})
    pack.json(pack.rp / "animation_controllers/winter_hills.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": actrl})
    pack.lang("action.park.chair", "Hop on")
    return sizes


def build_particles(pack):
    img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    for x in range(8):
        for y in range(8):
            d = math.hypot(x - 3.5, y - 3.5)
            if d < 3.9:
                img.putpixel((x, y), (255, 255, 255, 255 if d < 2.7 else 170))
    star = grid(["...w....", "...w....", "..www...", "wwwwwww.", "..www...", "...w....", "...w....", "........"], {"w": "ffffff"}, size=8)
    for name, im in (("snow_puff", img), ("ice_glint", star)):
        p = pack.rp / f"textures/park/particle/{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        im.save(p)

    def fx(key, count, shape, speed, life, size, colour, accel=(0, -4.5, 0), drag=1.2, texture="snow_puff"):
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
    fx("poof", 46, ball(.5), "math.random(2.0, 5.5)", "math.random(0.7, 1.4)", "0.10 + 0.14 * v.particle_random_1", [1.0, 1.0, 1.0, fade])
    fx("boom", 110, ball(1.2), "math.random(4.0, 11.0)", "math.random(1.0, 2.2)", "0.16 + 0.26 * v.particle_random_1", [1.0, 1.0, 1.0, fade])
    fx("dust", 7, ball(.35), "math.random(0.5, 1.8)", "math.random(0.4, 0.9)", "0.07 + 0.09 * v.particle_random_1", [1.0, 1.0, 1.0, fade], accel=(0, -1.5, 0))
    fx("glint", 9, {"minecraft:emitter_shape_box": {"half_dimensions": [1.6, 1.4, 1.6], "direction": [0, 1, 0]}}, "0.1", "math.random(0.4, 1.0)",
       "0.13 * math.sin(180 * v.particle_age / v.particle_lifetime)", ["0.6 + 0.4 * v.particle_random_1", 0.95, 1.0, 1.0], accel=(0, 0, 0), drag=0, texture="ice_glint")


def build(pack):
    check()
    sizes = build_mobs(pack)
    build_particles(pack)
    R = av_rides()
    print("winter_hills: model boxes", sizes, "| avalanche ticks", [len(R["ways"][w]["s"]) for w in "ab"], "top speed", round(max(R["ways"]["a"]["v"]), 1), "| plan boxes", [len(t["_blocks"]) for t in THINGS])


# ================================================================ the table for the script
def table_js():
    small = lambda v: json.dumps(v, separators=(",", ":"))
    ski = {**SKI_GO, "height": [round(W.ski_height(x / 10), 3) for x in range(0, SKI_SIZE[0] * 10 + 1)], "track": lift_path()}
    tubes = {**TUBE_GO, "tracks": tube_tracks(), "colours": len(W.TUBES)}
    R, G = av_rides(), AV_GO
    _, places = CM.car_seats(G["rows"])
    co = {"car": IDS["car"], "cars": G["cars"], "per_car": len(places), "places": places, "colours": len(G["colours"]), "queue": G["queue"], "exit": G["exit"], "platform": G["platform"],
          "box": G["box"], "lift": R["lift"], "drop": R["go"] + 24, "ring": None, "splash": [], "ticks": R["ticks"], "frames": R["frames"]}
    av = {k: R[k] for k in ("stop", "go", "ask", "fork", "b0", "end_a", "poof", "marks", "ava")}
    av.update(wait=WAIT_TOP, yeti=YETI_AT, yaw=-90)
    return ("// MADE BY tools/make_park.py from tools/park/things/winter_hills.py - change it there, not here.\n"
            f"export const WH = {json.dumps(WH)};\nexport const IDS = {json.dumps(IDS)};\nexport const FX = {json.dumps(FX)};\n"
            f"export const SOUNDS = {json.dumps(SOUNDS)};\nexport const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const TUBES = {small(tubes)};\nexport const SKI = {small(ski)};\n"
            f"export const TRAIN = {small(co)};\nexport const AVALANCHE = {small(av)};\n")
