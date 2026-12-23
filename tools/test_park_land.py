"""Water Park: room to build in a new world (scripts/land.js). Ordinary worlds (hills, trees, water), one simulated
player who joins for the first time, and no ticking area of the test's own round the park:

    python tools/test_park_land.py [server-folder] [port] [part ...] [--seed=n]

    a  a new world: the builders make a flat field (PARK.LAND blocks each way), sloped at the edges; the player and the
       world's spawn are in the middle of it, unhurt; then the two kits come. A park right to its corners: things
       are built there and guests walk to them while the player stands at the opposite corner (all of it stays loaded)
    b  something is built at the world's start: it is left alone and the field is made somewhere next to it
    c  the game is closed in the middle of the work: the next time it is finished
    d  an older world is left alone
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer  # noqa: E402
from park import core_gen as C  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SEED = next((a[7:] for a in sys.argv if a.startswith("--seed=")), "20261221")
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
PARTS = args[2:] or list("abcd")
LAND = C.PARK["LAND"]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def world(flat=False):
    return ParkServer(SERVER, port=PORT, flat=flat, seed=SEED)


def ground(s, x, z):
    """The highest block of a column, once its chunk is finished (one still being made has no bedrock yet)."""
    s.until(lambda: s.js(f"(() => {{ try {{ return ow.getBlock({{x:{x},y:ow.heightRange.min,z:{z}}})?.isAir === false ? 1 : 0; }} catch {{ return 0; }} }})()"), 60)
    s.wait(3)
    return s.js(f"ow.getTopmostBlock({{x:{x},z:{z}}}).location.y")


def join(s, name="Tester"):
    """A player joins at the world's start, on the ground. -> (x, y, z)"""
    x, z = s.js("(() => { const p = mc.world.getDefaultSpawnLocation(); return [p.x, p.z]; })()")
    x, z = (int(v) if abs(v) < 1e5 else 0 for v in (x, z))
    s.cmd(f"tickingarea add circle {x} 0 {z} 2 joinhere")
    top = ground(s, x, z)
    wet = s.js(f"ow.getBlock({{x:{x},y:{top + 1},z:{z}}})?.isLiquid ? 1 : 0")
    y = max(top + 1, 63) if wet else top + 1
    s.js(f"spawn('{name}', {x + 0.5}, {y}, {z + 0.5})")
    return x, y, z


def land(s):
    return s.dump()["land"]


def finish(s, seconds=240):
    """Wait for the builders; -> (state().land, seconds it took)"""
    t0 = time.time()
    s.until(lambda: land(s)["busy"], 15, every=0.5)
    s.until(lambda: not land(s)["busy"], seconds, every=1)
    return land(s), time.time() - t0


def bad_columns(s, p):
    """Squares of the field that are not grass at its height with open air above (every one is looked at)."""
    out = []
    for x in range(p["x"] - LAND, p["x"] + LAND + 1, 8):
        x1 = min(x + 7, p["x"] + LAND)
        out += s.js(f"(() => {{ const o=[]; for (let x={x}; x!=={x1 + 1}; x++) for (let z={p['z'] - LAND}; z!=={p['z'] + LAND + 1}; z++) "
                    f"{{ const b=ow.getTopmostBlock({{x,z}}); if (b?.location.y!=={p['y']}||b.typeId!=='minecraft:grass_block') o.push([x,z,b?.location.y,b?.typeId]); }} return o.slice(0,3); }})()")
    return out


def main():
    if "a" in PARTS:
        with world() as s:
            x, y, z = join(s)
            check("a no kits before the land is ready", s.js("count(P.Tester, 'park:kit_checkin1')") == 0)
            got, took = finish(s)
            p = got["land"]
            print(f"  joined at {(x, y, z)}; the land: {got}; it took {took:.0f} seconds", flush=True)
            if not check("a the builders made the land", p and p["done"] and not got["error"], got):
                return
            s.cmd("tickingarea remove joinhere")
            s.wait(3)
            pos = s.js("v3(P.Tester.location)")
            check("a the player stands in the middle of it, unhurt", abs(pos[0] - p["x"]) < 2 and abs(pos[2] - p["z"]) < 2 and abs(pos[1] - p["y"] - 1) < 0.2
                  and s.js("P.Tester.getComponent('health').currentValue") == 20, pos)
            sp = s.js("v3(mc.world.getDefaultSpawnLocation())")
            check("a the world's spawn is there too", sp == [p["x"], p["y"] + 1, p["z"]], sp)
            check("a then the two kits come", s.until(lambda: s.js("[count(P.Tester,'park:kit_checkin1'),count(P.Tester,'park:kit_baby_pool')]") == [1, 1], 20))
            # look at the whole field (loaded by the test for this)
            cz = p["z"] // 16 * 16
            s.cmd(f"tickingarea add {p['x'] - 88} 0 {p['z'] - 88} {p['x'] + 87} 0 {cz + 15} seea")
            s.cmd(f"tickingarea add {p['x'] - 88} 0 {cz + 16} {p['x'] + 87} 0 {p['z'] + 87} seeb")
            s.wait(20)
            bad = bad_columns(s, p)
            check(f"a all {(2 * LAND + 1) ** 2} squares are grass, level, with open sky", not bad, bad[:5])
            steep = s.js(f"(() => {{ const out=[]; for (let i=-{LAND}; i<{LAND + 1}; i+=5) for (const [a,b] of [[1,0],[-1,0],[0,1],[0,-1]]) {{ "
                         f"for (let k=1; k!==8; k++) {{ const r={LAND}+k; const t=ow.getTopmostBlock({{x:{p['x']}+(a?a*r:i),z:{p['z']}+(b?b*r:i)}}); if (!/grass_block|dirt|stone|sand|gravel|clay|podzol|ore|granite|diorite|andesite/.test(t.typeId)) continue; "
                         f"const d=t.location.y-{p['y']}; if (Math.abs(d)>k) out.push([k,d,t.typeId,t.below().typeId,...v3(t.location)]); }} }} return out.slice(0,12); }})()")
            # (sand and gravel of a hill next to it may slide down onto the slope afterwards)
            steep = [q for q in steep if not (q[1] > 0 and q[1] - q[0] <= 3 and ("gravel" in q[2] or q[2].endswith("sand")))]
            check("a the edges slope: k squares out, at most k blocks higher or lower", not steep, steep)
            loose = s.js(f"ow.getEntities({{type:'minecraft:item',location:{{x:{p['x']},y:{p['y']},z:{p['z']}}},maxDistance:{LAND}}}).length")
            check("a hardly any seeds or saplings lie about", loose < 15, loose)
            s.cmd("tickingarea remove seea")
            s.cmd("tickingarea remove seeb")
            # ---- a park right into the corners
            far = C.PARK["RADIUS"] - 8
            s.dbg(f"place checkin1 {p['x']} {p['y']} {p['z']} 0")
            s.until(lambda: all(t["built"] for t in s.dump()["state"]["things"]), 30)
            s.js(f"P.Tester.teleport({{x:{p['x'] - far + 0.5},y:{p['y'] + 1},z:{p['z'] - far + 0.5}}}) ?? 1")
            for key, dx, dz, f in (("baby_pool", far, far - 4, 0), ("sprinkler", -far + 4, far, 0), ("trampoline", far, -far + 4, 2)):
                ans = s.until(lambda: (lambda a: a if isinstance(a, int) else None)(s.dbg(f"place {key} {p['x'] + dx} {p['y']} {p['z'] + dz} {f}")), 60, every=3)
                check(f"a a {key} can be built in a far corner ({dx}, {dz})", isinstance(ans, int), ans or s.dbg(f"place {key} {p['x'] + dx} {p['y']} {p['z'] + dz} {f}"))
            s.dbg("fast 5")
            used = s.until(lambda: all(t.get("n") for t in s.dump()["state"]["things"]), 240, every=4)
            d = s.dump()
            check("a guests walk to every corner while the player is at the opposite one", used and not d["guests"]["lost"],
                  ([(t["key"], t["n"]) for t in d["state"]["things"]], d["guests"]["lost"], d["grid"]))
            errors = s.park_errors()
            check("a no content-log errors", not errors, errors[:5])

    if "b" in PARTS:
        with world(flat=True) as s:                             # (flat, so only the building can be the reason to move)
            x, z = (int(v) if abs(v) < 1e5 else 0 for v in s.js("(() => { const p = mc.world.getDefaultSpawnLocation(); return [p.x, p.z]; })()"))
            s.cmd(f"tickingarea add circle {x} 0 {z} 2 hut")
            top = ground(s, x + 10, z + 10)
            s.cmd(f"fill {x + 10} {top + 1} {z + 10} {x + 16} {top + 5} {z + 16} oak_planks")
            join(s)
            got, took = finish(s, 400)
            p = got["land"]
            print(f"  the land: {got}; it took {took:.0f} seconds", flush=True)
            check("b the field was made away from the building", p and p["done"] and max(abs(p["x"] - x), abs(p["z"] - z)) > 150, got)
            check("b the building still stands", s.js(f"countBlocks('minecraft:oak_planks',{x + 10},{top + 1},{z + 10},{x + 16},{top + 5},{z + 16})") == 7 * 5 * 7)
            pos = s.js("v3(P.Tester.location)")
            check("b the player was brought to it", p and abs(pos[0] - p["x"]) < 2 and abs(pos[2] - p["z"]) < 2, pos)
            errors = s.park_errors()
            check("b no content-log errors", not errors, errors[:5])

    if "c" in PARTS:
        with world() as s:
            join(s)
            got = s.until(lambda: (lambda g: g if g["now"].startswith("making") else None)(land(s)), 240, every=0.3)
            check("c the builders are at work", got and not got["land"]["done"], got)
            first = got and got["land"]
            s.restart()
            join(s, "Tester")
            got, took = finish(s)
            p = got["land"]
            check("c the next time they finish the same field", p and p["done"] and first and (p["x"], p["z"], p["y"]) == (first["x"], first["z"], first["y"]), (first, got))
            check("c and the kits come", s.until(lambda: s.js("count(P.Tester,'park:kit_checkin1')") == 1, 20))
            left = s.js("(() => { const r = ow.runCommand('tickingarea remove parklanda0'); return r.successCount; })()")
            check("c no ticking area is left behind", not left, left)

    if "d" in PARTS:
        with world() as s:
            s.js(f"mc.world.setAbsoluteTime({C.PARK['LAND_NEW'] + 500}) ?? 1")
            join(s)
            check("d an older world: the kits come at once", s.until(lambda: s.js("count(P.Tester,'park:kit_checkin1')") == 1, 15))
            check("d ...and the land is left alone", land(s)["land"] is None and not land(s)["busy"], land(s))

    bad = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for name in bad:
        print("  FAILED:", name)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
