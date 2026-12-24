"""Tests of the tube slides (tools/park/things/tubes.py, scripts/brains/tubes.js) on a flat test world.

    python tools/server_slot.py --out log.txt tools/test_park_tubes.py [server] [port] [thing ...]       (all nine if none is named)

One kind after the other, four of it at once (one for each turn):
    every block of the plan is there, every tube and creature once and in its place
    four players (one on each) go down every tube: seated at the top, always down, smoothly, into the pool, unhurt; what should happen on the way does
    a player can climb the ladder; jumping off the top does not hurt
    guests use every tube, end on the entrance square and pay
    packed up, every block and mob is gone; no content-log errors
racing_tubes: rivals start with you, and looking down makes you faster.
(builds its own copy first, one for each server: _work/park_tubes_<server>)
"""
import math
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park.plan import check as plan_check  # noqa: E402
from park.things import slides as SL  # noqa: E402
from park.things import tubes as T  # noqa: E402
from park_bds import FLOOR, GROUND, ParkServer  # noqa: E402

ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]                       # (test_park_slides reads the command line too)
from test_park_slides import guest_log, plan_counts, pt, world_box, yaw_of  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
KEYS = [a for a in ARGS if a in T.T] or list(T.T)
REST = [a for a in ARGS if a not in T.T]
SERVER, PORT = REST[0] if REST else "server_plains", int(REST[1]) if len(REST) > 1 else 19390
ADDON = ROOT / "_work" / f"park_tubes_{SERVER}"
SEAT = SL.IDS["seat"]
PLACES = [(22, 14), (-22, 14), (-22, -16), (22, -16)]          # with turn 0, 1, 2, 3
NAMES = ["Tester", "Ann", "Bo", "Cy"]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:400]}]" if detail != "" else ""), flush=True)
    return ok


def one(s, key):
    V, TH = T.T[key], plan_check(T.T[key]["thing"])
    w, d = TH["size"]
    things = lambda: {t["id"]: t for t in s.dump()["state"]["things"]}
    s.dbg("open off")
    ids = []
    for f, (x, z) in enumerate(PLACES):
        ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
        ids.append(ans if isinstance(ans, int) else None)
        if ids[-1] is None:
            check(f"{key}: may be built there (turn {f})", False, ans)
            return
    ths = s.until(lambda: (lambda t: t if all(i in t and t[i]["built"] for i in ids) else None)(things()), 120)
    if not check(f"{key}: all four are built", ths):
        return
    mine = [ths[i] for i in ids]

    def counts(th):
        x0, y0, z0, x1, y1, z1 = world_box(th, 0, 0, 0, w - 1, TH["high"], d - 1)
        y0, h = max(y0 - 2, -64), {}
        for y in range(y0, y1 + 1, 6):                       # (a few layers at a time: not too much for one tick)
            got = s.js(f"(() => {{ const h = {{}}; const R = (a, b) => [...Array(b - a + 1).keys()].map((i) => i + a); "
                       f"for (const x of R({x0}, {x1})) for (const y of R({y}, {min(y + 5, y1)})) for (const z of R({z0}, {z1})) "
                       f"{{ const t = block(x, y, z); h[t] = (h[t] || 0) + 1 }} return h }})()", timeout=60)
            for k, v in got.items():
                h[k] = h.get(k, 0) + v
        return h
    want = plan_counts(TH)
    for th in mine:
        have = counts(th)
        bad = {b: (n, have.get(b, 0)) for b, n in want.items() if have.get(b, 0) != n}
        mobs = sorted(s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, ...v3(e.location), r3(e.getRotation().y)])"))
        plan = sorted((m["id"], pt(th, *m["at"]), yaw_of(th, m["yaw"])) for m in TH["mobs"])
        ok = [m[0] for m in mobs] == [p[0] for p in plan] and all(math.dist(m[1:4], p[1]) < .05 and abs((m[4] - p[2] + 540) % 360 - 180) < 1 for m, p in zip(mobs, plan))
        check(f"{key} turn {th['f']}: every block, tube and creature is in its place", not bad and ok, (bad, "" if ok else mobs))

    look = lambda: s.js("Object.fromEntries(Object.entries(P).map(([n, p]) => [n, [p.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? '', ...v3(p.location)]]))")

    def ride(k, down=0):
        """All four onto lane k's start; -> (log of the last ride, where they end)"""
        L, n_pts = V["lanes"][k], len(T.track(key, k)["pts"])
        x0, x1, z0, z1 = L["start"]
        s.js(f"(S.hurt = {{}}, S.down = {down}, 1)")
        for n, th in zip(NAMES, mine):
            p = pt(th, (x0 + x1) / 2, L["floor"] + .05, (z0 + z1) / 2)
            s.js(f"(P.{n}.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}, {{rotation:{{x:{down}, y:{yaw_of(th, L['yaw'])}}}}}), 1)")
        on = s.until(lambda: (lambda r: r if all(r[n][0] == SEAT for n in NAMES) else None)(look()), 10, every=.1)
        check(f"{key} {k}: all four players sit down at the top", on, "" if on else look())
        s.until(lambda: not any(v[0] for v in look().values()), n_pts / 20 * 2 + 15, every=.5)
        s.wait(.7)
        end, land = look(), T.track(key, k)["pts"][-1]
        far = {n: round(math.dist(end[n][1:], pt(th, *land)), 2) for n, th in zip(NAMES, mine)}
        check(f"{key} {k}: ...and end in the pool, unhurt", max(far.values()) < 1.5 and not s.js("S.hurt"), (far, s.js("S.hurt")))
        log = s.dbg(f"slidelog {key}_{k}")
        S = log["samples"] if log else []
        steps = [math.dist(a[1:4], b[1:4]) / max(1, b[0] - a[0]) for a, b in zip(S[1:], S[2:])]
        ups = [b[2] - a[2] for a, b in zip(S[1:], S[2:])]
        top = 1.35 if down else .75
        check(f"{key} {k}: ...the whole way down, smoothly, never up", log and log["ok"] is True and len(S) >= (n_pts * .6 if down else n_pts - 3) and max(steps) < top and max(ups) < .08,
              (len(S), n_pts, round(max(steps or [9]), 2), round(max(ups or [9]), 3)))
        s.wait(1.6)
        return len(S)
    for k in V["lanes"]:
        slow = ride(k)
    if key == "racing_tubes":
        got = s.dbg(f"tubes {ids[0]}")
        check(f"{key}: rivals raced them, and the player heard how it went", got["last"] and len(got["last"]["rivals"]) == 2 and 1 <= got["last"]["place"] <= 3, got["last"])
        fast = ride("blue", 60)
        s.js("(S.down = 0, 1)")
        got = s.dbg(f"tubes {ids[0]}")
        check(f"{key}: looking down is faster, and wins", fast < slow * .85 and got["last"]["place"] == 1, (slow, fast, got["last"]))
        s.wait(3)
        rings = s.js(f"ow.getEntities({{type:'{SL.IDS['tube']}'}}).length")
        check(f"{key}: the rubber rings go away after the race", rings == 0 and s.dbg(f"tubes {ids[0]}")["races"] == 0, rings)
    # up the ladder: walking against it, the way a player climbs
    way = next(iter(V["lanes"].values()))["in"]
    i = next(i for i, q in enumerate(way) if q[3] == "climb")
    foot, top = way[i - 1], way[i][1]
    wall = {"wiggle_tube": (0, 1), "shark_tube": (1, 0)}.get(key, (0, 1))
    for n, th in zip(NAMES, mine):
        p, q = pt(th, foot[0], 1.05, foot[2]), pt(th, foot[0] + 5 * wall[0], 1, foot[2] + 5 * wall[1])
        s.js(f"(P.{n}.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}, {{facingLocation:{{x:{q[0]}, y:{p[1] + 1.6}, z:{q[2]}}}}}), P.{n}.moveRelative(0, 1, 1), 1)")
    best = {n: 0 for n in NAMES}

    def climbed():
        for n, v in look().items():
            best[n] = max(best[n], round(v[2] - mine[NAMES.index(n)]["y"], 1))
        return min(best.values()) >= top - .3
    check(f"{key}: a player can climb the ladder to the top", s.until(climbed, 30, every=.4), best)
    s.js("(Object.values(P).forEach((p) => p.stopMoving()), S.hurt = {}, 1)")
    s.wait(1)
    s.until(lambda: not any(v[0] for v in look().values()), 40, every=1)        # (some walked on into the tube)
    s.js("(S.hurt = {}, 1)")
    for n, th in zip(NAMES, mine):
        p = pt(th, TH["enter"][0] + .5, TH["high"] + 1, 1.5)
        s.js(f"(P.{n}.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}), 1)")
    s.wait(1)
    s.until(lambda: s.js("Object.values(P).every((p) => p.isOnGround || p.isInWater)"), 40, every=1)
    s.wait(.5)
    check(f"{key}: jumping off the top does not hurt", not s.js("S.hurt"), (s.js("S.hurt"), look()))
    for n in NAMES:
        s.js(f"(P.{n}.teleport({{x:{NAMES.index(n) * 2 - 3}.5, y:{FLOOR}, z:-4.5}}), 1)")

    # guests
    s.dbg("open on"), s.dbg("fast 6")
    lanes = lambda: (lambda got: {k: sum(g["lanes"][k]["done"] for g in got) for k in V["lanes"]})([s.dbg(f"tubes {i}") for i in ids])
    done = s.until(lambda: (lambda q: q if min(q.values()) >= 1 else None)(lanes()), 240, every=3)
    s.dbg("open off")
    t = things()
    goes, cash = sum(t[i]["n"] for i in ids), sum(t[i]["cash"] for i in ids)
    check(f"{key}: guests go down {'every tube' if len(V['lanes']) > 1 else 'the tube'}, come back and pay ${TH['ticket']} a go", done and goes >= 1 and cash == goes * TH["ticket"], (lanes(), goes, cash))
    for k in V["lanes"]:
        g = guest_log(s, f"{key}_{k}")
        if not check(f"{key} {k}: a guest's go was logged", g):
            continue
        th = next(q for q in mine if str(g["id"]).startswith(f"{q['id']}."))
        S = g["samples"]
        step, ent = max(math.dist(a[1:4], b[1:4]) for a, b in zip(S, S[1:])), pt(th, TH["enter"][0] + .5, 1, TH["enter"][1] + .5)
        check(f"{key} {k}: ...climb, slide, splash, walk home, no jumps", all(p in g["phases"] for p in ("up", "top", "board", "slide", "splash", "out", "home")) and step < .65
              and (len(S) >= 1200 or math.dist(S[-1][1:4], ent) < .3), (g["phases"], round(step, 2), len(S)))
    s.until(lambda: s.dump()["guests"]["n"] == 0, 90, every=3)

    for i in ids:
        s.dbg(f"packup {i}")
    gone = s.until(lambda: not (set(ids) & set(things())), 90)
    s.wait(3)
    left = {}
    for th in mine:
        have = counts(th)
        left.update({b: n for b, n in have.items() if b in want and b not in ("minecraft:air", "minecraft:dirt", "minecraft:grass_block")})
    mobs = s.js("ow.getEntities().filter(e => e.getTags().some(t => %s.includes(t))).length" % [f"park_t{i}" for i in ids])
    check(f"{key}: packing up takes every block and mob away", gone and not left and mobs == 0, (left, mobs))


def main():
    names = "starter,slides,coasters,tower,tubes"
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", names, "--addon", str(ADDON)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
        s.area(-56, -56, 55, 55, "park")
        for i, n in enumerate(NAMES):
            s.js(f"spawn('{n}', {i * 2 - 3}.5, {FLOOR}, -4.5)")
        s.wait(4)
        s.js("(S.hurt = {}, mc.world.afterEvents.entityHurt.subscribe((e) => { const n = e.hurtEntity.name; if (P[n]) S.hurt[n] = (S.hurt[n] || 0) + e.damage }), 1)")
        # (a simulated player's head does not stay down by itself on a seat that is moved)
        s.js("(S.down = 0, mc.system.runInterval(() => { if (S.down) for (const p of Object.values(P)) try { p.setRotation({x: S.down, y: p.getRotation().y}) } catch {} }, 1), 1)")
        s.dbg(f"place checkin1 0 {GROUND} 0 0")
        s.wait(4)
        for key in KEYS:
            t0 = time.time()
            try:
                one(s, key)
            except Exception as e:
                check(f"{key}: the test ran to the end", False, repr(e))
            print(f"     {key}: {time.time() - t0:.0f} s", flush=True)
        bad = s.park_errors()
        check("no content-log errors", not bad, bad[:6])


t0 = time.time()
main()
bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} checks passed   ({time.time() - t0:.0f} s)")
for n in bad:
    print("  FAILED:", n)
sys.exit(1 if bad else 0)
