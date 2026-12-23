"""Fishing Shack tests: wild sea gardens (OceanAddon/behavior_pack/scripts/wildgarden.js, the wild-plant parts of
farm.js, WILD in tools/ocean/farm_gen.py).

A flat world (all Ocean biome) with a test sea 10 blocks deep, put where a few of its chunks are "candidates" (the
chunk hash says they may have a garden). One simulated player (Tester) with NO Sea Garden upgrade picks the wild
plants with real taps. Every number comes from the tables (farm_gen.py).

Usage: python tools/test_ocean_wildgarden.py [server-folder] [port]            (default server_water 19450)

    1  the hash: about 1 chunk in 10; the same as the Python copy; "no" chunks are left alone at once
    2  tryWildGarden on candidate chunks: a 7 x 7 garden inside the chunk (a block from its edges): mossy border set
       into the floor, moss beds, paths, a waterlogged post with a sea lantern; 7-10 wild, waterlogged plants of 2-3
       kinds that suit the depth (dulse), the same in every kind of sea, at least half ripe; no saved records
    3  picking without the upgrade: ripe = crop, bonus, Sea Garden page, back to young (still wild); unripe = a
       friendly word, nothing lost; breaking = cutting (+ crop if ripe); the "garden grow" cheat leaves them alone
    4  regrowth by the block tick (sped up), the chance per tick fits 4-6 minutes; Giant Kelp's stalks follow
    5  wild plants don't count against the Sea Garden cap; a garden plant still has its record
    6  refusals: too deep, too shallow, land, not the sea, something man-made in the way, too bumpy, by the shack
    7  the cheats (here / near), /reload keeps everything, no content-log errors
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean import farm_gen as FG  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
CROP = {c["key"]: c for c in FG.CROPS}
FARM, WILD = FG.FARM, FG.WILD
results = []

FY = -60                 # the test sea's floor (sand); water from -59 up to -50
SURF = -50
SIZE, SHORE = 96, 12
BORDER = {"minecraft:mossy_cobblestone", "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks"}


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


# ---- the chunk hash, the same as wildgarden.js chunkHash
def imul(a, b):
    return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF


def chunk_hash(cx, cz):
    h = (imul(cx, 0x27D4EB2D) ^ imul(cz, 0x165667B1) ^ 0x5EED5EED) & 0xFFFFFFFF
    h = imul(h ^ (h >> 15), 0x85EBCA6B)
    h = imul(h ^ (h >> 13), 0xC2B2AE35)
    return (h ^ (h >> 16)) & 0xFFFFFFFF


def candidate(cx, cz):
    return chunk_hash(cx, cz) % 10000 < round(WILD["chance"] * 10000)


def water_chunks(k, m):
    """The chunks fully under water in a sea at x0 = 16k + 4, z0 = 16m (water from x0 + SHORE)."""
    return [(cx, cz) for cx in range(k + 1, k + 6) for cz in range(m, m + 6)]


# where to put the sea: the most candidate chunks under its water (near the world's middle)
K, M = max(((k, m) for k in range(-6, 5) for m in range(-6, 5)),
           key=lambda km: (sum(candidate(*c) for c in water_chunks(*km) if c[0] < km[0] + 5), -abs(km[0]) - abs(km[1])))
X0, Z0 = 16 * K + 4, 16 * M
CANDS = [c for c in water_chunks(K, M) if candidate(*c) and c[0] < K + 5]
NONS = [c for c in water_chunks(K, M) if not candidate(*c) and not any(abs(c[0] - a) + abs(c[1] - b) == 0 for a, b in CANDS)]


def dbg(s, cmd, player="Tester"):
    for line in s.script("ocean:debug", f"{cmd} {player}", timeout=30):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def cheat(s, event, cmd, player="Tester"):
    for line in s.script(event, f"{cmd} {player}", timeout=30):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def mid(c):
    return c[0] * 16 + 8, c[1] * 16 + 8


t_start = time.time()


def main_suite(s):
    print(f"sea at x0={X0} z0={Z0}; candidate chunks {CANDS}; plain chunks {len(NONS)}", flush=True)
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("gamerule domobspawning false")
    x, y, z = s.sea(x0=X0, z0=Z0, size=SIZE)
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(5)
    s.cmd("effect Tester water_breathing 100000 0 true")
    s.cmd("effect Tester resistance 100000 4 true")
    check("setup: at least two candidate chunks under the test sea", len(CANDS) >= 2 and len(NONS) >= 13, (CANDS, len(NONS)))

    def count(item):
        return s.js(f"count(P.Tester, '{item}')")

    def info(bx, by, bz):
        return dbg(s, f"farm info {bx} {by} {bz}")

    def farm():
        return s.dump()["farm"]

    def money():
        return s.dump()["state"]["money"]

    def tp(px, py, pz):
        s.js(f"(P.Tester.teleport({{x:{px}, y:{py}, z:{pz}}}), 1)")
        s.wait(0.3)

    def hold_stick():
        s.js("give(P.Tester, 'minecraft:stick', 1, 0)")
        s.wait(0.15)

    def tap(bx, by, bz):
        tp(bx + 0.5, by + 1.6, bz + 2.5)
        s.js(f"tap(P.Tester, {bx}, {by}, {bz}, 'Up')")
        s.wait(0.5)
        s.js("(P.Tester.stopInteracting(), P.Tester.stopUsingItem(), 1)")
        s.wait(0.3)
        return farm()["last"]

    # ------------------------------------------------------------------ 1. the block state, the hash
    st = s.js("mc.BlockPermutation.resolve('ocean:crop_seaweed', {'ocean:wild': true, 'ocean:stage': 2}).getAllStates()")
    check("the crop blocks have the new state ocean:wild (and a plain plant is not wild)",
          st == {"ocean:stage": 2, "ocean:wild": True}
          and s.js("mc.BlockPermutation.resolve('ocean:crop_nori').getState('ocean:wild')") is False, st)
    r = dbg(s, "wildgarden rate 100")
    check(f"the hash: about 1 chunk in {round(1 / WILD['chance'])} may have a garden",
          r and 0.75 * WILD["chance"] <= r["candidates"] / r["chunks"] <= 1.25 * WILD["chance"], r)
    n0 = NONS[0]
    before = s.js(f"wgBox({n0[0] * 16}, {FY}, {n0[1] * 16}, {n0[0] * 16 + 15}, {FY + 3}, {n0[1] * 16 + 15})")
    r = dbg(s, f"wildgarden try {n0[0]} {n0[1]}")
    after = s.js(f"wgBox({n0[0] * 16}, {FY}, {n0[1] * 16}, {n0[0] * 16 + 15}, {FY + 3}, {n0[1] * 16 + 15})")
    check("a chunk the hash says no to: 'not this chunk', nothing changed", r == {"built": False, "why": "not this chunk"} and before == after, r)
    d0 = s.dump()["wildgarden"]

    # ------------------------------------------------------------------ 2. gardens in candidate chunks
    built = []
    for c in CANDS[:2]:
        r = dbg(s, f"wildgarden try {c[0]} {c[1]}")
        built.append((c, r))
        print("try", c, json.dumps(r)[:400], flush=True)
    c, g = built[0]
    check("a candidate chunk of plain sea floor 10 deep gets a garden", g and g["built"] is True, g)
    if not g or not g["built"]:
        return
    ax, ay, az = g["at"]["x"], g["at"]["y"], g["at"]["z"]
    check("...the whole 7 x 7 plot is inside that chunk, a block from its edges", c[0] * 16 + 1 <= ax - 3 and ax + 3 <= c[0] * 16 + 14
          and c[1] * 16 + 1 <= az - 3 and az + 3 <= c[1] * 16 + 14 and ay == FY, g["at"])
    check("...it took only a few milliseconds", g["ms"] <= 40, g["ms"])
    d = s.dump()["wildgarden"]
    check("...counted: asked, candidates, built, remembered", d["asked"] == d0["asked"] + 2 and d["candidates"] == d0["candidates"] + 2
          and d["built"] >= 1 and d["known"] == d["built"], d)
    floor = s.js(f"wgBox({ax - 3}, {FY}, {az - 3}, {ax + 3}, {FY}, {az + 3})")
    ring = sum(floor.get(b, 0) for b in BORDER)
    check("...set into the floor: a mossy border (24) and middle, 14 moss beds, 10 paths", ring == 25 and floor.get("minecraft:moss_block") == 14
          and floor.get("minecraft:coarse_dirt") == 10, floor)
    post = s.js(f"wgCol({ax}, {az}, {FY + 4}, {FY + 1})")
    check("...a post in the middle (waterlogged wall, 2 high in water 10 deep) with a sea lantern on top",
          post[0][0] == "minecraft:water" and post[1][0] == "minecraft:sea_lantern" and all(p == ["minecraft:mossy_stone_brick_wall", True] for p in post[2:]), post)
    spots = g["spots"]
    kinds = set(g["kinds"])
    infos = [info(px, py, pz) for _, px, py, pz, _ in spots]
    check("...7 to 10 plants of 2 or 3 kinds, each kind in its own row", 7 <= len(spots) <= 10 and 2 <= len(kinds) <= 3
          and all(len({k for k, _, _, pz, _ in spots if pz == az + dz}) <= 1 for dz in (-2, 0, 2)), spots)
    check("...kinds from the list of wild plants (no Sea Beans)", "sea" not in g and kinds <= set(WILD["kinds"]) and "sea_beans" not in WILD["kinds"], kinds)
    check("the list has the plants that once needed a cold or a warm sea", {"wakame", "mermaids_wineglass"} <= set(WILD["kinds"]), WILD["kinds"])
    check("...every plant is wild, waterlogged, on the floor, with its look; NO saved record",
          all(i["type"] == f"ocean:crop_{k}" and i["wild"] is True and i["wet"] is True and i["stage"] == lk and i["rec"] is None and py == FY + 1
              for i, (k, px, py, pz, lk) in zip(infos, spots)), list(zip(spots, infos)))
    ripe = [sp for sp in spots if sp[4] == 3]
    check("...most of them ripe (at least half)", len(ripe) * 2 >= len(spots), [sp[4] for sp in spots])
    above = s.js(f"wgBox({ax - 3}, {FY + 1}, {az - 3}, {ax + 3}, {SURF}, {az + 3})")
    ok_above = {"minecraft:water", "minecraft:sea_lantern", "minecraft:mossy_stone_brick_wall", "ocean:giant_kelp_stalk"} | {f"ocean:crop_{k}" for k in kinds}
    check("...above it only water, the plants (and Giant Kelp stalks), the post", set(above) <= ok_above, above)
    f = farm()
    check("...the garden has no records: nothing saved per plant, nothing counted", f["spots"] == [] and f["plants"] == 0 and f["level"] == 0, (f["spots"], f["plants"]))
    if "giant_kelp" in kinds:
        k = [sp for sp in spots if sp[0] == "giant_kelp"][0]
        col = s.js(f"wgCol({k[1]}, {k[3]}, {k[2] + 3}, {k[2] + 1})")
        n_st = sum(1 for t, _ in col if t == "ocean:giant_kelp_stalk")
        check("...its Giant Kelp has a stalk for each look", n_st == k[4], (k, col))
    if len(built) > 1:
        c2, g2 = built[1]
        print("second candidate:", c2, g2 and g2.get("why"), flush=True)

    # warm / cold seas (the same building code, at the middle of plain chunks)
    seas = {}
    for name, force, ch in (("warm", "warm", NONS[1]), ("cold", "cold", NONS[2])):
        dbg(s, f"force {force}")
        r = dbg(s, f"wildgarden at {mid(ch)[0]} {mid(ch)[1]}")
        dbg(s, "force off")
        seas[name] = r
        check(f"a garden in a {name} sea is like any other: 2 or 3 kinds from the same list", r and r["built"] and set(r["kinds"]) <= set(WILD["kinds"])
              and 2 <= len(r["kinds"]) <= 3, r and (r.get("kinds"), r.get("why")))
    # a garden on a mound 5 deep: no dulse (it needs 6 above it)
    ch = NONS[3]
    mx, mz = mid(ch)
    s.cmd(f"fill {mx - 4} {FY + 1} {mz - 4} {mx + 4} {FY + 5} {mz + 4} sand")
    s.wait(0.5)
    shallow_kinds = set()
    r = dbg(s, f"wildgarden at {mx} {mz}")
    check("a garden 5 blocks under water is built (on a sand mound)", r and r["built"] and r["depth"] == 5, r)
    if r and r["built"]:
        shallow_kinds = set(r["kinds"])
        post = s.js(f"wgCol({mx}, {mz}, {r['at']['y'] + 3}, {r['at']['y'] + 1})")
        check("...no dulse there (it wants deep water); the lantern is 2 blocks under the surface (a 1-high post)",
              "dulse" not in shallow_kinds and post[1][0] == "minecraft:sea_lantern" and post[2][0] == "minecraft:mossy_stone_brick_wall", (shallow_kinds, post))

    # ------------------------------------------------------------------ 3. picking (no Sea Garden upgrade)
    s.js("clearInv(P.Tester)")
    hold_stick()
    key, px, py, pz, _ = ripe[0]
    m0, n0 = money(), count(f"ocean:{key}")
    lt = tap(px, py, pz)
    i = info(px, py, pz)
    n = count(f"ocean:{key}") - n0
    check("tapping a ripe wild plant WITHOUT the Sea Garden upgrade picks it (the table's number of crops)",
          lt["what"] == "picked" and lt.get("wild") is True and CROP[key]["crop"][0] <= n <= CROP[key]["crop"][1], (lt, n))
    check("...it is back to 'young' and still wild (no record made)", i["stage"] == 1 and i["wild"] is True and i["rec"] is None, i)
    f = farm()
    check("...the first of a kind pays the new-plant bonus and is on the Sea Garden page", money() - m0 == FARM["new_bonus"] and f["grown"].get(key) == n, (money() - m0, f["grown"]))
    check("...still nothing saved per plant", f["spots"] == [] and f["plants"] == 0, f["spots"])
    n0 = count(f"ocean:{key}")
    lt = tap(px, py, pz)
    check("tapping it again (not ripe): 'still growing', nothing lost or given", lt["what"] == "growing" and lt.get("wild") is True
          and count(f"ocean:{key}") == n0 and info(px, py, pz)["stage"] == 1, lt)
    r = s.script("ocean:garden", "grow Tester", timeout=20)
    check("...the Sea Garden's 'grow' cheat leaves wild plants alone", info(px, py, pz)["stage"] == 1, r)
    # breaking a ripe one
    if len(ripe) > 1:
        bk, bx, by, bz, _ = ripe[1]
        s.js("(S.drops = [], 1)")
        n0 = count(f"ocean:{bk}")
        tp(bx + 0.5, by + 1.6, bz + 2.5)
        s.js(f"P.Tester.breakBlock({{x:{bx}, y:{by}, z:{bz}}})")
        s.wait(1.5)
        drops = s.js("S.drops.map((d) => d[1])")
        lt = farm()["last"]
        check("breaking a ripe wild plant: its crop and a cutting, like any sea plant", lt["what"] == "broken" and lt["ripe"]
              and f"ocean:{bk}_cutting" in drops and count(f"ocean:{bk}") > n0 and info(bx, by, bz)["type"] == "minecraft:water", (lt, drops))

    # ------------------------------------------------------------------ 4. growing back
    ch = dbg(s, "farm wildfast 1")["chance"]
    mins = {k: round(2 * (sum(FARM["check"]) / 2 / 20) / ch[k] / 60, 2) for k in ch}
    check(f"a picked wild plant is ripe again in {WILD['regrow'][0]}-{WILD['regrow'][1]} minutes on average (chance per block tick)",
          all(WILD["regrow"][0] - 0.01 <= v <= WILD["regrow"][1] + 0.01 for v in mins.values()), mins)
    s.wait(6)
    check("...at normal speed it is not ripe again after a few seconds", info(px, py, pz)["stage"] < 3, info(px, py, pz))
    dbg(s, "farm wildfast 40")
    t1 = time.time()
    while info(px, py, pz)["stage"] < 3 and time.time() - t1 < 25:
        s.wait(1)
    i = info(px, py, pz)
    dbg(s, "farm wildfast 1")
    check("...its own block tick grows it back to ripe (sped up)", i["stage"] == 3 and i["wild"] and i["rec"] is None, (i, round(time.time() - t1)))
    lt = tap(px, py, pz)
    check("...and it can be picked again", lt["what"] == "picked", lt)
    # Giant Kelp put there by a command (wild): its stalks follow its look, with no record made
    kx, kz = mid(NONS[4])
    s.cmd(f'setblock {kx} {FY + 1} {kz} ocean:crop_giant_kelp ["ocean:stage"=3,"ocean:wild"=true]')
    t1 = time.time()
    col = []
    while time.time() - t1 < 12:
        s.wait(1)
        col = s.js(f"wgCol({kx}, {kz}, {FY + 5}, {FY + 1})")
        if col[2][0] == "ocean:giant_kelp_stalk":
            break
    tops = [s.js(f"wgState({kx}, {FY + j}, {kz})") for j in (2, 3, 4)]
    check("wild Giant Kelp (ripe) grows its 3 stalks with the crown on top, by its own tick",
          [t for t, _ in col] == ["minecraft:water", "ocean:giant_kelp_stalk", "ocean:giant_kelp_stalk", "ocean:giant_kelp_stalk", "ocean:crop_giant_kelp"]
          and [t and t.get("ocean:top") for t in tops] == [False, False, True], (col, tops))
    lt = tap(kx, FY + 2, kz)
    col = s.js(f"wgCol({kx}, {kz}, {FY + 4}, {FY + 1})")
    check("...a tap on its stem picks it: cut back to one stalk, still wild", lt["what"] == "picked" and [t for t, _ in col] ==
          ["minecraft:water", "minecraft:water", "ocean:giant_kelp_stalk", "ocean:crop_giant_kelp"] and info(kx, FY + 1, kz)["wild"], (lt, col))
    check("...and no record was made for it", farm()["spots"] == [], farm()["spots"])

    # ------------------------------------------------------------------ 5. the Sea Garden cap
    dbg(s, "uplevel garden 1")
    s.js("give(P.Tester, 'ocean:seaweed_cutting', 2, 0)")
    s.wait(0.2)
    gx, gz = mid(NONS[5])
    tp(gx + 0.5, FY + 2.6, gz + 2.5)
    s.js(f"tap(P.Tester, {gx}, {FY}, {gz}, 'Up')")
    s.wait(0.6)
    s.js("(P.Tester.stopInteracting(), 1)")
    f = farm()
    check("with the Sea Garden: wild plants don't count, a planted one does (with its record)", f["allowed"] == FG.GARDEN[1]["plants"]
          and f["plants"] == 1 and len(f["spots"]) == 1 and f["last"]["what"] == "planted", (f["plants"], f["spots"], f["last"]))
    i = info(gx, FY + 1, gz)
    check("...the planted one is not wild and grows by the garden clock as before", i["wild"] is False and i["rec"] is not None, i)
    dbg(s, "uplevel garden 0")

    # ------------------------------------------------------------------ 6. refusals
    def refuse(name, why, ch, setup=(), force=None):
        """Change the sea round the middle of a plain chunk (commands get x, z = that middle), then try a garden there."""
        cx_, cz_ = mid(ch)
        for c_ in setup:
            s.cmd(c_(cx_, cz_))
        s.wait(0.8)
        if force:
            dbg(s, f"force {force}")
        r_ = dbg(s, f"wildgarden at {cx_} {cz_}")
        if force:
            dbg(s, "force off")
        check(f"refused: {name}", r_ and r_["built"] is False and r_["why"] == why, r_)
        return r_

    top = FY + 34          # a glass tower round a bit of the sea, with water up to 34 blocks above the floor
    r = refuse("the sea is too deep (34 blocks of water)", "too deep", NONS[6], [
        lambda x, z: f"fill {x - 5} {FY + 1} {z - 5} {x + 5} {top} {z - 5} glass",
        lambda x, z: f"fill {x - 5} {FY + 1} {z + 5} {x + 5} {top} {z + 5} glass",
        lambda x, z: f"fill {x - 5} {FY + 1} {z - 5} {x - 5} {top} {z + 5} glass",
        lambda x, z: f"fill {x + 5} {FY + 1} {z - 5} {x + 5} {top} {z + 5} glass",
        lambda x, z: f"fill {x - 4} {SURF + 1} {z - 4} {x + 4} {top} {z + 4} water"])
    check("...quickly", r and r["ms"] <= 20, r and r["ms"])
    refuse("the water is too shallow (3 blocks)", "too shallow", NONS[7],
           [lambda x, z: f"fill {x - 4} {FY + 1} {z - 4} {x + 4} {FY + 7} {z + 4} sand"])
    r = dbg(s, f"wildgarden at {X0 + 5} {Z0 + 48}")
    check("refused: on land (the beach)", r and r["built"] is False and r["why"] == "land", r)
    refuse("not the sea (a river or lake)", "not sea", NONS[8], force="sea=false")
    refuse("something man-made in the floor (planks)", "in the way", NONS[9],
           [lambda x, z: f"setblock {x + 2} {FY} {z - 3} oak_planks"])
    refuse("something man-made on the floor (glass)", "in the way", NONS[10],
           [lambda x, z: f"setblock {x - 3} {FY + 1} {z + 1} glass"])
    refuse("the floor is too bumpy (a sand pillar 3 high)", "bumpy", NONS[11],
           [lambda x, z: f"fill {x + 1} {FY + 1} {z + 1} {x + 1} {FY + 3} {z + 1} sand"])
    gx2, gz2 = seas["warm"]["at"]["x"], seas["warm"]["at"]["z"]
    r = dbg(s, f"wildgarden at {gx2} {gz2}")
    check("refused: a garden is already there (our own blocks are man-made)", r and r["built"] is False and r["why"] == "in the way", r)

    # ------------------------------------------------------------------ 7. the cheats, the hint, /reload
    hx, hz = mid(NONS[12])
    tp(hx + 0.5, FY + 6, hz + 0.5)
    r = cheat(s, "ocean:wildgarden", "here")
    check("/scriptevent ocean:wildgarden here: a garden on the sea floor under you", r and r["built"] and r["at"]["x"] == hx and r["at"]["z"] == hz, r)
    r = cheat(s, "ocean:wildgarden", "here")
    check("...again at the same place: refused (and it says why)", r and not r["built"] and r["why"] == "in the way", r)
    tp(hx + 0.5, FY + 6, hz + 0.5)
    h = dbg(s, "wildgarden hint")
    check("the Sea Garden page line: you are at a wild sea garden", h and "You are at a wild sea garden" in h, h)
    tp(hx + 60.5, FY + 6, hz + 0.5)
    h = dbg(s, "wildgarden hint")
    near = cheat(s, "ocean:wildgarden", "near")
    check("...from further away: which way and how far the nearest one is", h and "nearest wild sea garden" in h and "blocks" in h and near and "dist" in near, (h, near))
    before = s.dump()["wildgarden"]["known"]
    looks = {(sp[1], sp[2], sp[3]): info(sp[1], sp[2], sp[3]) for sp in spots[:5]}
    s.cmd("reload")
    s.wait(8)
    s.js("refind()")
    after = s.dump()["wildgarden"]["known"]
    looks2 = {p: info(*p) for p in looks}
    check("/reload: the wild plants keep their looks and stay wild; the world still knows its gardens",
          before == after and all(looks2[p]["type"] == looks[p]["type"] and (looks2[p]["stage"] or 0) >= (looks[p]["stage"] or 0)
                                  and looks2[p]["wild"] == looks[p]["wild"] for p in looks),
          (before, after, [(looks[p]["type"], looks[p]["stage"], looks2[p]["stage"], looks2[p]["wild"]) for p in looks]))
    hold_stick()
    rp = next(((p, lk) for p, lk in looks2.items() if lk["stage"] == 3 and lk["type"] != "minecraft:water"), None)
    if rp:
        lt = tap(*rp[0])
        check("...and they can still be picked", lt["what"] == "picked", lt)

    # by the shack: build the shack last, then try right next to it
    built_sh = s.script("ocean:shack", f"at {X0 + 14} -49 {Z0 + 24} 3 Tester", timeout=30)
    s.wait(2)
    d = s.dump()
    ok = d["shack"]["site"] and d["shack"]["site"].get("built")
    check("setup: the shack is built by the test sea", ok, built_sh)
    if ok:
        r = dbg(s, f"wildgarden at {X0 + 40} {Z0 + 24}")
        check("refused: too close to the Fishing Shack", r and r["built"] is False and r["why"] == "shack", r)

    errs = s.ocean_errors()
    check("no content-log errors or warnings from our packs", not errs, errs[:6])


with OceanServer(server=SERVER, port=PORT) as srv:
    main_suite(srv)

bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s")
if bad:
    print("FAILED:\n  " + "\n  ".join(bad))
sys.exit(1 if bad else 0)
