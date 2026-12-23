"""Water Park tests: the kids' rides (tools/park/things/kids.py, ParkAddon/behavior_pack/scripts/brains/kids.js): the
Jelly Trampoline, the Rocking Whales, the Seahorse Carousel, the Playground Slide and the Rainbow Slide. Numbers and
places come from the tables. Runs on a private copy of the add-on:
    python tools/make_park.py --things starter,kids --addon _work/park_kids
    python tools/test_park_kids.py [server-folder] [port] [--part=rides|guests|all]

  part "rides" (each thing placed twice, at two different turns):
    1  each is built as planned (every kind of block counted), its ride sign at the front corner; its mobs are
       there exactly once (and still once a few seconds later), each where the turn says
    2  the player: bounces on the trampoline (high, again and again, never hurt; sneaking stops it); taps a whale
       and rocks; taps a seahorse and goes round (the right radius, bobbing, music) - and the carousel stops when
       nobody rides; slides down both lanes of the Playground Slide and down the Rainbow Slide (along the path,
       smoothly, never up, unhurt, onto the mat); gets off the Rainbow Slide part-way and floats down unhurt
  part "guests" (each placed once, at another turn):
    3  guests use each ride and pay; kids hop, rock, go round, slide; no grown-up on a kids-only ride
    4  a server restart: everything kept, no mob doubled, the seahorses where the carousel stopped
    5  Pack It Up: every block and mob gone, the ground back, the kits in the bag; no content-log errors
"""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park import core_gen as C  # noqa: E402
from park.plan import check as plan_check  # noqa: E402
from park.things import kids as KM  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
PART = opts.get("part", "all")
THING = {t["key"]: plan_check(t) for t in KM.THINGS}
IDS = KM.IDS
TABLE = {}
results = []

# where each thing goes: its entrance square (x, z) and its turn
SITES_A = [("trampoline", -20, -16, 0), ("trampoline", -10, -16, 1),
           ("rocking_whales", 2, -16, 2), ("rocking_whales", 14, -16, 3),
           ("carousel", -24, 4, 1), ("carousel", -14, 16, 3),
           ("kiddie_slide", 16, 8, 0), ("kiddie_slide", 28, 0, 2),
           ("rainbow_slide", -26, 26, 3), ("rainbow_slide", 8, 24, 1)]
SITES_B = [("trampoline", -14, 4, 2), ("rocking_whales", 12, 4, 1), ("carousel", -12, -12, 0),
           ("kiddie_slide", 14, -14, 3), ("rainbow_slide", 2, 22, 0)]
MOBS = {"whale": 2, "seahorse": 4}       # per rocking_whales / carousel


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


# ---------------------------------------------------------------- a thing's own squares in the world (build.js)
def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def pt(th, x, y, z):
    dx, dz = turn(x - 0.5, z - 0.5, th["f"])
    return (th["x"] + 0.5 + dx, th["y"] + y, th["z"] + 0.5 + dz)


def local(th, p):
    x, z = turn(p[0] - th["x"] - 0.5, p[2] - th["z"] - 0.5, (4 - th["f"]) & 3)
    return (x + 0.5, p[1] - th["y"], z + 0.5)


def rect(th):
    w, d = THING[th["key"]]["size"]
    (ax, az), (bx, bz) = turn(0, 0, th["f"]), turn(w - 1, d - 1, th["f"])
    return th["x"] + min(ax, bx), th["z"] + min(az, bz), th["x"] + max(ax, bx), th["z"] + max(az, bz)


def inside(th, p, grow=0.0):
    x0, z0, x1, z1 = rect(th)
    return x0 - grow <= p[0] <= x1 + 1 + grow and z0 - grow <= p[2] <= z1 + 1 + grow


def sign_square(key):
    """The plan's ride sign square (x, z)."""
    return next((x, z) for (x, y, z), b in KM._cells(THING[key]).items() if b == C.SIGN_ID)


class Park:
    def __init__(self, s):
        self.s = s

    def dump(self):
        return self.s.dump()

    def things(self):
        return self.dump()["state"]["things"]

    def by_id(self, i):
        return next((t for t in self.things() if t["id"] == i), None)

    def kids(self, th):
        return self.dump()["kids"].get(str(th["id"]), {})

    def ents(self, kind):
        return self.s.js(f"ents('{IDS[kind]}')")

    def count(self, block, x0, y0, z0, x1, y1, z1):
        return self.s.js(f"countBlocks('{block}', {x0}, {y0}, {z0}, {x1}, {y1}, {z1})", timeout=40)

    def tester(self):
        return self.s.js("v3(P.Tester.location)")

    def riding(self):
        return self.s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")

    def go(self, p):
        self.s.js(f"(P.Tester.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}), 1)")

    def hurt_watch(self):
        self.s.js("(S.hurt = 0, mc.world.afterEvents.entityHurt.subscribe((e) => { if (e.hurtEntity.typeId === 'minecraft:player') S.hurt += e.damage }), 1)")

    def hurt_reset(self):
        self.s.js("(S.hurt = 0, 1)")

    def hurt(self):
        return self.s.js("S.hurt")

    def place_all(self, sites):
        s = self.s
        s.cmd("scriptevent park:money 50000 Tester")
        s.dbg(f"place checkin1 0 {GROUND} 4 0")
        s.until(lambda: any(t["key"] == "checkin1" and t.get("built") for t in self.things()), 30)
        ids = []
        for key, x, z, f in sites:
            ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            check(f"1 the {THING[key]['name']} is placed (turned {f})", isinstance(ans, int), ans)
            ids.append(ans)
        got = s.until(lambda: all((self.by_id(i) or {}).get("built") for i in ids if isinstance(i, int)), 90)
        check("1 ...and built", got)
        return [self.by_id(i) for i in ids]


def mobs_of(park, th, kind):
    return [e for e in park.ents(kind) if inside(th, e[1:], 0.5)]


# ================================================================ 1. built as planned, mobs once
def built_as_planned(park, placed):
    s = park.s
    for th in placed:
        key = th["key"]
        t = THING[key]
        x0, z0, x1, z1 = rect(th)
        cells = KM._cells(t)
        want = {}
        for b in cells.values():
            if b != "minecraft:air":
                want[b] = want.get(b, 0) + 1
        got = {b: park.count(b, x0, GROUND, z0, x1, GROUND + t["high"], z1) for b in want}
        check(f"1 {key} (turned {th['f']}): every kind of block where the plan has it", got == want,
              {b: (got[b], n) for b, n in want.items() if got[b] != n})
        sx, sz = sign_square(key)
        p = pt(th, sx + 0.5, 1, sz + 0.5)
        check(f"1 {key} (turned {th['f']}): its ride sign at the front corner", sz == 0 and sx in (0, t["size"][0] - 1)
              and s.js(f"block({math.floor(p[0])}, {math.floor(p[1])}, {math.floor(p[2])})") == C.SIGN_ID)


def mobs_once(park, placed):
    s = park.s

    def tally():
        out = {}
        for th in placed:
            k = th["key"]
            if k == "rocking_whales":
                out[th["id"]] = len(mobs_of(park, th, "whale"))
            elif k == "carousel":
                out[th["id"]] = len(mobs_of(park, th, "seahorse"))
            elif k in ("kiddie_slide", "rainbow_slide"):
                out[th["id"]] = len(mobs_of(park, th, k.split("_")[0] + "_chute"))
        return out
    want = {th["id"]: (2 if th["key"] == "rocking_whales" else 4 if th["key"] == "carousel" else 1)
            for th in placed if th["key"] != "trampoline"}
    got = s.until(lambda: (lambda c: c if c == want else None)(tally()), 20)
    check("1 their mobs, each once: 2 whales, 4 seahorses, one chute a slide", got == want, (tally(), want))
    s.wait(4)
    check("1 ...and still once a few seconds later (setup makes no second copies)", tally() == want, tally())
    check("1 ...and no slide seats lying about", not park.ents("seat"), park.ents("seat"))
    for th in placed:
        k = th["key"]
        if k == "rocking_whales":
            w = s.dbg(f"kids where {th['id']}")
            err = max(math.dist(w[f"whale{i}"][3:], KM.WHALES["whales"][i][:3]) for i in range(2))
            werr = max(math.dist(w[f"whale{i}"][:3], pt(th, *KM.WHALES["whales"][i][:3])) for i in range(2))
            check(f"1 rocking_whales (turned {th['f']}): each whale on its mat", err < 0.05 and werr < 0.05, (err, werr))
        elif k == "carousel":
            w = s.dbg(f"kids where {th['id']}")
            cx, cz = KM.CAROUSEL["centre"]
            rad = [math.hypot(w[f"horse{i}"][3] - cx, w[f"horse{i}"][5] - cz) for i in range(4)]
            ys = [w[f"horse{i}"][4] for i in range(4)]
            werr = max(math.dist(w[f"horse{i}"][:3], pt(th, *w[f"horse{i}"][3:])) for i in range(4))
            check(f"1 carousel (turned {th['f']}): four seahorses round the pole", max(abs(r - KM.CAROUSEL["radius"]) for r in rad) < 0.05
                  and all(abs(y - KM.CAROUSEL["base"]) <= KM.K["BOB"] + 0.01 for y in ys) and werr < 0.05, (rad, ys, werr))
        elif k in ("kiddie_slide", "rainbow_slide"):
            e = mobs_of(park, th, k.split("_")[0] + "_chute")
            o = KM.CHUTES[k]["origin"]
            check(f"1 {k} (turned {th['f']}): its chute where the turn says", e and math.dist(e[0][1:], pt(th, *o)) < 0.05,
                  (e, pt(th, *o)))


# ================================================================ 2. the player on each ride
def player_rides(park, placed):
    s = park.s
    first = {}
    for th in placed:
        first.setdefault(th["key"], th)
    park.hurt_watch()
    s.js("give(P.Tester, 'minecraft:stick')")

    # ---- the Jelly Trampoline
    th = first["trampoline"]
    top = KM.TRAMP["top"]
    park.hurt_reset()
    b0 = park.kids(th).get("bounces", 0)
    park.go(pt(th, 2.5, top + 0.05, 2.5))
    ys = []
    for _ in range(40):
        ys.append(park.tester()[1] - th["y"] - top)
        s.wait(0.1)
    peaks = [ys[i] for i in range(1, len(ys) - 1) if ys[i] >= ys[i - 1] and ys[i] > ys[i + 1] and ys[i] > 0.5]
    b1 = park.kids(th).get("bounces", 0)
    print("   trampoline: heights", [round(v, 2) for v in ys[::2]], "peaks", [round(v, 2) for v in peaks], flush=True)
    check("2 Jelly Trampoline: standing on a pad throws you up high, again and again", len(peaks) >= 2 and max(peaks) >= 1.5
          and b1 - b0 >= 2, (peaks, b1 - b0))
    check("2 ...never higher than 3 blocks (no bump), never hurt", max(ys) < 3.0 and park.hurt() == 0, (max(ys), park.hurt()))
    s.js("(P.Tester.isSneaking = true, 1)")
    s.wait(2.5)
    b2 = park.kids(th).get("bounces", 0)
    s.wait(1.5)
    y = park.tester()[1] - th["y"] - top
    check("2 ...sneaking stops it: you stand on the pad", park.kids(th).get("bounces", 0) == b2 and abs(y) < 0.2 and park.hurt() == 0,
          (b2, park.kids(th).get("bounces", 0), y))
    s.js("(P.Tester.isSneaking = false, 1)")

    def tap(kind, near):
        e = min(park.ents(kind), key=lambda e: math.dist(e[1:], near))
        s.js(f"(P.Tester.interactWithEntity(E('{e[0]}')), 1)")
        return e

    # ---- the Rocking Whales
    th = first["rocking_whales"]
    park.hurt_reset()
    park.go(pt(th, *KM.WHALES["sides"][0]))
    s.wait(0.5)
    tap("whale", pt(th, *KM.WHALES["whales"][0][:3]))
    on = s.until(lambda: park.riding() == IDS["whale"], 2, every=0.2)
    how = "tap"
    if not on:
        how = "debug"
        s.dbg(f"kids ride {th['id']} 0")
        on = s.until(lambda: park.riding() == IDS["whale"], 2, every=0.2)
    check(f"2 Rocking Whales: tap a whale and you sit on it ({how})", on, park.riding())
    pitches, ys = [], []
    for _ in range(12):
        pitches.append(s.dbg(f"kids where {th['id']}")["pitch"][0])
        ys.append(park.tester()[1])
        s.wait(0.2)
    check("2 ...it rocks to and fro while you sit on it (and you rock with it)", max(pitches) > KM.K["ROCK"] * 0.5 and min(pitches) < -KM.K["ROCK"] * 0.5
          and max(ys) - min(ys) > 0.01, (pitches, round(max(ys) - min(ys), 3)))
    s.dbg("kids off")
    s.wait(3)
    p = s.dbg(f"kids where {th['id']}")["pitch"]
    check("2 ...get off: it stops rocking; you are unhurt", not park.riding() and p == [0, 0] and park.hurt() == 0, (park.riding(), p, park.hurt()))

    # ---- the Seahorse Carousel
    th = first["carousel"]
    park.hurt_reset()
    w = s.dbg(f"kids where {th['id']}")
    h0 = w["horse0"]
    cx, cz = KM.CAROUSEL["centre"]
    out = (cx + (h0[3] - cx) * 1.4, 1, cz + (h0[5] - cz) * 1.4)        # (just outside the seahorse)
    park.go(pt(th, *out))
    s.wait(0.5)
    tap("seahorse", h0[:3])
    on = s.until(lambda: park.riding() == IDS["seahorse"], 2, every=0.2)
    how = "tap"
    if not on:
        how = "debug"
        s.dbg(f"kids ride {th['id']} 0")
        on = s.until(lambda: park.riding() == IDS["seahorse"], 2, every=0.2)
    check(f"2 Seahorse Carousel: tap a seahorse and you ride it ({how})", on, park.riding())
    n0 = park.kids(th).get("notes", 0)
    s.wait(3)
    rows = []
    for _ in range(20):
        rows.append(local(th, park.tester()))
        s.wait(0.2)
    rad = [math.hypot(q[0] - cx, q[2] - cz) for q in rows]
    ang = [math.degrees(math.atan2(q[2] - cz, q[0] - cx)) for q in rows]
    went = sum(((b - a + 180) % 360) - 180 for a, b in zip(ang, ang[1:]))
    yr = max(q[1] for q in rows) - min(q[1] for q in rows)
    print(f"   carousel: radius {min(rad):.2f} .. {max(rad):.2f}, went {went:.0f} degrees, up and down {yr:.2f}", flush=True)
    check("2 ...round and round the pole at the seahorses' radius", max(abs(r - KM.CAROUSEL["radius"]) for r in rad) < 0.25 and went > 90,
          (round(min(rad), 2), round(max(rad), 2), round(went)))
    check("2 ...bobbing up and down", 0.15 < yr < 2 * KM.K["BOB"] + 0.15, round(yr, 3))
    check("2 ...to the music box", park.kids(th).get("notes", 0) > n0 + 3, (n0, park.kids(th).get("notes", 0)))
    s.dbg("kids off")
    s.wait(4)
    a0 = park.kids(th)
    s.wait(2)
    a1 = park.kids(th)
    check("2 ...get off: the carousel slows down and stops (nobody rides)", not park.riding() and a0["omega"] == 0 and a1["omega"] == 0
          and a0["angle"] == a1["angle"] and park.hurt() == 0, (park.riding(), a0.get("omega"), a0.get("angle"), a1.get("angle"), park.hurt()))

    # ---- the slides
    tracks = KM.tracks()

    def ride(th, n, name):
        key = th["key"]
        lane = KM.GO[key]["lanes"][n]
        x0, x1, z0, z1, y0, y1 = lane["start"]
        tr = tracks[key][n]
        park.hurt_reset()
        s.wait(2)                                             # (after a ride: a moment before the top seats you again)
        park.go(pt(th, (x0 + x1) / 2, y0 + 0.3, (z0 + z1) / 2))
        on = s.until(lambda: park.riding() == IDS["seat"], 3, every=0.1)
        check(f"2 {name}: step onto the top and you sit down on the slide", on, park.riding())
        s.until(lambda: not park.riding(), 15, every=0.3)
        s.wait(1)
        log = s.dbg(f"kids log {key} 0 0")
        S = []
        while log and len(S) < log["n"]:
            S += s.dbg(f"kids log {key} {len(S)} 30")["samples"]
        pl = park.tester()
        land = pt(th, *tr["pts"][-1])
        if not log:
            return check(f"2 {name}: the ride was logged", False)
        steps = [math.dist(a[1:4], c[1:4]) for a, c in zip(S[1:], S[2:])]
        ups = [c[2] - a[2] for a, c in zip(S[1:], S[2:])]

        def offsets(lag):
            return [round(S[i][2] - S[i - lag][4], 3) for i in range(1 + lag, len(S) - 1)]
        lag = min(range(4), key=lambda k: (lambda o: max(o) - min(o))(offsets(k)))
        offs = offsets(lag)
        # along the path: each sample near the path's place that many ticks before
        path = [pt(th, *p) for p in tr["pts"]]
        def far_at(k):
            at = lambda i: path[min(len(path) - 1, max(0, S[i][0] - k))]
            return max(math.hypot(S[i][1] - at(i)[0], S[i][3] - at(i)[2]) for i in range(1, len(S)))
        far = min(far_at(k) for k in range(6))
        print(f"   {name}: {len(S)} samples, {log.get('ticks')} ticks; feet minus seat {lag} ticks before {min(offs)} .. {max(offs)}; "
              f"farthest from the path {far:.2f}", flush=True)
        check(f"2 ...down the whole path, smoothly (no jumps), never up", log["ok"] is True and len(S) >= len(path) - 3 and max(steps) < 0.5
              and max(ups) < 0.06 and far < 0.35, (log["ok"], len(S), len(path), round(max(steps), 3), round(max(ups), 3), round(far, 2)))
        check("2 ...you sit the same height over the chute all the way", offs and max(offs) - min(offs) < 0.15, (min(offs), max(offs)))
        check("2 ...you end up standing on the mat, unhurt", not park.riding() and math.dist(pl, land) < 1.0 and park.hurt() == 0
              and not park.ents("seat"), (pl, land, park.hurt()))

    ride(first["kiddie_slide"], 0, "Playground Slide, lane 1")
    ride(first["kiddie_slide"], 1, "Playground Slide, lane 2")
    ride(first["rainbow_slide"], 0, "Rainbow Slide")
    # get off the Rainbow Slide part-way (high up)
    th = first["rainbow_slide"]
    lane = KM.GO["rainbow_slide"]["lanes"][0]
    x0, x1, z0, z1, y0, y1 = lane["start"]
    s.wait(2)
    park.hurt_reset()
    park.go(pt(th, (x0 + x1) / 2, y0 + 0.3, (z0 + z1) / 2))
    on = s.until(lambda: park.riding() == IDS["seat"], 3, every=0.1)
    s.wait(0.8)
    high = park.tester()[1] - th["y"]
    s.dbg("kids off")
    s.wait(0.3)
    slow = s.js("P.Tester.getEffect('slow_falling') ? 1 : 0")
    log = s.dbg("kids log rainbow_slide 0 0")
    check(f"2 Rainbow Slide: get off on the way ({high:.1f} up): the ride stops, the seat goes, you float down",
          on and log and log["ok"] is False and not park.riding() and not park.ents("seat") and slow == 1, (on, log and log["ok"], park.riding(), slow))
    s.until(lambda: s.js("P.Tester.isOnGround ? 1 : 0"), 15, every=0.5)
    s.wait(1)
    check("2 ...and land unhurt", park.hurt() == 0, park.hurt())


# ================================================================ 3. guests
def guests(park, placed):
    s = park.s
    park.go((0.5, FLOOR, -3.5))
    s.dbg("fast 6")
    want = {"trampoline": "hops", "rocking_whales": "rocks", "carousel": "rounds", "kiddie_slide": "slid", "rainbow_slide": "slid"}
    done = set()
    seen_ride = {}
    t0 = time.time()
    while time.time() - t0 < 300:
        d = park.dump()
        now = {t["id"]: t for t in d["state"]["things"]}
        for th in placed:
            k = th["key"]
            t = now.get(th["id"], {})
            st = d["kids"].get(str(th["id"]), {})
            if k not in done and t.get("n", 0) > 0 and t.get("cash", 0) >= THING[k]["ticket"] and st.get(want[k], 0) >= 1 and st.get("done", 0) >= 1:
                done.add(k)
                print(f"   ({k} used after {time.time() - t0:.0f} s: {st})", flush=True)
        if "carousel" not in seen_ride:
            rows = s.dbg("where") or []
            car = next(th for th in placed if th["key"] == "carousel")
            for r in rows:
                if r[0] == "use" and r[4] == "ride" and inside(car, r[1:4]):
                    q = local(car, r[1:4])
                    seen_ride["carousel"] = math.hypot(q[0] - KM.CAROUSEL["centre"][0], q[2] - KM.CAROUSEL["centre"][1])
        if done == set(want):
            break
        s.wait(2)
    d = park.dump()
    for th in placed:
        k = th["key"]
        st = d["kids"].get(str(th["id"]), {})
        t = next(x for x in d["state"]["things"] if x["id"] == th["id"])
        check(f"3 guests use the {THING[k]['name']} and pay its ticket (and come back to its entrance)", k in done, (t.get("n"), t.get("cash"), st))
        if THING[k]["who"] == "kids":
            check(f"3 ...only kids on the {THING[k]['name']}", st.get("kids", 0) >= 1 and st.get("bigs", 0) == 0, st)
    tr = d["kids"].get(str(next(th["id"] for th in placed if th["key"] == "trampoline")), {})
    check("3 kids hop high on the trampoline", tr.get("hops", 0) >= KM.K["HOPS"] and abs(tr.get("high", 0) - KM.K["HOP_HIGH"]) < 0.15, tr)
    wh = d["kids"].get(str(next(th["id"] for th in placed if th["key"] == "rocking_whales")), {})
    check("3 the whales rock while a kid sits on them", wh.get("pitch", 0) > KM.K["ROCK"] * 0.8, wh)
    check("3 a guest on the carousel sits on a seahorse going round", "carousel" in seen_ride and abs(seen_ride["carousel"] - KM.CAROUSEL["radius"]) < 0.2,
          seen_ride)
    s.dbg("fast 1")


# ================================================================ 4. restart, 5. pack up
def restart_and_pack(park, placed):
    s = park.s

    def counts():
        return {k: len(park.ents(k)) for k in ("whale", "seahorse", "kiddie_chute", "rainbow_chute", "seat")}
    s.dbg("open off")
    s.until(lambda: not park.dump()["guests"]["n"], 90, every=2)
    car = next(th for th in placed if th["key"] == "carousel")
    s.until(lambda: park.kids(car).get("omega", 1) == 0, 20)
    s.wait(1)
    before = park.things()
    c0 = counts()
    angle = park.kids(car)["angle"]
    s.restart()
    s.cmd("gamerule domobspawning false")
    s.js(f"spawn('Tester', 0.5, {FLOOR}, -3.5)")
    s.wait(8)
    after = park.things()
    check("4 after a restart the things are remembered", [t["key"] for t in after] == [t["key"] for t in before])
    s.wait(4)
    check("4 ...no mob doubled, no seat left", counts() == c0 and c0["seat"] == 0 and c0["whale"] == 2 and c0["seahorse"] == 4, (counts(), c0))
    car = next(t for t in after if t["key"] == "carousel")
    w = s.dbg(f"kids where {car['id']}")
    cx, cz = KM.CAROUSEL["centre"]
    a = [math.degrees(math.atan2(w[f"horse{i}"][5] - cz, w[f"horse{i}"][3] - cx)) for i in range(4)]
    err = max(abs(((a[i] - (angle + 90 * i)) + 180) % 360 - 180) for i in range(4))
    check("4 ...the seahorses where the carousel stopped", abs(w["angle"] - angle) < 0.5 and err < 1.0, (angle, w["angle"], a))

    s.js("clearInv(P.Tester)")
    for th in placed:
        say = s.dbg(f"packup {th['id']}")
        gone = s.until(lambda: not any(t["id"] == th["id"] for t in park.things()), 30)
        check(f"5 the {THING[th['key']]['name']} is packed up", say is None and gone, say)
    s.wait(2)
    for th in placed:
        t = THING[th["key"]]
        x0, z0, x1, z1 = rect(th)
        w, d = t["size"]
        left = s.js(f"notAir({x0}, {FLOOR}, {z0}, {x1}, {GROUND + t['high']}, {z1})", timeout=40)
        grass = park.count("minecraft:grass_block", x0, GROUND, z0, x1, GROUND, z1)
        check(f"5 {th['key']}: every block gone, the ground back", left == 0 and grass == w * d, (left, grass))
        check(f"5 {th['key']}: its kit is in the bag", s.js(f"count(P.Tester, 'park:kit_{th['key']}')") == 1)
    check("5 every mob of theirs is gone", not any(counts().values()), counts())


def main():
    parts = ["rides", "guests"] if PART == "all" else [PART]
    for part in parts:
        # (a fresh private copy, so the test runs on the core as it is now)
        __import__("subprocess").run([sys.executable, str(Path(__file__).resolve().parent / "make_park.py"), "--things", "starter,kids",
                                      "--addon", str(ROOT / "_work" / "park_kids")], check=True, stdout=__import__("subprocess").DEVNULL)
        with ParkServer(SERVER, port=PORT, addon=ROOT / "_work" / "park_kids") as s:
            s.area(-64, -64, 63, 63, "park")
            s.js(f"spawn('Tester', 0.5, {FLOOR}, -3.5)")
            s.wait(5)
            park = Park(s)
            if part == "rides":
                s.dbg("open off")              # (no guests: the player has the rides to themselves)
                placed = park.place_all(SITES_A)
                built_as_planned(park, placed)
                mobs_once(park, placed)
                player_rides(park, placed)
            else:
                placed = park.place_all(SITES_B)
                built_as_planned(park, placed)
                mobs_once(park, placed)
                guests(park, placed)
                restart_and_pack(park, placed)
            errors = s.park_errors()
            check(f"{part}: no content-log errors", not errors, errors[:8])

    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
