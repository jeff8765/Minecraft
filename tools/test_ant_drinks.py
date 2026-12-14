"""Ant Colony tests: the Drink Room and the drinks (cola, juice, lemonade, smoothie, chocolate milk,
cranberry juice, soy milk, almond milk).

Same set-up as tools/test_ant_fruit.py (it borrows the helpers of tools/test_ant_jobs.py): a throw-away
flat world, a simulated player who is a weaver ant, one colony dug into a dirt hill.

Usage: python tools/test_ant_drinks.py [server-folder] [port] [slices]
    slices: any of 1 2 3 4 (default: all; 2, 3 and 4 need the room that slice 1 buys)
      1  nothing before the unlock; buying costs 110; the room: where it is, what it is made of,
         that the rest of the nest is untouched, and that you can walk into it
      2  the cooler as a store: putting drinks in (a tap with a stack), taking them out (the menu's
         buttons, through 'drinks take'), nothing turns up by itself, the limit, lock/unlock, old saves
      3  drinking (every drink, its boost, with a full tummy), food values at the food pile,
         drinkRoomUnlocked() and randomDrink()
      4  a chest in the way: the room goes to its second and third spot; then the scripts are loaded
         again (/reload) and everything is still there
A full run takes about 6 minutes.
"""
import re
import sys
import time

from ant_bds import AntServer
from test_ant_jobs import SERVER, PORT, results, check, dbg, until, Nest, stand, tap, ant_ids, clear_brood, food, xyz

SLICES = [int(a) for a in sys.argv[3:]] or [1, 2, 3, 4]
PRICE = 110
# key: (name, food, effect, level, seconds)     the same numbers as tools/ants/drinks.py
DRINKS = {
    "cola": ("Cola", 3, "jump_boost", 3, 8), "orange_juice": ("Orange Juice", 4, "regeneration", 2, 5),
    "apple_juice": ("Apple Juice", 4, "haste", 3, 12), "lemonade": ("Lemonade", 6, "speed", 2, 10),
    "berry_smoothie": ("Berry Smoothie", 5, "absorption", 1, 30), "chocolate_milk": ("Chocolate Milk", 5, "strength", 1, 12),
    "cranberry_juice": ("Cranberry Juice", 4, "water_breathing", 1, 30), "soy_milk": ("Soy Milk", 4, "night_vision", 1, 30),
    "almond_milk": ("Almond Milk", 4, "slow_falling", 1, 15),
    "clementine_juice": ("Clementine Juice", 4, "health_boost", 1, 30), "strawberry_juice": ("Strawberry Juice", 6, "fire_resistance", 1, 20),
    "strawberry_milk": ("Strawberry Milk", 5, "resistance", 1, 20),
}
ITEMS = [f"ants:{k}" for k in DRINKS]
COOLER = "ants:drink_cooler"
MUD, LAMP, FLOOR = "minecraft:packed_mud", "minecraft:ochre_froglight", "minecraft:light_blue_terracotta"
SPOTS = [(0, 1), (1, 0), (-1, 0)]      # (f, r): the same list as SPOTS in scripts/drinks.js

# the one line every ants:points command prints
LINE = re.compile(r"\[ants\] points (.+?) ok=(\w+) reason=(\S+) points=(-?\d+) earned=(-?\d+) tools=(\S+) paid=(-?\d+)")


def buy_with(s, points, name="Tester"):
    """Set the player's Ant Points and try to buy the Drink Room in the same breath (so nothing the colony
    earns can slip in between). Returns the answer line of the 'buy': {ok, reason, points}."""
    start = len(s.log)
    s.send(f"scriptevent ants:points set {points} {name}")
    s.send(f"scriptevent ants:points buy drink_room {name}")
    end = time.time() + 10
    while time.time() < end:
        found = [m for m in (LINE.search(line) for line in s.log[start:]) if m and m.group(1) == name]
        if len(found) >= 2:     # the first line answers "set", the second "buy"
            m = found[1]
            return {"ok": m.group(2) == "true", "reason": m.group(3), "points": int(m.group(4))}
        time.sleep(0.1)
    return {"ok": None, "reason": "no answer", "points": -1}


def drinks(s, name="Tester"):
    return s.dump(name)["drinks"]


def blk(s, p):
    return s.js(f"blk({xyz(p)})")


def state(s, p):
    return s.js(f"blkState({xyz(p)}, 'ants:drinks')")


def carried(s):
    """The drinks the test player carries, as a list of keys."""
    out = []
    for e in s.js("inv(P.Tester)"):
        name, count = (e[:e.rindex("x")], int(e[e.rindex("x") + 1:])) if re.search(r"x\d+$", e) else (e, 1)
        if name in ITEMS:
            out += [name.split(":")[1]] * count
    return out


class Room:
    """Where the Drink Room should be for a spot, worked out here from the nest record (not from the add-on)."""

    def __init__(self, n, spot):
        ff, rr = SPOTS[spot]
        self.dx = ff * n.f["x"] + rr * n.rt["x"]
        self.dz = ff * n.f["z"] + rr * n.rt["z"]
        self.pile = n.pile
        self.door, self.mid, self.cooler, self.lamp = self.at(2, 0), self.at(4, 0), self.at(5, 0), self.at(4, 0, 3)

    def at(self, t, side, up=0):
        return {"x": self.pile["x"] + t * self.dx - side * self.dz, "y": self.pile["y"] + up, "z": self.pile["z"] + t * self.dz + side * self.dx}

    def box(self, t0, t1, s0, s1, u0, u1):
        a, b = self.at(t0, s0, u0), self.at(t1, s1, u1)
        return [min(a[k], b[k]) for k in "xyz"] + [max(a[k], b[k]) for k in "xyz"]

    def count(self, s, block, *box):
        return s.js(f"cnt('{block}', {', '.join(str(v) for v in self.box(*box))})")

    def touched(self):
        """Every cell the room is allowed to change: its shell and the two cells of the doorway."""
        cells = {(p["x"], p["y"], p["z"]) for p in (self.at(2, 0, 0), self.at(2, 0, 1))}
        for t in range(3, 7):
            for side in range(-2, 3):
                for up in range(-1, 4):
                    p = self.at(t, side, up)
                    cells.add((p["x"], p["y"], p["z"]))
        return cells


def snapshot(s, n):
    """One letter for every block in a box around the whole nest (see letter() in the test pack)."""
    corners = [n.at(-9, -11, 0), n.at(14, 13, 0)]
    x0, x1 = sorted(p["x"] for p in corners)
    z0, z1 = sorted(p["z"] for p in corners)
    return {(x0 + i, y, z0 + j): ch
            for y in range(n.c["y"] - 2, n.c["y"] + 9)
            for j, row in enumerate(s.js(f"plan({y}, {x0}, {x1}, {z0}, {z1})"))
            for i, ch in enumerate(row)}


def changed(before, after):
    # (grass under the nest's coarse-dirt mound turns to dirt by itself after a while: "g" -> "#" is not a change.
    #  The Drink Room only ever makes air, mud, a lamp or our own blocks, so a real mistake never looks like that.)
    return {cell: before[cell] + after[cell] for cell in before if before[cell] != after[cell] and before[cell] + after[cell] != "g#"}


def markers(s, n):
    return [blk(s, p) for p in (n.exit, n.pile, n.dump, *n.posts)]


def walk_in(s, n, room):
    """The test player walks from the middle of the royal chamber into the room. -> (found a whole path, got there, details)"""
    stand(s, n.at(1, 1))
    m = room.mid
    path = s.js(f"walk('Tester', {m['x'] + 0.5}, {m['y']}, {m['z'] + 0.5})")
    t0 = time.time()
    there = until(s, 30, lambda: s.js(f"d3(P.Tester.location, {{x: {m['x'] + 0.5}, y: {m['y']}, z: {m['z'] + 0.5}}})") < 1.2, 0.5)
    where = s.js("v3(P.Tester.location)")
    s.js("P.Tester.stopMoving()")
    return path["full"], bool(there), f"{path} {time.time() - t0:.0f}s at {where}"


def check_room(s, n, room, label):
    """What the room is made of."""
    walls = room.count(s, MUD, 3, 6, -2, 2, -1, 3)
    air = room.count(s, "minecraft:air", 3, 5, -1, 1, 0, 2)
    floor = room.count(s, FLOOR, 3, 5, -1, 1, -1, -1)
    door = [blk(s, room.at(2, 0, up)) for up in (0, 1, 2)]
    check(f"{label}: a 3x3x3 room with mud walls, a blue floor, a lamp and a Drink Cooler at the far wall",
          walls == 63 and air == 26 and floor == 9 and blk(s, room.cooler) == COOLER and blk(s, room.lamp) == LAMP,
          f"mud {walls}/63 air {air}/26 floor {floor}/9 cooler {blk(s, room.cooler)} lamp {blk(s, room.lamp)}")
    check(f"{label}: a doorway two blocks high through the food store's wall",
          door == ["minecraft:air", "minecraft:air", MUD], door)


# ---------------------------------------------------------------- slice 1: the unlock and the room
def slice1(s, n):
    room = Room(n, 0)
    box = room.box(-1, 8, -6, 6, -2, 4)
    d = drinks(s)
    up = s.dump()["shop"]["upgrades"].get("drink_room", {})
    check("the Ant Shop's colony page has a Drink Room for 110", up.get("cost") == PRICE and up.get("level") == 0 and up.get("top") == 1, up)
    check("a new colony has no Drink Room: not unlocked, no room, no drinks",
          d["unlocked"] is False and d["unlocked_queen"] is False and d["remembered"] is False and d["room"] is None and d["stored"] == {}, d)
    dbg(s, "tick 3 1")
    s.cmd("scriptevent ants:drinks add cola Tester")
    s.wait(0.5)
    d = drinks(s)
    coolers = s.js(f"cnt('{COOLER}', {', '.join(str(v) for v in box)})")
    check("...and nothing can be put away before the unlock (there is no cooler)",
          d["stored"] == {} and d["room"] is None and coolers == 0, f"{d['stored']} {d['room']} coolers {coolers}")

    # buying
    before = snapshot(s, n)
    marks, food0, ants0 = markers(s, n), food(s), len(ant_ids(s))
    r = buy_with(s, PRICE - 1)
    d = drinks(s)
    check("109 Ant Points can't buy the 110-point Drink Room: nothing is taken, nothing is dug",
          r["ok"] is False and r["reason"] == "need_points" and r["points"] == PRICE - 1 and d["unlocked"] is False and d["room"] is None, f"{r} {d['room']}")
    r = buy_with(s, PRICE)
    s.wait(1)
    d = drinks(s)
    check("110 Ant Points buy it: the points are gone and the Drink Room is unlocked",
          r["ok"] and r["points"] == 0 and d["unlocked"] and d["unlocked_queen"] and d["remembered"], f"{r} {d}")
    r2 = buy_with(s, 500)
    up = s.dump()["shop"]["upgrades"]["drink_room"]
    check("it can only be bought once", r2["ok"] is False and r2["reason"] == "maxed" and r2["points"] == 500 and up["maxed"], f"{r2} {up}")

    # the room
    rec = d["room"] or {}
    want = {"spot": 0, "door": room.door, "mid": room.mid, "cooler": room.cooler, "lamp": room.lamp}
    check("the room is dug behind the food store, and the colony remembers where", rec == want, f"{rec} wanted {want}")
    check_room(s, n, room, "the room")
    after = snapshot(s, n)
    diff = changed(before, after)
    outside = {c: v for c, v in diff.items() if c not in room.touched()}
    doorway = [diff.get((p["x"], p["y"], p["z"])) for p in (room.at(2, 0, 0), room.at(2, 0, 1))]
    check("digging it changed nothing outside its own walls and doorway (rooms, stairs and the hill are as before)",
          not outside and doorway == ["M.", "M."] and len(diff) > 30, f"{len(diff)} changed, outside: {dict(list(outside.items())[:6])} doorway {doorway}")
    check("the food pile, rubbish pile, trail mark and guard posts are still there, and so are the food and the ants",
          markers(s, n) == marks and food(s) == food0 and len(ant_ids(s)) == ants0, f"{markers(s, n)} food {food0}->{food(s)} ants {ants0}->{len(ant_ids(s))}")
    full, there, detail = walk_in(s, n, room)
    check("the room is joined to the nest: the player finds a path from the queen's chamber and walks in", full and there, detail)


# ---------------------------------------------------------------- slice 2: the cooler is a store
def take(s, key):
    s.cmd(f"scriptevent ants:drinks take {key} Tester")
    s.wait(0.4)


def take_all(s):
    for key, n in drinks(s)["stored"].items():
        for _ in range(n):
            take(s, key)


def hand(s):
    return s.js("hand('Tester')")


def slice2(s, n):
    room = Room(n, drinks(s)["room"]["spot"])
    stand(s, room.mid)
    s.js("P.Tester.runCommand('clear @s')")
    d = drinks(s)
    check("a brand-new Drink Room's cooler is empty and shows no drinks",
          d["stored"] == {} and d["total"] == 0 and state(s, room.cooler) == 0, f"{d['stored']} shows {state(s, room.cooler)}")
    dbg(s, "tick 5 10")
    check("nothing turns up in it by itself (50 colony seconds later still empty)", drinks(s)["stored"] == {}, drinks(s)["stored"])

    # putting in
    tap(s, room.cooler, "ants:cola", 3)
    d = drinks(s)
    check("tapping the cooler holding 3 colas puts all 3 in; the hand is empty",
          d["stored"] == {"cola": 3} and carried(s) == [] and state(s, room.cooler) == 3, f"{d['stored']} carried {carried(s)} shows {state(s, room.cooler)}")
    tap(s, room.cooler, "ants:lemonade", 2)
    d = drinks(s)
    check("...then 2 lemonades: both kinds are kept, and the cooler shows its most, 4 cans",
          d["stored"] == {"cola": 3, "lemonade": 2} and d["total"] == 5 and state(s, room.cooler) == 4, f"{d['stored']} shows {state(s, room.cooler)}")
    tap(s, room.cooler)      # (a stick: this opens the menu for a real player; a simulated one can't press its buttons)
    check("a tap with anything else does not change what is kept", drinks(s)["stored"] == {"cola": 3, "lemonade": 2}, drinks(s)["stored"])

    # taking out (what the menu's buttons do)
    take(s, "cola")
    d = drinks(s)
    check("taking a cola out gives you one and leaves 2", d["stored"] == {"cola": 2, "lemonade": 2} and carried(s) == ["cola"], f"{d['stored']} {carried(s)}")
    take(s, "soy_milk")
    check("asking for a drink that is not there gives nothing", drinks(s)["stored"] == {"cola": 2, "lemonade": 2} and carried(s) == ["cola"], carried(s))
    take_all(s)
    d = drinks(s)
    check("everything can be taken out again; the empty cooler shows nothing",
          d["stored"] == {} and sorted(carried(s)) == ["cola"] * 3 + ["lemonade"] * 2 and state(s, room.cooler) == 0, f"{d['stored']} {carried(s)}")

    # the limit
    s.js("P.Tester.runCommand('clear @s')")
    dbg(s, "dset HOLDS 6")
    s.cmd("scriptevent ants:drinks add orange_juice 5 Tester")
    s.wait(0.4)
    tap(s, room.cooler, "ants:apple_juice", 4)
    d = drinks(s)
    check("a full cooler takes only what fits: 1 of 4 apple juices goes in, 3 stay in your hand",
          d["stored"] == {"orange_juice": 5, "apple_juice": 1} and hand(s) == "ants:apple_juicex3", f"{d['stored']} hand {hand(s)}")
    s.js("P.Tester.getComponent('inventory').container.addItem(new mc.ItemStack('ants:soy_milk', 2))")
    s.wait(0.3)
    s.cmd("scriptevent ants:drinks putall Tester")
    s.wait(0.4)
    check("...and when it is full nothing more goes in", drinks(s)["total"] == 6 and sorted(carried(s)) == ["apple_juice"] * 3 + ["soy_milk"] * 2, carried(s))
    dbg(s, "dset HOLDS 64")
    s.cmd("scriptevent ants:drinks putall Tester")
    s.wait(0.4)
    d = drinks(s)
    check("'Put in all my drinks' empties every pocket of drinks into the cooler",
          d["stored"] == {"orange_juice": 5, "apple_juice": 4, "soy_milk": 2} and carried(s) == [], f"{d['stored']} {carried(s)}")

    # lock / unlock, a missing cooler
    s.cmd("scriptevent ants:drinks lock Tester")
    s.wait(0.5)
    dbg(s, "tick 2 1")
    d = drinks(s)
    check("'drinks lock' takes the unlock away, but the room keeps its drinks",
          d["unlocked"] is False and d["unlocked_queen"] is False and d["remembered"] is False and d["total"] == 11, d)
    s.cmd("scriptevent ants:drinks unlock Tester")
    s.wait(1)
    dbg(s, "tick 1 1")
    d = drinks(s)
    coolers = s.js(f"cnt('{COOLER}', {', '.join(str(v) for v in room.box(-1, 8, -6, 6, -2, 4))})")
    check("'drinks unlock' switches it on again: same room (no second one), same drinks",
          d["unlocked"] and d["remembered"] and d["room"]["cooler"] == room.cooler and coolers == 1 and d["total"] == 11, f"{d} coolers {coolers}")
    s.cmd(f"setblock {xyz(room.cooler).replace(',', '')} air")
    dbg(s, "tick 1 1")
    check("a cooler that went missing is put back, with its drinks", blk(s, room.cooler) == COOLER and state(s, room.cooler) == 4 and drinks(s)["total"] == 11, blk(s, room.cooler))

    # a world saved before the cooler was a store: the drinks that were waiting are kept
    dbg(s, "droom old cola cola lemonade bogus")
    d = drinks(s)
    dbg(s, "tick 1 1")
    d2 = drinks(s)
    check("an old save's waiting drinks (a list) become stored drinks, and the old drink clock is cleared",
          d["stored"] == {"cola": 2, "lemonade": 1} and d2["stored"] == {"cola": 2, "lemonade": 1} and d2["old_clock"] is None, f"{d['stored']} {d2['old_clock']}")
    take_all(s)
    s.js("P.Tester.runCommand('clear @s')")


# ---------------------------------------------------------------- slice 3: drinking, food, the two questions
def slice3(s, n):
    e = n.exit
    stand(s, {"x": e["x"] + 5, "y": e["y"], "z": e["z"] + 2})
    s.js("P.Tester.runCommand('clear @s')")
    got = {}
    for key, (_, _, effect, level, _) in DRINKS.items():
        s.js(f"sip('Tester', 'ants:{key}', 2)")
        s.wait(2.4)
        s.js("P.Tester.stopUsingItem()")
        got[key] = (s.js("hand('Tester')"), s.js(f"amp('Tester', '{effect}')"))
    want = {key: (f"ants:{key}x1", v[3] - 1) for key, v in DRINKS.items()}
    check("every drink can be drunk with a full tummy and gives its own boost", got == want, f"{got} wanted {want}")
    s.js("sip('Tester', 'ants:lemonade', 1)")
    s.wait(2.4)
    s.js("P.Tester.stopUsingItem()")
    s.wait(5)
    still = s.js("amp('Tester', 'speed')")
    s.wait(7)
    gone = s.js("amp('Tester', 'speed')")
    check("the boost lasts a few seconds and then wears off (lemonade: 10 seconds)", still == 1 and gone == -1, f"after 5 s {still}, after 12 s {gone}")

    # ants that already have a boost all the time still feel their drink
    s.js(f"spawn('Bull', {e['x'] + 7.5}, {e['y']}, {e['z'] + 2.5})")
    s.wait(2)
    felt = {}
    for kind, drink, effect in (("bulldog", "cola", "jump_boost"), ("carpenter", "apple_juice", "haste"), ("honeypot", "orange_juice", "regeneration")):
        s.cmd(f"scriptevent ants:become {kind} Bull")
        s.wait(2.5)
        own = s.js(f"amp('Bull', '{effect}')")
        s.js(f"sip('Bull', 'ants:{drink}', 1)")
        s.wait(2.4)
        s.js("P.Bull.stopUsingItem()")
        s.wait(1.5)
        felt[kind] = (own, s.js(f"amp('Bull', '{effect}')"))
    check("a bulldog, a carpenter and a honeypot ant feel their drink on top of their own always-on boost",
          felt == {"bulldog": (1, 2), "carpenter": (1, 2), "honeypot": (0, 1)}, felt)
    other = drinks(s, "Bull")
    check("a player with no colony has no Drink Room", other["unlocked"] is False and other["loaded"] is False, other)
    s.js("P.Bull.disconnect()")

    # food values
    dbg(s, "set food 10")
    stand(s, {"x": n.pile["x"], "y": n.pile["y"], "z": n.pile["z"] - 1})
    worth = {}
    for key in DRINKS:
        dbg(s, "set food 10", 0.3)      # (the food store is full at 50: twelve drinks together would reach it)
        before = food(s)
        tap(s, n.pile, f"ants:{key}", 1)
        worth[key] = food(s) - before
    check("each drink is worth its food at the food pile", worth == {k: v[1] for k, v in DRINKS.items()}, worth)

    # the two questions other features ask
    d = drinks(s)
    picks = d["random"]
    real = s.js("(() => { const bad = []; for (const id of " + repr(sorted(picks)) + ") { try { new mc.ItemStack(id, 1); } catch { bad.push(id); } } return bad })()")
    check("randomDrink() gives real drink items, every one of the twelve in 200 goes", sorted(picks) == sorted(ITEMS) and not real and sum(picks.values()) == 200, f"{picks} not items: {real}")
    often, seldom = picks["ants:cola"] + picks["ants:orange_juice"] + picks["ants:apple_juice"], picks["ants:lemonade"] + picks["ants:berry_smoothie"] + picks["ants:chocolate_milk"]
    check("...cola and juice (weight 3) more often than the others (weight 2)", often > seldom, f"{often} to {seldom}")
    check("drinkRoomUnlocked() is true for the player and for the queen, and the player remembers it for far away",
          d["unlocked"] is True and d["unlocked_queen"] is True and d["remembered"] is True, d)
    tags = s.js("(() => { const i = new mc.ItemStack('ants:cola', 1); return [i.hasTag('ants:drink'), i.maxAmount] })()")
    check("drinks carry the ants:drink tag and stack to 16", tags == [True, 16], tags)
    stand(s, {"x": e["x"], "y": e["y"], "z": e["z"] - 2})


# ---------------------------------------------------------------- slice 4: chests in the way, and a reload
def move_room(s):
    """The colony forgets its room and digs again (as if the upgrade had just been bought)."""
    dbg(s, "droom forget")
    s.cmd("scriptevent ants:drinks lock Tester")
    s.wait(0.4)
    s.cmd("scriptevent ants:drinks unlock Tester")
    s.wait(1.5)


def setblock(s, p, block):
    s.cmd(f"setblock {p['x']} {p['y']} {p['z']} {block}")
    s.wait(0.3)


def slice4(s, n):
    a, b, c = Room(n, 0), Room(n, 1), Room(n, 2)
    # a chest where the first room is: the room goes to the second spot and the chest is left alone
    # (locked and forgotten first: the colony clock still ticks with "fast 0" and would put the cooler back)
    s.cmd("scriptevent ants:drinks lock Tester")
    s.wait(0.4)
    dbg(s, "droom forget")
    setblock(s, a.cooler, "chest")
    before = snapshot(s, n)
    move_room(s)
    d = drinks(s)
    diff = changed(before, snapshot(s, n))
    outside = {cell: v for cell, v in diff.items() if cell not in b.touched()}
    check("with a chest in the first spot the room is dug on the stairs side of the food store instead; the chest is untouched",
          d["room"] and d["room"]["spot"] == 1 and d["room"]["cooler"] == b.cooler and blk(s, a.cooler) == "minecraft:chest" and d["stuck"] is False,
          f"{d['room']} chest: {blk(s, a.cooler)}")
    check_room(s, n, b, "second spot")
    stairs = [blk(s, n.at(3 + k, 0, k + up)) for k in range(1, 7) for up in (0, 1)]
    check("second spot: nothing outside its own walls changed, and the stairs are still open",
          not outside and all(t in ("minecraft:air", "ants:trail_mark") for t in stairs), f"outside {dict(list(outside.items())[:6])} stairs {stairs}")
    full, there, detail = walk_in(s, n, b)
    check("second spot: the player can walk in", full and there, detail)

    # chests in all three spots: nothing is dug, the player is told, and the ants try again later
    setblock(s, c.at(4, 1, 1), "barrel")
    before = snapshot(s, n)
    move_room(s)      # (the second spot still has its cooler in it: one of the colony's own blocks)
    d = drinks(s)
    check("with all three spots taken nothing is dug, and the Drink Room stays unlocked",
          d["room"] is None and d["stuck"] is True and d["unlocked"] and not changed(before, snapshot(s, n)), f"{d['room']} stuck {d['stuck']}")
    setblock(s, c.at(4, 1, 1), "air")
    before = snapshot(s, n)
    dbg(s, "tick 1 1", 1)
    d = drinks(s)
    diff = changed(before, snapshot(s, n))
    outside = {cell: v for cell, v in diff.items() if cell not in c.touched()}
    check("when the barrel is gone the ants dig the room by themselves (third spot, on the rubbish-room side)",
          d["room"] and d["room"]["spot"] == 2 and d["room"]["cooler"] == c.cooler and d["stuck"] is False and d["stored"] == {}, d)
    check_room(s, n, c, "third spot")
    check("third spot: nothing outside its own walls changed", not outside, dict(list(outside.items())[:6]))
    full, there, detail = walk_in(s, n, c)
    check("third spot: the player can walk in", full and there, detail)

    # the scripts are loaded again (what a restart does to them): everything is saved on the queen and in the world
    s.cmd("scriptevent ants:drinks add chocolate_milk 2 Tester")
    s.wait(0.5)
    late = s.ant_errors()
    check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
    seen = len(s.log)
    saved = drinks(s)
    s.cmd("reload")
    s.wait(8)
    for word in ("raid off", "wild off", "debug fast 0"):
        s.cmd(f"scriptevent ants:{word} Tester")
    s.wait(1)
    d = drinks(s)
    check("after the scripts are loaded again the Drink Room is still unlocked, in the same place, with the same drinks",
          d["unlocked"] and d["unlocked_queen"] and d["room"] == saved["room"] and d["stored"] == saved["stored"] == {"chocolate_milk": 2}, f"{d} was {saved}")
    s.cmd("scriptevent ants:drinks add cola 1 Tester")
    s.wait(0.5)
    d = drinks(s)
    check("...and the cooler still takes drinks", d["stored"] == {"chocolate_milk": 2, "cola": 1} and state_after_reload(s, c) == 3, f"{d['stored']}")
    s.log_after_reload = seen


def state_after_reload(s, room):
    try:
        return state(s, room.cooler)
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
            (s.dir / "ant_drinks_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
