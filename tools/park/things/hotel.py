"""The hotel: one building with three levels on the same square of ground, so it only grows taller (bought at its own page,
`up`): Splash Hotel -> Wave Hotel -> Royal Splash Resort (with a rooftop pool). Guests check in, sleep and come out
wanting more rides; the player has a suite of their own. How a thing is written: tools/park/plan.py. Models:
tools/park/hotel_models.py. What happens there: scripts/brains/hotel.js. Notes: ParkAddon/design/hotel.md.

The house, in its own squares (17 across, 15 deep; x counts to the LEFT for somebody who stands in front of it):
    z 0-1    the porch; above it the balconies            z 2      the front wall
    z 3-6    lobby; above it the front rooms               z 7      their wall, with doors
    z 8-9    the corridor (guests go up it at z 8.6 and come back at 9.4)
    z 10     the back rooms' wall and the openings of the two lifts     z 11-13  back rooms;  z 14  the back wall
    x 1-2, z 11-13   the bubble lift UP;   x 14-15, z 11-13   the lift DOWN
A storey is 4 blocks: its floor at SLABS[n], three blocks of air over it.
"""
import json

from .. import hotel_models as M
from ..common import grid, outline
from ..core_gen import SIGN_ID
from ..plan import AIR, PAY, WATER, facing, lantern, leaves, sign, stairs, thing
from .starter import staff, striped

BRAINS = ["brains/hotel.js"]

# ---- the numbers
LEVELS = {
    "hotel1": {"price": 5500, "stars": 6, "ticket": 8, "fun": 24, "cap": 10, "up": 14000},
    "hotel2": {"ticket": 10, "fun": 32, "cap": 16, "up": 32000},
    "hotel3": {"ticket": 14, "fun": 44, "cap": 22},
}
SLEEP = (16, 26)             # seconds a guest sleeps
GO = {
    "WALK": 3.2, "LIFT": 5.0,            # blocks a second: guests in the corridors, and in the lifts
    "DESK": 44,                          # ticks a guest stands at the reception
    "MORE_GOES": 4,                      # a rested guest wants this many more things to do (the night itself counts as one)
    "SNORE": 0.2,                        # one guest in five snores
    "MESSY": 0.6,                        # how often a bed is left in a mess
    "SWIM": 0.45, "SWIM_TIME": [6, 10],  # (the rooftop pool) how many guests have a dip after their sleep, and for how long
    "TIDY": 4 * PAY, "TIDY_BONUS": 10 * PAY, "TIDY_EVERY": 5,    # dollars for making a bed, and extra for every so many
    "MAID": [50, 90],                    # seconds before Quackers makes a messy bed himself
    "DUCK": 4.5,                         # blocks a second: Quackers on his wheels
    "ORDER_REST": 200,                   # ticks before the suite's telephone takes another order
    "PILLOW": 1.15,                      # how hard a pillow is thrown (blocks a tick)
    "BACK": 0.75,                        # how often a guest throws one back
    "UP": 3, "PAST": 0,                  # the lift: levitation between the floors, and slowly past a floor (0.9 blocks a second for each step, and one more)
}
SAYS = {
    "in": ["A room, please!", "One bed for a sleepy swimmer!", "Do you have a room with a view?", "I'm soooo tired."],
    "welcome": ["Welcome to the {name}!", "Here is your key!", "Sweet dreams!", "Up in the bubble lift, please!"],
    "bell": ["Ding! How can I help?", "Good day! Quack-- I mean, hello!", "Yes? Your suite is at the top!", "Welcome, boss!"],
    "bell_many": ["One ding is enough, thank you!", "I'm HERE! I'm here!", "My ears are ringing!", "Is it a fire? Oh. It's you."],
    "sleep": ["Zzz...", "Zzz...", "Zzz... five more minutes...", "Zzz... one more slide, Mum...", "Zzz... quack...", "Zzz... is it breakfast yet?",
              "Zzz... my towel is a fish...", "Zzz... wheee...", "Zzz... no, that's MY ice cream..."],
    "snore": ["SNNNORK! Zzz...", "HONK-shoo... HONK-shoo...", "Zzz-SNORT! Zzz..."],
    "shh": ["Shhh!", "Who is snoring?!", "Can you hear a tractor?"],
    "poke": ["Huh? What? Zzz...", "Not now... Zzz...", "Zzz... go away, duck... zzz", "Mum? Zzz..."],
    "wake": ["What a good sleep!", "Good morning!", "I'm ready for more slides!", "That bed is a cloud!", "Where are my swim shorts?"],
    "pool": ["A pool on the ROOF!", "SPLASH!", "I can see the whole park!"],
    "bye": ["Bye-bye, hotel!", "Best nap ever!", "Back to the slides!"],
    "hit": ["Oof! Hee hee!", "Pillow fight!!", "Hey! Feathers!", "You got me!", "Hee hee hee!"],
    "throw": ["Take that!", "My turn!", "Here comes one!", "Pillow fight!!"],
    "order": ["Quack! Room service is on its way!", "Quack quack! Coming right up!"],
    "serve": ["Room service! Quack!", "Quack! Careful, it's hot!", "Your order, boss. Quack!"],
    "maid": ["Quack. What a mess.", "Tuck, tuck, quack!", "Who left a teddy here?"],
}

W, D = 17, 15
STOREY = 4
WHITE, QUARTZ = "minecraft:white_concrete", "minecraft:smooth_quartz"
RAIL, PLANKS, GLOW = "minecraft:pale_oak_fence", "minecraft:birch_planks", "minecraft:ochre_froglight"
SIGN = facing(SIGN_ID, "-z")
FLOWERS = leaves("minecraft:azalea_leaves_flowered")
GOLD = "minecraft:gold_block"


def con(c):
    return f"minecraft:{c}_concrete"


def wool(c):
    return f"minecraft:{c}_wool"


def glass(c):
    return f"minecraft:{c}_stained_glass"


STYLE = {
    1: {"post": con("light_blue"), "band": con("light_blue"), "wall": WHITE, "awning": (wool("light_blue"), wool("white")), "glass": glass("light_blue"), "carpet": "minecraft:light_blue_carpet",
        "letters": con("red"), "dome": con("light_blue"), "tip": con("yellow"), "tile": con("light_blue")},
    2: {"post": con("cyan"), "band": con("blue"), "wall": WHITE, "awning": (wool("cyan"), wool("white")), "glass": glass("light_blue"), "carpet": "minecraft:cyan_carpet",
        "letters": con("yellow"), "dome": con("blue"), "tip": con("white"), "tile": con("cyan")},
    3: {"post": con("purple"), "band": GOLD, "wall": QUARTZ, "awning": (wool("purple"), wool("yellow")), "glass": glass("light_blue"), "carpet": "minecraft:purple_carpet",
        "letters": GOLD, "dome": con("purple"), "tip": GOLD, "tile": con("magenta")},
}
FLOORS = {1: 2, 2: 4, 3: 5}                       # bedroom storeys
ROOM_X = (1, 5, 9, 13)                            # the front rooms' first columns (three wide)
UP_X, DOWN_X, LIFT_Z = 2.0, 15.0, 12.2            # where guests stand in the lifts
GO_Z, BACK_Z = 8.55, 9.45                         # the two sides of the corridor
DESKS = (6.5, 8.5, 10.5)                          # x of the reception's three places
DESK_Z = 8.3                                      # where the first of a queue stands
DUCK_HOME = (12.0, 1, 8.7)


def slabs(level):
    """y of every storey's floor, the lobby's (0) first."""
    return [0] + [1 + STOREY * (i + 1) for i in range(FLOORS[level])]


def roof_of(level):
    return 1 + STOREY * (FLOORS[level] + 1)


# ---------------------------------------------------------------- pictures in blocks (they read from the front, where x runs to the left)
LETTERS = {"H": ["#.#", "#.#", "###", "#.#", "#.#"], "O": ["###", "#.#", "#.#", "#.#", "###"], "T": ["###", ".#.", ".#.", ".#.", ".#."],
           "E": ["##", "#.", "##", "#.", "##"], "L": ["#.", "#.", "#.", "#.", "##"]}


def art(rows, palette, left, top, z0, z1):
    """A pixel picture standing up, seen from the front: its left edge at x `left` (from the front), its top row at y `top`."""
    out = []
    for j, row in enumerate(rows):
        i = 0
        while i < len(row):
            n = i
            while n < len(row) and row[n] == row[i]:
                n += 1
            if row[i] in palette:
                out.append((palette[row[i]], left - (n - 1), top - j, z0, left - i, top - j, z1))
            i = n
    return out


def hotel_word(y, z, block):
    rows = [".".join(LETTERS[c][j] for c in "HOTEL") for j in range(5)]
    assert len(rows[0]) == W
    return art(rows, {"#": block}, W - 1, y + 4, z, z)


def blob(block, cx, cy, cz, rx, ry, rz, low=-999):
    """A round shape, as rows of blocks (its middle and its radii in blocks)."""
    out = []
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for z in range(int(cz - rz) - 1, int(cz + rz) + 2):
            k = 1 - ((y + .5 - cy) / ry) ** 2 - ((z + .5 - cz) / rz) ** 2
            if k <= 0 or y < low:
                continue
            xs = [x for x in range(int(cx - rx) - 1, int(cx + rx) + 2) if abs(x + .5 - cx) <= rx * k ** .5]
            if xs:
                out.append((block, xs[0], y, z, xs[-1], y, z))
    return out


def big_duck(y):
    """A rubber duck as wide as the roof, looking to the right as you stand in front of it."""
    yel, o, k = con("yellow"), con("orange"), "minecraft:black_concrete"
    return [*blob(yel, 9, y + 2.2, 7.5, 5.6, 3.6, 3.4, low=y), *blob(yel, 5.6, y + 7.2, 7.5, 3.1, 3.1, 2.9),
            (yel, 13, y + 4, 6, 14, y + 5, 8), (yel, 14, y + 6, 7, 14, y + 6, 7),
            (o, 1, y + 6, 6, 2, y + 6, 8), (o, 1, y + 7, 7, 2, y + 7, 7),
            (k, 4, y + 8, 4, 4, y + 8, 4), (k, 4, y + 8, 10, 4, y + 8, 10)]


WAVE = [
    "......wwwwww.....",
    "....wwbbbbbbww...",
    "...wbbBBBBBBbbw..",
    "..wbBBwwwBBBBbbw.",
    "..wBw....wBBBBbw.",
    "..ww......wBBBBbw",
    "...w......wBBBBbw",
    "..........wBBBBBb",
    "w........wbBBBBBb",
    "bww....wwbBBBBBBb",
    "BBbwwwwbbBBBBBBBB",
]


def big_wave(y):
    pal = {"w": wool("white"), "b": con("light_blue"), "B": con("blue")}
    out = art(WAVE, pal, W - 1, y + len(WAVE) - 1, 6, 8)
    # a little duck surfs on it
    yel = con("yellow")
    t = y + len(WAVE)
    return out + [(con("red"), 6, t - 2, 6, 11, t - 2, 8), (yel, 7, t - 1, 6, 10, t, 8), (yel, 7, t + 1, 6, 8, t + 2, 8), (con("orange"), 6, t + 1, 7, 6, t + 1, 7),
                  ("minecraft:black_concrete", 7, t + 2, 6, 7, t + 2, 6), ("minecraft:black_concrete", 7, t + 2, 8, 7, t + 2, 8), (yel, 11, t, 7, 11, t + 1, 7)]


def dome(st, x0, y):
    """The top of a lift: a little round roof, x0 .. x0+3."""
    return [(st["dome"], x0, y, 10, x0 + 3, y, 14), (st["dome"], x0 + 1, y + 1, 11, x0 + 2, y + 1, 13), (st["tip"], x0 + 1, y + 2, 12, x0 + 2, y + 2, 12)]


# ---------------------------------------------------------------- the storeys
def lift_walls(st, y0, y1):
    """The two lifts from y0 to y1: glass on the outside of the house, at the back and toward the back rooms."""
    out = []
    for out_x, in_x in ((0, 3), (16, 13)):
        out += [(st["glass"], out_x, y0, 11, out_x, y1, 13), (st["glass"], in_x, y0, 11, in_x, y1, 13), (st["post"], out_x, y0, 14, out_x, y1, 14), (st["post"], out_x, y0, 10, out_x, y1, 10),
                (st["post"], in_x, y0, 10, in_x, y1, 10), (st["post"], in_x, y0, 14, in_x, y1, 14)]
    return out + [(st["glass"], 1, y0, 14, 2, y1, 14), (st["glass"], 14, y0, 14, 15, y1, 14)]


SHAFTS = [(AIR, 1, 11, 2, 13), (AIR, 14, 11, 15, 13)]


def shaft(y0, y1):
    return [(AIR, x0, y0, z0, x1, y1, z1) for _, x0, z0, x1, z1 in SHAFTS]


def lobby(level):
    st = STYLE[level]
    out = [
        ("minecraft:grass_block", 0, 0, 0, 16, 0, 1), (QUARTZ, 6, 0, 0, 10, 0, 1), (st["tile"], 7, 0, 0, 9, 0, 1),
        (QUARTZ, 0, 0, 2, 16, 0, 14),
        *[(st["tile"], x, 0, z, x, 0, z) for x in range(1, 16) for z in range(3, 11) if (x + z) % 2],
        # walls
        *[(st["post"], x, 1, 2, x, 4, 2) for x in (0, 6, 10, 16)],
        (glass("light_blue"), 1, 1, 2, 5, 3, 2), (glass("light_blue"), 11, 1, 2, 15, 3, 2), *[(st["wall"], x, 1, 2, x, 3, 2) for x in (3, 13)],
        (st["wall"], 1, 4, 2, 15, 4, 2), (GLOW, 7, 4, 2, 9, 4, 2),
        *[(st["wall"], x, 1, 3, x, 4, 9) for x in (0, 16)], *[(glass("light_blue"), x, 1, 4, x, 3, 8) for x in (0, 16)], *[(st["wall"], x, 1, 6, x, 3, 6) for x in (0, 16)],
        (st["wall"], 4, 1, 14, 12, 4, 14), (glass("light_blue"), 5, 2, 14, 11, 3, 14),
        *lift_walls(st, 1, 4),
        ("minecraft:sea_lantern", 1, 0, 11, 2, 0, 13), ("minecraft:sea_lantern", 14, 0, 11, 15, 0, 13),
        # the awning over the door
        *striped(*st["awning"], 4, 12, 4, 0, 1), (RAIL, 4, 1, 0, 4, 3, 0), (RAIL, 12, 1, 0, 12, 3, 0),
        *[(FLOWERS, x0, 1, 0, x1, 1, 1) for x0, x1 in ((0, 3), (13, 16))],
        (SIGN, 5, 1, 0, 5, 1, 0),
        # the reception
        *[(facing(M.BELL if x == 8 else M.DESK, "-z"), x, 1, 9, x, 1, 9) for x in range(6, 11)],
        (st["post"], 5, 1, 12, 11, 4, 12), (st["wall"], 6, 1, 12, 10, 3, 12), (facing(M.KEYS, "-z"), 7, 2, 11, 7, 2, 11), (facing(M.KEYS, "-z"), 9, 2, 11, 9, 2, 11),
        (facing(M.KEYS, "-z"), 6, 2, 11, 6, 2, 11), (facing(M.KEYS, "-z"), 10, 2, 11, 10, 2, 11),
        (sign("-z", "\u00a7lRECEPTION\u00a7r\nRing the bell!\n\u00a7oDing!"), 8, 3, 11, 8, 3, 11),
        (sign("-z", "\u00a7lUP\u00a7r\nBubble lift:\nwalk out at\nyour floor"), 4, 2, 9, 4, 2, 9), (sign("-z", "\u00a7lDOWN\u00a7r\nFloat down\nlike a feather"), 12, 2, 9, 12, 2, 9),
        (st["wall"], 4, 1, 10, 4, 4, 10), (st["wall"], 12, 1, 10, 12, 4, 10),
        # sofas, plants, suitcases, pillows
        *[(stairs("minecraft:cherry_stairs", "-x"), 1, 1, z, 1, 1, z) for z in (4, 5, 6)], ("minecraft:pink_carpet", 2, 1, 4, 3, 1, 6),
        (FLOWERS, 1, 1, 3, 1, 1, 3), (leaves("minecraft:oak_leaves"), 1, 2, 3, 1, 2, 3), (FLOWERS, 13, 1, 3, 13, 1, 3),
        (facing(M.LUGGAGE, "-z"), 12, 1, 6, 12, 1, 6), (M.PILLOWS, 5, 1, 9, 5, 1, 9),
        *[(lantern(True), x, 4, z, x, 4, z) for x, z in ((3, 5), (8, 5), (13, 5), (8, 8))],
    ]
    if level == 3:
        out += [*[(GOLD, x, 4, 2, x, 4, 2) for x in (0, 6, 10, 16)], *[("minecraft:red_carpet", x, 1, z, x, 1, z) for x in (8,) for z in range(0, 8)]]
    return out


def bed(x, y, z, colour):
    """A tidy bed: its foot on (x, y, z), its head one square further back."""
    return [(facing(M.bed_id("foot", colour, "tidy"), "-z"), x, y, z, x, y, z), (facing(M.bed_id("head", colour, "tidy"), "-z"), x, y, z + 1, x, y, z + 1)]


def storey(level, n, beds, extras, suite):
    """Bedroom storey n (1 = the first over the lobby). Fills in beds and extras; -> its blocks."""
    st, s = STYLE[level], slabs(level)[n]
    a, c = s + 1, s + 3                                           # the first and the last block of air
    top = n == FLOORS[level]
    # which of the front rooms are the player's suite (the top floor's right half as you come in, and all of it in the best hotel)
    mine = () if not top else (1, 5, 9, 13) if level == 3 else (9, 13)
    out = [
        (st["wall"], 0, s, 0, 16, s, 14), (PLANKS, 1, s, 3, 15, s, 13), (st["band"], 0, s, 0, 16, s, 0), (st["band"], 0, s, 2, 0, s, 9), (st["band"], 16, s, 2, 16, s, 9), (st["band"], 4, s, 14, 12, s, 14),
        # the balcony
        (RAIL, 0, a, 0, 16, a, 0), (RAIL, 0, a, 1, 0, a, 1), (RAIL, 16, a, 1, 16, a, 1),
        # the front wall, a glass door to the balcony in the middle of every room
        (st["wall"], 0, a, 2, 16, c, 2),
        # the side walls and the back wall
        *[(st["wall"], x, a, 3, x, c, 9) for x in (0, 16)], *[(glass("light_blue"), x, a + 1, 4, x, a + 1, 5) for x in (0, 16)], *[(glass("light_blue"), x, a, 8, x, c, 9) for x in (0, 16)],
        (st["wall"], 4, a, 14, 12, c, 14), (glass("light_blue"), 5, a + 1, 14, 6, a + 1, 14), (glass("light_blue"), 10, a + 1, 14, 11, a + 1, 14),
        # the walls inside
        (WHITE, 1, a, 7, 15, c, 7), (WHITE, 4, a, 10, 12, c, 10), (WHITE, 8, a, 11, 8, c, 13),
        *lift_walls(st, s, c), *shaft(s, c), (AIR, 1, a, 10, 2, c, 10), (AIR, 14, a, 10, 15, c, 10),
        (st["carpet"], 1, a, 8, 15, a, 9),
        *[(lantern(True), x, c, 8, x, c, 8) for x in (5, 11)],
    ]
    for x in (0, 4, 8, 12, 16):
        out.append((st["post"], x, a, 2, x, c, 2))
    for i, x in enumerate(ROOM_X):
        out += [(glass("light_blue"), x, a, 2, x + 2, a + 1, 2), (AIR, x + 1, a, 2, x + 1, a + 1, 2), (GLOW, x + 1, c, 2, x + 1, c, 2)]
        if x > 1 and not (x in mine and x - 4 in mine):
            out.append((WHITE, x - 1, a, 3, x - 1, c, 6))
        if x in mine:
            continue
        colour = M.BED_COLOURS[(i + n) % 2]
        out += [*bed(x, a, 5, colour), (facing(M.LAMP, "-z"), x + 1, a, 6, x + 1, a, 6), (f"minecraft:{'light_blue' if colour == 'blue' else 'pink'}_carpet", x + 1, a, 4, x + 2, a, 5),
                (AIR, x + 2, a, 7, x + 2, a + 1, 7), (sign("+z", f"\u00a7l{n}0{i + 1}"), x + 1, a + 1, 8, x + 1, a + 1, 8)]
        beds.append({"at": [x, a, 5], "colour": colour, "way": [[x + 2.5, 5.4], [x + 1.6, 5.4]], "door": x + 2.5, "back": False})
    # the two back rooms: two beds each
    for j, (x0, door) in enumerate(((4, 6), (9, 10))):
        colour = M.BED_COLOURS[(j + n) % 2]
        far = x0 + 3
        out += [*bed(x0, a, 12, colour), *bed(far, a, 12, M.BED_COLOURS[(j + n + 1) % 2]), (AIR, door, a, 10, door, a + 1, 10),
                (f"minecraft:{'light_blue' if colour == 'blue' else 'pink'}_carpet", x0 + 1, a, 11, x0 + 2, a, 12), (facing(M.LAMP, "-z"), x0 + (2 if door == x0 + 1 else 1), a, 13, x0 + (2 if door == x0 + 1 else 1), a, 13),
                (sign("-z", f"\u00a7l{n}0{j + 5}"), door + (1 if j else -1), a + 1, 9, door + (1 if j else -1), a + 1, 9)]
        for x, side, col in ((x0, x0 + 1.4, colour), (far, far - .4, M.BED_COLOURS[(j + n + 1) % 2])):
            beds.append({"at": [x, a, 12], "colour": col, "way": [[door + .5, 11.5], [side, 12.4]], "door": door + .5, "back": True})
    if mine:
        out += suite_blocks(level, a, mine[0], extras, suite)
    return out


def suite_blocks(level, a, x0, extras, suite):
    """The player's own rooms: x0 .. 15, a real bed for two, the duck telephone, pillows, a table by the window."""
    c = a + 2
    door = 12 if x0 == 9 else 8
    rug = "minecraft:yellow_carpet" if level < 3 else "minecraft:magenta_carpet"
    out = [
        (rug, x0 + 1, a, 4, 13, a, 5), (M.PILLOWS, x0, a, 6, x0, a, 6),
        (facing(M.PHONE, "-z"), 13, a, 6, 13, a, 6), (facing(M.LAMP, "+x"), 15, a, 3, 15, a, 3),
        ("minecraft:cherry_planks", x0 + 1, a, 3, x0 + 1, a, 3), (stairs("minecraft:cherry_stairs", "-x"), x0, a, 3, x0, a, 3),
        ("minecraft:flower_pot", x0 + 1, a + 1, 3, x0 + 1, a + 1, 3),
        (sign("+z", "\u00a7lYOUR SUITE\u00a7r\nOnly for\nthe boss!"), door + 1, a + 1, 8, door + 1, a + 1, 8),
        (AIR, door, a, 7, door, a + 1, 7),
        (lantern(True), 12, c, 4, 12, c, 4),
    ]
    if level == 3:                                                 # a sitting room and an aquarium
        out += [*[(stairs("minecraft:cherry_stairs", "-x"), 1, a, z, 1, a, z) for z in (4, 5)], (lantern(True), 4, c, 4, 4, c, 4),
                (con("purple"), 3, a, 5, 7, a, 6), (con("purple"), 3, c, 5, 7, c, 6), (glass("light_blue"), 3, a + 1, 5, 7, a + 1, 6), (WATER, 4, a + 1, 6, 6, a + 1, 6)]
    extras += [{"k": "bed", "at": [14, a, 5]}, {"k": "bed", "at": [15, a, 5]}, {"k": "door", "at": [door, a, 7]}]
    suite.update({"y": a, "x0": x0, "door": door, "phone": [13, a, 6], "serve": [13.5, a, 4.6], "from": [door + .5, a, GO_Z]})
    return out


def roof(level):
    """What is on top. -> (blocks, how high, the rooftop pool or None)"""
    st, r = STYLE[level], roof_of(level)
    out = [(st["wall"], 0, r, 2, 16, r, 14), (st["band"], 4, r, 14, 12, r, 14), *striped(*st["awning"], 0, 16, r, 0, 1), (st["band"], 0, r, 2, 16, r, 2), (st["band"], 0, r, 2, 0, r, 14), (st["band"], 16, r, 2, 16, r, 14)]
    if level < 3:
        out += [(st["band"], 0, r + 1, 2, 16, r + 1, 2), *hotel_word(r + 2, 2, st["letters"]), *dome(st, 0, r + 1), *dome(st, 13, r + 1), ("minecraft:sea_lantern", 1, r, 12, 2, r, 12), ("minecraft:sea_lantern", 14, r, 12, 15, r, 12)]
        if level == 1:
            return out + big_duck(r + 1), r + 11, None
        return out + big_wave(r + 1), r + 1 + len(WAVE) + 3, None
    d = r + 2                                                      # the deck's top layer
    out += [
        (st["post"], 0, r + 1, 2, 16, r + 1, 14), (QUARTZ, 0, d, 2, 16, d, 14), (st["post"], 0, d, 2, 16, d, 2),
        (con("light_blue"), 4, r, 5, 12, r, 12), (con("cyan"), 4, r + 1, 5, 12, r + 1, 12), (con("light_blue"), 3, d, 4, 13, d, 9), (con("light_blue"), 4, d, 4, 12, d, 13),
        (WATER, 4, r + 1, 5, 12, d, 12),
        *[("minecraft:sea_lantern", x, r, z, x, r, z) for x in (5, 8, 11) for z in (6, 10)],
        *lift_walls(st, r, d + 3), *shaft(r, d + 3), (AIR, 1, d + 1, 10, 2, d + 3, 10), (AIR, 14, d + 1, 10, 15, d + 3, 10),
        *dome(st, 0, d + 4), *dome(st, 13, d + 4), ("minecraft:sea_lantern", 1, d + 4, 12, 2, d + 4, 12), ("minecraft:sea_lantern", 14, d + 4, 12, 15, d + 4, 12),
        (st["post"], 0, d + 1, 2, 16, d + 1, 2), *hotel_word(d + 2, 2, st["letters"]),
        # flags on the towers
        *[b for x in (1, 14) for b in ((GOLD, x, d + 7, 12, x, d + 7, 12), (RAIL, x, d + 8, 12, x, d + 10, 12), (wool("yellow"), x + 1, d + 10, 12, x + 2, d + 10, 12), (wool("purple"), x + 1, d + 9, 12, x + 1, d + 9, 12))],
        (RAIL, 0, d + 1, 3, 0, d + 1, 9), (RAIL, 16, d + 1, 3, 16, d + 1, 9), (RAIL, 4, d + 1, 14, 12, d + 1, 14),
        # sun beds under a parasol, on both sides
        *[(stairs("minecraft:quartz_stairs", "-x"), 1, d + 1, z, 1, d + 1, z) for z in (4, 6)], *[(stairs("minecraft:quartz_stairs", "+x"), 15, d + 1, z, 15, d + 1, z) for z in (4, 6)],
        *[b for x in (1, 15) for b in ((RAIL, x, d + 1, 5, x, d + 2, 5), (wool("purple"), max(0, x - 1), d + 3, 4, min(16, x + 1), d + 3, 6), (wool("yellow"), x, d + 3, 5, x, d + 3, 5))],
        # the duck that lives in the pool, with a crown
        *[(con("yellow"), *b) for b in ((6, d + 1, 10, 10, d + 2, 12), (6, d + 3, 10, 8, d + 5, 12), (11, d + 2, 11, 11, d + 3, 11))], (con("orange"), 5, d + 4, 11, 5, d + 4, 11),
        ("minecraft:black_concrete", 6, d + 5, 10, 6, d + 5, 10), (GOLD, 6, d + 6, 10, 8, d + 6, 12), (AIR, 7, d + 6, 11, 7, d + 6, 11), *[(GOLD, x, d + 7, z, x, d + 7, z) for x in (6, 8) for z in (10, 12)],
    ]
    pool = {"deck": d + 1, "swim": d + M.SWIM_Y, "spots": [[5.0, 6.2], [7.2, 7.6], [9.4, 6.0], [11.2, 7.8], [8.2, 5.8], [12.0, 9.6]], "edge": [3.4, 8.6]}
    return out, d + 10, pool


def make(level):
    key = f"hotel{level}"
    n = LEVELS[key]
    beds, extras, suite = [], [], {}
    blocks_ = lobby(level)
    for f in range(1, FLOORS[level] + 1):
        blocks_ += storey(level, f, beds, extras, suite)
    top, high, pool = roof(level)
    # (one storey's floor is the next one's ceiling: every slab was put down after the walls under it)
    blocks_ += top
    names = {1: "Splash Hotel", 2: "Wave Hotel", 3: "Royal Splash Resort"}
    says = {
        1: "A real hotel with a giant rubber duck on the roof! Guests sleep in little rooms and wake up wanting more rides. You have your own suite at the top, with a real bed. Take the bubble lift! "
           "Later you can make it taller; it needs no more ground.",
        2: "Four floors of rooms under a giant wave, and a duck that surfs on it. Lots more beds, and your suite is higher up.",
        3: "The grandest hotel of all: gold and purple, five floors, a whole top floor just for you, and a swimming pool on the ROOF!",
    }
    y1 = 1
    hotel = {"level": level, "slabs": slabs(level), "roof": roof_of(level), "beds": beds, "extras": extras, "suite": suite, "desks": list(DESKS), "desk_z": DESK_Z,
             "bell": [8, y1, 9], "duck": list(DUCK_HOME), "up": [UP_X, LIFT_Z], "down": [DOWN_X, LIFT_Z], "lanes": [GO_Z, BACK_Z], **({"pool": pool} if pool else {})}
    return thing(
        key, names[level], "hotel" if level == 1 else "start", n.get("price", 0), (W, D), blocks_, says[level], icon=ICONS[key](), brain="hotel", high=high, stars=n.get("stars", 0),
        ticket=n["ticket"], fun=n["fun"], cap=n["cap"], time=SLEEP, mobs=[staff(8.5, 10.6)], HOTEL=hotel,
        **({"up": {"key": f"hotel{level + 1}", "price": n["up"]}} if "up" in n else {}))


# ---------------------------------------------------------------- kit pictures
PAL = {"w": "fbfbf4", "b": "6fc8ff", "B": "2f7fd0", "Y": "ffd23f", "O": "ff8a1f", "K": "23232b", "L": "fff2a8", "P": "7a2aac", "p": "b07ae8", "G": "ffcf2e", "d": "8a5230", "C": "23a8c0"}


def icon1():
    return outline(grid([
        "......YYY.......", ".....YYKYO......", ".....YYYYOO..Y..", "......YYYYYYYY..", "......YYYYYYY...", "..bbbbbbbbbbbb..", "..wwwwwwwwwwww..", "..wLLwLLwLLwLw..",
        "..wLLwLLwLLwLw..", "..bbbbbbbbbbbb..", "..wLLwLLwLLwLw..", "..wLLwLLwLLwLw..", "..BwBwBwBwBwBw..", "..wwwwwddwwwww..", "..wwwwwddwwwww..", "................"], PAL))


def icon2():
    return outline(grid([
        "....wwwww.......", "...wbbbbbww.....", "..wbBBBBBbbw....", "..wBBwwwBBBbw...", "..wBw...wBBBbw..", "...w....wBBBBbw.", "..wwwwwwwBBBBBb.", "..CCCCCCCCCCCC..",
        "..wLLwLLwLLwLw..", "..CCCCCCCCCCCC..", "..wLLwLLwLLwLw..", "..CCCCCCCCCCCC..", "..CwCwCwCwCwCw..", "..wwwwwddwwwww..", "..wwwwwddwwwww..", "................"], PAL))


def icon3():
    return outline(grid([
        "..G..........G..", ".PPP.G.GG.G.PPP.", ".PPP.GGGGGG.PPP.", ".wbw.bbbbbb.wbw.", ".GGGGGGGGGGGGGG.", ".wLLwLLwwLLwLLw.", ".PPPPPPPPPPPPPP.", ".wLLwLLwwLLwLLw.",
        ".GGGGGGGGGGGGGG.", ".wLLwLLwwLLwLLw.", ".PPPPPPPPPPPPPP.", ".wLLwLLwwLLwLLw.", ".PwPwPwPwPwPwPw.", ".wwwwwwddwwwwww.", ".wwwwwwddwwwwww.", "................"], PAL))


ICONS = {"hotel1": icon1, "hotel2": icon2, "hotel3": icon3}
M.SWIM_Y = 0.25          # (a swimmer's own height in the top layer of water, as in things/pools.py)
THINGS = [make(1), make(2), make(3)]
THING = {t["key"]: t for t in THINGS}


# ---------------------------------------------------------------- checks
OPEN = ("carpet", "_sign", "lantern", "flower_pot", "ride_sign", "air", "water", "hotel_keys")


def cells(t):
    out = {}
    for b, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    out[(x, y, z)] = b if isinstance(b, str) else b["id"]
    return out


def is_open(name):
    return any(name.endswith(o) or name == o for o in OPEN) and not name.endswith("sea_lantern")


def reach(t):
    """Every square a player can stand in, walking from the entrance (one block up or down, the lifts too)."""
    c, h = cells(t), t["HOTEL"]
    free = lambda x, y, z: is_open(c.get((x, y, z), "minecraft:air"))
    soft = lambda x, y, z: free(x, y, z) or "hotel_bed" in c.get((x, y, z), "")
    inside = lambda x, z: 0 <= x < W and 0 <= z < D
    lift = lambda x, z: (1 <= x <= 2 or 14 <= x <= 15) and 11 <= z <= 13
    todo, seen = [(8, 1, 0)], {(8, 1, 0)}
    while todo:
        x, y, z = todo.pop()
        nxt = [(x + a, y + d, z + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) for d in (0, 1, -1)]
        if lift(x, z):
            nxt += [(x, y + 1, z), (x, y - 1, z)]
        for p in nxt:
            px, py, pz = p
            if p in seen or not inside(px, pz) or py < 1 or not (soft(*p) and free(px, py + 1, pz)):
                continue
            if not lift(px, pz) and is_open(c.get((px, py - 1, pz), "minecraft:air")) and c.get((px, py - 1, pz)) != WATER and "hotel_bed" not in c.get((px, py - 1, pz), ""):
                continue
            seen.add(p)
            todo.append(p)
    return seen, h


def check():
    """The house can be used: every bed, the suite, the balconies and the pool can be reached; nobody walks through a wall."""
    for t in THINGS:
        c, h = cells(t), t["HOTEL"]
        seen, _ = reach(t)
        assert t["cap"] <= len(h["beds"]), t["key"]
        at = lambda x, y, z: c.get((int(x), int(y), int(z)), "minecraft:air")
        for b in h["beds"]:
            x, y, z = b["at"]
            assert "bed_foot" in at(x, y, z) and "bed_head" in at(x, y, z + 1), (t["key"], b, at(x, y, z), at(x, y, z + 1))
            assert any((x + dx, y, z) in seen for dx in (-1, 1)), (t["key"], "nobody can walk to the bed", b)
            lane = h["lanes"][0]
            pts = [(UP_X, LIFT_Z), (UP_X, lane), (b["door"], lane), *map(tuple, b["way"])]
            back = [tuple(b["way"][0]), (b["door"], h["lanes"][1]), (DOWN_X, h["lanes"][1]), (DOWN_X, LIFT_Z)]
            for line in (pts, back):
                for (ax, az), (bx, bz) in zip(line, line[1:]):
                    for i in range(41):
                        px, pz = ax + (bx - ax) * i / 40, az + (bz - az) * i / 40
                        for py in (y, y + 1):
                            n = at(px, py, pz)
                            assert is_open(n) or "bed" in n, (t["key"], "a guest walks through", n, (px, py, pz), b)
        for e in h["extras"]:
            x, y, z = e["at"]
            spots = [(x, y, z), (x, y, z + 1)] if e["k"] == "bed" else [(x, y, z), (x, y + 1, z)]
            assert all(at(*p) == "minecraft:air" for p in spots), (t["key"], e, [at(*p) for p in spots])
            assert not is_open(at(x, y - 1, z)), (t["key"], e, "stands on nothing")
        s = h["suite"]
        assert (s["door"], s["y"], 6) in seen and (14, s["y"], 4) in seen, (t["key"], "the suite can't be reached")
        for sl in h["slabs"][1:]:
            for x in (1, 5, 9, 13):
                assert (x + 1, sl + 1, 1) in seen, (t["key"], "no way to the balcony", sl, x)
                assert (x + 1, sl + 1, 4) in seen, (t["key"], "no way to the room", sl, x)
        if "pool" in h:
            assert (2, h["pool"]["deck"], 8) in seen and (8, h["pool"]["deck"], 4) in seen, "no way to the pool"
            for x, z in h["pool"]["spots"]:
                assert at(x, h["pool"]["deck"] - 1, z) == WATER and at(x, h["pool"]["deck"], z) == "minecraft:air", (x, z)
            # the water stays where it is: a wall or water on every side and under it
            for (x, y, z), n in c.items():
                if n == WATER:
                    for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y - 1, z)):
                        assert c.get(q, "minecraft:air") == WATER or not is_open(c.get(q, "minecraft:air")), (t["key"], "water runs out at", q)


def table_js():
    return ("// MADE BY tools/make_park.py from tools/park/things/hotel.py - change it there, not here.\n"
            f"export const GO = {json.dumps(GO)};\nexport const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const IDS = {json.dumps({'duck': M.DUCK_ID, 'shot': M.SHOT_ID, 'pillow': M.PILLOW, 'bell': M.BELL, 'desk': M.DESK, 'keys': M.KEYS, 'phone': M.PHONE, 'lamp': M.LAMP, 'pillows': M.PILLOWS, 'luggage': M.LUGGAGE, 'bubble': M.BUBBLE, 'feather': M.FEATHER})};\n"
            f"export const TREATS = {json.dumps(M.TREATS)};\n"
            f"export const DUCK_POSES = {json.dumps(M.DUCK_POSES)};\n"
            f"export const SLEEP = {json.dumps(M.SLEEP)};\n")


def build(pack):
    check()
    M.build(pack)
