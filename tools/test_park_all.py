"""Water Park: the whole park at once. Every thing of every module is built in one park (the real add-on, not a
private copy), guests come at their normal speed, and the test measures how fast the dollars come in at three
stages of the game. Use it to tune prices (tools/park/core_gen.py and the things' own numbers).

    python tools/test_park_all.py [server-folder] [port] [--quick]

    1  the start: the Newbie Check-In Station and a Baby Pool. Dollars a minute?
    2  a small park: plus the Sprinkler, Beach Chairs, Lemonade Stand and the cheap decorations
    3  everything, every thing at its best level (Royal Palace Entrance, Food Court, Royal Gate): all built, twenty stars,
       guests can walk to every entrance, every ride gets used, nobody gets stuck, no content-log errors.
       Robbers and sneaks come as in the real game (the park has every defense).
--quick: shorter measuring times (the numbers are then rough).
"""
import importlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_park  # noqa: E402
import park_bds  # noqa: E402
from park_bds import ParkServer  # noqa: E402
from park import core_gen as C  # noqa: E402
from park.plan import check as plan_check  # noqa: E402
from park.things import cafeteria as CA  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
QUICK = "--quick" in sys.argv
# --start: only the start and the small park;  --full: only the full park (the two can run at once, on two servers)
ONLY = "start" if "--start" in sys.argv else "full" if "--full" in sys.argv else ""
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
GROUND = park_bds.DEEP_GROUND
FLOOR = GROUND + 1
THINGS = [plan_check(t) for name in make_park.THINGS_FROM for t in importlib.import_module(f"park.things.{name}").THINGS]
THING = {t["key"]: t for t in THINGS}
SMALL = ["sprinkler", "beach_chairs", "cafeteria1", "palm", "flowers", "lamp"]


# the Cafeteria's add-ons, each on the side with fewer of them (as the game builds them)
ALL_ADDONS = []
for _a in CA.ADDONS:
    _wide = {side: sum(CA.ADDON[k]["width"] for k, x in ALL_ADDONS if x == side) for side in "lr"}
    ALL_ADDONS.append([_a["key"], "l" if _wide["l"] < _wide["r"] else "r"])


def chain(t):
    """A thing and its better levels."""
    out = [t]
    while out[-1].get("up"):
        out.append(THING[out[-1]["up"]["key"]])
    return out


# what gets placed: everything that is sold (better levels are made from their first level)
PLACED = [t for t in THINGS if t["brain"] != "checkin" and t["group"] != "start" and not t.get("zone")]
BEST = {t["key"]: chain(t)[-1]["key"] for t in PLACED}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


# ---------------------------------------------------------------- where everything goes
def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def footprint(t, ex, ez, f):
    """The squares a thing covers when its entrance is on (ex, ez), turned f."""
    w, d = t["size"]
    ax, az = t["enter"]
    corners = [tuple(a + b for a, b in zip((ex, ez), turn(lx - ax, lz - az, f))) for lx, lz in ((0, 0), (w - 1, d - 1))]
    return (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))


def layout():
    """-> {key: (entrance x, entrance z, turn)}. Rows of things along walkways: the Check-In Station's own row
    (z 0) has things on both sides, then one more row each way."""
    m = C.PARK["RADIUS"] - 2
    rows = [dict(name="B1", f=2, x=-m, end=-9, items=[]), dict(name="B2", f=2, x=9, end=m, items=[]),
            dict(name="A1", f=0, x=-m, end=-7, items=[]),
            dict(name="A2", f=0, x=14, end=m, items=[]), *[dict(name=n, f=f, x=-m, end=m, items=[])
                                                          for n, f in (("C", 0), ("D", 2), ("E", 0), ("F", 2), ("G", 0), ("H", 2))]]

    def slot(t):
        # room for the thing at its best level: better levels are built round the same entrance square
        levels = chain(t)
        if t.get("ADDONS"):
            levels = [CA.compose(dict(k, _blocks=CA.THING[k["key"]]["_blocks"]), ALL_ADDONS) for k in levels]
        half = max(max(k["enter"][0], k["size"][0] - 1 - k["enter"][0]) for k in levels)
        return dict(key=t["key"], size=[2 * half + 1, max(k["size"][1] for k in levels)], enter=[half, -1])
    # the things of the first two stages go next to the Check-In Station, as a player would build them
    near = ["baby_pool", "sprinkler", "beach_chairs"]
    # the guards go right across the walkway from the Check-In Desk (they catch robbers who come near THEM)
    guards = {"guard_dog": (-5, -1, 2), "watch_tower": (0, -1, 2), "guard_post": (5, -1, 2)}
    todo = [slot(THING[k]) for k in near] + sorted((slot(t) for t in PLACED if t["key"] not in near and t["key"] not in guards),
                                                   key=lambda t: (-t["size"][1], -t["size"][0]))
    for t in todo:
        w = t["size"][0]
        row = next(r for r in ([r for r in rows if r["name"] == "A2"] if t["key"] in near else rows) if r["x"] + w - 1 <= r["end"])
        ax = t["enter"][0]
        row["items"].append((t, row["x"] + (ax if row["f"] == 0 else w - 1 - ax)))
        row["x"] += w + 2
    deep = lambda names: max([t["size"][1] for r in rows if r["name"] in names for t, _ in r["items"]] + [5])
    # (row B's entrances are one square in front of row A's, so nothing shares the Check-In Station's entrance square)
    z = {"B1": -1, "B2": -1, "A1": 0, "A2": 0, "C": deep(("A1", "A2")) + 2, "D": -1 - (deep(("B1", "B2")) + 2)}
    z["E"] = z["C"] + deep(("C",)) + 2
    z["F"] = z["D"] - deep(("D",)) - 2
    z["G"] = z["E"] + deep(("E",)) + 2
    z["H"] = z["F"] - deep(("F",)) - 2
    sites = {"checkin": (0, 0, 0), **guards}
    for r in rows:
        for t, ex in r["items"]:
            sites[t["key"]] = (ex, z[r["name"]], r["f"])
            x0, z0, x1, z1 = footprint(t, ex, z[r["name"]], r["f"])
            assert max(abs(x0), abs(x1), abs(z0), abs(z1)) <= C.PARK["RADIUS"], f"{t['key']} is outside the park: {(x0, z0, x1, z1)}"
    return sites


def main():
    sites = layout()
    with ParkServer(SERVER, port=PORT, deep=True, robbers=True) as s:
        s.area(-80, -80, 79, 79, "park")
        s.js(f"spawn('Tester', 10.5, {FLOOR}, 3.5)")
        s.wait(5)

        def state():
            return s.dump()["state"]

        def place(key, name=None):
            x, z, f = sites[name or key]
            got = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            if not isinstance(got, int):
                check(f"the {THING[key]['name']} can be placed at {x} {z} turned {f}", False, got)
            return got

        def all_built(seconds):
            return s.until(lambda: all(t["built"] for t in state()["things"]), seconds, every=2)

        def tick():
            return s.js("mc.system.currentTick")

        def measure(label, minutes):
            """Let the park run; -> dollars earned a game minute."""
            a, t0, began = state(), tick(), time.time()
            end = time.time() + minutes * 60
            most = 0
            while time.time() < end:
                s.wait(10)
                most = max(most, s.dump()["guests"]["n"])
            b, t1 = state(), tick()
            mins = (t1 - t0) / 1200
            d = s.dump()
            rate = (b["earned"] - a["earned"]) / mins
            speed = (t1 - t0) / (time.time() - began)
            print(f"  game speed {speed:.1f} of 20 ticks a second; slowest walk field {d['grid'].get('slowest')} ms", flush=True)
            print(f"  {label}: {mins:.1f} game minutes ({minutes} real), ${b['earned'] - a['earned']} earned = ${rate:.1f} a minute, "
                  f"{b['served'] - a['served']} guests went home, most at once {most}/{d['park']['most']}, "
                  f"stars {d['park']['stars']}, happy {d['park']['happy']}", flush=True)
            return rate

        # ------------------------------------------------------------ 1 the start
        place("checkin1", "checkin")
        all_built(30)
        place("baby_pool")
        check("1 the Check-In Station and the Baby Pool are built", all_built(60), [t["key"] for t in state()["things"]])
        r1 = 1 if ONLY == "full" else measure("1 the start", 2 if QUICK else 4)
        check("1 the starter park earns dollars", r1 > 0, r1)
        cheap = min(t["price"] for t in PLACED if t["group"] == "rides" and t["price"] > 0 and t["key"] != "baby_pool")
        print(f"  -> the cheapest ride (${cheap}) takes {cheap / max(r1, 0.01):.1f} minutes to earn", flush=True)

        # ------------------------------------------------------------ 2 a small park
        for key in SMALL:
            place(key)
        check("2 the small things are built", all_built(90), [t["key"] for t in state()["things"] if not t["built"]])
        r2 = 130 if ONLY == "full" else measure("2 a small park", 2 if QUICK else 4)      # (130: measured 2026-12-21)
        check("2 a small park earns more than the start", r2 > r1, (r1, r2))
        if ONLY == "start":
            errors = s.park_errors()
            check("2 no content-log errors", not errors, errors[:6])
            return report()

        # ------------------------------------------------------------ 3 everything
        s.cmd("scriptevent park:money 300000")
        safe0 = s.dump().get("safe") or {}                      # (a small park has no guards yet: robbers may have won there)
        for t in PLACED:
            if t["key"] not in SMALL and t["key"] != "baby_pool":
                place(t["key"])
        check("3 every thing is built", all_built(600), [t["key"] for t in state()["things"] if not t["built"]])
        for _ in range(len(C.CHECKIN) - 1):
            got = s.dbg("upgrade")
            if got:
                check("3 the Check-In Station can be made better", False, got)
            s.wait(3)
            all_built(120)
        for _ in range(3):
            for th in state()["things"]:
                if THING[th["key"]].get("up") and THING[th["key"]]["brain"] != "checkin":
                    got = s.dbg(f"upgrade {th['id']}")
                    if got:
                        check(f"3 the {THING[th['key']]['name']} can be made better", False, got)
            s.wait(3)
            all_built(180)
        cafe = next(t["id"] for t in state()["things"] if t["key"] == BEST["cafeteria1"])
        for key, _ in ALL_ADDONS:
            got = s.dbg(f"addon {cafe} {key} any")
            if got:
                check(f"3 the {key} add-on fits on the Food Court", False, got)
            all_built(60)
        check("3 the Food Court has all its add-ons", next(t for t in state()["things"] if t["id"] == cafe).get("adds") == ALL_ADDONS)
        st = state()
        check("3 the park has every thing once, at its best level", sorted(t["key"] for t in st["things"]) == sorted(
            list(BEST.values()) + [C.CHECKIN[-1]["key"]]), sorted(t["key"] for t in st["things"]))
        s.wait(35)                                             # a fresh walk map
        d = s.dump()
        check("3 twenty stars", d["park"]["stars"] == 20, d["park"])
        names = {t["id"]: t["key"] for t in st["things"]}
        check("3 guests can walk to every entrance", not d["guests"]["lost"], [names.get(i, i) for i in d["guests"]["lost"]])
        r3 = measure("3 everything", 3 if QUICK else 6)
        check("3 the full park earns much more than a small one", r3 > 2 * r2, (r2, r3))
        dear = max(t["price"] for t in THINGS)
        print(f"  robbers and sneaks: {s.dump().get('safe')}", flush=True)
        print(f"  -> the dearest thing (${dear}) takes {dear / max(r3, 0.01):.1f} minutes to earn in the full park", flush=True)
        safe = s.dump().get("safe") or {}
        check("3 robbers came, and with a dog, a guard and a tower by the desk none got away with dollars",
              safe.get("raids", 0) > safe0.get("raids", 0) and safe.get("robbed") == safe0.get("robbed") and safe.get("snuck") == 0,
              (safe0, safe))
        s.dbg("fast 6")
        used = lambda: [t["key"] for t in state()["things"] if THING[t["key"]].get("ticket") and not t.get("n")]
        left = s.until(lambda: not used(), 240 if QUICK else 480, every=5)       # (with 30 rides the little ones wait a while)
        check("3 every ride and stand has had guests", left, used())
        # a birthday party in a full park, in through the gate
        s.dbg("fast 1")
        why = s.dbg("party")
        if check("3 a birthday party finds room in the full park", why in ("ok", "there is a party already"), why):
            seen = lambda: [p for _, p in s.dump()["party"]["log"]]
            came = s.until(lambda: "after" in seen()[-2:], 150, every=2)
            check("3 ...they come in, sing, eat the cake and give their present", came, s.dump()["party"])
        # nobody stuck: after the park closes every guest walks out
        s.dbg("open off")
        gone = s.until(lambda: s.dump()["guests"]["n"] == 0, 240, every=3)
        check("3 when the park closes every guest finds the way out", gone, s.dump()["guests"])
        st = state()
        print("  per thing (guests, dollars): " + ", ".join(f"{t['key']} {t.get('n', 0)}/${t.get('cash', 0)}" for t in st["things"]), flush=True)
        errors = s.park_errors()
        check("3 no content-log errors", not errors, errors[:6])

    return report()


def report():
    bad = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for name in bad:
        print("  FAILED:", name)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
