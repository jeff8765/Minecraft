"""Water Park tests: the cafeteria (tools/park/things/cafeteria.py, scripts/brains/cafeteria.js) and its three levels:
Cafeteria -> Big Cafeteria -> Food Court. A flat world, one simulated player, the Grand Entrance, a Sprinkler (so the
guests have something else to do and get hungry), and two Cafeterias: A (turn 0, made better twice) and B (turn 1).
Numbers come from the things' own entries.

Usage: python tools/test_park_cafeteria.py [a|b|c|d|all] [--keep]     (all = a, b, c; d is a run of its own)
(builds its own copy first: python tools/make_park.py --things starter,pools,more,cafeteria --addon _work/park_cafeteria_<part>)

  part a (guests at level 1)
    1  both Cafeterias are built as planned (two turns), sign at the front corner, counter facing the entrance,
       one helper each; points add up
    2  guests queue at the counter, pay the ticket, sit at a seat (seat height, sitting pose), say Yum and come back
       to the entrance; never more guests seated than seats
    3  hungry guests go and eat at a cafeteria and are not hungry afterwards
  part b (making it better)
    4  refused with too little money, and when something is in the way (nothing changes then)
    5  level 2 and then level 3: the price is paid, same entrance square and turn, built as planned with nothing of
       the old level left over, the right number of helpers, th.n kept, points go up, guests pay the new ticket and
       sit at the new seats; level 3 has no next level
  part c (the player, a restart, packing up)
    6  tapping each counter gives its treat (pizza; pizza, burger, sundae at the Food Court) and they can be eaten
    7  a restart keeps the level and doubles nothing
    8  packing up the Food Court: nothing left, the grass back, the Food Court's kit in the bag
    9  no content-log errors
  part d (fries and soda, the add-ons, an old plan, the old stands)
    d1 fries and soda at the first counter; an add-on is refused: too few stars, no dollars, no room on either side
    d2 the first add-on goes to the side with room; built as planned with its table, counter and helper; paid; points
    d3 guests eat at the add-ons' tables; the player gets each counter's treat
    d4 making the Cafeteria better keeps its add-ons; all eight fit on the Food Court and guests can walk there
    d5 a cafeteria built before its plan changed is built again by itself
    d6 a restart keeps the add-ons; packing up gives the kit and the add-ons' dollars back
    d7 an old Lemonade Stand and Snack Bar still work, and packing one up gives dollars instead of a kit
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND  # noqa: E402
from park import core_gen as C  # noqa: E402
from park.people import STAFF_ID, POSES  # noqa: E402
from park.plan import Table  # noqa: E402
from park.things import cafeteria as CA, more as MO, pools as PO, starter as ST  # noqa: E402
from park import cafeteria_models as M  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
PART = next((a for a in sys.argv[1:] if a in ("a", "b", "c", "d", "all")), "all")
ADDON = ROOT / "_work" / f"park_cafeteria_{PART}"
SERVER, PORT = next((a[9:].split(":") for a in sys.argv if a.startswith("--server=")), ("server_mountain", 19380))   # --server=folder:port
PORT = int(PORT)
GY = GROUND                # the flat world's top grass block (nothing here digs)
FL = GY + 1
_tab = Table()
for _t in ST.THINGS + PO.THINGS + MO.THINGS + CA.THINGS:
    _tab.add(_t)
THING = {t["key"]: t for t in _tab.things}
RAW = {t["key"]: t for t in ST.THINGS + PO.THINGS + MO.THINGS + CA.THINGS}
results = []

LAYOUT = {"A": ("cafeteria1", -20, -20, 0), "B": ("cafeteria1", 20, -16, 1), "S": ("sprinkler", 10, -30, 0)}
LAYOUT_D = {"D": ("cafeteria1", 0, -21, 0), "S": ("sprinkler", 34, -14, 0)}
LAMP = (-25, -16, 0)        # a lamp's entrance square: the lamp stands where level 2 of A would go
CHECKIN_AT = (0, 4)
DIRS = {0: "North", 1: "East", 2: "South", 3: "West"}


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


# ---------------------------------------------------------------- a thing's squares (the same sums as build.js)
def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


class Th:
    def __init__(self, key, ex, ez, f, y=GY):
        self.ex, self.ez = ex, ez
        self.f, self.y = f, y
        self.id = None
        self.set_key(key)

    def set_key(self, key):
        """Another level round the same entrance square."""
        self.key, self.d = key, THING[key]
        self.blocks = RAW[key]["_blocks"]
        self.stand()

    def stand(self):
        tx, tz = turn(*self.d["enter"], self.f)
        self.x, self.z = self.ex - tx, self.ez - tz

    def set_adds(self, key, adds):
        """A cafeteria level with add-ons [[key, side], ...]."""
        self.key = key
        self.d = CA.compose(dict(THING[key], _blocks=RAW[key]["_blocks"]), adds)
        self.blocks = self.d["_blocks"]
        self.stand()

    def at(self, lx, ly, lz):
        dx, dz = turn(lx, lz, self.f)
        return self.x + dx, self.y + ly, self.z + dz

    def pt(self, x, y, z):
        dx, dz = turn(x - 0.5, z - 0.5, self.f)
        return self.x + 0.5 + dx, self.y + y, self.z + 0.5 + dz

    def rect(self, grow=0):
        w, d = self.d["size"]
        a, b = self.at(0, 0, 0), self.at(w - 1, 0, d - 1)
        return min(a[0], b[0]) - grow, max(a[0], b[0]) + grow, min(a[2], b[2]) - grow, max(a[2], b[2]) + grow

    def box(self, grow=0):
        x0, x1, z0, z1 = self.rect(grow + self.d["over"])
        return x0, self.y - self.d["deep"] - grow, z0, x1, self.y + self.d["high"] + grow, z1

    def plan(self):
        out = {}
        for spec, x0, y0, z0, x1, y1, z1 in self.blocks:
            bid = spec if isinstance(spec, str) else spec["id"]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        out[(x, y, z)] = bid
        return out

    def counts(self):
        c = {}
        for bid in self.plan().values():
            if bid != "minecraft:air":                       # (a hole in something, like a donut's)
                c[bid] = c.get(bid, 0) + 1
        return c


def layout():
    site = Th("checkin3", *CHECKIN_AT, 0)
    ths = {n: Th(k, x, z, f) for n, (k, x, z, f) in LAYOUT.items()}
    big = Th("cafeteria3", *LAYOUT["A"][1:])                # A at its biggest
    lamp = Th("lamp", *LAMP)
    l2 = Th("cafeteria2", *LAYOUT["A"][1:])
    a1 = ths["A"]
    lx, _, lz = lamp.at(0, 0, 0)
    r2, r1 = l2.rect(), a1.rect(1)
    assert r2[0] <= lx <= r2[1] and r2[2] <= lz <= r2[3], "the lamp must be in level 2's way"
    assert not (r1[0] <= lx <= r1[1] and r1[2] <= lz <= r1[3]), "the lamp must not touch level 1"
    allt = [site, big, ths["B"], ths["S"]]
    for a in allt:
        for b in allt:
            if a is b:
                continue
            x0, x1, z0, z1 = a.rect(1)
            bx0, bx1, bz0, bz1 = b.rect()
            assert not (bx0 <= x1 and bx1 >= x0 and bz0 <= z1 and bz1 >= z0), f"{a.key} too near {b.key}"
        x0, x1, z0, z1 = a.rect()
        far = max(abs(x0 - CHECKIN_AT[0]), abs(x1 - CHECKIN_AT[0]), abs(z0 - CHECKIN_AT[1]), abs(z1 - CHECKIN_AT[1]))
        assert far <= C.PARK["RADIUS"], f"{a.key} too far"
    return site, ths, lamp


# ---------------------------------------------------------------- talking to the game
def dump_things(s):
    return {t["id"]: t for t in s.dump()["state"]["things"]}


def cafe(s, th):
    return s.dbg(f"cafe {th.id}") or {}


def cb(s, box):
    return s.js("S.cb(%d,%d,%d,%d,%d,%d)" % box, timeout=60)


def mobs_near(s, type_, box):
    x0, y0, z0, x1, y1, z1 = box
    return [e for e in s.js(f"ents('{type_}')") if x0 <= e[1] <= x1 + 1 and z0 <= e[3] <= z1 + 1]


def points_of(keys):
    """The park's points for these things (in the order they were placed), as park.js counts them."""
    seen, fun, beauty = {}, 0.0, 0.0
    for k in keys:
        f = C.SAME[min(seen.get(k, 0), len(C.SAME) - 1)]
        seen[k] = seen.get(k, 0) + 1
        fun += THING[k]["fun"] * f
        beauty += THING[k]["beauty"] * f
    return round(fun) + round(min(beauty, C.BEAUTY_MOST))


def money(s):
    return s.dump()["state"]["money"]


CB = "(S.cb=(a,b,c,d,e,f)=>{const m={};for(let x=a;x<=d;x++)for(let y=b;y<=e;y++)for(let z=c;z<=f;z++){const t=block(x,y,z);m[t]=(m[t]||0)+1}return m},1)"


def setup_world(s):
    s.area(-64, -64, 63, 63, "park")
    s.js(CB)
    s.js(f"spawn('Tester', 0.5, {FL}, 0.5)")
    s.wait(5)


def place_all(s, site, ths):
    ans = s.dbg(f"place checkin3 {CHECKIN_AT[0]} {GY} {CHECKIN_AT[1]} 0")
    check("0 the Grand Entrance is placed", isinstance(ans, int), ans)
    site.id = ans
    s.until(lambda: dump_things(s).get(site.id, {}).get("built"), 30)
    for n, th in ths.items():
        _, x, z, f = {**LAYOUT, **LAYOUT_D}[n]
        ans = s.dbg(f"place {th.key} {x} {GY} {z} {f}")
        if not check(f"0 {th.key} {n} is placed (turn {f})", isinstance(ans, int), ans):
            continue
        th.id = ans
        s.wait(0.3)
    got = s.until(lambda: all(dump_things(s).get(th.id, {}).get("built") for th in ths.values() if th.id), 90, every=2)
    check("0 ...and all of them are built", got, [t["key"] for t in dump_things(s).values() if not t.get("built")])
    s.cmd("scriptevent park:money 100000 Tester")


def built_as_planned(s, th, label):
    want = th.counts()
    x0, _, z0, x1, y1, z1 = th.box()
    got = cb(s, (x0, th.y, z0, x1, y1, z1))
    w, d = th.d["size"]
    want_all = dict(want)
    want_all["minecraft:air"] = (x1 - x0 + 1) * (z1 - z0 + 1) * (y1 - th.y + 1) - sum(want.values())
    bad = {b: (n, got.get(b, 0)) for b, n in want_all.items() if got.get(b, 0) != n}
    extra = {b: n for b, n in got.items() if b not in want_all}
    return check(f"{label} built as planned, nothing else in its box (turn {th.f})", not bad and not extra, (bad, extra))


def staff_at(s, th):
    return mobs_near(s, STAFF_ID, th.box())


def sits_ok(def_, sits):
    seats = {tuple(round(v, 2) for v in s["at"]) for s in def_["seats"]}
    return all((round(r[0], 2), round(r[1], 2), round(r[2], 2)) in seats for r in sits) and all(abs(r[1] - CA.SEAT_Y) < 0.01 for r in sits)


def guests_at_work(s, th, label, sat_more=2, seconds=360):
    """Wait until guests have eaten at th (sat_more more than now) and one came back; -> the 'cafe' answer."""
    d = th.d
    first = cafe(s, th).get("log") or {}
    sat0, back0 = first.get("sat", 0), first.get("back", 0)
    most_riders, seen_seated = 0, []

    def enough():
        nonlocal most_riders
        c = cafe(s, th)
        most_riders = max(most_riders, len(c.get("riders", [])))
        for r in c.get("riders", []):
            if r[0] == "eat":
                seen_seated.append(r)
        log = c.get("log") or {}
        return c if log.get("sat", 0) >= sat0 + sat_more and log.get("back", 0) > back0 else None
    got = s.until(enough, seconds, every=1)
    c = got or cafe(s, th)
    log = c.get("log") or {}
    check(f"{label} guests sit and eat at the {d['name']}", got, c)
    check(f"{label} ...they sit on the seats, at seat height", log.get("sits") and sits_ok(d, log["sits"][-sat_more:]),
          log.get("sits"))
    if seen_seated:
        r = seen_seated[-1]
        check(f"{label} ...in the sitting pose", r[4] == c.get("eat_pose") and abs(r[2] - CA.SEAT_Y) < 0.02, r)
    check(f"{label} ...never more on it than seats ({d['cap']})", most_riders <= d["cap"] and log.get("most", 0) <= len(d["seats"]),
          (most_riders, log.get("most")))
    check(f"{label} ...they say Yum and come back to the entrance", log.get("yum", 0) >= 1 and log.get("back", 0) > back0, log)
    return c


# ---------------------------------------------------------------- part a
def part_a(s, site, ths):
    A, B = ths["A"], ths["B"]
    for n in ("A", "B"):
        th = ths[n]
        built_as_planned(s, th, f"1 Cafeteria {n}")
        check(f"1 ...its sign is at its front corner", s.js("block(%d,%d,%d)" % th.at(0, 1, 0)) == C.SIGN_ID)
        cx, cz = th.d["counters"][0]
        face = s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getState('minecraft:cardinal_direction')" % th.at(cx, 1, cz))
        check("1 ...its counter faces the entrance", face == DIRS[th.f].lower(), face)
    s.until(lambda: len(s.js(f"ents('{STAFF_ID}')")) >= 3, 20)
    for n in ("A", "B"):
        st = staff_at(s, ths[n])
        check(f"1 one helper at Cafeteria {n}", len(st) == 1, st)
        if st:
            want = ths[n].pt(*ths[n].d["mobs"][0]["at"])
            check("1 ...behind the counter", abs(st[0][1] - want[0]) < 0.1 and abs(st[0][3] - want[2]) < 0.1, (st, want))
    d = s.dump()
    want = points_of([ths[n].key for n in ("A", "B", "S")])
    check("1 the park's points add up", d["park"]["points"]["total"] == want, (d["park"]["points"], want))

    # ---- 2 guests
    s.dbg("fast 6")
    for n in ("A", "B"):
        guests_at_work(s, ths[n], f"2 [{n}]")
    logs = [cafe(s, ths[n]).get("log") or {} for n in ("A", "B")]
    check("2 guests wait their turn in a queue (looking at the counter)", sum(l.get("queued", 0) for l in logs) >= 1, logs)
    check("2 ...and order at the front", all(l.get("ordered", 0) >= 1 for l in logs), logs)
    things = dump_things(s)
    for n in ("A", "B"):
        t = things[ths[n].id]
        check(f"2 guests pay ${ths[n].d['ticket']} a go at {n}", t.get("n") and abs(t.get("cash", 0) - ths[n].d["ticket"] * t["n"]) < 0.5, t)
    looked = [l.get("looks", 0) for l in logs]
    check("2 eating guests look round between bites", sum(looked) >= 1, looked)

    # ---- 3 hungry guests
    n = s.until(lambda: s.dbg("cafehungry"), 60, every=2)
    check("3 some guests are made hungry", n, n)
    fed = s.until(lambda: sum((cafe(s, ths[k]).get("log") or {}).get("fed", 0) for k in ("A", "B")), 200, every=2)
    check("3 a hungry guest comes to a cafeteria to eat", fed, [cafe(s, ths[k]).get("log") for k in ("A", "B")])
    left = s.until(lambda: (lambda m: m if not any(x[1] for x in m) else None)(s.dbg("cafehungry ?") or []), 240, every=3)
    check("3 ...and none of them is still hungry after eating", left is not None, s.dbg("cafehungry ?"))


# ---------------------------------------------------------------- part b
def part_b(s, site, ths, lamp):
    A = ths["A"]
    s.dbg("fast 6")
    s.until(lambda: dump_things(s)[A.id].get("n"), 200, every=2)
    t0 = dump_things(s)[A.id]
    staff0 = len(s.js(f"ents('{STAFF_ID}')"))

    # ---- 4 refused
    s.cmd("scriptevent park:money -100000000 Tester")
    say = s.dbg(f"upgrade {A.id}")
    t = dump_things(s)[A.id]
    check("4 making it better is refused with too little money", isinstance(say, str) and "dollar" in say.lower(), say)
    check("4 ...and nothing changes", t["key"] == "cafeteria1" and t["x"] == t0["x"] and t["z"] == t0["z"] and t.get("built"), t)
    s.cmd("scriptevent park:money 100000 Tester")
    ans = s.dbg(f"place lamp {LAMP[0]} {GY} {LAMP[1]} {LAMP[2]}")
    check("4 a lamp stands where the bigger one would go", isinstance(ans, int), ans)
    lamp.id = ans
    s.until(lambda: dump_things(s).get(lamp.id, {}).get("built"), 30)
    m0 = money(s)
    say = s.dbg(f"upgrade {A.id}")
    m1 = money(s)
    t = dump_things(s)[A.id]
    check("4 ...so making it better is refused (needs more room)", isinstance(say, str) and "room" in say.lower(), say)
    check("4 ...nothing changes and nothing is paid", t["key"] == "cafeteria1" and t.get("built") and m1 >= m0, (t, m0, m1))
    built_as_planned(s, A, "4 ...the Cafeteria is still")
    say = s.dbg(f"packup {lamp.id}")
    s.until(lambda: lamp.id not in dump_things(s), 30)

    # ---- 5 level 2, level 3
    for key in ("cafeteria2", "cafeteria3"):
        old = A.d
        price = old["up"]["price"]
        before = dump_things(s)[A.id]
        pts0 = s.dump()["park"]["points"]["total"]
        m0 = money(s)
        say = s.dbg(f"upgrade {A.id}")
        m1 = money(s)
        lab = f"5 [{THING[key]['name']}]"
        check(f"{lab} making it better works", say is None, say)
        check(f"{lab} ...it costs ${price}", -price - 1 <= m1 - m0 <= -price + 120, (m0, m1))
        A.set_key(key)
        got = s.until(lambda: (lambda t: t if t.get("built") and t["key"] == key else None)(dump_things(s)[A.id]), 120, every=2)
        check(f"{lab} ...it is built", got, dump_things(s)[A.id])
        t = got or dump_things(s)[A.id]
        check(f"{lab} ...round the same entrance square, the same turn", t["x"] == A.x and t["z"] == A.z and t["f"] == A.f,
              (t, A.x, A.z))
        check(f"{lab} ...it keeps its count of goes", t.get("n", 0) >= before.get("n", 0) and before.get("n", 0) > 0,
              (before.get("n"), t.get("n")))
        s.wait(2)
        built_as_planned(s, A, f"{lab} ...")
        x0, x1, z0, z1 = A.rect()
        old_box = Th(old["key"], A.ex, A.ez, A.f).box()
        check(f"{lab} ...the old level's box lies inside the new one (so nothing of it is left)",
              x0 <= old_box[0] and old_box[3] <= x1 and z0 <= old_box[2] and old_box[5] <= z1, (A.rect(), old_box))
        want_staff = len(A.d["mobs"])
        st = s.until(lambda: (lambda e: e if len(e) == want_staff else None)(staff_at(s, A)), 20)
        check(f"{lab} ...{want_staff} helpers there", st and len(st) == want_staff, staff_at(s, A))
        staff1 = len(s.js(f"ents('{STAFF_ID}')"))
        staff0 += want_staff - len(old["mobs"])
        check(f"{lab} ...and no helpers doubled anywhere", staff1 == staff0, (staff1, staff0))
        pts1 = s.dump()["park"]["points"]["total"]
        want = points_of([ths[n].key for n in ("A", "B", "S")])
        check(f"{lab} ...the park's points go up ({pts0} -> {want})", pts1 == want and pts1 > pts0, (pts0, pts1))
        n0, c0 = t.get("n", 0), t.get("cash", 0)
        guests_at_work(s, A, lab, sat_more=3)
        t = dump_things(s)[A.id]
        dn, dc = t["n"] - n0, t["cash"] - c0
        check(f"{lab} ...guests pay the new ticket (${A.d['ticket']})", dn > 0 and abs(dc - A.d["ticket"] * dn) < 0.5, (dn, dc))
        c = cafe(s, A)
        check(f"{lab} ...queues at {len(A.d['counters'])} counters", len(c.get("lines", [])) == len(A.d["counters"]), c.get("lines"))
    used = {r[3] for r in (cafe(s, A).get("log") or {}).get("sits", [])}
    check("5 guests use more than one table at the Food Court", len(used) >= 2, used)
    say = s.dbg(f"upgrade {A.id}")
    check("5 the Food Court is as good as it gets", isinstance(say, str) and "good as it gets" in say, say)
    check("5 ...and stays the Food Court", dump_things(s)[A.id]["key"] == "cafeteria3")


# ---------------------------------------------------------------- part c
def tap_counter(s, th, k, item):
    cx, cz = th.d["counters"][k]
    px, py, pz = th.pt(cx + 0.5, 1, cz - 0.7)
    s.js(f"(P.Tester.teleport({{x:{px},y:{py},z:{pz}}}), clearInv(P.Tester), give(P.Tester, 'minecraft:stick'))")
    s.wait(0.6)
    x, y, z = th.at(cx, 1, cz)
    s.js(f"(tap(P.Tester, {x}, {y}, {z}, '{DIRS[th.f]}'), 1)")
    s.wait(1)
    return s.js(f"count(P.Tester, '{item}')")


def eat(s, item):
    s.js("(P.Tester.getComponent('minecraft:player.hunger').setCurrentValue(6), 1)")
    s.js(f"(hold(P.Tester, '{item}'), P.Tester.useItemInSlot(0), 1)")
    s.until(lambda: s.js(f"count(P.Tester, '{item}')") == 0, 8, every=.5)      # (1.6 seconds in the game; longer on a busy computer)
    s.js("(P.Tester.stopUsingItem(), 1)")
    left = s.js(f"count(P.Tester, '{item}')")
    hunger = s.js("P.Tester.getComponent('minecraft:player.hunger').currentValue")
    return left == 0 and hunger > 6, (left, hunger)


def part_c(s, site, ths):
    A, B = ths["A"], ths["B"]
    s.dbg("fast 1")
    # ---- 6 treats
    taps = [(B, 0, M.PIZZA)] + [(A, k, M.TREATS[A.plan()[(cx, 1, cz)]]) for k, (cx, cz) in enumerate(A.d["counters"])]
    for th, k, item in taps:
        n = tap_counter(s, th, k, item)
        check(f"6 tapping counter {k + 1} of the {th.d['name']} gives {item}", n == 1, s.js("inv(P.Tester)"))
        if n == 1:
            ok, got = eat(s, item)
            check(f"6 ...and it can be eaten", ok, got)
    s.js("(clearInv(P.Tester), 1)")
    s.js(f"(P.Tester.teleport({{x:0.5,y:{FL},z:0.5}}), 1)")

    # ---- 7 a restart
    before = s.dump()
    staff0 = s.js(f"ents('{STAFF_ID}')")
    s.restart()
    s.cmd("gamerule domobspawning false")
    s.js(f"spawn('Tester', 0.5, {FL}, 0.5)")
    s.js(CB)
    s.wait(8)
    after = s.dump()
    check("7 after a restart the things and their levels are remembered",
          [t["key"] for t in after["state"]["things"]] == [t["key"] for t in before["state"]["things"]], after["state"]["things"])
    s.wait(4)
    staff = s.js(f"ents('{STAFF_ID}')")
    check("7 the helpers are not doubled", len(staff) == len(staff0), (staff0, staff))
    check(f"7 the Food Court still has {len(A.d['mobs'])} helpers", len(staff_at(s, A)) == len(A.d["mobs"]), staff_at(s, A))
    built_as_planned(s, A, "7 the Food Court is still")
    s.dbg("fast 6")
    got = s.until(lambda: (lambda c: c if (c.get("log") or {}).get("sat") else None)(cafe(s, A)), 200, every=3)
    check("7 guests eat at the Food Court again", got, cafe(s, A))

    # ---- 8 packing up the Food Court
    s.dbg("fast 1")
    say = s.dbg(f"packup {A.id}")
    gone = s.until(lambda: A.id not in dump_things(s), 30)
    check("8 the Food Court is packed up", say is None and gone, say)
    s.wait(2)
    x0, y0, z0, x1, y1, z1 = A.box()
    got = cb(s, (x0, A.y + 1, z0, x1, y1, z1))
    check("8 ...nothing is left above the ground", set(got) == {"minecraft:air"}, got)
    w, d = A.d["size"]
    got = cb(s, (x0, A.y, z0, x1, A.y, z1))
    check("8 ...the grass is back", got == {"minecraft:grass_block": w * d}, got)
    check("8 ...its helpers went with it", not staff_at(s, A), staff_at(s, A))
    check("8 ...the Food Court's kit is in your bag", s.js("count(P.Tester, 'park:kit_cafeteria3')") >= 1, s.js("inv(P.Tester)"))


# ---------------------------------------------------------------- part d
def part_d(s, site, ths):
    D = ths["D"]
    adds = []
    THINGS_NOW = lambda: dump_things(s)[D.id]
    prices = {a["key"]: a["price"] for a in CA.ADDONS}

    def built():
        s.until(lambda: THINGS_NOW().get("built"), 90, every=1)
        s.wait(2)
        t = THINGS_NOW()
        return t

    def add(key, side, lab):
        m0 = money(s)
        say = s.dbg(f"addon {D.id} {key} any")
        m1 = money(s)
        adds.append([key, side])
        D.set_adds(D.key, adds)
        t = built()
        name = CA.ADDON[key]["name"]
        check(f"{lab} the {name} is built on ({'left' if side == 'l' else 'right'} in the plan)", say is None and t.get("adds") == adds
              and (t["x"], t["z"]) == (D.x, D.z), (say, t, D.x, D.z))
        check(f"{lab} ...for ${prices[key]}", -prices[key] - 1 <= m1 - m0 <= -prices[key] + 120, (m0, m1))
        built_as_planned(s, D, f"{lab} ...")
        want = len(D.d["mobs"])
        st = s.until(lambda: (lambda e: e if len(e) == want else None)(staff_at(s, D)), 20)
        check(f"{lab} ...{want} helpers now", st, staff_at(s, D))

    def taste(k, lab):
        cx, cz = D.d["counters"][k]
        item = M.TREATS[D.plan()[(cx, 1, cz)]]
        n = tap_counter(s, D, k, item)
        check(f"{lab} counter {k + 1} gives {item}", n == 1, s.js("inv(P.Tester)"))
        if n == 1:
            check("   ...and it can be eaten", *eat(s, item))

    # ---- d1
    for block, item in ((M.FRIES_COUNTER, M.FRIES), (M.SODA_MACHINE, M.SODA)):
        x, y, z = next(k for k, b in D.plan().items() if b == block)
        D.d = dict(D.d, counters=D.d["counters"] + [[x, z]])
        taste(len(D.d["counters"]) - 1, "d1 [fries and soda]")
    D.set_key("cafeteria1")
    s.dbg("fast 1")
    say = s.dbg(f"addon {D.id} donuts")
    check("d1 the Donut Bar is refused in a park with few stars", isinstance(say, str) and "13 stars" in say, say)
    s.cmd("scriptevent park:money -100000000 Tester")
    say = s.dbg(f"addon {D.id} hot_dogs any")
    check("d1 an add-on is refused without the dollars", isinstance(say, str) and "Not enough" in say, say)
    s.cmd("scriptevent park:money 100000 Tester")
    x0, x1, z0, z1 = D.rect()
    lamps = [Th("lamp", x1 + 2, z0 + 2, 0), Th("lamp", x0 - 2, z0 + 2, 0)]
    for lamp in lamps:
        lamp.id = s.dbg(f"place lamp {lamp.ex} {GY} {lamp.ez} 0")
    s.until(lambda: all(dump_things(s).get(l.id, {}).get("built") for l in lamps), 30)
    m0 = money(s)
    say = s.dbg(f"addon {D.id} hot_dogs any")
    check("d1 ...and with a lamp on both sides: it says how much room it needs", isinstance(say, str) and "3 free blocks" in say and money(s) >= m0
          and not THINGS_NOW().get("adds"), say)
    s.dbg(f"packup {lamps[1].id}")                                 # the -x side ("l") is free now
    s.until(lambda: lamps[1].id not in dump_things(s), 30)

    # ---- d2
    pts0 = s.dump()["park"]["points"]["total"]
    add("hot_dogs", "l", "d2")
    pts1 = s.dump()["park"]["points"]["total"]
    check("d2 ...the park's points go up", pts1 == pts0 + CA.ADDON["hot_dogs"]["fun"], (pts0, pts1))
    cz = D.d["counters"][0][1]
    check("d2 ...its sign is on the counter's end", s.js("block(%d,%d,%d)" % D.at(0, 2, cz)) == C.SIGN_ID)
    say = s.dbg(f"addon {D.id} hot_dogs any")
    check("d2 the same add-on twice is refused", isinstance(say, str) and "already" in say, say)
    s.dbg(f"packup {lamps[0].id}")
    s.until(lambda: lamps[0].id not in dump_things(s), 30)
    add("snack_shack", "r", "d2")

    # ---- d3
    base = len(THING[D.key]["counters"])
    for k in range(base, len(D.d["counters"])):
        taste(k, "d3")
    s.js(f"(clearInv(P.Tester), P.Tester.teleport({{x:0.5,y:{FL},z:0.5}}), 1)")
    s.dbg("fast 6")
    guests_at_work(s, D, "d3", sat_more=3)

    def wings_used():
        """The add-ons (by their first counter) whose seats guests have sat on."""
        sits = {(round(r[0], 2), round(r[2], 2)) for r in (cafe(s, D).get("log") or {}).get("sits", [])}
        used.update(q["counters"][0] for q in D.d["seats"] if (round(q["at"][0], 2), round(q["at"][2], 2)) in sits and q["counters"][0] >= base)
        return used
    used = set()
    got = s.until(lambda: len(wings_used()) == 2, 240, every=1)
    check("d3 guests eat at the tables of both add-ons", got, used)

    # ---- d4
    s.dbg("fast 1")
    m0 = money(s)
    say = s.dbg(f"upgrade {D.id}")
    D.set_adds("cafeteria2", adds)
    t = built()
    check("d4 the Cafeteria is made better and keeps its add-ons", say is None and t["key"] == "cafeteria2" and t["adds"] == adds and (t["x"], t["z"]) == (D.x, D.z), (say, t))
    built_as_planned(s, D, "d4 ...")
    say = s.dbg(f"upgrade {D.id}")
    D.set_adds("cafeteria3", adds)
    built()
    built_as_planned(s, D, "d4 [Food Court] ...")
    w = {"l": 3, "r": 4}
    for a in CA.ADDONS:
        if a["key"] in ("hot_dogs", "snack_shack"):
            continue
        side = "l" if w["l"] < w["r"] else "r"
        w[side] += a["width"]
        add(a["key"], side, "d4")
    base = len(THING["cafeteria3"]["counters"])
    for k in range(base, len(D.d["counters"])):
        taste(k, "d4")
    s.js(f"(clearInv(P.Tester), P.Tester.teleport({{x:0.5,y:{FL},z:0.5}}), 1)")
    s.wait(12)                                                     # a fresh walk map
    s.dbg("fast 6")
    guests_at_work(s, D, "d4", sat_more=4)
    check("d4 guests find their way to everything", not s.dump()["guests"]["lost"], s.dump()["guests"]["lost"])
    used = set()
    s.until(lambda: len(wings_used()) >= 4, 200, every=1)
    check("d4 guests eat at many add-ons", len(used) >= 4, used)

    # ---- d5
    s.dbg("fast 1")
    x, y, z = D.at(*next(k for k, b in D.plan().items() if b == M.FRIES_COUNTER))
    s.cmd(f"setblock {x} {y} {z} minecraft:smooth_quartz")
    s.wait(8)
    check("d5 a cafeteria of today's plan is left alone", s.js(f"block({x},{y},{z})") == "minecraft:smooth_quartz")
    s.dbg(f"oldplan {D.id}")
    got = s.until(lambda: s.js(f"block({x},{y},{z})") == M.FRIES_COUNTER, 60, every=1)
    built()
    check("d5 one of an older plan gets its fries by itself", got and THINGS_NOW().get("rev") == CA.REV, THINGS_NOW())
    built_as_planned(s, D, "d5 ...")

    # ---- d7 (before the restart, so that the old stands are in it too)
    olds = {}
    for key, x, z in (("lemonade", 40, -30), ("snack_bar", -40, -34)):
        olds[key] = s.dbg(f"place {key} {x} {GY} {z} 0")
    s.until(lambda: all(dump_things(s).get(i, {}).get("built") for i in olds.values()), 40)
    s.dbg("open off")
    s.until(lambda: s.dump()["guests"]["n"] == 0, 150, every=2)
    for key, i in olds.items():
        m0 = money(s)
        s.dbg(f"packup {i}")
        s.until(lambda: i not in dump_things(s), 30)
        s.wait(1)
        m1 = money(s)
        kit = s.js(f"count(P.Tester, 'park:kit_{key}')")
        check(f"d7 an old {THING[key]['name']} gives ${THING[key]['price']} back, no kit", m1 - m0 == THING[key]["price"] and kit == 0, (m0, m1, kit))
        say = s.dbg(f"buy {key}")
        check("d7 ...and the shop does not sell it", isinstance(say, str) and "does not sell" in say, say)

    # ---- d6
    s.restart()
    s.cmd("gamerule domobspawning false")
    s.js(f"spawn('Tester', 0.5, {FL}, 0.5)")
    s.js(CB)
    s.wait(10)
    t = THINGS_NOW()
    check("d6 after a restart it has all its add-ons", t["adds"] == adds and t["key"] == "cafeteria3", t)
    check("d6 ...and as many helpers", len(staff_at(s, D)) == len(D.d["mobs"]), (len(staff_at(s, D)), len(D.d["mobs"])))
    built_as_planned(s, D, "d6 ...")
    m0 = money(s)
    say = s.dbg(f"packup {D.id}")
    s.until(lambda: D.id not in dump_things(s), 60)
    s.wait(2)
    m1 = money(s)
    back = sum(a["price"] for a in CA.ADDONS)
    check(f"d6 packed up: its add-ons' ${back} come back", say is None and m1 - m0 == back, (say, m0, m1))
    check("d6 ...and the Food Court's kit", s.js("count(P.Tester, 'park:kit_cafeteria3')") == 1, s.js("inv(P.Tester)"))
    x0, y0, z0, x1, y1, z1 = D.box()
    got = cb(s, (x0, D.y, z0, x1, y1, z1))
    check("d6 ...nothing is left, the grass is back", set(got) == {"minecraft:air", "minecraft:grass_block"}
          and got["minecraft:grass_block"] == D.d["size"][0] * D.d["size"][1], got)


def main():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,pools,more,cafeteria", "--addon", str(ADDON)])
    if r.returncode:
        return 1
    site, ths, lamp = layout()
    if PART == "d":
        ths = {n: Th(k, x, z, f) for n, (k, x, z, f) in LAYOUT_D.items()}
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
        setup_world(s)
        place_all(s, site, ths)
        if PART in ("a", "all"):
            part_a(s, site, ths)
        if PART in ("b", "c", "all"):
            part_b(s, site, ths, lamp)
        if PART in ("c", "all"):
            part_c(s, site, ths)
        if PART == "d":
            part_d(s, site, ths)
        errors = s.park_errors()
        check("9 no content-log errors", not errors, errors[:8])
        if "--keep" in sys.argv:
            input("server kept running; press Enter to stop")
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
