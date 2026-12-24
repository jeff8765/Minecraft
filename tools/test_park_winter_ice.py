"""Water Park tests: the two ice rides (tools/park/things/winter_ice.py, scripts/brains/winter_ice.js). A flat world, one simulated
player, a private copy of the add-on (made fresh each time in _work/park_winter_ice).

    python tools/server_slot.py --out <log> tools/test_park_winter_ice.py [server_mountain 19380] [rides] [parts]
        rides   e.g. disco_rink          (both if left out; "all" too)
        parts   e.g. 1,3                 (all if left out)

    1  each ride is built in all four turns, one after the other: every block of its plan, its mobs once and in place, nothing
       changed round it; then packed up: no block or mob is left and the snow is whole
    2  the rides stand together, each turned another way, and guests come: they play, pay the ticket, take small steps, never
       have their head or tummy in a block, and end on the entrance square; a player takes over a guest's fishing hole
    3  the player plays each one: fishing (too early, too late, standing, sitting, all ten kinds and the prize), skating (steering,
       momentum, stopping, bumping, the conga line), sneaking off, stepping off and on
    4  a restart: nothing is doubled; each ride is packed up while the player is on it; no content-log errors
"""
import math
import subprocess
import sys
from pathlib import Path

ARGV, sys.argv = sys.argv[1:], sys.argv[:1]         # (the module below reads the command line too)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park.things import winter_ice as W  # noqa: E402
from test_park_thrill import ang, plan_counts, pt, turn, world_box, yaw_of, hurt, hurt_reset, hurt_watch  # noqa: E402
from test_park_winter_play import CX, CZ, HALF, layout  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_winter_ice"
SERVER, PORT = "server_mountain", 19380
if ARGV and ARGV[0].startswith("server"):
    SERVER, PORT, ARGV = ARGV[0], int(ARGV[1]), ARGV[2:]
THING, IDS, P_, R_ = W.THING, W.IDS, W.POND, W.RINK
RIDES = list(THING) if not ARGV or ARGV[0] == "all" else ARGV[0].split(",")
PARTS = {int(p) for p in ARGV[1].split(",")} if len(ARGV) > 1 else {1, 2, 3, 4}
TURN = {"ice_fishing": 1, "disco_rink": 2}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:500]}]" if detail != "" else ""), flush=True)
    return ok


def local(th, p):
    """A world point in the thing's own squares."""
    x, z = turn(p[0] - th["x"] - .5, p[2] - th["z"] - .5, (4 - th["f"]) & 3)
    return x + .5, p[1] - th["y"], z + .5


def want_mobs(key):
    """[(mob id, name, own place or None: anywhere on the ice, own yaw or None)] of a ride where nobody is."""
    if key == "ice_fishing":
        out = []
        for i, ((hx, hz), (sx, sz)) in enumerate(zip(P_["holes"], P_["stools"])):
            out += [(IDS["rod"], f"rod{i}", [hx, 1, hz], 0 if i < 3 else 180), (IDS["seat"], f"seat{i}", [sx, 1 + P_["bench"], sz], 90 if i < 3 else -90)]
        return out + [(IDS["penguin"], "pip", None, None), (IDS["penguin"], "pop", None, None), (IDS["penguin"], "captain", P_["captain"], 180)]
    out = [(IDS["penguin"], f"p{i}", None, None) for i in range(len(R_["penguins"]))] + [(IDS["penguin"], "lead", None, None), (IDS["penguin"], "dj", R_["dj"], 180)]
    return out + [(IDS["lights"], "lights", [W.MID[0], 1, W.MID[1]], 0)] + [(IDS["skate"], f"boot{i}", [x, 1, z], 0) for i, (x, z) in enumerate(R_["racks"])]


def main():
    subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,winter_lodge_stub,winter_ice", "--addon", str(ADDON)], check=True, stdout=subprocess.DEVNULL)
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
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
        check("the Lodge stands on its snow", s.until(lambda: any(t["key"] == "lodge1" and t["built"] for t in things().values()), 240))
        s.dbg("wintershut")

        def build(key, f, spot):
            x, z = CX + spot[0], CZ + spot[1]
            ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            th = s.until(lambda: (lambda t: t if t and t["built"] else None)(things().get(ans)), 120) if isinstance(ans, int) else ans
            ok = isinstance(th, dict)
            check(f"the {THING[key]['name']} (turn {f}) is built", ok, "" if ok else th)
            return th if ok else None

        def histogram(th, t):
            out = {}
            for y0, y1 in [(0, 2)] + [(y, min(y + 3, t["high"])) for y in range(3, t["high"] + 1, 4)]:
                a = world_box(th, 0, y0, 0, t["size"][0] - 1, y1, t["size"][1] - 1)
                got = s.js(f"(() => {{ const h = {{}}; const R = (a, b) => [...Array(b - a + 1).keys()].map((i) => i + a); "
                           f"for (const x of R({a[0]}, {a[3]})) for (const y of R({a[1]}, {a[4]})) for (const z of R({a[2]}, {a[5]})) "
                           f"{{ const t = block(x, y, z); h[t] = (h[t] || 0) + 1 }} return h }})()")
                for k, n in got.items():
                    out[k] = out.get(k, 0) + n
            return out

        def outside(th, t):
            """(blocks over the ground in the two rows round it, squares of its ground there that are not snow)"""
            w, d = t["size"]
            over = snow = 0
            for x0, z0, x1, z1 in ((-2, -2, w + 1, -1), (-2, d, w + 1, d + 1), (-2, 0, -1, d - 1), (w, 0, w + 1, d - 1)):
                over += s.js("notAir({}, {}, {}, {}, {}, {})".format(*world_box(th, x0, 1, z0, x1, t["high"], z1)))
                snow += (x1 - x0 + 1) * (z1 - z0 + 1) - s.js("countBlocks('minecraft:snow', {}, {}, {}, {}, {}, {})".format(*world_box(th, x0, 0, z0, x1, 0, z1)))
            return over, snow

        def mobs_of(th):
            """[id, name, x, y, z, yaw, mob id]"""
            return s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, e.getTags().find(t => t.startsWith('park_m_')).slice(7), ...v3(e.location), r3(e.getRotation().y), e.id])")

        def mobs_ok(key, th, name):
            mobs, bad = mobs_of(th), []
            want = want_mobs(key)
            for mid, n, at, yaw in want:
                m = [m for m in mobs if m[0] == mid and m[1] == n]
                if len(m) != 1:
                    bad.append((n, len(m)))
                    continue
                x, y, z = local(th, m[0][2:5])
                if at and (math.dist((x, y, z), at) > .07 or ang(m[0][5], yaw_of(th, yaw)) > 1.5):
                    bad.append((n, [round(v, 2) for v in (x, y, z)], at, m[0][5], yaw_of(th, yaw)))
                if not at:
                    a, b, c, d = R_["ice"] if key == "disco_rink" else (1, 14, 2, 11)
                    if not (a < x < b and c < z < d and abs(y - 1) < .1):
                        bad.append((n, [round(v, 2) for v in (x, y, z)], "off the ice"))
            check(f"{name}: its {len(want)} mobs are there once, in their places", not bad and len(mobs) == len(want), (bad[:3], len(mobs)) if bad or len(mobs) != len(want) else "")

        def gone(th, t, name):
            say = s.dbg(f"packup {th['id']}")
            ok = s.until(lambda: th["id"] not in things(), 90)
            check(f"{name}: packed up", say is None and ok, say or "")
            w, d = t["size"]
            left = s.js("notAir({}, {}, {}, {}, {}, {})".format(*world_box(th, 0, 1, 0, w - 1, t["high"], d - 1)))
            snow = s.js("countBlocks('minecraft:snow', {}, {}, {}, {}, {}, {})".format(*world_box(th, 0, 0, 0, w - 1, 0, d - 1)))
            s.wait(1)
            mobs = s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).length")
            loose = s.js(f"Object.values({list(IDS.values())[:6]}).reduce((n, t) => n + ow.getEntities({{type: t}}).filter(e => e.hasTag('park_t{th['id']}')).length, 0)")
            check(f"{name}: ...no block and no mob is left, the snow is whole", left == 0 and snow == w * d and mobs == 0 and loose == 0, (left, snow, w * d, mobs, loose))
            check(f"{name}: ...and nothing round it was changed", outside(th, t) == (0, 0), outside(th, t))

        riding = lambda: s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")
        here = lambda: s.js("v3(P.Tester.location)")
        busy = lambda th: s.dbg(f"wice {th['id']}")

        def go(p):
            s.js(f"(P.Tester.teleport({{x:{p[0]:.3f}, y:{p[1] + .02:.3f}, z:{p[2]:.3f}}}), 1)")
            s.wait(.5)

        def walk(p):
            s.js(f"(P.Tester.moveToLocation({{x:{p[0]:.3f}, y:{p[1]:.3f}, z:{p[2]:.3f}}}), 1)")

        def tap(eid):
            s.js(f"(P.Tester.interactWithEntity(E('{eid}')), 1)")
            s.wait(.35)

        def look(th, own_yaw, pitch=0):
            a, b = math.radians(yaw_of(th, own_yaw)), math.radians(pitch)
            x, y, z = here()
            s.js(f"(P.Tester.lookAtLocation({{x:{x - 3000 * math.sin(a) * math.cos(b):.1f}, y:{y + 1.6 - 3000 * math.sin(b):.1f}, z:{z + 3000 * math.cos(a) * math.cos(b):.1f}}}, 'Continuous'), 1)")

        def get_off():
            s.js("(P.Tester.isSneaking = true, 1)")
            s.wait(.3)
            if riding():        # (a simulated player's sneak does not get it off: do what the game does)
                s.js("(P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")
            s.js("(P.Tester.isSneaking = false, 1)")

        # ------------------------------------------------------------------ 1. four turns
        if 1 in PARTS:
            for key in RIDES:
                t = THING[key]
                want = plan_counts(t)
                for f in range(4):
                    th = build(key, f, layout([(t, f)])[0])
                    if not th:
                        continue
                    name = f"1 {t['name']} (turn {f})"
                    have = histogram(th, t)
                    bad = {b: (n, have.get(b, 0)) for b, n in want.items() if have.get(b, 0) != n}
                    check(f"{name}: every block of its plan is there", not bad, bad or sum(want.values()))
                    s.until(lambda: len(mobs_of(th)) >= len(want_mobs(key)), 20)
                    s.wait(2)
                    mobs_ok(key, th, name)
                    check(f"{name}: nothing round it was changed", outside(th, t) == (0, 0), outside(th, t))
                    gone(th, t, name)

        placed = {}
        if PARTS & {2, 3, 4}:
            for key, spot in zip(RIDES, layout([(THING[k], TURN[k]) for k in RIDES])):
                th = build(key, TURN[key], spot)
                if th:
                    placed[key] = th
            s.wait(4)
        st = lambda k: busy(placed[k])
        s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")

        # ------------------------------------------------------------------ 2. guests
        if 2 in PARTS and placed:
            s.dbg("wiwatch on")
            s.dbg("wintershut off")
            s.dbg("fast 6")
            done = lambda: all(things()[t["id"]].get("n", 0) >= 4 and s.dbg(f"wiguest {k}") for k, t in placed.items())
            check("2 at least four guests a ride have a go", s.until(done, 600, every=4), {k: things()[t["id"]].get("n", 0) for k, t in placed.items()})
            if "disco_rink" in placed:
                th = placed["disco_rink"]
                on = s.until(lambda: len(st("disco_rink")["guests"]) >= 2, 120)
                q = st("disco_rink")
                x0, x1, z0, z1 = R_["ice"]
                check("2 Penguin Disco Rink: guests skate on the ice, round the stage", on and all(x0 < g[0] < x1 and z0 < g[1] < z1 and math.dist(g[:2], W.MID) > R_["island"] for g in q["guests"]), q["guests"])
                step = s.js(f"biggestStep('{IDS['penguin']}', 8)", timeout=120)
                check("2 Penguin Disco Rink: the penguins glide, no jumps", (step["big"] if isinstance(step, dict) else step[0] if isinstance(step, list) else step) < .5, step)
            if "ice_fishing" in placed:
                th = placed["ice_fishing"]
                hole = lambda: next((i for i, h in enumerate(st("ice_fishing")["holes"]) if h[1] == "fish"), None)
                i = s.until(lambda: (lambda n: None if n is None else n + 1)(hole()), 240, every=.5)
                if check("2 Penguin Fishing Holes: a guest sits and fishes", i, st("ice_fishing")["holes"]):
                    i -= 1
                    go(pt(th, P_["aisle"], 1, P_["stools"][i][1]))
                    tap(st("ice_fishing")["holes"][i][6])
                    h = st("ice_fishing")["holes"][i]
                    check("2 Penguin Fishing Holes: a player taps his hole: the guest makes room", h[1] == "player", h)
                    s.wait(1)
                    go(pt(th, 7.5, 1, -4))
                    free = s.until(lambda: st("ice_fishing")["holes"][i][1] != "player", 15, every=.3)
                    check("2 Penguin Fishing Holes: ...who walks away stops fishing", free, st("ice_fishing")["holes"][i])
            s.wait(30)
            order = {"ice_fishing": ["in", "sit", "fish", "up", "out", "home"], "disco_rink": ["in", "skate", "out", "home"]}
            for k, th in placed.items():
                name, t, now = f"2 {THING[k]['name']} (turn {th['f']})", THING[k], things()[th["id"]]
                n, cash = now.get("n", 0), now.get("cash", 0)
                check(f"{name}: {n} goes, every one paid (ticket {t['ticket']})", n >= 1 and cash == n * t["ticket"], (n, cash))
                g = s.until(lambda: (lambda q: q if q and all(p in q["phases"] for p in order[k]) else None)(s.dbg(f"wiguest {k}")), 90, every=3) or s.dbg(f"wiguest {k}")
                if not check(f"{name}: a guest's go was logged", g):
                    continue
                check(f"{name}: a guest goes all the way", all(p in g["phases"] for p in order[k]), (g["phases"], g["poses"]))
                check(f"{name}: ...no jumps (longest step {g['big']:.2f})", g["big"] < .5, g["big"])
                check(f"{name}: ...never in a block", not g["walls"], g["walls"])
                e, ent = g["end"], pt(th, t["enter"][0] + .5, 1, t["enter"][1] + .5)
                check(f"{name}: ...and ends on the entrance square", math.dist((e["x"], e["y"], e["z"]), ent) < .3, (e, ent))
            if "ice_fishing" in placed:
                check("2 Penguin Fishing Holes: with a guest on it a round of fish came up", s.until(lambda: any(h[4] >= 0 for h in st("ice_fishing")["holes"]), 120, every=.5), st("ice_fishing")["holes"])
            s.dbg("fast 1")
            s.dbg("wintershut")
            check("2 the guests go home and nobody is stuck", s.until(lambda: s.dump()["guests"]["winter"] == 0, 300, every=3), s.dbg("where"))
            for k, th in placed.items():
                check(f"2 {THING[k]['name']}: nothing round it was changed", outside(th, THING[k]) == (0, 0), outside(th, THING[k]))

        # ------------------------------------------------------------------ 3. the player
        if 3 in PARTS and "ice_fishing" in placed:
            th, name = placed["ice_fishing"], "3 Penguin Fishing Holes"
            H = lambda i: st("ice_fishing")["holes"][i]
            bucks = lambda: s.dump()["winter"]["bucks"]
            got = lambda: s.dbg("wigot")
            s.dbg("wigot 0")
            hurt_reset(s)

            def wait_dip(i):
                return s.until(lambda: H(i)[0] == "dip", 30, every=.1)

            def catch(i):
                """Waits for the dip and pulls (again if it was missed). -> the kind, or None"""
                for _ in range(4):
                    if wait_dip(i):
                        tap(H(i)[6])
                        h = H(i)
                        if h[0] == "show":
                            return h[4]
                return None
            go(pt(th, P_["aisle"] - .9, 1, P_["stools"][1][1] + 1.2))
            tap(H(1)[6])
            check(f"{name}: a tap on a rod: the line is in the water", H(1)[:2] == ["wait", "player"], H(1))
            tap(H(1)[6])
            check(f"{name}: a tap too early does no harm", H(1)[0] in ("wait", "dip"), H(1))
            k = catch(1)
            r = got()
            check(f"{name}: a tap when it dips: something comes up ({None if k is None else W.SAYS['short'][k]})", k is not None and r["got"] == [k], (k, r))
            m = [x for x in mobs_of(th) if x[1] == "catch1"]
            tag = s.js(f"E('{m[0][6]}').nameTag") if m else ""
            check(f"{name}: ...it hangs over the hole with its name", len(m) == 1 and k is not None and W.SAYS["short"][k] in tag, (m, tag))
            again = s.until(lambda: H(1)[0] == "wait", 15, every=.2)
            check(f"{name}: ...then it is gone and the line goes out again by itself", again and not [x for x in mobs_of(th) if x[1] == "catch1"], H(1))
            n = st("ice_fishing")["missed"]
            ok = s.until(lambda: st("ice_fishing")["missed"] > n, 30, every=.2)
            h = H(1)
            check(f"{name}: missing it is fine: the next one comes soon", ok and h[1] == "player" and h[3] >= 1 and h[5] <= P_["FIRST"][1], h)
            k2 = catch(1)
            check(f"{name}: ...the first three are always something new", k2 is not None and got()["got"] == [k, k2] and k2 != k, got())
            bx = [math.floor(v) for v in pt(th, P_["holes"][2][0], .5, P_["holes"][2][1])]
            s.js(f"tap(P.Tester, {bx[0]}, {bx[1]}, {bx[2]})")
            s.wait(.6)
            check(f"{name}: a tap on another hole: he fishes there now, the first one is free", H(2)[:2] == ["wait", "player"] and H(1)[:2] == ["idle", ""], (H(1), H(2)))
            go(pt(th, 7.5, 1, -4))
            check(f"{name}: walking away stops it", s.until(lambda: H(2)[:2] == ["idle", ""], 15, every=.3), H(2))
            # sitting on a stool, at the other side
            go(pt(th, P_["aisle"], 1, P_["stools"][4][1] + 1))
            tap(H(4)[7])
            s.until(lambda: riding() == IDS["seat"] and H(4)[1] == "player", 5, every=.2)
            check(f"{name}: a tap on a stool: he sits there and fishes", riding() == IDS["seat"] and H(4)[1:3] == ["player", 1], (riding(), H(4)))
            p = here()
            check(f"{name}: ...on the stool", math.dist((p[0], p[2]), pt(th, P_["stools"][4][0], 0, P_["stools"][4][1])[::2]) < .4, (local(th, p), P_["stools"][4]))
            k3 = catch(4)
            check(f"{name}: ...and pulls something up sitting down", k3 is not None and riding() == IDS["seat"], (k3, riding()))
            get_off()
            s.wait(.6)
            check(f"{name}: sneaking gets him up and the hole is free again, unhurt", not riding() and H(4)[:2] == ["idle", ""] and hurt(s) == 0, (riding(), H(4), hurt(s)))
            check(f"{name}: ...nothing is left hanging there", s.until(lambda: not [x for x in mobs_of(th) if x[1].startswith("catch")], 5), "")
            sx = [math.floor(v) for v in pt(th, P_["stools"][5][0], 1.5, P_["stools"][5][1])]
            go(pt(th, P_["aisle"], 1, P_["stools"][5][1] - 1))
            s.wait(1.5)
            s.js(f"tap(P.Tester, {sx[0]}, {sx[1]}, {sx[2]})")
            s.wait(.8)
            check(f"{name}: tapping the stool's block seats him too", riding() == IDS["seat"] and H(5)[1] == "player", (riding(), H(5)))
            get_off()
            s.wait(1.8)
            # all of them
            s.dbg("wigot 9")
            b0 = bucks()
            go(pt(th, P_["aisle"] - .9, 1, P_["stools"][0][1] + 1.2))
            tap(H(0)[6])
            k = catch(0)
            check(f"{name}: with the other nine found the King Fish comes", k == P_["kinds"] - 1, k)
            s.until(lambda: s.js(f"count(P.Tester, '{IDS['trophy']}')") > 0, 15)
            check(f"{name}: ...and the penguins give a golden fish and W${P_['PRIZE']}", s.js(f"count(P.Tester, '{IDS['trophy']}')") == 1 and bucks() == b0 + P_["PRIZE"] and got()["prize"] == 1, (bucks(), b0, got()))
            k = catch(0)
            s.wait(4)
            check(f"{name}: ...only once", k is not None and s.js(f"count(P.Tester, '{IDS['trophy']}')") == 1 and bucks() == b0 + P_["PRIZE"], (k, bucks()))
            tap(st("ice_fishing")["captain"])
            check(f"{name}: the captain has something to say", len(s.js(f"E('{st('ice_fishing')['captain']}').nameTag")) > 5)
            # the prize as a block: put down, tapped, taken up again
            go((CX - 4.5, FLOOR, CZ - 5.5))         # (the open snow by the Lodge)
            f = [CX - 5, GROUND, CZ - 8]
            s.js(f"hold(P.Tester, '{IDS['trophy']}')")
            s.js(f"tap(P.Tester, {f[0]}, {f[1]}, {f[2]})")
            s.wait(.6)
            on = s.js(f"block({f[0]}, {f[1] + 1}, {f[2]})")
            s.js("give(P.Tester, 'minecraft:stick', 1, 1)")
            s.js(f"tap(P.Tester, {f[0]}, {f[1] + 1}, {f[2]})")
            s.cmd(f"setblock {f[0]} {f[1] + 1} {f[2]} air destroy")
            s.wait(1)
            back = s.js(f"count(P.Tester, '{IDS['trophy']}') + ow.getEntities({{type: 'minecraft:item'}}).filter(e => e.getComponent('minecraft:item').itemStack.typeId === '{IDS['trophy']}').length")
            check(f"{name}: the golden fish can be put down and taken up again", on == IDS["trophy"] and back == 1, (on, back, s.js(f"block({f[0]}, {f[1]}, {f[2]})")))
            s.cmd("kill @e[type=item]")
            s.wait(3)
            mobs_ok("ice_fishing", th, name)

        if 3 in PARTS and "disco_rink" in placed:
            th, name = placed["disco_rink"], "3 Penguin Disco Rink"
            Q = lambda: st("disco_rink")
            mine = lambda: next((b for b in Q()["boots"] if b[0] == "ride"), None)
            hurt_reset(s)
            x0, x1, z0, z1 = R_["ice"]
            go(pt(th, 10.5, 1, .4))
            s.wait(1)
            check(f"{name}: in front of the ice nothing happens", not riding(), riding())
            walk(pt(th, 10.5, 1, 4.5))
            on = s.until(lambda: riding() == IDS["skate"], 15, every=.2)
            check(f"{name}: he walks onto the ice and sits in a skate", on and mine(), (riding(), here()))
            s.js("(P.Tester.stopMoving(), 1)")
            look(th, 90)
            s.wait(2.5)
            a = mine()
            s.wait(.8)
            b = mine()
            check(f"{name}: it glides where he looks (to -x)", b[1] < a[1] - .8 or b[1] < x0 + 1, (a, b))
            check(f"{name}: ...and he is in it", math.dist(local(th, here())[::2], b[1:3]) < 1.2, (local(th, here()), b))
            # momentum: watch it tick by tick while he turns round
            s.until(lambda: mine()[1] < 5, 10, every=.2)
            look(th, -90)
            s.wait(3)
            eid = mine()[6]
            s.js(f"(S.go = [], S.gi = mc.system.runInterval(() => {{ const e = E('{eid}'); if (e) S.go.push([e.location.x, e.location.z]) }}, 1), 1)")
            look(th, 90)
            s.wait(3)
            rows = s.js("(mc.system.clearRun(S.gi), S.go.map(([x, z]) => [r3(x), r3(z)]))")
            xs = [local(th, (x, 0, z))[0] for x, z in rows]
            vs = [b - a for a, b in zip(xs, xs[1:])]
            jerk = max(abs(b - a) for a, b in zip(vs, vs[1:]))
            check(f"{name}: it has momentum: it turns round softly (most change a tick {jerk:.3f}, fastest {max(map(abs, vs)):.2f})", max(vs) > .05 and min(vs) < -.05 and jerk < .13 and max(map(abs, vs)) < .32, (max(vs), min(vs), len(rows)))
            look(th, 0, 80)
            check(f"{name}: looking down stops it", s.until(lambda: mine()[3] < .3, 15, every=.3), mine())

            def chase(pick, until, seconds):
                """Keeps looking at a penguin (pick(q) -> its place) until until(q)."""
                def once():
                    q = Q()
                    if until(q):
                        return q
                    x, z = pick(q)
                    p = pt(th, x, 1.6, z)
                    s.js(f"(P.Tester.lookAtLocation({{x:{p[0]:.2f}, y:{p[1]:.2f}, z:{p[2]:.2f}}}, 'Instant'), 1)")
                    return None
                return s.until(once, seconds, every=.15)

            def nearest(q):
                b = next(b for b in q["boots"] if b[0] == "ride")
                return min((m[:2] for m in q["peng"]), key=lambda m: math.dist(m, b[1:3]))
            n = Q()["bumps"]
            q = chase(nearest, lambda q: q["bumps"] > n, 90)
            check(f"{name}: he bumps a penguin and it spins", q and any(m[2] > 0 for m in q["peng"]), q and q["peng"])
            # stand against the edge, all round
            out = []
            for yaw in (180, -90, 0, 90):
                look(th, yaw)
                for _ in range(8):
                    s.wait(.4)
                    b = mine()
                    if not (x0 + .7 < b[1] < x1 - .7 and z0 + .7 < b[2] < z1 - .7 and math.dist(b[1:3], W.MID) > R_["island"] + .6):
                        out.append(b[:3])
            check(f"{name}: it never leaves the ice or climbs the stage", not out and mine(), out[:3])
            # follow the penguin
            s.dbg(f"wiconga {th['id']}")
            c0 = Q()
            spread = []

            def lead(q):
                if 40 < q["conga"] < 200:
                    d = [math.dist(q["peng"][5][:2], m[:2]) for m in q["peng"][:5]]
                    spread.append(d)
                return q["peng"][5][:2]
            q = chase(lead, lambda q: not q["conga"] and q["cheer"], 90)
            check(f"{name}: FOLLOW THE PENGUIN: he follows and gets stars", c0["conga"] > 0 and q and q["last"]["stars"] and q["last"]["stars"][0][1] >= 3, q and q["last"])
            line = [d for d in spread if all(a < b + .2 for a, b in zip(d, d[1:]))]
            check(f"{name}: ...the penguins stood in line behind the leader", len(line) >= len(spread) * .6 and len(spread) > 3, (len(line), len(spread), [round(v, 1) for v in spread[-1]] if spread else ""))
            check(f"{name}: ...and cheered at the end", q and sum(m[3] == 4 for m in q["peng"]) >= 5, q and [m[3] for m in q["peng"]])
            look(th, 0, 0)
            nx = Q()["next"]
            check(f"{name}: the next one comes by itself later", R_["EVERY"][0] - 100 < nx <= R_["EVERY"][1], nx)
            # off and on again
            get_off()
            s.wait(2.5)
            check(f"{name}: sneaking gets him off, and he stays off, unhurt", not riding() and hurt(s) == 0 and not mine(), (riding(), hurt(s)))
            check(f"{name}: ...on the ice", x0 < local(th, here())[0] < x1 and abs(here()[1] - FLOOR) < .2, local(th, here()))
            back = s.until(lambda: all(b[0] == "home" for b in Q()["boots"]), 40)
            check(f"{name}: ...and the empty skate goes home", back, Q()["boots"])
            f = [math.floor(v) for v in here()]
            s.js(f"tap(P.Tester, {f[0]}, {f[1] - 1}, {f[2]})")
            check(f"{name}: a tap on the ice brings a skate again", s.until(lambda: riding() == IDS["skate"], 6, every=.2), riding())
            get_off()
            s.wait(2)
            go(pt(th, 10.5, 1, .4))
            s.wait(1)
            walk(pt(th, 10.5, 1, 4.5))
            check(f"{name}: stepping off the ice and on again does too", s.until(lambda: riding() == IDS["skate"], 15, every=.2), riding())
            s.js("(P.Tester.stopMoving(), 1)")
            get_off()
            s.until(lambda: all(b[0] == "home" for b in Q()["boots"]), 40)
            go(pt(th, R_["racks"][2][0], 1, 0.4))
            tap(Q()["boots"][2][6])
            check(f"{name}: tapping a waiting skate over the edge works", s.until(lambda: riding() == IDS["skate"], 5, every=.2) and mine(), riding())
            get_off()
            t0 = Q()["tune"]
            s.wait(.5)
            tap(Q()["dj"])
            check(f"{name}: tapping the DJ changes the tune", Q()["tune"] != t0 and Q()["step"] >= 0, (t0, Q()["tune"]))
            go(pt(th, 10.5, 1, -3))
            s.until(lambda: all(b[0] == "home" for b in Q()["boots"]), 40)
            s.wait(4)
            mobs_ok("disco_rink", th, name)

        # ------------------------------------------------------------------ 4. restart, pack up
        if 4 in PARTS and placed:
            before = things()
            s.restart()
            s.dbg("raid off")
            s.cmd("gamerule domobspawning false")
            s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
            s.wait(5)
            after = things()
            check("4 after a restart the rides are remembered", all(i in after for i in before))
            for k, th in placed.items():
                s.until(lambda: len(mobs_of(th)) >= len(want_mobs(k)), 60)
                s.wait(4)
                mobs_ok(k, th, f"4 {THING[k]['name']} after the restart")
            hurt_watch(s)
            s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
            for k, th in placed.items():
                name = f"4 {THING[k]['name']}"
                hurt_reset(s)
                if k == "ice_fishing":
                    go(pt(th, P_["aisle"], 1, P_["stools"][4][1] + 1))
                    tap(st(k)["holes"][4][7])
                    ok = s.until(lambda: st(k)["holes"][4][0] == "dip" and riding(), 40, every=.1)
                    tap(st(k)["holes"][4][6])
                else:
                    go(pt(th, 10.5, 1, 3.5))
                    ok = s.until(lambda: riding() == IDS["skate"], 15, every=.2)
                    s.dbg(f"wiconga {th['id']}")
                    s.wait(2)
                was = riding()
                check(f"{name}: the player is on it", ok and was, was)
                gone(th, THING[k], f"{name}: packed up while he is on it")
                check(f"{name}: ...he stands there unhurt", not riding() and hurt(s) == 0 and abs(here()[1] - FLOOR) < .2, (riding(), hurt(s), here()))
        errors = [e for e in s.park_errors() if "park:kit_tube_hill" not in str(e)]      # (the Lodge gives a Tumble Tube Hill: winter_hills' own)
        check("no content-log errors", not errors, errors[:6] if errors else "")
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)} of {len(results)} passed" + ("; FAILED: " + "; ".join(bad) if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
