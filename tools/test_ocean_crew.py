"""Fishing Shack tests: the workers' tools (fishing rod, Harpoon, Crab Trap) and the Crew Boat
(OceanAddon/behavior_pack/scripts/workers.js, tools/ocean/workers_gen.py TOOLS and CREW_BOAT).

Same world as tools/test_ocean_workers.py (flat world, a test sea, the shack built on it, simulated players), with a
bigger sea so the Crew Boat has room to row out. Menu buttons are pressed through the debug commands
(/scriptevent ocean:debug workers tool|place|follow|work ...), which run the same code.

Usage: python tools/test_ocean_crew.py [server-folder] [port]
A full run takes about 6 minutes.

    1  tools: a new worker has the rod; the Harpoon and the Crab Trap need their Shack Desk upgrade; the tool shows
       on the mob (ocean:tool); harpoon and trap workers wait longer between catches (TOOLS pace); each tool only
       brings up creatures of its own kind; a harpoon is thrown; a sea creature swimming close by is speared (a
       named one is left alone)
    2  the Crew Boat: needs its upgrade; it is tied up at the mooring; players can't get in; workers sent out walk
       to the dock's end and step in; it rows out to deep water at CREW_BOAT speed and stops; they fish facing the
       water, with boat-only creatures; it comes back for a new worker and to let one off; "Come with me" gets a
       worker out at once; a blocked way out makes the trip shorter
    3  a lost boat is tied up again and the crew gets back in; a second Crew Boat is taken away; /reload keeps
       the boat, who is in it, and everyone's tool
    4  no content-log errors from our packs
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
from ocean.shack import SPOTS  # noqa: E402
from ocean import workers_gen as G  # noqa: E402
from ocean.dive_gen import SWIMMERS  # noqa: E402

args = sys.argv[1:]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
BY_KEY = {r["key"]: r for r in CATCHES}
UP = {u["key"]: u for u in UPGRADES}
TOOL = {t["key"]: t for t in G.TOOLS}
BOAT = G.CREW_BOAT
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


def crew(s):
    return s.dump()["workers"]


def money(s):
    return s.dump()["state"]["money"]


def flat(a, b):
    return math.hypot(a[0] - b[0], a[-1] - b[-1])


def xz(p):
    return (p["x"], p["z"])


def worker(s, wid):
    return next(q for q in crew(s)["list"] if q["wid"] == wid)


def wait_for(s, test, seconds, every=1.0):
    """Poll crew(s) until test(crew) is true. -> (ok, the last crew dump, seconds waited)"""
    t0 = time.time()
    w = crew(s)
    while not test(w):
        if time.time() - t0 > seconds:
            return False, w, time.time() - t0
        s.wait(every)
        w = crew(s)
    return True, w, time.time() - t0


def hows(entries):
    return sorted({e["key"] for e in entries})


t_start = time.time()
with OceanServer(server=SERVER, port=PORT) as s:
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("gamerule domobspawning false")
    x, y, z = s.sea(size=80)                            # sea x 52..119, z 40..119, top y -50, 10 deep
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(5)
    built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
    s.wait(2)
    d = s.dump()
    site = d["shack"]["site"]
    check("setup: the shack is built on the test sea", site and site.get("built"), built)
    dbg(s, "force sea")
    s.cmd("scriptevent ocean:money 3000 Tester")
    sp = d["shack"]["spots"]
    arrive = sp["arrive"]
    s.js(f"(P.Tester.teleport({{x:{arrive['x']}, y:{arrive['y']}, z:{arrive['z']}}}), 1)")
    s.wait(1)
    dbg(s, "workers set CATCH_EVERY 600")               # (no catches by the clock unless a test asks for them)
    for _ in range(4):
        dbg(s, "workers kit")
        dbg(s, "workers hire")
    w = crew(s)
    wids = [r["wid"] for r in w["list"]]
    check("setup: four workers hired", len(wids) == 4, w["list"])
    ok, w, _ = wait_for(s, lambda c: all(not r["walking"] and r["mode"] == 1 for r in c["list"]), 40)
    check("setup: they walk to their spots and fish", ok, [(r["name"], r["mode"], r["walking"]) for r in w["list"]])
    # the Crew Barrel (the shack faces east (3): local (x, z) -> world (+z, -x))
    lx, ly, lz = SPOTS["crew_barrel"]
    barrel = (site["x"] + lz, site["y"] + ly, site["z"] - lx)

    def empty_barrel():
        s.js(f"clearCont({barrel[0]}, {barrel[1]}, {barrel[2]})")

    # ------------------------------------------------------------------ 1. tools
    check("a new worker fishes with the rod, at the dock", all(r["tool"] == "rod" and r["place"] == "dock" and r["toolProp"] == 0
                                                             for r in w["list"]), [(r["tool"], r["place"], r["toolProp"]) for r in w["list"]])
    a = dbg(s, f"workers tool {wids[1]} harpoon")
    b = dbg(s, f"workers tool {wids[2]} trap")
    check("no Harpoon upgrade: no harpoon worker (the answer names the upgrade)", a and not a["ok"] and "Harpoon" in a["why"]
          and worker(s, wids[1])["tool"] == "rod", a)
    check("no Crab Traps upgrade: no crab trap worker", b and not b["ok"] and "Crab Traps" in b["why"] and worker(s, wids[2])["tool"] == "rod", b)
    dbg(s, "uplevel harpoon 1")
    dbg(s, "uplevel traps 1")
    a = dbg(s, f"workers tool {wids[1]} harpoon")
    b = dbg(s, f"workers tool {wids[2]} trap")
    s.wait(2)
    w = crew(s)
    by = {r["wid"]: r for r in w["list"]}
    check("with the upgrades: the harpoon and the crab trap are handed out", a["ok"] and b["ok"] and by[wids[1]]["tool"] == "harpoon"
          and by[wids[2]]["tool"] == "trap", (a, b))
    check("...the tool shows on the mob (ocean:tool)", by[wids[1]]["toolProp"] == TOOL["harpoon"]["id"]
          and by[wids[2]]["toolProp"] == TOOL["trap"]["id"] and by[wids[0]]["toolProp"] == 0,
          [(r["tool"], r["toolProp"]) for r in w["list"]])
    check("...and in what they are doing", by[wids[1]]["status"] == "harpooning at the dock" and by[wids[2]]["status"] == "crab trapping at the dock"
          and by[wids[0]]["status"] == "fishing at the dock", [r["status"] for r in w["list"]])
    iv = w["intervals"]
    check("harpoon and trap workers wait `pace` times longer between catches",
          iv["rod"] == 600 * 20 and iv["harpoon"] == round(iv["rod"] * TOOL["harpoon"]["pace"]) and iv["trap"] == round(iv["rod"] * TOOL["trap"]["pace"]), iv)
    c = dbg(s, f"workers tool {wids[1]} spoon")
    check("a tool that does not exist is refused", c and not c["ok"], c)

    f_rod = dbg(s, f"workers fish {wids[0]} 200")
    f_spear = dbg(s, f"workers fish {wids[1]} 200")
    f_trap = dbg(s, f"workers fish {wids[2]} 200")
    print("   rod:", hows(f_rod), "\n   harpoon:", hows(f_spear), "\n   trap:", hows(f_trap))
    here = {"sea", "deep"}                              # the test sea by day, from the dock (10 blocks deep)

    def all_of(entries, how):
        return entries and all(how in BY_KEY[e["key"]]["how"] and set(BY_KEY[e["key"]]["where"]) <= here for e in entries)
    check("the rod worker brings up rod catches", all_of(f_rod, "rod") and all(e["tool"] == "rod" for e in f_rod), hows(f_rod))
    check("the harpoon worker brings up creatures the harpoon catches", all_of(f_spear, "harpoon") and all(e["tool"] == "harpoon" for e in f_spear),
          hows(f_spear))
    check("...several kinds of them", len(hows(f_spear)) >= 3, hows(f_spear))
    check("...and throws a harpoon each time", all(e["bolt"] for e in f_spear) and not any(e["bolt"] for e in f_rod))
    check("the crab trap worker brings up crab trap catches", all_of(f_trap, "trap") and all(e["tool"] == "trap" for e in f_trap), hows(f_trap))
    check("...crabs among them, and deep-water ones (the sea at the dock is deep)", "crab" in hows(f_trap)
          and any("deep" in BY_KEY[k]["where"] for k in hows(f_trap)), hows(f_trap))
    check("no boat: nothing that only bites from a boat", not any("boat" in BY_KEY[e["key"]]["where"] for e in f_rod + f_spear + f_trap))
    s.wait(2)
    bolts = s.js("ow.getEntities({type:'ocean:harpoon_bolt'}).length")
    check("the thrown harpoons are gone again", bolts == 0, bolts)
    empty_barrel()

    # a sea creature swimming close by is speared
    me = worker(s, wids[1])
    spots = crew(s)["spots"]
    stand = spots[me["spot"]]
    rad = math.radians(stand["yaw"])
    wx, wz = stand["x"] - math.sin(rad) * 3, stand["z"] + math.cos(rad) * 3
    swimmer = "yellowfin_tuna" if "yellowfin_tuna" in SWIMMERS else next(iter(SWIMMERS))
    sid = s.js(f"ow.spawnEntity('ocean:{swimmer}', {{x:{wx}, y:-53, z:{wz}}}).id")
    f = dbg(s, f"workers fish {wids[1]} 1")
    check("a sea creature swimming close by is speared", f and f[0]["speared"] == f"ocean:{swimmer}" and f[0]["key"] == swimmer, f)
    s.wait(1.5)
    check("...and it is gone from the sea", s.js(f"!!E('{sid}')") is False)
    pet = s.js(f"(S.pet = ow.spawnEntity('ocean:{swimmer}', {{x:{wx}, y:-53, z:{wz}}}), S.pet.nameTag = 'Bubbles', S.pet.id)")
    f = dbg(s, f"workers fish {wids[1]} 3")
    s.wait(1.5)
    check("a named sea creature (somebody's pet) is left alone", all(e["speared"] is None for e in f) and s.js(f"!!E('{pet}')") is True, f)
    s.js("(S.pet.remove(), 1)")

    # ------------------------------------------------------------------ 2. the Crew Boat
    w = crew(s)
    check("no Crew Boat upgrade: no boat", w["crewBoat"]["have"] is False and w["crewBoat"]["id"] is None
          and s.js(f"ow.getEntities({{type:'{BOAT['id']}'}}).length") == 0, w["crewBoat"])
    a = dbg(s, f"workers place {wids[0]} boat")
    check("...and nobody can be sent out in it (the answer names the upgrade)", a and not a["ok"] and "Crew Boat" in a["why"]
          and worker(s, wids[0])["place"] == "dock", a)
    m0 = money(s)
    said = dbg(s, f"buy {BOAT['upgrade']}")
    check("the Crew Boat upgrade is bought at its price", said is None and m0 - money(s) == UP[BOAT["upgrade"]]["prices"][0], (said, m0 - money(s)))
    ok, w, took = wait_for(s, lambda c: c["crewBoat"]["id"] and c["crewBoat"]["state"] == "moored", 8)
    cb = w["crewBoat"]
    plan = cb["plan"]
    # its mooring in the world: the shack faces east (3): local (x, z) -> world (+z, -x)
    want = (site["x"] + BOAT["moor"][1] + 0.5, site["z"] - BOAT["moor"][0] + 0.5)
    check("the boat is tied up at its mooring at once", ok and flat(cb["at"], want) < 0.2 and flat(xz(plan["moor"]), want) < 0.01, (took, cb["at"], want))
    check("...floating on the water, bow out to sea", -50.2 < cb["at"][1] < -48.9 and cb["yaw"] == plan["yaw"] == -90, (cb["at"], cb["yaw"], plan["yaw"]))
    check("...clear of the dock (not in front of a fishing spot)", cb["at"][0] - BOAT["back"] > site["x"] + SPOTS["dock_end"][2] + 1, cb["at"])
    bid = cb["id"]
    sat = s.js(f"E('{bid}').getComponent('minecraft:rideable').addRider(P.Tester)")
    check("a player can't sit in the Crew Boat", sat is False, sat)
    check("the way out: deep water close by, so the fishing ground is BOAT_NEAR blocks out", plan["out"] == 6 and plan["deep"]
          and abs(plan["ground"]["x"] - plan["moor"]["x"] - 6) < 0.01, plan)

    a = dbg(s, f"workers place {wids[0]} boat")
    b = dbg(s, f"workers place {wids[1]} boat")
    check("two workers are sent out on the Crew Boat", a["ok"] and b["ok"], (a, b))
    s.wait(1.5)
    w = crew(s)
    by = {r["wid"]: r for r in w["list"]}
    check("...they walk to the dock's end", all(by[k]["walking"] and by[k]["status"] == "walking to the Crew Boat" for k in wids[:2]),
          [(by[k]["walking"], by[k]["status"]) for k in wids[:2]])
    names = {by[k]["name"] for k in wids[:2]}
    # watch the trip: the states it goes through, how fast it is rowed
    seen, track = [], []
    t0 = time.time()
    while time.time() - t0 < 45:
        c = crew(s)["crewBoat"]
        seen.append(c["state"])
        if c["state"] == "rowing out":
            track.append((time.time(), c["at"][0], c["rowing"]))
        if c["state"] == "fishing":
            break
        s.wait(0.4)
    w = crew(s)
    cb = w["crewBoat"]
    by = {r["wid"]: r for r in w["list"]}
    check("...step in at the dock's end", set(cb["riders"]) == names and all(by[k]["crewBoat"] for k in wids[:2]), (cb["riders"], names))
    check("...and the boat rows out (moored -> rowing out -> fishing)", "moored" in seen and "rowing out" in seen and seen[-1] == "fishing",
          sorted(set(seen), key=seen.index))
    check("...its oars moving on the way (the first look may come before the first stroke)", len(track) > 2 and all(r for _, _, r in track[1:]), track)
    if len(track) >= 2:
        speed = (track[-1][1] - track[0][1]) / max(0.01, track[-1][0] - track[0][0])
        check("...at about CREW_BOAT speed", 0.6 * BOAT["speed"] <= speed <= 1.5 * BOAT["speed"], round(speed, 2))
    check("it stops at the fishing ground, bow out to sea, oars still", flat(cb["at"], xz(plan["ground"])) < 0.2 and cb["yaw"] == plan["yaw"]
          and cb["rowing"] is False and cb["fishing"], cb)
    s.wait(2)
    w = crew(s)
    by = {r["wid"]: r for r in w["list"]}
    yaws = sorted(by[k]["yaw"] for k in wids[:2])
    check("out there the workers fish (the fishing pose, sitting in the boat)", all(by[k]["mode"] in (1, 2) and by[k]["crewBoat"] for k in wids[:2]),
          [(by[k]["mode"], by[k]["crewBoat"]) for k in wids[:2]])
    check("...each looking out over the water on their own side", abs(abs(yaws[0] - yaws[1]) - 180) < 6
          and all(abs(abs(((v - plan["yaw"]) % 360 + 540) % 360 - 180) - 90) < 6 for v in yaws), yaws)
    check("...and what they are doing says so", by[wids[0]]["status"] == "fishing from the Crew Boat"
          and by[wids[1]]["status"] == "harpooning from the Crew Boat", [by[k]["status"] for k in wids[:2]])
    check("the others stay at the dock", all(not by[k]["crewBoat"] and by[k]["mode"] in (1, 2) for k in wids[2:]),
          [(by[k]["crewBoat"], by[k]["mode"]) for k in wids[2:]])
    # catches by the clock
    empty_barrel()
    dbg(s, "workers set CATCH_EVERY 2")
    s.wait(12)
    dbg(s, "workers set CATCH_EVERY 600")
    s.wait(4)
    log = crew(s)["log"]
    mine = [e for e in log if e["wid"] in wids[:2]]
    check("they catch from the Crew Boat (boat catches, by the clock)", len(mine) >= 3 and all(e["crew"] and e["boat"] for e in mine), mine[-4:])
    check("...into the Crew Barrel", all(e["where"] in ("barrel", "pending") for e in mine), mine[-4:])
    f_rod = dbg(s, f"workers fish {wids[0]} 300")
    f_spear = dbg(s, f"workers fish {wids[1]} 300")
    out_there = {"sea", "deep", "boat"}
    boat_rod = sorted({e["key"] for e in f_rod if "boat" in BY_KEY[e["key"]]["where"]})
    boat_spear = sorted({e["key"] for e in f_spear if "boat" in BY_KEY[e["key"]]["where"]})
    print("   boat-only: rod", boat_rod, "harpoon", boat_spear)
    check("the rod worker out there: rod catches, boat-only creatures among them",
          all("rod" in BY_KEY[e["key"]]["how"] and set(BY_KEY[e["key"]]["where"]) <= out_there for e in f_rod) and boat_rod, boat_rod)
    check("the harpoon worker out there: harpoon catches, boat-only creatures among them",
          all("harpoon" in BY_KEY[e["key"]]["how"] and set(BY_KEY[e["key"]]["where"]) <= out_there for e in f_spear) and boat_spear, boat_spear)
    empty_barrel()

    # a third worker is sent out while the boat is at sea: it comes back for them
    dbg(s, f"workers place {wids[2]} boat")
    seen = []
    t0 = time.time()
    while time.time() - t0 < 50:
        c = crew(s)["crewBoat"]
        seen.append(c["state"])
        if c["state"] == "fishing" and len(c["riders"]) == 3:
            break
        s.wait(0.5)
    cb = crew(s)["crewBoat"]
    check("a third worker is sent out: the boat comes in for them and rows out again with all three",
          len(cb["riders"]) == 3 and "coming in" in seen and seen[-1] == "fishing", (cb["riders"], sorted(set(seen), key=seen.index)))
    f = dbg(s, f"workers fish {wids[2]} 100")
    check("the crab trap worker traps from the boat too", f and all("trap" in BY_KEY[e["key"]]["how"] and e["crew"] for e in f), hows(f or []))
    empty_barrel()

    # "Come back to the dock": the boat lets them off, they walk to their own spot
    a = dbg(s, f"workers place {wids[0]} dock")
    check("'Come back to the dock': the boat brings them in", a and a["ok"] and a["how"] == "in the boat", a)
    s.wait(1.2)
    check("...on the way they say so", worker(s, wids[0])["status"] == "coming back in the Crew Boat", worker(s, wids[0])["status"])
    spots = crew(s)["spots"]

    def back_at_spot(c):
        r = next(q for q in c["list"] if q["wid"] == wids[0])
        sp_ = spots[r["spot"]]
        return (not r["crewBoat"] and r["at"] and flat(r["at"], (sp_["x"], sp_["z"])) < 0.4 and r["mode"] in (1, 2)
                and c["crewBoat"]["state"] == "fishing" and len(c["crewBoat"]["riders"]) == 2)
    ok, w, took = wait_for(s, back_at_spot, 50)
    check("...they get out at the dock, walk to their own spot and fish; the boat rows out again with the other two", ok,
          (round(took), w["crewBoat"]["state"], w["crewBoat"]["riders"], worker(s, wids[0])["status"]))

    # "Come with me" gets a worker out of the boat at once
    r = dbg(s, f"workers follow {wids[1]}")
    s.wait(3)
    me = worker(s, wids[1])
    tp = s.js("v3(P.Tester.location)")
    check("'Come with me' to a worker out at sea: they come ashore and follow", r == "following" and not me["crewBoat"] and me["mode"] == 3
          and me["at"] and flat(me["at"], (tp[0], tp[2])) < 30, (r, me["crewBoat"], me["mode"], me["at"], tp))
    ok, w, _ = wait_for(s, lambda c: c["crewBoat"]["state"] == "fishing" and len(c["crewBoat"]["riders"]) == 1, 20)
    check("...the boat stays out with the one still in it", ok, (w["crewBoat"]["state"], w["crewBoat"]["riders"]))
    r = dbg(s, f"workers work {wids[1]}")
    ok, w, took = wait_for(s, lambda c: c["crewBoat"]["state"] == "fishing" and len(c["crewBoat"]["riders"]) == 2, 60)
    check("'Go back to fishing': they go out on the Crew Boat again (it is still their place)", ok and worker(s, wids[1])["crewBoat"],
          (r, round(took), w["crewBoat"]["state"], w["crewBoat"]["riders"]))

    # a blocked way out: the trip is shorter
    mx, mz = plan["moor"]["x"], plan["moor"]["z"]
    wall_x = int(mx) + 8
    s.cmd(f"fill {wall_x} -52 {int(mz) - 2} {wall_x} -49 {int(mz) + 2} stone")
    p2 = dbg(s, "workers plan")
    check("a wall across the way out: the fishing ground is closer (3 blocks short of it)", p2 and p2["far"] == 4 and p2["out"] == 4, p2)
    ok, w, _ = wait_for(s, lambda c: c["crewBoat"]["state"] == "fishing" and flat(c["crewBoat"]["at"], xz(p2["ground"])) < 0.2, 20)
    check("...and the boat moves there", ok, (w["crewBoat"]["state"], w["crewBoat"]["at"], p2["ground"]))
    s.cmd(f"fill {wall_x} -52 {int(mz) - 2} {wall_x} -50 {int(mz) + 2} water")
    s.cmd(f"fill {wall_x} -49 {int(mz) - 2} {wall_x} -49 {int(mz) + 2} air")
    p3 = dbg(s, "workers plan")
    check("the wall is gone: the old fishing ground again", p3 and p3["out"] == plan["out"], p3)

    # deep water only close to the dock (like the family's real world): it stops over the deep water, not further out
    x0, x1 = int(mx) + 5, int(mx) + 24
    s.cmd(f"fill {x0} -59 {int(mz) - 4} {x1} -54 {int(mz) + 4} sand")        # the sea is 4 deep from 5 blocks out
    p4 = dbg(s, "workers plan")
    check("the sea gets shallow further out: the fishing ground is the last deep place (3 blocks out)", p4 and p4["out"] == 3 and p4["deep"]
          and p4["far"] == 18, p4)
    ok, w, _ = wait_for(s, lambda c: c["crewBoat"]["state"] == "fishing" and flat(c["crewBoat"]["at"], xz(p4["ground"])) < 0.2, 20)
    f = dbg(s, f"workers fish {wids[1]} 3")
    check("...the boat moves there, and the catches count as deep water", ok and f and all(e["deep"] and e["boat"] for e in f), (w["crewBoat"]["at"], f))
    s.cmd(f"fill {x0} -59 {int(mz) - 4} {x1} -54 {int(mz) + 4} water")
    p5 = dbg(s, "workers plan")
    check("deep everywhere again: the old fishing ground", p5 and p5["out"] == plan["out"] and p5["deep"], p5)

    # ------------------------------------------------------------------ 3. lost boats, copies, /reload
    old = crew(s)["crewBoat"]["id"]
    s.js(f"(E('{old}').remove(), 1)")
    ok, w, took = wait_for(s, lambda c: c["crewBoat"]["id"] and c["crewBoat"]["id"] != old and len(c["crewBoat"]["riders"]) == 2
                           and c["crewBoat"]["state"] == "fishing", 90, every=2)
    check("the boat disappears: a new one is tied up and the crew is out fishing in it again", ok,
          (round(took), w["crewBoat"]["state"], w["crewBoat"]["riders"], [(r["name"], r["status"]) for r in w["list"]]))
    bid = w["crewBoat"]["id"]
    extra = s.js(f"ow.spawnEntity('{BOAT['id']}', {{x:{mx}, y:-49, z:{mz - 6}}}).id")
    s.wait(7)
    n = s.js(f"ow.getEntities({{type:'{BOAT['id']}'}}).map((b) => b.id)")
    check("a second Crew Boat is taken away (there is only one)", n == [bid], (n, bid, extra))

    before = crew(s)
    s.cmd("reload")
    s.wait(8)
    dbg(s, "force sea")
    dbg(s, "workers set CATCH_EVERY 600")
    ok, w, _ = wait_for(s, lambda c: c["crewBoat"]["state"] == "fishing" and len(c["crewBoat"]["riders"]) == 2, 30)
    by0 = {r["wid"]: r for r in before["list"]}
    by1 = {r["wid"]: r for r in w["list"]}
    check("/reload: the same boat, still out with the same workers", ok and w["crewBoat"]["id"] == bid
          and set(w["crewBoat"]["riders"]) == set(before["crewBoat"]["riders"]), (w["crewBoat"]["id"], bid, w["crewBoat"]["riders"]))
    check("...everyone keeps their tool and their place", all(by1[k]["tool"] == by0[k]["tool"] and by1[k]["place"] == by0[k]["place"]
                                                          and by1[k]["toolProp"] == by0[k]["toolProp"] and by1[k]["eid"] == by0[k]["eid"] for k in wids),
          [(by1[k]["tool"], by1[k]["place"], by1[k]["toolProp"]) for k in wids])
    f = dbg(s, f"workers fish {wids[1]} 5")
    check("...and still catches with it", f and all(e["tool"] == "harpoon" and e["crew"] for e in f), f)

    # everyone ashore: the boat waits at the dock
    for k in wids:
        dbg(s, f"workers place {k} dock")
    ok, w, took = wait_for(s, lambda c: c["crewBoat"]["state"] == "moored" and not c["crewBoat"]["riders"]
                           and all(not r["walking"] and r["mode"] in (1, 2) for r in c["list"]), 60)
    check("everyone back at the dock: the empty boat waits at its mooring", ok and flat(w["crewBoat"]["at"], xz(plan["moor"])) < 0.2,
          (round(took), w["crewBoat"]["state"], w["crewBoat"]["at"], [(r["name"], r["status"]) for r in w["list"]]))
    r = dbg(s, f"workers fire {wids[3]}")
    check("letting a worker go still works", r is True and len(crew(s)["list"]) == 3)

    # ------------------------------------------------------------------ 4. the log
    errs = s.ocean_errors()
    check("no content-log errors or warnings from our packs", not errs, errs[:6])

bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s")
if bad:
    print("FAILED:\n  " + "\n  ".join(bad))
sys.exit(1 if bad else 0)
