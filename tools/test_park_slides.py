"""Water Park tests: the slides module (tools/park/things/slides.py, scripts/brains/slides.js): the Little Slide, the
Twister Slide and the Lazy River. A flat world, one simulated player, a private copy of the add-on:

    python tools/make_park.py --things starter,slides --addon _work/park_slides
    python tools/test_park_slides.py [parts] [--keep]        parts: e.g. 1,2,3 (all if left out)

    1  each thing is built as planned (every block of its plan, for turns 0, 1, 2 and 3), its mobs are there once
       (a chute, five rubber rings) and stand where the plan says, turned with the thing
    2  guests: they queue, climb, slide down in small steps along the path, splash, swim out and walk back to the
       entrance; they float round the river in a ring and step off at the dock; every thing is paid for and counted
    3  a player rides each slide (onto the top -> seated -> down the path, smooth, always down -> in the pool, unhurt)
       and gets off half-way down unhurt; a player taps a ring and floats round the river, then is put on the dock
    4  packing up a slide: every block and mob goes, the ground comes back, the kit is in your bag
    5  a restart: the things are remembered, their mobs are not doubled, the rings float again; then the Twister and
       the river are packed up after the restart too; no content-log errors
Numbers come from the tables (tools/park/things/slides.py).
"""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park.things import slides as SM  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_slides"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PARTS = {int(p) for p in args[0].split(",")} if args else {1, 2, 3, 4, 5}
THING = {t["key"]: t for t in SM.THINGS}
IDS = SM.IDS
results = []

# where each thing goes: its entrance square and its turn
PLACES = {"little_slide": (12, 4, 0), "twister_slide": (-12, 4, 1), "lazy_river": (0, 30, 2)}
EXTRA = ("little_slide", 30, -10, 3)        # a second Little Slide, turned the fourth way (packed up in part 4)


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


# ---- the thing's own squares in the world (as scripts/build.js and util.js turn)
def turn(dx, dz, f):
    f &= 3
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f]


def at(th, x, y, z):
    dx, dz = turn(x, z, th["f"])
    return (th["x"] + dx, th["y"] + y, th["z"] + dz)


def pt(th, x, y, z):
    dx, dz = turn(x - 0.5, z - 0.5, th["f"])
    return (th["x"] + 0.5 + dx, th["y"] + y, th["z"] + 0.5 + dz)


def yaw_of(th, yaw):
    return ((yaw + th["f"] * 90 + 540) % 360) - 180


def world_box(th, x0, y0, z0, x1, y1, z1):
    a, b = at(th, x0, y0, z0), at(th, x1, y1, z1)
    return (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]), max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))


def plan_counts(t):
    """How many of each block the plan leaves (later boxes win)."""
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
    __import__("subprocess").run([sys.executable, str(Path(__file__).resolve().parent / "make_park.py"), "--things", "starter,slides",
                                  "--addon", str(ADDON)], check=True, stdout=__import__("subprocess").DEVNULL)
    with ParkServer("server_animals", port=19470, addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(4)
        hurt_watch(s)

        def dump():
            return s.dump()

        def things():
            return {t["id"]: t for t in dump()["state"]["things"]}

        def place(key, x, z, f):
            ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            if not isinstance(ans, int):
                return None
            got = s.until(lambda: (lambda t: t if t and t["built"] else None)(things().get(ans)), 40)
            return got

        def histogram(th, t):
            x0, y0, z0, x1, y1, z1 = world_box(th, 0, -6, 0, t["size"][0] - 1, t["high"], t["size"][1] - 1)
            y0 = max(y0, -64)                     # (the world's bottom)
            # (the console's command parser refuses "<=": ranges are made without comparisons)
            return s.js(f"(() => {{ const h = {{}}; const R = (a, b) => [...Array(b - a + 1).keys()].map((i) => i + a); "
                        f"for (const x of R({x0}, {x1})) for (const y of R({y0}, {y1})) for (const z of R({z0}, {z1})) "
                        f"{{ const t = block(x, y, z); h[t] = (h[t] || 0) + 1 }} return h }})()",
                        timeout=40)

        def mobs_of(th):
            return s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, ...v3(e.location), r3(e.getRotation().y)])")

        def riding():
            return s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")

        def go(p):
            s.js(f"(P.Tester.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}), 1)")

        def get_off():
            """Get off (sneak; if a simulated player can't, the game's own eject)."""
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
        s.until(lambda: [t for t in dump()["state"]["things"] if t["key"] == "checkin1" and t["built"]], 30)
        s.dbg("open off")                                 # (no guests until part 2)
        placed = {}
        for key, (x, z, f) in list(PLACES.items()) + [(EXTRA[0] + "#2", EXTRA[1:])]:
            k = key.split("#")[0]
            if key.endswith("#2"):
                x, z, f = EXTRA[1:]
            th = place(k, x, z, f)
            placed[key] = th
            check(f"1 the {THING[k]['name']} (turn {f}) is built", th, th)
        for key, th in placed.items():
            if not th:
                continue
            k = key.split("#")[0]
            t = THING[k]
            want = plan_counts(t)
            have = histogram(th, t)
            bad = {b: (n, have.get(b, 0)) for b, n in want.items() if have.get(b, 0) != n}
            check(f"1 {t['name']} (turn {th['f']}): every block of its plan is there", not bad, bad)
            if 1 in PARTS:
                water = want.get("minecraft:water", 0)
                check(f"1 ...its water is all there ({water} blocks)", have.get("minecraft:water", 0) == water and water > 0)
        s.wait(4)
        for key, th in placed.items():
            if not th:
                continue
            k = key.split("#")[0]
            t = THING[k]
            mobs = mobs_of(th)
            if k in SM.CHUTES:
                chutes = [m for m in mobs if m[0] == IDS[k.split("_")[0] + "_chute"]]
                o = pt(th, *SM.CHUTES[k]["origin"])
                ok = len(chutes) == 1 and math.dist(chutes[0][1:4], o) < 0.05 and abs(((chutes[0][4] - yaw_of(th, 0) + 540) % 360) - 180) < 1
                check(f"1 {t['name']} (turn {th['f']}): one chute, where the plan says, turned with the thing", ok, (mobs, o, yaw_of(th, 0)))
            else:
                tubes = [m for m in mobs if m[0] == IDS["tube"]]
                check(f"1 {t['name']}: five rubber rings", len(tubes) == SM.RIVER_GO["tubes"], mobs)
                r = s.dbg(f"riverat {th['id']}")
                on = all(abs(m[2] - (th["y"] + SM.WATER_TOP)) < 0.05 for m in tubes)
                check("1 ...floating on the water", on, tubes)
                p1 = {m[0]: m[1:4] for m in [(x[0], *x[1:4]) for x in r["tubes"] if len(x) > 1]}
                s.wait(2)
                r2 = s.dbg(f"riverat {th['id']}")
                p2 = {x[0]: x[1:4] for x in r2["tubes"] if len(x) > 1}
                moved = [round(math.dist(p1[n], p2[n]), 2) for n in p1 if n in p2]
                check("1 ...and they float round (about the river's speed)", moved and all(0.8 * SM.SL["RIVER_SPEED"] * 1.0 < d for d in moved), moved)
        th_l, th_t, th_r, th_x = (placed.get(k) for k in ("little_slide", "twister_slide", "lazy_river", "little_slide#2"))

        # ------------------------------------------------------------------ 2. guests
        if 2 in PARTS:
            s.dbg("open on")
            s.dbg("fast 6")
            money0 = dump()["state"]["money"]
            ids = {k: placed[k]["id"] for k in ("little_slide", "twister_slide", "lazy_river") if placed.get(k)}

            def done_all():
                d = dump()
                sl = d.get("slides", {})
                return d if all(sl.get(str(i), {}).get("done", 0) >= 1 for i in ids.values()) else None
            d = s.until(done_all, 330, every=3)
            sl = (d or dump()).get("slides", {})
            check("2 guests have a go on all three and come back to the entrance", d, {k: sl.get(str(i)) for k, i in ids.items()})
            ths = {t["id"]: t for t in (d or dump())["state"]["things"]}
            for k, i in ids.items():
                t = ths.get(i, {})
                check(f"2 ...the {THING[k]['name']} is paid for (ticket {THING[k]['ticket']}) and counted",
                      t.get("n", 0) >= 1 and t.get("cash", 0) == THING[k]["ticket"] * t.get("n", 0),
                      (t.get("n"), t.get("cash")))
            check("2 ...the park earns dollars", (d or dump())["state"]["money"] > money0)
            for k in ("little_slide", "twister_slide"):
                g = guest_log(s, k)
                if not g:
                    check(f"2 a guest's go on the {THING[k]['name']} was logged", False)
                    continue
                th = [x for x in placed.values() if x and x["id"] == g["id"]][0]      # (there are two Little Slides)
                ph = g["phases"]
                want = ["up", "top", "board", "slide", "splash", "out", "home"]
                check(f"2 {THING[k]['name']} (turn {th['f']}): a guest climbs, waits, slides, splashes, swims out, walks back", all(w in ph for w in want), ph)
                S = g["samples"]
                climb = [r for r in S if r[4] == "climb"]
                check("2 ...climbing goes up the ladder", climb and climb[-1][2] - climb[0][2] > SM.GO[k]["in"][-1][1] - 2.5, (climb[:1], climb[-1:]))
                slid = [r for r in S if r[4] == "slide"]
                steps = [math.dist(a[1:4], b[1:4]) for a, b in zip(slid, slid[1:])]
                track = SM.tracks()[k]["pts"]
                first = pt(th, *track[0])
                check("2 ...slides down the path in small steps, from its top", slid and max(steps) < 0.45 and math.dist(slid[0][1:4], first) < 0.5
                      and len(slid) >= len(track) - 2 and slid[-1][2] < th["y"] + SM.WATER_TOP, (len(slid), len(track), round(max(steps or [0]), 3), slid[:1]))
                every = [math.dist(a[1:4], b[1:4]) for a, b in zip(S, S[1:])]
                check("2 ...never a jump anywhere on the go", max(every) < 0.5, round(max(every), 3))
                ent = pt(th, THING[k]["enter"][0] + 0.5, 1, THING[k]["enter"][1] + 0.5)
                check("2 ...and ends on the entrance square", math.dist(S[-1][1:4], ent) < 0.3, (S[-1], ent))
            g = guest_log(s, "lazy_river")
            if g:
                ph = g["phases"]
                check("2 Lazy River: a guest waits at the dock, gets in a ring, floats round, gets out", all(w in ph for w in ["dock", "hop", "ride", "off", "home"]), ph)
                S = g["samples"]
                ride = [r for r in S if r[4] == "sit"]
                path = sum(math.dist(a[1:4], b[1:4]) for a, b in zip(ride, ride[1:]))
                lap = len(SM.river_track()) * SM.SL["RIVER_SPEED"] / 20
                check("2 ...once round the river (sitting, on the water)", abs(path - lap) < 2.0 and all(abs(r[2] - (th_r["y"] + SM.WATER_TOP + SM.SL["TUBE_UP"])) < 0.05 for r in ride),
                      (round(path, 2), round(lap, 2)))
                every = [math.dist(a[1:4], b[1:4]) for a, b in zip(S, S[1:])]
                j = every.index(max(every))
                check("2 ...never a jump", max(every) < 0.5, (round(max(every), 3), S[max(0, j - 2):j + 3]))
            else:
                check("2 a guest's go on the Lazy River was logged", False)
            s.dbg("fast 1")

        # ------------------------------------------------------------------ 3. players ride
        if 3 in PARTS:
            s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
            for k, th in (("little_slide", th_l), ("twister_slide", th_t), ("little_slide", th_x)):
                if not th:
                    continue
                name = f"{THING[k]['name']} (turn {th['f']})"
                b = SM.GO[k]["start"]
                start = pt(th, (b[0] + b[1]) / 2, b[4] + 0.35, (b[2] + b[3]) / 2)
                start = (start[0], th["y"] + round(b[4] + 0.3) + 0.02, start[2])
                hurt_reset(s)
                go(start)
                on = s.until(lambda: riding() == IDS["seat"], 8, every=0.2)
                check(f"3 {name}: stepping onto the top sits you on the slide", on, riding())
                ticks = len(SM.tracks()[k]["pts"])
                s.wait(ticks / 20 + 1.5)
                log = s.dbg(f"slidelog {k}")
                pl = s.js("v3(P.Tester.location)")
                land = pt(th, *SM.tracks()[k]["pts"][-1])
                if not log:
                    check(f"3 {name}: the ride was logged", False)
                    continue
                S = log["samples"]
                steps = [math.dist(a[1:4], c[1:4]) for a, c in zip(S[1:], S[2:])]
                ups = [c[2] - a[2] for a, c in zip(S[1:], S[2:])]
                # (the player's place as the server reports it trails its seat by a tick or two: compare with the seat
                # that many ticks before, the lag that fits best)
                def offsets(lag):
                    return [round(S[i][2] - S[i - lag][4], 3) for i in range(1 + lag, len(S) - 1)]
                lag = min(range(4), key=lambda n: (lambda o: max(o) - min(o))(offsets(n)))
                offs = offsets(lag)
                print(f"   {name}: {len(S)} samples, {log.get('ticks')} ticks; player feet minus seat {lag} ticks before: "
                      f"{min(offs)} .. {max(offs)}", flush=True)
                check(f"3 ...down the whole path, smoothly (no jumps), never up", log["ok"] is True and len(S) >= ticks - 3 and max(steps) < 0.5 and max(ups) < 0.06,
                      (log["ok"], len(S), ticks, round(max(steps), 3), round(max(ups), 3)))
                check("3 ...you sit the same height over the chute all the way", offs and max(offs) - min(offs) < 0.15, (min(offs or [0]), max(offs or [0])))
                feet = s.js(f"block({math.floor(pl[0])}, {math.floor(pl[1])}, {math.floor(pl[2])})")
                check("3 ...you end up in the pool, off the seat, unhurt", not riding() and math.dist(pl, land) < 1.2 and feet == "minecraft:water"
                      and hurt(s) == 0 and not seats(s), (pl, land, feet, hurt(s)))
                # get off half-way (high up on the Twister)
                s.wait(2)
                hurt_reset(s)
                go(start)
                s.until(lambda: riding() == IDS["seat"], 8, every=0.2)
                s.wait(0.9 if k == "twister_slide" else 0.45)
                high = s.js("r3(P.Tester.location.y)") - th["y"]
                how = get_off()
                s.wait(0.15)
                after = s.js("r3(P.Tester.location.y)") - th["y"]          # (the game may set you down somewhere safe)
                s.wait(0.15)
                log = s.dbg(f"slidelog {k}")
                slow = s.js("P.Tester.getEffect('slow_falling') ? 1 : 0")
                check(f"3 {name}: you can get off on the way ({how}, {high:.1f} up, then {after:.1f}): the ride stops, the seat goes",
                      log and log["ok"] is False and not riding() and not seats(s), (log and log["ok"], riding()))
                if after > SM.SL["SAFE_FALL"] + 0.5:
                    check("3 ...and from up high you float down (Slow Falling)", slow == 1, slow)
                s.until(lambda: s.js("P.Tester.isOnGround ? 1 : 0") or s.js(f"block({math.floor(s.js('P.Tester.location.x'))}, {math.floor(s.js('P.Tester.location.y'))}, {math.floor(s.js('P.Tester.location.z'))})") == "minecraft:water", 15, every=0.5)
                s.wait(1)
                check("3 ...and land unhurt", hurt(s) == 0, hurt(s))
                s.wait(1.6)
            # the river
            if th_r:
                s.dbg("slideset LAPS_PLAYER 1")
                hurt_reset(s)
                r = s.dbg(f"riverat {th_r['id']}")
                free = [x for x in r["tubes"] if len(x) > 6 and not x[4] and not x[6]]
                tube = free[0]
                go((tube[1], th_r["y"] + 1.05, tube[3]))       # (standing in the channel next to it)
                s.wait(0.3)
                s.js(f"(P.Tester.interactWithEntity(E('{tube[7]}')), 1)")
                on = s.until(lambda: riding() == IDS["tube"], 4, every=0.2)
                check("3 Lazy River: tapping a ring sits you in it", on, riding())
                rows = []
                for _ in range(6):
                    rows.append(s.js("v3(P.Tester.location)"))
                    s.wait(0.5)
                moved = sum(math.dist(a, b) for a, b in zip(rows, rows[1:]))
                ys = [round(p[1] - th_r["y"], 3) for p in rows]
                print(f"   river: player feet above the thing's ground while floating: {ys}", flush=True)
                check("3 ...and you float round with it", 1.0 < moved < 6.0 and riding() == IDS["tube"], (round(moved, 2), ys))
                got = s.until(lambda: not riding(), 45, every=1)
                pl = s.js("v3(P.Tester.location)")
                dock = pt(th_r, *SM.RIVER_GO["dock"])
                check("3 ...round the river and off at the dock, unhurt", got and math.dist(pl, dock) < 0.8 and hurt(s) == 0, (pl, dock, hurt(s)))
                s.dbg("slideset LAPS_PLAYER 2")
                d = dump().get("slides", {}).get(str(th_r["id"]), {})
                check("3 ...the river forgets you got off", not d.get("players"), d)

        # ------------------------------------------------------------------ 4. pack it up
        if 4 in PARTS and th_x:
            say = s.dbg(f"packup {th_x['id']}")
            gone = s.until(lambda: th_x["id"] not in things(), 30)
            check("4 packing up the second Little Slide", say is None and gone, say)
            check_gone(s, th_x, THING["little_slide"], "4")
            check("4 ...its kit is in your bag", s.js("count(P.Tester, 'park:kit_little_slide')") == 1, s.js("inv(P.Tester)"))
        elif 4 in PARTS:
            check("4 the second Little Slide was there to pack up", False)

        # ------------------------------------------------------------------ 5. restart
        if 5 in PARTS:
            keep = {k: placed[k] for k in ("little_slide", "twister_slide", "lazy_river") if placed.get(k)}
            before = things()
            s.restart()
            s.cmd("gamerule domobspawning false")
            s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
            s.wait(10)
            hurt_watch(s)
            after = things()
            check("5 after a restart the slides and the river are remembered", all(i in after for i in before), (list(before), list(after)))
            for k, th in keep.items():
                mobs = mobs_of(th)
                kinds = {}
                for m in mobs:
                    kinds[m[0]] = kinds.get(m[0], 0) + 1
                if k in SM.CHUTES:
                    check(f"5 {THING[k]['name']}: one chute, no seats", kinds == {IDS[k.split('_')[0] + '_chute']: 1}, kinds)
                else:
                    check(f"5 {THING[k]['name']}: five rings, not doubled", kinds == {IDS["tube"]: SM.RIVER_GO["tubes"]}, kinds)
                    r1 = s.dbg(f"riverat {th['id']}")
                    s.wait(2)
                    r2 = s.dbg(f"riverat {th['id']}")
                    check("5 ...and they float round again", r1 and r2 and r2["k"] - r1["k"] > 20, (r1 and r1["k"], r2 and r2["k"]))
            for k in ("twister_slide", "lazy_river"):
                th = keep.get(k)
                if not th:
                    continue
                say = s.dbg(f"packup {th['id']}")
                gone = s.until(lambda: th["id"] not in things(), 30)
                check(f"5 the {THING[k]['name']} can be packed up after the restart", say is None and gone, say)
                check_gone(s, th, THING[k], "5")
            errors = s.park_errors()
            check("5 no content-log errors", not errors, errors[:6])
        if "--keep" in sys.argv:
            input("server kept running; press Enter to stop")

    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


def hurt_watch(s):
    s.js("(S.hurt = 0, mc.world.afterEvents.entityHurt.subscribe((e) => { if (e.hurtEntity.typeId === 'minecraft:player') S.hurt += e.damage }), 1)")


def hurt_reset(s):
    s.js("(S.hurt = 0, 1)")


def hurt(s):
    return s.js("S.hurt")


def seats(s):
    return s.js(f"ents('{IDS['seat']}')")


def guest_log(s, key):
    head = s.dbg(f"guestlog {key} 0 0")
    if not head:
        return None
    rows = []
    for i in range(0, head["n"], 50):
        rows += s.dbg(f"guestlog {key} {i} 50")["samples"]
    head["samples"] = rows
    return head


def check_gone(s, th, t, part):
    w, d = t["size"]
    x0, y0, z0, x1, y1, z1 = world_box(th, 0, 1, 0, w - 1, t["high"], d - 1)
    left = s.js(f"notAir({x0}, {y0}, {z0}, {x1}, {y1}, {z1})")
    gx0, gy0, gz0, gx1, gy1, gz1 = world_box(th, 0, 0, 0, w - 1, 0, d - 1)
    grass = s.js(f"countBlocks('minecraft:grass_block', {gx0}, {gy0}, {gz0}, {gx1}, {gy1}, {gz1})")
    water = s.js(f"countBlocks('minecraft:water', {gx0}, {gy0 - 3}, {gz0}, {gx1}, {gy1}, {gz1})")
    check(f"{part} ...every block is gone and the ground is back", left == 0 and grass == w * d and water == 0, (left, grass, w * d, water))
    mobs = s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).length")
    check(f"{part} ...and its mobs are gone", mobs == 0, mobs)


if __name__ == "__main__":
    t0 = time.time()
    code = main()
    print(f"({time.time() - t0:.0f} s)")
    sys.exit(code)
