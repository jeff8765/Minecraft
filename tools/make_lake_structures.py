"""Builds the End Lakes: pools of teal End Water with a glowing Glimmer Sand bed and beach.

Usage: python tools/make_lake_structures.py EndAddon     (it prints a picture of every lake)

Bedrock add-ons can't make a new kind of water, so End Water is normal water (you can swim in
it and scoop it with a bucket). The resource pack colours all water in The End teal.

Water flows, and The End's islands float, so every lake is a sealed bowl: each water block has
water or Glimmer Sand on all four sides and underneath. The bowl is saved as a structure and
only placed where the ground is flat and nothing is in the way (see `rule` at the bottom). This
script checks the bowl has no holes before it saves anything.

Things to change:
- LAKES: how big and deep each kind of lake is, and how rare (bigger number = rarer).
- SHAPES_PER_SIZE: how many different outlines each size gets.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcstructure import Structure  # noqa: E402

root = Path(sys.argv[1] if len(sys.argv) > 1 else "EndAddon")
bp = root / "behavior_pack"
STRUCT_DIR = bp / "structures/endx"
FEAT_DIR = bp / "features"
RULE_DIR = bp / "feature_rules"
for d in (STRUCT_DIR, FEAT_DIR, RULE_DIR):
    d.mkdir(parents=True, exist_ok=True)

# name: (radius in blocks, deepest water, 1 in this many chunks tries to make one)
# Most tries don't fit (the ground has to be flat, empty End stone): about 1 try in 12 works
# for a small lake, 1 in 20 for a medium one and 1 in 100 for a large one. So large lakes
# get lots of tries and still end up the rarest.
LAKES = {
    "small": (3, 2, 20),
    "medium": (5, 3, 14),
    "large": (8, 4, 4),
}
SHAPES_PER_SIZE = 3
AIR_ABOVE = 3            # layers of air cleared above the water and the beach
BANK = 1                 # the ground around a lake may be this many blocks higher or lower than its middle
SINK = 2                 # 2 = the water sits 1 block lower than the ground in the middle of the lake (3 = 2 lower)
MAIN_ISLAND = 600        # no lakes this close to x=0 z=0 (the dragon's island)

WATER = "minecraft:water"
SAND = "endx:glimmer_sand"
AIR = "minecraft:air"
END_STONE = "minecraft:end_stone"
# A lake is only placed where everything it would replace is one of these, so it never cuts
# into trees, moss, Void Stone, villages, End cities or chorus plants.
REPLACEABLE = ["minecraft:air", "minecraft:end_stone"]
# End Plains are fine to dig a lake into: a lake in a meadow (only listed once those blocks are in the pack).
_pack_blocks = "".join(f.read_text(encoding="utf-8") for f in (bp / "blocks").glob("**/*.json"))
REPLACEABLE += [b for b in ("endx:end_grass", "endx:end_grass_tuft", "endx:tall_end_grass", "endx:starbloom")
                if f'"{b}"' in _pack_blocks]

# Endstone Mountains (if they're in the pack): the game's height map doesn't see blocks that
# world generation piles up, so a lake rule would think the old ground under a mountain is
# still the surface and build a lake inside the rock. make_mountains.py knows where every
# mountain is and gives us a few Molang lines that say "no mountain near here".
MOUNTAINS = (RULE_DIR / "end_mountain_rule.json").exists()
if MOUNTAINS:
    from make_mountains import molang_clear_of_mountains, RADIUS as MOUNTAIN_RADIUS  # noqa: E402

rng = random.Random(20261115)  # same lakes every time we run this


def outline(radius):
    """A blobby lake outline: a few overlapping ovals. Returns a set of (x, z) cells."""
    size = 2 * radius + 1
    blobs = [(radius, radius, radius * 0.75, radius * 0.75)]
    for _ in range(3):
        angle = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(0.25, 0.5) * radius
        rx, rz = rng.uniform(0.4, 0.6) * radius, rng.uniform(0.4, 0.6) * radius
        blobs.append((radius + math.cos(angle) * dist, radius + math.sin(angle) * dist, rx, rz))
    cells = set()
    for x in range(size):
        for z in range(size):
            if any(((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= 1.0 for cx, cz, rx, rz in blobs):
                if math.hypot(x - radius, z - radius) <= radius:
                    cells.add((x, z))
    return cells


NEXT_TO = [(1, 0), (-1, 0), (0, 1), (0, -1)]
AROUND = NEXT_TO + [(1, 1), (1, -1), (-1, 1), (-1, -1)]
SIDES_AND_BELOW = [(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0)]


def depths(cells, deepest):
    """How deep each cell is: 1 at the shore, 1 deeper for every step toward the middle."""
    depth = {}
    edge = [c for c in cells if any((c[0] + dx, c[1] + dz) not in cells for dx, dz in AROUND)]
    for c in edge:
        depth[c] = 1
    while edge:
        nxt = []
        for x, z in edge:
            for dx, dz in NEXT_TO:
                n = (x + dx, z + dz)
                if n in cells and n not in depth:
                    depth[n] = min(depth[(x, z)] + 1, deepest)
                    nxt.append(n)
        edge = nxt
    return depth


def build(radius, deepest):
    """Returns (blocks, size, surface): blocks is {(x, y, z): block}, surface is the water's top layer."""
    cells = outline(radius)
    depth = depths(cells, deepest)
    surface = 0                # the water's top layer (everything is moved up at the end)
    blocks = {}
    for (x, z), d in depth.items():
        for y in range(surface - d + 1, surface + 1):
            blocks[(x, y, z)] = WATER
    # The bowl: Glimmer Sand next to and under every water block.
    for (x, y, z) in [p for p, b in blocks.items() if b == WATER]:
        for dx, dy, dz in SIDES_AND_BELOW:
            blocks.setdefault((x + dx, y + dy, z + dz), SAND)
    # The beach: sand all the way around at water level (corners too), a bit wider in places.
    beach = {(x + dx, z + dz) for x, z in cells for dx, dz in AROUND} - cells
    for x, z in list(beach):
        for dx, dz in NEXT_TO:
            n = (x + dx, z + dz)
            if n not in cells and n not in beach and rng.random() < 0.25:
                beach.add(n)
    for x, z in beach:
        blocks[(x, surface, z)] = SAND
        blocks.setdefault((x, surface - 1, z), SAND)  # 2 thick, so nothing can be built into the shore
    # A coat of End stone around the outside of the bowl and under the beach. If there's a
    # cave next to the lake (or the island is thin), you see End stone there, not the bowl.
    for (x, y, z) in [p for p, b in blocks.items() if b == SAND]:
        if y < surface:
            for dx, dy, dz in SIDES_AND_BELOW:
                blocks.setdefault((x + dx, y + dy, z + dz), END_STONE)
    # Open air above the water and the beach, so no End stone hangs over the lake.
    for x, z in cells | beach:
        for y in range(surface + 1, surface + 1 + AIR_ABOVE):
            blocks[(x, y, z)] = AIR
    x0, y0, z0 = (min(p[i] for p in blocks) for i in range(3))
    blocks = {(x - x0, y - y0, z - z0): b for (x, y, z), b in blocks.items()}
    size = tuple(max(p[i] for p in blocks) + 1 for i in range(3))
    return blocks, size, surface - y0


def check_sealed(blocks, name):
    """Every water block must have water or sand on all 4 sides and below. Stops if not."""
    for (x, y, z), b in blocks.items():
        if b != WATER:
            continue
        for dx, dy, dz in SIDES_AND_BELOW:
            n = blocks.get((x + dx, y + dy, z + dz))
            assert n in (WATER, SAND), f"{name}: water at {(x, y, z)} could leak toward {(dx, dy, dz)}"


def picture(blocks, size, surface):
    """Top-down picture: digits = how deep the water is, : = Glimmer Sand beach."""
    rows = []
    for z in range(size[2]):
        row = ""
        for x in range(size[0]):
            d = sum(1 for y in range(size[1]) if blocks.get((x, y, z)) == WATER)
            row += str(d) if d else (":" if blocks.get((x, surface, z)) == SAND else " ")
        rows.append(row)
    return "\n".join(rows)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def feature(fid, kind, body):
    write_json(FEAT_DIR / f"{fid}.json", {
        "format_version": "1.21.60",
        f"minecraft:{kind}": {"description": {"identifier": f"endx:{fid}"}, **body},
    })


def flat_ground(reach):
    """Molang: is the ground about level all around, out to `reach` blocks from the middle?
    Looks at the height of the land in a ring of 8 spots (and 4 closer in). Empty sky next to
    an island edge, or a hill, makes this false, so no lake is placed there. (The height is the
    natural ground: it doesn't count trees, houses or mountains that were built on top.)"""
    here = "query.heightmap(variable.worldx, variable.worldz)"
    spots = []
    for r in (reach, reach / 2):
        diag = round(r * 0.7)
        r = round(r)
        spots += [(r, 0), (-r, 0), (0, r), (0, -r)]
        if r == round(reach):
            spots += [(diag, diag), (diag, -diag), (-diag, diag), (-diag, -diag)]
    tests = [f"math.abs(query.heightmap(variable.worldx + {dx}, variable.worldz + {dz}) - {here}) <= {BANK}"
             for dx, dz in spots]
    return " && ".join(tests)


def rule(rule_id, places, rarity, reach, sink):
    outer = f"(math.abs(variable.worldx) > {MAIN_ISLAND} || math.abs(variable.worldz) > {MAIN_ISLAND})"
    # y is where the bottom of the bowl goes: `sink` blocks under the top of the ground.
    # y = 250 (empty sky) means "don't place one here".
    here_is_fine = f"{outer} && {flat_ground(reach)}"
    bottom = f"query.heightmap(variable.worldx, variable.worldz) - {sink}"
    if MOUNTAINS:
        # stay a lake's width clear of the foot of every mountain
        keep_away = MOUNTAIN_RADIUS + math.ceil(reach) + 1
        y = molang_clear_of_mountains(keep_away=keep_away) + f"return (t.endx_no_mountain && {here_is_fine}) ? {bottom} : 250;"
    else:
        y = f"({here_is_fine}) ? {bottom} : 250"
    write_json(RULE_DIR / f"{rule_id}.json", {
        "format_version": "1.13.0",
        "minecraft:feature_rules": {
            "description": {"identifier": f"endx:{rule_id}", "places_feature": f"endx:{places}"},
            "conditions": {
                # after the groves, Void Stone fields and villages (surface_pass) have had their turn
                "placement_pass": "after_surface_pass",
                "minecraft:biome_filter": [{"test": "has_biome_tag", "operator": "==", "value": "the_end"}],
            },
            "distribution": {
                "iterations": 1,
                "scatter_chance": {"numerator": 1, "denominator": rarity},
                "coordinate_eval_order": "xzy",
                "x": {"distribution": "uniform", "extent": [0, 16]},
                "z": {"distribution": "uniform", "extent": [0, 16]},
                "y": y,
            },
        },
    })


# Remove old generated files so renamed lakes don't linger.
for old in (list(FEAT_DIR.glob("end_lake*.json")) + list(RULE_DIR.glob("end_lake*.json"))
            + list(STRUCT_DIR.glob("lake_*.mcstructure"))):
    old.unlink()

for size_name, (radius, deepest, rarity) in LAKES.items():
    shapes = []
    widest = 0
    for n in range(1, SHAPES_PER_SIZE + 1):
        name = f"{size_name}_{n}"
        blocks, size, surface = build(radius, deepest)
        check_sealed(blocks, name)
        s = Structure(size)
        for (x, y, z), b in blocks.items():
            s.set(x, y, z, b, {"liquid_depth": 0} if b == WATER else None)
        s.save(STRUCT_DIR / f"lake_{name}.mcstructure")
        water = sum(1 for b in blocks.values() if b == WATER)
        tops = [(x, z) for (x, y, z), b in blocks.items() if b == WATER and y == surface]
        across = [max(c[i] for c in tops) - min(c[i] for c in tops) + 1 for i in (0, 1)]
        print(f"\n{name}: water {across[0]} x {across[1]} blocks across ({len(tops)} blocks on top, {water} in all), up to {deepest} deep")
        print(picture(blocks, size, surface))
        widest = max(widest, size[0], size[2])
        # ground_level 0 matters: the game only checks the layers from ground_level up against
        # REPLACEABLE. With 0 it checks the whole bowl, so a lake can't be built into another
        # lake, a tree or a house. "grounded" asks for ground under the bowl's bottom layer.
        feature(f"end_lake_{name}", "structure_template_feature", {
            "structure_name": f"endx:lake_{name}",
            "facing_direction": "random",
            "rotate_around_center": True,
            "ground_level": 0,
            "constraints": {
                "grounded": {},
                "block_intersection": {
                    "block_allowlist": REPLACEABLE,
                    "only_check_intersection_for_motion_blocking_blocks": False,
                },
            },
        })
        shapes.append([f"endx:end_lake_{name}", 1])
    feature(f"end_lake_{size_name}", "weighted_random_feature", {"features": shapes})
    rule(f"end_lake_{size_name}_rule", f"end_lake_{size_name}", rarity, reach=widest / 2 + 1, sink=surface + SINK)

print("\nlakes done")
