"""Water Park tests: the pools, food and decorations module (tools/park/things/pools.py, scripts/brains/pools.js).
A flat world raised into a 6-block-deep plateau (the pools dig down), one simulated player, the Grand Entrance.
Numbers come from the things' own entries.

Usage: python tools/test_park_pools.py [a|b|all] [--keep]
(builds its own copy first: python tools/make_park.py --things starter,pools --addon _work/park_pools)

  part a (pools at work)
    1  every thing is built as planned at four different turns (block counts from the plan itself)
    2  helpers: one at each food stand and on the Lifeguard Chair, the Wave Pool's wave mob once; points and stars add up
    3  guests use every pool and food stand and pay; a Bench seats a guest
    4  a swimmer swims along a lane just under the water's top, in small steps; kids splash in the shallow end
    5  a diver climbs the tower, goes out along the board, jumps into the water and comes back to the entrance
    6  only grown-ups in the Hot Tub, sitting with their heads out of the water
    7  the horn blows: a wave rolls from the deep end to the beach and the guests bob up
    8  a minute later no water has leaked out of anything
  part b (the player, packing up, a restart)
    9  tapping the Ice Cream Stand and the Snack Bar gives a treat; a treat can be eaten
   10  the player can climb the diving tower's ladder and jump in from the board without getting hurt
   11  a server restart keeps everything and does not double the helpers or the wave
   12  packing things up takes every block and mob away and gives the ground and the kit back
   13  no content-log errors
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND  # noqa: E402
from park import core_gen as C  # noqa: E402
from park.people import STAFF_ID, POSES  # noqa: E402
from park.plan import Table  # noqa: E402
from park.things import pools as PO, starter as ST  # noqa: E402
from park import pools_models as M  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_pools"
PART = next((a for a in sys.argv[1:] if a in ("a", "b", "all")), "all")
GY = GROUND + 6            # the plateau's top grass block
FL = GY + 1                # you stand here
_tab = Table()
for _t in ST.THINGS + PO.THINGS:
    _tab.add(_t)
THING = {t["key"]: t for t in _tab.things}
RAW = {t["key"]: t for t in ST.THINGS + PO.THINGS}
results = []

# where each thing goes: its entrance square (x, z) and its turn
LAYOUT = {
    "swimming_pool": (-14, 4, 0), "diving_pool": (16, -2, 2), "hot_tub": (-6, -4, 1), "wave_pool": (24, 12, 3),
    "ice_cream": (-24, -10, 0), "snack_bar": (-22, -20, 1), "bench": (0, -8, 2), "hedge": (-2, 18, 0),
    "flags": (8, 18, 0), "lifeguard": (-14, 16, 0), "arch": (-30, 4, 1), "fountain": (10, -24, 0),
}
CHECKIN_AT = (0, 4)
DIRS = {0: "North", 1: "East", 2: "South", 3: "West"}     # the world side a thing's front (-z) faces, by turn


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


# ---------------------------------------------------------------- a thing's squares (the same sums as build.js)
def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


class Th:
    def __init__(self, key, ex, ez, f, y=GY):
        self.key, self.f, self.d = key, f, THING[key]
        tx, tz = turn(*self.d["enter"], f)
        self.x, self.y, self.z = ex - tx, y, ez - tz
        self.id = None

    def at(self, lx, ly, lz):
        dx, dz = turn(lx, lz, self.f)
        return self.x + dx, self.y + ly, self.z + dz

    def pt(self, x, y, z):
        dx, dz = turn(x - 0.5, z - 0.5, self.f)
        return self.x + 0.5 + dx, self.y + y, self.z + 0.5 + dz

    def rect(self, grow=0):
        w, d = self.d["size"]
        a, b = self.at(0, 0, 0), self.at(w - 1, 0, d - 1)
        return min(a[0], b[0]) - grow, max(a[0], b[0]) + grow, min(a[2], b[2]) - grow, max(a[2], b[2]) + grow

    def box(self, grow=0):
        """The whole plan's world box (x0, y0, z0, x1, y1, z1), with what sticks out over the footprint."""
        x0, x1, z0, z1 = self.rect(grow + self.d["over"])
        return x0, self.y - self.d["deep"] - grow, z0, x1, self.y + self.d["high"] + grow, z1

    def plan(self):
        """What the plan puts in each of its own squares: {(x, y, z): block id}."""
        out = {}
        for b in RAW[self.key]["_blocks"]:
            spec, x0, y0, z0, x1, y1, z1 = b
            bid = spec if isinstance(spec, str) else spec["id"]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        out[(x, y, z)] = bid
        return out

    def counts(self):
        c = {}
        for bid in self.plan().values():
            c[bid] = c.get(bid, 0) + 1
        return c


def layout():
    site = Th("checkin3", *CHECKIN_AT, 0)
    ths = {k: Th(k, x, z, f) for k, (x, z, f) in LAYOUT.items()}
    allt = [site, *ths.values()]
    for a in allt:
        for b in allt:
            if a is b:
                continue
            x0, x1, z0, z1 = a.rect(1)
            bx0, bx1, bz0, bz1 = b.rect()
            assert not (bx0 <= x1 and bx1 >= x0 and bz0 <= z1 and bz1 >= z0), f"{a.key} too near {b.key}"
            ex, _, ez = b.at(b.d["enter"][0], 0, b.d["enter"][1])
            q = a.rect()
            assert not (q[0] <= ex <= q[1] and q[2] <= ez <= q[3]), f"{b.key}'s entrance is on {a.key}"
        x0, x1, z0, z1 = a.rect()
        far = max(abs(x0 - CHECKIN_AT[0]), abs(x1 - CHECKIN_AT[0]), abs(z0 - CHECKIN_AT[1]), abs(z1 - CHECKIN_AT[1]))
        assert far <= C.PARK["RADIUS"], f"{a.key} too far"
    return site, ths


# ---------------------------------------------------------------- talking to the game
def dump_things(s):
    return {t["id"]: t for t in s.dump()["state"]["things"]}


def pools(s, th):
    return s.dbg(f"pools {th.id}") or {}


def track(s, th, seconds):
    return s.dbg(f"track {th.id} {seconds}", timeout=seconds + 20) or []


def cb(s, box):
    return s.js("S.cb(%d,%d,%d,%d,%d,%d)" % box, timeout=60)


def mobs_near(s, type_, box):
    x0, y0, z0, x1, y1, z1 = box
    return [e for e in s.js(f"ents('{type_}')") if x0 <= e[1] <= x1 + 1 and z0 <= e[3] <= z1 + 1]


def setup_world(s):
    s.area(-64, -64, 63, 63, "park")
    # a plateau six blocks deep, so pools can dig down (the flat world's ground is just above the bottom of the world)
    for cmd in (f"fill -46 {GROUND + 1} -46 -1 {GY - 1} 46 dirt", f"fill 0 {GROUND + 1} -46 46 {GY - 1} 46 dirt",
                f"fill -46 {GY} -46 46 {GY} 46 grass_block"):
        ok, text = s.cmd(cmd, timeout=30)
        if not ok:
            raise SystemExit(f"{cmd}: {text}")
    s.js("(S.cb=(a,b,c,d,e,f)=>{const m={};for(let x=a;x<=d;x++)for(let y=b;y<=e;y++)for(let z=c;z<=f;z++){const t=block(x,y,z);m[t]=(m[t]||0)+1}return m},1)")
    s.js(f"spawn('Tester', 0.5, {FL}, 0.5)")
    s.wait(5)


def place_all(s, site, ths):
    ans = s.dbg(f"place checkin3 {CHECKIN_AT[0]} {GY} {CHECKIN_AT[1]} 0")
    check("0 the Grand Entrance is placed", isinstance(ans, int), ans)
    site.id = ans
    s.until(lambda: dump_things(s).get(site.id, {}).get("built"), 30)
    for k, th in ths.items():
        x, z, f = LAYOUT[k]
        ans = s.dbg(f"place {k} {x} {GY} {z} {f}")
        if not check(f"0 {k} is placed (turn {f})", isinstance(ans, int), ans):
            continue
        th.id = ans
        s.wait(0.3)
    got = s.until(lambda: all(dump_things(s).get(th.id, {}).get("built") for th in ths.values() if th.id), 90, every=2)
    check("0 ...and all of them are built", got, [t["key"] for t in dump_things(s).values() if not t.get("built")])
    s.cmd("scriptevent park:money 100000 Tester")


# ---------------------------------------------------------------- part a
def part_a(s, site, ths):
    t_built = time.time()
    # ---- 1 built as planned
    for k, th in ths.items():
        want = th.counts()
        got = cb(s, th.box())
        bad = {b: (n, got.get(b, 0)) for b, n in want.items() if got.get(b, 0) != n}
        check(f"1 {THING[k]['name']} built as planned (turn {th.f})", not bad, bad)
    sp = ths["swimming_pool"]
    check("1 the Swimming Pool's sign is at its front corner", s.js("block(%d,%d,%d)" % sp.at(0, 1, 0)) == C.SIGN_ID)
    ic = ths["ice_cream"]
    face = s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getState('minecraft:cardinal_direction')" % ic.at(1, 1, 0))
    check("1 the Ice Cream counter faces the entrance", face == DIRS[ic.f].lower(), face)
    sb = ths["snack_bar"]
    face = s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getState('minecraft:cardinal_direction')" % sb.at(4, 1, 0))
    check("1 the Snack Bar counter faces the entrance (turned)", face == DIRS[sb.f].lower(), face)

    # ---- 2 helpers, the wave, points
    staff = s.until(lambda: (lambda e: e if len(e) >= 4 else None)(s.js(f"ents('{STAFF_ID}')")), 20)
    for k, n in (("ice_cream", 1), ("snack_bar", 1), ("lifeguard", 1)):
        near = mobs_near(s, STAFF_ID, ths[k].box())
        check(f"2 one helper at the {THING[k]['name']}", len(near) == n, near)
    lg = ths["lifeguard"]
    e = mobs_near(s, STAFF_ID, lg.box())
    want = lg.pt(1.5, 4.5, 1.5)
    check("2 ...the lifeguard sits up on the chair", e and abs(e[0][2] - want[1]) < 0.05 and abs(e[0][1] - want[0]) < 0.1
          and abs(e[0][3] - want[2]) < 0.1, (e, want))
    pose = s.js(f"E('{e[0][0]}').getProperty('park:pose')") if e else None
    check("2 ...in the sitting pose", pose == POSES["sit"], pose)
    check("2 four helpers in all (with the Check-In)", staff and len(staff) == 4, staff)
    waves = s.until(lambda: s.js(f"ents('{M.WAVE_ID}')"), 15)
    check("2 the Wave Pool has its wave, once", waves and len(waves) == 1, waves)
    d = s.dump()
    fun = sum(THING[k]["fun"] for k in ths)
    beauty = min(sum(THING[k]["beauty"] for k in ths), C.BEAUTY_MOST)
    stars = sum(1 for need in C.STARS if fun + beauty >= need)
    check("2 the park's points add up", d["park"]["points"]["total"] == fun + beauty, (d["park"]["points"], fun, beauty))
    check(f"2 ...{stars} stars", d["park"]["stars"] == stars, d["park"])

    # ---- 3 guests use everything
    s.dbg("fast 6")
    used = {}

    def all_used():
        things = dump_things(s)
        for k, th in ths.items():
            t = things.get(th.id, {})
            if t.get("n") and k not in used:
                used[k] = t
        need = [k for k in ths if THING[k]["brain"] not in ("none",)]
        return all(k in used for k in need)

    s.until(all_used, 420, every=3)
    for k in ths:
        if THING[k]["brain"] == "none":
            continue
        t = used.get(k, {})
        check(f"3 guests use the {THING[k]['name']} and pay", t.get("n") and t.get("cash", 0) >= THING[k]["ticket"] * t["n"] - 0.5,
              t or "never used")

    # a Bench seats a guest
    bench = ths["bench"]

    def seated():
        rows = pools(s, bench).get("riders", [])
        return [r for r in rows if r[4] == "sit" and abs(r[2] - 1.5) < 0.05]
    got = s.until(seated, 200, every=0.5)
    check("3 a guest sits on the Bench", got, pools(s, bench))

    # ---- 4 a swimmer
    def swim_rows(rows):
        """runs of samples where a guest swims at one height and one z, moving along x"""
        found = []
        for r in rows:
            s_ = [p for p in r["s"] if p[3] == POSES["swim"] and p[4]]
            if len(s_) < 6:
                continue
            ys = {round(p[1], 2) for p in s_}
            run = 0
            for a, b in zip(s_, s_[1:]):
                run = run + 1 if abs(a[2] - b[2]) < 0.01 and abs(a[0] - b[0]) > 0.1 else 0
                if run >= 4:
                    found.append((r, ys, b[2], [p[0] for p in s_]))
                    break
        return found
    swimmers = []
    for _ in range(8):
        rows = track(s, sp, 14)
        swimmers = swim_rows(rows)
        if swimmers:
            break
    check("4 a swimmer swims along a lane", swimmers, rows if not swimmers else "")
    if swimmers:
        r, ys, z, xs = swimmers[0]
        SP = THING["swimming_pool"]
        check("4 ...just under the water's top", all(abs(y - SP["swim_y"]) < 0.02 for y in ys), ys)
        check("4 ...in a lane", any(abs(abs(z - c) - SP["lane_side"]) < 0.02 for c in SP["lanes"]), z)
        check("4 ...from one end to the other", min(xs) <= SP["ends"][0] + 0.3 or max(xs) >= SP["ends"][1] - 0.3, xs)
        check("4 ...in small steps", 0 < r["big"] <= C.PARK["GLIDE"] / 20 + 0.005, r["big"])

    def splashers():
        rows = pools(s, sp).get("riders", [])
        return [x for x in rows if x[4] == "splash" and x[1] < 3.01 and abs(x[2]) < 0.02]
    got = s.until(splashers, 240, every=1)
    check("4 a kid splashes in the shallow end", got and all(x[5] == 1 for x in got), got or pools(s, sp))

    # ---- 5 a diver
    dp = ths["diving_pool"]
    dv = THING["diving_pool"]

    def dived(rows):
        for r in rows:
            s_ = r["s"]
            out = [i for i, p in enumerate(s_) if p[4] and p[1] >= dv["board_end"][1] - 0.05 and p[2] >= dv["board_end"][2] - 0.1]
            if not out:
                continue
            wet = [i for i in range(out[0], len(s_)) if s_[i][4] and s_[i][1] < dv["surface"] - 0.3 and s_[i][2] > 5.5]
            if not wet:
                continue
            on = [i for i in range(wet[0], len(s_)) if s_[i][4]]
            off = [i for i in range(wet[0], len(s_)) if not s_[i][4]]
            if not off:
                continue
            last = s_[on[-1]]
            if abs(last[0] - 4.5) < 0.6 and abs(last[2] + 0.5) < 0.6 and abs(last[1] - 1) < 0.05:
                return r, [p for p in s_ if p[4]]
        return None
    got = None
    for _ in range(6):
        got = dived(track(s, dp, 45))
        if got:
            break
    check("5 a diver climbs up, goes out along the board, jumps in and comes back to the entrance", got)
    if got:
        r, seq = got
        hi = max(p[1] for p in seq)
        check("5 ...jumps up off the board before falling", hi > dv["board_end"][1] + 0.3, hi)
        lo = min(p[1] for p in seq)
        check("5 ...goes right under the water", lo < -0.8, lo)

    # ---- 6 the Hot Tub
    tub = ths["hot_tub"]

    def sitting():
        rows = pools(s, tub).get("riders", [])
        return [x for x in rows if x[4] == "sit" and abs(x[2] - PO._SEAT_Y) < 0.02]
    got = s.until(sitting, 200, every=1)
    check("6 a guest sits in the Hot Tub", got, pools(s, tub))
    if got:
        head = got[0][2] + 1.25
        check("6 ...with the head out of the water", head > 1.89, head)
    log = pools(s, tub).get("log", {})
    check("6 only grown-ups get in the Hot Tub", log.get("n", 0) >= 1 and log.get("kids", 1) == 0, log)

    # ---- 7 waves
    wp = ths["wave_pool"]
    WV = THING["wave_pool"]
    s.until(lambda: len(pools(s, wp).get("riders", [])) >= 2, 120, every=2)
    # (not in the middle of a set of waves the pool started by itself: the test would only see its tail)
    s.until(lambda: not (pools(s, wp).get("wave") or {}).get("set"), 60, every=1)
    before = pools(s, wp)
    s.dbg(f"wave {wp.id}")
    seen, ys = [], {}
    end = time.time() + 30
    while time.time() < end:
        p = pools(s, wp)
        if p.get("mob") and p["mob"][3]:
            seen.append(p["mob"][2])
        for row in p.get("riders", []):
            ys.setdefault(row[0], []).append(row[2])
        if seen and p.get("wave") and not p["wave"]["set"]:
            break
        s.wait(0.4)
    check("7 the horn blows and a wave rolls in from the deep end", seen and max(seen) > 10 and min(seen) < 5, seen)
    # (between two waves the wave jumps back to the deep end, so look at every step and not just the first and last place)
    down, up = sum(a > b for a, b in zip(seen, seen[1:])), sum(a < b for a, b in zip(seen, seen[1:]))
    check("7 ...toward the beach", down >= 5 and up <= 3, seen)
    p = pools(s, wp)
    check("7 ...and the set ends", p.get("wave") and not p["wave"]["set"] and p["wave"]["sets"] >= 1 and not p["mob"][3], p)
    bobbed = [k for k, v in ys.items() if len(v) > 3 and max(v) - min(v) > 0.2]
    check("7 guests in the Wave Pool bob up on the waves", bobbed, (before.get("riders"), ys))

    # ---- 8 no leaks (a minute after building)
    s.wait(max(0, 60 - (time.time() - t_built)))
    for k, th in ths.items():
        want = th.counts().get("minecraft:water", 0)
        if not want:
            continue
        got = cb(s, th.box(2))
        wet = got.get("minecraft:water", 0) + got.get("minecraft:flowing_water", 0)
        check(f"8 no water leaks out of the {THING[k]['name']}", wet == want, (wet, want))


# ---------------------------------------------------------------- part b
def tap_counter(s, th, block_at, item):
    ex, ey, ez = th.pt(th.d["enter"][0] + 0.5, 1, th.d["enter"][1] + 0.5)
    s.js(f"(P.Tester.teleport({{x:{ex},y:{ey},z:{ez}}}), clearInv(P.Tester), give(P.Tester, 'minecraft:stick'))")
    s.wait(0.6)
    x, y, z = th.at(*block_at)
    s.js(f"(tap(P.Tester, {x}, {y}, {z}, '{DIRS[th.f]}'), 1)")
    s.wait(1)
    return s.js(f"count(P.Tester, '{item}')")


def part_b(s, site, ths):
    # ---- 9 treats
    for k, block, item in (("ice_cream", (1, 1, 0), M.ICE_CREAM_ID), ("snack_bar", (4, 1, 0), M.HOT_DOG_ID)):
        n = tap_counter(s, ths[k], block, item)
        check(f"9 tapping the {THING[k]['name']} gives a treat", n == 1, s.js("inv(P.Tester)"))
        if n != 1:
            continue
        s.js("(P.Tester.getComponent('minecraft:player.hunger').setCurrentValue(8), 1)")
        s.js(f"(hold(P.Tester, '{item}'), P.Tester.useItemInSlot(0), 1)")
        s.wait(2.5)
        s.js("(P.Tester.stopUsingItem(), 1)")
        left = s.js(f"count(P.Tester, '{item}')")
        hunger = s.js("P.Tester.getComponent('minecraft:player.hunger').currentValue")
        check(f"9 ...and it can be eaten", left == 0 and hunger > 8, (left, hunger))

    # ---- 10 the player on the diving tower
    dp = ths["diving_pool"]
    s.js("(clearInv(P.Tester), 1)")
    fx, fy, fz = dp.pt(4.5, 1, 0.3)
    yaw = {0: 0, 1: 90, 2: 180, 3: -90}[dp.f]           # looking toward the thing's back (at the ladder)
    s.js(f"(P.Tester.teleport({{x:{fx},y:{fy},z:{fz}}}), look(P.Tester, {yaw}), 1)")
    s.wait(0.5)
    s.js("(P.Tester.moveRelative(0, 1, 1), 1)")
    hi = s.until(lambda: (lambda y: y if y > fy + 3 else None)(s.js("P.Tester.location.y")), 12, every=0.3)
    s.js("(P.Tester.stopMoving(), 1)")
    check("10 the player can climb the tower's ladder", hi, s.js("v3(P.Tester.location)"))
    health0 = s.js("P.Tester.getComponent('minecraft:health').currentValue")
    bx, by, bz = dp.pt(4.5, 6.1, 5.3)
    s.js(f"(P.Tester.teleport({{x:{bx},y:{by},z:{bz}}}), look(P.Tester, {yaw}), 1)")
    s.wait(0.8)
    on_board = s.js("v3(P.Tester.location)")
    check("10 the player can stand on the end of the board", abs(on_board[1] - by) < 0.3, on_board)
    s.js("(P.Tester.moveRelative(0, 1, 1), P.Tester.jump(), 1)")
    s.wait(1.2)
    s.js("(P.Tester.stopMoving(), 1)")
    s.wait(2)
    loc = s.js("v3(P.Tester.location)")
    wet = s.js("P.Tester.isInWater")
    health = s.js("P.Tester.getComponent('minecraft:health').currentValue")
    check("10 ...jumps off it into the deep water", wet and loc[1] < dp.y + 1, (loc, wet))
    check("10 ...and is not hurt", health >= health0 and health0 > 0, (health0, health))
    s.js(f"(P.Tester.teleport({{x:0.5,y:{FL},z:0.5}}), 1)")

    # ---- 11 a restart
    before = s.dump()
    staff0 = s.js(f"ents('{STAFF_ID}')")
    s.restart()
    s.cmd("gamerule domobspawning false")
    s.js(f"spawn('Tester', 0.5, {FL}, 0.5)")
    s.js("(S.cb=(a,b,c,d,e,f)=>{const m={};for(let x=a;x<=d;x++)for(let y=b;y<=e;y++)for(let z=c;z<=f;z++){const t=block(x,y,z);m[t]=(m[t]||0)+1}return m},1)")
    s.wait(8)
    after = s.dump()
    check("11 after a restart the things are remembered",
          [t["key"] for t in after["state"]["things"]] == [t["key"] for t in before["state"]["things"]], after["state"]["things"])
    s.wait(4)
    staff = s.js(f"ents('{STAFF_ID}')")
    check("11 the helpers are not doubled", len(staff) == len(staff0), (staff0, staff))
    waves = s.js(f"ents('{M.WAVE_ID}')")
    check("11 the wave is not doubled", len(waves) == 1, waves)
    s.dbg("fast 6")
    wp = ths["wave_pool"]
    got = s.until(lambda: (lambda p: p if p.get("log", {}).get("n") else None)(pools(s, wp)), 150, every=3)
    check("11 guests swim in the Wave Pool again", got, pools(s, wp))

    # ---- 12 packing up
    s.dbg("fast 1")
    for k in ("swimming_pool", "wave_pool", "lifeguard", "arch", "bench"):
        th = ths[k]
        say = s.dbg(f"packup {th.id}")
        gone = s.until(lambda: th.id not in dump_things(s), 30)
        check(f"12 the {THING[k]['name']} is packed up", say is None and gone, say)
        s.wait(2)
        x0, y0, z0, x1, y1, z1 = th.box()
        got = cb(s, (x0, th.y + 1, z0, x1, y1, z1))
        check(f"12 ...nothing is left above the ground", set(got) == {"minecraft:air"}, got)
        fx0, fx1, fz0, fz1 = th.rect()
        w, d = th.d["size"]
        got = cb(s, (fx0, th.y, fz0, fx1, th.y, fz1))
        check(f"12 ...the grass is back", got == {"minecraft:grass_block": w * d}, got)
        if th.d["deep"]:
            got = cb(s, (fx0, th.y - th.d["deep"], fz0, fx1, th.y - 1, fz1))
            check(f"12 ...and the hole is filled", got == {"minecraft:dirt": w * d * th.d["deep"]}, got)
        check(f"12 ...its kit is in your bag", s.js(f"count(P.Tester, 'park:kit_{k}')") >= 1, s.js("inv(P.Tester)"))
    check("12 the lifeguard went with the chair", not mobs_near(s, STAFF_ID, ths["lifeguard"].box()))
    check("12 the wave went with the Wave Pool", not s.js(f"ents('{M.WAVE_ID}')"))
    wet = cb(s, ths["swimming_pool"].box(2))
    check("12 no water left where the Swimming Pool was", not wet.get("minecraft:water") and not wet.get("minecraft:flowing_water"), wet)


def main():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,pools", "--addon", str(ADDON)])
    if r.returncode:
        return 1
    site, ths = layout()
    with ParkServer("server_mountain", port=19380, addon=ADDON) as s:
        setup_world(s)
        place_all(s, site, ths)
        if PART in ("a", "all"):
            part_a(s, site, ths)
        if PART in ("b", "all"):
            part_b(s, site, ths)
        errors = s.park_errors()
        check("13 no content-log errors", not errors, errors[:8])
        if "--keep" in sys.argv:
            input("server kept running; press Enter to stop")
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
