"""Fishing Shack tests: the deep sea (scripts/deepsea.js) - the add-on digs the sea much deeper around the players.

A real (not flat) throw-away world: the test finds an ocean, puts a simulated player on it and checks that
    1  nothing is dug while the switch is off (tests start with it off)
    2  a chunk left partly dug when the game stops goes on from where it was after a restart - no column dug twice
    3  with the switch on the sea around the player gets deeper by itself, the game keeps its pace (ticks a second)
    4  the result: deep places much deeper, the shallows and the land untouched, a smooth floor with its old top
       (sand, gravel...), no holes, no running water, seagrass and kelp back on the new floor
    5  something built in the water (a post of planks) still stands, and the floor slopes down away from it
    6  chunks are remembered as done; the switch and the status command work; no errors
With --real it also loads a COPY of the newest real Fishing Shack world and checks that the shack stands exactly as
it was (every block of it), the sea floor round it is untouched, and the sea beyond gets deeper.

Usage: python tools/test_ocean_deepsea.py [server-folder] [port] [--real]      (about 6 minutes; --real adds 4)
"""
import json
import math
import re
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bds  # noqa: E402
from ocean_bds import OceanServer  # noqa: E402
from ocean.farm_gen import WILD  # noqa: E402

WILD_CHANCE = WILD["chance"]

args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_mountain"
PORT = int(args[1]) if len(args) > 1 else 19380
REAL = "--real" in sys.argv
SEA = 62
GARDEN_RING = ((-14, -14), (14, 14), (-14, 14), (14, -14), (-15, 0), (15, 0), (0, -15), (0, 15), (-10, -12), (12, 10), (-12, 10), (10, -12))
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def script(s, ev, text, timeout=60):
    for line in s.script(ev, text, timeout=timeout):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def dbg(s, text, timeout=60):
    return script(s, "ocean:debug", "deepsea " + text, timeout)


def deep(s):
    return s.dump(player="")["deepsea"]


def locate(s, biome):
    for _ in range(5):
        ok, text = s.cmd(f"locate biome {biome}", timeout=60)
        m = re.search(r"at block (-?\d+), \(?(-?\d+|y\?)\)?, (-?\d+)", text)
        if m:
            return int(m.group(1)), int(m.group(3))
        s.wait(3)
    return None


def load_area(s, x, z, name="deep", r=4):
    s.cmd(f"tickingarea remove {name}")
    s.cmd(f"tickingarea add circle {x} 0 {z} {r} {name}")
    for _ in range(90):
        if all(s.js(f"block({x + dx}, 0, {z + dz})") != "?" for dx, dz in ((0, 0), (56, 0), (-56, 0), (0, 56), (0, -56))):
            return True
        s.wait(1)
    return False


def grid(s, x0, z0, x1, z1, step):
    """{(x, z): floor y} over a square (None = not loaded)."""
    out = {}
    for z in range(z0, z1 + 1, step):
        row = s.js(f"floorRow({x0}, {x1}, {z}, {step})")
        for k, y in enumerate(row):
            out[(x0 + k * step, z)] = y
    return out


def restart(s):
    """Stop the server and start it again on the same world."""
    bds.Server.__exit__(s, None, None, None)
    keep = s.setup
    s.setup = lambda: None
    try:
        s.log.clear()
        bds.Server.__enter__(s)
    finally:
        s.setup = keep


def wait_dug(s, chunks, seconds):
    """Wait until all these chunks are done. Returns (all done?, seconds it took, ticks a second meanwhile)."""
    t0, k0 = time.time(), s.js("ticks()")
    done = False
    while time.time() - t0 < seconds:
        s.wait(5)
        done = all(dbg(s, f"settled {cx} {cz}")["done"] for cx, cz in chunks)
        if done:
            break
    took = time.time() - t0
    return done, took, (s.js("ticks()") - k0) / took


def run(s):
    s.cmd("scriptevent ocean:shack auto off")
    at = locate(s, "minecraft:ocean")
    if not check("found an ocean", at, at):
        return
    # `locate` finds the ocean's EDGE: the middle of the test goes 32 blocks further out to sea (the way with the
    # most ocean), so there is open sea round it - and the shore (land, shallows, a beach's water) is still in view
    sx, sz = at
    check("the ocean's edge is loaded", load_area(s, sx, sz, name="edge"))
    ocean = lambda x, z: "ocean" in s.js(f"ow.getBiome({{x: {x}, y: {SEA}, z: {z}}}).id")
    ways = [(dx, dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if dx or dz]
    way = max(ways, key=lambda w: sum(ocean(sx + w[0] * d, sz + w[1] * d) for d in (16, 32, 48, 60)))
    ox, oz = sx + way[0] * 32, sz + way[1] * 32
    cx, cz = ox // 16, oz // 16
    print(f"    the ocean's edge at {at}; out to sea is {way}: the middle is {(ox, oz)}", flush=True)
    check("the ocean is loaded", load_area(s, ox, oz))
    D = deep(s)
    DS = D["DS"]
    check("tests start with the deep sea switched off", D["on"] is False, D["on"])
    s.js(f"spawn('Tester', {ox + 0.5}, {SEA + 1}, {oz + 0.5}, 'Creative')")
    s.wait(2)
    X0, X1, Z0, Z1 = ox - 48, ox + 48, oz - 48, oz + 48
    before = grid(s, X0, Z0, X1, Z1, 3)
    edge = (sx - 24, sz - 24, sx + 24, sz + 24)          # ... and the shore, where the ocean was found
    before.update(grid(s, *edge, 3))
    line_before = s.js(f"floorRow({X0}, {X1}, {oz + 2})")
    seas = [(p, y) for p, y in before.items() if y is not None and y < SEA - 8]
    air_box = f"{ox - 12}, {SEA - 30}, {oz - 12}, {ox + 12}, {SEA - 8}, {oz + 12}"
    air0 = s.js(f"countBlocks('minecraft:air', {air_box})", timeout=120)
    print(f"    {len(before)} places measured; sea deeper than 8: {len(seas)}; deepest floor y {min(y for _, y in seas)}", flush=True)

    # ------------------------------------------------------------ 1 off: nothing happens
    print("---- 1 switched off", flush=True)
    s.wait(8)
    D = deep(s)
    check("switched off: nothing is measured or dug", D["stats"]["dug"] == 0 and D["stats"]["scanned"] == 0, D["stats"])
    check("... the sea floor is as it was", s.js(f"floorRow({X0}, {X1}, {oz + 2})") == line_before)

    # ------------------------------------------------------------ 5 (set up) a post of planks in the sea
    # (in open sea: plain sea floor in an ocean biome all round - the place `locate` finds is the ocean's edge,
    #  and water that belongs to a beach or a river mouth is left as it is)
    post = None
    SPOTS = ((2, 0), (0, 3), (-5, 0), (0, -9), (13, 0))
    for (px, pz), y in sorted(seas, key=lambda t: (t[0][0] - ox) ** 2 + (t[0][1] - oz) ** 2):
        near = [before.get((px + dx, pz + dz)) for dx in (-15, -6, 0, 6, 15) for dz in (-15, -6, 0, 6, 15)]
        if not (all(n is not None and n < SEA - 8 for n in near) and 100 < (px - ox) ** 2 + (pz - oz) ** 2 < 30 ** 2):
            continue
        if all(dbg(s, f"column {px + dx} {pz + dz}")["kind"] == 0 for dx, dz in SPOTS + ((-15, -15), (15, 15), (-15, 15), (15, -15))):
            post = (px, pz, y)
            break
    if check("a place for a post of planks in open sea", post, post):
        px, pz, py = post
        s.cmd(f"fill {px} {py + 1} {pz} {px} {SEA + 1} {pz} spruce_planks")
        round_post = {(dx, dz): s.js(f"floorY({px + dx}, {pz + dz})") for dx, dz in SPOTS}
    # ... and a wild sea garden (the cheat builds one on the old sea floor, as the world does before it digs)
    garden, whys = None, {}
    for (gx, gz), y in sorted(seas, key=lambda t: (t[0][0] - ox) ** 2 + (t[0][1] - oz) ** 2):
        if (gx - ox) ** 2 + (gz - oz) ** 2 > 34 ** 2 or (post and (gx - post[0]) ** 2 + (gz - post[1]) ** 2 < 30 ** 2):
            continue
        if not all(dbg(s, f"column {gx + dx} {gz + dz}")["kind"] == 0 for dx, dz in ((0, 0), (-14, -14), (14, 14), (-14, 14), (14, -14))):
            continue
        g = script(s, "ocean:debug", f"wildgarden at {gx} {gz}")
        if g and g.get("built"):
            garden = (gx, gz, g["at"]["y"])
            break
        whys[(g or {}).get("why")] = whys.get((g or {}).get("why"), 0) + 1
        if sum(whys.values()) >= 12:
            break
    if check("a wild sea garden could be built on the old sea floor in open sea", garden, garden or whys):
        gx, gz, gy = garden
        gbox = f"{gx - 3}, {gy - 2}, {gz - 3}, {gx + 3}, {gy + 4}, {gz + 3}"        # (the plot is 7 x 7)
        garden0 = [s.js(f"countBlocks('minecraft:{b}', {gbox})") for b in ("sea_lantern", "moss_block", "water")]
        gfloor0 = [s.js(f"floorY({gx + dx}, {gz + dz})") for dx, dz in ((-3, -3), (3, 3), (-3, 3), (3, -3), (-2, -1), (1, 2)) + GARDEN_RING]
        print(f"    garden at {garden}: lantern / moss / water blocks {garden0}, depth {SEA - gy}", flush=True)
    s.wait(11)    # (a block put there by a command is seen when the chunk is measured again: after FRESH = 10 s)

    # ------------------------------------------------------------ 2 a chunk left partly dug, then a restart
    print("---- 2 partly dug + restart", flush=True)
    # a chunk away from the post with plenty to dig
    best = None
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            # (18+ blocks from the post and the garden: the floor slopes away from them for 16)
            away = lambda q: not q or max((cx + dx) * 16 - q[0], q[0] - (cx + dx) * 16 - 15, (cz + dz) * 16 - q[1], q[1] - (cz + dz) * 16 - 15) >= 18
            if not (away(post) and away(garden)):
                continue
            pl = dbg(s, f"plan {cx + dx} {cz + dz}")
            if pl and pl.get("blocks", 0) > (best[1]["blocks"] if best else 1000):
                best = ((cx + dx, cz + dz), pl)
    if check("a chunk with plenty to dig", best, best and best[0]):
        (tx, tz), plan = best
        print("    the chunk:", (tx, tz), plan, flush=True)
        want = {i: (f, to) for r0 in range(0, 16, 2) for i, f, to, ab in dbg(s, f"plan {tx} {tz} {r0} {r0 + 1}")["cols"]}
        check("its plan arrived whole", len(want) == plan["columns"], (len(want), plan["columns"]))
        r = dbg(s, f"part {tx} {tz} 2")
        nxt = r["next"]
        check("two batches dug: the chunk is saved as partly dug", r and not r["finished"] and nxt and 0 < nxt < 256, r)
        check("... and is not marked done", dbg(s, f"settled {tx} {tz}")["done"] is False)

        def floors():
            rows = [s.js(f"floorRow({tx * 16}, {tx * 16 + 15}, {tz * 16 + k})") for k in range(16)]
            return {k * 16 + j: rows[k][j] for k in range(16) for j in range(16)}
        mid = floors()
        first = [i for i in want if i < nxt]
        rest = [i for i in want if i >= nxt]
        check("... its first columns are at their new depth, the rest untouched",
              all(mid[i] == want[i][1] for i in first) and all(mid[i] == want[i][0] for i in rest),
              (len(first), len(rest), [(i, mid[i], want[i]) for i in want if mid[i] != (want[i][1] if i < nxt else want[i][0])][:6]))
        restart(s)
        s.cmd("scriptevent ocean:shack auto off")
        check("after a restart the chunk is still known as partly dug", [f"{tx},{tz}", nxt] in deep(s)["partDug"], deep(s)["partDug"])
        check("the ocean is loaded again", load_area(s, ox, oz))
        s.js(f"spawn('Tester', {ox + 0.5}, {SEA + 1}, {oz + 0.5}, 'Creative')")
        s.wait(2)
        s.deep_sea(True)
        ok, took, tps = wait_dug(s, [(tx, tz)], 120)
        check("switched on after the restart: the chunk is finished", ok, f"{took:.0f} s")
        end = floors()
        twice = [(i, end[i], want[i]) for i in first if end[i] != want[i][1]]
        check("... no column was dug twice (the first ones are exactly where they were)", not twice, twice[:6])
        off = [(i, end[i], want[i]) for i in rest if abs(end[i] - want[i][1]) > 4]
        check("... and the rest ended up where the plan said (within 4 blocks)", not off, off[:6])
        check("... nothing is left as partly dug", [f"{tx},{tz}", nxt] not in deep(s)["partDug"], deep(s)["partDug"])
    else:
        s.deep_sea(True)

    # ------------------------------------------------------------ 3 on: it digs by itself
    print("---- 3 switched on", flush=True)
    ring = [(cx + dx, cz + dz) for dx in range(-2, 3) for dz in range(-2, 3)]
    ok, took, tps = wait_dug(s, ring, 420)
    D = deep(s)
    st = D["stats"]
    print(f"    {took:.0f} s, {tps:.1f} ticks a second; stats {st}; batch {D['batch']}", flush=True)
    check("the 5 x 5 chunks round the player are all done", ok, f"{took:.0f} s")
    check("... plenty was dug (thousands of blocks of rock became sea)", st["dug"] >= 6 and st["blocks"] > 15000, st)
    check("... the game kept its pace while digging (18+ ticks a second)", tps >= 18, round(tps, 1))
    check("... no tick spent more than 40 ms on it", st["tickMax"] <= 40, (st["tickMax"], "batch", st["batchMax"]))
    check("... no errors while digging", st["errors"] == 0, st["errors"])
    s.wait(3)

    # ------------------------------------------------------------ 4 the result
    print("---- 4 the new sea floor", flush=True)
    inner = lambda p: abs(p[0] - ox) <= 38 and abs(p[1] - oz) <= 38          # (well inside the 5 x 5 chunks)
    after = grid(s, X0, Z0, X1, Z1, 3)
    after.update(grid(s, *edge, 3))
    far = lambda p: all(not q or (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 22 ** 2 for q in (post, garden))
    land = [p for p, y in before.items() if y is not None and y >= SEA + 1]
    check("the land is untouched", land and all(after[p] == before[p] for p in land), len(land))
    shallow = [p for p, y in before.items() if y is not None and SEA - 3 <= y <= SEA - 1]
    same = sum(after[p] == before[p] for p in shallow)
    check("the shallows (3 deep or less) are left alone (9 in 10 or more)", shallow and same >= 0.9 * len(shallow), (same, len(shallow)))
    # what each place is, as the add-on sees it: 0 plain sea floor in an ocean, 1 land, 2 something that stays,
    # 3 "shore": water that is not in an ocean biome (a beach, a river mouth) - that stays as it is too
    kinds = {}
    for kx in range(min(p[0] for p in before) // 16, max(p[0] for p in before) // 16 + 1):
        for kz in range(min(p[1] for p in before) // 16, max(p[1] for p in before) // 16 + 1):
            row = dbg(s, f"kinds {kx} {kz}")
            for i, ch in enumerate(row or ""):
                kinds[(kx * 16 + (i & 15), kz * 16 + (i >> 4))] = int(ch)
    open_sea = lambda p: all(kinds.get((p[0] + dx, p[1] + dz)) == 0 for dx in (-9, 0, 9) for dz in (-9, 0, 9))
    shore = [p for p, y in before.items() if far(p) and kinds.get(p) == 3 and y is not None and y <= SEA - 6
             and all(kinds.get((p[0] + dx, p[1] + dz)) == 3 for dx in (-3, 0, 3) for dz in (-3, 0, 3))]
    if shore:
        same = sum(after[p] == before[p] for p in shore)
        check("deep water that is not ocean (a beach's, a river mouth's) is left as it is", same == len(shore), (same, len(shore)))
    else:
        print("    (no deep water outside the ocean biome here)")
    deepish = [p for p, y in before.items() if inner(p) and far(p) and open_sea(p) and y is not None and y <= SEA - 12]
    gain = [(before[p] - after[p]) / (SEA - before[p] - DS["SHALLOW"]) for p in deepish]
    print(f"    {len(deepish)} places 12+ deep: depth before {statistics.median(SEA - before[p] for p in deepish)}, "
          f"after {statistics.median(SEA - after[p] for p in deepish)} (middle values); gain per block {statistics.median(gain):.2f}", flush=True)
    check("deep places got much deeper (about FACTOR blocks for every block past the shallows)",
          len(deepish) >= 10 and 0.6 * DS["FACTOR"] <= statistics.median(gain) <= 1.15 * DS["FACTOR"], round(statistics.median(gain), 2))
    check("... at least twice as deep as before, in the middle", statistics.median(SEA - after[p] for p in deepish) >= 2 * statistics.median(SEA - before[p] for p in deepish))
    check(f"... never dug more than {DS['MOST']} blocks, never below y {DS['BOTTOM']}",
          all(before[p] - after[p] <= DS["MOST"] and after[p] >= DS["BOTTOM"] for p in before if after[p] is not None and before[p] is not None))
    line = s.js(f"floorRow({ox - 38}, {ox + 38}, {oz + 2})")
    line0 = line_before[10:-10]
    steps = sorted(abs(a - b) for a, b in zip(line, line[1:]))
    steps0 = sorted(abs(a - b) for a, b in zip(line0, line0[1:]))
    print("    floor along x before:", line0, "\n    floor along x after: ", line, flush=True)
    check("the new floor is smooth: 9 in 10 steps between neighbours are 3 blocks or less", steps[int(len(steps) * 0.9)] <= 3,
          (steps[int(len(steps) * 0.9)], steps[-1], "before:", steps0[int(len(steps0) * 0.9)], steps0[-1]))
    # the floor's top, and what is on and under it
    tops, wet, holes, weeds = {}, 0, 0, []
    dug = [p for p in deepish if before[p] - after[p] >= 5][:60]
    for p in dug:
        y = after[p]
        col = s.js(f"column({p[0]}, {p[1]}, {y - 2}, {y + 3})")
        tops[col[2][0]] = tops.get(col[2][0], 0) + 1
        holes += sum(1 for c in col[:2] if c[0] in ("air", "water", "flowing_water", "lava"))
        wet += all(c[0] in ("water", "seagrass", "kelp") for c in col[3:])
        if col[3][0] in ("seagrass", "kelp"):
            weeds.append((p, col[3]))
    print("    the new floor's top blocks:", tops, "- plants found:", len(weeds), flush=True)
    check("the new floor has the old floor's kind of top (sand, gravel, dirt, clay, stone)",
          set(tops) <= {"sand", "gravel", "dirt", "clay", "stone", "andesite", "diorite", "granite", "sandstone", "red_sand", "mud", "coarse_dirt"}, tops)
    check("... solid rock under it (no holes into caves)", holes == 0, holes)
    check("... and water right above it", wet == len(dug), (wet, len(dug)))
    had = sum(1 for p in dug if before[p] is not None)
    if weeds:
        check("seagrass / kelp on the new floor stands in water (waterlogged)", all(w[1][1] for w in weeds), weeds[:4])
    else:
        print("    (no seagrass or kelp at the measured places)")
    run_water = s.js(f"countBlocks('minecraft:flowing_water', {ox - 20}, {min(after[p] for p in dug)}, {oz - 20}, {ox + 20}, {SEA}, {oz + 20})", timeout=120) \
        if dug else 0
    air = s.js(f"countBlocks('minecraft:air', {air_box})", timeout=120)
    check("no running water left behind", run_water == 0, run_water)
    check("no new air pockets under the sea (caves that were there may have been filled)", air <= air0, (air0, air))

    # ------------------------------------------------------------ 5 the post still stands
    print("---- 5 something built in the water", flush=True)
    if post:
        px, pz, py = post
        col = s.js(f"column({px}, {pz}, {py}, {SEA + 1})")
        check("the post of planks still stands on the old sea floor", s.js(f"floorY({px}, {pz})") == SEA + 1 and all(c[0] == "spruce_planks" for c in col[1:])
              and col[0][0] != "water", col[:3])
        now = {k: s.js(f"floorY({px + k[0]}, {pz + k[1]})") for k in round_post}
        drops = {k: round_post[k] - now[k] for k in round_post}
        print("    floor dropped by, at (dx, dz) from the post:", drops, flush=True)
        limit = lambda k: int(DS["SLOPE"] * (max(abs(k[0]), abs(k[1])) - 1))
        check("the floor slopes away from it (no deeper than SLOPE allows: 2 away 3, 3 away 7, 5 away 14)",
              all(drops[k] <= limit(k) for k in ((2, 0), (0, 3), (-5, 0))), {k: (drops[k], limit(k)) for k in drops})
        check("... and is properly deep a little way off (9 and 13 blocks away: dug 10 or more)", drops[(0, -9)] >= 10 and drops[(13, 0)] >= 10, drops)

    if garden:
        gx, gz, gy = garden
        now = [s.js(f"countBlocks('minecraft:{b}', {gbox})") for b in ("sea_lantern", "moss_block", "water")]
        check("the wild sea garden is exactly as it was (lantern, moss beds, the water over it)", now == garden0 and now[0] == 1, (garden0, now))
        gfloor = [s.js(f"floorY({gx + dx}, {gz + dz})") for dx, dz in ((-3, -3), (3, 3), (-3, 3), (3, -3), (-2, -1), (1, 2)) + GARDEN_RING]
        print("    floor at the garden's corners, on a bed and a path, and 15 blocks off, before / after:", gfloor0, gfloor, flush=True)
        check("... its corners, a bed and a path stand where they stood", gfloor[:6] == gfloor0[:6], (gfloor0[:6], gfloor[:6]))
        drops = [a - b for a, b in zip(gfloor0[6:], gfloor[6:])]
        check("... and 15 blocks away the sea is deep on at least 4 sides of 12 (dug 10 or more): the garden is on a hill",
              sum(d >= 10 for d in drops) >= 4, drops)

    # ------------------------------------------------------------ 6 remembered, the switch, the status
    print("---- 6 remembered", flush=True)
    r = dbg(s, f"settled {cx} {cz}")
    check("the middle chunk is done and settled (all 8 round it done too)", r == {"done": True, "settled": True}, r)
    r = dbg(s, f"chunk {cx} {cz}")
    check("asking to dig a done chunk again does nothing", r == {"done": True}, r)
    t0, last, quiet = time.time(), -1, 0
    while time.time() - t0 < 300 and quiet < 2:          # (it goes on with the chunks further out)
        s.wait(6)
        b = deep(s)["stats"]["blocks"]
        quiet = quiet + 1 if b == last else 0
        last = b
    D = deep(s)
    print(f"    all quiet after {time.time() - t0:.0f} s more; stats {D['stats']}; batch {D['batch']}; gardens {s.dump(player='').get('wildgarden')}", flush=True)
    check("when every chunk near the player is done, the digging stops", quiet >= 2 and not D["partDug"], D["partDug"])
    check("... no tick ever spent more than 40 ms on it", D["stats"]["tickMax"] <= 40, D["stats"]["tickMax"])
    check("the wild sea gardens were asked about the chunks before the digging", (s.dump(player="").get("wildgarden") or {}).get("asked", 0) >= 25)
    r = script(s, "ocean:deepsea", "status")
    check("ocean:deepsea status answers", r and r["on"] is True and r["stats"]["dug"] > 0, r)
    check("ocean:deepsea off / on switch it", script(s, "ocean:deepsea", "off") is False and script(s, "ocean:deepsea", "on") is True)

    # ------------------------------------------------------------ 7 wild sea gardens by themselves
    # Further out to sea, with far more chunks allowed a garden than in the real game (1 in 3 instead of 1 in 25):
    # the world builds them on the old floor BEFORE it digs there, and each ends up on a hill in the deep sea.
    print("---- 7 wild sea gardens grow by themselves, on hills", flush=True)
    fx, fz = ox + way[0] * 112, oz + way[1] * 112
    s.deep_sea(False)
    check("further out to sea is loaded", load_area(s, fx, fz, name="far"))
    print("    ocean there (the middle and 30 blocks each way):", [ocean(fx + dx, fz + dz) for dx, dz in ((0, 0), (30, 30), (-30, -30), (30, -30), (-30, 30))])
    script(s, "ocean:debug", "wildgarden chance 0.33")
    W0 = s.dump(player="")["wildgarden"]
    known0 = W0["known"]
    depth0 = SEA - s.js(f"floorY({fx}, {fz})")
    s.js(f"(P.Tester.teleport({{x: {fx + 0.5}, y: {SEA + 1}, z: {fz + 0.5}}}), 1)")
    s.wait(2)
    s.deep_sea(True)
    far_ring = [(fx // 16 + dx, fz // 16 + dz) for dx in range(-2, 3) for dz in range(-2, 3)]
    ok, took, tps = wait_dug(s, far_ring, 420)
    t0, last, quiet = time.time(), -1, 0
    while time.time() - t0 < 300 and quiet < 2:          # (and the chunks further out, where some of the gardens are)
        s.wait(6)
        b = deep(s)["stats"]["blocks"]
        quiet = quiet + 1 if b == last else 0
        last = b
    W = s.dump(player="")["wildgarden"]
    print(f"    {took:.0f} s, {tps:.1f} ticks a second; the sea there was {depth0} deep; gardens: {W}", flush=True)
    check("the 5 x 5 chunks out there are done too, at 18+ ticks a second", ok and tps >= 18, (ok, round(tps, 1)))
    script(s, "ocean:debug", f"wildgarden chance {WILD_CHANCE}")
    built = W["built"] - W0["built"]
    check("gardens were built by themselves out there", built >= 1 and W["known"] - known0 == built, (built, W["known"], W["why"]))
    g = script(s, "ocean:wildgarden", "near Tester")     # the one nearest the Tester
    if check("the nearest wild sea garden is known", g and "x" in g, g):
        gx, gy, gz = g["x"], g["y"], g["z"]
        box = f"{gx - 3}, {gy - 2}, {gz - 3}, {gx + 3}, {gy + 4}, {gz + 3}"
        parts = [s.js(f"countBlocks('minecraft:{b}', {box})") for b in ("sea_lantern", "moss_block", "mossy_stone_bricks")]
        floors = [s.js(f"floorY({gx + dx}, {gz + dz})") for dx, dz in ((-3, -3), (3, 3), (-3, 3), (3, -3), (-2, -1), (1, 2)) + GARDEN_RING]
        print(f"    garden at {(gx, gy, gz)}, {SEA - gy} deep: lantern / moss / bricks {parts}; floor at its corners, a bed, a path: {floors[:6]}, "
              f"15 blocks off: {floors[6:]}", flush=True)
        check("... it has its lantern, its moss beds and its mossy bricks", parts[0] == 1 and parts[1] >= 8 and parts[2] >= 5, parts)
        check("... its floor is whole (corners, a bed, a path within 2 blocks of its middle)", all(abs(f - gy) <= 2 for f in floors[:6]), (gy, floors[:6]))
        check("... and the sea round it is deep on at least 4 sides of 12 (10+ below the garden): it stands on a hill",
              sum(gy - f >= 10 for f in floors[6:]) >= 4, [gy - f for f in floors[6:]])
        check("... it is where the old sea floor was (4 to 22 deep), not down in the new deep", 4 <= SEA - gy <= 22, SEA - gy)
    bad = [line for line in s.ocean_errors() if "deep" in line.lower() or "[scripting]" in line.lower()]
    check("no content-log errors", not bad, "\n".join(bad[:8]))


def run_real():
    from ocean_real_copy import RealCopy, newest_world
    src = newest_world()
    print("---- 7 a copy of the real world:", src.name, flush=True)
    with RealCopy(src, server=SERVER, port=PORT) as s:
        s.cmd("scriptevent ocean:shack auto off")
        d = s.dump(player="")
        site = d["shack"]["site"] if isinstance(d.get("shack"), dict) else None
        if not check("the real world has a shack", site, site):
            return
        box = d["deepsea"]["box"]
        DS = d["deepsea"]["DS"]
        check("the shack's keep-out box is known", bool(box), box)
        mx, mz = (box["x0"] + box["x1"]) // 2, (box["z0"] + box["z1"]) // 2
        print("    ticking areas in the real world:", s.cmd("tickingarea list")[1][:300], flush=True)
        s.cmd(f"tickingarea add circle {mx} 0 {mz} 4 deepshack")
        s.js(f"spawn('Tester', {mx + 0.5}, {site['y'] + 3}, {mz + 0.5}, 'Creative')")
        for _ in range(60):
            if all(s.js(f"block({mx + dx}, 0, {mz + dz})") != "?" for dx, dz in ((0, 0), (40, 0), (-40, 0), (0, 40), (0, -40))):
                break
            s.wait(1)
        s.wait(3)
        X0, X1, Z0, Z1 = box["x0"] - 44, box["x1"] + 44, box["z0"] - 44, box["z1"] + 44
        before = grid(s, X0, Z0, X1, Z1, 2)
        inside = lambda p: box["x0"] <= p[0] <= box["x1"] and box["z0"] <= p[1] <= box["z1"]
        wood = lambda: [s.js(f"countBlocks('minecraft:{b}', {box['x0']}, {site['y'] - 20}, {box['z0']}, {box['x1']}, {site['y'] + 12}, {box['z1']})", timeout=180)
                        for b in ("spruce_planks", "spruce_log", "ladder", "spruce_fence")]
        wood0 = wood()
        print("    the shack's planks, logs, ladders, fences:", wood0, "- box", box, flush=True)
        sea_out = [p for p, y in before.items() if not inside(p) and y is not None and y <= SEA - 10]
        print(f"    sea 10+ deep outside the box: {len(sea_out)} places", flush=True)
        # the Tester goes out to sea (the deepest place a little way from the shack): what is dug is what is loaded
        # round the players, and round the shack itself nothing is dug
        out = lambda p: max(box["x0"] - p[0], p[0] - box["x1"], box["z0"] - p[1], p[1] - box["z1"])
        tx, tz = min((p for p in sea_out if out(p) >= 20), key=lambda p: before[p], default=(mx, mz))
        s.cmd(f"tickingarea add circle {tx} 0 {tz} 4 deepsea2")
        s.js(f"(P.Tester.teleport({{x: {tx + 0.5}, y: {SEA + 1}, z: {tz + 0.5}}}), 1)")
        print(f"    the Tester waits at sea, at {(tx, tz)}: {out((tx, tz))} blocks from the shack's box, the sea {SEA - before[(tx, tz)]} deep", flush=True)
        s.wait(8)
        s.deep_sea(True)
        t0, k0 = time.time(), s.js("ticks()")
        last, quiet = -1, 0
        while time.time() - t0 < 420 and quiet < 4:
            s.wait(10)
            b = s.dump(player="")["deepsea"]["stats"]["blocks"]
            quiet = quiet + 1 if b == last else 0
            last = b
        tps = (s.js("ticks()") - k0) / (time.time() - t0)
        st = s.dump(player="")["deepsea"]["stats"]
        print(f"    {time.time() - t0:.0f} s, {tps:.1f} ticks a second, stats {st}", flush=True)
        after = grid(s, X0, Z0, X1, Z1, 2)
        seen = [p for p in before if inside(p) and before[p] is not None and after[p] is not None]
        changed = [(p, before[p], after[p]) for p in seen if before[p] != after[p]]
        check("inside the shack's box not one place changed (floor, deck, yard)", not changed and len(seen) >= 1000, (len(seen), changed[:6]))
        check("the shack has every plank, log, ladder and fence it had", wood() == wood0, (wood0, wood()))
        deeper = [p for p in sea_out if before[p] - after[p] >= 5]
        check("the sea beyond the shack got deeper", st["dug"] > 0 and len(deeper) >= 5, (len(deeper), len(sea_out), st))
        # just outside the box the floor may drop SLOPE blocks for every block away from it (measured to the box's
        # nearest edge or corner), and no more
        def away(p):
            return math.hypot(max(box["x0"] - p[0], 0, p[0] - box["x1"]), max(box["z0"] - p[1], 0, p[1] - box["z1"]))
        near = [(p, before[p] - after[p], int(DS["SLOPE"] * away(p))) for p in before
                if not inside(p) and after[p] is not None and before[p] is not None and away(p) <= 6]
        steep = [n for n in near if n[1] > n[2]]
        check("round the shack's box the floor slopes away gently (no more than SLOPE a block)", near and not steep,
              (len(near), sorted(steep, key=lambda t: t[2] - t[1])[:4]))
        check("the game kept its pace (18+ ticks a second)", tps >= 18, round(tps, 1))
        bad = [line for line in s.ocean_errors() if "deep" in line.lower() or "[scripting]" in line.lower()]
        check("no content-log errors (real copy)", not bad, "\n".join(bad[:8]))
        if sea_out:
            p = max(sea_out, key=lambda q: before[q] - after[q])
            print(f"    deepest change: at {p} the floor went from y {before[p]} to y {after[p]}")


def main():
    with OceanServer(server=SERVER, port=PORT, flat=False, world="OceanDeep") as s:
        try:
            run(s)
        except Exception:
            print("---- the server's last lines:")
            print("\n".join(line for line in s.log[-40:] if line.strip()))
            raise
    if REAL:
        run_real()
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed")
    for name, _, detail in failed:
        print("  FAILED:", name, str(detail)[:300])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
