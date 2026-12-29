"""The whole Trampoline Park at once: every thing that is sold, at its best level, in one park.

    python tools/server_slot.py tools/test_bounce_all.py [server-folder] [port]

    everything can be built, twenty stars, guests can walk to every entrance, EVERY lane of every ride is used and works from start to
    end, nobody gets stuck, the game keeps its speed, dollars come in, no content-log errors
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bounce_bds import DEEP_GROUND as GROUND, BounceServer  # noqa: E402
from bounce_layout import C, SOLD, THING, Checks, chain, layout  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SERVER = sys.argv[1] if len(sys.argv) > 1 else "server_mountain"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 19380
check = Checks()


def main():
    sites = layout(SOLD)
    with BounceServer(SERVER, port=PORT, deep=True) as s:
        s.area(-80, -80, 79, 79, "park")
        s.js(f"spawn('Tester', 10.5, {GROUND + 1}, -3.5)")
        s.wait(4)
        st = lambda: s.dump()["state"]
        built = lambda sec: s.until(lambda: all(t["built"] for t in st()["things"]), sec, every=2)
        for key in ["checkin1", *SOLD]:
            x, z, f = sites[key]
            got = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            if not isinstance(got, int):
                check(f"{key} can be placed", False, got)
        s.cmd("scriptevent bounce:money 400000")
        check("everything is built", built(500), [t["key"] for t in st()["things"] if not t["built"]])
        for _ in range(4):
            s.dbg("upgrade")
            for th in st()["things"]:
                if THING[th["key"]].get("up") and THING[th["key"]]["brain"] != "checkin":
                    s.dbg(f"upgrade {th['id']}")
            s.wait(3)
            built(240)
        things = {t["key"]: t["id"] for t in st()["things"]}
        want = sorted(chain(THING[k])[-1]["key"] for k in ["checkin1", *SOLD])
        check("everything is at its best level", sorted(things) == want, set(want) ^ set(things))
        s.wait(35)
        d = s.dump()
        check("twenty stars", d["park"]["stars"] == 20, d["park"])
        names = {i: k for k, i in things.items()}
        check("guests can walk to every entrance", not d["guests"]["lost"], [names.get(i, i) for i in d["guests"]["lost"]])
        # (a finished park has all its park upgrades too: more guests at once, so the speed is measured with them)
        s.cmd("scriptevent bounce:money 300000")
        for u in C.UPGRADES:
            for _ in u["price"]:
                s.dbg(f"improve {u['key']} any")
        check("every park upgrade is bought", all(s.dump()["ups"][u["key"]][0] == len(u["price"]) for u in C.UPGRADES), s.dump()["ups"])
        s.wait(20)
        t0, w0, a, r0 = s.tick_now(), s.worked(), st(), time.time()
        s.wait(90)
        t1, w1, b = s.tick_now(), s.worked(), st()
        ms = s.work(w0, w1, t1 - t0)
        rate = (b["earned"] - a["earned"]) / ((t1 - t0) / 1200)
        n = s.dump()["guests"]["n"]
        check("a full park keeps its speed (under 35 of 50 ms a tick)", ms < 35, f"{ms:.1f} ms, {(t1 - t0) / (time.time() - r0):.1f} ticks a second, {n} guests")
        check("dollars come in", rate > 300, f"${rate:.0f} a minute; the dearest thing takes {30000 / max(1, rate):.0f} minutes")
        s.dbg("fast 8")
        rides = [k for k in things if THING[k]["group"] == "rides"]
        idle = lambda: [k for k in rides if not (s.dbg(f"stats {things[k]}") or {}).get("done")]
        s.until(lambda: not idle(), 300, every=4)
        check("guests finish a turn on every ride", not idle(), idle())
        lanes = lambda: {k: v for k, v in s.dbg("lanes").items() if v}
        s.until(lambda: not lanes(), 200, every=4)
        check("every lane of every ride has been used from start to end", not lanes(), lanes())
        s.dbg("open off")
        gone = s.until(lambda: s.dump()["guests"]["n"] == 0, 240, every=3)
        check("when the park closes everybody finds the way out", gone, s.dump()["guests"])
        riders = {k: (s.dbg(f"stats {things[k]}") or {}).get("riders") for k in rides}
        check("nobody is left on a ride", not any(riders.values()), riders)
        errors = s.park_errors()
        check("no content-log errors", not errors, errors[:6])
    return check.report()


if __name__ == "__main__":
    sys.exit(main())
