"""Ant Colony tests, part 3: the ant jobs (guard, gatherer, nurse, cleaner; design/ant_jobs.md section 10).

Same set-up as tools/test_ants.py: a throw-away flat world, the Beta APIs experiment and a GameTest
simulated player. One colony is dug into a dirt hill and every slice of the design is checked on it.

Usage: python tools/test_ant_jobs.py [server-folder] [port] [slices]
    slices: any of 1 2 3 4 5 6 (default: all), e.g.  python tools/test_ant_jobs.py server_cow 19350 3 4
A full run takes about 9 minutes.

Things learned the hard way (keep them in mind when adding tests):
  - a simulated player that teleports no longer keeps the world around it running; the hill has a
    ticking area (ant_bds.hill), so stay on the hill
  - simulated players tap blocks with useItemInSlotOnBlock (the test pack's use()); interactWithBlock fires nothing
  - the colony's clock is stopped with "debug fast 0" and stepped with "debug tick <n> <seconds>", so
    egg / baby / mess timers are exact instead of waiting for real time
"""
import sys
import time

from ant_bds import AntServer

args = sys.argv[1:]
SERVER = args[0] if args else "server_cow"
PORT = int(args[1]) if len(args) > 1 else 19350
SLICES = [int(a) for a in args[2:]] or [1, 2, 3, 4, 5, 6]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 90 else ''}", flush=True)


def dbg(s, text, wait=0.4):
    """/scriptevent ants:debug ... for the test player."""
    s.cmd(f"scriptevent ants:debug {text} Tester")
    s.wait(wait)


def jobs_cmd(s, text, wait=0.4):
    s.cmd(f"scriptevent ants:jobs {text} Tester")
    s.wait(wait)


def jobs(s):
    return s.dump()["jobs"]


def food(s):
    return s.dump()["colony"]["food"]


def until(s, seconds, fn, every=1.0):
    """Poll fn() until it returns something true; that value, or None when time runs out."""
    end = time.time() + seconds
    while True:
        v = fn()
        if v:
            return v
        if time.time() >= end:
            return None
        s.wait(every)


class Nest:
    def __init__(self, record):
        self.r = record
        self.c, self.f, self.rt = record["c"], record["f"], record["r"]
        self.exit, self.pile, self.dump, self.posts, self.cradles = (record[k] for k in ("exit", "pile", "dump", "posts", "cradles"))

    def at(self, ff, rr, up=0):
        """A cell of the nest in the design's C / F / R frame."""
        return {"x": self.c["x"] + ff * self.f["x"] + rr * self.rt["x"], "y": self.c["y"] + up,
                "z": self.c["z"] + ff * self.f["z"] + rr * self.rt["z"]}


def xyz(p):
    return f"{p['x']}, {p['y']}, {p['z']}"


def block(s, p):
    return s.js(f"blk({xyz(p)})")


def stand(s, p):
    """Put the test player in the middle of a cell."""
    s.js(f"P.Tester.teleport({{x: {p['x'] + 0.5}, y: {p['y']}, z: {p['z'] + 0.5}}})")
    s.wait(0.6)


def tap(s, p, item="minecraft:stick", amount=1, sneak=False):
    """The test player taps a block holding `item`. The default is a stick, which stands for "empty
    jaws" (anything that is not food): a simulated player with a really empty hand sends no tap at all."""
    s.js(f"hold('Tester', {repr(item)}, {amount})")
    s.js(f"P.Tester.isSneaking = {'true' if sneak else 'false'}")
    s.wait(0.2)
    s.js(f"use('Tester', {xyz(p)})")
    s.wait(0.6)
    if sneak:
        s.js("P.Tester.isSneaking = false")


def ant_ids(s, job=None):
    return [a["id"] for a in jobs(s)["ants"] if job is None or a["job"] == job]


def clear_brood(s):
    for i in range(6):
        dbg(s, f"brood {i} none", 0.15)


# ---------------------------------------------------------------- slice 1: plumbing + guard
def slice1(s, n):
    d = jobs(s)
    check("the three starter workers took jobs: a gatherer, a nurse and a guard", d["counts"] == [0, 1, 1, 1, 0], d["counts"])
    marks = [block(s, n.exit), block(s, n.pile), block(s, n.dump)] + [block(s, p) for p in n.posts]
    check("the new nest has its trail mark, food pile, rubbish pile and two guard posts",
          marks == ["ants:trail_mark", "ants:food_pile", "ants:rubbish_pile", "ants:guard_post", "ants:guard_post"], marks)
    # every job number sets the ant's properties
    a = d["ants"][0]["id"]
    seen = {}
    for name, job in (("guard", 1), ("gather", 2), ("nurse", 3), ("clean", 4), ("follow", 0)):
        dbg(s, f"job {name} {a}", 0.6)
        st = s.js(f"st('{a}')")
        seen[name] = (st["job"], st["task"])
    check("setJob sets ants:job and ants:task for all five jobs",
          seen == {"guard": (1, 1), "gather": (2, 1), "nurse": (3, 1), "clean": (4, 1), "follow": (0, 0)}, seen)

    # guard: two posts 8 apart in a far corner of the hill (out of reach of the nest's own posts)
    dbg(s, "set J.GUARD_TOO_FAR 99")
    y = n.exit["y"]
    # (far enough that the nest's own indoor post, at z = c.z - 2, is never inside the guard's 16-block search:
    #  with a post at z 110 the guard sometimes saw that one, picked it, and marched off into the nest)
    pa, pb = {"x": 116, "y": y, "z": 111}, {"x": 116, "y": y, "z": 118}
    for p in (pa, pb):
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} ants:guard_post")
    # Make it a guard, give that a second to land, carry it to the test posts, then say "guard" once more.
    # (Its last job was "follow me": carried away too early it hops straight back to its owner. And a guard
    #  that already chose a post at the nest keeps walking to that one until it is told again.
    #  Either way this check used to fail about one run in three.)
    dbg(s, f"job guard {a}", 1)
    s.js(f"E('{a}').teleport({{x: 107.5, y: {y}, z: 112.5}})")
    s.wait(0.5)
    dbg(s, f"job guard {a}")

    def post_near():
        pos = s.js(f"st('{a}')")["pos"]
        return [i for i, p in enumerate((pa, pb)) if abs(pos[0] - p["x"] - 0.5) < 1.5 and abs(pos[2] - p["z"] - 0.5) < 1.5]
    t0 = time.time()
    first = until(s, 20, post_near, 0.5)    # (it takes 12-13 s; the design's 15 s limit leaves too little room for a slow start)
    check("a guard 10 blocks from a post walks to it within 20 seconds", first, f"{time.time() - t0:.0f}s")
    if not first:   # what was it doing instead?
        print("    guard:", s.js(f"st('{a}')"), "events:", s.js(f"evOf('{a}')")[-8:])
        print("    target:", s.js(f"(() => {{ const t = E('{a}').target; return t ? [t.typeId, v3(t.location)] : null }})()"),
              "owner at", s.js("v3(P.Tester.location)"), "posts:", block(s, pa), block(s, pb))
    visited, t0 = set(first or []), time.time()
    while len(visited) < 2 and time.time() - t0 < 90:
        s.wait(1)
        visited.update(post_near())
    check("with two posts 7 blocks apart the guard patrols between them", len(visited) == 2, f"both after {time.time() - t0:.0f}s")

    # friend or stranger? (a tamed ant of another kind is left alone; a wild ant is bitten, even one of the guard's own kind)
    here = s.js(f"st('{a}')")["pos"]
    gx, gz = here[0], here[2]
    friend = s.js(f"mk('ghost', {gx - 4}, {y}, {gz - 3}, 'colony', P.Tester)")
    s.wait(12)
    fr = s.js(f"st('{friend}')")
    check("a guard leaves a tamed ant of another kind alone", fr and fr["hp"] == 6 and fr["tame"], fr)
    s.js(f"E('{friend}').remove()")
    here = s.js(f"st('{a}')")["pos"]
    wild = s.js(f"mk('weaver', {here[0] - 5}, {y}, {here[2] - 3}, 'wild')")
    s.wait(1)
    full = (s.js(f"st('{wild}')") or {}).get("hp")
    hurt = until(s, 20, lambda: (lambda w: w is None or w["hp"] < full)(s.js(f"st('{wild}')")), 1)
    check("a guard bites a wild ant that comes near its post", hurt, f"wild ant started with {full}")
    s.js(f"(() => {{ const w = E('{wild}'); if (w) w.remove(); return 1 }})()")
    for p in (pa, pb):
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} air")
    health = s.js(f"(() => {{ const h = E('{a}').getComponent('minecraft:health'); h.resetToMaxValue(); return h.currentValue }})()")

    # "Everyone follow me!" and "Back to work!"
    dbg(s, "job guard all")
    dbg(s, f"job nurse {a}")
    before = {x["id"]: x["job"] for x in jobs(s)["ants"]}
    jobs_cmd(s, "follow", 1)
    d = jobs(s)
    check("'Everyone follow me!': every ant is on job 0 and remembers its old job",
          all(x["job"] == 0 and x["prev"] == before[x["id"]] for x in d["ants"]), d["ants"])
    px, pz = n.exit["x"] + 9.5, n.exit["z"] - 3.5
    s.js(f"P.Tester.moveToLocation({{x: {px}, y: {y}, z: {pz}}})")

    def all_close():
        p = s.js("v3(P.Tester.location)")
        crew = s.js("crew()")
        return all(abs(r[5] - p[0]) < 6 and abs(r[7] - p[2]) < 6 and abs(r[6] - p[1]) < 4 for r in crew) and crew
    close = until(s, 30, all_close, 2)
    check("the followers come along when the player walks off (out of the nest too)", close, s.js("crew()") if not close else "")
    jobs_cmd(s, "work", 1)
    d = jobs(s)
    check("'Back to work!': every ant has its old job again", {x["id"]: x["job"] for x in d["ants"]} == before, d["ants"])
    s.js(f"P.Tester.moveToLocation({{x: {n.exit['x'] + 0.5}, y: {y}, z: {n.exit['z'] - 1.5}}})")
    dbg(s, "job none all")      # (the next colony tick deals the starter jobs out again)
    s.wait(6)
    check("ants without a job are dealt one on the next colony tick", jobs(s)["counts"] == [0, 1, 1, 1, 0], jobs(s)["counts"])
    return health


# ---------------------------------------------------------------- slice 2: food + gatherer
def slice2(s, n):
    dbg(s, "set J.EGG_COST 999")       # no eggs: nothing but the gatherers changes the food here
    dbg(s, "fast 1")
    clear_brood(s)
    e = n.exit
    plants = [(3, -3, "short_grass"), (-4, -2, "dandelion"), (2, -5, "poppy"), (-2, -6, "short_grass")]
    for dx, dz, plant in plants:
        s.cmd(f"setblock {e['x'] + dx} {e['y']} {e['z'] + dz} {plant}")
    # the player puts food on the pile
    beside = n.at(0, 4)
    stand(s, beside)
    dbg(s, "set food 10")
    tap(s, n.pile, "minecraft:bread", 3)
    f1, hand1 = food(s), s.js("hand('Tester')")
    check("tap the food pile with bread: one goes in, food +5", f1 == 15 and hand1 == "minecraft:breadx2", f"{f1} {hand1}")
    tap(s, n.pile, "minecraft:bread", 2, sneak=True)
    f2, hand2 = food(s), s.js("hand('Tester')")
    check("sneak + tap: the whole stack goes in", f2 == 25 and hand2 == "", f"{f2} {hand2}")
    tap(s, n.pile)
    check("tap with empty jaws only looks (food stays the same)", food(s) == 25)
    tap(s, n.pile, sneak=True)
    inv = s.js("inv(P.Tester)")
    check("sneak + tap with empty jaws takes out a nectar drop for 2 food", food(s) == 23 and "ants:nectar_drop" in inv, f"{food(s)} {inv}")
    tap(s, n.pile, "ants:nectar_drop", 1)
    check("a nectar drop is food worth 2", food(s) == 25, food(s))
    stand(s, {"x": e["x"], "y": e["y"], "z": e["z"] - 2})

    # the gatherer's round trip
    g = ant_ids(s, job=2)[0]
    dbg(s, f"job gather {g}")
    dbg(s, "set food 10")
    steps, carried, t0 = [], {1: set(), 2: set(), 3: set(), 4: set()}, time.time()
    while time.time() - t0 < 90:
        st = s.js(f"st('{g}')")
        if not steps or steps[-1] != st["task"]:
            steps.append(st["task"])
        carried[st["task"]].add(st["carry"])
        if steps[:5] == [1, 2, 3, 4, 1] and len(steps) >= 5:
            break
        s.wait(0.5)
    f3 = food(s)
    check("a gatherer goes out, searches, comes back and stores (task 1 -> 2 -> 3 -> 4 -> 1)", steps[:5] == [1, 2, 3, 4, 1],
          f"{steps} in {time.time() - t0:.0f}s")
    check("...and the food store went up", f3 > 10, f"10 -> {f3}")
    check("...carrying food on the way home (ants:carry is 1 in steps 3 and 4, 0 on the way out)",
          1 in carried[3] and 1 in carried[4] and 0 in carried[1] and 0 in carried[2], carried)
    s.wait(1.5)
    after = s.js(f"st('{g}')")
    check("...and nothing in its jaws after the delivery", after["task"] in (1, 2) and after["carry"] == 0, after)

    # a full store stays full
    cap = s.dump()["colony"]["cap"]
    dbg(s, f"set food {cap}")
    count = lambda: s.js(f"evOf('{g}')").count("ev_deliver")  # noqa: E731
    c0 = count()
    until(s, 80, lambda: count() > c0, 1)
    s.wait(6)
    fill = s.js(f"blkState({xyz(n.pile)}, 'ants:fill')")
    check("a delivery to a full store leaves it at the cap, and the pile looks full", food(s) == cap and fill == 3, f"{food(s)}/{cap} fill {fill}")

    # no plants at all: the gatherer still brings a crumb
    for dx, dz, plant in plants:
        s.cmd(f"setblock {e['x'] + dx} {e['y']} {e['z'] + dz} air")
    dbg(s, "set J.STUCK_SEARCH 12")
    dbg(s, "set food 10")
    dbg(s, f"job gather {g}")
    t0 = time.time()
    rose = until(s, 120, lambda: food(s) > 10, 2)
    check("with no plants anywhere a gatherer still brings home a crumb", rose, f"{time.time() - t0:.0f}s, food {food(s)}")
    dbg(s, "set J.STUCK_SEARCH 40")
    dbg(s, "set J.EGG_COST 5")
    fill = s.js(f"blkState({xyz(n.pile)}, 'ants:fill')")
    # (it was full, level 3, a moment ago; 0 or 1 now depending on how big a crumb the gatherer just brought)
    check("the pile shrinks again when the store is low", fill in (0, 1), fill)


# ---------------------------------------------------------------- slice 3: babies + nurse
def slice3(s, n):
    dbg(s, "fast 0")                    # stop the colony's clock: the test steps it by hand
    dbg(s, "set J.HATCH_MESS_CHANCE 0")
    dbg(s, "set J.EGG_COST 5")
    dbg(s, "mess 0")
    s.js("clearAnts()")
    clear_brood(s)
    dbg(s, "set food 30")
    dbg(s, "set egg_t 20")
    dbg(s, "tick 1 12")
    d = jobs(s)
    c0 = n.cradles[0]
    check("the queen lays an egg pile in the first cradle for 5 food",
          [(b["i"], b["s"]) for b in d["brood"]] == [(0, 0)] and block(s, c0) == "ants:egg_pile" and food(s) == 25,
          f"{d['brood']} {block(s, c0)} food {food(s)}")
    dbg(s, "set J.EGG_COST 999")
    seen = []
    for _ in range(5):
        dbg(s, "tick 1 130")
        seen.append(block(s, c0).replace("ants:", "").replace("minecraft:", ""))
    crew = s.js("crew()")
    check("with no nurse a baby still grows up by itself: egg, hungry larva, larva, cocoon, wiggling cocoon, ant",
          seen == ["larva_hungry", "larva", "pupa", "pupa_ready", "air"] and len(crew) == 1 and food(s) == 23, f"{seen} ants {len(crew)} food {food(s)}")
    s.wait(1)
    newborn = s.js("ants()")
    check("the new ant is the queen's kind and tamed to the player", len(newborn) == 1 and newborn[0]["fam"] == "weaver" and newborn[0]["tame"], newborn)
    check("...and took a job by itself", jobs(s)["counts"] == [0, 0, 1, 0, 0], jobs(s)["counts"])

    # an empty store: the larva waits, it never dies
    dbg(s, "brood 0 1")
    dbg(s, "set food 0")
    dbg(s, "tick 2 130")
    waits = block(s, c0)
    dbg(s, "set food 10")
    dbg(s, "tick 1 130")
    check("a hungry larva waits when the store is empty and eats as soon as there is food",
          waits == "ants:larva_hungry" and block(s, c0) == "ants:larva" and food(s) == 8, f"{waits} -> {block(s, c0)} food {food(s)}")

    # the player looks after the babies
    stand(s, n.at(0, -6))
    c1, c2, c3 = n.cradles[1], n.cradles[2], n.cradles[3]
    dbg(s, "brood 1 1")
    f0 = food(s)
    tap(s, c1, "minecraft:apple", 2)
    rec = [b for b in jobs(s)["brood"] if b["i"] == 1]
    hand = s.js("hand('Tester')")
    check("tap a hungry larva with an apple: it is fed, the apple is used, the store is not",
          block(s, c1) == "ants:larva" and hand == "minecraft:applex1" and food(s) == f0 and rec and rec[0].get("f") == 1,
          f"{block(s, c1)} {hand} food {f0}->{food(s)} {rec}")
    dbg(s, "brood 1 1")
    tap(s, c1)
    check("tap a hungry larva with empty jaws: fed with 2 food from the store", block(s, c1) == "ants:larva" and food(s) == f0 - 2, f"{block(s, c1)} {food(s)}")
    dbg(s, "brood 1 1")
    dbg(s, "set food 1")
    tap(s, c1)
    check("...but not when the store is empty", block(s, c1) == "ants:larva_hungry" and food(s) == 1, f"{block(s, c1)} {food(s)}")
    dbg(s, "set food 20")
    dbg(s, "brood 2 4")
    before = len(s.js("crew()"))
    tap(s, c2)
    s.wait(1)
    crew = s.js("ants()")
    close = [a for a in crew if abs(a["pos"][0] - c2["x"] - 0.5) < 2.5 and abs(a["pos"][2] - c2["z"] - 0.5) < 2.5 and a["tame"]]
    check("tap a wiggling cocoon: a new tamed ant climbs out and the cradle is empty",
          len(crew) == before + 1 and close and block(s, c2) == "minecraft:air", f"{before} -> {len(crew)} {block(s, c2)}")
    dbg(s, "brood 3 0")
    tap(s, c3)
    t1 = [b["t"] for b in jobs(s)["brood"] if b["i"] == 3]
    tap(s, c3)
    t2 = [b["t"] for b in jobs(s)["brood"] if b["i"] == 3]
    check("tending a baby takes 10 seconds off its timer, but only once every 5 seconds", t1 == [10] and t2 == [10], f"{t1} {t2}")
    # the honey dropper does the best thing for each baby near you
    dbg(s, "brood 1 1")
    dbg(s, "brood 2 4")
    dbg(s, "brood 4 3")
    f0, before = food(s), len(s.js("crew()"))
    dbg(s, "dropper 3", 1)
    got = [block(s, c1), block(s, c2), len(s.js("crew()")) - before, f0 - food(s)]
    check("the honey dropper feeds the hungry larva and hatches the wiggling cocoon in one go",
          got == ["ants:larva", "minecraft:air", 1, 1], got)   # (a level 3 dropper feeds for 1 food)

    # one nurse at normal speed
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})
    dbg(s, "fast 1")
    for a in ant_ids(s):
        dbg(s, f"job guard {a}", 0.2)
    nurse = ant_ids(s)[0]
    dbg(s, f"job nurse {nurse}")
    q = n.at(-1, 0)
    s.js(f"E('{nurse}').teleport({{x: {q['x'] + 0.5}, y: {q['y']}, z: {q['z'] + 0.5}}})")
    dbg(s, "brood 5 1")
    f0, t0 = food(s), time.time()
    fed = until(s, 30, lambda: block(s, n.cradles[5]) == "ants:larva", 1)
    check("a nurse walks to a hungry larva and feeds it (2 food)", fed and food(s) == f0 - 2, f"{time.time() - t0:.0f}s food {f0} -> {food(s)}")
    # ...even when she was given the job outside the nest
    s.js(f"E('{nurse}').teleport({{x: {n.exit['x'] + 2.5}, y: {n.exit['y']}, z: {n.exit['z'] - 2.5}}})")
    dbg(s, "brood 5 4")
    t0, before = time.time(), len(s.js("crew()"))
    out = until(s, 75, lambda: len(s.js("crew()")) == before + 1, 1)
    trail = s.js(f"evOf('{nurse}')")[-6:]
    check("a nurse who is outside walks back in and helps a wiggling cocoon hatch", out and block(s, n.cradles[5]) == "minecraft:air",
          f"{time.time() - t0:.0f}s {trail}")

    # a broken baby block is mended
    dbg(s, "fast 0")
    dbg(s, "brood 5 3")
    s.cmd(f"setblock {n.cradles[5]['x']} {n.cradles[5]['y']} {n.cradles[5]['z']} air")
    gone = block(s, n.cradles[5])
    dbg(s, "tick 1 0")
    check("a baby block that gets broken is back after one colony tick", gone == "minecraft:air" and block(s, n.cradles[5]) == "ants:pupa", block(s, n.cradles[5]))

    # the colony stops at 15
    clear_brood(s)
    dbg(s, "brood 0 2")
    dbg(s, "brood 1 2")
    while len(s.js("crew()")) < 13:
        dbg(s, "hatch", 0.3)
    dbg(s, "set J.EGG_COST 5")
    dbg(s, "set food 40")
    dbg(s, "set egg_t 1")
    dbg(s, "tick 2 20")
    d = jobs(s)
    full = len(d["brood"]) == 2 and len(d["ants"]) == 13 and food(s) == 40
    dbg(s, "brood 1 none")
    dbg(s, "tick 1 20")
    d2 = jobs(s)
    check("a colony of 15 (ants + babies) lays no more eggs until there is room", full and len(d2["brood"]) == 2 and food(s) == 35,
          f"brood {len(d['brood'])} ants {len(d['ants'])} then brood {len(d2['brood'])} food {food(s)}")


# ---------------------------------------------------------------- slice 4: mess, mop, cleaner
def slice4(s, n):
    dbg(s, "fast 0")
    dbg(s, "set J.EGG_COST 999")
    dbg(s, "set J.HATCH_MESS_CHANCE 0")
    clear_brood(s)
    dbg(s, "mess 0")
    while len(s.js("crew()")) < 4:
        dbg(s, "hatch", 0.3)
    dbg(s, "job nurse all")
    c = n.c
    box = f"{c['x'] - 10}, {c['y']}, {c['z'] - 12}, {c['x'] + 10}, {c['y'] + 7}, {c['z'] + 8}"
    dbg(s, "set mess_t 1")
    dbg(s, "tick 13 130", 2)
    d = jobs(s)
    in_world = s.js(f"cnt('ants:mess', {box})")
    check("mess appears over time and stops at 10", d["mess"] == 10 and len(d["mess_at"]) == 10, f"{d['mess']} {len(d['mess_at'])}")
    check("every mess lies on a floor cell of the nest", in_world == 10, in_world)
    check("the owner is told about the first mess (and is given the mop when the shop is in)", d["told_mess"] and d["mop_level"] in (0, 1), d["mop_level"])

    # how tidy the nest is changes how fast babies grow
    dbg(s, "set mess_t 99999")
    dbg(s, "mess 0")
    dbg(s, "brood 0 2")
    dbg(s, "set spotless_t 0")
    dbg(s, "tick 1 10")
    tidy_t = [b["t"] for b in jobs(s)["brood"]][0]
    dbg(s, "mess 6")
    dbg(s, "tick 1 10")
    d = jobs(s)
    messy_t = d["brood"][0]["t"] - tidy_t
    check("with 6 messes babies grow at 0.6 of the tidy speed", abs(tidy_t - 10) < 0.01 and abs(messy_t - 6) < 0.01 and d["tidy"] == 0.6, f"{tidy_t} {messy_t}")
    dbg(s, "mess 0")
    dbg(s, "tick 1 30")
    t1 = jobs(s)["tidy"]
    dbg(s, "tick 1 30")
    t2 = jobs(s)["tidy"]
    check("no mess at all for 60 seconds: the nest sparkles (x1.25)", t1 == 1 and t2 == 1.25, f"{t1} {t2}")

    # the mop
    stand(s, n.at(-2, -2))
    m0, m1 = n.at(-2, -2), n.at(-2, -1)
    dbg(s, "mess 2")
    placed = [block(s, m0), block(s, m1)]
    before = jobs(s)
    tap(s, m1)
    untouched = block(s, m1)
    dbg(s, "mop 1", 0.8)
    d = jobs(s)
    check("a level 1 mop swipe cleans the one nearest mess",
          placed == ["ants:mess"] * 2 and [block(s, m0), block(s, m1)] == ["minecraft:air", "ants:mess"]
          and d["stats"].get("mopped", 0) == before["stats"].get("mopped", 0) + 1 and d["dump"] == before["dump"] + 1 and d["mess"] == 1,
          f"{placed} -> {block(s, m0)} {block(s, m1)} {d['stats']} dump {d['dump']}")
    check("tapping a mess with empty jaws leaves it there", untouched == "ants:mess", untouched)
    dbg(s, "mess 1")
    dbg(s, "mop 2", 0.8)
    check("a level 2 mop swipe cleans both", [block(s, m0), block(s, m1)] == ["minecraft:air"] * 2 and jobs(s)["mess"] == 0)
    dbg(s, "mess 1")
    before = jobs(s)
    s.js(f"P.Tester.breakBlock({{x: {m0['x']}, y: {m0['y']}, z: {m0['z']}}})")
    broke = until(s, 8, lambda: block(s, m0) == "minecraft:air", 0.5)
    s.wait(0.5)
    d = jobs(s)
    check("biting a mess away by hand counts as cleaning it", broke and d["stats"]["mopped"] == before["stats"]["mopped"] + 1, d["stats"])
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})

    # one cleaner ant
    cleaner = ant_ids(s)[0]
    dbg(s, f"job clean {cleaner}")
    dbg(s, "set dump 0")
    dbg(s, "mess 3")
    t0 = time.time()
    gone = until(s, 90, lambda: jobs(s)["mess_at"] == [] and jobs(s)["dump"] == 3, 2)
    d = jobs(s)
    check("one cleaner ant mops up 3 messes and carries each to the rubbish pile", gone, f"{time.time() - t0:.0f}s left {len(d['mess_at'])} dump {d['dump']}")
    s.wait(2)
    st = s.js(f"st('{cleaner}')")
    check("...and ends with empty jaws, looking for more", st["carry"] == 0 and st["task"] == 1, st)
    dbg(s, "set dump 12")
    dbg(s, "tick 1 0")
    fill = s.js(f"blkState({xyz(n.dump)}, 'ants:fill')")
    stand(s, n.at(-4, 0))
    tap(s, n.dump)
    inv = s.js("inv(P.Tester)")
    check("a full rubbish pile looks full; tap it to empty it for 3 mushrooms",
          fill == 3 and jobs(s)["dump"] == 0 and "minecraft:brown_mushroomx3" in inv, f"fill {fill} {inv}")
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})


# ---------------------------------------------------------------- slice 5: auto jobs, Jobs page, species
def slice5(s, n):
    dbg(s, "fast 0")
    dbg(s, "set J.EGG_COST 999")
    dbg(s, "set J.HATCH_MESS_CHANCE 0")
    jobs_cmd(s, "auto on")
    clear_brood(s)
    s.js("clearAnts()")
    for _ in range(6):
        dbg(s, "hatch", 0.3)
    d = jobs(s)
    check("six new ants deal themselves 2 guards, 2 gatherers, 1 nurse and 1 cleaner", d["counts"] == [0, 2, 2, 1, 1], d["counts"])
    pinned = [a["id"] for a in d["ants"] if a["job"] == 2][0]
    dbg(s, f"job clean {pinned} pin")
    jobs_cmd(s, "deal")
    d = jobs(s)
    mine = [a for a in d["ants"] if a["id"] == pinned][0]
    check("'Deal the jobs again' leaves an ant alone when the player chose its job", mine["job"] == 4 and mine["pin"] and d["counts"] == [0, 2, 2, 1, 1],
          f"{mine} {d['counts']}")
    text = d["text"]
    check("the Jobs page counts the ants, food, babies and mess", "2 guards, 2 gatherers, 1 nurse, 1 cleaner" in text and "Food:" in text and "Babies:" in text,
          text)
    jobs_cmd(s, "auto off")
    dbg(s, "hatch")
    d = jobs(s)
    check("with 'ants choose their own jobs' off a new ant waits for the player (job 0)", d["counts"][0] == 1 and not d["auto"], d["counts"])
    jobs_cmd(s, "auto on")
    for _ in range(3):
        jobs_cmd(s, "post", 0.3)
    inv = s.js("inv(P.Tester)")
    check("the Jobs page hands out two extra guard posts, not more", jobs(s)["posts_given"] == 2 and "ants:guard_postx2" in inv, inv)
    # species
    ids = ant_ids(s)
    for a in ids[2:]:
        s.js(f"E('{a}').remove()")
    s.cmd("scriptevent ants:become honeypot Tester")
    s.wait(2.5)
    col = s.dump()["colony"]
    check("a honeypot colony of 2 can store 100 food", col["cap"] == 100 and col["kind"] == "honeypot", col["cap"])
    nurse = ids[0]
    dbg(s, f"job nurse {nurse}")
    dbg(s, "set food 20")
    dbg(s, "brood 1 1")
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})
    fed = until(s, 40, lambda: block(s, n.cradles[1]) == "ants:larva", 1)
    check("a honeypot nurse feeds a larva for 1 food instead of 2", fed and food(s) == 19, food(s))
    s.cmd("scriptevent ants:become carpenter Tester")
    s.wait(2.5)
    dbg(s, f"job clean {nurse}")
    dbg(s, "set dump 0")
    dbg(s, "mess 2")
    t0 = time.time()
    gone = until(s, 60, lambda: jobs(s)["mess_at"] == [], 1)
    first_trip = jobs(s)
    check("a carpenter ant cleaner mops two messes at once", gone and first_trip["dump"] <= 1, f"{time.time() - t0:.0f}s dump {first_trip['dump']}")
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2.5)


# ---------------------------------------------------------------- slice 6: lucky food finds
def slice6(s, n):
    dbg(s, "fast 0")
    e = n.exit
    box = f"{e['x'] - 11}, {e['y'] - 2}, {e['z'] - 11}, {e['x'] + 11}, {e['y'] + 2}, {e['z'] + 11}"
    # (finds that turned up by themselves earlier in the run are cleared away first)
    s.cmd(f"fill {box.replace(',', '')} air replace ants:food_find")
    dbg(s, "set find_t 1")
    dbg(s, "tick 1 5")
    one = s.js(f"cnt('ants:food_find', {box})")
    for _ in range(4):
        dbg(s, "set find_t 1")
        dbg(s, "tick 1 5")
    many = s.js(f"cnt('ants:food_find', {box})")
    check("lucky food finds turn up near the nest exit, never more than 2", one == 1 and many == 2, f"{one} {many}")
    # a gatherer carries one home whole
    dbg(s, "set J.EGG_COST 999")
    clear_brood(s)
    g = ant_ids(s)[0]
    dbg(s, "set food 10")
    dbg(s, f"job gather {g}")
    t0 = time.time()
    got = until(s, 90, lambda: food(s) >= 16, 2)
    left = s.js(f"cnt('ants:food_find', {box})")
    check("a gatherer carries a lucky find home whole (6 food)", got and left <= 1, f"{time.time() - t0:.0f}s food {food(s)} finds left {left}")
    dbg(s, f"job guard {g}")
    # the player bites one for nectar drops
    if left == 0:
        dbg(s, "set find_t 1")
        dbg(s, "tick 1 5")
    at = s.js(f"where('ants:food_find', {box})")

    def drops():    # nectar drops the player carries (inv() says "ants:nectar_dropx4" for a stack of 4)
        return sum(int(i.split("x")[-1]) if "x" in i.split(":")[-1].replace("nectar_drop", "") else 1
                   for i in s.js("inv(P.Tester)") if i.startswith("ants:nectar_drop"))
    had = drops()
    if at:
        stand(s, {"x": at[0], "y": at[1], "z": at[2]})
        s.js(f"P.Tester.breakBlock({{x: {at[0]}, y: {at[1]}, z: {at[2]}}})")
        until(s, 8, lambda: s.js(f"blk({at[0]}, {at[1]}, {at[2]})") == "minecraft:air", 0.5)
        s.wait(0.5)
    check("biting a lucky find gives the player 3 nectar drops", at and drops() == had + 3, f"{at} {had} -> {drops()}")
    stand(s, {"x": e["x"], "y": e["y"], "z": e["z"] - 2})


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("time set noon")
            d = s.colony("Tester", "weaver")
            s.cmd("scriptevent ants:wild off Tester")   # no surprise wild ants while testing
            s.cmd("scriptevent ants:raid off Tester")   # ...and no surprise raids (these tests wind the colony's clock on by hours)
            s.cmd("scriptevent ants:debug fset SPROUT_MAX 0 Tester")   # ...and no wild fruit plants for the gatherers to find
            n = Nest(d["colony"]["nest"])
            s.wait(1)
            for number, fn in ((1, slice1), (2, slice2), (3, slice3), (4, slice4), (5, slice5), (6, slice6)):
                if number in SLICES:
                    print(f"--- slice {number}", flush=True)
                    try:
                        fn(s, n)
                    except Exception as e:   # keep going: one broken slice should not hide the others
                        check(f"slice {number} ran to the end", False, repr(e)[:400])
            print("tps:", s.js("tps(5)", timeout=30))
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_jobs_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
