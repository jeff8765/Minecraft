"""The Fishing Shack's plan -> scripts/shack_table.js (the script builds it box by box, turned to face the sea),
and the upgrades table -> scripts/upgrades_table.js. Plans: tools/ocean/shack.py, upgrades: tools/ocean/upgrades.py."""
import json

from . import shack
from .common import grid, outline
from .upgrades import UPGRADES, HIRE, MARKET, HOOKS, TRAINING, MAGNET, CHUM

DIRS = {"+x", "-x", "+z", "-z"}


def _spec(block):
    if isinstance(block, str):
        return {"k": "plain", "id": block}
    kind = block[0]
    if kind == "stairs":
        return {"k": "stairs", "id": block[1], "dir": block[2], "top": block[3]}
    if kind == "face":
        return {"k": "face", "id": block[1], "dir": block[2]}
    if kind == "bed":
        return {"k": "bed", "id": block[1], "dir": block[2]}
    if kind == "log":
        return {"k": "log", "id": block[1], "axis": block[2]}
    if kind == "slab":
        return {"k": "slab", "id": block[1], "top": block[2]}
    if kind == "lantern":
        return {"k": "lantern", "id": block[1], "hanging": block[2]}
    if kind == "ladder":
        return {"k": "ladder", "id": block[1], "dir": block[2]}
    if kind == "sign":
        return {"k": "sign", "id": block[1], "dir": block[2], "text": block[3]}
    if kind == "barrel":
        return {"k": "barrel", "id": block[1]}
    if kind == "door":
        return {"k": "door", "id": block[1], "dir": block[2]}
    raise ValueError(block)


def _in_sea(x, z):
    return any(x0 <= x <= x1 and z0 <= z <= z1 for x0, x1, z0, z1 in shack.OPEN_SEA)


def port_squares():
    """The built-in Boat Port's dock squares (3 wide, `long` out from its first square)."""
    bp = shack.BOAT_PORT
    ox, oz = {"+x": (1, 0), "-x": (-1, 0), "+z": (0, 1), "-z": (0, -1)}[bp["out"]]
    return [(bp["x"] + ox * a - oz * r, bp["z"] + oz * a + ox * r) for a in range(bp["long"]) for r in (-1, 0, 1)]


def check():
    x0, x1, z0, z1 = shack.FOOTPRINT
    wide = getattr(shack, "WIDE", {})  # parts that have their own box outside the footprint (the Water Park)
    for name, boxes in shack.PARTS.items():
        fx0, fx1, fz0, fz1 = wide.get(name, (x0, x1, z0, z1))
        for b in boxes:
            spec, bx0, by0, bz0, bx1, by1, bz1 = b
            assert bx0 <= bx1 and by0 <= by1 and bz0 <= bz1, (name, b)
            assert fx0 <= bx0 and bx1 <= fx1 and fz0 <= bz0 and bz1 <= fz1, f"{name}: {b} is outside the footprint"
            assert name in shack.LOOSE or all(_in_sea(x, z) for x in range(bx0, bx1 + 1) for z in range(bz0, bz1 + 1)), f"{name}: {b} is not all over OPEN_SEA"
            # (only LOOSE parts may go below the deck: the Aquarium's Deep Sea Room is a basement under the water)
            assert (-1 if name not in shack.LOOSE else -9) <= by0 and by1 <= 24, (name, b)
            s = _spec(spec)
            if "dir" in s:
                assert s["dir"] in DIRS, (name, b)
            if s["k"] in ("bed", "sign", "face", "door"):
                assert (bx0, by0, bz0) == (bx1, by1, bz1), f"{name}: a {s['k']} must be one square: {b}"
    for name, posts in shack.STILTS.items():
        for x, z in posts:
            assert name in shack.LOOSE or _in_sea(x, z), (name, x, z)
    # every fishing spot: an empty square (in the whole finished shack) with planks underfoot and open water in front
    full = {}
    spare = getattr(shack, "SPARE", set())          # (parts that are not part of the finished building)
    for name, boxes in shack.PARTS.items():
        if name in spare:
            continue
        for spec, bx0, by0, bz0, bx1, by1, bz1 in boxes:
            block = _spec(spec).get("id", spec if isinstance(spec, str) else "")
            for x in range(bx0, bx1 + 1):
                for y in range(by0, by1 + 1):
                    for z in range(bz0, bz1 + 1):
                        full[(x, y, z)] = block
    solid = lambda p: p in full and full[p] != "minecraft:air"
    step = {"+x": (1, 0), "-x": (-1, 0), "+z": (0, 1), "-z": (0, -1)}
    # the built-in Boat Port: its dock squares and the place its boat waits are open sea with nothing of the plan there
    port = set(port_squares())
    bx0, bx1, bz0, bz1 = shack.BOAT_ROOM
    room = {(x, z) for x in range(bx0, bx1 + 1) for z in range(bz0, bz1 + 1)}
    for x, z in port | room:
        assert _in_sea(x, z), f"the Boat Port / its boat at {(x, z)} is not over OPEN_SEA"
        assert not any(solid((x, y, z)) for y in range(0, 6)), f"the Boat Port / its boat at {(x, z)} is inside the shack"
    a, b = shack.BOAT_PORT["x"], shack.BOAT_PORT["z"]
    back = {"+x": (a - 1, b), "-x": (a + 1, b), "+z": (a, b - 1), "-z": (a, b + 1)}[shack.BOAT_PORT["out"]]
    assert solid((back[0], 0, back[1])), "the Boat Port must start right next to the dock"
    for x, y, z, look in shack.SPOTS["fishing"]:
        assert not solid((x, y, z)) and not solid((x, y + 1, z)), f"fishing spot {(x, y, z)} is inside {full.get((x, y, z)) or full.get((x, y + 1, z))}"
        assert solid((x, y - 1, z)), f"fishing spot {(x, y, z)} has nothing underfoot"
        dx, dz = step[look]
        assert not any(solid((x + dx, yy, z + dz)) for yy in range(y - 1, y + 2)), f"fishing spot {(x, y, z)} looks at a wall, not water"
        # where the line goes (1 to 6 blocks out, and one to either side): not onto the Boat Port or its boat
        line = {(x + dx * k + dz * s, z + dz * k + dx * s) for k in range(1, 7) for s in (-1, 0, 1)}
        assert not line & (port | room), f"fishing spot {(x, y, z)} fishes onto the Boat Port or its boat"
    assert len({(x, z) for x, _, z, _ in shack.SPOTS["fishing"]}) == len(shack.SPOTS["fishing"]), "two fishing spots on one square"
    # the restaurant: you can walk from the deck (the gap in its railing) to the square beside every chair and to
    # the square in front of every station
    walk = lambda x, z: solid((x, 0, z)) and not solid((x, 1, z)) and not solid((x, 2, z))
    seen, todo = set(), [(8, shack.RZ0)]
    while todo:
        c = todo.pop()
        if c in seen or not walk(*c):
            continue
        seen.add(c)
        todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    for x, z, look in shack.SEATS:
        assert (x, z - 1) in seen or (x, z + 1) in seen, f"nobody can walk to the chair at {(x, z)}"
    for name, (x, y, z) in shack.STATIONS.items():
        assert (x - 1, z) in seen, f"nobody can walk to the {name}"
    # the aquarium: from the deck you can walk (over carpet and onto a ladder too) to the square inside the door, every
    # square visitors look into a tank from, the slide's ladder and the square where kids get up off the mat
    soft = lambda p: not solid(p) or any(k in full[p] for k in ("carpet", "ladder", "_sign"))
    seen, todo = set(), [tuple(shack.AQUARIUM_SPOTS["deck"])]
    while todo:
        c = todo.pop()
        if c in seen or not (solid((c[0], 0, c[1])) and soft((c[0], 1, c[1])) and soft((c[0], 2, c[1]))):
            continue
        seen.add(c)
        todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    aq = shack.AQUARIUM_SPOTS
    ground = [t for t in aq["tanks"] if t.get("floor", "ground") == "ground"]
    for x, z in [aq["inside"], aq["slide"]["foot"], aq["slide"]["out"]] + [s[:2] for t in ground for s in t["spots"]]:
        assert (x, z) in seen, f"visitors can't walk to {(x, z)} in the aquarium"
    for t in aq["tanks"]:
        x0, x1, z0, z1 = t["water"]
        for x, z, look in t["spots"]:
            dx, dz = step[look]
            assert full.get((x + dx, t.get("y", 1) + 1, z + dz)) == "minecraft:glass", f"the {t['name']} spot {(x, z)} does not look at its glass"
            assert x0 - 1 <= x + dx <= x1 + 1 and z0 - 1 <= z + dz <= z1 + 1, f"the {t['name']} spot {(x, z)} looks at another tank"
    if "floors" in aq:
        check_floors()


AIR = "minecraft:air"
WATER = "minecraft:water"
STEP = {"+x": (1, 0), "-x": (-1, 0), "+z": (0, 1), "-z": (0, -1)}
NEXT = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def _cells(box):
    _, x0, y0, z0, x1, y1, z1 = box
    return ((x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1))


def _voxels(names):
    """The blocks of these parts built one after another: {(x, y, z): block id} ("minecraft:air" where cleared)."""
    out = {}
    for name in names:
        for b in shack.PARTS[name]:
            block = _spec(b[0])["id"]
            for p in _cells(b):
                out[p] = block
    return out


def _build_watertight(names, what, start=None):
    """Build the parts box by box, in order, as the script does (over the sea: its water's top is y -1), and look after
    every box: no air below the waterline next to the sea or to a tank's water, and no tank water next to air (it would
    pour out). `start`: what is there already (a mend builds over the finished building). -> the blocks at the end."""
    placed = dict(start or {})
    block = lambda p: placed.get(p, WATER if p[1] <= -1 else AIR)
    for name in names:
        for n, b in enumerate(shack.PARTS[name]):
            bid = _spec(b[0])["id"]
            cells = list(_cells(b))
            for p in cells:
                placed[p] = bid
            if bid not in (AIR, WATER):
                continue
            for p in cells:
                for dx, dy, dz in NEXT:
                    q = (p[0] + dx, p[1] + dy, p[2] + dz)
                    other = block(q)
                    if {bid, other} != {AIR, WATER}:
                        continue
                    wet, dry = (p, q) if bid == WATER else (q, p)
                    # (water flows sideways and down, never up: air above water is fine - the sea's own surface)
                    assert dry[1] > wet[1], f"{what}: building {name} (box {n}: {b}), water would pour in or out at {p} / {q}"
    return placed


def check_floors():
    """The Aquarium's floors (aquarium_floors.py), for each way of buying them: built box by box nothing leaks; on every
    floor visitors can walk from the stairwell to the square inside its door and to every place they look from (a
    tank's glass, the Deep Sea Room's windows); the tanks are whole; the stairs can be walked up and down (a block to
    stand on, two of air above, all the way); the Play Floor leaves the kids' rides their room."""
    from . import aquarium_floors as F
    aq = shack.AQUARIUM_SPOTS
    before, after = ["base", "ladders", "aquarium"], ["aq_decor", "aq_gift", "aq_sign"]
    has = {"floor2": "aq_floor2", "floor3": "aq_floor3", "basement": "aq_basement"}
    variants = {
        "the Play Floor": ["aq_stairs_0", "aq_stairs_up1", "aq_floor2"],
        "the Deep Sea Room": ["aq_stairs_0", "aq_stairs_down", "aq_basement"],
        "the Play Floor and the Sky Gallery": ["aq_stairs_0", "aq_stairs_up1", "aq_floor2", "aq_stairs_up2", "aq_floor3"],
        "all three floors": F.BUILD_ORDER,
    }
    for what, mine in variants.items():
        assert mine == [p for p in F.BUILD_ORDER if p in mine], what
        built = _build_watertight(before + mine + after, what)
        # mending: the ground floor (aq_ground_mend once the Play Floor is there), then the floors, then the upgrades
        ground = "aq_ground_mend" if "aq_floor2" in mine else "aquarium"
        _build_watertight([ground] + mine + after, what + " (mended)", built)
        full = _voxels(before + mine + after)
        solid = lambda p: p in full and full[p] != AIR
        soft = lambda p: not solid(p) or any(k in full[p] for k in ("carpet", "ladder", "_sign"))
        floors = ["ground"] + [k for k, part in has.items() if part in mine]
        for key in floors:
            h = F.FLOORS[key]["y"]
            walk = lambda x, z: solid((x, h - 1, z)) and soft((x, h, z)) and soft((x, h + 1, z))
            seen, todo = set(), [tuple(F.STAIRS["down_at"]), tuple(F.STAIRS["up_at"])]
            while todo:
                c = todo.pop()
                if c in seen or not walk(*c) or not (shack.AX0 <= c[0] <= -7 and shack.AZ0 <= c[1] <= shack.AZ1):
                    continue
                seen.add(c)
                todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
            places = [F.STAIRS["inside"], F.STAIRS["door"]]
            places += [s[:2] for t in aq["tanks"] if t["floor"] == key for s in t["spots"]]
            if key == "basement":
                places += [w[:2] for w in aq["sea_windows"]]
            for x, z in places:
                assert (x, z) in seen, f"{what}: on the {F.FLOORS[key]['name']} visitors can't walk from the stairs to {(x, z)}"
            for t in aq["tanks"]:
                if t["floor"] != key:
                    continue
                x0, x1, z0, z1 = t["water"]
                assert all(full.get((x, y, z)) in (WATER, "minecraft:kelp", "minecraft:seagrass") for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)
                           for y in range(h, h + 3)), f"{what}: the {t['name']} is not full of water"
                assert all(full.get((x, h + 3, z), "").endswith("glass") for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)), \
                    f"{what}: the {t['name']} has no glass lid"
            if key == "basement":
                for x, z, look in aq["sea_windows"]:
                    dx, dz = STEP[look]
                    out = (x + dx * 2, h + 1, z + dz * 2)
                    assert full.get((x + dx, h + 1, z + dz)) == "minecraft:glass" and out not in full, \
                        f"{what}: the Deep Sea Room's window place {(x, z)} does not look out at the sea"
        # the stairs: from each storey to the one above that is there, a block to stand on and two of air above it;
        # and stepping from one square to the next, room for your head over BOTH squares at the higher step's height
        # (a ceiling two blocks over a landing stops you turning onto the next flight)
        for lower, part in F.STAIRS["parts"].items():
            if part not in mine:
                continue
            base = F.FLOORS[lower]["y"] - 1
            pts = [(int(px // 1), base + dy, int(pz // 1)) for px, dy, pz in F.STAIRS["up"]]
            for x, y, z in pts:
                assert solid((x, y - 1, z)) and not solid((x, y, z)) and not solid((x, y + 1, z)), \
                    f"{what}: the stairs up from the {F.FLOORS[lower]['name']} are blocked or have a hole at {(x, y, z)}"
            for (xa, ya, za), (xb, yb, zb) in zip(pts, pts[1:]):
                h = max(ya, yb)
                for x, z in ((xa, za), (xb, zb)):
                    assert not solid((x, h, z)) and not solid((x, h + 1, z)), \
                        f"{what}: going up the stairs from the {F.FLOORS[lower]['name']} you bump your head at {(x, h + 1, z)}"
        # the Play Floor: the kids' rides' room is left free, and its wall by the Giant Slide plain
        if "aq_floor2" in mine:
            own = _voxels(["aq_floor2"])
            for x0, x1, z0, z1 in F.RIDES_ROOM:
                for x in range(x0, x1 + 1):
                    for z in range(z0, z1 + 1):
                        for y in (7, 8):
                            assert own.get((x, y, z), AIR) == AIR, f"the Play Floor has something at {(x, y, z)}: the rides need it"
            for x in range(F.RIDES_WALL[0], F.RIDES_WALL[1] + 1):
                for y in range(7, 12):
                    assert own.get((x, y, shack.AZ1)) in (shack.AQ_WALL, shack.AQ_TRIM), f"the Play Floor's wall at {(x, y, shack.AZ1)} is not plain"


def table_js():
    check()
    specs, index, parts = [], {}, {}
    for name, boxes in shack.PARTS.items():
        rows = []
        for spec, *box in boxes:
            s = _spec(spec)
            key = json.dumps(s, sort_keys=True)
            if key not in index:
                index[key] = len(specs)
                specs.append(s)
            rows.append([index[key], *box])
        parts[name] = rows
    spots = {k: v for k, v in shack.SPOTS.items()}
    return ("// MADE BY tools/make_ocean.py from tools/ocean/shack.py and upgrades.py - change it there, not here.\n"
            "// SPECS: the blocks; PARTS: name -> [[spec, x0, y0, z0, x1, y1, z1], ...] in the shack's own coordinates\n"
            "// (x across, y up from the deck, z out to sea); STILTS: posts under the deck; SPOTS: places scripts use;\n"
            "// OPEN_SEA: where the sea must be open; YARD: the land cleared by the bridge; BOAT_PORT: the shack's own port.\n"
            f"export const SPECS = {json.dumps(specs)};\n"
            f"export const PARTS = {json.dumps(parts)};\n"
            f"export const STILTS = {json.dumps(shack.STILTS)};\n"
            f"export const FOOTPRINT = {json.dumps(list(shack.FOOTPRINT))};\n"
            f"export const OPEN_SEA = {json.dumps([list(b) for b in shack.OPEN_SEA])};\n"
            f"export const BRIDGE = {json.dumps(shack.BRIDGE)};\n"
            f"export const YARD = {json.dumps(shack.YARD)};\n"
            f"export const BOAT_PORT = {json.dumps(shack.BOAT_PORT)};\n"
            f"export const SPOTS = {json.dumps(spots)};\n")


def upgrades_js():
    return ("// MADE BY tools/make_ocean.py from tools/ocean/upgrades.py - change it there, not here.\n"
            f"export const UPGRADES = {json.dumps(UPGRADES, indent=1, ensure_ascii=False)};\n"
            f"export const HIRE = {json.dumps(HIRE)};\n"
            f"export const MARKET = {json.dumps(MARKET)};\n"
            "// the upgrades of 2026-12-14 (scripts/perks.js, chum.js, workers.js): one number per level, level 0 first\n"
            f"export const HOOKS = {json.dumps(HOOKS)};\n"
            f"export const TRAINING = {json.dumps(TRAINING)};\n"
            f"export const MAGNET = {json.dumps(MAGNET)};\n"
            f"export const CHUM = {json.dumps(CHUM)};\n"
            "export const UPGRADE = Object.fromEntries(UPGRADES.map((u) => [u.key, u]));\n")


# ---- pictures for the upgrades that are not a tool or a building (the Shack Desk's buttons)
def hooks_icon():
    return outline(grid([
        "................",
        "........LL......",
        "........LL......",
        ".......L..L.....",
        "......L....L....",
        ".....SS....SS...",
        ".....SS....SS...",
        ".....SS....SS...",
        ".....SS....SS...",
        ".....SS....SS...",
        "..S..SS..S.SS...",
        "..SS.SS..SSSS...",
        "...SSS....SS....",
        "................",
        "................",
        "................",
    ], {"L": "d9c79a", "S": "c9d3da"}))


def chum_icon():
    return outline(grid([
        "................",
        "....HHHHHHHH....",
        "...H........H...",
        "..H..f..p....H..",
        "..BBBBBBBBBBBB..",
        "..BpfBBBBBpBBB..",
        "..BbbbbbbbbbbB..",
        "..BBBBBBBBBBBB..",
        "...BBBBBBBBBB...",
        "...BbbbbbbbbB...",
        "...BBBBBBBBBB...",
        "....BBBBBBBB....",
        "....BbbbbbbB....",
        "....BBBBBBBB....",
        "................",
        "................",
    ], {"H": "8d99a3", "B": "5f8fc0", "b": "3f6a96", "f": "f08a6a", "p": "f2c0c8"}))


def magnet_icon():
    return outline(grid([
        "................",
        "...WWW....WWW...",
        "...WWW....WWW...",
        "...RRR....RRR...",
        "...RRR....RRR...",
        "...RRR....RRR...",
        "...RRR....RRR...",
        "...RRR....RRR...",
        "...RRRR..RRRR...",
        "....RRRRRRRR....",
        ".....RRRRRR.....",
        "................",
        "..g....gg....g..",
        ".ggg..gGGg..ggg.",
        "..g....gg....g..",
        "................",
    ], {"W": "e8ecf0", "R": "d8402a", "g": "f2c230", "G": "fff1a8"}))


def training_icon():
    return outline(grid([
        "................",
        ".......YY.......",
        "......YYYY......",
        ".....YYYYYY.....",
        "....YYYYYYYY....",
        "..YYYYYYYYYYYY..",
        "....SSSSSSSS....",
        "....SeSSSSeS....",
        "....SSSSSSSS....",
        "....SSsssSSS....",
        ".....SSSSSS.....",
        "...BBBBBBBBBB...",
        "..BBBBBwwBBBBB..",
        "..BBBBBwwBBBBB..",
        "..BBBBBBBBBBBB..",
        "................",
    ], {"Y": "f2c230", "S": "e8b48a", "e": "2a2230", "s": "b4532a", "B": "2f7fd0", "w": "f4f8fa"}))


def build(pack):
    for name, icon in (("up_hooks", hooks_icon()), ("up_chum", chum_icon()), ("up_magnet", magnet_icon()),
                       ("up_training", training_icon())):
        pack.icon(name, icon)
    assert all(len(u["says"]) == len(u["prices"]) for u in UPGRADES), "an upgrade needs one line for every level"
    by = {u["key"]: u for u in UPGRADES}
    for key, levels in (("hooks", HOOKS), ("training", TRAINING), ("magnet", MAGNET["chance"]), ("chum", CHUM["every"])):
        assert len(levels) == len(by[key]["prices"]) + 1, f"{key}: one number for level 0 and one for every level"
    pack.text(pack.bp / "scripts/shack_table.js", table_js())
    pack.text(pack.bp / "scripts/upgrades_table.js", upgrades_js())
