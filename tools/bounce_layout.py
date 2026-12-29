"""Where every thing goes when a test builds a whole Trampoline Park, and small helpers for the tests (test_bounce*.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from bounce import core  # noqa: E402

core.install()
from bounce import decor, things as rides  # noqa: E402
from park import core_gen as C  # noqa: E402
from park.plan import check as plan_check  # noqa: E402
from park.things import cafeteria, parking, partyroom, security  # noqa: E402

THINGS = [plan_check(t) for t in [*core.checkins(), *rides.THINGS, *cafeteria.THINGS, *security.THINGS, *parking.THINGS, *partyroom.THINGS, *decor.THINGS]]
THING = {t["key"]: t for t in THINGS}


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def footprint(t, ex, ez, f):
    w, d = t["size"]
    ax, az = t["enter"]
    cs = [tuple(a + b for a, b in zip((ex, ez), turn(x - ax, z - az, f))) for x, z in ((0, 0), (w - 1, d - 1))]
    return min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs)


def origin(t, ex, ez, f):
    """The world square of the thing's own square (0, 0)."""
    dx, dz = turn(-t["enter"][0], -t["enter"][1], f)
    return ex + dx, ez + dz


def spot(t, site, x, z):
    """The thing's own point (x, z) -> the world, for a thing with its entrance on site = (ex, ez, f)."""
    ox, oz = origin(t, *site)
    dx, dz = turn(x - .5, z - .5, site[2])
    return ox + dx + .5, oz + dz + .5


def chain(t):
    """A thing and its better levels."""
    if t["brain"] == "checkin":
        return [q for q in THINGS if q["brain"] == "checkin"]
    out = [t]
    while out[-1].get("up"):
        out.append(THING[out[-1]["up"]["key"]])
    return out


def layout(keys):
    """{key: (entrance x, entrance z, turn)}: the Check-In Station in the middle, the guards by it, the rest from the edge inward."""
    R = C.PARK["RADIUS"]
    N = 2 * R + 1
    taken, sites = np.zeros((N, N), int), {}

    def rect(t, ex, ez, f):
        rs = [footprint(k, ex, ez, f) for k in chain(t)] + [(ex, ez, ex, ez)]
        return min(r[0] for r in rs), min(r[1] for r in rs), max(r[2] for r in rs), max(r[3] for r in rs)

    def put(key, ex, ez, f):
        x0, z0, x1, z1 = rect(THING[key], ex, ez, f)
        taken[max(0, x0 + R):x1 + R + 1, max(0, z0 + R):z1 + R + 1] = 1
        sites[key] = (ex, ez, f)
    put("checkin1", 0, 0, 0)
    taken[R - 9:R + 10, R - 3:R + 1] = 1
    for key, at in {"guard_dog": (-5, -1, 2), "watch_tower": (0, -1, 2), "guard_post": (5, -1, 2)}.items():
        if key in keys:
            put(key, *at)
    for key in sorted((k for k in keys if k not in sites), key=lambda k: -max(q["size"][0] * q["size"][1] for q in chain(THING[k]))):
        total, best = np.zeros((N + 1, N + 1), int), None
        total[1:, 1:] = taken.cumsum(0).cumsum(1)
        for f in range(4):
            x0, z0, x1, z1 = rect(THING[key], 0, 0, f)
            ex, ez = np.meshgrid(np.arange(-R - x0 + 1, R - x1), np.arange(-R - z0 + 1, R - z1), indexing="ij")
            a, b = np.clip(ex + x0 - 2 + R, 0, N), np.clip(ex + x1 + 3 + R, 0, N)
            c, d = np.clip(ez + z0 - 2 + R, 0, N), np.clip(ez + z1 + 3 + R, 0, N)
            free = total[b, d] - total[a, d] - total[b, c] + total[a, c] == 0
            if not free.any():
                continue
            edge = np.minimum(np.minimum(ex + x0 + R, R - ex - x1), np.minimum(ez + z0 + R, R - ez - z1))
            cost = np.where(free, edge * 1000 + (ez + z0 + R) * 2 + (ex + x0 + R) / N, 1e9)
            i = np.unravel_index(cost.argmin(), cost.shape)
            if best is None or cost[i] < best[0]:
                best = cost[i], (int(ex[i]), int(ez[i]), f)
        assert best, f"no room in the park for {key} {THING[key]['size']}"
        put(key, *best[1])
    return sites


SOLD = [t["key"] for t in THINGS if t["brain"] != "checkin" and t["group"] != "start" and all(t["key"] != (q.get("up") or {}).get("key") for q in THINGS)]


class Checks:
    def __init__(self):
        self.all = []

    def __call__(self, name, ok, info=""):
        self.all.append((name, bool(ok)))
        print(("PASS " if ok else "FAIL ") + name + (f"   [{info}]" if info != "" else ""), flush=True)
        return ok

    def report(self):
        bad = [n for n, ok in self.all if not ok]
        print(f"\n{len(self.all) - len(bad)}/{len(self.all)} checks passed")
        for n in bad:
            print("  FAILED:", n)
        return 1 if bad else 0
