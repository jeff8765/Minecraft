"""Fishing Shack tests: the Fish Restaurant (OceanAddon/behavior_pack/scripts/restaurant.js,
tools/ocean/restaurant_gen.py, the RESTAURANT part of tools/ocean/shack.py).

A flat world with a test sea, the shack built on it, one simulated player (the cook). Station blocks are tapped for
real (useItemInSlotOnBlock) where it matters and through /scriptevent ocean:debug restaurant tap ... elsewhere (the
same code). The cook "drags the mouse" by looking at one place after another (lookAtLocation).

Usage: python tools/test_ocean_restaurant.py [server-folder] [port]

    1  the upgrade: nothing without it; it costs what the table says; the restaurant is built (stations, their
       fronts toward the cook, sign, chairs, awning) where the plan says
    2  the Kitchen Rack gives the four tools once
    3  the Cutting Board: a fish from your hand; mashing (green / red hits, the meter, how flat); no peeling when
       half mashed; peeling by dragging the crosshair (three strokes, a slip starts the stroke again);
       mashed + peeled = a Fish Patty, only peeled = a Peeled Fish; the food you see on the board
    4  the Fish Grill: too early is refused; flip, take off; burnt; a Peeled Fish becomes Grilled Fish
    5  the Sandwich Board: the bun slides, a tap drops it, the score follows how far off it was
    6  the Soup Pot: needs the ladle and a Peeled Fish; stirring = the crosshair going round the pot
    7  customers: the sign (a real tap), a customer walks in, sits and orders; no dish / the wrong dish; the right
       dish is paid (fish price, stars, tip); eating, cheering, leaving; patience runs out; arrivals by the clock
       up to MOST; closing; nobody near; strays are swept; /reload
    8  no content-log errors from our packs
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402
from ocean.catches import CATCHES  # noqa: E402
from ocean import shack  # noqa: E402
from ocean import restaurant_gen as G  # noqa: E402
from ocean import restaurant_models as M  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # (name tags have hearts in them)
args = sys.argv[1:]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
BY_KEY = {r["key"]: r for r in CATCHES}
UP = {u["key"]: u for u in UPGRADES}
R = G.R
T, F = G.TOOLS, G.FOODS
DISH = {d["key"]: d for d in G.DISHES}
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


def rest(s):
    return s.dump()["restaurant"]


def money(s):
    return s.dump()["state"]["money"]


def station(s, kind):
    return next((q for q in rest(s)["stations"] if q["kind"] == kind), None)


def wait_for(s, test, seconds, every=0.5):
    t0 = time.time()
    r = rest(s)
    while not test(r):
        if time.time() - t0 > seconds:
            return False, r
        s.wait(every)
        r = rest(s)
    return True, r


def near(a, b, tol=0.02):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


t_start = time.time()
with OceanServer(server=SERVER, port=PORT) as s:
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("gamerule domobspawning false")
    x, y, z = s.sea(size=80)
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(5)
    built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
    s.wait(2)
    d = s.dump()
    site = d["shack"]["site"]
    check("setup: the shack is built on the test sea", site and site.get("built"), built)
    s.cmd("scriptevent ocean:money 1000 Tester")

    def world(lx, ly, lz):                 # the shack faces east (3): local (x, z) -> world (+z, -x)
        return (site["x"] + lz, site["y"] + ly, site["z"] - lx)

    def js_inv():
        return s.js("inv(P.Tester)")

    def count(item):
        return s.js(f"count(P.Tester, '{item}')")

    def hold(item):
        r = s.js(f"hold(P.Tester, '{item}')")
        s.wait(0.15)
        return r

    def tap(kind):
        """A real tap on one of the restaurant's stations."""
        bx, by, bz = WHERE[kind]
        s.js(f"(tap(P.Tester, {bx}, {by}, {bz}), 1)")
        s.wait(0.25)
        s.js("(P.Tester.stopInteracting(), P.Tester.stopUsingItem(), 1)")   # (let go of the button)
        s.wait(0.2)

    def look(kind, u, v, wait=0.2):
        p = dbg(s, f"restaurant where {kind} {u} {v}")["point"]
        # (a simulated player aims from 0.1 above the place its line of sight starts: measured)
        s.js(f"(P.Tester.lookAtLocation({{x:{p['x']}, y:{p['y'] + 0.1}, z:{p['z']}}}), 1)")
        s.wait(wait)

    def stand_at(kind):
        f = dbg(s, f"restaurant where {kind}")["front"]
        s.js(f"(P.Tester.teleport({{x:{f['x']}, y:{f['y']}, z:{f['z']}}}), 1)")
        s.wait(0.5)

    # ------------------------------------------------------------------ 1. the upgrade
    r = rest(s)
    check("no upgrade: no restaurant, and it can't be opened", not r["has"] and dbg(s, "restaurant open") is False and not rest(s)["open"], r)
    sx, sy, sz = world(*shack.STATIONS["cutting_board"])
    check("...and nothing is built there yet", s.js(f"block({sx}, {sy}, {sz})") in ("minecraft:air", "minecraft:water"))
    m0 = money(s)
    bought = dbg(s, "buy restaurant")
    ok, _ = wait_for(s, lambda q: q["has"], 10)
    s.wait(6)                                             # (it is built a few boxes a tick)
    check("the Fish Restaurant costs what the table says", bought is None and m0 - money(s) == UP["restaurant"]["prices"][0], (bought, m0, money(s)))
    WHERE = {}
    ok_all = True
    facing = {}
    for kind, block_id in G.STATIONS.items():
        w = dbg(s, f"restaurant where {kind}")
        if not w or w["type"] != block_id:
            ok_all = False
        WHERE[kind] = (w["block"]["x"], w["block"]["y"], w["block"]["z"]) if w else None
        facing[kind] = w and w["facing"]
    expect = {k: world(*shack.STATIONS[v.split(":")[1]]) for k, v in G.STATIONS.items() if k != "sign"}
    expect["sign"] = world(*shack.RESTAURANT_SPOTS["sign"])
    check("it is built: every station and the sign stand where the plan says", ok_all and all(WHERE[k] == expect[k] for k in expect), (WHERE, expect))
    # the plan's -x is world +z here: a front facing -x faces south
    check("...their fronts face the cook (the plan's -x)", all(v == "south" for v in facing.values()), facing)
    seats = [world(sxx, 1, szz) for sxx, szz, _ in shack.SEATS]
    check("...eight chairs, four tables, the striped awning, the floor", all(s.js(f"block({a}, {b}, {c})") == "minecraft:spruce_stairs" for a, b, c in seats)
          and all(s.js("block({}, {}, {})".format(*world(tx, 1, tz))) == "minecraft:spruce_slab" for tx, tz in shack.TABLES)
          and s.js("block({}, {}, {})".format(*world(shack.RX0, 4, 20))) == "minecraft:red_wool"
          and s.js("block({}, {}, {})".format(*world(shack.RX0 + 1, 4, 20))) == "minecraft:white_wool"
          and s.js("block({}, {}, {})".format(*world(16, 0, 20))) == "minecraft:spruce_planks")
    check("...a gap in the deck's railing to walk in", s.js("block({}, {}, {})".format(*world(9, 1, shack.RZ0))) == "minecraft:air"
          and s.js("block({}, {}, {})".format(*world(9, 1, shack.RZ0 - 1))) == "minecraft:spruce_fence")
    stand_at("board")

    # ------------------------------------------------------------------ 2. the Kitchen Rack
    s.js("clearInv(P.Tester)")
    s.js("give(P.Tester, 'minecraft:stick', 1, 8)")       # (a simulated player's empty hand does not tap)
    tap("rack")
    inv = js_inv()
    check("a tap on the Kitchen Rack gives the four cooking tools", all(t in inv for t in T.values()) and len(inv) == 5, inv)
    tap("rack")
    check("...only once", len(js_inv()) == 5, js_inv())

    # ------------------------------------------------------------------ 3. the Cutting Board
    s.js("give(P.Tester, 'minecraft:cod', 4, 5)")
    s.js("give(P.Tester, 'ocean:mackerel', 2, 6)")
    hold("minecraft:cod")
    tap("board")
    b = station(s, "board")
    bx, by, bz = WHERE["board"]
    check("a tap holding a fish puts it on the Cutting Board (one fish is used)", b and b["stage"] == "fish" and b["fish"] == "cod" and count("minecraft:cod") == 3, b)
    check("...and you see it there: a whole fish on the board's top, its colour from the table",
          b and b["food"] and near(b["at"], (bx + 0.5, by + M.TOP / 16, bz + 0.5)) and b["props"]["shape"] == 1 and b["props"]["flat"] == 0
          and b["props"]["peel"] == 0 and b["props"]["tint"] == G.tint_of(BY_KEY["cod"]), b)
    check("...the mashing meter swings between 0 and 1", b and 0 <= b["meter"] <= 1, b and b["meter"])
    # red hits: the meter's green and yellow parts are made empty
    dbg(s, "restaurant set MASH_GREEN -1")
    dbg(s, "restaurant set MASH_OK -1")
    hold(T["masher"])
    tap("board")
    b = station(s, "board")
    check("a hit outside the green: a little flatter, a low score", b and abs(b["flat"] - R["MASH_STEP"][0]) < 1e-6 and b["hits"] == [R["MASH_SCORE"][0]]
          and abs(b["props"]["flat"] - R["MASH_STEP"][0]) < 1e-3, b)
    hold(T["shredder"])
    tap("board")
    b = station(s, "board")
    check("half mashed: the Shredder is refused", b and b["peeling"] is None and b["peel"] == 0, b)
    dbg(s, "restaurant set MASH_GREEN 2")                # every hit in the green
    hold(T["masher"])
    taps = 0
    while station(s, "board")["flat"] < 1 and taps < 8:   # (now and then a simulated player's tap is not sent)
        tap("board")
        taps += 1
    b = station(s, "board")
    check("three hits in the green flatten it all the way", b and b["flat"] == 1 and b["props"]["flat"] == 1 and b["hits"][1:] == [R["MASH_SCORE"][2]] * 3, (taps, b))
    tap("board")
    tap("board")
    check("...and no flatter than flat", len(station(s, "board")["hits"]) == 4)
    dbg(s, f"restaurant set MASH_GREEN {R['MASH_GREEN']}")
    dbg(s, f"restaurant set MASH_OK {R['MASH_OK']}")

    # peeling: drag the crosshair
    hold(T["shredder"])
    tap("board")
    b = station(s, "board")
    check("a tap with the Shredder starts the peeling", b and b["peeling"] and b["peeling"]["phase"] == "seek", b)
    look("board", 0.5, 0.5)
    seen = dbg(s, "restaurant look board")
    check("the script sees where the cook looks on the board", seen and abs(seen["u"] - 0.5) < 0.05 and abs(seen["v"] - 0.5) < 0.05, seen)
    check("...the middle of the fish is not where a stroke starts", station(s, "board")["peeling"]["phase"] == "seek")
    look("board", 0.1, 0.5)
    check("the crosshair on the left end: the stroke begins", station(s, "board")["peeling"]["phase"] == "drag")
    look("board", 0.4, 0.5)
    look("board", 0.5, 1.6)                              # off the board
    b = station(s, "board")
    check("slipping off half-way: start the stroke again (a slip is counted)", b["peeling"]["phase"] == "seek" and b["peeling"]["slips"] == 1 and b["peel"] == 0, b)
    for u in (0.1, 0.35, 0.6, 0.9):
        look("board", u, 0.5)
    b = station(s, "board")
    check("dragged left to right: the first strip of skin is off", b["peel"] == 1 and b["props"]["peel"] == 1, b)
    look("board", 0.8, 0.5)
    look("board", 0.95, 0.5)
    b = station(s, "board")
    check("...staying at that end does nothing more: the second stroke goes back the other way", b["peel"] == 1 and b["peeling"]["phase"] == "drag", b)
    for u in (0.6, 0.35, 0.1):
        look("board", u, 0.5)
    check("...right to left: the second strip", station(s, "board")["peel"] == 2)
    for u in (0.35, 0.6, 0.9):
        look("board", u, 0.5)
    s.wait(0.5)
    inv = js_inv()
    r = rest(s)
    check("three strips: a Fish Patty in your bag, the board is empty again", F["fish_patty"] in inv and station(s, "board") is None
          and not s.js(f"ents('{G.FOOD_MOB}')"), (inv, r["stations"]))

    # only peeled = a Peeled Fish (and a second one for the soup)
    for fish in ("cod", "mackerel"):
        hold(BY_KEY[fish].get("item", f"ocean:{fish}"))
        tap("board")
        hold(T["shredder"])
        tap("board")
        for u in (0.1, 0.35, 0.6, 0.9, 0.6, 0.35, 0.1, 0.35, 0.6, 0.9):   # there, back, and there again
            look("board", u, 0.5)
        s.wait(0.4)
    check("a fish peeled without mashing is a Peeled Fish", count(F["peeled_fish"]) == 2 and station(s, "board") is None, js_inv())
    check("...the fish on the board got its own colour (mackerel is not cod-coloured)", G.tint_of(BY_KEY["mackerel"]) != G.tint_of(BY_KEY["cod"]))
    hold(T["masher"])
    form = dbg(s, "restaurant tap board")
    check("a tap on the empty board without a fish in your hand asks which fish (a menu)", form == "form", form)
    put = dbg(s, "restaurant fish board mackerel")
    b = station(s, "board")
    check("...choosing one puts it on the board", put is True and b and b["fish"] == "mackerel" and count("ocean:mackerel") == 0, (put, b))
    s.js("(ow.getBlock({{x:{}, y:{}, z:{}}}).setType('minecraft:air'), 1)".format(*WHERE["board"]))
    s.wait(0.5)
    check("the board broken: what was on it is gone too", station(s, "board") is None and not s.js(f"ents('{G.FOOD_MOB}')"))
    s.cmd("setblock {} {} {} ocean:cutting_board [\"minecraft:cardinal_direction\"=\"south\"]".format(*WHERE["board"]))

    # ------------------------------------------------------------------ 4. the Fish Grill
    stand_at("grill")
    dbg(s, "restaurant set COOK 3")
    dbg(s, "restaurant set WINDOW 4")
    hold(T["masher"])
    tap("grill")
    g = station(s, "grill")
    gx, gy, gz = WHERE["grill"]
    check("a tap on the grill takes the Fish Patty from your bag (before a Peeled Fish) and shows it, flat and peeled",
          g and g["stage"] == "cook" and count(F["fish_patty"]) == 0 and count(F["peeled_fish"]) == 2 and g["props"]["shape"] == 1
          and g["props"]["flat"] == 1 and g["props"]["peel"] == 3 and g["props"]["cook"] == 0 and near(g["at"], (gx + 0.5, gy + M.TOP / 16, gz + 0.5)), g)
    hold(T["spatula"])
    tap("grill")
    g = station(s, "grill")
    check("flipping at once is refused (not yet)", g["side"] == 0 and g["sides"] == [] and g["state"] == "raw", g)
    hold(T["masher"])
    ok, _ = wait_for(s, lambda q: any(st["kind"] == "grill" and st["state"] == "right" for st in q["stations"]), 8, every=0.2)
    tap("grill")
    check("...and so is a tap without the Spatula", station(s, "grill")["side"] == 0)
    hold(T["spatula"])
    tap("grill")
    g = station(s, "grill")
    check("done on one side: the Spatula flips it (you see it turn golden)", ok and g["side"] == 1 and g["sides"] == [R["GRILL_SCORE"]["right"]]
          and g["props"]["flips"] == 1 and g["props"]["cook"] == 1, g)
    ok, _ = wait_for(s, lambda q: any(st["kind"] == "grill" and st["state"] == "right" for st in q["stations"]), 8, every=0.2)
    check("...the second side turns golden too", ok and station(s, "grill")["props"]["cook"] == 2)
    tap("grill")
    s.wait(0.3)
    check("...and the Spatula takes it off: a Grilled Fish Patty", count(F["grilled_patty"]) == 1 and station(s, "grill") is None, js_inv())
    # a Peeled Fish, left on too long
    tap("grill")
    g = station(s, "grill")
    check("a Peeled Fish on the grill is shown whole (not flat)", g and g["props"]["flat"] == 0 and count(F["peeled_fish"]) == 1, g)
    ok, _ = wait_for(s, lambda q: any(st["kind"] == "grill" and st["state"] == "burnt" for st in q["stations"]), 12, every=0.3)
    s.wait(0.3)
    check("left too long it burns (black)", ok and station(s, "grill")["props"]["cook"] == 3)
    tap("grill")
    s.wait(3.2)
    tap("grill")
    s.wait(0.3)
    check("...flipped burnt, then taken off in time: Grilled Fish", count(F["grilled_fish"]) == 1 and station(s, "grill") is None, js_inv())

    # ------------------------------------------------------------------ 5. the Sandwich Board
    stand_at("bread")
    dbg(s, "restaurant set BUN_SWING 40")                # slow: the bun is still over the middle a moment after it starts
    tap("bread")
    b1 = station(s, "bread")
    check("a tap on the Sandwich Board takes the Grilled Fish Patty: bottom bun, patty, the top bun floating",
          b1 and b1["stage"] == "bun" and count(F["grilled_patty"]) == 0 and b1["props"]["shape"] == 2 and b1["props"]["bun"] == 1, b1)
    tap("bread")
    b2 = station(s, "bread")
    check("a second tap drops the bun where it is", b2 and b2["stage"] == "done" and b2["props"]["bun"] == 2 and abs(b2["props"]["slide"]) < 0.25, b2)
    s.wait(1.2)
    check("...and the Fish Sandwich is in your bag", count(F["fish_sandwich"]) == 1 and station(s, "bread") is None, js_inv())
    dbg(s, f"restaurant set BUN_SWING {R['BUN_SWING']}")
    tap("bread")
    check("no Grilled Fish Patty: the Sandwich Board stays empty", station(s, "bread") is None)

    # ------------------------------------------------------------------ 6. the Soup Pot
    stand_at("pot")
    hold(T["spatula"])
    tap("pot")
    check("the Soup Pot wants the ladle", station(s, "pot") is None and count(F["peeled_fish"]) == 1)
    hold(T["ladle"])
    tap("pot")
    p = station(s, "pot")
    px, py, pz = WHERE["pot"]
    check("with the Soup Ladle the Peeled Fish goes in (you see the soup in the pot)", p and p["stage"] == "stir" and count(F["peeled_fish"]) == 0
          and p["props"]["shape"] == 3 and near(p["at"], (px + 0.5, py + M.POT_TOP / 16, pz + 0.5)), p)
    look("pot", 0.5, 0.5)
    check("looking at the middle of the pot is not stirring", abs(station(s, "pot")["turns"]) < 0.05)
    for i in range(8 * 2 + 1):                            # two turns
        a = i * math.pi / 4
        look("pot", 0.5 + 0.3 * math.cos(a), 0.5 + 0.3 * math.sin(a), wait=0.12)
    p = station(s, "pot")
    check("the crosshair going round the pot stirs it (two turns so far)", p and 1.7 <= abs(p["turns"]) <= 2.2 and p["stage"] == "stir", p)
    for i in range(8 * 2 + 3):
        a = i * math.pi / 4
        look("pot", 0.5 + 0.3 * math.cos(a), 0.5 + 0.3 * math.sin(a), wait=0.12)
    s.wait(0.4)
    check(f"{R['STIR_TURNS']} turns: Fish Soup in your bag, the pot is empty", count(F["fish_soup"]) == 1 and station(s, "pot") is None, js_inv())

    # ------------------------------------------------------------------ 7. customers
    arr = dbg(s, "restaurant arrival")
    sign = WHERE["sign"]

    def sign_open():
        return s.js("ow.getBlock({{x:{}, y:{}, z:{}}}).permutation.getState('ocean:open')".format(*sign))

    dbg(s, "restaurant set EVERY 600,600")               # (no customers by the clock unless a test asks)
    dbg(s, "restaurant set FIRST 600")
    tap("sign")
    check("a tap on the sign: OPEN", rest(s)["open"] and sign_open() is True)
    tap("sign")
    check("...another tap: CLOSED", not rest(s)["open"] and sign_open() is False)
    tap("sign")
    g1 = dbg(s, "restaurant guest sandwich")
    s.wait(0.5)
    r = rest(s)
    q = r["guests"][0] if r["guests"] else None
    src = arr["from"]
    check("a customer appears where the bridge meets the land, walking", g1 and g1["ok"] and q and q["state"] == "coming" and q["walking"]
          and q["pose"] == M.POSES["walk"] and math.hypot(q["at"][0] - src["x"] - 0.5, q["at"][2] - src["z"] - 0.5) < 4, (g1, q, src))
    ok, r = wait_for(s, lambda c: c["guests"] and c["guests"][0]["state"] == "waiting", 60)
    s.wait(0.3)
    q = rest(s)["guests"][0]
    seat = arr["seats"][q["seat"]]
    check("...walks in and sits down on a chair, facing the table", ok and near(q["at"], (seat["at"]["x"], seat["at"]["y"], seat["at"]["z"]), 0.05)
          and abs(((q["yaw"] - seat["yaw"]) + 540) % 360 - 180) < 2 and q["pose"] == M.POSES["sit"], (q, seat))
    check("...and orders: the dish and three hearts over their head", "Fish Sandwich" in (q["tag"] or "") and q["tag"].count("♥") == 3 and q["hearts"] == 3, q)
    m0 = money(s)
    hold(T["masher"])                                   # (the dish only has to be in your bag)
    eid = s.js(f"ents('{G.CUSTOMER}')")[0][0]
    side = seat["sides"][0]
    s.js(f"(P.Tester.teleport({{x:{side['x'] + 0.5}, y:{side['y']}, z:{side['z'] + 0.5}}}), 1)")
    s.wait(0.5)
    s.js(f"(P.Tester.interactWithEntity(E('{eid}')), 1)")
    s.wait(0.6)
    r = rest(s)
    q = r["guests"][0]
    pay = q["pay"]
    cod = BY_KEY["cod"]["price"]
    # the sandwich: 1 red + 3 green hits, one slip while peeling, both sides right, the bun about in the middle
    check("a real tap on the customer with their dish in your bag serves it", q["state"] == "eating" and count(F["fish_sandwich"]) == 0 and pay, q)
    stars = pay and pay["stars"]
    base = pay and round((DISH["sandwich"]["base"] + DISH["sandwich"]["times"] * cod) * R["STAR_PAY"][stars - 1])
    check("...the pay: (base + times x the fish's price) x the star bonus, plus a tip for three hearts", pay and stars == 3 and pay["fish"] == "cod"
          and pay["base"] == base and pay["tip"] == round(base * R["TIP"] * 3) and pay["total"] == base + pay["tip"] and money(s) - m0 == pay["total"], (pay, base))
    check("...they eat it (you see the sandwich)", q["pose"] == M.POSES["eat"] and q["food"] == DISH["sandwich"]["food"], q)
    check("...the restaurant remembers", r["stats"]["served"] == 1 and r["stats"]["earned"] == pay["total"], r["stats"])
    dbg(s, "restaurant set EAT 2")
    dbg(s, "restaurant set CHEER 2")
    ok, r = wait_for(s, lambda c: c["guests"] and c["guests"][0]["state"] == "cheering", 8, every=0.3)
    s.wait(0.3)
    r = rest(s)
    check("...three stars: they cheer", ok and r["guests"][0]["pose"] == M.POSES["happy"] and r["guests"][0]["food"] == 0, r["guests"])
    ok, r = wait_for(s, lambda c: c["guests"] and c["guests"][0]["state"] == "leaving" and c["guests"][0]["walking"], 8, every=0.3)
    check("...then get up and walk out", ok, r["guests"])
    ok, r = wait_for(s, lambda c: not c["guests"], 60)
    check("...and are gone", ok and not s.js(f"ents('{G.CUSTOMER}')"), r["guests"])

    # the burnt Grilled Fish: fewer stars, less pay; a slow kitchen: no tip
    g2 = dbg(s, "restaurant guest grilled")
    ok, r = wait_for(s, lambda c: c["guests"] and c["guests"][0]["state"] == "waiting", 60)
    q = r["guests"][0]
    dbg(s, f"restaurant wait {q['no']} {R['PATIENCE'] * 0.4}")
    s.wait(1.5)
    q = rest(s)["guests"][0]
    check("waiting costs hearts", q["hearts"] == 2 and q["tag"].count("♥") == 3 and "§8♥" in q["tag"], q)
    dbg(s, f"restaurant wait {q['no']} {R['PATIENCE'] * 0.35}")
    s.wait(1.5)
    m0 = money(s)
    served = dbg(s, f"restaurant serve {q['no']}")
    # peeled with no slip (1), grilled burnt then right (the two sides' average)
    avg = (1 + (R["GRILL_SCORE"]["burnt"] + R["GRILL_SCORE"]["right"]) / 2) / 2
    want = 1 if avg < R["STARS"][0] else 2 if avg < R["STARS"][1] else 3
    fish_price = BY_KEY[served["fish"]]["price"] if served and served.get("fish") else 0
    base = round((DISH["grilled"]["base"] + DISH["grilled"]["times"] * fish_price) * R["STAR_PAY"][want - 1])
    check("Grilled Fish, one side burnt, one heart left: stars from the average score, a small tip", served and served["ok"] and served["stars"] == want
          and served["base"] == base and served["tip"] == round(base * R["TIP"] * 1) and money(s) - m0 == served["total"], (served, avg, want, base))
    ok, r = wait_for(s, lambda c: not c["guests"], 60)

    g3 = dbg(s, "restaurant guest soup")
    ok, r = wait_for(s, lambda c: c["guests"] and c["guests"][0]["state"] == "waiting", 60)
    q = r["guests"][0]
    m0 = money(s)
    dbg(s, f"restaurant wait {q['no']} {R['PATIENCE'] + 1}")
    ok, r = wait_for(s, lambda c: c["guests"] and c["guests"][0]["state"] == "leaving", 5, every=0.3)
    check("patience runs out: the customer leaves without paying", ok and money(s) == m0, r["guests"])
    late = dbg(s, f"restaurant serve {q['no']}")
    check("...and can't be served any more (you keep the soup)", late and not late["ok"] and count(F["fish_soup"]) == 1, late)
    ok, r = wait_for(s, lambda c: not c["guests"], 60)

    # a dish you don't have (only the soup is left in the bag)
    dbg(s, "restaurant guest sandwich")
    ok, r = wait_for(s, lambda c: c["guests"] and c["guests"][0]["state"] == "waiting", 60)
    q = r["guests"][0]
    hold(T["masher"])
    no_dish = dbg(s, f"restaurant serve {q['no']}")
    hold(F["fish_soup"])
    wrong = dbg(s, f"restaurant serve {q['no']}")
    check("no dish: nothing happens; another dish in your hand: they say it is the wrong one (you keep it)", no_dish == {"ok": False, "why": "no dish"}
          and wrong == {"ok": False, "why": "wrong dish"} and count(F["fish_soup"]) == 1 and rest(s)["guests"][0]["state"] == "waiting", (no_dish, wrong))

    # by the clock
    dbg(s, "restaurant close")
    dbg(s, "restaurant set FIRST 1")
    dbg(s, "restaurant set EVERY 1,2")
    dbg(s, "restaurant open")
    ok, r = wait_for(s, lambda c: len([q for q in c["guests"] if q["state"] != "leaving"]) >= R["MOST"], 20)
    s.wait(5)
    r = rest(s)
    here = [q for q in r["guests"] if q["state"] != "leaving"]
    check(f"open: customers come by themselves, {R['MOST']} at most, each to their own chair", ok and len(here) == R["MOST"]
          and len({q["seat"] for q in r["guests"]}) == len(r["guests"]), [(q["no"], q["seat"], q["dish"], q["state"]) for q in r["guests"]])
    check("...what they order comes from the dish table", all(q["dish"] in DISH for q in r["guests"]))
    ok, r = wait_for(s, lambda c: all(q["state"] == "waiting" for q in c["guests"]), 60)
    dbg(s, "restaurant set EVERY 600,600")
    dbg(s, "restaurant close")
    s.wait(1)
    r = rest(s)
    check("closing: the customers who are waiting get up and go", not r["open"] and sign_open() is False and all(q["state"] == "leaving" for q in r["guests"]), r["guests"])
    ok, r = wait_for(s, lambda c: not c["guests"], 60)
    check("...all of them", ok, r["guests"])

    # nobody near
    dbg(s, "restaurant open")
    dbg(s, "restaurant guest soup")
    stand_at("board")
    dbg(s, "restaurant set AWAY 3")
    dbg(s, "restaurant set NEAR 0.5")
    ok, r = wait_for(s, lambda c: not c["open"] and not c["guests"], 12)
    check("nobody near the restaurant: it closes by itself and the customers are gone", ok and not s.js(f"ents('{G.CUSTOMER}')"), r)
    dbg(s, f"restaurant set NEAR {R['NEAR']}")
    dbg(s, f"restaurant set AWAY {R['AWAY']}")

    # strays
    ax, ay, az = src["x"] + 0.5, src["y"], src["z"] + 0.5
    s.js(f"spawnAt('{G.CUSTOMER}', {ax}, {ay}, {az})")
    s.js(f"spawnAt('{G.FOOD_MOB}', {ax}, {ay}, {az})")
    s.wait(7)
    check("a customer and a piece of food nobody knows about are taken away", not s.js(f"ents('{G.CUSTOMER}')") and not s.js(f"ents('{G.FOOD_MOB}')"))

    # /reload
    dbg(s, "restaurant set FIRST 600")
    dbg(s, "restaurant open")
    dbg(s, "restaurant guest soup")
    hold("minecraft:cod")
    stand_at("board")
    tap("board")
    before = rest(s)
    s.cmd("reload")
    s.wait(8)
    r = rest(s)
    check("/reload: closed, the kitchen empty, no customers left behind; what was earned is remembered", before["open"] and len(before["guests"]) == 1
          and len(before["stations"]) == 1 and not r["open"] and not r["guests"] and not r["stations"] and r["has"]
          and r["stats"]["served"] == 2 and not s.js(f"ents('{G.CUSTOMER}')") and not s.js(f"ents('{G.FOOD_MOB}')") and sign_open() is False, (before, r))

    # ------------------------------------------------------------------ 8. the log
    errors = s.ocean_errors()
    check("no content-log errors from our packs", not errors, errors[:8])

bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s")
for n in bad:
    print("  FAILED:", n)
sys.exit(1 if bad else 0)
