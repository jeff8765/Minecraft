"""Builds the Ant Shop's generated files from the table in tools/ants/shop.py (see tools/make_ants.py):
the 32 tool items (8 tools x 4 levels), their pictures, and scripts/shop_table.js.

Nothing in here needs changing to change a price or a number: do that in shop.py.
"""
import json

from . import shop
from .entities import item
from .icons import grid
from .model import hexc
from .species import SPECIES

LORE_MAX = 46   # an item's description line holds 50 characters; 4 are used for the grey colour

# ------------------------------------------------------------------ pictures
# Every tool is drawn once and coloured three times (level 4 is the crystal picture with a grey metal rim):
#   G main colour, g its shadow, l its light, T twig / handle, t twig shadow
# Colours that stay the same at every level:
#   w water, h honey, H honey shine, c crumb, k dark doorway, d trail dots, y/Y/D gold coin
TIER_COLORS = [
    {"G": "5fa83a", "g": "3f7a2a", "l": "9ad464", "T": "7a5230", "t": "5a3a1e"},    # level 1: leaf green + twig brown
    {"G": "e8962a", "g": "b5651d", "l": "ffd98a", "T": "8a4a1a", "t": "6a3510"},    # level 2: amber
    {"G": "a8dcf0", "g": "6fb0d0", "l": "e8f8ff", "T": "5a86a8", "t": "44688a"},    # level 3: crystal
]
# level 4, Reinforced Crystal: every edge pixel of the crystal picture turns to metal.
# (light where the edge faces up or left, dark where it faces down or right)
RIM_LIGHT, RIM_DARK = "c4c9d1", "565c67"
RIM_MIN = 6      # a loose bit of the picture with fewer pixels than this gets no rim
LEVELS = range(1, len(shop.TIERS) + 1)
FIXED = {"w": "4aa8f0", "h": "f2b830", "H": "fff0a0", "c": "e8d8a0", "k": "2a1a10", "d": "c8b890",
         "y": "b07a10", "Y": "f6c83a", "D": "8a5a10", "W": "ffffff"}

# name: (16 rows, where the amber highlight pixel goes, where the crystal sparkle goes)
SHAPES = {
    "mop": ([
        "................",
        ".............TT.",
        "............TTt.",
        "...........TTt..",
        "..........TTt...",
        ".........TTt....",
        "........TTt.....",
        ".......TTt......",
        "......TTt.......",
        "....gGTt........",
        "...gGGGGg.......",
        "..gGGlGGGg......",
        "..GGlGGGGg...w..",
        "..gGGGGlGg..www.",
        "...gGGGGg...www.",
        "....ggg......w..",
    ], (4, 11), (10, 1)),
    "basket": ([
        "................",
        ".....TTTTTT.....",
        "....Tt.....T....",
        "...Tt.......T...",
        "...T........T...",
        "..Tt.........T..",
        "..T...cc.c...T..",
        ".gGGGccccccGGGg.",
        ".gGlGGGGGGGGGGg.",
        ".gGGgGGgGGgGGGg.",
        "..GgGGgGGgGGgG..",
        "..gGGgGGgGGgGg..",
        "...GgGGgGGgGG...",
        "...gGGGGGGGGg...",
        "....gggggggg....",
        "................",
    ], (3, 8), (14, 1)),
    "dropper": ([
        "................",
        "..........gg....",
        ".......ggGGGg...",
        ".....gGGGGlGGg..",
        "....gGGGGGGlGg..",
        "...gGGlGGGGGGg..",
        "...gGlGGGGGGg...",
        "...gGGGGGGgg....",
        "....gGGGgg......",
        ".....gGg........",
        "......h.........",
        ".....hhh........",
        "....hhHhh.......",
        "....hhhhh.......",
        ".....hhh........",
        "................",
    ], (5, 6), (14, 1)),
    "stinger": ([
        "................",
        ".............w..",
        "............ww..",
        "...........G....",
        "..........GG....",
        ".........GlG....",
        "........GGlg....",
        ".......GGlGg....",
        "......GGlGg.....",
        ".....GGlGGg.....",
        "....GGGGGg......",
        "...TGGGGg.......",
        "..TTtGgg........",
        "..TTTt..........",
        "...Tt...........",
        "................",
    ], (7, 9), (14, 4)),
    "scent": ([
        "................",
        "................",
        "................",
        "...gGGGg........",
        "..GGGGGGG.......",
        ".gGlGGGGGg......",
        ".GlGGGGGGG.GG...",
        ".GGGGGGGGG.GG.G.",
        ".gGGGGGGGg......",
        "..GGGGGGG......g",
        "...gGGGg........",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], (2, 6), (14, 2)),
    "jaws": ([
        "................",
        "....G......G....",
        "...Gg......gG...",
        "..GG........GG..",
        "..GG........GG..",
        ".GGl........lGG.",
        ".GGl........lGG.",
        ".GGG........GGG.",
        ".GGGg......gGGG.",
        "..GGG......GGG..",
        "..GGGg....gGGG..",
        "...GGGG..GGGG...",
        "....GGGTTGGG....",
        ".....gTTTTg.....",
        "......TttT......",
        "................",
    ], (2, 5), (14, 1)),
    "leaf": ([
        "................",
        ".....gGGGGg.....",
        "...gGGGGGGGGg...",
        "..gGGlGGTGGGGg..",
        ".gGGlGGGTGGGGGg.",
        ".GGGGGGGTGGGGGG.",
        ".GGGGGGGTGGGGGG.",
        ".gGGGGGGTGGGGGg.",
        "..gg.gg.T.gg.gg.",
        "........T.......",
        "........T.......",
        "........T.......",
        "........T.......",
        "........Tt......",
        ".......TTt......",
        "................",
    ], (4, 4), (14, 1)),
    "home": ([
        "................",
        "................",
        ".........GG.....",
        ".......gGGGGg...",
        "......gGGlGGGg..",
        ".....gGGlGGGGGg.",
        ".....GGGkkkGGGG.",
        "....gGGkkkkkGGGg",
        "....GGGkkkkkGGGG",
        "....GGGkkkkkGGGG",
        "....gggkkkkkgggg",
        "........d.......",
        "......d.........",
        "....d...........",
        "..d.............",
        "d...............",
    ], (8, 5), (14, 1)),
}

POINT = [
    "................",
    ".....yyyyyy.....",
    "...yyYYYYYYyy...",
    "..yYYYHHYYYYYy..",
    "..yYHDYYYYDYYy..",
    ".yYYHYDYYDYYYYy.",
    ".yYYYYDDDDYYYYy.",
    ".yYYYDDDDDDYYYy.",
    ".yYYYDkDDkDYYYy.",
    ".yYYYDDDDDDYYYy.",
    ".yYYYYDDDDYYYYy.",
    "..yYYYYDDYYYYy..",
    "..yYYYYYYYYYYy..",
    "...yyYYYYYYyy...",
    ".....yyyyyy.....",
    "................",
]
SHOP = [
    "................",
    "......yy........",
    ".....yYYy.TT....",
    ".....yYHyTT.....",
    "......gGGg......",
    ".....TTTTTT.....",
    "....gGGGGGGg....",
    "...gGGlGGGGGg...",
    "..gGGlGGGGGGGg..",
    "..GGlGGGGGGGGG..",
    "..GGGGGGGGGGGG..",
    "..GGGGGGGGGGGG..",
    "..gGGGGGGGGGGg..",
    "...gGGGGGGGGg...",
    "....gggggggg....",
    "................",
]


def palette(level):
    pal = {k: hexc(v) for k, v in FIXED.items()}
    pal.update({k: hexc(v) for k, v in TIER_COLORS[min(level, len(TIER_COLORS)) - 1].items()})
    return pal


def metal_rim(img, rows):
    """Reinforced Crystal: every pixel on the edge of the tool (next to nothing, or at the side of the picture)
    turns to grey metal. Only the tool itself gets a rim: water, honey, crumbs and trail dots stay as they are,
    and so do loose bits smaller than RIM_MIN pixels (the little puffs of the Alarm Scent)."""
    px = img.load()
    w, h = img.size
    tool = {(x, y) for y in range(h) for x in range(w) if rows[y][x] in TIER_COLORS[0]}
    empty = lambda x, y: not (0 <= x < w and 0 <= y < h) or px[x, y][3] == 0  # noqa: E731
    seen = set()
    for first in sorted(tool):
        if first in seen:
            continue
        blob, todo = {first}, [first]       # one piece of the tool: the pixels that touch each other
        while todo:
            x, y = todo.pop()
            for at in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if at in tool and at not in blob:
                    blob.add(at)
                    todo.append(at)
        seen |= blob
        if len(blob) < RIM_MIN:
            continue
        edge = {}
        for x, y in blob:
            if empty(x, y - 1) or empty(x - 1, y):
                edge[x, y] = RIM_LIGHT
            elif empty(x, y + 1) or empty(x + 1, y):
                edge[x, y] = RIM_DARK
        for at, colour in edge.items():
            px[at] = hexc(colour)


def tool_icon(key, level):
    rows, shine, sparkle = SHAPES[key]
    img = grid(rows, palette(level))
    px = img.load()
    if level == 2:      # amber: one light highlight pixel
        px[shine] = hexc("fff4c8")
    if level == 4:      # reinforced crystal: a grey metal rim all the way round
        metal_rim(img, rows)
    if level >= 3:      # crystal: a white sparkle in the top-right corner
        x, y = sparkle
        px[x, y] = hexc("ffffff")
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= x + dx < 16 and 0 <= y + dy < 16 and px[x + dx, y + dy][3] == 0:
                px[x + dx, y + dy] = hexc("d8f0ff")
    return img


ICONS = {"point": lambda: grid(POINT, palette(1)), "shop": lambda: grid(SHOP, palette(1))}
for _tool in shop.TOOLS:
    for _level in LEVELS:
        ICONS[f"{_tool['key']}_{_level}"] = (lambda k=_tool["key"], n=_level: tool_icon(k, n))


# ------------------------------------------------------------------ items
SOFT = "q.any_tag('minecraft:is_shovel_item_destructible', 'dirt', 'sand', 'gravel', 'grass', 'snow')"
HARD = "q.any_tag('minecraft:is_pickaxe_item_destructible', 'stone', 'metal', 'diamond_pick_diggable', 'rail')"


def tool_name(tool, level):
    return shop.TIERS[level - 1] + tool["name"]


def tool_item(tool, level):
    row = tool["levels"][level - 1]
    key = tool["key"]
    tags = ["ants:tool"]
    extra = {"minecraft:hand_equipped": True}
    if level >= 3:
        extra["minecraft:glint"] = True
    if row.get("damage"):
        extra["minecraft:damage"] = row["damage"]
    dig = row.get("dig")
    if dig:
        speeds = [{"block": {"tags": SOFT}, "speed": dig["soft"]}]
        tags += ["minecraft:is_shovel", "minecraft:is_tool"]
        if dig.get("stone"):
            speeds.append({"block": {"tags": HARD}, "speed": dig["stone"]})
            tags += ["minecraft:is_pickaxe", f"minecraft:{dig['tier']}_tier"]
        extra["minecraft:digger"] = {"use_efficiency": False, "destroy_speeds": speeds}
        extra["minecraft:can_destroy_in_creative"] = True
    extra["minecraft:tags"] = {"tags": tags}
    cooldown = (f"ants_tool_{key}", row["cooldown"]) if row.get("cooldown") else None
    return item(f"ants:{key}_{level}", tool_name(tool, level), f"ants_{key}_{level}", cooldown=cooldown,
                category="equipment", extra=extra)


# ------------------------------------------------------------------ the table for the scripts
def tables():
    tools = []
    for tool in shop.TOOLS:
        assert len(tool["levels"]) == len(shop.TIERS), tool["key"]
        prices = [row["price"] for row in tool["levels"]]
        assert prices == sorted(prices), f"{tool['key']}: every level must cost more than the one before"
        assert tool.get("tip") is None or tool["tip"] in shop.EARN, (tool["key"], tool.get("tip"))
        levels = []
        for n, row in enumerate(tool["levels"], start=1):
            assert len(row["text"]) <= LORE_MAX, f"{tool['key']} level {n}: text is longer than {LORE_MAX} letters"
            out = {"id": f"ants:{tool['key']}_{n}", "level": n, "name": tool_name(tool, n),
                   "icon": f"textures/ants/items/{tool['key']}_{n}"}
            out.update({k: v for k, v in row.items() if k != "dig"})
            if row.get("cooldown"):
                out["category"] = f"ants_tool_{tool['key']}"
            levels.append(out)
        entry = {k: v for k, v in tool.items() if k != "levels"}
        entry["levels"] = levels
        tools.append(entry)
    earn = {k: dict(v) for k, v in shop.EARN.items()}
    for k, row in earn.items():
        assert row.get("first") is None or row["first"] in shop.FIRSTS, (k, row.get("first"))
    firsts = {k: dict(v) for k, v in shop.FIRSTS.items()}
    for sp in SPECIES:
        a = "an" if sp["name"][0] in "AEIOU" else "a"
        firsts[f"be_{sp['key']}"] = {"points": shop.BE_POINTS, "say": f"Your first time as {a} {sp['name']}!"}
    for sp in SPECIES:
        firsts[f"spot_{sp['key']}"] = {"points": shop.SPOT_POINTS, "say": f"You spotted a wild {sp['name']}!", "fact": sp["fact"]}
    upgrades = []
    for up in shop.UPGRADES:
        entry = dict(up)
        entry["icon"] = f"textures/ants/items/{up['icon']}"
        upgrades.append(entry)
    return tools, earn, firsts, upgrades


def table_js():
    tools, earn, firsts, upgrades = tables()
    dump = lambda v: json.dumps(v, indent=2)  # noqa: E731
    return ("// MADE BY tools/make_ants.py from tools/ants/shop.py - change it there, not here.\n"
            f"export const CURRENCY = {json.dumps(shop.CURRENCY)};\n"
            f"export const SHARE_EARNINGS = {json.dumps(shop.SHARE_EARNINGS)};\n"
            f"export const SPOT_RANGE = {json.dumps(shop.SPOT_RANGE)};\n"
            f"export const TOP_LEVEL = {len(shop.TIERS)};\n"
            f"export const LOCKED_LEVEL = {json.dumps(shop.LOCKED_LEVEL)};\n"
            f"export const LOCKED_TEXT = {json.dumps(shop.LOCKED_TEXT)};\n"
            f"export const TOOLS = {dump(tools)};\n"
            "export const TOOL_BY_KEY = Object.fromEntries(TOOLS.map((t) => [t.key, t]));\n"
            f"export const EARN = {dump(earn)};\n"
            f"export const FIRSTS = {dump(firsts)};\n"
            f"export const UPGRADES = {dump(upgrades)};\n"
            "export const UPGRADE_BY_KEY = Object.fromEntries(UPGRADES.map((u) => [u.key, u]));\n")


def write(BP, RP, write_json, write_text):
    for tool in shop.TOOLS:
        for level in LEVELS:
            write_json(BP / f"items/{tool['key']}_{level}.json", tool_item(tool, level))
    write_text(BP / "scripts/shop_table.js", table_js())
