"""The Fishing Shack in a real (not flat) world: a new player who joins FAR from the sea (no water within 64 blocks)
still starts in a finished shack. The game looks farther and farther out (loading far-away land with ticking areas),
finds the coast, builds the shack there (with its cleared yard and its own Boat Port) and brings the player into it.
Then: fishing there picks real sea creatures (biome from the game, not forced), and a second player who joins
later is brought to the shack too.  ~5-10 minutes.

Usage: python tools/test_ocean_wild.py [seed]
"""
import json
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean import shack as PLAN  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)


def turn(dx, dz, f):
    """The shack's own (x, z) -> a world offset (as util.js turn)."""
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def at(site, lx, ly, lz):
    dx, dz = turn(lx, lz, site["facing"])
    return site["x"] + dx, site["y"] + ly, site["z"] + dz


seed = sys.argv[1] if len(sys.argv) > 1 else "20261203"
with OceanServer(flat=False, world="OceanWild", seed=seed) as s:
    def locate(biome, at_=None):
        """Nearest block of a biome (from `at_`, or the world spawn): (x, z) or None."""
        cmd = f"locate biome {biome}" if not at_ else f"execute positioned {at_[0]} 64 {at_[1]} run locate biome {biome}"
        for attempt in range(4):        # (a startup warning may come back instead of the answer)
            ok, text = s.cmd(cmd, timeout=60)
            m = re.search(r"at block (-?\d+), \(?(-?\d+|y\?)\)?, (-?\d+)", text)
            if m:
                print(f"locate {biome}:", text)
                return int(m.group(1)), int(m.group(3))
            if "unable" in text.lower() or "could not" in text.lower():
                return None
            s.wait(3)
        return None

    def loaded(x, z):
        return s.js(f"(() => {{ try {{ return !!ow.getBlock({{x:{x}, y:0, z:{z}}}) }} catch {{ return false }} }})()")

    # ------------------------------------------------------------------ 1. somewhere inland, far from the sea
    sea_at = locate("minecraft:ocean") or locate("minecraft:lukewarm_ocean") or locate("minecraft:cold_ocean")
    check("found an ocean", sea_at, sea_at)
    if not sea_at:
        sys.exit(1)
    beach = locate("minecraft:beach", sea_at) or sea_at
    ux, uz = beach[0] - sea_at[0], beach[1] - sea_at[1]
    n = math.hypot(ux, uz) or 1
    ux, uz = ux / n, uz / n
    start = None
    for dist in (250, 350, 180, 450):
        for ang in (0, 40, -40, 80, -80):
            a = math.radians(ang)
            vx, vz = ux * math.cos(a) - uz * math.sin(a), ux * math.sin(a) + uz * math.cos(a)
            px, pz = round(beach[0] + vx * dist), round(beach[1] + vz * dist)
            s.cmd("tickingarea remove probe")
            s.cmd(f"tickingarea add circle {px} 0 {pz} 4 probe")
            for _ in range(40):
                if all(loaded(px + dx, pz + dz) for dx, dz in ((0, 0), (60, 0), (-60, 0), (0, 60), (0, -60))):
                    break
                s.wait(1)
            rows = s.js(f"surface({px - 64}, {pz - 64}, {px + 64}, {pz + 64}, 8)")
            wet = sum(r.count("~") for r in rows)
            print(f"inland candidate {px} {pz} ({dist} from the beach, {ang} deg): water squares {wet}, unloaded {sum(r.count('?') for r in rows)}")
            if wet == 0 and "?" not in "".join(rows[8]):
                start = (px, pz)
                break
        if start:
            break
    s.cmd("tickingarea remove probe")
    check("found a start far from any water (none within 64 blocks)", start, start)
    if not start:
        sys.exit(1)
    sx0, sz0 = start
    s.cmd(f"tickingarea add circle {sx0} 0 {sz0} 2 start")
    s.wait(5)

    # ------------------------------------------------------------------ 2. a new player joins there
    t0 = time.time()
    s.js(f"spawn('Tester', {sx0 + 0.5}, 120, {sz0 + 0.5}, 'Creative')")
    site, last, kept, seen_find = None, None, False, None
    for _ in range(200):                 # up to ~10 minutes
        s.wait(3)
        d = s.dump()
        sh = d["shack"]
        if sh["search"]:
            print(f"   {time.time() - t0:5.0f} s  searching: {sh['search']}", flush=True)
        if sh.get("lastFind") and sh["lastFind"] != seen_find:
            seen_find = sh["lastFind"]
            print(f"   {time.time() - t0:5.0f} s  looked for a place: {seen_find}", flush=True)
            print("      ticking areas:", sh.get("areaLog", [])[-8:], flush=True)
        if sh["site"] and not kept:      # keep the shack's land ticking for the test (simulated players don't)
            st = sh["site"]
            s.cmd(f"tickingarea add circle {st['x']} 0 {st['z']} 4 shack")
            kept = True
        if sh["site"] and sh["site"].get("built") and not sh["search"]:
            site, last = sh["site"], sh["lastSearch"]
            break
        if sh["noSea"] or "ocean:shack_kit" in s.js("inv(P.Tester)"):
            break
    took = time.time() - t0
    print(f"after {took:.0f} s: site {site}, search {last}")
    check("the far search found the sea and built the shack", site and site.get("built"), (site, last, d["shack"]["noSea"]))
    check("...no kit was needed", "ocean:shack_kit" not in s.js("inv(P.Tester)"))
    if not site:
        errs = s.ocean_errors()
        print("errors:", errs[:8])
        sys.exit(1)
    far = math.hypot(site["x"] - sx0, site["z"] - sz0)
    check("the shack is far from where the player joined (more than 48 blocks)", far > 48, round(far))
    check("...found by the rings of probes", last and last["probes"] > 0, last)
    print(f"SEARCH TIME: {took:.0f} s from joining to standing in the shack "
          f"(search {last['ticks'] / 20:.0f} s of game time, {last['probes']} probes, {last['coasts']} coasts looked at, out to {last['r']} blocks)")
    s.wait(3)
    sp = d["shack"]["spots"]
    pos = s.js("v3(P.Tester.location)")
    check("the new player was brought into the shack", abs(pos[0] - sp["arrive"]["x"]) < 1.5 and abs(pos[2] - sp["arrive"]["z"]) < 1.5,
          (pos, sp["arrive"]))
    spawn_pt = s.js("(() => { const p = P.Tester.getSpawnPoint(); return p ? [p.x, p.y, p.z] : null })()")
    check("...and it is their spawn point", spawn_pt == [math.floor(sp["arrive"]["x"]), sp["arrive"]["y"], math.floor(sp["arrive"]["z"])], spawn_pt)
    for name, key in (("Tool Stand", "stand"), ("Fish Crate", "crate"), ("Shack Desk", "desk")):
        b = s.js(f"block({math.floor(sp[key]['x'])}, {sp[key]['y']}, {math.floor(sp[key]['z'])})")
        check(f"{name} is there", b.startswith("ocean:"), b)
    x, y, z = site["x"], site["y"], site["z"]
    print("deck level:")
    for row in s.js(f"plan({y}, {x - 50}, {x + 50}, {z - 50}, {z + 50})"):
        print("   ", row)
    check("the bridge reaches land", site.get("bridge", 0) >= 1, site.get("bridge"))

    # ------------------------------------------------------------------ 3. the yard by the bridge
    yard = PLAN.YARD
    first = site.get("bridge", 0) + 1
    flat = tall = cols = 0
    for lz in range(-first, -first - yard["deep"], -1):
        for lx in range(-yard["half"], yard["half"] + 1):
            wx, wy, wz = at(site, lx, 0, lz)
            cols += 1
            col = s.js(f"[block({wx}, {wy}, {wz}), block({wx}, {wy + 1}, {wz}), block({wx}, {wy + 2}, {wz}), block({wx}, {wy + 3}, {wz})]")
            if col[0] in ("minecraft:grass_block", "minecraft:sand", "minecraft:dirt") and all(c == "minecraft:air" for c in col[1:]):
                flat += 1
            elif any(c not in ("minecraft:air", "?") for c in col[1:]):
                tall += 1
    print(f"yard: {flat} of {cols} squares flat at the deck's height, {tall} with something standing on them; the script flattened {site.get('yard')}")
    check("the yard by the bridge was cleared and made flat (most of it)", site.get("yard", 0) >= cols // 3 and flat >= cols // 3, (flat, cols, site.get("yard")))
    landing = [at(site, lx, 0, -first) for lx in range(-2, 3)]
    ok_landing = [s.js(f"[block({a}, {b}, {c}), block({a}, {b + 1}, {c})]") for a, b, c in landing]
    check("...right where the bridge comes ashore you walk on, level with the bridge",
          sum(1 for g, up in ok_landing if g != "minecraft:air" and "water" not in g and up == "minecraft:air") >= 4, ok_landing)

    # ------------------------------------------------------------------ 4. the shack's own Boat Port
    bd = s.dump()["boat"]
    px, _, pz = at(site, PLAN.BOAT_PORT["x"], 0, PLAN.BOAT_PORT["z"])
    ports = [p for p in bd["ports"] if abs(p["x"] - px) <= 2 and abs(p["z"] - pz) <= 2]
    check("the shack has its own Boat Port on the dock", len(ports) == 1, bd["ports"])
    if ports:
        post = s.js(f"block({ports[0]['x']}, {ports[0]['y']}, {ports[0]['z']})")
        check("...with its post", post == "ocean:boat_port", post)
        boats = [q for q in bd["boats"] if q["port"] == ports[0]["id"]]
        check("...and the Old Boat waiting", len(boats) == 1 and boats[0]["type"] == "old_boat", bd["boats"])
        if boats:
            bx, by, bz = boats[0]["at"]
            over = [s.js(f"block({math.floor(bx) + dx}, {y}, {math.floor(bz) + dz})") for dx in (-1, 0, 1) for dz in (-1, 0, 1)]
            water = s.js(f"block({math.floor(bx)}, {y - 1}, {math.floor(bz)})")
            check("...in open water, not under a dock", all(o == "minecraft:air" for o in over) and "water" in water, (boats[0]["at"], over, water))

    # ------------------------------------------------------------------ 5. fishing at the end of the dock picks from the REAL biome
    end = sp["dock_end"]
    f = site["facing"]                       # 3 blocks past the dock's end, in the water, where a bobber lands
    dx, dz = [(0, 3), (-3, 0), (0, -3), (3, 0)][f]
    wx, wy, wz = end["x"] + dx, site["y"] - 1, end["z"] + dz
    s.js(f"P.Tester.teleport({{x:{wx}, y:{wy}, z:{wz}}})")
    s.wait(2)
    for line in s.script("ocean:debug", "roll rod 3000 Tester"):
        if line.startswith("= "):
            r = json.loads(line[2:])
            print("context at the dock:", r["ctx"])
            print("rolls:", r["counts"])
            check("the water past the dock is a sea biome", r["ctx"]["sea"], r["ctx"]["biome"])
            check("sea fish bite there (not only cod and salmon)", set(r["counts"]) - {"cod", "salmon"}, r["counts"])

    # ------------------------------------------------------------------ 6. someone joins later, back where Tester started
    s.js(f"spawn('Second', {sx0 + 0.5}, 120, {sz0 + 0.5}, 'Creative')")
    s.wait(8)
    pos = s.js("v3(P.Second.location)")
    check("a player who joins later is brought to the shack", abs(pos[0] - sp["arrive"]["x"]) < 1.5 and abs(pos[2] - sp["arrive"]["z"]) < 1.5,
          (pos, sp["arrive"]))
    areas = s.cmd("tickingarea list")[1]
    print("ticking areas:", areas)
    check("the search's ticking areas are all gone again", "ocean_shack" not in areas, areas)
    errs = s.ocean_errors()
    check("no content-log errors from our packs", not errs, errs[:8])

print()
fails = [n for n, ok in results if not ok]
print(f"{len(results) - len(fails)}/{len(results)} passed")
for n in fails:
    print("  FAILED:", n)
sys.exit(1 if fails else 0)
