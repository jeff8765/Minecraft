"""How much work is the full winter valley for the game? Measures the PROCESSOR TIME the server's main thread needs for a tick, not the ticks a
second: other programs on the computer slow the ticks down but hardly change this number. A tick may take 50 ms.
First everything but the things named, then with them, then each of them packed up again (what it alone costs).

    python tools/server_slot.py --out log.txt tools/measure_park_winter.py [server-folder] [port] [thing ...]
"""
import sys
import time
from pathlib import Path

args = sys.argv[1:]
SERVER, PORT = args[0] if args else "server_mountain", int(args[1]) if len(args) > 1 else 19380
NEW = args[2:] or ["ice_fishing", "disco_rink", "husky_sled", "snow_flyer", "marshmallows", "gingerbread", "noodles"]
sys.argv = [sys.argv[0]]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_park_winter_all as V  # noqa: E402
from park_bds import ParkServer  # noqa: E402


def main():
    sites = V.layout()
    with ParkServer(SERVER, port=PORT, deep=True) as s:
        s.area(-20, -20, 20, 20, "park")
        s.area(V.CX - V.H - 9, V.CZ - V.H - 9, V.CX + V.H + 9, V.CZ + V.H + 9, "snow")
        s.js(f"spawn('Tester', {V.CX - 3}.5, {V.GY + 1}, {V.CZ - 5}.5)")
        s.wait(5)
        st = lambda: s.dump()["state"]["things"]
        built = lambda: s.until(lambda: all(t["built"] for t in st()), 300, every=2)

        def measure(name, sec=40):
            t0, a, r = s.js("mc.system.currentTick"), s.worked(), time.time()
            s.wait(sec)
            t1, b = s.js("mc.system.currentTick"), s.worked()
            ms = s.work(a, b, t1 - t0)
            print(f"{name:28s} {ms:5.1f} ms of work a tick   ({(t1 - t0) / (time.time() - r):.1f} ticks a second, {s.dump()['guests']['winter']} guests)", flush=True)
            return ms

        s.dbg(f"place checkin1 0 {V.GY} 4 0"), s.dbg(f"place lodge1 {V.CX} {V.GY} {V.CZ} 0")
        built()
        s.cmd("scriptevent park:bucks 100000")
        measure("an empty valley", 20)

        def place(keys):
            for k in keys:
                x, z, f = sites[k]
                got = s.dbg(f"place {k} {V.CX + x} {V.GY} {V.CZ + z} {f}")
                if not isinstance(got, int):
                    print("not placed:", k, got)
        place([k for k in sites if k not in NEW])
        built()
        lodge = next(t["id"] for t in st() if t["key"] == "lodge1")
        for _ in range(2):
            print("a better Lodge:", s.dbg(f"upgrade {lodge}"))
            s.wait(2)
            built()
        s.wait(35)
        measure("without the new things")
        place(NEW)
        built()
        s.wait(35)
        last = measure("with everything")
        for k in NEW:
            s.dbg(f"packup {next(t['id'] for t in st() if t['key'] == k)}")
            s.until(lambda: k not in [t["key"] for t in st()], 60)
            s.wait(4)
            now = measure(f"...{k} packed up", 25)
            print(f"      so {k} costs about {last - now:.1f} ms")
            last = now
    return 0


if __name__ == "__main__":
    sys.exit(main())
