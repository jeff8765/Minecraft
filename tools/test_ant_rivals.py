"""Ant Colony tests: rival colonies (scripts/rivals.js, tools/ants/rivals_gen.py).

A throw-away flat world, the Beta APIs experiment and a GameTest simulated player.

Usage: python tools/test_ant_rivals.py [server-folder] [port]
    1  `rival here` digs a whole rival nest: rooms, flag, barrel, their queen (who cannot be hurt or fed)
    2  the raid: walking up to the hole starts it, guards come out in waves and bite, beating every wave wins:
       the barrel fills, Ant Points are paid, the colony is resting (no new raid) and one level tougher
    3  falling in the fight ends the raid (guards go home); so does running away
    4  your colony ants fight rival guards by themselves
    5  colonies dig themselves at their spots in the world, only where the ground suits
A full run takes about 4 minutes.

Things a server test cannot see (check in the real game): how the flag looks, guards pouring out of the hole.
"""
import sys
import time

from ant_bds import AntServer, FLOOR, GROUND

args = sys.argv[1:]
SERVER = args[0] if args else "server_stone"
PORT = int(args[1]) if len(args) > 1 else 19370
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 120 else ''}", flush=True)


def until(s, seconds, fn, every=1.0):
    end = time.time() + seconds
    while True:
        v = fn()
        if v:
            return v
        if time.time() >= end:
            return None
        s.wait(every)


def riv(s):
    return s.dump()["rivals"]


def near(s):
    n = riv(s)["near"]
    return n[0] if n else None


def rival_cmd(s, words):
    for line in s.script("ants:rival", f"{words} Tester", timeout=15):
        if line.startswith("RIVAL"):
            return line[len("RIVAL"):].strip()
    return "?"


def by(s, hole, dx):
    """Stand dx blocks west of the hole, on the hill (the nest runs south under it)."""
    stand(s, hole["x"] + 0.5 - dx, hole["y"] + 0.1, hole["z"] + 0.5)


def stand(s, x, y, z):
    s.js(f"P.Tester.teleport({{x: {x}, y: {y}, z: {z}}})")
    s.wait(0.5)


def mode(s, m):
    s.js(f"P.Tester.runCommand('gamemode {m} @s')")
    s.wait(0.3)


def guards(s):
    return s.js("ow.getEntities({ type: 'ants:ant', tags: ['ants_rival'] }).map((e) => [e.id, e.matches({ families: ['ant_rival'] }), e.nameTag])")


def barrel_items(s, b):
    return s.js(f"(() => {{ const c = ow.getBlock({{x: {b['x']}, y: {b['y']}, z: {b['z']}}})?.getComponent('minecraft:inventory')?.container;"
                f" if (!c) return -1; let n = 0; for (let i = 0; i < c.size; i++) n += c.getItem(i)?.amount ?? 0; return n; }})()")


def hill(s, x0, z0, size, name):
    """A dirt hill with grass on top at y -48 (the flat world is too thin to dig a nest in), filled in pieces."""
    s.cmd(f"tickingarea add {x0} 0 {z0} {x0 + size - 1} 0 {z0 + size - 1} {name}")
    s.wait(3)
    step = 24
    for x in range(x0, x0 + size, step):
        for z in range(z0, z0 + size, step):
            x1, z1 = min(x + step, x0 + size) - 1, min(z + step, z0 + size) - 1
            s.cmd(f"fill {x} -60 {z} {x1} -49 {z1} dirt")
            s.cmd(f"fill {x} -48 {z} {x1} -48 {z1} grass_block")
    s.wait(1)


def kill_until(s, want, seconds=90):
    """Beat every guard that comes out until the raid ends; returns the last raid record."""
    def step():
        s.cmd("kill @e[type=ants:ant,tag=ants_rival]")
        last = riv(s)["last"]
        return last if last and last.get("result") in want else None
    return until(s, seconds, step, every=1.0)


# ---------------------------------------------------------------- part 1: digging one
def part1(s, S):
    hill(s, 80, 80, 48, "hill1")
    stand(s, 104.5, -47, 84.5)
    s.js("P.Tester.setRotation({x: 0, y: 0})")
    s.wait(0.5)
    said = rival_cmd(s, "here bullet")
    check("`rival here` digs a rival colony", "dug its nest" in said, said)
    r = near(s)
    S["r"] = r
    if not r:
        check("...and remembers it", False, riv(s))
        return
    c, hole, b = r["c"], r["hole"], r["barrel"]
    rooms = s.js(f"[blk({c['x']}, {c['y']}, {c['z']}), blk({c['x']}, {c['y'] + 1}, {c['z']}), blk({c['x']}, {c['y'] - 1}, {c['z']})]")
    check("...with a royal chamber underground (the same rooms as your nest)", rooms[0] == rooms[1] == "minecraft:air" and rooms[2] == "minecraft:packed_mud", rooms)
    check("...a barrel in their food store, empty", b["there"] and barrel_items(s, b) == 0, b)
    box = f"{hole['x'] - 4}, {hole['y']}, {hole['z'] - 4}, {hole['x'] + 4}, {hole['y'] + 4}, {hole['z'] + 4}"
    flag = s.js(f"[cnt('minecraft:oak_fence', {box}), cnt('minecraft:black_wool', {box})]")
    check("...a flag by the hole in the kind's colour (bullet ants: black)", flag == [3, 4], flag)
    q = s.js(f"(() => {{ const q = E('{r['queen']}'); return q ? [q.nameTag, q.hasTag('ants_rival'), r3(q.location.y), q.getProperty('ants:type')] : null; }})()")
    check("...and their queen in her chamber", q and q[0] == "Bullet Ant Queen" and q[1] and abs(q[2] - c["y"]) < 0.5, q)
    # nobody can hurt her, and she does not take your food
    mode(s, "survival")
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2)
    hp = s.js(f"bite('{r['queen']}', P.Tester.id, 10)")
    check("the rival queen cannot be hurt", hp == 80, hp)
    mode(s, "creative")


# ---------------------------------------------------------------- part 2: the raid
def part2(s, S):
    r = S.get("r")
    if not r:
        return check("part 2 needs part 1", False)
    hole = r["hole"]
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2)
    by(s, hole, 22)
    s.wait(1)
    rival_cmd(s, "ready")
    mode(s, "survival")
    s.wait(1.5)
    check("standing 22 blocks away starts nothing", not near(s)["raid"])
    # walk (teleport) up to the hole
    by(s, hole, 6)
    raid = until(s, 6, lambda: near(s)["raid"])
    check("walking up to the hole starts the raid", raid and raid["wave"] == 1 and raid["waves"] == 2, raid)
    g = until(s, 6, lambda: guards(s) if len(guards(s)) >= 2 else None)
    check("guards come out of the hole, one after another", g and all(x[1] for x in g), g)
    hurt = until(s, 25, lambda: s.js("hp(P.Tester)") < s.js("P.Tester.getComponent('minecraft:health').effectiveMax"))
    check("...and they bite you", hurt, s.js("hp(P.Tester)"))
    s.cmd("effect Tester resistance 600 4 true")
    s.cmd("effect Tester regeneration 600 2 true")
    before = s.dump()["points"]["points"]
    last = kill_until(s, ("won",))
    check("beat every wave (the last one brings a Royal Guard) and the raid is won", last and last["wave"] == 2, last)
    check("...the guards are gone", not guards(s))
    n = barrel_items(s, r["barrel"])
    check("...their barrel is full of food", n == 19, n)
    after = s.dump()["points"]
    check("...and you get Ant Points (40, plus 15 the first time)", after["points"] - before >= 55, f"{before} -> {after['points']}")
    r2 = near(s)
    check("the colony is resting now (20 minutes) and one level tougher", r2["readyIn"] > 1100 and r2["lvl"] == 2 and r2["wins"] == 1, r2)
    by(s, hole, 30)
    s.wait(1.5)
    by(s, hole, 6)
    s.wait(3)
    check("...so walking up again starts no new raid", not near(s)["raid"] and not guards(s))
    q = s.js(f"E('{r['queen']}')?.nameTag")
    check("their queen gave up", q and "gave up" in q, q)


# ---------------------------------------------------------------- part 3: losing
def part3(s, S):
    r = S.get("r")
    if not r:
        return check("part 3 needs part 1", False)
    hole = r["hole"]
    s.cmd("effect Tester clear")
    rival_cmd(s, "ready")
    by(s, hole, 6)
    raid = until(s, 6, lambda: near(s)["raid"])
    check("level 2: three waves", raid and raid["waves"] == 3, raid)
    until(s, 6, lambda: guards(s))
    s.cmd("kill Tester")
    last = until(s, 6, lambda: (riv(s)["last"] or {}).get("result") == "chased")
    check("falling in the fight ends the raid: the guards chased you off", last, riv(s)["last"])
    s.wait(1)
    check("...and the guards went back in", not guards(s), guards(s))
    s.wait(3)
    s.js("P.Tester.respawn()")
    s.wait(2)
    mode(s, "survival")
    # running away
    s.cmd("scriptevent ants:debug vset GIVE_UP_SECONDS 3 Tester")
    s.cmd("scriptevent ants:debug vset RETRY 0 Tester")
    rival_cmd(s, "ready")
    by(s, hole, 6)
    raid = until(s, 6, lambda: near(s)["raid"])
    check("after a rest the colony can be raided again", raid, near(s))
    by(s, hole, 50)
    last = until(s, 10, lambda: (riv(s)["last"] or {}).get("result") == "left")
    check("running far away ends the raid too", last, riv(s)["last"])
    check("...and the guards went back in", not guards(s), guards(s))
    s.cmd("scriptevent ants:debug vset GIVE_UP_SECONDS 15 Tester")
    s.cmd("scriptevent ants:debug vset RETRY 30 Tester")
    mode(s, "creative")


# ---------------------------------------------------------------- part 4: your ants fight guards
def part4(s, S):
    x, z = 20.5, 40.5
    s.cmd("tickingarea add 0 0 30 40 0 50 fight")
    s.wait(2)
    stand(s, x, FLOOR, z - 12)
    pet = s.js(f"colonyAnt({x}, {FLOOR}, {z}, 'bulldog', P.Tester, 'pet')")
    s.wait(1)
    gid = s.js(f"(() => {{ const e = ow.spawnEntity('ants:ant', {{x: {x + 4}, y: {FLOOR}, z: {z}}}, {{ spawnEvent: 'ants:rival_weaver' }}); e.addTag('ants_rival'); return e.id; }})()")
    start = s.js(f"hp(E('{gid}'))")
    fought = until(s, 20, lambda: s.js(f"(() => {{ const g = E('{gid}'); return !g || hp(g) < {start}; }})()"))
    check("a colony ant fights a rival guard by itself", fought)
    s.js(f"[E('{gid}')?.remove(), E('{pet}')?.remove()]")


# ---------------------------------------------------------------- part 5: colonies in the world
def part5(s, S):
    spots = riv(s)["spots"]
    free = [p for p in spots if not p["rec"]]
    if len(free) < 2:
        return check("two unvisited rival spots near the start", False, spots)
    good, bad = free[0], free[1]
    # a hill at the first spot, plain thin flat ground at the second
    size = 60
    hill(s, good["x"] - size // 2, good["z"] - size // 2, size, "spot1")
    stand(s, good["x"] + 0.5, -47, good["z"] - 50.5)
    rec = until(s, 10, lambda: next((p["rec"] for p in riv(s)["spots"] if p["key"] == good["key"] and p["rec"]), None))
    check("coming near a rival spot digs the colony there (on good ground)", rec and not rec.get("no") and rec.get("k") == good["kind"], rec)
    n = near(s)
    check("...with its queen", n and n["queen"] and s.js(f"!!E('{n['queen']}')"), n)
    s.cmd(f"tickingarea add {bad['x'] - 20} 0 {bad['z'] - 20} {bad['x'] + 20} 0 {bad['z'] + 20} spot2")
    s.wait(3)
    stand(s, bad["x"] + 0.5, FLOOR, bad["z"] - 40.5)
    rec = until(s, 10, lambda: next((p["rec"] for p in riv(s)["spots"] if p["key"] == bad["key"] and p["rec"]), None))
    check("...but not where the ground does not suit (the flat world is too thin)", rec and rec.get("no") == "too_deep", rec)
    sk = s.js(f"ow.getEntities({{ type: 'ants:queen', location: {{x: {bad['x']}, y: {FLOOR}, z: {bad['z']}}}, maxDistance: 40 }}).length")
    check("...no queen there", sk == 0, sk)


with AntServer(SERVER, port=PORT) as s:
    s.cmd("tickingarea add -10 0 -10 40 0 40 start")
    s.cmd("gamerule doDaylightCycle false")
    s.cmd("time set day")
    s.wait(3)
    s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5, 'Creative')")
    s.wait(2)
    for off in ("wild", "bedbugs"):
        s.cmd(f"scriptevent ants:{off} off Tester")
    errors = s.ant_errors()
    check("packs load with no content-log errors", not errors, errors[:6])
    S = {}
    for n, fn in enumerate([part1, part2, part3, part4, part5], 1):
        print(f"--- part {n}", flush=True)
        try:
            fn(s, S)
        except Exception as e:
            check(f"part {n} ran to the end", False, repr(e))
    errors = s.ant_errors()
    check("no script or content errors during the tests", not errors, errors[:8])

passed = sum(ok for _, ok in results)
print(f"\n{passed}/{len(results)} passed")
for name, ok in results:
    if not ok:
        print("  FAILED:", name)
sys.exit(0 if passed == len(results) else 1)
