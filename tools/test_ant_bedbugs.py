"""Ant Colony tests: the restaurant staff room (beds, ladder), the cook going to bed at night, and bedbugs.

A throw-away flat world, the Beta APIs experiment and a GameTest simulated player.

Usage: python tools/test_ant_bedbugs.py [server-folder] [port] [parts]
    parts: any of 1 2 3 (default: all)
      1  the staff room: beds and ladder in every turn of the building, turned the right way, and they stay put
      2  bedtime: the cook sleeps in its bed at night, guards nothing, wakes when you walk up to it (not when you
         crouch), stays up a while, goes back to bed, gets up in the morning; no bed = no sleep
      3  bedbugs: crawl out of restaurant beds and village beds only, bite, pay Ant Points, respect the caps,
         none on Peaceful, natural spawns at night
A full run takes about 5 minutes.

Things a server test cannot see (check these in the real game): the cook lying in the bed the right way round
(head on the pillow, hat off), the "Z z z" over it, the bed colours, what a bedbug looks like and its moves.
"""
import math
import sys
import time

from ant_bds import AntServer, FLOOR, GROUND
from ants import restaurants as T
from ants import restaurants_gen as G
from ants import bedbugs_gen as BG

args = sys.argv[1:]
SERVER = args[0] if args else "server_stone"
PORT = int(args[1]) if len(args) > 1 else 19370
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 3] or [1, 2, 3]
SX, SY, SZ = G.plan_size()
OUT = [(0, 1), (-1, 0), (0, -1), (1, 0)]            # which way the door looks for turn 0, 1, 2, 3
YAW = {(0, 1): 0, (-1, 0): 90, (0, -1): 180, (1, 0): -90}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 90 else ''}", flush=True)


def dbg(s, text, wait=0.4):
    s.cmd(f"scriptevent ants:debug {text} Tester")
    s.wait(wait)


def info(s):
    return s.dump()["restaurants"]


def until(s, seconds, fn, every=1.0):
    end = time.time() + seconds
    while True:
        v = fn()
        if v:
            return v
        if time.time() >= end:
            return None
        s.wait(every)


# ---- the plan, turned (worked out here again, on purpose, to check the script's sums)
def turn(r, lx, lz):
    return [(lx, lz), (SZ - 1 - lz, lx), (SX - 1 - lx, SZ - 1 - lz), (lz, SX - 1 - lx)][r]


def at(site, place):
    dx, dz = turn(site["r"], place[0], place[2])
    return {"x": site["x"] + dx, "y": site["y"] + place[1], "z": site["z"] + dz}


def at_point(site, p):
    fx, fy, fz = p
    dx, dz = [(fx, fz), (SZ - fz, fx), (SX - fx, SZ - fz), (fz, SX - fx)][site["r"]]
    return {"x": site["x"] + dx, "y": site["y"] + fy, "z": site["z"] + dz}


def xyz(p):
    return f"{p['x']}, {p['y']}, {p['z']}"


def stand(s, p, up=0.0, name="Tester"):
    s.js(f"P.{name}.teleport({{x: {p['x'] + 0.5}, y: {p['y'] + up}, z: {p['z'] + 0.5}}})")
    s.wait(0.5)


def sneak(s, on):
    s.js(f"P.Tester.isSneaking = {'true' if on else 'false'}")
    s.wait(0.2)


def mode(s, m):
    s.js(f"P.Tester.runCommand('gamemode {m} @s')")
    s.wait(0.3)


def blk(s, p):
    return s.js(f"blk({xyz(p)})")


def state(s, p, name):
    return s.js(f"blkState({xyz(p)}, '{name}')")


def build_here(s, x, z, d):
    stand(s, {"x": x, "y": FLOOR, "z": z})
    s.js(f"P.Tester.setRotation({{x: 0, y: {YAW[d]}}})")
    s.wait(0.4)
    s.cmd("scriptevent ants:restaurant here Tester")
    s.wait(2.0)
    return info(s)


def outside(site, far=3):
    door = at(site, T.DOOR)
    return {"x": door["x"] + far * OUT[site["r"]][0], "y": door["y"], "z": door["z"] + far * OUT[site["r"]][1]}


def bugs(s):
    return s.js("ow.getEntities({ type: 'ants:bedbug' }).map((e) => [e.id, r3(e.location.x), r3(e.location.y), r3(e.location.z)])")


def clear_bugs(s):
    s.js("ow.getEntities({ type: 'ants:bedbug' }).forEach((e) => e.remove())")
    s.wait(0.3)


def bugs_now(s):
    lines = s.script("ants:bedbugs", "now Tester", timeout=10)
    for line in lines:
        if line.startswith("BEDBUGS"):
            return line[len("BEDBUGS"):].strip()
    return f"? {lines}"


# ---------------------------------------------------------------- part 1: the staff room
def part1(s, S):
    sites = {}
    for (x, z), look in zip(((8, 0), (44, 4), (8, 44), (40, 40)), OUT):
        r = OUT.index((-look[0], -look[1]))
        d = build_here(s, x, z, look)
        site = d["site"] and {k: d["site"][k] for k in "xyzr"}
        sites[r] = site
        if not site:
            check(f"a restaurant was built (turn {r})", False, d["said"])
            continue
        bad = []
        for hx, hy, hz in G.find("H"):
            head, foot = at(site, (hx, hy, hz)), at(site, (hx, hy, hz + 1))
            want_dir = (2 + r) % 4
            got = (blk(s, head), state(s, head, "head_piece_bit"), state(s, head, "direction"),
                   blk(s, foot), state(s, foot, "head_piece_bit"), state(s, foot, "direction"))
            if got != ("minecraft:bed", True, want_dir, "minecraft:bed", False, want_dir):
                bad.append((head, got))
            # the pillow end is `direction` from the foot (tested with a player-placed bed): check it adds up
            step = [(0, 1), (-1, 0), (0, -1), (1, 0)][want_dir]
            if (foot["x"] + step[0], foot["z"] + step[1]) != (head["x"], head["z"]):
                bad.append(("pillow not on the direction side", head, foot, want_dir))
        check(f"two beds upstairs, pillow ends at the back wall (turn {r})", not bad and len(G.find("H")) == 2, bad)
        ladders = [at(site, p) for p in G.find("|")]
        want_face = [3, 4, 2, 5][(0 + r) % 4]
        lad = [(blk(s, p), state(s, p, "facing_direction")) for p in ladders]
        check(f"a ladder from the kitchen up to the staff room, on the back wall (turn {r})",
              len(ladders) == 4 and all(l == ("minecraft:ladder", want_face) for l in lad), lad)
        check(f"the script's bed and sleeping spot agree with the plan (turn {r})",
              d["site"]["beds"] == [at(site, b) for b in G.find("H")] and d["site"]["bed"] is True
              and all(abs(d["site"]["sleep"][k] - at_point(site, G.sleep_spot()["at"])[k]) < 1e-6 for k in "xyz"),
              f"{d['site']['beds']} {d['site']['sleep']} {at_point(site, G.sleep_spot()['at'])}")
    # nothing pops off after the world has had time to update the blocks (a lone bed half or an unsupported ladder would)
    s.wait(3)
    s.cmd(f"setblock {sites[0]['x'] - 2} {FLOOR} {sites[0]['z']} stone")
    s.wait(1)
    left = []
    for r, site in sites.items():
        if site:
            for p in [at(site, q) for q in G.find("H") + G.find("F") + G.find("|")]:
                if blk(s, p) not in ("minecraft:bed", "minecraft:ladder"):
                    left.append((r, p, blk(s, p)))
    check("beds and ladders are still there a few seconds later", not left, left)
    S["sites"] = sites
    S["site"] = sites[2]


# ---------------------------------------------------------------- part 2: bedtime
def cook_info(s):
    return info(s)["cook"]


def part2(s, S):
    site = S["site"]
    stand(s, outside(site))
    mode(s, "creative")
    s.cmd("time set 1000")
    s.wait(3)
    c = cook_info(s)
    post = {"x": at(site, G.find("@")[0])["x"] + 0.5, "z": at(site, G.find("@")[0])["z"] + 0.5}
    check("by day the cook is awake at its grill", c and not c["asleep"] and abs(c["at"][0] - post["x"]) < 0.3 and abs(c["at"][2] - post["z"]) < 0.3, c)

    s.cmd("time set 18000")
    spot = at_point(site, G.sleep_spot()["at"])
    face = at_point(site, G.sleep_spot()["face"])
    want_yaw = math.degrees(math.atan2(-(face["x"] - spot["x"]), face["z"] - spot["z"]))

    def in_bed():
        c = cook_info(s)
        return c if c and c["asleep"] and math.dist(c["at"], [spot["x"], spot["y"], spot["z"]]) < 0.35 else None
    c = until(s, 12, in_bed)
    check("at night the cook goes up to its bed and lies down on it", c, f"{cook_info(s)} spot {spot}")
    c = cook_info(s)
    gap = abs((c["yaw"] - want_yaw + 540) % 360 - 180) if c else 999
    check("...with its feet at the foot end, looking away from the pillow (so it lies along the bed)", gap < 12, f"yaw {c and c['yaw']} want {want_yaw}")
    check("...and says Z z z", c and "Z z z" in (c["tag"] or ""), c and c["tag"])
    s.wait(3)
    c = cook_info(s)
    check("...and stays in bed (it does not roll over or wander off)", c and c["asleep"] and math.dist(c["at"], [spot["x"], spot["y"], spot["z"]]) < 0.35, c)

    # nobody guards the trays: walk in, in full view of the grill, and take some food
    mode(s, "survival")
    sneak(s, False)
    s.cmd("scriptevent ants:restaurant fill Tester")
    s.js("P.Tester.runCommand('clear @s')")
    stand(s, at(site, (4, 1, 5)))
    s.wait(3)
    d = info(s)
    tray = at(site, G.find("d")[0])
    s.js("hold('Tester', 'minecraft:stick', 1)")
    s.js(f"use('Tester', {xyz(tray)})")
    s.wait(1)
    d2 = info(s)
    got = s.js("have(P.Tester)").get("ants:hot_dog", 0)
    check("while the cook sleeps nobody shoos you, and the trays give food", not d["watched"] and d2["shoo"] is None and got == 1,
          f"watched {d['watched']} shoo {d2['shoo']} hot dogs {got}")

    # tiptoe up to the bed: stays asleep. Stand up next to it: it wakes, goes down to the grill, stays up a while
    dbg(s, "restset GRUMPY 6")       # (restset, not rset: that one is the raids' R block now)
    beside = at(site, (3, 5, 2))
    sneak(s, True)
    stand(s, beside)
    sneak(s, True)
    s.wait(2.5)
    c = cook_info(s)
    check("crouching right next to the sleeping cook does not wake it", c and c["asleep"] and info(s)["woke"] is None, c)
    sneak(s, False)
    s.wait(1.0)
    d = info(s)
    c = d["cook"]
    check("standing up next to it wakes it (it says so) and it goes back to its grill",
          d["woke"] and c and not c["asleep"] and abs(c["at"][0] - post["x"]) < 0.3 and abs(c["at"][2] - post["z"]) < 0.3 and c["grumpy"] > 0,
          f"woke {d['woke']} cook {c}")
    check("...and the Z z z is gone", c and not c["tag"], c and c["tag"])
    stand(s, outside(site))
    mode(s, "creative")
    s.wait(3)
    check("it stays up for a while after being woken", not cook_info(s)["asleep"], cook_info(s))
    c = until(s, 10, in_bed)
    check("...then goes back to bed", c, cook_info(s))
    dbg(s, "restset GRUMPY 60")

    s.cmd("time set 23500")
    c = until(s, 8, lambda: (lambda c: c if c and not c["asleep"] and abs(c["at"][0] - post["x"]) < 0.3 else None)(cook_info(s)))
    check("in the morning the cook gets up and goes back to its grill", c, cook_info(s))

    # a restaurant from before the staff room came in (no bed): the cook just stays at its grill all night
    other = S["sites"][0]
    for p in [at(other, q) for q in G.find("H") + G.find("F")]:
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} air")
    check("(test setup: the beds of the other restaurant are gone)",
          all(blk(s, at(other, q)) == "minecraft:air" for q in G.find("H") + G.find("F")))
    s.cmd("time set 18000")
    stand(s, outside(other))
    s.wait(4)
    c = cook_info(s)
    post0 = at(other, G.find("@")[0])
    check("a restaurant without beds: the cook stays awake at its grill all night",
          c and not c["asleep"] and abs(c["at"][0] - (post0["x"] + 0.5)) < 0.3 and abs(c["at"][2] - (post0["z"] + 0.5)) < 0.3, c)
    s.cmd("time set 1000")
    stand(s, outside(site))


# ---------------------------------------------------------------- part 3: bedbugs
def part3(s, S):
    site = S["site"]
    s.cmd("difficulty normal")
    s.cmd("scriptevent ants:bedbugs off Tester")  # (natural spawns stay off until the end of this part)
    mode(s, "creative")
    clear_bugs(s)

    # a summoned bedbug
    bid = s.js(f"summon('ants:bedbug', {site['x'] - 6}.5, {FLOOR}, {site['z'] - 6}.5)")
    s.wait(1)
    hp = s.js(f"hp(E('{bid}'))")
    fam = s.js(f"E('{bid}').matches({{ families: ['monster'] }})")
    check("a bedbug can be summoned; it has its health and counts as a monster", hp == BG.HEALTH and fam, f"hp {hp} monster {fam}")
    clear_bugs(s)

    # out of a restaurant bed
    stand(s, outside(site))
    s.cmd("time set 18000")
    s.wait(2)
    res = bugs_now(s)
    b = bugs(s)
    beds = [at(site, q) for q in G.find("H")]
    on_bed = b and any(abs(b[0][1] - (p["x"] + 0.5)) < 0.6 and abs(b[0][3] - (p["z"] + 0.5)) < 0.6 and abs(b[0][2] - (p["y"] + 0.6)) < 0.7 for p in beds)
    log = s.dump()["bedbugs"]["log"]
    check("a bedbug crawls out of a restaurant bed (the cook makes it a bedbug bed)", on_bed and log and log[-1]["host"] == "ants:cook",
          f"{res} bugs {b} beds {beds} log {log[-1:] if log else log}")
    # the second one from the same bed area, then no more than PER_BED round one bed
    for _ in range(6):
        bugs_now(s)
    n = len(bugs(s))
    check("never more than 2 bugs round one bed (2 beds here: 4 at most)", 2 <= n <= 4, n)
    clear_bugs(s)

    # a lone bed far from any villager or cook: no bugs
    far = {"x": 200, "y": FLOOR, "z": 0}
    s.cmd(f"tickingarea add {far['x'] - 30} 0 {far['z'] - 30} {far['x'] + 30} 0 {far['z'] + 30} bugs_far")
    s.wait(3)
    s.cmd(f"setblock {far['x']} {FLOOR} {far['z']} bed [\"direction\"=2,\"head_piece_bit\"=true]")
    s.cmd(f"setblock {far['x']} {FLOOR} {far['z'] + 1} bed [\"direction\"=2,\"head_piece_bit\"=false]")
    stand(s, {"x": far["x"] + 5, "y": FLOOR, "z": far["z"]})
    s.wait(1)
    res = bugs_now(s)
    check("a bed with no village round it lets no bugs out", "no_village_bed" in res and not bugs(s), f"{res} {bugs(s)}")

    # ...until a villager lives there
    vid = s.js(f"villager({far['x'] + 3}.5, {FLOOR}, {far['z'] + 4}.5)")
    s.wait(1)
    res = bugs_now(s)
    log = s.dump()["bedbugs"]["log"]
    check("a village bed (a villager nearby) lets a bug out", len(bugs(s)) == 1 and log and log[-1]["host"].startswith("minecraft:villager"), f"{res} {log[-1:]}")

    # not right under somebody standing on the bed
    clear_bugs(s)
    stand(s, far, 0.6)
    res = bugs_now(s)
    check("no bug pops out of the bed you are standing on", "player_on_bed" in res and not bugs(s), res)
    stand(s, {"x": far["x"] + 5, "y": FLOOR, "z": far["z"]})

    # it bites
    s.js("P.Tester.runCommand('clear @s')")
    mode(s, "survival")
    s.js("P.Tester.getComponent('minecraft:health').resetToMaxValue()")
    bid = s.js(f"summon('ants:bedbug', {far['x'] + 7}.5, {FLOOR}, {far['z']}.5)")
    full = s.js("hp(P.Tester)")
    bitten = until(s, 15, lambda: s.js("hp(P.Tester)") < full, 0.5)
    check("a bedbug chases a player and bites", bitten, f"health {s.js('hp(P.Tester)')} of {full}")
    mode(s, "creative")

    # beating one as an ant pays Ant Points (it is a monster)
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2)
    before = s.dump()["points"]["points"]
    s.js(f"E('{bid}').applyDamage(50, {{ cause: 'entityAttack', damagingEntity: P.Tester }})")
    s.wait(1.5)
    after = s.dump()["points"]["points"]
    check("beating a bedbug as an ant pays Ant Points", after > before, f"{before} -> {after}")
    clear_bugs(s)

    # none on Peaceful
    s.cmd("difficulty peaceful")
    s.wait(1)
    res = bugs_now(s)
    check("no bedbugs on Peaceful", "peaceful" in res and not bugs(s), res)
    s.cmd("difficulty normal")
    s.wait(1)

    # natural spawns: at night, near the village bed (chance made certain for the test)
    s.cmd("scriptevent ants:bedbugs on Tester")
    dbg(s, "bset NIGHT 1")
    dbg(s, "bset CAP 3")
    s.cmd("time set 18000")
    t0 = time.time()
    first = until(s, 25, lambda: bugs(s), 1)
    check("at night bedbugs crawl out by themselves", first, f"after {time.time() - t0:.0f}s")
    most = 0
    for _ in range(25):
        most = max(most, len([b for b in bugs(s) if math.hypot(b[1] - far["x"] - 5, b[3] - far["z"]) <= 32]))
        s.wait(1)
    check("...but never more than CAP round a player", 1 <= most <= 3, most)
    dbg(s, "bset NIGHT 0.4")
    dbg(s, "bset CAP 4")
    s.cmd("scriptevent ants:bedbugs off Tester")
    clear_bugs(s)
    s.js(f"E('{vid}')?.remove()")


with AntServer(SERVER, port=PORT) as s:
    s.cmd("tickingarea add -10 0 -10 70 0 70 shops")
    s.cmd("gamerule doDaylightCycle false")
    s.cmd("gamerule doMobSpawning true")
    s.wait(3)
    s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5, 'Creative')")
    s.wait(2)
    s.cmd("scriptevent ants:bedbugs off Tester")
    s.cmd("scriptevent ants:wild off Tester")
    S = {}
    for n in [1, 2, 3]:
        if n in PARTS or n == 1:                # (parts 2 and 3 need the restaurants from part 1)
            print(f"---- part {n}", flush=True)
            try:
                {1: part1, 2: part2, 3: part3}[n](s, S)
            except Exception as e:
                check(f"part {n} ran to the end", False, repr(e))
    errors = s.ant_errors()
    check("no script or content errors", not errors, errors[:8])

passed = sum(ok for _, ok in results)
print(f"\n{passed}/{len(results)} passed")
for name, ok in results:
    if not ok:
        print("  FAILED:", name)
sys.exit(0 if passed == len(results) else 1)
