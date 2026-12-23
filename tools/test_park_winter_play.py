"""Water Park tests: the four winter play rides (tools/park/things/winter_play.py, scripts/brains/winter_play.js). A flat
world, one simulated player, a private copy of the add-on (made fresh each time in _work/park_winter_play).

    python tools/server_slot.py --out <log> tools/test_park_winter_play.py [rides] [parts]
        rides   e.g. curling,yeti_toss   (all four if left out; "all" too)
        parts   e.g. 1,3                 (all if left out)

    1  each ride is built in all four turns, one after the other: every block of its plan, its mobs once and in place; then
       packed up: no block or mob is left and the snow is whole
    2  the rides stand together, each turned another way, and guests come: they play, pay the ticket, take small steps, never
       have their head or tummy in a block, and end on the entrance square
    3  the player plays each one through, and once more getting off in the middle (up high where it goes high): unhurt
    4  a restart: the snowmen are remembered, nothing is doubled; a ride is packed up while the player is up in the air on it;
       then all are packed up; no content-log errors
Server folder: server_villages (only one test at a time may use it: this one looks first).
"""
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park import plan  # noqa: E402
from park.things import winter_play as W, winter_lodge_stub  # noqa: E402
from test_park_thrill import ang, plan_counts, pt, turn, world_box, yaw_of, hurt, hurt_reset, hurt_watch  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_winter_play"
args = sys.argv[1:]
THING, IDS = W.THING, W.IDS
RIDES = list(THING) if not args or args[0] == "all" else args[0].split(",")
PARTS = {int(p) for p in args[1].split(",")} if len(args) > 1 else {1, 2, 3, 4}
CX, CZ, HALF = 112, 0, 44       # the Lodge's entrance, and how far the snow reaches
LODGE = plan.check(next(t for t in winter_lodge_stub.THINGS if t["key"] == "lodge1"))
TURN = {"snowman_yard": 1, "curling": 2, "snow_globe": 3, "yeti_toss": 0}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:500]}]" if detail != "" else ""), flush=True)
    return ok


def rect(t, ex, ez, f):
    (w, d), (ax, az) = t["size"], t["enter"]
    c = [tuple(a + b for a, b in zip((ex, ez), turn(x - ax, z - az, f))) for x, z in ((0, 0), (w - 1, d - 1))]
    return min(c[0][0], c[1][0]), min(c[0][1], c[1][1]), max(c[0][0], c[1][0]), max(c[0][1], c[1][1])


def layout(what):
    """Entrances (from the Lodge's) for [(thing, turn)] together on the snow."""
    taken, out = [rect(LODGE, 0, 0, 0), (-3, -4, 3, 0)], []
    for t, f in what:
        best = None
        for ez in range(-HALF + 2, HALF - 1):
            for ex in range(-HALF + 2, HALF - 1):
                r = rect(t, ex, ez, f)
                a = (min(r[0], ex), min(r[1], ez), max(r[2], ex), max(r[3], ez))
                if a[0] < -HALF + 2 or a[1] < -HALF + 2 or a[2] > HALF - 2 or a[3] > HALF - 2 or any(a[0] <= q[2] + 3 and a[2] >= q[0] - 3 and a[1] <= q[3] + 3 and a[3] >= q[1] - 3 for q in taken):
                    continue
                score = (min(r[0] + HALF, r[1] + HALF, HALF - r[2], HALF - r[3]), r[1], r[0])
                if best is None or score < best[0]:
                    best = (score, (ex, ez), a)
        assert best, f"no room for {t['key']} turn {f}"
        out.append(best[1])
        taken.append(best[2])
    return out


def want_mobs(key, men=()):
    """[(mob id, name, own place or None, own yaw)] of a resting ride."""
    if key == "snowman_yard":
        Y = W.YARD
        return ([(IDS["snowman"], "work", Y["work"], 180)] + [(IDS["choice"], f"c{i}", p, 180) for i, p in enumerate(Y["choices"])]
                + [(IDS["snowman"], f"small{i}", g["man"], 180) for i, g in enumerate(Y["guests"])] + [(IDS["snowman"], f"man{m}", Y["men"][m], 180) for m in men])
    if key == "curling":
        c = W.CURL
        return ([(IDS["pot"], f"pot{i}", [x, 1, z], -90) for i, (x, z) in enumerate(c["rack"])] + [(IDS["rings"], "rings", [c["goal"][0], 1.005, c["goal"][1]], 0)]
                + [(IDS["arrow"], "arrow", [c["hack"][0], -1, c["hack"][1]], -90)] + [(IDS["sweeper"], f"sweep{i}", [x, 1, z], 180 if i else 0) for i, (x, z) in enumerate(c["sweepers"])])
    if key == "snow_globe":
        g = W.GLOBE
        return [(IDS["village"], "0", g["mid"], 0), (IDS["flakes"], "flakes", g["mid"], 0)] + [(IDS["seat"], f"seat{i}", g["mid"], 0) for i in range(g["seats"])]
    T = W.TOSS
    y, z = W.held(T["SIT"], T["LOW"])
    return ([(IDS["yeti"], "yeti", T["at"], 0), (IDS["basket"], "basket", [T["at"][0], y, z], 0)]
            + [(IDS["seat"], f"s{i}", [T["at"][0] + a, y + b, z + c], yaw) for i, (a, b, c, yaw) in enumerate(T["seats"])])


def not_in_use():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process bedrock_server -ErrorAction SilentlyContinue).Path"], capture_output=True, text=True)
    if "server_villages" in r.stdout:
        raise SystemExit("server_villages is in use by another test: try again later")


def main():
    subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,winter_lodge_stub,winter_play", "--addon", str(ADDON)],
                   check=True, stdout=subprocess.DEVNULL)
    not_in_use()
    with ParkServer("server_villages", port=19490, addon=ADDON) as s:
        s.area(-20, -20, 20, 20, "park")
        s.area(CX - HALF - 9, CZ - HALF - 9, CX + HALF + 9, CZ + HALF + 9, "snow")
        s.dbg(f"place checkin1 0 {GROUND} 4 0")
        s.wait(3)
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(4)
        hurt_watch(s)
        s.dbg("raid off")
        s.dbg("open off")
        things = lambda: {t["id"]: t for t in s.dump()["state"]["things"]}
        s.js(f"(P.Tester.teleport({{x:{CX - 5}, y:{FLOOR}, z:{CZ - 6}}}), 1)")
        s.dbg(f"place lodge1 {CX} {GROUND} {CZ} 0")
        check("the Lodge stands on its snow", s.until(lambda: any(t["key"] == "lodge1" and t["built"] for t in things().values()), 120))
        s.dbg("wintershut")

        def build(key, f, spot):
            x, z = CX + spot[0], CZ + spot[1]
            ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            th = s.until(lambda: (lambda t: t if t and t["built"] else None)(things().get(ans)), 60) if isinstance(ans, int) else ans
            ok = isinstance(th, dict)
            check(f"the {THING[key]['name']} (turn {f}) is built", ok, "" if ok else th)
            return th if ok else None

        def histogram(th, t):
            out = {}
            for y0, y1 in [(-1, 3)] + [(y, min(y + 6, t["high"])) for y in range(4, t["high"] + 1, 7)]:
                a = world_box(th, 0, y0, 0, t["size"][0] - 1, y1, t["size"][1] - 1)
                got = s.js(f"(() => {{ const h = {{}}; const R = (a, b) => [...Array(b - a + 1).keys()].map((i) => i + a); "
                           f"for (const x of R({a[0]}, {a[3]})) for (const y of R({a[1]}, {a[4]})) for (const z of R({a[2]}, {a[5]})) "
                           f"{{ const t = block(x, y, z); h[t] = (h[t] || 0) + 1 }} return h }})()", timeout=60)
                for k, n in got.items():
                    out[k] = out.get(k, 0) + n
            return out

        def mobs_of(th):
            """[id, name, x, y, z, yaw, mob id]"""
            return s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, e.getTags().find(t => t.startsWith('park_m_')).slice(7), "
                        f"...v3(e.location), r3(e.getRotation().y), e.id])")

        def mobs_ok(key, th, name, men=()):
            mobs, bad = mobs_of(th), []
            want = want_mobs(key, men)
            for mid, n, at, yaw in want:
                m = [m for m in mobs if m[0] == mid and m[1] == n]
                p = pt(th, *at)
                if len(m) != 1 or math.dist(m[0][2:5], p) > .07 or ang(m[0][5], yaw_of(th, yaw)) > 1.5:
                    bad.append((n, [q[2:6] for q in m], [round(v, 2) for v in p], yaw_of(th, yaw)))
            check(f"{name}: its {len(want)} mobs are there once, in their places", not bad and len(mobs) == len(want), (bad[:3], len(mobs)) if bad or len(mobs) != len(want) else "")

        def gone(th, t, name):
            say = s.dbg(f"packup {th['id']}")
            ok = s.until(lambda: th["id"] not in things(), 60)
            check(f"{name}: packed up", say is None and ok, say or "")
            w, d = t["size"]
            left = 0
            for y0 in range(1, t["high"] + 1, 8):
                left += s.js("notAir({}, {}, {}, {}, {}, {})".format(*world_box(th, 0, y0, 0, w - 1, min(y0 + 7, t["high"]), d - 1)), timeout=60)
            grass = s.js("countBlocks('minecraft:snow', {}, {}, {}, {}, {}, {})".format(*world_box(th, 0, 0, 0, w - 1, 0, d - 1)), timeout=60)
            s.wait(1)
            mobs = s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).length")
            check(f"{name}: ...no block and no mob is left, the snow is whole", left == 0 and grass == w * d and mobs == 0, (left, grass, w * d, mobs))

        riding = lambda: s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")
        here = lambda: s.js("v3(P.Tester.location)")

        def go(p):
            s.js(f"(P.Tester.teleport({{x:{p[0]}, y:{p[1] + .02}, z:{p[2]}}}), 1)")
            s.wait(.5)

        def tap(eid):
            s.js(f"(P.Tester.interactWithEntity(E('{eid}')), 1)")
            s.wait(.45)

        def look(th, own_yaw, pitch):
            # (setRotation leaves a simulated player's pitch at 0: look at a point far away instead)
            a, b = math.radians(yaw_of(th, own_yaw)), math.radians(pitch)
            x, y, z = here()
            s.js(f"(P.Tester.lookAtLocation({{x:{x - 3000 * math.sin(a) * math.cos(b):.1f}, y:{y + 1.6 - 3000 * math.sin(b):.1f}, z:{z + 3000 * math.cos(a) * math.cos(b):.1f}}}, 'Continuous'), 1)")
            s.wait(.3)

        def get_off():
            s.js("(P.Tester.isSneaking = true, 1)")
            s.wait(.3)
            if riding():        # (a simulated player's sneak does not get it off: do what the game does)
                s.js("(P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")
            s.js("(P.Tester.isSneaking = false, 1)")

        def lands(name):
            s.until(lambda: s.js("P.Tester.isOnGround ? 1 : 0") == 1, 40, every=.5)
            s.wait(.5)
            check(f"{name}: ...and lands unhurt", hurt(s) == 0 and not riding(), (hurt(s), riding()))

        # ------------------------------------------------------------------ 1. four turns
        if 1 in PARTS:
            for key in RIDES:
                t = THING[key]
                want = {b: n for b, n in plan_counts(t).items() if b != 'minecraft:snow'}      # (the ground under it is snow too)
                for f in range(4):
                    th = build(key, f, layout([(t, f)])[0])
                    if not th:
                        continue
                    name = f"1 {t['name']} (turn {f})"
                    have = histogram(th, t)
                    bad = {b: (n, have.get(b, 0)) for b, n in want.items() if have.get(b, 0) != n}
                    check(f"{name}: every block of its plan is there", not bad, bad or sum(want.values()))
                    s.wait(4)
                    mobs_ok(key, th, name)
                    gone(th, t, name)

        placed = {}
        if PARTS & {2, 3, 4}:
            for key, spot in zip(RIDES, layout([(THING[k], TURN[k]) for k in RIDES])):
                th = build(key, TURN[key], spot)
                if th:
                    placed[key] = th
            s.wait(4)
        st = lambda k: s.dbg(f"wplay {placed[k]['id']}")

        # ------------------------------------------------------------------ 2. guests
        if 2 in PARTS and placed:
            s.dbg("wpwatch on")
            # who wears a heap of snow, and for how long: S.hat = {mob: [[first tick, last tick], ...]}, one for each unbroken time
            s.js("(S.hat = {}, mc.system.runInterval(() => { try { const t = mc.system.currentTick; for (const e of ow.getEntities({type: 'park:guest'})) { "
                 "if (e.getProperty('park:hat') !== 3) continue; const h = (S.hat[e.id] ??= []); const l = h[h.length - 1]; if (l && t - l[1] < 8) l[1] = t; else h.push([t, t]) } } catch (err) { S.hatErr = String(err) } }, 5), 1)")
            s.dbg("wintershut off")
            s.dbg("fast 6")
            done = lambda: all(things()[t["id"]].get("n", 0) >= 3 and s.dbg(f"wpguest {k}") for k, t in placed.items())
            check("2 at least three guests a ride have a go", s.until(done, 420, every=5), {k: things()[t["id"]].get("n", 0) for k, t in placed.items()})
            s.wait(40)
            order = {"snowman_yard": ["in", "build", "wake", "glad", "out", "home"], "curling": ["queue", "walk", "in", "seated", "off", "along", "home"],
                     "snow_globe": ["in", "ring", "out", "leave", "home"], "yeti_toss": ["queue", "walk", "in", "seated", "off", "back", "home"]}
            for k, th in placed.items():
                name, t, now = f"2 {THING[k]['name']} (turn {th['f']})", THING[k], things()[th["id"]]
                n, cash = now.get("n", 0), now.get("cash", 0)
                check(f"{name}: {n} goes, every one paid (ticket {t['ticket']})", n >= 1 and cash == n * t["ticket"], (n, cash))
                g = s.dbg(f"wpguest {k}")
                if not check(f"{name}: a guest's go was logged", g):
                    continue
                check(f"{name}: a guest goes all the way", all(p in g["phases"] for p in order[k]), g["phases"])
                top = {"snowman_yard": .9, "curling": 1.3, "snow_globe": 3.5, "yeti_toss": 10}[k]
                check(f"{name}: ...up to {g['top']:.1f} high, no jumps (longest step {g['big']:.2f})", g["big"] < .95 and g["top"] > top, g["poses"])
                check(f"{name}: ...never in a block", not g["walls"], g["walls"])
                e, ent = g["end"], pt(th, t["enter"][0] + .5, 1, t["enter"][1] + .5)
                check(f"{name}: ...and ends on the entrance square", math.dist((e["x"], e["y"], e["z"]), ent) < .3, (e, ent))
                q = st(k)
                if k == "snowman_yard":
                    check(f"{name}: guests' snowmen stand finished", sum(v == 3 for v in q["small"]) >= 2 and not q["men"], q)
                if k == "curling":
                    check(f"{name}: teapots slid, bumped and were judged", q["slid"] >= 3 and q["ends"] >= 1, (q["slid"], q["bumps"], q["ends"], q["scores"]))
                    b = W.CURL["box"]
                    check(f"{name}: ...and stayed on the ice", all(1 < p[0] < b[1] and b[2] < p[1] < b[3] for p in q["pots"]), [p[:3] for p in q["pots"]])
                if k == "snow_globe":
                    check(f"{name}: it was shaken for them", q["shakes"] >= 1, q["shakes"])
                if k == "yeti_toss":
                    check(f"{name}: Socks threw them", q["trips"] >= 1, (q["trips"], q["tops"]))
            if {"snow_globe", "yeti_toss"} & set(placed):
                hats = [b - a for h in s.js("Object.values(S.hat)") for a, b in h]
                check("2 snow on their heads after the globe and the yeti, about ten seconds each time", len(hats) >= 3 and max(hats) >= 170 and max(hats) <= 235, (hats, s.js("S.hatErr ?? ''")))
            s.dbg("fast 1")
            s.dbg("wintershut")
            check("2 the guests go home and nobody is stuck", s.until(lambda: s.dump()["guests"]["n"] == 0, 240, every=3), s.dbg("where"))

        s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
        men = []
        # ------------------------------------------------------------------ 3. the player
        if "snowman_yard" in placed and PARTS & {3, 4}:
            th, name = placed["snowman_yard"], "3 Build-a-Snowman Yard"
            mob = {m[1]: m[6] for m in mobs_of(th)}
            go(pt(th, 7.5, 1, 4.6))
            tap(mob["c4"])
            check(f"{name}: the heart does nothing before he is built", st("snowman_yard")["work"] == [0] * 5 and not st("snowman_yard")["men"])
            for n in (1, 2, 3):
                tap(mob["work"])
                got = st("snowman_yard")["work"][0]
                check(f"{name}: tap {n} on the snow heap: {n} ball(s) of snow", got == n, got)
            for c, n in (("c0", 2), ("c1", 3), ("c3", 4)):
                for _ in range(n):
                    tap(mob[c])
            w = st("snowman_yard")["work"]
            check(f"{name}: the stumps change his hat, nose and arms", w == [3, 2, 3, 0, 4], w)
            look(th, 0, -22)
            tap(mob["work"])
            w2 = st("snowman_yard")["work"]
            check(f"{name}: tapping his own top (looking at it) changes something there", w2 != w, w2)
            tap(mob["c4"])
            q = st("snowman_yard")
            m = q["men"][0] if q["men"] else [0] * 6
            check(f"{name}: the heart wakes him up, dressed as he was (and he finds the scarf himself)", len(q["men"]) == 1 and m[1] == w2[1] and m[2] == w2[2] and m[3] >= 1 and m[4] == w2[4] and q["party"] > 0, q)
            s.wait(4.5)
            e = next(x for x in mobs_of(th) if x[1] == f"man{m[0]}")
            props = s.js(f"((e) => ['stage','hat','nose','scarf','arms','mood'].map(k => e.getProperty('park:' + k)))(E('{e[6]}'))")
            check(f"{name}: ...he hops to his place and dances", math.dist(e[2:5], pt(th, *W.YARD["men"][m[0]])) < .1 and props == [3, *m[1:5], 2], (e[2:5], props))
            tap(e[6])
            words = s.js(f"E('{e[6]}').nameTag")
            check(f"{name}: ...and says something when you tap him", len(words) > 5, words)
            for i in range(6):
                for _ in range(3):
                    tap(mob["work"])
                tap(mob["c0"])
                tap(mob["c4"])
                s.wait(.3)
            q = st("snowman_yard")
            men = q["men"]
            check(f"{name}: the seventh takes the oldest one's place", len(men) == 6 and men[-1][0] == m[0] and len({x[0] for x in men}) == 6, [x[0] for x in men])
            s.wait(14)
            mobs_ok("snowman_yard", th, f"{name}: ...six stand there", [x[0] for x in men])

        if 3 in PARTS and "curling" in placed:
            th, name = placed["curling"], "3 Human Curling"
            C = W.CURL
            front = lambda p: abs(p[1] - FLOOR) < .6

            def slide(yaw, pitch, i=3):
                s.until(lambda: not st("curling")["on"] and all(p[2] == "home" for p in st("curling")["pots"]), 40)
                x, z = C["rack"][i]
                go(pt(th, x, 1, C["front"]))
                n = len(st("curling")["scores"])
                hurt_reset(s)
                tap(st("curling")["pots"][i][6])
                on = riding() == IDS["pot"]
                look(th, yaw, pitch)
                s.until(lambda: st("curling")["pots"][i][2] == "slide", 25, every=.2)
                return on, n
            on, n = slide(-90, 5)
            check(f"{name}: tapping a teapot sits you in it, and it goes to the red line and slides", on and st("curling")["pots"][3][2] == "slide", st("curling")["pots"][3])
            s.wait(1.5)
            q = st("curling")
            pot = q["pots"][3]
            check(f"{name}: the penguins sweep in front of it", all(k[2] == 1 and k[0] > pot[0] - .5 for k in q["sweep"]), (q["sweep"], pot[:2]))
            s.until(lambda: st("curling")["pots"][3][2] in ("rest", "home"), 15, every=.3)
            q, p = st("curling"), here()
            check(f"{name}: aimed straight and level you stop near the middle", q["scores"] and q["scores"][-1][3] == 1 and q["scores"][-1][2] < 1.2, q["scores"][-1:])
            check(f"{name}: ...and you were in it all the way", math.dist(p, pt(th, q["pots"][3][0], 1.3, q["pots"][3][1])) < .8, (p, q["pots"][3][:2]))
            s.until(lambda: not riding(), 10, every=.3)
            s.wait(.5)
            check(f"{name}: at the end you stand on the walk in front, unhurt", not riding() and hurt(s) == 0 and math.dist(here(), pt(th, q['pots'][3][0], 1, C['front'])) < .8, (here(), hurt(s)))
            ends = {}
            for what, yaw, pitch in (("left", -102, 5), ("right", -78, 5), ("up", -90, -25), ("down", -90, 25)):
                slide(yaw, pitch)
                s.until(lambda: st("curling")["pots"][3][2] in ("rest", "back", "home"), 20, every=.2)
                ends[what] = st("curling")["pots"][3][:2] + st("curling")["scores"][-1][2:3]
                s.until(lambda: not riding(), 12, every=.3)
            check(f"{name}: looking left and right aims it", ends["left"][1] < ends["right"][1] - 1.5, ends)
            check(f"{name}: looking up is more push, down is less", ends["up"][0] > ends["down"][0] + 6, ends)
            slide(-90, 5)
            s.wait(1)
            get_off()
            s.wait(.5)
            check(f"{name}: getting off while it slides", not riding(), riding())
            lands(name)
            back = s.until(lambda: (lambda q: not q["on"] and all(p[2] == "home" for p in q["pots"]))(st("curling")), 30)
            check(f"{name}: ...the empty teapot comes home", back, st("curling")["pots"][3])
            s.wait(3)
            mobs_ok("curling", th, name)

        if 3 in PARTS and "snow_globe" in placed:
            th, name = placed["snow_globe"], "3 Shake-Me Snow Globe"
            bx = [round(v - .5) for v in pt(th, 4.5, 1, .5)]
            go(pt(th, 4.5, 1, -1.2))
            hurt_reset(s)
            tops = []
            for i in range(3):
                s.js(f"tap(P.Tester, {bx[0]}, {bx[1]}, {bx[2]}, 'North')")
                s.wait(.8)
                tops.append(st("snow_globe")["wild"])
            check(f"{name}: three taps on its foot, wilder and wilder", tops == [1, 2, 3], tops)
            H = s.until(lambda: (lambda q: q["H"] if q["H"] > 5.5 else None)(st("snow_globe")), 15, every=.3)
            check(f"{name}: ...the snow flies high", H, st("snow_globe"))
            s.until(lambda: st("snow_globe")["H"] == 0, 40)
            vill = next(m[6] for m in mobs_of(th) if m[1] == "0")
            for early in (False, True):
                go(pt(th, 6.5, 3, 3.3))
                hurt_reset(s)
                y0 = here()[1]
                tap(vill)
                tap(vill)
                check(f"{name}: inside, you float up", s.until(lambda: here()[1] > y0 + 2.2, 12, every=.2), (y0, here(), st("snow_globe")["on"]))
                a = here()
                s.wait(1.5)
                b = here()
                check(f"{name}: ...and turn round the village", math.dist((a[0], a[2]), (b[0], b[2])) > .4, (a, b))
                if early:
                    get_off()
                    s.wait(.4)
                    check(f"{name}: getting off up there: you float down (Slow Falling)", not riding() and s.js("P.Tester.getEffect('slow_falling') ? 1 : 0") == 1, riding())
                    s.wait(1)
                    check(f"{name}: ...and are left alone", not riding(), riding())
                s.until(lambda: not riding() and st("snow_globe")["H"] == 0, 30, every=.3)
                lands(name)
                p, c = here(), pt(th, *W.GLOBE["mid"])
                check(f"{name}: ...on the floor inside", -.1 < p[1] - c[1] < 2.1 and math.dist((p[0], p[2]), (c[0], c[2])) < 5     # (the glass has a ledge low down)
                      , (p, c))
            s.wait(3)
            mobs_ok("snow_globe", th, name)

        if 3 in PARTS and "yeti_toss" in placed:
            th, name = placed["yeti_toss"], "3 Yeti Toss"
            T = W.TOSS
            for what, pitch in (("up", -60), ("down", 60), ("off", -60)):
                s.until(lambda: not st("yeti_toss")["go"], 60)
                go(pt(th, *T["hop"]))
                s.wait(1.6)
                hurt_reset(s)
                tap(st("yeti_toss")["mobs"][4])
                ok = riding() == IDS["seat"]
                look(th, 0, pitch)
                n = st("yeti_toss")["trips"]
                s.until(lambda: st("yeti_toss")["go"], 10, every=.2)
                if what != "off":
                    s.until(lambda: st("yeti_toss")["trips"] > n, 70, every=.4)
                    s.wait(.6)
                    q = st("yeti_toss")
                    i = 2 if what == "up" else 0
                    want = [T["UP"][i], T["UP"][i], T["OVER"][i], T["BACK"]]
                    check(f"{name}: looking {what}: throws {want} high, the last two over his head", ok and q["tops"] == want, q["tops"])
                    head = s.dbg(f"wptoss {th['id']} 0 0")
                    rows = []
                    for a in range(0, head["n"], 40):
                        rows += s.dbg(f"wptoss {th['id']} {a} 40")["rows"]
                    step = max(math.dist(a[1:3], b[1:3]) for a, b in zip(rows, rows[1:]))
                    sx, sy, sz, _ = T["seats"][4]
                    # (a place read back is this tick's or one of the two before)
                    off = max(min(math.dist((r[3], r[4] + .12, r[5]), (T["at"][0] + sx, rows[max(0, i - b)][1] + sy, rows[max(0, i - b)][2] + sz)) for b in (0, 1, 2)) for i, r in enumerate(rows[3:-2], 3))
                    behind = max(r[2] for r in rows)
                    check(f"{name}: ...{head['n']} ticks, no jumps ({step:.2f}), you stay in your place ({off:.2f}), caught behind his back (z {behind:.1f})",
                          step < .95 and off < .75 and behind > T["at"][2] + 3, (step, off, behind))
                    check(f"{name}: ...you get out in front of him, unhurt", not riding() and hurt(s) == 0 and math.dist(here(), pt(th, *T["platform"])) < .8, (here(), hurt(s)))
                    continue
                s.until(lambda: st("yeti_toss")["y"] > 20, 20, every=.1)
                high = here()[1] - th["y"]
                get_off()
                s.wait(.4)
                check(f"{name}: getting off {high:.1f} high: you float down (Slow Falling)", high > 15 and not riding() and s.js("P.Tester.getEffect('slow_falling') ? 1 : 0") == 1, riding())
                lands(name)
                s.until(lambda: not st("yeti_toss")["go"], 60)
                s.wait(3)
                mobs_ok("yeti_toss", th, name)

        # ------------------------------------------------------------------ 4. restart, pack up
        if 4 in PARTS and placed:
            before = things()
            s.restart()
            s.dbg("raid off")
            s.cmd("gamerule domobspawning false")
            s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
            s.wait(12)
            after = things()
            check("4 after a restart the rides are remembered", all(i in after for i in before))
            if "snowman_yard" in placed:
                q = st("snowman_yard")
                check("4 ...and so are the six snowmen, hats and all", q["men"] == men and len(men) == 6, (q["men"], men))
                m = men[0]
                e = next((x for x in mobs_of(placed["snowman_yard"]) if x[1] == f"man{m[0]}"), None)
                props = e and s.js(f"((e) => ['stage','hat','nose','scarf','arms','mood'].map(k => e.getProperty('park:' + k)))(E('{e[6]}'))")
                check("4 ...they still wear what they wore", props == [3, *m[1:5], 1], (props, m))
            for k, th in placed.items():
                mobs_ok(k, th, f"4 {THING[k]['name']} after the restart", [x[0] for x in men] if k == "snowman_yard" else ())
            hurt_watch(s)
            s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
            for k, th in placed.items():
                name = f"4 {THING[k]['name']}"
                if k in ("yeti_toss", "snow_globe", "curling"):
                    hurt_reset(s)
                    if k == "yeti_toss":
                        go(pt(th, *W.TOSS["hop"]))
                        tap(st(k)["mobs"][4])
                        look(th, 0, -60)
                        s.until(lambda: st(k)["y"] > 18, 25, every=.1)
                    elif k == "curling":
                        go(pt(th, *[W.CURL["rack"][3][0], 1, W.CURL["front"]]))
                        tap(st(k)["pots"][3][6])
                        s.until(lambda: st(k)["pots"][3][2] == "slide", 25, every=.2)
                    else:
                        go(pt(th, 6.5, 3, 3.3))
                        vill = next(m[6] for m in mobs_of(th) if m[1] == "0")
                        tap(vill)
                        tap(vill)
                        s.until(lambda: here()[1] > FLOOR + 4, 12, every=.2)
                    was, high = riding(), here()[1] - th["y"]
                    gone(th, THING[k], f"{name}: packed up while you are on it, {high:.1f} high")
                    check(f"{name}: ...you were on it", was != "", was)
                    lands(name)
                else:
                    gone(th, THING[k], name)
        # (the Lodge gives a Tumble Tube Hill: that is winter_hills', not in this private copy)
        errors = [e for e in s.park_errors() if "park:kit_tube_hill" not in str(e)]
        check("no content-log errors", not errors, errors[:6] if errors else "")
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)} of {len(results)} passed" + ("; FAILED: " + "; ".join(bad) if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
