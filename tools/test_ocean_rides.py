"""Fishing Shack tests: the kids' rides at the Aquarium (OceanAddon/behavior_pack/scripts/rides.js,
tools/ocean/rides_gen.py, rides_plan.py, rides_models.py).

A flat world with a test sea, the shack and the aquarium built on it, one simulated player. Numbers come from the
tables (rides_gen.py, rides_plan.py); the script tells where things are (/scriptevent ocean:debug rides where).

Usage: python tools/test_ocean_rides.py [server-folder] [port]

    1  the smooth slide is built with the aquarium (its pieces where the plan says; the aquarium still counts the slide)
    2  stepping onto its top sits you down: you go down a smooth path (every tick: always forward, no jumps, faster
       then slower), get up on the mat, the seat goes; you can get off on the way; tapping the slide works too
    3  an old world: the old slide is put right once by itself; mending the aquarium keeps the smooth slide; the slide
       mends itself: (a) its blocks gone, (b) not while something of somebody's is in a square, (c) a mend cut short
    4  the rides: none without the Play Floor; each costs what the table says, once; it is built; the ride mobs come
    5  Jelly Trampoline: you bounce up high and land unhurt; sneaking stops it; a kid hops
    6  Seahorse Carousel: tap a seahorse, you ride round the pole, bobbing; a kid rides round and gets off
    7  Rocking Whales: tap one, it rocks while you ride and stops after; a kid rocks
    8  Giant Slide: from the platform at the Play Floor's door round the U-turn to the deck, smooth all the way; a kid too
    9  the score the rides add; strays swept; /reload: nothing doubled, all remembered; no content-log errors
   10  (PASS 2) the Aquarium Desk's Rides button; the rides count in the aquarium's stars; a kid visitor really walks to
       and rides every ride (the smooth slide in small steps instead of the old slide), tips paid; grown-ups don't
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402
from ocean import rides_gen as G, rides_plan as P, aquarium_gen as AG  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
UP = {u["key"]: u for u in UPGRADES}
AQU = {u["key"]: u for u in AG.AQ_UPGRADES}
RIDE = {r["key"]: r for r in G.RIDES}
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


def smooth_path(samples, max_step, straight=None):
    """A ride's samples [[tick, x, y, z, surface]] -> (ok, facts): every tick it moves forward a little (never back,
    never a jump), faster in the middle than at both ends."""
    pts = [s[1:4] for s in samples]
    steps = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    if len(steps) < 8:
        return False, {"steps": len(steps)}
    turns = []
    for (a, b, c) in zip(pts, pts[1:], pts[2:]):
        u = [b[i] - a[i] for i in (0, 2)]
        v = [c[i] - b[i] for i in (0, 2)]
        nu, nv = math.hypot(*u), math.hypot(*v)
        if nu > 0.02 and nv > 0.02:
            turns.append(math.degrees(math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / (nu * nv))))))
    back = 0
    if straight:
        back = min((b[0] - a[0]) * straight[0] + (b[2] - a[2]) * straight[1] for a, b in zip(pts, pts[1:]))
    jerk = max(abs(b - a) for a, b in zip(steps, steps[1:]))
    top = steps.index(max(steps))
    n = len(steps)
    facts = {"ticks": n, "max_step": round(max(steps), 3), "jerk": round(jerk, 3), "top_at": round(top / n, 2),
             "start": round(sum(steps[:3]) / 3 * 20, 2), "end": round(sum(steps[-3:]) / 3 * 20, 2), "top": round(max(steps) * 20, 2),
             "turn": round(max(turns or [0]), 1), "back": round(back, 3)}
    ok = (max(steps) <= max_step and jerk <= 0.1 and 0.15 < top / n < 0.9 and facts["start"] < 0.5 * facts["top"]
          and facts["end"] < 0.5 * facts["top"] and facts["turn"] <= 30 and back >= -0.01)
    return ok, facts


t_start = time.time()
with OceanServer(server=SERVER, port=PORT) as s:
    s.cmd("scriptevent ocean:shack auto off")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("gamerule domobspawning false")
    s.cmd("gamerule falldamage true")
    x, y, z = s.sea(size=80)
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
    s.wait(5)
    built = s.script("ocean:shack", "at 54 -49 64 3 Tester", timeout=30)
    s.wait(2)
    d = s.dump()
    site = d["shack"]["site"]
    check("setup: the shack is built on the test sea", site and site.get("built"), built)
    s.cmd("scriptevent ocean:money 20000 Tester")

    def rides():
        return s.dump()["rides"]

    def money():
        return s.dump()["state"]["money"]

    def blk(p):
        return s.js(f"block({p['x']}, {p['y']}, {p['z']})")

    def go(p, dy=0.0):
        s.js(f"(P.Tester.teleport({{x:{p['x']}, y:{p['y'] + dy}, z:{p['z']}}}), 1)")

    def riding():
        return s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")

    def get_off():
        """Get off whatever the Tester sits on (sneak; if a simulated player can't, the game's own eject)."""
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

    def pieces_ok(rows):
        bad = []
        for p in rows:
            b = blk(p)
            if b != f"ocean:{p['n']}":
                bad.append((p["n"], b))
        return bad

    # ------------------------------------------------------------------ 1. the smooth slide comes with the aquarium
    dbg(s, "buy aquarium")
    s.wait(10)
    dbg(s, "aquarium set EVERY " + ";".join(["900,900"] * 5))     # (no visitors by the clock)
    dbg(s, "aquarium next 900")
    W = dbg(s, "rides where")
    ok = wait_until(lambda: not pieces_ok(W["little"]), 20)
    check("the smooth slide is built with the aquarium: every piece where the plan says", ok, pieces_ok(W["little"])[:4])
    aq = s.dump()["aquarium"]
    check("...the aquarium still counts its slide (the tower, room on top, the ladder, the mat)", aq["slideOk"], aq.get("slideOk"))
    r = rides()
    check("...it is remembered as built (an old world gets it once)", r["saved"]["slide"] == 1 and r["works"].get("slide"), r["saved"])

    # ------------------------------------------------------------------ 2. riding the smooth slide
    T = W["tracks"]
    go(W["slideStart"])
    got_on = wait_until(lambda: riding() == G.SEAT_ID, 3, 0.1)
    check("stepping onto the top of the smooth slide sits you down on its seat", got_on, riding())
    s.wait(T["little:21"]["ticks"] / 20 + 1.2)
    log = dbg(s, "rides log")
    ends = T["little:21"]["end"]
    ok, facts = smooth_path(log["samples"], 0.45, straight=None)
    first, last = log["samples"][0], log["samples"][-1]
    down = [b[2] - a[2] for a, b in zip(log["samples"], log["samples"][1:])]
    print("smooth slide ride:", facts, "ticks", log.get("ticks"), flush=True)
    check("...it goes down a smooth path, sampled every tick: forward, no jumps, faster then slower", ok and log["ok"], facts)
    check("...always down or level, from the tower's top to the mat", max(down) <= 0.01 and first[2] - last[2] > 1.6, (round(max(down), 3), first, last))
    offs = [round(b[2] - a[4], 3) for a, b in zip(log["samples"][1:-2], log["samples"][2:-1])]   # (a rider follows its seat a tick later)
    print("player feet minus seat height along the ride:", offs[:5], "...", offs[-5:], flush=True)
    check("...you sit the same height over the chute all the way (no bumps)", max(offs) - min(offs) < 0.12, (min(offs), max(offs)))
    pl = s.js("v3(P.Tester.location)")
    check("...you get up on the mat at the bottom, and the seat is gone", not riding() and abs(pl[1] - (site["y"] + 1.06)) < 0.25
          and math.dist(pl, [ends["x"], ends["y"], ends["z"]]) < 1.0 and not s.js(f"ents('{G.SEAT_ID}')"), (pl, ends))
    check("...it takes about as long as a kid's slide should (1 to 3 seconds)", 20 <= log["ticks"] <= 60, log["ticks"])
    # getting off on the way
    s.wait(2)
    go(W["slideStart"])
    wait_until(lambda: riding() == G.SEAT_ID, 3, 0.1)
    s.wait(0.3)
    how = get_off()
    s.wait(0.5)
    log = dbg(s, "rides log")
    check(f"you can get off on the way down ({how}): the ride stops, the seat goes", log["ok"] is False and not riding()
          and not s.js(f"ents('{G.SEAT_ID}')") and len(log["samples"]) < T["little:21"]["ticks"], (how, log["ok"], len(log["samples"])))
    # tapping the slide: the other lane
    s.wait(2)
    tap_at = W["tracks"]["little:22"]["end"]                       # (standing on the mat at the slide's foot)
    s.js(f"(P.Tester.teleport({{x:{tap_at['x']}, y:{tap_at['y']}, z:{tap_at['z']}}}), 1)")
    s.js("(clearInv(P.Tester), give(P.Tester, 'minecraft:stick', 1, 0), 1)")
    s.wait(0.4)
    target = min((p for p in W["little"] if p["y"] == site["y"] + 1), key=lambda p: (p["x"] + 0.5 - tap_at["x"]) ** 2 + (p["z"] + 0.5 - tap_at["z"]) ** 2)
    s.js(f"(tap(P.Tester, {target['x']}, {target['y']}, {target['z']}), 1)")
    tapped = wait_until(lambda: riding() == G.SEAT_ID, 2, 0.1)
    s.js("(P.Tester.stopInteracting(), 1)")
    s.wait(T["little:22"]["ticks"] / 20 + 1.0)
    log = dbg(s, "rides log")
    check("tapping the slide sits you at its top and down you go", tapped and log["key"] in ("little:21", "little:22") and log["ok"], (tapped, log.get("key"), log.get("ok")))

    # ------------------------------------------------------------------ 3. an old world, mending
    for p in W["little"]:                                        # (the old slide's blocks first, then "an old world")
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} cut_copper")
    s.wait(0.5)
    dbg(s, "rides unslide")
    ok = wait_until(lambda: not pieces_ok(W["little"]), 12, 1.0)
    check("an old world (the old copper slide): the smooth slide is put in by itself, once", ok and rides()["saved"]["slide"] == 1, pieces_ok(W["little"])[:3])
    dbg(s, "aquarium mend")
    s.wait(3)
    ok = wait_until(lambda: not pieces_ok(W["little"]), 15, 1.0)
    check("mending the aquarium (which builds the old slide's blocks) puts the smooth slide back after it", ok, pieces_ok(W["little"])[:3])

    # the slide mends itself (2026-12-18: the family's slide had all its blocks gone and stayed so): (a) blocks gone
    heals0 = rides().get("slideHeals", 0)
    for p in W["little"]:
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} air")
    ok = wait_until(lambda: not pieces_ok(W["little"]), 25, 1.0)
    s.wait(1)
    look = dbg(s, "aquarium look")
    check("(a) the slide's blocks gone (a kid mined them): they come back by themselves after a little while",
          ok and rides()["slideHeals"] == heals0 + 1 and rides()["works"].get("slide") and look["slideOk"],
          (pieces_ok(W["little"])[:3], rides()["slideHeals"], look and look["slideOk"]))
    # (b) something of somebody's in one square: nothing is put back (nothing anybody built is ever taken)
    first = W["little"][0]
    for p in W["little"]:
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} {'stone' if p is first else 'air'}")
    s.wait(14)
    left = pieces_ok(W["little"])
    check("(b) a stone in one of its squares: the slide is left as it is (the stone stays, nothing rebuilt)",
          blk(first) == "minecraft:stone" and sum(1 for n, b in left if b == "minecraft:air") == len(W["little"]) - 1
          and rides()["slideHeals"] == heals0 + 1, (left[:4], rides()["slideHeals"]))
    s.cmd(f"setblock {first['x']} {first['y']} {first['z']} air")
    ok = wait_until(lambda: not pieces_ok(W["little"]), 25, 1.0)
    check("...the stone taken away: now it comes back", ok, pieces_ok(W["little"])[:3])
    # (c) a mend of the aquarium cut short (the game closed while it built) leaves the old copper slide and no smooth
    # slide (seen with /reload on the test server; a /reload here would lose the test's simulated player, so the
    # squares are set as such a mend leaves them)
    OLD = {"slide_s6": "waxed_cut_copper_slab", "slide_s4": "waxed_cut_copper", "slide_s1": "waxed_cut_copper",
           "slide_s2": "waxed_cut_copper_slab", "slide_s5": "air", "slide_s3": "air"}
    for p in W["little"]:
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} {OLD[p['n']]}")
    s.wait(1)
    cut = pieces_ok(W["little"])
    ok = wait_until(lambda: not pieces_ok(W["little"]), 30, 1.0)
    check("(c) a mend cut short (the old copper slide left, no smooth slide): it comes back by itself", cut and ok,
          (cut[:4], pieces_ok(W["little"])[:3]))
    dbg(s, "aquarium mend")                                      # (the rest of the aquarium the cut-short mend left out)
    s.wait(4)
    ok = wait_until(lambda: not pieces_ok(W["little"]), 20, 1.0)
    look = dbg(s, "aquarium look")
    check("...and a whole mend after it leaves everything as it was (every tank, the slide)", ok and look["slideOk"]
          and all(look["tankOk"].values()), look)

    # ------------------------------------------------------------------ 4. buying the rides
    m0 = money()
    say = dbg(s, "rides buy trampoline")
    check("no rides on sale before the Play Floor", isinstance(say, str) and "Play Floor" in say and money() == m0, say)
    dbg(s, "aquarium buy floor2")
    s.wait(15)
    for key in ("trampoline", "whale", "carousel", "giant"):
        m0 = money()
        say = dbg(s, f"rides buy {key}")
        paid = m0 - money()
        again = dbg(s, f"rides buy {key}")
        check(f"the {RIDE[key]['name']} costs {RIDE[key]['price']} (what the table says), and is bought once", say == "bought" and paid == RIDE[key]["price"]
              and money() == m0 - paid and "already" in str(again), (say, paid, again))
    s.wait(10)
    works = wait_until(lambda: (lambda w: w if all(w.get(k) for k in RIDE) else None)(dbg(s, "rides works")), 20, 1.0)
    check("every ride is built (its blocks are all there)", works, dbg(s, "rides works"))
    check("...the Giant Slide: its pieces, the door out of the Play Floor and the back door in", not pieces_ok(W["giant"])
          and blk(W["playDoor"]).endswith("door") and blk(W["backDoor"]).endswith("door"), (pieces_ok(W["giant"])[:3], blk(W["playDoor"]), blk(W["backDoor"])))
    check("...the smooth slide is still whole after the Play Floor and the rides were built", not pieces_ok(W["little"]), pieces_ok(W["little"])[:3])
    horses = wait_until(lambda: (lambda e: e if len(e) == 4 else None)(s.js(f"ents('{G.SEAHORSE_ID}')")), 6)
    whales = s.js(f"ents('{G.WHALE_ID}')")
    check("...four seahorses on the carousel and two whales", horses and len(horses) == 4 and len(whales) == len(P.WHALES), (horses, whales))

    # ------------------------------------------------------------------ 5. Jelly Trampoline
    pad = W["padTop"]
    s.js("(P.Tester.isSneaking = false, 1)")
    hp0 = s.js("hp(P.Tester)")
    go(pad, 0.02)
    rows = s.js("watch(P.Tester, 80, 1)", timeout=30)
    ys = [r[2] - pad["y"] for r in rows]
    tops = [ys[i] for i in range(1, len(ys) - 1) if ys[i] >= ys[i - 1] and ys[i] > ys[i + 1] and ys[i] > 0.5]
    s.wait(0.5)
    hp1 = s.js("hp(P.Tester)")
    print("trampoline: heights", [round(v, 2) for v in ys[::4]], "tops", [round(v, 2) for v in tops], flush=True)
    check("Jelly Trampoline: standing on the pad throws you up high, again and again", len(tops) >= 2 and max(tops) >= 1.5, tops)
    check("...never too high (under the ceiling, no bump) and you land unhurt", max(ys) < 3.3 and hp1 >= hp0, (round(max(ys), 2), hp0, hp1))
    s.js("(P.Tester.isSneaking = true, 1)")
    s.wait(1.5)
    rows = s.js("watch(P.Tester, 40, 2)", timeout=30)
    s.js("(P.Tester.isSneaking = false, 1)")
    check("...holding sneak, you stay on the pad", max(r[2] for r in rows) - pad["y"] < 0.4, max(r[2] for r in rows) - pad["y"])
    go(W["afters"]["trampoline"])
    k = dbg(s, "rides kid trampoline")
    s.wait(G.R["HOPS"] * G.R["HOP_TIME"] + 1.5)
    kl = dbg(s, "rides kids")
    check("...a kid hops on it and gets off by themselves", k and k["started"] and any(q["ride"] == "trampoline" and q["ok"] for q in kl), (k, kl))

    # ------------------------------------------------------------------ 6. Seahorse Carousel
    go(W["boards"]["carousel"])
    s.wait(0.5)
    hid = s.js(f"(() => {{ const p = P.Tester.location; return ow.getEntities({{type:'{G.SEAHORSE_ID}'}}).sort((a,b)=>((a.location.x-p.x)**2+(a.location.z-p.z)**2)-((b.location.x-p.x)**2+(b.location.z-p.z)**2))[0].id; }})()")
    s.js(f"(P.Tester.interactWithEntity(E('{hid}')), 1)")
    on = wait_until(lambda: riding() == G.SEAHORSE_ID, 3, 0.2)
    check("Seahorse Carousel: tapping a seahorse sits you on it", on, riding())
    a0 = rides()["carousel"]["angle"]
    rows = s.js("watch(P.Tester, 100, 5)", timeout=30)
    c = W["carousel"]
    rad = [math.hypot(r[1] - c["x"], r[3] - c["z"]) for r in rows]
    ang = [math.degrees(math.atan2(r[3] - c["z"], r[1] - c["x"])) for r in rows]
    swept = sum(((b - a + 180) % 360) - 180 for a, b in zip(ang, ang[1:]))
    hy = s.js(f"E('{hid}').location.y")
    r = rides()
    print("carousel:", {"radius": [round(min(rad), 2), round(max(rad), 2)], "turned": round(swept), "omega": r["carousel"]["omega"]}, flush=True)
    check("...it goes round the pole with you on it", abs(swept) > 60 and max(rad) - min(rad) < 0.6 and abs(sum(rad) / len(rad) - P.CAROUSEL["radius"]) < 0.6,
          (round(swept), round(min(rad), 2), round(max(rad), 2)))
    ys = [rr[2] for rr in rows]
    check("...bobbing up and down as it goes", max(ys) - min(ys) > G.R["BOB"] * 0.8, round(max(ys) - min(ys), 3))
    get_off()
    s.wait(G.R["SPIN"] / G.R["SPIN_UP"] + 1.5)
    r = rides()
    check("...get off and it slows down to a stop", not riding() and r["carousel"]["omega"] == 0, r["carousel"])
    k = dbg(s, "rides kid carousel")
    turned = wait_until(lambda: any(q["ride"] == "carousel" for q in dbg(s, "rides kids")), G.R["ROUNDS"] * 360 / G.R["SPIN"] + G.R["SPIN"] / G.R["SPIN_UP"] + 6, 1.0)
    check("...a kid rides it round and gets off by themselves", k and k["started"] and turned, k)

    # ------------------------------------------------------------------ 7. Rocking Whales
    go(W["boards"]["whale"])
    s.wait(0.5)
    wid = s.js(f"(() => {{ const p = P.Tester.location; return ow.getEntities({{type:'{G.WHALE_ID}'}}).sort((a,b)=>((a.location.x-p.x)**2+(a.location.z-p.z)**2)-((b.location.x-p.x)**2+(b.location.z-p.z)**2))[0].id; }})()")
    s.js(f"(P.Tester.interactWithEntity(E('{wid}')), 1)")
    on = wait_until(lambda: riding() == G.WHALE_ID, 3, 0.2)
    check("Rocking Whales: tapping a whale sits you on it", on, riding())
    tilt = []
    for _ in range(12):
        tilt.append(s.js(f"r3(E('{wid}').getRotation().x)"))
        s.wait(0.15)
    print("whale tilt:", tilt, flush=True)
    check("...it rocks to and fro while you ride", max(tilt) > G.R["ROCK"] * 0.5 and min(tilt) < -G.R["ROCK"] * 0.5, tilt)
    get_off()
    s.wait(2)
    check("...get off and it comes to rest", not riding() and abs(s.js(f"r3(E('{wid}').getRotation().x)")) < 1, s.js(f"r3(E('{wid}').getRotation().x)"))
    k = dbg(s, "rides kid whale")
    done = wait_until(lambda: any(q["ride"] == "whale" for q in dbg(s, "rides kids")), G.R["KID_ROCK"] + 4, 1.0)
    check("...a kid rocks on one and gets off by themselves", k and k["started"] and done, k)

    # ------------------------------------------------------------------ 8. Giant Slide
    s.wait(1)
    go(W["giantStart"], 0.05)
    got_on = wait_until(lambda: riding() == G.SEAT_ID, 3, 0.1)
    check("Giant Slide: stepping onto its top (outside the Play Floor's door) sits you down", got_on, riding())
    s.wait(T["giant"]["ticks"] / 20 + 1.5)
    log = dbg(s, "rides log")
    ok, facts = smooth_path(log["samples"], 0.45)
    print("giant slide ride:", facts, "ticks", log.get("ticks"), flush=True)
    check("...a smooth ride all the way, round the U-turn: no jumps, no sharp turns, faster then slower", ok and log["ok"], facts)
    check("...about 4 to 6 seconds of sliding, down from the Play Floor to the deck", 70 <= log["ticks"] <= 125
          and log["samples"][0][2] - log["samples"][-1][2] > 5, (log["ticks"], log["samples"][0], log["samples"][-1]))
    pl = s.js("v3(P.Tester.location)")
    off = W["giantOff"]
    check("...you get up on the deck by the water, outside the boats' room", not riding() and math.dist(pl, [off["x"], off["y"], off["z"]]) < 1.0, (pl, off))
    k = dbg(s, "rides kid giant")
    done = wait_until(lambda: any(q["ride"] == "giant" for q in dbg(s, "rides kids")), T["giant"]["ticks"] / 20 + 3, 0.5)
    check("...a kid slides down it too", k and k["started"] and done, k)

    # getting off high up: you float down and land unhurt
    s.wait(2)
    hp0 = s.js("hp(P.Tester)")
    go(W["giantStart"], 0.05)
    wait_until(lambda: riding() == G.SEAT_ID, 3, 0.1)
    s.wait(0.9)
    how = get_off()
    eff = s.js("effects(P.Tester)")
    s.wait(5)
    hp1 = s.js("hp(P.Tester)")
    check(f"getting off the Giant Slide high up ({how}): you float down (Slow Falling) and land unhurt",
          any(e[0] == "slow_falling" for e in eff) and hp1 >= hp0 and not riding(), (eff, hp0, hp1))

    # ------------------------------------------------------------------ 10. PASS 2: the aquarium's hooks, kid visitors
    labels = dbg(s, "aquarium buttons") or []
    check("the Aquarium Desk has a Rides button", any(str(q).startswith("Rides") for q in labels), labels)
    for t, k in (("big", "cod"), ("big", "salmon"), ("coral", "clownfish"), ("window", "pufferfish")):
        dbg(s, f"aquarium put {t} {k}")
    s.wait(2)
    sc = dbg(s, "aquarium score")
    check("the rides count in the aquarium's score (a Rides line, and their points)", any("Rides:" in str(x) for x in sc.get("lines", []))
          and sc["points"] >= sum(RIDE[k]["points"] for k in RIDE), (sc.get("lines"), sc["points"]))
    # (the Tester waits on the deck, out of the way)
    s.js(f"(P.Tester.teleport({{x:{site['x'] + 15.5}, y:{site['y'] + 1}, z:{site['z'] + 8.5}}}), 1)")
    tips0 = rides()["saved"].get("tips", 0)
    dbg(s, "rides plan trampoline,whale,carousel,giant")
    kid = dbg(s, "aquarium visitor kid")
    dbg(s, "rides plan off")
    steps = kid.get("steps", []) if kid else []
    check("a kid visitor's plan: the smooth slide instead of the old slide, and the rides", kid and kid.get("ok") and "slide" not in steps
          and "ride_slide" in steps and all(f"ride_{k}" in steps for k in ("trampoline", "whale", "carousel", "giant")), kid)
    want = {"slide", "trampoline", "whale", "carousel", "giant"}

    def kid_rode():
        log = [q for q in dbg(s, "rides visits") if kid and q["no"] == kid["no"]]
        return log if {q["ride"] for q in log if q["what"] == "rode"} >= want else None
    t0 = time.time()
    log = wait_until(kid_rode, 300, 2.0)
    log = log or [q for q in dbg(s, "rides visits") if kid and q["no"] == kid["no"]]
    print("kid visitor's rides:", [(q["ride"], q["what"]) for q in log], f"{time.time() - t0:.0f} s", flush=True)
    for k in ("slide", "trampoline", "whale", "carousel", "giant"):
        check(f"...the kid walks to the {RIDE[k]['name']} and has a go", any(q["ride"] == k and q["what"] == "rode" for q in log),
              [(q["ride"], q["what"]) for q in log if q["ride"] == k])
    kl = dbg(s, "rides log kid:little")
    ok, facts = smooth_path(kl["samples"], 0.45) if kl else (False, None)
    check("...the kid goes down the smooth slide in small steps (sampled every tick: no jumps, faster then slower)", ok and kl["ok"], facts)
    kg = dbg(s, "rides log kid:giant")
    ok, facts = smooth_path(kg["samples"], 0.45) if kg else (False, None)
    check("...and down the Giant Slide the same way", ok and kg["ok"], facts)
    tips = rides()["saved"].get("tips", 0) - tips0
    check(f"...and pays a tip for each ride ({sum(RIDE[k]['tip'] for k in RIDE)} in all)", tips == sum(RIDE[k]["tip"] for k in RIDE), tips)
    gone = wait_until(lambda: not any(q["no"] == kid["no"] for q in s.dump()["aquarium"]["visitors"]), 120, 2.0)
    check("...then goes home (back in at the back door, out through the aquarium)", gone)
    # a broken slide: the kid skips it (the step always ends) and goes home all the same
    # (something of somebody's in a slide square: a hole would be filled again by itself, see "the slide mends itself")
    bp = W["little"][0]
    s.cmd(f"setblock {bp['x']} {bp['y']} {bp['z']} stone")
    s.wait(3)
    kid2 = dbg(s, "aquarium visitor kid")
    t0 = time.time()
    gone = wait_until(lambda: not any(q["no"] == kid2["no"] for q in s.dump()["aquarium"]["visitors"]), 150, 2.0)
    log2 = [(q["ride"], q["what"]) for q in dbg(s, "rides visits") if q["no"] == kid2["no"]]
    check("a broken slide: a kid skips it and still goes home (no kid is ever stuck)", kid2 and kid2.get("ok") and gone
          and ("slide", "rode") not in log2, (kid2.get("steps") if kid2 else None, log2, f"{time.time() - t0:.0f} s"))
    # (the aquarium gives no slide step while its slide is broken; a step made before it broke ends at once: "skipped")
    dbg(s, "rides build")
    ok = wait_until(lambda: not pieces_ok(W["little"]), 15, 1.0)
    check("...and the Rides page's mend puts it back", ok, pieces_ok(W["little"])[:3])
    adult = dbg(s, "aquarium visitor adult")
    check("grown-up visitors don't go on the rides", adult and adult.get("ok") and not any(str(x).startswith("ride_") for x in adult.get("steps", [])), adult)

    # ------------------------------------------------------------------ 9. score, strays, /reload
    sc = dbg(s, "rides score")
    want = sum(RIDE[k]["points"] for k in ("trampoline", "whale", "carousel", "giant"))
    check(f"the rides make visitors like the aquarium more: +{want} points", sc["points"] == want and sc["lines"], sc)
    c = W["carousel"]
    s.js(f"(spawnAt('{G.SEAHORSE_ID}', {c['x'] + 3}, {c['y']}, {c['z']}), spawnAt('{G.SEAT_ID}', {c['x'] - 3}, {c['y']}, {c['z']}), 1)")
    s.wait(7)
    check("a seahorse and a seat nobody knows about are taken away", len(s.js(f"ents('{G.SEAHORSE_ID}')")) == 4 and not s.js(f"ents('{G.SEAT_ID}')"),
          (s.js(f"ents('{G.SEAHORSE_ID}')"), s.js(f"ents('{G.SEAT_ID}')")))
    before = rides()["saved"]
    s.cmd("reload")
    s.wait(9)
    if not s.js("P.Tester ? (P.Tester.isValid ? 1 : 0) : 0"):
        s.js(f"spawn('Tester', {W['boards']['carousel']['x']}, {W['boards']['carousel']['y']}, {W['boards']['carousel']['z']})")
    s.wait(5)
    tags = [t for typ, t in dbg(s, "rides mobs") if typ != G.SEAT_ID]
    check("/reload: every seahorse and whale once (no doubles), nothing extra", sorted(tags) == sorted([f"carousel:{i}" for i in range(4)] + [f"whale:{i}" for i in range(len(P.WHALES))]), tags)
    r = rides()
    check("...what was bought is remembered", r["saved"]["bought"] == before["bought"] and r["saved"]["slide"] == 1, (r["saved"], before))
    errors = s.ocean_errors()
    check("no content-log errors from our packs", not errors, errors[:8])

bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed in {time.time() - t_start:.0f} s")
for n in bad:
    print("  FAILED:", n)
sys.exit(1 if bad else 0)
