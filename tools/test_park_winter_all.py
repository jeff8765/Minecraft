"""Water Park tests: the whole winter park with its real rides, next to a water park: everything placed on the snow, at the
Lodge's best level; do guests reach and use every ride, how fast do the Winter Bucks come in at each step, and does the
game keep its speed. ParkAddon itself is tested (python tools/make_park.py first).

    python tools/server_slot.py tools/test_park_winter_all.py [server-folder] [port] [--quick] [--private]
(--private: from a copy with only the first things and the winter ones, _work/park_winter_all)
"""
import importlib
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_park  # noqa: E402
import park_bds  # noqa: E402
from park_bds import ParkServer  # noqa: E402
from park import winter_gen as W  # noqa: E402
from park.plan import check as plan_check  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
QUICK = "--quick" in sys.argv
ROOT = Path(__file__).resolve().parent.parent
PRIVATE = ROOT / "_work" / "park_winter_all" if "--private" in sys.argv else None
MODULES = ["starter", *(n for n in make_park.THINGS_FROM if n.startswith("winter_"))] if PRIVATE else make_park.THINGS_FROM
SERVER = args[0] if args else "server_mountain"
PORT = int(args[1]) if len(args) > 1 else 19380
GY = park_bds.DEEP_GROUND
THINGS = [plan_check(t) for name in MODULES for t in importlib.import_module(f"park.things.{name}").THINGS if t.get("zone") == "winter"]
SOLD = [t for t in THINGS if t["group"] != "start"]
H = W.WINTER["HALF"]
CX, CZ = 118, 0
results = []


def check(name, ok, info=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{info}]" if info != "" and (not ok or len(str(info)) < 200) else ""), flush=True)
    return ok


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def rect(t, ex, ez, f):
    w, d = t["size"]
    ax, az = t["enter"]
    c = [tuple(a + b for a, b in zip((ex, ez), turn(x - ax, z - az, f))) for x, z in ((0, 0), (w - 1, d - 1))]
    return min(c[0][0], c[1][0]), min(c[0][1], c[1][1]), max(c[0][0], c[1][0]), max(c[0][1], c[1][1])


def layout():
    """Put everything on the snow, the biggest first, wherever it fits with two squares of walkway round it."""
    lodge = max((t for t in THINGS if t["brain"] == "lodge"), key=lambda t: t["size"][0] * t["size"][1])
    taken = [rect(lodge, 0, 0, 0), (-4, -4, 4, 0)]
    out = {}
    for t in sorted(SOLD, key=lambda t: -t["size"][0] * t["size"][1]):
        best = None
        for f in range(4):
            for ez in range(-H, H + 1):
                for ex in range(-H, H + 1):
                    r = rect(t, ex, ez, f)
                    if r[0] < -H + 1 or r[1] < -H + 1 or r[2] > H - 1 or r[3] > H - 1 or not (-H < ex < H and -H < ez < H):
                        continue
                    a = (min(r[0], ex), min(r[1], ez), max(r[2], ex), max(r[3], ez))
                    if any(a[0] <= q[2] + 2 and a[2] >= q[0] - 2 and a[1] <= q[3] + 2 and a[3] >= q[1] - 2 for q in taken):
                        continue
                    edge = min(r[0] + H, r[1] + H, H - r[2], H - r[3])        # (hug the edge or another thing: leaves big holes for the rest)
                    score = (edge, r[1], r[0])
                    if best is None or score < best[0]:
                        best = (score, (ex, ez, f), a)
        assert best, f"no room on the snow for the {t['name']} {t['size']}"
        out[t["key"]] = best[1]
        taken.append(best[2])
    return out


def main():
    sites = layout()
    if PRIVATE:
        subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", ",".join(MODULES), "--addon", str(PRIVATE)], check=True, stdout=subprocess.DEVNULL)
    with ParkServer(SERVER, port=PORT, deep=True, **({"addon": PRIVATE} if PRIVATE else {})) as s:
        s.area(-20, -20, 20, 20, "park")
        s.area(CX - H - 9, CZ - H - 9, CX + H + 9, CZ + H + 9, "snow")
        s.js(f"spawn('Tester', {CX - 3}.5, {GY + 1}, {CZ - 5}.5)")
        s.wait(5)
        st = lambda: s.dump()["state"]
        win = lambda: s.dump()["winter"]

        def place(key, x, z, f=0):
            got = s.dbg(f"place {key} {x} {GY} {z} {f}")
            return check(f"the {key} can be placed", isinstance(got, int), got) and got
        all_built = lambda sec: s.until(lambda: all(t["built"] for t in st()["things"]), sec, every=2)
        place("checkin1", 0, 4), place("baby_pool", -9, 4), place("lodge1", CX, CZ)
        check("1 the Lodge stands on its snow", all_built(120), s.dump()["winterland"])
        lodge = next(t["id"] for t in st()["things"] if t["key"] == "lodge1")
        s.cmd("scriptevent park:bucks 100000")
        steps = [("a fresh valley", lambda t: t["stars"] == 0 and t["group"] != "decor"), ("two snowflakes", lambda t: t["stars"] <= 1), ("everything", lambda t: True)]
        rates = []
        for i, (name, pick) in enumerate(steps):
            have = {t["key"] for t in st()["things"]}
            for t in SOLD:
                if pick(t) and t["key"] not in have:
                    x, z, f = sites[t["key"]]
                    place(t["key"], CX + x, CZ + z, f)
            check(f"{i + 1} everything is built: {name}", all_built(240), [t["key"] for t in st()["things"] if not t["built"]])
            if i:
                got = s.dbg(f"upgrade {lodge}")
                check(f"{i + 1} the Lodge gets better", got is None, got)
                s.wait(2)
                all_built(120)
            s.wait(35)                                                                      # a fresh walk map, the first guests in
            w0 = s.worked()
            a, t0, r0, most, stuck = win(), s.js("mc.system.currentTick"), time.time(), 0, set()
            end = time.time() + (60 if QUICK else 150)
            while time.time() < end:
                s.wait(8)
                g = s.dump()["guests"]
                most, stuck = max(most, g["winter"]), stuck | set(g["lost"])
            b, t1 = win(), s.js("mc.system.currentTick")
            rates.append((b["earned"] - a["earned"]) / ((t1 - t0) / 1200))
            speed, work = (t1 - t0) / (time.time() - r0), s.work(w0, s.worked(), t1 - t0)
            print(f"  {name}: W${rates[-1]:.0f} a minute, {b['flakes']} snowflakes ({b['points']} points), at most {most} guests, happy {b['mood']}, {speed:.1f} ticks a second, {work:.1f} ms of work a tick", flush=True)
            check(f"{i + 1} the game keeps its speed (or only other programs slow it down)", speed > 19 or work < 30, (speed, work))
            names = {t["id"]: t["key"] for t in st()["things"]}
            check(f"{i + 1} guests can walk to everything", not stuck, [names.get(k) for k in stuck])
        check("3 five snowflakes", win()["flakes"] == 5, win())
        check("3 a bigger valley earns more", rates[0] < rates[1] < rates[2], rates)
        s.dbg("fast 4")
        idle = lambda: [t["key"] for t in st()["things"] if any(q["key"] == t["key"] and q["ticket"] for q in SOLD) and not t["n"]]
        s.until(lambda: not idle(), 240, every=5)
        check("3 every winter ride and food place has had guests", not idle(), idle())
        s.dbg("fast 1"), s.dbg("wintershut")
        gone = s.until(lambda: s.dump()["guests"]["winter"] == 0, 200, every=3)
        check("3 when the valley closes everybody finds the way out", gone, s.dump()["guests"])
        print("  per thing (guests, W$): " + ", ".join(f"{t['key']} {t['n']}/{t['cash']}" for t in st()["things"]), flush=True)
        errors = s.park_errors()
        check("no content-log errors", not errors, errors[:6])
    bad = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for name in bad:
        print("  FAILED:", name)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
