"""The Sea Garden: sea plants you plant on the sea floor, watch grow, pick, and sell at the Fish Crate.

    CROPS     every sea plant: name, where it grows, how long it takes, how much one picking gives, the price, a fact
    KELP      the game's own kelp: it grows by itself; the Fish Crate buys it (in bunches) and the Sea Garden page
              counts it
    GARDEN    the Sea Garden upgrade's levels (prices are in upgrades.py, key "garden"): how many plants the shack
              may have, and how much faster they grow
    FARM      the other numbers (how many cuttings the Seed Box hands out, what "deep" means, ...)
    STAGES    how far grown (0..1) a plant is at each of its four looks

What the plants DO is in scripts/farm.js. Change a number here, run `python tools/make_ocean.py`, deploy.
"""
import json
import math

from PIL import Image

from .common import hexc, outline, shade
from .upgrades import UPGRADES

# ================================================================ THE TABLE
# where (all must be true; every sea plant needs SALT water - a sea biome - and to be planted UNDER water on the
# sea floor, except "shore"):
#     "cold"   a cold or frozen sea          "warm"   a warm or lukewarm sea (or mangroves)
#     "deep"   at least FARM["deep"] blocks of water above it (the plant's own block counts)
#     "tall"   room to grow tall: at least FARM["tall"] blocks of water from the floor up (Giant Kelp)
#     "shore"  NOT under water: on sand, gravel, dirt or mud at the water's edge (sea water right next to it)
# likes: "warm" or "cold" - grows FARM["likes"] times faster in that kind of sea (it still grows anywhere else)
# grow:  minutes from a new cutting to ripe (a picked plant grows back from its second look: 3/4 of that)
# crop:  (fewest, most) picked each time;  price: Sand Dollars each at the Fish Crate (the Market Stall adds its bonus)
# food:  how much it fills you up if you eat it (0 = you can't)
# stand: the Sea Garden level whose Seed Box (at the Tool Stand) has its cuttings
# look:  which picture to draw (draw_* below) and its colours
CROPS = [
    dict(key="seaweed", name="Seaweed", cutting="Seaweed Cutting", where=[], likes=None, grow=5, crop=(2, 4), price=1,
         food=1, stand=1, look=("wrack", dict(body="8a7a2e", dark="5e521c", float="c2ac4a", tip="d0a33a")),
         fact="Seaweed has no roots: it holds on to rocks with a 'holdfast', like a little hand. Some kinds have air "
              "bubbles that make them float up towards the sunlight."),
    dict(key="sea_lettuce", name="Sea Lettuce", cutting="Sea Lettuce Cutting", where=[], likes=None, grow=6, crop=(2, 3),
         price=2, food=2, stand=1, look=("sheets", dict(body="6fd04a", dark="3f9a2a", light="b4f08a")),
         fact="Sea lettuce is so thin you can see the light through it - each leaf is only two cells thick!"),
    dict(key="sea_grapes", name="Sea Grapes", cutting="Sea Grapes Cutting", where=[], likes="warm", grow=8, crop=(2, 3),
         price=3, food=2, stand=1, look=("grapes", dict(stem="3f8a2e", bead="74d64e", shine="c9f7a8")),
         fact="Sea grapes are a seaweed covered in tiny green bubbles that pop in your mouth. People call them "
              "'green caviar'."),
    dict(key="nori", name="Nori", cutting="Nori Cutting", where=[], likes="cold", grow=8, crop=(1, 3), price=3, food=1,
         stand=1, look=("sheets", dict(body="8a2e5e", dark="5c1a3e", light="c06090")),
         fact="Nori grows as a thin red-purple seaweed. It is dried into the dark green sheets that are wrapped round "
              "sushi."),
    dict(key="giant_kelp", name="Giant Kelp", cutting="Giant Kelp Cutting", where=["tall"], likes="cold", grow=12,
         crop=(3, 5), price=2, food=1, stand=1, look=("kelp", dict(stem="7a5a1e", blade="b08a2a", dark="8a6a1a",
                                                                     float="d2b048", root="5a3d1a")),
         fact="Giant kelp can grow half a metre in a single day - it is one of the fastest-growing living things on "
              "Earth!"),
    dict(key="wakame", name="Wakame", cutting="Wakame Cutting", where=["cold"], likes=None, grow=10, crop=(2, 3), price=4,
         food=2, stand=2, look=("wakame", dict(body="6b7a2a", dark="44521a", rib="a8a84a", frill="85943a")),
         fact="Wakame is the soft, silky seaweed in miso soup. People in Japan and Korea have eaten it for more than a "
              "thousand years."),
    dict(key="dulse", name="Dulse", cutting="Dulse Cutting", where=["deep"], likes=None, grow=10, crop=(2, 3), price=4,
         food=2, stand=2, look=("forked", dict(body="b0343e", dark="7a1f2a", light="de6a6a")),
         fact="Red seaweeds like dulse can grow deeper than green ones, because red catches the blue light that "
              "reaches deep down. Fried dulse tastes a bit like bacon!"),
    dict(key="mermaids_wineglass", name="Mermaid's Wineglass", cutting="Mermaid's Wineglass Cutting", where=["warm"],
         likes=None, grow=12, crop=(1, 2), price=6, food=0, stand=2,
         look=("wineglass", dict(stem="d8ecc8", cap="8fd06a", rib="5fa040", dark="9cc08a")),
         fact="Each mermaid's wineglass is just ONE giant cell, shaped like a tiny umbrella - one of the biggest "
              "single cells in the world."),
    dict(key="sea_beans", name="Sea Beans", cutting="Sea Bean Sprout", where=["shore"], likes=None, grow=9, crop=(2, 4),
         price=3, food=2, stand=2, look=("beans", dict(body="5aa83a", dark="3a7a24", joint="2c5e1a", tip="c0504a")),
         fact="Sea beans (samphire) grow on salty beaches and marshes. They taste salty, and people call them "
              "'sea asparagus'."),
]

# The game's own kelp: you plant it under water and it grows tall by itself. The Fish Crate buys it `per` at a
# time for `price` (wild kelp forests are huge: a whole Sand Dollar for one would beat fishing).
KELP = dict(key="kelp", name="Kelp", item="minecraft:kelp", price=1, per=4,
            fact="Sea otters wrap themselves in kelp when they sleep, so they don't drift away!")

# The Sea Garden upgrade, level by level (level 0 = not bought). plants: how many sea plants the shack may have
# planted at once. speed: how much faster every plant grows. (The Seed Box's crops come from CROPS "stand".)
GARDEN = [
    dict(plants=0, speed=1.0),
    dict(plants=8, speed=1.0),
    dict(plants=16, speed=1.0),
    dict(plants=24, speed=1.25),
]

FARM = {
    "cuttings": 4,        # the Seed Box gives you up to this many cuttings of a kind (free; take more when they run out)
    "deep": 6,            # "deep": blocks of water above a plant (counting its own)
    "tall": 4,            # "tall" (Giant Kelp): blocks of water from the floor up; it grows to this height
    "likes": 1.5,         # a plant in the sea it likes grows this much faster
    "new_bonus": 5,       # Sand Dollars the first time you pick each kind (like a new fish)
    "check": [40, 60],    # ticks between a plant checking how grown it is (only changes its look)
}

# Wild sea gardens (scripts/wildgarden.js): little old garden plots on the sea floor, out in the sea, where some sea
# plants already grow. Anybody may pick them (no Sea Garden needed); they are NOT part of anybody's garden (no cap, no
# saved record): a wild plant is the same block with the state ocean:wild, and grows by chance on its block tick
# while its chunk is loaded, like the game's own crops.
WILD = {
    "chance": 0.04,       # about 1 sea chunk in 25 is looked at for a garden (decided by the chunk's place: a hash)
    "depth": [4, 22],     # blocks of water above the floor where a garden may be (the open sea is much deeper)
    "bumpy": 2,           # the floor in the plot may go up and down this much (blocks)
    "shack": 40,          # no garden this close to the Fishing Shack (blocks)
    "ripe": 0.7,          # how many of its plants are ripe when it is found (at least half)
    "regrow": [4, 6],     # minutes (while loaded) a picked wild plant takes to be ripe again: quickest kind .. slowest
    "remember": 100,      # the world remembers where the last this-many gardens are ("where is the nearest one?")
    "seas": {             # the kinds a garden may have, by the sea it is in (2 or 3 kinds per garden)
        "warm": ["mermaids_wineglass", "sea_grapes", "sea_lettuce"],
        "cold": ["wakame", "nori", "giant_kelp"],
        "any": ["seaweed", "sea_lettuce", "sea_grapes", "nori", "giant_kelp", "dulse"],
    },
}
STAGES = [0.0, 0.25, 0.6, 1.0]     # grown (0..1) at which each look starts: new cutting, young, growing, ripe
STAGE_NAMES = ["a new cutting", "young", "growing", "ripe"]

CLEAR = (0, 0, 0, 0)
STALK = "ocean:giant_kelp_stalk"   # the tall part of Giant Kelp, above its base


def produce_id(c):
    return f"ocean:{c['key']}"


def cutting_id(c):
    return f"ocean:{c['key']}_cutting"


def block_id(c):
    return f"ocean:crop_{c['key']}"


# ================================================================ PICTURES (16 x 16, drawn by code)
class Canvas:
    def __init__(self):
        self.img = Image.new("RGBA", (16, 16), CLEAR)
        self.px = self.img.load()

    def put(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < 16 and 0 <= y < 16:
            self.px[x, y] = hexc(c) if isinstance(c, str) else c

    def blob(self, cx, cy, rx, ry, c, edge=None):
        for y in range(16):
            for x in range(16):
                d = ((x + 0.5 - cx) / max(rx, 0.1)) ** 2 + ((y + 0.5 - cy) / max(ry, 0.1)) ** 2
                if d <= 1:
                    self.put(x, y, edge if edge and d > 0.55 else c)


HEIGHTS = [4, 8, 12, 15]       # how tall (pixels) a plant is at each look


def draw_wrack(s, c):
    """Bladder wrack: olive fronds that fork, with pairs of air bubbles; ripe: swollen golden tips."""
    k = Canvas()
    h = HEIGHTS[s]
    for x0, ph, lean in ((7, 0.0, 0), (5, 1.3, -1), (10, 2.1, 1))[: 1 + min(s, 2)]:
        hh = h if x0 == 7 else h - 2
        for i in range(hh):
            y = 15 - i
            x = x0 + lean * i / 6 + 0.8 * math.sin(i * 0.45 + ph)
            k.put(x, y, c["body"])
            k.put(x + 1, y, c["dark"])
            if s >= 2 and i > 3 and i % 4 == 2:            # a pair of air bubbles
                k.put(x - 1, y, c["float"])
                k.put(x + 2, y, c["float"])
            if s >= 1 and i == hh - 3:                     # it forks near the top
                k.put(x - 1, y - 1, c["body"])
                k.put(x + 2, y - 1, c["body"])
                k.put(x - 1, y - 2, c["body"] if s < 3 else c["tip"])
                k.put(x + 2, y - 2, c["body"] if s < 3 else c["tip"])
        if s == 3:
            x = x0 + lean * hh / 6 + 0.8 * math.sin(hh * 0.45 + ph)
            k.put(x, 15 - hh, c["tip"])
            k.put(x + 1, 15 - hh, c["tip"])
    return k.img


def draw_sheets(s, c):
    """Sea lettuce / nori: thin, wavy, see-through-looking sheets that get bigger."""
    k = Canvas()
    sheets = [(8, 0, 2.2, 0.0), (5, 3, 2.0, 0.8), (11, 4, 2.0, 1.7), (7, 7, 2.4, 2.4), (10, 9, 1.8, 3.1)]
    grow = [0.45, 0.65, 0.85, 1.0][s]
    for i, (cx, lift, rx, ph) in enumerate(sheets[: 2 + s]):
        cy = 15 - (2 + lift) * grow * (1.25 if s == 3 else 1)
        ry = (3.0 + i * 0.4) * grow
        k.blob(cx, cy, rx * grow + 0.6, ry, c["body"], edge=c["light"])
        k.put(cx, cy, c["dark"])                    # a crinkle in the middle
    for y in range(15, 15 - 2 - s, -1):           # a short stalk
        k.put(8, y, c["dark"])
    return k.img


def draw_grapes(s, c):
    """Sea grapes: a runner along the floor, with little stalks covered in round green beads."""
    k = Canvas()
    for x in range(3, 14):
        k.put(x, 15, c["stem"])
    stalks = [(5, 0.0), (9, 1.0), (12, 2.0), (7, 3.0)][: 1 + s]
    for x0, ph in stalks:
        h = HEIGHTS[s] - (2 if x0 in (12, 7) else 0)
        for i in range(1, h):
            y = 15 - i
            x = x0 + 0.6 * math.sin(i * 0.5 + ph)
            k.put(x, y, c["stem"])
            if s >= 1 and i >= 2 and i % 2 == 0:
                k.put(x - 1, y, c["bead"])
                k.put(x + 1, y, c["bead"])
                if s == 3:
                    k.put(x - 1, y - 1, c["shine"])
                    k.put(x + 1, y - 1, c["bead"])
        top = 15 - h
        k.put(x0, top, c["bead"] if s else c["stem"])
        if s >= 2:
            k.put(x0 - 1, top + 1, c["shine"])
    return k.img


def draw_kelp(s, c, part="base"):
    """Giant kelp. base: the holdfast (a tangle of roots) and the start of the stem; stalk: the stem with a blade
    and an air float either side; top: the ripe crown of blades floating out."""
    k = Canvas()
    if part == "base":
        for x, y in ((5, 15), (6, 14), (7, 15), (8, 14), (9, 15), (10, 14), (6, 15), (9, 14), (8, 15), (11, 15), (4, 15)):
            k.put(x, y, c["root"])
        h = 4 if s == 0 else 16
    else:
        h = 16
    for i in range(16 - h if part == "base" else 0, 14 if part == "base" else 16):
        y = 13 - i if part == "base" else 15 - i
        if part == "base" and s == 0:
            y = 13 - (i - (16 - h))
        x = 8 + 0.6 * math.sin(i * 0.4)
        k.put(x, y, c["stem"])
    if part == "base" and s == 0:
        for y in range(10, 13):
            k.put(9, y, c["blade"])
        return k.img
    rows = range(2, 15, 4) if part != "top" else range(1, 15, 3)
    for n, y in enumerate(rows):
        side = 1 if n % 2 else -1
        x = 8 + side
        k.put(x, y + 1, c["float"])                 # the air float
        for j in range(1, 5 if part != "top" else 6):  # the blade, hanging out and up
            k.put(x + side * j, y - j // 2, c["blade"] if j < 4 else c["dark"])
            k.put(x + side * j, y - j // 2 + 1, c["dark"])
    if part == "top":
        for x in range(3, 13):
            k.put(x, 1 + abs(x - 8) // 3, c["blade"])
        k.put(8, 0, c["float"])
    return k.img


def draw_wakame(s, c):
    """Wakame: a long frond with a pale middle rib and frilly sides; ripe: ruffles near the bottom."""
    k = Canvas()
    h = HEIGHTS[s]
    for i in range(h):
        y = 15 - i
        x = 8 + 0.7 * math.sin(i * 0.35)
        k.put(x, y, c["rib"])
        if i >= 1:
            w = min(i, 3, h - i) if s else 1
            for j in range(1, w + 1):
                col = c["body"] if (i + j) % 3 else c["dark"]
                k.put(x - j, y, col)
                k.put(x + j, y, col)
            if s >= 2 and i % 3 == 0:                 # frilly edges
                k.put(x - w - 1, y, c["frill"])
                k.put(x + w + 1, y - 1, c["frill"])
    if s == 3:
        for x in (5, 6, 10, 11):                       # ruffles by the holdfast
            k.put(x, 14, c["dark"])
            k.put(x, 13, c["frill"])
    return k.img


def draw_forked(s, c):
    """Dulse: flat, red fronds that fork like a hand."""
    k = Canvas()

    def frond(x, y, dx, n, depth):
        for i in range(n):
            k.put(x, y, c["body"])
            k.put(x + (1 if dx >= 0 else -1), y, c["dark"] if i % 2 else c["body"])
            x += dx
            y -= 1
        if depth > 0:
            frond(x, y, dx - 0.5, max(2, n - 1), depth - 1)
            frond(x + 1, y, dx + 0.5, max(2, n - 1), depth - 1)
        else:
            k.put(x, y, c["light"])
    frond(7.5, 15, 0, 2 + s, min(s, 2))
    if s >= 2:
        frond(6, 15, -0.4, 3, 1)
        frond(10, 15, 0.4, 3, 1)
    return k.img


def draw_wineglass(s, c):
    """Mermaid's wineglass: thin pale stalks, each with a little ribbed umbrella on top."""
    k = Canvas()
    stalks = [(8, 0), (5, 2), (11, 1)][: 1 + min(s, 2)]
    for x0, short in stalks:
        h = HEIGHTS[s] - short * 2
        for i in range(h):
            k.put(x0, 15 - i, c["stem"] if i % 3 else c["dark"])
        top = 15 - h
        if s >= 2:
            w = 1 if s == 2 else 2
            for x in range(x0 - w, x0 + w + 1):
                k.put(x, top, c["cap"] if (x - x0) % 2 else c["rib"])
            k.put(x0, top - 1, c["cap"])
            if s == 3:
                k.put(x0 - 3, top + 1, c["rib"])
                k.put(x0 + 3, top + 1, c["rib"])
        elif s == 1:
            k.put(x0, top, c["cap"])
    return k.img


def draw_beans(s, c):
    """Sea beans (samphire): plump, jointed green stems that branch; ripe: red tips."""
    k = Canvas()

    def stem(x, y, n, lean, depth):
        for i in range(n):
            k.put(x, y, c["joint"] if i % 3 == 2 else c["body"])
            k.put(x + 1, y, c["dark"])
            y -= 1
            x += lean
        k.put(x, y, c["tip"] if s == 3 else c["body"])
        if depth:
            stem(x - 1, y + 2, max(2, n - 2), -0.4, depth - 1)
            stem(x + 1, y + 2, max(2, n - 2), 0.4, depth - 1)
    stem(7, 15, HEIGHTS[s] - 2 if s else 3, 0, min(s, 2))
    if s >= 2:
        stem(4, 15, 4 + s, -0.2, 1)
        stem(11, 15, 4 + s, 0.2, 1)
    return k.img


DRAW = {"wrack": draw_wrack, "sheets": draw_sheets, "grapes": draw_grapes, "kelp": draw_kelp, "wakame": draw_wakame,
        "forked": draw_forked, "wineglass": draw_wineglass, "beans": draw_beans}


def stage_picture(c, s):
    kind, colours = c["look"]
    return DRAW[kind](s, colours)


def produce_icon(c):
    """What you pick: the ripe plant (no dark edge: it would fill the gaps between thin stalks)."""
    kind, colours = c["look"]
    return draw_kelp(3, colours, "top") if kind == "kelp" else stage_picture(c, 3)


def cutting_icon(c):
    """A cutting: a young sprig with its holdfast in a little ball of brown string."""
    kind, colours = c["look"]
    img = stage_picture(c, 1) if kind != "kelp" else draw_kelp(1, colours, "stalk")
    small = img.resize((12, 12), Image.NEAREST)
    out = Image.new("RGBA", (16, 16), CLEAR)
    out.paste(small, (2, 0), small)
    px = out.load()
    ball = hexc("8a6a3a")
    for x, y in ((6, 12), (7, 12), (8, 12), (9, 12), (5, 13), (6, 13), (7, 13), (8, 13), (9, 13), (10, 13),
                 (6, 14), (7, 14), (8, 14), (9, 14)):
        px[x, y] = ball if (x + y) % 3 else hexc("d9c79a")
    return outline(out, shade(hexc(list(colours.values())[1]), -50))


def shadow(img):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            if px[x, y][3]:
                px[x, y] = (52, 58, 74, 255)
    return out


def seed_box_icon():
    """The Seed Box: a little crate with sprigs poking out."""
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for x in range(2, 14):
        for y in range(8, 15):
            px[x, y] = hexc("8a5f36") if (y - 8) % 3 else hexc("5e3d22")
    for x, y, col in ((4, 7, "74d64e"), (4, 6, "74d64e"), (5, 5, "74d64e"), (7, 7, "8a2e5e"), (7, 6, "8a2e5e"),
                      (8, 5, "c06090"), (10, 7, "b0343e"), (10, 6, "b0343e"), (11, 5, "de6a6a"), (12, 7, "8a7a2e"),
                      (12, 6, "c2ac4a")):
        px[x, y] = hexc(col)
    return outline(img, hexc("2a1a0e"))


# ================================================================ BLOCKS (crossed see-through cards, like seagrass)
def card_cubes(u, v=0):
    """Two cards crossing in an X, showing the 16 x 16 picture at (u, v) of the block's texture."""
    face = {"uv": [u, v], "uv_size": [16, 16]}
    return [{"origin": [-8.0, 0.0, 0.0], "size": [16.0, 16.0, 0.0], "pivot": [0.0, 8.0, 0.0], "rotation": [0.0, rot, 0.0],
             "uv": {"north": face, "south": face}} for rot in (45.0, -45.0)]


def geometry(ident, cubes, width, height=16):
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": ident, "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": "plant", "pivot": [0, 0, 0], "cubes": cubes}]}]}


LIQUID = {"minecraft:liquid_detection": {"detection_rules": [
    {"liquid_type": "water", "can_contain_liquid": True, "on_liquid_touches": "no_reaction"}]}}
SELECT = [4, 8, 12, 16]        # how tall the box you tap is at each look (pixels)


def selection(h):
    return {"origin": [-5.0, 0.0, -5.0], "size": [10.0, float(h), 10.0]}


def material(tex):
    return {"minecraft:material_instances": {"*": {"texture": tex, "render_method": "alpha_test",
                                                   "ambient_occlusion": False, "face_dimming": False}}}


def crop_block(pack, c):
    short = f"crop_{c['key']}"
    strip = Image.new("RGBA", (64, 16), CLEAR)
    for s in range(4):
        pic = stage_picture(c, s) if c["look"][0] != "kelp" else draw_kelp(s, c["look"][1], "base")
        strip.paste(pic, (16 * s, 0))
    folder = pack.rp / "textures/ocean/blocks"
    folder.mkdir(parents=True, exist_ok=True)
    strip.save(folder / f"{short}.png")
    tex = f"ocean_{short}"
    pack.terrain[tex] = {"textures": f"textures/ocean/blocks/{short}"}
    for s in range(4):
        pack.json(pack.rp / f"models/blocks/{short}_{s}.geo.json",
                  geometry(f"geometry.ocean.{short}_{s}", card_cubes(16 * s), 64))
    comp = {
        "minecraft:geometry": f"geometry.ocean.{short}_0",
        **material(tex),
        "minecraft:collision_box": False,
        "minecraft:selection_box": selection(SELECT[0]),
        "minecraft:light_dampening": 0,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0},
        "minecraft:destructible_by_explosion": False,
        **LIQUID,
        "minecraft:loot": f"loot_tables/ocean/farm/{c['key']}.json",   # breaking it gives the cutting back
        "minecraft:tick": {"interval_range": FARM["check"], "looping": True},
        "ocean:sea_crop": {},
    }
    perms = [{"condition": f"q.block_state('ocean:stage') == {s}", "components": {
        "minecraft:geometry": f"geometry.ocean.{short}_{s}", "minecraft:selection_box": selection(SELECT[s])}}
        for s in range(1, 4)]
    pack.json(pack.bp / f"blocks/{short}.json", {"format_version": "1.21.90", "minecraft:block": {
        "description": {"identifier": block_id(c), "menu_category": {"category": "none"},
                        "states": {"ocean:stage": [0, 1, 2, 3], "ocean:wild": [False, True]}},
        "components": comp, "permutations": perms}})
    pack.json(pack.bp / f"loot_tables/ocean/farm/{c['key']}.json",
              {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": cutting_id(c), "weight": 1}]}]})
    pack.sounds[block_id(c)] = {"sound": "grass"}
    pack.lang(f"tile.{block_id(c)}.name", c["name"])


def stalk_block(pack, c):
    """Giant Kelp's stem above its base: a plain stalk, or the ripe crown at the very top (state ocean:top)."""
    short = "giant_kelp_stalk"
    strip = Image.new("RGBA", (32, 16), CLEAR)
    strip.paste(draw_kelp(2, c["look"][1], "stalk"), (0, 0))
    strip.paste(draw_kelp(3, c["look"][1], "top"), (16, 0))
    folder = pack.rp / "textures/ocean/blocks"
    strip.save(folder / f"{short}.png")
    tex = f"ocean_{short}"
    pack.terrain[tex] = {"textures": f"textures/ocean/blocks/{short}"}
    for n, u in (("stalk", 0), ("top", 16)):
        pack.json(pack.rp / f"models/blocks/{short}_{n}.geo.json",
                  geometry(f"geometry.ocean.{short}_{n}", card_cubes(u), 32))
    comp = {
        "minecraft:geometry": f"geometry.ocean.{short}_stalk",
        **material(tex),
        "minecraft:collision_box": False,
        "minecraft:selection_box": selection(16),
        "minecraft:light_dampening": 0,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0},
        "minecraft:destructible_by_explosion": False,
        **LIQUID,
        "minecraft:loot": "loot_tables/empty.json",
        "minecraft:tick": {"interval_range": [100, 140], "looping": True},
        "ocean:kelp_stalk": {},
    }
    pack.json(pack.bp / f"blocks/{short}.json", {"format_version": "1.21.90", "minecraft:block": {
        "description": {"identifier": STALK, "menu_category": {"category": "none"}, "states": {"ocean:top": [False, True]}},
        "components": comp,
        "permutations": [{"condition": "q.block_state('ocean:top')", "components": {
            "minecraft:geometry": f"geometry.ocean.{short}_top"}}]}})
    pack.sounds[STALK] = {"sound": "grass"}
    pack.lang(f"tile.{STALK}.name", c["name"])


# ================================================================ the script table
def table_js():
    crops = []
    for c in CROPS:
        crops.append({"key": c["key"], "name": c["name"], "item": produce_id(c), "cutting": cutting_id(c),
                      "cuttingName": c["cutting"], "block": block_id(c), "where": c["where"], "likes": c["likes"],
                      "grow": c["grow"], "crop": list(c["crop"]), "price": c["price"], "stand": c["stand"],
                      "fact": c["fact"]})
    kelp = {**KELP, "where": ["wild"], "vanilla": True}
    return ("// MADE BY tools/make_ocean.py from tools/ocean/farm_gen.py - change it there, not here.\n"
            f"export const CROPS = {json.dumps(crops, indent=1, ensure_ascii=False)};\n"
            f"export const KELP = {json.dumps(kelp, ensure_ascii=False)};\n"
            f"export const GARDEN = {json.dumps(GARDEN)};\n"
            f"export const FARM = {json.dumps(FARM)};\n"
            f"export const WILD = {json.dumps(WILD)};\n"
            f"export const STAGES = {json.dumps(STAGES)};\n"
            f"export const STAGE_NAMES = {json.dumps(STAGE_NAMES)};\n"
            f"export const STALK = {json.dumps(STALK)};\n"
            "// everything the Fish Crate buys from the garden (the crops and the game's kelp), by item\n"
            "export const CROP_BY_ITEM = Object.fromEntries([...CROPS, KELP].map((c) => [c.item, c]));\n"
            "export const CROP_BY_KEY = Object.fromEntries([...CROPS, KELP].map((c) => [c.key, c]));\n"
            "export const CROP_BY_BLOCK = Object.fromEntries(CROPS.map((c) => [c.block, c]));\n"
            "export const CROP_BY_CUTTING = Object.fromEntries(CROPS.map((c) => [c.cutting, c]));\n")


def build(pack):
    keys = [c["key"] for c in CROPS]
    assert len(keys) == len(set(keys)), "two sea plants with the same key"
    for c in CROPS:
        assert set(c["where"]) <= {"cold", "warm", "deep", "tall", "shore"}, c["key"]
        assert c["likes"] in (None, "warm", "cold") and c["stand"] in (1, 2, 3), c["key"]
        assert c["look"][0] in DRAW and 1 <= c["crop"][0] <= c["crop"][1], c["key"]
    by_key = {c["key"]: c for c in CROPS}
    for sea, kinds in WILD["seas"].items():
        assert sea in ("warm", "cold", "any") and len(kinds) >= 2, f"WILD seas {sea}"
        for k in kinds:
            assert k in by_key and "shore" not in by_key[k]["where"], f"WILD {sea}: {k} (a sea plant that grows under water)"
            assert not ({"cold", "warm"} & set(by_key[k]["where"])) or sea in by_key[k]["where"], f"WILD {sea}: {k} can't grow there"
    assert WILD["depth"][0] >= FARM["tall"] and WILD["regrow"][0] <= WILD["regrow"][1], "WILD depth / regrow"
    up = next((u for u in UPGRADES if u["key"] == "garden"), None)
    assert up is None or len(up["prices"]) == len(GARDEN) - 1, "Sea Garden: one GARDEN row per upgrade level (+ level 0)"
    for c in CROPS:
        comp = pack.food(c["food"], 0.4) if c["food"] else {}
        pic = produce_icon(c)
        pack.item(produce_id(c), c["name"], icon=pic, components=comp, category="nature", stack=64,
                  tags=["ocean:crop"] + (["minecraft:is_food"] if c["food"] else []))
        pack.icon(f"shadow_{c['key']}", shadow(pic))
        pack.item(cutting_id(c), c["cutting"], icon=cutting_icon(c), category="nature", stack=64, tags=["ocean:cutting"])
        crop_block(pack, c)
        if "tall" in c["where"]:
            stalk_block(pack, c)
    pack.icon("shadow_kelp", kelp_shadow())      # (the game's own kelp picture is not in our pack)
    pack.icon("seed_box", seed_box_icon())
    pack.json(pack.bp / "loot_tables/empty.json", {"pools": []})
    pack.text(pack.bp / "scripts/farm_table.js", table_js())


def kelp_shadow():
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for i in range(14):
        x = 8 + round(math.sin(i * 0.5))
        px[x, 15 - i] = (52, 58, 74, 255)
        if i % 3 == 1:
            px[x + 1, 15 - i] = px[x + 2, 14 - i] = (52, 58, 74, 255)
        if i % 3 == 2:
            px[x - 1, 15 - i] = px[x - 2, 14 - i] = (52, 58, 74, 255)
    return img


def preview(path):
    """Every plant at every look, big (python -c "from ocean.farm_gen import preview; preview('x.png')" in tools/)."""
    rows = []
    for c in CROPS:
        row = [stage_picture(c, s) if c["look"][0] != "kelp" else draw_kelp(s, c["look"][1], "base") for s in range(4)]
        if c["look"][0] == "kelp":
            row += [draw_kelp(2, c["look"][1], "stalk"), draw_kelp(3, c["look"][1], "top")]
        row += [produce_icon(c), cutting_icon(c)]
        rows.append(row)
    cols = max(len(r) for r in rows)
    scale = 8
    out = Image.new("RGBA", (cols * 17 * scale, len(rows) * 17 * scale), (40, 90, 150, 255))
    for j, row in enumerate(rows):
        for i, pic in enumerate(row):
            big = pic.resize((16 * scale, 16 * scale), Image.NEAREST)
            out.paste(big, (i * 17 * scale, j * 17 * scale), big)
    out.save(path)
