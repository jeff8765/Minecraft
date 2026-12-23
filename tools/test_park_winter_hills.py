"""Water Park tests: the winter park's snowy hills (tools/park/things/winter_hills.py, scripts/brains/winter_hills.js, look.js).
A flat world, one simulated player who really turns its head to steer, a private copy of the add-on.

    python tools/server_slot.py --out <log> tools/test_park_winter_hills.py [server-folder] [port] [rides]
        rides: tube ski avalanche (all if left out); tube:24 = of that ride only parts 2 and 4 (1 always)

Of each ride: 1 built as planned in all four turns, its mobs once and in place; 2 guests ride and pay, take small steps, never go through a
block, end on the entrance square; 3 the player: rides, steers by looking, lands unhurt, gets off up high; 4 a restart (nothing doubled),
packing up (also with the player on it) leaves nothing, no content-log errors.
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
from park import plan  # noqa: E402
from park.things import winter_hills as H, winter_lodge_stub  # noqa: E402
from park.things.thrill import _solid  # noqa: E402
import test_park_coasters as T  # noqa: E402
from test_park_coasters import check, pt, yaw_of, ang, plan_counts, world_box, paged, hurt, hurt_reset, hurt_watch  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_winter_hills"
RIDES = [a for a in ARGS if a.split(":")[0] in ("tube", "ski", "avalanche")] or ["tube", "ski", "avalanche"]
args = [a for a in ARGS if a not in RIDES]
PARTS = {a.split(":")[0]: a.split(":")[1] if ":" in a else "234" for a in RIDES}
SERVER, PORT = args[0] if args else "server_animals", int(args[1]) if len(args) > 1 else 19470
CX, CZ, HALF = 112, 0, 44
KEYS = {"tube": "tube_hill", "ski": "ski_slalom", "avalanche": "avalanche"}
THING = {t["key"]: plan.check(t) for t in H.THINGS}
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
                if a[0] < -HALF + 1 or a[1] < -HALF + 1 or a[2] > HALF - 1 or a[3] > HALF - 1 or any(a[0] <= q[2] + 2 and a[2] >= q[0] - 2 and a[1] <= q[3] + 2 and a[3] >= q[1] - 2 for q in taken):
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
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,slides,coasters,thrill,winter_lodge_stub,winter_hills", "--addon", str(ADDON)], capture_output=True, text=True)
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
        errors = s.park_errors()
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
        # the player's head: S.look = a world yaw to hold (null: leave it), or S.aim = a function that says it
        s.js("(S.look = null, S.aim = null, mc.system.runInterval(() => { try { const y = S.aim ? S.aim() : S.look; if (y !== null) P.Tester.setRotation({x: 0, y}) } catch {} }, 1), 1)")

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

    def look(self, yaw):
        self.s.js(f"(S.aim = null, S.look = {'null' if yaw is None else round(yaw, 1)}, 1)")

    def hop_off(self):
        self.s.js("(P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")

    def floats_down(self, name):
        s = self.s
        s.wait(0.4)
        check(f"{name}: you float down", not self.riding() and s.js("P.Tester.getEffect('slow_falling') ? 1 : 0") == 1, self.pos())
        s.until(lambda: s.js("P.Tester.isOnGround ? 1 : 0") == 1, 40, every=0.5)
        s.wait(1)
        check(f"{name}: ...and land unhurt", hurt(s) == 0, hurt(s))


def fixed_mobs(key):
    """[(mob, how many, own place of the first, own yaw)] of a ride at rest."""
    if key == "tube_hill":
        return [("tube_snow", 1, H.TUBE_ORIGIN, 0)]
    if key == "ski_slalom":
        return [("ski_snow", 1, H.SKI_ORIGIN, 0), ("lift", 1, H.LIFT_ORIGIN, 0), ("penguins", 1, (H._S["penguin_x"], 1, 11), -90), ("chair", 8, None, 0)]
    return [("track_a", 1, H.AV_ORIGIN, 0), ("track_b", 1, H.AV_ORIGIN, 0), ("track_c", 1, H.AV_ORIGIN, 0), ("signs", 1, H.SIGNS_AT, 0), ("yeti", 1, H.YETI_AT, 180), ("car", 4, H.av_rides()["frames"][0][0][:3], None)]


def mobs_right(W, th, key, name):
    mobs, bad, n = W.mobs(th), [], 0
    for short, count, at, yaw in fixed_mobs(key):
        m = [q for q in mobs if q[0] == H.IDS[short]]
        n += count
        ok = len(m) == count and (at is None or any(math.dist(q[1:4], pt(th, *at)) < .06 and (yaw is None or ang(q[4], yaw_of(th, yaw)) < 1.5) for q in m))
        if not ok:
            bad.append((short, len(m), count, m[:1]))
    check(f"{name}: its mobs are there once, in place", not bad and len(mobs) == n, (bad, len(mobs), n))


def ride(s, W, part):
    key = KEYS[part]
    t = THING[key]
    print(f"---- {key}", flush=True)
    # ---- 1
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
        # (the ground layers under it are snow too: count that one from y 1 up only)
        wrong = {b: (want[b], n) for b, n in full.items() if n != want[b] and b != "minecraft:snow"}
        check(f"{part} 1 ...every block of its plan is there (turn {f})", not wrong, wrong)
        s.wait(3)
        mobs_right(W, th, key, f"{part} 1 turn {f}")
    if not ths:
        return
    for n, does in (("2", guests), ("3", player), ("4", again)):
        if n in PARTS[part]:
            does(s, W, part, key, t, ths)


def guests(s, W, part, key, t, ths):
    s.dbg("wintershut off")
    s.dbg("fast 6")
    s.js("(S.t0 = mc.system.currentTick, 1)")
    got = s.until(lambda: s.dbg(f"hillsguest {key} 0 0") if key != "avalanche" else s.dbg(f"coasterguest {key} 0 0"), 300, every=4)
    s.until(lambda: sum(W.things()[q["id"]]["n"] for q in ths.values()) >= 8, 200, every=4)
    check(f"{part} 2 guests ride it", got, s.dump()["guests"])
    if got:
        solid = _solid(t)
        for go in range(2):
            g = paged(s, f"{'coasterguest' if key == 'avalanche' else 'hillsguest'} {key}", "samples")
            th = next(q for q in ths.values() if q["id"] == g["id"])
            rows = g["samples"]
            step = max((math.dist(a[1:4], b[1:4]) / max(1, b[0] - a[0]), a, b) for a, b in zip(rows, rows[1:]))
            check(f"{part} 2 a guest's whole go ({len(rows)} ticks, turn {th['f']}): small steps", step[0] < .9, (round(step[0], 2), step[1][:4], step[2][:4]) if step[0] >= .9 else round(step[0], 2))
            inside = []
            for q in rows:
                x, y, z = local(th, q[1:4])
                for up in (.55, 1.1):
                    c = (math.floor(x), math.floor(y + up), math.floor(z))
                    if c in solid and c[1] > 0:
                        inside.append((c, [round(v, 2) for v in (x, y, z)], q[4]))
            check(f"{part} 2 ...never inside a block", not inside, (len(inside), inside[:4]) if inside else "")
            ent = pt(th, t["enter"][0] + 0.5, 1, t["enter"][1] + 0.5)
            check(f"{part} 2 ...ends on the entrance square", math.dist(rows[-1][1:4], ent) < 0.3, g["phases"])
            s.wait(12)
        now = W.things()
        pays = [(now[q["id"]]["n"], now[q["id"]]["cash"]) for q in ths.values()]
        check(f"{part} 2 every guest paid W${t['ticket']}", all(c == t["ticket"] * n for n, c in pays) and sum(n for n, _ in pays) >= 3, pays)
        if key == "ski_slalom":
            sc = [v for q in ths.values() for v in s.dbg(f"hills {q['id']}")["scores"]]
            check("ski 2 guests get most of the gates, and now and then miss one", sc and 6 < sum(sc) / len(sc) < 10, sc)
    if key != "ski_slalom":                                    # a heap of snow on the head for ten seconds
        hats = lambda: s.js("ow.getEntities({type: 'park:guest'}).filter(e => e.getProperty('park:hat') === 3).map(e => e.id)")
        on = s.until(hats, 120, every=.5)
        check(f"{part} 2 a guest gets a heap of snow on the head", on, on)
        if on:
            s.wait(12)
            still = s.js(f"ow.getEntities({{type: 'park:guest'}}).filter(e => e.id === '{on[0]}').map(e => e.getProperty('park:hat'))")
            check(f"{part} 2 ...and it is gone a little later", still in ([], [0]), still)
    s.dbg("fast 1")
    s.dbg("wintershut")
    check(f"{part} 2 everybody goes home when the valley closes", s.until(lambda: s.dump()["guests"]["winter"] == 0, 240, every=3), s.dump()["guests"])


def player(s, W, part, key, t, ths):
    {"tube": play_tube, "ski": play_ski, "avalanche": play_avalanche}[part](s, W, ths)
    W.look(None)


def again(s, W, part, key, t, ths):
    first = ths[min(ths)]
    W.put(first, 5, 1, -3)
    s.restart()
    s.cmd("gamerule domobspawning false")
    s.dbg("raid off")
    W.arrive()
    W.put(first, 5, 1, -3)
    s.wait(8)
    for f, th in ths.items():
        mobs_right(W, th, key, f"{part} 4 after a restart, turn {f}")
    # (the first one goes while the player is up on it)
    hurt_reset(s)
    if part == "tube":
        W.put(first, 6, 6, 13.6, look=180)
        s.until(lambda: W.riding(), 5, every=.1)
        s.wait(2.5)
    elif part == "ski":
        W.put(first, H.SKI_GO["board_x"], 1, H.SKI_GO["up_z"], look=-90)
        s.until(lambda: W.riding() and W.pos()[1] - first["y"] > 8, 40, every=.2)
    else:
        W.put(first, *H.AV_GO["platform"], look=0)
        s.wait(1.8)
        s.js(f"(P.Tester.interactWithEntity(E('{s.dbg('coaster ' + str(first['id']))['cars'][0][7]}')), 1)")
        s.until(lambda: W.riding() and W.pos()[1] - first["y"] > 15, 40, every=.2)
    was = W.riding(), round(W.pos()[1] - first["y"], 1)
    for f, th in ths.items():
        say = s.dbg(f"packup {th['id']}")
        if th is first:
            s.until(lambda: s.js("P.Tester.isOnGround ? 1 : 0") == 1, 40, every=0.5)
            s.wait(1)
            check(f"{part} 4 packed up while the player is up on it: down again unhurt", was[0] and not W.riding() and hurt(s) == 0, (was, W.pos(), hurt(s)))
        gone = s.until(lambda: th["id"] not in W.things(), 90)
        check(f"{part} 4 turn {f} is packed up", say is None and gone, say)
        w, d = t["size"]
        x0, y0, z0, x1, y1, z1 = world_box(th, -t["over"], 1, -t["over"], w - 1 + t["over"], t["high"], d - 1 + t["over"])
        left = sum(s.js(f"notAir({x0}, {a}, {z0}, {x1}, {min(y1, a + 7)}, {z1})", timeout=60) for a in range(y0, y1 + 1, 8))
        gx0, gy, gz0, gx1, _, gz1 = world_box(th, 0, 0, 0, w - 1, 0, d - 1)
        snow = s.js(f"countBlocks('minecraft:snow', {gx0}, {gy}, {gz0}, {gx1}, {gy}, {gz1})")
        s.wait(1)
        mobs = W.mobs(th)
        kinds = {}
        for a in range(y0, y1 + 1, 8) if left else ():
            for b in ("snow_layer", "snow", "spruce_leaves", "spruce_log", "packed_ice", "white_wool"):
                kinds[b] = kinds.get(b, 0) + s.js(f"countBlocks('minecraft:{b}', {x0}, {a}, {z0}, {x1}, {min(y1, a + 7)}, {z1})", timeout=60)
        check(f"{part} 4 ...nothing is left, the snow is whole", left == 0 and snow == w * d and not mobs, (left, snow, w * d, mobs[:3], kinds))


# ================================================================ the player
def play_tube(s, W, ths):
    G = H.TUBE_GO
    for f, th in ths.items():
        for name, lane, look, want in (("looking right from the first lane", 0, 45, [0, 1, 2]), ("looking left from the last lane", 2, -45, [2, 1, 0]), ("looking straight on in the bumpy lane", 1, 0, [1])):
            if f % 2 and look == 0:
                continue
            hurt_reset(s)
            W.look(yaw_of(th, 180 + look))
            W.put(th, G["lanes"][lane], 6, 13.6, look=180 + look)
            on = s.until(lambda: W.riding() == H.IDS["tube"], 5, every=.2)
            s.until(lambda: not W.riding(), 25, every=.3)
            s.wait(.6)
            log = paged(s, "hillslog tube_hill", "samples")
            ok = log and log["ok"] and log["id"] == th["id"]
            check(f"tube 3 turn {f}, {name}: lanes {want}", on and ok and log["lanes"] == want, (on, log and (log["ok"], log["lanes"])))
            if not ok:
                continue
            rows = [q for q in log["samples"]]
            step = max(math.dist(a[1:4], b[1:4]) / max(1, b[0] - a[0]) for a, b in zip(rows, rows[1:]))
            down = [local(th, q[1:4]) for q in rows if q[4] == 1]
            sway = sum(p[0] - G["lanes"][want[-1]] for p in down[12:40]) / 28
            check("tube 3 ...the look leans the tube to that side" if look else "tube 3 ...straight on stays in the middle", (sway > .15 if look > 0 else sway < -.15 if look < 0 else abs(sway) < .05), round(sway, 2))
            check(f"tube 3 ...small steps ({len(rows)} ticks)", step < .75, round(step, 2))
            here = local(th, W.pos())
            check("tube 3 ...put down in front of the hill, unhurt", math.dist(here, (G["lanes"][want[-1]], 1, G["out_z"])) < .4 and hurt(s) == 0, (here, hurt(s)))
            s.wait(1.6)
    th = ths[min(ths)]
    W.look(yaw_of(th, 180))
    for name, wait in (("while picking a lane", .5), ("half way down", 3.2)):
        hurt_reset(s)
        W.put(th, 6, 6, 13.6, look=180)
        s.until(lambda: W.riding(), 5, every=.1)
        s.wait(wait)
        W.hop_off()
        s.wait(2)
        q = s.dbg(f"hills {th['id']}")
        check(f"tube 3 getting off {name}: unhurt, the tube goes, the lane is free again", not W.riding() and hurt(s) == 0 and q["tubes"] == 0 and not any(q["hold"]), (q, W.pos()))
        W.put(th, 5, 1, -3)
        s.wait(1)


def ski_down(s, W, th, how, name):
    """Up with the chair and down again. how: "gates" (turn the head to the next gate) or a fixed angle. -> the log"""
    G = H.SKI_GO
    hurt_reset(s)
    W.look(yaw_of(th, -90))
    W.put(th, G["board_x"], 1, G["up_z"], look=-90)
    on = s.until(lambda: W.riding() == H.IDS["chair"], 12, every=.2)
    check(f"ski 3 {name}: a chair scoops you up from the mat", on, W.pos())
    if not on:
        return None
    a, d = yaw_of(th, 90), W.pos()
    if how == "gates":
        # where the next gate is from here, as a world yaw
        s.js("(S.g = " + str([[round(v, 2) for v in pt(th, x, 1, z)[::2]] for x, z in G["gates"]]).replace(" ", "") + ", 1)")
        dx, dz = T.turn(-1, 0, th["f"])
        s.js(f"(S.aim = () => {{ const l = P.Tester.location; const f = (q) => (q[0] - l.x) * {dx} + (q[1] - l.z) * {dz}; const q = S.g.find((q) => f(q) > 0.25); "
             f"return q ? Math.atan2(l.x - q[0], q[1] - l.z) * 57.3 : {a}; }}, 1)")
    else:
        W.look(a + how)
    up = s.until(lambda: W.riding() == H.IDS["skis"], 30, every=.3)
    check(f"ski 3 {name}: ...and at the top you stand on skis", up, (W.riding(), local(th, W.pos())))
    s.until(lambda: not W.riding(), 30, every=.3)
    s.wait(.8)
    log = paged(s, "hillslog ski_slalom", "samples")
    ok = log and log["ok"] and log["id"] == th["id"]
    check(f"ski 3 {name}: all the way down", ok, log and (log["ok"], log.get("hits"), log["gates"]))
    if ok:
        rows = log["samples"]
        step = max(math.dist(p[1:4], q[1:4]) / max(1, q[0] - p[0]) for p, q in zip(rows, rows[1:]))
        off = max(math.dist(local(th, q[1:4])[::2], (q[4], q[6])) for q in rows[5:])
        here = local(th, W.pos())
        check(f"ski 3 {name}: ...small steps, on the skis, put down unhurt", step < .7 and off < .5 and math.dist(here, G["land"]) < .5 and hurt(s) == 0, (round(step, 2), round(off, 2), here, hurt(s)))
        print(f"    {name}: {log['hits']} of 10 gates {log['gates']}, {len(rows) / 20:.1f} s", flush=True)
    return log


def play_ski(s, W, ths):
    G = H.SKI_GO
    for f, th in ths.items():
        log = ski_down(s, W, th, "gates", f"turn {f}, looking at the gates")
        check(f"ski 3 turn {f}: whoever looks at the gates gets 9 or 10 of them", log and log.get("hits", 0) >= 9, log and log.get("hits"))
        s.wait(1.5)
    th = ths[min(ths)]
    a = ski_down(s, W, th, 0, "looking straight on")
    b = ski_down(s, W, th, 60, "looking hard to the right")
    c = ski_down(s, W, th, -60, "looking hard to the left")
    if a and b and c:
        za, zb, zc = (min(q["samples"], key=lambda r: abs(r[4] - 20))[6] for q in (a, b, c))
        check("ski 3 looking right goes right, looking left goes left", zb < za - 1.5 and zc > za + 1.5, (za, zb, zc))
        check("ski 3 without steering you miss some gates", max(q["hits"] for q in (a, b, c)) < 10, [q["hits"] for q in (a, b, c)])
    # off the chair up high; off the skis
    hurt_reset(s)
    W.look(yaw_of(th, -90))
    W.put(th, G["board_x"], 1, G["up_z"], look=-90)
    s.until(lambda: W.riding(), 12, every=.2)
    s.until(lambda: W.pos()[1] - th["y"] > 9, 20, every=.2)
    W.hop_off()
    W.floats_down("ski 3 getting off the chair up high")
    W.put(th, 30.2, 13, 11, look=90)
    s.until(lambda: W.riding() == H.IDS["skis"], 6, every=.2)
    s.wait(3.4)
    W.hop_off()
    s.wait(3)
    q = s.dbg(f"hills {th['id']}")
    check("ski 3 getting off the skis on the hill: unhurt, the skis are gone", not W.riding() and hurt(s) == 0 and not q["runs"] and q["skis"] == 0, (q["runs"], q["skis"], local(th, W.pos())))


def play_avalanche(s, W, ths):
    G, R = H.AV_GO, H.av_rides()
    state = lambda th: s.dbg(f"coaster {th['id']}")

    def get_in(th):
        s.until(lambda: not state(th)["running"], 70, every=.5)
        W.put(th, *G["platform"], look=0)
        s.wait(1.8)
        hurt_reset(s)
        s.js(f"(P.Tester.interactWithEntity(E('{state(th)['cars'][0][7]}')), 1)")
        return s.until(lambda: W.riding() == H.IDS["car"], 5, every=.2)
    for f, th in ths.items():
        for way, turn in (("left", -40), ("right", 40)) if f in (0, 1) else (("right", 40),) if f == 2 else (("left", -40),):
            W.look(None)
            name = f"avalanche 3 turn {f}, looking {way}"
            if not check(f"{name}: you sit in the front car", get_in(th), W.riding()):
                continue
            W.look(yaw_of(th, -90 + turn))
            s.until(lambda: state(th)["running"], 10, every=.2)
            chase, coats, acts = [], 0, set()
            end = time.time() + 70
            while time.time() < end:
                q = s.dbg(f"hills {th['id']}")
                if not q["running"]:
                    break
                acts.add(q["act"])
                coats = max(coats, q["coats"])
                if q["gap"] is not None:                       # (the train looks up its cars again every 3 s: nothing to measure just then)
                    chase.append((q["k"], q["gap"]))
                s.wait(.15)
            s.wait(.8)
            q = s.dbg(f"hills {th['id']}")
            check(f"{name}: ...the train goes that way because of you", q["choices"] and q["choices"][-1] == [way, "player"], q["choices"])
            log = paged(s, "coasterlog avalanche", "rows")
            mine = paged(s, "coasterlog avalanche", "rows", extra="Tester")
            fr = R["frames"]
            off = max(min(math.dist(r[1:4], pt(th, *fr[min(max(0, r[0] - d), len(fr) - 1)][0][:3])) for d in (0, 1)) for r in log["rows"])
            ticks = len(R["ways"]["a" if way == "left" else "b"]["s"])
            check(f"{name}: ...along the planned line, {ticks / 20:.0f} s", off < .06 and abs(len(log["rows"]) - ticks) < 6, (round(off, 3), len(log["rows"]), ticks))
            step = max(math.dist(a[1:4], b[1:4]) / max(1, b[0] - a[0]) for a, b in zip(mine["rows"], mine["rows"][1:]))
            check(f"{name}: ...you stay in it all the way, no jumps", len(mine["rows"]) > ticks - 6 and step < .95, (len(mine["rows"]), round(step, 2)))
            check(f"{name}: ...the yeti sleeps, sniffs, sneezes, says oops", acts == {0, 1, 2, 3}, acts)
            poof = R["poof"][0 if way == "left" else 1]
            near = [d for k, d in chase if R["go"] + 5 < k < poof - 8]
            check(f"{name}: ...the avalanche chases the last car, never touching it before the POOF", len(near) > 20 and min(near) > 2 and max(near) < 9, (len(near), near and (min(near), max(near))))
            check(f"{name}: ...a snow coat at the end, gone again at the station", coats == 1 and q["coats"] == 0 and q["ava"] is None, (coats, q["coats"], q["ava"]))
            check(f"{name}: ...put on the platform, unhurt", not W.riding() and math.dist(W.pos(), pt(th, *G["platform"])) < .7 and hurt(s) == 0, (local(th, W.pos()), hurt(s)))
    th = ths[min(ths)]
    W.look(None)
    on = get_in(th)
    s.until(lambda: state(th)["k"] > R["stop"] + 30, 40, every=.2)
    W.hop_off()
    s.wait(1)
    check("avalanche 3 getting off beside the yeti: unhurt", on and not W.riding() and hurt(s) == 0, local(th, W.pos()))
    get_in(th)
    s.until(lambda: state(th)["k"] > R["go"] + 28, 40, every=.1)
    W.hop_off()
    W.floats_down("avalanche 3 getting off in the big drop")
    s.until(lambda: not state(th)["running"], 60, every=.5)


if __name__ == "__main__":
    t0 = time.time()
    code = main()
    print(f"({time.time() - t0:.0f} s)")
    sys.exit(code)
