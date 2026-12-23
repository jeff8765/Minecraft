"""Fishing Shack tests: the upgrades of 2026-12-14 ("add some more upgrades").

    Fishing Net 2-3   Big Net, Giant Net: reach, fewer empty throws, a shorter cooldown, two at once (gear.js)
    Harpoon 2-3       Quick Harpoon, Master Harpoon: cooldown, bolt speed, how near a miss still catches (dive.js)
    Double Hooks      a rod catch is sometimes two at once (catch.js, perks.js)
    Treasure Magnet   treasure comes up with a catch now and then (perks.js)
    Crew Training     the workers catch faster (workers.js)
    Chum Bucket       a rare creature swims up close to a player every few minutes (chum.js)

A flat world with a test sea, one simulated player, no shack. Every number comes from the tables
(tools/ocean/upgrades.py, catches.py NET, dive_gen.py HARPOON).   ~6 minutes.

Usage: python tools/test_ocean_perks.py [server-folder] [port] [parts, e.g. 1,2,5]

    1  the tables, and buying every level
    2  the Fishing Net's levels
    3  the Harpoon's levels
    4  Double Hooks
    5  the Treasure Magnet
    6  Crew Training
    7  the Chum Bucket
    8  /reload: the levels are remembered; no content-log errors
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.catches import CATCHES, NET, RARITY  # noqa: E402
from ocean.upgrades import UPGRADES, HOOKS, TRAINING, MAGNET, CHUM  # noqa: E402
from ocean import dive_gen as DG  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = sys.argv[1:]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
PARTS = {int(p) for p in args[2].split(",")} if len(args) > 2 else set(range(1, 9))
BY_KEY = {r["key"]: r for r in CATCHES}
UP = {u["key"]: u for u in UPGRADES}
HARPOON = DG.HARPOON
NEW = ("hooks", "chum", "training", "magnet")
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


def put(s, x, y, z, yaw=-90, pitch=0, name="Tester"):
    s.js(f"(P.{name}.teleport({{x: {x}, y: {y}, z: {z}}}, {{rotation: {{x: {pitch}, y: {yaw}}}}}), 1)")


# ---------------------------------------------------------------------- the tables (no server needed)
check("the Shack Desk sells the four new upgrades, three levels each, dearer every level",
      all(k in UP and len(UP[k]["prices"]) == len(UP[k]["says"]) == 3 and UP[k]["prices"] == sorted(UP[k]["prices"]) for k in NEW),
      {k: UP.get(k, {}).get("prices") for k in NEW})
check("the Fishing Net and the Harpoon have three levels now, one row of numbers for each",
      len(UP["net"]["prices"]) == len(NET["better"]) == 3 and len(UP["harpoon"]["prices"]) == len(HARPOON["better"]) == 3,
      (UP["net"]["prices"], UP["harpoon"]["prices"]))
check("every level is better than the one before (net: reach, chance, cooldown; harpoon: cooldown, speed, reach)",
      all(a["reach"] < b["reach"] and a["chance"] < b["chance"] and a["cooldown"] > b["cooldown"] and a["two"] <= b["two"]
          for a, b in zip(NET["better"], NET["better"][1:]))
      and all(a["cooldown"] > b["cooldown"] and a["speed"] < b["speed"] and a["reach"] < b["reach"]
              for a, b in zip(HARPOON["better"], HARPOON["better"][1:])), (NET["better"], HARPOON["better"]))
check("level 1 of the net and the harpoon is what they were before",
      NET["better"][0] == {"reach": 0, "chance": 0, "cooldown": NET["cooldown"], "two": 0}
      and HARPOON["better"][0] == {"cooldown": HARPOON["cooldown"], "speed": HARPOON["speed"], "reach": 1.0})
check("the bosses: the best harpoon shoots at most half as often again as the first",
      HARPOON["cooldown"] / HARPOON["better"][-1]["cooldown"] <= 1.5 + 1e-9, HARPOON["better"])
check("Double Hooks, the Treasure Magnet, Crew Training, the Chum Bucket: nothing at level 0, more with every level",
      HOOKS[0] == 0 and HOOKS == sorted(HOOKS) and HOOKS[-1] <= 0.5 and MAGNET["chance"][0] == 0 and MAGNET["chance"] == sorted(MAGNET["chance"])
      and TRAINING[0] == 1 and TRAINING == sorted(TRAINING) and CHUM["every"][0] == 0
      and CHUM["every"][1:] == sorted(CHUM["every"][1:], reverse=True), (HOOKS, MAGNET["chance"], TRAINING, CHUM["every"]))
pays = [f["pay"] for f in MAGNET["finds"]]
value = sum(f["weight"] * (f["pay"][0] + f["pay"][1]) / 2 for f in MAGNET["finds"]) / sum(f["weight"] for f in MAGNET["finds"])
print(f"   a treasure is worth {value:.1f} Sand Dollars on average; with the best magnet {value * MAGNET['chance'][-1]:.1f} a catch")
check("treasure: a few kinds, small ones often and a big one seldom; about 4 Sand Dollars a catch at most",
      len(pays) >= 3 and all(lo <= hi for lo, hi in pays) and MAGNET["finds"][0]["weight"] > MAGNET["finds"][-1]["weight"]
      and value * MAGNET["chance"][-1] <= 5, (pays, round(value, 1)))

with OceanServer(server=SERVER, port=PORT) as s:
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("difficulty peaceful")
    s.area(-8, -8, 8, 8, "spawn")
    x, y, z = s.sea()
    top = y - 2                 # the water's top block
    floor = top - 9             # the lowest water block
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(4)
    dbg(s, "chum first 9999")   # (no Chum Bucket visits until part 7 asks for them)
    money = lambda: s.dump()["state"]["money"]
    caught = lambda: s.dump()["me"]["caught"]
    print("sea: shore", (x, y, z), "water top", top, "floor", floor, flush=True)

    # ------------------------------------------------------------------ 1. buying
    if 1 in PARTS:
        print("---- 1 buying", flush=True)
        d = s.dump()
        check("nothing bought: no double hooks, no treasure, untrained workers, no chum",
              d["perks"]["hooks"] == 0 and d["perks"]["magnet"] == 0 and d["perks"]["training"] == 1 and d["chum"]["level"] == 0, (d["perks"], d["chum"]))
        want = {"hooks": lambda d, i: d["perks"]["hooks"] == HOOKS[i], "magnet": lambda d, i: d["perks"]["magnet"] == MAGNET["chance"][i],
                "training": lambda d, i: d["perks"]["training"] == TRAINING[i],
                "chum": lambda d, i: d["chum"]["level"] == i and d["chum"]["every"] == CHUM["every"][i]}
        for key in NEW:
            up = UP[key]
            s.cmd(f"scriptevent ocean:money {sum(up['prices'])} Tester")
            ok = True
            for i, price in enumerate(up["prices"]):
                m0 = money()
                said = dbg(s, f"buy {key}")
                d = s.dump()
                ok = ok and said is None and m0 - d["state"]["money"] == price and d["state"]["upgrades"].get(key) == i + 1 and want[key](d, i + 1)
            m0 = money()
            said = dbg(s, f"buy {key}")
            check(f"{up['name']}: three levels at {up['prices']}, each does what the table says; then 'as good as it gets'",
                  ok and said and "as good as it gets" in said and money() == m0, (said, d["perks"], d["chum"]))
            dbg(s, f"uplevel {key} 0")
        for key in ("net", "harpoon"):
            up = UP[key]
            s.cmd(f"scriptevent ocean:money {sum(up['prices'])} Tester")
            m0 = money()
            said = [dbg(s, f"buy {key}") for _ in up["prices"]]
            check(f"{up['name']}: levels 2 and 3 can be bought ({up['prices'][1:]})",
                  said == [None, None, None] and m0 - money() == sum(up["prices"]) and s.dump()["state"]["upgrades"].get(key) == 3, said)
        say = dbg(s, "take net")
        check("the Tool Stand still hands out the same net (it is the shack's level that makes it better)",
              s.js("count(P.Tester, 'ocean:fishing_net')") == 1, say)
        s.js("clearInv(P.Tester)")
        s.cmd("scriptevent ocean:money -999999 Tester")

    # ------------------------------------------------------------------ 2. the Fishing Net's levels
    if 2 in PARTS:
        print("---- 2 the Fishing Net", flush=True)
        dbg(s, "force sea")
        put(s, x + 0.5, y, z + 0.5)
        s.js("(clearInv(P.Tester), give(P.Tester, 'ocean:fishing_net', 1, 1), P.Tester.selectedSlotIndex = 1, 1)")
        s.wait(1)
        head = y + 1.62
        # looking at the water D blocks out, the look meets the water this far from the eyes:
        seen_at = lambda D: math.hypot(D, head - (top + 0.5)) * (head - (top + 1)) / (head - (top + 0.5))
        aim = lambda D: s.js(f"(P.Tester.lookAtLocation({{x: {x + 0.5 + D}, y: {top + 0.5}, z: {z + 0.5}}}), 1)")

        def throw(D, wait=3.2):
            """Throw the net at the water D blocks out: -> (catches made, cooldown ticks 2 ticks after the throw)."""
            aim(D)
            c0 = caught()
            cd = s.js("new Promise((r) => { P.Tester.useItemInSlot(1); mc.system.runTimeout(() => r(P.Tester.getItemCooldown('ocean_net')), 2); })")
            s.wait(wait)
            return caught() - c0, cd

        dbg(s, "gearset NET_CHANCE 1")
        for level, tier in enumerate(NET["better"], start=1):
            dbg(s, f"uplevel net {level}")
            n = s.dump()["net"]
            reach = NET["reach"] + tier["reach"]
            check(f"net level {level}: reach {reach}, cooldown {tier['cooldown']} s, two at once {tier['two']}",
                  n["reach"] == reach and n["cooldown"] == tier["cooldown"] and n["two"] == tier["two"], n)
            near = next(D for D in range(3, 30) if seen_at(D + 1) > reach - 0.4) - 1      # the farthest whole D well inside its reach
            far = next(D for D in range(3, 30) if seen_at(D) > reach + 0.6)              # just out of its reach
            dbg(s, "gearset NET_TWO 0")
            got, cd = throw(near)
            want_cd = tier["cooldown"] * 20
            check(f"... water {seen_at(near):.1f} blocks away: the net goes in and brings one catch; then it rests {tier['cooldown']} s",
                  got == 1 and want_cd - 4 <= cd <= want_cd, (got, cd))
            s.wait(tier["cooldown"])
            got, cd = throw(far, wait=2.5)
            check(f"... water {seen_at(far):.1f} blocks away is too far: nothing thrown, no rest", got == 0 and cd == 0, (got, cd))
        dbg(s, "gearset NET_TWO 1")
        s.wait(1)
        got, _ = throw(5, wait=4)
        d = s.dump()
        check("the Giant Net: two in one throw (when its luck says so)", got == 2 and d["perks"]["doubles"]["net"] >= 1, (got, d["perks"]["doubles"]))
        dbg(s, "uplevel net 2")
        s.wait(2)
        got, _ = throw(5, wait=4)
        check("the Big Net never brings two", got == 1, got)
        dbg(s, "gearset NET_TWO off")
        dbg(s, "gearset NET_CHANCE 0")
        dbg(s, "uplevel net 1")
        s.wait(3)
        e1 = sum(throw(5, wait=4.5)[0] for _ in range(3))
        dbg(s, "uplevel net 3")
        N = 16
        e3 = sum(throw(5, wait=2.6)[0] for _ in range(N))
        want = NET["better"][2]["chance"]
        print(f"   with the first net's chance set to 0: level 1 caught {e1}/3, level 3 {e3}/{N} (its own +{want})")
        check("a better net comes up empty less often: its own chance is added to the first net's", e1 == 0 and 0 < e3 < N, (e1, e3))
        dbg(s, f"gearset NET_CHANCE {NET['chance']}")
        dbg(s, "uplevel net 0")
        dbg(s, "force off")
        s.js("clearInv(P.Tester)")

    # ------------------------------------------------------------------ 3. the Harpoon's levels
    if 3 in PARTS:
        print("---- 3 the Harpoon", flush=True)
        s.cmd("gamemode creative Tester")
        ux, uz = x + 7.5, z + 0.5
        eye = floor + 1.62
        speeds = {}
        for level, tier in enumerate(HARPOON["better"], start=1):
            dbg(s, f"uplevel harpoon {level}")
            h = s.dump()["dive"]["harpoon"]
            check(f"harpoon level {level}: cooldown {tier['cooldown']} s, bolt speed {tier['speed']}, a miss by {tier['reach']} blocks still catches",
                  h["cooldown"] == tier["cooldown"] and h["speed"] == tier["speed"] and abs(h["reach"] - tier["reach"]) < 1e-6, h)
            # from the shore, level over the sea: how fast the bolt flies, how long the harpoon rests
            put(s, x + 0.5, y, z + 0.5)
            s.js("(clearInv(P.Tester), give(P.Tester, 'ocean:harpoon', 1, 0), P.Tester.selectedSlotIndex = 0, 1)")
            s.wait(1.5)
            s.js(f"(P.Tester.lookAtLocation({{x: {x + 30.5}, y: {y + 1.62}, z: {z + 0.5}}}), 1)")
            cd = s.js("new Promise((r) => { P.Tester.useItemInSlot(0); mc.system.runTimeout(() => r(P.Tester.getItemCooldown('ocean_harpoon')), 2); })")
            want_cd = tier["cooldown"] * 20
            check(f"... after a shot it rests {tier['cooldown']} s ({want_cd:.0f} ticks)", want_cd - 4 <= cd <= want_cd, cd)
            s.wait(4)
            r = s.js(f"shoot(P.Tester, {x + 30.5}, {y + 1.62}, {z + 0.5}, 12)", timeout=30)
            tracks = list(r["bolts"].values())
            t = tracks[0] if tracks else []
            steps = [math.dist(t[i][1:], t[i + 1][1:]) for i in range(len(t) - 1) if t[i + 1][0] - t[i][0] == 1]
            speeds[level] = max(steps, default=0)
            check(f"... its bolt flies about {tier['speed']} blocks a tick", len(tracks) == 1 and abs(speeds[level] - tier["speed"]) < 0.25, (speeds[level], t[:4]))
            s.wait(4)
            # under water: a bolt that passes a creature `miss` blocks from its middle
            put(s, ux, floor, uz)
            s.wait(1.5)
            for miss, want in ((tier["reach"] - 0.14, True), (tier["reach"] + 0.12, False)):
                c0 = caught()
                tx, tz = ux + 6, uz
                eid = s.js(f"spawnAt('ocean:anchovy', {tx}, {eye - 0.2}, {tz})")
                s.js(f"pin('{eid}', {tx}, {eye - 0.2}, {tz}, 80)")
                s.wait(1.0)
                off = miss / math.cos(math.atan2(miss, 6))      # aim this far beside it, to pass `miss` from its middle
                s.js(f"shoot(P.Tester, {tx}, {eye}, {tz + off}, 15)", timeout=30)
                s.wait(0.6)
                gone = s.js(f"!E('{eid}')")
                got = caught() - c0
                last = s.dump()["dive"]["last"]
                check(f"... a bolt passing {miss:.2f} blocks from an anchovy {'catches it' if want else 'misses'}",
                      (gone and got == 1 and last["what"] == "catch") if want else (not gone and got == 0), (gone, got, last))
                s.js("(ow.getEntities({families: ['ocean_swimmer']}).forEach((e) => e.remove()), 1)")
                s.wait(3.2)      # (the bolt's life, and the cooldown)
        check("the bolts get faster with every level", speeds[1] + 0.2 < speeds[2] and speeds[2] + 0.2 < speeds[3], speeds)
        check("no bolts left lying around", s.js("ents('ocean:harpoon_bolt')") == [])
        dbg(s, "uplevel harpoon 0")
        s.cmd("gamemode survival Tester")
        s.js("clearInv(P.Tester)")

    def reel(n):
        """n bites on a rod: the game's stand-in catch appears by the Tester n times (the add-on swaps each for a
        real catch). -> how many catches were counted."""
        c0 = caught()
        left = n
        while left > 0:
            k = min(50, left)
            s.js(f"(() => {{ const l = P.Tester.location; for (let i = 0; i < {k}; i++) ow.spawnItem(new mc.ItemStack('ocean:fish_catch', 1), {{x: l.x, y: l.y + 1, z: l.z}}); return 1; }})()")
            left -= k
            s.wait(0.4)
        s.wait(1.5)     # (a second catch comes 14 ticks after the first)
        s.js("clearInv(P.Tester)")
        return caught() - c0

    # ------------------------------------------------------------------ 4. Double Hooks
    if 4 in PARTS:
        print("---- 4 Double Hooks", flush=True)
        put(s, x + 0.5, y, z + 0.5)
        dbg(s, "force sea=false")      # (cod and salmon only: the bag stays tidy)
        dbg(s, "uplevel magnet 0")
        dbg(s, "uplevel hooks 0")
        dbg(s, "perk HOOKS 1")
        k0 = s.dump()["me"]["kinds"]
        d0 = s.dump()["perks"]["doubles"]["rod"]
        got = reel(20)
        check("not bought: 20 bites are 20 catches (even with the test's chance set to 1)", got == 20 and s.dump()["perks"]["doubles"]["rod"] == d0, got)
        dbg(s, "uplevel hooks 1")
        got = reel(20)
        check("bought, chance 1: every bite is two catches", got == 40 and s.dump()["perks"]["doubles"]["rod"] == d0 + 20, got)
        dbg(s, "perk HOOKS 0")
        got = reel(20)
        check("chance 0: one catch a bite again", got == 20, got)
        dbg(s, "perk HOOKS off")
        N = 300
        for level in (1, 3):
            dbg(s, f"uplevel hooks {level}")
            p = HOOKS[level]
            got = reel(N) - N
            spread = 4 * math.sqrt(N * p * (1 - p))
            check(f"Double Hooks {level}: about {p:.0%} of the bites are two at once ({got} of {N})", abs(got - N * p) <= spread, (got, N * p, round(spread, 1)))
        k1 = s.dump()["me"]["kinds"]
        more = {k for k, n in k1.items() if n > k0.get(k, 0)}
        check("the second catch is rolled for the same place as the first (river water: cod and salmon)", more and more <= {"cod", "salmon"}, sorted(more))
        dbg(s, "uplevel hooks 0")
        dbg(s, "force off")

    # ------------------------------------------------------------------ 5. the Treasure Magnet
    if 5 in PARTS:
        print("---- 5 the Treasure Magnet", flush=True)
        put(s, x + 0.5, y, z + 0.5)
        dbg(s, "uplevel magnet 0")
        r = dbg(s, "treasure rod 0")
        check("not bought: no treasure", r is None, r)
        dbg(s, "uplevel magnet 1")
        t0 = s.dump()["perks"]["treasure"]
        m0 = money()
        r = dbg(s, "treasure rod 0")
        d = s.dump()
        find = next((f for f in MAGNET["finds"] if r and f["name"] == r["name"]), None)
        check("bought, and the roll is under its chance: a treasure from the table, its Sand Dollars go into the money jar",
              find and find["pay"][0] <= r["pay"] <= find["pay"][1] and d["state"]["money"] - m0 == r["pay"]
              and d["perks"]["treasure"]["n"] == t0["n"] + 1 and d["perks"]["treasure"]["earned"] == t0["earned"] + r["pay"], (r, d["perks"]["treasure"]))
        r = dbg(s, f"treasure rod {MAGNET['chance'][1] + 0.01}")
        check("the roll is over its chance: nothing", r is None and money() == d["state"]["money"], r)
        ok = {tool: dbg(s, f"treasure {tool} 0") is not None for tool in ("rod", "net", "trap", "harpoon", "cheat", "crew")}
        check("treasure comes with a rod, net, trap or harpoon catch - not with a cheat's or the crew's",
              ok == {"rod": True, "net": True, "trap": True, "harpoon": True, "cheat": False, "crew": False}, ok)
        # with real catches
        dbg(s, "force sea=false")
        dbg(s, "perk MAGNET 1")
        t0 = s.dump()["perks"]["treasure"]["n"]
        got = reel(10)
        t1 = s.dump()["perks"]["treasure"]["n"]
        check("chance 1: every one of 10 rod catches brings treasure", got == 10 and t1 - t0 == 10, (got, t1 - t0))
        dbg(s, "catch cod")
        check("a cheat's catch brings none", s.dump()["perks"]["treasure"]["n"] == t1)
        dbg(s, "perk MAGNET off")
        dbg(s, "uplevel magnet 3")
        N = 300
        p = MAGNET["chance"][3]
        t0 = s.dump()["perks"]["treasure"]
        reel(N)
        t1 = s.dump()["perks"]["treasure"]
        n, earned = t1["n"] - t0["n"], t1["earned"] - t0["earned"]
        spread = 4 * math.sqrt(N * p * (1 - p))
        lo, hi = min(f["pay"][0] for f in MAGNET["finds"]), max(f["pay"][1] for f in MAGNET["finds"])
        print(f"   {N} catches with the best magnet: {n} treasures, {earned} Sand Dollars")
        check(f"Treasure Magnet 3: about {p:.0%} of {N} catches bring treasure ({n}), each worth what the table says",
              abs(n - N * p) <= spread and n * lo <= earned <= n * hi, (n, earned))
        dbg(s, "uplevel magnet 0")
        dbg(s, "force off")
        s.js("clearInv(P.Tester)")

    # ------------------------------------------------------------------ 6. Crew Training
    if 6 in PARTS:
        print("---- 6 Crew Training", flush=True)
        w0 = s.dump()["workers"]
        base = w0["interval"]
        ok, got = True, {}
        for level, pace in enumerate(TRAINING):
            dbg(s, f"uplevel training {level}")
            w = s.dump()["workers"]
            got[level] = w["interval"]
            # (every tool's own pace is divided the same way: rod, harpoon, crab trap)
            ok = ok and abs(w["interval"] - base / pace) <= 1 and all(abs(v - w0["intervals"][k] / pace) <= 1 for k, v in w["intervals"].items())
        check(f"the workers' time between catches is divided by {TRAINING}", ok and got[3] < got[2] < got[1] < got[0], got)
        dbg(s, "uplevel lighthouse 1")
        both = s.dump()["workers"]["interval"]
        dbg(s, "uplevel lighthouse 0")
        check("...on top of the Lighthouse's own speed-up", both < got[3], (both, got[3]))
        dbg(s, "uplevel training 0")

    # ------------------------------------------------------------------ 7. the Chum Bucket
    if 7 in PARTS:
        print("---- 7 the Chum Bucket", flush=True)
        rare_keys = {k for k in DG.SWIMMERS if BY_KEY[k]["rarity"] >= CHUM["rarity"]}
        night_keys = {k for k, sw in DG.SWIMMERS.items() if "night" in sw["lives"].split("+")}
        deep_keys = {k for k, sw in DG.SWIMMERS.items() if "deep" in sw["lives"].split("+")}
        crawl_keys = {k for k, sw in DG.SWIMMERS.items() if sw.get("crawler")}
        clear = lambda: s.js("(ow.getEntities({families: ['ocean_swimmer']}).forEach((e) => e.remove()), 1)")
        put(s, 0.5, -60, 0.5)
        s.wait(1)
        r = dbg(s, "chum now")
        check("far from the sea: nobody comes", r and r["ok"] is False and r["why"] == "no sea near", r)
        put(s, x + 0.5, y, z + 0.5)
        s.wait(1)
        dbg(s, "force deep=false")
        o = dbg(s, "chum odds")
        check("by day over shallow water: only Rare-or-better creatures that live there (no night ones, no deep ones)",
              o and o["keys"] and set(o["keys"]) <= rare_keys - night_keys - deep_keys and all(int(t) >= CHUM["rarity"] for t in o["tiers"]), o)
        dbg(s, "force deep")
        o2 = dbg(s, "chum odds")
        check("over deep water the deep-water ones can come too", o2 and set(o2["keys"]) & deep_keys and not set(o2["keys"]) & night_keys, o2 and len(o2["keys"]))
        s.cmd("time set 18000")
        o3 = dbg(s, "chum odds")
        s.cmd("time set 1000")
        check("at night the night creatures too", o3 and set(o3["keys"]) & night_keys, o3 and len(o3["keys"]))
        tiers = o2["tiers"]
        check("mostly Rare ones, an Epic or a Legendary now and then, a super-rare one once in a long while",
              tiers["3"] > tiers["4"] > tiers["5"] > sum(v for t, v in tiers.items() if int(t) >= 6) > 0, tiers)
        check("the sea floor is near enough here for the crawlers (crabs, shells)", set(o["keys"]) & crawl_keys and o["floor"] is not None, o["floor"])
        dbg(s, "force off")
        # visits
        seen = []
        for i in range(CHUM["most"]):
            r = dbg(s, "chum now")
            seen.append(r)
            if not (r and r["ok"]):
                break
            px, _, pz = s.js("v3(P.Tester.location)")
            d = math.hypot(r["at"]["x"] - px, r["at"]["z"] - pz)
            blk = s.js(f"block({math.floor(r['at']['x'])}, {math.floor(r['at']['y'])}, {math.floor(r['at']['z'])})")
            here = s.js(f"!!E('{r['id']}')")
            check(f"visit {i + 1}: a {r['key']} ({RARITY[r['rarity']]['name']}) swims up {d:.1f} blocks away, in the water, {r['way']}",
                  r["key"] in rare_keys - night_keys and CHUM["near"][0] - 1 <= d <= CHUM["near"][1] + 1 and blk == "minecraft:water" and here
                  and r["way"] in ("ahead of you", "behind you", "on your left", "on your right") and r["who"] == "Tester", (r, blk))
        check("...ahead of the Tester, who looks out to sea from the shore (the sea is nowhere else)", all(r.get("way") != "behind you" for r in seen), [r.get("way") for r in seen])
        d = s.dump()["chum"]
        check(f"the {CHUM['most']} visitors sparkle", len(d["visitors"]) == CHUM["most"] and all(v["sparkles"] for v in d["visitors"]), d["visitors"])
        r = dbg(s, "chum now")
        check(f"with {CHUM['most']} still near, no more come", r and r["ok"] is False and r["why"] == "full", r)
        clear()
        s.wait(1.5)
        r = dbg(s, "chum now octopus")
        check("a crawler (an octopus) is put on the sea floor", r and r["ok"] and r["crawler"] and abs(r["at"]["y"] - (floor + 0.05)) < 0.01, r)
        r = dbg(s, "chum now sea_pig")
        check("a Secret creature nobody has caught keeps its name to itself", r and r["ok"] and r["hidden"] is True, r)
        clear()
        # the harpoon catches a visitor like any other creature
        s.cmd("gamemode creative Tester")
        put(s, x + 7.5, floor, z + 0.5)
        s.wait(1.5)
        r = dbg(s, "chum now stingray")
        got = False
        if r and r["ok"]:
            ex, ey, ez = r["at"]["x"], r["at"]["y"], r["at"]["z"]
            s.js(f"pin('{r['id']}', {ex}, {ey}, {ez}, 80)")
            s.wait(0.5)
            c0 = caught()
            s.js("(clearInv(P.Tester), give(P.Tester, 'ocean:harpoon', 1, 0), P.Tester.selectedSlotIndex = 0, 1)")
            s.js(f"shoot(P.Tester, {ex}, {ey + 0.2}, {ez}, 20)", timeout=30)
            s.wait(0.6)
            got = caught() - c0 == 1 and s.dump()["me"]["kinds"].get("stingray", 0) >= 1
        check("under water a visitor comes about as deep as the diver, and the harpoon catches it",
              r and r["ok"] and abs(r["at"]["y"] - (floor + 1.62)) <= 4.5 and got, r)
        clear()
        s.cmd("gamemode survival Tester")
        s.js("clearInv(P.Tester)")
        put(s, x + 0.5, y, z + 0.5)
        s.wait(4)
        # by itself, on its timer
        v0 = s.dump()["chum"]["stats"]["visits"]
        dbg(s, "chum first 2")
        dbg(s, "chum every 8")
        dbg(s, "chum reset")
        s.wait(8)
        check("not bought: nobody comes by themselves", s.dump()["chum"]["stats"]["visits"] == v0)
        s.cmd(f"scriptevent ocean:money {UP['chum']['prices'][0]} Tester")
        said = dbg(s, "buy chum")
        t0 = s.dump()["chum"]
        s.wait(5.5)     # (the first comes 2-4 s after buying; the next not before 8 s)
        t1 = s.dump()["chum"]
        check("bought: the first visitor comes within a few seconds, to show what the money went on",
              said is None and t1["stats"]["visits"] == v0 + 1 and t1["last"]["who"] == "Tester" and t1["last"]["rarity"] >= CHUM["rarity"], (said, t0["due"], t1["stats"]))
        s.wait(36)      # (8 s apart, give or take a quarter; then a try every 10 s finds the sea full)
        t2 = s.dump()["chum"]
        check(f"...then one after another, until {CHUM['most']} are near - and no more",
              t2["stats"]["visits"] == v0 + CHUM["most"] and len(t2["visitors"]) == CHUM["most"] and t2["stats"]["full"] >= 1, t2["stats"])
        dbg(s, "chum every off")
        d = s.dump()["chum"]
        check(f"the real timer: every {CHUM['every'][1]} s at level 1", d["every"] == CHUM["every"][1], d["every"])
        dbg(s, "chum first 9999")
        clear()

    # ------------------------------------------------------------------ 8. /reload
    if 8 in PARTS:
        print("---- 8 /reload", flush=True)
        for key, level in (("hooks", 2), ("magnet", 3), ("training", 1), ("chum", 2), ("net", 3), ("harpoon", 2)):
            dbg(s, f"uplevel {key} {level}")
        s.cmd("reload")
        s.wait(6)
        d = s.dump()
        check("after /reload every level is remembered",
              d["perks"]["hooks"] == HOOKS[2] and d["perks"]["magnet"] == MAGNET["chance"][3] and d["perks"]["training"] == TRAINING[1]
              and d["chum"]["level"] == 2 and d["net"]["cooldown"] == NET["better"][2]["cooldown"]
              and d["dive"]["harpoon"]["cooldown"] == HARPOON["better"][1]["cooldown"], (d["perks"], d["chum"]["level"], d["net"], d["dive"]["harpoon"]))
    errs = s.ocean_errors()
    check("no content-log errors from our packs", not errs, errs[:8])

print()
fails = [n for n, ok in results if not ok]
print(f"{len(results) - len(fails)}/{len(results)} passed")
for n in fails:
    print("  FAILED:", n)
