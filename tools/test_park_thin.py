"""Water Park: thin ground. A default flat world's ground is only 3 blocks thick over the bottom of the world, and a
flat world is a likely place to build a park. The deepest pools (Diving Pool, Dolphin Lagoon: 5 down) are built
shallower there: the bottom layer of the plan goes on the bottom of the world, the layers that do not fit are left
out, and everything that moves stays above the floor (build.js: squash, pt).

    python tools/test_park_thin.py [server-folder] [port]

    1  the Wave Pool (3 down: just fits), the Diving Pool and the Dolphin Lagoon (5 down: made shallower) are built;
       the water, the floor on the bottom of the world; nothing leaks
    2  the dolphins stay in the water above the floor; guests use all three
    3  Pack It Up: the bottom of the world is bedrock again, the grass is back, no water left; no content-log errors
"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_park  # noqa: E402
import park_bds  # noqa: E402
from park_bds import ParkServer  # noqa: E402
from park.plan import WATER, check as plan_check  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
GROUND = park_bds.GROUND
FLOOR = GROUND + 1
BOTTOM = -64                 # the lowest layer of the world (bedrock in a flat world)
THING = {t["key"]: plan_check(t) for name in make_park.THINGS_FROM for t in importlib.import_module(f"park.things.{name}").THINGS}
# entrance square (x, z) and turn
SITES = {"wave_pool": (16, 0, 2), "diving_pool": (-14, 0, 2), "dolphin_lagoon": (0, 6, 0)}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def footprint(t, ex, ez, f):
    w, d = t["size"]
    ax, az = t["enter"]
    cs = [tuple(a + b for a, b in zip((ex, ez), turn(lx - ax, lz - az, f))) for lx, lz in ((0, 0), (w - 1, d - 1))]
    return (min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs))


def squashed(t, ground):
    """The plan's blocks from the ground down as they are built where the ground is `ground`: {(x, y, z): block id}
    in the thing's own squares (the same rule as build.js)."""
    low = max(-t["deep"], BOTTOM - ground)
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        block = spec if isinstance(spec, str) else spec["id"]
        for y in range(y0, min(y1, 0) + 1):
            if low != -t["deep"]:
                if y == -t["deep"]:
                    y = low
                elif y <= low:
                    continue
            for x in range(x0, x1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = block
    return low, cells


def main():
    with ParkServer(SERVER, port=PORT) as s:
        s.area(-48, -48, 47, 47, "park")
        s.js(f"spawn('Tester', 4.5, {FLOOR}, -3.5)")
        s.wait(5)

        def state():
            return s.dump()["state"]

        def count(block, x0, y0, z0, x1, y1, z1):
            return s.js(f"countBlocks('{block}', {x0}, {y0}, {z0}, {x1}, {y1}, {z1})", timeout=60)

        s.dbg(f"place checkin1 0 {GROUND} 0 0")
        s.wait(6)
        s.cmd("scriptevent park:money 100000")

        # ------------------------------------------------------------ 1 built
        rects, plans = {}, {}
        for key, (x, z, f) in SITES.items():
            got = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            check(f"1 the {THING[key]['name']} can be built on thin ground", isinstance(got, int), got)
            rects[key] = footprint(THING[key], x, z, f)
            plans[key] = squashed(THING[key], GROUND)
        check("1 all are built", s.until(lambda: all(t["built"] for t in state()["things"]), 240, every=2),
              [t["key"] for t in state()["things"] if not t["built"]])
        s.wait(40)                                              # time for a leak to show
        for key in SITES:
            x0, z0, x1, z1 = rects[key]
            low, cells = plans[key]
            t = THING[key]
            name = t["name"]
            water = sum(1 for b in cells.values() if b == WATER)
            got = count(WATER, x0, BOTTOM, z0, x1, GROUND, z1)
            check(f"1 the {name} holds its water ({'made shallower' if low != -t['deep'] else 'as planned'})", water > 0 and got == water, (got, water))
            check(f"1 the {name}'s water goes down to just above its floor", low == BOTTOM - GROUND and
                  count(WATER, x0, BOTTOM + 1, z0, x1, BOTTOM + 1, z1) == sum(1 for (x, y, z), b in cells.items() if y == low + 1 and b == WATER) > 0)
            floor = sum(1 for (x, y, z) in cells if y == low)
            area = (x1 - x0 + 1) * (z1 - z0 + 1)
            check(f"1 the {name}'s floor is on the bottom of the world", floor > 0 and count("minecraft:bedrock", x0, BOTTOM, z0, x1, BOTTOM, z1) == area - floor
                  and count(WATER, x0, BOTTOM, z0, x1, BOTTOM, z1) == 0, (floor, area))
            around = count(WATER, x0 - 3, BOTTOM, z0 - 3, x1 + 3, GROUND + 3, z1 + 3) + count("minecraft:flowing_water", x0 - 3, BOTTOM, z0 - 3, x1 + 3, GROUND + 3, z1 + 3)
            check(f"1 no water leaks out of the {name}", around == water, (around, water))

        # ------------------------------------------------------------ 2 dolphins and guests
        lowest = 99
        for _ in range(40):
            for e in s.js("ents('park:lagoon_dolphin')"):
                lowest = min(lowest, e[2])
            s.wait(0.5)
        check("2 the dolphins stay above the lagoon's floor", BOTTOM + 1 - 0.01 <= lowest <= GROUND + 1, lowest)
        s.dbg("fast 6")
        unused = lambda: [t["key"] for t in state()["things"] if t["key"] in SITES and not t.get("n")]
        check("2 guests use all three", s.until(lambda: not unused(), 300, every=5), unused())
        s.dbg("open off")
        check("2 the guests go home when the park closes", s.until(lambda: s.dump()["guests"]["n"] == 0, 200, every=3), s.dump()["guests"])

        # ------------------------------------------------------------ 3 pack up
        for t in list(state()["things"]):
            if t["key"] in SITES:
                s.dbg(f"packup {t['id']}")
        s.until(lambda: len(state()["things"]) == 1, 120, every=2)
        s.wait(5)
        for key in SITES:
            x0, z0, x1, z1 = rects[key]
            area = (x1 - x0 + 1) * (z1 - z0 + 1)
            name = THING[key]["name"]
            check(f"3 packed up, the bottom of the world under the {name} is bedrock again", count("minecraft:bedrock", x0, BOTTOM, z0, x1, BOTTOM, z1) == area)
            check(f"3 ...the grass is back and no water is left", count("minecraft:grass_block", x0, GROUND, z0, x1, GROUND, z1) == area
                  and count(WATER, x0 - 3, BOTTOM, z0 - 3, x1 + 3, GROUND + 6, z1 + 3) + count("minecraft:flowing_water", x0 - 3, BOTTOM, z0 - 3, x1 + 3, GROUND + 6, z1 + 3) == 0)
        errors = s.park_errors()
        check("3 no content-log errors", not errors, errors[:6])

    bad = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for name in bad:
        print("  FAILED:", name)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
