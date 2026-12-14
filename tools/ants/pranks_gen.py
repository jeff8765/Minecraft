"""Prankster tools: everything the generator makes for them. The table is tools/ants/pranks.py; the
script side is scripts/pranks.js. Loaded by tools/make_ants.py.

    - one item per prank tool (ants:prank_<key>) and its picture
    - the Prankster Point coin picture (shop pages) and the Prankster Shop picture (Ant Guide button)
    - two blocks the tools put on the ground: ants:whoopee_cushion and ants:fake_spider
      (no collision, they break with one tap and drop nothing; the script takes them away again)
    - scripts/pranks_table.js: the table again, for the scripts

Nothing in here needs changing to change a price or a number: do that in pranks.py.
"""
import json

from . import blocks, entities, pranks
from .icons import grid
from .jobs_gen import speckled, EMPTY_LOOT
from .model import hexc

LORE_MAX = 46
CUSHION = "ants:whoopee_cushion"
SPIDER = "ants:fake_spider"
TOOL_TAG = "ants:prank_tool"


# ---------------------------------------------------------------- pictures
def _pic(rows, palette):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return lambda: grid(rows, {k: hexc(v) for k, v in palette.items()})


ICONS = {
    # a grabby hand on a stick (a toy "reacher")
    "prank_snatcher": _pic([
        "................",
        "..y.y.y.........",
        "..yYyYy.........",
        "..yYYYy.y.......",
        "..yYYYYYy.......",
        "...yYYYy........",
        "....yRR.........",
        ".....RRT........",
        "......TTt.......",
        ".......TTt......",
        "........TTt.....",
        ".........TTt....",
        "..........TTt...",
        "...........TTt..",
        "............TT..",
        "................",
    ], {"y": "c9a227", "Y": "f6d24a", "R": "d8343a", "T": "8a5a2e", "t": "5e3a1a"}),
    # a pink whoopee cushion with its little nozzle
    "prank_cushion": _pic([
        "................",
        "................",
        "................",
        ".....pppppp.....",
        "...ppPPPPPPpp...",
        "..pPPLLPPPPPPp..",
        ".pPPLLPPPPPPPPp.",
        ".pPPPPPPPPPPPPp.",
        ".pPPPPPPPPPPPPp.",
        ".pPPPPPPPPPPPPp.",
        "..pPPPPPPPPPPp..",
        "...ppPPPPPPpp...",
        ".....ppPPpp.....",
        ".......nn.......",
        ".......nn.......",
        "................",
    ], {"p": "a8326a", "P": "ec6aa4", "L": "ffc2dc", "n": "c84a86"}),
    # a party popper: a striped cone and a burst of confetti
    "prank_popper": _pic([
        "..........r..b..",
        "...g..y.........",
        ".......b...y..g.",
        "..r.........r...",
        ".....g..y.......",
        "........b.ww....",
        "..y......wWWw...",
        ".........wWSWw..",
        "........wSWWSw..",
        ".......wWWSWw...",
        "......wSWWWw....",
        ".....wWWSWw.....",
        "....wWSWWw......",
        "...wSWWww.......",
        "...www..........",
        "................",
    ], {"r": "e8443a", "b": "3a8ce8", "g": "4ac04a", "y": "f6d24a", "w": "b04ab0", "W": "e070e0", "S": "fff0a0"}),
    # a little pouch of sneezing powder with a green puff coming out
    "prank_sneeze": _pic([
        "........gg..g...",
        "......gGGGg.....",
        ".....gGGGGGg.g..",
        "......gGGGg.....",
        ".......ss.......",
        "......sSSs......",
        ".....kkkkkk.....",
        "....bBBBBBBb....",
        "...bBBLBBBBBb...",
        "...bBLBBBBBBb...",
        "...bBBBBBBBBb...",
        "...bBBBBBBBBb...",
        "...bBBBBBBBBb...",
        "....bBBBBBBb....",
        ".....bbbbbb.....",
        "................",
    ], {"g": "7ab84a", "G": "b8e07a", "s": "d8c8a0", "S": "f0e6c8", "k": "8a5a2e",
        "b": "8a6a3a", "B": "c8a46a", "L": "ecd8a8"}),
    # a cartoon rubber spider (big friendly eyes)
    "prank_spider": _pic([
        "................",
        "................",
        "..k..........k..",
        "...k...kk...k...",
        "....k.kKKk.k....",
        ".kk..kKKKKk..kk.",
        "...kkKWEEWKkk...",
        "....kKEEEEKk....",
        "..kkkKKKKKKkkk..",
        ".k...kKKKKk...k.",
        "....kkKKKKkk....",
        "...k..kKKk..k...",
        "..k....kk....k..",
        ".k............k.",
        "................",
        "................",
    ], {"k": "1a1a20", "K": "3a3a48", "W": "ffffff", "E": "e8443a"}),
    # a round green stink bomb with a fuse and wavy stink lines
    "prank_stink": _pic([
        ".........o..s...",
        "........oY.s....",
        "........t...s...",
        ".......tt..s....",
        ".....gggggg.....",
        "...ggGGGGGGgg...",
        "..gGGLLGGGGGGg..",
        "..gGLLGGGGGGGg..",
        ".gGGGGGGGGGGGGg.",
        ".gGGGGGGGGGGGGg.",
        ".gGGGGGGGGGGGGg.",
        "..gGGGGGGGGGGg..",
        "..gGGGGGGGGGGg..",
        "...ggGGGGGGgg...",
        ".....gggggg.....",
        "................",
    ], {"o": "e8743a", "Y": "f6d24a", "t": "6a5a40", "s": "9ad450", "g": "3a6a2a", "G": "6aa83a", "L": "b8e07a"}),
    # a Prankster Point: a purple coin with a big cheeky grin
    "prank_point": _pic([
        "................",
        ".....pppppp.....",
        "...ppPPPPPPpp...",
        "..pPPLLPPPPPPp..",
        "..pPLPPPPPPPPp..",
        ".pPPPkPPPPkPPPp.",
        ".pPPPkPPPPkPPPp.",
        ".pPPPPPPPPPPPPp.",
        ".pPPkPPPPPPkPPp.",
        ".pPPPkkkkkkPPPp.",
        ".pPPPPkRRkPPPPp.",
        "..pPPPPkkPPPPp..",
        "..pPPPPPPPPPPp..",
        "...ppPPPPPPpp...",
        ".....pppppp.....",
        "................",
    ], {"p": "5a2a8a", "P": "9a5ad0", "L": "d8b8ff", "k": "2a1040", "R": "e8443a"}),
    # the Prankster Shop: a jester's hat
    "prank_shop": _pic([
        "................",
        ".Y............Y.",
        "YYY..........YYY",
        ".Y............Y.",
        ".rr....YY....bb.",
        "..rr..YYYY..bb..",
        "..rrr.yYYy.bbb..",
        "...rrr.yy.bbb...",
        "...rrrrrbbbbb...",
        "...rRrrrbbbBb...",
        "...rrrrrbbbbb...",
        "..YYYYYYYYYYYY..",
        "..YyYyYyYyYyYY..",
        "..yyyyyyyyyyyy..",
        "................",
        "................",
    ], {"Y": "f6d24a", "y": "b8901a", "r": "d8343a", "R": "ff8080", "b": "3a6ae8", "B": "90b0ff"}),
}


# ---------------------------------------------------------------- blocks the tools put down
def cushion_boxes():
    pink = speckled("ec6aa4", [("d8508c", 0.18), ("ff9cc6", 0.1)], "cushion")
    return [
        {"origin": (-5, 0, -5), "size": (10, 2, 9), "paint": pink},
        {"origin": (-4, 2, -4), "size": (8, 1, 7), "paint": speckled("f27cb0", [("ffb0d4", 0.15)], "cushion_top")},
        {"origin": (-1, 0, 4), "size": (2, 1, 3), "paint": speckled("c84a86", [], "nozzle")},
    ]


def spider_boxes():
    body = speckled("2a2a34", [("3c3c4a", 0.25), ("1a1a20", 0.15)], "spider", top_light=10)
    leg = speckled("1a1a20", [], "spider_leg", top_light=6)

    def head(face, x, y, w, h):     # the head, with two big red eyes on the front
        if face == "front" and y == 0 and x in (0, 2):
            return hexc("e8443a")
        return body(face, x, y, w, h)
    boxes = [
        {"origin": (-2.5, 0, -2), "size": (5, 2, 5), "paint": body},
        {"origin": (-1.5, 0, -4), "size": (3, 1.5, 2), "paint": head},
    ]
    for i, z in enumerate((-3, -1.5, 0, 1.5)):
        boxes.append({"origin": (-6.5, 0, z), "size": (4, 0.6, 0.6), "paint": leg})
        boxes.append({"origin": (2.5, 0, z), "size": (4, 0.6, 0.6), "paint": leg})
    return boxes


TRAP_COMPONENTS = {
    "minecraft:destructible_by_mining": {"seconds_to_destroy": 0},
    "minecraft:destructible_by_explosion": False,
    "minecraft:loot": EMPTY_LOOT,
}


# ---------------------------------------------------------------- the table for the scripts
def table_js():
    tools = []
    for tool in pranks.TOOLS:
        assert len(tool["text"]) <= LORE_MAX, f"{tool['key']}: text is longer than {LORE_MAX} letters"
        assert tool["key"].isalpha(), tool["key"]
        tools.append({**tool, "id": f"ants:prank_{tool['key']}", "icon": f"textures/ants/items/prank_{tool['key']}",
                      "category": f"ants_prank_{tool['key']}"})
    snacks = [{"drop": True, **s} for s in pranks.SNACKS]
    dump = lambda v: json.dumps(v, indent=2)  # noqa: E731
    return ("// MADE BY tools/make_ants.py from tools/ants/pranks.py - change it there, not here.\n"
            f"export const PRANK_CURRENCY = {json.dumps(pranks.CURRENCY)};\n"
            f"export const PRANK_TOOLS = {dump(tools)};\n"
            "export const PRANK_TOOL_BY_KEY = Object.fromEntries(PRANK_TOOLS.map((t) => [t.key, t]));\n"
            f"export const SNACKS = {dump(snacks)};\n"
            f"export const CUSHION = {json.dumps(CUSHION)};\n"
            f"export const SPIDER = {json.dumps(SPIDER)};\n")


def write(BP, RP, write_json, write_text):
    for tool in pranks.TOOLS:
        key = tool["key"]
        write_json(BP / f"items/prank_{key}.json", entities.item(
            f"ants:prank_{key}", tool["name"], f"ants_prank_{key}", cooldown=(f"ants_prank_{key}", tool["cooldown"]),
            category="equipment", extra={"minecraft:hand_equipped": key == "snatcher", "minecraft:tags": {"tags": [TOOL_TAG]}}))
    small = {"origin": [-6, 0, -6], "size": [12, 3, 12]}
    blocks.add(BP, RP, write_json, CUSHION, "Whoopee Cushion", cushion_boxes(), collision=False, selection=small,
               sound="cloth", category="none", components=TRAP_COMPONENTS)
    blocks.add(BP, RP, write_json, SPIDER, "Fake Spider", spider_boxes(), collision=False, selection=small,
               sound="cloth", category="none", components=TRAP_COMPONENTS)
    write_text(BP / "scripts/pranks_table.js", table_js())
