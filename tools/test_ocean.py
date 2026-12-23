"""Tests for the Fishing Shack add-on's core: the welcome + Shack Kit, building the shack, the Tool Stand, real
fishing with the rod, the catch table's rules, the Fishing Net, Crab Traps, selling, upgrades (and what they build),
first-catch and milestone prizes, a second player arriving.  ~8 minutes.

Usage: python tools/test_ocean.py
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.catches import CATCHES, NEW_BONUS, MILESTONES, RARITY, SECRET, weight  # noqa: E402
from ocean.upgrades import UPGRADES, MARKET  # noqa: E402

PRICE = {r.get("item", f"ocean:{r['key']}"): r["price"] for r in CATCHES}
BY_KEY = {r["key"]: r for r in CATCHES}
UP = {u["key"]: u for u in UPGRADES}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)


def blk(s, p, dy=0):
    return s.js(f"block({int(p['x'] // 1)}, {int(p['y']) + dy}, {int(p['z'] // 1)})")


def inv_counts(s, name="Tester"):
    out = {}
    for it in s.js(f"inv(P.{name})"):
        if "x" in it and it.rsplit("x", 1)[-1].isdigit():
            k, n = it.rsplit("x", 1)
        else:
            k, n = it, "1"
        out[k] = out.get(k, 0) + int(n)
    return out


def money(s):
    return s.dump()["state"]["money"]


with OceanServer() as s:
    # ------------------------------------------------------------------ 1. a new player, no sea nearby: gets a kit
    s.area(-8, -8, 8, 8, "spawn")
    s.cmd("scriptevent ocean:shack far 0")         # only look nearby (the far search is tested by test_ocean_wild.py)
    s.js("spawn('Tester', 0.5, -60, 0.5)")
    for _ in range(20):
        s.wait(2)
        if "ocean:shack_kit" in s.js("inv(P.Tester)"):
            break
    inv = s.js("inv(P.Tester)")
    check("welcome gives a Catch Book", "ocean:catch_book" in inv, inv)
    check("no sea nearby -> a Fishing Shack Kit", "ocean:shack_kit" in inv, inv)
    check("no shack yet", s.dump()["shack"]["site"] is None)

    # ------------------------------------------------------------------ 2. walk to the sea, use the kit
    x, y, z = s.sea(size=80)                      # (the shack needs open sea about 34 wide and 45 out)
    s.js(f"P.Tester.teleport({{x:{x + 0.5}, y:{y}, z:{z + 0.5}}})")
    s.wait(2)
    s.js(f"P.Tester.lookAtLocation({{x:{x + 10}, y:{y - 2}, z:{z + 0.5}}})")
    slot = s.js("(() => { const c = P.Tester.getComponent('minecraft:inventory').container; for (let i = 0; i < 9; i++) if (c.getItem(i)?.typeId === 'ocean:shack_kit') return i; return -1; })()")
    s.js(f"(P.Tester.selectedSlotIndex = {slot}, P.Tester.useItemInSlot({slot}))")
    t0 = time.time()
    for _ in range(40):
        s.wait(2)
        d = s.dump()
        if d["shack"]["site"] and d["shack"]["site"].get("built"):
            break
    s.wait(2)
    print(f"the kit's shack was built after {time.time() - t0:.0f} s")
    d = s.dump()
    site = d["shack"]["site"]
    check("using the kit at the beach builds the shack", site and site.get("built"), site)
    check("the shack faces the sea (east, facing 3)", site and site["facing"] == 3, site)
    check("the deck sits on the water", site and site["y"] == y - 1, f"deck y {site and site['y']}, water top {y - 2}")
    check("the kit is used up", "ocean:shack_kit" not in s.js("inv(P.Tester)"))
    sp = d["shack"]["spots"]
    check("Tool Stand is in the shack", blk(s, sp["stand"]) == "ocean:tool_stand", blk(s, sp["stand"]))
    check("Fish Crate is in the shack", blk(s, sp["crate"]) == "ocean:fish_crate", blk(s, sp["crate"]))
    check("Shack Desk is in the shack", blk(s, sp["desk"]) == "ocean:shack_desk", blk(s, sp["desk"]))
    check("the deck under the arrive spot is planks", "planks" in blk(s, sp["arrive"], -1), blk(s, sp["arrive"], -1))
    pos = s.js("v3(P.Tester.location)")
    check("you are brought into the shack", abs(pos[0] - sp["arrive"]["x"]) < 1.5 and abs(pos[2] - sp["arrive"]["z"]) < 1.5, (pos, sp["arrive"]))
    check("the shack is your spawn point", s.js("(() => { const p = P.Tester.getSpawnPoint(); return p ? [p.x, p.y, p.z] : null })()")
          == [int(sp["arrive"]["x"] // 1), sp["arrive"]["y"], int(sp["arrive"]["z"] // 1)])
    sx, sy, sz = site["x"], site["y"], site["z"]
    print("deck plan (rows = z, x from the shore):")
    for row in s.js(f"plan({sy}, {x - 4}, {sx + 18}, {sz - 12}, {sz + 12})"):
        print("   ", row)
    print("standing level:")
    for row in s.js(f"plan({sy + 1}, {x - 4}, {sx + 18}, {sz - 12}, {sz + 12})"):
        print("   ", row)
    bridge = [s.js(f"block({bx}, {sy}, {sz})") for bx in range(x + 1, sx)]
    check("a bridge of planks joins the deck to the beach", all("planks" in b for b in bridge) and bridge, bridge)
    # (the shack faces east: shack-local (x, z) is world (sx + z, sz - x); a stilt stands under local (3, 0))
    check("stilts go down to the sea floor", s.js(f"block({sx}, {sy - 5}, {sz - 3})") == "minecraft:spruce_log",
          s.js(f"block({sx}, {sy - 5}, {sz - 3})"))
    inside = s.js(f"countBlocks('minecraft:air', {sx + 4}, {sy + 1}, {sz - 5}, {sx + 12}, {sy + 1}, {sz + 5})")
    check("the cabin is roomy: 11 x 9 inside, mostly free floor", inside >= 75, inside)
    for what, n in (("minecraft:crafting_table", 1), ("minecraft:furnace", 1), ("minecraft:chest", 2), ("minecraft:bed", 2), ("minecraft:barrel", 1)):
        got = s.js(f"countBlocks('{what}', {sx + 4}, {sy + 1}, {sz - 5}, {sx + 12}, {sy + 1}, {sz + 5})")
        check(f"in the cabin: {what[10:]} x{n}", got == n, got)
    dock = [s.js(f"block({sx + lz}, {sy}, {sz - lx})") for lz in (17, 24, 32) for lx in (-2, 0, 2)]
    check("the dock is 5 wide and 16 long", all("planks" in b for b in dock), dock)
    ladders = [s.js(f"block({sx + lz}, {sy + ly}, {sz - lx})") for lx in (-3, 3) for lz in (20, 24) for ly in (0, -1)]
    check("ladders down into the water on both sides of the dock", all(b == "minecraft:ladder" for b in ladders), ladders)
    # doors in both doorways (local z 3 = land side, z 13 = sea side): two halves each, closed
    doors = [s.js(f"block({sx + lz}, {sy + ly}, {sz})") for lz in (3, 13) for ly in (1, 2)]
    check("doors in the cabin's two doorways (so drowned stay outside)", all(b == "minecraft:spruce_door" for b in doors), doors)
    shut = s.js(f"[{sx + 3}, {sx + 13}].map(x => ow.getBlock({{x, y: {sy + 1}, z: {sz}}}).permutation.getState('open_bit'))")
    check("...and they start closed", shut == [False, False], shut)
    # a monster on Hard can break a wooden door: a door that is gone (not taken by a player) comes back
    s.cmd(f"setblock {sx + 13} {sy + 2} {sz} air")
    s.cmd(f"setblock {sx + 13} {sy + 1} {sz} air")
    s.wait(4)
    back = [s.js(f"block({sx + 13}, {sy + ly}, {sz})") for ly in (1, 2)]
    check("a broken door puts itself back", back == ["minecraft:spruce_door"] * 2, (back, s.dump()["shack"].get("doors")))
    # no drowned in this world: one that turns up (here: summoned in the sea by the dock) is taken away at once
    s.js(f"(ow.spawnEntity('minecraft:drowned', {{x: {sx + 24.5}, y: {sy - 2}, z: {sz + 5.5}}}), 1)")
    s.wait(1.5)
    left = s.js("ow.getEntities({type: 'minecraft:drowned'}).length")
    check("no drowned: one that turns up is taken away", left == 0, (left, s.dump().get("drowned")))
    bd = s.dump()["boat"]
    port = [p for p in (bd or {}).get("ports", []) if abs(p["x"] - (sx + 28)) <= 2 and abs(p["z"] - (sz + 3)) <= 2]
    check("the shack has its own Boat Port on the dock", len(port) == 1, (bd or {}).get("ports"))
    if port:
        boats = [q for q in bd["boats"] if q["port"] == port[0]["id"]]
        check("...with the Old Boat waiting", len(boats) == 1 and boats[0]["type"] == "old_boat", bd["boats"])
        if boats:
            bx_, by_, bz_ = boats[0]["at"]
            under = s.js(f"block({math.floor(bx_)}, {math.floor(by_)}, {math.floor(bz_)})")
            over = [s.js(f"block({math.floor(bx_) + dx}, {sy}, {math.floor(bz_) + dz})") for dx in (-1, 0, 1) for dz in (-1, 0, 1)]
            check("...in open water, not under a dock", all(o == "minecraft:air" for o in over) and "water" in s.js(f"block({math.floor(bx_)}, {sy - 1}, {math.floor(bz_)})"),
                  (boats[0]["at"], under, over))
        # the port grows with the Old Boat (Fix Up the Old Boat, boat.js PORT_STEPS): the shack's own port too
        # (first knock the shack dock's ladders off: a dock upgrade must hang them again)
        spots = [(sx + lz, sy + ly, sz - lx) for lx in (-3, 3) for lz in (20, 24) for ly in (0, -1)]
        for q in spots:
            s.cmd(f"setblock {q[0]} {q[1]} {q[2]} {'water' if q[1] < sy else 'air'}")
        gone = [s.js(f"block({q[0]}, {q[1]}, {q[2]})") for q in spots]
        s.script("ocean:boat", "upgrade fixup 6 Tester", timeout=15)
        s.wait(2)
        back = [s.js(f"block({q[0]}, {q[1]}, {q[2]})") for q in spots]
        check("a dock upgrade hangs the shack dock's missing ladders again", "minecraft:ladder" not in gone and back == ["minecraft:ladder"] * 8, (gone, back))
        p = next(q for q in s.dump()["boat"]["ports"] if q["id"] == port[0]["id"])
        ox, oz = [(0, 1), (-1, 0), (0, -1), (1, 0)][p["f"]]
        rx, rz = -oz, ox
        ddx, ddz = p["bx"] - 0.5 - p["x"], p["bz"] - 0.5 - p["z"]
        long = round(ddx * ox + ddz * oz) - 1
        side = -1 if -round(ddx * rx + ddz * rz) < 0 else 1
        base = (p["x"] - rx * side, p["y"] - 1, p["z"] - rz * side)

        def pa(a, r, up=0):
            q = (base[0] + ox * a + rx * r, base[1] + up, base[2] + oz * a + rz * r)
            return s.js(f"block({q[0]}, {q[1]}, {q[2]})")
        check("fixing up the Old Boat to level 6 raises the shack's Boat Port to level 6", p.get("lv") == 6 and long == 3, (p, long))
        lamp = [pa(0, -side, up) for up in (1, 2, 3, 4)]
        check("... a lamp post that lights itself at night",
              lamp[:2] == ["minecraft:spruce_fence"] * 2 and lamp[2].endswith("redstone_lamp") and lamp[3] == "minecraft:daylight_detector_inverted", lamp)
        gate = [pa(0, side, 2), pa(0, side, 3), pa(0, 0, 3), pa(0, 0, 4)]
        check("... a gate with a harbour bell on top",
              gate == ["minecraft:spruce_fence", "minecraft:stripped_spruce_log", "minecraft:stripped_spruce_log", "minecraft:bell"], gate)
        check("... room to walk under the gate from the shack's dock", [pa(0, 0, 1), pa(0, 0, 2), pa(-1, 0, 1), pa(-1, 0, 2)] == ["minecraft:air"] * 4)
        walk = [pa(a, 0) for a in range(long)]
        sides = [pa(a, r) for a in range(long) for r in (-1, 1)]
        check("... a steel walkway between fresh boards", walk == ["minecraft:iron_block"] * long and sides == ["minecraft:spruce_planks"] * (2 * long), (walk, sides))
        ends = [pa(long - 1, r, up) for r in (-1, 1) for up in (1, 2)]
        check("... a lantern on both end posts", ends == ["minecraft:spruce_fence", "minecraft:lantern"] * 2, ends)
        check("... and its ladders are still there", [pa(long - 2, 2 * r) for r in (-1, 1)] == ["minecraft:ladder"] * 2)
        print("    the shack's port, deck:", s.js(f"plan({sy}, {sx + 24}, {sx + 32}, {sz + 1}, {sz + 8})"))
        print("    ... 3 up (the gate):   ", s.js(f"plan({sy + 3}, {sx + 24}, {sx + 32}, {sz + 1}, {sz + 8})"))
        s.script("ocean:boat", "upgrade fixup 1 Tester", timeout=15)

    # ------------------------------------------------------------------ 3. the Tool Stand
    say = s.script("ocean:debug", "take rod Tester")
    check("taking a rod works", "minecraft:fishing_rod" in s.js("inv(P.Tester)"), say)
    say2 = s.script("ocean:debug", "take rod Tester")
    check("a second rod is refused", s.js("count(P.Tester, 'minecraft:fishing_rod')") == 1, say2)
    say3 = s.script("ocean:debug", "take net Tester")
    check("no net before the Fishing Net upgrade", s.js("count(P.Tester, 'ocean:fishing_net')") == 0, say3)

    # ------------------------------------------------------------------ 4. real fishing from the dock
    end = sp["dock_end"]            # the end of the dock
    s.js(f"P.Tester.teleport({{x:{end['x']}, y:{end['y']}, z:{end['z']}}})")
    s.wait(1)
    slot = s.js("(() => { const c = P.Tester.getComponent('minecraft:inventory').container; for (let i = 0; i < 36; i++) if (c.getItem(i)?.typeId === 'minecraft:fishing_rod') return i; return -1; })()")
    if slot >= 9:
        s.js(f"(() => {{ const c = P.Tester.getComponent('minecraft:inventory').container; const r = c.getItem({slot}); c.setItem({slot}, c.getItem(0)); c.setItem(0, r); return 0 }})()")
        slot = 0
    s.js(f"P.Tester.selectedSlotIndex = {slot}")
    s.js("(S.drops = [], 1)")
    before = s.dump()["me"]["caught"]
    bag0 = inv_counts(s)
    look = f"{{x:{end['x'] + 8}, y:{end['y'] - 1.5}, z:{end['z']}}}"
    s.js(f"(autoFish(P.Tester, 140, {look}).then((l) => S.fishLog = l), 1)")
    s.wait(145)
    drops = s.js("S.drops")              # junk and treasure (a stand-in is swapped before anyone else sees it)
    reels = [l for l in s.js("S.fishLog") if l[1] == "reel"]
    after = s.dump()
    caught = after["me"]["caught"] - before
    bag1 = inv_counts(s)
    gained = sum(n - bag0.get(k, 0) for k, n in bag1.items() if k in PRICE and n > bag0.get(k, 0))
    print("fishing log:", s.js("S.fishLog"))
    print("junk/treasure:", drops)
    check("the rod catches fish", caught >= 1, caught)
    check("every catch landed in the bag", gained == caught, (gained, caught))
    check("catches + junk/treasure = bites reeled in", caught + len(drops) <= len(reels) and caught + len(drops) >= len(reels) - 1,
          (caught, len(drops), len(reels)))
    check("no stand-in is left anywhere", "ocean:fish_catch" not in str(s.js("inv(P.Tester)"))
          and not s.js("ow.getEntities({type: 'minecraft:item'}).filter((e) => e.getComponent('minecraft:item').itemStack.typeId === 'ocean:fish_catch').length"))
    kinds = after["me"]["kinds"]
    check("rod catches in the (10-deep) test sea are rod + sea/deep fish only",
          all(BY_KEY[k]["how"].count("rod") and set(BY_KEY[k]["where"]) <= {"sea", "deep"} for k in kinds), kinds)

    # ------------------------------------------------------------------ 5. the catch table's rules (rolls only)
    def roll(tool, force, n=4000, luck=None):
        # (in slices of 5000: one 30000-roll answer takes ~8 s of script time, and on a busy PC the game's script
        # watchdog stopped the server - every later check then failed with "no dump")
        s.script("ocean:debug", f"force {force} Tester")
        total = {}
        for start in range(0, n, 5000):
            part = min(5000, n - start)
            for line in s.script("ocean:debug", f"roll {tool} {part} {luck if luck is not None else ''} Tester".replace("  ", " ")):
                if line.startswith("= "):
                    for k, v in json.loads(line[2:])["counts"].items():
                        total[k] = total.get(k, 0) + v
                    break
        return total

    c = roll("rod", "sea=false")
    check("river/lake (no sea): only cod and salmon", set(c) <= {"cod", "salmon"} and c, c)
    c = roll("rod", "sea")
    check("plain sea: no deep/night/boat fish", all(set(BY_KEY[k]["where"]) <= {"sea"} for k in c), c)
    check("no creature in the table needs a warm or a cold sea any more", not [r["key"] for r in CATCHES if {"warm", "cold"} & set(r["where"])])
    c = roll("rod", "sea,deep,night,boat", 30000)
    check("deep sea at night from the boat: giant squid and anglerfish bite", c.get("giant_squid") and c.get("anglerfish"), c)
    check("...and once in a while the Golden Marlin", c.get("golden_marlin", 0) > 0, c.get("golden_marlin"))
    check("...and the fish that used to need a warm sea bite there too", c.get("stingray") and c.get("angelfish"), c)
    c = roll("rod", "sea", 20000)
    check("any sea: reef sharks, yellowfin tuna and butterflyfish (once warm seas only)", c.get("reef_shark") and c.get("yellowfin_tuna") and c.get("butterflyfish"), c)
    cw = roll("rod", "sea,cold", 20000)
    cc = roll("net", "sea,warm", 8000)
    check("a cold sea has the old warm-sea fish, a warm sea the old cold-sea ones",
          cw.get("clownfish") and cw.get("lionfish") and cw.get("arctic_char") and cc.get("herring") and cc.get("lions_mane"), (cw, cc))
    c0 = roll("rod", "sea,deep", 20000, 0)
    c3 = roll("rod", "sea,deep", 20000, 3)
    rare = lambda cc: sum(v for k, v in cc.items() if BY_KEY[k]["rarity"] >= 3)
    common = lambda cc: sum(v for k, v in cc.items() if BY_KEY[k]["rarity"] == 1)
    # (since 2026-12-14 Rare or better is 38% of this water's catches with no luck at all - it can't double any
    # more: the table says 38% -> 54%, and Common ones 26% -> 12%)
    check("a lucky rod (Luck 3) finds rare fish more often, and common ones less than half as often",
          rare(c3) > rare(c0) * 1.25 and common(c3) < common(c0) * 0.6, (rare(c0), rare(c3), common(c0), common(c3)))
    c = roll("net", "sea=false")
    check("the net catches nothing outside the sea", list(c) == ["nothing"], c)
    c = roll("net", "sea,night")
    check("net catches are net creatures", c and all("net" in BY_KEY[k]["how"] for k in c), c)
    c = roll("trap", "sea")
    check("sea traps catch snow crabs (in any sea, not only a cold one)", c.get("snow_crab"), c)
    # the 2026-12-06 creatures ("more fish!")
    c = roll("trap", "sea", 8000)
    check("sea traps: clams, oysters, sea urchins, horseshoe crabs, and now and then a Clam with a Pearl",
          all(c.get(k) for k in ("clam", "oyster", "sea_urchin", "horseshoe_crab", "pearl_clam")), c)
    c = roll("net", "sea", 8000)
    check("the net scoops fish eggs, baby fish, clams and scallops", all(c.get(k) for k in ("fish_eggs", "baby_fish", "clam", "scallop")), c)
    check("...and the ones that used to need a warm or a cold sea", c.get("clownfish") and c.get("lions_mane") and c.get("herring"), c)
    c = roll("trap", "sea,deep", 8000)
    check("deep traps: blue crabs and the nautilus", c.get("blue_crab") and c.get("nautilus"), c)
    c = roll("rod", "sea", 8000)
    check("the rod in any sea: clownfish, blue tang, lionfish and whitetip reef sharks (and the Caribbean reef shark still)",
          all(c.get(k) for k in ("clownfish", "blue_tang", "lionfish", "whitetip_reef_shark", "reef_shark")), c)
    s.script("ocean:debug", "force sea Tester")

    # ------------------------------------------------------------------ 6. money, upgrades, the net
    m0 = money(s)
    s.cmd("scriptevent ocean:money 1000 Tester")
    check("money cheat adds Sand Dollars", money(s) == m0 + 1000, money(s))
    m0 = money(s)
    s.script("ocean:debug", "buy net Tester")
    check("buying the Fishing Net costs its price", money(s) == m0 - UP["net"]["prices"][0], (m0, money(s)))
    s.script("ocean:debug", "take net Tester")
    check("now the stand gives a net", s.js("count(P.Tester, 'ocean:fishing_net')") == 1)
    s.script("ocean:debug", "gearset NET_CHANCE 1 Tester")
    s.js("(() => { const c = P.Tester.getComponent('minecraft:inventory').container; for (let i = 0; i < 36; i++) if (c.getItem(i)?.typeId === 'ocean:fishing_net') { const n = c.getItem(i); c.setItem(i, c.getItem(1)); c.setItem(1, n); } P.Tester.selectedSlotIndex = 1; return 1 })()")
    s.js(f"P.Tester.lookAtLocation({{x:{end['x'] + 3}, y:{end['y'] - 1.5}, z:{end['z']}}})")
    me0 = s.dump()["me"]
    before = me0["caught"]
    s.js("P.Tester.useItemInSlot(1)")
    s.js("P.Tester.useItemInSlot(1)")       # again at once: the net is cooling down
    s.wait(3)
    d = s.dump()
    check("the net scoops up one sea creature (and only one: cooldown)", d["me"]["caught"] - before == 1, d["me"]["caught"] - before)
    netted = [k for k, n in d["me"]["kinds"].items() if n > me0["kinds"].get(k, 0)]
    check("...a net creature", len(netted) == 1 and "net" in BY_KEY[netted[0]]["how"], netted)
    s.js(f"P.Tester.lookAtLocation({{x:{end['x']}, y:{end['y'] + 10}, z:{end['z']}}})")
    s.wait(5)
    before = s.dump()["me"]["caught"]
    s.js("P.Tester.useItemInSlot(1)")
    s.wait(3)
    check("throwing the net at the sky catches nothing", s.dump()["me"]["caught"] == before)

    # ------------------------------------------------------------------ 7. crab traps
    s.script("ocean:debug", "buy traps Tester")
    s.script("ocean:debug", "take traps Tester")
    check("the stand gives 3 crab traps", s.js("count(P.Tester, 'ocean:crab_trap')") == 3, s.js("count(P.Tester, 'ocean:crab_trap')"))
    # put one in the water beside the dock: tap the dock's side
    # the post under the dock's end corner: dock-local (-2, 32), which is two blocks over from the dock-end spot
    # (0, 32) in world z, as the test shack faces east (facing 3)
    tx, ty, tz = int(end["x"] // 1), int(end["y"]) - 2, int(end["z"] // 1) + 2
    s.js("(() => { const c = P.Tester.getComponent('minecraft:inventory').container; for (let i = 0; i < 36; i++) if (c.getItem(i)?.typeId === 'ocean:crab_trap') { const n = c.getItem(i); c.setItem(i, c.getItem(2)); c.setItem(2, n); } P.Tester.selectedSlotIndex = 2; return 1 })()")
    s.js(f"P.Tester.lookAtBlock({{x:{tx}, y:{ty}, z:{tz}}})")
    s.js(f"P.Tester.useItemInSlotOnBlock(2, {{x:{tx}, y:{ty}, z:{tz}}}, mc.Direction.East)")
    s.wait(1)
    trap = (tx + 1, ty, tz)
    check("the trap went into the water beside the dock", s.js(f"block({trap[0]}, {trap[1]}, {trap[2]})") == "ocean:crab_trap",
          s.js(f"block({trap[0]}, {trap[1]}, {trap[2]})"))
    check("...and it is waterlogged", s.js(f"ow.getBlock({{x:{trap[0]}, y:{trap[1]}, z:{trap[2]}}}).isWaterlogged"))
    check("the stand knows one trap is out", len(s.dump()["traps"]["placed"]) == 1, s.dump()["traps"])
    s.script("ocean:debug", "gearset TRAP_CHANCE 1 Tester")
    ticks = [s.script("ocean:debug", f"traptick {trap[0]} {trap[1]} {trap[2]} Tester") for _ in range(4)]
    fill = s.js(f"ow.getBlock({{x:{trap[0]}, y:{trap[1]}, z:{trap[2]}}}).permutation.getState('ocean:fill')")
    check("a trap fills up to 3", fill == 3, (fill, ticks))
    before = s.dump()["me"]
    s.js("give(P.Tester, 'minecraft:stick', 1, 3)")
    s.js(f"P.Tester.useItemInSlotOnBlock(3, {{x:{trap[0]}, y:{trap[1]}, z:{trap[2]}}}, mc.Direction.Up)")
    s.wait(3)
    after = s.dump()["me"]
    check("tapping a full trap gives its 3 catches", after["caught"] - before["caught"] == 3, after["caught"] - before["caught"])
    check("...and empties it", s.js(f"ow.getBlock({{x:{trap[0]}, y:{trap[1]}, z:{trap[2]}}}).permutation.getState('ocean:fill')") == 0)
    s.cmd(f"setblock {sx} {sy + 1} {sz + 3} ocean:crab_trap")
    dry = s.script("ocean:debug", f"traptick {sx} {sy + 1} {sz + 3} Tester")
    check("a trap out of the water catches nothing", dry and dry[0] == "= false", dry)
    s.cmd(f"setblock {sx} {sy + 1} {sz + 3} air")

    # ------------------------------------------------------------------ 8. selling
    counts = inv_counts(s)
    fish = {k: n for k, n in counts.items() if k in PRICE}
    want = sum(PRICE[k] * n for k, n in fish.items())
    m0 = money(s)
    s.script("ocean:debug", "sell all Tester")
    check("selling everything pays the table's prices", money(s) - m0 == want, (money(s) - m0, want, fish))
    check("...and the fish are gone", not any(k in PRICE for k in inv_counts(s)))
    check("selling doesn't change how many you caught", s.dump()["me"]["caught"] == after["caught"])
    s.script("ocean:debug", "buy market Tester")
    s.js("give(P.Tester, 'ocean:bluefin_tuna', 4, 4)")
    m0 = money(s)
    s.script("ocean:debug", "sell held Tester")
    check("Market Stall: fish sell for more", money(s) - m0 == round(PRICE["ocean:bluefin_tuna"] * 4 * MARKET[1]), money(s) - m0)

    # ------------------------------------------------------------------ 9. upgrades that build things
    s.cmd("scriptevent ocean:money 5000 Tester")
    m0 = money(s)
    s.script("ocean:debug", "buy bunks Tester")
    s.wait(2)
    room = s.js(f"countBlocks('minecraft:bed', {sx}, {sy + 1}, {sz - 17}, {sx + 18}, {sy + 1}, {sz + 17})")
    check("there is no Bunk Room upgrade any more (nothing paid, only the shack's own bed)", money(s) == m0 and room == 2, (money(s) - m0, room))
    s.script("ocean:debug", "buy lighthouse Tester")
    s.wait(6)
    lamps = s.js(f"countBlocks('minecraft:sea_lantern', {sx}, {sy + 14}, {sz - 17}, {sx + 18}, {sy + 14}, {sz + 17})")
    check("the Lighthouse has its light at the top", lamps == 1, lamps)
    print("lighthouse side:")
    for row in s.js(f"side({sz + 13}, {sx - 2}, {sx + 18}, {sy + 20}, {sy - 2})"):
        print("   ", row)
    for row in s.js(f"side({sz - 12}, {sx - 2}, {sx + 18}, {sy + 20}, {sy - 2})"):
        print("   ", row)
    m0 = money(s)
    say = s.script("ocean:debug", "buy lighthouse Tester")
    check("a finished upgrade can't be bought again", money(s) == m0, say)
    s.cmd("scriptevent ocean:money -100000 Tester")
    say = s.script("ocean:debug", "buy rod Tester")
    check("no money, no upgrade", s.dump()["state"]["upgrades"].get("rod", 0) == 0, say)
    s.cmd("scriptevent ocean:money 60 Tester")
    s.script("ocean:debug", "buy rod Tester")
    s.script("ocean:debug", "take rod Tester")
    lure = s.js("(() => { const c = P.Tester.getComponent('minecraft:inventory').container; for (let i = 0; i < 36; i++) { const it = c.getItem(i); if (it?.typeId === 'minecraft:fishing_rod') return [it.nameTag, it.getComponent('minecraft:enchantable').getEnchantment('lure')?.level ?? 0, it.getComponent('minecraft:enchantable').getEnchantment('luck_of_the_sea')?.level ?? 0]; } return null })()")
    check("after Better Rod, the stand swaps your rod for a Lure I + Luck I rod", lure and lure[1] == 1 and lure[2] == 1, lure)

    # ------------------------------------------------------------------ 10. prizes
    m0 = money(s)
    me = s.dump()["me"]
    n0 = me["caught"]
    # (a Legendary the Tester hasn't caught yet: the crab traps emptied earlier hold a Golden Lobster about 1 time
    # in 8 since 2026-12-14, and then that one would be no "first" any more)
    gold = next(r["key"] for r in CATCHES if r["rarity"] == 5 and r["key"] not in me["kinds"])
    s.script("ocean:debug", f"catch {gold} Tester")
    prize = sum(p for t, p in MILESTONES if n0 < t <= n0 + 1)       # (a total prize may land on the same catch)
    check(f"the first Legendary of a kind ({gold}) pays the legendary bonus", money(s) - m0 == NEW_BONUS[5] + prize, (money(s) - m0, prize))
    m0 = money(s)
    n0 = s.dump()["me"]["caught"]
    s.script("ocean:debug", f"catch {gold} Tester")
    prize = sum(p for t, p in MILESTONES if n0 < t <= n0 + 1)
    check("the second one pays no bonus", money(s) - m0 == prize, (money(s) - m0, prize))
    me = s.dump()["me"]
    nxt = next((t, p) for t, p in MILESTONES if t > me["caught"])
    m0 = money(s)
    known = set(me["kinds"])
    for _ in range(nxt[0] - me["caught"]):
        s.script("ocean:debug", "catch cod Tester")
    gain = money(s) - m0 - (NEW_BONUS[1] if "cod" not in known else 0)
    check(f"reaching {nxt[0]} catches pays {nxt[1]}", gain == nxt[1], gain)
    check("the scoreboard shows your catches", s.js("mc.world.scoreboard.getObjective('ocean_caught').getScore(P.Tester)") == s.dump()["me"]["caught"])

    # ------------------------------------------------------------------ 10b. the super-rare tiers (rarity 6-10)
    WORDS = ("sea", "deep", "warm", "cold", "night", "boat")

    def roll_rare(tool, where, n=1500, luck=0):
        """Rolls among the super-rare tiers only (debug roll's min rarity 6), every place word set true or false."""
        s.script("ocean:debug", "force " + ",".join(w if w in where else f"{w}=false" for w in WORDS) + " Tester")
        total = {}
        for start in range(0, n, 5000):      # (in slices, like roll() above)
            for line in s.script("ocean:debug", f"roll {tool} {min(5000, n - start)} {luck} 6 Tester"):
                if line.startswith("= "):
                    for k, v in json.loads(line[2:])["counts"].items():
                        total[k] = total.get(k, 0) + v
                    break
        return total

    check("RARITY has ten tiers: Mythical, Cosmic, Secret, Celestial, Godly above Legendary, each rarer than the last",
          [RARITY[k]["name"] for k in range(6, 11)] == ["Mythical", "Cosmic", "Secret", "Celestial", "Godly"]
          and all(RARITY[k + 1]["weight"] < RARITY[k]["weight"] for k in range(1, 10)) and set(NEW_BONUS) == set(RARITY),
          [(k, RARITY[k]["weight"]) for k in RARITY])
    rare_rows = [r for r in CATCHES if r["rarity"] >= 6]
    check("5-8 creatures in every super-rare tier, on rod, net and trap (2-4 until 2026-12-18)",
          all(5 <= sum(r["rarity"] == t for r in rare_rows) <= 8 for t in range(6, 11))
          and {"rod", "net", "trap"} <= {t for r in rare_rows for t in r["how"]}, [(r["key"], r["rarity"]) for r in rare_rows])
    places = sorted({(t, tuple(r["where"])) for r in rare_rows for t in r["how"]})
    for tool, where in places:
        want = {r["key"] for r in rare_rows if tool in r["how"] and set(r["where"]) <= set(where)}
        c = roll_rare(tool, set(where))
        check(f"super-rare: {tool} in {'+'.join(where)} -> {sorted(want)} (and only those)", set(c) == want, c)
    c = roll_rare("rod", {"sea"})
    c2 = roll_rare("net", {"sea", "warm"})
    check("no super-rare creature in a plain shallow sea by day (rod, net) - warm or not", list(c) == ["nothing"] and list(c2) == ["nothing"], (c, c2))
    # luck helps the new tiers only as much as Legendary (catches.LUCK_TOP): their shares among themselves don't move
    place = {"sea", "deep", "night", "boat"}
    rows = [r for r in rare_rows if "rod" in r["how"] and set(r["where"]) <= place]
    n = 20000
    c = roll_rare("rod", place, n, 30)
    want = {r["key"]: weight(r, 30) / sum(weight(q, 30) for q in rows) for r in rows}
    worst = max(abs(c.get(k, 0) / n - p) for k, p in want.items())
    check("Luck 30: the Godly Leviathan's share among the deep-night-boat super-rares is capped like a Legendary's",
          worst < 0.012 and abs(want["leviathan"] - RARITY[10]["weight"] / sum(RARITY[r["rarity"]]["weight"] * r.get("boost", 1) for r in rows)) < 0.001,
          {k: (round(c.get(k, 0) / n, 3), round(p, 3)) for k, p in want.items()})
    s.script("ocean:debug", "force sea Tester")

    def book(key):
        for line in s.script("ocean:debug", f"book {key} Tester"):
            if line.startswith("= "):
                return json.loads(line[2:])
        return None
    e = book("barreleye")
    check("Secret tier: an uncaught one shows as ??? - no name, no picture, no hint",
          e and "???" in e["label"] and "Barreleye" not in json.dumps(e) and "Hint" not in e["text"]
          and e["icon"].endswith("/unknown") and "Secret" in e["label"], e)
    e = book("baby_kraken")
    check("...while an uncaught Mythical still shows its shadow and a hint", e and "Hint" in e["text"] and "shadow_baby_kraken" in e["icon"], e)
    check("a Legendary catch is not a super-rare big moment", all(b["rarity"] >= 6 for b in s.dump()["bigCatches"]), s.dump()["bigCatches"])
    for key, tier in (("barreleye", SECRET), ("leviathan", 10)):
        m0, n0 = money(s), s.dump()["me"]["caught"]
        s.script("ocean:debug", f"catch {key} Tester")
        prize = sum(p for t, p in MILESTONES if n0 < t <= n0 + 1)
        check(f"first {key}: the {RARITY[tier]['name']} bonus ({NEW_BONUS[tier]}) is paid", money(s) - m0 == NEW_BONUS[tier] + prize,
              (money(s) - m0, prize))
        big = s.dump()["bigCatches"]
        check(f"...and the {key} is announced to everyone (big moment)", len(big) and big[-1]["key"] == key and big[-1]["rarity"] == tier, big)
    e = book("barreleye")
    check("once caught, the Secret one shows its name, picture and fact",
          e and "Barreleye" in e["label"] and "see-through head" in e["text"] and e["icon"].endswith("/barreleye"), e)
    check("the new items exist (Leviathan in the bag)", s.js("count(P.Tester, 'ocean:leviathan')") >= 1)

    # ------------------------------------------------------------------ 11. a second player joins
    s.js("spawn('Second', 0.5, -60, 0.5)")
    s.wait(8)
    pos = s.js("v3(P.Second.location)")
    check("a new player is brought to the shack", abs(pos[0] - sp["arrive"]["x"]) < 1.5 and abs(pos[2] - sp["arrive"]["z"]) < 1.5, pos)
    check("...with a Catch Book", "ocean:catch_book" in s.js("inv(P.Second)"))

    # ------------------------------------------------------------------ 12. one price list for everybody
    def prices(who):
        for line in s.script("ocean:debug", f"prices {who}"):
            if line.startswith("= "):
                return json.loads(line[2:])

    mine, theirs = s.dump()["me"]["kinds"], s.dump("Second")["me"]["kinds"]
    lt, ls = prices("Tester"), prices("Second")
    check("the new player has caught nothing, yet their price list shows every kind the first player caught",
          len(mine) > 5 and not theirs and ls and set(mine) <= set(ls), (len(mine), theirs, ls and len(ls)))
    check("...it is the very same list for both, cheapest first", lt == ls and [BY_KEY[k]["price"] for k in ls] == sorted(BY_KEY[k]["price"] for k in ls),
          (lt, ls))
    check("...and every kind sold at the crate is on it (the bluefin tuna was only ever given, never caught)",
          "bluefin_tuna" in ls, ls)
    new = next(r for r in CATCHES if r["key"] not in ls and "item" not in r and r["rarity"] <= 3)
    s.js(f"give(P.Second, 'ocean:{new['key']}', 2, 5)")
    s.js("P.Second.selectedSlotIndex = 5")
    m0 = money(s)
    sold = s.script("ocean:debug", "sell held Second")
    lt2 = prices("Tester")
    check(f"the new player sells a kind nobody has caught ({new['key']}): the first player's list has its price now",
          money(s) - m0 == round(new["price"] * 2 * MARKET[s.dump()["state"]["upgrades"].get("market", 0)]) and new["key"] in lt2 and len(lt2) == len(lt) + 1, (sold, money(s) - m0, lt2))
    check("...the Catch Books stay each player's own (selling is not catching)",
          new["key"] not in s.dump()["me"]["kinds"] and not s.dump("Second")["me"]["kinds"], s.dump("Second")["me"])
    check("the shared list is saved in the world", new["key"] in s.dump()["known"] and set(mine) <= set(s.dump()["known"]), s.dump()["known"])

    errs = s.ocean_errors()
    check("no content-log errors from our packs", not errs, errs[:8])

print()
fails = [n for n, ok in results if not ok]
print(f"{len(results) - len(fails)}/{len(results)} passed")
for n in fails:
    print("  FAILED:", n)
sys.exit(1 if fails else 0)
