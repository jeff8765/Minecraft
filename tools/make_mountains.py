"""Builds the Endstone Mountains world generation for the End Adventures add-on.

Usage: python tools/make_mountains.py <path-to-EndAddon> [--preview some_folder]

It writes these files into the behavior pack:
  feature_rules/end_mountain_rule.json          which chunks help build a mountain
  feature_rules/end_mountain_crystal_rule.json  Void Crystals on the mountainsides
  feature_rules/end_mountain_ore_rule.json      a little Endurn Ore showing in the rock
  features/end_mountain_*.json                  the pieces that stack up the End stone
  features/void_crystal_cluster.json, void_crystal_on_end_stone.json
  structures/endx/mountain_solid_check.mcstructure
  scripts/end_mountain_spots.js                 tells the End Finder where the mountains are

HOW A MOUNTAIN IS MADE
A mountain is much bigger than one chunk, and a chunk can only build in itself and the 8 chunks
around it. So nobody builds "a mountain". Instead every column of blocks works out, just from its
own x and z, how many blocks of End stone to stack on top of the ground ("how tall is the mountain
right here?"). Because every column uses the same sum, the columns line up into one smooth
mountain, even across chunk borders.

WHERE MOUNTAINS ARE
The End is cut into big squares (CELL x CELL blocks). Each square may have one mountain range near
its middle (MOUNTAIN_CHANCE). The squares are lined up so the middle is as far as possible from
where End cities can start, so a mountain never swallows a city. Mountains only rise where there
is already thick island under them (never out of the void) and never near the main dragon island.

Change the numbers below, run this script again, then make a NEW world (or fly somewhere new).
--preview draws pictures of a few mountains seen from above, so you can see what a change does.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# ---- numbers you can change ---------------------------------------------------------------
MOUNTAIN_CHANCE = 0.75      # how many of the big squares get a mountain range (0 = none, 1 = all)
PEAK_MIN, PEAK_MAX = 46, 64  # how tall the main peak is, in blocks above the ground
STEEPNESS = 0.95            # blocks up per block sideways on the main peak (1 = a staircase)
SIDE_PEAKS = 3              # smaller peaks around the main one
LEDGE_EVERY = 9             # a flatter ledge about every this many blocks of height
LEDGE_SIZE = 0.9            # 0 = smooth slopes, bigger = more step-like
BUMPINESS = 1.3             # small bumps in the rock
CRYSTAL_TRIES = 1           # Void Crystal spots tried per chunk of mountain (more near the peaks)
ORE_TRIES = 1               # Endurn Ore veins tried per chunk of mountain

# ---- numbers that should stay as they are --------------------------------------------------
CELL = 320       # size of the big squares: End cities start in the first 144 blocks of every 320
SHIFT = 72       # ...so squares shifted by 72 have their middle right between four city zones
RADIUS = 80      # a mountain range never reaches further than this from its middle
JITTER_LONG, JITTER_SHORT = 40, 8   # how far the middle may move (it slides along the gap between city zones)
MAIN_ISLAND = 760   # the middle of a range must be this far from x=0 / z=0 (the range then stays 680+ away)
REACH = RADIUS + 8 + 16   # a chunk this close to the middle (chunk centre, in x and in z) helps build
# Near the edge of an island the ground is thin (often just a 1-2 block sheet over the void), and a
# mountain standing on that would look silly from below. So a column only rises where the island is
# solid some way down: (End stone must be found at one of these depths, tallest the mountain may be there).
THICKNESS_STEPS = [((4, 6, 8), 6), ((10, 12, 14), 16), ((18, 21, 24), None)]
CHANCE_OF = 487
CHANCE_N = round(MOUNTAIN_CHANCE * CHANCE_OF)
OUT_OF_THE_WAY = 250   # a height where nothing can be built: "skip this one"

sind = lambda d: math.sin(math.radians(d))  # noqa: E731  (Molang's sin and cos use degrees)
cosd = lambda d: math.cos(math.radians(d))  # noqa: E731


# ---- the mountain sum, in Python (used for the pictures and by tools/test_mountains.py) -------
def cell_numbers(ci, cj):
    """Four scrambled numbers for the big square (ci, cj). Whole numbers only, so the game and
    Python always agree exactly."""
    a = (ci % 512 + 512) % 512
    b = (cj % 512 + 512) % 512
    h1 = (a * 193 + b * 389 + 94) % 509
    h2 = (h1 * h1 + a * 53 + b * 29) % 499
    h3 = (h2 * h2 + h1 * 11 + 5) % 487
    h4 = (h3 * h3 + h2 * 3 + 7) % 479
    return h1, h2, h3, h4


def mountain_in_cell(ci, cj):
    """The mountain range of big square (ci, cj), or None if that square has none."""
    h1, h2, h3, h4 = cell_numbers(ci, cj)
    if h3 >= CHANCE_N:
        return None
    lng = h2 % (2 * JITTER_LONG + 1) - JITTER_LONG
    sht = h4 % (2 * JITTER_SHORT + 1) - JITTER_SHORT
    jx, jz = (lng, sht) if h1 % 2 else (sht, lng)
    mx = ci * CELL + SHIFT + CELL // 2 + jx
    mz = cj * CELL + SHIFT + CELL // 2 + jz
    if max(abs(mx), abs(mz)) <= MAIN_ISLAND:
        return None
    peak = PEAK_MIN + h1 % (PEAK_MAX - PEAK_MIN + 1)
    turn = (h2 * 7) % 360
    # (x, z, height, steepness, number of ridges, how strong the ridges are, where the ridges point)
    peaks = [(mx, mz, peak, STEEPNESS, 3, 0.16, turn)]
    for k in range(1, SIDE_PEAKS + 1):
        angle = turn + 120 * k + ((h3 + 37 * k) % 61 - 30)
        dist = 24 + (h4 + 53 * k) % 15
        tall = peak * (0.55 + 0.01 * ((h1 + 29 * k) % 26))
        peaks.append((mx + dist * cosd(angle), mz + dist * sind(angle), tall, 1.0, 2, 0.14, h2 + 90 * k))
    return {"x": mx, "z": mz, "peak": peak, "peaks": peaks, "wobble": (h1, h2)}


def mountain_at(x, z):
    return mountain_in_cell(math.floor((x - SHIFT) / CELL), math.floor((z - SHIFT) / CELL))


def height(x, z, m="look it up"):
    """How many blocks of End stone the mountain adds on top of the ground at column x, z."""
    if m == "look it up":
        m = mountain_at(x, z)
    if m is None:
        return 0
    far = math.hypot(x - m["x"], z - m["z"])
    if far >= RADIUS:
        return 0
    # wobble the map a little so the outline isn't made of perfect circles
    wx = x + 4 * sind(z * 6.5 + m["wobble"][0])
    wz = z + 4 * sind(x * 5.5 + m["wobble"][1])
    raw = -1000.0
    for px, pz, tall, steep, ridges, strength, point in m["peaks"]:
        d = math.hypot(wx - px, wz - pz)
        d *= 1 + strength * sind(ridges * math.degrees(math.atan2(wz - pz, wx - px)) + point)
        raw = max(raw, tall - steep * d)
    raw = min(raw, (RADIUS - far) * 1.5)   # always back down to the ground at the edge
    if raw <= 0:
        return 0
    raw += LEDGE_SIZE * sind(raw * 360 / LEDGE_EVERY) * min(1, raw / 6)
    raw += BUMPINESS * sind(x * 19 + z * 5) * sind(z * 23 - x * 7) * min(1, raw / 8)
    return max(0, math.floor(raw))


def mountains_near(x1, z1, x2, z2):
    """Every mountain range whose middle is inside the box (plus RADIUS around it)."""
    found = []
    for ci in range(math.floor((x1 - RADIUS - SHIFT) / CELL), math.floor((x2 + RADIUS - SHIFT) / CELL) + 1):
        for cj in range(math.floor((z1 - RADIUS - SHIFT) / CELL), math.floor((z2 + RADIUS - SHIFT) / CELL) + 1):
            m = mountain_in_cell(ci, cj)
            if m and x1 - RADIUS <= m["x"] <= x2 + RADIUS and z1 - RADIUS <= m["z"] <= z2 + RADIUS:
                found.append(m)
    return found


# ---- the same sum, written in Molang for the game --------------------------------------------
def molang_cell(x, z):
    """Molang lines that find the mountain of the big square holding (x, z): t.here (1 if there is
    one, far enough from the main island), its middle t.mx / t.mz and the scrambled numbers t.h1-t.h4."""
    return (
        f"t.ci = math.floor(({x} - {SHIFT}) / {CELL}); t.cj = math.floor(({z} - {SHIFT}) / {CELL}); "
        "t.a = math.mod(math.mod(t.ci, 512) + 512, 512); t.b = math.mod(math.mod(t.cj, 512) + 512, 512); "
        "t.h1 = math.mod(t.a * 193 + t.b * 389 + 94, 509); "
        "t.h2 = math.mod(t.h1 * t.h1 + t.a * 53 + t.b * 29, 499); "
        "t.h3 = math.mod(t.h2 * t.h2 + t.h1 * 11 + 5, 487); "
        "t.h4 = math.mod(t.h3 * t.h3 + t.h2 * 3 + 7, 479); "
        f"t.lng = math.mod(t.h2, {2 * JITTER_LONG + 1}) - {JITTER_LONG}; t.sht = math.mod(t.h4, {2 * JITTER_SHORT + 1}) - {JITTER_SHORT}; "
        "t.odd = math.mod(t.h1, 2); "
        f"t.mx = t.ci * {CELL} + {SHIFT + CELL // 2} + (t.odd ? t.lng : t.sht); "
        f"t.mz = t.cj * {CELL} + {SHIFT + CELL // 2} + (t.odd ? t.sht : t.lng); "
        f"t.here = (t.h3 < {CHANCE_N} && (math.abs(t.mx) > {MAIN_ISLAND} || math.abs(t.mz) > {MAIN_ISLAND})); "
    )


def molang_height(x, z):
    """Molang lines that leave the mountain's height at column (x, z) in t.h (0 = no mountain here)."""
    code = molang_cell(x, z)
    code += f"t.far = t.here ? math.sqrt(math.pow({x} - t.mx, 2) + math.pow({z} - t.mz, 2)) : {RADIUS}; "
    code += f"t.wx = {x} + 4 * math.sin({z} * 6.5 + t.h1); t.wz = {z} + 4 * math.sin({x} * 5.5 + t.h2); "
    code += f"t.peak = {PEAK_MIN} + math.mod(t.h1, {PEAK_MAX - PEAK_MIN + 1}); t.turn = math.mod(t.h2 * 7, 360); "
    # the main peak
    code += ("t.dx = t.wx - t.mx; t.dz = t.wz - t.mz; "
             f"t.raw = t.peak - {STEEPNESS} * math.sqrt(t.dx * t.dx + t.dz * t.dz) * (1 + 0.16 * math.sin(3 * math.atan2(t.dz, t.dx) + t.turn)); ")
    for k in range(1, SIDE_PEAKS + 1):
        code += (f"t.ang = t.turn + {120 * k} + math.mod(t.h3 + {37 * k}, 61) - 30; t.dist = 24 + math.mod(t.h4 + {53 * k}, 15); "
                 "t.dx = t.wx - (t.mx + t.dist * math.cos(t.ang)); t.dz = t.wz - (t.mz + t.dist * math.sin(t.ang)); "
                 f"t.raw = math.max(t.raw, t.peak * (0.55 + 0.01 * math.mod(t.h1 + {29 * k}, 26)) "
                 f"- math.sqrt(t.dx * t.dx + t.dz * t.dz) * (1 + 0.14 * math.sin(2 * math.atan2(t.dz, t.dx) + t.h2 + {90 * k}))); ")
    code += f"t.raw = math.min(t.raw, ({RADIUS} - t.far) * 1.5); t.up = (t.far < {RADIUS} && t.raw > 0); "
    code += f"t.raw = t.raw + {LEDGE_SIZE} * math.sin(t.raw * {360 / LEDGE_EVERY:g}) * math.min(1, t.raw / 6); "
    code += f"t.raw = t.raw + {BUMPINESS} * math.sin({x} * 19 + {z} * 5) * math.sin({z} * 23 - {x} * 7) * math.min(1, t.raw / 8); "
    code += "t.h = t.up ? math.max(0, math.floor(t.raw)) : 0; "
    return code


def molang_clear_of_mountains(x="variable.worldx", z="variable.worldz", keep_away=RADIUS + 12):
    """For OTHER world generation rules (lakes...) that should stay off the mountains.
    Molang lines that set t.endx_no_mountain to 1 when (x, z) is more than keep_away blocks from the
    middle of every mountain range (a range never reaches further than RADIUS = 80 from its middle).
    Use it at the start of a rule's "y":   <these lines> return (t.endx_no_mountain && ...) ? ... : 250;
    Why a rule needs this: the game's height map doesn't see the mountain, so query.heightmap still
    gives the old ground, deep inside the rock."""
    return (molang_cell(x, z)
            + f"t.endx_no_mountain = (t.here == 0 || math.pow({x} - t.mx, 2) + math.pow({z} - t.mz, 2) > {keep_away * keep_away}); ")


def molang_chunk_near(reach):
    """Molang lines: is this chunk's middle within `reach` blocks (in x and in z) of a mountain's middle? -> t.near"""
    return (molang_cell("(variable.originx + 8)", "(variable.originz + 8)")
            + f"t.near = (t.here && math.abs(variable.originx + 8 - t.mx) < {reach} && math.abs(variable.originz + 8 - t.mz) < {reach}); ")


# ---- writing the files -------------------------------------------------------------------------
END_ONLY = [{"test": "has_biome_tag", "operator": "==", "value": "the_end"}]
# The first empty block above the ground - the ground as it was BEFORE any mountain. The game's height map
# doesn't notice blocks that world generation stacks on top, so "the top of the mountain" is GROUND + t.h.
GROUND = "query.heightmap(variable.worldx, variable.worldz)"


def rule(name, feature, placement_pass, distribution):
    return f"feature_rules/{name}.json", {
        "format_version": "1.13.0",
        "minecraft:feature_rules": {
            "description": {"identifier": f"endx:{name}", "places_feature": feature},
            "conditions": {"placement_pass": placement_pass, "minecraft:biome_filter": END_ONLY},
            "distribution": distribution,
        },
    }


def feature(kind, name, body):
    return f"features/{name}.json", {"format_version": "1.21.10", kind: {"description": {"identifier": f"endx:{name}"}, **body}}


def single_block(name, block, replaces, on=None):
    body = {"places_block": block, "enforce_placement_rules": False, "enforce_survivability_rules": False,
            "may_replace": replaces}
    if on:
        body["may_attach_to"] = {"bottom": on}
    return feature("minecraft:single_block_feature", name, body)


def every(first, last, step=1):
    """One after another, never random: first, first+step, ... (the game wraps around after `last`)."""
    return {"distribution": "fixed_grid", "extent": [first, last], "step_size": step}


def build():
    files = []
    # 1. The rule. A chunk near a mountain visits itself and the 8 chunks around it (9 stops, at each
    #    chunk's corner, at the very bottom of the world) and raises that chunk's part of the mountain,
    #    unless someone already did. Doing the neighbours too means that by the time this chunk grows
    #    its trees, villages and lakes, all the ground they could touch already has its final shape.
    files.append(rule("end_mountain_rule", "endx:end_mountain_chunk", "first_pass", {
        "iterations": molang_chunk_near(REACH) + "return t.near ? 9 : 0;",
        "coordinate_eval_order": "xzy",
        "x": every(-16, 31, 16), "z": every(-16, 31, 16), "y": 0,
    }))
    # 2. One chunk's part: first leave an invisible "done" marker (if it is already there, stop:
    #    this chunk was raised before), then look at all 256 columns.
    files.append(feature("minecraft:aggregate_feature", "end_mountain_chunk", {
        "features": ["endx:end_mountain_marker", "endx:end_mountain_columns"], "early_out": "first_failure"}))
    files.append(single_block("end_mountain_marker", "minecraft:structure_void", ["minecraft:air"]))
    files.append(feature("minecraft:scatter_feature", "end_mountain_columns", {
        "places_feature": "endx:end_mountain_column",
        "distribution": {
            "iterations": 256, "coordinate_eval_order": "xzy", "x": every(0, 15), "z": every(0, 15),
            # works out the mountain height here (kept in v.endx_mountain for the column pieces),
            # and starts the column on top of the ground. No mountain or no ground: skip.
            "y": (molang_height("variable.worldx", "variable.worldz") + "v.endx_mountain = t.h; "
                  f"return (t.h > 0 && {GROUND} > 8) ? {GROUND} : {OUT_OF_THE_WAY};"),
        }}))
    # 3. One column: check the island is thick enough, put the first block down (it must stand on
    #    End stone, so we never build on top of a tree, a house or anything else), stack more on top,
    #    check deeper, stack more...
    #    The game only lets a "stop here if this fails" list stop at its FIRST entry, so every check
    #    is the first entry of its own little list: column = [check 0, [first block, [stack 0,
    #    [check 1, [stack 1, [check 2, stack 2]]]]]].
    def first_must_work(name, first, then):
        files.append(feature("minecraft:aggregate_feature", name, {"features": [first, then], "early_out": "first_failure"}))
        return f"endx:{name}"

    def both(name, a, b):
        files.append(feature("minecraft:aggregate_feature", name, {"features": [a, b], "early_out": "none"}))
        return f"endx:{name}"

    floor = 0
    stacks = []
    for i, (depths, cap) in enumerate(THICKNESS_STEPS):
        top = cap if cap is not None else 100
        # "thick enough" = End stone at any one of a few depths (so one little air pocket in the
        # island doesn't leave a deep well in the mountain)
        files.append(feature("minecraft:aggregate_feature", f"end_mountain_thick_{i}", {
            "features": [f"endx:end_mountain_solid_{deep}_down" for deep in depths], "early_out": "first_success"}))
        for deep in depths:
            files.append(feature("minecraft:scatter_feature", f"end_mountain_solid_{deep}_down", {
                "places_feature": "endx:end_mountain_solid_check",
                "distribution": {"iterations": 1, "x": 0, "z": 0, "y": -1 - deep}}))
        start = max(floor, 1)   # (block 0 is the first block, placed on its own)
        files.append(feature("minecraft:scatter_feature", f"end_mountain_rise_{i}", {
            "places_feature": "endx:end_mountain_stone",
            "distribution": {"iterations": f"math.clamp(v.endx_mountain - {start}, 0, {top - start})",
                             "x": 0, "z": 0, "y": every(start, start + 99)}}))
        stacks.append(f"endx:end_mountain_rise_{i}")
        floor = top
    build = stacks[-1]
    for i in range(len(THICKNESS_STEPS) - 1, 0, -1):
        tier = first_must_work(f"end_mountain_tier_{i}", f"endx:end_mountain_thick_{i}", build)
        build = both(f"end_mountain_build_{i - 1}", stacks[i - 1], tier)
    start_column = first_must_work("end_mountain_start", "endx:end_mountain_first_block", build)
    first_must_work("end_mountain_column", "endx:end_mountain_thick_0", start_column)
    # the first block of a column: only into empty air, and only standing on End stone
    files.append(single_block("end_mountain_first_block", "minecraft:end_stone", ["minecraft:air"], on=["minecraft:end_stone"]))
    # every block above it: only into empty air. (These can't also ask "am I standing on End stone?":
    # the game checks a whole stack before it places any of it, so the second block would say no.)
    files.append(single_block("end_mountain_stone", "minecraft:end_stone", ["minecraft:air"]))
    # "is there End stone here?": a one-block structure of End stone that may only be built into End stone.
    # Nothing changes when it works, and it refuses on air. (A plain block feature can't do this check:
    # the game counts "put End stone where End stone already is" as a failure.)
    files.append(("features/end_mountain_solid_check.json", {
        "format_version": "1.21.60",
        "minecraft:structure_template_feature": {
            "description": {"identifier": "endx:end_mountain_solid_check"},
            "structure_name": "endx:mountain_solid_check",
            "facing_direction": "south",
            "ground_level": 0,
            "constraints": {"block_intersection": {
                "block_allowlist": ["minecraft:end_stone"], "only_check_intersection_for_motion_blocking_blocks": False}},
        }}))

    # 4. Void Crystals: a few tries per mountain chunk; a try higher up the mountain is more likely to work.
    crystal_y = (molang_height("variable.worldx", "variable.worldz")
                 + f"return (t.h > math.random(5, 40)) ? {GROUND} + t.h : {OUT_OF_THE_WAY};")
    files.append(rule("end_mountain_crystal_rule", "endx:void_crystal_cluster", "surface_pass", {
        "iterations": molang_chunk_near(RADIUS + 8) + f"return t.near ? {CRYSTAL_TRIES} : 0;",
        "coordinate_eval_order": "xzy",
        "x": {"distribution": "uniform", "extent": [0, 16]}, "z": {"distribution": "uniform", "extent": [0, 16]},
        "y": crystal_y,
    }))
    files.append(feature("minecraft:scatter_feature", "void_crystal_cluster", {
        "places_feature": "endx:void_crystal_on_end_stone",
        "distribution": {
            "iterations": 3, "coordinate_eval_order": "xzy",
            "x": {"distribution": "uniform", "extent": [-1, 1]}, "z": {"distribution": "uniform", "extent": [-1, 1]},
            "y": molang_height("variable.worldx", "variable.worldz") + f"return {GROUND} + t.h - variable.originy;",
        }}))
    files.append(single_block("void_crystal_on_end_stone", "endx:void_crystal", ["minecraft:air"], on=["minecraft:end_stone"]))

    # 5. A little Endurn Ore right at the surface of the mountain, so you can see blue specks in the rock.
    ore_y = (molang_height("variable.worldx", "variable.worldz")
             + f"return (t.h > 12) ? {GROUND} + t.h - math.random_integer(1, 2) : {OUT_OF_THE_WAY};")
    files.append(rule("end_mountain_ore_rule", "endx:endurn_ore_vein", "underground_pass", {
        "iterations": molang_chunk_near(RADIUS + 8) + f"return t.near ? {ORE_TRIES} : 0;",
        "coordinate_eval_order": "xzy",
        "x": {"distribution": "uniform", "extent": [0, 16]}, "z": {"distribution": "uniform", "extent": [0, 16]},
        "y": ore_y,
    }))
    return files


def finder_script():
    """scripts/end_mountain_spots.js: the same "where are the mountains" sum for the End Finder.
    (Only the whole-number part: which big squares have a range and where its middle is.)"""
    return f"""// Where the Endstone Mountains are. WRITTEN BY tools/make_mountains.py - change the numbers there, not here.
// The End is cut into big squares; each square may have one mountain range near its middle.
// This is the same sum the world generator uses (behavior_pack/feature_rules/end_mountain_rule.json),
// so the End Finder knows where the mountains are without having to search for them.
const CELL = {CELL}, SHIFT = {SHIFT};
const mod = (n, m) => ((n % m) + m) % m;

// The middle of the mountain range in big square (ci, cj), or undefined if that square has none.
export function mountainInCell(ci, cj) {{
  const a = mod(ci, 512), b = mod(cj, 512);
  const h1 = (a * 193 + b * 389 + 94) % 509;
  const h2 = (h1 * h1 + a * 53 + b * 29) % 499;
  const h3 = (h2 * h2 + h1 * 11 + 5) % 487;
  const h4 = (h3 * h3 + h2 * 3 + 7) % 479;
  if (h3 >= {CHANCE_N}) return undefined;
  const lng = (h2 % {2 * JITTER_LONG + 1}) - {JITTER_LONG}, sht = (h4 % {2 * JITTER_SHORT + 1}) - {JITTER_SHORT};
  const x = ci * CELL + SHIFT + CELL / 2 + (h1 % 2 ? lng : sht);
  const z = cj * CELL + SHIFT + CELL / 2 + (h1 % 2 ? sht : lng);
  if (Math.abs(x) <= {MAIN_ISLAND} && Math.abs(z) <= {MAIN_ISLAND}) return undefined; // not near the dragon island
  return {{ x, z }};
}}

// The middles of the mountain ranges around (x, z), nearest first.
export function mountainsNear(x, z, squares = 3) {{
  const ci = Math.floor((x - SHIFT) / CELL), cj = Math.floor((z - SHIFT) / CELL);
  const found = [];
  for (let i = ci - squares; i <= ci + squares; i++)
    for (let j = cj - squares; j <= cj + squares; j++) {{
      const m = mountainInCell(i, j);
      if (m) found.push(m);
    }}
  return found.sort((p, q) => Math.hypot(p.x - x, p.z - z) - Math.hypot(q.x - x, q.z - z));
}}
"""


def write(addon):
    bp = Path(addon) / "behavior_pack"
    for path, data in build():
        (bp / path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print("wrote", path)
    from mcstructure import Structure
    check = Structure((1, 1, 1))
    check.set(0, 0, 0, "minecraft:end_stone")
    (bp / "structures/endx").mkdir(parents=True, exist_ok=True)
    check.save(bp / "structures/endx/mountain_solid_check.mcstructure")
    print("wrote structures/endx/mountain_solid_check.mcstructure")
    (bp / "scripts/end_mountain_spots.js").write_text(finder_script(), encoding="utf-8")
    print("wrote scripts/end_mountain_spots.js")


# ---- pictures --------------------------------------------------------------------------------
def preview(folder):
    from PIL import Image
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    ranges = mountains_near(-3000, -3000, 3000, 3000)[:12]
    size, zoom = 2 * RADIUS + 16, 3
    sheet = Image.new("RGB", (4 * size * zoom, 3 * size * zoom), (30, 26, 44))
    for n, m in enumerate(ranges):
        g = [[height(m["x"] - size // 2 + ix, m["z"] - size // 2 + iz, m) for ix in range(size)] for iz in range(size)]
        tile = Image.new("RGB", (size, size), (30, 26, 44))
        for iz in range(size):
            for ix in range(size):
                h = g[iz][ix]
                if h <= 0:
                    continue
                # light from the top left, darker every 10 blocks so you can count the height
                slope = (g[iz][min(ix + 1, size - 1)] - g[iz][max(ix - 1, 0)]) + (g[min(iz + 1, size - 1)][ix] - g[max(iz - 1, 0)][ix])
                light = max(0.35, min(1.0, 0.7 - 0.12 * slope)) * (0.8 if h % 10 == 0 else 1)
                tile.putpixel((ix, iz), tuple(int(c * light) for c in (222, 226, 164)))
        sheet.paste(tile.resize((size * zoom, size * zoom), Image.NEAREST), ((n % 4) * size * zoom, (n // 4) * size * zoom))
        print(f"picture {n + 1}: range at x={m['x']} z={m['z']}, main peak {m['peak']} blocks tall")
    sheet.save(folder / "mountains_from_above.png")
    print("saved", folder / "mountains_from_above.png")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    write(sys.argv[1])
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1])
