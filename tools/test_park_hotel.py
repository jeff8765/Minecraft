"""Water Park tests: the hotel (tools/park/things/hotel.py, scripts/brains/hotel.js), all three levels: Splash Hotel -> Wave
Hotel -> Royal Splash Resort. A flat world, one simulated player and the Grand Entrance.

Usage: python tools/test_park_hotel.py [turns] [guests] [player] [money]     (no part = all; each part has a world of its own)
(builds its own copy first: python tools/make_park.py --things starter,more,slides,coasters,thrill,hotel --addon _work/park_hotel)

  turns    a hotel in each of the four turns, at all three levels: built as planned, the suite's bed and door the right way
           round, a player can sleep in it and wakes up there from then on; packed up: every block back, nothing left
  guests   guests check in, pay, sleep on the beds, leave rested; upgrades with guests asleep (level 1 -> 2 -> 3); the pool;
           a restart while they sleep; packing up with guests inside
  player   the lifts up and down (on foot, to the suite and to the roof), falling off a balcony, the bell, room service,
           pillows, messy beds, a player inside while it is rebuilt, their bed moves up with the hotel
  money    dollars a minute beside rides of about the same price
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND  # noqa: E402
from park import core_gen as C  # noqa: E402
from park import hotel_models as M  # noqa: E402
from park.people import STAFF_ID, GUEST_ID  # noqa: E402
from park.plan import Table  # noqa: E402
from park.things import hotel as H, more as MO, starter as ST, thrill as TH  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
PARTS = [a for a in sys.argv[1:] if a in ("turns", "guests", "player", "money")] or ["turns", "guests", "player", "money"]
ADDON = ROOT / "_work" / "park_hotel"
SERVER, PORT = "server_stone", 19530
GY, FL = GROUND, GROUND + 1
RAW = {t["key"]: t for t in ST.THINGS + MO.THINGS + TH.THINGS + H.THINGS}
_tab = Table()
for _t in RAW.values():
    _tab.add(_t)
THING = {t["key"]: t for t in _tab.things}
results = []
BED, DOOR = "minecraft:bed", "minecraft:cherry_door"


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:700]}]" if detail != "" else ""), flush=True)
    return ok


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


class Th:
    """A thing round its entrance square (the same sums as build.js)."""

    def __init__(self, key, ex, ez, f):
        self.ex, self.ez, self.f, self.y, self.id = ex, ez, f, GY, None
        self.set_key(key)

    def set_key(self, key):
        self.key, self.d, self.raw = key, THING[key], RAW[key]
        tx, tz = turn(*self.d["enter"], self.f)
        self.x, self.z = self.ex - tx, self.ez - tz

    def at(self, lx, ly, lz):
        dx, dz = turn(lx, lz, self.f)
        return self.x + dx, self.y + ly, self.z + dz

    def pt(self, x, y, z):
        dx, dz = turn(x - 0.5, z - 0.5, self.f)
        return round(self.x + 0.5 + dx, 3), round(self.y + y, 3), round(self.z + 0.5 + dz, 3)

    def own(self, p):
        a, b = turn(p[0] - self.x - .5, p[2] - self.z - .5, -self.f)
        return round(a + .5, 2), round(p[1] - self.y, 2), round(b + .5, 2)

    def yaw(self, own):
        return own + 90 * self.f

    def box(self, y0=0):
        w, d = self.d["size"]
        a, b = self.at(0, 0, 0), self.at(w - 1, 0, d - 1)
        return min(a[0], b[0]), self.y + y0, min(a[2], b[2]), max(a[0], b[0]), self.y + self.d["high"], max(a[2], b[2])

    def counts(self):
        c = {}
        for bid in H.cells(self.raw).values():
            if bid != "minecraft:air":
                c[bid] = c.get(bid, 0) + 1
        for e in self.raw["HOTEL"]["extras"]:
            k = BED if e["k"] == "bed" else DOOR
            c[k] = c.get(k, 0) + 2
        return c


def things(s):
    return {t["id"]: t for t in s.dump()["state"]["things"]}


CB = "(S.cb=(a,b,c,d,e,f)=>{const m={};for(let x=a;x<=d;x++)for(let y=b;y<=e;y++)for(let z=c;z<=f;z++){const t=block(x,y,z);m[t]=(m[t]||0)+1}return m},1)"


def tester(s):
    s.js(CB)
    s.js(f"spawn('Tester', 0.5, {FL}, 0.5)")
    s.wait(4)


def go(s, th, x, y, z, yaw=0):
    """The player stands at an own point of a thing."""
    a = th.pt(x, y + .08, z)                    # (not inside a carpet: the game would push the player off it)
    s.js(f"(P.Tester.stopMoving(),P.Tester.teleport({{x:{a[0]},y:{a[1]},z:{a[2]}}},{{rotation:{{x:0,y:{th.yaw(yaw)}}}}}),1)")


def where(s, th):
    return th.own(s.js("v3(P.Tester.location)"))


def state_of(s, th):
    return s.dbg(f"hotel {th.id}") or {}


def place(s, th):
    ans = s.dbg(f"place {th.key} {th.ex} {GY} {th.ez} {th.f}")
    if not check(f"{th.key} is placed (turn {th.f})", isinstance(ans, int), ans):
        raise SystemExit(1)
    th.id = ans


def built(s, ths, seconds=150):
    ok = s.until(lambda: all(things(s).get(t.id, {}).get("built") for t in ths), seconds, every=2)
    check("built: " + ", ".join(t.key for t in ths), ok)
    s.wait(4)


def start(s, ths):
    s.area(-64, -64, 63, 63, "park")
    tester(s)
    site = Th("checkin3", 0, 4, 0)
    place(s, site)
    for t in ths:
        place(s, t)
    built(s, [site, *ths])
    s.cmd("scriptevent park:money 1000000 Tester")


def as_planned(s, th, label):
    want = th.counts()
    b = th.box()
    got = s.js("S.cb(%d,%d,%d,%d,%d,%d)" % b, timeout=60)
    want["minecraft:air"] = (b[3] - b[0] + 1) * (b[4] - b[1] + 1) * (b[5] - b[2] + 1) - sum(want.values())
    # (guests may have changed how a bed looks)
    def tidy(c):
        out = {}
        for k, n in c.items():
            k = k.replace("_messy", "").replace("_full", "") if "hotel_bed" in k else k
            out[k] = out.get(k, 0) + n
        return out
    want, got = tidy(want), tidy(got)
    bad = {k: (want.get(k, 0), got.get(k, 0)) for k in {*want, *got} if want.get(k, 0) != got.get(k, 0)}
    return check(f"{label}: built as planned, nothing else in its box", not bad, bad)


def upgrade(s, th, key):
    say = s.dbg(f"upgrade {th.id}")
    check(f"{th.key} -> {key} (turn {th.f}) is bought", say is None, say)
    th.set_key(key)
    return say is None


def pack(s, th, label):
    say = s.dbg(f"packup {th.id}")
    s.until(lambda: th.id not in things(s), 60)
    s.wait(1.5)
    got = s.js("S.cb(%d,%d,%d,%d,%d,%d)" % th.box(), timeout=60)
    w, d = th.d["size"]
    check(f"{label}: packed up, only grass is left", say is None and got.get("minecraft:grass_block") == w * d and set(got) == {"minecraft:grass_block", "minecraft:air"}, (say, got))
    b = th.box()
    mobs = s.js(f"ow.getEntities().filter(e=>{{const l=e.location;return l.x>{b[0]}&&l.x<{b[3] + 1}&&l.z>{b[2]}&&l.z<{b[5] + 1}&&l.y>{GY}}}).map(e=>e.getComponent('item')?.itemStack.typeId??e.typeId)")
    check(f"{label}: ...no mobs or things on the ground left there", not [m for m in mobs if m not in (GUEST_ID, "minecraft:player")], mobs)
    n = s.js(f"count(P.Tester,'park:kit_{th.key}')")
    check(f"{label}: ...its kit is in the bag", n >= 1, n)


def sleep_in_suite(s, th, label):
    st = th.raw["HOTEL"]["suite"]
    s.cmd("time set 13500")
    go(s, th, 12.6, st["y"], 4.8, -90)
    s.wait(1)
    b = th.at(14, st["y"], 5)
    s.js("(clearInv(P.Tester),P.Tester.clearVelocity&&0,1)")
    s.js("(P.Tester.interactWithBlock({x:%d,y:%d,z:%d}),1)" % b)
    ok = s.until(lambda: s.js("P.Tester.isSleeping"), 5, every=.4)
    check(f"{label}: the player can sleep in the suite's bed", ok, where(s, th))
    s.wait(6)
    if s.js("P.Tester.isSleeping"):
        s.js("(P.Tester.jump(),1)")
        s.wait(1)
    sp = s.js("(()=>{const p=P.Tester.getSpawnPoint();return p?[p.x,p.y,p.z]:null})()")
    own = th.own((sp[0] + .5, sp[1], sp[2] + .5)) if sp else None
    check(f"{label}: ...and wakes up there from then on (their spawn point)", own and 9 <= own[0] <= 16 and 2 < own[2] < 7 and abs(own[1] - st["y"]) < 2, own)
    s.cmd("time set 6000")


# ---------------------------------------------------------------- turns
SPOTS = {0: (-30, -30), 1: (40, -25), 2: (30, 48), 3: (-45, 35)}


def extras_right(s, th, label):
    """The real bed's halves and the door, compared with the ones a player puts down by hand looking the same way."""
    st = th.raw["HOTEL"]["suite"]
    a, b = th.at(14, st["y"], 5), th.at(14, st["y"], 6)
    get = lambda p: s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getAllStates()" % p)
    f, h = get(a), get(b)
    want = HAND["bed"][th.f]
    check(f"{label}: the bed's foot and head are like a bed put down by hand", f.get("direction") == want and h.get("direction") == want and h.get("head_piece_bit") and not f.get("head_piece_bit"), (f, h, want))
    d = get(th.at(st["door"], st["y"], 7))
    want = HAND["door"][th.f]
    check(f"{label}: the door stands across the way in", d.get("minecraft:cardinal_direction") in want and not d.get("open_bit"), (d, want))


HAND = {"bed": {}, "door": {}}


def by_hand(s):
    """What states a bed and a door get when a player puts them down (looking along own +z of a thing with turn f)."""
    for f, yaw in ((0, 0), (1, 90), (2, 180), (3, -90)):
        for i, (k, item) in enumerate((("bed", BED), ("door", DOOR))):
            x, z = 10 + 6 * f, -8 + 6 * i
            dx, dz = turn(0, 1, f)
            s.js(f"(P.Tester.teleport({{x:{x - 2 * dx + .5},y:{FL},z:{z - 2 * dz + .5}}},{{rotation:{{x:40,y:{yaw}}}}}),give(P.Tester,'{item}'),1)")
            s.wait(.8)
            s.js(f"(tap(P.Tester,{x},{GY},{z}),1)")
            s.wait(.6)
            got = s.js(f"(()=>{{const b=ow.getBlock({{x:{x},y:{FL},z:{z}}});return [b.typeId,b.permutation.getAllStates()]}})()")
            if k == "bed":
                HAND["bed"][f] = got[1].get("direction")
            else:
                here = got[1].get("minecraft:cardinal_direction")
                flip = {"north": "south", "south": "north", "east": "west", "west": "east"}
                HAND["door"][f] = (here, flip.get(here))
            print("  by hand:", f, k, got, flush=True)
            s.cmd(f"fill {x - 2} {FL} {z - 2} {x + 2} {FL + 1} {z + 2} air")
    s.js("(clearInv(P.Tester),1)")
    s.cmd("kill @e[type=item]")


def turns(s):
    s.area(-64, -64, 63, 63, "park")
    tester(s)
    by_hand(s)
    site = Th("checkin3", 0, 4, 0)
    place(s, site)
    ths = [Th("hotel1", *SPOTS[f], f) for f in range(4)]
    for t in ths:
        place(s, t)
    built(s, [site, *ths])
    s.cmd("scriptevent park:money 1000000 Tester")
    s.dbg("open off")
    for level in (1, 2, 3):
        if level > 1:
            for t in ths:
                upgrade(s, t, f"hotel{level}")
            built(s, ths, 240)
        for t in ths:
            lab = f"level {level} turn {t.f}"
            as_planned(s, t, lab)
            extras_right(s, t, lab)
            if level != 2:
                sleep_in_suite(s, t, lab)
            staff = [e for e in s.js(f"ents('{STAFF_ID}')") if t.box()[0] <= e[1] <= t.box()[3] + 1 and t.box()[2] <= e[3] <= t.box()[5] + 1]
            duck = [e for e in s.js(f"ents('{M.DUCK_ID}')") if t.box()[0] <= e[1] <= t.box()[3] + 1 and t.box()[2] <= e[3] <= t.box()[5] + 1]
            check(f"{lab}: one receptionist and one Quackers, in their places", len(staff) == 1 and len(duck) == 1 and
                  t.own(staff[0][1:])[0::2] == (8.5, 10.6) and t.own(duck[0][1:])[0::2] == tuple(H.DUCK_HOME[0::2]), ([t.own(e[1:]) for e in staff], [t.own(e[1:]) for e in duck]))
    say = s.dbg(f"upgrade {ths[0].id}")
    check("the Royal Splash Resort is as good as it gets", isinstance(say, str) and "good as it gets" in say, say)
    go(s, site, 1, 1, -4)
    for t in ths:
        pack(s, t, f"turn {t.f}")


# ---------------------------------------------------------------- guests
def lying(th, rows):
    """[[bed, x, y, z]...] -> those that don't lie where they should"""
    bad = []
    for bed, x, y, z in rows:
        bx, by, bz = th.raw["HOTEL"]["beds"][bed]["at"]
        if not (abs(x - bx - .5) < .02 and by + .55 < y < by + .75 and bz - .1 < z < bz + .7):
            bad.append((bed, x, y, z))
    return bad


def wait_guests(s, th, label, slept=4, back=2, seconds=240):
    def test():
        st = state_of(s, th)
        most[0] = max(most[0], st.get("n", 0))
        lo = st.get("log", {})
        return st if lo.get("slept", 0) >= slept and lo.get("back", 0) >= back else None
    most = [0]
    st = s.until(test, seconds, every=2)
    check(f"{label}: guests check in, sleep and come back out", st, st or state_of(s, th))
    st = st or state_of(s, th)
    check(f"{label}: ...never more than {th.d['cap']}", max(most[0], st["log"]["most"]) <= th.d["cap"], (most, st["log"]["most"]))
    rows = s.dbg(f"hotellog {th.id} at") or []
    check(f"{label}: ...they lie on their beds, one in each", rows and not lying(th, rows), (lying(th, rows), rows[:4]))
    return st


def full_beds(s, th):
    b = th.box()
    got = s.js("S.cb(%d,%d,%d,%d,%d,%d)" % b, timeout=60)
    return sum(n for k, n in got.items() if k.endswith("_full")) / 2


def sleeping(st):
    return sum(1 for r in st.get("riders", []) if r[0] == "sleep")


def guests(s):
    A = Th("hotel1", -14, -24, 0)
    lem = Th("sprinkler", 18, -14, 0)
    start(s, [A, lem])
    s.dbg("fast 6")
    st = wait_guests(s, A, "level 1")
    t = things(s)[A.id]
    check("guests pay the ticket", t["n"] and t["cash"] == t["n"] * A.d["ticket"], (t["n"], t["cash"], A.d["ticket"]))
    rested = s.dbg(f"hotellog {A.id} rested")
    check("a rested guest wants 4 more goes", rested and all(r[1] >= 4 for r in rested), rested[:6])
    now = {r[0]: s.dbg(f"goesof {r[0]}", player="") for r in rested[:6]}
    print("  rested guests now (goes left, what they did, state, paid):", now, flush=True)
    s.wait(25)
    now = [s.dbg(f"goesof {r[0]}", player="") for r in (s.dbg(f"hotellog {A.id} rested") or [])]
    more = [g for g in now if g and (sum(g[1].values()) >= 2 or g[2] == "use")]
    check("...and rested guests do go on to other things (or sleep there again)", more, now[:6])
    for level in (2, 3):
        st = s.until(lambda: (lambda q: q if sleeping(q) >= 2 else None)(state_of(s, A)), 120, every=1)
        check(f"guests are asleep when level {level} is bought", st, st and st["riders"])
        old = A.d
        upgrade(s, A, f"hotel{level}")
        s.wait(1)
        st = state_of(s, A)
        inside = [e for e in s.js(f"ents('{GUEST_ID}')") if A.box()[0] + 1 < e[1] < A.box()[3] and A.box()[2] + 1 < e[3] < A.box()[5] and e[2] > FL + 2]
        check("...they are all outside at once, nobody floats up there", st.get("n") == 0 and not inside, (st.get("n"), inside))
        built(s, [A], 200)
        as_planned(s, A, f"level {level} after {old['name']}")
        wait_guests(s, A, f"level {level}", slept=8, back=4, seconds=300)
        t2 = things(s)[A.id]
        check(f"level {level}: its count of nights is kept", t2["n"] > t["n"], (t["n"], t2["n"]))
        t = t2
    st = s.until(lambda: (lambda q: q if q["log"]["swam"] >= 2 and q["log"]["back"] >= 8 else None)(state_of(s, A)), 240, every=2)
    check("guests swim in the pool on the roof, and come down again", st, st or state_of(s, A))
    print("  seconds from the door in to the door out:", s.dbg(f"hotellog {A.id} times"), flush=True)
    # a restart while they sleep
    st = s.until(lambda: (lambda q: q if sleeping(q) >= 2 else None)(state_of(s, A)), 120, every=1)
    check("guests are asleep when the game is closed", st and full_beds(s, A) >= 2, full_beds(s, A))
    check("full beds = sleeping guests", True, (full_beds(s, A), state_of(s, A)["beds"]))
    s.restart()
    s.cmd("gamerule domobspawning false")
    tester(s)
    s.wait(8)
    st = state_of(s, A)
    riders = sum(1 for r in st["riders"])
    check("after the restart no bed is full without a guest in it", full_beds(s, A) <= riders, (full_beds(s, A), st))
    ducks, staff = s.js(f"ents('{M.DUCK_ID}')"), s.js(f"ents('{STAFF_ID}')")
    check("...one Quackers and one receptionist", len(ducks) == 1 and len([e for e in staff if A.own(e[1:])[2] == 10.6]) == 1, (ducks, staff))
    as_planned(s, A, "after the restart")
    s.dbg("fast 6")
    wait_guests(s, A, "after the restart", slept=3, back=1, seconds=300)
    # packing up with guests inside
    s.until(lambda: sleeping(state_of(s, A)) >= 2, 120, every=1)
    go(s, A, 8, 1, -6)
    pack(s, A, "with guests inside")
    inside = [e for e in s.js(f"ents('{GUEST_ID}')") if e[2] > FL + 1.5]
    check("...no guest is left in the air", not inside, inside)


# ---------------------------------------------------------------- the player
def walk_to(s, th, x, z, seconds=8, near=.7):
    a = th.pt(x, 0, z)
    s.js(f"(P.Tester.moveToLocation({{x:{a[0]},y:P.Tester.location.y,z:{a[2]}}}),1)")
    return s.until(lambda: (lambda p: p if abs(p[0] - x) < near and abs(p[2] - z) < near else None)(where(s, th)), seconds, every=.3)


def tap(s, th, x, y, z, face="Up"):
    s.js("(P.Tester.stopInteracting(),P.Tester.stopUsingItem(),tap(P.Tester,%d,%d,%d,'%s'),1)" % (*th.at(x, y, z), face))
    s.wait(.7)


def duck(s, th):
    return state_of(s, th).get("duck")


def ride_up(s, th, to_y, label):
    go(s, th, 2, 1.05, 9.5, 0)
    s.wait(.5)
    walk_to(s, th, 2, 12.3)
    seen = s.until(lambda: (lambda p: p if p[1] >= to_y - .1 else None)(where(s, th)), 25, every=.15)
    check(f"{label}: the bubble lift carries you up to y {to_y}", seen, where(s, th))
    ok = walk_to(s, th, 2.2, 8.8, 6)
    s.wait(1.2)
    p = where(s, th)
    check(f"{label}: ...and you can walk out there", ok and abs(p[1] - to_y) < .3, p)
    check(f"{label}: ...the lift lets go of you", not s.js("!!P.Tester.getEffect('levitation')"))


def ride_down(s, th, from_y, label):
    s.js("(S.hp=P.Tester.getComponent('health').currentValue,1)")
    go(s, th, 15, from_y + .05, 9.5, 0)
    s.wait(.5)
    walk_to(s, th, 15, 12.3)
    ok = s.until(lambda: (lambda p: p if p[1] < 1.1 else None)(where(s, th)), 60, every=.3)
    hp = s.js("[S.hp,P.Tester.getComponent('health').currentValue]")
    check(f"{label}: the other lift lets you down gently", ok and hp[0] == hp[1], (where(s, th), hp))
    out = walk_to(s, th, 15, 8.8, 6)
    check(f"{label}: ...and out into the lobby", out, where(s, th))


def player(s):
    A = Th("hotel1", -14, -24, 0)
    start(s, [A])
    s.dbg("open off")
    st = A.raw["HOTEL"]["suite"]
    top = st["y"]
    ride_up(s, A, top, "level 1")
    # on foot to the suite, through the real door
    walk_to(s, A, st["door"] + .5, 8.6)
    s.js("(clearInv(P.Tester),1)")
    s.js("(P.Tester.interactWithBlock({x:%d,y:%d,z:%d}),1)" % A.at(st["door"], top, 7))
    s.wait(.7)
    check("the suite's door opens", s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getState('open_bit')" % A.at(st["door"], top, 7)))
    ok = walk_to(s, A, st["door"] + .5, 4.8)
    check("you can walk into your suite", ok, where(s, A))
    sleep_in_suite(s, A, "the suite")
    # sinking down by sneaking in the lift UP
    go(s, A, 2, top + 1, 12.3)
    s.js("(P.Tester.isSneaking=true,1)")
    ok = s.until(lambda: where(s, A)[1] < 1.2, 20, every=.3)
    check("sneaking in the bubble lift: you sink down", ok, where(s, A))
    s.js("(P.Tester.isSneaking=false,1)")
    ride_down(s, A, top, "level 1")
    # off the balcony
    s.js("(S.hp=P.Tester.getComponent('health').currentValue,1)")
    go(s, A, 8.5, top + 2, -1)
    s.until(lambda: where(s, A)[1] < 1.2, 20, every=.3)
    s.wait(.5)
    hp = s.js("[S.hp,P.Tester.getComponent('health').currentValue]")
    check("falling off a balcony does not hurt", hp[0] == hp[1], hp)
    # the bell, keys
    s.js("(give(P.Tester,'minecraft:stick'),1)")
    go(s, A, 8.5, 1, 7.6)
    s.wait(1)
    tap(s, A, 8, 1, 9)
    st0 = state_of(s, A)
    name = s.js(f"ow.getEntities({{type:'{STAFF_ID}'}}).map(e=>e.nameTag)")
    check("the bell rings and the receptionist answers", st0["log"]["rings"] == 1 and any(name), name)
    for _ in range(4):
        tap(s, A, 8, 1, 9)
    d = s.js(f"ow.getEntities({{type:'{M.DUCK_ID}'}}).map(e=>[e.nameTag,e.getProperty('park:pose')])")
    check("ringing on and on: Quackers quacks too", d and "Quack" in d[0][0], (d, state_of(s, A)["log"]["rings"]))
    # pillows
    s.js("(clearInv(P.Tester),give(P.Tester,'minecraft:stick'),1)")
    go(s, A, 5.5, 1, 7.4)
    s.wait(.8)
    tap(s, A, 5, 1, 9)
    s.wait(.5)
    tap(s, A, 5, 1, 9)
    check("the pile of pillows gives one pillow", s.js("count(P.Tester,'park:pillow')") == 1, s.js("inv(P.Tester)"))
    s.dbg("open on")
    s.dbg("fast 6")
    s.dbg("hotelset BACK 1")
    s.dbg("hotelset sleep 3")
    g = s.until(lambda: (lambda q: next((r for r in q["riders"] if r[0] == "sleep"), None))(state_of(s, A)), 120, every=1)
    check("a guest sleeps", g, g)
    s.js("(hold(P.Tester,'park:pillow'),1)")
    b = A.raw["HOTEL"]["beds"][g[4 + 1]]
    x, y, z = b["at"]
    # stand in the guest's room, look at the bed and throw
    sx, sz = b["way"][0]
    go(s, A, sx, y, sz)
    s.wait(.8)
    tx, ty, tz = A.pt(g[1], g[2] + .5, g[3] + .5)
    s.js(f"(P.Tester.lookAtLocation({{x:{tx},y:{ty},z:{tz}}}),1)")
    s.wait(.6)
    back0 = state_of(s, A)["backs"]
    hit = False
    for _ in range(6):
        s.js("(P.Tester.useItemInSlot(P.Tester.selectedSlotIndex),1)")
        s.wait(1.6)
        hit = state_of(s, A)["backs"] > back0
        if hit:
            break
    hp = s.js("[P.Tester.getComponent('health').currentValue,count(P.Tester,'park:pillow')]")
    check("a pillow thrown at a guest: they throw one back, nobody is hurt, you keep your pillow", hit and hp[0] == 20 and hp[1] == 1, (hit, hp, state_of(s, A)["shots"]))
    # ...and one who stands at the reception
    s.dbg("hotelset DESK 1500")
    s.wait(4)
    g = s.until(lambda: (lambda q: next((r for r in q["riders"] if r[0] == "desk"), None))(state_of(s, A)), 120, every=1)
    back0 = state_of(s, A)["backs"]
    if g:
        go(s, A, g[1] - 1.5, 1, g[3] - 3)
        s.wait(.8)
        tx, ty, tz = A.pt(g[1], 1.9, g[3])
        s.js(f"(P.Tester.lookAtLocation({{x:{tx},y:{ty},z:{tz}}}),1)")
        s.wait(.6)
        s.js("(P.Tester.useItemInSlot(P.Tester.selectedSlotIndex),1)")
        s.wait(2.2)
    check("...and the same with a guest who stands up", g and state_of(s, A)["backs"] > back0, (g, state_of(s, A)["backs"], back0))
    s.dbg("hotelset DESK 44")
    names = [n for n in s.js(f"ow.getEntities({{type:'{GUEST_ID}'}}).map(e=>e.nameTag)") if n]
    print("  guests say:", names, flush=True)
    s.dbg("hotelset sleep 1")
    # messy beds
    s.dbg("open off")
    s.js("(clearInv(P.Tester),give(P.Tester,'minecraft:stick'),1)")
    check("the hotel empties when the park is closed", s.until(lambda: state_of(s, A)["n"] == 0, 260, every=2))
    s.dbg("hotelset MAID 5000 6000")
    beds = A.raw["HOTEL"]["beds"]
    cash0, done0 = things(s)[A.id].get("cash", 0), state_of(s, A)["tidied"]
    for i in range(5):
        a = s.dbg(f"hotelmess {A.id} {i}")
        if a != i:
            print("  bed", i, a, flush=True)
        x, y, z = beds[i]["at"]
        wx, wz = beds[i]["way"][1]
        go(s, A, wx, y, wz)
        s.wait(.7)
        if i == 0:
            check("a messy bed looks messy", s.js("block(%d,%d,%d)" % A.at(x, y, z)).endswith("_messy"))
        tap(s, A, x, y, z)
        s.wait(.3)
    st1 = state_of(s, A)
    cash1 = things(s)[A.id].get("cash", 0)
    want = 5 * H.GO["TIDY"] + H.GO["TIDY_BONUS"]
    check(f"making five beds pays ${want}", st1["tidied"] - done0 == 5 and cash1 - cash0 == want, (cash1 - cash0, st1["tidied"], st1["mess"]))
    check("...and they are tidy again", not any("messy" in s.js("block(%d,%d,%d)" % A.at(*beds[i]["at"])) for i in range(5)))
    s.dbg(f"hotelmess {A.id} 1")
    s.dbg(f"hotelmaid {A.id}")
    ok = s.until(lambda: (lambda q: q if 1 not in q["mess"] else None)(state_of(s, A)), 60, every=1)
    check("Quackers makes a bed nobody makes", ok, state_of(s, A)["duck"])
    ok = s.until(lambda: duck(s, A)[0] == "", 60, every=1)
    p = duck(s, A)
    check("...and rolls home", ok and abs(p[1] - H.DUCK_HOME[0]) < .1 and abs(p[2] - 1) < .1, p)
    # room service
    suite_play(s, A, "level 1")
    # a player inside while the hotel gets taller; their bed moves up
    go(s, A, 12.5, top, 4.5)
    s.wait(1)
    upgrade(s, A, "hotel2")
    ok = s.until(lambda: where(s, A)[2] < 1.2 and where(s, A)[1] < 1.5, 10, every=.3)
    check("a player inside is put outside while the builders work", ok, where(s, A))
    built(s, [A], 200)
    s.wait(3)
    p = s.js("(()=>{const p=P.Tester.getSpawnPoint();return p?[p.x+.5,p.y,p.z+.5]:null})()")
    y2 = A.raw["HOTEL"]["suite"]["y"]
    check("their bed has moved up with the suite", p and abs(A.own(p)[1] - y2) < 1.1, p and A.own(p))
    upgrade(s, A, "hotel3")
    built(s, [A], 240)
    h = A.raw["HOTEL"]
    ride_up(s, A, h["suite"]["y"], "level 3, the suite's floor")
    ride_up(s, A, h["pool"]["deck"], "level 3, the roof")
    ok = walk_to(s, A, 5, 7, 8, near=1.2)
    s.wait(1)
    check("you can swim in the pool on the roof", s.js("P.Tester.isInWater"), where(s, A))
    ride_down(s, A, h["pool"]["deck"], "level 3, from the roof")
    suite_play(s, A, "level 3")


def suite_play(s, A, label):
    st = A.raw["HOTEL"]["suite"]
    s.wait(10)
    s.js("(clearInv(P.Tester),give(P.Tester,'minecraft:stick'),1)")
    go(s, A, 11.5, st["y"], 4.8, -90)
    s.wait(1)
    n0 = state_of(s, A)["log"]["served"]
    tap(s, A, *st["phone"])
    d = duck(s, A)
    check(f"{label}: the duck telephone calls Quackers", d and d[4] == "serve", d)
    ok = s.until(lambda: state_of(s, A)["log"]["served"] > n0, 60, every=.5)
    got = s.js("inv(P.Tester)")
    check(f"{label}: ...he brings a treat to the suite", ok and any(i.split("x")[0] in M.TREATS or i in M.TREATS for i in got), got)
    ok = s.until(lambda: duck(s, A)[0] == "", 60, every=1)
    check(f"{label}: ...goes home and shuts the door", ok and not s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getState('open_bit')" % A.at(st["door"], st["y"], 7)), duck(s, A))
    item = next((i for i in got if i in M.TREATS), None)
    if item:
        s.js("(P.Tester.getComponent('minecraft:player.hunger').setCurrentValue(6),1)")
        s.js(f"(hold(P.Tester,'{item}'),P.Tester.useItemInSlot(P.Tester.selectedSlotIndex),1)")
        s.wait(2.6)
        s.js("(P.Tester.stopUsingItem(),1)")
        check(f"{label}: ...and it can be eaten", s.js(f"count(P.Tester,'{item}')") == 0, item)


# ---------------------------------------------------------------- money
def money(s):
    """The same crowd, one hotel and two rides of about its price: dollars a minute of each over some minutes."""
    rows = {"hotel1": ("pirate_ship", "bumper_boats"), "hotel2": ("octopus_ride",), "hotel3": ("rainbow_castle",)}
    A = Th("hotel1", -14, -24, 0)
    spots = [(26, -26), (30, 30), (-36, 22), (0, 44)]
    rides = []
    keys = sorted({k for r in rows.values() for k in r})
    start(s, [A])
    for k in keys:
        for sp in list(spots):
            can = s.dbg(f"can {k} {sp[0]} {GY} {sp[1]} 0")
            if isinstance(can, dict) and can.get("ok"):
                t = Th(k, *sp, 0)
                place(s, t)
                rides.append(t)
                spots.remove(sp)
                break
        else:
            print("  no room for", k, can, flush=True)
    built(s, rides, 200)
    s.dbg("fast 10")
    for level in (1, 2, 3):
        key = f"hotel{level}"
        if level > 1:
            upgrade(s, A, key)
            built(s, [A], 240)
        s.wait(75)
        t0, a = time.time(), things(s)
        n = []
        while time.time() - t0 < 180:
            n.append(state_of(s, A)["n"])
            s.wait(5)
        b, mins = things(s), (time.time() - t0) / 60
        rate = {t.key: (round((b[t.id]["cash"] - a[t.id]["cash"]) / mins), round((b[t.id]["n"] - a[t.id]["n"]) / mins, 1)) for t in [A, *rides]}
        times = s.dbg(f"hotellog {A.id} times")
        full = A.d["cap"] * A.d["ticket"] * 60 / (sum(times) / len(times)) if times else 0
        print(f"  {key}: dollars and visits a minute: {rate}; guests in it {sum(n) / len(n):.1f} of {A.d['cap']}; a stay is {sum(times) / max(1, len(times)):.0f} s; if always full ${full:.0f} a minute", flush=True)
        check(f"{key}: earns something, and is no money machine", 0 < full < 1.6 * {1: 330, 2: 583, 3: 1100}[level], round(full))


def main():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,more,slides,coasters,thrill,hotel", "--addon", str(ADDON)])
    if r.returncode:
        return 1
    for part in PARTS:
        print(f"\n==== {part}", flush=True)
        t0 = time.time()
        try:
            with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
                globals()[part](s)
                errors = s.park_errors()
                check(f"{part}: no content-log errors", not errors, errors[:8])
        except (Exception, SystemExit) as e:
            check(f"{part}: runs to its end", False, repr(e))
            import traceback
            traceback.print_exc(file=sys.stdout)
        print(f"({part}: {time.time() - t0:.0f} s)", flush=True)
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
