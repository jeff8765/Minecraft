"""Fishing Shack tests: the Aquarium Café (OceanAddon/behavior_pack/scripts/cafe.js, tools/ocean/cafe_gen.py,
tools/ocean/cafe_plan.py, the job places in workers.js).

A flat world with a test sea, the shack and the aquarium built on it, one simulated player. Every number comes from
the tables (cafe_gen.py, aquarium_gen.py, workers_gen.py, upgrades.py); the script tells where things are
(/scriptevent ocean:debug cafe where). Menus can't be pressed by a simulated player: the café's page has debug
commands (cafe page / cafe press) that run the same code; the worker's own menu button runs setPlace, which
"workers place <n> cafe|dock" runs too.

Usage: python tools/test_ocean_cafe.py [server-folder] [port] [--real] [--real-only]

    1  not bought: no café, no desk button; the Bigger Menu needs the café first (money kept)
    2  buying it: costs what the table says; built where the plan says (counter, board, signs, walkway, railing gap);
       the aquarium's tanks and slide are untouched
    3  closed without a worker: shutter down, board CLOSED, sign CLOSED, desk button and hint say so; a visitor's
       café step comes last (after the Gift Shop, before home); they walk over, say it is closed, pay the café nothing,
       and go home
    4  a worker sent to the café: "opening soon" while they walk; behind the counter in the serving pose (no fishing);
       their status; then OPEN: shutter up, board OPEN, sign OPEN, desk button "(open)"
    5  open: a grown-up and a kid each order, pay exactly the treat's price, eat by the tank glass, go home; four at
       once: three places at the counter, the fourth waits its turn; nobody is stuck
    6  tapping the counter (a real tap): a free treat; again at once: no; after the wait: yes
    7  back to the dock (the worker's menu route): closed again at once, the worker fishes again; sent again: open
    8  a second worker sent: takes over, the first goes back to fishing (one at a time); the café's page buttons
    9  the Bigger Menu: costs what the table says, five treats on the boards, a visitor buys a new one
   10  mending the aquarium puts a broken counter back; still open; the deck's railing gap comes back after the deck
       is rebuilt
   11  /reload: bought, sales, the worker's job remembered; open again; no content-log errors
   R   (--real) a COPY of the newest real world: buy the café there (after the aquarium and its floors), it is built
       whole, nothing of the aquarium is hurt, a worker gets there on foot and a visitor buys a treat; what the
       site was in that world is printed (water, land, air), and every block round the café (the Lighthouse
       platform, the deck, the aquarium's side) is compared before and after: only the café's own squares change
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402
from ocean import cafe_gen as G, cafe_plan as P, workers_gen as WG  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
REAL = "--real" in sys.argv
REAL_ONLY = "--real-only" in sys.argv
SERVER = args[0] if args else "server_animals"
PORT = int(args[1]) if len(args) > 1 else 19470
UP = {u["key"]: u for u in UPGRADES}
CU = {u["key"]: u for u in G.UPGRADES}
MENU = {m["key"]: m for m in G.MENU}
FIRST = [m["key"] for m in G.MENU if m["level"] == 0]
TREATS = [m["item"] for m in G.MENU]
SERVE = WG.MODES.get("serve", WG.MODES["walk"])
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def dbg(s, cmd, player="Tester"):
    for line in s.script("ocean:debug", f"{cmd} {player}", timeout=30):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def wait_until(s, test, seconds, every=0.5):
    t0 = time.time()
    while time.time() - t0 < seconds:
        r = test()
        if r:
            return r
        s.wait(every)
    return test()


class Cafe:
    """Short ways to look at things in one server."""

    def __init__(self, s):
        self.s = s

    def d(self):
        return self.s.dump()["cafe"]

    def money(self):
        return self.s.dump()["state"]["money"]

    def blk(self, p):
        return self.s.js(f"block({p['x']}, {p['y']}, {p['z']})")

    def board_open(self, p):
        return self.s.js(f"ow.getBlock({{x:{p['x']}, y:{p['y']}, z:{p['z']}}})?.permutation.getState('ocean:open') ?? null")

    def sign(self, p):
        return self.s.js(f"ow.getBlock({{x:{p['x']}, y:{p['y']}, z:{p['z']}}})?.getComponent('minecraft:sign')?.getText() ?? null")

    def shutter(self, W):
        return [self.blk(p) for p in W["shutter"]]

    def crew(self):
        return self.s.dump()["workers"]["list"]

    def visits(self, no):
        return [q for q in dbg(self.s, "cafe visits") or [] if q["no"] == no]

    def visitor_gone(self, no):
        return not any(q["no"] == no for q in self.s.dump()["aquarium"]["visitors"])

    def hire(self):
        dbg(self.s, "workers kit")
        return dbg(self.s, "workers hire")


def bought_ok(c, W):
    """The café's blocks are all where the plan says."""
    bad = []
    for p in W["counters"]:
        if c.blk({**p, "y": p["y"]}) != P.COUNTER:
            bad.append(("counter", p, c.blk(p)))
    if c.blk(W["board"]) != P.BOARD:
        bad.append(("board", c.blk(W["board"])))
    if not c.blk(W["outside"]).endswith("wall_sign"):
        bad.append(("outside sign", c.blk(W["outside"])))
    for p in W["menu"]:
        if not c.blk(p).endswith("wall_sign"):
            bad.append(("menu sign", p, c.blk(p)))
    if c.blk(W["gap"]) != "minecraft:air":
        bad.append(("railing gap", c.blk(W["gap"])))
    for p in W["walkway"]:
        if c.blk(p) != P.WALKWAY:
            bad.append(("walkway", p, c.blk(p)))
    return bad


def run_visitor(s, c, kind, seconds=150):
    """A new visitor (forced to the café); -> (their plan, their café log, gone?)"""
    v = dbg(s, f"aquarium visitor {kind}")
    if not v or not v.get("ok"):
        return v, [], False
    gone = wait_until(s, lambda: c.visitor_gone(v["no"]), seconds, 1.0)
    return v, c.visits(v["no"]), gone


t_start = time.time()


def main_suite():
    with OceanServer(server=SERVER, port=PORT) as s:
        c = Cafe(s)
        s.cmd("scriptevent ocean:shack auto off")
        s.cmd("gamerule dodaylightcycle false")
        s.cmd("time set 1000")
        x, y, z = s.sea(size=80)
        s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
        s.wait(5)
        built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
        s.wait(2)
        site = s.dump()["shack"]["site"]
        check("setup: the shack is built on the test sea", site and site.get("built"), built)
        s.cmd("scriptevent ocean:money 40000 Tester")
        dbg(s, "buy aquarium")
        s.wait(10)
        dbg(s, "aquarium set EVERY " + ";".join(["900,900"] * 5))     # (no visitors by the clock)
        dbg(s, "aquarium next 900")
        dbg(s, "aquarium set VIEW 1,1")
        for t, k in (("big", "cod"), ("coral", "clownfish"), ("window", "pufferfish")):
            dbg(s, f"aquarium put {t} {k}")
        W = dbg(s, "cafe where")
        inside = W["inside"]
        s.cmd(f"tickingarea add circle {inside['x']} 0 {inside['z']} 2 cafe")
        s.wait(3)
        # the Tester waits on the deck, out of the way
        s.js(f"(P.Tester.teleport({{x:{site['x'] + 0.5}, y:{site['y'] + 1}, z:{site['z'] + 6.5}}}), 1)")

        # ------------------------------------------------------------------ 1. not bought
        d = c.d()
        labels = dbg(s, "aquarium buttons") or []
        check("not bought: no café, no Aquarium Café button on the desk", not d["bought"] and not any("Café" in str(q) for q in labels)
              and c.blk(W["counters"][0]) != P.COUNTER, (d.get("bought"), labels))
        m0 = c.money()
        say = dbg(s, "aquarium buy cafe_menu")
        check("the Bigger Menu needs the café first (money kept)", isinstance(say, str) and "first" in say and c.money() == m0, say)

        # ------------------------------------------------------------------ 2. buying it
        dbg(s, "aquarium buy gift")              # (the Gift Shop too: the café's step comes after it)
        s.wait(3)
        m0 = c.money()
        say = dbg(s, "aquarium buy cafe")
        paid = m0 - c.money()
        ok = wait_until(s, lambda: not bought_ok(c, W), 20, 1.0)
        check(f"buying the café costs {CU['cafe']['prices'][0]} (what the table says)", say is None and paid == CU["cafe"]["prices"][0], (say, paid))
        check("...it is built where the plan says: counter, board, signs, walkway, the railing's gap", ok, bought_ok(c, W)[:4])
        dbg(s, "aquarium look")
        aq = s.dump()["aquarium"]
        check("...the aquarium is untouched: every tank holds its water, the slide works", all(aq["tankOk"].values()) and aq["slideOk"],
              (aq["tankOk"], aq["slideOk"]))
        route = dbg(s, f"aquarium route ground {P.CUSTOMERS[0][0]} {P.CUSTOMERS[0][1]}")
        check("...visitors can walk from the aquarium to the café's counter", route and route.get("ok"), route)

        # ------------------------------------------------------------------ 3. closed without a worker
        s.wait(2)
        d = c.d()
        check("no worker: the café is closed", d["bought"] and not d["open"] and not d["coming"], d)
        sh = c.shutter(W)
        check("...the shutter is down over the counter", all(b in P.SHUTTER for b in sh), sh)
        check("...the board says CLOSED and the sign over the door too", c.board_open(W["board"]) is False and "CLOSED" in (c.sign(W["outside"]) or ""),
              (c.board_open(W["board"]), c.sign(W["outside"])))
        labels = dbg(s, "aquarium buttons") or []
        sc = dbg(s, "aquarium score")
        check("...the Aquarium Desk: a button saying closed, and a hint to get a worker", any("Café" in q and "closed" in q for q in labels)
              and G.HINTS["no_crew"] in sc.get("hints", []), (labels, sc.get("hints")))
        dbg(s, "cafe plan on")
        sold0 = c.d()["saved"]["sold"]
        v, log, gone = run_visitor(s, c, "adult")
        steps = v.get("steps", []) if v else []
        check("a visitor's café step comes last: after the Gift Shop, just before going home", steps[-3:] == ["shop", G.STEP, "leave"], steps)
        whats = [q["what"] for q in log]
        check("...closed: they walk over, find it closed, and go on", "closed" in whats and "bought" not in whats, whats)
        check("...the café earns nothing; they go home all the same", c.d()["saved"]["sold"] == sold0 and gone, (c.d()["saved"], gone))

        # ------------------------------------------------------------------ 4. a worker sent to the café
        h = c.hire()
        check("setup: a worker is hired", h and h.get("ok"), h)
        name = h["name"]
        r = dbg(s, "cafe send 0")
        s.wait(0.5)
        d = c.d()
        check(f"{name} is sent to the café: 'opening soon' while walking there", r and r.get("ok") and d["coming"] and not d["open"]
              and "Opening" in (c.sign(W["outside"]) or ""), (r, d.get("coming"), c.sign(W["outside"])))
        ok = wait_until(s, lambda: c.d()["open"], 90, 1.0)
        me = next((q for q in c.crew() if q["name"] == name), {})
        st = W["stand"]
        check("...gets there on foot and stands behind the counter: the café opens", ok and me.get("at") and math.dist([me["at"][0], me["at"][2]], [st["x"], st["z"]]) < 0.6,
              (ok, me.get("at"), st))
        check("...in the serving pose (no fishing), saying what they do", me.get("mode") == SERVE and me.get("status") == G.JOB["status"]
              and me.get("place") == G.PLACE, (me.get("mode"), me.get("status"), me.get("place")))
        s.wait(2)
        sh = c.shutter(W)
        check("open: the shutter is up, the board says OPEN, the sign too", all(b == "minecraft:air" for b in sh) and c.board_open(W["board"]) is True
              and "OPEN" in (c.sign(W["outside"]) or ""), (sh, c.board_open(W["board"]), c.sign(W["outside"])))
        labels = dbg(s, "aquarium buttons") or []
        check("...the desk's button says open", any("Café" in q and "open" in q for q in labels), labels)
        caught0 = me.get("caught", 0)

        # ------------------------------------------------------------------ 5. open: visitors buy treats
        for kind, want in (("adult", "cookie"), ("kid", "ice_cream")):
            dbg(s, f"cafe plan {want}")
            e0 = c.d()["saved"]["earned"]
            v, log, gone = run_visitor(s, c, kind)
            bought = [q for q in log if q["what"] == "bought"]
            check(f"{'an' if kind == 'adult' else 'a'} {kind} orders a {MENU[want]['name']} and pays {MENU[want]['price']} (the table's price)",
                  len(bought) == 1 and bought[0]["item"] == want and bought[0]["paid"] == MENU[want]["price"] and bought[0]["by"] == name
                  and c.d()["saved"]["earned"] - e0 == MENU[want]["price"], (log, c.d()["saved"]["earned"] - e0))
            check("...eats it by the tank glass, then goes home", "ate" in [q["what"] for q in log] and gone, ([q["what"] for q in log], gone))
        dbg(s, "cafe plan on")
        dbg(s, "cafe set ORDER 4")
        e0 = c.d()["saved"]["earned"]
        many = [dbg(s, "aquarium visitor adult") for _ in range(4)]
        nos = [q["no"] for q in many if q and q.get("ok")]
        s.wait(8)
        busy = c.d()["taken"]
        gone = wait_until(s, lambda: all(c.visitor_gone(n) for n in nos), 200, 2.0)
        logs = {n: [q["what"] for q in c.visits(n)] for n in nos}
        bought = sum(1 for n in nos if "bought" in logs[n])
        check("four at once: three places at the counter (no two on one), the fourth waits", len(nos) == 4 and len(busy) <= len(P.CUSTOMERS)
              and len({q[1] for q in busy}) == len(busy), busy)
        check("...all four get a treat or give up kindly, and all go home (nobody stuck)", gone and bought >= 3
              and all(("ate" in w) or ("too busy" in w) for w in logs.values()), logs)
        check("...the café earned what they bought", c.d()["saved"]["earned"] - e0 == sum(q["paid"] for n in nos for q in c.visits(n) if q["what"] == "bought"),
              c.d()["saved"]["earned"] - e0)
        dbg(s, f"cafe set ORDER {G.CAFE['ORDER']}")
        me = next((q for q in c.crew() if q["name"] == name), {})
        check("...and the café worker caught nothing meanwhile (no fishing)", me.get("caught", 0) == caught0, (caught0, me.get("caught")))

        # ------------------------------------------------------------------ 6. tapping the counter
        cu = W["customers"][0]
        s.js(f"(P.Tester.teleport({{x:{cu['x'] + 0.5}, y:{cu['y']}, z:{cu['z'] + 0.5}}}), 1)")
        s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick', 1, 0), 1)")
        s.wait(0.5)
        k = W["counters"][1]
        count = lambda: sum(s.js(f"count(P.Tester, '{t}')") for t in TREATS)
        s.js(f"(tap(P.Tester, {k['x']}, {k['y']}, {k['z']}), 1)")
        got = wait_until(s, lambda: count() == 1, 3, 0.3)
        s.js("(P.Tester.stopInteracting(), 1)")
        check("a real tap on the open counter: the worker hands you a treat (real food)", got, count())
        s.wait(0.5)
        s.js(f"(tap(P.Tester, {k['x']}, {k['y']}, {k['z']}), 1)")
        s.wait(1.0)
        s.js("(P.Tester.stopInteracting(), 1)")
        check("...again at once: no second one", count() == 1, count())
        dbg(s, "cafe cool")
        again = dbg(s, "cafe tap")
        check("...after the wait: another", again in MENU and count() == 2, (again, count()))
        s.js(f"(P.Tester.teleport({{x:{site['x'] + 0.5}, y:{site['y'] + 1}, z:{site['z'] + 6.5}}}), 1)")

        # ------------------------------------------------------------------ 7. back to the dock (the worker's own menu route)
        r = dbg(s, "workers place 0 dock")
        s.wait(2)
        d = c.d()
        check("sent back to the dock: the café closes at once", r and r.get("ok") and not d["open"] and not d["coming"], (r, d.get("open"), d.get("coming")))
        sh = wait_until(s, lambda: (lambda b: b if all(x in P.SHUTTER for x in b) else None)(c.shutter(W)), 5, 0.5)
        check("...shutter down, board CLOSED", sh and c.board_open(W["board"]) is False, (c.shutter(W), c.board_open(W["board"])))
        fishing = wait_until(s, lambda: (lambda q: q if q.get("mode") == WG.MODES["fish"] else None)(next((q for q in c.crew() if q["name"] == name), {})), 90, 1.0)
        check(f"...{name} walks back to their spot and fishes again", fishing, next((q for q in c.crew() if q["name"] == name), {}).get("status"))
        r = dbg(s, "workers place 0 cafe")
        ok = wait_until(s, lambda: c.d()["open"], 90, 1.0)
        check("sent to the café again (as the worker's menu does): open again", r and r.get("ok") and ok, r)

        # ------------------------------------------------------------------ 8. a second worker takes over
        h2 = c.hire()
        r = dbg(s, f"cafe send {h2['wid']}") if h2 and h2.get("ok") else None
        s.wait(1)
        crew = {q["name"]: q for q in c.crew()}
        check("a second worker sent: they take over, the first goes back to the dock (one at a time)", r and r.get("ok")
              and crew[h2["name"]]["place"] == G.PLACE and crew[name]["place"] == "dock", {k_: q["place"] for k_, q in crew.items()})
        ok = wait_until(s, lambda: c.d()["server"] == h2["name"], 90, 1.0)
        check(f"...{h2['name']} is serving now", ok and len(c.d()["staff"]) == 1, c.d()["staff"])
        page = dbg(s, "cafe page")
        btn = page["buttons"] if page else []
        check("the café's page: send the worker back, swap in the other, hire, back", any(b.startswith(f"Send {h2['name']} back") for b in btn)
              and any(b.startswith(f"Swap in {name}") for b in btn) and any(b.startswith("Hire a worker") for b in btn) and btn[-1] == "Back", btn)
        pressed = dbg(s, f"cafe press Swap in {name}")
        s.wait(1)
        crew = {q["name"]: q for q in c.crew()}
        check("...pressing 'Swap in' swaps them", pressed and crew[name]["place"] == G.PLACE and crew[h2["name"]]["place"] == "dock",
              {k_: q["place"] for k_, q in crew.items()})
        wait_until(s, lambda: c.d()["server"] == name, 90, 1.0)

        # ------------------------------------------------------------------ 9. the Bigger Menu
        m0 = c.money()
        say = dbg(s, "aquarium buy cafe_menu")
        paid = m0 - c.money()
        s.wait(2)
        d = c.d()
        check(f"the Bigger Menu costs {CU['cafe_menu']['prices'][0]}: {len(G.MENU)} treats on sale", say is None and paid == CU["cafe_menu"]["prices"][0]
              and sorted(d["menu"]) == sorted(MENU), (say, paid, d["menu"]))
        texts = " ".join(c.sign(p) or "" for p in W["menu"])
        check("...every treat and its price is on the menu boards", all(m["short"] in texts and f"{m['price']} Sand Dollars" in texts for m in G.MENU), texts)
        new = next(m["key"] for m in G.MENU if m["level"] == 1)
        dbg(s, f"cafe plan {new}")
        v, log, gone = run_visitor(s, c, "adult")
        bought = [q for q in log if q["what"] == "bought"]
        check(f"...a visitor buys a {MENU[new]['name']} for {MENU[new]['price']}", bought and bought[0]["item"] == new and bought[0]["paid"] == MENU[new]["price"], log)
        dbg(s, "cafe plan on")

        # ------------------------------------------------------------------ 10. mending
        k0 = W["counters"][0]
        s.cmd(f"setblock {k0['x']} {k0['y']} {k0['z']} air")
        s.wait(0.5)
        dbg(s, "aquarium mend")
        ok = wait_until(s, lambda: c.blk(k0) == P.COUNTER, 30, 1.0)
        s.wait(3)
        check("mending the aquarium puts the café's broken counter back; it stays open", ok and c.d()["open"]
              and all(b == "minecraft:air" for b in c.shutter(W)), (c.blk(k0), c.d()["open"], c.shutter(W)))
        g = W["gap"]
        s.cmd(f"setblock {g['x']} {g['y']} {g['z']} spruce_fence")
        s.cmd("scriptevent ocean:shack part base Tester")          # (the deck built again: its railing has no gap)
        reopened = wait_until(s, lambda: c.blk(g) == "minecraft:air", 40, 1.0)
        check("the deck built again (its railing closes the café's gap): the gap opens again by itself", reopened, c.blk(g))
        dbg(s, "cafe look")

        # ------------------------------------------------------------------ 11. /reload
        before = c.d()["saved"]
        s.cmd("reload")
        s.wait(9)
        if not s.js("P.Tester ? (P.Tester.isValid ? 1 : 0) : 0"):
            s.js(f"spawn('Tester', {site['x'] + 0.5}, {site['y'] + 1}, {site['z'] + 6.5})")
        s.wait(3)
        ok = wait_until(s, lambda: c.d()["open"], 40, 1.0)
        d = c.d()
        crew = {q["name"]: q for q in c.crew()}
        check("/reload: bought, the sales and the worker's job remembered; open again", d["bought"] and d["saved"] == before
              and crew[name]["place"] == G.PLACE and ok, (d.get("saved"), before, {k_: q["place"] for k_, q in crew.items()}))
        errors = s.ocean_errors()
        check("no content-log errors from our packs", not errors, errors[:8])


SCAN = (P.X0 - 2, -4, P.Z0 - 3, -7, 7, P.Z1 + 3)        # the café's site and all round it (plan x, y, z boxes)
WET = {"minecraft:water", "minecraft:flowing_water"}


def scan(s):
    """{(x, y, z): block id} for every plan square in SCAN."""
    r = dbg(s, "cafe scan " + " ".join(str(v) for v in SCAN))
    if not r:
        return {}
    flat = [r["ids"][i] for i, n in r["runs"] for _ in range(n)]
    x0, y0, z0, x1, y1, z1 = SCAN
    cells = [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]
    return dict(zip(cells, flat))


def cafe_cells():
    """Every plan square the café's part may change: its boxes (AIR too), the railing gap, its stilts below."""
    mine = set()
    for b in P.CAFE:
        _, x0, y0, z0, x1, y1, z1 = b
        mine |= {(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)}
    for x, z in P.shack.STILTS[P.PART]:
        mine |= {(x, y, z) for y in range(SCAN[1], 0)}
    return mine


def survey(before):
    """What the café's site was in this world, in words: under the floor, in the room, by the walkway."""
    def count(cells):
        out = {}
        for p in cells:
            k = before.get(p, "?").replace("minecraft:", "")
            out[k] = out.get(k, 0) + 1
        return dict(sorted(out.items(), key=lambda kv: -kv[1]))
    room = [(x, z) for x in range(P.X0, P.X1 + 1) for z in range(P.Z0, P.Z1 + 1)]
    walk = [(x, P.Z1) for x in range(P.WALK_X0, P.WALK_X1 + 1)]
    return {"under the floor (y -1)": count([(x, -1, z) for x, z in room]),
            "the floor (y 0)": count([(x, 0, z) for x, z in room]),
            "in the room (y 1..4)": count([(x, y, z) for x, z in room for y in range(1, 5)]),
            "above the roof (y 5..7)": count([(x, y, z) for x, z in room for y in range(5, 8)]),
            "the walkway (y 0)": count([(x, 0, z) for x, z in walk]),
            "under the walkway (y -1)": count([(x, -1, z) for x, z in walk])}


def real_suite():
    """A COPY of the newest real world: the café bought there (after the aquarium and its floors) lands whole."""
    from ocean_real_copy import RealCopy, newest_world
    src = newest_world()
    print("\nreal world copy of:", src, flush=True)
    with RealCopy(src, server=SERVER, port=PORT) as s:
        c = Cafe(s)
        s.cmd("scriptevent ocean:shack auto off")
        d = s.dump(player="")
        site = d["shack"]["site"]
        if not check("real copy: it has a shack", site and site.get("built"), site):
            return
        sp = d["shack"]["spots"]["arrive"]
        s.cmd(f"tickingarea add circle {int(sp['x'])} 0 {int(sp['z'])} 4 cafecopy")
        s.wait(10)
        s.js(f"spawn('Tester', {sp['x']}, {sp['y']}, {sp['z']}, 'Creative')")
        s.wait(4)
        s.cmd("scriptevent ocean:money 30000 Tester")
        if not d["state"]["upgrades"].get("aquarium"):
            dbg(s, "buy aquarium")
            s.wait(12)
        up = s.dump()["aquarium"]["up"]
        print("aquarium upgrades there:", up, flush=True)
        for k in ("floor2", "basement"):
            if not up.get(k):
                dbg(s, f"aquarium buy {k}")
                s.wait(12)
        W = dbg(s, "cafe where")
        s.cmd(f"tickingarea add circle {W['inside']['x']} 0 {W['inside']['z']} 3 cafecopy2")
        s.wait(6)
        dbg(s, "aquarium look")
        aq0 = dbg(s, "aquarium look")
        print("the aquarium before the café:", aq0, flush=True)
        before = scan(s)
        print("the café's site in this world:", flush=True)
        for k, v in survey(before).items():
            print(f"   {k}: {v}", flush=True)
        check("real copy: the café's site and all round it is loaded (looked at before buying)",
              before and "?" not in before.values(), sum(1 for v in before.values() if v == "?"))
        say = dbg(s, "aquarium buy cafe")
        ok = wait_until(s, lambda: not bought_ok(c, W), 30, 1.0)
        check("real copy: the café is bought and built whole", say is None and ok, (say, bought_ok(c, W)[:4]))
        s.wait(3)
        after = scan(s)
        mine = cafe_cells()
        moved = sorted((p, before.get(p), after.get(p)) for p in after
                       if p not in mine and before.get(p) != after.get(p) and not {before.get(p), after.get(p)} <= WET)
        check("real copy: nothing round the café changed (Lighthouse platform, deck, aquarium, water, land)",
              not moved, moved[:12])
        roof = [(x, y, z) for x in range(P.X0, P.X1 + 1) for z in range(P.Z0, P.Z1 + 1) for y in range(5, 8)
                if after.get((x, y, z)) not in ("minecraft:air", None)]
        check("real copy: open sky over the café's roof (no hill or tree left on it)", not roof,
              [(p, after[p]) for p in roof[:8]])
        under = [(x, z) for x, z in P.shack.STILTS[P.PART] if after.get((x, -1, z)) in ("minecraft:air", None)]
        check("real copy: every stilt reaches down (nothing hangs in the air)", not under, under)
        dbg(s, "aquarium look")
        aq = dbg(s, "aquarium look")
        # (nothing that worked broke; something may get better: building any part makes rides.js build the rides
        # again on top, and an old world gets the smooth slide then)
        worse = [k for k in aq0["tankOk"] if aq0["tankOk"][k] and not aq["tankOk"].get(k)]
        worse += [f"stairs {k}" for k in aq0["stairsOk"] if aq0["stairsOk"][k] and not aq["stairsOk"].get(k)]
        worse += ["slide"] if aq0["slideOk"] and not aq["slideOk"] else []
        check("real copy: nothing of the aquarium is hurt (tanks, slide, stairs work as before or better)", not worse, (worse, aq0, aq))
        dbg(s, "aquarium set EVERY " + ";".join(["900,900"] * 5))
        dbg(s, "aquarium next 900")
        crew = s.dump()["workers"]["list"]
        if not crew:
            c.hire()
        r = dbg(s, "cafe send 0")
        ok = wait_until(s, lambda: c.d()["open"], 120, 1.0)
        check("real copy: a worker walks to the café and opens it", r and r.get("ok") and ok, (r, c.d().get("staff")))
        for t, k in (("big", "cod"), ("coral", "clownfish")):
            if len(s.dump()["aquarium"]["tanks"].get(t, [])) == 0:
                dbg(s, f"aquarium put {t} {k}")
        dbg(s, "cafe plan on")
        v, log, gone = run_visitor(s, c, "adult", 200)
        check("real copy: a visitor walks over, buys a treat and goes home", any(q["what"] == "bought" for q in log) and gone, (v, [q["what"] for q in log], gone))
        dbg(s, "cafe plan off")
        errs = s.ocean_errors()
        check("real copy: no content-log errors from our packs", not errs, errs[:6])


if not REAL_ONLY:
    main_suite()
if REAL or REAL_ONLY:
    real_suite()
bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s")
for n in bad:
    print("  FAILED:", n)
sys.exit(1 if bad else 0)
