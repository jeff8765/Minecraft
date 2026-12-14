"""Ant Colony tests: does Billy Bob's Normal-Sized Shrimp really come up in a NORMAL (not flat) world, and
only on good ground?

The game plants a few "shack spots" in one chosen chunk of every 12 x 12 chunks (if the biome and the
ground there allow it: Billy Bob likes beaches, river banks and warm places); the script turns one of
them into a shrimp shack when a player comes near, but only on flat dry ground. This test works out the
chosen chunks the same way the game does (tools/ants/shrimp.py CELL / EDGE / SALT), visits the nearest
ones (it lets the game make the land there and puts the test player above it) and looks at what happened:

    built    a shack: it must be whole, have Billy Bob in it, its signs written, stand on solid ground with
             no water or lava in it, under it or right beside it, and its porch must be open to the outside
    water / bumpy / blocked / taken    spots were planted but the ground was no good (or another restaurant
             stands right there): there must be no shack
    none     no spot was planted there (wrong biome, water, treetops...)

World generation is not the same every run, and how many spots are good ground depends on the land,
so the test only asks for at least ONE shack; it prints what every visited spot turned into.

Usage: python tools/test_ant_shrimp_wild.py [server-folder] [port] [most spots to visit, default 30] [all] [seed]
    all = do not stop after three shacks: visit every one of the spots (to see how often a shack comes up)
Takes about 6 minutes.
"""
import sys
import time

from ant_bds import AntServer
from ants import restaurants_gen as G
from ants import shrimp as SH
from test_ant_restaurants import kind
from test_ant_shrimp import at, span, turn, wrong_blocks, xyz, K, GRILL_AT, COOK_AT, OUT

args = sys.argv[1:]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19390
MOST = int(args[2]) if len(args) > 2 else 30
ALL = "all" in args[3:]
SEED = next((a for a in args[3:] if a != "all"), None)
ENOUGH = 3            # stop early once this many shacks were built (unless "all")
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def log_rows(s, x, z):
    """What the script says became of the shack spots in the chunk whose middle is x, z."""
    return [row["did"] for row in s.dump()["restaurants"]["log"]
            if row["kind"] == "shrimp" and abs(row["x"] - x + 0.5) <= 8 and abs(row["z"] - z + 0.5) <= 8]


def spots_left(s, x, z):
    return [p for p in s.js(f"seen('{K['seed']}', {x}, {z}, 8)") if x - 8 <= p[0] < x + 8 and z - 8 <= p[2] < z + 8]


def visit(s, x, z):
    """Let the game make the land of a chosen chunk (x, z = its middle) and wait for what becomes of its spots:
    "built", or the reasons the spots were given up for ("water+bumpy"), or "none" (no spot was planted)."""
    s.cmd(f"tickingarea add circle {x} 0 {z} 2 spot")
    s.js(f"P.Tester.teleport({{x: {x + 0.5}, y: 200, z: {z + 0.5}}})")
    end, loaded_at = time.time() + 50, None
    while time.time() < end:
        s.wait(1.5)
        rows = log_rows(s, x, z)
        if "built" in rows:
            return "built"
        loaded = s.js(f"(() => {{ try {{ return !!ow.getBlock({{x: {x}, y: 64, z: {z}}}) }} catch (e) {{ return false }} }})()")
        if not loaded:
            continue
        loaded_at = loaded_at or time.time()
        if not spots_left(s, x, z) and time.time() - loaded_at > 9:
            rows = log_rows(s, x, z)
            return "built" if "built" in rows else "+".join(sorted(set(rows))) or "none"
    return "asleep" if loaded_at else "not loaded"


def look_at(s, x, z):
    """A shack should stand over x, z: everything that is wrong with it (an empty list = all good)."""
    wrong = []
    g = s.js(f"seen('{K['grill']}', {x}, {z}, 20)")
    if len(g) != 1:
        return [f"{len(g)} fryers"], None
    grill = {"x": g[0][0], "y": g[0][1], "z": g[0][2]}
    r = s.js(f"blkState({xyz(grill)}, 'ants:rot')")
    gp = turn(r, GRILL_AT[0], GRILL_AT[2])
    site = {"x": grill["x"] - gp[0], "y": grill["y"] - GRILL_AT[1], "z": grill["z"] - gp[1], "r": r}
    w, d = span(r)
    bad = wrong_blocks(s, site)
    if bad:
        wrong.append(f"{len(bad)} blocks are not as planned: {bad[:4]}")
    if not (site["x"] + w > x - 14 and site["x"] < x + 14 and site["z"] + d > z - 14 and site["z"] < z + 14):
        wrong.append("it does not stand in (or right beside) its chunk")
    wet = s.js(f"liquidIn({site['x'] - 1}, {site['y'] - 2}, {site['z'] - 1}, {site['x'] + w}, {site['y'] + 4}, {site['z'] + d})")
    if wet:
        wrong.append(f"{wet} blocks of water or lava in, under or beside it")
    under = s.js(f"boxOf({site['x']}, {site['y'] - 1}, {site['z']}, {site['x'] + w - 1}, {site['y'] - 1}, {site['z'] + d - 1})")
    if "minecraft:air" in under["pal"] or "?" in under["cells"]:
        wrong.append(f"air under the floor: {under['pal']}")
    # the ground round it: how many of the blocks right outside the walls are higher than the floor (half-buried?)
    ring = s.js(f"boxOf({site['x'] - 1}, {site['y'] + 1}, {site['z'] - 1}, {site['x'] + w}, {site['y'] + 1}, {site['z'] + d})")
    soft = ("air", "grass", "fern", "flower", "leaves", "snow_layer", "bush", "tulip", "dandelion", "poppy", "daisy", "orchid", "allium", "bluet",
            "petals", "litter", "lilac", "peony", "vine", "sapling")
    edge = [kind(ring, i) for i in range(len(ring["cells"])) if i % (w + 2) in (0, w + 1) or i // (w + 2) in (0, d + 1)]
    high = sorted({t for t in edge if not any(k in t for k in soft)})
    n_high = sum(1 for t in edge if t in high)
    if n_high > 0.3 * 2 * (w + d + 2):
        wrong.append(f"{n_high} of the blocks round it are higher than its floor ({high})")
    door = at(site, K["door"])
    front = {"x": door["x"] + OUT[r][0], "y": site["y"], "z": door["z"] + OUT[r][1]}
    column = [s.js(f"blk({front['x']}, {front['y'] + up}, {front['z']})") for up in (0, 1, 2)]
    if column[0] == "minecraft:air" or column[1] != "minecraft:air" or column[2] != "minecraft:air":
        wrong.append(f"the porch is not open to the outside: {column}")
    cooks = s.js(f"cooks({xyz(at(site, COOK_AT))}, 8)")
    if len(cooks) != 1:
        wrong.append(f"{len(cooks)} cooks")
    signs = [s.js(f"(() => {{ try {{ return ow.getBlock({{x: {p['x']}, y: {p['y']}, z: {p['z']}}}).getComponent('minecraft:sign').getText() }} catch (e) {{ return 'ERR ' + e }} }})()")
             for p in (at(site, q) for q in G.find_signs(K))]
    if signs != SH.SIGNS:
        wrong.append(f"the signs say {signs}")
    return wrong, site


def main():
    spots = sorted((cx * 16 + 8, cz * 16 + 8) for cx, cz in (G.spot_chunk(gx, gz, K) for gx in range(-7, 7) for gz in range(-7, 7)))
    spots.sort(key=lambda p: p[0] ** 2 + p[1] ** 2)
    server = AntServer(SERVER, world="AntWild", port=PORT, flat=False)
    if SEED:
        server.seed = SEED
    with server as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.js("spawn('Tester', 0.5, 200, 0.5, 'Creative')")
            s.wait(2)
            seen, built, bad = {}, [], []
            for x, z in spots[:MOST]:
                did = visit(s, x, z)
                seen[did] = seen.get(did, 0) + 1
                line = f"   spot {x}, {z}: {did}"
                grills = s.js(f"seen('{K['grill']}', {x}, {z}, 20)")
                if did == "built":
                    wrong, site = look_at(s, x, z)
                    built.append((x, z))
                    under = s.js(f"blk({site['x'] - 1}, {site['y']}, {site['z'] - 1})") if site else "?"
                    line += f" at y {site['y'] if site else '?'} (the ground beside it: {under})" + (
                        f"  WRONG: {wrong}" if wrong else "  (whole, dry, on the ground, porch open, Billy Bob in, signs written)")
                    if wrong:
                        bad.append((x, z, wrong))
                elif grills:
                    bad.append((x, z, f"said {did} but there is a fryer"))
                print(line, flush=True)
                s.cmd("tickingarea remove spot")
                s.wait(0.5)
                if len(built) >= ENOUGH and not ALL:
                    break
            visited = sum(seen.values())
            check(f"shrimp shacks come up in new land ({len(built)} in {visited} spots visited)", len(built) >= 1, f"{seen}")
            check("every one is whole, has Billy Bob, its signs, stands on the ground and has no water in, under or beside it", built and not bad, f"{bad}")
            check("every spot the game planted woke up (none left asleep or unloaded)", not seen.get("asleep") and not seen.get("not loaded"), f"{seen}")
            late = s.ant_errors()
            check("no script or content errors", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_shrimp_wild_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
