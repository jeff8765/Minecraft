"""Builds the End Village: the .mcstructure pieces and the feature files that place them.

A village is a town center with up to 4 districts around it:
- the square (plaza) in the middle, with the glowing Endurn Beacon on a 3x3 of Endurn blocks
- 4 streets going out from the square (north, south, east, west), with lamp posts
- 2 houses along each street (one on each side, doors facing the street)
- 4 corner lots between the streets for the big buildings (Endurn Hall, Voidwood Manor, ...)
- moss patches and lamps in the gaps
- a DISTRICT at the end of each street: the street carries on for another 30 blocks with
  4 more houses, and ends in a little square of its own with a big building beside it
A district can also grow where the town center couldn't (no flat land for the big square).
Then it's a HAMLET: a lane with a few houses and its little square.
Every spot randomly picks one of its designs, so villages look different from each other.
Pieces that don't fit on the island (edge, hill, tree trunk in the way) are skipped; a house
spot that can't fit a house tries a little lamp or moss patch instead.

Usage: python tools/make_village_structures.py EndAddon
Change the designs below (or how often villages appear: VILLAGE_CELL), then rerun.
It also prints a top-down plan of the layout (every spot with its biggest design).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcstructure import Byte, Structure  # noqa: E402

root = Path(sys.argv[1] if len(sys.argv) > 1 else "EndAddon")
bp = root / "behavior_pack"
STRUCT_DIR = bp / "structures/endx"
FEAT_DIR = bp / "features"
RULE_DIR = bp / "feature_rules"
for d in (STRUCT_DIR, FEAT_DIR, RULE_DIR):
    d.mkdir(parents=True, exist_ok=True)

# How common villages are: the outer End is cut into squares of VILLAGE_CELL x VILLAGE_CELL chunks
# and each square gets ONE spot where a village tries to grow (it only succeeds on flat enough
# land). Bigger number = rarer villages. The spot is one of the VILLAGE_JITTER x VILLAGE_JITTER
# chunks in the middle of the square, so two town centers are always at least
# VILLAGE_CELL - VILLAGE_JITTER + 1 chunks apart. Keep that at 6 or more: a district reaches 71
# blocks from its town, and must not land on the next town's center (73 blocks short of it).
VILLAGE_CELL = 7
VILLAGE_JITTER = 2
assert VILLAGE_CELL - VILLAGE_JITTER + 1 >= 6

# Bedrock only lets a feature build in its own chunk and the 8 chunks around it. A village
# starts in the middle of its chunk (block 8), so everything must stay within REACH blocks
# of the village center. The layout check at the bottom makes sure of that.
# That's why a bigger village is made of 5 features: the town center, and one district on
# each side that grows from the chunk 3 chunks (DISTRICT_OUT blocks) further out. Which
# chunks hold a village is worked out from the chunk's position (see village_here), so the
# districts know where their town center is without being told.
REACH = 23
DISTRICT_OUT = 48

# --- Blocks (name, states) ---
AIR = ("minecraft:air", {})
END_STONE = ("minecraft:end_stone", {})
END_BRICKS = ("minecraft:end_bricks", {})
PURPUR = ("minecraft:purpur_block", {"pillar_axis": "y"})
PURPUR_PILLAR = ("minecraft:purpur_pillar", {"pillar_axis": "y"})
PURPUR_SLAB = ("minecraft:purpur_slab", {"minecraft:vertical_half": "bottom"})
PURPUR_SLAB_TOP = ("minecraft:purpur_slab", {"minecraft:vertical_half": "top"})
BRICK_SLAB = ("minecraft:end_stone_brick_slab", {"minecraft:vertical_half": "bottom"})
END_ROD_UP = ("minecraft:end_rod", {"facing_direction": 1})
PURPLE_GLASS = ("minecraft:purple_stained_glass", {})
MAGENTA_GLASS = ("minecraft:magenta_stained_glass", {})
BLUE_GLASS = ("minecraft:light_blue_stained_glass", {})
PURPLE_CARPET = ("minecraft:purple_carpet", {})
CYAN_CARPET = ("minecraft:cyan_carpet", {})
MAGENTA_CARPET = ("minecraft:magenta_carpet", {})
SOUL_LANTERN_HANGING = ("minecraft:soul_lantern", {"hanging": True})
LANTERN = ("minecraft:soul_lantern", {"hanging": False})
CRAFTING = ("minecraft:crafting_table", {})
SMITHING = ("minecraft:smithing_table", {})
BARREL = ("minecraft:barrel", {"facing_direction": 1, "open_bit": False})
BOOKSHELF = ("minecraft:bookshelf", {})
AMETHYST = ("minecraft:amethyst_block", {})
STAIRS_UP_NORTH = ("minecraft:purpur_stairs", {"weirdo_direction": 3, "upside_down_bit": False})
LADDER_N_WALL = ("minecraft:ladder", {"facing_direction": 3})  # hangs on a wall to its north
CHORUS_FLOWER = ("minecraft:chorus_flower", {"age": 0})
VOID_PLANKS = ("endx:voidwood_planks", {})
VOID_LOG = ("endx:voidwood_log", {"minecraft:block_face": "up"})
END_MOSS = ("endx:end_moss", {})
ENDURN = ("endx:endurn_block", {})   # never in a 3x3 patch except the plaza's center!
ENDURN_BRICKS = ("endx:endurn_bricks", {})
VILLAGER_HEART = ("endx:villager_heart", {})
GOLEM_HEART = ("endx:golem_heart", {})

G = 2  # every piece: y=0..1 is a hidden End stone foundation, y=2 is the floor


class Piece(Structure):
    def put(self, x, y, z, block):
        self.set(x, y, z, *block)

    def box(self, x1, y1, z1, x2, y2, z2, block):
        self.fill(x1, y1, z1, x2, y2, z2, *block)

    def foundation(self, x1, z1, x2, z2):
        self.box(x1, 0, z1, x2, G - 1, z2, END_STONE)


# Beds: one for each villager, like in normal villages. Colours are the game's dye numbers.
PURPLE_BED, BLUE_BED = 10, 3
BED_DIRS = {"south": (0, 1, 0), "west": (-1, 0, 1), "north": (0, -1, 2), "east": (1, 0, 3)}


def bed(p, x, y, z, head, color=PURPLE_BED):
    """A bed with its foot at x, y, z and its head one block toward `head` (north/south/...)."""
    dx, dz, direction = BED_DIRS[head]
    for bx, bz, is_head in [(x, z, False), (x + dx, z + dz, True)]:
        p.put(bx, y, bz, ("minecraft:bed", {"direction": direction, "head_piece_bit": is_head,
                                           "occupied_bit": False}))
        p.set_block_entity(bx, y, bz, {"id": "Bed", "color": Byte(color)})


# Every building's door is on its +z side, with a short path in front of it. The game turns
# each building so its door faces the street or square. PATH = how long that path is.
PATH = 2


def path(p, door_x):
    """A path from the door out to the +z edge of the piece."""
    d = p.size[2]
    for z in range(d - PATH, d):
        p.foundation(door_x - 1, z, door_x + 1, z)
        for x in (door_x - 1, door_x, door_x + 1):
            p.put(x, G, z, ENDURN_BRICKS if x == door_x else END_BRICKS)
        p.box(door_x - 1, G + 1, z, door_x + 1, G + 3, z, AIR)


# Small houses: 7 wide (x), building in z=0..6, path in z=7..8.
W, D = 7, 7 + PATH


def voidwood_cottage():
    p = Piece((W, 9, D))
    p.foundation(0, 0, 6, 6)
    p.box(0, G, 0, 6, G, 6, VOID_LOG)                 # floor rim
    p.box(1, G, 1, 5, G, 5, VOID_PLANKS)             # floor
    p.box(0, G + 1, 0, 6, G + 3, 6, VOID_PLANKS)     # walls...
    p.box(1, G + 1, 1, 5, G + 3, 5, AIR)             # ...hollow inside
    for x, z in [(0, 0), (6, 0), (0, 6), (6, 6)]:
        p.box(x, G + 1, z, x, G + 3, z, VOID_LOG)    # log corners
    for x, z in [(3, 0), (0, 3), (6, 3), (1, 6), (5, 6)]:
        p.put(x, G + 2, z, PURPLE_GLASS)             # windows
    p.box(3, G + 1, 6, 3, G + 2, 6, AIR)             # doorway
    p.box(0, G + 4, 0, 6, G + 4, 6, PURPUR)          # roof
    p.box(1, G + 5, 1, 5, G + 5, 5, PURPUR_SLAB)
    p.put(3, G + 5, 3, PURPUR)
    p.put(3, G + 6, 3, END_ROD_UP)
    p.put(1, G + 1, 1, CRAFTING)
    p.put(5, G + 1, 1, BOOKSHELF)
    p.box(2, G + 1, 2, 4, G + 1, 3, PURPLE_CARPET)
    p.put(3, G + 3, 3, SOUL_LANTERN_HANGING)
    bed(p, 1, G + 1, 3, "north")                     # along the west wall
    p.put(3, G, 4, VILLAGER_HEART)                   # an End Villager lives here
    path(p, 3)
    return p


def voidwood_house():
    """Two floors, a ladder, and a villager on each floor."""
    p = Piece((W, 14, D))
    p.foundation(0, 0, 6, 6)
    p.box(0, G, 0, 6, G, 6, VOID_LOG)
    p.box(1, G, 1, 5, G, 5, VOID_PLANKS)
    p.box(0, G + 1, 0, 6, G + 7, 6, VOID_PLANKS)     # two floors of walls
    p.box(1, G + 1, 1, 5, G + 3, 5, AIR)             # ground floor room
    p.box(0, G + 4, 0, 6, G + 4, 6, VOID_LOG)        # log band between the floors
    p.box(1, G + 4, 1, 5, G + 4, 5, VOID_PLANKS)     # upstairs floor
    p.box(1, G + 5, 1, 5, G + 7, 5, AIR)             # upstairs room
    for x, z in [(0, 0), (6, 0), (0, 6), (6, 6)]:
        p.box(x, G + 1, z, x, G + 7, z, VOID_LOG)
    for y in (G + 2, G + 6):                         # windows on both floors
        for x, z in [(0, 2), (0, 4), (6, 2), (6, 4), (1, 6), (5, 6)]:
            p.put(x, y, z, PURPLE_GLASS)
    p.box(2, G + 6, 0, 4, G + 6, 0, PURPLE_GLASS)    # big window upstairs at the back
    p.box(3, G + 1, 6, 3, G + 2, 6, AIR)             # doorway
    p.box(1, G + 1, 1, 1, G + 4, 1, LADDER_N_WALL)   # ladder up through a hole in the floor
    # roof: purpur rim, then a slab step, then a little chimney with an End rod
    p.box(0, G + 8, 0, 6, G + 8, 6, PURPUR)
    p.box(1, G + 9, 1, 5, G + 9, 5, PURPUR_SLAB)
    p.box(2, G + 9, 2, 4, G + 9, 4, PURPUR)
    p.box(3, G + 10, 3, 3, G + 10, 3, ENDURN_BRICKS)
    p.put(3, G + 11, 3, END_ROD_UP)
    # downstairs: kitchen; upstairs: bedroom-ish
    p.put(5, G + 1, 1, CRAFTING)
    p.put(4, G + 1, 1, BARREL)
    p.box(2, G + 1, 3, 4, G + 1, 4, PURPLE_CARPET)
    p.put(3, G + 3, 3, SOUL_LANTERN_HANGING)
    p.box(3, G + 5, 2, 5, G + 5, 4, MAGENTA_CARPET)
    p.put(5, G + 5, 1, BOOKSHELF)
    p.put(3, G + 7, 3, SOUL_LANTERN_HANGING)
    bed(p, 5, G + 1, 3, "north")                     # downstairs, along the east wall
    bed(p, 1, G + 5, 4, "north")                     # upstairs, along the west wall
    p.put(3, G, 5, VILLAGER_HEART)
    p.put(4, G + 4, 3, VILLAGER_HEART)               # the upstairs villager
    path(p, 3)
    return p


def purpur_townhouse():
    """Two floors with a real staircase: End brick downstairs, purpur upstairs, 2 villagers."""
    p = Piece((W, 14, D))
    p.foundation(0, 0, 6, 6)
    p.box(0, G, 0, 6, G, 6, END_BRICKS)              # floor
    p.box(0, G + 1, 0, 6, G + 3, 6, END_BRICKS)      # downstairs walls
    p.box(0, G + 4, 0, 6, G + 7, 6, PURPUR)          # upstairs floor and walls
    p.box(0, G + 4, 0, 6, G + 4, 6, ENDURN_BRICKS)   # blue band between the floors...
    p.box(1, G + 4, 1, 5, G + 4, 5, PURPUR)          # ...and the upstairs floor inside it
    p.box(1, G + 1, 1, 5, G + 3, 5, AIR)             # downstairs room
    p.box(1, G + 5, 1, 5, G + 7, 5, AIR)             # upstairs room
    for x, z in [(0, 0), (6, 0), (0, 6), (6, 6)]:
        p.box(x, G + 1, z, x, G + 7, z, PURPUR_PILLAR)
    for x, z in [(0, 3), (6, 2), (6, 4), (1, 6), (5, 6), (3, 0)]:
        p.put(x, G + 2, z, MAGENTA_GLASS)            # downstairs windows
    for x, z in [(0, 2), (0, 4), (6, 2), (6, 4), (2, 6), (4, 6), (2, 0), (4, 0)]:
        p.put(x, G + 6, z, MAGENTA_GLASS)            # upstairs windows
    p.box(3, G + 1, 6, 3, G + 2, 6, AIR)             # doorway
    # staircase along the west wall: walk north from just inside the door, 4 steps up
    for i, z in enumerate((4, 3, 2, 1)):
        if i:
            p.box(1, G + 1, z, 1, G + i, z, END_BRICKS)   # solid under each step
        p.put(1, G + 1 + i, z, STAIRS_UP_NORTH)
    p.box(1, G + 4, 2, 1, G + 4, 4, AIR)             # the hole in the upstairs floor
    # roof
    p.box(0, G + 8, 0, 6, G + 8, 6, PURPUR)
    p.box(1, G + 9, 1, 5, G + 9, 5, PURPUR_SLAB)
    p.box(2, G + 9, 2, 4, G + 9, 4, END_BRICKS)
    p.put(3, G + 10, 3, ENDURN)
    p.put(3, G + 11, 3, END_ROD_UP)
    # downstairs: workshop; upstairs: bedroom
    p.put(5, G + 1, 1, CRAFTING)
    p.put(4, G + 1, 1, BARREL)
    p.box(3, G + 1, 2, 4, G + 1, 3, CYAN_CARPET)
    p.put(3, G + 3, 5, SOUL_LANTERN_HANGING)
    p.put(4, G + 5, 1, BOOKSHELF)
    p.box(3, G + 5, 3, 5, G + 5, 5, MAGENTA_CARPET)
    p.put(3, G + 7, 3, SOUL_LANTERN_HANGING)
    bed(p, 5, G + 1, 5, "north", BLUE_BED)           # downstairs, along the east wall
    bed(p, 5, G + 5, 2, "north", BLUE_BED)           # upstairs, along the east wall
    p.put(3, G, 3, VILLAGER_HEART)
    p.put(4, G + 4, 4, VILLAGER_HEART)               # the upstairs villager
    path(p, 3)
    return p


def voidwood_manor():
    """The biggest house: 11 x 9, two floors, a staircase, a porch and three villagers."""
    w, d = 11, 9
    p = Piece((w, 15, d + PATH))
    c = w // 2
    p.foundation(0, 0, w - 1, d - 1)
    p.box(0, G, 0, w - 1, G, d - 1, VOID_LOG)        # floor rim
    p.box(1, G, 1, w - 2, G, d - 2, VOID_PLANKS)
    p.box(0, G + 1, 0, w - 1, G + 7, d - 1, VOID_PLANKS)   # two floors of walls
    p.box(0, G + 4, 0, w - 1, G + 4, d - 1, VOID_LOG)      # log band between the floors
    p.box(1, G + 4, 1, w - 2, G + 4, d - 2, VOID_PLANKS)   # upstairs floor
    p.box(1, G + 1, 1, w - 2, G + 3, d - 2, AIR)     # downstairs room
    p.box(1, G + 5, 1, w - 2, G + 7, d - 2, AIR)     # upstairs room
    for x in (0, c, w - 1):                          # log posts at the corners and mid-walls
        for z in (0, d - 1):
            p.box(x, G + 1, z, x, G + 7, z, VOID_LOG)
    for x in (0, w - 1):
        p.box(x, G + 1, 4, x, G + 7, 4, VOID_LOG)
    for y in (G + 2, G + 6):                         # windows on both floors
        for x in (2, 3, 7, 8):
            p.put(x, y, 0, PURPLE_GLASS)
            p.put(x, y, d - 1, PURPLE_GLASS)
        for z in (2, 6):
            p.put(0, y, z, PURPLE_GLASS)
            p.put(w - 1, y, z, PURPLE_GLASS)
    p.box(c, G + 1, d - 1, c, G + 2, d - 1, AIR)     # doorway (through the middle post)
    p.box(c - 1, G + 6, d - 1, c + 1, G + 6, d - 1, PURPLE_GLASS)   # big window over the door
    # staircase along the east wall: walk north from near the door, 4 steps up
    sx = w - 2
    for i, z in enumerate((6, 5, 4, 3)):
        if i:
            p.box(sx, G + 1, z, sx, G + i, z, VOID_PLANKS)   # solid under each step
        p.put(sx, G + 1 + i, z, STAIRS_UP_NORTH)
    p.box(sx, G + 4, 4, sx, G + 4, 6, AIR)           # the hole in the upstairs floor
    # stepped purpur roof with two little chimneys
    p.box(0, G + 8, 0, w - 1, G + 8, d - 1, PURPUR)
    p.box(1, G + 9, 1, w - 2, G + 9, d - 2, PURPUR_SLAB)
    p.box(2, G + 9, 2, w - 3, G + 9, d - 3, PURPUR)
    p.box(3, G + 10, 3, w - 4, G + 10, d - 4, PURPUR_SLAB)
    for x in (2, w - 3):
        p.put(x, G + 10, 2, ENDURN_BRICKS)
        p.put(x, G + 11, 2, END_ROD_UP)
    # downstairs: kitchen and sitting room with one bed
    p.put(1, G + 1, 1, CRAFTING)
    p.put(2, G + 1, 1, BARREL)
    p.put(3, G + 1, 1, BARREL)
    p.box(5, G + 1, 1, 7, G + 2, 1, BOOKSHELF)
    p.box(3, G + 1, 3, 6, G + 1, 5, PURPLE_CARPET)
    for x in (3, 6):
        p.put(x, G + 3, 4, SOUL_LANTERN_HANGING)
    bed(p, 1, G + 1, 6, "north")                     # downstairs, along the west wall
    p.put(4, G, 4, VILLAGER_HEART)
    # upstairs: two beds, bookshelves, a carpet
    bed(p, 1, G + 5, 2, "north")
    bed(p, 3, G + 5, 2, "north")
    p.box(5, G + 5, 1, 6, G + 5, 1, BOOKSHELF)
    p.put(1, G + 5, d - 2, AMETHYST)
    p.box(3, G + 5, 4, 6, G + 5, 6, MAGENTA_CARPET)
    p.put(c, G + 7, 4, SOUL_LANTERN_HANGING)
    p.put(3, G + 4, 5, VILLAGER_HEART)
    p.put(6, G + 4, 5, VILLAGER_HEART)
    path(p, c)
    # porch: a little roof over the front door, held up by two log posts
    for x in (c - 2, c + 2):
        p.foundation(x, d + 1, x, d + 1)
        p.put(x, G, d + 1, VOID_LOG)
        p.box(x, G + 1, d + 1, x, G + 3, d + 1, VOID_LOG)
    p.box(c - 2, G + 4, d, c + 2, G + 4, d + 1, PURPUR_SLAB)
    return p


def endurn_tower():
    p = Piece((W, 12, D))
    p.foundation(1, 1, 5, 6)
    p.box(1, G, 1, 5, G, 5, ENDURN_BRICKS)           # floor
    p.box(1, G + 1, 1, 5, G + 6, 5, END_BRICKS)      # tall walls
    p.box(2, G + 1, 2, 4, G + 6, 4, AIR)
    for y in (G + 3, G + 6):
        p.box(1, y, 1, 5, y, 5, ENDURN_BRICKS)       # blue stripes
        p.box(2, y, 2, 4, y, 4, AIR)
    for x, z in [(1, 1), (5, 1), (1, 5), (5, 5)]:
        p.box(x, G + 1, z, x, G + 6, z, PURPUR_PILLAR)
    for x, z in [(3, 1), (1, 3), (5, 3)]:
        p.box(x, G + 4, z, x, G + 5, z, BLUE_GLASS)  # tall windows
    p.box(3, G + 1, 5, 3, G + 2, 5, AIR)             # doorway
    p.box(0, G + 7, 0, 6, G + 7, 6, PURPUR_SLAB)     # wide hat-shaped roof
    p.box(1, G + 7, 1, 5, G + 7, 5, PURPUR)
    p.box(2, G + 8, 2, 4, G + 8, 4, PURPUR_SLAB)
    p.put(3, G + 8, 3, ENDURN)
    p.put(3, G + 9, 3, END_ROD_UP)
    p.put(3, G + 1, 2, LANTERN)
    bed(p, 4, G + 1, 3, "north", BLUE_BED)           # along the east wall
    p.put(2, G, 3, VILLAGER_HEART)
    p.box(2, G, 6, 4, G, 6, END_BRICKS)              # doorstep between tower and path
    p.box(2, G + 1, 6, 4, G + 3, 6, AIR)
    path(p, 3)
    return p


def purpur_hut():
    p = Piece((W, 9, D))
    p.foundation(0, 0, 6, 6)
    p.box(0, G, 0, 6, G, 6, END_BRICKS)
    p.box(0, G + 1, 0, 6, G + 3, 6, PURPUR)
    p.box(1, G + 1, 1, 5, G + 3, 5, AIR)
    for x, z in [(2, 0), (4, 0), (0, 2), (0, 4), (6, 2), (6, 4)]:
        p.put(x, G + 2, z, MAGENTA_GLASS)
    p.box(3, G + 1, 6, 3, G + 2, 6, AIR)
    p.box(0, G + 4, 0, 6, G + 4, 6, BRICK_SLAB)      # flat roof with a little Endurn skylight
    p.box(1, G + 4, 1, 5, G + 4, 5, END_BRICKS)
    p.put(3, G + 4, 3, ENDURN)
    for x, z in [(0, 0), (6, 0), (0, 6), (6, 6)]:
        p.put(x, G + 5, z, END_ROD_UP)
    p.box(1, G + 1, 1, 5, G + 1, 2, CYAN_CARPET)
    p.put(5, G + 1, 5, CRAFTING)
    bed(p, 1, G + 1, 4, "north", BLUE_BED)           # along the west wall
    p.put(2, G, 3, VILLAGER_HEART)
    path(p, 3)
    return p


def endurn_forge():
    """The blacksmith: a workshop with an open front, a glowing forge and a smithing table."""
    p = Piece((W, 11, D))
    p.foundation(0, 0, 6, 6)
    p.box(0, G, 0, 6, G, 6, END_BRICKS)
    p.box(1, G, 1, 5, G, 5, ENDURN_BRICKS)
    p.box(0, G + 1, 0, 6, G + 4, 3, END_BRICKS)      # closed back half
    p.box(1, G + 1, 1, 5, G + 4, 3, AIR)
    p.box(0, G + 1, 4, 6, G + 4, 6, AIR)             # open front half...
    for x, z in [(0, 6), (6, 6), (0, 4), (6, 4)]:
        p.box(x, G + 1, z, x, G + 4, z, PURPUR_PILLAR)  # ...held up by pillars
    for x in (2, 4):
        p.put(x, G + 2, 0, BLUE_GLASS)
    p.box(0, G + 5, 0, 6, G + 5, 6, PURPUR)          # roof
    p.box(1, G + 6, 1, 5, G + 6, 5, BRICK_SLAB)
    p.box(2, G + 6, 1, 2, G + 7, 1, ENDURN_BRICKS)   # forge chimney
    p.put(2, G + 8, 1, END_ROD_UP)
    # the forge: a glowing Endurn block in an Endurn brick hearth
    p.box(1, G + 1, 1, 3, G + 1, 1, ENDURN_BRICKS)
    p.put(2, G + 1, 1, ENDURN)
    p.put(2, G + 2, 1, ENDURN_BRICKS)
    p.put(4, G + 1, 1, SMITHING)
    p.put(5, G + 1, 1, BARREL)
    p.put(5, G + 1, 2, BARREL)
    p.put(1, G + 1, 3, CRAFTING)
    p.put(3, G + 4, 5, SOUL_LANTERN_HANGING)
    bed(p, 5, G + 1, 5, "north", BLUE_BED)           # under the roof, by the east pillars
    p.put(3, G, 3, VILLAGER_HEART)                   # the blacksmith
    path(p, 3)
    return p


def chorus_garden():
    p = Piece((W, 6, D))
    p.foundation(0, 0, 6, 6)
    p.box(0, G, 0, 6, G, 6, END_BRICKS)
    p.box(1, G, 1, 5, G, 5, END_STONE)               # chorus only grows on End stone
    p.box(0, G + 1, 0, 6, G + 1, 6, BRICK_SLAB)      # low wall
    p.box(1, G + 1, 1, 5, G + 3, 5, AIR)
    p.box(3, G + 1, 6, 3, G + 1, 6, AIR)             # gate
    for x, z in [(1, 1), (5, 1), (1, 5), (5, 4)]:
        p.put(x, G + 1, z, CHORUS_FLOWER)
    p.put(3, G, 3, ENDURN_BRICKS)
    p.box(3, G + 1, 3, 3, G + 2, 3, PURPUR_PILLAR)   # lamp post
    p.put(3, G + 3, 3, ENDURN)
    bed(p, 4, G + 1, 5, "east")                      # the gardener sleeps under the stars
    p.put(3, G, 5, VILLAGER_HEART)                   # the gardener
    path(p, 3)
    return p


def endurn_hall():
    """The town hall: the biggest building, 11 x 9, with a spire and two villagers."""
    w, d = 11, 9
    p = Piece((w, 15, d + PATH))
    c = w // 2
    p.foundation(0, 0, w - 1, d - 1)
    p.box(0, G, 0, w - 1, G, d - 1, ENDURN_BRICKS)   # floor: blue rim...
    p.box(1, G, 1, w - 2, G, d - 2, END_BRICKS)      # ...brick inside
    p.box(c, G, 1, c, G, d - 2, ENDURN_BRICKS)       # blue carpet-line to the door
    p.box(0, G + 1, 0, w - 1, G + 5, d - 1, END_BRICKS)
    p.box(1, G + 1, 1, w - 2, G + 5, d - 2, AIR)
    p.box(0, G + 4, 0, w - 1, G + 4, d - 1, ENDURN_BRICKS)  # blue stripe
    p.box(1, G + 4, 1, w - 2, G + 4, d - 2, AIR)
    for x in (0, 3, 7, w - 1):                       # purpur pillars along the walls
        for z in (0, d - 1):
            p.box(x, G + 1, z, x, G + 5, z, PURPUR_PILLAR)
    for z in (0, 4, d - 1):
        for x in (0, w - 1):
            p.box(x, G + 1, z, x, G + 5, z, PURPUR_PILLAR)
    for x in (1, 2, 4, 6, 8, 9):                     # tall blue windows, front and back
        for z in (0, d - 1):
            if not (z == d - 1 and x in (4, 6)):
                p.box(x, G + 2, z, x, G + 3, z, BLUE_GLASS)
    for z in (2, 6):
        for x in (0, w - 1):
            p.box(x, G + 2, z, x, G + 3, z, BLUE_GLASS)
    p.box(c - 1, G + 1, d - 1, c + 1, G + 3, d - 1, AIR)  # wide doorway
    # stepped purpur roof with a spire on top
    p.box(0, G + 6, 0, w - 1, G + 6, d - 1, PURPUR)
    p.box(1, G + 7, 1, w - 2, G + 7, d - 2, PURPUR_SLAB)
    p.box(2, G + 7, 2, w - 3, G + 7, d - 3, PURPUR)
    p.box(3, G + 8, 3, w - 4, G + 8, d - 4, PURPUR_SLAB)
    p.box(c, G + 8, 4, c, G + 10, 4, PURPUR_PILLAR)
    p.put(c, G + 11, 4, ENDURN)
    p.put(c, G + 12, 4, END_ROD_UP)
    for x, z in [(0, 0), (w - 1, 0), (0, d - 1), (w - 1, d - 1)]:
        p.put(x, G + 7, z, END_ROD_UP)
    # inside: bookshelves, a long purpur counter, amethyst, lanterns
    p.box(1, G + 1, 1, w - 2, G + 2, 1, BOOKSHELF)
    p.box(c - 2, G + 1, 3, c + 2, G + 1, 3, PURPUR_SLAB_TOP)
    p.put(1, G + 1, d - 2, AMETHYST)
    p.put(w - 2, G + 1, d - 2, AMETHYST)
    p.box(2, G + 1, 5, 3, G + 1, 6, CYAN_CARPET)
    p.box(w - 4, G + 1, 5, w - 3, G + 1, 6, CYAN_CARPET)
    for x in (3, w - 4):
        p.put(x, G + 5, 4, SOUL_LANTERN_HANGING)
    bed(p, 1, G + 1, 6, "north", BLUE_BED)           # along the west wall
    bed(p, w - 2, G + 1, 6, "north", BLUE_BED)       # along the east wall
    p.put(2, G, 5, VILLAGER_HEART)
    p.put(w - 3, G, 5, VILLAGER_HEART)
    path(p, c)
    return p


PG = 4  # the big square has a deeper foundation too, so it fits on bumpier ground


def deepen(p, extra):
    """The same piece with `extra` more layers of End stone foundation under it."""
    sx, sy, sz = p.size
    q = Piece((sx, sy + extra, sz))
    q.blocks = [None] * len(q.blocks)
    for x in range(sx):
        for z in range(sz):
            for y in range(sy):
                b = p.blocks[p._index(x, y, z)]
                q.blocks[q._index(x, y + extra, z)] = b
            if p.get(x, 0, z) is not None:
                q.box(x, 0, z, x, extra - 1, z, END_STONE)
    return q


def plaza():
    """The town square: the Endurn Beacon on its 3x3 of Endurn blocks, benches and lamps."""
    return deepen(flat_plaza(), PG - G)


def flat_plaza():
    n = 17
    p = Piece((n, 10, n))
    c = n // 2
    p.foundation(0, 0, n - 1, n - 1)
    p.box(0, G, 0, n - 1, G, n - 1, END_BRICKS)
    p.box(0, G + 1, 0, n - 1, G + 7, n - 1, AIR)     # clear chorus plants off the square
    for i in range(n):                                # blue cross of Endurn bricks
        p.put(i, G, c, ENDURN_BRICKS)
        p.put(c, G, i, ENDURN_BRICKS)
    for i in range(3, n - 3):                         # and a blue ring around the beacon
        for j in (3, n - 4):
            p.put(i, G, j, ENDURN_BRICKS)
            p.put(j, G, i, ENDURN_BRICKS)
    p.box(c - 1, G, c - 1, c + 1, G, c + 1, ENDURN)  # glowing center (how the game finds villages)
    # The Endurn Beacon: a purpur column with an Endurn block and End rods on top.
    p.box(c, G + 1, c, c, G + 3, c, PURPUR_PILLAR)
    p.put(c, G + 4, c, ENDURN)
    p.put(c, G + 5, c, END_ROD_UP)
    for dx, dz in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        p.put(c + dx, G + 1, c + dz, BRICK_SLAB)
    for x, z in [(1, 1), (n - 2, 1), (1, n - 2), (n - 2, n - 2)]:  # lamp posts in the corners
        p.box(x, G + 1, z, x, G + 2, z, PURPUR_PILLAR)
        p.put(x, G + 3, z, ENDURN)
        p.put(x, G + 4, z, END_ROD_UP)
    for i in (5, n - 6):                             # purpur benches along each side
        for x, z in [(i, 1), (i, n - 2), (1, i), (n - 2, i)]:
            p.put(x, G + 1, z, PURPUR_SLAB)
    for x, z in [(4, 4), (n - 5, 4), (4, n - 5), (n - 5, n - 5)]:  # little moss beds
        p.put(x, G, z, END_MOSS)
    p.put(c + 3, G, c + 5, GOLEM_HEART)              # the village's Endurn Golem
    p.put(c - 5, G, c - 3, GOLEM_HEART)              # big towns get two golems
    p.put(c - 3, G, c - 5, VILLAGER_HEART)
    p.put(c + 5, G, c + 3, VILLAGER_HEART)
    return p


def small_plaza():
    """Backup square for villages where the big square doesn't fit (the old 11 x 11 one)."""
    n = 11
    p = Piece((n, 10, n))
    c = n // 2
    p.foundation(0, 0, n - 1, n - 1)
    p.box(0, G, 0, n - 1, G, n - 1, END_BRICKS)
    p.box(0, G + 1, 0, n - 1, G + 7, n - 1, AIR)
    for i in range(n):
        p.put(i, G, c, ENDURN_BRICKS)
        p.put(c, G, i, ENDURN_BRICKS)
    p.box(c - 1, G, c - 1, c + 1, G, c + 1, ENDURN)
    p.box(c, G + 1, c, c, G + 3, c, PURPUR_PILLAR)
    p.put(c, G + 4, c, ENDURN)
    p.put(c, G + 5, c, END_ROD_UP)
    for dx, dz in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        p.put(c + dx, G + 1, c + dz, BRICK_SLAB)
    for x, z in [(1, 1), (n - 2, 1), (1, n - 2), (n - 2, n - 2)]:
        p.box(x, G + 1, z, x, G + 2, z, PURPUR_PILLAR)
        p.put(x, G + 3, z, END_ROD_UP)
    p.put(c + 3, G, c + 3, GOLEM_HEART)
    p.put(c - 3, G, c - 3, VILLAGER_HEART)
    return p


STREET_LEN = 15       # from the big square's edge (9 blocks out) to the village's edge (23)
LONG_STREET_LEN = 17  # from the small square's edge (6 blocks out)
SG = 5                # streets have a deeper foundation, so they can stay level with the square


def street(length=STREET_LEN):
    """A street going out from the square (+z), 3 wide, with lamp posts beside it."""
    p = Piece((5, SG + 6, length))
    for z in range(length):
        p.box(1, 0, z, 3, SG - 1, z, END_STONE)
        p.box(1, SG, z, 3, SG, z, END_BRICKS)
        p.put(2, SG, z, ENDURN_BRICKS)
        p.box(1, SG + 1, z, 3, SG + 4, z, AIR)
    # lamp posts beside the street, where the houses aren't (see LAYOUT)
    for x, z in [(0, length - 5), (4, length - 14), (0, length - 1), (4, length - 1)]:
        p.box(x, 0, z, x, SG, z, END_STONE)
        p.box(x, SG + 1, z, x, SG + 2, z, PURPUR_PILLAR)
        p.put(x, SG + 3, z, ENDURN)
        p.put(x, SG + 4, z, END_ROD_UP)
    return p


def street_link():
    """One more block of street. Joins a street to the district beyond it (and fills the last
    block of the long street of a small-square village)."""
    p = Piece((3, SG + 5, 1))
    p.box(0, 0, 0, 2, SG - 1, 0, END_STONE)
    p.box(0, SG, 0, 2, SG, 0, END_BRICKS)
    p.put(1, SG, 0, ENDURN_BRICKS)
    p.box(0, SG + 1, 0, 2, SG + 4, 0, AIR)
    return p


def street_link3():
    """Three blocks of street in one piece (fills the gap between the small square and a street)."""
    p = Piece((3, SG + 5, 3))
    p.box(0, 0, 0, 2, SG - 1, 2, END_STONE)
    p.box(0, SG, 0, 2, SG, 2, END_BRICKS)
    p.box(1, SG, 0, 1, SG, 2, ENDURN_BRICKS)
    p.box(0, SG + 1, 0, 2, SG + 4, 2, AIR)
    return p


def district_square():
    """A district's own little square: the small square on a deeper foundation, so it fits on
    bumpier ground. A district that grew without a town center is a hamlet around this square."""
    return deepen(small_plaza(), PG - G)


def lamp():
    p = Piece((3, 7, 3))
    p.foundation(0, 0, 2, 2)
    p.box(0, G, 0, 2, G, 2, END_BRICKS)
    p.box(0, G + 1, 0, 2, G + 4, 2, AIR)
    p.box(1, G + 1, 1, 1, G + 2, 1, PURPUR_PILLAR)
    p.put(1, G + 3, 1, ENDURN)
    p.put(1, G + 4, 1, END_ROD_UP)
    return p


def moss_patch():
    p = Piece((5, 5, 5))
    p.foundation(0, 0, 4, 4)
    p.box(0, G, 0, 4, G, 4, END_MOSS)
    for x, z in [(0, 0), (4, 0), (0, 4), (4, 4)]:
        p.put(x, G, z, END_STONE)
    p.box(0, G + 1, 0, 4, G + 2, 4, AIR)
    p.put(2, G, 2, END_STONE)
    p.put(2, G + 1, 2, CHORUS_FLOWER)
    return p


PIECES = {
    "voidwood_cottage": voidwood_cottage, "voidwood_house": voidwood_house,
    "purpur_townhouse": purpur_townhouse, "voidwood_manor": voidwood_manor,
    "endurn_tower": endurn_tower, "purpur_hut": purpur_hut, "endurn_forge": endurn_forge,
    "chorus_garden": chorus_garden, "endurn_hall": endurn_hall,
    "plaza": plaza, "small_plaza": small_plaza, "street": street,
    "long_street": lambda: street(LONG_STREET_LEN), "street_link": street_link,
    "street_link3": street_link3, "district_square": district_square,
    "lamp": lamp, "moss_patch": moss_patch,
}
# What each kind of spot can hold: {design: how likely}
STREET_HOUSES = {"voidwood_cottage": 3, "voidwood_house": 3, "purpur_townhouse": 3,
                 "purpur_hut": 2, "endurn_tower": 2, "endurn_forge": 2}
CORNER_BUILDINGS = {"endurn_hall": 3, "voidwood_manor": 3, "voidwood_house": 1,
                    "endurn_forge": 2, "chorus_garden": 2}
DISTRICT_ENDS = {"voidwood_manor": 3, "endurn_hall": 2, "chorus_garden": 1}
DECOR = {"lamp": 3, "moss_patch": 2}

# The layout, drawn for the street that goes SOUTH from the square (+z); the game copies it
# for the other 3 streets by turning it. (x, z) = the spot's center, door = which way its door
# faces. The square is 17 x 17 (x and z from -8 to 8).
LAYOUT = [
    # (spot, x, z, door, designs, backup designs if nothing fits)
    ("street", 0, 9 + STREET_LEN // 2, "south", {"street": 1}, None),
    # Fillers for a village with the small square, whose streets leave a little bare ground:
    # they only fit where no street (or big square) already is.
    ("gap_a", 0, 23, "south", {"street_link": 1}, None),  # after the long street (which ends at 22)
    ("gap_b", 0, 7, "south", {"street_link3": 1}, None),  # between the small square and a normal street
    ("house_a", 7, 13, "west", STREET_HOUSES, DECOR),     # right of the street, near the square
    ("house_b", -7, 20, "east", STREET_HOUSES, DECOR),    # left of the street, further out
    ("corner", 18, 18, "west", CORNER_BUILDINGS, DECOR),  # between this street and the next
    ("decor_a", 6, 20, None, DECOR, None),
    ("decor_b", -5, 12, None, DECOR, None),
]
# The district beyond the end of the south street (z = 24 and further), drawn the same way,
# still measured from the middle of the square. The game copies it for the other 3 sides.
# IMPORTANT: street_b must stay exactly at (0, DISTRICT_OUT), the middle of the district's own
# feature. The district only grows if that stretch of street fits, and everything else is
# then placed around it (see where the district features are made, below).
DISTRICT = [
    ("link_a", 0, 24, "south", {"street_link": 1}, None), # joins the town's street to the district
    ("link_b", 0, 25, "south", {"street_link": 1}, None),
    ("street_a", 0, 33, "south", {"street": 1}, None),    # z = 26..40
    ("street_b", 0, DISTRICT_OUT, "south", {"street": 1}, None),   # z = 41..55
    ("house_a", 7, 30, "west", STREET_HOUSES, DECOR),
    ("house_b", -7, 38, "east", STREET_HOUSES, DECOR),
    ("house_c", 7, 46, "west", STREET_HOUSES, DECOR),
    ("house_d", -7, 52, "east", STREET_HOUSES, DECOR),
    ("green", 0, 61, None, {"district_square": 1}, DECOR),   # the district's own little square
    ("end", 11, 61, "west", DISTRICT_ENDS, DECOR),        # a big building beside that square
    ("decor_a", -6, 29, None, DECOR, None),
    ("decor_b", 6, 38, None, DECOR, None),
    ("decor_c", -6, 46, None, DECOR, None),
    ("decor_d", 6, 53, None, DECOR, None),
]
# Build order inside a feature: streets first (long and flat), then big buildings, houses, decorations.
ORDER = {"street": 0, "link": 1, "gap": 1, "green": 2, "corner": 3, "end": 3, "house": 4, "decor": 5}


def turn(x, z, k):
    """Turn a spot k quarter-turns clockwise around the square (south -> west -> north)."""
    for _ in range(k):
        x, z = -z, x
    return x, z


def turn_dir(d, k):
    order = ["north", "east", "south", "west"]
    return order[(order.index(d) + k) % 4]


def kind(spot):
    return next(k for k in ORDER if spot.startswith(k))


# --- Layout check: nothing overlaps, everything stays within reach of its own feature ---
def footprint(name, x, z, door):
    sx, _, sz = PIECES[name]().size
    if door in ("east", "west"):
        sx, sz = sz, sx
    return x - sx // 2, z - sz // 2, x + (sx - 1) // 2, z + (sz - 1) // 2


def plan_layout():
    """Every spot of a whole village, grouped by the feature that builds it:
    {"center": [...], "district0": [...], ...}, each spot = (name, kind, x, z, door, designs, backup)
    with x, z measured from the middle of the square. Also prints the plan."""
    groups = {"center": [("plaza", "plaza", 0, 0, None, {"plaza": 1}, None)]}
    centers = {"center": (0, 0)}
    for k in range(4):
        for spot, x, z, door, designs, backup in LAYOUT:
            tx, tz = turn(x, z, k)
            groups["center"].append((f"{spot}{k}", kind(spot), tx, tz, turn_dir(door, k) if door else None, designs, backup))
        centers[f"district{k}"] = turn(0, DISTRICT_OUT, k)
        groups[f"district{k}"] = []
        for spot, x, z, door, designs, backup in DISTRICT:
            tx, tz = turn(x, z, k)
            entry = (f"d{k}_{spot}", kind(spot), tx, tz, turn_dir(door, k) if door else None, designs, backup)
            # A feature reaches 24 blocks toward -x / -z but only 23 toward +x / +z, so the
            # link block belongs to whichever side can reach it.
            cx, cz = centers[f"district{k}"]
            mine = -24 <= tx - cx <= 23 and -24 <= tz - cz <= 23
            groups[f"district{k}" if mine else "center"].append(entry)
    lo = min(min(x, z) for g in groups.values() for _, _, x, z, *_ in g) - 12
    hi = max(max(x, z) for g in groups.values() for _, _, x, z, *_ in g) + 12
    grid = [[" "] * (hi - lo + 1) for _ in range(hi - lo + 1)]
    boxes = []
    for group, spots in groups.items():
        cx, cz = centers[group]
        for spot, knd, x, z, door, designs, _ in spots:
            reach_back = 24 if knd == "link" else REACH
            for name in designs:
                x1, z1, x2, z2 = footprint(name, x, z, door)
                assert cx - reach_back <= x1 and x2 <= cx + REACH and cz - reach_back <= z1 and z2 <= cz + REACH, \
                    f"{spot}/{name} reaches too far from its {group}"
                if knd != "gap":   # (the gap filler is meant to bump into a normal street)
                    boxes.append((spot, x1, z1, x2, z2))

            def area(name):
                x1, z1, x2, z2 = footprint(name, x, z, door)
                return (x2 - x1 + 1) * (z2 - z1 + 1)
            x1, z1, x2, z2 = footprint(max(designs, key=area), x, z, door)
            ch = "#" if knd == "plaza" else knd[0].upper() if group == "center" else knd[0]
            for gz in range(z1, z2 + 1):
                for gx in range(x1, x2 + 1):
                    grid[gz - lo][gx - lo] = ch
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[0] != b[0] and a[1] <= b[3] and b[1] <= a[3] and a[2] <= b[4] and b[2] <= a[4]:
                raise SystemExit(f"layout overlap: {a} and {b}")
    print("Village plan (# square, S street, H houses, C corner lots, D decorations;")
    print("              small letters = the 4 districts: g = its little square, e = the big building beside it):")
    for row in grid:
        if "".join(row).strip():
            print("  " + "".join(row))
    return groups, centers


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def feature(fid, kind, body):
    write_json(FEAT_DIR / f"{fid}.json", {
        "format_version": "1.21.60",
        f"minecraft:{kind}": {"description": {"identifier": f"endx:{fid}"}, **body},
    })


# Blocks a piece may be built over. Leaves, vines and void stone fields are fine (the piece
# just replaces them); tree trunks, other houses and End cities are left alone.
REPLACEABLE = ["minecraft:air", "minecraft:end_stone", "endx:end_moss",
               "minecraft:chorus_plant", "minecraft:chorus_flower",
               "endx:voidwood_leaves", "endx:void_vine", "endx:void_stone", "endx:void_crystal"]
# End Plains ground and plants can be built over too (only listed once those blocks are in the pack).
_pack_blocks = "".join(f.read_text(encoding="utf-8") for f in (bp / "blocks").glob("**/*.json"))
REPLACEABLE += [b for b in ("endx:end_grass", "endx:end_grass_tuft", "endx:tall_end_grass", "endx:starbloom")
                if f'"{b}"' in _pack_blocks]


def structure_feature(fid, structure, facing, steepness, ground=G):
    feature(fid, "structure_template_feature", {
        "structure_name": f"endx:{structure}",
        "facing_direction": facing,
        "rotate_around_center": True,
        "ground_level": ground,
        "constraints": {
            "grounded": {},
            "leveled": {"max_steepness": steepness},
            "block_intersection": {
                "block_allowlist": REPLACEABLE,
                "only_check_intersection_for_motion_blocking_blocks": True,
            },
        },
    })


def snap(fid, target, search=14):
    feature(fid, "snap_to_surface_feature", {
        "feature_to_snap": f"endx:{target}",
        "vertical_search_range": search,
        "surface": "floor",
        "embed_in_surface": True,
    })


def scatter(fid, target, x, z, y=6):
    feature(fid, "scatter_feature", {
        "places_feature": f"endx:{target}",
        "distribution": {"iterations": 1, "x": x, "y": y, "z": z},
    })


STEEPNESS = {"plaza": PG, "small_plaza": 2, "district_square": PG, "street": 3, "long_street": 3,
             "endurn_hall": 3, "voidwood_manor": 3, "lamp": 2, "moss_patch": 2}
# How many layers of each piece are hidden foundation (the rest have G).
GROUND = {"street": SG, "long_street": SG, "street_link": SG, "street_link3": SG, "district_square": PG}

groups, centers = plan_layout()

# Remove old generated files so renamed pieces don't linger.
for old in (list(FEAT_DIR.glob("end_village*.json")) + list(STRUCT_DIR.glob("village_*.mcstructure"))
            + list(RULE_DIR.glob("end_village*.json"))):
    old.unlink()

# Structures
for name, build in PIECES.items():
    build().save(STRUCT_DIR / f"village_{name}.mcstructure")

# One structure feature per design and door direction (only the ones the layout uses).
made = set()


def placed(name, door, level=False):
    """A structure feature for this design and door direction. level=True: a street placed level
    with the square (allowed on bumpier ground, its deep foundation fills the gap)."""
    fid = f"end_village_{name}_{door}" + ("_level" if level else "")
    if fid not in made:
        made.add(fid)
        structure_feature(fid, f"village_{name}", door, SG if level else STEEPNESS.get(name, 3),
                          GROUND.get(name, G))
    return fid


def slot(spot, knd, x, z, door, designs, backup, long_street=None):
    """The features for one spot: it picks a design, snaps to the ground at its offset (x, z from
    the middle of the feature that builds it), and if nothing fits, tries its backup designs.
    Returns the id of the feature to run."""
    if knd == "street":
        # Streets: level with the square if the ground allows (no steps), else one step down or
        # up, else just on the ground. The long street is for the small square (next to the big
        # square it bumps into it and fails).
        tries = ["level", "down", "up", "ground"]
        if long_street:
            scatter(f"end_village_{spot}_long", placed("long_street", door, True), *long_street, y=0)
            tries.insert(0, "long")
        scatter(f"end_village_{spot}_level", placed("street", door, True), x, z, y=0)
        scatter(f"end_village_{spot}_down", placed("street", door, True), x, z, y=-1)
        scatter(f"end_village_{spot}_up", placed("street", door, True), x, z, y=1)
        snap(f"end_village_snap_{spot}", placed("street", door))
        scatter(f"end_village_{spot}_ground", f"end_village_snap_{spot}", x, z)
        feature(f"end_village_slot_{spot}", "aggregate_feature", {
            "features": [f"endx:end_village_{spot}_{t}" for t in tries],
            "early_out": "first_success",
        })
        return f"endx:end_village_slot_{spot}"

    def pick(fid, options):
        picks = [[f"endx:{placed(n, door or 'random')}", w] for n, w in options.items()]  # decor: any way
        feature(fid, "weighted_random_feature", {"features": picks})
        return fid
    first = pick(f"end_village_pick_{spot}", designs)
    snap(f"end_village_snap_{spot}", first)
    target = f"end_village_snap_{spot}"
    if backup:
        snap(f"end_village_snap_{spot}_backup", pick(f"end_village_pick_{spot}_backup", backup))
        feature(f"end_village_try_{spot}", "aggregate_feature", {
            "features": [f"endx:end_village_snap_{spot}", f"endx:end_village_snap_{spot}_backup"],
            "early_out": "first_success",
        })
        target = f"end_village_try_{spot}"
    scatter(f"end_village_slot_{spot}", target, x, z)
    return f"endx:end_village_slot_{spot}"


def slots(group):
    """All the slot features of the town center or of one district, in building order."""
    cx, cz = centers[group]
    ids = []
    for spot, knd, x, z, door, designs, backup in sorted(groups[group], key=lambda s: ORDER.get(s[1], 0)):
        if knd == "plaza":
            continue
        long_street = turn(0, 6 + LONG_STREET_LEN // 2, int(spot[-1])) if group == "center" and knd == "street" else None
        ids.append(slot(spot, knd, x - cx, z - cz, door, designs, backup, long_street))
    return ids


# The town center. The square must fit, or there's no village (the small square is the backup).
structure_feature("end_village_plaza", "village_plaza", "south", PG, PG)
structure_feature("end_village_small_plaza", "village_small_plaza", "south", 2)
snap("end_village_plaza_snap", "end_village_plaza", search=8)
snap("end_village_small_plaza_snap", "end_village_small_plaza", search=8)
# Last try: the small square on a deep foundation, which fits on bumpier ground.
structure_feature("end_village_deep_plaza", "village_district_square", "south", PG, PG)
snap("end_village_deep_plaza_snap", "end_village_deep_plaza", search=8)
feature("end_village_square", "aggregate_feature", {
    "features": ["endx:end_village_plaza_snap", "endx:end_village_small_plaza_snap",
                 "endx:end_village_deep_plaza_snap"],
    "early_out": "first_success",
})
feature("end_village_houses", "aggregate_feature", {"features": slots("center"), "early_out": "none"})
feature("end_village", "sequence_feature", {
    "features": ["endx:end_village_square", "endx:end_village_houses"],
})
# The 4 districts (each is its own feature, growing from the chunk DISTRICT_OUT blocks out).
for k in range(4):
    ids = slots(f"district{k}")
    street = f"endx:end_village_slot_d{k}_street_b"
    assert street in ids and centers[f"district{k}"] == turn(0, DISTRICT_OUT, k)
    feature(f"end_village_district{k}_rest", "aggregate_feature", {
        "features": [i for i in ids if i != street], "early_out": "none"})
    # A district only grows if its middle stretch of street fits: without a street it would
    # just be houses in the middle of nowhere. That street sits exactly on the feature's own
    # middle, because the game places the rest starting from wherever the street ended up.
    feature(f"end_village_district{k}", "sequence_feature", {
        "features": [street, f"endx:end_village_district{k}_rest"]})


def village_here(dx, dz):
    """Molang: is the chunk (dx, dz) blocks away from this one the middle of a village?
    Outer End islands only (never the main dragon island). Each VILLAGE_CELL x VILLAGE_CELL
    square of chunks has one village chunk, picked by scrambling the square's position - so the
    town center and its districts, which each ask this about the same chunk, always agree.
    (Only whole numbers below 16 million are used, which the game adds up exactly.)"""
    def shifted(axis, d):
        return f"variable.world{axis}" if d == 0 else f"(variable.world{axis} {'+' if d > 0 else '-'} {abs(d)})"
    vx, vz = shifted("x", dx), shifted("z", dz)
    outer = f"(math.abs({vx}) > 600 || math.abs({vz}) > 600)"
    n = VILLAGE_CELL
    chunk = {"x": f"math.floor({vx} / 16)", "z": f"math.floor({vz} / 16)"}
    cell = {k: f"math.floor({c} / {n})" for k, c in chunk.items()}        # which square
    inside = {k: f"({chunk[k]} - {cell[k]} * {n})" for k in chunk}        # 0..n-1: where in the square
    a, b = (f"math.mod(math.mod({cell[k]}, 512) + 512, 512)" for k in "xz")
    t = f"math.mod({a} * 311 + {b} * 127 + 17, 509)"                      # three rounds of scrambling
    u = f"math.mod({t} * {t} + {a} * 37 + {b} * 91, 499)"
    v = f"math.mod({u} * {u} + {t} * 7 + 3, 487)"
    spots, first = VILLAGE_JITTER, (n - VILLAGE_JITTER) // 2              # the middle chunks only
    pick_x = f"({first} + math.mod({v}, {spots}))"
    pick_z = f"({first} + math.mod(math.floor({v} / {spots}), {spots}))"
    return f"({outer} && {inside['x']} == {pick_x} && {inside['z']} == {pick_z})"


def village_chunk_of_cell(gx, gz):
    """The same sum in Python (used to print examples): the village chunk of square gx, gz."""
    n = VILLAGE_CELL
    a, b = gx % 512, gz % 512
    t = (a * 311 + b * 127 + 17) % 509
    u = (t * t + a * 37 + b * 91) % 499
    v = (u * u + t * 7 + 3) % 487
    spots, first = VILLAGE_JITTER, (n - VILLAGE_JITTER) // 2
    return gx * n + first + v % spots, gz * n + first + (v // spots) % spots


def rule(rule_id, places, dx, dz):
    write_json(RULE_DIR / f"{rule_id}.json", {
        "format_version": "1.13.0",
        "minecraft:feature_rules": {
            "description": {"identifier": f"endx:{rule_id}", "places_feature": f"endx:{places}"},
            "conditions": {
                "placement_pass": "surface_pass",
                "minecraft:biome_filter": [{"test": "has_biome_tag", "operator": "==", "value": "the_end"}],
            },
            "distribution": {
                "iterations": 1,
                "coordinate_eval_order": "xzy",
                "x": 8,
                "z": 8,
                "y": f"{village_here(dx, dz)} ? query.heightmap(variable.worldx, variable.worldz) + 2 : 250",
            },
        },
    })


rule("end_village_rule", "end_village", 0, 0)
for k in range(4):
    cx, cz = centers[f"district{k}"]
    rule(f"end_village_district{k}_rule", f"end_village_district{k}", -cx, -cz)

n_buildings = sum(1 for g in groups.values() for s in g if s[1] in ("house", "corner", "end"))
print(f"Built {len(PIECES)} pieces; a village has room for {n_buildings} buildings.")
near = sorted((abs(cx) + abs(cz), cx * 16 + 8, cz * 16 + 8)
              for cx, cz in (village_chunk_of_cell(gx, gz) for gx in range(-20, 20) for gz in range(-20, 20))
              if abs(cx * 16 + 8) > 600 or abs(cz * 16 + 8) > 600)[:6]
print("Villages try to grow at (x, z):", ", ".join(f"{x} {z}" for _, x, z in near), "... (any seed)")
