"""Water Park tests: the coasters module (tools/park/things/coasters.py, scripts/brains/coasters.js): the Spiral Slide,
the Loop Coaster and the Tall Water Coaster. A flat world, one simulated player, a private copy of the add-on:

    python tools/make_park.py --things starter,slides,coasters --addon _work/park_coasters
    python tools/test_park_coasters.py [parts]        parts: e.g. 1,3 (all if left out)

    1  each thing is built as planned at two turns (every block of its plan, its water), its mobs are there once
       and in place (the track turned with the thing, the cars waiting at the station)
    2  guests: they ride all three and pay; a coaster's ride, read tick by tick: always on along the track, no
       jumps, slow up the lift, fastest on the drop, round the Loop Coaster's flat ring (level, a steady distance
       from its middle, its heading turning 300 degrees or more), then up and down its hill, back at the station; guests sit in
       their seats all the way and end on the entrance square
    3  the player rides each: the Spiral Slide from its top into the pool; a coaster by tapping a car (it goes a
       moment later, comes back, puts you on the platform, unhurt); getting off up high (Slow Falling, unhurt)
    4  packing up the second Loop Coaster and the second Spiral Slide: every block and mob goes, the ground is back
    5  a restart: the things are remembered, nothing is doubled, the cars are back at the station; the Tall Water
       Coaster is packed up after it; no content-log errors
Numbers come from the tables (tools/park/things/coasters.py).
"""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park.things import coasters as CT  # noqa: E402
from park import coasters_models as CM  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_coasters"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PARTS = {int(p) for p in args[0].split(",")} if args else {1, 2, 3, 4, 5}
THING = {t["key"]: t for t in CT.THINGS}
IDS = CT.IDS
results = []

# where each thing goes: its entrance square and its turn
PLACES = {"spiral_slide": (12, 4, 0), "loop_coaster": (-12, 4, 1), "tall_coaster": (-4, 36, 2)}
EXTRA = {"loop_coaster#2": (14, -22, 0), "spiral_slide#2": (26, 24, 3)}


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


def main():
    # (a fresh private copy, so the test runs on the core as it is now)
    __import__("subprocess").run([sys.executable, str(Path(__file__).resolve().parent / "make_park.py"), "--things", "starter,slides,coasters",
                                  "--addon", str(ADDON)], check=True, stdout=__import__("subprocess").DEVNULL)
    with ParkServer("server_animals", port=19470, addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(4)
        hurt_watch(s)
        s.dbg("raid off")       # robbers (scripts/security.js) would take half the dollars: not what is tested here

        def things():
            return {t["id"]: t for t in s.dump()["state"]["things"]}

        def place(key, x, z, f):
            ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            if not isinstance(ans, int):
                return ans
            return s.until(lambda: (lambda t: t if t and t["built"] else None)(things().get(ans)), 60)

        def histogram(th, t):
            x0, y0, z0, x1, y1, z1 = world_box(th, 0, -6, 0, t["size"][0] - 1, t["high"], t["size"][1] - 1)
            y0 = max(y0, -64)
            # (the console refuses "<=": ranges are made without comparisons)
            return s.js(f"(() => {{ const h = {{}}; const R = (a, b) => [...Array(b - a + 1).keys()].map((i) => i + a); "
                        f"for (const x of R({x0}, {x1})) for (const y of R({y0}, {y1})) for (const z of R({z0}, {z1})) "
                        f"{{ const t = block(x, y, z); h[t] = (h[t] || 0) + 1 }} return h }})()", timeout=60)

        def mobs_of(th):
            return s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, ...v3(e.location), r3(e.getRotation().y)])")

        def riding():
            return s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")

        def go(p, yaw=None):
            s.js(f"(P.Tester.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}), 1)")

        def get_off():
            s.js("(P.Tester.isSneaking = true, 1)")
            s.wait(0.4)
            how = "sneak"
            if riding():
                how = "eject"
                s.js("(P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")
                s.wait(0.2)
            s.js("(P.Tester.isSneaking = false, 1)")
            return how

        # ------------------------------------------------------------------ 1. built as planned
        s.dbg(f"place checkin1 0 {GROUND} 4 0")
        s.until(lambda: [t for t in s.dump()["state"]["things"] if t["key"] == "checkin1" and t["built"]], 30)
        s.dbg("open off")
        placed = {}
        for key, (x, z, f) in list(PLACES.items()) + list(EXTRA.items()):
            k = key.split("#")[0]
            th = place(k, x, z, f)
            ok = isinstance(th, dict)
            placed[key] = th if ok else None
            check(f"1 the {THING[k]['name']} (turn {f}) is built", ok, th)
        for key, th in placed.items():
            if not th:
                continue
            k = key.split("#")[0]
            t = THING[k]
            want = plan_counts(t)
            have = histogram(th, t)
            bad = {b: (n, have.get(b, 0)) for b, n in want.items() if have.get(b, 0) != n}
            # (the grass a palm tree's trunk stands on turns to dirt after a while, as grass does in the game)
            g = "minecraft:grass_block"
            if g in bad and 0 < bad[g][0] - bad[g][1] <= sum(1 for b in t["_blocks"] if "_log" in str(b[0]) and b[2] == 1):
                del bad[g]
            check(f"1 {t['name']} (turn {th['f']}): every block of its plan is there", not bad, bad)
            water = want.get("minecraft:water", 0)
            check(f"1 ...its water is all there ({water} blocks)", water > 0 and have.get("minecraft:water", 0) == water)
        s.wait(4)
        for key, th in placed.items():
            if not th:
                continue
            k = key.split("#")[0]
            t = THING[k]
            mobs = mobs_of(th)
            track_id = IDS["spiral_chute"] if k == "spiral_slide" else IDS["loop_track" if k == "loop_coaster" else "tall_track"]
            origin = CT.SPIRAL_CHUTE["origin"] if k == "spiral_slide" else CT.TRACKS[k]["origin"]
            tr = [m for m in mobs if m[0] == track_id]
            o = pt(th, *origin)
            check(f"1 {t['name']} (turn {th['f']}): one track mob, where the plan says, turned with the thing",
                  len(tr) == 1 and math.dist(tr[0][1:4], o) < 0.05 and ang(tr[0][4], yaw_of(th, 0)) < 1, (tr, o))
            if k in CT.GO:
                G = CT.GO[k]
                car = IDS[G["car"]]
                cars = [m for m in mobs if m[0] == car]
                fr0 = CT.ride(k)["frames"][0]
                want_at = [pt(th, *f[:3]) for f in fr0]
                ok = len(cars) == G["cars"] and all(min(math.dist(c[1:4], w) for c in cars) < 0.05 for w in want_at) \
                    and all(ang(c[4], yaw_of(th, fr0[0][3])) < 1 for c in cars)
                check(f"1 ...{G['cars']} car(s) waiting at the station, facing along the track", ok, (cars, want_at))
        th_sp, th_lp, th_tl = (placed.get(k) for k in ("spiral_slide", "loop_coaster", "tall_coaster"))

        # ------------------------------------------------------------------ 2. guests, and a coaster's ride tick by tick
        if 2 in PARTS:
            s.dbg("open on")
            s.dbg("fast 6")
            money0 = s.dump()["state"]["money"]
            keys = ("spiral_slide", "loop_coaster", "tall_coaster")
            ids = {k: placed[k]["id"] for k in keys if placed.get(k)}

            def all_done():
                d = s.dump()
                ths = {t["id"]: t for t in d["state"]["things"]}
                return d if all(ths.get(i, {}).get("n", 0) >= 1 for i in ids.values()) and \
                    s.dbg("coasterguest loop_coaster 0 0") and s.dbg("coasterguest tall_coaster 0 0") and \
                    s.dbg("guestlog spiral_slide 0 0") else None
            d = s.until(all_done, 420, every=5)
            ths = {t["id"]: t for t in (d or s.dump())["state"]["things"]}
            check("2 guests have a go on all three and come back", d, {k: (ths.get(i, {}).get("n"), ths.get(i, {}).get("cash")) for k, i in ids.items()})
            for k, i in ids.items():
                t = ths.get(i, {})
                check(f"2 ...the {THING[k]['name']} is paid for (ticket {THING[k]['ticket']}) and counted",
                      t.get("n", 0) >= 1 and t.get("cash", 0) == THING[k]["ticket"] * t.get("n", 0), (t.get("n"), t.get("cash")))
            check("2 ...the park earns dollars", (d or s.dump())["state"]["money"] > money0)
            # the Spiral Slide's guest
            g = paged(s, "guestlog spiral_slide", "samples")
            if g:
                th = [x for x in placed.values() if x and x["id"] == g["id"]][0]
                ph = g["phases"]
                check("2 Spiral Slide: a guest climbs, slides, splashes, swims out, walks back",
                      all(w in ph for w in ["up", "top", "board", "slide", "splash", "out", "home"]), ph)
                S = g["samples"]
                slid = [r for r in S if r[4] == "slide"]
                laps = sum(math.dist(a[1:4], b[1:4]) for a, b in zip(slid, slid[1:]))
                check("2 ...three times round the tower and down into the pool, in small steps",
                      laps > CT.SP_HELIX * 0.95 and max(math.dist(a[1:4], b[1:4]) for a, b in zip(S, S[1:])) < 0.5,
                      (round(laps, 1), round(CT.SP_HELIX, 1)))
                ent = pt(th, THING["spiral_slide"]["enter"][0] + 0.5, 1, THING["spiral_slide"]["enter"][1] + 0.5)
                check("2 ...and ends on the entrance square", math.dist(S[-1][1:4], ent) < 0.3, (S[-1], ent))
            for k in ("loop_coaster", "tall_coaster"):
                name = THING[k]["name"]
                g = paged(s, f"coasterguest {k}", "samples")
                if not g:
                    check(f"2 a guest's go on the {name} was logged", False)
                    continue
                th = [x for x in placed.values() if x and x["id"] == g["id"]][0]
                ph = g["phases"]
                check(f"2 {name} (turn {th['f']}): a guest queues, gets in, rides, gets out, walks back",
                      all(w in ph for w in ["queue", "board", "seated", "off", "home"]), ph)
                S = g["samples"]
                rode = [r for r in S if r[4] == "ride"]
                top = max(r[2] for r in rode) - th["y"] if rode else 0
                lift_top = max(f[0][1] for f in CT.ride(k)["frames"])
                check("2 ...sitting in the car all the way round (up the lift too), no jumps",
                      rode and top > lift_top - 0.5 and max(math.dist(a[1:4], b[1:4]) for a, b in zip(S, S[1:])) < 0.85,
                      (round(top, 2), lift_top, round(max(math.dist(a[1:4], b[1:4]) for a, b in zip(S, S[1:])), 3)))
                ent = pt(th, THING[k]["enter"][0] + 0.5, 1, THING[k]["enter"][1] + 0.5)
                check("2 ...and ends on the entrance square", math.dist(S[-1][1:4], ent) < 0.3, (S[-1], ent))
                trip_checks(s, k, placed, "2")
            s.dbg("fast 1")
            s.dbg("open off")

        # ------------------------------------------------------------------ 3. the player rides
        if 3 in PARTS:
            s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
            s.dbg("open off")
            # (guests finish their goes and leave first: a test player's tap is not stopped by the brain's
            # "the car is out on the track" check, as a real player's is, so it could get into a car going round)
            s.until(lambda: s.dump()["guests"]["n"] == 0, 240, every=3)
            s.until(lambda: not any(t for t in [s.dbg(f"coaster {placed[k]['id']}") for k in ("loop_coaster", "tall_coaster") if placed.get(k)] if t and t["running"]), 60)
            if th_sp:
                b = CT.SPIRAL_GO["start"]
                start = pt(th_sp, (b[0] + b[1]) / 2, b[4] + 0.32, (b[2] + b[3]) / 2)
                hurt_reset(s)
                go(start)
                on = s.until(lambda: riding() == "park:slide_seat", 8, every=0.2)
                check("3 Spiral Slide: stepping onto the top sits you on the slide", on, riding())
                ticks = len(CT.spiral_track()["pts"])
                s.wait(ticks / 20 + 2)
                log = s.dbg("slidelog spiral_slide")
                pl = s.js("v3(P.Tester.location)")
                land = pt(th_sp, *CT.spiral_track()["pts"][-1])
                if log:
                    S = log["samples"]
                    steps = [math.dist(a[1:4], c[1:4]) for a, c in zip(S[1:], S[2:])]
                    check("3 ...all the way down (three times round), smoothly, never up",
                          log["ok"] is True and len(S) >= ticks - 3 and max(steps) < 0.5 and max(c[2] - a[2] for a, c in zip(S[1:], S[2:])) < 0.06,
                          (log["ok"], len(S), ticks, round(max(steps), 3)))
                feet = s.js(f"block({math.floor(pl[0])}, {math.floor(pl[1])}, {math.floor(pl[2])})")
                check("3 ...and you end up in the pool, unhurt", not riding() and math.dist(pl, land) < 1.2 and feet == "minecraft:water" and hurt(s) == 0,
                      (pl, land, feet, hurt(s)))
                s.wait(2)
            for k, th in (("loop_coaster", th_lp), ("tall_coaster", th_tl)):
                if not th:
                    continue
                name = THING[k]["name"]
                C = CT.GO[k]
                R = CT.ride(k)
                st = s.dbg(f"coaster {th['id']}")
                car = st["cars"][0]
                plat = pt(th, *C["platform"])
                go((plat[0], plat[1] + 0.02, plat[2]))
                s.wait(0.5)
                hurt_reset(s)
                s.js(f"(P.Tester.interactWithEntity(E('{car[7]}')), 1)")
                on = s.until(lambda: riding() == IDS[C["car"]], 5, every=0.2)
                check(f"3 {name}: tapping a car at the station sits you in it", on, riding())
                went = s.until(lambda: s.dbg(f"coaster {th['id']}")["running"], 8, every=0.25)
                check("3 ...it goes a moment later", went)
                s.until(lambda: not s.dbg(f"coaster {th['id']}")["running"], len(R["frames"]) / 20 + 15, every=0.5)
                s.wait(0.6)
                pl = s.js("v3(P.Tester.location)")
                rows = paged(s, f"coasterlog {k}", "rows", extra="Tester")
                hi = max((r[2] for r in rows["rows"]), default=-99) - th["y"] if rows else -99
                lift_top = max(f[0][1] for f in R["frames"])
                check("3 ...you ride it all the way round (up the lift and back)", rows and rows["n"] >= len(R["frames"]) - 3 and hi > lift_top - 1.0,
                      (rows and rows["n"], len(R["frames"]), round(hi, 2), lift_top))
                if rows and rows["rows"]:
                    P = rows["rows"]
                    jumps = max(math.dist(a[1:4], b[1:4]) for a, b in zip(P, P[1:]))
                    check("3 ...smoothly (no jumps)", jumps < 0.85, round(jumps, 3))
                check("3 ...and are put on the platform, unhurt", not riding() and math.dist(pl, plat) < 0.6 and hurt(s) == 0, (pl, plat, hurt(s)))
                # again, and get off at the top of the lift
                s.wait(1.6)
                st = s.dbg(f"coaster {th['id']}")
                hurt_reset(s)
                s.js(f"(P.Tester.interactWithEntity(E('{st['cars'][0][7]}')), 1)")
                on = s.until(lambda: riding() == IDS[C["car"]], 5, every=0.2)
                trip = st["trip"]
                up = s.until(lambda: (lambda q: q["trip"] > trip and q["running"] and q["k"] >= R["lift"][1] - 10)(s.dbg(f"coaster {th['id']}")),
                             R["lift"][1] / 20 + 12, every=0.25)
                check("3 ...in again and up to the top of the lift", on and up, (riding(), s.dbg(f"coaster {th['id']}")))
                high = s.js("r3(P.Tester.location.y)") - th["y"]
                how = get_off()
                s.wait(0.2)
                after = s.js("r3(P.Tester.location.y)") - th["y"]
                s.wait(0.2)
                slow = s.js("P.Tester.getEffect('slow_falling') ? 1 : 0")
                check(f"3 ...getting off at the top ({how}, {high:.1f} up, then {after:.1f}): you are off",
                      not riding(), riding())
                if after > CT.CO["SAFE_FALL"] + 0.5:
                    check("3 ...and float down (Slow Falling)", slow == 1, slow)
                s.until(lambda: s.js("P.Tester.isOnGround ? 1 : 0") == 1, 25, every=0.5)
                s.wait(1)
                check("3 ...and land unhurt", hurt(s) == 0, hurt(s))
                s.until(lambda: not s.dbg(f"coaster {th['id']}")["running"], len(R["frames"]) / 20 + 10, every=0.5)
                st = s.dbg(f"coaster {th['id']}")
                fr0 = R["frames"][0]
                check("3 ...the empty car still comes back to the station and waits",
                      not st["running"] and all(math.dist(c[:3], pt(th, *f[:3])) < 0.05 for c, f in zip(st["cars"], fr0)), st["cars"])

        # ------------------------------------------------------------------ 4. pack up
        if 4 in PARTS:
            for key in ("loop_coaster#2", "spiral_slide#2"):
                th = placed.get(key)
                k = key.split("#")[0]
                if not th:
                    check(f"4 the second {THING[k]['name']} was there to pack up", False)
                    continue
                say = s.dbg(f"packup {th['id']}")
                gone = s.until(lambda: th["id"] not in things(), 40)
                check(f"4 packing up the second {THING[k]['name']}", say is None and gone, say)
                check_gone(s, th, THING[k], "4")

        # ------------------------------------------------------------------ 5. restart
        if 5 in PARTS:
            keep = {k: placed[k] for k in ("spiral_slide", "loop_coaster", "tall_coaster") if placed.get(k)}
            before = things()
            s.restart()
            s.dbg("raid off")
            s.cmd("gamerule domobspawning false")
            s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
            s.wait(10)
            hurt_watch(s)
            after = things()
            check("5 after a restart the three are remembered", all(i in after for i in before), (list(before), list(after)))
            for k, th in keep.items():
                kinds = {}
                for m in mobs_of(th):
                    kinds[m[0]] = kinds.get(m[0], 0) + 1
                if k == "spiral_slide":
                    check("5 Spiral Slide: one chute, no seats", kinds == {IDS["spiral_chute"]: 1}, kinds)
                    continue
                G = CT.GO[k]
                tr = IDS["loop_track" if k == "loop_coaster" else "tall_track"]
                check(f"5 {THING[k]['name']}: one track, {G['cars']} car(s), not doubled", kinds == {tr: 1, IDS[G["car"]]: G["cars"]}, kinds)
                st = s.dbg(f"coaster {th['id']}")
                fr0 = CT.ride(k)["frames"][0]
                check("5 ...the cars are back at the station",
                      st and not st["running"] and all(c and math.dist(c[:3], pt(th, *f[:3])) < 0.05 for c, f in zip(st["cars"], fr0)), st)
            th = keep.get("tall_coaster")
            if th:
                say = s.dbg(f"packup {th['id']}")
                gone = s.until(lambda: th["id"] not in things(), 40)
                check("5 the Tall Water Coaster can be packed up after the restart", say is None and gone, say)
                check_gone(s, th, THING["tall_coaster"], "5")
            errors = s.park_errors()
            check("5 no content-log errors", not errors, errors[:6])

    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


def trip_checks(s, k, placed, part):
    """The front car's last whole ride, tick by tick, against the ride worked out in Python."""
    name = THING[k]["name"]
    L = paged(s, f"coasterlog {k}", "rows")
    if not L or not L["rows"]:
        check(f"{part} {name}: a ride was logged", False)
        return
    th = [x for x in placed.values() if x and x["id"] == L["id"]][0]          # (there are two Loop Coasters)
    name += f" (turn {th['f']})"
    R = CT.ride(k)
    rows = L["rows"]
    frames = R["frames"]
    # (the place read back may be this tick's or the last: whichever fits)
    off = [min(math.dist(r[1:4], pt(th, *frames[min(r[0] - d, len(frames) - 1)][0][:3])) for d in (0, 1)) for r in rows]
    check(f"{part} {name}: the front car follows the planned ride, tick by tick", max(off) < 0.06 and len(rows) >= len(frames) - 3,
          (round(max(off), 3), len(rows), len(frames)))
    pos = [r[1:4] for r in rows]
    steps = [math.dist(a, b) for a, b in zip(pos, pos[1:])]
    check(f"{part} ...no jumps (largest step {max(steps):.2f})", max(steps) < 0.8)
    fwd = []
    P = CT.path(k)
    sv = R["s"]
    check(f"{part} ...always on along the track", all(b >= a - 1e-9 for a, b in zip(sv, sv[1:])))
    a0, a1 = R["lift"]
    lift = [steps[i] for i in range(len(steps)) if a0 + 2 <= rows[i][0] <= a1 - 2]
    want = CT.PHYS[k]["LIFT"] / 20
    # (a place read back is this tick's or the last one's, so single steps wobble: the average must be right)
    mean = sum(lift) / max(1, len(lift))
    check(f"{part} ...slowly up the lift ({want * 20:.1f} blocks/s; measured {mean * 20:.2f})", lift and abs(mean - want) < 0.01 and max(lift) < 2.2 * want)
    fast = max(range(len(steps)), key=lambda i: steps[i])
    check(f"{part} ...fastest just after the drop ({steps[fast] * 20:.1f} blocks/s at tick {rows[fast][0]})",
          rows[fast][0] > a1 and steps[fast] * 20 > 8, (rows[fast][0], a1))
    if R["ring"]:
        r0, r1 = R["ring"]
        inside = [r for r in rows if r0 <= r[0] <= r1]
        ys = [r[2] for r in inside]
        cx, _, cz = pt(th, CT.RING_C[0], 0, CT.RING_C[1])
        dist = [math.hypot(r[1] - cx, r[3] - cz) for r in inside]
        # on a circle the heading turns exactly as far as the boat goes round the middle (this is not upset by a
        # tick whose place was read twice, as the step-to-step heading would be)
        ang = [math.degrees(math.atan2(r[3] - cz, r[1] - cx)) for r in inside]
        span = abs(sum(((a1 - a0 + 540) % 360) - 180 for a0, a1 in zip(ang, ang[1:])))
        check(f"{part} ...round the ring: level (height {min(ys) - th['y']:.2f}..{max(ys) - th['y']:.2f}), "
              f"{min(dist):.2f}..{max(dist):.2f} from its middle, its heading turning {span:.0f} degrees",
              max(ys) - min(ys) < 0.1 and max(abs(d_ - CT.RING_R) for d_ in dist) < 0.08 and span >= 300)
        after = [r for r in rows if r[0] > r1]
        top = max(r[2] for r in after)
        top_k = [r[0] for r in after if r[2] == top][0]
        low = min(r[2] for r in after if r[0] > top_k)
        check(f"{part} ...then up the hill ({top - ys[0]:.1f} above the ring) and down again ({top - low:.1f})",
              top - ys[0] > 4 and top - low > 4.5)
    end = pt(th, *frames[0][0][:3])
    check(f"{part} ...and back at the station", math.dist(rows[-1][1:4], end) < 0.08, (rows[-1], end))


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


def check_gone(s, th, t, part):
    w, d = t["size"]
    x0, y0, z0, x1, y1, z1 = world_box(th, 0, 1, 0, w - 1, t["high"], d - 1)
    left = s.js(f"notAir({x0}, {y0}, {z0}, {x1}, {y1}, {z1})")
    gx0, gy0, gz0, gx1, gy1, gz1 = world_box(th, 0, 0, 0, w - 1, 0, d - 1)
    grass = s.js(f"countBlocks('minecraft:grass_block', {gx0}, {gy0}, {gz0}, {gx1}, {gy1}, {gz1})")
    water = s.js(f"countBlocks('minecraft:water', {gx0}, {max(-64, gy0 - 3)}, {gz0}, {gx1}, {gy1}, {gz1})")
    check(f"{part} ...every block is gone and the ground is back", left == 0 and grass == w * d and water == 0, (left, grass, w * d, water))
    mobs = s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).length")
    check(f"{part} ...and its mobs are gone", mobs == 0, mobs)


if __name__ == "__main__":
    t0 = time.time()
    code = main()
    print(f"({time.time() - t0:.0f} s)")
    sys.exit(code)
