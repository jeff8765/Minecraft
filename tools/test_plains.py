"""Checks the End Plains (End Grass + its plants) in a local Bedrock Dedicated Server.

It makes the same End terrain twice (seed 20261031): once with the End Plains rule taken out,
once with everything. Then it checks:
- the pack loads with no content-log errors or warnings about the plains files
- End Grass grows on the outer islands, in the plains zones the rule files describe, and nowhere else
- none of it is on the main dragon island (within 600 blocks of 0,0)
- every plant stands on End Grass, and plants pop off when their ground is taken away
- grass only ever replaces bare End stone: it is grown on purpose over a little test platform made
  of Voidwood, Void Stone, village blocks and chorus, and none of those may change
- away from the plains, the world is the same with and without them (the game never builds a
  world exactly the same way twice, so "the same" means within a few percent), and it prints how
  much Voidwood, Void Stone, village and chorus there is next to and inside the plains
  (one of the areas is picked because a village grows there, using the village script's own
  "where do villages go" sum, so the village comparison has something to compare; if an area
  has none of a kind of block in either world, that comparison is marked SKIP, not PASS)
- the places the README sends you to are still there, and /function end_plains finds the plains
It also prints a map of one plains area.
Map legend: " End Grass  i tuft  I tall grass  + Starbloom  . End stone  , End moss  L log  * leaves
            # Void Stone  ^ Void Crystal  c/C chorus  p purpur  b End bricks  e/E Endurn  ? something else

Usage: python tools/test_plains.py [path-to-server-folder] [port]
(Default server folder is ./server_plains, port 19230, world "PlainsTest". Takes about 7 minutes.)
"""
import ast
import json
import math
import queue
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bds  # noqa: E402
from bds import Server, ROOT  # noqa: E402

bds.TEST_PACK = ROOT / "tools" / "test_pack_plains"  # our own helper pack (see its scripts/test.js)
REPO_ADDON = ROOT / "EndAddon"

# ---- Where the plains are -------------------------------------------------------------------
# A chunk is "plains" when four gentle waves added together come out above ZONE_T. The same sum is
# written (in Molang, where math.sin uses degrees) in three rule files: end_plains_rule.json grows
# grass where it is true, and the Voidwood grove and Void Stone field rules skip those chunks.
# Change the numbers here AND in those three files together (this test checks they match).
ZONE_A = (0.46, 0.51, 0.6, 0.45)   # how fast each wave wiggles (bigger = smaller plains)
ZONE_P = (95, 115, 265, 75)        # where each wave starts
ZONE_T = 0.9                       # bigger = less of The End is plains (0.9 is about 28%)
OUTER = 624                        # nothing is planted closer to 0,0 than this (in x and in z)
PATCHES = 3                        # grass patches per plains chunk
ZONE_MOLANG = (f"math.sin(variable.originx * {ZONE_A[0]} + {ZONE_P[0]}) + math.sin(variable.originz * {ZONE_A[1]} + {ZONE_P[1]})"
               f" + math.sin((variable.originx + variable.originz) * {ZONE_A[2]} + {ZONE_P[2]})"
               f" + math.sin((variable.originx - variable.originz) * {ZONE_A[3]} + {ZONE_P[3]}) > {ZONE_T}")


def zone_value(ox, oz):
    """The wave sum for the chunk whose lowest corner is (ox, oz)."""
    s = lambda deg: math.sin(math.radians(deg))  # noqa: E731
    return (s(ox * ZONE_A[0] + ZONE_P[0]) + s(oz * ZONE_A[1] + ZONE_P[1])
            + s((ox + oz) * ZONE_A[2] + ZONE_P[2]) + s((ox - oz) * ZONE_A[3] + ZONE_P[3]))


def in_zone(ox, oz):
    return zone_value(ox, oz) > ZONE_T


def is_outer(ox, oz):
    return abs(ox + 8) > OUTER or abs(oz + 8) > OUTER


def near_zone(ox, oz):
    """True if this chunk or one of the 8 around it is an (outer) plains chunk: grass can reach here."""
    return any(in_zone(ox + dx, oz + dz) and is_outer(ox + dx, oz + dz)
               for dx in (-16, 0, 16) for dz in (-16, 0, 16))


def kind_of(c):
    return "in the plains" if in_zone(*c) else "next to plains" if near_zone(*c) else "away from plains"


# ---- What to look at ------------------------------------------------------------------------
SIZE = 144  # each area is 9x9 chunks (the most one ticking area allows)
AREAS = [  # (name, x1, z1)
    ("main_island", -64, -64),      # in a plains zone on paper, but must stay bare (dragon island)
    ("east", 1104, -64),            # no plains here: the README's jungle and Void Stone places
    ("south_plains", -208, 1296),
    ("south_edge", -64, 1232),      # plains meeting jungle and Void Stone
    ("south_east", 80, 1296),
    ("east_edge", 1344, -64),
    ("far_east", 1488, -64),
    ("northeast", 704, -896),
    ("southwest", -1024, 624),
]
MAP_AREA = "far_east"
# Areas well away from the plains where a village grew last time (seed 20261031), best first. The
# test adds the first one that still has a village spot in its middle chunk (see pick_village_area).
VILLAGE_AREAS = [(-144, -1264), (992, 208), (-16, 1104)]
VILLAGE_SCRIPT = ROOT / "tools" / "make_village_structures.py"
STANDARD_AREAS = [(-64, -64), (1104, -64), (-1248, -64), (-64, -1248), (-64, 1104), (896, -1040), (-1040, 896)]
PLAINS = ["endx:end_grass", "endx:end_grass_tuft", "endx:tall_end_grass", "endx:starbloom"]
PROTECTED = {  # blocks the grass must leave alone, in groups that are counted together
    "Voidwood": ["endx:voidwood_log", "endx:voidwood_leaves", "endx:end_moss"],
    "Void Stone": ["endx:void_stone", "endx:void_crystal"],
    # (Village Hearts turn into Endurn Bricks a little later, so they are counted as one group)
    "village": ["endx:endurn_bricks", "endx:villager_heart", "endx:golem_heart", "endx:endurn_block",
                "endx:voidwood_planks", "minecraft:end_stone_brick_slab", "minecraft:end_rod"],
    "End city / purpur": ["minecraft:purpur_block", "minecraft:purpur_pillar", "minecraft:end_bricks"],
    "chorus": ["minecraft:chorus_plant", "minecraft:chorus_flower"],
}
README_PLACES = [  # (what, x, z, block that must be near there) from README.md, seed 20261031
    ("jungle", 1224, 56, "endx:voidwood_log"),
    ("Void Stone field", 1146, -36, "endx:void_stone"),
]
MINE = ("end_grass", "end_plains", "tall_end_grass", "starbloom", "voidwood_grove_rule", "void_stone_field_rule")
E = "execute in the_end run "

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))


def skip(name, why):
    """A check that had nothing to look at. It is not counted as passed or failed."""
    results.append((name, None))
    print(f"[SKIP] {name}  ({why})")


# ---- A village to compare ------------------------------------------------------------------
def village_spots():
    """The chunk corners (x, z) where villages try to grow, worked out with village_chunk_of_cell
    from the village script. Only that little function and its two numbers are run: importing the
    whole script would rebuild every village file. Returns None if the script has changed shape."""
    try:
        tree = ast.parse(VILLAGE_SCRIPT.read_text(encoding="utf-8"))
        wanted = [n for n in tree.body
                  if (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("VILLAGE_CELL", "VILLAGE_JITTER"))
                  or (isinstance(n, ast.FunctionDef) and n.name == "village_chunk_of_cell")]
        ns = {}
        exec(compile(ast.Module(wanted, []), str(VILLAGE_SCRIPT), "exec"), ns)
        reach = 2000 // (16 * ns["VILLAGE_CELL"]) + 1
        chunks = (ns["village_chunk_of_cell"](gx, gz) for gx in range(-reach, reach) for gz in range(-reach, reach))
        return {(16 * cx, 16 * cz) for cx, cz in chunks}
    except Exception as e:  # noqa: BLE001
        print(f"   (could not read the village spots from {VILLAGE_SCRIPT.name}: {e})")
        return None


def pick_village_area():
    """A 9x9-chunk area with a village spot in its middle chunk and no plains in or next to it.
    Returns ((x1, z1), why) or (None, why)."""
    spots = village_spots()
    if spots is None:
        return None, "the village script no longer says where villages go"

    def clear(x, z):  # away from the plains, and not on top of another test area
        return (not any(near_zone(ox, oz) for ox in range(x, x + SIZE, 16) for oz in range(z, z + SIZE, 16))
                and not any(abs(x - ax) < SIZE and abs(z - az) < SIZE for _, ax, az in AREAS))

    for x, z in VILLAGE_AREAS:
        if (x + 64, z + 64) in spots and clear(x, z):
            return (x, z), "a village grew here last time"
    # The towns have moved since VILLAGE_AREAS was written: try the nearest spot that fits.
    others = sorted(((sx - 64, sz - 64) for sx, sz in spots if 900 < max(abs(sx), abs(sz)) < 1700 and clear(sx - 64, sz - 64)),
                    key=lambda a: abs(a[0]) + abs(a[1]))
    if others:
        return others[0], "the towns have moved, so this is a new spot to try (update VILLAGE_AREAS if a village grows)"
    return None, "no village spot is far enough from the plains"


# ---- Checks that don't need the server ------------------------------------------------------
def static_checks(addon):
    print("\n=== FILES ===")
    bp, rp = addon / "behavior_pack", addon / "resource_pack"
    plains_rule = json.loads((bp / "feature_rules/end_plains_rule.json").read_text())
    dist = plains_rule["minecraft:feature_rules"]["distribution"]
    check("plains rule uses the zone formula", dist["iterations"] == f"({ZONE_MOLANG}) ? {PATCHES} : 0", dist["iterations"][:60] + "...")
    check("plains rule keeps off the main island",
          dist["y"].startswith(f"(math.abs(variable.worldx) > {OUTER} || math.abs(variable.worldz) > {OUTER}) ?") and dist["y"].endswith(": 250"))
    for rule in ("voidwood_grove_rule", "void_stone_field_rule"):
        d = json.loads((bp / f"feature_rules/{rule}.json").read_text())["minecraft:feature_rules"]["distribution"]
        check(f"{rule} skips plains chunks", d["iterations"] == f"({ZONE_MOLANG}) ? 0 : 1")
    patch = json.loads((bp / "features/end_plains_patch.json").read_text())["minecraft:vegetation_patch_feature"]
    check("grass only replaces End stone, one block deep",
          patch["replaceable_blocks"] == ["minecraft:end_stone"] and patch["depth"] == 1 and patch["extra_deep_block_chance"] == 0)
    terrain = json.loads((rp / "textures/terrain_texture.json").read_text())["texture_data"]
    sounds = json.loads((rp / "blocks.json").read_text())
    lang = (rp / "texts/en_US.lang").read_text(encoding="utf-8")
    missing = []
    for block in PLAINS:
        name = block.split(":")[1]
        comp = json.loads((bp / f"blocks/{name}.json").read_text())["minecraft:block"]["components"]
        if name != "end_grass":
            cond = comp["minecraft:placement_filter"]["conditions"]
            check(f"{name} only stands on End Grass / End stone",
                  cond == [{"allowed_faces": ["up"], "block_filter": ["endx:end_grass", "minecraft:end_stone"]}])
        for inst in comp["minecraft:material_instances"].values():
            tex = terrain.get(inst["texture"], {}).get("textures")
            if not tex or not (rp / f"{tex}.png").exists():
                missing.append(f"texture {inst['texture']}")
        if block not in sounds:
            missing.append(f"sound for {block}")
        if f"tile.{block}.name=" not in lang:
            missing.append(f"name for {block}")
    check("every plains block has its textures, a sound and a name", not missing, ", ".join(missing))
    # The usual test areas (and the README's coordinates inside them) must stay out of the plains,
    # with 2 chunks to spare, so the other tests and the README keep working.
    clash = [(ox, oz) for x, z in STANDARD_AREAS[1:] for ox in range(x - 32, x + SIZE + 32, 16)
             for oz in range(z - 32, z + SIZE + 32, 16) if in_zone(ox, oz)]
    check("the other tests' areas are outside the plains zones", not clash, f"{len(clash)} plains chunks inside" if clash else "")
    n = sum(in_zone(ox, oz) for ox in range(-4000, 4000, 32) for oz in range(-4000, 4000, 32))
    print(f"   plains zones cover {100 * n / 250 ** 2:.1f}% of The End's chunks (worked out from the formula)")


# ---- Asking the server ----------------------------------------------------------------------
def box(x, z):
    return f"{x} {z} {x + SIZE - 1} {z + SIZE - 1}"


def snapshot(s, types):
    """{(chunk x, chunk z): {block: (how many, position fingerprint)}} for every chunk of every area."""
    data = {}
    for _, x, z in AREAS:
        lines = s.script("endxplains:chunks", f"{box(x, z)} {','.join(types)}", timeout=300)
        for line in lines:
            p = line.split()
            if p[0] == "C":
                data[(int(p[1]), int(p[2]))] = {t: tuple(map(int, c.split(":"))) for t, c in zip(types, p[3:])}
            elif p[0] == "ERR":
                print("   script error:", line)
    return data


def surface(s):
    """{(chunk x, chunk z): {"land": columns with ground, block name: columns whose top block it is}}"""
    data = {}
    for _, x, z in AREAS:
        for line in s.script("endxplains:surface", box(x, z), timeout=300):
            p = line.split()
            if p[0] == "S":
                data[(int(p[1]), int(p[2]))] = {"land": int(p[3]), **{k: int(v) for k, v in (kv.split("=") for kv in p[4:])}}
    return data


def generate(s):
    time.sleep(3)
    for name, x, z in AREAS:
        s.cmd(f"{E}tickingarea add {x} 0 {z} {x + SIZE - 1} 255 {z + SIZE - 1} {name}")
    print("Waiting for The End to generate...")
    time.sleep(90)


class WithoutPlains(Server):
    """The same add-on, but with the End Plains rule taken out (nothing places End Grass)."""
    def setup(self):
        super().setup()
        (self.dir / "behavior_packs/EndAdventures_BP/feature_rules/end_plains_rule.json").unlink()


def is_block(s, x, y, z, block):
    return s.cmd(f"{E}testforblock {x} {y} {z} {block}")[0]


def platform_test(s):
    """Grow a grass patch on purpose over a platform full of other things: only bare End stone may change."""
    print("\n=== GRASS ONLY REPLACES BARE END STONE (a patch grown over a test platform) ===")
    _, ax, az = AREAS[2]
    cx, cz, top = ax + 72, az + 72, 171   # high in the air, above the islands
    s.cmd(f"{E}fill {cx - 10} {top - 1} {cz - 10} {cx + 10} {top} {cz + 10} end_stone")
    in_ground = {(-3, -3): "endx:end_moss", (-1, -3): "endx:void_stone", (1, -3): "endx:endurn_bricks",
                 (3, -3): "minecraft:end_bricks", (-3, -1): "minecraft:purpur_block", (3, -1): "endx:voidwood_planks",
                 (-3, 1): "endx:endurn_block", (3, 1): "minecraft:obsidian"}
    on_top = {(-1, 2): "endx:voidwood_log", (1, 2): "minecraft:chorus_plant", (0, 4): "endx:voidwood_leaves",
              (2, 4): "minecraft:end_rod", (-1, -3): "endx:void_crystal"}
    for (dx, dz), block in in_ground.items():
        s.cmd(f"{E}setblock {cx + dx} {top} {cz + dz} {block}")
    for (dx, dz), block in on_top.items():
        s.cmd(f"{E}setblock {cx + dx} {top + 1} {cz + dz} {block}")
    placed = s.cmd(f"{E}place feature endx:end_plains_patch {cx} {top} {cz}")
    time.sleep(1)
    changed = [b for (dx, dz), b in in_ground.items() if not is_block(s, cx + dx, top, cz + dz, b)]
    changed += [b for (dx, dz), b in on_top.items() if not is_block(s, cx + dx, top + 1, cz + dz, b)]
    check("the patch left moss, Void Stone, village blocks, logs, leaves and chorus alone", placed[0] and not changed,
          "changed: " + ", ".join(changed) if changed else placed[1] if not placed[0] else f"{len(in_ground) + len(on_top)} blocks checked")
    covered = [b for (dx, dz), b in on_top.items() if b != "endx:void_crystal"
               and not is_block(s, cx + dx, top, cz + dz, "minecraft:end_stone")]
    check("End stone under a log, leaves or chorus plant stays End stone", not covered, ", ".join(covered))
    grass = s.count(cx - 10, top, cz - 10, cx + 10, top, cz + 10, "endx:end_grass")
    check("the patch turned the bare End stone around them into End Grass", grass >= 100, f"{grass} grass blocks")
    deep = s.count(cx - 10, top - 1, cz - 10, cx + 10, top - 1, cz + 10, "minecraft:end_stone")
    check("only the top layer changed (the End stone underneath is untouched)", deep == 441, f"{deep} of 441 blocks")


def plant_tests(s):
    """Plants in mid-air above the first plains area: do they stay on good ground and pop off bad ground?"""
    print("\n=== PLANTS: staying put and popping off ===")
    _, ax, az = AREAS[2]
    y = 190
    for i, plant in enumerate(PLAINS[1:]):
        name = plant.split(":")[1]
        for j, (ground, stays) in enumerate([("endx:end_grass", True), ("minecraft:end_stone", True), ("minecraft:glass", False)]):
            x, z = ax + 8 + 4 * i, az + 8 + 4 * j
            s.cmd(f"{E}setblock {x} {y} {z} endx:end_grass")
            s.cmd(f"{E}setblock {x} {y + 1} {z} {plant}")
            placed = is_block(s, x, y + 1, z, plant)
            if ground != "endx:end_grass":
                s.cmd(f"{E}setblock {x} {y} {z} {ground}")
                time.sleep(1)
            still = is_block(s, x, y + 1, z, plant)
            check(f"{name} on {ground.split(':')[1]} {'stays' if stays else 'pops off'}", placed and still == stays)
        x, z = ax + 8 + 4 * i, az + 24
        s.cmd(f"{E}setblock {x} {y} {z} endx:end_grass")
        s.cmd(f"{E}setblock {x} {y + 1} {z} {plant}")
        s.cmd(f"{E}setblock {x} {y} {z} air")
        time.sleep(1)
        check(f"{name} pops off when its ground is removed", is_block(s, x, y + 1, z, "air"))
    # what drops: tufts and tall grass only with shears (a Starbloom always drops itself, like any block)
    lx, lz = ax + 40, az + 40
    s.cmd(f"{E}fill {lx - 3} {y - 1} {lz - 3} {lx + 3} {y - 1} {lz + 3} glass")  # a floor for the drops
    for table, tool, want in [("end_grass_tuft", "", ""), ("end_grass_tuft", " shears", "endx:end_grass_tuft*1"),
                              ("tall_end_grass", "", ""), ("tall_end_grass", " shears", "endx:tall_end_grass*1")]:
        s.script("endxplains:items", f"{lx} {y} {lz} 6")  # clear old drops first
        s.cmd(f'{E}loot spawn {lx} {y} {lz} loot "blocks/{table}"{tool}')
        time.sleep(1)
        got = next((l[6:].strip() for l in s.script("endxplains:items", f"{lx} {y} {lz} 6") if l.startswith("ITEMS")), "?")
        check(f"{table} broken {'with shears' if tool else 'by hand'} drops {want or 'nothing'}", got == want, f"got {got or 'nothing'}")


def finder_test(s):
    """/function end_plains from the console (it runs: scriptevent endx:find plains)."""
    print("\n=== END FINDER: scriptevent endx:find plains (twice: search, then remembered) ===")
    s.cmd(f"{E}tickingarea remove_all")  # the finder needs a ticking area of its own (the game allows 10)
    spots = []
    for _ in range(2):
        s.drain()
        s.send("scriptevent endx:find plains")
        end, spot, done = time.time() + 300, None, False
        while time.time() < end and not done:
            try:
                line = s.lines.get(timeout=1)
            except queue.Empty:
                continue
            if "[EndFinder]" in line:
                text = line.split("[EndFinder]", 1)[1].strip()
                print("   " + text)
                m = re.search(r"FOUND plains at (-?\d+) (-?\d+) (-?\d+) \((\w+)\)", text)
                if m:
                    spot = (*map(int, m.groups()[:3]), m.group(4))
                done = bool(m) or "No " in text or "failed" in text
        spots.append(spot)
    check("the finder finds End Plains", spots[0] is not None)
    check("the finder remembers them the second time", spots[1] is not None and spots[1][3] == "remembered")
    if spots[0]:
        x, y, z, _ = spots[0]
        s.cmd(f"{E}tickingarea remove_all")
        s.cmd(f"{E}tickingarea add {x - 8} 0 {z - 8} {x + 8} 255 {z + 8} findercheck")
        time.sleep(8)
        check("the finder puts you on End Grass, outside the main island",
              is_block(s, x, y - 1, z, "endx:end_grass") and max(abs(x), abs(z)) > 600, f"x={x} y={y} z={z}")
    return spots[0]


def main():
    server_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "server_plains"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 19230
    # Other work may be changing the add-on while this runs, so both worlds use one frozen copy.
    frozen = server_dir / "_addon_copy"
    shutil.rmtree(frozen, ignore_errors=True)
    shutil.copytree(REPO_ADDON, frozen)
    bds.ADDON = frozen
    static_checks(frozen)
    protected = [t for types in PROTECTED.values() for t in types]
    spot, why = pick_village_area()
    if spot:
        AREAS.append(("village_away", *spot))
        print(f"   village area for the comparison: x {spot[0]}..{spot[0] + SIZE - 1}, z {spot[1]}..{spot[1] + SIZE - 1} ({why})")
    else:
        print(f"   no village area added for the comparison: {why}")

    print("\n=== WORLD 1: without the End Plains rule ===")
    with WithoutPlains(server_dir, world="PlainsTest", port=port) as s:
        generate(s)
        before = snapshot(s, protected + ["endx:end_grass"])
    check("no End Grass at all when the plains rule is taken out", sum(c["endx:end_grass"][0] for c in before.values()) == 0)

    print("\n=== WORLD 2: with End Plains ===")
    with Server(server_dir, world="PlainsTest", port=port) as s:
        generate(s)
        after = snapshot(s, protected + PLAINS)
        top = surface(s)
        grass_checks = {}
        for name, x, z in AREAS:
            lines = s.script("endxplains:checks", box(x, z), timeout=300)
            g = next(l.split() for l in lines if l.startswith("GRASS"))
            p = next(l for l in lines if l.startswith("PLANTS"))
            grass_checks[name] = (int(g[1]), int(g[2]), int(g[3]), " ".join(g[4:]), int(p.split()[2]), p.split("|")[1].strip(),
                                  " ".join(p.split("|")[0].split()[3:]))
        _, mx, mz = next(a for a in AREAS if a[0] == MAP_AREA)
        picture = [l for l in s.script("endxplains:map", f"{mx + 12} {mz + 42} {mx + 131} {mz + 101}", timeout=300) if l.startswith("|")]
        platform_test(s)
        plant_tests(s)
        found = finder_test(s)
        errors = s.pack_errors()

    area_of = {(cx, cz): (name, cx in (x, x + SIZE - 16) or cz in (z, z + SIZE - 16))
               for name, x, z in AREAS for cx in range(x, x + SIZE, 16) for cz in range(z, z + SIZE, 16)}
    # Chunks on the rim of a test area are only half finished (their neighbours never loaded),
    # so the checks below use the 7x7 chunks in the middle of each area.
    inner = [c for c in after if not area_of[c][1]]

    print("\n=== END GRASS PER AREA (144 x 144 blocks each) ===")
    print(f"{'area':13s} {'land':>6s} {'grass':>6s} {'tufts':>6s} {'tall':>5s} {'blooms':>6s} {'plains chunks':>14s} {'grass on them':>14s}")
    for name, x, z in AREAS:
        cs = [c for c in after if area_of[c][0] == name]
        tot = {t: sum(after[c][t][0] for c in cs) for t in PLAINS}
        land = sum(top[c]["land"] for c in cs)
        zone = [c for c in cs if in_zone(*c) and is_outer(*c) and top[c]["land"] >= 64]
        zland = sum(top[c]["land"] for c in zone)
        zgrass = sum(top[c].get("endx:end_grass", 0) for c in zone)
        print(f"{name:13s} {land:6d} {tot[PLAINS[0]]:6d} {tot[PLAINS[1]]:6d} {tot[PLAINS[2]]:5d} {tot[PLAINS[3]]:6d}"
              f" {len(zone):8d} of 81 {(f'{100 * zgrass / zland:.0f}%' if zland else '-'):>14s}")
    print("(land = columns with any ground; plains chunks = chunks the formula calls plains that have land;\n"
          " grass on them = how much of their surface is End Grass)")

    print("\n=== CHECKS ===")
    total = {t: sum(c[t][0] for c in after.values()) for t in PLAINS}
    outer = [c for c in inner if area_of[c][0] != "main_island"]
    zone = [c for c in outer if in_zone(*c) and is_outer(*c) and abs(zone_value(*c) - ZONE_T) > 0.03 and top[c]["land"] >= 64]
    grassy = [c for c in zone if after[c]["endx:end_grass"][0] > 0]
    zland = sum(top[c]["land"] for c in zone)
    zgrass = sum(top[c].get("endx:end_grass", 0) for c in zone)
    check("End Grass grows on the outer islands", total["endx:end_grass"] > 20000, f"{total['endx:end_grass']} blocks in {len(AREAS) - 1} outer areas")
    check("plains chunks with land have End Grass (at least 97 in 100)", len(grassy) >= 0.97 * len(zone), f"{len(grassy)} of {len(zone)} chunks")
    check("plains are mostly grass (over 60% of the surface)", zland and zgrass / zland > 0.6, f"{100 * zgrass / max(zland, 1):.0f}% of {zland} columns")
    far = [c for c in after if area_of[c][0] != "main_island" and not near_zone(*c)]
    stray = [c for c in far if after[c]["endx:end_grass"][0] > 0]
    check("no End Grass away from the plains zones", not stray, f"{len(stray)} chunks, e.g. {stray[:3]}" if stray else f"{len(far)} chunks checked")
    plants = sum(total[t] for t in PLAINS[1:])
    share = plants / max(total["endx:end_grass"], 1)
    check("plants are scattered, not a carpet (5% to 25% of the grass)", 0.05 <= share <= 0.25,
          f"{plants} plants on {total['endx:end_grass']} grass = {100 * share:.0f}%")
    check("all three plants grow", all(total[t] > 0 for t in PLAINS[1:]), ", ".join(f"{t.split(':')[1]} {total[t]}" for t in PLAINS[1:]))

    main_chunks = [c for c in after if area_of[c][0] == "main_island"]
    main_zone = sum(1 for c in main_chunks if in_zone(*c))
    main_land = sum(top[c]["land"] for c in main_chunks)
    main_grass = sum(after[c][t][0] for c in main_chunks for t in PLAINS)
    check("main island has no End Grass or plants", main_grass == 0 and main_land > 5000 and main_zone > 40,
          f"{main_grass} blocks; {main_zone} of its 81 chunks would be plains without the 600-block rule; {main_land} land columns")
    check("no End Grass within 600 blocks of 0,0", sum(g[1] for g in grass_checks.values()) == 0)
    def tally(i):
        """Adds up the "block=count" lists the helper pack printed for each area."""
        out = {}
        for g in grass_checks.values():
            for kv in g[i].split():
                out[kv.split("=")[0]] = out.get(kv.split("=")[0], 0) + int(kv.split("=")[1])
        return out

    # A village piece built after the grass can swap the block under a tuft (it pops off, dropping
    # nothing, the next time something next to it changes). That should stay very rare.
    orphans = sum(g[4] for g in grass_checks.values())
    below = {k.split(":")[1]: v for k, v in tally(6).items() if k not in ("endx:end_grass", "minecraft:end_stone")}
    check("plants stand on End Grass or End stone (fewer than 1 in 500 end up on something built later)", orphans <= plants / 500,
          f"{orphans} of {plants} plants: " + ", ".join(f"{v} on {k}" for k, v in below.items()) + "; e.g. at "
          + " ".join(g[5] for g in grass_checks.values() if g[5])[:60] if orphans else f"all {plants}")
    covered = tally(3)
    print(f"   (End Grass with something built or grown on top of it afterwards: {sum(g[2] for g in grass_checks.values())}"
          f" of {total['endx:end_grass']}: " + ", ".join(f"{k.split(':')[1]} {v}" for k, v in sorted(covered.items())) + ")")

    print("\n=== THE MIX: other things with and without the plains (middle 7x7 chunks of each area) ===")
    print(f"{'blocks':18s} {'where':17s} {'chunks':>6s} {'without plains':>15s} {'with plains':>12s} {'change':>7s}")
    for group, types in PROTECTED.items():
        for kind in ("away from plains", "next to plains", "in the plains"):
            cs = [c for c in inner if area_of[c][0] != "main_island" and kind_of(c) == kind]
            n1 = sum(before[c][t][0] for c in cs for t in types)
            n2 = sum(after[c][t][0] for c in cs for t in types)
            change = f"{100 * (n2 - n1) / n1:+.0f}%" if n1 else "-"
            print(f"{group:18s} {kind:17s} {len(cs):6d} {n1:15d} {n2:12d} {change:>7s}")
            if kind == "away from plains":
                name = f"{group} away from the plains is the same with and without them (within 10%)"
                if n1 == 0 and n2 == 0:
                    skip(name, f"no {group} blocks in these {len(cs)} chunks in either world, so nothing to compare")
                else:
                    check(name, abs(n2 - n1) <= 0.1 * n1, f"{n1} -> {n2}")
    print("(Groves and Void Stone fields skip plains chunks in both worlds. What is left \"in the plains\" spills\n"
          " over from next door. Grass and those only ever take bare End stone, so whichever gets to a spot\n"
          " first keeps it. Chorus plants need End stone under them, so fewer grow where grass got there first.)")

    print("\n=== README PLACES ===")
    for what, x, z, block in README_PLACES:
        n = sum(after[c][block][0] for c in after if abs(c[0] + 8 - x) <= 24 and abs(c[1] + 8 - z) <= 24)
        check(f"README {what} at x={x} z={z} is still there", n > 0, f"{n} blocks")

    print(f"\n=== MAP: part of {MAP_AREA} (x {mx + 12}..{mx + 131}, z {mz + 42}..{mz + 101}; north at the top) ===")
    for line in picture:
        print("   " + line)
    if found:
        print(f"   go and look (seed 20261031): /execute in the_end run tp @s {found[0]} {found[1] + 2} {found[2]}")

    print("\n=== CONTENT LOG ===")
    # ("The block at ..." lines are just our own testforblock questions being answered "no")
    mine = [l for l in errors if any(k in l for k in MINE) and "The block at" not in l]
    for line in mine[:30]:
        print("   " + line[:300])
    check("no content-log errors or warnings about the plains files", not mine, f"{len(mine)} lines" if mine else "")
    others = [l for l in errors if not any(k in l for k in MINE) and "[EndFinder]" not in l]
    if others:
        print(f"   ({len(others)} lines about other files, not part of this test; first few:)")
        for line in others[:5]:
            print("      " + line[:200])

    failed = [n for n, ok in results if ok is False]
    skipped = [n for n, ok in results if ok is None]
    ran = len(results) - len(skipped)
    print(f"\n{ran - len(failed)} of {ran} checks passed"
          + (f", {len(skipped)} skipped (nothing to compare)" if skipped else "")
          + (": FAILED " + "; ".join(failed) if failed else " - all good" if not skipped else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
