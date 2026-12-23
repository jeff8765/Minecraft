"""Fishing Shack tests: the Sea Garden (OceanAddon/behavior_pack/scripts/farm.js, tools/ocean/farm_gen.py, the
"garden" row of tools/ocean/upgrades.py, and the sea-plant parts of market.js, stand.js and book.js).

A flat world with a test sea (all Ocean biome), the shack built on it, one simulated player (Tester). Planting,
picking and selling are real taps (useItemInSlotOnBlock on the sea floor / the plant / the Fish Crate); the Seed Box
(a form at the Tool Stand) is taken through /scriptevent ocean:debug farm take, which runs the same code. The garden
clock is moved on with "debug farm skip <seconds>". Every number comes from the tables (farm_gen.py, upgrades.py).

Usage: python tools/test_ocean_farm.py [server-folder] [port]            (default server_water 19450)
       python tools/test_ocean_farm.py --real [server-folder] [port]     also: a COPY of the newest real world -
                                                                          plant on the real sea floor by its shack

    1  the upgrade: nothing without it (no cuttings, no planting); it costs what the table says
    2  the Seed Box: the right number of cuttings, only the kinds this level has
    3  planting: on sand, on seagrass, on an uneven floor (mound tops, beside a pillar), in a shallow pool; refused
       on the beach (not under water), floating, not salty, not deep enough (dulse, giant
       kelp), sea beans under water / inland / on stone; a tap on something else (glass) does nothing; the garden cap
       for each level; the cutting is used up only when it is planted
    4  growing: every look at the right time, from the block's own tick too; no faster in a warm sea; the third
       Sea Garden level grows faster
    5  picking: unripe = nothing lost; ripe = crop in the table's range, back to "young", counted on the Sea Garden
       page, a new-kind bonus once; Giant Kelp's stalks grow, wear a crown, stop under a block, go when it is picked
       or broken; a lonely stalk turns back into water
    6  breaking: the cutting comes back (and the crop if it was ripe); the plant is forgotten
    7  selling at the Fish Crate: sea plants at the table's prices, with the Market Stall; the game's kelp in bunches;
       catches exactly as before
    8  the Catch Book's Sea Garden page
    9  /reload keeps every plant, its growth and the clock
   10  no content-log errors from our packs
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.upgrades import UPGRADES, MARKET  # noqa: E402
from ocean.catches import CATCHES  # noqa: E402
from ocean import farm_gen as FG  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
REAL = "--real" in sys.argv
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
UP = {u["key"]: u for u in UPGRADES}
CROP = {c["key"]: c for c in FG.CROPS}
FARM, GARDEN, STAGES, KELP = FG.FARM, FG.GARDEN, FG.STAGES, FG.KELP
PRICE = {r["key"]: r["price"] for r in CATCHES}
results = []

FY = -60                 # the test sea's floor (sand); water from -59 up to -50
SPOT = FY + 1            # where a plant on the floor stands


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def dbg(s, cmd, player="Tester"):
    for line in s.script("ocean:debug", f"{cmd} {player}", timeout=30):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def farm(s):
    return s.dump()["farm"]


def money(s):
    return s.dump()["state"]["money"]


def info(s, x, y, z):
    return dbg(s, f"farm info {x} {y} {z}")


def stage(s, x, y=SPOT, z=100):
    return (info(s, x, y, z) or {}).get("stage")


def secs(key, speed=1.0):
    return CROP[key]["grow"] * 60 / speed


t_start = time.time()


def main_suite(s):
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("gamerule domobspawning false")
    x, y, z = s.sea(size=80)
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(5)
    # the Tester spends minutes under water (a Survival player drowns in 15 s): water breathing, and no harm
    s.cmd("effect Tester water_breathing 100000 0 true")
    s.cmd("effect Tester resistance 100000 4 true")
    built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
    s.wait(2)
    d = s.dump()
    sp = d["shack"]["spots"]
    check("setup: the shack is built on the test sea", d["shack"]["site"] and d["shack"]["site"].get("built"), built)

    def count(item):
        return s.js(f"count(P.Tester, '{item}')")

    def give(item, n=1):
        s.js(f"give(P.Tester, '{item}', {n})")
        s.wait(0.15)

    def hold(item):
        r = s.js(f"hold(P.Tester, '{item}')")
        s.wait(0.15)
        return r

    def tp(px, py, pz):
        s.js(f"(P.Tester.teleport({{x:{px}, y:{py}, z:{pz}}}), 1)")
        s.wait(0.3)

    def tap(bx, by, bz, face="Up", near=None):
        """A real tap (the held item used on a block face); the Tester is put close to it first."""
        tp(*(near or (bx + 0.5, by + 1.6, bz + 2.5)))
        r = s.js(f"tap(P.Tester, {bx}, {by}, {bz}, '{face}')")
        s.wait(0.5)
        s.js("(P.Tester.stopInteracting(), P.Tester.stopUsingItem(), 1)")
        s.wait(0.3)
        return r

    def last():
        return farm(s)["last"]

    def plant(key, bx, by, bz, face="Up", near=None):
        """Tap a block holding a cutting of `key`; returns (what the garden did, cuttings before, after)."""
        cut = f"ocean:{key}_cutting"
        if count(cut) < 1:
            give(cut, 1)
        hold(cut)
        before = count(cut)
        t0 = (last() or {}).get("tick", -1)
        tap(bx, by, bz, face, near)
        lt = last()
        return (lt if lt and lt["tick"] != t0 else None), before, count(cut)

    def planted(r, key):
        return r[0] and r[0]["what"] == "planted" and r[0]["key"] == key and r[2] == r[1] - 1

    def refused(r, word):
        return r[0] and r[0]["what"] == "refused" and word.lower() in r[0]["why"].lower() and r[2] == r[1]

    # ------------------------------------------------------------------ 1. the upgrade
    f = farm(s)
    check("no Sea Garden at first: level 0, no plants allowed", f["level"] == 0 and f["allowed"] == GARDEN[0]["plants"] == 0, f)
    r = dbg(s, "farm take seaweed")
    check("...the Seed Box has nothing yet", "Sea Garden upgrade" in r and count("ocean:seaweed_cutting") == 0, r)
    r = plant("seaweed", 60, FY, 104)
    check("...and a cutting (from the cheat) can't be planted", refused(r, "Sea Garden upgrade") and info(s, 60, SPOT, 104)["type"] == "minecraft:water", r)
    s.cmd("scriptevent ocean:money 5000 Tester")
    m0 = money(s)
    bought = dbg(s, "buy garden")
    check("buying the Sea Garden costs what the table says", bought is None and m0 - money(s) == UP["garden"]["prices"][0], (bought, m0, money(s)))
    f = farm(s)
    check("...level 1: the table's number of plants allowed", f["level"] == 1 and f["allowed"] == GARDEN[1]["plants"], f)

    # ------------------------------------------------------------------ 2. the Seed Box
    s.js("clearInv(P.Tester)")
    r = dbg(s, "farm take seaweed")
    check("the Seed Box gives the table's number of cuttings", count("ocean:seaweed_cutting") == FARM["cuttings"], (r, count("ocean:seaweed_cutting")))
    r = dbg(s, "farm take seaweed")
    check("...not more while you still have them", count("ocean:seaweed_cutting") == FARM["cuttings"] and r.startswith("§7"), r)
    lv1 = [k for k, c in CROP.items() if c["stand"] == 1]
    lv2 = [k for k, c in CROP.items() if c["stand"] == 2]
    got = {k: (dbg(s, f"farm take {k}"), count(f"ocean:{k}_cutting")) for k in lv1 + lv2}
    check("...every level-1 kind is there", all(got[k][1] == FARM["cuttings"] for k in lv1), {k: got[k][1] for k in lv1})
    check("...the special kinds wait for Sea Garden 2", all(got[k][1] == 0 and "Sea Garden 2" in got[k][0] for k in lv2), {k: got[k] for k in lv2})

    # ------------------------------------------------------------------ 3. planting
    r = plant("seaweed", 60, FY, 100)
    i = info(s, 60, SPOT, 100)
    check("a seaweed cutting tapped on the sea floor is planted (one cutting used)", planted(r, "seaweed"), r)
    check("...a new-cutting look, in the water (waterlogged), remembered by the garden", i["type"] == "ocean:crop_seaweed" and i["stage"] == 0
          and i["wet"] is True and i["rec"] and i["rec"]["speed"] == 1, i)
    r = plant("sea_lettuce", 62, FY, 100)
    check("sea lettuce is planted", planted(r, "sea_lettuce"), r)
    r = plant("sea_grapes", 64, FY, 100)
    check("sea grapes are planted", planted(r, "sea_grapes") and r[0]["speed"] == 1, r)
    r = plant("nori", 66, FY, 100)
    check("nori is planted", planted(r, "nori"), r)
    r = plant("giant_kelp", 68, FY, 100)
    check("giant kelp is planted in the deep test sea", planted(r, "giant_kelp"), r)
    s.cmd(f"setblock 70 {SPOT} 100 seagrass")
    s.wait(0.3)
    r = plant("seaweed", 70, SPOT, 100, near=(70.5, SPOT + 1.6, 102.5))
    i = info(s, 70, SPOT, 100)
    check("a cutting tapped on seagrass takes its place (and stays in the water)", planted(r, "seaweed") and i["type"] == "ocean:crop_seaweed" and i["wet"], (r, i))
    # an uneven floor: a gravel bump, a stone pillar two high, clay
    s.cmd(f"setblock 74 {SPOT} 100 gravel")
    s.cmd(f"fill 76 {SPOT} 100 76 {SPOT + 1} 100 stone")
    s.wait(0.3)
    r = plant("seaweed", 74, SPOT, 100)
    check("...on top of a gravel bump", planted(r, "seaweed") and info(s, 74, SPOT + 1, 100)["type"] == "ocean:crop_seaweed", r)
    r = plant("sea_lettuce", 76, SPOT + 1, 100)
    check("...on top of a stone pillar", planted(r, "sea_lettuce") and info(s, 76, SPOT + 2, 100)["type"] == "ocean:crop_sea_lettuce", r)
    f = farm(s)
    check(f"the garden now has {GARDEN[1]['plants']} plants: level 1 is full", f["plants"] == GARDEN[1]["plants"], f["plants"])
    r = plant("seaweed", 76, SPOT, 100, face="West", near=(74.5, SPOT + 0.5, 102.5))
    check("...a 9th plant is refused: the garden is full (the cutting is kept)", refused(r, "full") and info(s, 75, SPOT, 100)["type"] == "minecraft:water", r)
    m0 = money(s)
    dbg(s, "buy garden")
    f = farm(s)
    check("Sea Garden 2: costs its price, room for more", m0 - money(s) == UP["garden"]["prices"][1] and f["allowed"] == GARDEN[2]["plants"], (m0 - money(s), f["allowed"]))
    r = plant("seaweed", 76, SPOT, 100, face="West", near=(74.5, SPOT + 0.5, 102.5))
    check("...now a cutting tapped on the side of the pillar grows beside it, on the floor", planted(r, "seaweed") and info(s, 75, SPOT, 100)["type"] == "ocean:crop_seaweed", r)
    r = plant("seaweed", 76, SPOT + 1, 100, face="West", near=(74.5, SPOT + 1.5, 102.5))
    check("...but not half way up the pillar (nothing to hold on to)", refused(r, "sea floor"), r)
    # refused
    r = plant("seaweed", 47, -49, 100, near=(47.5, -48, 101.5))
    check("on the beach (in the air): refused - it grows under water", refused(r, "under water") and info(s, 47, -48, 100)["type"] == "minecraft:air", r)
    s.cmd(f"setblock 78 {SPOT} 100 glass")
    s.wait(0.3)
    r = plant("seaweed", 78, SPOT, 100)
    check("a tap on glass under water does nothing at all", r[0] is None and r[2] == r[1] and info(s, 78, SPOT + 1, 100)["type"] == "minecraft:water", r)
    dbg(s, "force sea=false")
    r = plant("seaweed", 80, FY, 104)
    dbg(s, "force off")
    check("not salty water (a river or lake): refused", refused(r, "salty"), r)
    for k in lv2:
        dbg(s, f"farm take {k}")
    # (until 2026-12-17 wakame needed a cold sea, mermaid's wineglass a warm one, and sea grapes grew faster in a warm one)
    check("no sea plant in the table needs a warm or a cold sea, or likes one better",
          not [c["key"] for c in CROP.values() if {"warm", "cold"} & set(c["where"]) or "likes" in c] and "likes" not in FARM)
    r = plant("wakame", 80, FY, 100)
    check("wakame in an ordinary sea: planted", planted(r, "wakame"), r)
    r = plant("mermaids_wineglass", 82, FY, 100)
    check("mermaid's wineglass in an ordinary sea: planted", planted(r, "mermaids_wineglass"), r)
    dbg(s, "force warm")
    r2 = plant("sea_grapes", 84, FY, 100)
    dbg(s, "force off")
    check("sea grapes in a warm sea: planted, growing as fast as anywhere else", planted(r2, "sea_grapes") and r2[0]["speed"] == 1, r2)
    r = plant("dulse", 86, FY, 100)
    check(f"dulse with 10 blocks of water above: planted (needs {FARM['deep']})", planted(r, "dulse"), r)
    # a shallow pool in the beach (2 deep)
    s.cmd("fill 42 -50 110 46 -49 114 water")
    s.wait(0.5)
    r = plant("dulse", 44, -51, 112, near=(44.5, -48, 114.5))
    check("dulse in a pool 2 deep: refused - it needs deep water", refused(r, "deep"), r)
    r = plant("giant_kelp", 44, -51, 112, near=(44.5, -48, 114.5))
    check("giant kelp in a pool 2 deep: refused - it grows tall", refused(r, "tall"), r)
    r = plant("seaweed", 44, -51, 112, near=(44.5, -48, 114.5))
    check("seaweed grows in shallow water too", planted(r, "seaweed"), r)
    # sea beans: on the beach at the water's edge
    r = plant("sea_beans", 51, -49, 104, near=(50.5, -48, 105.5))
    i = info(s, 51, -48, 104)
    check("sea beans on the sand at the water's edge: planted, not in water", planted(r, "sea_beans") and i["type"] == "ocean:crop_sea_beans" and i["wet"] is False, (r, i))
    r = plant("sea_beans", 56, FY, 104)
    check("sea beans under water: refused - they grow on the beach", refused(r, "beach"), r)
    r = plant("sea_beans", 44, -49, 100, near=(44.5, -48, 101.5))
    check("sea beans far from the water: refused", refused(r, "water's edge"), r)
    s.cmd("setblock 51 -49 98 stone")
    s.wait(0.3)
    r = plant("sea_beans", 51, -49, 98, near=(50.5, -48, 99.5))
    check("sea beans on stone: refused - sand, gravel, dirt or mud", refused(r, "sand"), r)
    r = plant("seaweed", 60, SPOT, 100)
    check("a cutting tapped on a plant does not plant another (it's a tap on the plant)", r[0] and r[0]["what"] in ("growing", "picked") and r[2] == r[1], r)
    f = farm(s)
    check("the garden counts every plant", f["plants"] == 15, (f["plants"], f["spots"]))

    # ------------------------------------------------------------------ 4. growing
    r = plant("seaweed", 60, FY, 102)
    check("a fresh seaweed for the clock test", planted(r, "seaweed"), r)
    t0 = info(s, 60, SPOT, 102)["rec"]["t"]

    def grow_to(frac):
        clock = farm(s)["clock"]
        dbg(s, f"farm skip {max(0, t0 + frac * secs('seaweed') - clock):.1f}")
        return info(s, 60, SPOT, 102)

    looks = []
    for frac, want in ((STAGES[1] - 0.04, 0), (STAGES[1] + 0.02, 1), (STAGES[2] - 0.03, 1), (STAGES[2] + 0.02, 2), (0.96, 2)):
        i = grow_to(frac)
        looks.append((frac, i["stage"], i["growth"]))
        if i["stage"] != want:
            break
    give("minecraft:stick")
    hold("minecraft:stick")
    m0, n0 = money(s), count("ocean:seaweed")
    lt0 = last()["tick"]
    tap(60, SPOT, 102)
    lt = last()
    check("tapping a plant that isn't ripe: nothing is lost, it just says how long", lt["tick"] != lt0 and lt["what"] == "growing"
          and stage(s, 60, SPOT, 102) == 2 and count("ocean:seaweed") == n0 and money(s) == m0, lt)
    i = grow_to(1.01)
    looks.append((1.01, i["stage"], i["growth"]))
    check("every look comes at its time (new cutting, young, growing, ripe)", len(looks) == 6 and [lk[1] for lk in looks] == [0, 1, 1, 2, 2, 3], looks)
    # the block's own tick keeps the look up to date (no refresh by command)
    i0 = info(s, 82, SPOT, 100)          # the mermaid's wineglass: the slowest, not ripe yet
    dbg(s, "farm fast 120")
    s.wait(7)
    dbg(s, "farm fast 1")
    i = info(s, 82, SPOT, 100)
    check("the plant's own block tick changes its look as the clock runs", i0["stage"] < 3 and i["stage"] == 3 and i["growth"] >= 1, (i0, i))
    g = info(s, 84, SPOT, 100)
    clock = farm(s)["clock"]
    want = (clock - g["rec"]["t"]) / secs("sea_grapes")
    check("sea grapes planted in a warm sea grow at their own pace, no faster", g["rec"]["speed"] == 1 and abs(g["growth"] - want) < 0.02, (g, want))
    g0 = info(s, 86, SPOT, 100)["growth"]
    dbg(s, "uplevel garden 3")
    g1 = info(s, 86, SPOT, 100)["growth"]
    check("Sea Garden 3: every plant grows faster by the table's speed", abs(g1 / g0 - GARDEN[3]["speed"]) < 0.02 and farm(s)["allowed"] == GARDEN[3]["plants"], (g0, g1))

    # ------------------------------------------------------------------ 5. picking (and Giant Kelp)
    give("minecraft:stick")
    hold("minecraft:stick")
    # every plant ripe now
    r = s.script("ocean:garden", "grow Tester", timeout=20)
    check("the 'grow' cheat makes every plant ripe", all(stage(s, xx) == 3 for xx in (60, 62, 64, 66, 68, 80, 82, 84, 86)),
          [stage(s, xx) for xx in (60, 62, 64, 66, 68, 80, 82, 84, 86)])
    k = [info(s, 68, SPOT + j, 100) for j in range(1, 5)]
    check("ripe Giant Kelp is 4 blocks tall: 3 stalks, the top one with its crown", [b["type"] for b in k[:3]] == ["ocean:giant_kelp_stalk"] * 3
          and [b["top"] for b in k[:3]] == [False, False, True] and k[3]["type"] == "minecraft:water", k)
    picks = {}
    for key, xx in (("seaweed", 60), ("sea_lettuce", 62), ("nori", 66), ("wakame", 80), ("dulse", 86)):
        m0, n0 = money(s), count(f"ocean:{key}")
        tap(xx, SPOT, 100)
        lt = last()
        n = count(f"ocean:{key}") - n0
        picks[key] = (lt["what"], n, money(s) - m0, stage(s, xx))
    ok = all(p[0] == "picked" and CROP[k]["crop"][0] <= p[1] <= CROP[k]["crop"][1] and p[3] == 1 for k, p in picks.items())
    check("tapping a ripe plant picks it: the table's number of crops, and it is back to 'young'", ok, picks)
    check("...the first of each kind pays the new-plant bonus", all(p[2] == FARM["new_bonus"] for p in picks.values()), {k: p[2] for k, p in picks.items()})
    grown = farm(s)["grown"]
    check("...and it is counted on the Sea Garden page", all(grown.get(k) == picks[k][1] for k in picks), grown)
    s.script("ocean:garden", "grow Tester", timeout=20)
    m0, n0 = money(s), count("ocean:seaweed")
    tap(60, SPOT, 100)
    check("picking the same kind again: no bonus the second time", money(s) == m0 and count("ocean:seaweed") > n0, (money(s) - m0,))
    n0 = count("ocean:giant_kelp")
    tap(68, SPOT + 2, 100)            # a tap on the stem picks the whole plant
    k = [info(s, 68, SPOT + j, 100) for j in range(0, 4)]
    n = count("ocean:giant_kelp") - n0
    check("tapping Giant Kelp's stem picks it: crops, and it is cut back to one stalk", CROP["giant_kelp"]["crop"][0] <= n <= CROP["giant_kelp"]["crop"][1]
          and k[0]["stage"] == 1 and k[1]["type"] == "ocean:giant_kelp_stalk" and [b["type"] for b in k[2:]] == ["minecraft:water"] * 2, (n, k))
    s.cmd(f"setblock 68 {SPOT + 3} 100 glass")
    s.script("ocean:garden", "grow Tester", timeout=20)
    k = [info(s, 68, SPOT + j, 100) for j in range(1, 4)]
    check("...a block in its way: it stops growing there, with its crown on the highest stalk", [b["type"] for b in k] == ["ocean:giant_kelp_stalk"] * 2 + ["minecraft:glass"]
          and [b["top"] for b in k[:2]] == [False, True], k)
    s.cmd(f"setblock 90 {SPOT} 100 ocean:giant_kelp_stalk")
    s.wait(0.5)
    ok1 = info(s, 90, SPOT, 100)["type"] == "ocean:giant_kelp_stalk"
    t1 = time.time()
    while info(s, 90, SPOT, 100)["type"] != "minecraft:water" and time.time() - t1 < 15:
        s.wait(1)
    check("a stalk with no plant under it turns back into water", ok1 and info(s, 90, SPOT, 100)["type"] == "minecraft:water", round(time.time() - t1))

    # ------------------------------------------------------------------ 6. breaking
    s.js("(S.drops = [], 1)")
    n0, spots0 = count("ocean:giant_kelp"), len(farm(s)["spots"])
    tp(68.5, SPOT + 1.6, 102.5)
    s.js(f"P.Tester.breakBlock({{x:68, y:{SPOT}, z:100}})")
    s.wait(1.5)
    k = [info(s, 68, SPOT + j, 100) for j in range(0, 3)]
    drops = s.js("S.drops.map((d) => d[1])")
    check("breaking a ripe Giant Kelp: its crop, the cutting back, the stalks gone, the plant forgotten",
          count("ocean:giant_kelp") > n0 and "ocean:giant_kelp_cutting" in drops and [b["type"] for b in k] == ["minecraft:water"] * 3
          and len(farm(s)["spots"]) == spots0 - 1 and k[0]["rec"] is None, (count("ocean:giant_kelp") - n0, drops, k))
    tap(62, SPOT, 100)                # (picked: young again)
    s.js("(S.drops = [], 1)")
    n0 = count("ocean:sea_lettuce")
    tp(62.5, SPOT + 1.6, 102.5)
    s.js(f"P.Tester.breakBlock({{x:62, y:{SPOT}, z:100}})")
    s.wait(1.5)
    drops = s.js("S.drops.map((d) => d[1])")
    lt = last()
    check("breaking a young plant: just its cutting back (nothing lost)", lt["what"] == "broken" and not lt["ripe"] and drops == ["ocean:sea_lettuce_cutting"]
          and count("ocean:sea_lettuce") == n0 and info(s, 62, SPOT, 100)["type"] == "minecraft:water", (lt, drops))
    s.cmd(f"setblock 68 {SPOT + 3} 100 water")

    # ------------------------------------------------------------------ 7. selling at the Fish Crate
    crate, home = sp["crate"], sp["arrive"]
    cx, cy, cz = int(crate["x"]), int(crate["y"]), int(crate["z"])
    vx, vz = home["x"] - (cx + 0.5), home["z"] - (cz + 0.5)
    vl = max(0.01, (vx * vx + vz * vz) ** 0.5)
    by_crate = (cx + 0.5 + 1.6 * vx / vl, home["y"], cz + 0.5 + 1.6 * vz / vl)     # 1.6 blocks from it, toward the door

    def sell_held(item, n):
        s.js("clearInv(P.Tester)")
        give(item, n)
        m0 = money(s)
        tap(cx, cy, cz, near=by_crate)
        return money(s) - m0, count(item)

    dbg(s, "uplevel market 0")
    got, left = sell_held("ocean:sea_grapes", 5)
    check("Fish Crate: sea grapes sell for the table's price", got == CROP["sea_grapes"]["price"] * 5 and left == 0, (got, left))
    dbg(s, "uplevel market 1")
    got, left = sell_held("ocean:dulse", 3)
    check("...with the Market Stall: more", got == round(CROP["dulse"]["price"] * 3 * MARKET[1]) and left == 0, got)
    dbg(s, "uplevel market 0")
    s.js("clearInv(P.Tester)")
    got, left = sell_held("minecraft:kelp", KELP["per"] + 2)
    check("the game's kelp sells in bunches: one bunch paid (+ the new-plant bonus: the first kelp), the rest stays in the bag",
          got == KELP["price"] + FARM["new_bonus"] and left == 2, (got, left))
    got, left = sell_held("minecraft:kelp", KELP["per"] - 1)     # (not a whole bunch)
    check("...too few for a bunch: nothing is taken", got == 0 and left == KELP["per"] - 1, (got, left))
    check("...sold kelp is counted on the Sea Garden page", farm(s)["grown"].get("kelp") == KELP["per"], farm(s)["grown"])
    s.js("clearInv(P.Tester)")
    s.js("(P.Tester.getComponent('inventory').container.setItem(3, new mc.ItemStack('ocean:sardine', 3)), 1)")
    s.js("(P.Tester.getComponent('inventory').container.setItem(4, new mc.ItemStack('ocean:nori', 2)), 1)")
    m0 = money(s)
    r = dbg(s, "sell all")
    want = PRICE["sardine"] * 3 + CROP["nori"]["price"] * 2
    check("selling everything: catches and sea plants together", money(s) - m0 == want and r == [5, want], (money(s) - m0, want, r))
    dbg(s, "uplevel market 2")
    s.js("(P.Tester.getComponent('inventory').container.setItem(3, new mc.ItemStack('ocean:sardine', 4)), 1)")
    m0 = money(s)
    r = dbg(s, "sell all")
    check("...catches alone sell exactly as before (Market Stall too)", money(s) - m0 == round(PRICE["sardine"] * 4 * MARKET[2]) and r == [4, round(PRICE["sardine"] * 4 * MARKET[2])], r)
    dbg(s, "uplevel market 0")

    # ------------------------------------------------------------------ 8. the Sea Garden page
    e = dbg(s, "farm book seaweed")
    check("Sea Garden page: a plant you grew shows its name, how many and its fact", "Seaweed" in e["label"] and e["title"] == "Seaweed"
          and CROP["seaweed"]["fact"] in e["text"] and e["icon"].endswith("/seaweed"), e)
    e = dbg(s, "farm book mermaids_wineglass")
    check("...one you haven't picked yet is a shadow with a hint", e["title"] == "???" and "any sea" in e["text"] and "warm" not in e["text"] and "shadow_" in e["icon"], e)
    e = dbg(s, "farm book kelp")
    check("...the game's kelp is on the page too", e["title"] == "Kelp" and KELP["fact"] in e["text"], e)
    grown = farm(s)["grown"]
    check("...found counts (for the Catch Book button)", len(grown) == 7, grown)

    # ------------------------------------------------------------------ 9. /reload
    before = farm(s)
    looks = {xx: info(s, xx, SPOT, 100) for xx in (60, 64, 66, 80, 84, 86)}
    s.cmd("reload")
    s.wait(8)
    s.js("refind()")
    after = farm(s)
    looks2 = {xx: info(s, xx, SPOT, 100) for xx in (60, 64, 66, 80, 84, 86)}
    check("/reload: every plant is still remembered, the garden level too", sorted(map(json.dumps, after["spots"])) == sorted(map(json.dumps, before["spots"]))
          and after["level"] == before["level"], (len(before["spots"]), len(after["spots"])))
    check("...the clock goes on from where it was", before["clock"] <= after["clock"] < before["clock"] + 30, (before["clock"], after["clock"]))
    check("...each plant keeps its look and when it was planted", all(looks2[k]["stage"] == looks[k]["stage"] and looks2[k]["rec"] == looks[k]["rec"] for k in looks),
          {k: (looks[k]["stage"], looks2[k]["stage"]) for k in looks})
    give("minecraft:stick")
    hold("minecraft:stick")
    tap(60, SPOT, 100)
    s.script("ocean:garden", "grow Tester", timeout=20)
    n0 = count("ocean:seaweed")
    tap(60, SPOT, 100)
    check("...and still grows and is picked after /reload", last()["what"] == "picked" and count("ocean:seaweed") > n0, last())

    errs = s.ocean_errors()
    check("no content-log errors or warnings from our packs", not errs, errs[:6])


def real_suite():
    """A COPY of the newest real world: plant the sea plants that grow anywhere on the real sea floor by the shack."""
    from ocean_real_copy import RealCopy, newest_world
    src = newest_world()
    print("\nreal world copy of:", src, flush=True)
    with RealCopy(src, server=SERVER, port=PORT) as s:
        s.cmd("scriptevent ocean:shack auto off")
        d = s.dump(player="")
        site = d["shack"]["site"]
        if not check("real copy: it has a shack", site and site.get("built"), site):
            return
        end = d["shack"]["spots"]["dock_end"]
        ex, ez = int(end["x"]), int(end["z"])
        s.cmd(f"tickingarea add circle {ex} 0 {ez} 3 farmcopy")
        s.wait(10)
        s.js(f"spawn('Tester', {ex + 0.5}, {end['y'] + 1}, {ez + 0.5}, 'Creative')")
        s.wait(4)
        dbg(s, "uplevel garden 3")      # (through dbg: it reads the answer, which would otherwise be taken for the next snippet's)
        # the sea floor round the dock end: a ray down through the water from 20 places
        rows = [r for dx in range(-10, 11, 4) for dz in range(-10, 11, 5)
                if (r := s.js(f"seaFloor({ex + dx}, {end['y'] - 1}, {ez + dz})"))]
        floor = [r for r in rows if r[4] in ("minecraft:water", "minecraft:seagrass", "minecraft:tall_seagrass")]
        print("sea floor spots:", [(r[1], r[3].split(":")[1], r[4].split(":")[1]) for r in floor])
        check("real copy: there is sea floor under the water round the dock", len(floor) >= 6, len(rows))
        done = []
        keys = ["seaweed", "sea_lettuce", "sea_grapes", "nori"]
        for n, (fx, fy, fz, ftype, above) in enumerate(floor[:12]):
            key = keys[n % len(keys)]
            s.js(f"give(P.Tester, 'ocean:{key}_cutting', 1)")
            s.js(f"(P.Tester.teleport({{x:{fx + 0.5}, y:{fy + 2.5}, z:{fz + 1.5}}}), 1)")
            s.wait(0.3)
            target = (fx, fy + 1, fz) if "seagrass" in above else (fx, fy, fz)
            s.js(f"tap(P.Tester, {target[0]}, {target[1]}, {target[2]}, 'Up')")
            s.wait(0.6)
            s.js("(P.Tester.stopInteracting(), 1)")
            s.wait(0.3)
            last = s.dump()["farm"]["last"]
            done.append((key, fy, ftype.split(":")[1], above.split(":")[1], last and last["what"], last and last.get("why")))
        print("plantings:", done)
        ok = [d_ for d_ in done if d_[4] == "planted"]
        check("real copy: the sea plants that grow anywhere are planted on the real sea floor by the shack (most spots)",
              len(ok) >= max(4, len(done) * 2 // 3), done)
        s.script("ocean:garden", "grow Tester", timeout=20)
        f = s.dump()["farm"]
        stages = [dbg(s, f"farm info {p['x']} {p['y']} {p['z']}")["stage"] for p in f["spots"]]
        check("real copy: ...and they grow ripe there", stages and all(st == 3 for st in stages), stages)
        errs = s.ocean_errors()
        check("real copy: no content-log errors from our packs", not errs, errs[:6])


with OceanServer(server=SERVER, port=PORT) as srv:
    main_suite(srv)
if REAL:
    real_suite()

bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s")
if bad:
    print("FAILED:\n  " + "\n  ".join(bad))
sys.exit(1 if bad else 0)
