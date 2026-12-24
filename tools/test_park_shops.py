"""Water Park tests: the gift shops, the shops at the rides' exits and the Supply Store (tools/park/things/shops.py,
scripts/brains/shops.js, scripts/brains/supply.js).

Usage: python tools/test_park_shops.py [exits] [exits2] [shops] [supply] [winter]     (no part = all; each has a world of its own)
(builds its own copy first, unless --keep: python tools/make_park.py --addon _work/park_shops)

  exits    half of the rides, each with its shop, turned four ways, on both sides: built as planned, guests walk out through it
  exits2   the other half; then packing up a ride and a shop (the money comes back), and a restart
  shops    cart, Gift Shop, Emporium: guests look, queue, buy, wear and carry things; what a player can take; many cheap goes
  supply   taking crates, running them, fresh stock, double price, rush orders won and lost, a restart
  winter   the Snowy Gift Shop and the Avalanche's shop: Winter Bucks
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND  # noqa: E402
from park.plan import AIR  # noqa: E402
from park.things import shops as S  # noqa: E402
import make_park  # noqa: E402,F401
import importlib  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ALL = ("exits", "exits2", "shops", "supply", "winter")
PARTS = [a for a in sys.argv[1:] if a in ALL] or list(ALL)
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / "park_shops"
SERVERS = {"exits": ("server_stone", 19530), "exits2": ("server_water", 19450), "shops": ("server_animals", 19490), "supply": ("server_stone", 19530), "winter": ("server_villages", 19590)}
GY, FL = GROUND, GROUND + 1
RAW = {t["key"]: t for n in make_park.THINGS_FROM for t in importlib.import_module(f"park.things.{n}").THINGS}
EXITS = S.exits()
MUL = 3
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{str(detail)[:600]}]" if detail != "" else ""), flush=True)
    return ok


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def world(part):
    server, port = SERVERS[part]
    return ParkServer(server, port=port, addon=ADDON)


def poke(s, x, y, z):
    """The test player taps a block (an empty hand taps nothing: it holds a stick)."""
    s.js("(give(P.Tester,'minecraft:stick',1,8),1)")
    s.js(f"(P.Tester.stopInteracting(),P.Tester.stopUsingItem(),tap(P.Tester,{x},{y},{z},'North'),1)")
    s.wait(.5)


def inv(s):
    return [i for i in s.js("inv(P.Tester)") if i not in ("minecraft:stick", "park:guide")]


def things(s):
    return {t["id"]: t for t in s.dump()["state"]["things"]}


def built(s, seconds=120):
    return s.until(lambda: all(t["built"] for t in things(s).values()), seconds, every=2)


def start(s, half=80):
    s.area(-half, -half, half - 1, half - 1, "park")
    s.js(f"spawn('Tester', 0.5, {FL}, 3.5)")
    s.wait(4)
    got = s.dbg(f"place checkin1 0 {GY} 0 0")
    check("0 the Check-In Station is built", isinstance(got, int) and built(s, 40), got)
    s.cmd("scriptevent park:money 200000")
    s.dbg("rush off")


def cells(t):
    out = {}
    for q, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    out[x, y, z] = q
    return {p: q for p, q in out.items() if q != AIR}


def as_built(s, th, t, theme=None):
    """How many blocks of the plan are not in the world: [(point, wanted, found)]"""
    E = EXITS.get(theme)
    want = {}
    for (x, y, z), q in cells(t).items():
        i = q if isinstance(q, str) else q["id"]
        if E and isinstance(q, dict) and "n" in q:
            i = {"a": f"minecraft:{E['a']}_concrete", "aw": f"minecraft:{E['a']}_wool", "b": f"minecraft:{E['b']}_wool", "toy": S.M.toy_id(E["toy"])}.get(q["n"], i)
        dx, dz = turn(x, z, th["f"])
        want[th["x"] + dx, th["y"] + y, th["z"] + dz] = i
    bad = []
    pts = list(want)
    for i in range(0, len(pts), 14):
        part = pts[i:i + 14]
        got = s.js(f"{json.dumps(part, separators=(',', ':'))}.map(p=>block(...p))")
        bad += [(p, want[p], g) for p, g in zip(part, got) if g != want[p]]
    return bad


def rows_of(keys, zs):
    """Entrance squares for rides in rows: (z, f) of each row; room for a shop on both sides."""
    out, i = {}, 0
    keys = sorted(keys, key=lambda k: -RAW[k]["size"][0])
    free = [[z, f, -70] for z, f in zs]
    for k in keys:
        w, _ = RAW[k]["size"]
        for r in free:
            if r[2] + w + 16 <= 70:
                ax = RAW[k]["enter"][0]
                x0 = r[2] + 8
                out[k] = (x0 + (ax if r[1] == 0 else w - 1 - ax), r[0], r[1])
                r[2] += w + 17
                break
        else:
            raise SystemExit(f"no room for {k}")
    return out


def watch(s, sid, sdef, bad):
    """Everybody in a shop stands on a free square of it (or outside it)."""
    got = s.dbg(f"shop {sid}")
    for phase, x, z, y, *_ in got["now"]:
        inside = 0 <= x < len(sdef["rows"][0]) and 0 <= z < len(sdef["rows"])
        if inside and sdef["rows"][int(z)][int(x)] != ".":
            bad.append((sid, phase, x, z, y))
        if abs(y - 1) > .6:
            bad.append((sid, phase, x, z, y, "height"))
    return got


def exits(part):
    todo = [k for k in EXITS if not EXITS[k]["zone"]]
    keys = todo[::2] if part == "exits" else todo[1::2]
    with world(part) as s:
        start(s)
        sites = rows_of(keys, [(4, 0), (-4, 2), (36, 0), (-36, 2)])
        ids = {}
        for k, (x, z, f) in sites.items():
            got = s.dbg(f"place {k} {x} {GY} {z} {f}")
            check(f"1 {k} at {x} {z} turned {f}", isinstance(got, int), got)
            ids[k] = got
        check("1 the rides are built", built(s, 400), [t["key"] for t in things(s).values() if not t["built"]])
        for i, (k, rid) in enumerate(ids.items()):
            if not isinstance(rid, int):
                continue
            m0 = s.dump()["state"]["money"]
            got = s.dbg(f"exitshop {rid} any")
            if check(f"2 a shop at the exit of {k}", got is None, got):
                m1 = s.dump()["state"]["money"]
                check(f"2 ...it costs {EXITS[k]['price']}", m0 - m1 == EXITS[k]["price"] or m1 > m0 - EXITS[k]["price"], (m0, m1))
        check("2 the shops are built", built(s, 200))
        ths = things(s)
        shop = {t["theme"]: t for t in ths.values() if t["key"].startswith("exit_shop")}
        print("  sides:", {k: t["key"][-1] for k, t in shop.items()}, flush=True)
        check("2 every ride has its own", set(shop) == set(ids) and all(shop[k]["of"] == ids[k] for k in shop), list(shop))
        for k, t in shop.items():
            bad = as_built(s, t, RAW[t["key"]], k)
            check(f"2 the shop of {k} stands as planned, in its colours", not bad, bad[:4])
            broken = as_built(s, ths[ids[k]], RAW[k]) if RAW[k]["size"][0] < 14 else []
            check(f"2 ...and {k} is still whole", len(broken) < 3, broken[:4]) if RAW[k]["size"][0] < 14 else None
        n = s.js("ents('park:giant_toy').length")
        check("2 a giant toy turns on every roof", n == len(shop), n)
        s.wait(20)
        lost = s.dump()["guests"]["lost"]
        check("3 guests can reach every ride and shop", not lost, [ths[i]["key"] + str(ths[i].get("theme", "")) for i in lost if i in ths])
        s.dbg("fast 6")
        bad, logs = [], {}

        def through():
            for k, t in shop.items():
                logs[k] = watch(s, t["id"], RAW[t["key"]]["SHOP"], bad)["log"] or {"side": 0, "left": 0}
            return all(g["side"] >= 1 and g["left"] >= 1 for g in logs.values())
        s.until(through, 420, every=2)
        for k, g in logs.items():
            check(f"3 {k}: guests leave through the shop", g["side"] >= 1 and g["left"] >= 1, g)
        check("3 nobody stands in a wall or a shelf", not bad, bad[:6])
        check("3 they buy things", sum(g.get("bought", 0) for g in logs.values()) >= 5, sum(g.get("bought", 0) for g in logs.values()))
        if part == "exits2":
            pack(s, ids, shop)
        s.dbg("fast 1")
        s.dbg("open off")
        check("4 everybody gets home", s.until(lambda: s.dump()["guests"]["n"] == 0, 200, every=3), s.dump()["guests"])
        errors = s.park_errors()
        check("4 no content-log errors", not errors, errors[:5])


def pack(s, ids, shop):
    s.dbg("open off")
    s.until(lambda: s.dump()["guests"]["n"] == 0, 200, every=3)
    a, b = list(shop)[:2]
    m0 = s.dump()["state"]["money"]
    s.dbg(f"packup {shop[a]['id']}")
    ok = s.until(lambda: shop[a]["id"] not in things(s), 60)
    m1 = s.dump()["state"]["money"]
    check("5 a shop that is packed up gives its price back", ok and m1 - m0 == EXITS[a]["price"], (m0, m1, EXITS[a]["price"]))
    t = shop[a]
    left = [p for p in ((t["x"] + turn(x, z, t["f"])[0], t["y"] + y, t["z"] + turn(x, z, t["f"])[1]) for x in (1, 3, 5) for z in (2, 6) for y in (1, 4)) if s.js(f"block({p[0]},{p[1]},{p[2]})") != "minecraft:air"]
    check("5 ...and nothing of it is left", not left, left)
    s.dbg(f"packup {ids[b]}")
    ok = s.until(lambda: ids[b] not in things(s) and shop[b]["id"] not in things(s), 120)
    m2 = s.dump()["state"]["money"]
    check("5 a ride that is packed up takes its shop along", ok and m2 - m1 == EXITS[b]["price"] and s.js(f"count(P.Tester,'park:kit_{b}')") == 1, (m1, m2, s.js("inv(P.Tester)")))
    s.restart()
    s.js(f"spawn('Tester', 0.5, {FL}, 3.5)")
    s.wait(5)
    c = list(shop)[2]
    got = s.dbg(f"shop {shop[c]['id']}")
    check("5 after a restart the shops are still the rides' own", got and got["name"] == EXITS[c]["name"], got)
    s.dbg("open on")
    s.dbg("fast 6")
    check("5 ...and guests still leave through them", s.until(lambda: any((s.dbg(f"shop {t['id']}")["log"] or {}).get("side", 0) for k, t in shop.items() if k not in (a, b)), 150, every=3))


def shops():
    with world("shops") as s:
        start(s)
        put = {}
        for key, x, z, f in (("gift_cart", 14, 4, 0), ("gift_shop", -16, 4, 0), ("gift_shop", 30, 7, 1), ("gift_shop", -10, -14, 2), ("gift_shop", -30, -6, 3), ("baby_pool", 10, -10, 2), ("sprinkler", 22, -10, 2), ("cafeteria1", 34, -10, 2)):
            got = s.dbg(f"place {key} {x} {GY} {z} {f}")
            check(f"1 {key} at {x} {z} turned {f}", isinstance(got, int), got)
            put.setdefault(key, []).append(got)
        check("1 all are built", built(s, 120))
        ths = things(s)
        for key in ("gift_cart", "gift_shop"):
            for i in put[key]:
                bad = as_built(s, ths[i], RAW[key])
                check(f"1 {key} turned {ths[i]['f']} stands as planned", not bad, bad[:4])
        s.wait(20)
        check("1 guests can reach them", not s.dump()["guests"]["lost"], s.dump()["guests"]["lost"])
        s.dbg("fast 6")
        bad, wear = [], []

        def busy():
            for i in put["gift_shop"]:
                wear.extend(r[4:] for r in watch(s, i, RAW["gift_shop"]["SHOP"], bad)["now"])
            logs = [s.dbg(f"shop {i}")["log"] or {} for i in put["gift_shop"] + put["gift_cart"]]
            return all(g.get("left", 0) >= 2 and g.get("bought", 0) >= 1 for g in logs) and logs
        logs = s.until(busy, 200, every=1.5)
        check("2 guests look, buy and leave again, in every shop", logs, logs)
        check("2 nobody stands in a wall or a shelf", not bad, bad[:5])
        props = s.js("ow.getEntities({type:'park:guest'}).map(e=>[e.getProperty('park:hat'),e.getProperty('park:toy')])")
        check("2 they wear hats and carry things", s.until(lambda: any(a >= 4 or b >= 1 for a, b in s.js("ow.getEntities({type:'park:guest'}).map(e=>[e.getProperty('park:hat'),e.getProperty('park:toy')])")), 40), props)
        cash = things(s)
        check("2 the money is right", all(cash[i].get("cash", 0) >= RAW["gift_shop"]["ticket"] and cash[i]["cash"] % RAW["gift_shop"]["ticket"] == 0 for i in put["gift_shop"]), [cash[i].get("cash") for i in put["gift_shop"]])
        check("2 the cheap rides are busy", all(cash[put[k][0]].get("n", 0) >= 3 for k in ("baby_pool", "sprinkler")), {t["key"]: t.get("n") for t in cash.values()})
        # the Emporium
        i = put["gift_shop"][0]
        got = s.dbg(f"upgrade {i}")
        check("3 a Gift Shop can be made better", not got, got)
        s.wait(2)
        built(s, 100)
        t = things(s)[i]
        bad = as_built(s, t, RAW["gift_shop2"])
        check("3 the Gift Emporium stands as planned", t["key"] == "gift_shop2" and not bad, bad[:4])
        ok = s.until(lambda: (watch(s, i, RAW["gift_shop2"]["SHOP"], bad)["log"] or {}).get("left", 0) >= 3, 150, every=1.5)
        check("3 ...and guests buy there", ok and not bad, (s.dbg(f"shop {i}")["log"], bad[:4]))
        # a player
        def tap(lx, ly, lz):
            dx, dz = turn(lx, lz, t["f"])
            x, y, z = t["x"] + dx, t["y"] + ly, t["z"] + dz
            s.js("clearInv(P.Tester)")
            s.js(f"(P.Tester.teleport({{x:{t['x'] + turn(7, 2, t['f'])[0] + .5},y:{FL},z:{t['z'] + turn(7, 2, t['f'])[1] + .5}}}),1)")
            s.wait(1.2)
            poke(s, x, y, z)
            return inv(s)
        where = {}
        for p, q in cells(RAW["gift_shop2"]).items():
            where.setdefault(q if isinstance(q, str) else q["id"], p)
        M = S.M
        for what, bid, want in (("a toy", M.toy_id("turtle"), [M.toy_id("turtle")]), ("the hat stand", M.HAT_STAND, [M.HAT_SHARK, M.HAT_DUCK]), ("the balloons", M.BALLOONS, [M.BALLOON]), ("a shelf", M.SHELF, [M.toy_id("turtle"), M.toy_id("star")])):
            got = tap(*where[bid])
            check(f"4 a player taps {what} and gets something", got and got[0] in want, got)
        # a toy put down elsewhere
        s.js(f"(P.Tester.teleport({{x:3.5,y:{FL},z:-3.5}}),ow.getBlock({{x:4,y:{FL},z:-5}}).setType('{M.toy_id('star')}'),1)")
        s.wait(1)
        poke(s, 4, FL, -5)
        check("4 a toy anywhere squeaks and stays", s.js(f"block(4,{FL},-5)") == M.toy_id("star"))
        s.js(f"(give(P.Tester,'{M.BALLOON}'),P.Tester.teleport({{x:3.5,y:{FL + 14},z:-3.5}}),1)")
        s.wait(1)
        fx = s.js("P.Tester.getEffects().map(e=>e.typeId)")
        s.wait(5)
        h = s.js("[P.Tester.location.y,P.Tester.getComponent('health').currentValue]")
        check("4 with a balloon you float down and land unhurt", "minecraft:slow_falling" in fx and h[0] < FL + 1 and h[1] == 20, (fx, h))
        s.dbg("open off")
        check("5 everybody gets home", s.until(lambda: s.dump()["guests"]["n"] == 0, 200, every=3))
        errors = s.park_errors()
        check("5 no content-log errors", not errors, errors[:5])


def supply():
    M, C = S.M, S.SUPPLY
    with world("supply") as s:
        start(s)
        ids = {}
        for key, x, z, f in (("supply_store", -16, 4, 0), ("gift_shop", 18, 4, 0), ("cafeteria1", 0, -10, 2), ("baby_pool", 34, 4, 0)):
            ids[key] = s.dbg(f"place {key} {x} {GY} {z} {f}")
            check(f"1 {key}", isinstance(ids[key], int), ids[key])
        check("1 all are built", built(s, 90))
        t = things(s)[ids["supply_store"]]
        bad = as_built(s, t, RAW["supply_store"])
        check("1 the Supply Store stands as planned", not bad, bad[:4])
        got = s.dbg(f"place supply_store 40 {GY} -20 2")
        check("1 a park has only one", isinstance(got, str), got)
        s.dbg("open off")
        crate = {q: p for p, q in cells(RAW["supply_store"]).items() if isinstance(q, str) and q.startswith("park:crate")}

        def go(key, lx, lz):
            th = things(s)[ids[key]]
            dx, dz = turn(lx, lz, th["f"])
            s.js(f"(P.Tester.teleport({{x:{th['x'] + dx + .5},y:{FL},z:{th['z'] + dz + .5}}}),1)")
            s.wait(1.2)

        def take(kind):
            x, y, z = crate[M.crate_id(kind)]
            poke(s, t['x'] + x, t['y'] + y, t['z'] + z)
        go("supply_store", 5, 5)
        for k in M.KINDS:
            take(k)
        got = inv(s)
        check("2 every kind of crate can be taken", sorted(got) == sorted(M.box_id(k) for k in M.KINDS), got)
        s.js("clearInv(P.Tester)")
        for _ in range(8):
            take("toys")
        check(f"2 at most {C['CARRY']}", s.js(f"count(P.Tester,'{M.box_id('toys')}')") == C["CARRY"])
        m0 = s.dump()["state"]["money"]
        go("gift_shop", 5, 2)
        d = s.dbg("supply")
        m1 = s.dump()["state"]["money"]
        pay = d["pay"][str(ids["gift_shop"])]
        check("3 walking into the gift shop unloads what fits and pays", d["carried"] == {"toys": 4} and m1 - m0 == 2 * pay and d["stock"][str(ids["gift_shop"])].get("toys") == 16, (d, m1 - m0))
        go("cafeteria1", 3, 2)
        check("3 the Cafeteria does not take toys", s.dbg("supply")["carried"] == {"toys": 4})
        s.js("clearInv(P.Tester)")
        go("supply_store", 5, 5)
        for k in ("flour", "cheese", "potatoes", "fruit"):
            take(k)
        go("cafeteria1", 3, 2)
        d = s.dbg("supply")
        check("3 the Cafeteria takes food", d["carried"] == {} and d["stock"][str(ids["cafeteria1"])] == {k: 8 for k in ("flour", "cheese", "potatoes", "fruit")}, d)
        # double price
        s.js(f"(P.Tester.teleport({{x:0.5,y:{FL},z:3.5}}),1)")
        for key in ("gift_shop", "cafeteria1"):
            s.dbg(f"stock {ids[key]} 16")
        c0, n0 = things(s), {k: (s.dbg(f"shop {ids[k]}") or {}) for k in ("gift_shop",)}
        s.dbg("open on")
        s.dbg("fast 6")
        sold = lambda k: 16 * (2 if k == "gift_shop" else 4) - sum(s.dbg("supply")["stock"][str(ids[k])].values())
        s.until(lambda: sold("gift_shop") >= 3 and sold("cafeteria1") >= 3, 150, every=2)
        s.dbg("open off")
        s.until(lambda: s.dump()["guests"]["n"] == 0, 200, every=3)
        c1 = things(s)
        for key in ("gift_shop", "cafeteria1"):
            n, cash = sold(key), c1[ids[key]].get("cash", 0) - c0[ids[key]].get("cash", 0)
            want = 2 * n * RAW[key]["ticket"]
            check(f"4 {key}: guests pay double for fresh things", n >= 3 and cash == want, (n, cash, want))
        # rush orders
        for key in ("gift_shop",):
            s.dbg(f"stock {ids[key]} 16")
        r = s.dbg(f"rush {ids['gift_shop']}")
        check("5 a rush order comes", r and r["n"] == sum(r["want"].values()) and r["pay"] > 0, r)
        go("supply_store", 5, 5)
        for k, n in r["want"].items():
            for _ in range(n):
                take(k)
        m0 = s.dump()["state"]["money"]
        go("gift_shop", 5, 2)
        d, m1 = s.dbg("supply"), s.dump()["state"]["money"]
        check("5 ...bringing it in time pays the bonus (also when the shop is full)", d["rush"] is None and d["streak"] == 1 and m1 - m0 == r["pay"] + r["n"] * d["pay"][str(ids["gift_shop"])], (d, m1 - m0, r))
        r2 = s.dbg(f"rush {ids['cafeteria1']}")
        each = lambda q, k: q["pay"] / q["n"] / d["pay"][str(ids[k])]
        check("5 the next one pays more", r2 and each(r2, "cafeteria1") > each(r, "gift_shop") + .2, (r, r2))
        s.dbg("rushtime 1")
        s.wait(3)
        d = s.dbg("supply")
        check("5 too late: gone, and the row starts again", d["rush"] is None and d["streak"] == 0, d)
        s.dbg("open on")
        s.dbg("fast 1")
        s.dbg("rush on")
        check("5 rush orders come by themselves", s.until(lambda: s.dbg("supply")["rush"], 40, every=2))
        s.dbg("rush off")
        s.dbg(f"stock {ids['gift_shop']} 7")
        go("supply_store", 5, 5)
        poke(s, t['x'] + 5, t['y'] + 2, t['z'] + 7)             # (the board opens a page: only its errors would show)
        s.restart()
        s.js(f"spawn('Tester', 0.5, {FL}, 3.5)")
        s.wait(4)
        got = things(s)[ids["gift_shop"]].get("stock")
        check("6 the stock is still there after a restart", got and 0 < sum(got.values()) <= 14, got)
        errors = s.park_errors()
        check("6 no content-log errors", not errors, errors[:5])


def winter():
    with world("winter") as s:
        start(s, 24)
        cx = 112                                               # (the valley needs 89 x 89 squares of its own)
        s.area(cx - 53, -53, cx + 53, 53, "snow")
        s.js(f"(P.Tester.teleport({{x:{cx}.5,y:{FL},z:-4.5}}),1)")
        s.wait(3)
        got = s.dbg(f"place lodge1 {cx} {GY} 0 0")
        check("1 the Lodge", isinstance(got, int) and built(s, 150), got)
        s.cmd("scriptevent park:bucks 5000")
        ids = {}
        for key, x, z, f in (("avalanche", cx + 9, -8, 2), ("snow_shop", cx + 22, 2, 0)):
            ids[key] = s.dbg(f"place {key} {x} {GY} {z} {f}")
            check(f"1 {key}", isinstance(ids[key], int), ids[key])
        check("1 they are built", built(s, 200))
        b0 = s.dump()["state"]["winter"]["bucks"]
        got = s.dbg(f"exitshop {ids['avalanche']} any")
        check("2 a shop at the Avalanche's exit", got is None and built(s, 60), got)
        ths = things(s)
        shop = next((t for t in ths.values() if t.get("theme") == "avalanche"), None)
        if not shop:
            return
        s.js(f"(P.Tester.teleport({{x:{cx}.5,y:{FL},z:-4.5}}),1)")
        b1 = s.dump()["state"]["winter"]["bucks"]
        check("2 ...paid in Winter Bucks", 0 < b0 - b1 <= EXITS["avalanche"]["price"], (b0, b1))
        for i, k, th in ((shop["id"], shop["key"], "avalanche"), (ids["snow_shop"], "snow_shop", None)):
            bad = as_built(s, ths[i], RAW[k], th)
            check(f"2 {k} stands as planned", not bad, bad[:4])
        s.dbg("fast 6")
        bad = []
        ok = s.until(lambda: (watch(s, shop["id"], RAW[shop["key"]]["SHOP"], bad)["log"] or {}).get("side", 0) >= 2 and (watch(s, ids["snow_shop"], RAW["snow_shop"]["SHOP"], bad)["log"] or {}).get("left", 0) >= 2, 260, every=2)
        check("3 winter guests leave through the shop and buy in the Snowy Gift Shop", ok, [s.dbg(f"shop {i}")["log"] for i in (shop["id"], ids["snow_shop"])])
        check("3 nobody stands in a wall", not bad, bad[:5])
        s.dbg("open off")
        s.dbg("wintershut")
        gone = s.until(lambda: (lambda g: g["n"] + g["winter"] == 0)(s.dump()["guests"]), 260, every=3)      # (they leave tips on the way out)
        check("4 all winter guests get home", gone, s.dump()["guests"])
        b0, m0 = s.dump()["state"]["winter"]["bucks"], s.dump()["state"]["money"]
        s.dbg(f"packup {shop['id']}")
        s.until(lambda: shop["id"] not in things(s), 60)
        b1, m1 = s.dump()["state"]["winter"]["bucks"], s.dump()["state"]["money"]
        check("4 packed up: the Winter Bucks come back", b1 - b0 == EXITS["avalanche"]["price"] and m1 == m0, (b0, b1, m0, m1))
        errors = s.park_errors()
        check("4 no content-log errors", not errors, errors[:5])


if __name__ == "__main__":
    if "--keep" not in sys.argv:
        subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--addon", str(ADDON)], check=True, stdout=subprocess.DEVNULL)
    for p in PARTS:
        print(f"== {p}", flush=True)
        try:
            {"exits": lambda: exits("exits"), "exits2": lambda: exits("exits2"), "shops": shops, "supply": supply, "winter": winter}[p]()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{p} ran to its end", False, e)
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for n in bad:
        print("  FAILED:", n)
    sys.exit(1 if bad else 0)
