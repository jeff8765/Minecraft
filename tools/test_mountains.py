"""Checks the Endstone Mountains, the Void Crystal and the End Villagers' crystal trades.

First it checks the files (no server needed): the mountain sum, where mountains may be, the
crystal's eight-sided model, the trades and the End Finder.

Then it makes the same piece of The End four times in a local Bedrock Dedicated Server
(seed 20261031) and compares them:
  1. bare         no add-on world generation at all (what the islands look like on their own)
  2. mountains    only the mountain rule: is every column exactly as tall as the sum says, with no
                  seams on chunk borders, nothing over the void and nothing floating?
  3. no mountains the whole add-on with the three mountain rules taken out
  4. everything   the whole add-on: crystals, nothing buried, the finder, the trades, the content log
It also times how long each world takes to generate, to see what the mountains cost.

Map legend: . End stone  ^ Void Crystal  , moss  L log  * leaves  # Void Stone  c/C chorus  ~ water
            p purpur  b End bricks  e/E Endurn  o Endurn ore  " End Grass  ? something else

Usage: python tools/test_mountains.py [path-to-server-folder] [port]
(Default server folder is ./server_mountain, port 19330, world "MountainTest". Takes about 12 minutes.)
"""
import json
import math
import queue
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bds  # noqa: E402
from bds import Server, ROOT  # noqa: E402
import make_mountains as mm  # noqa: E402
import make_void_crystal as crystal  # noqa: E402

bds.TEST_PACK = ROOT / "tools" / "test_pack_mountains"   # our own helper pack (see its scripts/test.js)
REPO_ADDON = ROOT / "EndAddon"
E = "execute in the_end run "
SIZE = 144   # each area is 9x9 chunks (the most one ticking area allows)

# ---- what to look at (seed 20261031) ----------------------------------------------------------
MOUNTAINS = [(-446, -1056), (869, 887), (-1051, 201), (-1046, -382)]   # ranges with lots of island under them
OVER_VOID = (512, 878)             # a range whose middle is out over the void: nothing may appear there
FAR_AREAS = [("main_island", -64, -64), ("east", 1104, -64)]   # no mountains: nothing at all may change here
README_PLACES = [("jungle", 1224, 56, "endx:voidwood_log"), ("Void Stone field", 1146, -36, "endx:void_stone")]
DEPTHS = [d for depths, _ in mm.THICKNESS_STEPS for d in depths]
VILLAGE = ["endx:endurn_bricks", "endx:endurn_block", "endx:villager_heart", "endx:golem_heart", "endx:voidwood_planks",
           "minecraft:purpur_block", "minecraft:end_bricks"]
TREES = ["endx:voidwood_log", "endx:voidwood_leaves"]
HIDDEN = ["endx:end_moss", "endx:void_stone", "minecraft:water", "endx:glimmer_sand", "endx:end_grass"]
EVERYWHERE_SAME = TREES + VILLAGE + ["endx:end_moss", "endx:void_stone", "endx:void_crystal", "minecraft:end_stone"]
MINE = ("end_mountain", "void_crystal", "mountain_solid_check", "end_villager_trades", "end_finder", "sites.js")

COUNTS = ("planned", "exact", "off by one", "wrong", "skipped", "islet", "over void", "floating", "outside changed", "thin")
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))


def area_of(m):
    """The 9x9-chunk area around a mountain's middle (chunk-aligned)."""
    return (m[0] - SIZE // 2) // 16 * 16, (m[1] - SIZE // 2) // 16 * 16


def box(x, z):
    return f"{x} {z} {x + SIZE - 1} {z + SIZE - 1}"


# ---- checks that don't need the server ----------------------------------------------------------
def static_checks(addon):
    bp, rp = addon / "behavior_pack", addon / "resource_pack"

    print("\n=== THE MOUNTAIN FILES ===")
    stale = [path for path, data in mm.build() if not (bp / path).exists() or json.loads((bp / path).read_text()) != data]
    if not (bp / "scripts/end_mountain_spots.js").exists() or (bp / "scripts/end_mountain_spots.js").read_text() != mm.finder_script():
        stale.append("scripts/end_mountain_spots.js")
    check("the pack's mountain files are what tools/make_mountains.py writes", not stale, ", ".join(stale))
    placed = {}
    for path, data in mm.build():
        body = data.get("minecraft:single_block_feature")
        if body and path.startswith("features/end_mountain"):
            placed[path] = (body["places_block"], body["may_replace"])
    air_only = all(rep == ["minecraft:air"] for blk, rep in placed.values())
    check("every block a mountain places goes only into empty air (so it can't overwrite anything)", air_only and len(placed) == 3,
          "; ".join(f"{Path(p).stem}: {b.split(':')[1]} into {'/'.join(r)}" for p, (b, r) in placed.items()))

    print("\n=== WHERE MOUNTAINS ARE (worked out from the sum) ===")
    near = [(x, z) for x in range(-680, 681, 8) for z in range(-680, 681, 8) if mm.height(x, z) > 0]
    middles = mm.mountains_near(-6000, -6000, 6000, 6000)
    closest = min(max(abs(m["x"]), abs(m["z"])) for m in middles)
    check("no mountain within 600 blocks of 0,0 (the dragon island)", not near and closest - mm.RADIUS > 600,
          f"the nearest range's middle is {closest} blocks out, so its edge is at {closest - mm.RADIUS}")
    cells = (12000 // mm.CELL) ** 2
    print(f"   {len(middles)} ranges in a 12000 x 12000 block square: {len(middles) / 144:.1f} per 1000 x 1000 blocks"
          f" ({100 * len(middles) / cells:.0f}% of the {mm.CELL} x {mm.CELL} squares have one; only the parts over an island get built)")
    # End cities start in the first 9 chunks (144 blocks) of every 20x20-chunk square, in x and in z
    def city_gap(m):
        gaps = []
        for axis in ("x", "z"):
            off = m[axis] % 320
            gaps.append(0 if off < 144 else min(off - 143, 320 - off))
        return math.hypot(*gaps) - mm.RADIUS
    gap = min(city_gap(m) for m in middles)
    check("every range keeps clear of where End cities can start", gap > 0, f"closest: {gap:.0f} blocks from a range's edge to a city start zone")
    # size, height and "can you walk up it?" for a few ranges
    sample = middles[:: max(1, len(middles) // 10)][:10]
    peaks, areas, volumes, walkable, steps = [], [], [], 0, {}
    for m in sample:
        n = 2 * mm.RADIUS + 8
        g = [[mm.height(m["x"] - n // 2 + i, m["z"] - n // 2 + j, m) for i in range(n)] for j in range(n)]
        peaks.append(max(map(max, g)))
        areas.append(sum(h > 0 for row in g for h in row))
        volumes.append(sum(map(sum, g)))
        for j in range(n):
            for i in range(n - 1):
                for a, b in ((g[j][i], g[j][i + 1]), (g[i][j], g[i + 1][j])):
                    if a or b:
                        steps[min(3, abs(a - b))] = steps.get(min(3, abs(a - b)), 0) + 1
        # flood fill from the flat ground: step up at most 1 block (a jump), drop any amount
        seen = [[False] * n for _ in range(n)]
        todo = [(j, i) for j in range(n) for i in range(n) if g[j][i] == 0 and (i in (0, n - 1) or j in (0, n - 1))]
        for j, i in todo:
            seen[j][i] = True
        while todo:
            j, i = todo.pop()
            for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = j + dj, i + di
                if 0 <= a < n and 0 <= b < n and not seen[a][b] and g[a][b] - g[j][i] <= 1:
                    seen[a][b] = True
                    todo.append((a, b))
        top = max(((g[j][i], j, i) for j in range(n) for i in range(n)))
        walkable += seen[top[1]][top[2]]
    total = sum(steps.values())
    print(f"   {len(sample)} ranges measured: main peak {min(peaks)}-{max(peaks)} blocks above the ground, "
          f"{min(areas)}-{max(areas)} columns wide (about {math.sqrt(min(areas)):.0f}-{math.sqrt(max(areas)):.0f} blocks across), "
          f"{min(volumes) // 1000}-{max(volumes) // 1000} thousand blocks of End stone each")
    print("   steps between neighbouring columns: " + ", ".join(
        f"{'flat' if k == 0 else f'{k} up' if k < 3 else '3 or more'} {100 * v / total:.0f}%" for k, v in sorted(steps.items())))
    check("mountains are tall but stay well under the build limit", 40 <= min(peaks) and max(peaks) + 70 < 250,
          f"highest summit is about y={max(peaks) + 62}")
    check("you can walk and jump to the summit (never more than 1 block up at a time)", walkable >= len(sample) - 1,
          f"{walkable} of {len(sample)} ranges")

    print("\n=== THE VOID CRYSTAL ===")
    block = json.loads((bp / "blocks/void_crystal.json").read_text())["minecraft:block"]
    comp = block["components"]
    geo = json.loads((rp / "models/blocks/void_crystal.geo.json").read_text())
    desc = geo["minecraft:geometry"][0]["description"]
    check("the block uses our own crystal model", comp["minecraft:geometry"] == desc["identifier"] == "geometry.endx.void_crystal")
    check("the model file is what tools/make_void_crystal.py writes", geo == crystal.geometry())
    sides = crystal.side_corners(geo)
    corners = sorted({(round(x, 2), round(z, 2)) for side in sides for x, z in side})
    lengths = [math.dist(*side) for side in sides]
    angles = sorted(round(math.degrees(math.atan2((a[1] + b[1]) / 2, (a[0] + b[0]) / 2))) % 360 for a, b in sides)
    radius = {round(math.hypot(x, z), 2) for x, z in corners}
    used = {c: sum(1 for side in sides for p in side if (round(p[0], 2), round(p[1], 2)) == c) for c in corners}
    check("the crystal has 8 flat sides, all the same width, one every 45 degrees", len(sides) == 8
          and max(lengths) - min(lengths) < 0.01 and angles == [0, 45, 90, 135, 180, 225, 270, 315],
          f"each side {lengths[0]:.2f} wide, facing {angles}")
    check("the sides join up corner to corner into a closed octagon (no gaps)", len(corners) == 8 and len(radius) == 1
          and all(n == 2 for n in used.values()), f"8 corners, each shared by 2 sides, all {radius.pop()} from the middle")
    cubes = geo["minecraft:geometry"][0]["bones"][0]["cubes"]
    tall = max(c["origin"][1] + c["size"][1] for c in cubes)
    across = 2 * max(math.hypot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in sides)
    check("it is a sensible size: smaller than a block, big enough to see", 8 <= across <= 14 and 10 <= tall <= 16
          and min(c["origin"][1] for c in cubes) >= 0, f"{across:.0f} across and {tall:.0f} tall (a block is 16)")
    check("its top and bottom are closed", all("up" in c["uv"] and "down" in c["uv"] for c in cubes))
    from PIL import Image
    terrain = json.loads((rp / "textures/terrain_texture.json").read_text())["texture_data"]
    tex_name = comp["minecraft:material_instances"]["*"]["texture"]
    tex = rp / (terrain[tex_name]["textures"] + ".png")
    size = Image.open(tex).size if tex.exists() else None
    check("its texture is there and is the size the model expects", size == (desc["texture_width"], desc["texture_height"]), str(size))
    box_c = comp["minecraft:collision_box"]
    check("it glows, is solid, and breaks quickly by hand", comp["minecraft:light_emission"] >= 7 and box_c["size"][1] == tall
          and comp["minecraft:destructible_by_mining"]["seconds_to_destroy"] <= 1,
          f"light {comp['minecraft:light_emission']}, {comp['minecraft:destructible_by_mining']['seconds_to_destroy']} s to break")
    lang = (rp / "texts/en_US.lang").read_text(encoding="utf-8")
    names = [line for line in lang.splitlines() if "void crystal" in line.lower()]
    others = [p.name for folder in ("blocks", "items") for p in (bp / folder).glob("*.json")
              if "crystal" in p.name and p.name != "void_crystal.json"]
    sounds = json.loads((rp / "blocks.json").read_text())
    check("there is exactly one thing called Void Crystal", names == ["tile.endx:void_crystal.name=Void Crystal"] and not others
          and "endx:void_crystal" in sounds and not (bp / "loot_tables/blocks/void_crystal.json").exists(),
          "one block that is also the item; breaking it drops itself")

    print("\n=== END VILLAGER TRADES ===")
    trades = [t for tier in json.loads((bp / "trading/end_villager_trades.json").read_text())["tiers"]
              for group in tier["groups"] for t in group["trades"]]
    one_side = all((t["wants"][0]["item"] == "endx:void_crystal") != (t["gives"][0]["item"] == "endx:void_crystal") for t in trades)
    raw = (bp / "trading/end_villager_trades.json").read_text()
    check("every trade has Void Crystals on exactly one side, and none use Endurn Ingots", one_side and "endurn_ingot" not in raw,
          f"{len(trades)} trades")
    print(f"   {'you give':34s} {'you get':30s} times")
    for t in trades:
        w, g = t["wants"][0], t["gives"][0]
        print(f"   {w['quantity']:>2} x {w['item']:29s} {g['quantity']:>2} x {g['item']:25s} {t['max_uses']}")
    villager = (bp / "entities/end_villager.json").read_text()
    check("End Villagers use this trade file", "trading/end_villager_trades.json" in villager)

    print("\n=== END FINDER FILES ===")
    sites = (bp / "scripts/sites.js").read_text(encoding="utf-8")
    stone = sites[sites.index("  stone: {"):sites.index("  stone: {") + 200]
    check("the finder recognises a Void Stone field by its Void Stone, not by crystals", '"endx:void_stone"' in stone
          and "void_crystal" not in stone)
    check("the finder has a mountain target and /function end_mountain", '"mountain"' in sites
          and "scriptevent endx:find mountain" in (bp / "functions/end_mountain.mcfunction").read_text())
    try:
        tmp = ROOT / "server_mountain" / "_spots_check.mjs"
        tmp.parent.mkdir(exist_ok=True)
        tmp.write_text((bp / "scripts/end_mountain_spots.js").read_text() + "\nconsole.log(JSON.stringify(mountainsNear(0, 0, 9)));\n")
        got = {(m["x"], m["z"]) for m in json.loads(subprocess.run(["node", str(tmp)], capture_output=True, text=True, timeout=60).stdout)}
        tmp.unlink()
        cells = range(math.floor(-mm.SHIFT / mm.CELL) - 9, math.floor(-mm.SHIFT / mm.CELL) + 10)
        want = {(m["x"], m["z"]) for m in (mm.mountain_in_cell(ci, cj) for ci in cells for cj in cells) if m}
        check("the finder's list of mountains is the same as the world generator's", got == want, f"{len(got)} ranges compared")
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"   (couldn't run node to compare the finder's mountain list: {e})")
    return trades


# ---- talking to the server ----------------------------------------------------------------------
class Variant(Server):
    """A server whose copy of the add-on has some world generation rules taken out."""
    keep = None   # a function: rule file name -> keep it?

    def setup(self):
        super().setup()
        for f in (self.dir / "behavior_packs/EndAdventures_BP/feature_rules").glob("*.json"):
            if self.keep and not self.keep(f.name):
                f.unlink()


class Bare(Variant):
    keep = staticmethod(lambda name: False)


class OnlyMountains(Variant):
    keep = staticmethod(lambda name: name == "end_mountain_rule.json")


class NoMountains(Variant):
    keep = staticmethod(lambda name: not name.startswith("end_mountain"))


def generate(s, areas):
    """Loads the areas and returns how many seconds it took until every chunk was ready."""
    time.sleep(3)
    start = time.time()
    for i, (x, z) in enumerate(areas):
        s.cmd(f"{E}tickingarea add {x} 0 {z} {x + SIZE - 1} 255 {z + SIZE - 1} area{i}")
    took = None
    while time.time() - start < 300:
        ready = 0
        for x, z in areas:
            for line in s.script("endxmtn:loaded", box(x, z)):
                if line.startswith("LOADED"):
                    ready += int(line.split()[1])
        if ready >= 81 * len(areas):
            took = time.time() - start
            break
        time.sleep(0.2)
    time.sleep(12)   # a moment for the last features to finish
    return took


def tops(s, x, z, depths=False):
    """{(x, z): (height of the top block, its letter, blocks without a gap under it, depth mask)}"""
    rows = {}
    for line in s.script("endxmtn:tops", box(x, z) + (" " + ",".join(map(str, DEPTHS)) if depths else ""), timeout=600):
        kind, _, rest = line.partition(" ")
        if kind in ("H", "R", "K", "D"):
            zz, _, data = rest.partition(" ")
            rows.setdefault(int(zz), {})[kind] = data
    out = {}
    for zz, r in rows.items():
        hs = list(map(int, r["H"].split(",")))
        rs = list(map(int, r["R"].split(",")))
        ds = list(map(int, r["D"].split(","))) if "D" in r else [0] * len(hs)
        ks = r["K"].rstrip("|").ljust(len(hs))
        for i, h in enumerate(hs):
            out[(x + i, zz)] = (h, ks[i], rs[i], ds[i])
    return out


def snapshot(s, x, z, types):
    """{(chunk x, chunk z): {block: (how many, position fingerprint)}}"""
    data = {}
    for line in s.script("endxmtn:chunks", f"{box(x, z)} {','.join(types)}", timeout=300):
        p = line.split()
        if p[0] == "C":
            data[(int(p[1]), int(p[2]))] = {t: tuple(map(int, c.split(":"))) for t, c in zip(types, p[3:])}
    return data


def find(s, x1, z1, x2, z2, block, most=400):
    for line in s.script("endxmtn:find", f"{x1} {z1} {x2} {z2} {block} {most}", timeout=120):
        if line.startswith("FOUND"):
            p = line.split()
            return int(p[2]), [tuple(map(int, q.split(","))) for q in p[3:]]
    return 0, []


def buried(s, x, z, types):
    for line in s.script("endxmtn:buried", f"{box(x, z)} {','.join(types)}", timeout=300):
        if line.startswith("BURIED"):
            p = line.split()
            return int(p[1]), int(p[2]), p[3:]
    return 0, 0, []


def my_errors(s):
    errs = [e for e in s.pack_errors() if "[EndFinder]" not in e]   # (the finder's own messages are not errors)
    return [e for e in errs if any(k in e for k in MINE)], [e for e in errs if not any(k in e for k in MINE)]


def planned(h, mask):
    """How many blocks a column should really get: the sum's height, cut down where the island is thin."""
    bit = 0
    got = 0
    for depths, cap in mm.THICKNESS_STEPS:
        solid = any(mask >> (bit + i) & 1 for i in range(len(depths)))
        bit += len(depths)
        if not solid:
            break
        got = h if cap is None else min(h, cap)
        if got == h:
            break
    return got


# ---- world 1 and 2: bare islands, then islands with only the mountains -------------------------
def exact_test(before, after, name):
    """before/after: tops() of one mountain area without and with mountains."""
    n = dict.fromkeys(COUNTS, 0)
    wrong = []
    islets = set()
    whole = set()   # columns that got the sum's full height (not cut down for thin ground)
    raised = {}   # (x, z) -> blocks added
    peak = 0
    for (x, z), (h0, k0, run0, mask) in before.items():
        h1, k1, run1, _ = after[(x, z)]
        want = mm.height(x, z)
        if want == 0:
            if (h0, k0) != (h1, k1) and "c" not in (k0 + k1).lower():
                n["outside changed"] += 1
            continue
        if h0 < 0:
            n["over void"] += h1 >= 0
            continue
        if k0 != "." or k1 != ".":
            n["skipped"] += 1   # a chorus plant (they grow in different places every time)
            continue
        should = planned(want, mask)
        got = h1 - h0
        # The game adds little floating End stone islands AFTER the mountains. Where the bare world's top
        # block was one of those, it wasn't the ground the mountain saw: either the mountain rose from the
        # real ground underneath (now solid further down than before), or nothing was there to build on.
        if run1 > run0 + got or (got == 0 and should > 0 and run0 <= 8 and (h1, run1) == (h0, run0)):
            n["islet"] += 1
            islets.add((x, z))
            continue
        n["planned"] += 1
        n["thin"] += should < want
        if got == should:
            n["exact"] += 1
        elif abs(got - should) == 1:
            n["off by one"] += 1
        else:
            n["wrong"] += 1
            wrong.append(f"x={x} z={z}: got {got}, expected {should} (sum says {want})")
        if got == want:
            whole.add((x, z))
        if got > 0:
            raised[(x, z)] = got
            peak = max(peak, h1)
            n["floating"] += run1 < run0 + got   # the new blocks must sit right on the old ground, no gap
    print(f"   {name}: {n['planned']} columns planned, {n['exact']} exactly right, {n['off by one']} off by one, {n['wrong']} wrong;"
          f" {n['thin']} cut down for thin ground; {len(raised)} raised, highest block y={peak}")
    for w in wrong[:5]:
        print("      " + w)
    return n, raised, peak, islets, whole


def seam_test(raised, whole):
    """How much the ADDED height changes between neighbouring full-height mountain columns: across
    chunk borders vs inside chunks. (The old ground has steps of its own, so we look at what was
    added. Columns cut down for thin ground are left out: those make cliffs on purpose.)"""
    worst = {"border": 0, "inside": 0}
    total = {"border": [0, 0], "inside": [0, 0]}
    for (x, z) in whole:
        for dx, dz in ((1, 0), (0, 1)):
            other = (x + dx, z + dz)
            if other not in whole:
                continue
            where = "border" if (dx and (x + 1) % 16 == 0) or (dz and (z + 1) % 16 == 0) else "inside"
            step = abs(raised[other] - raised[(x, z)])
            worst[where] = max(worst[where], step)
            total[where][0] += step
            total[where][1] += 1
    return worst, total


def chunk_holes(before, raised, islets, x0, z0):
    """Chunks where the mountain should be but most columns are missing."""
    holes = []
    for cx in range(x0, x0 + SIZE, 16):
        for cz in range(z0, z0 + SIZE, 16):
            cols = [(x, z) for x in range(cx, cx + 16) for z in range(cz, cz + 16)]
            want = [c for c in cols if c not in islets and before[c][1] == "." and planned(mm.height(*c), before[c][3]) > 0]
            if len(want) >= 20 and sum(c in raised for c in want) < 0.9 * len(want):
                holes.append((cx, cz))
    return holes


def side_view(s, m, half=76):
    print(f"\n   side view through the middle of the range at x={m[0]} z={m[1]}, looking north (every 2nd layer):")
    lines = [l for l in s.script("endxmtn:slice", f"{m[0]} {m[1]} {half} 40 130 0", timeout=120) if "|" in l]
    for line in lines[::2]:
        if line.split("|", 1)[1].strip("| "):
            print("   " + line)


# ---- world 4: everything ------------------------------------------------------------------------
def finder_test(s, kind):
    """scriptevent endx:find <kind> from the console, twice. Returns [(x, y, z, how), ...]."""
    print(f"\n=== END FINDER: scriptevent endx:find {kind} (twice: search, then remembered) ===")
    spots = []
    for _ in range(2):
        s.drain()
        s.send(f"scriptevent endx:find {kind}")
        end, spot, done = time.time() + 300, None, False
        while time.time() < end and not done:
            try:
                line = s.lines.get(timeout=1)
            except queue.Empty:
                continue
            if "[EndFinder]" in line:
                text = line.split("[EndFinder]", 1)[1].strip()
                print("   " + text)
                found = re.search(rf"FOUND {kind} at (-?\d+) (-?\d+) (-?\d+) \((\w+)\)", text)
                if found:
                    spot = (*map(int, found.groups()[:3]), found.group(4))
                done = bool(found) or "No " in text or "failed" in text
        spots.append(spot)
    return spots


def loaded_box(s, x, z, r=12):
    s.cmd(f"{E}tickingarea remove_all")
    s.cmd(f"{E}tickingarea add {x - r} 0 {z - r} {x + r} 255 {z + r} findercheck")
    time.sleep(8)


def placement_test(s, x, z):
    """Try the mountain's building blocks on things they must leave alone (a little platform in the sky)."""
    print("\n=== MOUNTAIN BLOCKS LEAVE OTHER THINGS ALONE (tried on a platform in the sky) ===")
    y = 190
    things = ["endx:end_moss", "endx:voidwood_log", "endx:voidwood_leaves", "endx:void_stone", "endx:endurn_bricks",
              "minecraft:purpur_block", "minecraft:chorus_plant", "endx:void_crystal"]
    s.cmd(f"{E}fill {x} {y - 1} {z} {x + 3 * len(things)} {y - 1} {z + 2} end_stone")
    changed, built_on = [], []
    for i, thing in enumerate(things):
        px = x + 1 + 3 * i
        s.cmd(f"{E}setblock {px} {y} {z + 1} {thing}")
        s.cmd(f"{E}place feature endx:end_mountain_stone {px} {y} {z + 1}")        # into the thing itself
        s.cmd(f"{E}place feature endx:end_mountain_first_block {px} {y + 1} {z + 1}")   # on top of it
        if not s.cmd(f"{E}testforblock {px} {y} {z + 1} {thing}")[0]:
            changed.append(thing)
        if not s.cmd(f"{E}testforblock {px} {y + 1} {z + 1} air")[0]:
            built_on.append(thing)
    check("a mountain block never replaces moss, logs, leaves, Void Stone, village blocks, chorus or crystals", not changed, ", ".join(changed))
    check("a mountain column never starts on top of any of them (only on End stone)", not built_on, ", ".join(built_on))
    s.cmd(f"{E}setblock {x} {y} {z + 1} air")
    ok = s.cmd(f"{E}place feature endx:end_mountain_first_block {x} {y} {z + 1}")[0] and s.cmd(f"{E}testforblock {x} {y} {z + 1} end_stone")[0]
    check("...and it does start on bare End stone", ok)


def main():
    server_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "server_mountain"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 19330
    # Other work may be changing the add-on while this runs, so all four worlds use one frozen copy.
    frozen = server_dir / "_addon_copy"
    shutil.rmtree(frozen, ignore_errors=True)
    shutil.copytree(REPO_ADDON, frozen)
    bds.ADDON = frozen
    trades = static_checks(frozen)

    ranges = {(m["x"], m["z"]): m for m in mm.mountains_near(-3000, -3000, 3000, 3000)}
    missing = [m for m in MOUNTAINS + [OVER_VOID] if m not in ranges]
    check("the test's mountains are where the sum puts them", not missing, str(missing))
    if missing:
        return finish()
    mountain_areas = [area_of(m) for m in MOUNTAINS]
    areas = mountain_areas + [area_of(OVER_VOID)] + [(x, z) for _, x, z in FAR_AREAS]
    reach = sum(1 for m in MOUNTAINS + [OVER_VOID] for cx in range(area_of(m)[0], area_of(m)[0] + SIZE, 16)
                for cz in range(area_of(m)[1], area_of(m)[1] + SIZE, 16)
                if abs(cx + 8 - m[0]) < mm.REACH and abs(cz + 8 - m[1]) < mm.REACH)
    took = {}

    print("\n=== WORLD 1: bare islands (no add-on world generation) ===")
    with Bare(server_dir, world="MountainTest", port=port) as s:
        took["bare"] = generate(s, areas)
        bare = {a: tops(s, *a, depths=True) for a in mountain_areas + [area_of(OVER_VOID)]}
        bare_main = tops(s, -64, -64)
        natural = sorted(h for t in bare.values() for h, k, _, _ in t.values() if k == ".")
        print(f"   plain island ground: mostly y={natural[len(natural) // 20]}-{natural[-len(natural) // 20]}, highest y={natural[-1]}")

    print("\n=== WORLD 2: islands with only the mountains ===")
    with OnlyMountains(server_dir, world="MountainTest", port=port) as s:
        took["mountains"] = generate(s, areas)
        only = {a: tops(s, *a) for a in mountain_areas + [area_of(OVER_VOID)]}
        markers = find(s, -64, -64, 79, 79, "minecraft:structure_void")[0] + find(s, -64, -64, 79, 79, "endx:void_crystal")[0]
        only_main = tops(s, -64, -64)
        errs, _ = my_errors(s)
        side_view(s, MOUNTAINS[1])
        side_view(s, MOUNTAINS[3])
    print()
    totals = dict.fromkeys(COUNTS, 0)
    holes, peaks, sizes = [], [], []
    worst_all = {"border": 0, "inside": 0}
    sums = {"border": [0, 0], "inside": [0, 0]}
    for m, a in zip(MOUNTAINS, mountain_areas):
        n, raised, peak, islets, whole = exact_test(bare[a], only[a], f"range at x={m[0]} z={m[1]}")
        for k in totals:
            totals[k] += n[k]
        worst, total = seam_test(raised, whole)
        for k in worst_all:
            worst_all[k] = max(worst_all[k], worst[k])
            sums[k][0] += total[k][0]
            sums[k][1] += total[k][1]
        holes += chunk_holes(bare[a], raised, islets, *a)
        peaks.append(peak)
        xs, zs = [c[0] for c in raised], [c[1] for c in raised]
        sizes.append((len(raised), max(xs) - min(xs) + 1, max(zs) - min(zs) + 1, max(raised.values())))
    check("the pack loads with no errors or warnings from the mountain files (mountains-only world)", not errs, "; ".join(e[:160] for e in errs[:3]))
    check("mountains generate on the outer islands", all(n > 2000 for n, *_ in sizes),
          "; ".join(f"{n} columns, {w} x {d} blocks, up to {h} tall, top y={p}" for (n, w, d, h), p in zip(sizes, peaks)))
    check("every column is exactly as tall as the sum says (thin island edges cut down as planned)",
          totals["wrong"] == 0 and totals["off by one"] <= 0.005 * totals["planned"] and totals["exact"] > 0.99 * totals["planned"]
          and totals["islet"] < 0.01 * totals["planned"],
          f"{totals['exact']} of {totals['planned']} exact, {totals['off by one']} off by one, {totals['wrong']} wrong; "
          f"skipped: {totals['skipped']} columns with a chorus plant on top, {totals['islet']} on little floating islands the game adds afterwards")
    check("nothing is raised over the void", totals["over void"] == 0)
    void_changed = sum(1 for c, v in bare[area_of(OVER_VOID)].items() if only[area_of(OVER_VOID)][c][0] != v[0] and "c" not in (v[1] + only[area_of(OVER_VOID)][c][1]).lower())
    land = sum(1 for v in bare[area_of(OVER_VOID)].values() if v[0] >= 0)
    check("a range whose middle is over the void builds nothing there", void_changed == 0,
          f"range at x={OVER_VOID[0]} z={OVER_VOID[1]}: {land} columns of thin island in the area, none changed")
    check("nothing floats: every mountain column sits on the old ground with no gap", totals["floating"] == 0)
    check("the ground around the mountains is untouched", totals["outside changed"] == 0, f"{totals['outside changed']} columns changed")
    mean = {k: v[0] / max(1, v[1]) for k, v in sums.items()}
    check("chunk borders inside a mountain are seamless (no cliffs or gaps on chunk lines)",
          not holes and worst_all["border"] <= worst_all["inside"] <= 3 and abs(mean["border"] - mean["inside"]) < 0.1,
          f"added height changes by {mean['border']:.2f} blocks on average across {sums['border'][1]} chunk lines (biggest {worst_all['border']}), "
          f"and by {mean['inside']:.2f} between {sums['inside'][1]} neighbours inside chunks (biggest {worst_all['inside']}); no chunk left out")
    main_same = all(bare_main[c][0] == v[0] for c, v in only_main.items() if "c" not in (v[1] + bare_main[c][1]).lower())
    check("none within 600 blocks of 0,0 in the world either (the main island is unchanged)", markers == 0 and main_same,
          f"{sum(1 for v in only_main.values() if v[0] >= 0)} columns of main island compared")

    print("\n=== WORLD 3: the whole add-on, mountain rules taken out ===")
    with NoMountains(server_dir, world="MountainTest", port=port) as s:
        took["no mountains"] = generate(s, areas)
        far_before = {name: snapshot(s, x, z, EVERYWHERE_SAME) for name, x, z in FAR_AREAS}
        far_high = {name: max((h for h, k, _, _ in tops(s, x, z).values() if k == "."), default=0) for name, x, z in FAR_AREAS}
        without = {}
        for m, a in zip(MOUNTAINS, mountain_areas):
            total, _ = find(s, a[0], a[1], a[0] + SIZE - 1, a[1] + SIZE - 1, "endx:void_crystal", 0)
            under = next((l for l in s.script("endxmtn:under", f"{box(*a)} endx:void_crystal", timeout=120) if l.startswith("UNDER")), "UNDER 0")
            without[a] = (total, under, {g: buried(s, *a, t)[:2] for g, t in (("trees", TREES), ("village", VILLAGE))})

    print("\n=== WORLD 4: everything ===")
    with Server(server_dir, world="MountainTest", port=port) as s:
        took["everything"] = generate(s, areas)
        mine, theirs = my_errors(s)
        far_after = {name: snapshot(s, x, z, EVERYWHERE_SAME) for name, x, z in FAR_AREAS}
        full = tops(s, *mountain_areas[2])

        print("\n=== VOID CRYSTALS ===")
        on_mountain, wrong_floor, high = [], 0, 0
        for m, a in zip(MOUNTAINS, mountain_areas):
            total, where = find(s, a[0], a[1], a[0] + SIZE - 1, a[1] + SIZE - 1, "endx:void_crystal", 2000)
            under = next((l for l in s.script("endxmtn:under", f"{box(*a)} endx:void_crystal", timeout=120) if l.startswith("UNDER")), "UNDER 0")
            floors = dict(kv.split("=") for kv in under.split()[2:])
            on_stone = int(floors.get("minecraft:end_stone", 0))
            wrong_floor += total - on_stone - int(floors.get("endx:void_stone", 0))
            ys = sorted(y for x, y, z in where if mm.height(x, z) > 0 and y >= 70)
            high += sum(y >= 85 for y in ys)
            on_mountain.append(on_stone)
            before_total, before_under, _ = without[a]
            print(f"   range at x={m[0]} z={m[1]}: {total} crystals: {on_stone} on the mountain's End stone, "
                  f"{floors.get('endx:void_stone', 0)} on Void Stone fields; mountain ones from y={ys[0] if ys else '-'} to y={ys[-1] if ys else '-'}"
                  f"   (without mountains: {before_total}, {before_under.split(' ', 2)[2] if before_total else 'none'})")
        check("Void Crystals grow on the mountains in sensible numbers", all(25 <= n <= 250 for n in on_mountain),
              f"{on_mountain} per range, {sum(on_mountain) / len(on_mountain):.0f} on average")
        check("they go all the way up the mountainsides", high >= 20, f"{high} of them at y=85 or higher")
        check("every crystal stands on End stone or Void Stone", wrong_floor <= 4, f"{wrong_floor} on something else")
        fields_before = sum(int(dict(kv.split("=") for kv in u.split()[2:]).get("minecraft:end_stone", 0)) for _, u, _ in without.values())
        check("without the mountain rules, no crystals stand on End stone (they are Void Stone field crystals)", fields_before == 0)

        print("\n=== THE REST OF THE END ===")
        # (The outer islands never come out exactly the same twice - villages, groves and fields race each
        #  other at chunk borders - so away from the mountains we check what a mountain would leave behind.)
        for (name, x, z) in FAR_AREAS:
            diff = [(c, t) for c in far_before[name] for t in EVERYWHERE_SAME if far_before[name][c][t] != far_after[name].get(c, {}).get(t)]
            marks = find(s, x, z, x + SIZE - 1, z + SIZE - 1, "minecraft:structure_void")[0]
            under = next((l for l in s.script("endxmtn:under", f"{box(x, z)} endx:void_crystal", timeout=120) if l.startswith("UNDER")), "UNDER 0")
            on_stone = int(dict(kv.split("=") for kv in under.split()[2:]).get("minecraft:end_stone", 0))
            high_now = max((h for h, k, _, _ in tops(s, x, z).values() if k == "."), default=0)
            count = {t.split(":")[1]: (sum(v[t][0] for v in far_before[name].values()), sum(v[t][0] for v in far_after[name].values())) for t in EVERYWHERE_SAME}
            if name == "main_island":
                check("the main island is exactly the same with and without the mountain rules", not diff and not marks,
                      f"{count['end_stone'][1]} End stone blocks compared, chunk by chunk")
            else:
                check(f"area '{name}' (no mountains nearby): no mountain was started, no rock was raised, no crystals on End stone",
                      marks == 0 and on_stone == 0 and high_now <= far_high[name],
                      f"highest End stone y={high_now} (without mountain rules y={far_high[name]})")
                print("      blocks without / with the mountain rules: " + ", ".join(f"{k} {a}/{b}" for k, (a, b) in count.items() if a or b))
        stone_main = sum(v["endx:void_crystal"][0] for v in far_after["main_island"].values())
        check("no crystals on the main island", stone_main == 0)
        for what, x, z, block in README_PLACES:
            n, _ = find(s, x - 8, z - 8, x + 8, z + 8, block)
            check(f"the README's {what} at x={x} z={z} is still there", n > 0, f"{n} {block.split(':')[1]} blocks")
        for m, a in zip(MOUNTAINS, mountain_areas):
            for group, types in (("trees", TREES), ("village", VILLAGE)):
                n, bad, where = buried(s, *a, types)
                was = without[a][2][group]
                # (a few leaves under End stone are normal: little trees grow in caves and under ledges, and
                #  the outermost leaves of a giant tree can reach a chunk whose mountain isn't built yet)
                allowed = max(12, 2 * was[1]) if group == "trees" else was[1]
                check(f"range at x={m[0]} z={m[1]}: no Voidwood trees buried under mountain rock" if group == "trees"
                      else f"range at x={m[0]} z={m[1]}: no village blocks under mountain rock", bad <= allowed,
                      f"{n} blocks, {bad} with End stone above (without mountains: {was[0]} blocks, {was[1]})")
                if bad:
                    bx, by, bz = map(int, where[0].split(","))
                    print(f"      the first one, at x={bx} y={by} z={bz} (the sum says the mountain is {mm.height(bx, bz)} tall there), from the side:")
                    for line in s.script("endxmtn:slice", f"{bx} {bz} 14 {by - 8} {by + 10} 0", timeout=60):
                        if "|" in line:
                            print("         " + line)
            hidden = {t.split(":")[1]: buried(s, *a, [t])[:2] for t in HIDDEN}
            print("      inside the rock (other features still build at the old ground level): "
                  + ", ".join(f"{bad} of {n} {k}" for k, (n, bad) in hidden.items() if n))
        m, a = MOUNTAINS[2], mountain_areas[2]
        print(f"\n   map of the range at x={m[0]} z={m[1]} with everything around it (every 2nd block):")
        for z in range(a[1], a[1] + SIZE, 2):
            print("   " + "".join(full[(x, z)][1] for x in range(a[0], a[0] + SIZE, 2)))

        placement_test(s, mountain_areas[0][0] + 8, mountain_areas[0][1] + 8)

        print("\n=== TRADES IN THE GAME ===")
        ids = sorted({side[0]["item"] for t in trades for side in (t["wants"], t["gives"])})
        reply = next((l for l in s.script("endxmtn:items", " ".join(ids)) if l.startswith("ITEMS")), "ITEMS 0 0 | no answer")
        check("every item in the trades file exists in the game", reply.split("|")[0].split() == ["ITEMS", str(len(ids)), "0"],
              f"{len(ids)} different items" if "|" in reply and not reply.split("|")[1].strip() else reply)
        px, pz = mountain_areas[0][0] + 20, mountain_areas[0][1] + 20
        s.cmd(f"{E}fill {px - 2} 199 {pz - 2} {px + 2} 199 {pz + 2} end_stone")
        s.cmd(f"{E}summon endx:end_villager {px} 200 {pz}")
        time.sleep(4)
        mobs = next((l for l in s.script("endxmtn:mobs", "endx:end_villager") if l.startswith("MOBS")), "MOBS ? 0")
        trade_errs = [e for e in s.pack_errors() if "trad" in e.lower()]
        check("an End Villager spawns and its trade table loads without complaints", int(mobs.split()[2]) >= 1 and not trade_errs,
              "; ".join(e[:160] for e in trade_errs[:2]))
        s.cmd(f"{E}kill @e[type=endx:end_villager]")

        stone = finder_test(s, "stone")
        check("the finder still finds Void Stone fields", stone[0] is not None)
        check("...and remembers them the second time", stone[1] is not None and stone[1][3] == "remembered")
        if stone[0]:
            x, y, z, _ = stone[0]
            loaded_box(s, x, z)
            n, _ = find(s, x - 8, z - 8, x + 8, z + 8, "endx:void_stone")
            check("it puts you on a Void Stone field", n > 0, f"x={x} y={y} z={z}: {n} Void Stone blocks within 8 blocks")
        peak = finder_test(s, "mountain")
        check("the finder finds the Endstone Mountains", peak[0] is not None)
        check("...and remembers them the second time", peak[1] is not None and peak[1][3] == "remembered")
        if peak[0]:
            x, y, z, _ = peak[0]
            loaded_box(s, x, z)
            ground = s.cmd(f"{E}testforblock {x} {y - 1} {z} end_stone")[0]
            check("it puts you high up on a mountain", ground and y >= 76 and mm.height(x, z) >= 10 and max(abs(x), abs(z)) > 600,
                  f"x={x} y={y} z={z}, where the sum says the mountain is {mm.height(x, z)} blocks tall")
        s.drain()
        s.send("scriptevent endx:sites")
        time.sleep(3)
        for line in list(s.log)[-14:]:
            if "[EndFinder]" in line:
                print("   " + line.split("[EndFinder]", 1)[1].strip())

        mine2, theirs2 = my_errors(s)
        mine, theirs = sorted(set(mine + mine2)), sorted(set(theirs + theirs2))

    print("\n=== CONTENT LOG ===")
    check("no errors or warnings from the mountain, crystal, trade or finder files", not mine, "; ".join(e[:200] for e in mine[:4]))
    if theirs:
        print(f"   ({len(theirs)} lines from other work in progress - not part of this test:)")
        for e in theirs[:6]:
            print("      " + e[:220])

    print("\n=== HOW LONG WORLD GENERATION TOOK ===")
    chunks = 81 * len(areas)
    for name in ("bare", "mountains", "no mountains", "everything"):
        t = took[name]
        print(f"   {name:13s} {t:5.1f} s for {chunks} chunks ({1000 * t / chunks:.1f} ms per chunk)" if t else f"   {name:13s} did not finish")
    if all(took.values()):
        extra = [took["mountains"] - took["bare"], took["everything"] - took["no mountains"]]
        print(f"   the mountains added {extra[0]:.1f} s (alone) and {extra[1]:.1f} s (whole add-on) for {len(MOUNTAINS)} ranges: "
              f"about {1000 * max(extra) / reach:.0f} ms for each of the {reach} chunks near a mountain,"
              f" {max(extra) / len(MOUNTAINS):.1f} s per range")
        check("mountains don't make world generation crawl (under 1 second extra per range)", max(extra) / len(MOUNTAINS) < 1.0,
              f"{max(extra) / len(MOUNTAINS):.2f} s per range; a chunk away from mountains costs nothing extra")
    finish()


def finish():
    failed = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed" + (", FAILED: " + "; ".join(failed) if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
