"""Water Park tests: the module `more` (tools/park/things/more.py, scripts/brains/more.js): seven walk-in places, four
food stands, seven decorations. A default flat world (3 blocks of ground), one simulated player, the Grand Entrance.
Numbers come from the things' own entries.

Usage: python tools/test_park_more.py [thing ...] [--keep]      (no names: everything, about half an hour)
(builds its own copy first: starter + more into _work/park_more)

Each thing is built four times at once, one for each turn, round the Check-In Station:
    1  every block is where the plan says, in all four turns
    2  its mobs are there once each; friends move about inside its squares
    3  guests use every copy and pay ticket x goes; in a walk-in place they stand at its stops, take small steps, never
       have their head or tummy in a wall, and come out at the entrance
    4  a player's tap on a stand gives its treat, and it can be eaten or drunk
    5  a while later nothing has melted, spread or run out: every block is still as planned, no water within 6 blocks
    6  its shows ran (and fireworks changed no block and hurt nobody)
    7  mending (one copy) leaves no water outside
    8  packing up: no blocks, no water, no mobs left, the ground is back, the kit comes back
    9  no content-log errors
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND  # noqa: E402
from park import core_gen as CORE  # noqa: E402
from park import more_models as M  # noqa: E402
from park.people import STAFF_ID  # noqa: E402
from park.plan import Table  # noqa: E402
from park.things import more as MO, starter as ST  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_more"
GY, FL = GROUND, GROUND + 1
_tab = Table()
for _t in ST.THINGS + MO.THINGS:
    _tab.add(_t)
THING = {t["key"]: t for t in _tab.things}
RAW = {t["key"]: t for t in ST.THINGS + MO.THINGS}
KEYS = [t["key"] for t in MO.THINGS]
DIRS = {0: "North", 1: "East", 2: "South", 3: "West"}
SITE = (0, 4)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:600]}]" if detail != "" else ""), flush=True)
    return ok


def build_copy():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,more", "--addon", str(ADDON)])
    if r.returncode:
        raise SystemExit("the private copy could not be built")


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


class Th:
    def __init__(self, key, ex, ez, f):
        self.key, self.f, self.d, self.ex, self.ez = key, f, THING[key], ex, ez
        tx, tz = turn(*self.d["enter"], f)
        self.x, self.y, self.z, self.id = ex - tx, GY, ez - tz, None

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
        x0, x1, z0, z1 = self.rect(grow)
        return x0, self.y - self.d["deep"], z0, x1, self.y + self.d["high"], z1


def four(key):
    """The four copies: one each side of the Check-In Station, each with its entrance toward it."""
    w = THING[key]["size"][0]
    side = w // 2 + 3
    # (turn 0 is built toward +z from its entrance, 1 toward -x, 2 toward -z, 3 toward +x)
    ths = [Th(key, side, 16, 0), Th(key, -14, side, 1), Th(key, -side, -14, 2), Th(key, 14, -side, 3)]
    for i, a in enumerate(ths):
        x0, x1, z0, z1 = a.rect()
        assert max(abs(x0 - SITE[0]), abs(x1 - SITE[0]), abs(z0 - SITE[1]), abs(z1 - SITE[1])) <= CORE.PARK["RADIUS"], f"{key} {i} too far"
        for b in ths[i + 1:]:
            q = b.rect(1)
            assert not (x0 <= q[1] and x1 >= q[0] and z0 <= q[3] and z1 >= q[2]), f"{key}: copies overlap"
    return ths


def things(s):
    return {t["id"]: t for t in s.dump()["state"]["things"]}


def cells(s, th):
    """How many blocks are not as the plan says, and what the first few are."""
    bad, n = [], 0
    for i in range(0, len(PLAN[th.key]), 5):
        rows = PLAN[th.key][i:i + 5]
        got = s.js("S.chk(%d,%d,%d,%d,%s)" % (th.x, th.y, th.z, th.f, str([[r[0], *r[1]] for r in rows]).replace("'", '"').replace(" ", "")), timeout=60)
        n += got[0]
        bad += got[1]
    return n, bad[:6]


PLAN = {}


def make_plan(key):
    """The plan as boxes that do not hide one another: [block, [x0, y0, z0, x1, y1, z1]] (names without minecraft:)."""
    left = M.cells_of(RAW[key])
    by = {}
    for k, b in left.items():
        by.setdefault(b, set()).add(k)
    out = []
    for b, cs in by.items():
        c = M.Canvas(99, 99)
        c.c = {k: b for k in cs}
        out += [[b.replace("minecraft:", ""), list(q[1:])] for q in c.boxes()]
    PLAN[key] = out


def helpers(s):
    # count what is not as planned in a list of boxes: [["block", x0, y0, z0, x1, y1, z1], ...] in a thing's own squares
    s.js("(S.tn=(x,z,f)=>[[x,z],[-z,x],[-x,-z],[z,-x]][f],1)")
    s.js("(S.one=(X,Y,Z,f,q,o)=>{const [b,a,c,e,g,h,i]=q;for(let x=a;x<g+1;x++)for(let y=c;y<h+1;y++)for(let z=e;z<i+1;z++)"
         "{const [u,v]=S.tn(x,z,f);const t=block(X+u,Y+y,Z+v);if(t.replace('minecraft:','')!==b)o.push([b,t,x,y,z])}},1)")
    s.js("(S.chk=(X,Y,Z,f,l)=>{const o=[];for(const q of l)S.one(X,Y,Z,f,q,o);return [o.length,o.slice(0,4)]},1)")
    s.js("(S.cb=(a,b,c,d,e,f)=>{const m={};for(let x=a;x<=d;x++)for(let y=b;y<=e;y++)for(let z=c;z<=f;z++){const t=block(x,y,z);m[t]=(m[t]||0)+1}return m},1)".replace("<=d", "<d+1").replace("<=e", "<e+1").replace("<=f", "<f+1"))
    s.js("(S.near=(t,a,c,d,f)=>ents(t).filter(e=>e[1]>a&&e[1]<d+1&&e[3]>c&&e[3]<f+1).length,1)")


def cb(s, box):
    """Blocks of a box, counted (in slices, so one call does not run too long)."""
    x0, y0, z0, x1, y1, z1 = box
    out = {}
    for a in range(x0, x1 + 1, 8):
        for k, n in s.js("S.cb(%d,%d,%d,%d,%d,%d)" % (a, y0, z0, min(x1, a + 7), y1, z1), timeout=60).items():
            out[k] = out.get(k, 0) + n
    return out


def wet(c):
    return c.get("minecraft:water", 0) + c.get("minecraft:flowing_water", 0)


def place_four(s, key):
    ths = four(key)
    for th in ths:
        got = s.dbg(f"place {key} {th.ex} {GY} {th.ez} {th.f}")
        if not check(f"{key} 0 placed in turn {th.f}", isinstance(got, int), got):
            return None
        th.id = got
    ok = s.until(lambda: all(things(s).get(th.id, {}).get("built") for th in ths), 90, every=1)
    return ths if check(f"{key} 0 all four are built", ok) else None


def mobs_right(s, ths, key):
    d = THING[key]
    want = {}
    for m in d["mobs"]:
        want[m["id"]] = want.get(m["id"], 0) + 1
    if not want:
        return
    s.wait(5)
    for th in ths:
        x0, x1, z0, z1 = th.rect()
        got = {t: s.js(f"S.near('{t}',{x0},{z0},{x1},{z1})") for t in want}
        check(f"{key} 2 its helpers and friends are there once (turn {th.f})", got == want, (got, want))


def friends_move(s, ths, key):
    d = THING[key]
    if not d.get("friends"):
        return
    for th in ths:
        a = s.dbg(f"visit {th.id}")["friends"]
        s.wait(3)
        b = s.dbg(f"visit {th.id}")["friends"]
        w, dep = d["size"]
        ok = len(a) == len(d["friends"]) and all(p and q and p != q and 0 < q[0] < w and 0 < q[2] < dep for p, q in zip(a, b))
        if key == "sea_tunnel":                                            # fish stay in the water
            c = M.cells_of(RAW[key])
            for p, q in zip(a, b):
                for o in (p, q):
                    cell = (int(o[0]), int(o[1] + 0.3), int(o[2]))
                    ok = ok and c.get(cell) == "minecraft:water"
        check(f"{key} 2 its friends move about where they belong (turn {th.f})", ok, (a, b) if not ok else "")


def guests(s, ths, key):
    d = THING[key]
    s.dbg("fast 12")
    seen = {th.id: {"stops": {}, "big": 0, "out": 0, "walls": []} for th in ths}
    end = time.time() + (260 if d["brain"] == "visit" else 150)
    turnno = 0
    need = min(len(d.get("stops", [])), 4)
    while time.time() < end:
        th = ths[turnno % 4]
        turnno += 1
        if d["brain"] == "visit":
            got = s.dbg(f"seen {th.id} 8", timeout=40) or {}
            r = seen[th.id]
            r["stops"].update(got.get("stops", {}))
            r["big"] = max(r["big"], got.get("big", 0))
            r["out"] = (s.dbg(f"visit {th.id}") or {}).get("out", 0)          # guests who walked all the way back out
            r["walls"] += got.get("walls", [])
            done = all(q["out"] >= 1 and len(q["stops"]) >= need for q in seen.values())
        else:
            s.wait(2)
            done = True
        now = things(s)
        if done and all(now[th.id].get("n") for th in ths) and turnno >= 4:
            break
    now = things(s)
    for th in ths:
        t = now[th.id]
        n, cash = t.get("n") or 0, t.get("cash") or 0
        check(f"{key} 3 guests use it and pay ${d['ticket']} each (turn {th.f})", n > 0 and abs(cash - n * d["ticket"]) < 0.01, (n, cash))
        if d["brain"] == "visit":
            r = seen[th.id]
            check(f"{key} 3 ...stand at its stops and come out at the entrance (turn {th.f})", r["out"] >= 1 and len(r["stops"]) >= need, r)
            check(f"{key} 3 ...in small steps, never in a wall (turn {th.f})", 0 < r["big"] <= 0.25 and not r["walls"], (r["big"], r["walls"][:4]))
    if d["brain"] == "visit":
        every = set().union(*(r["stops"] for r in seen.values()))
        print(f"     {key}: {len(every)} of {len(d['stops'])} stops seen used", flush=True)
    lost = s.dump()["guests"]["lost"]
    check(f"{key} 3 guests can reach every copy", not lost, lost)


def tap_stand(s, ths, key):
    d = THING[key]
    treat = d["treat"]
    counter = next(k for k, b in M.cells_of(RAW[key]).items() if b in (M.POPCORN_CART, M.COTTON_CART, M.SMOOTHIE_BAR, M.DONUT_BAR))
    for th in ths:
        ex, ey, ez = th.pt(d["enter"][0] + 0.5, 1, d["enter"][1] + 0.5)
        s.js(f"(P.Tester.teleport({{x:{ex},y:{ey},z:{ez}}}), clearInv(P.Tester), give(P.Tester, 'minecraft:stick'))")
        s.wait(1.6)
        x, y, z = th.at(*counter)
        face = s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getState('minecraft:cardinal_direction')" % (x, y, z))
        check(f"{key} 4 its counter faces the guests (turn {th.f})", face == DIRS[th.f].lower(), face)
        s.js(f"(tap(P.Tester, {x}, {y}, {z}, '{DIRS[th.f]}'), 1)")
        s.wait(1)
        n = s.js(f"count(P.Tester, '{treat}')")
        check(f"{key} 4 a tap gives {treat} (turn {th.f})", n == 1, s.js("inv(P.Tester)"))
    s.js("(P.Tester.getComponent('minecraft:player.hunger').setCurrentValue(8), 1)")
    s.js(f"(hold(P.Tester, '{treat}'), P.Tester.useItemInSlot(0), 1)")
    s.wait(2.6)
    s.js("(P.Tester.stopUsingItem(), 1)")
    left, food = s.js(f"count(P.Tester, '{treat}')"), s.js("P.Tester.getComponent('minecraft:player.hunger').currentValue")
    check(f"{key} 4 ...and a player can eat or drink it", left == 0 and food > 8, (left, food))
    s.js(f"(P.Tester.teleport({{x:0.5,y:{FL},z:0.5}}), 1)")


def as_planned(s, ths, key, when, no):
    for th in ths:
        n, bad = cells(s, th)
        check(f"{key} {no} every block is as planned {when} (turn {th.f})", n == 0, (n, bad) if n else "")


def no_leak(s, ths, key, when, grow=6):
    want = sum(1 for b in M.cells_of(RAW[key]).values() if b == "minecraft:water")
    for th in ths:
        got = wet(cb(s, th.box(grow)))
        check(f"{key} 5 no water has run out {when} (turn {th.f})", got == want, (got, want))


def one_thing(s, key):
    d = THING[key]
    print(f"---- {key} {d['size']} high {d['high']}", flush=True)
    t0 = time.time()
    s.dbg("fast 1")
    ths = place_four(s, key)
    if not ths:
        return
    built = time.time()
    as_planned(s, ths, key, "when built", 1)
    mobs_right(s, ths, key)
    friends_move(s, ths, key)
    if d["group"] != "decor":
        guests(s, ths, key)
    if d["brain"] == "stall":
        tap_stand(s, ths, key)
    if key == "fireworks":
        health = s.js("P.Tester.getComponent('minecraft:health').currentValue")
        before = cb(s, (-30, FL, -30, 30, FL + 30, 30))
        for th in ths:
            s.dbg(f"bang {th.id}")
        s.wait(9)
        check("fireworks 6 no block changed anywhere near", cb(s, (-30, FL, -30, 30, FL + 30, 30)) == before)
        check("fireworks 6 nobody is hurt", s.js("P.Tester.getComponent('minecraft:health').currentValue") >= health, health)
        left = [t for t in ("minecraft:fireworks_rocket", "minecraft:tnt", "minecraft:lightning_bolt") if s.js(f"ents('{t}')")]
        check("fireworks 6 no rocket or other mob is made", not left, left)
    if d.get("shows"):
        s.wait(max(0, 14 - (time.time() - built)))
        got = {th.f: s.dbg(f"visit {th.id}")["shows"] for th in ths}
        slow = [i for i, sh in enumerate(d["shows"]) if sh.get("every", 0) > 150]      # (these had no time to come round)
        check(f"{key} 6 its shows run", all(n > 0 for v in got.values() for i, n in enumerate(v) if i not in slow), got)
    s.wait(max(0, 60 - (time.time() - built)))
    as_planned(s, ths, key, "a minute later", 5)
    has_water = any(b == "minecraft:water" for b in M.cells_of(RAW[key]).values())
    if has_water:
        no_leak(s, ths, key, "a minute later")
    if key == "rainbow_arch":
        for th in ths:                                                     # guests may walk under it
            mid = [th.at(8, 0, z) for z in range(3)]
            ok = s.js("[%s].every(p => block(p[0],%d,p[1])==='minecraft:air' && block(p[0],%d,p[1])==='minecraft:air')" % (
                ",".join(f"[{p[0]},{p[2]}]" for p in mid), FL, FL + 1))
            check(f"rainbow_arch 3 the way under it is free (turn {th.f})", ok)
    if has_water:                                                          # mend one copy
        got = s.dbg(f"mend {ths[1].id}")
        s.wait(3)
        s.until(lambda: things(s)[ths[1].id].get("built"), 40)
        s.wait(35)
        if check(f"{key} 7 a copy is mended", got is None or got == "ok", got):
            as_planned(s, [ths[1]], key, "after mending", 7)
            no_leak(s, [ths[1]], key, "after mending")
    # ---- packing up
    s.dbg("fast 1")
    s.js("(clearInv(P.Tester), 1)")
    m0 = s.dump()["state"]["money"]
    for th in ths:
        s.dbg(f"packup {th.id}")
    gone = s.until(lambda: not ({th.id for th in ths} & set(things(s))), 60)
    check(f"{key} 8 all four are packed up", gone)
    s.wait(12 if has_water else 3)
    w, dep = d["size"]
    for th in ths:
        x0, _, z0, x1, y1, z1 = th.box(6)
        above = cb(s, (x0, FL, z0, x1, y1, z1))
        ok = set(above) == {"minecraft:air"}
        check(f"{key} 8 nothing is left above the ground (turn {th.f})", ok, above if not ok else "")
        rx0, rx1, rz0, rz1 = th.rect()
        got = cb(s, (rx0, GY, rz0, rx1, GY, rz1))
        check(f"{key} 8 ...and the grass is back (turn {th.f})", got == {"minecraft:grass_block": w * dep}, got)
        if d["deep"]:
            got = cb(s, (rx0, GY - d["deep"], rz0, rx1, GY - 1, rz1))
            check(f"{key} 8 ...and the hole is filled (turn {th.f})", got == {"minecraft:dirt": w * dep * d["deep"]}, got)
        left = {t: s.js(f"S.near('{t}',{rx0},{rz0},{rx1},{rz1})") for t in {m["id"] for m in d["mobs"]}}
        if left:
            check(f"{key} 8 ...and its mobs are gone (turn {th.f})", not any(left.values()), left)
    kits = s.js(f"count(P.Tester, 'park:kit_{key}')")
    if d.get("retired"):                                                   # (not sold any more: its dollars come back instead)
        m1 = s.dump()["state"]["money"]
        check(f"{key} 8 its price comes back four times, and no kits", kits == 0 and 4 * d["price"] <= m1 - m0 < 4 * d["price"] + 1500, (m0, m1, kits))
    else:
        check(f"{key} 8 the four kits are back in the bag", kits == 4, kits)
    s.js("(clearInv(P.Tester), 1)")
    print(f"     {key}: {time.time() - t0:.0f} s", flush=True)


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("--")] or KEYS
    unknown = [k for k in want if k not in KEYS]
    if unknown:
        raise SystemExit(f"no such thing: {unknown}. There are: {', '.join(KEYS)}")
    for k in want:
        make_plan(k)
        four(k)
    build_copy()
    with ParkServer("server_villages", port=19490, addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        helpers(s)
        s.js(f"spawn('Tester', 0.5, {FL}, 0.5)")
        s.wait(5)
        got = s.dbg(f"place checkin3 {SITE[0]} {GY} {SITE[1]} 0")
        check("the Grand Entrance is placed", isinstance(got, int), got)
        s.until(lambda: things(s).get(got, {}).get("built"), 30)
        for k in want:
            try:
                one_thing(s, k)
            except Exception as e:                                       # one thing's trouble must not hide the others
                check(f"{k} ran to the end", False, repr(e))
        errors = s.park_errors()
        check("9 no content-log errors", not errors, errors[:8])
        if "--keep" in sys.argv:
            input("server kept running; press Enter to stop")
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
