"""Ant Colony tests: nest defenses (the Ant Shop's Defenses page: the nest door and the nest walls).

Same set-up as tools/test_ant_raids.py: a throw-away flat world, the Beta APIs experiment and GameTest
simulated players in Creative (so raiders leave them alone): "Tester" with a colony dug into a dirt hill,
and "Dad", who visits and later digs a second nest that faces another way.

Usage: python tools/test_ant_defenses.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 6 (default: all), e.g.  python tools/test_ant_defenses.py server_mountain 19380 3 4
      1 the shop page, prices, buying in order      2 quiet days: ants and the owner walk through
      3 a raider is held, the door cracks, breaks and is mended; each level holds longer
      4 the Laser Door zaps; you, a visitor and your ants slip through a locked door
      5 walls: only nest wall is swapped, digging in is slower, Crystal Walls send raiders to the door
      6 a nest that faces west (the door is turned), and everything after /reload
A full run takes about 14 minutes.

Things to keep in mind:
  - the colony's clock is stopped ("debug fast 0") and surprise raids are off; a raid runs on real time
  - "debug defset NAME value" changes one of the D numbers at the top of scripts/defenses.js, and
    "debug rset NAME value" one of the raids' R numbers, until the server stops (or /reload)
  - raiders are only held, bitten and zapped while nobody fights them: the parts that time a door first
    send the colony's workers away ("clearAnts()"), and hatch new ones when they need some
  - a simulated player cannot jump up the stair, so it walks DOWN through the door, never up
"""
import re
import sys
import time

from ant_bds import AntServer

args = sys.argv[1:]
SERVER = args[0] if args else "server_mountain"
PORT = int(args[1]) if len(args) > 1 else 19380
PARTS = [int(a) for a in args[2:]] or [1, 2, 3, 4, 5, 6]
results = []

DOORS = [("iron", "Iron Door", 100, 40), ("gold", "Gold Door", 250, 80), ("diamond", "Diamond Door", 500, 140), ("laser", "Laser Door", 900, 200)]
WALLS = [("stone", "Stone Walls", 80, 2), ("iron", "Iron Walls", 200, 3), ("crystal", "Crystal Walls", 450, 5)]
MUD = "minecraft:packed_mud"
LINE = re.compile(r"\[ants\] points (.+?) ok=(\w+) reason=(\S+) points=(-?\d+) ")


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    line = f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 90 else ''}"
    print(line.encode("ascii", "backslashreplace").decode(), flush=True)


def dbg(s, text, wait=0.4, name="Tester"):
    s.cmd(f"scriptevent ants:debug {text} {name}")
    s.wait(wait)


def raid_cmd(s, text, wait=0.8):
    s.cmd(f"scriptevent ants:raid {text} Tester")
    s.wait(wait)


def pts(s, words, name="Tester"):
    """Run /scriptevent ants:points <words> and return its answer line as a dict."""
    start = len(s.log)
    s.send(f"scriptevent ants:points {words} {name}")
    end = time.time() + 10
    while time.time() < end:
        for line in s.log[start:]:
            m = LINE.search(line)
            if m and m.group(1) == name:
                return {"ok": m.group(2) == "true", "reason": m.group(3), "points": int(m.group(4))}
        time.sleep(0.1)
    return {"ok": None, "reason": "no answer", "points": -1}


def level(s, key, n, name="Tester", wait=1.0):
    """Set the door or wall level for free (0 takes it away)."""
    pts(s, f"level {key} {n}", name)
    s.wait(wait)


def defs(s, name="Tester"):
    return s.dump(name)["defenses"]


def door(s, name="Tester"):
    return defs(s, name)["door"]


def raid(s):
    return s.dump()["raid"]


def until(s, seconds, fn, every=0.5):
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
    """A nest in its own words (colony.js buildNest): f = towards the stairs, r = to the right, from the middle of the queen's chamber."""

    def __init__(self, record):
        self.c, self.f, self.r, self.exit, self.depth = record["c"], record["f"], record["r"], record["exit"], record["depth"]

    def at(self, f, r, up=0):
        return (self.c["x"] + f * self.f["x"] + r * self.r["x"], self.c["y"] + up, self.c["z"] + f * self.f["z"] + r * self.r["z"])

    def mid(self, f, r, up=0, lift=0.05):
        x, y, z = self.at(f, r, up)
        return (x + 0.5, y + lift, z + 0.5)

    def pt(self, f, r, up=0.05):
        """A point f blocks towards the stairs and r to the right of the middle of the queen's chamber."""
        return (self.c["x"] + 0.5 + f * self.f["x"] + r * self.r["x"], self.c["y"] + up, self.c["z"] + 0.5 + f * self.f["z"] + r * self.r["z"])

    def rel(self, pos):
        dx, dy, dz = pos[0] - self.c["x"] - 0.5, pos[1] - self.c["y"], pos[2] - self.c["z"] - 0.5
        return (round(dx * self.f["x"] + dz * self.f["z"], 2), round(dx * self.r["x"] + dz * self.r["z"], 2), round(dy, 2))

    def door(self):
        return [self.at(3, 0, 0), self.at(3, 0, 1)]

    def walls(self):
        """The nest wall that gets tougher: the chamber's four walls (not the corners, not the doorways) and both sides of the stair."""
        out = []
        doorways = {(0, -3), (0, 3), (-3, 0), (3, 0)}
        for f in range(-3, 4):
            for r in range(-3, 4):
                if (abs(f) == 3) == (abs(r) == 3):
                    continue
                for up in range(3):
                    if (f, r) in doorways and up < 2:
                        continue
                    out.append(self.at(f, r, up))
        for k in range(1, self.depth):
            for r in (-1, 1):
                for up in (k, k + 1):
                    if up < self.depth:
                        out.append(self.at(3 + k, r, up))
        return out

    def box(self):
        """Everything of the nest below the grass, with a block to spare: (x0, y0, z0, x1, y1, z1)."""
        a, b = self.at(-8, -10, -2), self.at(10, 8, self.depth - 1)
        return tuple(min(a[i], b[i]) for i in range(3)) + tuple(max(a[i], b[i]) for i in range(3))


def changed(s, name):
    """Blocks that differ from keep(name), leaving out what the colony itself puts down (eggs, babies, mess)."""
    return [c for c in s.js(f"changed('{name}')") if not c[4].startswith(("ants:egg", "ants:larva", "ants:pupa", "ants:mess"))]


def blk(s, p):
    return s.js(f"dblk({p[0]}, {p[1]}, {p[2]})")


def put(s, what, pos):
    """Teleport a player (by name) or a mob (by id)."""
    who = f"P.{what}" if what in ("Tester", "Dad") else f"E('{what}')"
    s.js(f"{who}.teleport({{x: {pos[0]}, y: {pos[1]}, z: {pos[2]}}})")


def where(s, n, what):
    """Where a player or mob is, in the nest's words (f, r, y); None when it is gone."""
    p = s.js(f"v3(P.{what}.location)") if what in ("Tester", "Dad") else s.js(f"pos('{what}')")
    return n.rel(p) if p else None


def freeze(s, eid, seconds=600, shield=False):
    """Pin a mob to the spot. shield: nothing can hurt it either (your ants slip out through a locked door to fight
    whatever is on the stair, and a wild ant they beat unlocks the door in the middle of a check)."""
    s.js(f"E('{eid}').addEffect('slowness', {seconds * 20}, {{amplifier: 255, showParticles: false}})")
    if shield:
        s.js(f"E('{eid}').addEffect('resistance', {seconds * 20}, {{amplifier: 255, showParticles: false}})")


def hatch(s, want):
    for _ in range(12):
        have = len(s.dump()["jobs"]["ants"])
        if have >= want:
            return have
        dbg(s, "hatch", 0.6)
    return len(s.dump()["jobs"]["ants"])


def one_raider(s, kind="scouts", keep=1):
    """Start a raid, let wave 1 come out, and keep only `keep` of its raiders. Returns their ids."""
    raid_cmd(s, f"start {kind}")
    raid_cmd(s, "wave", 1.5)

    def out():
        r = raid(s)
        return r if r["state"] == "wave" and r["queued"] == 0 and r["alive"] >= keep else None
    until(s, 15, out, 0.5)
    ids = [x[0] for x in s.js("raiders()")]
    for eid in ids[keep:]:
        s.js(f"E('{eid}').remove()")
    s.wait(0.6)
    return ids[:keep]


def quiet(s):
    """No raid, no raiders."""
    raid_cmd(s, "clear", 1.5)


def lone_wolf(s):
    """Raiders that nobody fights and that never dig in or run away: only the door is in their way."""
    for k in ("DIG_IN 9999", "DIG_IN_SCOUTS 9999", "DIG_IN_LOST 9999", "WAVE_END 9999"):
        dbg(s, "rset " + k, 0.3)


def raids_normal(s):
    for k in ("DIG_IN 10", "DIG_IN_SCOUTS 15", "DIG_IN_LOST 30", "WAVE_END 150", "DIG_IN_EVERY 3", "THIEF_STUCK 25"):
        dbg(s, "rset " + k, 0.3)


def defs_normal(s):
    for k in ("BITE_EVERY 1.5", "BITERS 2", "ZAP_EVERY 2", "REPAIR_AFTER 30", "VISITORS true"):
        dbg(s, "defset " + k, 0.3)


# ---------------------------------------------------------------- part 1: the shop page, prices, buying in order
def part1(s, n):
    d = s.dump()
    df = d["defenses"]
    check("the Ant Shop's first screen has a Defenses button", any(p.startswith("Defenses") for p in d["shop"]["pages"]), d["shop"]["pages"])
    check("'For the colony' still lists its own eight upgrades (the door and the walls are not there)",
          sorted(d["shop"]["upgrades"]) == ["comfy_bed", "drink_room", "jelly", "nest_size", "pantry", "rest_room", "shell", "statue"], list(d["shop"]["upgrades"]))
    check("a player without a colony does not see the Defenses page", s.dump("Dad")["defenses"]["page"]["shown"] is False and s.dump("Dad")["shop"]["pages"] == [],
          s.dump("Dad")["shop"]["pages"])
    check("a new nest has no door and plain mud walls", df["door"] is None and df["walls"]["level"] == 0 and df["walls"]["tough"] == 0 and df["walls"]["plain"] == MUD, df["walls"])
    for p in n.door():
        check(f"...the doorway at the bottom of the stair is open air {p}", blk(s, p)[0] == "minecraft:air", blk(s, p))
    q = df["page"]["quotes"]
    check("the page's prices: the Iron Door 100, Stone Walls 80", q["door"]["cost"] == 100 and q["walls"]["cost"] == 80 and q["door"]["top"] == 4 and q["walls"]["top"] == 3, q)

    pts(s, "set 60")
    b = defs(s)["page"]["buttons"]
    check("with 60 points the buttons say what each costs", b[:2] == ["Nest Door\n§8Iron Door costs 100", "Nest Walls\n§8Stone Walls costs 80"], b)
    r = pts(s, "buy door")
    check("60 points do not buy a 100-point door", r["ok"] is False and r["reason"] == "need_points" and r["points"] == 60 and door(s) is None, r)
    screen = defs(s)["page"]["screens"]["door"]
    check("...and its screen says how many points are missing", any("You need 40 more Ant Points" in line for line in screen), screen)

    pts(s, "set 3000")
    s.js("keep('nest', {}, {}, {}, {}, {}, {})".format(*n.box()))
    b = defs(s)["page"]["buttons"][0]
    check("with enough points the door button says 'Buy: Iron Door for 100'", b == "Nest Door\n§2Buy: Iron Door for 100", b)
    have = 3000
    for i, (key, name, cost, hp) in enumerate(DOORS, start=1):
        r = pts(s, "buy door")
        s.wait(1.2)
        dd = door(s)
        check(f"buying the door, step {i}: the {name} for {cost} points ({hp} strong)",
              r["ok"] and dd and dd["level"] == i and dd["key"] == key and have - r["points"] == cost and dd["hp"] == dd["max"] == hp, (r, dd))
        have = r["points"]
        got = [blk(s, p) for p in n.door()]
        check(f"...your ants put two ants:door_{key} blocks in the doorway: a lower and an upper half, shut and whole",
              [g[0] for g in got] == [f"ants:door_{key}"] * 2 and [g[3] for g in got] == [0, 1] and all(g[1] in (0, 1) and g[2] == 0 and g[4] == 0 for g in got), got)
        if i < len(DOORS):
            b = defs(s)["page"]["buttons"][0]
            nxt = DOORS[i]
            check(f"...and the button offers the next one: the {nxt[1]} for {nxt[2]}", b.startswith(f"{name} ") and b.endswith(f"§2Next: {nxt[1]} for {nxt[2]}"), b)
    r = pts(s, "buy door")
    b = defs(s)["page"]["buttons"][0]
    check("the Laser Door is the last one: nothing more to buy", r["ok"] is False and r["reason"] == "maxed" and r["points"] == have and "The best!" in b, (r, b))
    body = defs(s)["page"]["body"]
    check("the page says which door the nest has, and how strong it is", "Laser Door (200/200)" in body, body)
    diff = changed(s, "nest")
    check("in the whole nest only the two doorway blocks changed", sorted(tuple(c[:3]) for c in diff) == sorted(n.door()), diff[:6])
    check("the door went up without a single enemy: it never locked", door(s)["locks"] == 0 and door(s)["mode"] in (0, 1), door(s))


# ---------------------------------------------------------------- part 2: quiet days
def part2(s, n):
    quiet(s)
    level(s, "door", 1)
    hatch(s, 4)
    put(s, "Tester", n.mid(0, -6))             # the owner waits in the nursery, far from the door
    s.wait(2)
    dd = door(s)
    check("nobody near: the door is shut (the guard whose post is right behind it does not hold it open)", dd["mode"] == 0 and blk(s, n.door()[0])[1] == 0, dd)

    # every worker is sent out to gather: out through the door, back in with food
    dbg(s, "job gather all", 1)
    opens0 = dd["opens"]
    sides, crossings = {}, 0
    end = time.time() + 150
    while time.time() < end and crossings < 3:
        for c in s.js("crew()"):
            f = n.rel(c[5:8])[0]
            side = "in" if f < 2.6 else "out" if f > 3.4 else None
            if side and sides.get(c[0]) not in (None, side):
                crossings += 1
            if side:
                sides[c[0]] = side
        s.wait(0.5)
    dd = door(s)
    check("worker ants walk through the door, out and in again (3 times within 150 seconds)", crossings >= 3, (crossings, sides))
    check("...and it slides open for them", dd["opens"] > opens0, (opens0, dd["opens"]))
    check("...without ever locking", dd["locks"] == 0, dd["locks"])
    f0 = s.dump()["colony"]["food"]
    check("...and the gatherers still bring food home", until(s, 100, lambda: s.dump()["colony"]["food"] > f0, 3), s.dump()["colony"]["food"])
    dbg(s, "job none all", 0.5)
    s.cmd("scriptevent ants:jobs deal Tester")
    s.wait(1)

    # the owner comes down the stair and walks in
    put(s, "Tester", n.mid(6, 0, 3))
    s.wait(1.5)
    s.js("walkTo('Tester', {}, {}, {})".format(*n.mid(1, 0)))
    seen, modes = [], set()
    for _ in range(14):
        seen.append(where(s, n, "Tester")[0])
        modes.add(door(s)["mode"])
        if seen[-1] < 1.5:
            break
        s.wait(0.3)
    check("the owner walks down the stair and through the door into the queen's chamber", seen[-1] < 2.4, seen)
    check("...it slides open as you come near (the blocks show 'open')", 1 in modes, modes)
    put(s, "Tester", n.mid(0, -6))
    check("...and shuts again behind you", until(s, 6, lambda: door(s)["mode"] == 0 and blk(s, n.door()[1])[1] == 0, 0.5), door(s))

    # tapping it tells you how it is doing
    put(s, "Tester", n.mid(1, 0))
    s.wait(0.6)
    s.js("hold('Tester', 'minecraft:stick')")
    s.js("use('Tester', {}, {}, {})".format(*n.door()[0]))
    s.wait(0.6)
    check("tapping an unlocked door does not move you", where(s, n, "Tester")[0] < 2.4, where(s, n, "Tester"))
    put(s, "Tester", n.mid(0, -6))


# ---------------------------------------------------------------- part 3: held, cracked, broken, mended
def part3(s, n):
    quiet(s)
    lone_wolf(s)
    defs_normal(s)
    dbg(s, "defset BITERS 1")
    level(s, "door", 1)
    s.js("clearAnts()")
    put(s, "Tester", n.mid(0, -6))
    q0 = raid(s)["queen_max"]

    rid = one_raider(s)[0]
    dd = door(s)
    check("a raid has begun, but while no raider is in the tunnel the door is not locked", dd["mode"] in (0, 1) and dd["gate"] == 0 and dd["shut"] is True, dd)
    put(s, rid, n.mid(6, 0, 3))                 # on the stair, three steps above the door
    locked = until(s, 3, lambda: door(s)["mode"] == 2, 0.25)
    got = [blk(s, p) for p in n.door()]
    check("a raider steps into the tunnel: the door LOCKS within a second (both blocks solid)", locked and [g[1] for g in got] == [2, 2], (door(s), got))
    s.wait(6)
    p = where(s, n, rid)
    dd = door(s)
    check("the raider is held on the stair side of the door, right in front of it", p and 3.3 < p[0] < 4.6 and dd["gate"] == 1, p)
    check("...and the queen has not been touched", raid(s)["queen"] == q0, raid(s)["queen"])
    check("it chews on the door: 2 off the Iron Door every 1.5 seconds", 26 <= dd["hp"] <= 36 and dd["hp"] % 2 == 0, dd["hp"])
    line = raid(s)["status"]
    check("the raid line shows the door's strength", "Door" in line and "%" in line.split("Door")[1], line)

    # --- cracks (a fresh door, hit by command so the numbers are exact)
    quiet(s)
    dbg(s, "defset REPAIR_AFTER 9999")
    level(s, "door", 1)
    looks = []
    for hit in (9, 2, 10, 10):                  # 31, 29, 19, 9 of 40
        s.cmd(f"scriptevent ants:defenses hit {hit} Tester")
        s.wait(0.7)
        dd = door(s)
        looks.append((dd["hp"], dd["crack"], [blk(s, p)[2] for p in n.door()]))
    check("a battered door shows it: no cracks above 3/4, then 1, 2 and 3 cracks at each quarter lost",
          looks == [(31, 0, [0, 0]), (29, 1, [1, 1]), (19, 2, [2, 2]), (9, 3, [3, 3])], looks)
    s.cmd("scriptevent ants:defenses hit 99 Tester")
    s.wait(0.7)
    dd = door(s)
    got = [blk(s, p) for p in n.door()]
    check("at 0 the door is BROKEN (the blocks stay as wreckage you can walk through)", dd["hp"] == 0 and dd["mode"] == 3 and dd["shut"] is False and [g[1] for g in got] == [3, 3], (dd, got))
    s.cmd("scriptevent ants:defenses mend Tester")
    s.wait(0.7)
    dd = door(s)
    check("mended: whole again, no cracks", dd["hp"] == 40 and dd["crack"] == 0 and dd["mode"] in (0, 1) and blk(s, n.door()[0])[2] == 0, dd)

    # --- every level holds longer (a bite every 0.2 s here instead of every 1.5 s, one raider, the laser's zap switched off)
    dbg(s, "defset BITE_EVERY 0.2")
    dbg(s, "defset ZAP_EVERY 9999")
    rid = one_raider(s)[0]
    times = []
    for i, (key, name, cost, hp) in enumerate(DOORS, start=1):
        freeze(s, rid, 3)
        put(s, rid, n.mid(12, 3, n.depth + 1))  # up on the grass while the new door goes in
        level(s, "door", i, wait=0.8)
        s.cmd("effect @e[tag=ants_raider] clear")
        put(s, rid, n.mid(5, 0, 2))
        t0 = time.time()
        broke = until(s, hp / 10 * 1.6 + 8, lambda: door(s)["mode"] == 3, 0.2)
        times.append(round(time.time() - t0, 1) if broke else None)
        check(f"one raider needs about {hp / 10:.0f} seconds for the {name} ({hp} strong) at this speed",
              broke and hp / 10 * 0.7 <= times[-1] <= hp / 10 * 1.5 + 3, times[-1])
    check("each door holds longer than the one before", None not in times and times == sorted(times) and len(set(times)) == 4, times)
    inside = until(s, 8, lambda: (lambda p: p and p[0] < 2.6)(where(s, n, rid)), 0.5)
    check("the door is down: the raider walks through the wreckage into the queen's chamber", inside, where(s, n, rid))
    check("...and bites the queen", until(s, 10, lambda: raid(s)["queen"] < q0, 0.5), raid(s)["queen"])
    check("the raid line says the door is broken", "Door broken" in raid(s)["status"], raid(s)["status"])

    # --- mending: only after the raid
    dbg(s, "defset REPAIR_AFTER 4")
    s.wait(7)
    dd = door(s)
    check("while the raid is on nobody mends the door", dd["hp"] == 0 and dd["fix"] == 0 and raid(s)["state"] != "idle", (dd["hp"], dd["fix"], raid(s)["state"]))
    raid_cmd(s, "stop", 1)
    t0 = time.time()
    mended = until(s, 12, lambda: door(s)["hp"] == 200, 0.5)
    took = time.time() - t0
    got = [blk(s, p) for p in n.door()]
    check("after the raid your ants mend it for free (4 seconds here, 30 in the game): whole, shut, no cracks",
          mended and 2 <= took <= 9 and door(s)["crack"] == 0 and all(g[1] in (0, 1) and g[2] == 0 for g in got), (round(took, 1), got))
    defs_normal(s)
    raids_normal(s)


# ---------------------------------------------------------------- part 4: the laser, and slipping through
def part4(s, n):
    quiet(s)
    lone_wolf(s)
    defs_normal(s)
    dbg(s, "defset BITERS 1")
    level(s, "door", 4)
    s.js("clearAnts()")
    put(s, "Tester", n.mid(0, -6))
    check("the Laser Door glows (light 10) and has a zap of 2", door(s)["zap"] == 2 and door(s)["key"] == "laser", door(s))

    rid = one_raider(s)[0]
    freeze(s, rid)                              # (it only moves when the test, or the door, moves it)
    put(s, rid, n.mid(12, 3, n.depth + 1))
    s.wait(1)
    hp0 = s.js(f"hp(E('{rid}'))")
    z0 = door(s)["zaps"]
    x, y, z = n.mid(4, 0, 1)                    # the step right in front of the door
    seen = []
    for _ in range(3):
        s.js(f"(S.t = trail('{rid}', 16), E('{rid}').teleport({{x: {x}, y: {y}, z: {z}}}), 1)")
        rows = s.js("S.t")                      # the next 16 ticks, two by two
        seen.append([(n.rel(row[1:4]), row[4]) for row in rows[-2:]])
        s.wait(2.2)
    zaps = door(s)["zaps"] - z0
    check("the Laser Door zaps a raider that steps up to it, every time", zaps == 3, (zaps, seen))
    check(f"...2 damage a zap (the scout had {hp0})", [rows[-1][1] for rows in seen[:2] if rows] == [hp0 - 2, hp0 - 4], seen)
    check("...and throws it two steps back up the stair", all(5.5 <= q[0] <= 6.5 and 2.9 <= q[2] <= 3.6 for rows in seen[:2] for q, _ in rows), seen)
    check("three zaps and the scout is beaten: it never got in", s.js(f"pos('{rid}')") is None and raid(s)["queen"] == raid(s)["queen_max"], (seen[-1], raid(s)["queen"]))
    check("...and the door is hardly scratched (a raider walking back gets one bite in before the next zap)", door(s)["hp"] >= 190, door(s)["hp"])

    # --- slipping through a locked door (no zaps, no bites: the raider just stands in the tunnel)
    quiet(s)
    dbg(s, "defset ZAP_EVERY 9999")
    dbg(s, "defset BITE_EVERY 9999")
    rid = one_raider(s)[0]
    freeze(s, rid)
    put(s, rid, n.mid(6, 0, 3))
    check("a raider stands in the tunnel: the door is locked", until(s, 3, lambda: door(s)["mode"] == 2, 0.25), door(s))
    put(s, "Tester", n.pt(2.4, 0))
    s.wait(1.5)
    check("standing right at your locked door does nothing", where(s, n, "Tester")[0] < 2.6 and door(s)["slipped"] == 0, where(s, n, "Tester"))
    s.js("walkTo('Tester', {}, {}, {})".format(*n.mid(4, 0, 1)))
    out = until(s, 4, lambda: (lambda p: p if p[0] > 3.4 else None)(where(s, n, "Tester")), 0.25)
    check("walk into it: you slip through to the stair side", out and 3.5 <= out[0] <= 4.6 and abs(out[2] - 1) < 0.3, where(s, n, "Tester"))
    check("...and it stays locked for the raider", door(s)["mode"] == 2 and where(s, n, rid)[0] > 3.3, door(s)["mode"])
    s.wait(1.2)
    s.js("walkTo('Tester', {}, {}, {})".format(*n.mid(2, 0)))
    back = until(s, 4, lambda: (lambda p: p if p[0] < 2.6 else None)(where(s, n, "Tester")), 0.25)
    check("walk into it from the stair: you slip back inside", back, where(s, n, "Tester"))
    s.wait(1.2)
    s.js("hold('Tester', 'minecraft:stick')")
    s.js("use('Tester', {}, {}, {})".format(*n.door()[0]))
    out = until(s, 3, lambda: (lambda p: p if p[0] > 3.4 else None)(where(s, n, "Tester")), 0.25)
    check("tapping the locked door slips you through as well", out, where(s, n, "Tester"))
    put(s, "Tester", n.mid(0, -6))

    # a visitor
    put(s, "Dad", n.mid(1, 0))
    s.wait(1.2)
    s.js("walkTo('Dad', {}, {}, {})".format(*n.mid(4, 0, 1)))
    out = until(s, 4, lambda: (lambda p: p if p[0] > 3.4 else None)(where(s, n, "Dad")), 0.25)
    check("a visiting player slips through your door too (VISITORS true)", out, where(s, n, "Dad"))
    dbg(s, "defset VISITORS false")
    put(s, "Dad", n.mid(1, 0))
    s.wait(1.2)
    s.js("walkTo('Dad', {}, {}, {})".format(*n.mid(4, 0, 1)))
    s.wait(3)
    p = where(s, n, "Dad")
    check("with VISITORS false the locked door is a wall to anybody but its owner", p[0] < 3.0, p)
    dbg(s, "defset VISITORS true")
    put(s, "Dad", n.mid(12, 4, n.depth + 1))

    # the colony's own ants
    slipped0 = door(s)["slipped"]
    q = raid(s)["queen"]
    hatch(s, 3)

    def ant_out():
        return [c[0] for c in s.js("crew()") if n.rel(c[5:8])[0] > 3.4 and n.rel(c[5:8])[2] < n.depth]
    got = until(s, 40, lambda: ant_out() if door(s)["slipped"] > slipped0 else None, 0.5)
    check("your ants slip through the locked door to get at the raider on the stair", got, (door(s)["slipped"] - slipped0, [n.rel(c[5:8]) for c in s.js("crew()")]))
    p = where(s, n, rid)
    check("...while the raider never gets past it (the queen is unhurt)", raid(s)["queen"] == q and (p is None or p[0] > 3.3), (p, raid(s)["queen"]))
    quiet(s)
    check("the raid is over and the tunnel empty: the door unlocks", until(s, 6, lambda: door(s)["mode"] in (0, 1), 0.5), door(s)["mode"])
    defs_normal(s)
    raids_normal(s)


# ---------------------------------------------------------------- part 5: walls
def part5(s, n):
    quiet(s)
    defs_normal(s)
    level(s, "door", 0)
    level(s, "walls", 0)
    s.js("clearAnts()")
    put(s, "Tester", n.mid(0, -6))
    cells = n.walls()
    check("70 blocks of nest wall can be made tougher (the queen's four walls and both sides of the stair)",
          len(cells) == 70 and all(blk(s, p)[0] == MUD for p in cells[::7]), len(cells))
    # three things of the player's in that wall: a chest set into it, a hole dug through it, a block of their own
    mine = {n.at(3, 2, 1): "minecraft:chest", n.at(-3, -1, 0): "minecraft:air", n.at(2, 3, 1): "minecraft:cobblestone"}
    for p, what in mine.items():
        s.cmd(f"setblock {p[0]} {p[1]} {p[2]} {what.split(':')[1]}")
    s.wait(0.5)
    s.js("keep('walls', {}, {}, {}, {}, {}, {})".format(*n.box()))
    pts(s, "set 1000")
    have = 1000
    for i, (key, name, cost, slow) in enumerate(WALLS, start=1):
        r = pts(s, "buy walls")
        s.wait(1.2)
        w = defs(s)["walls"]
        check(f"buying walls, step {i}: {name} for {cost} points", r["ok"] and w["level"] == i and w["key"] == key and have - r["points"] == cost and w["slow"] == slow, (r, w))
        have = r["points"]
        diff = changed(s, "walls")
        want = sorted(p for p in cells if p not in mine)
        check(f"...the 67 blocks of plain nest wall, and nothing else, are ants:wall_{key} now",
              sorted(tuple(c[:3]) for c in diff) == want and all(c[3] == "packed_mud" and c[4] == f"ants:wall_{key}" for c in diff) and w["tough"] == 67,
              (len(diff), w["tough"], [c for c in diff if c[4] != f"ants:wall_{key}"][:4]))
    check("the chest in the wall, the hole through it and the player's own block were left alone", all(blk(s, p)[0] == what for p, what in mine.items()),
          [blk(s, p)[0] for p in mine])
    r = pts(s, "buy walls")
    check("Crystal Walls are the last ones", r["ok"] is False and r["reason"] == "maxed", r)
    check("the page says which walls the nest has", "Crystal Walls" in defs(s)["page"]["body"], defs(s)["page"]["body"])
    level(s, "walls", 0)
    check("taking the walls away puts the plain nest wall back, exactly as it was", changed(s, "walls") == [] and defs(s)["walls"]["tough"] == 0, changed(s, "walls")[:5])
    for p in mine:
        s.cmd(f"setblock {p[0]} {p[1]} {p[2]} packed_mud")

    # --- a doorway with something of the player's in it
    hole = n.door()[0]
    s.cmd(f"setblock {hole[0]} {hole[1]} {hole[2]} barrel")
    level(s, "door", 1)
    dd = door(s)
    check("a barrel in the doorway is not touched: the door waits (only its upper half fits)", blk(s, hole)[0] == "minecraft:barrel" and dd["blocked"] is True and dd["shut"] is False
          and blk(s, n.door()[1])[0] == "ants:door_iron", (blk(s, hole), dd))
    s.cmd(f"setblock {hole[0]} {hole[1]} {hole[2]} air")
    check("take the barrel away and the ants put the door in (within 10 seconds)", until(s, 10, lambda: blk(s, hole)[0] == "ants:door_iron" and door(s)["blocked"] is False, 1), blk(s, hole))
    level(s, "door", 0)
    check("taking the door away leaves the doorway open air again", [blk(s, p)[0] for p in n.door()] == ["minecraft:air"] * 2, [blk(s, p) for p in n.door()])

    # --- digging in. The stair is plugged, so every raider stays up on the grass and has to dig; a door stands
    # (it is never bitten here), because raiders that wander off from a nest without one are left alone.
    level(s, "door", 1)
    dbg(s, "defset BITE_EVERY 9999")
    plug = n.at(8, 0, 5)
    s.cmd(f"fill {plug[0]} {plug[1]} {plug[2]} {plug[0]} {plug[1] + 1} {plug[2]} glass")
    for k in ("DIG_IN_SCOUTS 8", "DIG_IN_LOST 0", "DIG_IN_EVERY 1", "WAVE_END 9999"):
        dbg(s, "rset " + k, 0.3)
    times = []
    for lvl in range(3):
        quiet(s)
        level(s, "walls", lvl)
        raid_cmd(s, "start scouts")
        raid_cmd(s, "wave", 0.5)
        t0 = time.time()
        dug = until(s, 45, lambda: raid(s)["dug"] >= 1, 0.4)
        times.append(round(time.time() - t0, 1) if dug else None)
    check("plain walls: a raider that cannot walk in digs itself in after about 8 seconds (as it always did)", times[0] and 7 <= times[0] <= 15, times)
    check("Stone Walls: digging in takes twice as long", times[1] and 15 <= times[1] <= 23 and times[1] > times[0] + 5, times)
    check("Iron Walls: three times as long", times[2] and 23 <= times[2] <= 32 and times[2] > times[1] + 5, times)
    quiet(s)
    s.cmd(f"fill {plug[0]} {plug[1]} {plug[2]} {plug[0]} {plug[1] + 1} {plug[2]} air")

    # --- Crystal Walls and a door: nobody digs in, the diggers are sent to the door
    level(s, "walls", 3)
    level(s, "door", 1)
    sent0 = door(s)["sent"]
    raid_cmd(s, "start scouts")
    raid_cmd(s, "wave", 0.5)
    s.wait(22)
    r, dd = raid(s), door(s)
    spots = [n.rel(x[2:5]) for x in s.js("raiders()")]
    check("Crystal Walls with a door: in 22 seconds nobody dug in", r["dug"] == 0 and r["queen"] == r["queen_max"], (r["dug"], r["queen"]))
    check("...the raiders that could not get in were sent down the tunnel to the door", dd["sent"] > sent0 and any(3.3 < p[0] < 7 and p[2] < n.depth for p in spots), (dd["sent"], spots))
    check("...and the door is locked in front of them", dd["mode"] == 2 and dd["gate"] >= 1, dd)
    quiet(s)

    # --- thieves
    dbg(s, "set food 30")
    dbg(s, "rset THIEF_STUCK 4")
    level(s, "walls", 0)
    raid_cmd(s, "start thieves")
    raid_cmd(s, "wave", 0.5)
    stolen = until(s, 30, lambda: raid(s)["stolen"] > 0, 1)
    check("plain walls: thieves stopped by the door dig through to the food pile (4 seconds each way here)", stolen, raid(s)["stolen"])
    quiet(s)
    dbg(s, "set food 30")
    level(s, "walls", 3)
    raid_cmd(s, "start thieves")
    raid_cmd(s, "wave", 0.5)
    s.wait(25)
    r = raid(s)
    check("Crystal Walls: in 25 seconds no thief got at the food", r["state"] != "idle" and r["stolen"] == 0, (r["state"], r["stolen"]))
    quiet(s)
    s.cmd("effect @e[type=ants:queen] clear")
    defs_normal(s)
    raids_normal(s)


# ---------------------------------------------------------------- part 6: a nest facing west, and /reload
def part6(s, n):
    quiet(s)
    defs_normal(s)
    # Dad digs a nest of his own that runs east-west
    x, y, z = n.exit["x"] + 22, n.exit["y"], n.exit["z"] + 31
    put(s, "Dad", (x + 0.5, y, z + 0.5))
    s.wait(1)
    s.js("P.Dad.setRotation({x: 0, y: 90})")
    s.cmd("scriptevent ants:colony found Dad")
    s.wait(3)
    rec = s.dump("Dad")["colony"].get("nest")
    if not rec:
        check("Dad dug a second nest", False, s.dump("Dad")["colony"])
        return
    m = Nest(rec)
    check("Dad's nest runs east-west (towards the stairs is +x)", m.f == {"x": 1, "z": 0}, m.f)
    dbg(s, "fast 0", name="Dad")
    s.cmd("scriptevent ants:raid off Dad")
    s.js("clearAnts()")                         # (no workers in either nest: they would slip out and knock the wild ants below about)
    level(s, "door", 2, "Dad")
    got = [blk(s, p) for p in m.door()]
    check("his Gold Door stands in HIS doorway, turned a quarter (ants:turn 1)", [g[0] for g in got] == ["ants:door_gold"] * 2 and all(g[4] == 1 for g in got), got)
    mine = (defs(s)["walls"]["tough"], [blk(s, p)[0] for p in n.door()])
    level(s, "walls", 1, "Dad")
    wd = s.dump("Dad")["defenses"]["walls"]
    check("his Stone Walls are round HIS queen", wd["tough"] == 70 and all(blk(s, p)[0] == "ants:wall_stone" for p in m.walls()[::5]), wd)
    check("Tester's nest is as it was", mine == (defs(s)["walls"]["tough"], [blk(s, p)[0] for p in n.door()]), mine)
    put(s, "Dad", m.mid(6, 0, 3))
    s.wait(1)
    s.js("walkTo('Dad', {}, {}, {})".format(*m.mid(1, 0)))
    check("Dad walks through his turned door", until(s, 5, lambda: where(s, m, "Dad")[0] < 2.4, 0.3), where(s, m, "Dad"))
    put(s, "Dad", m.mid(0, -6))
    # an enemy on his stair (a wild ant: no raid needed)
    wild = s.js("mk('ghost', {}, {}, {}, 'wild')".format(*m.mid(6, 0, 3)))
    s.wait(0.3)
    freeze(s, wild, shield=True)
    locked = until(s, 3, lambda: door(s, "Dad")["mode"] == 2, 0.25)
    check("a wild ant on his stair locks it (any enemy does, not only raiders)", locked and [blk(s, p)[1] for p in m.door()] == [2, 2], door(s, "Dad"))
    s.wait(4)
    check("...but only raiders chew on doors", door(s, "Dad")["hp"] == 80, door(s, "Dad")["hp"])
    check("...and the wild ant is still there (shielded from Dad's own ants)", s.js(f"pos('{wild}')") is not None, where(s, m, wild))
    dbg(s, "defset VISITORS false")
    put(s, "Tester", m.mid(1, 0))
    s.wait(1.2)
    s.js("walkTo('Tester', {}, {}, {})".format(*m.mid(4, 0, 1)))
    s.wait(3)
    p = where(s, m, "Tester")
    check("the turned door is solid the right way round: a stranger cannot walk through it", p[0] < 3.0, p)
    dbg(s, "defset VISITORS true")
    put(s, "Tester", m.mid(1, 0))
    s.wait(1.2)
    s.js("walkTo('Tester', {}, {}, {})".format(*m.mid(4, 0, 1)))
    out = until(s, 4, lambda: (lambda p: p if p[0] > 3.4 else None)(where(s, m, "Tester")), 0.25)
    check("...and a welcome visitor slips through it", out, where(s, m, "Tester"))
    s.js(f"E('{wild}')?.remove()")
    check("the wild ant is gone: his door unlocks", until(s, 6, lambda: door(s, "Dad")["mode"] in (0, 1), 0.5), door(s, "Dad")["mode"])
    put(s, "Tester", n.mid(0, -6))

    # --- /reload: a battered Diamond Door and Iron Walls
    level(s, "walls", 2)
    level(s, "door", 3)
    dbg(s, "defset REPAIR_AFTER 9999")
    s.cmd("scriptevent ants:defenses hit 80 Tester")
    s.wait(1)
    before = (door(s)["hp"], door(s)["crack"], defs(s)["walls"]["tough"])
    s.cmd("reload")
    s.wait(8)
    s.js("again('Tester')")
    s.js("again('Dad')")
    dbg(s, "fast 0")
    dbg(s, "fast 0", name="Dad")
    dbg(s, "defset REPAIR_AFTER 9999")
    s.wait(1.5)
    d = defs(s)
    got = [blk(s, p) for p in n.door()]
    check("after /reload: still the Diamond Door, as battered as it was (60 of 140, 2 cracks)",
          before == (60, 2, 70) and d["door"]["level"] == 3 and d["door"]["hp"] == 60 and d["door"]["crack"] == 2 and [g[0] for g in got] == ["ants:door_diamond"] * 2 and [g[2] for g in got] == [2, 2],
          (before, d["door"], got))
    check("...still Iron Walls", d["walls"]["level"] == 2 and d["walls"]["tough"] == 70 and blk(s, n.walls()[0])[0] == "ants:wall_iron", d["walls"])
    check("...the shop still has its Defenses page", any(p.startswith("Defenses") for p in s.dump()["shop"]["pages"]))
    check("...Dad's door and walls are still his", door(s, "Dad")["level"] == 2 and s.dump("Dad")["defenses"]["walls"]["tough"] == 70, door(s, "Dad"))
    wild = s.js("mk('ghost', {}, {}, {}, 'wild')".format(*n.mid(6, 0, 3)))
    s.wait(0.3)
    freeze(s, wild, shield=True)
    check("...the door still locks for an enemy", until(s, 4, lambda: door(s)["mode"] == 2 and blk(s, n.door()[0])[1] == 2, 0.25), door(s))
    s.js(f"E('{wild}')?.remove()")
    dbg(s, "defset REPAIR_AFTER 3")
    check("...and the ants still mend it", until(s, 12, lambda: door(s)["hp"] == 140 and door(s)["crack"] == 0, 0.5), door(s))
    s.js("clearAnts()")
    lone_wolf(s)
    rid = one_raider(s)[0]
    put(s, rid, n.mid(5, 0, 2))
    s.wait(5)
    r = raid(s)
    p = where(s, n, rid)
    check("...and a raid after the reload still meets the door (held, chewing, the raid line shows it)",
          p and p[0] > 3.3 and door(s)["hp"] < 140 and "Door" in r["status"] and r["queen"] == r["queen_max"], (p, door(s)["hp"], r["status"]))
    quiet(s)
    defs_normal(s)
    raids_normal(s)


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("time set noon")
            hill = s.hill(size=48)
            d = s.colony("Tester", "weaver", hill=hill)
            s.cmd("scriptevent ants:wild off Tester")
            s.js("P.Tester.setGameMode('Creative')")
            dbg(s, "fast 0")
            raid_cmd(s, "off")
            n = Nest(d["colony"]["nest"])
            s.js(f"spawn('Dad', {n.exit['x'] + 6.5}, {n.exit['y']}, {n.exit['z'] - 1.5}, 'Creative')")
            s.wait(1)
            s.cmd("scriptevent ants:become bulldog Dad")
            s.wait(2)
            for number, fn in ((1, part1), (2, part2), (3, part3), (4, part4), (5, part5), (6, part6)):
                if number in PARTS:
                    print(f"--- part {number}", flush=True)
                    try:
                        fn(s, n)
                    except Exception as e:      # one broken part should not hide the others
                        check(f"part {number} ran to the end", False, repr(e)[:300])
            errors = [e for e in s.ant_errors() if "[ants] points " not in e]
            check("no content-log errors during the tests", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
        finally:
            passed = sum(ok for _, ok in results)
            print(f"\ndefenses: {passed}/{len(results)} passed")
            for name, ok in results:
                if not ok:
                    print("   FAILED:", name)


if __name__ == "__main__":
    main()
