"""Ant Colony tests: do Big Picnics really lay themselves out in a NORMAL (not flat) world, and only on good ground?

The script gives about 9 in 10 of the CELL x CELL squares of the world one picnic spot (scripts/bigpicnic.js,
spotOfCell; worked out again in tools/ants/bigpicnic_gen.py). This test visits the nearest spots (it lets the
game make the land there and puts the test player above it) and looks at what happened:

    built    a Big Picnic: every block must be as planned, on solid ground with no water or lava in it or
             under it, and its villagers must be there, the grown-ups sitting
    water / bumpy / blocked / no_ground    the ground was no good: there must be no picnic

World generation is not the same every run, so the test only asks for at least ONE picnic and prints what
every visited spot turned into.

Usage: python tools/test_ant_bigpicnic_wild.py [server-folder] [port] [most spots to visit, default 16] [seed]
Takes about 5 minutes.
"""
import sys
import time

from ant_bds import AntServer
from ants import bigpicnic as T
from ants import bigpicnic_gen as G
_argv, sys.argv = sys.argv, sys.argv[:3]      # (the flat-world test reads its own words from the command line)
from test_ant_bigpicnic import SX, SY, SZ, kind, pic, wrong_blocks  # noqa: E402
sys.argv = _argv

args = sys.argv[1:]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19410
MOST = int(args[2]) if len(args) > 2 else 16
SEED = args[3] if len(args) > 3 else None
ENOUGH = 3            # stop early once this many picnics were laid out
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def record(s, key):
    for p in pic(s)["spots"]:
        if p["key"] == key and p["rec"]:
            return p["rec"]
    return None


def visit(s, key, x, z):
    """Let the game make the land round a spot and wait for what becomes of it: the record ([x, y, z, 1] or {"no": why})."""
    s.cmd(f"tickingarea add circle {x} 0 {z} 3 spot")
    s.js(f"P.Tester.teleport({{x: {x + 0.5}, y: 200, z: {z + 0.5}}})")
    end = time.time() + 70
    while time.time() < end:
        s.wait(2)
        rec = record(s, key)
        if rec:
            return rec
    return {"no": "never decided"}


def look_at(s):
    """The picnic under the player: everything that is wrong with it (empty = all good)."""
    s.wait(5)
    d = pic(s)
    site = d["site"]
    if not site:
        return ["the script does not know it"], None
    wrong = []
    bad = wrong_blocks(s, site)
    if bad:
        wrong.append(f"{len(bad)} blocks are not as planned: {bad[:4]}")
    under = s.js(f"boxOf({site['x']}, {site['y'] - 1}, {site['z']}, {site['x'] + SX - 1}, {site['y'] - 1}, {site['z'] + SZ - 1})")
    ground = sorted({kind(under, i) for i in range(len(under["cells"]))})
    if "minecraft:air" in ground or "?" in ground or any("water" in g or "lava" in g for g in ground):
        wrong.append(f"not on solid ground: {ground}")
    wet = s.js(f"liquidIn({site['x'] - 1}, {site['y'] - 1}, {site['z'] - 1}, {site['x'] + SX}, {site['y'] + 1}, {site['z'] + SZ})")
    if wet:
        wrong.append(f"{wet} blocks of water or lava in it or right beside it")
    guests = site["guests"] or []
    sitters = [g for g in guests if g["seat"] >= 0]
    if len(guests) != len(T.SEATS) + T.CHILDREN or len(sitters) != len(T.SEATS) or not all(g["riding"] for g in sitters):
        wrong.append(f"its villagers are not all there and sitting: {guests}")
    return wrong, site


def main():
    spots = [(f"{gx},{gz}", *G.spot_of_cell(gx, gz)) for gx in range(-5, 5) for gz in range(-5, 5) if G.spot_of_cell(gx, gz)]
    spots.sort(key=lambda p: p[1] ** 2 + p[2] ** 2)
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
            s.cmd("scriptevent ants:bigpicnic on Tester")     # (the test pack switches them off for every test world)
            s.wait(1)
            seen, built, bad = {}, 0, []
            for key, x, z in spots[:MOST]:
                rec = visit(s, key, x, z)
                did = "built" if isinstance(rec, list) else rec["no"]
                seen[did] = seen.get(did, 0) + 1
                line = f"   spot {x}, {z}: {did}"
                by = [row.get("by") for row in pic(s)["log"] if row["key"] == key and row.get("by")]
                if by:
                    line += f" (in the way, for one: {by[-1]})"
                baskets = s.js(f"seen('ants:picnic_basket', {x}, {z}, 16)")
                if did == "built":
                    built += 1
                    wrong, site = look_at(s)
                    line += f" at y {site['y'] if site else '?'}" + (f"  WRONG: {wrong}" if wrong else "  (whole, on dry solid ground, four villagers, the grown-ups sitting)")
                    if wrong:
                        bad.append((x, z, wrong))
                elif baskets:
                    bad.append((x, z, f"said {did} but there is a basket"))
                print(line, flush=True)
                s.cmd("tickingarea remove spot")
                s.wait(0.5)
                if built >= ENOUGH:
                    break
            check(f"Big Picnics lay themselves out in a normal world ({built} in {sum(seen.values())} spots)", built >= 1, seen)
            check("every one is whole, on dry solid ground, with its villagers sitting", built and not bad, bad)
            check("every spot was decided", not seen.get("never decided"), seen)
            late = s.ant_errors()
            check("no script or content errors", not late, late[:8])
        finally:
            (s.dir / "ant_bigpicnic_wild_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
