"""Tests of the Giant Slide Tower (tools/park/things/tower.py, scripts/brains/tower.js) on a flat test world.

    python tools/test_park_tower.py [parts] [server] [port]       parts: e.g. 1,3 (all if left out)

Four towers, one for each turn, all at once:
    1  every block of the plan is there, the five chute models are there once and in their places
    2  guests use all four slides, go down them smoothly, end on the entrance square, and pay
    3  four players (one on each tower) ride all four slides: seated at the top, always down, into the pool, unhurt;
       falling off the top does not hurt
    4  packing a tower up takes every block and mob away; no content-log errors
(builds its own copy first: python tools/make_park.py --things starter,slides,coasters,tower --addon _work/park_tower)
"""
import math
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import core_gen as C  # noqa: E402
from park.plan import check as plan_check  # noqa: E402
from park.things import slides as SL  # noqa: E402
from park.things import tower as T  # noqa: E402
from park_bds import FLOOR, GROUND, ParkServer  # noqa: E402

ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]                       # (test_park_slides reads the command line too)
from test_park_slides import guest_log, plan_counts, pt, world_box, yaw_of  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_tower"
PARTS = {int(p) for p in ARGS[0].split(",")} if ARGS else {1, 2, 3, 4}
SERVER, PORT = (ARGS[1], int(ARGS[2])) if len(ARGS) > 2 else ("server_plains", 19390)
TH = plan_check(T.GIANT_SLIDES)
KEY, SEAT = TH["key"], SL.IDS["seat"]
PLACES = [(26, 24), (-26, 24), (-26, -26), (26, -26)]          # the tower with turn 0, 1, 2, 3
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:400]}]" if detail != "" else ""), flush=True)
    return ok


def main():
    subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,slides,coasters,tower", "--addon", str(ADDON)],
                   check=True, stdout=subprocess.DEVNULL)
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        names = ["Tester", "Ann", "Bo", "Cy"]
        for i, n in enumerate(names):
            s.js(f"spawn('{n}', {i * 2 - 3}.5, {FLOOR}, 0.5)")
        s.wait(4)
        s.js("(S.hurt = {}, mc.world.afterEvents.entityHurt.subscribe((e) => { const n = e.hurtEntity.name; if (P[n]) S.hurt[n] = (S.hurt[n] || 0) + e.damage }), 1)")
        things = lambda: {t["id"]: t for t in s.dump()["state"]["things"]}
        s.dbg(f"place checkin1 0 {GROUND} 0 0")
        s.wait(3)
        s.dbg("open off")
        ids = []
        for f, (x, z) in enumerate(PLACES):
            ans = s.dbg(f"place {KEY} {x} {GROUND} {z} {f}")
            ids.append(ans if isinstance(ans, int) else None)
            check(f"1 a tower (turn {f}) is allowed there", ids[-1] is not None, ans)
        ths = s.until(lambda: (lambda t: t if all(i in t and t[i]["built"] for i in ids) else None)(things()), 60)
        if not check("1 all four are built", ths):
            return
        towers = [ths[i] for i in ids]

        def counts(th):
            x0, y0, z0, x1, y1, z1 = world_box(th, 0, 0, 0, T.W - 1, T.HIGH, T.D - 1)
            y0, h = max(y0 - 2, -64), {}
            for y in range(y0, y1 + 1, 6):                       # (a few layers at a time: not too much for one tick)
                got = s.js(f"(() => {{ const h = {{}}; const R = (a, b) => [...Array(b - a + 1).keys()].map((i) => i + a); "
                           f"for (const x of R({x0}, {x1})) for (const y of R({y}, {min(y + 5, y1)})) for (const z of R({z0}, {z1})) "
                           f"{{ const t = block(x, y, z); h[t] = (h[t] || 0) + 1 }} return h }})()", timeout=40)
                for k, v in got.items():
                    h[k] = h.get(k, 0) + v
            return h

        if 1 in PARTS:
            want = plan_counts(TH)
            for th in towers:
                have = counts(th)
                bad = {b: (n, have.get(b, 0)) for b, n in want.items() if have.get(b, 0) != n}
                check(f"1 turn {th['f']}: every block of the plan is there", not bad, bad)
                mobs = s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, ...v3(e.location), r3(e.getRotation().y)])")
                plan = sorted((m["id"], pt(th, *m["at"])) for m in TH["mobs"])
                mobs.sort()
                check(f"1 turn {th['f']}: the five chutes stand in their places", [m[0] for m in mobs] == [p[0] for p in plan]
                      and all(math.dist(m[1:4], p[1]) < 0.05 and abs((m[4] - yaw_of(th, 0) + 540) % 360 - 180) < 1 for m, p in zip(mobs, plan)), mobs)

        if 3 in PARTS:
            for k, L in T.LANES.items():
                x0, x1, z0, z1 = L["start"]
                s.js("(S.hurt = {}, 1)")
                for n, th in zip(names, towers):
                    p = pt(th, (x0 + x1) / 2, L["floor"] + 0.05, (z0 + z1) / 2)
                    s.js(f"(P.{n}.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}), 1)")
                look = lambda: s.js("Object.fromEntries(Object.entries(P).map(([n, p]) => [n, [p.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? '', ...v3(p.location)]]))")
                on = s.until(lambda: (lambda r: r if all(r[n][0] == SEAT for n in names) else None)(look()), 6, every=0.1)
                check(f"3 {k}: all four players sit down at the top", on, "" if on else look())
                n_pts = len(T.track(k)["pts"])
                s.until(lambda: not any(v[0] for v in look().values()), n_pts / 20 + 8, every=0.5)
                s.wait(0.5)
                end = look()
                land = T.track(k)["pts"][-1]
                far = {n: round(math.dist(end[n][1:], pt(th, *land)), 2) for n, th in zip(names, towers)}
                check(f"3 {k}: ...and end in the pool, unhurt", max(far.values()) < 1.3 and not s.js("S.hurt"), (far, s.js("S.hurt")))
                log = s.dbg(f"slidelog {KEY}_{k}")
                S = log["samples"] if log else []
                steps = [math.dist(a[1:4], b[1:4]) for a, b in zip(S[1:], S[2:])]
                ups = [b[2] - a[2] for a, b in zip(S[1:], S[2:])]
                check(f"3 {k}: ...the whole way down, smoothly, never up", log and log["ok"] is True and len(S) >= n_pts - 3 and max(steps) < 0.75 and max(ups) < 0.08,
                      (len(S), n_pts, round(max(steps or [9]), 2), round(max(ups or [9]), 3)))
                s.wait(1.6)
            # up the ladder: walking against it, the way a player climbs
            for n, th in zip(names, towers):
                p, q = pt(th, 15.5, 1.05, 14.4), pt(th, 15.5, 1, 20)
                s.js(f"(P.{n}.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}, {{facingLocation:{{x:{q[0]}, y:{p[1] + 1.6}, z:{q[2]}}}}}), P.{n}.moveRelative(0, 1, 1), 1)")
            up = lambda: {n: round(look()[n][2] - th["y"], 1) for n, th in zip(names, towers)}
            high = s.until(lambda: (lambda h: h if min(h.values()) >= T.TOP - 0.3 else None)(up()), 30, every=1)
            check("3 a player can climb the ladder to the very top", high, "" if high else up())
            s.js("(Object.values(P).forEach((p) => p.stopMoving()), 1)")
            s.js("(S.hurt = {}, 1)")
            for n, th in zip(names, towers):
                p = pt(th, 15.5, T.TOP + 4, 8.5)                 # (in front of the tower, over the walkway)
                s.js(f"(P.{n}.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}), 1)")
            s.until(lambda: s.js("Object.values(P).every((p) => p.isOnGround || p.isInWater)"), 25, every=1)
            s.wait(1)
            check("3 falling off the top does not hurt", not s.js("S.hurt") and max(v[2] for v in look().values()) < GROUND + 5, (s.js("S.hurt"), look()))

        if 2 in PARTS:
            s.dbg("open on")
            s.dbg("fast 6")
            m0 = s.dump()["state"]["money"]

            def lanes():
                got = [s.dbg(f"tower {i}") for i in ids]
                return {k: sum(g[k]["done"] for g in got) for k in T.LANES}
            done = s.until(lambda: (lambda d: d if min(d.values()) >= 1 else None)(lanes()), 200, every=3)
            s.dbg("open off")
            check("2 guests go down all four slides and come back", done, lanes())
            t = things()
            goes, cash = sum(t[i]["n"] for i in ids), sum(t[i]["cash"] for i in ids)
            check(f"2 ...and pay ${TH['ticket']} a go", goes >= 4 and cash == goes * TH["ticket"] and s.dump()["state"]["money"] > m0, (goes, cash))
            for k in T.LANES:
                g = guest_log(s, f"{KEY}_{k}")
                if not check(f"2 {k}: a guest's go was logged", g):
                    continue
                th = next(t for t in towers if str(g["id"]).startswith(f"{t['id']}."))
                S = g["samples"]
                check(f"2 {k}: climb, wait, slide, splash, swim out, walk home", all(w in g["phases"] for w in ["up", "top", "board", "slide", "splash", "out", "home"]), g["phases"])
                step = max(math.dist(a[1:4], b[1:4]) for a, b in zip(S, S[1:]))
                ent = pt(th, TH["enter"][0] + 0.5, 1, TH["enter"][1] + 0.5)
                check(f"2 {k}: ...no jumps, ends at the entrance", step < 0.65 and (len(S) >= 1200 or math.dist(S[-1][1:4], ent) < 0.3), (round(step, 2), len(S), S[-1], ent))

        if 4 in PARTS:
            s.dbg("open off")
            th = towers[1]
            s.dbg(f"packup {th['id']}")
            gone = s.until(lambda: th["id"] not in things(), 40)
            s.wait(2)
            left = {b: n for b, n in counts(th).items() if b in plan_counts(TH) and b != "minecraft:air"}
            mobs = s.js(f"ow.getEntities().filter(e => e.getTags().some(t => t.startsWith('park_t{th['id']}'))).length")
            check("4 packing it up takes every block and mob away", gone and not left and mobs == 0, (left, mobs))
            bad = s.park_errors()
            check("4 no content-log errors", not bad, bad[:5])


t0 = time.time()
main()
bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} checks passed   ({time.time() - t0:.0f} s)")
for n in bad:
    print("  FAILED:", n)
sys.exit(1 if bad else 0)
