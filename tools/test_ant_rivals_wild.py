"""Ant Colony tests: do rival colonies really dig themselves in a NORMAL (not flat) world, and only on good ground?

The script gives most V.CELL x V.CELL squares of the world one rival spot (scripts/rivals.js, spotOfCell; worked
out again here). This test visits the nearest spots (it lets the game make the land there and puts the test
player above it) and looks at what happened:

    built    a colony: its queen is in her chamber, the hole is open with ground under it, the flag and the barrel
             are there, and there is no water or lava inside the nest
    water / bumpy / low / blocked ...   the ground was no good: there must be no colony

World generation is not the same every run, so the test only asks for at least ONE colony and prints what every
visited spot turned into.

Usage: python tools/test_ant_rivals_wild.py [server-folder] [port] [most spots to visit, default 12] [seed]
"""
import sys
import time

from ant_bds import AntServer

args = sys.argv[1:]
SERVER = args[0] if args else "server_stone"
PORT = int(args[1]) if len(args) > 1 else 19370
MOST = int(args[2]) if len(args) > 2 else 12
SEED = args[3] if len(args) > 3 else None
ENOUGH = 3
CELL, EDGE, CHANCE = 192, 32, 0.7      # the V block at the top of scripts/rivals.js
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def scramble(a, b, salt):
    t = (a * 389 + b * 131 + salt * 53 + 17) % 521
    u = (t * t + a * 43 + b * 97) % 503
    return (u * u + t * 11 + 5) % 491


def spot_of_cell(gx, gz):
    a, b = gx % 1024, gz % 1024
    if scramble(a, b, 1) % 100 >= CHANCE * 100:
        return None
    n = CELL - 2 * EDGE
    return f"{gx},{gz}", gx * CELL + EDGE + scramble(a, b, 2) % n, gz * CELL + EDGE + scramble(a, b, 3) % n


def record(s, key):
    for p in s.dump()["rivals"]["spots"]:
        if p["key"] == key and p["rec"]:
            return p["rec"]
    return None


def visit(s, key, x, z):
    s.cmd(f"tickingarea add circle {x} 0 {z} 3 spot")
    s.js(f"P.Tester.teleport({{x: {x + 0.5}, y: 200, z: {z + 0.5}}})")
    end = time.time() + 50
    while time.time() < end:
        s.wait(2)
        rec = record(s, key)
        if rec:
            return rec
    return {"no": "never decided"}


def look_at(s):
    """The colony nearest the player: everything that is wrong with it (empty = all good)."""
    near = s.dump()["rivals"]["near"]
    if not near:
        return ["not in the list"], None
    r = near[0]
    c, hole, b = r["c"], r["hole"], r["barrel"]
    wrong = []
    if not (r["queen"] and s.js(f"(() => {{ const q = E('{r['queen']}'); return !!q && Math.abs(q.location.y - {c['y']}) < 1.5; }})()")):
        wrong.append("no queen in the chamber")
    col = [s.js(f"blk({hole['x']}, {hole['y'] + up}, {hole['z']})") for up in (-1, 0, 1)]
    if col[0] in ("minecraft:air", "?") or col[1] != "minecraft:air" or col[2] != "minecraft:air":
        wrong.append(f"the hole is not open on solid ground: {col}")
    if not b["there"]:
        wrong.append("no barrel")
    fence = s.js(f"cnt('minecraft:oak_fence', {hole['x'] - 4}, {hole['y']}, {hole['z'] - 4}, {hole['x'] + 4}, {hole['y'] + 5}, {hole['z'] + 4})")
    if fence != 3:
        wrong.append(f"{fence} fence blocks for the flag pole")
    wet = s.js(f"liquidIn({c['x'] - 10}, {c['y']}, {c['z'] - 10}, {c['x'] + 10}, {c['y'] + 2}, {c['z'] + 10})")
    if wet:
        wrong.append(f"{wet} blocks of water or lava at room level")
    return wrong, r


def main():
    spots = [p for p in (spot_of_cell(gx, gz) for gx in range(-4, 4) for gz in range(-4, 4)) if p]
    spots.sort(key=lambda p: p[1] ** 2 + p[2] ** 2)
    server = AntServer(SERVER, world="AntWild", port=PORT, flat=False)
    if SEED:
        server.seed = SEED
    with server as s:
        errors = s.ant_errors()
        check("packs load with no content-log errors", not errors, errors[:6])
        s.js("spawn('Tester', 0.5, 200, 0.5, 'Creative')")
        s.wait(2)
        s.cmd("scriptevent ants:wild off Tester")
        seen, built, bad = {}, 0, []
        for key, x, z in spots[:MOST]:
            rec = visit(s, key, x, z)
            did = "built" if not rec.get("no") else rec["no"]
            seen[did] = seen.get(did, 0) + 1
            line = f"   spot {x}, {z}: {did}"
            if did == "built":
                built += 1
                wrong, r = look_at(s)
                line += f" ({rec['k']}, hole at y {r['hole']['y'] if r else '?'})" + (f"  WRONG: {wrong}" if wrong else "  (queen, open hole, flag, barrel, dry)")
                if wrong:
                    bad.append((x, z, wrong))
            print(line, flush=True)
            s.cmd("tickingarea remove spot")
            s.wait(0.5)
            if built >= ENOUGH:
                break
        check(f"rival colonies dig themselves in new land ({built} in {sum(seen.values())} spots)", built >= 1, seen)
        check("every one is whole: queen, open hole, flag, barrel, no water inside", built and not bad, bad)
        check("every spot was decided", not seen.get("never decided"), seen)
        late = s.ant_errors()
        check("no script or content errors", not late, late[:8])
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
