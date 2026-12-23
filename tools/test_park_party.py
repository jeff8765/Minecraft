"""Tests of the birthday parties (tools/park/party.py, scripts/party.js) on a flat test world.

    python tools/test_park_party.py [a|b|ab] [server] [port]        a: 1 to 4 (a whole party), b: 5

    1  a party comes by itself when its time is up; a child, friends and grown-ups, 6 to 9 of them, on top of the
       ordinary guests; everybody pays at the Check-In Station
    2  they gather round the cake table on free ground, sing, the candles go out, they eat; the family's present
    3  the cake: not before the candles are out, one slice for each player
    4  afterwards they go and play like ordinary guests; the table goes away; the next party is on its way
    5  no party in a closed park; with no free ground it says so; everybody leaving in the middle leaves nothing behind
(builds its own copy first: python tools/make_park.py --things starter,slides,pools --addon _work/park_party)
"""
import math
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import core_gen as C  # noqa: E402
from park import party as P  # noqa: E402
from park_bds import FLOOR, GROUND, ParkServer  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / f"park_party{'_b' if sys.argv[1:2] == ['b'] else ''}"
ARGS = sys.argv[1:]
PARTS = ARGS[0] if ARGS else "ab"
SERVER, PORT = (ARGS[1], int(ARGS[2])) if len(ARGS) > 2 else ("server_plains", 19390)
N = P.PARTY
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:500]}]" if detail != "" else ""), flush=True)
    return ok


def whole_party(s, dump, party, table):
    m0 = dump()["state"]["money"]
    s.dbg("partyin 1")
    p = s.until(lambda: (lambda q: q if q["on"] else None)(party()), 15, every=0.5)
    if not check("1 a party comes by itself when its time is up", p, party()):
        return False
    c = p["c"]
    check("1 the table with its candles stands on free ground near the Check-In Station", len(table()) == 1 and table()[0][0] == 1 and
          s.js(f"(() => {{ for (const x of [-2,-1,0,1,2]) for (const z of [-2,-1,0,1,2]) if (block({math.floor(c['x'])} + x, {FLOOR}, {math.floor(c['z'])} + z) !== 'minecraft:air') return 0; return 1 }})()")
          and math.hypot(c["x"], c["z"] - 4) < N["FROM"][1] + 2, (c, table()))
    check("3 no cake before the candles are out", s.dbg("partycake") == "wait")
    full = s.until(lambda: (lambda q: q if q["who"] and len(q["who"]) == q["size"] else None)(party()), 20, every=0.5)
    kids = [w[1] for w in (full or party())["who"]]
    lo, hi = 1 + N["KIDS"][0] + N["GROWN_UPS"][0], 1 + N["KIDS"][1] + N["GROWN_UPS"][1]
    check(f"1 {lo} to {hi} of them, the birthday child and friends and grown-ups", full and lo <= len(kids) <= hi and kids[0] == 1
          and sum(kids) - 1 >= N["KIDS"][0] and kids.count(0) >= N["GROWN_UPS"][0], kids)
    hats = s.js("ow.getEntities({type:'park:guest'}).map(e => e.getProperty('park:hat'))")
    check("1 one gold crown, paper hats for the others", hats.count(2) == 1 and hats.count(1) == len(kids) - 1, hats)

    # ---- 2
    got = s.until(lambda: (lambda q: q if q["phase"] == "sing" else None)(party()), 80, every=0.3)
    if not check("2 they all come to the table and start to sing", got, party()):
        return False
    n = len(kids)
    check("2 ...everybody is there", all(w[0] == "act" and w[2] == 1 for w in got["who"]), got["who"])
    at = s.js("ow.getEntities({type:'park:guest'}).filter(e => e.getProperty('park:hat')).map(e => v3(e.location))")
    r = [math.hypot(a[0] - c["x"], a[2] - c["z"]) for a in at]
    gaps = [math.dist(a, b) for i, a in enumerate(at) for b in at[i + 1:]]
    check("2 ...in a ring round it, each in their own place", all(abs(v - N["RING"]) < 0.1 for v in r) and min(gaps) > 0.8, ([round(v, 2) for v in r], round(min(gaps), 2)))
    ths = dump()["state"]["things"]
    site = next(t for t in ths if t["key"] == "checkin1")
    check("1 everybody paid at the Check-In Station", site["n"] >= n and dump()["state"]["money"] - m0 >= n * C.CHECKIN[0]["fee"], (site["n"], n))
    said = s.until(lambda: (lambda w: w if any("dear" in x for x in w) else None)(
        s.js("ow.getEntities({type:'park:guest'}).map(e => e.nameTag).filter(t => t.includes('irthday'))")), 15, every=0.3)
    check("2 the song has the child's name in it", said and any(got["name"] in w for w in said), said)
    eat = s.until(lambda: (lambda q: q if q["phase"] == "eat" else None)(party()), 15, every=0.2)
    check("2 the candles go out", eat and table()[0][0] == 0, table())
    m1 = dump()["state"]["money"]
    check("3 now there is a slice for the player, but only one", s.dbg("partycake") == "cake" and s.dbg("partycake") == "had"
          and s.js(f"(() => {{ const c = P.Tester.getComponent('minecraft:inventory').container; let n = 0; for (let i = 0; i !== c.size; i++) if (c.getItem(i)?.typeId === '{P.CAKE}') n++; return n }})()") == 1)
    after = s.until(lambda: (lambda q: q if q["phase"] == "after" else None)(party()), 15, every=0.3)
    gift = N["GIFT"] + N["GIFT_STAR"] * dump()["park"]["stars"]
    check(f"2 the family's present: ${gift}", after and after["gift"] == gift and dump()["state"]["money"] - m1 >= gift, (after and after["gift"], m1, dump()["state"]["money"]))

    # ---- 4
    play = s.until(lambda: (lambda q: q if q["who"] and all(w[0] != "act" for w in q["who"]) and sum(w[0] == "use" for w in q["who"]) >= 2 else None)(party()), 40, every=0.5)
    check("4 then they go and play", play, party().get("who"))
    end = s.until(lambda: not party()["on"], N["STAY"] + 10, every=1)
    check("4 the table goes away and the next party is on its way", end and table() == [] and N["EVERY"][0] - 15 <= party()["nextIn"] <= N["EVERY"][1], (table(), party()["nextIn"]))
    s.dbg("goes 0")
    return True


def main():
    subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,slides,pools", "--addon", str(ADDON)], check=True, stdout=subprocess.DEVNULL)
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        s.js(f"spawn('Tester', 6.5, {FLOOR}, -2.5)")
        s.until(lambda: not (s.dump().get("land") or {}).get("busy"), 45)
        dump = s.dump
        party = lambda: dump()["party"]
        table = lambda: s.js(f"ow.getEntities({{type:'{P.TABLE}'}}).map(e => [e.getProperty('park:candles'), ...v3(e.location)])")
        for key, x, z in (("checkin1", 0, 4), ("baby_pool", -12, 6), ("little_slide", 12, 6), ("sprinkler", -12, -8)):
            s.dbg(f"place {key} {x} {GROUND} {z} 0")
        s.until(lambda: (lambda t: len(t) == 4 and all(q["built"] for q in t))(dump()["state"]["things"]), 60)
        s.wait(12)                                              # (the walk map)

        # ---- 1
        s.dbg("open off")
        no = s.dbg("party")
        check("5 no party in a closed park", "closed" in str(no) and not table(), no)
        s.dbg("open on")
        if "a" in PARTS and not whole_party(s, dump, party, table):
            return
        if "b" not in PARTS:
            errors = s.park_errors()
            check("1 no content-log errors", not errors, errors[:4])
            return

        # ---- 5
        s.dbg("party")
        s.until(lambda: party()["who"], 10, every=0.3)
        s.js(f"(P.Tester.teleport({{x: 400, y: {FLOOR + 40}, z: 400}}), P.Tester.addEffect('slow_falling', 2000), 1)")
        gone = s.until(lambda: not party()["on"], 15, every=0.5)
        check("5 everybody walks away from the park in the middle of a party: it is over", gone and dump()["guests"]["n"] == 0, party())
        s.js(f"(P.Tester.teleport({{x: 6.5, y: {FLOOR}, z: -2.5}}), 1)")
        s.wait(8)
        check("5 ...and no table is left behind", table() == [], table())
        for x0 in range(-44, 45, 4):                             # little posts all over: no free place of 5 x 5
            for a, b in ((-44, -1), (0, 48)):
                s.cmd(f"fill {x0} {FLOOR} {a} {x0} {FLOOR} {b} smooth_stone_slab")
        # (the walk map sees blocks from a command only now and then; packing a thing up makes it look at once)
        v0 = dump()["grid"]["ver"]
        s.dbg("packup " + str(next(t["id"] for t in dump()["state"]["things"] if t["key"] == "sprinkler")))
        s.until(lambda: dump()["grid"]["ver"] > v0, 60)             # (how soon depends on how busy the computer is)
        no = s.dbg("party")
        check("5 with no free ground there is no party, and it says why", "room" in str(no), no)
        errors = s.park_errors()
        check("5 no content-log errors", not errors, errors[:4])


t0 = time.time()
main()
bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} checks passed   ({time.time() - t0:.0f} s)")
for n in bad:
    print("  FAILED:", n)
sys.exit(1 if bad else 0)
