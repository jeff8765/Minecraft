"""Water Park tests: the Lightspeed Water Coaster (tools/park/things/lightspeed.py, scripts/brains/lightspeed.js) and,
with --deep, the Deep Sea Coaster (deepsea.py, brains/deepsea.js) instead. A flat world, one simulated player, a private
copy of the add-on.

    python tools/test_park_lightspeed.py [server-folder] [port] [--deep]

    1  built as planned at two turns (blocks, water, lights), its two track mobs and four rocket boats once, in place
    2  guests ride it and pay; the ride read tick by tick: along the planned line, standing still for the countdown,
       then faster than 19 blocks a second through the tunnel, up the hill, splash, back at the station
    3  the player: tapping a boat, all the way round, put on the platform unhurt; getting off up high: floats down
       --deep: the front boat goes under water for 13 seconds or more, the glass tank keeps its water and leaks nothing, the
       fish swim; the player keeps all their air and, getting off in the tank, is brought back to the platform
    4  the Tall Water Coaster beside it still runs as before; a restart; packing up; no content-log errors
"""
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park.things import coasters as CT, deepsea, lightspeed  # noqa: E402
from park import more_models as MM  # noqa: E402
import test_park_coasters as T  # noqa: E402
from test_park_coasters import check, pt, yaw_of, ang, plan_counts, world_box, paged, hurt, hurt_reset, hurt_watch, check_gone  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEEP = "--deep" in sys.argv
L = deepsea if DEEP else lightspeed
MODULES = "starter,slides,coasters,thrill," + ("more,deepsea" if DEEP else "lightspeed")
ADDON = ROOT / "_work" / ("park_deep" if DEEP else "park_light")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER, PORT = args[0] if args else "server_animals", int(args[1]) if len(args) > 1 else 19470
t, R, G = L.THINGS[0], L.ride(), L.GO
KEY = t["key"]
PLACES = {"A": (-4, 14, 0), "B": (-30, 0, 1)}


def main():
    subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", MODULES, "--addon", str(ADDON)],
                   check=True, stdout=subprocess.DEVNULL)
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(4)
        hurt_watch(s)
        things = lambda: {x["id"]: x for x in s.dump()["state"]["things"]}

        def place(key, x, z, f):
            ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            return s.until(lambda: (lambda q: q if q and q["built"] else None)(things().get(ans)), 90) if isinstance(ans, int) else ans

        def mobs_of(th):
            return s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, ...v3(e.location), r3(e.getRotation().y)])")
        riding = lambda: s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")
        state = lambda th: s.dbg(f"coaster {th['id']}")

        def at_home(th):
            st = state(th)
            return st and not st["running"] and all(c and math.dist(c[:3], pt(th, *f[:3])) < 0.05 for c, f in zip(st["cars"], R["frames"][0]))

        # ---- 1
        place("checkin1", 0, 4, 0)
        s.dbg("open off")
        ths = {}
        for n, (x, z, f) in PLACES.items():
            th = ths[n] = place(KEY, x, z, f)
            if not check(f"1 {n} (turn {f}) is built", isinstance(th, dict), th):
                return 1
            want = plan_counts(t)
            x0, y0, z0, x1, y1, z1 = world_box(th, 0, -6, 0, t["size"][0] - 1, t["high"], t["size"][1] - 1)
            bad = {b: (k, s.js(f"countBlocks('{b}', {x0}, {max(-64, y0)}, {z0}, {x1}, {y1}, {z1})", timeout=60)) for b, k in want.items()}
            bad = {b: v for b, v in bad.items() if v[0] != v[1]}
            check("1 ...every block of its plan is there", not bad, bad)
            s.wait(3)
            mobs = mobs_of(th)
            o = pt(th, *L.TRACK["origin"])
            for k in ("track_a", "track_b"):
                tr = [m for m in mobs if m[0] == L.IDS[k]]
                check(f"1 ...{k}: one, in place, turned with it", len(tr) == 1 and math.dist(tr[0][1:4], o) < 0.05 and ang(tr[0][4], yaw_of(th, 0)) < 1, tr)
            if DEEP:
                fish = [m for m in t["mobs"] if m["id"] == MM.FISH]
                check("1 ...its reef fish", len([m for m in mobs if m[0] == MM.FISH]) == len(fish), len(fish))
                x0, y0, z0, x1, y1, z1 = world_box(th, -3, 1, -3, t["size"][0] + 2, t["high"], t["size"][1] + 2)
                near = s.js(f"countBlocks('minecraft:water', {x0}, {y0}, {z0}, {x1}, {y1}, {z1}) + countBlocks('minecraft:flowing_water', {x0}, {y0}, {z0}, {x1}, {y1}, {z1})", timeout=60)
                tank = sum((b[4] - b[1] + 1) * (b[5] - b[2] + 1) * (b[6] - b[3] + 1) for b in t["_blocks"] if b[0] == "minecraft:water" and b[2] >= 1)
                check("1 ...the tank leaks nothing", near == tank, (near, tank))
            cars = [m for m in mobs if m[0] == L.IDS["car"]]
            check("1 ...four rocket boats at the station", len(cars) == 4 and at_home(th), cars)
        A, B = ths["A"], ths["B"]
        tall = place("tall_coaster", 40, -30, 0)
        check("1 a Tall Water Coaster beside them", isinstance(tall, dict), tall)

        # ---- 2
        s.dbg("open on")
        s.dbg("fast 6")
        got = s.until(lambda: s.dbg(f"coasterguest {KEY} 0 0"), 300, every=4)
        check("2 a guest rides it", got)
        rides = s.until(lambda: s.dbg(f"coasterlog {KEY} 0 0"), 60, every=2)
        g = paged(s, f"coasterguest {KEY}", "samples") if got else None
        if g:
            check("2 ...queues, gets in, rides, gets out, walks back", all(w in g["phases"] for w in ["queue", "board", "seated", "off", "home"]), g["phases"])
            th = [x for x in ths.values() if x["id"] == g["id"]][0]
            ent = pt(th, t["enter"][0] + 0.5, 1, t["enter"][1] + 0.5)
            check("2 ...and ends on the entrance square", math.dist(g["samples"][-1][1:4], ent) < 0.3, (g["samples"][-1], ent))
            q = things()[th["id"]]
            check(f"2 ...it is paid for (${T_TICKET})", q["n"] >= 1 and q["cash"] == T_TICKET * q["n"], (q["n"], q["cash"]))
        log = paged(s, f"coasterlog {KEY}", "rows") if rides else None
        if check("2 a whole ride was logged", log and log["rows"]):
            th = [x for x in ths.values() if x["id"] == log["id"]][0]
            rows, fr = log["rows"], R["frames"]
            off = [min(math.dist(r[1:4], pt(th, *fr[min(max(0, r[0] - d), len(fr) - 1)][0][:3])) for d in (0, 1)) for r in rows]
            check("2 ...along the planned line, tick by tick", max(off) < 0.06 and len(rows) >= len(fr) - 3, (round(max(off), 3), len(rows), len(fr)))
            k0 = R["drop"]
            by = {r[0]: r for r in rows}
            if DEEP:
                wet = [r[0] for r in rows if s_in_tank(th, r)]
                check(f"2 ...under water for {len(wet) / 20:.1f} seconds", len(wet) >= 13 * 20)
                fish = s.dbg(f"visit {th['id']}")["friends"]
                s.wait(3)
                fish2 = s.dbg(f"visit {th['id']}")["friends"]
                check("2 ...the fish swim", all(fish) and all(math.dist(a, b) > 0.5 for a, b in zip(fish, fish2)), (fish, fish2))
            else:
                wait = [by[k][1:4] for k in range(k0 - 60, k0 - 2) if k in by]
                check("2 ...it stands still for the countdown", max(math.dist(a, wait[0]) for a in wait) < 0.02)
                a, b = by[k0 + 22], by[k0 + 26]
                v = math.dist(a[1:4], b[1:4]) / (b[0] - a[0]) * 20
                check(f"2 ...then LIGHTSPEED: {v:.1f} blocks a second", v > 17)
            check("2 ...up the hill and into the sky", max(r[2] for r in rows) - th["y"] > 15, max(r[2] for r in rows) - th["y"])
        s.dbg("fast 1")
        s.dbg("open off")
        s.until(lambda: s.dump()["guests"]["n"] == 0, 200, every=3)

        # ---- 3
        s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
        s.until(lambda: at_home(A), 60)

        def get_in():
            plat = pt(A, *G["platform"])
            s.js(f"(P.Tester.teleport({{x:{plat[0]}, y:{plat[1] + 0.02}, z:{plat[2]}}}), 1)")
            s.wait(1.6)
            hurt_reset(s)
            s.js(f"(P.Tester.interactWithEntity(E('{state(A)['cars'][0][7]}')), 1)")
            return s.until(lambda: riding() == L.IDS["car"], 5, every=0.2), plat
        on, plat = get_in()
        check("3 tapping a rocket boat sits you in it", on, riding())
        check("3 ...it goes a moment later", s.until(lambda: state(A)["running"], 8, every=0.25))
        if DEEP:
            s.until(lambda: state(A)["k"] > R["sea"][3][1] - 25, 60, every=0.3)
            wet = s.js("[P.Tester.isInWater, !!P.Tester.getEffect('water_breathing')]")
            check("3 ...the player is in the water, still in the boat, and can breathe", riding() == L.IDS["car"] and wet == [True, True], (riding(), wet))
        s.until(lambda: not state(A)["running"], len(R["frames"]) / 20 + 15, every=0.5)
        s.wait(0.6)
        pl = s.js("v3(P.Tester.location)")
        log = paged(s, f"coasterlog {KEY}", "rows", extra="Tester")
        hi = max((r[2] for r in log["rows"]), default=-99) - A["y"] if log else -99
        check("3 ...you stay in it all the way, over the top too", log and log["n"] >= len(R["frames"]) - 3 and hi > 14, (log and log["n"], len(R["frames"]), hi))
        check("3 ...and are put on the platform, unhurt", not riding() and math.dist(pl, plat) < 0.6 and hurt(s) == 0, (pl, plat, hurt(s)))
        on, _ = get_in()
        up = s.until(lambda: (lambda q: q["running"] and q["k"] >= R["drop"] + (0 if DEEP else 40))(state(A)), 30, every=0.1)
        s.js("(P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")
        s.wait(0.4)
        check("3 getting off in the sky: you float down", on and up and not riding() and s.js("P.Tester.getEffect('slow_falling') ? 1 : 0") == 1, s.js("v3(P.Tester.location)"))
        s.until(lambda: s.js("P.Tester.isOnGround || P.Tester.isInWater ? 1 : 0") == 1, 30, every=0.5)
        s.wait(1)
        check("3 ...and land unhurt", hurt(s) == 0, hurt(s))
        if DEEP:
            s.until(lambda: at_home(A), 60)
            on, plat = get_in()
            up = s.until(lambda: (lambda q: q["running"] and q["k"] >= R["sea"][3][0] + 80)(state(A)), 40, every=0.1)
            s.js("(P.Tester.setGameMode('Survival'), P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")
            s.wait(0.5)
            check("3 getting off in the tank: you are in the water", on and up and not riding() and s.js("P.Tester.isInWater"), s.js("v3(P.Tester.location)"))
            back = s.until(lambda: math.dist(s.js("v3(P.Tester.location)"), plat) < 1, 10, every=0.5)
            check("3 ...and a few seconds later you stand on the platform again, unhurt", back and hurt(s) == 0, (s.js("v3(P.Tester.location)"), hurt(s)))
        check("3 ...the empty boats come back", s.until(lambda: at_home(A), len(R["frames"]) / 20 + 10))

        # ---- 4
        s.js(f"(P.Tester.interactWithEntity(E('{state(tall)['cars'][0][7]}')), 1)")
        plat = pt(tall, *CT.GO["tall_coaster"]["platform"])
        s.js(f"(P.Tester.teleport({{x:{plat[0]}, y:{plat[1] + 0.02}, z:{plat[2]}}}), 1)")
        s.wait(0.6)
        s.js(f"(P.Tester.interactWithEntity(E('{state(tall)['cars'][0][7]}')), 1)")
        s.until(lambda: state(tall)["running"], 10, every=0.25)
        s.until(lambda: not state(tall)["running"], 60, every=0.5)
        s.wait(0.5)
        T.trip_checks(s, "tall_coaster", {"tall_coaster": tall}, "4")
        say = s.dbg(f"packup {B['id']}")
        gone = s.until(lambda: B["id"] not in things(), 60)
        check("4 the second one is packed up", say is None and gone, say)
        check_gone(s, B, t, "4")
        s.restart()
        s.cmd("gamerule domobspawning false")
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(10)
        kinds = {}
        for m in mobs_of(A):
            kinds[m[0]] = kinds.get(m[0], 0) + 1
        check("4 after a restart: nothing doubled, the boats at the station", {k: n for k, n in kinds.items() if k != MM.FISH} == {L.IDS["track_a"]: 1, L.IDS["track_b"]: 1, L.IDS["car"]: 4} and at_home(A), kinds)
        errors = s.park_errors()
        check("4 no content-log errors", not errors, errors[:6])
    bad = [n for n, ok in T.results if not ok]
    print(f"\n{len(T.results) - len(bad)}/{len(T.results)} checks passed")
    for n in bad:
        print("  FAILED:", n)
    return 1 if bad else 0


def s_in_tank(th, r):
    """Is this logged place of the front boat inside the tank, under the water's top?"""
    dx, dz = T.turn(r[1] - th["x"] - 0.5, r[3] - th["z"] - 0.5, (4 - th["f"]) & 3)
    (x0, x1), (z0, z1) = L.TANK["x"], L.TANK["z"]
    return x0 < dx + 0.5 < x1 and z0 < dz + 0.5 < z1 and r[2] - th["y"] < L.SEA_TOP


T_TICKET = __import__("park.plan", fromlist=["check"]).check(t)["ticket"]

if __name__ == "__main__":
    sys.exit(main())
