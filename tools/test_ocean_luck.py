"""Fishing Shack tests: the Lucky Charm (Shack Desk upgrade "luck": tools/ocean/upgrades.py, numbers in
tools/ocean/catches.py CHARM, the game in scripts/luck.js, catch.js rollCatch and dive.js luckyStay).

A flat world, one simulated player, no shack needed: catches are rolled with /scriptevent ocean:debug roll (the same
rollCatch every tool and every worker uses), sea creatures are put in front of the player and given the spawn
rule's own event. Every number comes from the tables.   ~4 minutes.

Usage: python tools/test_ocean_luck.py [server-folder] [port]

    1  no charm: nothing changes, the catch shares are the table's
    2  buying it: the table's prices, five levels, then "as good as it gets"; what every level adds
    3  luckier with every level: rarer catches come more often, exactly as catches.weight says (rod, net, trap)
    4  the higher the tier, the bigger the help: the Godly ones gain on the Mythical ones, yet stay rarer
    5  the Lighthouse's night luck still counts, on top
    6  rare creatures in the sea: with no charm the ones marked "maybe" go, with a full charm they all stay
    7  /reload: the level is remembered; no content-log errors
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.catches import CATCHES, CHARM, RARITY, chances, weight  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402
from ocean import dive_gen as DG  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = sys.argv[1:]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
BY_KEY = {r["key"]: r for r in CATCHES}
UP = {u["key"]: u for u in UPGRADES}
WORDS = ("sea", "deep", "warm", "cold", "night", "boat")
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


def roll(s, tool, where, n, luck=0, least=1):
    """n rolls with a tool in a place (every place word forced true or false); least = the lowest rarity rolled."""
    dbg(s, "force " + ",".join(w if w in where else f"{w}=false" for w in WORDS))
    total = {}
    for start in range(0, n, 5000):          # (in slices: one very long answer can stall the script watchdog)
        r = dbg(s, f"roll {tool} {min(5000, n - start)} {luck} {least}")
        for k, v in (r or {}).get("counts", {}).items():
            total[k] = total.get(k, 0) + v
    return total


def by_rarity(counts):
    n = sum(counts.values()) or 1
    out = {}
    for k, v in counts.items():
        if k in BY_KEY:
            out[BY_KEY[k]["rarity"]] = out.get(BY_KEY[k]["rarity"], 0) + v / n
    return out


def want_by_rarity(tool, where, luck, charm):
    out = {}
    for k, p in chances(tool, where, luck, charm).items():
        out[BY_KEY[k]["rarity"]] = out.get(BY_KEY[k]["rarity"], 0) + p
    return out


def worst(got, want):
    return max(abs(got.get(t, 0) - p) for t, p in want.items())


up = UP.get("luck")
check("the Shack Desk sells a Lucky Charm: one line for every level", up and len(up["prices"]) == len(up["says"]) == CHARM["levels"]
      and up["prices"] == sorted(up["prices"]), up and up["prices"])

with OceanServer(server=SERVER, port=PORT) as s:
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.area(-8, -8, 8, 8, "spawn")
    s.js("spawn('Tester', 0.5, -60, 0.5)")
    s.wait(4)
    luck = lambda: s.dump()["luck"]
    PLACE = {"sea", "deep"}

    # ------------------------------------------------------------------ 1. no charm
    lk = luck()
    check("no charm: no tier is helped, no lucky sea creatures",
          lk["charm"] == 0 and lk["tier"] == 1 and lk["godly"] == 1 and lk["keeps"] == 0, lk)
    check("no Lighthouse: the place adds no luck by day or night", lk["day"] == 0 and lk["night"] == 0, lk)
    N = 20000
    base = roll(s, "rod", PLACE, N)
    w = worst(by_rarity(base), want_by_rarity("rod", PLACE, 0, 0))
    check("no charm: the rod's catches by rarity are the table's", w < 0.015, (w, by_rarity(base)))

    # ------------------------------------------------------------------ 2. buying it
    s.cmd(f"scriptevent ocean:money {sum(up['prices']) + 7} Tester")
    for i, price in enumerate(up["prices"]):
        m0 = s.dump()["state"]["money"]
        said = dbg(s, "buy luck")
        d = s.dump()
        lk = d["luck"]
        per = 1 + CHARM["step"] * (i + 1)
        check(f"Lucky Charm {i + 1} costs {price}: every tier above Common x{per:.2f} for each tier it is above (a Godly x{per ** 9:.1f})",
              said is None and m0 - d["state"]["money"] == price and lk["charm"] == i + 1
              and abs(lk["tier"] - per) < 1e-6 and abs(lk["godly"] - per ** (max(RARITY) - 1)) < 1e-4
              and abs(lk["keeps"] - (i + 1) / CHARM["levels"]) < 1e-6, (said, m0 - d["state"]["money"], lk))
    m0 = s.dump()["state"]["money"]
    said = dbg(s, "buy luck")
    check("after the last level: as good as it gets, no money taken", said and "as good as it gets" in said
          and s.dump()["state"]["money"] == m0 == 7, (said, m0))

    # ------------------------------------------------------------------ 3. more luck with every level
    rare = lambda cc: sum(v for k, v in cc.items() if k in BY_KEY and BY_KEY[k]["rarity"] >= 3) / (sum(cc.values()) or 1)
    shares = {0: rare(base)}
    for level in (2, 5):
        dbg(s, f"uplevel luck {level}")
        c = roll(s, "rod", PLACE, N)
        w = worst(by_rarity(c), want_by_rarity("rod", PLACE, 0, level))
        shares[level] = rare(c)
        check(f"Lucky Charm {level}: the rod's catches by rarity are what catches.weight says", w < 0.015, (w, by_rarity(c)))
    check("the charm makes Rare-and-better catches come more often, more with every level",
          shares[0] + 0.03 < shares[2] and shares[2] + 0.03 < shares[5] and shares[5] > shares[0] * 1.3, shares)
    c = roll(s, "rod", PLACE, N, luck=3)
    w = worst(by_rarity(c), want_by_rarity("rod", PLACE, 3, 5))
    check("...on top of the rod's own luck (Luck of the Sea III)", w < 0.015 and rare(c) > shares[5] * 1.05, (w, rare(c), shares[5]))
    legend = lambda luck_, lv: sum(p for k, p in chances("rod", {"sea", "deep", "boat"}, luck_, lv).items() if BY_KEY[k]["rarity"] == 5)
    check("with a Luck III rod out on a boat, a full charm about doubles the Legendary bites (the table)",
          legend(3, 5) > legend(3, 0) * 1.8, (round(1 / legend(3, 0)), round(1 / legend(3, 5))))
    for tool, where in (("net", {"sea", "warm"}), ("trap", {"sea", "deep"})):
        dbg(s, "uplevel luck 0")
        c0 = roll(s, tool, where, 8000)
        dbg(s, "uplevel luck 5")
        c5 = roll(s, tool, where, 8000)
        w = worst(by_rarity(c5), want_by_rarity(tool, where, 0, 5))
        check(f"the {tool} is luckier with the charm too", rare(c5) > rare(c0) * 1.2 and w < 0.02, (rare(c0), rare(c5), w))

    # ------------------------------------------------------------------ 4. luck reaches the higher tiers
    place = {"sea", "deep", "night", "boat"}
    rows = [r for r in CATCHES if r["rarity"] >= 6 and "rod" in r["how"] and set(r["where"]) <= place]
    tiers = sorted({r["rarity"] for r in rows})
    n = 20000

    def tier_shares(charm):
        total = sum(weight(r, 0, charm) for r in rows)
        return {t: sum(weight(r, 0, charm) for r in rows if r["rarity"] == t) / total for t in tiers}

    got = {}
    for level in (0, 5):
        dbg(s, f"uplevel luck {level}")
        c = roll(s, "rod", place, n, least=6)
        got[level] = {t: sum(v for k, v in c.items() if k in BY_KEY and BY_KEY[k]["rarity"] == t) / n for t in tiers}
        w = worst(got[level], tier_shares(level))
        check(f"Lucky Charm {level}: the super-rare tiers' shares (deep sea, night, from a boat) are the table's", w < 0.015,
              (w, got[level], tier_shares(level)))
    top, low = tiers[-1], tiers[0]
    check(f"the charm helps the highest tier most: {RARITY[top]['name']} gains on {RARITY[low]['name']}",
          len(tiers) >= 2 and tier_shares(5)[top] > tier_shares(0)[top] * 1.3 and got[5][top] > got[0][top] * 1.15,
          (tier_shares(0), tier_shares(5), got))
    full = {t: RARITY[t]["weight"] * (1 + CHARM["step"] * CHARM["levels"]) ** (t - 1) for t in RARITY}
    check("...but even with a full charm every tier stays rarer than the one below it",
          all(full[t + 1] < full[t] for t in range(5, max(RARITY))), {t: round(v, 2) for t, v in full.items()})
    # all catches, not only the super-rare ones: how much more often does a super-rare one bite with a full charm?
    all_rows = [r for r in CATCHES if "rod" in r["how"] and set(r["where"]) <= place]
    p = {lv: sum(weight(r, 3, lv) for r in rows) / sum(weight(r, 3, lv) for r in all_rows) for lv in (0, 5)}
    print(f"   a super-rare bite out there with Luck III: {p[0] * 100:.2f}% without the charm, {p[5] * 100:.2f}% with all five levels")
    check("with a full charm a super-rare creature bites at least three times as often", p[5] > p[0] * 3, p)

    # ------------------------------------------------------------------ 5. the Lighthouse's night luck, on top
    dbg(s, "uplevel lighthouse 1")
    lk = luck()
    check("the Lighthouse still gives its luck at night (and none by day)", lk["night"] == 1 and lk["day"] == 0, lk)
    dbg(s, "uplevel lighthouse 0")
    dbg(s, "force off")

    # ------------------------------------------------------------------ 6. rare creatures swimming in the sea
    def one(rarity):
        for key, sw in DG.SWIMMERS.items():
            if BY_KEY[key]["rarity"] == rarity and 0 < sw.get("keep", 1) < 1 and "night" not in sw["lives"].split("+"):
                return key, sw["keep"]
        return None, None

    def wild(key, n):
        """n of them, each given the spawn rule's event: what became of them."""
        out = {"stays": 0, "kept": 0, "gone": 0}
        s.js("P.Tester.lookAtLocation({x: 8, y: -56, z: 0.5})")
        for start in range(0, n, 20):
            ids = None
            for line in s.script("ocean:dive", f"spawn {key} {min(20, n - start)} Tester", timeout=30):
                if line.startswith("= "):
                    ids = json.loads(line[2:])
            s.wait(0.5)
            for eid in ids or []:
                r = dbg(s, f"wild {eid}")
                out[r] = out.get(r, 0) + 1
            s.js("(ow.getEntities({families: ['ocean_swimmer']}).forEach((e) => e.remove()), 1)")
        return out

    legend, keep5 = one(5)
    myth, keep6 = one(6)
    most = lambda keep: min(1.0, keep * (1 + CHARM["spawn"] * CHARM["levels"]))
    if check("there are rare sea creatures the sea mostly takes away again", legend and myth, (legend, myth)):
        dbg(s, "uplevel luck 0")
        a = wild(legend, 60)
        check(f"no charm: a {legend} the game puts in the sea stays {keep5:.0%} of the time, luck keeps none",
              a["kept"] == 0 and a["gone"] > 0 and a["stays"] > a["gone"], a)
        b0 = wild(myth, 60)
        dbg(s, "uplevel luck 5")
        a = wild(legend, 60)
        check(f"a full charm: luck keeps the others ({most(keep5):.0%} stay)" + ("" if most(keep5) < 1 else ": none goes"),
              a["kept"] > 0 and (a["gone"] == 0 if most(keep5) >= 1 else True), a)
        b5 = wild(myth, 60)
        stay = lambda r: (r["stays"] + r["kept"]) / max(1, sum(r.values()))
        check(f"a {myth}: {keep6:.0%} stay without the charm, about {most(keep6):.0%} with all of it",
              b0["kept"] == 0 and b5["kept"] > 0 and stay(b0) < keep6 + 0.2 and stay(b5) > most(keep6) - 0.2 and stay(b5) > stay(b0),
              (b0, b5))
        lucky = s.dump()["dive"]["lucky"]
        check("the script counts what luck kept and let go", lucky["kept"] >= a["kept"] + b5["kept"] and lucky["gone"] > 0, lucky)

    # ------------------------------------------------------------------ 7. /reload
    dbg(s, "uplevel luck 3")
    s.cmd("reload")
    s.wait(6)
    lk = s.dump()["luck"]
    check("after /reload the charm's level is remembered", lk["charm"] == 3 and abs(lk["tier"] - (1 + 3 * CHARM["step"])) < 1e-6, lk)
    errs = s.ocean_errors()
    check("no content-log errors from our packs", not errs, errs[:8])

print()
fails = [n for n, ok in results if not ok]
print(f"{len(results) - len(fails)}/{len(results)} passed")
for n in fails:
    print("  FAILED:", n)
