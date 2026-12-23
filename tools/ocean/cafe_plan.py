"""The Aquarium Café: where it is built (a part added to shack.PARTS / LOOSE / STILTS) and the places its script needs.

The family asked (2026-12-18): "Let's also add an aquarium cafe upgrade where you need to hire a worker if you are
going to sell to customers, it's closed without a worker".

Plan coordinates as in shack.py: x across (-x is the aquarium's side), y up from the deck (the floor block is y 0,
you stand at y 1), z out to sea. A square (x, z) runs from x to x + 1.

    aq_cafe   a little room on the land side of the Aquarium (x -22..-17, z 6..12): white walls, a pink and white
              striped roof. Its sea-side wall IS the aquarium's glass (z 13): the snack spots look straight into the
              Big Blue Tank and the Coral Tank. You come in from the deck through a gap in the railing (-9, 12) and
              along a plank walkway (z 12, x -16..-10) squeezed between the Lighthouse's platform (z <= 11) and the
              aquarium's wall (z >= 13), through a doorway at (-17, 12).

    Inside (z runs from the back wall to the tank glass):
        z 6    the back wall: the kitchen (a smoker, a barrel) and three menu boards (wall signs at y 3)
        z 7    behind the counter: the worker stands at (-20, 7), facing the customers
        z 8    the counter: three ocean:cafe_counter blocks (x -21..-19), a gap at x -18 to get behind it. Over it
               (y 2..3) the script pulls down a striped shutter while the café is closed.
        z 9    customers stand at the counter (x -21..-19, facing it)
        z 10   room to walk; the OPEN / CLOSED board (ocean:cafe_sign) at (-21, 11)
        z 12   the snack spots by the tank glass (x -21..-19); x -18 is the way in

Why there: it is the one free corner that touches the aquarium without being in anybody's way. The Lighthouse (and
its air box, x -16..-10, z 5..11), the aquarium and all its floors (z 13..23, the stairwell annex x -9..-7 z 17..23,
the basement's window strip x -25..-23), the rides (the Giant Slide annex z 24..26), the Boat Port and its boat
(shack.BOAT_ROOM, z 26..30), the workers' fishing spots and the deck's paths are all elsewhere; check() below proves
it against every part in the plan, whatever a world has bought. FOOTPRINT ends at x -22, so the café's far wall is
x -22 (no further).

This is a light module (plain data): shack.py loads it at its very end. Numbers and words: cafe_gen.py.
"""
from . import shack
from .shack import AIR, stand, lantern, sign, barrel

PART = "aq_cafe"
WALL = "minecraft:smooth_quartz"
POST = "minecraft:pink_terracotta"
FLOOR_A, FLOOR_B = "minecraft:white_concrete", "minecraft:pink_concrete"
ROOF_A, ROOF_B = "minecraft:pink_wool", "minecraft:white_wool"
WINDOW = "minecraft:glass_pane"
WALKWAY = shack.PLANKS
COUNTER = "ocean:cafe_counter"
BOARD = "ocean:cafe_sign"
# the shutter the script pulls down over the counter while the café is closed (stripes, one block per square)
SHUTTER = ["minecraft:pink_wool", "minecraft:white_wool", "minecraft:pink_wool"]

X0, X1, Z0, Z1 = -22, -17, 6, 12            # the room's outside walls (the +z side is the aquarium's glass at z 13)
WALK_X0, WALK_X1 = -16, -10                  # the walkway (z 12)
GAP = (-9, 1, 12)                            # the gap in the deck's railing
DOOR = (X1, Z1)                              # the doorway (y 1..2), a lintel over it
STAND = (-20, 7, "+z")                       # where the worker stands, and the way they look
COUNTERS = [(-21, 8), (-20, 8), (-19, 8)]
CUSTOMERS = [(-20, 9, "-z"), (-21, 9, "-z"), (-19, 9, "-z")]       # (best first)
SNACKS = [(-20, 12, "+z"), (-21, 12, "+z"), (-19, 12, "+z")]       # looking into the tanks
QUEUE = (-18, 10)                            # where a visitor waits for a free place at the counter
INSIDE = (-18, 12)                           # the square just inside the doorway
BOARD_AT = (-21, 1, 11, "+x")                # the OPEN / CLOSED board (facing the doorway)
OUTSIDE_SIGN = (WALK_X0, 3, Z1, "+x")        # on the lintel, facing the walkway
MENU_SIGNS = [(-21, 3, 7), (-20, 3, 7), (-19, 3, 7)]                # on the back wall, facing the customers
KITCHEN = [(-21, 1, 6), (-18, 1, 6)]          # (a smoker, a barrel: part of the back wall)

CAFE = [
    (AIR, X0, 1, Z0, X1, 4, Z1),                                       # make room
    (AIR, WALK_X0, 1, Z1, WALK_X1, 3, Z1),
    (AIR, *GAP, *GAP),                                                 # a gap in the deck's railing: the way in
    (FLOOR_B, X0, 0, Z0, X1, 0, Z1),
    *[(FLOOR_A, x, 0, z, x, 0, z) for x in range(X0 + 1, X1) for z in range(Z0 + 1, Z1 + 1) if (x + z) % 2 == 0],
    (WALKWAY, WALK_X0, 0, Z1, WALK_X1, 0, Z1),
    # the walls (the doorway in the +x wall at z 12, under a lintel), pink corner posts, windows
    (WALL, X0, 1, Z0, X1, 3, Z0),
    (WALL, X0, 1, Z0, X0, 3, Z1),
    (WALL, X1, 1, Z0, X1, 3, Z1 - 1),
    (WALL, X1, 3, Z1, X1, 3, Z1),
    *[(POST, x, 1, z, x, 3, z) for x, z in ((X0, Z0), (X1, Z0), (X0, Z1), (X1, Z1 - 1))],
    (WINDOW, X0, 2, 8, X0, 2, 10), (WINDOW, X1, 2, 8, X1, 2, 9),
    # the roof: pink and white stripes
    *[(ROOF_A if (x - X0) % 2 == 0 else ROOF_B, x, 4, Z0, x, 4, Z1) for x in range(X0, X1 + 1)],
    # the kitchen in the back wall, the counter, the board
    (stand("minecraft:smoker", "+z"), *KITCHEN[0], *KITCHEN[0]),
    (barrel(), *KITCHEN[1], *KITCHEN[1]),
    *[(stand(COUNTER, "+z"), x, 1, z, x, 1, z) for x, z in COUNTERS],
    (stand(BOARD, BOARD_AT[3]), *BOARD_AT[:3], *BOARD_AT[:3]),
    # the menu boards (the script writes the treats and their prices on them) and the name over the door
    *[(sign("+z", "~ Menu ~"), *p, *p) for p in MENU_SIGNS],
    (sign(OUTSIDE_SIGN[3], "Aquarium\nCafé"), *OUTSIDE_SIGN[:3], *OUTSIDE_SIGN[:3]),
    # lights
    (lantern(True), -20, 3, 10, -20, 3, 10), (lantern(True), -18, 3, 12, -18, 3, 12),
]
shack.PARTS[PART] = CAFE
shack.LOOSE.add(PART)
shack.STILTS[PART] = [(X0, Z0), (X1, Z0), (X0, Z1), (X1, Z1), (-13, Z1)]

# Places the script needs (cafe_gen.py writes them into scripts/cafe_table.js).
SPOTS = {
    "part": PART, "box": [X0, X1, Z0, Z1], "gap": list(GAP), "door": list(DOOR), "inside": list(INSIDE),
    "queue": list(QUEUE), "stand": list(STAND), "counters": [list(c) for c in COUNTERS],
    "customers": [list(c) for c in CUSTOMERS], "snacks": [list(c) for c in SNACKS],
    "shutter": [[x, y, z] for x, z in COUNTERS for y in (2, 3)], "shutter_blocks": SHUTTER,
    "board": list(BOARD_AT), "outside": list(OUTSIDE_SIGN), "menu": [list(p) for p in MENU_SIGNS],
    "walkway": [WALK_X0, WALK_X1, Z1], "deck": [-8, Z1],
}


# ------------------------------------------------------------------------------------------ checks
def _cells(box):
    _, x0, y0, z0, x1, y1, z1 = box
    return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


def _id(spec):
    return spec if isinstance(spec, str) else spec[1]


def check():
    """The café collides with nothing else in the plan (any part, any floor, whatever is bought), it can be walked
    to from the deck, and everything the script uses is where the script expects it."""
    mine = set()
    for b in CAFE:
        mine.update(_cells(b))
    spare = getattr(shack, "SPARE", set())
    full = {}
    for name, boxes in shack.PARTS.items():
        if name in spare:
            continue
        for b in boxes:
            for c in _cells(b):
                full[c] = (name, _id(b[0]))
            if name == PART:
                continue
            # 1. nothing of any other part (not even its air: a mend of it would wipe the café) inside the café's
            #    boxes - except the deck's railing, where the café's gap is
            for c in _cells(b):
                if c in mine:
                    assert name == "base" and c == GAP, f"the café overlaps {name} at {c}"
    # ...nor under it: no other part's stilts in the café's columns, and the café's stilts stand in nobody's way
    cols = {(x, z) for x, _, z in mine}
    for name, posts in shack.STILTS.items():
        if name == PART:
            continue
        for x, z in posts:
            assert (x, z) not in cols or (x, z) == (GAP[0], GAP[2]), f"{name}'s stilt at {(x, z)} is under the café"
    for x, z in shack.STILTS[PART]:
        assert not any(c[0] == x and c[2] == z and c[1] < 0 for c in full if full[c][0] != PART), (x, z)
    # the Boat Port and its boat, the basement's window strip
    bx0, bx1, bz0, bz1 = shack.BOAT_ROOM
    assert not any(bx0 <= x <= bx1 and bz0 <= z <= bz1 for x, z in cols), "the café is in the boats' room"
    from . import aquarium_floors
    strip = getattr(aquarium_floors, "WINDOW_STRIP", None)
    if strip:
        sx0, sx1, sz0, sz1 = strip[:4]
        assert not any(sx0 <= x <= sx1 and sz0 <= z <= sz1 for x, z in cols), "the café is on the basement's window strip"
    fx0, fx1, fz0, fz1 = shack.FOOTPRINT
    assert all(fx0 <= x <= fx1 and fz0 <= z <= fz1 for x, z in cols), "the café is outside the footprint"
    # 2. walking: from the deck (by the aquarium's door) to the doorway, every customer and snack spot, the queue
    #    square, and (round the end of the counter) the worker's place; the counter stands between the worker and
    #    the customers
    solid = lambda p: p in full and full[p][1] != "minecraft:air"
    soft = lambda p: not solid(p) or any(k in full[p][1] for k in ("carpet", "_sign", "ladder"))
    walk = lambda x, z: solid((x, 0, z)) and soft((x, 1, z)) and soft((x, 2, z))
    seen, todo = set(), [tuple(shack.AQUARIUM_SPOTS["deck"])]
    while todo:
        c = todo.pop()
        if c in seen or not walk(*c):
            continue
        seen.add(c)
        todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    for name, (x, z) in [("the doorway", DOOR), ("inside", INSIDE), ("the queue", QUEUE), ("the worker", STAND[:2])] + \
            [("a customer", c[:2]) for c in CUSTOMERS] + [("a snack spot", c[:2]) for c in SNACKS]:
        assert (x, z) in seen, f"nobody can walk to {name} at {(x, z)}"
    for x, z in COUNTERS:
        assert full[(x, 1, z)][1] == COUNTER and not solid((x, 2, z)) and not solid((x, 3, z)), (x, z)
        assert (x, z - 1) in seen and (x, z + 1) in seen, f"the counter at {(x, z)}: no room behind or in front"
    assert STAND[1] < COUNTERS[0][1] < CUSTOMERS[0][1], "the counter must be between the worker and the customers"
    # 3. the snack spots look at the aquarium's glass; the signs hang on something solid; lanterns hang from the roof
    for x, z, look in SNACKS:
        assert look == "+z" and "glass" in full[(x, 1, z + 1)][1], f"the snack spot {(x, z)} does not look into a tank"
    back = {"+x": (-1, 0), "-x": (1, 0), "+z": (0, -1), "-z": (0, 1)}
    for b in CAFE:
        s = b[0]
        if isinstance(s, tuple) and s[0] == "sign":
            dx, dz = back[s[2]]
            x, y, z = b[1:4]
            assert solid((x + dx, y, z + dz)), f"the sign at {(x, y, z)} hangs on nothing"
            assert full[(x + dx, y, z + dz)][0] == PART, f"the sign at {(x, y, z)} hangs on another part (a mend would drop it)"
        if isinstance(s, tuple) and s[0] == "lantern" and s[2]:
            assert solid((b[1], b[2] + 1, b[3])), f"the lantern at {b[1:4]} hangs from nothing"
    # 4. nobody else's places are in the café (fishing spots, the aquarium's spots)
    for x, y, z, _ in shack.SPOTS["fishing"]:
        assert (x, z) not in cols, f"the café is on fishing spot {(x, z)}"
    return True
