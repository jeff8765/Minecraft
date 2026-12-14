"""Fishing Shack tests: hired workers (OceanAddon/behavior_pack/scripts/workers.js, tools/ocean/workers_gen.py).

A throw-away flat world with the Beta APIs experiment, GameTest simulated players, a test sea (ocean_bds.sea()) and
the shack built on it with /scriptevent ocean:shack at ... The flat world has no ocean biome, so the tests say
"this is the sea" (ocean:debug force sea), like the core tests. Menus can't be pressed by a simulated player:
every menu button has a debug command (/scriptevent ocean:debug workers ...) that runs the same code.

Usage: python tools/test_ocean_workers.py [server-folder] [port]
A full run takes about 5 minutes.

    1  hiring: a new worker needs a Fishing Kit (bought for HIRE.kit, used up by hiring); the price goes up by
       HIRE.more_each per worker; HIRE.most limits the crew; no money, no worker; every worker has a different name, a look and a name tag; tapping one reaches the menu
    2  workers walk to their own fishing spots, face the sea and stay there; every spot is free to stand on; a spot
       with something built on it moves to a free square with open water in front (and back when freed)
    3  catching (sped up): the crew count + "Workers" score go up, the catch is in the Crew Barrel, it is a sea fish;
       the Better Rod gives luck; the Lighthouse makes catches 1.5x as often (the time between and a measured rate)
    4  a full Crew Barrel: the catch is sold into the money jar at the Fish Crate price
    5  "Come with me": follows the player over the shore; hops into the player's Old Boat; fishes from the boat
       (ctx.boat); gets out when the player does; "Go back to fishing" walks them back to their spot
    6  can't be hurt; a worker that disappears turns up at the shack again; letting one go makes room for a new one
    7  /reload: the crew is still there, still on their spots, still catching
    8  no content-log errors from our packs
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.upgrades import HIRE, MARKET  # noqa: E402
from ocean.catches import CATCHES  # noqa: E402
from ocean.shack import SPOTS  # noqa: E402
from ocean import workers_gen as G  # noqa: E402

args = sys.argv[1:]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
BY_KEY = {r["key"]: r for r in CATCHES}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def dbg(s, cmd, player="Tester"):
    for line in s.script("ocean:debug", f"{cmd} {player}", timeout=20):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def crew(s):
    return s.dump()["workers"]


def money(s):
    return s.dump()["state"]["money"]


def near(a, b, d):
    return math.hypot(a[0] - b[0], a[2] - b[2]) <= d


def at_spot(w, spots):
    sp = spots[w["spot"]]
    return w["at"] and near(w["at"], (sp["x"], sp["y"], sp["z"]), 0.35) and abs(w["at"][1] - sp["y"]) < 0.3


def yaw_ok(w, spots):
    d = ((w["yaw"] - spots[w["spot"]]["yaw"]) % 360 + 540) % 360 - 180
    return abs(d) < 10


t_start = time.time()
with OceanServer(server=SERVER, port=PORT) as s:
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("gamerule domobspawning false")
    x, y, z = s.sea()                                   # shore x 40..51 (stand at y -48), sea x 52..87, top y -50
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(5)
    built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
    s.wait(2)
    d = s.dump()
    site = d["shack"]["site"]
    check("setup: the shack is built on the test sea", site and site.get("built"), built)
    dbg(s, "force sea")                                 # (it answers with a "= " line: read it, so the next s.js is not confused)
    s.cmd("scriptevent ocean:money 1000 Tester")
    sp = d["shack"]["spots"]
    arrive = sp["arrive"]
    s.js(f"(P.Tester.teleport({{x:{arrive['x']}, y:{arrive['y']}, z:{arrive['z']}}}), 1)")
    s.wait(1)

    # ------------------------------------------------------------------ 1. hiring
    w = crew(s)
    check("no workers at the start, no Fishing Kit; the crew can be HIRE.most", w["list"] == [] and w["kits"] == 0 and w["most"] == HIRE["most"],
          (w["list"], w["kits"], w["most"]))
    m0 = money(s)
    h = dbg(s, "workers hire")
    check("without a Fishing Kit nobody is hired (money kept)", h and not h["ok"] and "Fishing Kit" in h["why"] and money(s) == m0
          and crew(s)["list"] == [], h)
    k = dbg(s, "workers kit")
    check("a Fishing Kit costs HIRE.kit and lands in your bag", k and k["ok"] and k["kits"] == 1 and money(s) == m0 - HIRE["kit"]
          and crew(s)["kits"] == 1, (k, m0, money(s)))
    m0 = money(s)
    h = dbg(s, "workers hire")
    check("hiring the first worker costs HIRE.price and uses up the kit", h and h["ok"] and h["cost"] == HIRE["price"]
          and money(s) == m0 - HIRE["price"] and crew(s)["kits"] == 0, (h, m0, money(s)))
    m0 = money(s)
    h = dbg(s, "workers hire")
    check("a second worker is refused: the kit is used up (money kept)", h and not h["ok"] and "Fishing Kit" in h["why"] and money(s) == m0, h)
    for _ in range(3):
        dbg(s, "workers kit")
    check("kits can be bought ahead: 3 in the bag", crew(s)["kits"] == 3, crew(s)["kits"])
    h2, h3, h4 = dbg(s, "workers hire"), dbg(s, "workers hire"), dbg(s, "workers hire")
    check("the 2nd, 3rd and 4th worker cost 1, 2 and 3 more_each more; no beds needed",
          all(x and x["ok"] and x["cost"] == HIRE["price"] + (i + 1) * HIRE["more_each"] for i, x in enumerate((h2, h3, h4)))
          and crew(s)["kits"] == 0, (h2, h3, h4))
    for _ in range(3):
        dbg(s, "workers kit")
    s.cmd("scriptevent ocean:money -100000 Tester")
    k = dbg(s, "workers kit")
    check("no Sand Dollars, no Fishing Kit", k and not k["ok"] and "Sand Dollars" in k["why"] and crew(s)["kits"] == 3, k)
    h = dbg(s, "workers hire")
    check("no Sand Dollars, no worker (the kit is kept)", h and not h["ok"] and "Sand Dollars" in h["why"] and len(crew(s)["list"]) == 4
          and crew(s)["kits"] == 3, h)
    s.cmd("scriptevent ocean:money 1000 Tester")
    m0 = money(s)
    h5, h6, h7 = dbg(s, "workers hire"), dbg(s, "workers hire"), dbg(s, "workers hire")
    paid = m0 - money(s)
    check("a 7th worker is refused: a full crew (kit and money kept)", h5["ok"] and h6["ok"] and not h7["ok"] and "full crew" in h7["why"]
          and crew(s)["kits"] == 1, (h7, crew(s)["kits"]))
    check("...the 5th and 6th cost 4 and 5 more_each more", paid == 2 * HIRE["price"] + 9 * HIRE["more_each"], paid)
    w = crew(s)
    names = [r["name"] for r in w["list"]]
    check("every worker has a different name from the table", len(set(names)) == 6 and all(n in dict(G.NAMES) for n in names), names)
    check("...the look that goes with the name, on the mob too",
          all(r["look"] == dict(G.NAMES)[r["name"]] and r["lookProp"] == r["look"] for r in w["list"]),
          [(r["name"], r["look"], r["lookProp"]) for r in w["list"]])
    check("...and a name tag", all(r["tag"] == r["name"] for r in w["list"]), [r["tag"] for r in w["list"]])
    check("...each its own fishing spot", sorted(r["spot"] for r in w["list"]) == list(range(6)), [r["spot"] for r in w["list"]])
    check("...tamed to the player who hired them", all(r["owner"] == "Tester" for r in w["list"]), [r["owner"] for r in w["list"]])

    # ------------------------------------------------------------------ 2. walking to the dock
    s.wait(14)
    w = crew(s)
    spots = w["spots"]
    for r in w["list"]:
        print("   ", r["name"], "spot", r["spot"], spots[r["spot"]], "at", r["at"], "yaw", r["yaw"], "mode", r["mode"], "walking", r["walking"])
    check("all six walked to their spots", all(at_spot(r, spots) and not r["walking"] for r in w["list"]),
          [(r["name"], r["at"]) for r in w["list"] if not at_spot(r, spots)])
    check("...and look out to sea", all(yaw_ok(r, spots) for r in w["list"]), [(r["yaw"], spots[r["spot"]]["yaw"]) for r in w["list"]])
    check("...fishing (ocean:mode 1)", all(r["mode"] in (1, 2) for r in w["list"]), [r["mode"] for r in w["list"]])
    moved = [i for i, sp_ in enumerate(spots) if sp_.get("moved")]
    check("the shack plan's fishing spots are all free (none had to move)", moved == [], moved)
    feet = [s.js(f"block({math.floor(sp_['x'])}, {sp_['y']}, {math.floor(sp_['z'])})") for sp_ in spots]
    floor = [s.js(f"block({math.floor(sp_['x'])}, {sp_['y'] - 1}, {math.floor(sp_['z'])})") for sp_ in spots]
    check("every spot is free to stand on (air on planks)", all(f == "minecraft:air" for f in feet) and all("planks" in f for f in floor),
          list(zip(feet, floor)))
    # the safety net: a spot with something on it (a player built there) moves next door, with open water in front
    last = len(spots) - 1                 # nobody's spot (6 workers, more spots)
    bx_, bz_ = math.floor(spots[last]["x"]), math.floor(spots[last]["z"])
    s.cmd(f"setblock {bx_} {spots[last]['y']} {bz_} spruce_fence")
    blocked = dbg(s, "workers spots")[last]
    s.cmd(f"setblock {bx_} {spots[last]['y']} {bz_} air")
    freed = dbg(s, "workers spots")[last]
    nx, nz = math.floor(blocked["x"]), math.floor(blocked["z"])
    ahead = [s.js(f"block({nx + dx * i}, {blocked['y'] - dy}, {nz + dz * i})") for i in (1, 2) for dy in (1, 2)
             for dx, dz in [(round(-math.sin(math.radians(blocked["yaw"]))), round(math.cos(math.radians(blocked["yaw"]))))]]
    check("a spot with something on it moves to a free square next to it", blocked.get("moved") and (nx, nz) != (bx_, bz_)
          and abs(nx - bx_) + abs(nz - bz_) <= 2 and s.js(f"block({nx}, {blocked['y']}, {nz})") == "minecraft:air"
          and (nx, nz) not in [(math.floor(q["x"]), math.floor(q["z"])) for q in spots], (spots[last], blocked))
    check("...facing open water", any("water" in a for a in ahead), (blocked["yaw"], ahead))
    check("...and back to its own square when that is free again", not freed.get("moved") and (math.floor(freed["x"]), math.floor(freed["z"])) == (bx_, bz_),
          freed)
    before = {r["wid"]: r["at"] for r in w["list"]}
    s.wait(20)
    w = crew(s)
    check("they stay on their spots", all(r["at"] and near(r["at"], before[r["wid"]], 0.1) for r in w["list"]),
          [(r["name"], before[r["wid"]], r["at"]) for r in w["list"]])

    # tapping a worker reaches the menu (a simulated player can't see it, so the test reads what the script noted)
    first = w["list"][0]                  # spot 0 is on the dock's side (local -2, 1, 19); stand on the dock next to it
    s.js(f"(P.Tester.teleport({{x:{site['x'] + 18.5}, y:{site['y'] + 1}, z:{site['z'] + 0.5}}}), 1)")
    s.wait(1)
    tapped = s.js(f"P.Tester.interactWithEntity(E('{first['eid']}'))")
    s.wait(1)
    lm = crew(s)["lastMenu"]
    check("tapping a worker opens their menu", lm and lm["wid"] == first["wid"], (tapped, lm))

    # ------------------------------------------------------------------ 3. catching
    d = s.dump()
    bar = d["shack"]["site"]
    # the Crew Barrel: the shack's spot "crew_barrel"; the shack faces east (3): local (x, z) -> world (+z, -x)
    lx, ly, lz = SPOTS["crew_barrel"]
    cb = (bar["x"] + lz, bar["y"] + ly, bar["z"] - lx)
    check("the Crew Barrel is a barrel", s.js(f"block({cb[0]}, {cb[1]}, {cb[2]})") == "minecraft:barrel", cb)
    s.js(f"clearCont({cb[0]}, {cb[1]}, {cb[2]})")
    crew0 = d["state"].get("crew", 0)
    caught0 = {r["wid"]: r["caught"] for r in d["workers"]["list"]}
    dbg(s, "workers set CATCH_EVERY 3")
    s.wait(25)
    dbg(s, "workers set CATCH_EVERY 600")
    s.wait(5)   # (catches already due in the next ~4 s still land: let them, then count)
    d = s.dump()
    crew1 = d["state"]["crew"]
    got = crew1 - crew0
    inside = s.js(f"cont({cb[0]}, {cb[1]}, {cb[2]})")
    in_barrel = sum(n for _, n in inside)
    print("   crew caught", got, "barrel:", inside)
    check("over (sped-up) time the crew catches fish (about 6 x 25 s / 3 s)", 25 <= got <= 80, got)
    check("...every worker caught some", all(r["caught"] > caught0[r["wid"]] for r in d["workers"]["list"]),
          [(r["name"], r["caught"]) for r in d["workers"]["list"]])
    check("...the catches are in the Crew Barrel", in_barrel == got, (in_barrel, got))
    items = {it for it, _ in inside}
    keys = {next((r["key"] for r in CATCHES if r.get("item", f"ocean:{r['key']}") == it), it) for it in items}
    check("...sea fish a rod catches here (rod; sea/deep only)",
          all("rod" in BY_KEY[k]["how"] and set(BY_KEY[k]["where"]) <= {"sea", "deep"} for k in keys), keys)
    score = s.js("mc.world.scoreboard.getObjective('ocean_caught').getScore('\\u00a77Workers')")
    check("...the crew count is on the scoreboard (Workers)", score == crew1, (score, crew1))
    check("...each worker's own count adds up", sum(r["caught"] for r in d["workers"]["list"]) == crew1, crew1)
    luck0 = {e["luck"] for e in d["workers"]["log"]}
    check("no Better Rod: luck 0", luck0 == {0}, luck0)
    dbg(s, "uplevel rod 2")
    f = dbg(s, "workers fish 0 3")
    check("Better Rod 2: the workers fish with luck 2", f and all(e["luck"] == 2 for e in f), f)
    i0 = crew(s)["interval"]
    dbg(s, "uplevel lighthouse 1")
    i1 = crew(s)["interval"]
    check("the Lighthouse: time between catches / 1.5", i0 == 600 * 20 and abs(i1 - i0 / 1.5) <= 1, (i0, i1))
    # measured: 30 s with and without the Lighthouse
    rates = []
    for lh in (0, 1):
        dbg(s, f"uplevel lighthouse {lh}")
        dbg(s, "workers set CATCH_EVERY 4")
        c0 = s.dump()["state"]["crew"]
        s.wait(40)
        dbg(s, "workers set CATCH_EVERY 600")
        rates.append(s.dump()["state"]["crew"] - c0)
    print("   catches in 40 s without / with the Lighthouse:", rates)
    check("...measured: the Lighthouse crew catches about 1.5x as many", 1.2 <= rates[1] / max(1, rates[0]) <= 1.9, rates)
    s.wait(8)   # catches already timed at the fast pace (every 4 s) still land: let them, before the barrel test counts money
    s.js(f"clearCont({cb[0]}, {cb[1]}, {cb[2]})")

    # ------------------------------------------------------------------ 4. a full Crew Barrel
    s.js(f"fillCont({cb[0]}, {cb[1]}, {cb[2]}, 'minecraft:dirt')")
    m0 = money(s)
    market = s.dump()["state"]["upgrades"].get("market", 0)
    f = dbg(s, "workers fish 1 6")
    m1 = money(s)
    print("   full barrel:", f)
    check("a full barrel: every catch is sold", f and all(e["where"] == "sold" for e in f), f)
    check("...at the Fish Crate price", all(e["paid"] == round(BY_KEY[e["key"]]["price"] * MARKET[market]) for e in f), f)
    check("...into the money jar", m1 - m0 == sum(e["paid"] for e in f), (m1 - m0, sum(e["paid"] for e in f)))
    check("...and the barrel still holds only its dirt", s.js(f"cont({cb[0]}, {cb[1]}, {cb[2]})") == [["minecraft:dirt", 64]] * 27)
    s.js(f"clearCont({cb[0]}, {cb[1]}, {cb[2]})")

    # ------------------------------------------------------------------ 5. "Come with me", the Old Boat, "Go back to fishing"
    w = crew(s)
    me = w["list"][0]
    r = dbg(s, f"workers follow {me['wid']}")
    s.wait(1)
    me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
    check("'Come with me': the worker follows the player", r == "following" and me["mode"] == 3 and me["owner"] == "Tester" and me["leader"],
          (r, me["mode"], me["owner"]))
    shore = (x - 4 + 0.5, y, z + 0.5)
    s.js(f"(P.Tester.teleport({{x:{shore[0]}, y:{shore[1]}, z:{shore[2]}}}), 1)")
    s.wait(10)
    me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
    tp = s.js("v3(P.Tester.location)")
    check("...across the bridge to the shore", me["at"] and near(me["at"], tp, 4.5), (me["at"], tp))
    far = (x - 6 + 0.5, y, 44.5)
    s.js(f"(P.Tester.teleport({{x:{far[0]}, y:{far[1]}, z:{far[2]}}}), 1)")
    s.wait(10)
    me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
    tp = s.js("v3(P.Tester.location)")
    check("...and along the beach", me["at"] and near(me["at"], tp, 4.5), (me["at"], tp))
    others = [q for q in crew(s)["list"] if q["wid"] != me["wid"]]
    check("...the others stay at work", all(at_spot(q, spots) for q in others), [(q["name"], q["at"]) for q in others if not at_spot(q, spots)])

    boat_ok = s.js("mc.EntityTypes.get('ocean:old_boat') !== undefined")
    if not boat_ok:
        check("the Old Boat entity exists (needed for the boat tests)", False, "ocean:old_boat is not in the game yet")
    else:
        bid = s.js(f"ow.spawnEntity('ocean:old_boat', {{x: {x + 4.5}, y: -49.2, z: 44.5}}).id")
        s.wait(2)
        s.js(f"(P.Tester.teleport({{x:{x + 0.5}, y:{y}, z:44.5}}), 1)")
        s.wait(3)
        rode = s.js(f"ride(E('{bid}'), P.Tester)")
        s.wait(3)
        rid = s.js(f"riders(E('{bid}'))")
        me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
        check("in an Old Boat with free seats: the following worker hops in", rode and "Tester" in rid and "ocean:worker" in rid and me["boat"] == bid,
              (rode, rid, me["boat"]))
        others = [q for q in crew(s)["list"] if q["wid"] != me["wid"]]
        check("...the working ones don't", all(not q["boat"] for q in others))
        # row out a little and fish from the boat
        s.js(f"(E('{bid}').teleport({{x: {x + 12.5}, y: -49.2, z: 44.5}}), 1)")
        dbg(s, "workers set CATCH_EVERY 2")
        s.wait(10)
        dbg(s, "workers set CATCH_EVERY 600")
        d = crew(s)
        mine = [e for e in d["log"] if e["wid"] == me["wid"] and e["tick"]]
        boat_catches = [e for e in mine if e["boat"]]
        print("   from the boat:", boat_catches[-6:])
        check("...and fishes from the boat (catches with ctx.boat)", len(boat_catches) >= 2, len(boat_catches))
        check("...into the Crew Barrel", all(e["where"] in ("barrel", "pending") for e in boat_catches), boat_catches[-3:])
        me = next(q for q in d["list"] if q["wid"] == me["wid"])
        check("...in the fishing pose (mode 1/2) while sitting in the boat", me["mode"] in (1, 2), me["mode"])
        f = dbg(s, f"workers fish {me['wid']} 300")
        boat_only = sorted({e["key"] for e in f if "boat" in BY_KEY[e["key"]]["where"]})
        print("   300 boat catches, boat-only kinds:", boat_only)
        check("...boat-only creatures can bite there", boat_only or not any("boat" in r["where"] and "rod" in r["how"]
                                                                            and set(r["where"]) <= {"sea", "deep", "boat"} for r in CATCHES),
              boat_only)
        # the player gets out: so does the worker
        s.js(f"(E('{bid}').getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")
        s.js(f"(P.Tester.teleport({{x:{x - 2 + 0.5}, y:{y}, z:44.5}}), 1)")
        s.wait(4)
        me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
        tp = s.js("v3(P.Tester.location)")
        check("when the player gets out, the worker gets out and follows", not me["boat"] and me["at"] and near(me["at"], tp, 5),
              (me["boat"], me["at"], tp))
        s.js(f"(E('{bid}').remove(), 1)")

    r = dbg(s, f"workers work {me['wid']}")
    for _ in range(15):               # (about 33 blocks from the beach: 12 s on a quiet machine, longer on a busy one)
        s.wait(2)
        me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
        if at_spot(me, spots) and me["mode"] in (1, 2):
            break
    check("'Go back to fishing': back on their spot, fishing", r == "walking" and at_spot(me, spots) and me["mode"] in (1, 2) and me["mode"] != 3,
          (r, me["at"], spots[me["spot"]], me["mode"]))

    # ------------------------------------------------------------------ 6. can't be hurt; missing; letting go
    w = crew(s)
    me = w["list"][1]
    s.js(f"(P.Tester.teleport({{x:{me['at'][0]}, y:{me['at'][1]}, z:{me['at'][2] + 1.2}}}), 1)")
    s.wait(1)
    hurt = s.js(f"hurt('{me['eid']}', P.Tester)")
    s.wait(1)
    me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
    check("a worker can't be hurt (hits, fall, fire, lava, magic...)", hurt[0] == hurt[1] == 20 and hurt[2] and me["health"] == 20 and me["at"],
          hurt)
    check("...and isn't knocked off their spot", at_spot(me, spots), me["at"])
    dbg(s, "workers set COMEBACK 4")
    old = me["eid"]
    s.js(f"(E('{old}').remove(), 1)")
    s.wait(9)
    me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
    check("a worker that disappears turns up at the shack again", me["eid"] != old and me["at"] and me["tag"] == me["name"], (old, me["eid"], me["at"]))
    s.wait(12)
    me = next(q for q in crew(s)["list"] if q["wid"] == me["wid"])
    check("...and walks back to their spot", at_spot(me, spots), (me["at"], spots[me["spot"]]))
    n_mobs = len(s.js("wk()"))
    check("...no extra copies of anyone", n_mobs == 6, n_mobs)
    gone = w["list"][5]
    r = dbg(s, f"workers fire {gone['wid']}")
    s.wait(1)
    w = crew(s)
    check("'Let them go home': the worker leaves", r is True and len(w["list"]) == 5 and gone["eid"] not in [m[0] for m in s.js("wk()")],
          (r, len(w["list"])))
    m0 = money(s)
    h = dbg(s, "workers hire")
    check("...which makes room: hiring again works with the spare kit (and costs price + 5 more_each)", h and h["ok"] and h["cost"] == HIRE["price"] + 5 * HIRE["more_each"]
          and money(s) == m0 - h["cost"], h)
    check("...and the new worker takes the free fishing spot", h and h["spot"] == gone["spot"], (h, gone["spot"]))
    s.wait(12)

    # ------------------------------------------------------------------ 7. /reload
    before = {r["wid"]: (r["eid"], r["name"]) for r in crew(s)["list"]}
    crew0 = s.dump()["state"]["crew"]
    s.cmd("reload")
    s.wait(8)
    s.js("refind()")
    d = s.dump()
    after = {r["wid"]: (r["eid"], r["name"]) for r in d["workers"]["list"]}
    check("after /reload the crew is still there (same workers, same mobs)", after == before and all(r["at"] for r in d["workers"]["list"]),
          (before, after))
    dbg(s, "workers set CATCH_EVERY 3")
    s.wait(15)
    d = s.dump()
    check("...still on their spots", all(at_spot(r, d["workers"]["spots"]) for r in d["workers"]["list"]),
          [(r["name"], r["at"]) for r in d["workers"]["list"] if not at_spot(r, d["workers"]["spots"])])
    check("...and still catching", d["state"]["crew"] > crew0, (crew0, d["state"]["crew"]))
    dbg(s, "workers set CATCH_EVERY 600")

    errs = s.ocean_errors()
    check("no content-log errors from our packs", not errs, errs[:8])

print()
fails = [n for n, ok in results if not ok]
print(f"{len(results) - len(fails)}/{len(results)} passed  ({time.time() - t_start:.0f} s)")
for n in fails:
    print("  FAILED:", n)
sys.exit(1 if fails else 0)
