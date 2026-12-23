"""Fishing Shack tests: the Aquarium (OceanAddon/behavior_pack/scripts/aquarium.js, tools/ocean/aquarium_gen.py,
tools/ocean/aquarium_models.py, the AQUARIUM part of tools/ocean/shack.py).

A flat world with a test sea, the shack built on it, one simulated player. Tank glass is tapped for real
(useItemInSlotOnBlock); other things go through /scriptevent ocean:debug aquarium ... (the same code).
Every number comes from the tables (aquarium_gen.py, upgrades.py), none is written here.

Usage: python tools/test_ocean_aquarium.py [server-folder] [port] [--real]

    1  the upgrade: nothing without it; it costs what the table says; the aquarium is built where the plan says
       (desk, sign, glass, water, the slide, the gap in the railing)
    2  empty: no stars, nobody comes, the sign says so
    3  a real tap on the glass holding a catch puts it in (one from your bag); you see it in the tank (a creature
       mob with the right model, inside the tank); taking it out gives it back; a full tank says no
    4  how much visitors like it: points and stars exactly as the table says (kinds, rarity, the same kind twice,
       tanks, all tanks, the slide); the sign shows the stars
    5  a grown-up visitor: comes from where the bridge meets the land, looks into tanks (at the glass, facing it),
       pays what the table says on the way out, goes; tapping a visitor
    6  a kid: climbs the ladder, goes down the slide (sliding pose, from high to low), cheers, pays a little more
    7  by the clock: visitors come by themselves up to MOST; nobody near: they go
    8  wrecked: a tank without water (its creatures go, fewer stars, a hint), a broken slide (kids skip it), the door
       blocked (visitors still come in); mending puts it all back
    9  strays are swept; /reload: the creatures stay (no doubles), visitors are gone, the money and tanks remembered
   10  the Aquarium Desk's upgrades: Bigger Tanks (more room), Sea Decorations (kelp in the tanks, more points, mended
       too), Big Signs (more visitors, more often; moved once from where the stairwell goes), Gift Shop (visitors stop
       there and pay more); levels kept on /reload
   12  the new floors (aquarium_floors.py): the Sky Gallery needs the Play Floor; the Play Floor (stairs, doorway, the
       Rainbow Tank, the rides' room left empty, a real tap on its glass, points, the Tester walks the real stairs, a
       visitor goes up, looks and pays more); the Deep Sea Room (built under water and stays dry, the window strip,
       a visitor goes down, looks into its tanks and out at the sea, pays more); the Sky Gallery (two flights up);
       wrecked (a tank, a stair, a basement window) and mended; the hooks for other scripts; /reload
   11  no content-log errors from our packs
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402
from ocean.catches import CATCHES  # noqa: E402
from ocean import shack  # noqa: E402
from ocean import aquarium_gen as G  # noqa: E402
from ocean import aquarium_models as M  # noqa: E402
from ocean import aquarium_floors as F  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
REAL = "--real" in sys.argv          # also: a COPY of the newest real world (buy the aquarium there, visitors come)
SERVER = args[0] if args else "server_animals"
PORT = int(args[1]) if len(args) > 1 else 19470
BY_KEY = {r["key"]: r for r in CATCHES}
INDEX = {r["key"]: i for i, r in enumerate(CATCHES)}
UP = {u["key"]: u for u in UPGRADES}
A, LIKE, STARS, HOLDS = G.A, G.LIKE, G.STARS, G.HOLDS
TANKS = [t["key"] for t in shack.AQ_TANKS]           # (the ground floor's tanks)
TANK_FLOOR = {t["key"]: t["floor"] for t in shack.AQUARIUM_SPOTS["tanks"]}
FISH = G.fish_numbers()
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def dbg(s, cmd, player="Tester"):
    for line in s.script("ocean:debug", f"{cmd} {player}", timeout=30):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def expect(tanks, slide=True):
    """The points and stars the table gives for {tank: [catch keys]} (all tanks working)."""
    kinds, pts, filled, n = {}, 0.0, 0, 0
    for t in TANKS:
        keys = tanks.get(t, [])
        if keys:
            filled += 1
        for k in keys:
            seen = kinds.get(k, 0)
            pts += LIKE["RARITY"][BY_KEY[k]["rarity"]] * (LIKE["SAME"] if seen else 1)
            kinds[k] = seen + 1
            n += 1
    if n:
        pts += len(kinds) * LIKE["KIND"] + filled * LIKE["TANK"] + (LIKE["ALL_TANKS"] if filled == len(TANKS) else 0)
        pts += LIKE["SLIDE"] if slide else 0
    pts = round(pts * 10) / 10
    return pts, (sum(1 for x in STARS if pts >= x) if n else 0)


def star_text(n):
    return "§6" + "★" * n + "§8" + "★" * (5 - n)


def yaw_diff(a, b):
    return abs(((a - b) + 540) % 360 - 180)


t_start = time.time()
REAL_ONLY = "--real-only" in sys.argv     # just the real copy (the test sea's long suite is skipped)
if REAL_ONLY:
    REAL = False
    t_start = time.time()


def _real_only():
    real_suite()
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s (real copy only)")
    for n in bad:
        print("  FAILED:", n)
    sys.exit(1 if bad else 0)


def real_suite():
    """A COPY of the newest real world: buy the aquarium there; it must land whole (water in the tanks, the slide,
    a way in on foot from the land), and visitors must come, look, slide and pay."""
    from ocean_real_copy import RealCopy, newest_world
    src = newest_world()
    print()
    print("real world copy of:", src, flush=True)
    with RealCopy(src, server=SERVER, port=PORT) as s:
        s.cmd("scriptevent ocean:shack auto off")
        d = s.dump(player="")
        site = d["shack"]["site"]
        if not check("real copy: it has a shack", site and site.get("built"), site):
            return
        print("upgrades:", d["state"]["upgrades"], "money:", d["state"]["money"], "facing:", site["facing"])
        sp = d["shack"]["spots"]["arrive"]
        s.cmd(f"tickingarea add circle {int(sp['x'])} 0 {int(sp['z'])} 4 aqcopy")
        s.wait(10)
        s.js(f"spawn('Tester', {sp['x']}, {sp['y']}, {sp['z']}, 'Creative')")
        s.wait(4)
        W = dbg(s, "aquarium where")
        m = W["mid"]
        s.cmd(f"tickingarea add circle {int(m['x'])} 0 {int(m['z'])} 3 aqcopy2")
        s.wait(6)
        s.js(f"(P.Tester.teleport({{x:{m['x']}, y:{m['y'] + 6}, z:{m['z']}}}), 1)")
        before = s.js("(() => { const o = {}; " + "".join(
            f"const b{i} = ow.getBlock({{x:{p['x']}, y:{p['y'] - 1}, z:{p['z']}}})?.typeId; o[b{i}] = (o[b{i}] ?? 0) + 1; "
            for i, p in enumerate([W["inside"], W["desk"], W["slide"]["foot"], W["slide"]["out"]])) + "return o; })()")
        print("under the aquarium before (deck level - 1):", before)
        s.cmd(f"scriptevent ocean:money {UP['aquarium']['prices'][0]} Tester")
        had = d["state"]["upgrades"].get("aquarium", 0)
        bought = dbg(s, "buy aquarium") if not had else "had it"
        s.wait(12)
        dbg(s, "aquarium look")
        r = s.dump()["aquarium"]
        mended = None
        if had and not r["slideOk"]:
            # the family's own aquarium with its slide broken in play (2026-12-18: its smooth slide's blocks were gone,
            # and the landing mat, washed away by a broken tank wall): do what the desk's hint says - mend it
            print("NOTE: the slide in this world is broken; mending the aquarium as the Aquarium Desk tells you to", flush=True)
            mended = dbg(s, "aquarium mend")
            s.wait(20)
            dbg(s, "aquarium look")
            r = s.dump()["aquarium"]
        check("real copy: the aquarium is bought and built (or mended): desk, water in every tank, the slide works",
              r["has"] and s.js("block({x}, {y}, {z})".format(**W["desk"])) == M.DESK_ID and all(r["tankOk"].get(k) for k in TANKS) and r["slideOk"],
              (bought, mended, r["has"], r["tankOk"], r["slideOk"]))
        dbg(s, "aquarium set EVERY " + ";".join(["600,600"] * 5))
        dbg(s, "aquarium next 600")
        dbg(s, "aquarium set VIEW 1.5,1.5")
        dbg(s, "aquarium set SLIDES 1,1")
        r = s.dump()["aquarium"]
        print("in the tanks there already:", {k: len(x) for k, x in r["tanks"].items() if x}, "visitors:", len(r["visitors"]), flush=True)
        for q in r["visitors"]:                       # (the family's aquarium may have visitors of its own: let them go)
            dbg(s, f"aquarium wait {q['no']} 600")
        t0 = time.time()
        while s.dump()["aquarium"]["visitors"] and time.time() - t0 < 90:
            s.wait(1)
        for t, k in (("big", "cod"), ("big", "salmon"), ("coral", "clownfish"), ("window", "octopus")):
            dbg(s, f"aquarium put {t} {k}")
        s.js(f"(P.Tester.teleport({{x:{W['inside']['x'] + 0.5}, y:{W['inside']['y']}, z:{W['inside']['z'] + 0.5}}}), 1)")
        s.wait(3)
        r = s.dump()["aquarium"]
        per = {k: sum(1 for x in r["shows"] if (x["tag"] or "").startswith(k + ":")) for k in TANKS}
        check("real copy: you see the creatures in the tanks (as many as each tank holds)", all(per[k] == len(r["tanks"][k]) for k in TANKS) and sum(per.values()) >= 4,
              (per, {k: len(r["tanks"][k]) for k in TANKS}))
        m0 = s.dump()["state"]["money"]
        va = dbg(s, "aquarium visitor adult")
        vk = dbg(s, "aquarium visitor kid")
        mine = {va and va.get("no"), vk and vk.get("no")}
        s.wait(0.5)
        r = s.dump()["aquarium"]
        ours = [q for q in r["visitors"] if q["no"] in mine]
        check("real copy: visitors walk in from the land (there is a way in on foot)", len(ours) == 2 and all(q["walking"] and q["state"] == "coming" for q in ours),
              (va, vk, ours))
        poses, paid, extra = set(), {}, {}
        t0 = time.time()
        while time.time() - t0 < 150:
            r = s.dump()["aquarium"]
            for q in r["visitors"]:
                if q["no"] in mine:
                    poses.add(q["pose"])
                    if q["paid"] is not None:
                        paid[q["no"]] = q["paid"]
                        extra[q["no"]] = (q["gift"] or 0) + (q["floorPay"] or 0)
            if not any(q["no"] in mine for q in r["visitors"]):
                break
            s.wait(0.3)
        stars = r["score"]["stars"]
        want = 2 * A["PAY"][stars - 1] + A["KID_TIP"] + sum(extra.values())
        check("real copy: they look, the kid slides, both pay and go", M.POSES["slide"] in poses and not any(q["no"] in mine for q in r["visitors"])
              and sum(paid.values()) == want, (poses, paid, want))
        # the new floors on the family's real aquarium: the Play Floor and the Deep Sea Room
        s.cmd("scriptevent ocean:money 20000 Tester")
        s.wait(0.5)
        up0 = s.dump()["aquarium"]["up"]
        print("aquarium upgrades there:", up0, flush=True)
        b2 = dbg(s, "aquarium buy floor2")
        s.wait(10)
        bb = dbg(s, "aquarium buy basement")
        s.wait(14)
        dbg(s, "aquarium look")
        r = s.dump()["aquarium"]
        W = dbg(s, "aquarium where")
        # (a world that owns a floor already says so instead of selling it again: that is right too)
        sold = lambda say, key: say is None or (up0.get(key, 0) >= 1 and "already" in str(say))  # noqa: E731
        check("real copy: the Play Floor and the Deep Sea Room are bought (or were already) and built: their tanks full, the stairs whole",
              sold(b2, "floor2") and sold(bb, "basement") and r["floors"]["floor2"] and r["floors"]["basement"]
              and all(r["tankOk"].get(k) for k in ("rainbow", "abyss", "glow")) and r["stairsOk"].get("ground") and r["stairsOk"].get("basement")
              and all(r["tankOk"].get(k) for k in TANKS) and r["slideOk"], (b2, bb, r["floors"], r["tankOk"], r["stairsOk"]))
        under = s.js("(() => { const o = {}; for (const w of %s) { const t = ow.getBlock(w)?.typeId; o[t] = (o[t] ?? 0) + 1; } return o; })()"
                     % json.dumps([{"x": w["x"], "y": w["y"], "z": w["z"]} for w in W["windows"]]))
        print("Deep Sea Room window squares hold:", under, flush=True)
        check("real copy: the Deep Sea Room is dry where visitors stand", set(under) == {"minecraft:air"}, under)
        s.wait(5)
        in_tank = {(x, y, z) for t_ in F.FLOOR_TANKS if t_["floor"] == "basement" for x in range(t_["water"][0], t_["water"][1] + 1)
                   for z in range(t_["water"][2], t_["water"][3] + 1) for y in (-5, -4, -3)}
        wet = []
        for y in range(-5, 0):
            for box in (f"{shack.AX0 + 1},{shack.AX1 - 1} {y},{y} {shack.AZ0 + 1},{shack.AZ1 - 1}", f"-10,-8 {y},{y} 18,22"):
                for k, b in (dbg(s, f"aquarium blocks {box}") or {}).items():
                    p = tuple(map(int, k.split(",")))
                    if "water" in b and p not in in_tank:
                        wet.append(p)
        check("real copy: no sea water in the Deep Sea Room or down its stairs (kelp there holds water: dug out through glass)", not wet, wet[:12])
        for t, k in (("rainbow", "cod"), ("abyss", "salmon"), ("glow", "clownfish")):
            dbg(s, f"aquarium put {t} {k}")
        s.wait(2)
        for q in s.dump()["aquarium"]["visitors"]:
            dbg(s, f"aquarium wait {q['no']} 600")
        dbg(s, "aquarium next 600")
        v1 = dbg(s, "aquarium visitor adult floor2")
        v2 = dbg(s, "aquarium visitor adult basement")
        mine = {v1 and v1.get("no"), v2 and v2.get("no")}
        ys, floors_seen, paid, trail = {}, set(), {}, {}
        t0 = time.time()
        while time.time() - t0 < 200:
            r = s.dump()["aquarium"]
            for q in r["visitors"]:
                if q["no"] not in mine:
                    continue
                if q["at"]:
                    ys.setdefault(q["no"], []).append(q["at"][1])
                if q["state"] == "view" and q["spot"]:
                    floors_seen.add(q["spot"].split(":")[0])
                if q["paid"] is not None:
                    paid[q["no"]] = q["paid"]
                row = (q["step"], q["state"], q["floor"], round(q["at"][1]) if q["at"] else None)
                tr = trail.setdefault(q["no"], [])
                if not tr or tr[-1] != row:
                    tr.append(row)
            if not any(q["no"] in mine for q in r["visitors"]):
                break
            s.wait(0.3)
        site_y = s.dump(player="")["shack"]["site"]["y"]
        ok = check("real copy: one visitor goes up to the Play Floor, one down to the Deep Sea Room; both look and pay",
                   {"floor2", "basement"} <= floors_seen and len(paid) == 2 and all(paid.values())
                   and max(ys.get(v1["no"], [0])) > site_y + F.FLOORS["floor2"]["y"] - 0.1 and min(ys.get(v2["no"], [999])) < site_y + F.FLOORS["basement"]["y"] + 0.1,
                   (floors_seen, paid, v1, v2))
        if not ok:
            for no, tr in trail.items():
                print(f"  visitor {no}:", tr[:40], flush=True)
        errs = s.ocean_errors()
        check("real copy: no content-log errors from our packs", not errs, errs[:6])


if REAL_ONLY:
    _real_only()

with OceanServer(server=SERVER, port=PORT) as s:
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("gamerule domobspawning false")
    x, y, z = s.sea(size=80)
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(5)
    built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
    s.wait(2)
    d = s.dump()
    site = d["shack"]["site"]
    check("setup: the shack is built on the test sea", site and site.get("built"), built)
    s.cmd(f"scriptevent ocean:money {UP['aquarium']['prices'][0] + 500} Tester")

    def world(lx, ly, lz):                 # the shack faces east (3): local (x, z) -> world (+z, -x)
        return (site["x"] + lz, site["y"] + ly, site["z"] - lx)

    def aq():
        return s.dump()["aquarium"]

    def money():
        return s.dump()["state"]["money"]

    def wait_for(test, seconds, every=0.5):
        t0 = time.time()
        r = aq()
        while not test(r):
            if time.time() - t0 > seconds:
                return False, r
            s.wait(every)
            r = aq()
        return True, r

    def count(item):
        return s.js(f"count(P.Tester, '{item}')")

    def hold(item):
        r = s.js(f"hold(P.Tester, '{item}')")
        s.wait(0.15)
        return r

    def go(p):
        s.js(f"(P.Tester.teleport({{x:{p['x'] + 0.5}, y:{p['y']}, z:{p['z'] + 0.5}}}), 1)")
        s.wait(0.4)

    def tap(p):
        s.js(f"(tap(P.Tester, {p['x']}, {p['y']}, {p['z']}), 1)")
        s.wait(0.3)
        s.js("(P.Tester.stopInteracting(), P.Tester.stopUsingItem(), 1)")
        s.wait(0.35)

    def blk(p):
        return s.js(f"block({p[0]}, {p[1]}, {p[2]})")

    def holds():
        return aq()["tanks"]

    # ------------------------------------------------------------------ 1. the upgrade
    r = aq()
    check("no upgrade: no aquarium, nobody comes", not r["has"] and dbg(s, "aquarium visitor")["why"] == "no aquarium", r and r.get("has"))
    desk_at = world(*shack.AQUARIUM_SPOTS["desk"])
    check("...and nothing is built there yet", blk(desk_at) in ("minecraft:air", "minecraft:water"), blk(desk_at))
    m0 = money()
    bought = dbg(s, "buy aquarium")
    ok, _ = wait_for(lambda q: q["has"], 10)
    s.wait(8)                                              # (it is built a few boxes a tick)
    check("the Aquarium costs what the table says", ok and m0 - money() == UP["aquarium"]["prices"][0], (bought, m0, money()))
    dbg(s, "aquarium set EVERY " + ";".join(["600,600"] * 5))   # (no visitors by the clock unless a test asks)
    dbg(s, "aquarium next 600")
    W = dbg(s, "aquarium where")
    check("it is built: the Aquarium Desk and the sign where the plan says", blk(desk_at) == M.DESK_ID
          and blk(world(*shack.AQUARIUM_SPOTS["sign"])).endswith("wall_sign"), (blk(desk_at), W["desk"]))
    tank_ok = True
    for t in shack.AQ_TANKS:
        x0, x1, z0, z1 = t["water"]
        for lx in (x0, x1):
            for lz in (z0, z1):
                tank_ok &= blk(world(lx, 2, lz)) == "minecraft:water"
        g = W["tanks"][t["key"]]["glass"]
        tank_ok &= blk((g["x"], g["y"], g["z"])) == "minecraft:glass"
    check("...three tanks: glass in front of every place to look from, water inside", tank_ok)
    sl = W["slide"]
    check("...the kids' corner: a ladder, the slide's blocks", all(blk((p["x"], p["y"], p["z"])) == "minecraft:ladder" for p in sl["ladder"])
          and all(blk((p["x"], p["y"], p["z"])) not in ("minecraft:air", "minecraft:water") for p in sl["solid"]), sl)
    check("...a gap in the deck's railing to walk in, a doorway", blk(world(-9, 1, 15)) == "minecraft:air" and blk(world(-10, 1, 15)) == "minecraft:air"
          and blk(world(-10, 2, 15)) == "minecraft:air" and blk(world(-10, 1, 16)) != "minecraft:air")
    r = aq()
    check("...the tanks have their water and the slide works", all(r["tankOk"].get(k) for k in TANKS) and r["slideOk"], (r["tankOk"], r["slideOk"]))

    # ------------------------------------------------------------------ 2. empty
    check("empty: no stars and nobody comes", r["score"]["stars"] == 0 and dbg(s, "aquarium visitor")["why"] == "nothing to see"
          and not s.js(f"ents('{M.VISITOR_ID}')"), r["score"])
    check("...the sign says so", star_text(0) in r["sign"] and "Aquarium" in r["sign"] and G.STAR_WORDS[0] in r["sign"], r["sign"])

    # ------------------------------------------------------------------ 3. putting creatures in, taking them out
    s.js("clearInv(P.Tester)")
    s.js("give(P.Tester, 'minecraft:cod', 3, 0)")
    s.js("give(P.Tester, 'minecraft:stick', 1, 8)")
    big = W["tanks"]["big"]
    go(big["spots"][0])
    hold("minecraft:cod")
    tap(big["glass"])
    r = aq()
    check("a real tap on the glass holding a fish puts it in that tank (one from your bag)", r["tanks"]["big"] == ["cod"] and count("minecraft:cod") == 2,
          (r["tanks"], count("minecraft:cod")))
    ok, r = wait_for(lambda q: len(q["shows"]) == 1, 5)
    sh = r["shows"][0] if r["shows"] else None
    box = big["box"]
    check("...and you see it in the tank: the cod's model (as in the sea), its size, inside the water", ok and sh["props"]["kind"] == INDEX["cod"]
          and sh["props"]["style"] == FISH["cod"]["style"] and abs(sh["props"]["size"] - FISH["cod"]["size"]) < 0.01
          and box["x0"] <= sh["at"][0] <= box["x1"] and box["z0"] <= sh["at"][2] <= box["z1"] and box["y0"] <= sh["at"][1] < box["y1"], (sh, box))
    check("...it swims along the tank's long side, no further than the tank goes", sh and sh["props"]["span"] > 0
          and sh["props"]["span"] + FISH["cod"]["len"] / 2 <= (max(box["x1"] - box["x0"], box["z1"] - box["z0"])) / 2 + 0.01, sh)
    hold("minecraft:stick")
    tap(big["glass"])
    check("...a tap holding something else puts nothing in", aq()["tanks"]["big"] == ["cod"] and count("minecraft:stick") == 1)
    out = dbg(s, "aquarium take big 0")
    ok, r = wait_for(lambda q: not q["shows"], 5)
    check("taking it out: the cod is back in your bag, and gone from the tank", out == "cod" and count("minecraft:cod") == 3 and ok and r["tanks"]["big"] == [], (out, r["tanks"]))
    for i in range(HOLDS["window"]):
        dbg(s, "aquarium put window sardine")
    full = dbg(s, "aquarium put window anchovy")
    go(W["tanks"]["window"]["spots"][0])
    hold("minecraft:cod")
    tap(W["tanks"]["window"]["glass"])
    check(f"a full tank ({HOLDS['window']}) takes no more, and you keep your fish", full == "full" and aq()["tanks"]["window"] == ["sardine"] * HOLDS["window"]
          and count("minecraft:cod") == 3, aq()["tanks"])
    ok, r = wait_for(lambda q: len(q["shows"]) == HOLDS["window"], 5)
    check("...one creature you see for each one in the tank", ok, len(r["shows"]))
    dbg(s, "aquarium clear")

    # ------------------------------------------------------------------ 4. how much they like it
    cases = [
        {"big": ["cod"]},
        {"big": ["cod", "cod", "salmon"]},
        {"big": ["cod", "salmon"], "coral": ["clownfish"]},
        {"big": ["cod", "salmon", "tropical_fish"], "coral": ["clownfish", "pufferfish"], "window": ["octopus"]},
    ]
    rare = max(CATCHES, key=lambda r: r["rarity"])
    cases.append({"big": ["cod", "salmon", rare["key"]], "coral": ["clownfish", "pufferfish"], "window": ["octopus", "seahorse"]})
    all_ok, seen = True, []
    for case in cases:
        dbg(s, "aquarium clear")
        for t, keys in case.items():
            for k in keys:
                dbg(s, f"aquarium put {t} {k}")
        sc = dbg(s, "aquarium score")
        pts, stars = expect(case)
        seen.append((pts, stars, sc["points"], sc["stars"]))
        all_ok &= abs(sc["points"] - pts) < 0.01 and sc["stars"] == stars
    check("points and stars exactly as the table says (kinds, rarity, the same kind twice, tanks, every tank, the slide)", all_ok, seen)
    check("...more and rarer creatures: more stars", seen[0][1] < seen[-1][1] and seen[-1][1] >= 3, seen)
    s.wait(1.5)
    r = aq()
    check("...the sign shows the stars", star_text(r["score"]["stars"]) in r["sign"] and G.STAR_WORDS[r["score"]["stars"]] in r["sign"], r["sign"])
    desk = dbg(s, "aquarium desk")
    check("...and the Aquarium Desk: the stars, what a visitor pays, what would make it better", desk and "To make it better" in desk
          and str(A["PAY"][r["score"]["stars"] - 1]) in desk, desk)
    stars = r["score"]["stars"]

    # ------------------------------------------------------------------ 5. a grown-up visitor
    dbg(s, "aquarium set VIEW 1.5,1.5")
    go(W["inside"])
    arr = W["arrival"]
    m0 = money()
    v = dbg(s, "aquarium visitor adult")
    s.wait(0.5)
    r = aq()
    q = r["visitors"][0] if r["visitors"] else None
    check("a visitor appears where the bridge meets the land, walking", v and v["ok"] and not v["kid"] and q and q["walking"] and q["pose"] == M.POSES["walk"]
          and math.hypot(q["at"][0] - arr["x"] - 0.5, q["at"][2] - arr["z"] - 0.5) < 4, (v, q, arr))
    check("...grown-ups look like grown-ups", q and q["look"] in M.GROWN_UPS, q)
    ok, r = wait_for(lambda c: c["visitors"] and c["visitors"][0]["state"] == "view", 60, every=0.3)
    s.wait(0.3)                                          # (a mob's new pose is seen from the next tick)
    r = aq()
    q = r["visitors"][0] if r["visitors"] else None
    spot = None
    if q:
        t = W["tanks"][q["seen"][-1]]
        spot = next((p for p in t["spots"] if math.hypot(p["x"] + 0.5 - q["at"][0], p["z"] + 0.5 - q["at"][2]) < 0.05), None)
    check("...walks in and stands at a tank's glass, looking into it", ok and spot and yaw_diff(q["yaw"], spot["yaw"]) < 2
          and q["pose"] in (M.POSES["look"], M.POSES["point"]), (q, spot))
    check("...and says what they see", q and q["tag"] and ("!" in q["tag"] or "." in q["tag"] or "?" in q["tag"]), q and q["tag"])
    talk = dbg(s, f"aquarium talk {q['no']}") if q else None
    eid = s.js(f"ents('{M.VISITOR_ID}')")[0][0]
    vx, vy, vz = s.js(f"ents('{M.VISITOR_ID}')")[0][1:]
    s.js(f"(P.Tester.teleport({{x:{vx + 1.2}, y:{vy}, z:{vz}}}), 1)")
    s.wait(0.4)
    s.js(f"(P.Tester.interactWithEntity(E('{eid}')), 1)")
    s.wait(0.6)
    check("tapping a visitor: they tell you how many stars they give it", talk == stars and aq()["visitors"], talk)
    ok, r = wait_for(lambda c: c["visitors"] and c["visitors"][0]["state"] == "leaving", 60, every=0.3)
    q = r["visitors"][0] if r["visitors"] else None
    want = A["PAY"][stars - 1]
    check(f"...looks into {A['VIEWS'][0]}-{A['VIEWS'][1]} tanks (as many as have creatures), then pays on the way out: {want} for {stars} stars",
          ok and q["paid"] == want and money() - m0 == want and A["VIEWS"][0] <= len(q["seen"]) <= A["VIEWS"][1], (q, money() - m0))
    check("...and says goodbye with the stars", q and star_text(stars) in (q["tag"] or ""), q and q["tag"])
    ok, r = wait_for(lambda c: not c["visitors"], 60)
    check("...walks back to the land and is gone; the aquarium counts them", ok and not s.js(f"ents('{M.VISITOR_ID}')")
          and r["stats"]["visitors"] == 1 and r["stats"]["earned"] == want, r["stats"])

    # ------------------------------------------------------------------ 6. a kid and the slide
    dbg(s, "aquarium set SLIDES 1,1")
    m0 = money()
    v = dbg(s, "aquarium visitor kid")
    # (the kids' rides take the slide over: their step is "ride_slide", rides.js)
    check("a kid visitor: one go on the slide in the plan", v and v["kid"] and v["steps"].count("slide") + v["steps"].count("ride_slide") == 1, v)
    poses, top, low, at_top = set(), -999, 999, None
    t0 = time.time()
    while time.time() - t0 < 90:
        r = aq()
        q = r["visitors"][0] if r["visitors"] else None
        if not q:
            break
        poses.add(q["pose"])
        if q["pose"] == M.POSES["slide"] and q["at"]:
            top, low = max(top, q["at"][1]), min(low, q["at"][1])
        if q["pose"] == M.POSES["climb"] and q["at"]:
            at_top = max(at_top or -999, q["at"][1])
        if q["slid"] and q["state"] in ("leaving",):
            break
        s.wait(0.15)
    check("...the kid looks like a kid", q and q["look"] in M.KIDS, q)
    check("...climbs the ladder (climbing pose, going up)", M.POSES["climb"] in poses and at_top is not None and at_top > site["y"] + 1.2, (poses, at_top))
    check("...goes down the slide sitting (the sliding pose, from high to low)", M.POSES["slide"] in poses and top - low > 0.8, (poses, top, low))
    check("...lands and cheers", M.POSES["happy"] in poses and q and q["slid"] == 1, (poses, q))
    ok, r = wait_for(lambda c: c["visitors"] and c["visitors"][0]["paid"] is not None or not c["visitors"], 60, every=0.3)
    want = A["PAY"][stars - 1] + A["KID_TIP"]
    check(f"...and pays a little more for the slide: {want}", money() - m0 == want, money() - m0)
    ok, r = wait_for(lambda c: not c["visitors"], 60)

    # ------------------------------------------------------------------ 7. by the clock
    dbg(s, "aquarium set EVERY " + ";".join(["1,1"] * 5))
    dbg(s, "aquarium set VIEW 20,20")
    dbg(s, "aquarium next 0")
    most = A["MOST"][stars - 1]
    ok, r = wait_for(lambda c: len([q for q in c["visitors"] if q["state"] != "leaving"]) >= most, 30)
    s.wait(4)
    r = aq()
    here = [q for q in r["visitors"] if q["state"] != "leaving"]
    check(f"visitors come by themselves while you are near, {most} at most for {stars} stars", ok and len(here) == most, [(q["no"], q["state"]) for q in r["visitors"]])
    ok, r = wait_for(lambda c: sum(1 for q in c["visitors"] if q["state"] == "view") >= 2, 60)
    spots = [q["spot"] for q in r["visitors"] if q["state"] == "view"]
    check("...each looking from their own place", ok and len(spots) == len(set(spots)), spots)
    dbg(s, "aquarium set NEAR 0.5")
    dbg(s, "aquarium set AWAY 3")
    ok, r = wait_for(lambda c: not c["visitors"], 15)
    check("nobody near: the visitors go, and no more come", ok and not s.js(f"ents('{M.VISITOR_ID}')"), r["visitors"])
    s.wait(3)
    check("...still none", not aq()["visitors"])
    dbg(s, f"aquarium set NEAR {A['NEAR']}")
    dbg(s, f"aquarium set AWAY {A['AWAY']}")
    dbg(s, "aquarium set EVERY " + ";".join(["600,600"] * 5))
    dbg(s, "aquarium set VIEW 1.5,1.5")
    dbg(s, "aquarium next 600")
    s.cmd("scriptevent ocean:aquarium visitor adult Tester")
    s.wait(1)
    r = aq()
    check("the grown-ups' cheat /scriptevent ocean:aquarium visitor: a visitor walks up", len(r["visitors"]) == 1 and not r["visitors"][0]["kid"], r["visitors"])
    wait_for(lambda c: not c["visitors"], 60)

    # ------------------------------------------------------------------ 8. wrecked, and mended
    before = aq()
    win = W["tanks"]["window"]["box"]
    s.cmd(f"fill {win['x0']} {win['y0']} {win['z0']} {win['x1'] - 1} {win['y1'] - 1} {win['z1'] - 1} air")
    dbg(s, "aquarium look")
    ok, r = wait_for(lambda c: not any(sh["tag"].startswith("window:") for sh in c["shows"]), 6)
    check("a tank that loses its water: its creatures are not shown", r["tankOk"]["window"] is False and ok, (r["tankOk"], len(r["shows"])))
    keep = {k: v for k, v in r["tanks"].items() if k != "window"}
    pts, st = expect(keep)
    check("...they don't count (fewer points), they are still yours, and the desk says what is wrong", abs(r["score"]["points"] - pts) < 0.01
          and r["score"]["points"] < before["score"]["points"] and r["tanks"]["window"] == before["tanks"]["window"]
          and any("lost its water" in h for h in r["score"]["hints"]), (r["score"], pts))
    sv = dbg(s, "aquarium put window cod")
    check("...and nothing can go in it", sv == "dry")
    sp = sl["solid"][0]
    s.cmd(f"setblock {sp['x']} {sp['y']} {sp['z']} air")
    dbg(s, "aquarium look")
    r = aq()
    check("a broken slide: it doesn't count, and kids don't use it", r["slideOk"] is False and any("slide" in h for h in r["score"]["hints"]), r["slideOk"])
    v = dbg(s, "aquarium visitor kid")
    poses = set()
    t0 = time.time()
    while time.time() - t0 < 60:
        r = aq()
        if not r["visitors"]:
            break
        poses.add(r["visitors"][0]["pose"])
        if r["visitors"][0]["state"] == "leaving":
            break
        s.wait(0.3)
    check("...the kid looks at the tanks and leaves, no sliding", M.POSES["climb"] not in poses and M.POSES["slide"] not in poses
          and r["visitors"] and r["visitors"][0]["slid"] == 0, poses)
    wait_for(lambda c: not c["visitors"], 60)
    n0 = aq()["stats"]["visitors"]
    door = [world(-10, 1, 15), world(-10, 2, 15)]
    for p in door:
        s.cmd(f"setblock {p[0]} {p[1]} {p[2]} spruce_planks")
    v = dbg(s, "aquarium visitor adult")
    s.wait(1)
    r = aq()
    q = r["visitors"][0] if r["visitors"] else None
    ok, r = wait_for(lambda c: c["visitors"] and c["visitors"][0]["state"] in ("view", "leaving"), 30, every=0.3)
    check("the doorway blocked: a visitor still gets in (they just appear inside) and looks", v and v["ok"] and ok, (v, q))
    ok, r = wait_for(lambda c: not c["visitors"], 60)
    check("...and leaves (paying), with no way out on foot", ok and r["stats"]["visitors"] == n0 + 1, r["stats"])
    m = dbg(s, "aquarium mend")
    s.wait(10)
    dbg(s, "aquarium look")
    ok, r = wait_for(lambda c: len(c["shows"]) == sum(len(v) for v in c["tanks"].values()), 8)
    check("mending: water, slide and doorway back as built, and the creatures back in the window tank", m and r["tankOk"]["window"] and r["slideOk"] and ok
          and blk(door[0]) == "minecraft:air" and abs(r["score"]["points"] - before["score"]["points"]) < 0.01, (r["tankOk"], r["slideOk"], len(r["shows"])))

    # ------------------------------------------------------------------ 9. strays, /reload
    ax, ay, az = W["inside"]["x"] + 0.5, W["inside"]["y"], W["inside"]["z"] + 0.5
    s.js(f"spawnAt('{M.VISITOR_ID}', {ax}, {ay}, {az})")
    s.js(f"spawnAt('{M.TANK_FISH_ID}', {ax}, {ay + 1}, {az})")
    s.wait(7)
    check("a visitor and a tank creature nobody knows about are taken away", not s.js(f"ents('{M.VISITOR_ID}')")
          and len(aq()["shows"]) == sum(len(v) for v in aq()["tanks"].values()))
    dbg(s, "aquarium visitor adult")
    s.wait(1)
    before = aq()
    s.cmd("reload")
    s.wait(9)
    r = aq()
    tags = [sh["tag"] for sh in r["shows"]]
    check("/reload: the tanks are remembered and you see each creature once (no doubles)", before["visitors"] and r["tanks"] == before["tanks"]
          and len(tags) == len(set(tags)) == sum(len(v) for v in r["tanks"].values()), (len(tags), len(set(tags))))
    # (new visitors may already be on their way in: after a reload they come again as usual)
    olds = [q for q in r["visitors"] if q["state"] != "coming"]
    check("...the visitors who were there are gone (only new ones walking in); what they paid is remembered", not olds
          and len(s.js(f"ents('{M.VISITOR_ID}')")) == len(r["visitors"]) and r["stats"] == before["stats"], (r["visitors"], r["stats"]))

    # ------------------------------------------------------------------ 10. the aquarium's own upgrades
    AU = {u["key"]: u for u in G.AQ_UPGRADES}
    ins = W["inside"]
    if not s.js("P.Tester ? 1 : 0"):                      # (the simulated player is gone after the /reload)
        s.js(f"spawn('Tester', {ins['x'] + 0.5}, {ins['y']}, {ins['z'] + 0.5})")
        s.wait(3)
    dbg(s, "aquarium set EVERY " + ";".join(["600,600"] * 5))   # (the /reload put the table's numbers back)
    dbg(s, "aquarium set VIEW 1.5,1.5")
    dbg(s, "aquarium next 600")
    for q in aq()["visitors"]:
        dbg(s, f"aquarium wait {q['no']} 60")
    wait_for(lambda c: not c["visitors"], 60)
    dbg(s, "aquarium clear")
    s.cmd("scriptevent ocean:money 20000 Tester")
    s.wait(0.5)
    r = aq()
    check("no aquarium upgrades yet: the tanks hold what the table says", r["up"] == {} and r["room"] == HOLDS and r["gift"] == 0, (r["up"], r["room"]))
    m0 = money()
    say = dbg(s, "aquarium buy tanks")
    r = aq()
    room1 = {k: HOLDS[k] + G.MORE_ROOM[k] for k in HOLDS}
    check("Bigger Tanks: costs what the table says, every tank holds more", say is None and m0 - money() == AU["tanks"]["prices"][0]
          and r["room"] == room1, (say, m0 - money(), r["room"]))
    got = [dbg(s, "aquarium put window sardine") for _ in range(room1["window"])]
    extra = dbg(s, "aquarium put window sardine")
    ok, r = wait_for(lambda q: len(q["shows"]) == room1["window"], 6)
    check(f"...the Window Tank takes {room1['window']} now (then it is full), and you see them all", got == ["in"] * room1["window"] and extra == "full" and ok,
          (got, extra, len(r["shows"])))
    for _ in AU["tanks"]["prices"][1:]:
        dbg(s, "aquarium buy tanks")
    m1 = money()
    more = dbg(s, "aquarium buy tanks")
    r = aq()
    n = len(AU["tanks"]["prices"])
    check(f"...{n} levels, then it is as good as it gets (no money taken)", r["up"].get("tanks") == n and "as good as it gets" in (more or "") and money() == m1
          and r["room"] == {k: HOLDS[k] + n * G.MORE_ROOM[k] for k in HOLDS}, (r["up"], more, r["room"]))
    for t_, k in (("big", "cod"), ("big", "salmon"), ("coral", "clownfish")):
        dbg(s, f"aquarium put {t_} {k}")
    r = aq()
    pts0 = r["score"]["points"]
    m0 = money()
    say = dbg(s, "aquarium buy decor")
    s.wait(6)
    dbg(s, "aquarium look")
    r = aq()
    kelp = world(-21, 1, 16)
    check("Sea Decorations: kelp grows in the tanks, they keep their water, visitors like it more", say is None and m0 - money() == AU["decor"]["prices"][0]
          and blk(kelp) == "minecraft:kelp" and blk(world(-20, 1, 17)) == "minecraft:seagrass" and all(r["tankOk"].get(k) for k in TANKS)
          and abs(r["score"]["points"] - (pts0 + G.DECOR_POINTS)) < 0.01, (blk(kelp), r["tankOk"], pts0, r["score"]["points"]))
    s.cmd(f"setblock {kelp[0]} {kelp[1] + 1} {kelp[2]} air")
    s.cmd(f"setblock {kelp[0]} {kelp[1]} {kelp[2]} air")
    dbg(s, "aquarium mend")
    s.wait(10)
    check("...mending the aquarium puts the decorations back too", blk(kelp) == "minecraft:kelp", blk(kelp))
    stars = aq()["score"]["stars"]
    say = dbg(s, "aquarium buy sign")
    s.wait(4)
    r = aq()
    sign_at = [world(b[1], b[2], b[3]) for b in shack.AQ_SIGN]
    check("Big Signs: on the wall by the deck; more visitors at once, and more often", say is None
          and all(blk(p).endswith("wall_sign") for p in sign_at)
          and r["most"] == A["MOST"][stars - 1] + G.SIGN["more"] and r["every"] and abs(r["every"][0] - 600 * G.SIGN["faster"]) < 0.01,
          (say, r["most"], r["every"]))
    # a world from before the floors had its Big Signs where the stairwell goes now: they move, once
    old_at = [world(*p) for p in shack.AQ_SIGN_OLD]
    for p in sign_at:
        s.cmd(f"setblock {p[0]} {p[1]} {p[2]} air")
    for p in old_at:
        s.cmd(f"setblock {p[0]} {p[1]} {p[2]} spruce_wall_sign [\"facing_direction\"=2]")
    s.wait(0.5)
    set_up = all(blk(p).endswith("wall_sign") for p in old_at)
    dbg(s, "aquarium unmove")
    s.wait(3)
    r = aq()
    check("Big Signs bought before the floors came: taken from where the stairwell goes and put up in their new place, once",
          set_up and all(blk(p) == "minecraft:air" for p in old_at) and all(blk(p).endswith("wall_sign") for p in sign_at)
          and r["signsMoved"]["flag"] == 1, (set_up, [blk(p) for p in old_at], [blk(p) for p in sign_at], r["signsMoved"]))
    say = dbg(s, "aquarium buy gift")
    s.wait(4)
    r = aq()
    gift_at = W["gift"]["block"]
    check("Gift Shop: a barrel of toys and its sign by the slide", say is None and blk((gift_at["x"], gift_at["y"], gift_at["z"])) == "minecraft:barrel"
          and r["gift"] == G.GIFT[0], (say, blk((gift_at["x"], gift_at["y"], gift_at["z"])), r["gift"]))
    go(W["inside"])
    m0 = money()
    v = dbg(s, "aquarium visitor adult")
    check("...visitors plan a stop at the Gift Shop before they go home", v and v["ok"] and v["steps"][-2:] == ["shop", "leave"], v)
    stand = W["gift"]["stand"]
    saw_shop = False
    t0 = time.time()
    while time.time() - t0 < 90:
        r = aq()
        q = r["visitors"][0] if r["visitors"] else None
        if not q:
            break
        if q["state"] == "shop" and q["at"] and math.hypot(q["at"][0] - stand["x"] - 0.5, q["at"][2] - stand["z"] - 0.5) < 0.1:
            saw_shop = True
        if q["paid"] is not None:
            break
        s.wait(0.3)
    stars = aq()["score"]["stars"]
    want = A["PAY"][stars - 1] + G.GIFT[0]
    check(f"...they stand at the Gift Shop, buy a toy, and pay {want} on the way out ({G.GIFT[0]} of it at the Gift Shop)",
          saw_shop and q and q["shopped"] and q["paid"] == want and money() - m0 == want, (saw_shop, q, money() - m0))
    wait_for(lambda c: not c["visitors"], 60)
    dbg(s, "aquarium buy gift")
    r = aq()
    check("...Gift Shop 2: they spend more there", r["gift"] == G.GIFT[1], r["gift"])
    up = r["up"]
    s.cmd("reload")
    s.wait(9)
    r = aq()
    check("/reload: the aquarium's upgrades are remembered", r["up"] == up and r["room"] == {k: HOLDS[k] + n * G.MORE_ROOM[k] for k in HOLDS}, (r["up"], up))

    # ------------------------------------------------------------------ 12. the new floors
    FA, ST = F.FLOORS, F.STAIRS
    AIRB, WATERB = "minecraft:air", "minecraft:water"
    if not s.js("P.Tester ? 1 : 0"):
        s.js(f"spawn('Tester', {ins['x'] + 0.5}, {ins['y']}, {ins['z'] + 0.5})")
        s.wait(3)
    dbg(s, "aquarium set EVERY " + ";".join(["600,600"] * 5))
    dbg(s, "aquarium set VIEW 1.5,1.5")
    dbg(s, "aquarium next 600")
    for q in aq()["visitors"]:
        dbg(s, f"aquarium wait {q['no']} 60")
    wait_for(lambda c: not c["visitors"], 60)
    s.cmd("scriptevent ocean:money 30000 Tester")
    s.wait(0.5)

    def count_in(block, a, b):
        """How many of a block are in the box between two plan corners (x, y, z)."""
        p, q = world(*a), world(*b)
        return s.js(f"countBlocks('{block}', {p[0]}, {p[1]}, {p[2]}, {q[0]}, {q[1]}, {q[2]})")

    def expect_now(c):
        """The points the tables give for what the dump says is in the tanks (the floors bought, Sea Decorations)."""
        live = [t for t in shack.AQUARIUM_SPOTS["tanks"] if c["floors"][t["floor"]]]
        kinds, pts, filled, n, shown = {}, 0.0, 0, 0, set()
        for t in live:
            keys = c["tanks"][t["key"]]
            if keys and c["tankOk"].get(t["key"]) is not False:
                filled += 1
                shown.add(t["floor"])
                for k in keys:
                    seen_ = kinds.get(k, 0)
                    pts += LIKE["RARITY"][BY_KEY[k]["rarity"]] * (LIKE["SAME"] if seen_ else 1)
                    kinds[k] = seen_ + 1
                    n += 1
        if n:
            pts += len(kinds) * LIKE["KIND"] + filled * LIKE["TANK"] + (LIKE["ALL_TANKS"] if filled == len(live) else 0)
            pts += LIKE["SLIDE"] if c["slideOk"] else 0
            pts += G.DECOR_POINTS if c["up"].get("decor") else 0
            pts += G.FLOOR_BONUS["points"] * len(shown - {"ground"})
        return round(pts * 10) / 10, len(shown - {"ground"})

    def follow(no, seconds=120):
        """Watch one visitor until they have gone: the heights they were at, where they looked from, what they said."""
        seen_, t0 = {"ys": [], "views": [], "tags": [], "states": set(), "poses": set(), "q": None}, time.time()
        while time.time() - t0 < seconds:
            c = aq()
            q = next((x for x in c["visitors"] if x["no"] == no), None)
            if not q:
                break
            seen_["q"] = q
            seen_["states"].add(q["state"])
            seen_["poses"].add(q["pose"])
            if q["at"]:
                seen_["ys"].append(q["at"][1])
            if q["state"] == "view" and not q["walking"] and not q["moving"]:
                seen_["views"].append((q["spot"], q["at"], q["yaw"], q["tag"]))
            if q["tag"]:
                seen_["tags"].append(q["tag"])
            s.wait(0.25)
        return seen_

    r = aq()
    check("no floors yet: only the ground floor, nothing built where the stairwell goes, the ground floor's windows there",
          r["floors"] == {"basement": False, "ground": True, "floor2": False, "floor3": False}
          and blk(world(-8, 1, 19)) == AIRB and blk(world(-10, 2, 18)) == "minecraft:glass", (r["floors"], blk(world(-8, 1, 19))))
    m0 = money()
    say = dbg(s, "aquarium buy floor3")
    check("the Sky Gallery needs the Play Floor first (no money taken)", "needs the Play Floor" in (say or "") and money() == m0, say)
    say = dbg(s, "aquarium buy floor2")
    s.wait(8)
    dbg(s, "aquarium look")
    W2 = dbg(s, "aquarium where")
    r = aq()
    g0, f2 = W2["floors"]["ground"], W2["floors"]["floor2"]
    up = lambda p, n: (p["x"], p["y"] + n, p["z"])
    check("Play Floor: costs what the table says; real stairs up from the ground floor, through a doorway in the aquarium's wall",
          say is None and m0 - money() == AU["floor2"]["prices"][0] and all(blk((p["x"], p["y"], p["z"])).endswith("_stairs") for p in g0["stairs"])
          and blk(up(g0["door"], 0)) == AIRB and blk(up(g0["door"], 1)) == AIRB and r["stairsOk"].get("ground") is True,
          (say, m0 - money(), [blk((p["x"], p["y"], p["z"])) for p in g0["stairs"]], r["stairsOk"]))
    rb = W2["tanks"]["rainbow"]
    check("...the Play Floor: a floor where the skylight was, its doorway, the Rainbow Tank full of water behind glass",
          r["floors"]["floor2"] and blk(up(f2["door"], 0)) == AIRB and blk(world(-15, 6, 19)) not in (AIRB, WATERB)
          and blk((rb["water"]["x"], rb["water"]["y"], rb["water"]["z"])) == WATERB and blk((rb["glass"]["x"], rb["glass"]["y"], rb["glass"]["z"])) == "minecraft:glass"
          and r["tankOk"].get("rainbow") is True, (r["tankOk"], blk(up(f2["door"], 0))))
    check("...and the ground floor still works (its tanks, the slide)", all(r["tankOk"].get(k) for k in TANKS) and r["slideOk"], (r["tankOk"], r["slideOk"]))
    free = all(count_in(AIRB, (x0, 7, z0), (x1, 8, z1)) == (x1 - x0 + 1) * (z1 - z0 + 1) * 2 for x0, x1, z0, z1 in F.RIDES_ROOM)
    check("...the room for the kids' rides on the Play Floor is left empty", free)
    # a real tap on the Rainbow Tank's glass, up there
    s.js("give(P.Tester, 'minecraft:cod', 2, 0)")
    go(rb["spots"][0])
    hold("minecraft:cod")
    tap(rb["glass"])
    ok, r = wait_for(lambda c: any(sh["tag"].startswith("rainbow:") for sh in c["shows"]), 6)
    sh = next((x for x in r["shows"] if x["tag"].startswith("rainbow:")), None)
    bx = rb["box"]
    check("a real tap on the Rainbow Tank's glass (upstairs) puts the cod in, and you see it swimming in that tank",
          r["tanks"]["rainbow"] == ["cod"] and ok and bx["x0"] <= sh["at"][0] <= bx["x1"] and bx["z0"] <= sh["at"][2] <= bx["z1"]
          and bx["y0"] <= sh["at"][1] < bx["y1"], (r["tanks"]["rainbow"], sh, bx))
    pts, shown = expect_now(r)
    check("...points: the Play Floor's tank counts, and a floor with something on show is worth more", abs(r["score"]["points"] - pts) < 0.01
          and r["score"]["onShow"] == shown == 1, (r["score"]["points"], pts, r["score"]["onShow"]))
    # the Tester walks up the real stairs and back down
    def stair_point(px, dy, pz, F0):
        c = world(int(px // 1), F0 + dy, int(pz // 1))
        return c[0] + 0.5, c[1], c[2] + 0.5

    def walk_stairs(pts_):
        for x_, y_, z_ in pts_:
            s.js(f"(P.Tester.moveToLocation({{x:{x_}, y:{y_}, z:{z_}}}), 1)")
            s.wait(1.2)
        s.js("(P.Tester.stopMoving(), 1)")
        return s.js("v3(P.Tester.location)")
    go(g0["upAt"])
    pts_up = [stair_point(*p_, FA["ground"]["y"] - 1) for p_ in ST["up"]]
    top = walk_stairs(pts_up)
    bottom = walk_stairs(list(reversed(pts_up)))
    check("you can walk up the real stairs to the Play Floor, and back down", top and abs(top[1] - f2["y"]) < 0.3 and bottom and abs(bottom[1] - g0["y"]) < 0.3,
          (top, bottom, f2["y"], g0["y"]))
    go(W["inside"])
    # a visitor who goes upstairs
    dbg(s, "aquarium set VIEW 2,2")
    m0 = money()
    v = dbg(s, "aquarium visitor adult floor2")
    stars = aq()["score"]["stars"]
    on_show = aq()["score"]["onShow"]
    seen = follow(v["no"]) if v and v["ok"] else None
    q = seen and seen["q"]
    want = A["PAY"][stars - 1] + G.GIFT[1] + G.FLOOR_BONUS["pay"] * on_show
    up_view = [x for x in (seen["views"] if seen else []) if x[0] and x[0].startswith("floor2:")]
    spot_ok = up_view and any(math.hypot(p["x"] + 0.5 - up_view[0][1][0], p["z"] + 0.5 - up_view[0][1][2]) < 0.1 and abs(p["y"] - up_view[0][1][1]) < 0.05
                              and yaw_diff(p["yaw"], up_view[0][2]) < 2 for p in rb["spots"])
    check("a visitor goes UP the stairs to the Play Floor and stands at the Rainbow Tank's glass, looking in", v and v["ok"] and v["steps"][0] == "rainbow"
          and seen and max(seen["ys"]) > f2["y"] - 0.1 and spot_ok, (v, seen and max(seen["ys"] or [0]), up_view[:1]))
    check(f"...comes back down, and pays {want} on the way out ({G.FLOOR_BONUS['pay']} more for the Play Floor)", q and q["paid"] == want
          and money() - m0 == want and min(seen["ys"][-8:]) < g0["y"] + 0.3, (q and q["paid"], money() - m0, want))
    # the Deep Sea Room
    m0 = money()
    say = dbg(s, "aquarium buy basement")
    s.wait(10)
    dbg(s, "aquarium look")
    W3 = dbg(s, "aquarium where")
    r = aq()
    bm = W3["floors"]["basement"]
    room_water = lambda: count_in(WATERB, (shack.AX0 + 1, -5, shack.AZ0 + 1), (shack.AX1 - 1, -1, shack.AZ1 - 1))
    in_tanks = sum((t["water"][1] - t["water"][0] + 1) * (t["water"][3] - t["water"][2] + 1) * 3 for t in F.FLOOR_TANKS if t["floor"] == "basement")
    dry0 = room_water()
    check("Deep Sea Room: costs what the table says; under the water, its two tanks full, glass walls on the sea, stairs down",
          say is None and m0 - money() == AU["basement"]["prices"][0] and r["tankOk"].get("abyss") is True and r["tankOk"].get("glow") is True
          and all(blk((w["glass"]["x"], w["glass"]["y"], w["glass"]["z"])) == "minecraft:glass" for w in W3["windows"])
          and all(blk((p["x"], p["y"], p["z"])).endswith("_stairs") for p in bm["stairs"]) and r["stairsOk"].get("basement") is True,
          (say, r["tankOk"], r["stairsOk"]))
    s.wait(5)
    dry1 = room_water()
    stair_water = count_in(WATERB, (-9, -5, 18), (-8, -1, 22)) + count_in("minecraft:flowing_water", (-9, -5, 18), (-8, -1, 22))
    check("...and it stays dry: no sea water in the room or down the stairs (only in its tanks)", dry0 == dry1 == in_tanks and stair_water == 0
          and count_in("minecraft:flowing_water", (shack.AX0 + 1, -5, shack.AZ0 + 1), (shack.AX1 - 1, -1, shack.AZ1 - 1)) == 0, (dry0, dry1, in_tanks, stair_water))
    st = W3["strip"]
    check("...the sea outside its long window is water (nothing buried)", s.js(f"countBlocks('{WATERB}', {st['x0']}, {st['y0']}, {st['z0']}, {st['x1']}, {st['y1']}, {st['z1']})")
          == (st["x1"] - st["x0"] + 1) * (st["y1"] - st["y0"] + 1) * (st["z1"] - st["z0"] + 1), st)
    dbg(s, "aquarium put abyss octopus")
    dbg(s, "aquarium put glow seahorse")
    s.wait(2)
    m0 = money()
    v = dbg(s, "aquarium visitor adult basement")
    sc = aq()["score"]
    seen = follow(v["no"]) if v and v["ok"] else None
    q = seen and seen["q"]
    want = A["PAY"][sc["stars"] - 1] + G.GIFT[1] + G.FLOOR_BONUS["pay"] * sc["onShow"]
    deep_views = [x for x in (seen["views"] if seen else []) if x[0] and x[0].startswith("basement:")]
    win_keys = {f"basement:{w[0]},{w[1]}" for w in F.SEA_WINDOWS}
    sea_said = [x for x in deep_views if x[0] in win_keys]
    sea_words = [w_ for w_ in G.SAYS["sea"]] + [w_.split("{name}")[0] for w_ in G.SAYS["wild"]]
    check("a visitor goes DOWN to the Deep Sea Room and looks into its tanks", v and v["ok"] and set(v["steps"][:2]) == {"abyss", "glow"}
          and seen and min(seen["ys"]) < bm["y"] + 0.1 and len([x for x in deep_views if x[0] not in win_keys]) >= 2, (v, seen and min(seen["ys"] or [0]), deep_views))
    check("...looks out of a window at the real sea and says so", sea_said and any(any(w_ in (x[3] or "") for w_ in sea_words) for x in sea_said), sea_said)
    check(f"...and pays {want} ({G.FLOOR_BONUS['pay']} more for each of the {sc['onShow']} floors with something on show)", q and q["paid"] == want
          and money() - m0 == want, (q and q["paid"], money() - m0, want))
    # the Sky Gallery
    m0 = money()
    say = dbg(s, "aquarium buy floor3")
    s.wait(9)
    dbg(s, "aquarium look")
    W4 = dbg(s, "aquarium where")
    r = aq()
    check("Sky Gallery: costs what the table says; stairs up from the Play Floor; its two tanks full; a glass roof with a dome",
          say is None and m0 - money() == AU["floor3"]["prices"][0] and all(blk((p["x"], p["y"], p["z"])).endswith("_stairs") for p in W4["floors"]["floor2"]["stairs"])
          and r["tankOk"].get("sky") is True and r["tankOk"].get("reef") is True and blk(world(-16, 18, 15)) == "minecraft:glass"
          and blk(world(-16, 19, 18)) == "minecraft:glass" and r["floors"]["floor3"], (say, r["tankOk"], r["floors"]))
    dbg(s, "aquarium put sky salmon")
    dbg(s, "aquarium put reef clownfish")
    ok, r = wait_for(lambda c: len(c["shows"]) == sum(len(x) for k, x in c["tanks"].items() if c["floors"][TANK_FLOOR[k]]), 8)
    pts, shown = expect_now(r)
    check("...you see every creature on every floor; the score counts all four floors", ok and abs(r["score"]["points"] - pts) < 0.01 and shown == 3
          and r["most"] == A["MOST"][r["score"]["stars"] - 1] + G.SIGN["more"] + G.FLOOR_BONUS["most"] * 3, (len(r["shows"]), r["score"]["points"], pts, r["most"]))
    v = dbg(s, "aquarium visitor adult floor3")
    seen = follow(v["no"]) if v and v["ok"] else None
    check("a visitor climbs two flights to the Sky Gallery, looks, and comes back down to pay", seen and max(seen["ys"]) > W4["floors"]["floor3"]["y"] - 0.1
          and any(x[0] and x[0].startswith("floor3:") for x in seen["views"]) and seen["q"] and seen["q"]["paid"], seen and (max(seen["ys"] or [0]), seen["q"]))
    # wrecked: the Rainbow Tank emptied, a stair taken away, a window of the Deep Sea Room broken (the sea comes in)
    before = aq()
    s.cmd(f"fill {rb['box']['x0']} {rb['box']['y0']} {rb['box']['z0']} {rb['box']['x1'] - 1} {rb['box']['y1'] - 1} {rb['box']['z1'] - 1} air")
    p = g0["stairs"][1]
    s.cmd(f"setblock {p['x']} {p['y']} {p['z']} air")
    gw = W3["windows"][1]["glass"]
    s.cmd(f"setblock {gw['x']} {gw['y']} {gw['z']} air")
    s.wait(5)
    dbg(s, "aquarium look")
    r = aq()
    flooded = room_water()
    buttons = dbg(s, "aquarium buttons") or []
    check("wrecked: the Rainbow Tank dry, the stairs broken (the desk says so), the sea pouring into the Deep Sea Room",
          r["tankOk"]["rainbow"] is False and r["stairsOk"].get("ground") is False and any("stairs" in h for h in r["score"]["hints"])
          and flooded > in_tanks and any("Mend" in b for b in buttons), (r["tankOk"], r["stairsOk"], flooded, buttons))
    v = dbg(s, "aquarium visitor adult floor2")
    s.wait(3)
    q = next((x for x in aq()["visitors"] if v and x["no"] == v["no"]), None)
    check("...with the stairs broken, nobody can go up (they don't try: on to the next thing)", q is None or q["floor"] == "ground", q)
    for q in aq()["visitors"]:
        dbg(s, f"aquarium wait {q['no']} 60")
    m = dbg(s, "aquarium mend")
    s.wait(20)
    dbg(s, "aquarium look")
    s.wait(2)
    r = aq()
    check("mending puts it all back: the Rainbow Tank's water, the stairs, the glass; the Deep Sea Room pumped dry; every tank on every floor works",
          m and r["tankOk"].get("rainbow") is True and r["stairsOk"].get("ground") is True and blk(world(-15, 6, 19)) not in (AIRB, WATERB)
          and blk((gw["x"], gw["y"], gw["z"])) == "minecraft:glass" and room_water() == in_tanks and all(r["tankOk"].get(t["key"]) for t in shack.AQUARIUM_SPOTS["tanks"])
          and abs(r["score"]["points"] - before["score"]["points"]) < 0.01, (m, r["tankOk"], r["stairsOk"], room_water(), r["score"]["points"], before["score"]["points"]))
    wait_for(lambda c: not c["visitors"], 60)
    # the hooks other scripts use (the kids' rides): a desk button, a like, a plan step that walks a visitor upstairs
    pts0 = aq()["score"]["points"]
    dbg(s, "aquarium hooks")
    r = aq()
    desk = dbg(s, "aquarium desk") or ""
    check("hooks: addLike adds its points, its line on the desk and its hint", abs(r["score"]["points"] - pts0 - 5) < 0.01 and "A test like" in desk
          and "A test hint" in r["score"]["hints"], (pts0, r["score"]["points"]))
    buttons = dbg(s, "aquarium buttons") or []
    pressed = dbg(s, "aquarium press Test Button")
    log = dbg(s, "aquarium hooks")["log"]
    check("...addAquariumButton: a button on the desk's front page (its label made for the player), and it works", "Test Button for Tester" in buttons
          and pressed and "button Tester" in log, (buttons, log))
    fl = dbg(s, "aquarium floors")
    check("...hasFloor and standY", fl["has"] == {"basement": True, "ground": True, "floor2": True, "floor3": True}
          and fl["standY"] == {k: FA[k]["y"] for k in FA}, fl)
    v = dbg(s, "aquarium visitor adult ground hook")
    seen = follow(v["no"], 240) if v and v["ok"] else None
    log = dbg(s, "aquarium hooks")["log"]
    arrived = [x for x in log if x.startswith("arrived")]
    hopped = [x for x in log if x.startswith("hopped")]
    check("...addVisitorPlan + addVisitorStep: the step comes after the first tank; the visitor is 'custom' while it runs, is walked up to the "
          "Play Floor (visitorWalk), hops (visitorLine) and goes on (visitorNext) to pay", v and v["ok"] and v["steps"][1] == "hoptest"
          and seen and "custom" in seen["states"] and M.POSES["happy"] in seen["poses"] and arrived and abs(float(arrived[-1].split()[1]) - f2["y"]) < 0.1
          and hopped and float(hopped[-1].split()[1]) > f2["y"] + 0.9 and seen["q"] and seen["q"]["paid"],
          (v, log, seen and seen["states"], seen and seen["poses"], seen and seen["q"] and (seen["q"]["state"], seen["q"]["paid"])))
    # other scripts going wrong must not strand a visitor: a plan hook that throws, a step that never ends
    v = dbg(s, "aquarium visitor adult ground broken")
    check("a plan hook that throws (after messing up the plan) leaves the visitor a normal plan", v and v["ok"] and "nobody-knows-this" not in v["steps"]
          and v["steps"][-1] == "leave" and any(x in TANKS for x in v["steps"]), v)
    seen = follow(v["no"], 240) if v and v["ok"] else None
    check("...and they look and pay", seen and seen["q"] and seen["q"]["paid"], seen and seen["q"])
    v = dbg(s, "aquarium visitor adult ground stuck")
    t0, stuck_seen = time.time(), False
    while v and v["ok"] and time.time() - t0 < 60:
        q = next((x for x in aq()["visitors"] if x["no"] == v["no"]), None)
        if q and q["state"] == "custom" and q["step"] == "stucktest":
            stuck_seen = True
            s.wait(3)
            dbg(s, f"aquarium rush {v['no']}")
            break
        s.wait(0.5)
    seen = follow(v["no"], 240) if v and v["ok"] else None
    check("a custom step that never ends (and loses its time) is ended for it: the visitor goes on, skips a step nobody knows, and pays",
          v and v["ok"] and "nobody-knows-this" not in v["steps"] and stuck_seen and seen and seen["q"] and seen["q"]["paid"], (v, stuck_seen, seen and seen["q"]))
    # /reload: the floors and their tanks are remembered, every creature shows once
    before = aq()
    s.cmd("reload")
    s.wait(10)
    r = aq()
    tags = [x["tag"] for x in r["shows"]]
    check("/reload: the floors are remembered, and so are their tanks; every creature shows once", r["up"] == before["up"] and r["floors"] == before["floors"]
          and r["tanks"] == before["tanks"] and len(tags) == len(set(tags)) == sum(len(x) for k, x in r["tanks"].items() if r["floors"][TANK_FLOOR[k]]),
          (r["floors"], len(tags)))

    # ------------------------------------------------------------------ 11. the log
    errors = [e for e in s.ocean_errors() if "Error: a broken test hook" not in e]   # (the test's own broken hook, on purpose)
    check("no content-log errors from our packs", not errors, errors[:8])



if REAL:
    real_suite()

bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s")
for n in bad:
    print("  FAILED:", n)
sys.exit(1 if bad else 0)
