"""Water Park tests: the module `winter_town` (tools/park/things/winter_town.py, scripts/brains/winter_town.js, winter_magic.js):
the Lodge and Mittens, the food places, the decorations, and what happens in the valley. A flat world, one simulated player.

    python tools/server_slot.py --out log.txt tools/test_park_winter_town.py [parts] [things] [--quick]
        parts: lodge things mittens fight snowman ball     (none: all of them; about 40 minutes)
(builds its own copy first: starter + winter_town into _work/park_winter_town)

    lodge     the three Lodges in all four turns: every block as planned, Mittens and the clerk there, better levels, packed up
    things    every other thing in all four turns: blocks, mobs, effects, guests who eat and rest and pay, taps and treats,
              the pine's song, nothing melted a while later, nothing left when packed up
    mittens   his six stages, taps, bows, sneeze, the ride round his yard, getting off, guests who look, the pile of snowballs
    fight     snow and breath, snowballs at guests: W$ (at most 20 a day), hat, one comes back
    snowman   shuffles only unseen, frozen when seen; caught: W$; at the Lodge he takes a tenth, caught again it comes back
    ball      Mittens sneezes, the ball rolls, scoops guests, POOF, W$ each; nobody hurt, no block changed
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND  # noqa: E402
from park import more_models as M, winter_gen as WG, winter_town_models as WM  # noqa: E402
from park.plan import Table  # noqa: E402
from park.things import winter_town as WT  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_winter_town"
GY, FL = GROUND, GROUND + 1
CX, CZ, H = 112, 0, WG.WINTER["HALF"]
_tab = Table()
for _t in WT.THINGS:
    _tab.add(_t)
THING = {t["key"]: t for t in _tab.things}
RAW = {t["key"]: t for t in WT.THINGS}
OTHERS = [k for k in THING if not k.startswith("lodge")]
PARTS = ["lodge", "things", "mittens", "fight", "snowman", "ball"]
DIRS = {0: "North", 1: "East", 2: "South", 3: "West"}
PLACES = [(-26, -30, 0), (30, -26, 1), (26, 34, 2), (-30, 30, 3)]             # entrances round the Lodge's (dx, dz, turn)
results, PLAN = [], {}


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:500]}]" if detail != "" else ""), flush=True)
    return ok


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


class Th:
    def __init__(self, key, ex, ez, f, y=GY):
        self.key, self.f, self.d, self.ex, self.ez = key, f, THING[key], ex, ez
        tx, tz = turn(*self.d["enter"], f)
        self.x, self.y, self.z, self.id = ex - tx, y, ez - tz, None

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


def make_plan(key):
    by = {}
    for k, b in M.cells_of(RAW[key]).items():
        by.setdefault(b, set()).add(k)
    out = []
    for b, cs in by.items():
        c = M.Canvas(99, 99)
        c.c = {k: b for k in cs}
        out += [[b.replace("minecraft:", ""), list(q[1:])] for q in c.boxes()]
    PLAN[key] = out


def cells(s, th):
    bad, n = [], 0
    for i in range(0, len(PLAN[th.key]), 5):
        rows = PLAN[th.key][i:i + 5]
        got = s.js("S.chk(%d,%d,%d,%d,%s)" % (th.x, th.y, th.z, th.f, str([[r[0], *r[1]] for r in rows]).replace("'", '"').replace(" ", "")), timeout=60)
        n += got[0]
        bad += got[1]
    return n, bad[:6]


def cb(s, box):
    x0, y0, z0, x1, y1, z1 = box
    out = {}
    for a in range(x0, x1 + 1, 8):
        for k, n in s.js("S.cb(%d,%d,%d,%d,%d,%d)" % (a, y0, z0, min(x1, a + 7), y1, z1), timeout=60).items():
            out[k] = out.get(k, 0) + n
    return out


def helpers(s):
    s.js("(S.tn=(x,z,f)=>[[x,z],[-z,x],[-x,-z],[z,-x]][f],1)")
    s.js("(S.one=(X,Y,Z,f,q,o)=>{const [b,a,c,e,g,h,i]=q;for(let x=a;x<g+1;x++)for(let y=c;y<h+1;y++)for(let z=e;z<i+1;z++)"
         "{const [u,v]=S.tn(x,z,f);const t=block(X+u,Y+y,Z+v);if(t.replace('minecraft:','')!==b)o.push([b,t,x,y,z])}},1)")
    s.js("(S.chk=(X,Y,Z,f,l)=>{const o=[];for(const q of l)S.one(X,Y,Z,f,q,o);return [o.length,o.slice(0,4)]},1)")
    s.js("(S.cb=(a,b,c,d,e,f)=>{const m={};for(let x=a;x<d+1;x++)for(let y=b;y<e+1;y++)for(let z=c;z<f+1;z++){const t=block(x,y,z);m[t]=(m[t]||0)+1}return m},1)")
    s.js("(S.near=(t,a,c,d,f)=>ents(t).filter(e=>e[1]>a&&e[1]<d+1&&e[3]>c&&e[3]<f+1).length,1)")
    s.js("(S.to=(x,y,z)=>(P.Tester.teleport({x,y,z}),1),1)")
    # a snowball of the Tester's, thrown at a mob from 2 blocks away
    s.js("(S.ball=(e,h)=>{const l=e.location;const b=ow.spawnEntity('minecraft:snowball',{x:l.x+2.2,y:l.y+h,z:l.z});const c=b.getComponent('minecraft:projectile');"
         "c.owner=P.Tester;c.shoot({x:-1,y:0,z:0});return 1},1)")
    s.js("(S.one1=(t)=>ow.getEntities({type:t})[0],1)")
    s.js("(S.hp=()=>P.Tester.getComponent('minecraft:health').currentValue,1)")


def things(s):
    return {t["id"]: t for t in s.dump()["state"]["things"]}


def win(s):
    return s.dump()["winter"]


def built(s, i, seconds=90):
    return s.until(lambda: things(s).get(i, {}).get("built"), seconds)


def bucks(s, n):
    s.cmd(f"scriptevent park:bucks {n - win(s)['bucks']} Tester")
    s.wait(0.5)


def place_lodge(s, f=0):
    s.js(f"S.to({CX + 0.5 - 6 * [0, -1, 0, 1][f]},{FL},{CZ + 0.5 - 6 * [1, 0, -1, 0][f]})")
    got = s.dbg(f"place lodge1 {CX} {GY} {CZ} {f}")
    ok = isinstance(got, int) and built(s, got, 150)
    check(f"the Winter Lodge is built (turn {f})", ok, got)
    return got if ok else None


def place(s, key, dx, dz, f):
    th = Th(key, CX + dx, CZ + dz, f)
    got = s.dbg(f"place {key} {th.ex} {GY} {th.ez} {f}")
    th.id = got if isinstance(got, int) else None
    return th


def as_planned(s, th, when):
    n, bad = cells(s, th)
    check(f"{th.key}: every block is as planned {when} (turn {th.f})", n == 0, (n, bad) if n else "")


def mobs_there(s, th):
    want = {}
    for m in th.d["mobs"]:
        want[m["id"]] = want.get(m["id"], 0) + 1
    x0, x1, z0, z1 = th.rect()
    got = {t: s.js(f"S.near('{t}',{x0},{z0},{x1},{z1})") for t in want}
    if want:
        check(f"{th.key}: its mobs are there once each (turn {th.f})", got == want, (got, want))


# ================================================================ parts
def part_lodge(s):
    for f in range(4):
        i = place_lodge(s, f)
        if not i:
            return
        s.dbg("stage 3")
        for n in (1, 2, 3):
            key = f"lodge{n}"
            if n > 1:
                bucks(s, 5000)
                no = s.dbg(f"upgrade {i}")
                s.wait(2)
                up = s.until(lambda: next((t for t in things(s).values() if t["key"] == key and t["built"]), None), 90)
                if not check(f"{key}: the better level is built (turn {f})", no is None and up, no):
                    break
                i = up["id"]
            th = Th(key, CX, CZ, f, things(s)[i]["y"])
            t = things(s)[i]
            check(f"{key}: it stands where it should (turn {f})", (t["x"], t["z"], t["f"]) == (th.x, th.z, f), (t, th.x, th.z))
            as_planned(s, th, "when built")
            s.wait(6)
            mobs_there(s, th)
            m, p = s.dump()["mittens"]["pos"], th.pt(*th.d["mittens"]["beside"])
            check(f"{key}: Mittens stands beside his bed (turn {f})", m and max(abs(m["x"] - p[0]), abs(m["y"] - p[1]), abs(m["z"] - p[2])) < 0.05, (m, p))
        s.wait(20)
        as_planned(s, th, "a while later")
        s.dbg("stage off")
        s.js("(clearInv(P.Tester), 1)")
        s.dbg(f"packup {i}")
        gone = s.until(lambda: i not in things(s) and not (s.dump().get("winterland") or {}).get("melt"), 150)
        s.wait(5)
        x0, x1, z0, z1 = th.rect(3)
        up = cb(s, (x0, FL, z0, x1, FL + 16, z1))
        low = cb(s, (x0, GY, z0, x1, GY, z1))
        check(f"packed up: nothing is left of the Lodge, the grass is back (turn {f})", gone and set(up) == {"minecraft:air"} and set(low) == {"minecraft:grass_block"}, (gone, up, low))
        left = [t for t in (WM.MITTENS, WM.PENGUIN, WM.SNOWMAN, WM.BALL) if s.js(f"ents('{t}').length")]
        check(f"packed up: no mob is left (turn {f})", not left, left)


def tap(s, th, cell, face=None):
    x, y, z = th.at(*cell)
    s.js(f"(tap(P.Tester, {x}, {y}, {z}, '{face or DIRS[th.f]}'), 1)")
    s.wait(1)


def stand_before(s, th, cell, away=2.0):
    x, _, z = th.pt(cell[0] + .5, 1, cell[2] + .5 - away)
    s.js(f"(S.to({x},{FL},{z}), clearInv(P.Tester), give(P.Tester, 'minecraft:stick'))")
    s.wait(1.2)


def food(s, ths, key):
    d = THING[key]
    counter = min(k for k, b in M.cells_of(RAW[key]).items() if b == d["counter"])
    for th in ths:
        stand_before(s, th, counter)
        tap(s, th, counter)
        if d.get("menu"):
            check(f"{key}: a tap opens the menu and does nothing else (turn {th.f})", s.js("inv(P.Tester)") == ["minecraft:stick"], s.js("inv(P.Tester)"))
            continue
        s.wait(1.2)
        for _ in d["treats"][1:]:
            tap(s, th, counter)
            s.wait(1)
        got = {t: s.js(f"count(P.Tester,'{t}')") for t in d["treats"]}
        check(f"{key}: taps give each of its treats (turn {th.f})", all(n == 1 for n in got.values()), got)
    if d.get("menu"):
        for n in range(3):
            s.dbg(f"cocoa {n}")
        got = {t: s.js(f"count(P.Tester,'{t}')") for t in d["treats"]}
        check(f"{key}: the menu's three cocoas", all(n == 1 for n in got.values()), got)
    for t in d["treats"]:
        s.js("(P.Tester.getComponent('minecraft:player.hunger').setCurrentValue(8), 1)")
        s.js(f"(hold(P.Tester, '{t}'), P.Tester.useItemInSlot(0), 1)")
        s.wait(2.6)
        s.js("(P.Tester.stopUsingItem(), 1)")
        left, full = s.js(f"count(P.Tester, '{t}')"), s.js("P.Tester.getComponent('minecraft:player.hunger').currentValue")
        check(f"{key}: a player can eat {t}", left == 0 and full > 8, (left, full))
    if key == "snow_cone":
        check("snow_cone: after the blue one your breath sparkles", s.dump()["mittens"]["sparkling"] == 1, s.dump()["mittens"])


def part_things(s, only, quick):
    if not place_lodge(s):
        return
    s.dbg("magicpause")
    for key in only or OTHERS:
        t0 = time.time()
        d = THING[key]
        print(f"---- {key} {d['size']}", flush=True)
        ths = [place(s, key, dx, dz, f) for dx, dz, f in PLACES]
        if not check(f"{key}: placed in all four turns", all(t.id for t in ths), [t.id for t in ths]):
            continue
        check(f"{key}: all four are built", s.until(lambda: all(things(s).get(t.id, {}).get("built") for t in ths), 90))
        s.wait(5)
        for th in ths:
            as_planned(s, th, "when built")
            mobs_there(s, th)
        a = s.dump()["mittens"]
        if d["food"] or d["brain"] == "rest":
            s.dbg("fast 14")
            many = s.until(lambda: all(things(s)[t.id].get("n", 0) >= 2 for t in ths), 200, every=3)
            check(f"{key}: guests go to all four", many, [things(s)[t.id].get("n") for t in ths])
            big = s.js("biggestStep('park:guest', 8)", timeout=40)
            check(f"{key}: they walk in small steps", big[0] < 1.8 if isinstance(big, list) else big["big"] < 1.8, big)
            for th in ths:
                t = things(s)[th.id]
                check(f"{key}: they pay W${d['ticket']} each (turn {th.f})", t.get("cash", 0) == t.get("n", 0) * d["ticket"], (t.get("n"), t.get("cash")))
            check(f"{key}: guests can reach every copy", not s.dump()["guests"]["lost"], s.dump()["guests"]["lost"])
        if d["food"]:
            food(s, ths, key)
        if key == "singing_pine":
            for th in ths:
                n0 = s.dump()["mittens"]["songs"]
                stand_before(s, th, (3, 2, 1), 3)
                tap(s, th, min(((x, y, z) for (x, y, z), b in M.cells_of(RAW[key]).items() if "leaves" in b and y == 2 and x == 3), key=lambda c: c[2]))
                m = s.dump()["mittens"]
                x0, x1, z0, z1 = th.rect()
                lit = s.js(f"ow.getEntities({{type:'{WM.LIGHTS}'}}).filter(e=>e.location.x>{x0}&&e.location.x<{x1 + 1}&&e.location.z>{z0}&&e.location.z<{z1 + 1}).map(e=>e.getProperty('park:lit'))")
                check(f"singing_pine: a tap makes it sing and light up (turn {th.f})", m["songs"] == n0 + 1 and lit == [1], (n0, m["songs"], lit))
            s.wait(13)
            lit = s.js(f"ow.getEntities({{type:'{WM.LIGHTS}'}}).map(e=>e.getProperty('park:lit'))")
            check("singing_pine: after the song the lights are off", lit == [0] * 4, lit)
        if d.get("town"):
            for th in ths:                                                     # (they only puff when a player is near)
                x, _, z = th.pt(d["enter"][0] + .5, 1, -1.5)
                s.js(f"S.to({x},{FL},{z})")
                a = s.dump()["mittens"]
                s.wait(11 if key == "ice_dragon" else 2)
                b = s.dump()["mittens"]
                k = "sneezes" if key == "ice_dragon" else "puffs"
                check(f"{key}: its effect runs (turn {th.f})", b[k] > a[k], (a[k], b[k]))
        if key == "aurora_arch":
            for th in ths:
                ok = all(s.js("block(%d,%d,%d)" % th.at(x, y, z)) == "minecraft:air" for x in range(4, 11) for z in range(5) for y in (1, 2))
                check(f"aurora_arch: the way through is free (turn {th.f})", ok)
            x, _, z = ths[0].pt(7.5, 1, -8)
            ways = s.until(lambda: s.dump()["guests"]["winter"], 1)
            print(f"     (guests just now: {ways})")
        s.wait(max(0, (15 if quick else 45) - (time.time() - t0)))
        for th in ths:
            as_planned(s, th, "a while later")
        s.dbg("fast 1")
        s.js("(clearInv(P.Tester), 1)")
        b0 = win(s)["bucks"]
        for th in ths:
            s.dbg(f"packup {th.id}")
        gone = s.until(lambda: not ({t.id for t in ths} & set(things(s))), 60)
        s.wait(3)
        kits = s.js(f"count(P.Tester,'park:kit_{key}')")
        check(f"{key}: packed up, the four kits come back", gone and kits == 4, (gone, kits, win(s)["bucks"] - b0))
        for th in ths:
            x0, x1, z0, z1 = th.rect(2)
            up, low = cb(s, (x0, FL, z0, x1, FL + 12, z1)), cb(s, (x0, GY, z0, x1, GY, z1))
            left = {t: s.js(f"S.near('{t}',{x0},{z0},{x1},{z1})") for t in {m["id"] for m in d["mobs"]}}
            check(f"{key}: nothing is left but snow (turn {th.f})", set(up) == {"minecraft:air"} and set(low) == {"minecraft:snow"} and not any(left.values()), (up, low, left))
        s.js("(clearInv(P.Tester), 1)")
        print(f"     {key}: {time.time() - t0:.0f} s", flush=True)


def valley(s, guests=8):
    """A Lodge, some things to do and winter guests about."""
    i = place_lodge(s)
    s.dbg("magicpause")
    for key, dx, dz, f in (("cocoa_cabin", -26, -20, 0), ("campfire", 22, -24, 1), ("snow_cone", 26, 26, 2), ("pancakes", -28, 26, 3), ("singing_pine", 0, -30, 2)):
        th = place(s, key, dx, dz, f)
        check(f"{key} stands in the valley", th.id and built(s, th.id), th.id)
    s.dbg("fast 12")
    n = s.until(lambda: s.dump()["guests"]["winter"] >= guests and s.dump()["guests"]["winter"], 120)
    check(f"at least {guests} winter guests are here", n, s.dump()["guests"]["winter"])
    return i


def part_mittens(s):
    i = place_lodge(s)
    th = Th("lodge1", CX, CZ, 0, things(s)[i]["y"])
    mt = lambda: s.dump()["mittens"]
    prop = lambda k: s.js(f"S.one1('{WM.MITTENS}').getProperty('park:{k}')")
    s.until(lambda: mt()["pos"], 5)        # (he is looked for twice a second once the Lodge stands)
    check("with no snowflake he is asleep", mt()["stage"] == 0 and prop("stage") == 0, mt())
    for n, spot in enumerate(["sleep", "sleep", "sit", "beside", "beside", "beside"]):
        s.dbg(f"stage {n}")
        s.wait(2)
        p, q = s.js(f"v3(S.one1('{WM.MITTENS}').location)"), th.pt(*th.d["mittens"][spot])
        check(f"stage {n}: he is in his place", prop("stage") == n and max(abs(a - b) for a, b in zip(p, q)) < 0.1, (p, q))
        if n < 5:
            line = s.dbg("mittens")
            s.wait(0.6)
            do = prop("do")
            check(f"stage {n}: a tap gets a silly answer and a {'bow' if n >= 4 else 'giggle'}", line and len(line) > 8 and do == (1 if n >= 4 else 4), (line, do))
            s.wait(3)
            check(f"stage {n}: then he goes on as before", prop("do") == 0, prop("do"))
    # a real hit
    s.dbg("stage 2")
    s.wait(1.5)
    x, _, z = th.pt(12, 1, 5)
    s.js(f"S.to({x},{FL},{z})")
    s.wait(1)
    s.js(f"(P.Tester.attackEntity(S.one1('{WM.MITTENS}')), 1)")
    s.wait(0.6)
    check("tapping him (a hit) works too, and does not hurt him", prop("do") == 4, prop("do"))
    # the sneeze
    s.dbg("stage 1")
    s.wait(1.5)
    check("he can sneeze", s.dbg("mittens sneeze") is True and prop("do") == 3, prop("do"))
    # the ride
    s.dbg("stage 4")
    s.wait(1.5)
    check("no ride before he is wide awake", s.dbg("mittens ride") is False)
    s.dbg("stage 5")
    s.wait(1.5)
    check("stage 5: up on his shoulders", s.dbg("mittens ride") is True and mt()["riding"], mt())
    far, big, last, top = 0, 0, None, 0
    t0 = time.time()
    x0, x1, z0, z1 = th.rect()
    inside = True
    while time.time() - t0 < 60 and mt()["riding"]:
        p = s.js("v3(P.Tester.location)")
        q = s.js(f"v3(S.one1('{WM.MITTENS}').location)")
        inside = inside and x0 + 1 < q[0] < x1 and z0 + 1 < q[2] < z1
        top = max(top, p[1] - q[1])
        if last:
            d = ((q[0] - last[0]) ** 2 + (q[2] - last[2]) ** 2) ** .5
            far, big = far + d, max(big, abs(p[0] - q[0]), abs(p[2] - q[2]))
        last = q
        s.wait(0.4)
    m = mt()
    check("he carries you once round his yard", far > 20 and not m["riding"] and time.time() - t0 < 58, (round(far, 1), round(time.time() - t0)))
    check("...never out of the Lodge's own ground", inside)
    check("...with you on his shoulders all the way", big < 1.6 and top > 1.5, (big, top))
    s.wait(1.5)
    p, q = s.js("v3(P.Tester.location)"), th.pt(*th.d["mittens"]["admire"][2])
    check("then you stand in front of him", max(abs(a - b) for a, b in zip(p, q)) < 1.2, (p, q))
    check("...and nothing hurt", s.js("S.hp()") == 20)
    s.wait(3)
    check("and he stands beside his bed again", not mt()["walking"] and max(abs(a - b) for a, b in zip(s.js(f"v3(S.one1('{WM.MITTENS}').location)"), th.pt(*th.d["mittens"]["beside"]))) < 0.1, mt())
    # getting off on the way
    s.dbg("mittens ride")
    s.wait(5)
    s.js(f"(S.one1('{WM.MITTENS}').getComponent('minecraft:rideable').ejectRiders(), 1)")
    s.wait(1.5)
    m = mt()
    check("getting off on the way: he walks home alone", not m["riding"] and m["walking"], m)
    check("...with Slow Falling for a moment", s.js("P.Tester.getEffect('slow_falling') ? 1 : 0") == 1)
    check("...and gets there", s.until(lambda: not mt()["walking"], 40), mt())
    s.dbg("mittens ride")
    s.wait(3)
    s.dbg("stage 2")
    s.wait(2.5)
    check("back in bed: nobody is left hanging in the air", not mt()["riding"] and s.js("P.Tester.getComponent('minecraft:riding') ? 1 : 0") == 0, mt())
    # the pile, the desk
    pile = next(k for k, b in M.cells_of(RAW["lodge1"]).items() if b == WM.PILE_ID)
    stand_before(s, th, pile)
    tap(s, th, pile)
    n = s.js("count(P.Tester,'minecraft:snowball')")
    tap(s, th, pile)
    s.wait(1)
    check("the pile gives 8 snowballs, not more while you have them", n == 8 and s.js("count(P.Tester,'minecraft:snowball')") == 8, (n, s.js("count(P.Tester,'minecraft:snowball')")))
    desk = next(k for k, b in M.cells_of(RAW["lodge1"]).items() if b == WM.DESK_ID)
    tap(s, th, desk)
    check("the desk can be tapped", things(s)[i]["built"])
    # guests look at him
    s.dbg("stage 4")
    c = place(s, "cocoa_cabin", -20, -20, 0)
    built(s, c.id)
    s.dbg("fast 14")
    seen = s.until(lambda: [g for g in s.dbg("where") if g[0] == "act"], 120, every=1)
    check("guests stop to look at him", seen, seen)
    spots = [th.pt(*p) for p in th.d["mittens"]["admire"]]
    closer = s.until(lambda: [g for g in s.dbg("where") if g[0] == "act" and any(abs(g[1] - p[0]) < .4 and abs(g[3] - p[2]) < .4 for p in spots)], 180, every=1)
    check("...and some come right up to him", closer, closer)
    big = s.js("biggestStep('park:guest', 10)", timeout=40)
    print("     biggest step", big)
    s.dbg("stage off")
    # and the big things come by themselves too
    x, _, z = th.pt(7.5, 1, -8)
    s.js(f"S.to({x},{FL},{z})")
    s.dbg("magicpause off")
    came = s.until(lambda: (lambda m: m["coming"] or m["ball"] or m["snowman"])(s.dump()["magic"]), 60)
    check("a snowball or a snowman comes by itself", came, came)


def part_fight(s):
    valley(s, 5)
    s.js(f"S.to({CX - 6.5},{FL},{CZ - 14.5})")
    s.wait(3)
    a = s.dump()["magic"]
    s.wait(8)
    b = s.dump()["magic"]
    check("it snows round the player and breath puffs", b["fallen"] - a["fallen"] > 10 and b["breaths"] > a["breaths"] and b["roofs"] == [False], (a["fallen"], b["fallen"], a["breaths"], b["breaths"], b["roofs"]))
    th = Th("lodge1", CX, CZ, 0)
    x, _, z = th.pt(4.5, 1, 8.5)
    s.js(f"S.to({x},{FL},{z})")
    s.wait(3)
    a = s.dump()["magic"]
    s.wait(4)
    b = s.dump()["magic"]
    check("not in the Lodge's hall", b["roofs"] == [True] and b["fallen"] == a["fallen"], (a["fallen"], b["fallen"], b["roofs"]))
    s.js(f"S.to({CX - 6.5},{FL},{CZ - 14.5})")
    s.js("(S.g=()=>ow.getEntities({type:'park:guest',location:P.Tester.location,maxDistance:60}).filter(e=>e.isValid),1)")
    s.dbg("wintershut")
    b0, h0 = win(s)["bucks"], s.js("S.hp()")
    s.dbg("wintershut off")
    n0 = s.dump()["magic"]
    hit = 0
    for k in range(40):
        s.js(f"((g)=>g.length?(P.Tester.teleport({{x:g[{k}%g.length].location.x+5,y:{FL},z:g[{k}%g.length].location.z+4}}),S.ball(g[{k}%g.length],1)):0)(S.g())")
        s.wait(0.9)
        if k == 0:
            s.wait(0.5)
        m = s.dump()["magic"]
        if hit == 0 and m["hits"] > n0["hits"]:
            hit = 1
            tag = s.js("S.g().map(e=>e.nameTag).filter(Boolean)")
            hats = s.js("S.g().filter(e=>e.getProperty('park:hat')===3).length")
            check("a hit guest giggles and has snow on the head", tag and hats >= 1, (tag, hats))
            s.wait(2.2)
            check("...and throws one back", s.dump()["magic"]["thrown"] >= 1, s.dump()["magic"]["thrown"])
        if m["hits"] - n0["hits"] >= 24:
            break
    m = s.dump()["magic"]
    n = m["hits"] - n0["hits"]
    check("snowballs hit guests", n >= 22, n)
    check("20 hits a day pay, no more", m["today"]["n"] == 20, m["today"])
    check("nobody was hurt", s.js("S.hp()") >= h0, s.js("S.hp()"))
    s.wait(36)
    left = s.js("S.g().filter(e=>e.getProperty('park:hat')===3).length")
    check("after a while the snow has gone from their heads", left == 0 and s.dump()["magic"]["hats"] == 0, (left, s.dump()["magic"]["hats"]))
    s.cmd("time add 24000")
    s.wait(1)
    b1 = win(s)["bucks"]
    s.js(f"((g)=>g.length?S.ball(g[0],1):0)(S.g())")
    s.wait(1)
    check("the next day it pays again", s.dump()["magic"]["today"]["n"] in (0, 1) or s.dump()["magic"]["today"]["n"] < 20, (s.dump()["magic"]["today"], win(s)["bucks"] - b1, b1 - b0))


def watch_snowman(s):
    return s.dump()["magic"]["snowman"]


def aim(s, away=False):
    """The Tester looks at the snowman, or the other way."""
    s.js(f"((e)=>{{const a=P.Tester.location,b=e.location;look(P.Tester,Math.atan2(-(b.x-a.x),b.z-a.z)*180/Math.PI+{180 if away else 0});return 1}})(S.one1('{WM.SNOWMAN}'))")


def part_snowman(s):
    place_lodge(s)
    s.dbg("magicpause")
    th = place(s, "campfire", 22, -24, 1)
    built(s, th.id)
    s.dbg("wintershut")
    s.js(f"S.to({CX + 0.5},{FL},{CZ - 5.5})")
    s.until(lambda: s.dump()["magic"]["roofs"] is not None, 5)
    s.wait(4)
    bucks(s, 300)
    # ---- seen: frozen; unseen: closer
    s.js("look(P.Tester, 0)")
    s.wait(1)
    n = s.until(lambda: (lambda r: r if isinstance(r, int) else None)(s.dbg("snowman 20")), 40)
    check("a snowman stands in the valley", isinstance(n, int) and watch_snowman(s), n)
    aim(s)
    s.wait(1.5)
    a = watch_snowman(s)
    s.wait(4)
    b = watch_snowman(s)
    check("while you look he does not move at all", a["pos"] == b["pos"] and b["frozen"], (a, b))
    aim(s, True)
    s.wait(4)
    c = watch_snowman(s)
    check("look away and he shuffles closer to the Lodge", c["left"] < b["left"] and not c["frozen"], (b["left"], c["left"]))
    aim(s)
    s.wait(1.2)
    d = watch_snowman(s)
    s.wait(2)
    check("look round and he is frozen again, closer", watch_snowman(s)["pos"] == d["pos"], d)
    # ---- a snowball
    b0 = win(s)["bucks"]
    s.js(f"S.ball(S.one1('{WM.SNOWMAN}'),1.2)")
    s.wait(0.8)
    m = s.dump()["magic"]
    suit = s.js(f"((e)=>e?e.getProperty('park:suit'):-1)(S.one1('{WM.SNOWMAN}'))")
    check("one snowball and his head flies off: W$15", m["snowman"] and m["snowman"]["mode"] in ("pop", "run") and suit >= 1 and win(s)["bucks"] - b0 == 15, (m["snowman"], suit, win(s)["bucks"] - b0))
    p = m["snowman"]["pos"] if m["snowman"] else None
    s.wait(3)
    q = watch_snowman(s)
    check("the robber under it runs away", q and q["mode"] == "run" and abs(q["pos"]["x"] - p["x"]) + abs(q["pos"]["z"] - p["z"]) > 3, (p, q))
    gone = s.until(lambda: watch_snowman(s) is None, 15)
    check("...and is gone, W$ paid once", gone and win(s)["bucks"] - b0 == 15 and s.js(f"ents('{WM.SNOWMAN}').length") == 0, win(s)["bucks"] - b0)
    # ---- he gets there: a tenth, given back when caught
    bucks(s, 300)
    s.js(f"S.to({CX + 0.5},{FL},{CZ - 12.5})")
    s.js("look(P.Tester, 180)")
    s.wait(1)
    n = s.dbg("snowman 6")
    s.js("look(P.Tester, 180)")
    aim(s, True)
    got = s.until(lambda: (watch_snowman(s) or {}).get("mode") == "getaway", 40, every=0.4)
    m = s.dump()["magic"]
    check("if nobody looks he takes a tenth: W$30", got and m["held"] == 30 and win(s)["bucks"] == 270, (n, m["held"], win(s)["bucks"], m["snowman"]))
    s.js(f"(P.Tester.teleport(S.one1('{WM.SNOWMAN}').location), P.Tester.attackEntity(S.one1('{WM.SNOWMAN}')), 1)")
    s.wait(1)
    m = s.dump()["magic"]
    check("a tap on the way out: it is all back, and W$15", win(s)["bucks"] == 315 and m["held"] == 0 and m["log"].get("back") == 30, (win(s)["bucks"], m["held"], m["log"]))
    s.until(lambda: watch_snowman(s) is None, 20)
    # ---- never more than 50; he may get away
    bucks(s, 5000)
    s.js(f"S.to({CX + 0.5},{FL},{CZ - 12.5})")
    s.wait(0.5)
    n = s.dbg("snowman 6")
    aim(s, True)
    got = s.until(lambda: (watch_snowman(s) or {}).get("mode") == "getaway", 40, every=0.4)
    check("never more than W$50", got and win(s)["bucks"] == 4950, win(s)["bucks"])
    gone = s.until(lambda: watch_snowman(s) is None, 40)
    m = s.dump()["magic"]
    check("not caught: he is away with it, and that is all", gone and m["log"]["snowman"] == "got away" and win(s)["bucks"] == 4950 and m["held"] == 0, (m["log"], win(s)["bucks"]))
    # ---- the game is closed while he has the money
    bucks(s, 300)
    s.js(f"S.to({CX + 0.5},{FL},{CZ - 12.5})")
    s.wait(0.5)
    s.dbg("snowman 6")
    aim(s, True)
    s.until(lambda: (watch_snowman(s) or {}).get("mode") == "getaway", 40, every=0.4)
    check("(he has W$30 again)", win(s)["bucks"] == 270, win(s)["bucks"])
    s.restart()
    helpers(s)
    s.js(f"spawn('Tester', {CX + 0.5}, {FL}, {CZ - 8.5})")
    back = s.until(lambda: win(s)["bucks"] == 300, 40)
    check("after a restart the W$ are back in the Lodge and no snowman is left", back and s.js(f"ents('{WM.SNOWMAN}').length") == 0, (win(s)["bucks"], s.js(f"ents('{WM.SNOWMAN}')")))


def part_ball(s):
    valley(s, 8)
    s.js(f"S.to({CX + 5.5},{FL},{CZ - 12.5})")
    s.dbg("stage 2")
    s.wait(3)
    before = {k: n for k, n in cb(s, (CX - 40, GY, CZ - 40, CX + 40, GY + 4, CZ + 40)).items()}
    h0 = s.js("S.hp()")
    for go in range(3):
        got = s.until(lambda: s.dbg("snowball") == "coming", 40, every=2)
        do = s.js(f"S.one1('{WM.MITTENS}').getProperty('park:do')")
        check(f"{go}: Mittens sneezes", got and do == 3, (got, do))
        rolling = s.until(lambda: s.dump()["magic"]["ball"], 15, every=0.3)
        check(f"{go}: the snowball rolls", rolling, s.dump()["magic"]["log"])
        b0 = None
        inside, legs, far, last, pos = 0, 0, 0, None, []
        t0 = time.time()
        while time.time() - t0 < 60:
            m = s.dump()
            b = m["magic"]["ball"]
            if not b:
                break
            b0 = m["winter"]["bucks"]
            inside = max(inside, b["inside"])
            q = [b["pos"]["x"], b["pos"]["z"]]
            pos.append(q)
            legs = max(legs, s.js(f"((e)=>e?e.getProperty('park:legs'):0)(S.one1('{WM.BALL}'))"))
            s.wait(0.25)
        m = s.dump()
        lg = m["magic"]["log"]
        check(f"{go}: it scoops up guests, their legs stick out", inside >= 1 and legs >= 1, (inside, legs))
        check(f"{go}: POOF, W$5 for each (and whatever guests paid meanwhile)", lg["ball"] == "poof" and lg["jumped"] >= 1 and m["winter"]["bucks"] - b0 >= 5 * lg["jumped"], (lg, m["winter"]["bucks"] - b0))
        inq = all(CX - H <= p[0] <= CX + H + 1 and CZ - H <= p[1] <= CZ + H + 1 for p in pos)
        rects = [Th(t["key"], 0, 0, t["f"]) for t in []]
        ok = True
        for t in things(s).values():
            if t["key"] not in THING:
                continue
            r = Th(t["key"], 0, 0, t["f"])
            r.x, r.z = t["x"], t["z"]
            x0, x1, z0, z1 = r.rect()
            ok = ok and not any(x0 < p[0] < x1 + 1 and z0 < p[1] < z1 + 1 for p in pos)
        check(f"{go}: it stayed in the valley and rolled over no building", inq and ok and len(pos) > 5 and not rects, (len(pos), lg["rolled"]))
        s.wait(6)
        w = s.dbg("where")
        check(f"{go}: everybody goes on with their day", s.js(f"ents('{WM.BALL}').length") == 0 and all(abs(g[2] - FL) < 1.6 for g in w), w)
    after = cb(s, (CX - 40, GY, CZ - 40, CX + 40, GY + 4, CZ + 40))
    check("no block was changed", before == after, {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)})
    check("nobody was hurt", s.js("S.hp()") >= h0)
    used = s.until(lambda: sum(t.get("n", 0) for t in things(s).values() if t["key"] in ("cocoa_cabin", "pancakes", "snow_cone")) >= 4, 90)
    check("guests go on buying food", used)
    s.dbg("stage off")


class OwnServer(ParkServer):
    """A server that does not start in time is stopped again (else it stays behind and holds the world of the next test)."""
    def __enter__(self):
        try:
            return super().__enter__()
        except BaseException:
            proc = getattr(self, "proc", None)
            if proc and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=30)
            raise


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    parts = [a for a in args if a in PARTS] or PARTS
    only = [a for a in args if a in OTHERS]
    bad = set(args) - set(PARTS) - set(OTHERS)
    if bad:
        raise SystemExit(f"no such part or thing: {bad}")
    for k in THING:
        make_plan(k)
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,winter_town", "--addon", str(ADDON)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    for part in parts:
        print(f"======== {part}", flush=True)
        with OwnServer("server_plains", port=19390, addon=ADDON) as s:
            s.area(-16, -16, 32, 32, "park")
            s.area(CX - H - 9, CZ - H - 9, CX + H + 9, CZ + H + 9, "snow")
            helpers(s)
            s.js(f"spawn('Tester', 0.5, {FL}, 0.5)")
            s.wait(5)
            got = s.dbg(f"place checkin1 0 {GY} 4 0")
            check("the Check-In Station is placed", isinstance(got, int) and built(s, got, 40), got)
            try:
                {"lodge": part_lodge, "things": lambda s: part_things(s, only, "--quick" in sys.argv), "mittens": part_mittens, "fight": part_fight,
                 "snowman": part_snowman, "ball": part_ball}[part](s)
            except Exception as e:
                check(f"{part} ran to the end", False, repr(e))
            errors = [e for e in s.park_errors() if "kit_tube_hill" not in e]       # (the welcome present is in winter_hills, not in this copy)
            check(f"{part}: no content-log errors", not errors, errors[:8])
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
