"""Tests of the Parking Lot (tools/park/things/parking.py, scripts/brains/parking.js) on a flat test world.

    python tools/test_park_parking.py [a|b] [server] [port]

  a   1  bought at the shop from two stars; more guests fit; only one in a park
      2  a car drives in and parks, the family gets out on the pavement and pays at the Check-In Station
      3  no car ever touches another while many come and go; guests never walk on the road
      4  a player in the road: the car waits and beeps, then goes on
      5  going home: they walk back to their car, it drives away; nobody and no car is left
      6  a car that is taken away: its family walks home like anybody else
  b   7  turned the other ways and with a Park Gate: families still get in (through the gate) and home
      8  made better twice: same entrance, more bays, more room; the back row works; the bus brings guests
      9  after a restart no old cars stand about; packing up leaves nothing
(builds its own copy first, with only the modules it needs)
"""
import math
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park.things import parking as P  # noqa: E402
from park_bds import FLOOR, GROUND, ParkServer  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ARGS = sys.argv[1:]
PART = ARGS[0] if ARGS else "a"
SERVER, PORT = (ARGS[1], int(ARGS[2])) if len(ARGS) > 2 else {"a": ("server_plains", 19390), "b": ("server_mountain", 19380)}[PART]
ADDON = ROOT / "_work" / f"park_parking_{PART}"
LOTS = {t["key"]: t for t in P.THINGS}
results = []
CROWD = []            # (guests in the park, how many fit) each time watch() looked


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:500]}]" if detail != "" else ""), flush=True)
    return ok


def corners(x, z, yaw, half, length):
    a = math.radians(yaw)
    return [(x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a)) for u, w in ((-half, -length), (half, -length), (half, length), (-half, length))]


def overlap(p, q):
    """Do two rectangles (four corners each) touch?"""
    for s in (p, q):
        for i in range(2):
            ax = (s[i + 1][0] - s[i][0], s[i + 1][1] - s[i][1])
            a, b = [c[0] * ax[0] + c[1] * ax[1] for c in p], [c[0] * ax[0] + c[1] * ax[1] for c in q]
            if max(a) <= min(b) or max(b) <= min(a):
                return False
    return True


class Park:
    def __init__(self, s):
        self.s = s

    def things(self):
        return self.s.dump()["state"]["things"]

    def thing(self, start):
        return next((t for t in self.things() if t["key"].startswith(start)), None)

    def built(self, seconds=90):
        return self.s.until(lambda: all(t["built"] for t in self.things()), seconds, every=1)

    def lot(self):
        return self.s.dbg("parking")

    def mobs(self, kind):
        return self.s.js(f"ow.getEntities({{type:'park:{kind}'}}).length")


def main():
    subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,slides,security,parking", "--addon", str(ADDON)],
                   check=True, stdout=subprocess.DEVNULL)
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        s.js(f"spawn('Tester', 6.5, {FLOOR}, -2.5)")
        s.until(lambda: not (s.dump().get("land") or {}).get("busy"), 45)
        s.cmd("scriptevent park:money 20000")
        s.dbg("partyin 99999")                                # (a birthday party comes on top of the guests who fit)
        k = Park(s)
        (part_a if PART == "a" else part_b)(s, k)
        errors = s.park_errors()
        check("no content-log errors", not errors, errors[:4])
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for n in bad:
        print("  FAILED:", n)
    return 1 if bad else 0


def start_park(s, k, places):
    for key, x, z, f in places:
        got = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
        if not isinstance(got, int):
            check(f"the {key} can be placed", False, got)
    k.built()
    s.wait(8)


def watch(s, k, key, seconds):
    """Look at the lot again and again -> (pairs of cars that touched, most cars at once, phases seen)"""
    touched, most, phases = [], 0, set()
    end = time.time() + seconds
    while time.time() < end:
        g = s.dump()
        d = k.lot()
        CROWD.append((g["guests"]["n"], g["park"]["most"]))
        boxes = [(c, corners(c[2], c[3], c[4], 0.85, 1.6)) for c in d["cars"]]
        most = max(most, len(boxes))
        phases |= {c[1] for c in d["cars"]}
        touched += [(a, b) for i, (a, p) in enumerate(boxes) for b, q in boxes[i + 1:] if overlap(p, q)]
        s.wait(0.2)
    return touched, most, phases


def part_a(s, k):
    start_park(s, k, [("checkin1", 0, 4, 0), ("baby_pool", -12, 6, 0), ("little_slide", 12, 6, 0)])
    s.dbg("open off")
    no = s.dbg("buy parking1")
    check("1 not for sale in a one-star park", s.dump()["park"]["stars"] < 2 and no and "2 stars" in str(no), no)
    start_park(s, k, [("twister_slide", -26, 8, 0), ("lazy_river", 28, 8, 0)])
    d = s.dump()["park"]
    check("1 a two-star park can buy it", d["stars"] >= 2 and not s.dbg("buy parking1"), d)
    most = d["most"]
    f = 2                                                     # in front of the Check-In Station, facing it
    ex, ez = 0, -8
    start_park(s, k, [("parking1", ex, ez, f)])
    check(f"1 {LOTS['parking1']['PARKING']['room']} more guests fit", s.dump()["park"]["most"] - most == LOTS["parking1"]["PARKING"]["room"], (most, s.dump()["park"]["most"]))
    again = s.dbg(f"place parking1 0 {GROUND} -30 2")
    check("1 a park has only one", "already" in str(again), again)

    # ---- 2 (the park is closed: only the car we call comes)
    m0 = s.dump()["state"]["money"]
    check("2 a car comes", s.dbg("parkcar 3") is True and k.mobs("car") == 1)
    check("2 ...and the park keeps room for its people", k.lot()["coming"] == 3, k.lot())
    got = s.until(lambda: (lambda c: c if c and c[0][1] == "parked" else None)(k.lot()["cars"]), 15, every=0.3)
    P1 = LOTS["parking1"]["PARKING"]
    check("2 it parks in the middle of a bay, nose to the pavement", got and got[0][2] == P1["bays"][got[0][0]][0] and got[0][3] == P1["lane"] - P1["stop"] and abs(got[0][4]) == 180, got)
    out = s.until(lambda: (lambda c: c if c and c[0][5] == 0 else None)(k.lot()["cars"]), 10, every=0.2)
    at = s.js("ow.getEntities({type:'park:guest'}).map(e => v3(e.location))")
    check("2 all three get out in front of it", out and out[0][6] == 3 and len(at) == 3, (out, at))
    # (a closed park: they pay, look round and go home)
    s.dbg("goes 0")
    paid = s.until(lambda: next(t for t in k.things() if t["key"] == "checkin1")["n"] >= 3, 40, every=1)
    check("2 all three pay at the Check-In Station", paid and s.dump()["state"]["money"] > m0, s.dump()["state"]["money"] - m0)

    # ---- 5
    s.until(lambda: any(c[7] for c in k.lot()["cars"]) or not k.lot()["cars"], 80, every=0.5)
    rest = s.dump()["guests"]["n"]
    away = s.until(lambda: not k.lot()["cars"], 20, every=0.3)
    check("5 they walk back and get into their car, and it drives away", away and k.mobs("car") == 0 and k.mobs("guest") == s.dump()["guests"]["n"], (rest, k.lot(), s.dump()["guests"]["list"]))

    # ---- 4
    r = LOTS["parking1"]["size"]
    s.dbg("parkcar 2")
    # a point of the lane: own (x, z) -> world for turn 2 (entrance own (w // 2, -1))
    w = lambda x, z: (ex + 0.5 - (x - 0.5 - r[0] // 2), ez + 0.5 - (z - 0.5 + 1))
    bay = k.lot()["cars"][0][0]
    px, pz = w(P1["bays"][bay][0] - 0.4, 8.5)
    s.js(f"P.Tester.teleport({{x:{px},y:{FLOOR},z:{pz}}})")
    s.wait(4)
    d = k.lot()
    check("4 a player in the road: the car waits and beeps", d["honks"] >= 1 and d["cars"] and d["cars"][0][1] == "in", d)
    s.js(f"P.Tester.teleport({{x:6.5,y:{FLOOR},z:-2.5}})")
    check("4 ...and goes on when the road is free", s.until(lambda: (lambda c: c and c[0][1] == "parked")(k.lot()["cars"]), 12, every=0.3), k.lot())

    # ---- 6
    s.until(lambda: k.lot()["cars"][0][5] == 0, 10, every=0.3)
    s.js("(ow.getEntities({type:'park:car'}).forEach(e => e.remove()), 1)")
    s.dbg("goes 0")
    check("6 without their car the family walks home", s.until(lambda: s.dump()["guests"]["n"] == 0, 70, every=1), s.dump()["guests"]["list"])

    # ---- 3
    s.dbg("open on")
    s.dbg("fast 6")
    touched, most, phases = watch(s, k, "parking1", 20)
    t2, m2, ph2 = [], 0, set()
    for _ in range(7):                                        # (nobody starts another ride: families come and go all the time)
        s.dbg("goes 0")
        t, m, ph = watch(s, k, "parking1", 8)
        t2, m2, ph2 = t2 + t, max(m2, m), ph2 | ph
    d = k.lot()
    check("3 a busy lot: cars come, park, back out and leave", d["came"] >= 6 and phases | ph2 >= {"in", "parked", "back", "out"}, (d["came"], phases | ph2, max(most, m2)))
    check("3 ...and no two cars ever touch", not touched and not t2, (touched + t2)[:2])
    road = s.js("ow.getEntities({type:'park:guest'}).map(e => v3(e.location))")
    x0, z0, x1, z1 = *w(r[0], r[1]), *w(0, 2.1)
    check("3 ...and nobody walks on the road", not [p for p in road if x0 < p[0] < x1 and z0 < p[2] < z1], road[:6])
    check("3 the park fills up, and there are never more guests than fit", all(n <= m for n, m in CROWD) and max(n for n, _ in CROWD) >= CROWD[0][1] - 2,
          (max(n for n, _ in CROWD), CROWD[0][1], len(CROWD)))
    s.dbg("open off")
    s.dbg("goes 0")
    done = s.until(lambda: s.dump()["guests"]["n"] == 0 and not k.lot()["cars"], 100, every=1)
    check("5 when the park closes everybody goes home and the lot is empty", done and k.mobs("car") == 0, (s.dump()["guests"]["list"], k.lot()))


def part_b(s, k):
    # the lot beyond the gate, turned sideways
    start_park(s, k, [("checkin1", 0, 4, 0), ("baby_pool", -12, 6, 0), ("little_slide", 12, 6, 0), ("twister_slide", -26, 8, 0), ("lazy_river", 28, 8, 0),
                      ("gate1", 0, -10, 0)])
    s.dbg("open off")
    ex, ez = 6, -24
    start_park(s, k, [("parking1", ex, ez, 1)])
    sent = s.dbg("parkcar 4")
    came = s.until(lambda: (lambda c: c and c[0][6] == 4 and c[0][5] == 0)(k.lot()["cars"]), 20, every=0.2)
    ways = s.dbg("ways")
    check("7 turned round, a family of four gets out of its car", came, (sent, k.lot()))
    check("7 ...and comes in through the gate", ways and all(len(v[1]) >= 1 for v in ways if v[0] == "come") and any(v[0] == "come" for v in ways), ways)
    s.dbg("goes 0")
    check("7 ...and pays", s.until(lambda: next(t for t in k.things() if t["key"] == "checkin1")["n"] >= 4, 60, every=1), k.lot())
    check("7 ...and goes home by car", s.until(lambda: not k.lot()["cars"], 100, every=0.5) and k.lot()["came"] == 1, (k.lot(), s.dump()["guests"]["list"]))

    # ---- 8
    old = k.thing("parking")
    base = s.dump()["park"]["most"] - LOTS["parking1"]["PARKING"]["room"]
    for key in ("parking2", "parking3"):
        s.dbg("parkcar 2")                                    # (somebody is just coming in: the builders send the car away)
        s.wait(1)
        price = LOTS[{"parking2": "parking1", "parking3": "parking2"}[key]]["up"]["price"]
        m0 = s.dump()["state"]["money"]
        no = s.dbg(f"upgrade {old['id']}")
        k.built(120)
        s.wait(3)
        th = k.thing("parking")
        d = s.dump()
        check(f"8 it becomes the {LOTS[key]['name']} for ${price}", not no and th["key"] == key and m0 - d["state"]["money"] <= price and m0 - d["state"]["money"] > price - 200, (no, th["key"], m0 - d["state"]["money"]))
        check(f"8 ...and {LOTS[key]['PARKING']['room']} more guests fit", d["park"]["most"] - base == LOTS[key]["PARKING"]["room"], (base, d["park"]["most"]))
        check("8 ...no old car stands about", k.mobs("car") == 0 and k.lot()["cars"] == [], k.lot())
        s.until(lambda: s.dump()["guests"]["n"] == 0, 60, every=1)
        s.wait(8)                                             # (the walk map)
    # fill it: every bay, one car after another
    n = len(LOTS["parking3"]["PARKING"]["bays"])
    s.dbg("open on")
    seen = set()
    end = time.time() + 90
    touched = []
    while time.time() < end and len(seen) < n:
        s.dbg("parkcar 1")
        cars = k.lot()["cars"]
        seen |= {c[0] for c in cars if c[1] == "parked"}
        boxes = [corners(c[2], c[3], c[4], 0.85, 1.6) for c in cars]
        touched += [(cars[i], cars[j]) for i in range(len(boxes)) for j in range(i + 1, len(boxes)) if overlap(boxes[i], boxes[j])]
        s.wait(0.4)
    check(f"8 cars use all {n} bays, front row and back row", len(seen) == n, sorted(seen))
    check("8 ...without touching", not touched, touched[:2])
    before = s.dump()["guests"]["n"]
    check("8 the bus comes", s.dbg("parkbus 5") is True and k.mobs("bus") == 1)
    stop = s.until(lambda: (lambda b: b if b and b[0] == "stop" and b[2] == 0 else None)(k.lot()["bus"]), 20, every=0.2)
    check("8 ...stops at the pavement and five guests get off", stop and s.dump()["guests"]["n"] >= before + 4, (before, s.dump()["guests"]["n"], k.lot()["bus"]))
    check("8 ...and drives away", s.until(lambda: not k.lot()["bus"], 15, every=0.3) and k.mobs("bus") == 0, k.lot()["bus"])

    # ---- 9
    s.restart()
    s.js(f"spawn('Tester', 6.5, {FLOOR}, -2.5)")
    s.dbg("open off")
    ok = s.until(lambda: s.dump()["guests"]["active"] and k.mobs("car") == len(k.lot()["cars"]) and k.mobs("bus") == 0, 40, every=1)
    check("9 after a restart no old cars stand about", ok, (k.mobs("car"), k.lot()))
    s.dbg("parkcar 2")
    s.wait(2)
    r = LOTS["parking3"]["size"]
    no = s.dbg(f"packup {old['id']}")
    gone = s.until(lambda: not k.thing("parking"), 60, every=1)
    s.wait(1)
    # turn 1: own (x, z) -> world (-z, x)
    x0, x1, z0, z1 = ex - r[1], ex - 1, ez - r[0] // 2, ez - r[0] // 2 + r[0] - 1
    left = s.js(f"(() => {{ let n = 0; for (let x = {x0}; x < {x1 + 1}; x++) for (let z = {z0}; z < {z1 + 1}; z++) for (let y = {GROUND}; y < {GROUND + 14}; y++) "
                f"if (block(x, y, z) !== (y === {GROUND} ? 'minecraft:grass_block' : 'minecraft:air')) n++; return n }})()", timeout=60)
    check("9 packed up: nothing is left, the grass is back", gone and left == 0 and k.mobs("car") == 0, (no, left, k.mobs("car")))
    check("9 ...and the extra room is gone", s.dump()["park"]["most"] == base, (base, s.dump()["park"]["most"]))


if __name__ == "__main__":
    sys.exit(main())
