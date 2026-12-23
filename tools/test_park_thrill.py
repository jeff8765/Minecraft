"""Water Park tests: the big moving rides (tools/park/things/thrill.py, scripts/brains/thrill.js). A flat world, one
simulated player, a private copy of the add-on (made fresh each time in _work/park_thrill).

    python tools/test_park_thrill.py [rides] [parts]
        rides   e.g. pirate_ship,drop_tower   (all six if left out; "all" too; more than four go in groups)
        parts   e.g. 1,3                      (all if left out)

    1  each ride is built in all four turns, one after the other: every block of its plan, its mobs once and in place;
       then packed up: no block or mob is left and the ground is back
    2  the rides stand together, each turned another way, and guests come: they ride, pay THING[key]["ticket"], and end
       on the entrance square; the moving parts really move (read tick by tick against the sums in Python)
    3  the player rides each to the end, and once more getting off early (up high where the ride goes high): unhurt
    5  a player sits down where a guest sits (the guest finds another place); a ride is packed up while it is moving, with
       guests and the player on it: the player is unhurt, nobody is left in the air (done before part 4; ship, tower,
       octopus and boats)
    4  a restart: nothing is doubled, everything is back at the bottom; then all are packed up; no content-log errors
"""
import math
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park.things import coasters as CO  # noqa: E402
from park.things import thrill as T  # noqa: E402
from park import thrill_models as M  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_thrill"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
RIDES = list(T.THING) if not args or args[0] == "all" else args[0].split(",")
PARTS = {int(p) for p in args[1].split(",")} if len(args) > 1 else {1, 2, 3, 4, 5}
THING, IDS = T.THING, T.IDS
# a place for each turn (the entrance square), far enough apart for the biggest rides
SPOTS = {0: (25, 8), 1: (-10, 12), 2: (-4, -8), 3: (14, -20)}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def at(th, x, y, z):
    dx, dz = turn(x, z, th["f"])
    return (th["x"] + dx, th["y"] + y, th["z"] + dz)


def pt(th, x, y, z):
    dx, dz = turn(x - 0.5, z - 0.5, th["f"])
    return (th["x"] + 0.5 + dx, th["y"] + y, th["z"] + 0.5 + dz)


def yaw_of(th, yaw):
    return ((yaw + th["f"] * 90 + 540) % 360) - 180


def ang(a, b):
    return abs(((a - b + 540) % 360) - 180)


def world_box(th, x0, y0, z0, x1, y1, z1):
    a, b = at(th, x0, y0, z0), at(th, x1, y1, z1)
    return (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]), max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))


def plan_counts(t):
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        bid = spec if isinstance(spec, str) else spec["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = bid
    out = {}
    for bid in cells.values():
        if bid != "minecraft:air":
            out[bid] = out.get(bid, 0) + 1
    return out


def paged(s, cmd, field, extra=""):
    """A debug answer whose list `field` is read 40 at a time (a console line can't hold it all)."""
    head = s.dbg(f"{cmd} 0 0 {extra}".strip())
    if not head:
        return None
    rows = []
    for i in range(0, head["n"], 40):
        rows += s.dbg(f"{cmd} {i} 40 {extra}".strip())[field]
    head[field] = rows
    return head


def hurt_watch(s):
    s.js("(S.hurt = 0, mc.world.afterEvents.entityHurt.subscribe((e) => { if (e.hurtEntity.typeId === 'minecraft:player') S.hurt += e.damage }), 1)")


def hurt_reset(s):
    s.js("(S.hurt = 0, 1)")


def hurt(s):
    return s.js("S.hurt")


def want_mobs(key):
    """{mob id: how many} a resting ride has, and [(id, own place, own yaw)] of those that must be exactly there."""
    if key in T.GO:
        rows, _ = T.motion(key)
        at = [(T.GO[key]["mob"], T.mob_at(key, rows[0]), 0)]
        at += [(IDS["seat"], M.seat_at(key, rows[0], i)[:3], M.seat_at(key, rows[0], i)[3]) for i in range(len(T.SEATS[key]))]
        if key == "pirate_ship":
            at.append((IDS["frame"], T.FRAME_AT, 0))
        return at
    if key == "bumper_boats":
        return [(IDS["boat"], None, None)] * T.BUMPER["boats"]
    if key == "volcano_slide":
        return [(IDS["chute"], T.VOLCANO_TRACK["origin"], 0)]
    fr = T.sky_ride()["frames"][0]
    return [(IDS[k], T.SKY_TRACK["origin"], 0) for k in ("sky_a", "sky_b")] + [(CO.IDS["car"], f[:3], f[3]) for f in fr]


def main(rides):
    subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,slides,coasters,thrill",
                    "--addon", str(ADDON)], check=True, stdout=subprocess.DEVNULL)
    with ParkServer("server_mountain", port=19380, addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        # (the Check-In Station first: a world with a park in it is not flattened when the first player comes)
        s.dbg(f"place checkin1 0 {GROUND} 4 0")
        s.wait(3)
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(4)
        hurt_watch(s)
        s.dbg("raid off")
        s.dbg("open off")

        def things():
            return {t["id"]: t for t in s.dump()["state"]["things"]}

        check("0 the Check-In Station stands", any(t["key"] == "checkin1" and t["built"] for t in things().values()))

        def build(key, f):
            x, z = SPOTS[f]
            ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            th = ans
            if isinstance(ans, int):
                th = s.until(lambda: (lambda t: t if t and t["built"] else None)(things().get(ans)), 60)
            ok = isinstance(th, dict)
            check(f"the {THING[key]['name']} (turn {f}) is built", ok, "" if ok else th)
            return th if ok else None

        def histogram(th, t):
            """Counts the blocks in the ride's box, a slice at a time (a big box in one go would hang the server)."""
            out = {}
            for y0, y1 in [(-3, 3)] + [(y, min(y + 6, t["high"])) for y in range(4, t["high"] + 1, 7)]:
                a = world_box(th, 0, y0, 0, t["size"][0] - 1, y1, t["size"][1] - 1)
                got = s.js(f"(() => {{ const h = {{}}; const R = (a, b) => [...Array(b - a + 1).keys()].map((i) => i + a); "
                           f"for (const x of R({a[0]}, {a[3]})) for (const y of R({a[1]}, {a[4]})) for (const z of R({a[2]}, {a[5]})) "
                           f"{{ const t = block(x, y, z); h[t] = (h[t] || 0) + 1 }} return h }})()", timeout=60)
                for k, n in got.items():
                    out[k] = out.get(k, 0) + n
            return out

        def mobs_of(th):
            return s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, ...v3(e.location), r3(e.getRotation().y)])")

        def mobs_ok(key, th, name):
            mobs = mobs_of(th)
            want = want_mobs(key)
            left = list(mobs)
            bad = []
            for mid, at, yaw in want:
                p = at and pt(th, *at)
                m = next((m for m in left if m[0] == mid and (p is None or (math.dist(m[1:4], p) < 0.06 and ang(m[4], yaw_of(th, yaw)) < 1.5))), None)
                left.remove(m) if m else bad.append((mid, p))
            if key == "bumper_boats":
                bad += [m for m in mobs if not in_pool(th, m[1:4])]
            check(f"{name}: its {len(want)} mobs are there once, in their places", not bad and not left, (bad[:3], left[:3]) if bad or left else "")

        def in_pool(th, p):
            c = pt(th, 8.5, 0, 8.0)
            half = (6.6, 4.1) if th["f"] % 2 == 0 else (4.1, 6.6)
            return abs(p[0] - c[0]) <= half[0] + .07 and abs(p[2] - c[2]) <= half[1] + .07

        def gone(th, t, name):
            say = s.dbg(f"packup {th['id']}")
            ok = s.until(lambda: th["id"] not in things(), 60)
            check(f"{name}: packed up", say is None and ok, say or "")
            w, d = t["size"]
            left = 0
            for y0 in range(1, t["high"] + 1, 8):
                left += s.js("notAir({}, {}, {}, {}, {}, {})".format(*world_box(th, 0, y0, 0, w - 1, min(y0 + 7, t["high"]), d - 1)), timeout=60)
            g = world_box(th, 0, 0, 0, w - 1, 0, d - 1)
            grass = s.js("countBlocks('minecraft:grass_block', {}, {}, {}, {}, {}, {})".format(*g), timeout=60)
            u = world_box(th, 0, -2, 0, w - 1, -1, d - 1)
            dirt = s.js("countBlocks('minecraft:dirt', {}, {}, {}, {}, {}, {})".format(*u), timeout=60)
            check(f"{name}: ...no block is left, the ground is back", left == 0 and grass == w * d and dirt == 2 * w * d, (left, grass, w * d, dirt))
            s.wait(1)
            mobs = s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).length")
            check(f"{name}: ...no mob is left", mobs == 0, mobs)

        def riding():
            return s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")

        def go(p):
            s.js(f"(P.Tester.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}), 1)")

        def get_off():
            s.js("(P.Tester.isSneaking = true, 1)")
            s.wait(0.3)
            how = "sneak"
            if riding():        # (a simulated player's sneak does not get it off: do what the game does)
                how = "eject"
                s.js("(P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")
            s.js("(P.Tester.isSneaking = false, 1)")
            return how

        def tap(eid):
            s.js(f"(P.Tester.interactWithEntity(E('{eid}')), 1)")

        def on_ground():
            return s.until(lambda: s.js("P.Tester.isOnGround || P.Tester.isInWater ? 1 : 0") == 1, 30, every=0.5)

        # ------------------------------------------------------------------ 1. four turns, built and packed up
        if 1 in PARTS:
            for key in rides:
                t = THING[key]
                want = plan_counts(t)
                for f in range(4):
                    th = build(key, f)
                    if not th:
                        continue
                    name = f"1 {t['name']} (turn {f})"
                    have = histogram(th, t)
                    bad = {b: (n, have.get(b, 0)) for b, n in want.items() if have.get(b, 0) != n and b != "minecraft:dirt"}
                    check(f"{name}: every block of its plan is there", not bad, bad or sum(want.values()))
                    s.wait(4)
                    mobs_ok(key, th, name)
                    gone(th, t, name)

        # ------------------------------------------------------------------ the rides stand together
        placed = {}
        if PARTS & {2, 3, 4, 5}:
            for i, key in enumerate(rides):
                th = build(key, (i + 1) % 4 if len(rides) > 1 else 3)
                if th:
                    placed[key] = th
            s.wait(4)

        # ------------------------------------------------------------------ 2. guests
        if 2 in PARTS and placed:
            s.dbg("open on")
            s.dbg("fast 6")
            money0 = s.dump()["state"]["money"]
            log_cmd = {k: "coasterguest" if k == "sky_coaster" else "guestlog" if k == "volcano_slide" else "thrillguest" for k in placed}

            def done():
                ths = things()
                return all(ths[t["id"]].get("n", 0) >= 1 and s.dbg(f"{log_cmd[k]} {k} 0 0") for k, t in placed.items())
            check("2 guests have a go on every ride and come back from it", s.until(done, 300, every=5))
            ths = things()
            for k, th in placed.items():
                name = f"2 {THING[k]['name']} (turn {th['f']})"
                t = ths[th["id"]]
                n, cash = t.get("n", 0), t.get("cash", 0)
                check(f"{name}: every go is paid for (ticket ${THING[k]['ticket']})", n >= 1 and cash >= n * THING[k]["ticket"] and cash % THING[k]["ticket"] == 0, (n, cash))
                g = paged(s, f"{log_cmd[k]} {k}", "samples")
                if not g:
                    check(f"{name}: a guest's go was logged", False)
                    continue
                S = g["samples"]
                steps = max(math.dist(a[1:4], b[1:4]) for a, b in zip(S, S[1:]))
                order = {"volcano_slide": ["up", "top", "board", "slide", "splash", "out", "home"], "sky_coaster": ["queue", "board", "seated", "off", "home"],
                         "bumper_boats": ["queue", "call", "hop", "ride", "back", "off", "home"]}.get(k, ["queue", "board", "seated", "off", "home"])
                check(f"{name}: a guest goes all the way: {' > '.join(order)}", all(p in g["phases"] for p in order), g["phases"])
                rode = [r for r in S if r[4] in ("ride", "slide")]
                ys = [r[2] - th["y"] for r in rode] or [0]
                top = {"pirate_ship": 5.0, "drop_tower": 20.0, "octopus_ride": 5.5, "volcano_slide": 12.5, "sky_coaster": 26.0, "bumper_boats": 0.9}[k]
                check(f"{name}: ...riding up to {max(ys):.1f} high, no jumps (longest step {steps:.2f})", rode and max(ys) > top and steps < 0.95, (len(rode), top))
                ent = pt(th, THING[k]["enter"][0] + .5, 1, THING[k]["enter"][1] + .5)
                check(f"{name}: ...and ends on the entrance square", math.dist(S[-1][1:4], ent) < 0.3, "" if math.dist(S[-1][1:4], ent) < .3 else (S[-1], ent))
                moving(s, k, th, name)
            check("2 the park earns dollars", s.dump()["state"]["money"] > money0)
            s.dbg("fast 1")
            s.dbg("open off")

        # ------------------------------------------------------------------ 3. the player
        if 3 in PARTS and placed:
            s.dbg("open off")
            s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
            s.until(lambda: s.dump()["guests"]["n"] == 0, 240, every=3)
            for k, th in placed.items():
                name = f"3 {THING[k]['name']}"
                state = lambda: s.dbg(f"{'coaster' if k == 'sky_coaster' else 'thrill'} {th['id']}")
                if k in T.GO:
                    s.until(lambda: not state()["running"], 60)
                    rows, _ = T.motion(k)
                    seat = 0 if k != "octopus_ride" else 13
                    plat = pt(th, *T.GO[k]["platform"])
                    go((plat[0], plat[1] + .02, plat[2]))
                    s.wait(.5)
                    hurt_reset(s)
                    p = M.seat_at(k, rows[0], seat)
                    if k == "octopus_ride":                       # (walk up to it: a tap reaches only a few blocks)
                        go(pt(th, *T.SEATS[k][seat][-1]))
                        s.wait(.5)
                    tap(state()["mobs"][seat])
                    check(f"{name}: tapping a seat sits you in it", s.until(lambda: riding() == IDS["seat"], 5, every=.2), riding())
                    check(f"{name}: ...it starts a moment later", s.until(lambda: state()["running"], 10, every=.25))
                    s.until(lambda: not state()["running"], len(rows) / 20 + 20, every=.5)
                    s.wait(.7)
                    pl = s.js("v3(P.Tester.location)")
                    L = paged(s, f"thrilllog {k}", "rows", extra="Tester")
                    P = L["rows"] if L else []
                    off = follow(k, th, rows, P, seat)
                    check(f"{name}: ...you ride it to the end, always in your moving seat", len(P) >= len(rows) - 3 and off < 0.7,
                          (len(P), len(rows), round(off, 3)))
                    check(f"{name}: ...and are put in front of it, unhurt", not riding() and math.dist(pl, plat) < .8 and hurt(s) == 0, (pl, hurt(s)))
                    # again, and off in the middle
                    s.wait(2)
                    high_k = max(range(len(rows)), key=lambda q: M.seat_at(k, rows[q], seat)[1])
                    if k == "octopus_ride":
                        go(pt(th, *T.SEATS[k][seat][-1]))
                        s.wait(.5)
                    trip = state()["trip"]
                    tap(state()["mobs"][seat])
                    s.until(lambda: riding() == IDS["seat"], 5, every=.2)
                    s.until(lambda: (lambda q: q["trip"] > trip and q["running"] and q["k"] >= high_k - 8)(state()), high_k / 20 + 14, every=.1)
                    high = s.js("r3(P.Tester.location.y)") - th["y"]
                    was = riding()
                    how = get_off()
                    s.wait(.4)
                    slow = s.js("P.Tester.getEffect('slow_falling') ? 1 : 0")
                    check(f"{name}: getting off in the middle ({how}, from {high:.1f} high)", was == IDS["seat"] and not riding(), (was, riding()))
                    if high > 5:
                        check(f"{name}: ...you float down (Slow Falling)", slow == 1, slow)
                    on_ground()
                    s.wait(1)
                    check(f"{name}: ...and land unhurt", hurt(s) == 0, hurt(s))
                    s.until(lambda: not state()["running"], len(rows) / 20 + 5, every=.5)
                    s.wait(1)
                    mobs_ok(k, th, f"{name}: ...the empty ride comes back")
                elif k == "bumper_boats":
                    st = state()
                    n = min(range(len(st["boats"])), key=lambda i: st["boats"][i][1])
                    go(pt(th, st["boats"][n][0], 1.0, 2.6))
                    s.wait(.5)
                    hurt_reset(s)
                    b = state()["boats"][n]
                    go(pt(th, b[0], 1.1, b[1]))
                    tap(b[4])
                    check(f"{name}: tapping a boat sits you in it", s.until(lambda: riding() == IDS["boat"], 5, every=.2), riding())
                    for own in (0, 90, -90, 180):                # look toward the back, -x, +x, the front
                        s.js(f"look(P.Tester, {yaw_of(th, own)})")
                        s.wait(1.2)
                        a = state()["boats"][n]
                        s.wait(1.6)
                        c = state()["boats"][n]
                        dx, dz = c[0] - a[0], c[1] - a[1]
                        ux, uz = -math.sin(math.radians(own)), math.cos(math.radians(own))
                        lim = {0: a[1] > 11, 90: a[0] < 3, -90: a[0] > 14, 180: a[1] < 5}[own]      # (already at that wall)
                        check(f"{name}: ...looking {['ahead', 'left', 'right', 'back'][[0, 90, -90, 180].index(own)]}, it goes there",
                              dx * ux + dz * uz > .5 or lim, (round(dx, 2), round(dz, 2), a[:2]))
                    get_off()
                    s.wait(2)
                    check(f"{name}: getting off in the middle of the pool, unhurt", not riding() and hurt(s) == 0, (riding(), hurt(s)))
                    st = state()
                    check(f"{name}: ...nobody holds the boat any more", st["boats"][n][3] == "", st["boats"][n])
                elif k == "volcano_slide":
                    b = T.VOLCANO_GO["start"]
                    n = len(T.volcano_track()["pts"])
                    start = pt(th, 13.3, 13.02, 9.5)
                    for early in (False, True):
                        hurt_reset(s)
                        go(start)
                        on = s.until(lambda: riding() == "park:slide_seat", 8, every=.2)
                        check(f"{name}: stepping onto the top sits you on the slide", on, riding())
                        if not early:
                            s.wait(n / 20 + 2)
                            log = s.dbg("slidelog volcano_slide") if n < 60 else None
                            pl = s.js("v3(P.Tester.location)")
                            land = pt(th, *T.volcano_track()["pts"][-1])
                            check(f"{name}: ...and you end up in the pool, unhurt", not riding() and math.dist(pl, land) < 1.3 and hurt(s) == 0, (pl, land, hurt(s), bool(log)))
                            s.wait(2)
                            continue
                        s.wait(2)
                        high = s.js("r3(P.Tester.location.y)") - th["y"]
                        how = get_off()
                        s.wait(1)
                        on_ground()
                        s.wait(1)
                        check(f"{name}: getting off on the way ({how}, from {high:.1f} high), unhurt", not riding() and hurt(s) == 0, (riding(), hurt(s)))
                    puffs = s.until(lambda: state()["puffs"] >= 1, 40, every=2)
                    check(f"{name}: it rumbles and puffs", puffs, state())
                else:
                    s.until(lambda: not state()["running"], 60)
                    R = T.sky_ride()
                    plat = pt(th, *T.SKY_GO["platform"])
                    for early in (False, True):
                        go((plat[0], plat[1] + .02, plat[2]))
                        s.wait(1.6)
                        hurt_reset(s)
                        st = state()
                        tap(st["cars"][1][7])
                        check(f"{name}: tapping a boat at the station sits you in it", s.until(lambda: riding() == CO.IDS["car"], 5, every=.2), riding())
                        want = R["lift"][1] - 8 if early else 1
                        s.until(lambda: (lambda q: q["trip"] > st["trip"] and q["k"] >= want)(state()), 30, every=.2)
                        if not early:
                            s.until(lambda: not state()["running"], len(R["frames"]) / 20 + 15, every=.5)
                            s.wait(.7)
                            pl = s.js("v3(P.Tester.location)")
                            L = paged(s, f"coasterlog {k}", "rows", extra="Tester")
                            P = L["rows"] if L else []
                            hi = max((r[2] for r in P), default=-99) - th["y"]
                            jumps = max((math.dist(a[1:4], c[1:4]) / max(1, c[0] - a[0]) for a, c in zip(P, P[1:])), default=9)
                            check(f"{name}: ...you ride it all the way round, up to {hi:.1f}", len(P) >= len(R["frames"]) - 3 and hi > 25, (len(P), len(R["frames"]), round(jumps, 2)))
                            check(f"{name}: ...and are put on the platform, unhurt", not riding() and math.dist(pl, plat) < .8 and hurt(s) == 0, (pl, plat, hurt(s)))
                            continue
                        high = s.js("r3(P.Tester.location.y)") - th["y"]
                        how = get_off()
                        s.wait(.4)
                        slow = s.js("P.Tester.getEffect('slow_falling') ? 1 : 0")
                        check(f"{name}: getting off near the top ({how}, from {high:.1f} high): you float down", high > 20 and not riding() and slow == 1, (riding(), slow))
                        on_ground()
                        s.wait(1)
                        check(f"{name}: ...and land unhurt", hurt(s) == 0, hurt(s))
                        s.until(lambda: not state()["running"], len(R["frames"]) / 20 + 10, every=.5)
                        s.wait(1.5)
                        mobs_ok(k, th, f"{name}: ...the empty train comes back")

        # ------------------------------------------------------------------ 5. together with guests; packed up while moving
        if 5 in PARTS:
            s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
            s.dbg("open on")
            s.dbg("fast 6")
            for k in [k for k in placed if k in T.GO or k == "bumper_boats"]:
                th = placed[k]
                name = f"5 {THING[k]['name']}"
                state = lambda: s.dbg(f"thrill {th['id']}")
                if k in T.GO:
                    s.until(lambda: not state()["running"], 60)

                    def seated():
                        q = state()
                        return None if q["running"] or q["count"] > 0 and q["count"] < 24 else next((i for i, g in enumerate(q["seats"]) if g == "seated"), None)
                    i = s.until(lambda: (lambda n: None if n is None else n + 1)(seated()), 150, every=.15)
                    check(f"{name}: a guest sits down", i, i)
                    if not i:
                        continue
                    i -= 1
                    go(pt(th, *T.SEATS[k][i][-1]))
                    hurt_reset(s)
                    tap(state()["mobs"][i])
                    s.wait(.7)
                    q = state()
                    check(f"{name}: the player takes the guest's place, the guest finds another one", riding() == IDS["seat"] and q["seats"][i] == 0 and any(q["seats"]), (i, q["seats"]))
                    rows, _ = T.motion(k)
                    hk = max(range(len(rows)), key=lambda n: M.seat_at(k, rows[n], i)[1])
                    s.until(lambda: (lambda q: q["running"] and q["k"] >= hk - 8)(state()), hk / 20 + 30, every=.1)
                else:
                    s.until(lambda: any(b[3] == "ride" for b in state()["boats"]), 150, every=.5)
                    b = next((b for b in state()["boats"] if b[3] == "ride"), None)
                    check(f"{name}: a guest rides", b)
                    if not b:
                        continue
                    hurt_reset(s)
                    go(pt(th, b[0], 1.1, b[1]))
                    tap(b[4])
                    s.wait(.7)
                    q = next(x for x in state()["boats"] if x[4] == b[4])
                    check(f"{name}: the player takes the guest's boat, the guest goes back to the dock", riding() == IDS["boat"] and q[3] == "player", (riding(), q))
                high = s.js("r3(P.Tester.location.y)") - th["y"]
                s.dbg("open off")
                say = s.dbg(f"packup {th['id']}")
                s.until(lambda: th["id"] not in things(), 40)
                on_ground()
                s.wait(1)
                check(f"{name}: packed up while the player is {high:.1f} high on it: off, and unhurt", say is None and not riding() and hurt(s) == 0, (say, riding(), hurt(s)))
                s.wait(6)
                # (only over this ride's own ground and 2 round it: guests high up elsewhere are on the other rides)
                a = world_box(th, -2, 0, -2, THING[k]["size"][0] + 1, 0, THING[k]["size"][1] + 1)
                x0, x1, z0, z1 = min(a[0], a[3]), max(a[0], a[3]) + 1, min(a[2], a[5]), max(a[2], a[5]) + 1
                where = s.dbg("where")
                up = [g for g in where if g[2] > FLOOR + .6 and x0 <= g[1] <= x1 and z0 <= g[3] <= z1]
                left = s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).length")
                check(f"{name}: ...no guest is left in the air, no mob is left", not up and left == 0, (up, left, f"{len(where)} guests in the park"))
                del placed[k]
                s.dbg("open on")
            s.dbg("fast 1")
            s.dbg("open off")

        # ------------------------------------------------------------------ 4. restart, pack up
        if 4 in PARTS and placed:
            s.dbg("open off")
            before = things()
            s.restart()
            s.dbg("raid off")
            s.cmd("gamerule domobspawning false")
            s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
            s.wait(10)
            after = things()
            check("4 after a restart the rides are remembered", all(i in after for i in before), "" if all(i in after for i in before) else (list(before), list(after)))
            for k, th in placed.items():
                mobs_ok(k, th, f"4 {THING[k]['name']} after the restart")
            for k, th in placed.items():
                gone(th, THING[k], f"4 {THING[k]['name']}")
        errors = s.park_errors()
        check("no content-log errors", not errors, errors[:6] if errors else "")


def follow(key, th, rows, P, seat):
    """How far a rider ever was from where the seat should be (blocks). A player sits a little under the bench's top, and
    a place read back is this tick's or one of the two before."""
    worst = 0.0
    for r in P[2:]:
        best = 9.0
        for back in (0, 1, 2):
            x, y, z, _ = M.seat_at(key, rows[max(0, min(r[0] - back, len(rows) - 1))], seat)
            w = pt(th, x, y, z)
            best = min(best, max(math.hypot(r[1] - w[0], r[3] - w[2]), abs(r[2] - w[1]) - .5))
        worst = max(worst, best)
    return worst


def moving(s, k, th, name):
    """The moving parts, read from the game tick by tick (or for the boats: watched for a while)."""
    if k == "bumper_boats":
        a = s.dbg(f"thrill {th['id']}")
        near, out, far = 9.0, 0, 0.0
        seen = [a["boats"]]
        for _ in range(12):
            s.wait(1)
            B = s.dbg(f"thrill {th['id']}")["boats"]
            seen.append(B)
            near = min([near] + [math.dist(p[:2], q[:2]) for i, p in enumerate(B) for q in B[i + 1:]])
            out += sum(not (1.87 <= p[0] <= 15.13 and 3.87 <= p[1] <= 12.13) for p in B)
        far = min(max(math.dist(x[i][:2], a["boats"][i][:2]) for x in seen) for i in range(len(a["boats"])))
        b = s.dbg(f"thrill {th['id']}")
        check(f"{name}: every boat moves (the laziest {far:.1f} blocks) and stays in the pool", far > .3 and out == 0, (round(far, 2), out))
        check(f"{name}: ...they bump ({b['bumps']} times so far) and never run into each other (closest {near:.2f})", b["bumps"] > 0 and near > 2 * M.BOAT_R - .12)
        return
    if k == "volcano_slide":
        return
    if k == "sky_coaster":
        L = paged(s, f"coasterlog {k}", "rows")
        R = T.sky_ride()
        off = max((min(math.dist(r[1:4], pt(th, *R["frames"][max(0, r[0] - d)][0][:3])) for d in (0, 1)) for r in L["rows"]), default=9) if L else 9
        check(f"{name}: the train follows its track on every tick, up and down the big hill", L and off < .06 and len(L["rows"]) >= len(R["frames"]) - 3, (round(off, 3), L and len(L["rows"])))
        return
    L = paged(s, f"thrilllog {k}", "rows")
    rows, _ = T.motion(k)
    if not L or not L["rows"]:
        check(f"{name}: a ride was logged", False)
        return
    worst = 0.0
    turn_off = 0.0
    for r in L["rows"]:
        worst = max(worst, min(math.dist(r[1:4], pt(th, *T.mob_at(k, rows[max(0, r[0] - d)]))) for d in (0, 1, 2)))
        if len(r) > 4:
            turn_off = max(turn_off, min(max((abs((a - b + 540) % 360 - 180) for a, b in zip(r[4:], rows[max(0, r[0] - d)]))) for d in (0, 1, 2)))
    span = {"pirate_ship": lambda: max(r[4] for r in L["rows"]) - min(r[4] for r in L["rows"]),
            "drop_tower": lambda: max(r[2] for r in L["rows"]) - min(r[2] for r in L["rows"]),
            "octopus_ride": lambda: sum(((b[4] - a[4] + 540) % 360) - 180 for a, b in zip(L["rows"], L["rows"][1:]))}[k]()
    want = {"pirate_ship": 100, "drop_tower": 18.5, "octopus_ride": 1750}[k]
    what = {"pirate_ship": "degrees from side to side", "drop_tower": "blocks up and down", "octopus_ride": "degrees round"}[k]
    check(f"{name}: the big model moves as planned on every tick ({span:.0f} {what})",
          worst < .06 and turn_off < .1 and span > want and len(L["rows"]) >= len(rows) - 3, (round(worst, 3), round(turn_off, 3), len(L["rows"]), len(rows)))


if __name__ == "__main__":
    t0 = time.time()
    for i in range(0, len(RIDES), 4):
        main(RIDES[i:i + 4])
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed   ({time.time() - t0:.0f} s)")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    sys.exit(1 if bad else 0)
