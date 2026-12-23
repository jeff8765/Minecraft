"""Fishing Shack tests: Building Upgrades (OceanAddon/behavior_pack/scripts/buildings.js, tools/ocean/buildings_gen.py,
tools/ocean/building_plan.py, the small hook in scripts/restaurant.js).

A flat world with a test sea, the shack built on it (facing east), one simulated player. Blocks are tapped for real
(useItemInSlotOnBlock) for the Cosy Stove, the Telescope and the Fog Horn; buying goes through
/scriptevent ocean:debug buildings buy <key> (the same code as the page's "Buy it!" button).

Usage: python tools/test_ocean_buildings.py [server-folder] [port] [--real | --real-only]

    1  a new shack has none of it; the Lighthouse's and the Restaurant's upgrades are not offered (and can't be bought)
       before the building is; not enough money = nothing happens
    2  the cabin: Cosy Stove (price, the blocks, the chimney through the old roof; a real tap: a hot supper for
       everybody near, then a wait), Upstairs Bedroom (price, every block of the plan, the ground floor untouched,
       the chimney goes up through the new roof, the Tester walks up the stairs), sleeping up there = well rested
       (+luck by day, gone at nightfall), Trophy Wall (price, signs, prizes, a real catch, the mounted trophies)
    3  the Lighthouse: Brighter Lamp x3 (prices, blocks, +1/+2/+3 luck at night only, the beam), Telescope (a real tap;
       the report: what bites, the super-rare guide), Fog Horn (a real tap: a shoal of creatures that live here at the
       dock's end; the wait), the door and the way across stay free
    4  the Restaurant: More Tables x2 (blocks; every new chair gets a customer who walks there and sits; more customers
       at once), Music Corner (the tune plays while open; customers wait 1.5 x as long), Ice Cream Stand (a happy
       customer pays extra on the way out)
    5  /reload: everything remembered, no doubled trophies; mending puts broken upgrade blocks back; a building built
       again gets its upgrades back
    6  no content-log errors from our packs
  --real: a COPY of the newest real world: every upgrade bought there lands as the plan says; no errors
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402
from ocean import shack, building_plan as BP, buildings_gen as G, restaurant_gen as RG  # noqa: E402
from ocean.catches import CATCHES  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_plains"
PORT = int(args[1]) if len(args) > 1 else 19410
REAL = "--real" in sys.argv
UP = {u["key"]: u for u in UPGRADES}
BU = {u["key"]: u for u in G.B_UPGRADES}
_dive = (Path(__file__).resolve().parent.parent / "OceanAddon/behavior_pack/scripts/dive_table.js").read_text(encoding="utf-8")
SW = {r["key"]: r for r in json.loads(_dive[_dive.index("export const SWIMMERS = ") + 24:_dive.index("];", _dive.index("export const SWIMMERS = ")) + 1])}
BY_KEY = {r["key"]: r for r in CATCHES}
RARE3 = next(r["key"] for r in CATCHES if r["rarity"] == 3)
VEC = {"+x": (1, 0), "-x": (-1, 0), "+z": (0, 1), "-z": (0, -1)}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def dbg(s, cmd, player="Tester"):
    for line in s.script("ocean:debug", f"{cmd} {player}".strip(), timeout=30):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


class Plan:
    """The blocks the plan says, part after part, as the builders put them (doors and beds take two squares)."""

    def __init__(self, parts):
        self.v = {}
        for p in parts:
            self.add(p)

    def add(self, name):
        for spec, x0, y0, z0, x1, y1, z1 in shack.PARTS[name]:
            bid = spec if isinstance(spec, str) else spec[1]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        self.v[(x, y, z)] = bid
                        if isinstance(spec, tuple) and spec[0] == "door":
                            self.v[(x, y + 1, z)] = bid
                        if isinstance(spec, tuple) and spec[0] == "bed":
                            dx, dz = VEC[spec[2]]
                            self.v[(x + dx, y, z + dz)] = bid

    def samples(self, name):
        """Squares of a part to look at: every one of a small box, the corners and middle of a big one."""
        out = []
        for spec, x0, y0, z0, x1, y1, z1 in shack.PARTS[name]:
            if (x1 - x0 + 1) * (y1 - y0 + 1) * (z1 - z0 + 1) <= 8:
                out += [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]
            else:
                out += [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
                out.append(((x0 + x1) // 2, (y0 + y1) // 2, (z0 + z1) // 2))
        return list(dict.fromkeys(out))


def suite(s, site, me, real=False):
    """Everything that works the same on the test sea and on a copy of the real world."""
    f = site["facing"]

    def world(lx, ly, lz):
        dx, dz = turn(lx, lz, f)
        return (site["x"] + dx, site["y"] + ly, site["z"] + dz)

    def centre(lx, ly, lz):
        x, y, z = world(lx, ly, lz)
        return (x + 0.5, y, z + 0.5)

    def blocks(squares):
        out = []
        for i in range(0, len(squares), 14):
            chunk = [list(world(*q)) for q in squares[i:i + 14]]
            out += s.js(f"{json.dumps(chunk, separators=(',', ':'))}.map(c=>block(...c))")
        return out

    def matches(plan, name):
        sq = plan.samples(name)
        got = blocks(sq)
        bad = [(q, plan.v.get(q, "?"), g) for q, g in zip(sq, got) if plan.v.get(q, "minecraft:air") != g]
        return not bad, bad[:6], len(sq)

    def money():
        return s.dump()["state"]["money"]

    def bd():
        return dbg(s, "buildings info")

    def tp(lx, ly, lz):
        x, y, z = centre(lx, ly, lz)
        s.js(f"(P.Tester.teleport({{x:{x},y:{y},z:{z}}}), 1)")
        s.wait(0.6)

    def tap(lx, ly, lz):
        x, y, z = world(lx, ly, lz)
        s.js("give(P.Tester, 'minecraft:stick')")
        s.wait(0.6)
        r = s.js(f"tap(P.Tester, {x}, {y}, {z})")
        s.wait(1.2)
        return r

    def buy(key, expect_price=True):
        m0 = money()
        lv0 = (bd()["up"].get(key) or 0)
        say = dbg(s, f"buildings buy {key}")
        s.wait(1)
        lv1 = (bd()["up"].get(key) or 0)
        paid = m0 - money()
        price = BU[key]["prices"][lv0] if lv0 < len(BU[key]["prices"]) else None
        # (a real world earns money by itself - aquarium visitors, ride tips, the crew's sales - so on a copy of one a
        # little income may land between the two looks at the money; the flat test world checks the exact price)
        if real and price is not None and price - 100 <= paid < price:
            paid = price
        return say, lv1 == lv0 + 1, paid, price

    plan = Plan(me["parts"])
    tag = "real copy: " if real else ""

    # ---------------------------------------------------------------- 1. nothing yet
    lst = dbg(s, "buildings list")
    has_lh = (me["upgrades"].get("lighthouse") or 0) > 0
    has_rs = (me["upgrades"].get("restaurant") or 0) > 0
    names = [b for b, _ in lst] if lst else None
    check(tag + "the page lists the cabin always, the Lighthouse / Restaurant only when bought",
          names == ["cabin"] + (["lighthouse"] if has_lh else []) + (["restaurant"] if has_rs else []), lst)
    if not real:
        st = blocks([BP.STOVE, BP.TELESCOPE, BP.HORN, BP.CART, BP.JUKEBOX])
        check("a new shack has none of the upgrades' blocks", not any(b.startswith("ocean:") or b == "minecraft:jukebox" for b in st), st)
        s.cmd("scriptevent ocean:money 5000 Tester")
        m0 = money()
        say = dbg(s, "buildings buy lh_lamp")
        say2 = dbg(s, "buildings buy rs_tables")
        check("the Lighthouse's and the Restaurant's upgrades can't be bought before the building",
              say and "first" in say and say2 and "first" in say2 and money() == m0 and not bd()["up"], (say, say2))

    # ---------------------------------------------------------------- 2. the cabin
    s.cmd("scriptevent ocean:money 20000 Tester")
    tp(0, 1, 8)
    if not real:
        m = money()
        s.cmd(f"scriptevent ocean:money -{m} Tester")
        poor = dbg(s, "buildings buy cabin_stove")
        check("not enough Sand Dollars: nothing is bought", poor and "Not enough" in poor and not bd()["up"].get("cabin_stove"), poor)
        s.cmd(f"scriptevent ocean:money {m} Tester")

    say, ok, paid, price = buy("cabin_stove")
    s.wait(4)
    plan.add("cabin_stove")
    plan.add("cabin_chimney_low")
    good, bad, n = matches(plan, "cabin_stove")
    good2, bad2, _ = matches(plan, "cabin_chimney_low")
    check(tag + "Cosy Stove: costs what the table says; the stove and its chimney up through the old roof, as the plan says",
          ok and paid == price and good and good2, (say, paid, price, bad, bad2))
    # a real tap: a hot supper for everybody near
    tp(-3, 1, 11)
    s.js("(P.Tester.removeEffect('water_breathing'), P.Tester.removeEffect('night_vision'), 1)")
    tap(*BP.STOVE)
    eff = {e[0]: e[1] for e in s.js("effects(P.Tester)")}
    secs = G.STOVE["secs"] * 20
    check(tag + "a real tap on the Cosy Stove: a hot supper (full tummy; breathe and see underwater for 3 minutes)",
          "water_breathing" in eff and eff["water_breathing"] > secs - 200 and "night_vision" in eff and ("saturation" in eff or "regeneration" in eff),
          eff)
    first = bd()["stove"]["last"]
    s.js("(P.Tester.removeEffect('water_breathing'), 1)")
    s.wait(0.8)
    tap(*BP.STOVE)
    eff2 = {e[0]: e[1] for e in s.js("effects(P.Tester)")}
    info = bd()
    # (a real world may give a few seconds of water breathing from elsewhere: a new supper would be ~3600 ticks)
    check(tag + "...tapped again straight away: the next supper is still cooking (nothing given)",
          eff2.get("water_breathing", 0) < secs - 400 and info["stove"]["last"] == first and info["stove"]["wait"] > G.STOVE["every"] - 10,
          (eff2, first, info["stove"]))

    say, ok, paid, price = buy("cabin_upstairs")
    s.wait(10)
    plan.add("cabin_upstairs")
    plan.add("cabin_chimney_up")
    good, bad, n = matches(plan, "cabin_upstairs")
    good2, bad2, _ = matches(plan, "cabin_chimney_up")
    check(tag + f"Upstairs Bedroom: costs what the table says; every part of the plan is there ({n} squares looked at)",
          ok and paid == price and good, (say, paid, price, bad))
    check(tag + "...and the stove's chimney now goes up through the new roof", good2, bad2)
    ground = blocks([(-4, 1, 12), (-2, 1, 12), (0, 1, 13), (0, 1, 12), (5, 1, 10), (6, 1, 8), (0, 1, 4), (0, 1, 3)])
    want = [plan.v.get(q, "minecraft:air") for q in [(-4, 1, 12), (-2, 1, 12), (0, 1, 13), (0, 1, 12), (5, 1, 10), (6, 1, 8), (0, 1, 4), (0, 1, 3)]]
    check(tag + "...the ground floor is as it was: both chests, the dock door, the way to it, the bed, the side door",
          ground == want, list(zip(ground, want)))
    # the Tester walks up the stairs
    tp(5, 1, 12)
    x, y, z = centre(0, 5, 12)
    s.js(f"(P.Tester.moveToLocation({{x:{x},y:{y},z:{z}}}), 1)")
    s.wait(6)
    pos = s.js("v3(P.Tester.location)")
    s.js("(P.Tester.stopMoving(), 1)")
    check(tag + "you can walk up the stairs inside to the Upstairs Bedroom", pos and abs(pos[1] - (site["y"] + 5)) < 0.6, (pos, site["y"] + 5))

    # sleeping up there: well rested
    if not real:
        s.cmd("time set 1000")
        s.wait(1)
        L0 = dbg(s, "buildings telescope")["ctx"]["luck"]
        dbg(s, "buildings rest on")
        s.wait(1.5)
        L1 = dbg(s, "buildings telescope")["ctx"]["luck"]
        check("well rested (Upstairs Bedroom): +1 luck for every catch by day", L1 - L0 == G.REST["luck"], (L0, L1))
        s.cmd("time set 14000")
        s.wait(2)
        r = dbg(s, "buildings rest")
        check("...and it is used up at nightfall", r and not r["on"], r)
        s.cmd("gamerule dodaylightcycle true")      # (the night is only skipped while time runs)
        s.cmd("time set 13000")
        tp(-3, 5, 6)
        bx, by, bz = world(-4, 5, 5)
        s.js(f"(P.Tester.interactWithBlock({{x:{bx},y:{by},z:{bz}}}), 1)")
        s.wait(1.5)
        r1 = dbg(s, "buildings rest")
        slept = r1 and r1.get("sleeping")
        t0 = time.time()
        while time.time() - t0 < 15:
            s.wait(1)
            r2 = dbg(s, "buildings rest")
            if r2 and not r2.get("sleeping"):
                break
        s.wait(1.5)
        r2 = dbg(s, "buildings rest")
        check("a real sleep in an upstairs bed: the night is skipped, and everybody is well rested in the morning",
              slept and r1["upstairs"] and r2 and r2["on"] and r2["seenDay"], (r1, r2))
        dbg(s, "buildings rest off")
        s.cmd("gamerule dodaylightcycle false")
        s.cmd("time set 1000")

    # the Trophy Wall
    say, ok, paid, price = buy("cabin_trophies")
    s.wait(4)
    plan.add("cabin_trophies")
    good, bad, n = matches(plan, "cabin_trophies")
    check(tag + "Trophy Wall: costs what the table says; the dark board and the five signs as the plan says",
          ok and paid == price and good, (say, paid, price, bad))
    if not real:
        signs = dbg(s, "buildings signs")
        check("...the signs say 'nothing yet' while the wall is empty", signs and all("nothing yet" in (t or "") for t in signs), signs)
        m0 = money()
        took = dbg(s, "buildings trophy cod 50 Alice")
        m1 = money()
        check("the first catch takes the Rarest, Biggest and Tiniest trophies and wins three prizes",
              sorted(took or []) == ["biggest", "rarest", "tiniest"] and m1 - m0 == 3 * G.TROPHY["prize"], (took, m1 - m0))
        m1 = money()
        took2 = dbg(s, "buildings trophy cod 70 Bob")
        m2 = money()
        took3 = dbg(s, "buildings trophy cod 60 Cara")
        check("a bigger one of the same kind takes Biggest (one prize) and Rarest (the bigger of the rarest kind: no prize); a middling one nothing",
              sorted(took2 or []) == ["biggest", "rarest"] and m2 - m1 == G.TROPHY["prize"] and took3 == [], (took2, m2 - m1, took3))
        took4 = dbg(s, f"buildings trophy {RARE3} 3 Dad")
        check("a rarer catch takes Rarest (and Tiniest: it is smaller) and goes up as the Newest Rare One",
              sorted(took4 or []) == ["newest", "rarest", "tiniest"], took4)
        # a real catch (through the game's own catch code)
        tp(0, 1, 30)
        r = dbg(s, "catch sea_pig")
        s.wait(2)
        info = bd()
        check("a real catch of a Secret creature goes on the wall: Rarest and Newest Rare One, by the Tester",
              info["trophies"].get("rarest", {}).get("k") == "sea_pig" and info["trophies"]["rarest"]["who"] == "Tester"
              and info["trophies"]["newest"]["k"] == "sea_pig", (r, info["trophies"]))
        s.wait(3)
        dbg(s, "buildings sync")
        signs = dbg(s, "buildings signs")
        check("...the signs say what is up there, how big and who caught it",
              signs and "Sea Pig" in signs[0] and "Tester" in signs[0] and "Bob" in signs[1] and "Dad" in signs[2], signs)
        mobs = bd()["mobs"]
        slots = sorted(m["tag"].split(":")[0] for m in mobs)
        where = {}
        for t in BP.TROPHY_SLOTS:
            x0, y0, z0 = world(*t["fish"])
            where[t["key"]] = (x0, y0, z0)
        inside = all(
            abs(m["at"][1] - (where[m["tag"].split(":")[0]][1] + G.TROPHY["lift"])) < 0.05
            and min(abs(m["at"][0] - where[m["tag"].split(":")[0]][0] - k) for k in (0, 1)) <= 1.0
            and min(abs(m["at"][2] - where[m["tag"].split(":")[0]][2] - k) for k in (0, 1)) <= 1.0
            for m in mobs)
        check("four mounted trophies hang on the wall, one per sign, each the right creature, in its square",
              slots == ["biggest", "newest", "rarest", "tiniest"] and inside, mobs)

    # ---------------------------------------------------------------- 3. the Lighthouse
    if not has_lh:
        s.cmd(f"scriptevent ocean:money {UP['lighthouse']['prices'][0]} Tester")
        dbg(s, "buy lighthouse")
        s.wait(10)
        plan.add("lighthouse")
    lst = dbg(s, "buildings list")
    check(tag + "once the Lighthouse is bought, its upgrades are on the page", lst and "lighthouse" in [b for b, _ in lst], lst)
    for lv in range(3):
        say, ok, paid, price = buy("lh_lamp")
        s.wait(3)
        plan.add(f"lh_lamp_{lv + 1}")
        good, bad, n = matches(plan, f"lh_lamp_{lv + 1}")
        check(tag + f"Brighter Lamp {lv + 1}: costs {price}; its lights as the plan says", ok and paid == price and good, (say, paid, bad))
    if not real:
        s.cmd("time set 18000")
        s.wait(1.5)
        n3 = dbg(s, "buildings telescope")["ctx"]["luck"]
        dbg(s, "buildings set lh_lamp 0")
        n0 = dbg(s, "buildings telescope")["ctx"]["luck"]
        dbg(s, "buildings set lh_lamp 1")
        n1 = dbg(s, "buildings telescope")["ctx"]["luck"]
        dbg(s, "buildings set lh_lamp 3")
        s.cmd("time set 1000")
        s.wait(1.5)
        d3 = dbg(s, "buildings telescope")["ctx"]["luck"]
        dbg(s, "buildings set lh_lamp 0")
        d0 = dbg(s, "buildings telescope")["ctx"]["luck"]
        dbg(s, "buildings set lh_lamp 3")
        check("Brighter Lamp: +1 luck at night at level 1, +3 at level 3; nothing by day",
              n1 - n0 == G.LAMP["luck"][0] and n3 - n0 == G.LAMP["luck"][2] and d3 == d0, (n0, n1, n3, d0, d3))
        s.cmd("time set 18000")
        tp(-9, 1, 8)
        s.wait(2)
        b1 = bd()["beam"]
        s.wait(2)
        b2 = bd()["beam"]
        s.cmd("time set 1000")
        s.wait(1)
        b3 = bd()["beam"]
        check("the lamp's beam sweeps round at night (32 blocks at level 3), not by day",
              b1["on"] and b2["steps"] > b1["steps"] and b2["a"] != b1["a"] and b1["len"] == G.LAMP["beam"][2] and not b3["on"], (b1, b2, b3))

    say, ok, paid, price = buy("lh_telescope")
    s.wait(3)
    plan.add("lh_telescope")
    good, bad, n = matches(plan, "lh_telescope")
    check(tag + "Telescope: costs what the table says; the telescope in the lamp room and its sign, as the plan says", ok and paid == price and good, (say, paid, bad))
    tp(BP.LH_X, 14, BP.LH_Z)
    tap(*BP.TELESCOPE)
    rep = dbg(s, "buildings telescope")
    tot = sum(p for _, p in rep["biting"])
    rare6 = [r for r in CATCHES if r["rarity"] >= 6]
    guide = rep["guide"]
    check(tag + "the Telescope: what bites by the dock now (the most likely first, as %), what swims near",
          rep["biting"] and 0 < tot <= 100.01 and all(a[1] >= b[1] for a, b in zip(rep["biting"], rep["biting"][1:])) and isinstance(rep["seen"], dict),
          (rep["biting"], rep["rare"], rep["seen"]))
    if not real:
        check("...and where every super-rare creature lives (a Secret one nobody caught is '???'; none is 'not your sea' any more)",
              len(guide) == len(rare6) and any(g["hidden"] for g in guide) and not next(g for g in guide if g["key"] == "sea_pig")["hidden"]
              and not any("away" in g for g in guide) and not [r["key"] for r in rare6 if {"warm", "cold"} & set(r["where"])], guide)

    say, ok, paid, price = buy("lh_horn")
    s.wait(3)
    plan.add("lh_horn")
    good, bad, n = matches(plan, "lh_horn")
    free = blocks([(BP.LH_X1, 1, BP.LH_Z), (BP.LH_X1, 2, BP.LH_Z), (BP.LH_X1 + 1, 1, BP.LH_Z), (-9, 1, BP.LH_Z - 1), (-9, 1, BP.LH_Z), (-9, 1, BP.LH_Z + 1)])
    check(tag + "Fog Horn: costs what the table says; the horn and its sign as the plan says; the Lighthouse door and the way across stay free",
          ok and paid == price and good and "door" in free[0] and "door" in free[1] and all(b == "minecraft:air" for b in free[2:]), (say, paid, bad, free))
    if not real:
        tp(-9, 1, BP.LH_Z + 1)
        before = s.js("near('ocean_swimmer', {}, {}, {}, 30).length".format(*centre(-1, -2, 38)))
        tap(*BP.HORN)
        s.wait(1)
        info = bd()
        h = info["horn"]
        after = s.js("near('ocean_swimmer', {}, {}, {}, 30).length".format(*centre(-1, -2, 38)))
        came = (h["last"] or {}).get("came", {})
        n = sum(came.values())
        live_ok = all(SW.get(k, {}).get("rarity", 9) <= G.HORN["top"] and not SW.get(k, {}).get("crawler") for k in came) if SW else True
        check("a real tap on the Fog Horn: BWAAAMP, a shoal (one kind 4-6 and a few others, none rarer than Legendary) at the dock's end",
              h["last"] and h["last"]["ok"] and G.HORN["main"][0] + G.HORN["extra"][0] <= n <= G.HORN["main"][1] + G.HORN["extra"][1]
              and max(came.values()) >= G.HORN["main"][0] and after - before >= n - 1 and live_ok, (h, before, after))
        tap(*BP.HORN)
        h2 = bd()["horn"]
        check("...tapped again: the horn has to get its breath back (90 s); nothing comes", h2["wait"] > G.HORN["every"] - 10 and h2["last"]["came"] == came, h2)

    # ---------------------------------------------------------------- 4. the Restaurant
    if not has_rs:
        s.cmd(f"scriptevent ocean:money {UP['restaurant']['prices'][0]} Tester")
        dbg(s, "buy restaurant")
        s.wait(10)
        plan.add("restaurant")
    for lv in range(2):
        say, ok, paid, price = buy("rs_tables")
        s.wait(3)
        plan.add(f"rs_tables_{lv + 1}")
        good, bad, n = matches(plan, f"rs_tables_{lv + 1}")
        check(tag + f"More Tables {lv + 1}: costs {price}; two tables and four chairs as the plan says", ok and paid == price and good, (say, paid, bad))
    for key, part, what in (("rs_music", "rs_music", "the jukebox and note block"), ("rs_icecream", "rs_icecream", "the Ice Cream Cart")):
        say, ok, paid, price = buy(key)
        s.wait(3)
        plan.add(part)
        good, bad, n = matches(plan, part)
        check(tag + f"{BU[key]['name']}: costs what the table says; {what} as the plan says", ok and paid == price and good, (say, paid, bad))
    if not real:
        tp(15, 1, 20)
        dbg(s, "restaurant open")
        s.wait(2)
        info = bd()
        check("More Tables 2: 16 chairs, up to 2 more customers at once, coming 0.7 x as long apart",
              info["tables"] == {"seats": 8, "more": 2, "every": G.TABLES["every"][2]}, info["tables"])
        # every chair gets a customer: they all walk to their chairs and sit
        dbg(s, "restaurant set EVERY 600,600")
        dbg(s, "restaurant sweep")
        nos = []
        for i in range(16):
            nos.append(dbg(s, "restaurant guest sandwich"))
            s.wait(0.3)
        s.wait(1)
        extra = dbg(s, "restaurant guest sandwich")
        t0 = time.time()
        while time.time() - t0 < 60:
            s.wait(3)
            gs = s.dump()["restaurant"]["guests"]
            if gs and all(q["state"] not in ("coming",) and not q["walking"] for q in gs):
                break
        gs = s.dump()["restaurant"]["guests"]
        seats = sorted(q["seat"] for q in gs)
        check("every chair (the eight old ones and the eight new ones) gets a customer, who walks there and sits down",
              seats == list(range(16)) and all(q["state"] != "coming" and not q["walking"] for q in gs),
              [(q["seat"], q["state"], q["walking"]) for q in gs])
        check("...and a 17th customer finds no free chair", extra and not extra.get("ok"), (extra, [g and g.get("seat") for g in nos]))
        dbg(s, "restaurant close")
        s.wait(3)
        dbg(s, "restaurant sweep")
        s.wait(2)
        # more at once: customers come by themselves, up to MOST + 2
        dbg(s, "restaurant set EVERY 1,1")
        dbg(s, "restaurant open")
        t0 = time.time()
        most = 0
        while time.time() - t0 < 50:
            s.wait(3)
            gs = [q for q in s.dump()["restaurant"]["guests"] if q["state"] != "leaving"]
            most = max(most, len(gs))
            if most >= RG.R["MOST"] + 2:
                s.wait(6)
                most = max(most, len([q for q in s.dump()["restaurant"]["guests"] if q["state"] != "leaving"]))
                break
        check(f"More Tables 2: customers come by themselves up to {RG.R['MOST'] + 2} at once (not one more)", most == RG.R["MOST"] + 2, most)
        dbg(s, "restaurant close")
        s.wait(3)
        dbg(s, "restaurant sweep")
        s.wait(1)
        dbg(s, f"restaurant set EVERY {RG.R['EVERY'][0]},{RG.R['EVERY'][1]}")
        # the Music Corner: a tune while it's open and someone is near
        dbg(s, "restaurant open")
        tp(18, 1, 24)
        s.wait(3)
        m1 = bd()["music"]
        s.wait(2)
        m2 = bd()["music"]
        dbg(s, "restaurant close")
        s.wait(2)
        m3 = bd()["music"]
        check("Music Corner: the jukebox plays its tune while the restaurant is open, and stops when it closes",
              m1["playing"] and m2["notes"] > m1["notes"] and not m3["playing"], (m1, m2, m3))
        # customers wait longer
        dbg(s, "restaurant open")
        s.wait(1)
        dbg(s, "restaurant sweep")
        g = dbg(s, "restaurant guest sandwich")
        t0 = time.time()
        while time.time() - t0 < 30:
            s.wait(2)
            q = next((q for q in s.dump()["restaurant"]["guests"] if q["no"] == g["no"]), None)
            if q and q["state"] != "coming":
                break
        dbg(s, f"restaurant wait {g['no']} {int(RG.R['PATIENCE'] * 0.75)}")
        s.wait(2.5)
        q = next((q for q in s.dump()["restaurant"]["guests"] if q["no"] == g["no"]), None)
        want = math.ceil(3 * (1 - 0.75 / G.MUSIC["patience"]))
        check("Music Corner: customers wait 1.5 x as long (three quarters of the old patience gone: still 2 hearts, not 1)",
              q and q["hearts"] == want and q["state"] not in ("leaving",), (q, want))
        # Ice Cream Stand: a happy customer buys an ice cream on the way out
        ice0 = bd()["ice"]
        s.js(f"give(P.Tester, '{RG.FOODS['fish_sandwich']}')")
        s.wait(0.6)
        m0 = money()
        paid = dbg(s, f"restaurant serve {g['no']}")
        t0 = time.time()
        while time.time() - t0 < 60:
            s.wait(2)
            dbg(s, f"restaurant wait {g['no']} 30")
            ice1 = bd()["ice"]
            if ice1["n"] > ice0["n"]:
                break
        ice1 = bd()["ice"]
        extra = ice1["earned"] - ice0["earned"]
        want = max(G.ICE["least"], round((paid or {}).get("total", 0) * G.ICE["share"])) if paid else None
        check("Ice Cream Stand: the served customer buys an ice cream on the way out (a quarter of what they paid, at least 5)",
              paid and paid.get("ok") and ice1["n"] == ice0["n"] + 1 and extra == want and money() - m0 == paid["total"] + extra, (paid, ice0, ice1, want))
        dbg(s, "restaurant close")

    # ---------------------------------------------------------------- 5. reload, mending, building again
    if not real:
        before = bd()
        s.cmd("reload")
        s.wait(12)
        dbg(s, "buildings sync")
        s.wait(2)
        after = bd()
        tags = sorted(m["tag"] for m in after["mobs"] or [])
        check("/reload: every level, the trophies and the ice creams are remembered; the mounted trophies are not doubled",
              after["up"] == before["up"] and after["trophies"] == before["trophies"] and after["ice"]["n"] == before["ice"]["n"]
              and tags == sorted(m["tag"] for m in before["mobs"]), (after["up"], tags))
        L = dbg(s, "buildings list")
        check("...and the page shows every upgrade 'all done'", L and all(l == n for _, ups in L for _, l, n, _p in ups), L)

    # break some upgrade blocks, then mend
    broken = [(-4, 5, 5), BP.TELESCOPE, BP.JUKEBOX, (0, 5, 13), (BP.LH_X, 18, BP.LH_Z)]
    for q in broken:
        x, y, z = world(*q)
        s.cmd(f"setblock {x} {y} {z} air")
    s.wait(1)
    for b in ("cabin", "lighthouse", "restaurant"):
        dbg(s, f"buildings mend {b}")
    s.wait(15)
    got = blocks(broken)
    want = [plan.v.get(q) for q in broken]
    check(tag + "Mend: the builders put back every broken upgrade block (a bed, the telescope, the jukebox, the balcony door, the lamp's tip)",
          got == want, list(zip(got, want)))
    # the Lighthouse built again (as a repair would): its upgrades come back on top
    s.script("ocean:shack", "part lighthouse Tester", timeout=15)
    s.wait(20)
    good, bad, n = matches(plan, "lh_lamp_3")
    good2, bad2, _ = matches(plan, "lh_telescope")
    check(tag + "the Lighthouse built again: its lamps and telescope are built again on top", good and good2, (bad, bad2))

    errs = s.ocean_errors()
    check(tag + "no content-log errors from our packs", not errs, errs[:8])


def main():
    t_start = time.time()
    if "--real-only" in sys.argv:
        real_suite()
        print(f"{sum(1 for _, ok in results if ok)}/{len(results)} passed in {time.time() - t_start:.0f} s")
        return
    with OceanServer(server=SERVER, port=PORT) as s:
        s.cmd("scriptevent ocean:shack auto off")
        s.cmd("gamerule dodaylightcycle false")
        s.cmd("time set 1000")
        s.cmd("gamerule domobspawning false")
        x, y, z = s.sea(size=80)
        s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
        s.wait(5)
        built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
        s.wait(3)
        d = s.dump()
        site = d["shack"]["site"]
        if check("setup: the shack is built on the test sea", site and site.get("built"), built):
            suite(s, site, {"parts": d["shack"]["parts"], "upgrades": d["state"]["upgrades"]})
    if REAL:
        real_suite()
    print()
    passed = sum(1 for _, ok in results if ok)
    print(f"{passed}/{len(results)} passed in {time.time() - t_start:.0f} s")
    for name, ok in results:
        if not ok:
            print("  FAILED:", name)


def real_suite():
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
        print("upgrades:", d["state"]["upgrades"], "money:", d["state"]["money"], "facing:", site["facing"], flush=True)
        sp = d["shack"]["spots"]["arrive"]
        s.cmd(f"tickingarea add circle {int(sp['x'])} 0 {int(sp['z'])} 4 bcopy")
        s.wait(10)
        s.js(f"spawn('Tester', {sp['x']}, {sp['y']}, {sp['z']}, 'Creative')")
        s.wait(4)
        d = s.dump()
        suite(s, site, {"parts": d["shack"]["parts"], "upgrades": d["state"]["upgrades"]}, real=True)


if __name__ == "__main__":
    main()
