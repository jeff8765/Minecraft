"""Water Park test: a full water park AND a full winter park beside it, everything at its best level: does the game keep
its speed, does each park get its guests, and does the save stay small. ParkAddon itself is tested (python tools/make_park.py first).

    python tools/server_slot.py tools/test_park_both.py [server-folder] [port]
"""
import sys
import time
from pathlib import Path

args = sys.argv[1:]
sys.argv = [sys.argv[0]]                     # (the two modules below read the command line too)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_park_all as A  # noqa: E402
import test_park_winter_all as V  # noqa: E402
from park_bds import ParkServer  # noqa: E402

SERVER = args[0] if args else "server_mountain"
PORT = int(args[1]) if len(args) > 1 else 19380
CX, CZ, H, GY = 134, 0, V.H, A.GROUND
results = []


def check(name, ok, info=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{info}]" if info != "" else ""), flush=True)


def main():
    water, winter = A.layout(), V.layout()
    with ParkServer(SERVER, port=PORT, deep=True) as s:
        s.area(-80, -80, 79, 79, "park")
        s.area(CX - H - 9, CZ - H - 9, CX + H + 9, CZ + H + 9, "snow")
        s.js(f"spawn('Tester', {CX - 40}.5, {GY + 1}, -46.5)")
        s.wait(5)
        st = lambda: s.dump()["state"]
        all_built = lambda sec: s.until(lambda: all(t["built"] for t in st()["things"]), sec, every=3)

        def place(key, x, z, f):
            got = s.dbg(f"place {key} {x} {GY} {z} {f}")
            if not isinstance(got, int):
                check(f"the {key} can be placed", False, got)
        place("checkin1", *water["checkin"])
        for t in A.PLACED:
            place(t["key"], *water[t["key"]])
        place("lodge1", CX, CZ, 0)
        s.cmd("scriptevent park:money 900000")
        s.cmd("scriptevent park:bucks 100000")
        check("the water park and the Lodge are built", all_built(600), [t["key"] for t in st()["things"] if not t["built"]])
        for t in V.SOLD:
            x, z, f = winter[t["key"]]
            place(t["key"], CX + x, CZ + z, f)
        check("the winter park is built", all_built(300), [t["key"] for t in st()["things"] if not t["built"]])
        for _ in range(4):
            s.dbg("upgrade")                                            # (the Check-In Station)
            for th in st()["things"]:
                if A.THING[th["key"]].get("up"):
                    s.dbg(f"upgrade {th['id']}")
            s.wait(3)
            all_built(240)
        things = st()["things"]
        print(f"  {len(things)} things, the saved park is {len(str(things))} letters", flush=True)
        # the best levels bring a lot of guests: wait until both parks are full
        s.dbg("fast 5")
        s.until(lambda: s.dump()["guests"]["winter"] >= 20 and s.dump()["guests"]["n"] >= 105, 180, every=5)
        s.dbg("fast 1")
        s.wait(10)
        w0 = s.worked()
        a, t0, r0, most, cold = s.dump(), s.js("mc.system.currentTick"), time.time(), 0, 0
        while time.time() - r0 < 180:
            s.wait(10)
            g = s.dump()["guests"]
            most, cold = max(most, g["n"]), max(cold, g["winter"])
        b, t1 = s.dump(), s.js("mc.system.currentTick")
        work = s.work(w0, s.worked(), t1 - t0)
        speed, mins = (t1 - t0) / (time.time() - r0), (t1 - t0) / 1200
        print(f"  {speed:.1f} ticks a second, {work:.1f} of 50 ms of work a tick, at most {most} guests ({cold} in the snow), ${(b['state']['earned'] - a['state']['earned']) / mins:.0f} and "
              f"W${(b['winter']['earned'] - a['winter']['earned']) / mins:.0f} a minute; {b['grid']}", flush=True)
        check("with both parks full the game keeps its speed", speed > 18.5, f"{speed:.1f}")        # (a full computer slows it too: compare with tools/profile_park.py --old, run at the same time)
        check("both parks have their guests at the same time", cold >= 15 and most - cold >= 60, (most, cold))
        check("both kinds of money come in", b["state"]["earned"] > a["state"]["earned"] and b["winter"]["earned"] > a["winter"]["earned"])
        s.restart()
        s.wait(5)
        s.js(f"spawn('Tester', {CX - 40}.5, {GY + 1}, -46.5)")
        s.wait(10)
        check("after a restart every thing of both parks is remembered", len(st()["things"]) == len(things), (len(things), len(st()["things"])))
        errors = s.park_errors()
        check("no content-log errors", not errors, errors[:6])
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for n in bad:
        print("  FAILED:", n)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
