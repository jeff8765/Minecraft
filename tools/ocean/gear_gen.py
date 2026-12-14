"""The shack's special blocks (Tool Stand, Fish Crate, Shack Desk), the Crab Trap, and the items you carry:
the Fishing Net, the Catch Book and the Shack Kit. What they DO is in the scripts (stand.js, market.js, desk.js,
gear.js, book.js, shack.js)."""
from PIL import Image

from . import blocks
from .blocks import wood
from .catches import NET, TRAP
from .common import grid, hexc, shade

WOOD = hexc("8a5f36")
DARK_WOOD = hexc("5e3d22")
LIGHT_WOOD = hexc("b48654")
ROPE = hexc("d9c79a")
CLEAR = (0, 0, 0, 0)


def flat(c):
    return lambda face, x, y, w, h: c


def mesh(frame, line=ROPE, step=2):
    """A net: a wooden frame round the edge and a see-through mesh inside."""
    def paint(face, x, y, w, h):
        if x in (0, w - 1) or y in (0, h - 1):
            return frame
        if x % step == 0 or y % step == 0:
            return line
        return CLEAR
    return paint


def fishy(face, x, y, w, h):
    """A pile of silvery fish (seen from above: little fish shapes; from the side: scales)."""
    base = hexc("8fa9bf")
    if face == "top":
        k = (x + 3 * y) % 7
        if k in (0, 1):
            return hexc("c9d8e4")
        if k == 3:
            return hexc("5f7b94")
        if (x * 5 + y) % 11 == 0:
            return hexc("e07b4a")       # a red snapper in the pile
        return base
    return shade(base, -20 if (x + y) % 3 == 0 else 0)


def book_cover(face, x, y, w, h):
    if face == "top":
        if x in (1, w - 2) or y in (1, h - 2):
            return hexc("f2c230")
        return hexc("2a5aa8")
    return hexc("efe6c8") if face in ("front", "side_a", "side_b") else hexc("2a5aa8")


def jar(face, x, y, w, h):
    if face == "top":
        return hexc("8a6a3a")
    if y >= h - 2:
        return hexc("e6d8b8") if (x + y) % 2 else hexc("cdbd96")
    return (200, 230, 240, 255)


def stand_boxes():
    return [
        {"origin": (-7, 0, -3), "size": (14, 2, 6), "paint": wood(DARK_WOOD)},
        {"origin": (-7, 2, -1), "size": (2, 13, 2), "paint": wood(WOOD, plank=0)},
        {"origin": (5, 2, -1), "size": (2, 13, 2), "paint": wood(WOOD, plank=0)},
        {"origin": (-7, 13, -2), "size": (14, 2, 3), "paint": wood(DARK_WOOD, plank=0)},
        {"origin": (-5, 2, 0), "size": (10, 11, 1), "paint": wood(LIGHT_WOOD, plank=3)},
        # a fishing rod leaning on the board, with its reel
        {"origin": (-4, 2, -1), "size": (1, 13, 1), "paint": flat(hexc("6b4a2a"))},
        {"origin": (-5, 5, -2), "size": (2, 2, 1), "paint": flat(hexc("9aa0a6"))},
        # a hand net hanging on the board
        {"origin": (-1, 5, -1), "size": (5, 6, 1), "paint": mesh(hexc("6b4a2a"))},
        {"origin": (1, 2, -1), "size": (1, 3, 1), "paint": flat(hexc("6b4a2a"))},
        # a little crab trap on the shelf
        {"origin": (1, 2, -3), "size": (3, 3, 3), "paint": mesh(WOOD, step=1)},
    ]


def crate_boxes():
    return [
        {"origin": (-7, 0, -7), "size": (14, 1, 14), "paint": wood(DARK_WOOD)},
        {"origin": (-7, 1, -7), "size": (14, 8, 1), "paint": wood(WOOD)},
        {"origin": (-7, 1, 6), "size": (14, 8, 1), "paint": wood(WOOD)},
        {"origin": (-7, 1, -6), "size": (1, 8, 12), "paint": wood(WOOD)},
        {"origin": (6, 1, -6), "size": (1, 8, 12), "paint": wood(WOOD)},
        {"origin": (-6, 1, -6), "size": (12, 6, 12), "paint": fishy},
        {"origin": (-4, 7, -3), "size": (4, 2, 2), "paint": flat(hexc("c9d8e4"))},
        {"origin": (1, 7, 1), "size": (3, 2, 2), "paint": flat(hexc("e07b4a"))},
        # a blue band round the crate
        {"origin": (-7.1, 5, -7.1), "size": (14.2, 1, 0.2), "paint": flat(hexc("2a6fb0"))},
    ]


def desk_boxes():
    return [
        {"origin": (-8, 11, -6), "size": (16, 2, 12), "paint": wood(LIGHT_WOOD)},
        {"origin": (-7, 0, -5), "size": (2, 11, 2), "paint": wood(DARK_WOOD, plank=0)},
        {"origin": (5, 0, -5), "size": (2, 11, 2), "paint": wood(DARK_WOOD, plank=0)},
        {"origin": (-7, 0, 3), "size": (2, 11, 2), "paint": wood(DARK_WOOD, plank=0)},
        {"origin": (5, 0, 3), "size": (2, 11, 2), "paint": wood(DARK_WOOD, plank=0)},
        {"origin": (-5, 7, -5), "size": (10, 4, 1), "paint": wood(WOOD)},
        {"origin": (-5, 13, -4), "size": (6, 1, 5), "paint": book_cover},
        {"origin": (2, 13, -1), "size": (1, 1, 4), "paint": flat(hexc("2b2b2b"))},
        {"origin": (3, 13, 1), "size": (3, 4, 3), "paint": jar},
    ]


def trap_boxes(full):
    crab = flat(hexc("d8452e")) if full else flat(CLEAR)
    return [
        {"origin": (-7, 0, -7), "size": (14, 1, 14), "paint": wood(DARK_WOOD)},
        {"origin": (-7, 1, -7), "size": (14, 8, 14), "paint": mesh(WOOD, step=2)},
        {"origin": (-4, 1, -3), "size": (4, 2, 3), "paint": crab},
        {"origin": (1, 1, 0), "size": (4, 2, 3), "paint": crab},
        {"origin": (-2, 1, 3), "size": (3, 2, 2), "paint": crab},
        {"origin": (-1, 9, -1), "size": (2, 3, 2), "paint": flat(ROPE)},
    ]


# ---------------------------------------------------------------- item pictures
def net_icon():
    return grid([
        "................",
        "......RRRRR.....",
        ".....RwRwRwR....",
        "....RwRwRwRwR...",
        "....RRwRwRwRR...",
        "....RwRwRwRwR...",
        "....RRwRwRwRR...",
        ".....RwRwRwR....",
        "......RRRRR.....",
        ".......HH.......",
        "......HH........",
        ".....HH.........",
        "....HH..........",
        "...HH...........",
        "..HH............",
        "................",
    ], {"R": "6b4a2a", "w": "e8dcb4", "H": "8a5f36"})


def book_icon():
    return grid([
        "................",
        "..BBBBBBBBBBB...",
        ".BbbbbbbbbbbbB..",
        ".BbbbbbbbbbbbBp.",
        ".BbbbFFFFbbbbBp.",
        ".BbbFFFFFFbFbBp.",
        ".BbFkFFFFFFFbBp.",
        ".BbbFFFFFFbFbBp.",
        ".BbbbFFFFbbbbBp.",
        ".BbbbbbbbbbbbBp.",
        ".BbggggggggbbBp.",
        ".BbbbbbbbbbbbBp.",
        ".BBBBBBBBBBBBBp.",
        "..ppppppppppppp.",
        "................",
        "................",
    ], {"B": "1d3d6e", "b": "2a5aa8", "p": "efe6c8", "F": "f2a33a", "k": "1b1b28", "g": "f2c230"})


def kit_icon():
    return grid([
        "................",
        ".......RR.......",
        "......RRRR......",
        ".....RRRRRR.....",
        "....RRRRRRRR....",
        "...RRRRRRRRRR...",
        "....WWWWWWWW....",
        "....WWgWWgWW....",
        "....WWWWWWWW....",
        "....WWWddWWW....",
        "....WWWddWWW....",
        "PPPPPPPPPPPPPPPP",
        ".L....L..L....L.",
        "~L~~~~L~~L~~~~L~",
        "~~~~~~~~~~~~~~~~",
        "................",
    ], {"R": "5e3d22", "W": "b48654", "g": "bfe3f0", "d": "3a2414", "P": "8a5f36", "L": "6b4a2a", "~": "3f76c4"})


def fishing_kit_icon():
    """A green tackle box with a rod and its float strapped on top."""
    return grid([
        "................",
        "...........o....",
        "..........oo....",
        ".HHHHHHHHHH.l...",
        "....ss......l...",
        "....s.s.....r...",
        "......hhhh..w...",
        ".....h....h.....",
        "..GGGGGGGGGGGG..",
        "..GgggggggggdG..",
        "..DDDDDyyDDDDD..",
        "..GggggyygggdG..",
        "..GgggggggggdG..",
        "..GgggggggggdG..",
        "..DDDDDDDDDDDD..",
        "................",
    ], {"H": "8a5f36", "s": "9aa0a6", "o": "6b4a2a", "l": "e8e8e8", "r": "d8452e", "w": "f4f4f4", "h": "3a3a3a",
        "G": "2f6b3c", "g": "4c9a58", "d": "3a8046", "D": "1f4a29", "y": "f2c230"})


def trap_icon():
    return grid([
        "................",
        "................",
        ".......RR.......",
        "......R..R......",
        "..WWWWWWWWWWWW..",
        "..WrWrWrWrWrWW..",
        "..WWrWrWrWrWrW..",
        "..WrWrccWrWrWW..",
        "..WWrcccWrWrcW..",
        "..WrWrWrWrWcccW.",
        "..WWrWrWrWrWrW..",
        "..WWWWWWWWWWWW..",
        "..DDDDDDDDDDDD..",
        "................",
        "................",
        "................",
    ], {"W": "8a5f36", "r": "d9c79a", "c": "d8452e", "R": "d9c79a", "D": "5e3d22"})


def build(pack):
    blocks.add(pack, "ocean:tool_stand", "Tool Stand", stand_boxes(), turn=True,
               components={"minecraft:destructible_by_mining": False, "minecraft:loot": "loot_tables/empty.json"})
    blocks.add(pack, "ocean:fish_crate", "Fish Crate", crate_boxes(), turn=True,
               components={"minecraft:destructible_by_mining": False, "minecraft:loot": "loot_tables/empty.json"})
    blocks.add(pack, "ocean:shack_desk", "Shack Desk", desk_boxes(), turn=True,
               components={"minecraft:destructible_by_mining": False, "minecraft:loot": "loot_tables/empty.json"})
    # the Crab Trap: sits in the water (waterlogged); a second picture with crabs inside when something is caught
    boxes = trap_boxes(False)
    blocks.add(pack, "ocean:crab_trap", "Crab Trap", boxes, category="equipment",
               states={"ocean:fill": [0, 1, 2, 3]},
               components={"minecraft:liquid_detection": {"detection_rules": [
                   {"liquid_type": "water", "can_contain_liquid": True, "on_liquid_touches": "no_reaction"}]},
                   "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                   "minecraft:tick": {"interval_range": [int(TRAP["check"] * 15), int(TRAP["check"] * 25)], "looping": True},
                   "ocean:crab_trap": {}},
               permutations=[{"condition": "q.block_state('ocean:fill') > 0", "components": {
                   "minecraft:material_instances": {"*": {"texture": "ocean_crab_trap_full", "render_method": "alpha_test"}}}}])
    # the same layout as the empty trap, with the crabs painted in
    img, _, _ = _paint_on(boxes, trap_boxes(True))
    blocks.extra_texture(pack, "crab_trap_full", img)
    pack.json(pack.bp / "loot_tables/empty.json", {"pools": []})

    pack.icon("crab_trap", trap_icon())
    pack.item("ocean:fishing_net", "Fishing Net", icon=net_icon(), category="equipment", stack=1, components={
        "minecraft:cooldown": {"category": "ocean_net", "duration": float(NET["cooldown"])},
        "minecraft:hand_equipped": True})
    pack.item("ocean:catch_book", "Catch Book", icon=book_icon(), category="items", stack=1, components={
        "minecraft:cooldown": {"category": "ocean_book", "duration": 0.5}})
    pack.item("ocean:shack_kit", "Fishing Shack Kit", icon=kit_icon(), category="items", stack=1, components={
        "minecraft:cooldown": {"category": "ocean_kit", "duration": 1.0}})
    # a new worker needs one: bought at the Shack Desk, used up when you hire (scripts/workers.js)
    pack.item("ocean:fishing_kit", "Fishing Kit", icon=fishing_kit_icon(), category="items", stack=16)
    pack.lang("action.ocean.tool_stand", "Take a tool")


def _paint_on(layout_boxes, paint_boxes):
    """Paint `paint_boxes` using the texture layout of `layout_boxes` (same boxes, other colours)."""
    for a, b in zip(layout_boxes, paint_boxes):
        b["uv"] = a["uv"]
    w = 32
    need = max(2 * (int(b["size"][0]) + int(b["size"][2])) for b in layout_boxes)
    w = 32 if need <= 32 else 64 if need <= 64 else 128
    h = 16
    bottom = max(b["uv"][1] + int(__import__("math").ceil(b["size"][2])) + int(__import__("math").ceil(b["size"][1]))
                 for b in layout_boxes)
    while h < bottom:
        h *= 2
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    for b in paint_boxes:
        paint = b["paint"]
        for face, (fx, fy, fw, fh) in blocks.faces(b).items():
            for yy in range(fh):
                for xx in range(fw):
                    px[fx + xx, fy + yy] = paint(face, xx, yy, fw, fh)
    return img, w, h
