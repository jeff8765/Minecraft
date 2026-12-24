"""Water Park tests: Husky Sled Dash and Snowflake Flyer (tools/park/things/winter_sky.py, scripts/brains/winter_sky.js).
A flat world, one simulated player who really turns its head, a private copy of the add-on.

    python tools/server_slot.py --out <log> tools/test_park_winter_sky.py [server-folder] [port] [rides]
        rides: sled flyer (both if left out); sled:24 = of that ride only parts 2 and 4 (1 always)

Of each ride: 1 built as planned in all four turns, its mobs once and in place, nothing outside its squares; 2 guests ride and pay, take small
steps, never go through a block, end on the entrance square; 3 the player: rides, steers by looking, is put down unhurt, gets off half way (also
up high), a friend sits behind, pets the huskies, takes a guest's place; 4 a restart in the middle of a ride (nothing doubled, all back in its
place), packing up (also with the player on it) leaves nothing, no content-log errors.
"""
import math
import subprocess
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ARGS, sys.argv[1:] = sys.argv[1:], []          # (test_park_coasters reads them too)
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park import plan, winter_sky_models as S  # noqa: E402
from park.things import winter_lodge_stub, winter_sky as K  # noqa: E402
from park.things.thrill import _solid  # noqa: E402
import test_park_coasters as T  # noqa: E402
from test_park_coasters import check, pt, yaw_of, ang, plan_counts, world_box, paged, hurt, hurt_reset, hurt_watch  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_winter_sky"
RIDES = [a for a in ARGS if a.split(":")[0] in ("sled", "flyer")] or ["sled", "flyer"]
args = [a for a in ARGS if a not in RIDES]
PARTS = {a.split(":")[0]: a.split(":")[1] if ":" in a else "234" for a in RIDES}
SERVER, PORT = args[0] if args else "server_villages", int(args[1]) if len(args) > 1 else 19400
CX, CZ, HALF = 112, 0, 44
KEYS = {"sled": "husky_sled", "flyer": "snow_flyer"}
THING = {t["key"]: plan.check(t) for t in K.THINGS}
LODGE = plan.check(next(t for t in winter_lodge_stub.THINGS if t["key"] == "lodge1"))


def rect(t, ex, ez, f):
    w, d = t["size"]
    ax, az = t["enter"]
    c = [tuple(a + b for a, b in zip((ex, ez), T.turn(x - ax, z - az, f))) for x, z in ((0, 0), (w - 1, d - 1))]
    return min(c[0][0], c[1][0]), min(c[0][1], c[1][1]), max(c[0][0], c[1][0]), max(c[0][1], c[1][1])


def layout(t):
    """A place on the snow for each of the four turns. -> {f: (x, z)} (those that fit)"""
    taken, out = [rect(LODGE, 0, 0, 0), (-3, -4, 3, 0)], {}
    for f in (0, 2, 1, 3):
        best = None
        for ez in range(-HALF + 1, HALF):
            for ex in range(-HALF + 1, HALF):
                r = rect(t, ex, ez, f)
                a = (min(r[0], ex), min(r[1], ez), max(r[2], ex), max(r[3], ez))
                if a[0] < -HALF + 1 or a[1] < -HALF + 1 or a[2] > HALF - 1 or a[3] > HALF - 1 or any(a[0] <= q[2] + 3 and a[2] >= q[0] - 3 and a[1] <= q[3] + 3 and a[3] >= q[1] - 3 for q in taken):
                    continue
                score = (min(r[0] + HALF, r[1] + HALF, HALF - r[2], HALF - r[3]), r[1], r[0])
                if best is None or score < best[0]:
                    best = (score, (ex, ez), a)
        if best:
            out[f] = best[1]
            taken.append(best[2])
    return out


def local(th, p):
    dx, dz = T.turn(p[0] - th["x"] - 0.5, p[2] - th["z"] - 0.5, (4 - th["f"]) & 3)
    return dx + 0.5, p[1] - th["y"], dz + 0.5


def main():
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,slides,coasters,thrill,winter_lodge_stub,winter_sky", "--addon", str(ADDON)], capture_output=True, text=True)
    if out.returncode:
        print(out.stdout[-2000:], out.stderr[-3000:])
        return 1
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
        s.area(-20, -20, 20, 20, "park")
        s.area(CX - HALF - 9, CZ - HALF - 9, CX + HALF + 9, CZ + HALF + 9, "snow")
        W = World(s)
        W.arrive()
        s.dbg(f"place checkin1 0 {GROUND} 4 0")
        s.wait(4)
        s.js(f"(P.Tester.teleport({{x:{CX - 5},y:{FLOOR},z:{CZ - 6}}}), 1)")
        s.dbg(f"place lodge1 {CX} {GROUND} {CZ} 0")
        check("0 the Lodge stands on its snow", s.until(lambda: any(t["key"] == "lodge1" and t["built"] for t in W.things().values()), 120))
        s.dbg("wintershut")
        golems = lambda: s.js("ow.getEntities({type: 'minecraft:snow_golem'}).length")
        for part in PARTS:
            try:
                ride(s, W, part)
            except Exception:                                  # (the other rides still get their turn)
                check(f"{part}: the test itself got to the end", False, traceback.format_exc()[-900:])
        check("no snowman came alive", golems() == 0, golems())
        # (the Lodge gives away a Tumble Tube Hill, which is in another module and not in this small copy)
        errors = [e for e in s.park_errors() if "park:kit_tube_hill" not in str(e)]
        check("no content-log errors", not errors, errors[:6])
    bad = [n for n, ok in T.results if not ok]
    print(f"\n{len(T.results) - len(bad)}/{len(T.results)} checks passed")
    for n in bad:
        print("  FAILED:", n)
    return 1 if bad else 0


class World:
    def __init__(self, s):
        self.s = s
        self.open = True

    def arrive(self):
        s = self.s
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(4)
        s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick'), 1)")
        hurt_watch(s)
        # the player's head: S.look = a world yaw to hold (null: leave it), S.pitch = up (-) or down (+), or S.aim = a function that says it
        s.js("(S.look = null, S.aim = null, S.pitch = 0, mc.system.runInterval(() => { try { const y = S.aim ? S.aim() : S.look; if (y !== null) P.Tester.setRotation({x: S.pitch, y}) } catch {} }, 1), 1)")

    def things(self):
        return {x["id"]: x for x in self.s.dump()["state"]["things"]}

    def place(self, key, x, z, f, seconds=90):
        ans = self.s.dbg(f"place {key} {CX + x} {GROUND} {CZ + z} {f}")
        return self.s.until(lambda: (lambda q: q if q and q["built"] else None)(self.things().get(ans)), seconds) if isinstance(ans, int) else ans

    def mobs(self, th):
        return self.s.js(f"ow.getEntities({{tags:['park_t{th['id']}']}}).map(e => [e.typeId, ...v3(e.location), r3(e.getRotation().y), e.id])")

    def riding(self):
        return self.s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")

    def pos(self):
        return self.s.js("v3(P.Tester.location)")

    def put(self, th, *p, look=None):
        x, y, z = pt(th, *p)
        r = "" if look is None else f", {{rotation:{{x:0,y:{yaw_of(th, look)}}}}}"
        self.s.js(f"(P.Tester.teleport({{x:{x}, y:{y + 0.02}, z:{z}}}{r}), 1)")

    def look(self, yaw, pitch=0):
        self.s.js(f"(S.aim = null, S.pitch = {pitch}, S.look = {'null' if yaw is None else round(yaw, 1)}, 1)")

    def tap(self, mob, who="Tester"):
        self.s.js(f"(P.{who}.interactWithEntity(E('{mob}')), 1)")

    def hop_off(self):
        self.s.js("(P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")

    def floats_down(self, name):
        s = self.s
        s.wait(0.4)
        check(f"{name}: you float down", not self.riding() and s.js("P.Tester.getEffect('slow_falling') ? 1 : 0") == 1, self.pos())
        s.until(lambda: s.js("P.Tester.isOnGround ? 1 : 0") == 1, 40, every=0.5)
        s.wait(1)
        check(f"{name}: ...and land unhurt", hurt(s) == 0, hurt(s))


def wanted_mobs(key):
    """[(mob, own place, own yaw)] of a ride at rest."""
    if key == "husky_sled":
        L = K.lanes()
        out = [("course", K.COURSE_AT, 0), ("goodies", K.GOODIES_AT, 0)]
        for n in (0, 1):
            p = S.row_at(L[n], 0)
            d = S.row_at(L[n], L[n][0][5])
            out += [("sled", p[:3], p[3]), ("team", d[:3], d[3])]
        p = S.row_at(L[2], 0)
        return out + [("penguin", p[:3], p[3])]
    c, F = S.FLYER["centre"], S.FLYER
    row = K.flyer_rows()[0]
    return [("flake", (c[0] + K.FLAKE_OFF[0], F["rest"] + F["L"] + K.FLAKE_OFF[1], c[1] + K.FLAKE_OFF[2]), 0)] + [("chair", S.flyer_seat(row, i)[:3], S.flyer_seat(row, i)[3]) for i in range(len(S.SEAT_ANGLES))]


def mobs_right(W, th, key, name):
    want = wanted_mobs(key)

    def wrong():
        mobs = W.mobs(th)
        bad = [(short, [round(v, 2) for v in at]) for short, at, yaw in want if sum(m[0] == K.IDS[short] and math.dist(m[1:4], pt(th, *at)) < .08 and ang(m[4], yaw_of(th, yaw)) < 1.5 for m in mobs) != 1]
        return bad, len(mobs)
    W.s.until(lambda: wrong() == ([], len(want)), 25, every=1)
    got = wrong()
    return check(f"{name}: its mobs are there once, in place", got == ([], len(want)), (got, len(want)))


def outside(s, th, t):
    """Blocks standing in the ring just outside a thing (one square further than it may reach)."""
    o, (w, d) = t["over"] + 1, t["size"]
    n = 0
    for x0, z0, x1, z1 in ((-o, -o, w - 1 + o, -o), (-o, d - 1 + o, w - 1 + o, d - 1 + o), (-o, -o, -o, d - 1 + o), (w - 1 + o, -o, w - 1 + o, d - 1 + o)):
        a = world_box(th, x0, 1, z0, x1, t["high"], z1)
        n += s.js(f"notAir({', '.join(str(v) for v in a)})", timeout=60)
    return n


def ride(s, W, part):
    key = KEYS[part]
    t = THING[key]
    print(f"---- {key}", flush=True)
    ths = {}
    sites = layout(t)
    check(f"{part} 1 there is room for all four turns", len(sites) == 4, sites)
    for f, (x, z) in sites.items():
        th = W.place(key, x, z, f)
        if not check(f"{part} 1 turn {f} is built", isinstance(th, dict), "" if isinstance(th, dict) else th):
            continue
        ths[f] = th
        want = plan_counts(t)
        x0, y0, z0, x1, y1, z1 = world_box(th, -t["over"], 1, -t["over"], t["size"][0] - 1 + t["over"], t["high"], t["size"][1] - 1 + t["over"])
        full = {}
        for b, k in want.items():                             # (in layers: a big box at once takes too long)
            n = 0
            for a in range(max(-64, y0 - 2), y1 + 1, 8):
                n += s.js(f"countBlocks('{b}', {x0}, {a}, {z0}, {x1}, {min(y1, a + 7)}, {z1})", timeout=60)
            full[b] = n
        # (the ground layers under it are snow too)
        wrong = {b: (want[b], n) for b, n in full.items() if n != want[b] and b != "minecraft:snow"}
        check(f"{part} 1 ...every block of its plan is there (turn {f})", not wrong, wrong)
        n = outside(s, th, t)
        check(f"{part} 1 ...and nothing outside its squares", n == 0, n)
        mobs_right(W, th, key, f"{part} 1 turn {f}")
    if not ths:
        return
    for n, does in (("2", guests), ("3", player), ("4", again)):
        if n in PARTS[part]:
            does(s, W, part, key, t, ths)
    if "4" not in PARTS[part]:                                  # (make room for the next ride)
        for th in ths.values():
            s.dbg(f"packup {th['id']}")
            s.until(lambda: th["id"] not in W.things(), 120)


def guests(s, W, part, key, t, ths):
    s.dbg("wintershut off")
    s.dbg("fast 6")
    got = s.until(lambda: s.dbg(f"skyguest {key} 0 0"), 300, every=4)
    s.until(lambda: sum(W.things()[q["id"]]["n"] for q in ths.values()) >= 8, 200, every=4)
    check(f"{part} 2 guests ride it", got, s.dump()["guests"])
    if got:
        solid = _solid(t)
        for go in range(2):
            g = paged(s, f"skyguest {key}", "samples")
            th = next(q for q in ths.values() if q["id"] == g["id"])
            rows = g["samples"]
            step = max((math.dist(a[1:4], b[1:4]) / max(1, b[0] - a[0]), a, b) for a, b in zip(rows, rows[1:]))
            check(f"{part} 2 a guest's whole go ({len(rows)} ticks, turn {th['f']}): small steps", step[0] < .6, (round(step[0], 2), step[1], step[2]) if step[0] >= .6 else round(step[0], 2))
            check(f"{part} 2 ...queue, board, seated, off, home", g["phases"][-4:] == ["board", "seated", "off", "home"], g["phases"])
            inside = []
            for q in rows:
                x, y, z = local(th, q[1:4])
                for up in (.55, 1.1):
                    c = (math.floor(x), math.floor(y + up), math.floor(z))
                    if c in solid and c[1] > 0:
                        inside.append((c, [round(v, 2) for v in (x, y, z)], q[4]))
            check(f"{part} 2 ...never inside a block", not inside, (len(inside), inside[:4]) if inside else "")
            ent = pt(th, t["enter"][0] + 0.5, 1, t["enter"][1] + 0.5)
            check(f"{part} 2 ...ends on the entrance square", math.dist(rows[-1][1:4], ent) < 0.3, (rows[-1], ent))
            s.wait(12)
        now = W.things()
        pays = [(now[q["id"]]["n"], now[q["id"]]["cash"]) for q in ths.values()]
        check(f"{part} 2 every guest paid W${t['ticket']}", all(c == t["ticket"] * n for n, c in pays) and sum(n for n, _ in pays) >= 3, pays)
    guest_moves(s, W, part, ths)
    s.dbg("fast 1")
    s.dbg("wintershut")
    check(f"{part} 2 everybody goes home when the valley closes", s.until(lambda: s.dump()["guests"]["winter"] == 0, 300, every=3), s.dump()["guests"])
    for f, th in ths.items():
        q = s.dbg(f"sky {th['id']}")
        check(f"{part} 2 ...and no place is still taken (turn {f})", not any(q["seats"]) and not q["running"], q["seats"])


def guest_moves(s, W, part, ths):
    """The player takes a place a guest has."""
    name = f"{part} 2 the player takes a guest's place: the guest finds another one"
    end = time.time() + 300
    while time.time() < end:
        for th in ths.values():
            q = s.dbg(f"sky {th['id']}")
            i = next((i for i, g in enumerate(q["seats"]) if g == "seated" and (part == "flyer" or i % 2 == 0)), None)
            if q["running"] or i is None or q["count"] < 16:
                continue
            W.put(th, 12.4 if part == "sled" else 7.5, 1, 1.4)
            W.tap(q["mobs"][1 + (i // 2 if part == "sled" else i)])
            on = s.until(lambda: W.riding(), 2, every=.1)
            s.wait(.4)
            r = s.dbg(f"sky {th['id']}")
            if not on:
                continue
            check(name, not r["seats"][i] and r["riding"] == [[i, "Tester"]] and sum(map(bool, r["seats"])) >= 1, (i, q["seats"], r["seats"], r["riding"]))
            s.until(lambda: not W.riding(), 90, every=1)
            return
        s.wait(.2)
    check(name, False, "no guest sat still long enough to try it")


def again(s, W, part, key, t, ths):
    first = ths[min(ths)]
    # the server stops in the middle of a ride with the player on it
    get_on(s, W, part, first)
    s.until(lambda: (lambda q: q.get("phase") == "race" and q["teams"][0]["s"] > 20 or q.get("k", 0) > 120)(s.dbg(f"sky {first['id']}")), 40, every=.3)
    W.put(first, 5, 1, -3)
    s.restart()
    s.cmd("gamerule domobspawning false")
    s.dbg("raid off")
    W.arrive()
    W.put(first, 5, 1, -3)
    s.wait(8)
    for f, th in ths.items():
        mobs_right(W, th, key, f"{part} 4 after a restart in the middle of a ride, turn {f}")
    # (the first one goes while the player is on it)
    hurt_reset(s)
    get_on(s, W, part, first)
    s.until(lambda: (lambda q: q.get("phase") == "race" and q["teams"][0]["s"] > 12 or q.get("k", 0) > 230)(s.dbg(f"sky {first['id']}")), 40, every=.3)
    was = W.riding(), round(W.pos()[1] - first["y"], 1)
    for f, th in ths.items():
        say = s.dbg(f"packup {th['id']}")
        if th is first:
            s.wait(1)
            s.until(lambda: s.js("P.Tester.isOnGround ? 1 : 0") == 1, 40, every=0.5)
            s.wait(1)
            check(f"{part} 4 packed up while the player rides it: down again unhurt", was[0] and not W.riding() and hurt(s) == 0, (was, W.pos(), hurt(s)))
        gone = s.until(lambda: th["id"] not in W.things(), 120)
        check(f"{part} 4 turn {f} is packed up", say is None and gone, say)
        w, d = t["size"]
        x0, y0, z0, x1, y1, z1 = world_box(th, -t["over"], 1, -t["over"], w - 1 + t["over"], t["high"], d - 1 + t["over"])
        left = sum(s.js(f"notAir({x0}, {a}, {z0}, {x1}, {min(y1, a + 7)}, {z1})", timeout=60) for a in range(y0, y1 + 1, 8))
        gx0, gy, gz0, gx1, _, gz1 = world_box(th, 0, 0, 0, w - 1, 0, d - 1)
        snow = s.js(f"countBlocks('minecraft:snow', {gx0}, {gy}, {gz0}, {gx1}, {gy}, {gz1})")
        s.wait(1)
        mobs = W.mobs(th)
        check(f"{part} 4 ...nothing is left, the snow is whole", left == 0 and snow == w * d and not mobs, (left, snow, w * d, mobs[:3]))


# ================================================================ the player
def get_on(s, W, part, th, n=0, who="Tester"):
    """Tap sled / chair n of a ride that waits. -> the ride's state"""
    s.until(lambda: not s.dbg(f"sky {th['id']}")["running"], 90, every=.5)
    s.wait(1.8)
    s.js(f"(P.{who}.teleport({{x:{pt(th, 12.4, 1, 1.4)[0] if part == 'sled' else pt(th, 7.5, 1, .9)[0]}, y:{pt(th, 0, 1, 0)[1]}, z:{pt(th, 12.4, 1, 1.4)[2] if part == 'sled' else pt(th, 7.5, 1, .9)[2]}}}), 1)")
    s.wait(.3)
    q = s.dbg(f"sky {th['id']}")
    W.tap(q["mobs"][1 + n], who)
    if who == "Tester":
        s.until(lambda: W.riding(), 5, every=.2)
    return q


def player(s, W, part, key, t, ths):
    (play_sled if part == "sled" else play_flyer)(s, W, ths)
    W.look(None)


def log_of(s, th, key):
    log = paged(s, f"skylog {key}", "rows", extra="Tester")
    return log if log and log["id"] == th["id"] else None


def steer_to_biscuits(s, th, lane):
    """The simulated player looks at the side where the next biscuit lies (or away from a lonely snow heap)."""
    L = K.lanes()[lane]
    spots = [[round(v, 1) for v in pt(th, *S.row_at(L, a)[:3])[::2]] for a in S.SLOT_AT]
    mobs = s.dbg(f"sky {th['id']}")["mobs"]
    s.js(f"(S.sl = {str(spots).replace(' ', '')}, S.good = E('{mobs[0]}'), S.sled = E('{mobs[1 + lane]}'), 1)")
    s.js(f"(S.code = (i) => Math.floor(S.good.getProperty('park:g' + ({lane * 2} + (i > 4 ? 1 : 0))) / 7 ** (i % 5)) % 7, 1)")
    s.js("(S.next = (x, z) => S.sl.map((q, i) => [Math.hypot(q[0] - x, q[1] - z), i]).sort((a, b) => a[0] - b[0])[0][1], 1)")
    s.js("(S.aim = () => { const l = S.sled.location, y = S.sled.getRotation().y, r = y / 57.3; return y + 45 * [0, -1, 1, 1, -1, -1, 1][S.code(S.next(l.x - 4.6 * Math.sin(r), l.z + 4.6 * Math.cos(r)))]; }, 1)")


def play_sled(s, W, ths):
    key, L = "husky_sled", K.lanes()
    wins = []
    for f, th in ths.items():
        lane = f % 2
        for how in ("biscuits", "left", "right", "straight on") if f == min(ths) else ("biscuits",):
            name = f"sled 3 turn {f}, looking for {how}" if how == "biscuits" else f"sled 3 turn {f}, looking {how}"
            hurt_reset(s)
            get_on(s, W, "sled", th, lane)
            if not check(f"{name}: a tap and you sit in the sled", W.riding() == K.IDS["sled"], W.riding()):
                continue
            if how == "biscuits":
                steer_to_biscuits(s, th, lane)
            else:
                s.js(f"(S.sled = E('{s.dbg('sky ' + str(th['id']))['mobs'][1 + lane]}'), S.aim = () => S.sled.getRotation().y + {dict(left=-60, right=60).get(how, 0)}, 1)")
            t0 = s.dbg(f"sky {th['id']}")["trip"]
            s.until(lambda: s.dbg(f"sky {th['id']}")["phase"] == "treat", 80, every=.5)
            q = s.dbg(f"sky {th['id']}")
            acts = s.js(f"[E('{q['mobs'][3]}').getProperty('park:act'), E('{q['mobs'][4]}').getProperty('park:act')]")
            check(f"{name}: at the end the huskies get their treat, everybody has a place", acts == [2, 2] and sorted(q["order"]) == [0, 1, 2], (acts, q["order"], q["phase"]))
            s.until(lambda: not W.riding(), 20, every=.3)
            s.wait(.8)
            W.look(None)
            log = log_of(s, th, key)
            if not check(f"{name}: a whole race", log and len(log["rows"]) > 400 and log["rows"][-1][5] >= K.DASH_GO["laps"] * S.LAP - 6, log and (log["n"], log["rows"][-1])):
                continue
            rows = log["rows"]
            step = max(math.dist(a[1:4], b[1:4]) / max(1, b[0] - a[0]) for a, b in zip(rows, rows[1:]))
            off = 0
            for a, b in zip(rows, rows[1:]):                      # (the player's place is read a tick late)
                near = []
                for r in (a, b):
                    p = S.row_at(L[lane], r[5], r[6])
                    e = S.SLED["places"][0]
                    near.append(math.dist(local(th, b[1:4])[::2], (p[0] - math.sin(math.radians(p[3])) * e, p[2] + math.cos(math.radians(p[3])) * e)))
                off = max(off, min(near))
            check(f"{name}: ...small steps, in the sled's front all the way ({len(rows) / 20:.0f} s)", step < .6 and off < .3, (round(step, 2), round(off, 2)))
            side = sum(r[6] for r in rows[60:-60]) / len(rows[60:-60])
            got, heaps = log["got"][lane], log["heaps"][lane]
            wins.append((how, log["order"].index(lane) + 1))
            print(f"    {how}: place {log['order'].index(lane) + 1}, biscuits {log['got']}, heaps {log['heaps']}, order {log['order']}, mostly {side:.2f} to the side", flush=True)
            if how == "biscuits":
                check(f"{name}: ...whoever looks at the biscuits gets most of them and few heaps", got >= 16 and heaps <= 5, (got, heaps))
            elif how == "straight on":
                check(f"{name}: ...the sled stays in the middle and gets nothing", abs(side) < .06 and got == 0 and heaps == 0, (side, got, heaps))
            else:
                check(f"{name}: ...the sled goes there", (side < -.6) if how == "left" else (side > .6), side)
            here = local(th, W.pos())
            check(f"{name}: ...put down on the planks in front, unhurt", any(math.dist(here, p) < .4 for p in K.DASH_GO["exit"]) and hurt(s) == 0, (here, hurt(s)))
            mobs_right(W, th, key, f"{name}, afterwards")
    print("    places:", wins, flush=True)
    th = ths[min(ths)]
    # pet a husky
    W.put(th, 15.5, 1, 2.4)
    s.wait(.5)
    q = s.dbg(f"sky {th['id']}")
    W.tap(q["mobs"][3])
    s.wait(.4)
    r = s.dbg(f"sky {th['id']}")
    act = s.js(f"E('{q['mobs'][3]}').getProperty('park:act')")
    check("sled 3 a tap pets a husky (once), it hops", r["pets"] == q["pets"] + 1 and act == 3, (q["pets"], r["pets"], act))
    s.wait(3)
    act = s.js(f"E('{q['mobs'][3]}').getProperty('park:act')")
    check("sled 3 ...and sits down again", act == 0, act)
    # a friend on the back seat; the player gets off half way, the race goes on
    x, y, z = pt(th, 12.4, 1, 1.4)
    s.js(f"spawn('Buddy', {x}, {y}, {z})")
    s.wait(3)
    hurt_reset(s)
    get_on(s, W, "sled", th, 0)
    get_two = s.dbg(f"sky {th['id']}")
    W.tap(get_two["mobs"][1], "Buddy")
    s.wait(.5)
    q = s.dbg(f"sky {th['id']}")
    check("sled 3 a friend sits down behind you", q["riding"] == [[0, "Tester"], [1, "Buddy"]], q["riding"])
    s.until(lambda: s.dbg(f"sky {th['id']}")["teams"][0]["s"] > 26, 40, every=.3)
    W.hop_off()
    s.wait(1.5)
    check("sled 3 getting off half way: unhurt", not W.riding() and hurt(s) == 0, (W.riding(), hurt(s), local(th, W.pos())))
    over = s.until(lambda: not s.dbg(f"sky {th['id']}")["running"], 70, every=.5)
    s.wait(.6)
    here = local(th, s.js("v3(P.Buddy.location)"))
    check("sled 3 ...the race goes on to its end, the friend is put on the planks", over and any(math.dist(here, p) < .4 for p in K.DASH_GO["exit"]), here)
    s.js("(P.Buddy.disconnect(), 1)")


def play_flyer(s, W, ths):
    key, F = "snow_flyer", S.FLYER
    rows0 = K.flyer_rows()
    chair = {f: (f * 5 + 1) % len(S.SEAT_ANGLES) for f in ths}
    heights = {}
    for f, th in ths.items():
        for how, pitch in (("up", -50), ("down", 50), ("level", 0)) if f == min(ths) else (("up", -50),) if f % 2 else (("down", 50),):
            name = f"flyer 3 turn {f}, looking {how}"
            hurt_reset(s)
            i = chair[f]
            get_on(s, W, "flyer", th, i)
            if not check(f"{name}: a tap and you sit in the chair", W.riding() == K.IDS["chair"], W.riding()):
                continue
            W.look(0, pitch)
            top = s.until(lambda: s.dbg(f"sky {th['id']}")["k"] > 250, 40, every=.3)
            glit = s.dbg(f"sky {th['id']}")["glitter"]
            s.until(lambda: not W.riding(), 40, every=.4)
            s.wait(.8)
            W.look(None)
            log = log_of(s, th, key)
            if not check(f"{name}: a whole flight, with glitter at the top", top and log and len(log["rows"]) > len(rows0) - 6 and glit > 0, log and (log["n"], glit)):
                continue
            rows = log["rows"]
            step = max(math.dist(a[1:4], b[1:4]) / max(1, b[0] - a[0]) for a, b in zip(rows, rows[1:]))
            off = 0
            for a, b in zip(rows, rows[1:]):
                x, y, z = local(th, b[1:4])                       # (the game says a rider is .52 under the seat's top: .12 of it is the seat's place)
                off = max(off, min(math.dist((x, y + .52, z), S.flyer_seat(rows0[r[0]], i, r[5])[:3]) for r in (a, b)))
            check(f"{name}: ...small steps, on the chair all the way", step < .5 and off < .1, (round(step, 2), round(off, 2)))
            mid = [r for r in rows if 210 < r[0] < 330]
            own = sum(r[5] for r in mid) / len(mid)
            heights[f, how] = sum(local(th, r[1:4])[1] for r in mid) / len(mid)
            check(f"{name}: ...the chair follows the look", own > .85 if how == "up" else own < -.85 if how == "down" else abs(own) < .05, round(own, 2))
            here = local(th, W.pos())
            check(f"{name}: ...put down in front, unhurt", math.dist(here, K.FLYER_GO["platform"]) < .4 and hurt(s) == 0, (here, hurt(s)))
            mobs_right(W, th, key, f"{name}, afterwards")
    f = min(ths)
    if all((f, h) in heights for h in ("up", "down", "level")):
        u, d, m = (heights[f, h] for h in ("up", "down", "level"))
        check("flyer 3 looking up flies higher, looking down lower", u > m + .5 and d < m - .5, (round(u, 2), round(m, 2), round(d, 2)))
    th = ths[f]
    hurt_reset(s)
    get_on(s, W, "flyer", th, 0)
    s.until(lambda: s.dbg(f"sky {th['id']}")["k"] > 260, 40, every=.3)
    high = W.pos()[1] - th["y"]
    W.hop_off()
    W.floats_down(f"flyer 3 getting off {high:.0f} blocks up")
    s.until(lambda: not s.dbg(f"sky {th['id']}")["running"], 60, every=.5)
    mobs_right(W, th, key, "flyer 3 the flight went on without the player: afterwards")


if __name__ == "__main__":
    t0 = time.time()
    code = main()
    print(f"({time.time() - t0:.0f} s)")
    sys.exit(code)
