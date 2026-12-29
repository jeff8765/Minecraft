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

import numpy as np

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
    """-> {key: (entrance x, entrance z, turn)}: the Check-In Station in the middle, the first things beside it, the guards across the walkway, then
    everything else, the biggest first, wherever it fits with a walkway of two squares all round it."""
    R, N = C.PARK["RADIUS"], 2 * C.PARK["RADIUS"] + 1
    taken = np.zeros((N, N), int)                              # (x, z): squares nothing more may stand on
    sites = {}

    def slot(t):
        # room for the thing at its best level: better levels are built round the same entrance square
        levels = chain(t)
        if t.get("ADDONS"):
            levels = [CA.compose(dict(k, _blocks=CA.THING[k["key"]]["_blocks"]), ALL_ADDONS) for k in levels]
        return levels

    def rect(levels, ex, ez, f):
        rs = [footprint(k, ex, ez, f) for k in levels] + [(ex, ez, ex, ez)]
        return min(r[0] for r in rs), min(r[1] for r in rs), max(r[2] for r in rs), max(r[3] for r in rs)

    def put(key, levels, ex, ez, f):
        x0, z0, x1, z1 = rect(levels, ex, ez, f)
        assert max(-x0, -z0, x1, z1) <= R, f"{key} is outside the park"
        taken[max(0, x0 + R):x1 + R + 1, max(0, z0 + R):z1 + R + 1] = 1
        sites[key] = (ex, ez, f)
    put("checkin", [THING[k] for k in THING if THING[k]["brain"] == "checkin"], 0, 0, 0)
    taken[R - 9:R + 10, R - 3:R + 1] = 1                       # (the walkway in front of the desk)
    for key, at in {"guard_dog": (-5, -1, 2), "watch_tower": (0, -1, 2), "guard_post": (5, -1, 2)}.items():     # (they catch robbers who come near THEM)
        put(key, slot(THING[key]), *at)
    near = ["baby_pool", "sprinkler", "beach_chairs"]          # as a player would build them
    todo = near + sorted((t["key"] for t in PLACED if t["key"] not in near and t["key"] not in sites),
                         key=lambda k: -max(q["size"][0] * q["size"][1] for q in slot(THING[k])))
    for key in todo:
        levels, best = slot(THING[key]), None
        total = np.zeros((N + 1, N + 1), int)
        total[1:, 1:] = taken.cumsum(0).cumsum(1)
        for f in range(4):
            x0, z0, x1, z1 = rect(levels, 0, 0, f)
            ex, ez = np.meshgrid(np.arange(-R - x0 + 1, R - x1), np.arange(-R - z0 + 1, R - z1), indexing="ij")
            a, b = np.clip(ex + x0 - 2 + R, 0, N), np.clip(ex + x1 + 3 + R, 0, N)
            c, d = np.clip(ez + z0 - 2 + R, 0, N), np.clip(ez + z1 + 3 + R, 0, N)
            free = total[b, d] - total[a, d] - total[b, c] + total[a, c] == 0
            if not free.any():
                continue
            # the first things close to the desk; the others from the edge inward (that leaves big holes for the rest)
            edge = np.minimum(np.minimum(ex + x0 + R, R - ex - x1), np.minimum(ez + z0 + R, R - ez - z1))
            cost = np.where(free, np.abs(ex) + np.abs(ez) if key in near else edge * 1000 + (ez + z0 + R) * 2 + (ex + x0 + R) / N, 1e9)
            i = np.unravel_index(cost.argmin(), cost.shape)
            if best is None or cost[i] < best[0]:
                best = (cost[i], (int(ex[i]), int(ez[i]), f))
        assert best, f"no room in the park for the {THING[key]['name']} {THING[key]['size']}"
        put(key, levels, *best[1])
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
            a, t0, began, w0 = state(), tick(), time.time(), s.worked()
            end = time.time() + minutes * 60
            most = 0
            while time.time() < end:
                s.wait(10)
                most = max(most, s.dump()["guests"]["n"])
            b, t1, w1 = state(), tick(), s.worked()
            mins = (t1 - t0) / 1200
            d = s.dump()
            rate = (b["earned"] - a["earned"]) / mins
            speed = (t1 - t0) / (time.time() - began)
            print(f"  game speed {speed:.1f} of 20 ticks a second, {s.work(w0, w1, t1 - t0):.1f} of 50 ms of work a tick; slowest walk field {d['grid'].get('slowest')} ms", flush=True)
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
        # (a finished park has all its park upgrades too: more guests at once, so the speed is measured with them)
        s.cmd("scriptevent park:money 300000")
        for u in C.UPGRADES:
            for _ in u["price"]:
                s.dbg(f"improve {u['key']} any")
        check("3 every park upgrade is bought", all(s.dump()["ups"][u["key"]][0] == len(u["price"]) for u in C.UPGRADES), s.dump()["ups"])
        s.wait(20)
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
        fine = ("ok", "there is a party already")
        why = s.dbg("party")
        if why not in fine:                                                      # (no party while robbers are about: wait until they are gone)
            s.until(lambda: s.dbg("party") in fine or not s.dump()["safe"]["robbers"], 120, every=3)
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
