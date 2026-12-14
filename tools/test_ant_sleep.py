"""Ant Colony tests: the Zz bar (getting sleepy), sleeping in a bed, the Resting Room and Comfy Beds.

Same set-up as tools/test_ant_drinks.py (it borrows the helpers of tools/test_ant_jobs.py): a throw-away
flat world, a simulated player who is a weaver ant, one colony dug into a dirt hill.

Usage: python tools/test_ant_sleep.py [server-folder] [port] [slices]
    slices: any of 1 2 3 4 (default: all; 4 needs the room that slice 3 buys)
      1  the bar: off in test worlds until switched on, how fast it empties, the warnings, the hurt at zero
         (every 8 seconds, never below one heart), humans and Creative, the commands, the off switch
      2  a real bed: nothing by day; at night the test player really lies down, the bar fills while it
         sleeps and is full in the morning; comfy beds are faster and give extra hearts
      3  the Resting Room: the price, the room (where, what it is made of, the rest of the nest untouched,
         you can walk in), resting on the leaf beds, Comfy Beds (faster, pillows on the beds), a lost bed
      4  a chest in the way: the room goes to its second and third spot; then the scripts are loaded
         again (/reload) and the bar, the room, the comfy level and the off switch are all still there
A full run takes about 7 minutes.

The sleep clock is stopped (debug sleepset SPEED 0) and stepped by hand (debug sleeptick <n> <seconds>),
so the numbers are exact. Sleepiness is OFF in every test world (the test pack's spawn() does that);
this suite switches it on.
"""
import re
import sys
import time

from ant_bds import AntServer
from test_ant_jobs import SERVER, PORT, results, check, dbg, until, Nest, stand, tap, ant_ids, clear_brood, food, xyz

SLICES = [int(a) for a in sys.argv[3:]] or [1, 2, 3, 4]
ROOM_PRICE, COMFY_PRICES, TIMES = 100, (60, 150), (1, 2, 4)     # the same numbers as tools/ants/shop.py
# the same numbers as the SL block of scripts/sleep.js
FULL, AWAKE_MINUTES, SLEEPY, VERY, HURT_EVERY, FLOOR_HP, BED_RATE, REST_RATE, RESPAWN = 100, 50, 30, 15, 8, 2, 10, 2.5, 40
DRAIN = FULL / (AWAKE_MINUTES * 60)     # Zz lost per second awake
BED, JAR = "ants:leaf_bed", "ants:firefly_jar"
MUD, MOSS = "minecraft:packed_mud", "minecraft:moss_block"
SPOTS = [(0, -1), (1, 0), (-1, 0)]      # (f, r): the same list as SPOTS in scripts/sleep.js
HP = 18                                 # a weaver ant's health

# the one line every ants:points command prints
LINE = re.compile(r"\[ants\] points (.+?) ok=(\w+) reason=(\S+) points=(-?\d+) earned=(-?\d+) tools=(\S+) paid=(-?\d+)")


def J(s, code):
    """Run a snippet in the test pack; an error comes back as text instead of upsetting the next calls."""
    return s.js("(() => { try { return (" + code + ") } catch (e) { return 'ERR ' + e } })()")


def buy_with(s, key, points, name="Tester"):
    """Set the player's Ant Points and try to buy an upgrade in the same breath. -> {ok, reason, points}"""
    start = len(s.log)
    s.send(f"scriptevent ants:points set {points} {name}")
    s.send(f"scriptevent ants:points buy {key} {name}")
    end = time.time() + 10
    while time.time() < end:
        found = [m for m in (LINE.search(line) for line in s.log[start:]) if m and m.group(1) == name]
        if len(found) >= 2:     # the first line answers "set", the second "buy"
            m = found[1]
            return {"ok": m.group(2) == "true", "reason": m.group(3), "points": int(m.group(4))}
        time.sleep(0.1)
    return {"ok": None, "reason": "no answer", "points": -1}


def sl(s, name="Tester"):
    return s.dump(name)["sleep"]


def zz(s, text, name="Tester", wait=0.4):
    """/scriptevent ants:sleep ... for a player."""
    s.cmd(f"scriptevent ants:sleep {text} {name}")
    s.wait(wait)


def tick(s, n=1, seconds=1, wait=0.5):
    """n steps of the sleep clock for the test player, each worth `seconds`."""
    dbg(s, f"sleeptick {n} {seconds}", wait)


def near(a, b, tol=0.02):
    return isinstance(a, (int, float)) and abs(a - b) <= tol


def said(d, *words):
    """Did one of the last things the add-on told the player have all these words in it?"""
    return any(all(w in line for w in words) for line in d["said"])


def blk(s, p):
    return s.js(f"blk({xyz(p)})")


def comfy_of(s, p):
    return s.js(f"blkState({xyz(p)}, 'ants:comfy')")


def hp(s, name="Tester"):
    return s.js(f"hp(P.{name})")


class Room:
    """Where the Resting Room should be for a spot, worked out here from the nest record (not from the add-on)."""

    def __init__(self, n, spot):
        ff, rr = SPOTS[spot]
        self.dx = ff * n.f["x"] + rr * n.rt["x"]
        self.dz = ff * n.f["z"] + rr * n.rt["z"]
        self.nursery = n.at(0, -6)
        self.door, self.mid, self.jar = self.at(3, 0), self.at(5, 0), self.at(6, 0)
        self.beds = [self.at(5, -1), self.at(5, 1), self.at(6, -1), self.at(6, 1)]

    def at(self, t, side, up=0):
        m = self.nursery
        return {"x": m["x"] + t * self.dx - side * self.dz, "y": m["y"] + up, "z": m["z"] + t * self.dz + side * self.dx}

    def box(self, t0, t1, s0, s1, u0, u1):
        a, b = self.at(t0, s0, u0), self.at(t1, s1, u1)
        return [min(a[k], b[k]) for k in "xyz"] + [max(a[k], b[k]) for k in "xyz"]

    def count(self, s, block, *box):
        return s.js(f"cnt('{block}', {', '.join(str(v) for v in self.box(*box))})")

    def record(self, spot):
        return {"spot": spot, "door": self.door, "mid": self.mid, "beds": self.beds, "jar": self.jar}

    def touched(self):
        """Every cell the room is allowed to change: its shell and the two cells of the doorway."""
        cells = {(p["x"], p["y"], p["z"]) for p in (self.at(3, 0, 0), self.at(3, 0, 1))}
        for t in range(4, 8):
            for side in range(-2, 3):
                for up in range(-1, 4):
                    p = self.at(t, side, up)
                    cells.add((p["x"], p["y"], p["z"]))
        return cells


def snapshot(s, n):
    """One letter for every block in a box around the whole nest (see letter() in the test pack)."""
    corners = [n.at(-9, -15, 0), n.at(14, 13, 0)]
    x0, x1 = sorted(p["x"] for p in corners)
    z0, z1 = sorted(p["z"] for p in corners)
    return {(x0 + i, y, z0 + j): ch
            for y in range(n.c["y"] - 2, n.c["y"] + 9)
            for j, row in enumerate(s.js(f"plan({y}, {x0}, {x1}, {z0}, {z1})"))
            for i, ch in enumerate(row)}


def changed(before, after):
    # (grass under the nest's coarse-dirt mound turns to dirt by itself after a while: "g" -> "#" is not a change)
    return {cell: before[cell] + after[cell] for cell in before if before[cell] != after[cell] and before[cell] + after[cell] != "g#"}


def markers(s, n):
    return [blk(s, p) for p in (n.exit, n.pile, n.dump, *n.posts, *n.cradles)]


def walk_in(s, n, room):
    """The test player walks from the middle of the royal chamber into the room. -> (found a whole path, got there, details)"""
    stand(s, n.at(1, 1))
    m = room.mid
    path = s.js(f"walk('Tester', {m['x'] + 0.5}, {m['y']}, {m['z'] + 0.5})")
    t0 = time.time()
    there = until(s, 40, lambda: s.js(f"d3(P.Tester.location, {{x: {m['x'] + 0.5}, y: {m['y']}, z: {m['z'] + 0.5}}})") < 1.2, 0.5)
    where = s.js("v3(P.Tester.location)")
    s.js("P.Tester.stopMoving()")
    return path["full"], bool(there), f"{path} {time.time() - t0:.0f}s at {where}"


def check_room(s, n, room, label, comfy=0):
    """What the room is made of."""
    walls = room.count(s, MUD, 4, 7, -2, 2, -1, 3)
    air = room.count(s, "minecraft:air", 4, 6, -1, 1, 0, 2)
    floor = room.count(s, MOSS, 4, 6, -1, 1, -1, -1)
    beds = [(blk(s, p), comfy_of(s, p)) for p in room.beds]
    door = [blk(s, room.at(3, 0, up)) for up in (0, 1, 2)]
    check(f"{label}: a 3x3x3 room with mud walls, a moss floor, four leaf beds and a firefly jar at the far wall",
          walls == 64 and air == 22 and floor == 9 and beds == [(BED, comfy)] * 4 and blk(s, room.jar) == JAR,
          f"mud {walls}/64 air {air}/22 moss {floor}/9 beds {beds} jar {blk(s, room.jar)}")
    check(f"{label}: a doorway two blocks high through the nursery's wall", door == ["minecraft:air", "minecraft:air", MUD], door)


def fresh(s, value=None, health=HP, hunger=10):
    """A known start: this much Zz, this much health, and too hungry to heal by itself."""
    if value is not None:
        zz(s, f"set {value}", wait=0.3)
    J(s, f"setHunger(P.Tester, {hunger})")
    J(s, f"setHp(P.Tester, {health})")


# ---------------------------------------------------------------- slice 1: the bar
def slice1(s, n):
    e = n.exit
    stand(s, {"x": e["x"] + 5, "y": e["y"], "z": e["z"] + 2})
    d = sl(s)
    check("sleepiness is switched off in a test world (the test pack does that for every test player)", d["on"] is False and d["value"] == FULL, d)
    tick(s, 1, 600)
    d = sl(s)
    check("...and while it is off nobody gets sleepy", d["value"] == FULL and d["said"] == [], f"{d['value']} {d['said']}")
    dbg(s, "sleepset SPEED 0")        # (clock stopped BEFORE switching on, or one real tick slips in between)
    zz(s, "on")
    d = sl(s)
    check("switched on: a new ant has a full Zz bar (100), all ten bars blue",
          d["on"] and d["counts"] and d["value"] == FULL and d["band"] == 3 and d["pips"] == 10 and d["meter"].count("|") == 10 and "§b||||||||||" in d["meter"], d["meter"])

    # how fast it empties
    tick(s, 1, 300)
    d = sl(s)
    check("five minutes awake take 10 of the 100 (a full bar lasts 50 minutes)", near(d["value"], 90) and d["pips"] == 9, d["value"])
    check("...the bar is shown when a bit is lost, and the first time a hint explains it",
          said(d, "Zz", "wide awake") and said(d, "Ants get sleepy too", "Sleep in a bed at night") and d["seen"] is True, d["said"])
    tick(s, 1, 300)
    d2 = sl(s)
    check("...the hint comes only once", near(d2["value"], 80) and not said({"said": d2["said"][len(d["said"]):]}, "Ants get sleepy too"), d2["said"])

    # the warnings
    zz(s, f"set {SLEEPY + 1}")
    tick(s, 1, 60)
    d = sl(s)
    check("at 30 the player is told \"You're getting sleepy...\" and how to rest (no Resting Room yet: a bed, or buy one)",
          near(d["value"], SLEEPY + 1 - 60 * DRAIN) and d["band"] == 2 and said(d, "getting sleepy", "Sleep in a bed at night", "buy a Resting Room") and "§e|||" in d["meter"], d)
    zz(s, f"set {VERY + 1}")
    tick(s, 1, 60)
    d = sl(s)
    check("at 15: \"You are SO sleepy!\"", d["band"] == 1 and said(d, "SO sleepy!", "Sleep in a bed at night") and "§6||" in d["meter"], d["said"])
    tick(s, 1, 60)
    d = sl(s)
    check("...and a reminder a minute later", said(d, "time for bed"), d["said"])

    # zero: it hurts a little, every 8 seconds, down to one heart
    fresh(s, 0.02)
    hurt0 = len(J(s, "S.playerHurt"))
    tick(s, 1, 1)
    d = sl(s)
    check("at zero: \"too sleepy\", and the player is told it never takes the last heart",
          d["value"] == 0 and d["band"] == 0 and said(d, "too sleepy", "never takes your last heart") and d["meter"].count("§8||||||||||") == 1, d)
    check("...nothing hurts in the first seconds", hp(s) == HP and d["hits"] == 0, f"hp {hp(s)} hits {d['hits']}")
    tick(s, 6, 1)
    before = hp(s)
    tick(s, 1, 1)
    d = sl(s)
    check("...after 8 seconds at zero the player loses half a heart", before == HP and hp(s) == HP - 1 and d["hits"] == 1, f"{before} -> {hp(s)} hits {d['hits']}")
    seen = [hp(s)]
    for _ in range(19):
        tick(s, HURT_EVERY, 1, 0.45)
        seen.append(hp(s))
    d = sl(s)
    want = [max(FLOOR_HP, HP - 1 - i) for i in range(20)]
    check("...and half a heart more every 8 seconds, until one heart is left: then it stops", seen == want and d["hits"] == HP - FLOOR_HP, f"{seen} hits {d['hits']}")
    hurts = J(s, "S.playerHurt")[hurt0:]
    check("...every one of those hurts was exactly half a heart", len(hurts) == HP - FLOOR_HP and all(h[0] == "Tester" and h[1] == 1 for h in hurts), hurts[:6])
    deaths = [x for x in J(s, "S.deaths") if x["type"] == "minecraft:player"]
    check("being sleepy never beats the player", not deaths and J(s, "P.Tester.isValid") is True and hp(s) == FLOOR_HP, deaths)
    J(s, "setHp(P.Tester, 2.5)")
    tick(s, HURT_EVERY, 1)
    odd = hp(s)
    J(s, "setHp(P.Tester, 10)")
    J(s, "P.Tester.addEffect('resistance', 400, {amplifier: 3})")
    tick(s, HURT_EVERY, 1)
    hard = hp(s)
    J(s, "P.Tester.removeEffect('resistance')")
    check("a player with one and a quarter hearts goes to exactly one heart; a hard shell (Resistance) changes nothing", odd == FLOOR_HP and hard == 9, f"{odd} {hard}")
    dbg(s, "sleepset SLOW_AT_ZERO 1")
    tick(s, 1, 1)
    slow = J(s, "amp('Tester', 'slowness')")
    dbg(s, "sleepset SLOW_AT_ZERO 0")
    J(s, "P.Tester.removeEffect('slowness')")
    tick(s, 1, 1)
    check("no slowness at zero (the SLOW_AT_ZERO switch would give Slowness I)", slow == 0 and J(s, "amp('Tester', 'slowness')") == -1, slow)

    # who it is for
    fresh(s, 50)
    hits = sl(s)["hits"]
    s.cmd("scriptevent ants:become human Tester")
    s.wait(2)
    tick(s, 1, 600)
    human = sl(s)
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2.5)
    J(s, "P.Tester.setGameMode('Creative')")
    s.wait(0.5)
    tick(s, 1, 600)
    creative = sl(s)
    J(s, "P.Tester.setGameMode('Survival')")
    s.wait(0.5)
    tick(s, 1, 60)
    back = sl(s)
    check("a human and an ant in Creative don't get sleepy; back in Survival the ant does",
          human["value"] == 50 and human["counts"] is False and creative["value"] == 50 and creative["counts"] is False and near(back["value"], 48) and back["hits"] == hits,
          f"human {human['value']} creative {creative['value']} survival {back['value']}")

    # the real clock
    zz(s, "set 60")
    dbg(s, "sleepset SPEED 30", 0)
    s.wait(4)
    dbg(s, "sleepset SPEED 0")
    lost = 60 - sl(s)["value"]
    check("the bar also goes down by itself, once a second (4 seconds at 30 times the speed: about 4)", 2 <= lost <= 8, lost)

    # the commands and the off switch
    zz(s, "set 5")
    a = sl(s)
    zz(s, "status")
    b = sl(s)
    zz(s, "fill")
    c = sl(s)
    check("'sleep set 5', 'sleep status' and 'sleep fill' work",
          a["value"] == 5 and said(b, "5 of 100", "SO sleepy", "Beds: Leaf Bed", "Resting Room: no") and c["value"] == FULL and said(c, "Wide awake"), f"{a['value']} {b['said'][-1:]} {c['value']}")
    fresh(s, 0, health=10)
    tick(s, 1, 1)
    hits = sl(s)["hits"]
    zz(s, "off")
    tick(s, 3, HURT_EVERY)
    off = sl(s)
    zz(s, "on")
    tick(s, 1, HURT_EVERY)
    on = sl(s)
    check("'sleep off' stops it for the world (no hurt at zero, the bar stands still); 'sleep on' starts it again",
          off["on"] is False and off["hits"] == hits and off["value"] == 0 and on["on"] is True and on["hits"] == hits + 1 and hp(s) == 9, f"off {off['hits']} on {on['hits']} was {hits} hp {hp(s)}")

    # beaten while too sleepy: back with a bit of rest
    s.js(f"spawn('Napper', {e['x'] + 7.5}, {e['y']}, {e['z'] + 2.5})")
    s.wait(2)
    s.cmd("scriptevent ants:become weaver Napper")
    s.wait(2)
    zz(s, "on", "Napper")
    zz(s, "set 0", "Napper")
    s.cmd("kill Napper")
    s.wait(1.5)
    r = J(s, "P.Napper.respawn()")
    s.wait(2.5)
    d = sl(s, "Napper")
    check("a player who comes back after being beaten has 40 Zz, not zero", d["value"] == RESPAWN, f"{r} {d['value']}")
    J(s, "P.Napper.disconnect()")
    s.wait(1)
    fresh(s, FULL, hunger=20)


# ---------------------------------------------------------------- slice 2: a real bed
def night(s):
    s.cmd("time set 13000")
    s.wait(1)


def sleep_once(s, bed, start=20):
    """Night falls, the player lies down with `start` Zz, the clock makes one step, the player sleeps till morning,
    the clock makes one more step. -> (lay down?, Zz after the step in bed, dump after waking, woke in the morning?)"""
    for effect in ("absorption",):
        J(s, f"P.Tester.removeEffect('{effect}')")
    night(s)
    zz(s, f"set {start}", wait=0.3)
    tick(s, 1, 0, 0.3)        # (a step worth no time, so the clock knows the player was up before lying down)
    J(s, f"lie('Tester', {xyz(bed)})")
    s.wait(1.2)
    lying = J(s, "asleep('Tester')")
    tick(s, 1, 1, 0.3)
    in_bed = sl(s)
    woke = until(s, 15, lambda: J(s, "asleep('Tester')")[0] is False, 0.5)
    morning = J(s, "asleep('Tester')")
    tick(s, 1, 1, 0.3)
    return lying, in_bed, sl(s), bool(woke) and morning[1] < 2000


def slice2(s, n):
    e = n.exit
    spot = {"x": e["x"] + 5, "y": e["y"], "z": e["z"] + 2}
    stand(s, spot)
    J(s, "P.Tester.setRotation({x: 0, y: 0})")
    fresh(s, FULL, hunger=20)
    bed = {"x": e["x"] + 7, "y": e["y"], "z": e["z"] + 2}
    J(s, "hold('Tester', 'minecraft:bed', 1)")
    J(s, f"P.Tester.useItemInSlotOnBlock(0, {{x: {bed['x']}, y: {bed['y'] - 1}, z: {bed['z']}}}, mc.Direction.Up)")
    s.wait(1)
    check("(set-up) the test player put a bed on the hill", blk(s, bed) == "minecraft:bed", blk(s, bed))
    J(s, "hold('Tester', 'minecraft:stick', 1)")

    # by day
    s.cmd("time set noon")
    zz(s, "set 20")
    tick(s, 1, 0, 0.3)
    J(s, f"lie('Tester', {xyz(bed)})")
    s.wait(1)
    lying = J(s, "asleep('Tester')")
    tick(s, 1, 60)
    d = sl(s)
    check("by day a bed does nothing: the player can't lie down and the bar keeps going down", lying[0] is False and near(d["value"], 18) and d["resting"] is None, f"{lying} {d['value']}")

    # at night, plain beds
    lying, in_bed, after, morning = sleep_once(s, bed)
    check("at night the test player really lies down in the bed", lying[0] is True and in_bed["resting"] == "bed", f"{lying} {in_bed['resting']}")
    check("...a second in bed gives 10 Zz, and nothing hurts while asleep", near(in_bed["value"], 20 + BED_RATE) and said(in_bed, "Good night"), f"{in_bed['value']} {in_bed['said'][-2:]}")
    check("...the night passes, the player wakes up in the morning with a FULL bar and is told so",
          morning and after["value"] == FULL and after["resting"] is None and said(after, "Wide awake"), f"morning {morning} {after['value']} {after['said'][-2:]}")
    check("...a plain bed gives no extra hearts", J(s, "amp('Tester', 'absorption')") == -1 and not said(after, "Well rested"))

    # comfy beds
    got = {}
    for level in (1, 2):
        zz(s, f"comfy {level}")
        lying, in_bed, after, morning = sleep_once(s, bed)
        got[level] = (lying[0], in_bed["value"], in_bed["times"], after["value"], morning, J(s, "amp('Tester', 'absorption')"), said(after, "Well rested", f"{level * 2} extra hearts"))
    want = {1: (True, 20 + BED_RATE * 2, 2, FULL, True, 0, True), 2: (True, 20 + BED_RATE * 4, 4, FULL, True, 1, True)}
    check("Comfy Beds make a real bed 2 and 4 times as fast, and after a night in one you are 'well rested': 2 and 4 extra hearts", got == want, f"{got} wanted {want}")
    # a top-up is not a good rest
    J(s, "P.Tester.removeEffect('absorption')")
    lying, in_bed, after, morning = sleep_once(s, bed, start=90)
    check("...but not after a short top-up (the bar was at 90)", after["value"] == FULL and J(s, "amp('Tester', 'absorption')") == -1, f"{after['value']} {after['said'][-2:]}")
    zz(s, "comfy 0")
    s.cmd("time set noon")
    s.cmd(f"setblock {bed['x']} {bed['y']} {bed['z']} air")
    fresh(s, FULL, hunger=20)


# ---------------------------------------------------------------- slice 3: the Resting Room and Comfy Beds
def slice3(s, n):
    room = Room(n, 0)
    box = room.box(-2, 9, -6, 6, -2, 4)
    d = sl(s)
    ups = s.dump()["shop"]["upgrades"]
    r, c = ups.get("rest_room", {}), ups.get("comfy_bed", {})
    check("the Ant Shop's colony page has a Resting Room for 100 and Comfy Beds (two levels, the first for 60)",
          r.get("cost") == ROOM_PRICE and r.get("level") == 0 and r.get("top") == 1 and r.get("kind") == "colony"
          and c.get("cost") == COMFY_PRICES[0] and c.get("level") == 0 and c.get("top") == 2 and c.get("kind") == "self", f"{r} {c}")
    check("a new colony has no Resting Room", d["unlocked"] is False and d["room"] is None and d["has_room"] is False and s.js(f"cnt('{BED}', {', '.join(str(v) for v in box)})") == 0, d)

    # buying
    before = snapshot(s, n)
    marks, food0, ants0 = markers(s, n), food(s), len(ant_ids(s))
    bad = buy_with(s, "rest_room", ROOM_PRICE - 1)
    d = sl(s)
    check("99 Ant Points can't buy the 100-point Resting Room: nothing is taken, nothing is dug",
          bad["ok"] is False and bad["reason"] == "need_points" and bad["points"] == ROOM_PRICE - 1 and d["unlocked"] is False and d["room"] is None, f"{bad} {d['room']}")
    ok = buy_with(s, "rest_room", ROOM_PRICE)
    s.wait(1)
    d = sl(s)
    check("100 Ant Points buy it: the points are gone, the Resting Room is unlocked and the player remembers it",
          ok["ok"] and ok["points"] == 0 and d["unlocked"] and d["has_room"], f"{ok} {d['unlocked']} {d['has_room']}")
    again = buy_with(s, "rest_room", 500)
    check("it can only be bought once", again["ok"] is False and again["reason"] == "maxed" and again["points"] == 500, again)

    # the room
    check("the room is dug beyond the nursery, and the colony remembers where", d["room"] == room.record(0), f"{d['room']} wanted {room.record(0)}")
    check_room(s, n, room, "the room")
    after = snapshot(s, n)
    diff = changed(before, after)
    outside = {cell: v for cell, v in diff.items() if cell not in room.touched()}
    doorway = [diff.get((p["x"], p["y"], p["z"])) for p in (room.at(3, 0, 0), room.at(3, 0, 1))]
    check("digging it changed nothing outside its own walls and doorway (rooms, stairs and the hill are as before)",
          not outside and doorway == ["M.", "M."] and len(diff) > 30, f"{len(diff)} changed, outside: {dict(list(outside.items())[:6])} doorway {doorway}")
    check("the cradles, the food pile, the rubbish pile, the trail mark and the guard posts are still there, and so are the food and the ants",
          markers(s, n) == marks and food(s) == food0 and len(ant_ids(s)) == ants0, f"{markers(s, n)} food {food0}->{food(s)} ants {ants0}->{len(ant_ids(s))}")
    full, there, detail = walk_in(s, n, room)
    check("the room is joined to the nest: the player finds a path from the queen's chamber, through the nursery, and walks in", full and there, detail)

    # resting
    fresh(s, 20)
    stand(s, room.mid)
    tick(s, 1, 0, 0.2)
    tick(s, 1, 1)
    d = sl(s)
    check("in the middle of the room (next to the beds) a second of rest gives 2.5 Zz", near(d["value"], 20 + REST_RATE) and d["resting"] == "leaf" and said(d, "snuggle", "Leaf Bed"), f"{d['value']} {d['resting']} {d['said'][-2:]}")
    got = {}
    for name, cell in (("on a bed", room.beds[0]), ("on the far bed", room.beds[3]), ("just inside the door", room.at(4, 0)), ("in the doorway", room.door), ("in the nursery", room.at(1, 0))):
        zz(s, "set 20", wait=0.2)
        stand(s, cell)
        tick(s, 1, 1)
        got[name] = round(sl(s)["value"] - 20, 3)
    lose = round(-DRAIN, 3)
    check("...the same on a bed and anywhere in the room; in the doorway and in the nursery you are not resting",
          got == {"on a bed": REST_RATE, "on the far bed": REST_RATE, "just inside the door": REST_RATE, "in the doorway": lose, "in the nursery": lose}, got)
    stand(s, room.mid)
    b0 = room.beds[0]
    at = s.js(f"stroll('Tester', {b0['x'] + 0.5}, {b0['y']}, {b0['z'] + 0.5}, 30)")
    check("a leaf bed is low: the player walks onto it without jumping",
          0.05 < at[1] - b0["y"] < 0.3 and abs(at[0] - b0["x"] - 0.5) < 0.4 and abs(at[2] - b0["z"] - 0.5) < 0.4, at)
    fresh(s, 0, health=10)
    stand(s, room.mid)
    hits = sl(s)["hits"]
    tick(s, HURT_EVERY, 1)
    d = sl(s)
    check("resting at zero: nothing hurts, and the bar climbs", d["hits"] == hits and hp(s) == 10 and near(d["value"], HURT_EVERY * REST_RATE), f"hits {hits}->{d['hits']} hp {hp(s)} Zz {d['value']}")
    zz(s, "set 0", wait=0.2)
    tick(s, 39, 1)
    almost = sl(s)["value"]
    tick(s, 1, 1)
    d = sl(s)
    check("empty to full takes 40 seconds on a leaf bed; then \"Wide awake!\" (no extra hearts from a plain bed)",
          near(almost, 97.5) and d["value"] == FULL and said(d, "Wide awake") and J(s, "amp('Tester', 'absorption')") == -1, f"{almost} {d['value']} {d['said'][-2:]}")
    zz(s, "set 50", wait=0.2)
    tap(s, room.beds[1])
    d = sl(s)
    check("tapping a leaf bed tells you to stay on it", said(d, "Leaf Bed", "stay on it"), d["said"][-2:])

    # Comfy Beds
    bad = buy_with(s, "comfy_bed", COMFY_PRICES[0] - 1)
    ok1 = buy_with(s, "comfy_bed", COMFY_PRICES[0])
    s.wait(0.6)
    looks1 = [comfy_of(s, p) for p in room.beds]
    zz(s, "set 20", wait=0.2)
    tick(s, 1, 1)
    d1 = sl(s)
    check("Comfy Beds cost 60: the leaf beds get their pillows at once and you rest twice as fast",
          bad["ok"] is False and ok1["ok"] and ok1["points"] == 0 and looks1 == [1] * 4 and d1["comfy"] == 1 and near(d1["value"], 20 + REST_RATE * 2) and said(d1, "Comfy Bed", "2 times as fast"),
          f"{bad} {ok1} looks {looks1} Zz {d1['value']} {d1['said'][-1:]}")
    bad = buy_with(s, "comfy_bed", COMFY_PRICES[1] - 1)
    ok2 = buy_with(s, "comfy_bed", COMFY_PRICES[1])
    s.wait(0.6)
    looks2 = [comfy_of(s, p) for p in room.beds]
    zz(s, "set 20", wait=0.2)
    tick(s, 1, 1)
    d2 = sl(s)
    more = buy_with(s, "comfy_bed", 900)
    check("Super Comfy Beds cost 150 more: blankets too, four times as fast, and that is the best",
          bad["ok"] is False and ok2["ok"] and ok2["points"] == 0 and looks2 == [2] * 4 and d2["comfy"] == 2 and d2["bed"] == "Super Comfy Bed" and near(d2["value"], 20 + REST_RATE * 4) and more["reason"] == "maxed",
          f"{bad} {ok2} looks {looks2} Zz {d2['value']} {more}")
    zz(s, "set 0", wait=0.2)
    tick(s, 1, 0, 0.2)
    J(s, "P.Tester.removeEffect('absorption')")
    tick(s, 10, 1)
    d = sl(s)
    big = J(s, "amp('Tester', 'absorption')")
    J(s, "P.Tester.removeEffect('absorption')")
    stand(s, room.door)
    zz(s, "set 90", wait=0.2)
    tick(s, 1, 1)
    stand(s, room.mid)
    tick(s, 2, 1)
    small = (sl(s)["value"], J(s, "amp('Tester', 'absorption')"))
    check("a good rest on a Super Comfy Bed (empty to full in 10 seconds) gives 4 extra hearts; a short top-up gives none",
          d["value"] == FULL and big == 1 and said(d, "Well rested", "4 extra hearts") and small == (FULL, -1), f"{d['value']} {big} {d['said'][-2:]} top-up {small}")

    # things that went missing are put back
    for p in (room.beds[2], room.jar):
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} air")
    s.wait(0.4)
    dbg(s, "tick 1 1")
    check("a leaf bed or the jar that went missing is put back (the bed with its pillow and blanket)",
          blk(s, room.beds[2]) == BED and comfy_of(s, room.beds[2]) == 2 and blk(s, room.jar) == JAR, f"{blk(s, room.beds[2])} {blk(s, room.jar)}")
    zz(s, "status")
    d = sl(s)
    check("'sleep status' knows about the room and the beds", said(d, "Beds: Super Comfy Bed", "Resting Room: yes"), d["said"][-1:])
    fresh(s, FULL, hunger=20)


# ---------------------------------------------------------------- slice 4: chests in the way, and a reload
def forget_room(s):
    """The colony gives its room up: the unlock is taken away (so nothing is dug or put back) and it forgets where the room was."""
    zz(s, "room off")
    dbg(s, "sroom forget")


def dig_again(s):
    """...and digs again, as if the upgrade had just been bought."""
    zz(s, "room", wait=1.5)


def setblock(s, p, block):
    s.cmd(f"setblock {p['x']} {p['y']} {p['z']} {block}")
    s.wait(0.3)


def slice4(s, n):
    a, b, c = Room(n, 0), Room(n, 1), Room(n, 2)
    level = sl(s)["comfy"]
    # a chest where the first room is: the room goes to the second spot and the chest is left alone
    # (the old room's other beds and its jar are taken away first, so the chest is the only thing in the way)
    forget_room(s)
    for p in (*a.beds[1:], a.jar):
        setblock(s, p, "air")
    setblock(s, a.beds[0], "chest")
    before = snapshot(s, n)
    dig_again(s)
    d = sl(s)
    diff = changed(before, snapshot(s, n))
    outside = {cell: v for cell, v in diff.items() if cell not in b.touched()}
    check("with a chest in the first spot the room is dug on the stairs side of the nursery instead; the chest is untouched",
          d["room"] == b.record(1) and blk(s, a.beds[0]) == "minecraft:chest" and d["stuck"] is False, f"{d['room']} chest: {blk(s, a.beds[0])}")
    check_room(s, n, b, "second spot", level)
    stairs = [blk(s, n.at(3 + k, 0, k + up)) for k in range(1, 7) for up in (0, 1)]
    check("second spot: nothing outside its own walls changed, and the stairs are still open",
          not outside and all(t in ("minecraft:air", "ants:trail_mark") for t in stairs), f"outside {dict(list(outside.items())[:6])} stairs {stairs}")
    full, there, detail = walk_in(s, n, b)
    check("second spot: the player can walk in", full and there, detail)

    # things in all three spots: nothing is dug, the player is told, and the ants try again later
    forget_room(s)
    setblock(s, c.at(5, 1, 1), "barrel")
    before = snapshot(s, n)
    dig_again(s)      # (the second spot still has its leaf beds in it: the colony's own blocks)
    d = sl(s)
    check("with all three spots taken nothing is dug, and the Resting Room stays unlocked",
          d["room"] is None and d["stuck"] is True and d["unlocked"] and not changed(before, snapshot(s, n)), f"{d['room']} stuck {d['stuck']}")
    setblock(s, c.at(5, 1, 1), "air")
    before = snapshot(s, n)
    dbg(s, "tick 1 1", 1)
    d = sl(s)
    diff = changed(before, snapshot(s, n))
    outside = {cell: v for cell, v in diff.items() if cell not in c.touched()}
    check("when the barrel is gone the ants dig the room by themselves (third spot, on the rubbish-room side)", d["room"] == c.record(2) and d["stuck"] is False, d["room"])
    check_room(s, n, c, "third spot", level)
    check("third spot: nothing outside its own walls changed", not outside, dict(list(outside.items())[:6]))
    full, there, detail = walk_in(s, n, c)
    check("third spot: the player can walk in", full and there, detail)

    # the scripts are loaded again (what a restart does to them)
    late = s.ant_errors()
    check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
    s.log_after_reload = len(s.log)
    stand(s, n.at(1, 1))
    zz(s, "set 37")
    saved = sl(s)
    s.cmd("reload")
    s.wait(8)
    for word in ("raid off", "wild off", "debug fast 0", "debug sleepset SPEED 0"):
        s.cmd(f"scriptevent ants:{word} Tester")
    s.wait(1)
    # (the test pack was loaded again too and has forgotten its players)
    s.js("(P.Tester = mc.world.getAllPlayers().find((p) => p.name === 'Tester'), 1)")
    d = sl(s)
    check("after the scripts are loaded again the Zz bar is where it was (it kept going down for those few seconds)", 36 <= d["value"] <= 37 and d["on"] is True, d["value"])
    check("...the Resting Room is still unlocked and in the same place, and the beds are as comfy",
          d["unlocked"] and d["has_room"] and d["room"] == saved["room"] and d["comfy"] == saved["comfy"] and d["room_comfy"] == saved["room_comfy"]
          and [state_after_reload(s, p) for p in c.beds] == [level] * 4, f"{d['room']} comfy {d['comfy']}")
    stand(s, c.mid)
    zz(s, "set 20", wait=0.2)
    tick(s, 1, 1)
    d = sl(s)
    check("...and resting there still works", near(d["value"], 20 + REST_RATE * TIMES[level]), d["value"])
    zz(s, "off")
    s.cmd("reload")
    s.wait(8)
    for word in ("raid off", "wild off", "debug fast 0", "debug sleepset SPEED 0"):
        s.cmd(f"scriptevent ants:{word} Tester")
    s.wait(1)
    d = sl(s)
    check("'sleep off' is remembered by the world when the scripts are loaded again", d["on"] is False, d["on"])
    zz(s, "on")


def state_after_reload(s, p):
    try:
        return comfy_of(s, p)
    except Exception as e:      # the test pack was loaded again too
        return repr(e)[:120]


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("time set noon")
            d = s.colony("Tester", "weaver")
            s.cmd("scriptevent ants:wild off Tester")
            s.cmd("scriptevent ants:raid off Tester")
            n = Nest(d["colony"]["nest"])
            s.wait(1)
            # (a quiet colony with a stopped clock: no eggs, no mess, nobody fetching food, so only the test changes things)
            dbg(s, "fast 0")
            dbg(s, "set J.EGG_COST 999")
            clear_brood(s)
            for a in ant_ids(s):
                dbg(s, f"job guard {a}", 0.2)
            if 1 not in SLICES:
                zz(s, "on")
                dbg(s, "sleepset SPEED 0")
            for number, fn in ((1, slice1), (2, slice2), (3, slice3), (4, slice4)):
                if number in SLICES:
                    print(f"--- slice {number}", flush=True)
                    try:
                        fn(s, n)
                    except Exception as e:   # keep going: one broken slice should not hide the others
                        check(f"slice {number} ran to the end", False, repr(e)[:400])
            if 4 in SLICES:
                start = getattr(s, "log_after_reload", 0)
                all_log, s.log = s.log, s.log[start:]
                late = s.ant_errors()
                s.log = all_log
                check("no script or content errors when the scripts are loaded again", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
            else:
                late = s.ant_errors()
                check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_sleep_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
