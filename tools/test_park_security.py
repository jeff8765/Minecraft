"""Water Park tests: the safety things (tools/park/things/security.py, tools/park/security_models.py): the Guard Dog,
the Security Guard, the Watch Tower, the X-ray Machine and the Main Gate's three levels. They only look (brain
"none"); what they DO is the core's scripts/security.js, tested there. A flat world, one simulated player.
Numbers come from the things' own entries.

Usage: python tools/test_park_security.py [--keep] [--server=folder:port]
(builds its own copy first: python tools/make_park.py --things starter,security --addon _work/park_security)

    1  the table: GUARD / XRAY / GATE / ONLY / up as given; every kit has its picture
    2  every thing is placed (four turns) and built as planned (block counts from the plan itself)
    3  its mobs are there exactly once, where the plan says, looking the right way: the guards in the guard's
       uniform (park:look), Rex the dog sitting (park:pose 0); the dog's three poses can be set
    4  the gate: a guest-sized way through (the walk squares and the squares in front and behind are free at foot
       and head height, with a floor under them)
    5  a second gate or a second X-ray Machine is refused (canPlace reads ONLY)
    6  the gate is made better twice (gate1 -> gate2 -> gate3): it costs its price, the same entrance square and turn,
       built as planned, nothing of the old level left outside the new plan, the guards there once; no level after 3
    7  a server restart keeps everything and doubles no mob
    8  packing up: no block or mob left, the ground back, the kits in the bag (the Royal Gate's for the gate)
    9  the gate's three levels at the other three turns: the way through, built as planned, the guards, packed up
   10  no content-log errors
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park.people import GUARD_LOOK, STAFF_ID  # noqa: E402
from park.plan import Table  # noqa: E402
from park.things import security as SE, starter as ST  # noqa: E402
from park import security_models as M  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_security"
_tab = Table()
for _t in ST.THINGS + SE.THINGS:
    _tab.add(_t)
THING = {t["key"]: t for t in _tab.things}
RAW = {t["key"]: t for t in ST.THINGS + SE.THINGS}
results = []

CHECKIN_AT = (0, 4)
# where each thing goes: its entrance square (x, z) and its turn
LAYOUT = {"guard_dog": (-14, 0, 0), "guard_post": (14, 0, 1), "watch_tower": (-14, -16, 2), "xray": (14, -16, 3),
          "gate1": (0, -12, 0)}
SECOND = {"gate1": (0, 20, 0), "xray": (0, 28, 0)}           # where a second one is tried (and must be refused)
TURN_SPOT = (24, 14)                                         # the gate at the other turns (part 9)
# what the lead's logic reads (the brief): checked against the table
WANT = {
    "guard_dog": {"GUARD": {"radius": 8, "rest": 15, "mob": 0}},
    "guard_post": {"GUARD": {"radius": 14, "rest": 10, "mob": 0}},
    "watch_tower": {"GUARD": {"radius": 24, "rest": 8, "mob": 0}},
    "xray": {"XRAY": {"light": list(SE.XRAY_LIGHT)}, "ONLY": "xray"},
    "gate1": {"GATE": {"level": 1, "more": 1.1}, "ONLY": "gate", "up": {"key": "gate2", "price": 800}},
    "gate2": {"GATE": {"level": 2, "more": 1.2}, "ONLY": "gate", "up": {"key": "gate3", "price": 2200}},
    "gate3": {"GATE": {"level": 3, "more": 1.35}, "ONLY": "gate", "GUARD": {"radius": 12, "rest": 10, "mob": 0}},
}


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


# ---------------------------------------------------------------- a thing's squares (the same sums as build.js)
def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


class Th:
    def __init__(self, key, ex, ez, f, y=GROUND):
        self.key, self.f, self.d = key, f, THING[key]
        self.ex, self.ez = ex, ez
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

    def box(self):
        """The whole plan's world box (x0, y0, z0, x1, y1, z1), with what sticks out over the footprint."""
        x0, x1, z0, z1 = self.rect(self.d["over"])
        return x0, self.y - self.d["deep"], z0, x1, self.y + self.d["high"], z1

    def plan(self):
        """What the plan puts in each world square: {(x, y, z): block id} (air too)."""
        out = {}
        for b in RAW[self.key]["_blocks"]:
            spec, x0, y0, z0, x1, y1, z1 = b
            bid = spec if isinstance(spec, str) else spec["id"]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        out[self.at(x, y, z)] = bid
        return out

    def counts(self):
        c = {}
        for bid in self.plan().values():
            if bid != "minecraft:air":
                c[bid] = c.get(bid, 0) + 1
        return c

    def yaw(self, local):
        return ((local + self.f * 90 + 540) % 360) - 180

    def way_through(self):
        """The squares a guest walks over: in front, the walk squares, behind (world x, z)."""
        w, d = self.d["size"]
        mid = w // 2
        sq = [self.at(mid, 0, -1), self.at(mid, 0, d)]
        for x0, z0, x1, z1 in self.d["walk"]:
            sq += [self.at(x, 0, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)]
        return [(x, z) for x, _, z in sq]


def moved(th, key):
    """The same thing as another level (built round the same entrance square, turned the same way)."""
    return Th(key, th.ex, th.ez, th.f, th.y)


# ---------------------------------------------------------------- talking to the game
def dump_things(s):
    return {t["id"]: t for t in s.dump()["state"]["things"]}


def money(s):
    return s.dump()["state"]["money"]


def cb(s, box):
    return s.js("S.cb(%d,%d,%d,%d,%d,%d)" % box, timeout=60)


def not_air(s, box):
    return s.js("S.na(%d,%d,%d,%d,%d,%d)" % box, timeout=60)


def mobs_of(s, th):
    """[type, x, y, z, look, pose, name tags, yaw] of every mob that belongs to a thing."""
    return s.js(f"S.mobs({th.id})")


def helpers(s):
    s.js("(S.cb=(a,b,c,d,e,f)=>{const m={};for(let x=a;x<=d;x++)for(let y=b;y<=e;y++)for(let z=c;z<=f;z++){const t=block(x,y,z);m[t]=(m[t]||0)+1}return m},1)")
    s.js("(S.na=(a,b,c,d,e,f)=>{const o=[];for(let x=a;x<=d;x++)for(let y=b;y<=e;y++)for(let z=c;z<=f;z++){const t=block(x,y,z);if(t!=='minecraft:air')o.push([x,y,z,t])}return o},1)")
    s.js("(S.pr=(e,k)=>{try{const v=e.getProperty(k);return v===undefined?-1:v}catch(x){return -2}},1)")
    s.js("(S.mobs=(i)=>ow.getEntities({tags:['park_t'+i]}).map(e=>[e.typeId,...v3(e.location),S.pr(e,'park:look'),S.pr(e,'park:pose'),e.getTags().filter(t=>t.startsWith('park_m_')).join(),Math.round(e.getRotation().y)]),1)")


def wait_built(s, ids, seconds=60):
    return s.until(lambda: all(dump_things(s).get(i, {}).get("built") for i in ids), seconds, every=1)


def place(s, th):
    ans = s.dbg(f"place {th.key} {th.ex} {th.y} {th.ez} {th.f}")
    if isinstance(ans, int):
        th.id = ans
    return ans


# ---------------------------------------------------------------- the checks
def built_as_planned(s, th, tag):
    want = th.counts()
    got = cb(s, th.box())
    bad = {b: (n, got.get(b, 0)) for b, n in want.items() if got.get(b, 0) != n}
    return check(f"{tag} the {THING[th.key]['name']} is built as planned (turn {th.f})", not bad, bad)


def mobs_ok(s, th, tag):
    want = THING[th.key]["mobs"]
    got = s.until(lambda: (lambda m: m if len(m) >= len(want) else None)(mobs_of(s, th)), 15) or mobs_of(s, th)
    name = THING[th.key]["name"]
    if not check(f"{tag} the {name} has its {len(want)} mob(s), once each", len(got) == len(want)
                 and sorted(g[6] for g in got) == sorted(f"park_m_{i}" for i in range(len(want))), got):
        return got
    for i, m in enumerate(want):
        g = next(g for g in got if g[6] == f"park_m_{i}")
        p = th.pt(*m["at"])
        where = abs(g[1] - p[0]) < 0.1 and abs(g[2] - p[1]) < 0.1 and abs(g[3] - p[2]) < 0.1
        yaw = (g[7] - th.yaw(m["yaw"]) + 540) % 360 - 180
        who = "Rex" if m["id"] == M.DOG_ID else "the guard"
        check(f"{tag} ...{who} ({i}) is where the plan says, looking out of the front", g[0] == m["id"] and where and abs(yaw) < 2,
              (g, p, th.yaw(m["yaw"])))
        if m["id"] == STAFF_ID:
            check(f"{tag} ...in the guard's uniform", g[4] == GUARD_LOOK, g)
        else:
            check(f"{tag} ...sitting (pose 0)", g[5] == M.DOG_POSES["sit"], g)
    return got


def way_through(s, th, tag):
    sq = th.way_through()
    bad = []
    for x, z in sq:
        for y in (1, 2):
            b = s.js(f"block({x},{th.y + y},{z})")
            if b != "minecraft:air":
                bad.append((x, y, z, b))
        floor = s.js(f"block({x},{th.y},{z})")
        if floor in ("minecraft:air", "minecraft:water"):
            bad.append((x, 0, z, floor))
    return check(f"{tag} the {THING[th.key]['name']} has a guest-sized way through (turn {th.f}, {len(sq)} squares)", not bad, bad)


def nothing_left_outside(s, old, new, tag):
    """Of the old level's box, what is not in the new plan is air (above the ground) or the ground (y 0)."""
    plan = new.plan()
    x0, y0, z0, x1, y1, z1 = old.box()
    stray = [c for c in not_air(s, (x0, old.y + 1, z0, x1, y1, z1)) if tuple(c[:3]) not in plan]
    # (grass under a solid block of the new level turns to dirt by itself, sooner or later: that is the game's doing)
    ground = [c for c in not_air(s, (x0, old.y, z0, x1, old.y, z1)) if tuple(c[:3]) not in plan and c[3] != "minecraft:grass_block"
              and not (c[3] == "minecraft:dirt" and (c[0], c[1] + 1, c[2]) in plan)]
    return check(f"{tag} nothing of the {THING[old.key]['name']} is left outside the {THING[new.key]['name']}",
                 not stray and not ground, (stray[:8], ground[:8]))


def upgrade(s, th, new_key, tag):
    """Make the gate one level better. -> the new level's Th (same id), or None"""
    price = THING[th.key]["up"]["price"]
    m0 = money(s)
    say = s.dbg(f"upgrade {th.id}")
    m1 = money(s)
    if not check(f"{tag} the {THING[th.key]['name']} is made better", say is None, say):
        return None
    check(f"{tag} ...it costs ${price}", m0 - m1 == price, (m0, m1))
    new = moved(th, new_key)
    new.id = th.id
    got = s.until(lambda: (lambda t: t if t.get("key") == new_key and t.get("built") else None)(dump_things(s).get(th.id, {})), 60)
    if not check(f"{tag} ...the {THING[new_key]['name']} is built", got, dump_things(s).get(th.id)):
        return None
    tx, tz = turn(*THING[new_key]["enter"], got["f"])
    check(f"{tag} ...round the same entrance square, turned the same way",
          (got["x"] + tx, got["z"] + tz, got["f"]) == (th.ex, th.ez, th.f) and (got["x"], got["z"]) == (new.x, new.z), got)
    return new


def gate_chain(s, th, tag):
    """gate1 (already built) -> gate2 -> gate3, every check on the way. -> the gate3 Th or None"""
    cur = th
    for new_key in ("gate2", "gate3"):
        old = cur
        cur = upgrade(s, old, new_key, tag)
        if not cur:
            return None
        s.wait(1.5)
        built_as_planned(s, cur, tag)
        nothing_left_outside(s, old, cur, tag)
        way_through(s, cur, tag)
        mobs_ok(s, cur, tag)
    staff = [e for e in s.js(f"ents('{STAFF_ID}')") if cur.rect(1)[0] <= e[1] <= cur.rect(1)[1] + 1 and cur.rect(1)[2] <= e[3] <= cur.rect(1)[3] + 1]
    check(f"{tag} the Royal Gate has two guards, not more", len(staff) == 2, staff)
    say = s.dbg(f"upgrade {cur.id}")
    check(f"{tag} there is no level after the Royal Gate", isinstance(say, str), say)
    return cur


def packed_up(s, th, tag, kit=None):
    kit = kit or th.key
    n0 = s.js(f"count(P.Tester, 'park:kit_{kit}')")
    say = s.dbg(f"packup {th.id}")
    gone = s.until(lambda: th.id not in dump_things(s), 30)
    name = THING[th.key]["name"]
    check(f"{tag} the {name} is packed up", say is None and gone, say)
    s.wait(1.5)
    x0, y0, z0, x1, y1, z1 = th.box()
    left = not_air(s, (x0, th.y + 1, z0, x1, y1, z1))
    check(f"{tag} ...no block left of it", not left, left[:8])
    fx0, fx1, fz0, fz1 = th.rect()
    w, d = th.d["size"]
    got = cb(s, (fx0, th.y, fz0, fx1, th.y, fz1))
    check(f"{tag} ...the ground is back", got == {"minecraft:grass_block": w * d}, got)
    check(f"{tag} ...no mob left", not mobs_of(s, th), mobs_of(s, th))
    n1 = s.js(f"count(P.Tester, 'park:kit_{kit}')")
    check(f"{tag} ...the {THING[kit]['name']} kit is in the bag", n1 == n0 + 1, s.js("inv(P.Tester)"))


# ---------------------------------------------------------------- parts
def part_table():
    text = (ADDON / "behavior_pack/scripts/things_table.js").read_text(encoding="utf-8")
    rows = [json.loads(line.rstrip(",")) for line in text.split("export const THINGS = [\n", 1)[1].split("\n];", 1)[0].split("\n")]
    table = {t["key"]: t for t in rows}
    for key, want in WANT.items():
        t = table.get(key, {})
        bad = {k: (v, t.get(k)) for k, v in want.items() if t.get(k) != v}
        check(f"1 the table's {key} carries {', '.join(want)} as given", not bad, bad)
        check(f"1 ...brain none", t.get("brain") == "none", t.get("brain"))
    for key in ("guard_dog", "guard_post", "watch_tower", "xray"):
        check(f"1 {key} is sold on the safety page", table[key]["group"] == "safety", table[key]["group"])
    check("1 the gate's better levels are not sold", table["gate1"]["group"] == "safety"
          and table["gate2"]["group"] == table["gate3"]["group"] == "start")
    for key in table:
        if key in WANT or key in ("guard_dog", "guard_post", "watch_tower", "xray"):
            continue
        check(f"1 {key} has no ONLY", "ONLY" not in table[key])
    for key in SE.GATES:
        w = table[key]["size"][0]
        check(f"1 {key}'s entrance is in front of the middle", table[key]["enter"] == [w // 2, -1], table[key]["enter"])
    for key in [t["key"] for t in SE.THINGS]:
        pic = ADDON / f"resource_pack/textures/park/items/kit_{key}.png"
        item = ADDON / f"behavior_pack/items/kit_{key}.json"
        check(f"1 the {key} kit has its own picture", pic.exists() and item.exists()
              and json.loads(item.read_text())["minecraft:item"]["components"]["minecraft:icon"] == f"park_kit_{key}")
    js = (ADDON / "behavior_pack/scripts/desk.js").read_text(encoding="utf-8")
    check("1 the shop's safety page shows the Guard Dog's kit", "textures/park/items/kit_guard_dog" in js)


def part_place(s, ths):
    for k, th in ths.items():
        ans = place(s, th)
        check(f"2 the {THING[k]['name']} is placed (turn {th.f})", isinstance(ans, int), ans)
        s.wait(0.3)
    got = wait_built(s, [th.id for th in ths.values() if th.id is not None], 90)
    check("2 ...and all of them are built", got, [t["key"] for t in dump_things(s).values() if not t.get("built")])
    s.wait(1)
    for th in ths.values():
        built_as_planned(s, th, "2")
    # our own blocks: the right kind, the screen and the searchlight face the front
    xr = ths["xray"]
    face = s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getState('minecraft:cardinal_direction')" % xr.at(2, 2, 0))
    want = {0: "north", 1: "east", 2: "south", 3: "west"}[xr.f]
    check("2 the X-ray screen faces the front", face == want, (face, want))
    wt = ths["watch_tower"]
    face = s.js("ow.getBlock({x:%d,y:%d,z:%d}).permutation.getState('minecraft:cardinal_direction')" % wt.at(2, 5, 0))
    want = {0: "north", 1: "east", 2: "south", 3: "west"}[wt.f]
    check("2 the searchlight looks out of the front", face == want, (face, want))
    lamp = s.js("block(%d,%d,%d)" % xr.at(*[int(v) for v in SE.XRAY_LIGHT]))
    check("2 the XRAY light point is in the red lamp", lamp == M.LAMP_ID, lamp)


def part_mobs(s, ths):
    for th in ths.values():
        if THING[th.key]["mobs"]:
            mobs_ok(s, th, "3")
        else:
            check(f"3 the {THING[th.key]['name']} has no mobs", not mobs_of(s, th), mobs_of(s, th))
    dog = next((g for g in mobs_of(s, ths["guard_dog"]) if g[0] == M.DOG_ID), None)
    if not dog:
        check("3 Rex is there", False)
        return
    eid = s.js(f"ow.getEntities({{tags:['park_t{ths['guard_dog'].id}']}})[0].id")
    for name, n in M.DOG_POSES.items():
        got = s.js(f"new Promise(r=>{{const e=E('{eid}');e.setProperty('park:pose',{n});mc.system.runTimeout(()=>r(e.getProperty('park:pose')),1)}})")
        check(f"3 Rex's pose can be set to {n} ({name})", got == n, got)
    s.js(f"(E('{eid}').setProperty('park:pose',0), 1)")
    hurt = s.js(f"(()=>{{const e=E('{eid}');const h=e.getComponent('minecraft:health').currentValue;e.applyDamage(5);return [h,e.getComponent('minecraft:health').currentValue,e.isValid]}})()")
    check("3 Rex can't be hurt", hurt[0] == hurt[1] and hurt[2], hurt)
    fam = s.js(f"[E('{eid}').matches({{families:['park_dog']}}), E('{eid}').matches({{families:['mob']}})]")
    check("3 Rex is of the families park_dog and mob", fam == [True, True], fam)


def part_only(s):
    for key, (x, z, f) in SECOND.items():
        ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
        ok = isinstance(ans, str)
        check(f"5 a second {THING[key]['name']} is refused (ONLY \"{THING[key]['ONLY']}\")", ok, ans)
        if not ok and isinstance(ans, int):                      # (the core's part is not in yet: take it away again)
            s.until(lambda: dump_things(s).get(ans, {}).get("built"), 40)
            s.dbg(f"packup {ans}")
            s.until(lambda: ans not in dump_things(s), 30)
            s.wait(1)


def main():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,security", "--addon", str(ADDON)])
    if r.returncode:
        return 1
    part_table()
    site = Th("checkin1", *CHECKIN_AT, 0)
    ths = {k: Th(k, x, z, f) for k, (x, z, f) in LAYOUT.items()}
    server, port = next((a[9:].split(":") for a in sys.argv if a.startswith("--server=")), ("server_water", 19450))
    with ParkServer(server, port=int(port), addon=ADDON) as s:
        s.area(-64, -64, 63, 63, "park")
        helpers(s)
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(4)
        ans = s.dbg(f"place checkin1 {CHECKIN_AT[0]} {GROUND} {CHECKIN_AT[1]} 0")
        check("0 the Check-In Station is placed", isinstance(ans, int), ans)
        site.id = ans
        wait_built(s, [site.id], 30)
        s.dbg("open off")                                   # no guests wandering about while blocks are counted
        s.cmd("scriptevent park:money 100000 Tester")
        s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick', 1, 8), 1)")

        part_place(s, ths)
        part_mobs(s, ths)
        way_through(s, ths["gate1"], "4")
        part_only(s)

        # ---- 6 gate1 -> gate2 -> gate3
        g3 = gate_chain(s, ths["gate1"], "6")
        if g3:
            ths["gate"] = g3
            del ths["gate1"]

        # ---- 7 a restart
        before = s.dump()
        mobs0 = {th.id: mobs_of(s, th) for th in ths.values()}
        s.restart()
        s.cmd("gamerule domobspawning false")
        helpers(s)
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(8)
        after = s.dump()
        check("7 after a restart the things are remembered",
              [(t["key"], t["x"], t["z"], t["f"]) for t in after["state"]["things"]]
              == [(t["key"], t["x"], t["z"], t["f"]) for t in before["state"]["things"]], after["state"]["things"])
        s.wait(5)
        for th in ths.values():
            m = mobs_of(s, th)
            check(f"7 the {THING[th.key]['name']}'s mobs are not doubled", len(m) == len(mobs0[th.id]) == len(THING[th.key]["mobs"]),
                  (mobs0[th.id], m))
        dogs = s.js(f"ents('{M.DOG_ID}')")
        check("7 one Rex in the world", len(dogs) == 1, dogs)
        for th in ths.values():
            built_as_planned(s, th, "7")

        # ---- 8 packing up
        s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick', 1, 8), 1)")
        for th in ths.values():
            packed_up(s, th, "8")
        check("8 no guard dog left in the world", not s.js(f"ents('{M.DOG_ID}')"))

        # ---- 9 the gate at the other turns
        for f in (1, 2, 3):
            g = Th("gate1", *TURN_SPOT, f)
            ans = place(s, g)
            if not check(f"9 the Park Gate is placed at turn {f}", isinstance(ans, int), ans):
                continue
            wait_built(s, [g.id], 40)
            s.wait(1)
            built_as_planned(s, g, "9")
            way_through(s, g, "9")
            g3 = gate_chain(s, g, "9")
            packed_up(s, g3 or g, "9", kit="gate3" if g3 else None)

        errors = s.park_errors()
        check("10 no content-log errors", not errors, errors[:8])
        if "--keep" in sys.argv:
            input("server kept running; press Enter to stop")
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
