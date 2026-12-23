"""Fishing Shack tests: the Water Park (OceanAddon/behavior_pack/scripts/waterpark.js, tools/ocean/waterpark_gen.py,
waterpark_plan.py, waterpark_models.py).

A flat world with a big test sea, the shack and every other building on it, one simulated player. Numbers come from the
tables; the script tells where things are (/scriptevent ocean:debug park where | park point x y z).

Usage: python tools/test_ocean_waterpark.py [server-folder] [port]

    1  a shack that already has every other building: the Water Park costs what upgrades.py says and is built; the other
       buildings are still whole; the Water Park Desk, the lagoon full of water, the boardwalk; the wheel, 8 gondolas, a dolphin
    2  the Ferris wheel: tap the gondola at the bottom, you ride; the wheel turns, you go up; the sprinklers spray; sneak:
       you are back on the platform unhurt; the wheel stops with a gondola at the bottom
    3  the Dolphin Lagoon: the dolphin swims round in the lagoon, leaps out and dives; ride it (water breathing); get off:
       on the edge
    4  the upgrades: each costs the table's price, once; the Big Splash Bucket needs the Splash Pad; each one builds or
       adds what it says (lights on, nozzles, dolphins, hoops, the slide tower and chute, the bucket); 2 stars -> 5 stars
    5  the Water Slide: step onto the top, down the chute in small steps, SPLASH into the lagoon, water breathing
    6  the Big Splash Bucket: rings, tips, pours, comes back up; the Splash Pad's jets spray
    7  guests: a kid rides the wheel, plays on the pad, goes down the slide and swims out, and pays more than a grown-up
       who only watches; both go home
    8  mend: a lagoon that lost its water counts for less, and Mend puts it back; a fish in the lagoon goes back to sea
    9  /reload with somebody on the wheel and on a dolphin, then a server restart: nothing doubled, nobody stuck,
       the gondolas back on their pins, everything remembered; no content-log errors
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bds  # noqa: E402
from ocean_bds import OceanServer  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402
from ocean import shack  # noqa: E402,F401
from ocean import waterpark_gen as G, waterpark_plan as P  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
UP = {u["key"]: u for u in UPGRADES}
W_BOARD = P.WHEEL["board"]
WPU = {u["key"]: u for u in G.WP_UPGRADES}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def restart(s):
    """Stop the server and start it again on the same world."""
    bds.Server.__exit__(s, None, None, None)
    keep = s.setup
    s.setup = lambda: None
    try:
        s.log.clear()
        bds.Server.__enter__(s)
    finally:
        s.setup = keep


def dbg(s, cmd, player="Tester"):
    for line in s.script("ocean:debug", f"{cmd} {player}", timeout=30):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


t_start = time.time()
with OceanServer(server=SERVER, port=PORT) as s:
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("gamerule domobspawning false")
    s.cmd("gamerule falldamage true")
    x, y, z = s.sea(x0=40, z0=20, size=100)
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(5)
    built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
    s.wait(2)
    d = s.dump()
    site = d["shack"]["site"]
    check("setup: the shack is built on the test sea", site and site.get("built"), built)
    s.cmd("scriptevent ocean:money 60000 Tester")

    def park():
        return s.dump()["park"]

    def money():
        return s.dump()["state"]["money"]

    def pt(x, y, z):
        return dbg(s, f"park point {x} {y} {z}")

    def blk(x, y, z):
        """The block at a plan square."""
        p = pt(x + 0.5, y, z + 0.5)
        return s.js(f"block({math.floor(p['x'])}, {math.floor(p['y'])}, {math.floor(p['z'])})")

    def go(p, dy=0.0):
        s.js(f"(P.Tester.teleport({{x:{p['x']}, y:{p['y'] + dy}, z:{p['z']}}}), 1)")

    def tester():
        return s.js("v3(P.Tester.location)")

    def plan_of(w):
        """A world place -> the plan (the inverse of park point, from two points)."""
        o = pt(0, 0, 0)
        ax = pt(1, 0, 0)
        az = pt(0, 0, 1)
        ux = (ax["x"] - o["x"], ax["z"] - o["z"])
        uz = (az["x"] - o["x"], az["z"] - o["z"])
        dx, dz = w[0] - o["x"], w[2] - o["z"]
        return (dx * ux[0] + dz * ux[1], w[1] - o["y"], dx * uz[0] + dz * uz[1])

    def riding():
        return s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")

    def get_off():
        s.js("(P.Tester.isSneaking = true, 1)")
        s.wait(0.4)
        how = "sneak"
        if riding():
            how = "eject"
            s.js("(P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Tester), 1)")
            s.wait(0.3)
        s.js("(P.Tester.isSneaking = false, 1)")
        return how

    def wait_until(test, seconds, every=0.4):
        t0 = time.time()
        while time.time() - t0 < seconds:
            r = test()
            if r:
                return r
            s.wait(every)
        return test()

    def effects():
        return {e[0]: e[1:] for e in (s.js("effects(P.Tester)") or [])}

    # the whole park stays loaded and ticking
    a, b = pt(P.BOX[0] - 2, 0, P.BOX[2] - 2), pt(P.BOX[1] + 3, 0, P.BOX[3] + 3)
    s.area(math.floor(min(a["x"], b["x"])), math.floor(min(a["z"], b["z"])), math.floor(max(a["x"], b["x"])), math.floor(max(a["z"], b["z"])), "park")

    # ------------------------------------------------------------------ 1. buying the park in a world with everything
    for key in ("restaurant", "lighthouse", "aquarium"):
        dbg(s, f"buy {key}")
        s.wait(6)
    s.wait(6)
    before_aq = s.dump()["aquarium"]
    m0 = money()
    said = dbg(s, f"buy {G.UPGRADE}")
    price = UP[G.UPGRADE]["prices"][0]
    check(f"the Water Park is a Shack Desk upgrade for {price} Sand Dollars", said is None and m0 - money() == price, (said, m0, money()))
    ok = wait_until(lambda: park()["built"], 40, 1.0)
    pk = park()
    check("...the builders build it (the park's ground is loaded)", ok, (pk["buildLog"], pk["pending"]))
    desk = blk(P.DESK[0], P.DESK[1], P.DESK[2])
    lagoon = [blk(x, yy, zz) for (x, zz) in ((P.POOL[0], P.POOL[2]), (P.POOL[1], P.POOL[3]), (21, 45)) for yy in (-1, -4)]
    walk = [blk(x, 0, zz) for x, zz in P.WALK]
    check("...the Water Park Desk at the gate, the lagoon full of water, the boardwalk from the dock", desk == P.DESK_ID
          and all(b == "minecraft:water" for b in lagoon) and all(b == P.DECK for b in walk), (desk, lagoon, walk))
    aq = s.dump()["aquarium"]
    check("...the other buildings are still whole (the aquarium still has its slide and tanks)", aq.get("slideOk", True) == before_aq.get("slideOk", True), (aq.get("slideOk"), before_aq.get("slideOk")))
    wait_until(lambda: park()["counts"].get(G.IDS["gondola"]) == 8, 10, 1.0)
    c = park()["counts"]
    check("...the Ferris wheel, its 8 gondolas and one dolphin, nothing else yet", c.get(G.IDS["wheel"]) == 1 and c.get(G.IDS["gondola"]) == 8
          and c.get(G.IDS["dolphin"]) == 1 and not c.get(G.IDS["hoop"]) and not c.get(G.IDS["slide"]) and not c.get(G.IDS["bucket"]), c)
    sc = park()["score"]
    check("the park as bought: two stars", sc["stars"] == 2, sc)
    # (no guests by the clock while testing)
    dbg(s, "park quiet 1")

    # ------------------------------------------------------------------ 2. the Ferris wheel
    where = dbg(s, "park where")
    bottom = park()["wheel"]["bottom"]
    g = where[f"gondola:{bottom}"]
    check("the wheel stands still with a gondola right at the bottom, by the platform", abs(g[1] - (P.WHEEL["axle"] - P.WHEEL["radius"] - P.WHEEL["hang"])) < 0.05
          and abs(g[0] - P.WHEEL["centre"][0]) < 0.05, g)
    bx, bz = P.WHEEL["board"]
    go(pt(bx + 0.5, 1, bz + 0.5))
    s.wait(0.5)
    gid = [e[0] for e in s.js(f"ents('{G.IDS['gondola']}')")]
    gw = pt(g[0], g[1], g[2])
    near = min(gid, key=lambda i: math.dist(s.js(f"v3(E('{i}').location)"), [gw["x"], gw["y"], gw["z"]]))
    s.js(f"(P.Tester.interactWithEntity(E('{near}')), 1)")
    on = wait_until(lambda: riding() == G.IDS["gondola"], 2, 0.2)
    how = "tap"
    if not on:
        how = "debug"
        dbg(s, "park ride gondola")
        on = wait_until(lambda: riding() == G.IDS["gondola"], 2, 0.2)
    check(f"tap the gondola at the bottom: you sit in it ({how})", on, riding())
    y0 = tester()[1]
    a0 = park()["wheel"]["angle"]
    s.wait(6)
    w = park()["wheel"]
    y1 = tester()[1]
    check("...the wheel turns while you ride, and you go up", w["omega"] > 0 and w["angle"] != a0 and y1 > y0 + 1.0, (a0, w, y0, y1))
    sp0 = park()["sprays"]
    s.wait(4)
    check("...the sprinklers over the seats spray you", park()["sprays"] > sp0, (sp0, park()["sprays"]))
    s.wait(8)   # (higher up)
    hp0 = s.js("hp(P.Tester)")
    how = get_off()
    s.wait(4)
    p = plan_of(tester())
    ox, oz = P.WHEEL["out"]
    check(f"...get off ({how}): back on the platform by the wheel, unhurt", not riding() and abs(p[0] - (ox + 0.5)) < 1.2 and abs(p[2] - (oz + 0.5)) < 1.2
          and abs(p[1] - 1) < 0.3 and s.js("hp(P.Tester)") >= hp0, (p, hp0, s.js("hp(P.Tester)")))
    stopped = wait_until(lambda: park()["wheel"]["omega"] == 0, 30, 1.0)
    w = park()["wheel"]
    check("...with nobody on, the wheel stops with a gondola at the bottom again", stopped and abs(w["angle"] / 45 - round(w["angle"] / 45)) < 0.01, w)

    # ------------------------------------------------------------------ 3. the dolphin
    track = []
    for _ in range(26):
        track.append(dbg(s, "park where")["dolphin:0"])
        s.wait(0.4)
    xs, ys, zs = zip(*track)
    inside = all(P.POOL[0] <= q[0] <= P.POOL[1] + 1 and P.POOL[2] <= q[2] <= P.POOL[3] + 1 for q in track)
    check("the dolphin swims round in the lagoon (always inside it)", inside and max(xs) - min(xs) > 4, (min(xs), max(xs), min(zs), max(zs)))
    check("...it leaps out of the water and dives under", max(ys) > 0.4 and min(ys) < -0.8 and park()["leaps"] > 0, (min(ys), max(ys), park()["leaps"]))
    dbg(s, "park ride dolphin 0")
    on = wait_until(lambda: riding() == G.IDS["dolphin"], 2, 0.2)
    s.wait(2.5)
    eff = effects()
    check("ride the dolphin: you swim round with it and can breathe under water", on and "water_breathing" in eff, (riding(), eff))
    get_off()
    s.wait(1.5)
    p = plan_of(tester())
    exits = [(e[0] + 0.5, e[1] + 0.5) for e in P.SPOTS["pool_exits"]]
    check("...get off: you are on the lagoon's edge", not riding() and min(math.hypot(p[0] - ex, p[2] - ez) for ex, ez in exits) < 1.0 and abs(p[1] - 1) < 0.4, p)

    # ------------------------------------------------------------------ 4. the upgrades
    m0 = money()
    said = dbg(s, "park buy bucket")
    check("the Big Splash Bucket needs the Splash Pad first (nothing paid)", said and "needs" in said and money() == m0, said)
    stars = [park()["score"]["stars"]]
    order = ["lights", "splash", "dolphins", "dolphins", "hoops", "slide", "bucket"]
    paid_ok = True
    for i, key in enumerate(order):
        level = order[:i].count(key)
        m0 = money()
        said = dbg(s, f"park buy {key}")
        paid_ok &= said == "bought" and m0 - money() == WPU[key]["prices"][level]
        if not (said == "bought"):
            print("   buy", key, said)
        s.wait(3 if WPU[key].get("part") else 1.5)
        stars.append(park()["score"]["stars"])
    check("every upgrade costs the table's price", paid_ok, stars)
    said = dbg(s, "park buy dolphins")
    check("...and can't be bought again past its last level", said and "as good as it gets" in said, said)
    check("...the stars go up from 2 to 5", stars[0] == 2 and stars[-1] == 5 and stars == sorted(stars), stars)
    s.wait(4)
    c = park()["counts"]
    check("More Dolphins: three dolphins; Dolphin Hoops: two hoops; Water Slide and Big Splash Bucket mobs", c.get(G.IDS["dolphin"]) == 3
          and c.get(G.IDS["hoop"]) == 2 and c.get(G.IDS["slide"]) == 1 and c.get(G.IDS["bucket"]) == 1 and c.get(G.IDS["gondola"]) == 8, c)
    lights = s.js(f"ow.getEntities({{type:'{G.IDS['wheel']}'}}).map(e => e.getProperty('ocean:lights'))")
    parts = {"lights": blk(21, 0, 30), "splash": blk(*P.NOZZLES[0][:1], 1, P.NOZZLES[0][1]), "slide": blk(26, 5, 57), "ladder": blk(26, 3, 59), "bucket": blk(15, 10, 57)}
    check("...their blocks are built (platform lights, the nozzles, the slide tower and its ladder, the bucket's frame)", lights == [1]
          and parts["lights"] == "minecraft:sea_lantern" and parts["splash"] == P.NOZZLE_ID and parts["slide"] == "minecraft:yellow_concrete"
          and parts["ladder"] == "minecraft:ladder" and parts["bucket"] == "minecraft:red_concrete", (lights, parts))
    track = []
    for _ in range(30):
        track.append(dbg(s, "park where")["dolphin:0"])
        s.wait(0.33)
    check("...with the hoops, the dolphins leap higher (through the hoops)", max(q[1] for q in track) > P.LOOP["leap"] + 0.5, (max(q[1] for q in track), P.LOOP["leap"]))

    # ------------------------------------------------------------------ 5. the Water Slide
    tx, ty, tz = P.SLIDE_TOP
    go(pt(tx + 0.5, ty + 1.0, tz + 1.5))
    s.wait(0.6)
    go(pt(tx + 0.5, ty, tz + 0.5))
    on = wait_until(lambda: riding() == G.IDS["seat"], 3, 0.1)
    check("step onto the top of the Water Slide: you sit down on it", on, riding())
    rows, hit = P.chute_track()
    s.wait(len(rows) / 20 + 1.5)
    log = park()["slideLog"]
    samples = (log or {}).get("samples", [])
    steps = [math.dist(a[1:], b[1:]) for a, b in zip(samples, samples[1:])]
    p = plan_of(tester())
    print("slide:", len(samples), "samples, biggest step", round(max(steps or [0]), 3), "end", p, flush=True)
    check("...you go down the chute in small steps (no jumps) all the way", log and log["ok"] and len(samples) >= len(rows) - 3 and max(steps) < 0.6, (log and log["ok"], len(samples), max(steps or [0])))
    check("...SPLASH into the lagoon, and you can breathe there", not riding() and P.POOL[0] <= p[0] <= P.POOL[1] + 1 and p[1] < 0.5
          and "water_breathing" in effects() and not s.js(f"ents('{G.IDS['seat']}')"), (p, effects()))

    # ------------------------------------------------------------------ 6. the Splash Pad and the Big Splash Bucket
    go(pt(16.5, 1, 56.5))
    j0 = park()["jets"]
    dbg(s, "park tip")
    phases = set()
    t0 = time.time()
    while time.time() - t0 < 14:
        phases.add(park()["bucket"]["phase"])
        s.wait(0.3)
    bk = park()["bucket"]
    check("the Big Splash Bucket rings, tips, pours and comes back up", {"warn", "tip", "pour", "back"} <= phases and bk["tips"] >= 1 and bk["phase"] == "wait", (phases, bk))
    check("...the Splash Pad's jets spray while you play on it", park()["jets"] > j0, (j0, park()["jets"]))

    # ------------------------------------------------------------------ 7. guests
    go(pt(P.GATE[0] + 0.5, 1, P.GATE[1] + 0.5))
    m0 = money()
    kid = dbg(s, "park guest kid wheel splash slide")
    adult = dbg(s, "park guest adult watch")
    check("guests walk up (a kid for the wheel, the pad and the slide; a grown-up to watch the dolphins)", isinstance(kid, dict) and isinstance(adult, dict), (kid, adult))
    seen = {}
    t0 = time.time()
    while time.time() - t0 < 240:
        gs = park()["guests"]
        for q in gs:
            seen.setdefault(q["no"], set()).add(q["state"])
        if not gs:
            break
        s.wait(1.5)
    pk = park()
    kn, an = kid["no"], adult["no"]
    print("guest states:", {k: sorted(v) for k, v in seen.items()}, f"{time.time() - t0:.0f} s", flush=True)
    check("...the kid rides the wheel, plays on the pad, goes down the slide and swims out", {"wheel", "splash", "slide", "swim"} <= seen.get(kn, set()), seen.get(kn))
    check("...the grown-up watches the dolphins", "watch" in seen.get(an, set()), seen.get(an))
    st = pk["score"]["stars"]
    want = G.WP["PAY"][st - 1] * 2 + G.WP["TIP"]["wheel"] + G.WP["TIP"]["slide"]
    check(f"...both pay on the way out and go home ({want} Sand Dollars: the kid pays more for the rides)", not pk["guests"] and money() - m0 == want, (money() - m0, want))

    # ------------------------------------------------------------------ 8. mend, strays; other parts built again
    def sample(names, n=40):
        """Some solid blocks of these parts (the last box placed wins): [(x, y, z, id)]."""
        from ocean.shack_gen import _spec
        cells = {}
        for name in names:
            for spec, x0, y0, z0, x1, y1, z1 in shack.PARTS[name]:
                bid = _spec(spec)["id"]
                for xx in range(x0, x1 + 1):
                    for yy in range(y0, y1 + 1):
                        for zz in range(z0, z1 + 1):
                            cells[(xx, yy, zz)] = bid
        solid = sorted((c, b_) for c, b_ in cells.items() if b_ not in ("minecraft:air", "minecraft:water") and not b_.endswith("_sign")
                       and "lantern" not in b_ and "stairs" not in b_ and "ladder" not in b_)
        return [(*c, b_) for c, b_ in solid[:: max(1, len(solid) // n)]]

    def wrong(rows):
        return [(r, blk(r[0], r[1], r[2])) for r in rows if blk(r[0], r[1], r[2]) != r[3]]

    ours = sample(list(P.WP_PARTS))
    theirs = sample(["base", "restaurant", "lighthouse", "aquarium"])
    w0 = (wrong(ours), wrong(theirs))
    for cmd in ("scriptevent ocean:aquarium mend Tester", "scriptevent ocean:shack part restaurant", "scriptevent ocean:shack part base",
                "scriptevent ocean:shack part lighthouse"):
        s.cmd(cmd)
        s.wait(6)
    dbg(s, "rides build")
    s.wait(8)
    check("the shack's other parts built again (mend the aquarium, the restaurant, the base, the lighthouse, the rides): the park is untouched",
          not wrong(ours), (w0[0][:3], wrong(ours)[:4]))
    w1 = wrong(theirs)
    dbg(s, "park mend")
    s.wait(12)
    check("...and mending the park leaves every other building as it was", wrong(theirs) == w1, (len(theirs), w1[:3], wrong(theirs)[:4]))
    for (x, zz) in ((P.POOL[0], P.POOL[2]), (P.POOL[1], P.POOL[3])):
        for yy in (-1, -4):
            q = pt(x + 0.5, yy, zz + 0.5)
            s.cmd(f"setblock {math.floor(q['x'])} {math.floor(q['y'])} {math.floor(q['z'])} stone")
    s.wait(3)
    pk = park()
    check("a lagoon that lost its water: the desk says so, and it counts for less", pk["lagoonOk"] is False and pk["score"]["points"] < 70, (pk["lagoonOk"], pk["score"]["points"]))
    dbg(s, "park mend")
    ok = wait_until(lambda: park()["lagoonOk"] is True, 30, 1.0)
    check("...Mend the park puts it back", ok and blk(P.POOL[0], -1, P.POOL[2]) == "minecraft:water", park()["lagoonOk"])
    q = pt(20.5, -2, 44.5)
    s.js(f"spawnAt('minecraft:cod', {q['x']}, {q['y']}, {q['z']})")
    s.wait(4)
    cods = s.js("ents('minecraft:cod')")
    inpool = [c for c in cods if P.POOL[0] <= plan_of(c[1:])[0] <= P.POOL[1] + 1 and P.POOL[2] <= plan_of(c[1:])[2] <= P.POOL[3] + 1]
    check("a fish that gets into the lagoon goes back to the sea", cods and not inpool and park()["strays"] >= 1, (cods, park()["strays"]))

    # no boss battles at the park
    dbg(s, "boss anywater")
    go(pt(21.5, 1, 51.5))
    s.wait(0.5)
    said = dbg(s, "boss call crab")
    check("no boss can be called at the park (Big Pinch in the lagoon? no!)", isinstance(said, str) and "Water Park" in said, said)
    dbg(s, "boss anywater off")

    # ------------------------------------------------------------------ 9. /reload and a restart, with riders
    gp = pt(P.GATE[0] + 0.5, 1, P.GATE[1] + 0.5)
    rim = pt(21.5, 1, 51.5)
    go(pt(W_BOARD[0] + 0.5, 1, W_BOARD[1] + 0.5))
    s.js(f"spawn('Rider', {rim['x']}, {rim['y']}, {rim['z']})")
    s.wait(3)
    dbg(s, "park ride gondola", "Tester")
    rider_on = lambda: s.js("P.Rider.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")
    for _ in range(4):
        # (a simulated player put on a dolphin from far away the first time may slip off at once: then again)
        dbg(s, "park ride dolphin 1", "Rider")
        s.wait(1.5)
        if rider_on() == G.IDS["dolphin"]:
            break
    s.wait(3)
    on = (riding(), rider_on())
    check("before the reload: one player on the wheel (turning), one on a dolphin", on == (G.IDS["gondola"], G.IDS["dolphin"]) and park()["wheel"]["omega"] > 0, on)
    before = park()
    s.cmd("reload")
    s.wait(9)
    # (the test pack starts again too: find the simulated players it made before - they are still in the world)
    s.js("(mc.world.getAllPlayers().forEach((p) => (P[p.name] = p)), Object.keys(P).length)")
    for name in ("Tester", "Rider"):
        if not s.js(f"P.{name} ? (P.{name}.isValid ? 1 : 0) : 0"):
            s.js(f"spawn('{name}', {gp['x']}, {gp['y']}, {gp['z']})")
    on_after = (riding(), rider_on())
    print("still riding after the reload:", on_after, flush=True)
    dbg(s, "park quiet 1")      # (the script started again: no guests by the clock)
    s.wait(6)
    after = park()
    mobs_only = lambda c: {k: v for k, v in c.items() if k not in (G.IDS["guest"], G.IDS["seat"])}
    check("/reload: every park mob once (no doubles), nothing extra", mobs_only(after["counts"]) == mobs_only(before["counts"]), (after["counts"], before["counts"]))
    check("...the upgrades and the money taken are remembered", after["up"] == before["up"] and after["totals"]["earned"] == before["totals"]["earned"], (after["up"], after["totals"]))
    # nobody stuck: whoever still sits gets off as usual (on the platform / on the edge)
    how = get_off()
    s.js("(P.Rider.getComponent('minecraft:riding')?.entityRidingOn?.getComponent('minecraft:rideable').ejectRider(P.Rider), 1)")
    s.wait(4)
    p1 = plan_of(tester())
    p2 = plan_of(s.js("v3(P.Rider.location)"))
    check(f"...nobody is stuck: off the wheel ({how}) onto the platform, off the dolphin onto the edge", not riding() and abs(p1[1] - 1) < 0.4
          and abs(p2[1] - 1) < 0.5 and s.js("hp(P.Tester)") >= 20, (p1, p2))
    stopped = wait_until(lambda: park()["wheel"]["omega"] == 0, 30, 1.0)
    w = dbg(s, "park where")
    ang = park()["wheel"]["angle"]
    bottom = park()["wheel"]["bottom"]
    check("...the wheel stops again with a gondola at the bottom, every gondola on its pin", stopped and abs(w[f"gondola:{bottom}"][1] - 1.1) < 0.05
          and abs(ang / 45 - round(ang / 45)) < 0.01, (ang, w.get(f"gondola:{bottom}")))
    # a restart of the server (players gone: nothing left sitting, everything once)
    dbg(s, "park ride gondola", "Tester")
    s.wait(3)
    before = park()
    restart(s)
    s.wait(6)
    s.js(f"spawn('Tester', {gp['x']}, {gp['y']}, {gp['z']})")
    dbg(s, "park quiet 1")
    s.wait(8)
    after = park()
    w = dbg(s, "park where")
    ang = after["wheel"]["angle"]
    pins = all(abs(w[f"gondola:{k}"][1] - (P.WHEEL["axle"] + P.WHEEL["radius"] * math.sin(math.radians(90 - 45 * k - ang)) - P.WHEEL["hang"])) < 0.1 for k in range(8))
    check("a server restart: every park mob once, every gondola back on its pin, the upgrades remembered", mobs_only(after["counts"]) == mobs_only(before["counts"])
          and pins and after["up"] == before["up"] and not riding(), (after["counts"], ang, pins))
    errors = s.ocean_errors()
    check("no content-log errors from our packs", not errors, errors[:8])

bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s")
for n in bad:
    print("  FAILED:", n)
sys.exit(1 if bad else 0)
