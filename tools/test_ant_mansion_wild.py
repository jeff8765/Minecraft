"""Ant Colony tests: does a Rich Guy's Mansion really build itself in a NORMAL (not flat) world, and only where the
land suits?

The script gives about 3 in 4 of the CELL x CELL squares of the world one mansion spot (scripts/mansion.js,
spotOfCell; worked out again in tools/ants/mansion_gen.py). This test visits the nearest spots (it lets the game
make the land there and puts the test player above it) and looks at what happened:

    built    a mansion: every block must be as planned, it must stand on solid ground or on its foundation
             (no air and no water under the floor), and the Rich Guy and his staff must be at home
    water / bumpy / blocked / near_nest    the land was no good anywhere round the spot: there must be no mansion

World generation is not the same every run, so the test only asks for at least ONE mansion and prints what
every visited spot turned into.

Usage: python tools/test_ant_mansion_wild.py [server-folder] [port] [most spots to visit, default 6] [seed]
Takes about 6 minutes.
"""
import sys
import time

from ant_bds import AntServer
from ants import mansion as T
from ants import mansion_gen as G
_argv, sys.argv = sys.argv, sys.argv[:3]      # (the flat-world test reads its own words from the command line)
from test_ant_mansion import letters, man, mcmd, wrong_blocks, p  # noqa: E402
sys.argv = _argv

args = sys.argv[1:]
SERVER = args[0] if args else "server_stone"
PORT = int(args[1]) if len(args) > 1 else 19370
MOST = int(args[2]) if len(args) > 2 else 6
SEED = args[3] if len(args) > 3 else None
ENOUGH = 2            # stop early once this many mansions were built
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def record(s, key):
    for spot in man(s)["spots"]:
        if spot["key"] == key and spot["rec"]:
            return spot["rec"]
    return None


def visit(s, key, x, z):
    """Let the game make the land round a spot and wait for what becomes of it: the record ([x, y, z, 1, 0] or {"no": why})."""
    s.cmd(f"tickingarea add {x - 72} 0 {z - 72} {x + 71} 0 {z + 71} spot")
    s.wait(4)
    s.js(f"P.Tester.teleport({{x: {x + 0.5}, y: 200, z: {z + 0.5}}})")
    end = time.time() + 180
    while time.time() < end:
        s.wait(3)
        rec = record(s, key)
        if rec and (isinstance(rec, dict) or rec[3] >= 1):
            return rec
    return {"no": "never decided"}


def look_at(s, rec):
    """The mansion of this record: everything that is wrong with it (empty = all good)."""
    site = {"x": rec[0], "y": rec[1], "z": rec[2]}
    s.js(f"P.Tester.teleport({{x: {site['x'] + G.FRONT[0] + 0.5}, y: {site['y'] + 1.1}, z: {site['z'] + G.FRONT[2] + 0.5}}})")
    s.wait(3)
    wrong = []
    bad = wrong_blocks(s, site)
    if bad:
        wrong.append(f"{sum(len(v) for v in bad.values())} blocks are not as planned: {[(k, len(v), v[:2]) for k, v in bad.items()][:4]}")
    # what is right under the floor (leaving out the prison cell and its tunnel, which are the plan's own: wrong_blocks
    # has looked at those)
    layer = letters(s.js(f"rgLayer({site['x']}, {site['y'] - 1}, {site['z']}, {G.SX}, {G.SZ})", timeout=60))
    under = {layer[z * G.SX + x] for z in range(G.SZ) for x in range(G.SX) if p.get(x, -1, z) is None}
    if under & {"minecraft:air", "?", "minecraft:water", "minecraft:lava", "minecraft:flowing_water"}:
        wrong.append(f"not on solid ground: {sorted(under)}")
    folk = (man(s)["site"] or {}).get("people") or []
    boss = [e for e in folk if e["kind"] == "rich_guy"]
    if len(folk) != len(p.staff) + 1 or len(boss) != 1 or boss[0]["floor"] != T.FLOORS:
        wrong.append(f"the Rich Guy and his staff are not all at home: {[(e['kind'], e['floor']) for e in folk]}")
    return wrong, site, sorted(under)


def main():
    spots = [(f"{gx},{gz}", *G.spot_of_cell(gx, gz)) for gx in range(-3, 3) for gz in range(-3, 3) if G.spot_of_cell(gx, gz)]
    spots.sort(key=lambda sp: sp[1] ** 2 + sp[2] ** 2)
    server = AntServer(SERVER, world="AntWild", port=PORT, flat=False)
    if SEED:
        server.seed = SEED
    with server as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, errors[:6])
            s.cmd("gamerule domobspawning false")
            s.cmd("time set 6000")
            s.js("spawn('Tester', 0.5, 200, 0.5, 'Creative')")
            s.wait(2)
            s.cmd("scriptevent ants:wild off Tester")
            s.cmd("scriptevent ants:village off Tester")
            mcmd(s, "on")                                   # (the test pack switches them off for every test world)
            seen, built, bad = {}, 0, []
            for key, x, z in spots[:MOST]:
                t0 = time.time()
                rec = visit(s, key, x, z)
                did = "built" if isinstance(rec, list) else rec["no"]
                seen[did] = seen.get(did, 0) + 1
                line = f"   spot {x}, {z}: {did} after {time.time() - t0:.0f} s"
                tried = [row for row in man(s)["tries"] if row["key"] == key]
                if tried:
                    whys = {}
                    for row in tried:
                        whys[row["why"]] = whys.get(row["why"], 0) + 1
                    line += f" ({len(tried)} places round it did not suit: {whys}"
                    by = sorted({row["by"] for row in tried if row.get("by")})
                    line += (f"; in the way: {by})" if by else ")")
                    for row in tried[:3]:
                        print("      ", {k: v for k, v in row.items() if k != "key"}, flush=True)
                if did == "built":
                    built += 1
                    wrong, site, under = look_at(s, rec)
                    moved = (site["x"] + G.W // 2 - x, site["z"] + G.D // 2 - z)
                    line += f" at y {site['y']}, moved {moved} from the spot" + (f"  WRONG: {wrong}" if wrong else f"  (whole, its people at home; under the floor: {[u.split(':')[1] for u in under]})")
                    if wrong:
                        bad.append((x, z, wrong))
                print(line, flush=True)
                s.js("P.Tester.teleport({x: 0.5, y: 200, z: 0.5})")
                s.cmd("tickingarea remove spot")
                s.wait(1)
                if built >= ENOUGH:
                    break
            check(f"Rich Guy's Mansions build themselves in a normal world ({built} in {sum(seen.values())} spots)", built >= 1, seen)
            check("every one is whole, on solid ground or its foundation, with the Rich Guy and his staff at home", built and not bad, bad)
            check("every spot was decided", not seen.get("never decided"), seen)
            late = s.ant_errors()
            check("no script or content errors", not late, late[:8])
        finally:
            (s.dir / "ant_mansion_wild_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
