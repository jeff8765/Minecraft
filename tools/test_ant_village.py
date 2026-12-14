"""Ant Colony tests: villagers drop food (behavior_pack/scripts/village.js).

Same set-up as tools/test_ants.py: a throw-away flat world, the Beta APIs experiment and a GameTest
simulated player. Villagers are spawned by the test and kept in little fence pens.

Usage: python tools/test_ant_village.py [server-folder] [port] [slices]
    slices: any of 1 2 3 4 5 (default: all), e.g.  python tools/test_ant_village.py server_animals 19390 2 3
    1 a drop, and nobody near    2 the caps, the waiting time, the timer    3 babies, traders, unknown foods
    4 a sleeping villager        5 an ant picks a drop up and gives it to the colony
A full run takes about 6 minutes.

Things learned the hard way:
  - villagers pick up bread, carrots, potatoes and beetroot (wheat and seeds too) the second they touch
    the ground, so those are not in the drop table; slice 1 checks that every food in the table stays put
  - the commands answer with a "@@= {...}" line (village() below), so no waiting and guessing
  - the automatic timer is switched off at the start; "look" runs one round of it by hand
"""
import json
import sys
import time

from ant_bds import AntServer, FLOOR

args = sys.argv[1:]
SERVER = args[0] if args else "server_animals"
PORT = int(args[1]) if len(args) > 1 else 19390
SLICES = [int(a) for a in args[2:]] or [1, 2, 3, 4, 5]
results = []
F = FLOOR
A = (40, 0)         # middle of the first villager pen (x, z)
B = (52, 0)         # the second one, 12 blocks along
BETWEEN = (46.5, 0.5)   # a spot 6 blocks from both
FAR = (0.5, 0.5)    # 40 blocks from pen A
VILLAGER_TAKES = {"minecraft:bread", "minecraft:carrot", "minecraft:potato", "minecraft:beetroot", "minecraft:wheat",
                  "minecraft:wheat_seeds", "minecraft:beetroot_seeds"}
V0 = {}             # the numbers in village.js when the world started


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 90 else ''}", flush=True)


def village(s, text):
    """/scriptevent ants:village ... for the test player; the answer line as a dict (None = no answer)."""
    for line in s.script("ants:village", f"{text} Tester", timeout=10):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def vset(s, **numbers):
    for name, value in numbers.items():
        village(s, f"set {name} {json.dumps(value)}")


def info(s):
    return s.dump()["village"]


def lying(s, spot, r=4, y=F):
    """Dropped items around a spot: [[id, amount, tagged, x, y, z], ...]."""
    return s.js(f"lying({spot[0] + 0.5}, {y}, {spot[1] + 0.5}, {r})")


def amount(items):
    return sum(i[1] for i in items)


def go(s, spot, y=F):
    s.js(f"P.Tester.teleport({{x: {spot[0]}, y: {y}, z: {spot[1]}}})")
    s.wait(0.6)


def pen(s, spot, y=F, size=1):
    x, z = spot
    # (not "fill ... hollow": on a box one block high that fills the middle too)
    s.cmd(f"fill {x - size} {y} {z - size} {x + size} {y} {z + size} oak_fence")
    s.cmd(f"fill {x - size + 1} {y} {z - size + 1} {x + size - 1} {y} {z + size - 1} air")


def villager(s, spot, event=None, kind="minecraft:villager_v2", y=F):
    born = f"'{event}'" if event else "undefined"
    v = s.js(f"villager({spot[0] + 0.5}, {y}, {spot[1] + 0.5}, {born}, '{kind}')")
    s.wait(1)
    return v


def fresh(s, where=BETWEEN):
    """Start a slice from a clean table: no villagers, no dropped items, the numbers from the file, timer off."""
    for kind in ("minecraft:villager_v2", "minecraft:wandering_trader"):
        s.js(f"gone('{kind}')")
    s.js("clearItems()")
    s.cmd("scriptevent ants:village off Tester")
    vset(s, **V0)
    village(s, "drop reset")
    pen(s, A)
    pen(s, B)
    go(s, where)


# ---------------------------------------------------------------- slice 1: a drop, and nobody near
def slice1(s):
    fresh(s, FAR)
    d = info(s)
    table = d["drops"]
    check("the drop table has foods in it, and each is worth food to the colony",
          len(table) >= 5 and all(w > 0 for w in table.values()) and all((d["worth"][i] or 0) > 0 for i in table), d["worth"])
    check("nothing in the table is a food villagers pick up themselves", not (set(table) & VILLAGER_TAKES), set(table) & VILLAGER_TAKES)
    check("no villager anywhere: 'now' says so and drops nothing", village(s, "now 200") == {"ok": False, "why": "no_villager"})

    a = villager(s, A)
    st = s.js(f"vst('{a}')")
    check("the test villager is a grown-up minecraft:villager_v2", st and st["type"] == "minecraft:villager_v2" and not st["baby"], st)
    # the player is 40 blocks away: nothing may drop, however lucky the villager is
    vset(s, CHANCE=1, WAIT=0)
    far_now = village(s, "now 200")
    looks = [village(s, "look")["made"] for _ in range(4)]
    s.wait(1)
    check("nobody within 16 blocks: the villager drops nothing", far_now == {"ok": False, "why": "nobody_near"}
          and looks == [[], [], [], []] and not lying(s, A, 8), f"{far_now} {looks} {lying(s, A, 8)}")
    told0 = info(s)["told"]

    # walk up to it
    go(s, BETWEEN)
    r = village(s, "now")
    s.wait(1)
    items = lying(s, A, 8)
    pos = s.js(f"vst('{a}')")["pos"]
    near = items and abs(items[0][3] - pos[0]) < 1.5 and abs(items[0][5] - pos[2]) < 1.5
    check("with a player 6 blocks away the villager drops one food from the table at its feet",
          r and r["ok"] and r["item"] in table and len(items) == 1 and items[0][:2] == [r["item"], 1] and near, f"{r} {items} villager {pos}")
    check("the dropped item carries the ants_crumb tag", items and items[0][2] is True, items)
    d = info(s)
    check("the player is told about it once (and the add-on remembers)", told0 is False and d["told"] is True and d["made"] == 1
          and d["last"]["item"] == r["item"], f"{told0} {d['told']} {d['made']} {d['last']}")
    print("    the hotbar line names the food with:", d["last"].get("name"))

    # every food in the table: a real item, and the villager leaves it lying there
    s.js("clearItems()")
    vset(s, MAX_NEAR=999, MAX_VILLAGE=999)
    got = []
    for item in table:
        village(s, "drop clear")
        village(s, f"drop {item} 1")
        r = village(s, "now")
        got.append(r.get("item") if r else None)
    s.wait(6)
    left = {i[0]: i[1] for i in lying(s, A, 8)}
    check("every food in the table drops as itself", got == list(table), got)
    check("...and is still lying there 6 seconds later (the villager does not take it back)", left == {i: 1 for i in table}, left)

    # many drops: only table foods, a mix, common ones more often than rare ones
    village(s, "drop reset")
    s.js("clearItems()")
    made = [village(s, "now") for _ in range(40)]
    kinds = [m["item"] for m in made if m and m.get("ok")]
    common = sum(k in ("minecraft:apple", "minecraft:cookie") for k in kinds)
    rare = kinds.count("minecraft:pumpkin_pie")
    s.wait(1)
    check("40 drops in a row: every one a food from the table, at least 4 kinds, apples and cookies more often than pie",
          len(kinds) == 40 and set(kinds) <= set(table) and len(set(kinds)) >= 4 and common > rare,
          f"{len(kinds)} drops, {len(set(kinds))} kinds, {common} apples+cookies, {rare} pies")
    check("all 40 are really lying there", amount(lying(s, A, 8)) == 40, amount(lying(s, A, 8)))


# ---------------------------------------------------------------- slice 2: the caps, the waiting time, the timer
def slice2(s):
    fresh(s)
    villager(s, A)
    # the cap around one villager
    vset(s, MAX_NEAR=2, MAX_VILLAGE=99)
    answers = [village(s, "now") for _ in range(5)]
    why = [("ok" if r["ok"] else r["why"]) for r in answers]
    s.wait(1)
    check("with 2 foods lying beside a villager it drops no more", why == ["ok", "ok", "enough_here", "enough_here", "enough_here"]
          and amount(lying(s, A, 8)) == 2, f"{why} {lying(s, A, 8)}")
    s.js("clearItems()")
    r = village(s, "now")
    check("pick the food up and the villager drops again", r and r["ok"], r)

    # the cap for the whole village: two villagers 12 blocks apart
    villager(s, B)
    s.js("clearItems()")
    vset(s, CHANCE=1, WAIT=0, MAX_NEAR=2, MAX_VILLAGE=3)
    looks = [village(s, "look")["made"] for _ in range(5)]
    s.wait(1)
    both = amount(lying(s, A, 5)) + amount(lying(s, B, 5))
    check("two villagers, village cap 3: three foods lie around and no more come",
          both == 3 and sum(len(m) for m in looks) == 3 and info(s)["misses"].get("enough_in_village", 0) > 0, f"{both} {looks}")

    # a villager that just dropped waits
    s.js("clearItems()")
    vset(s, MAX_NEAR=99, MAX_VILLAGE=99, WAIT=600)
    looks = [len(village(s, "look")["made"]) for _ in range(4)]
    s.wait(1)
    both = amount(lying(s, A, 5)) + amount(lying(s, B, 5))
    check("a villager that just dropped something waits before the next one (two villagers: 2 drops, then none)",
          looks == [2, 0, 0, 0] and both == 2 and info(s)["misses"].get("just_dropped", 0) >= 6, f"{looks} lying {both}")
    vset(s, WAIT=4)
    s.wait(5)
    t0 = time.time()
    looks = [len(village(s, "look")["made"]) for _ in range(2)]
    check("...and drops again when the wait is over (once, then it waits again)", looks == [2, 0], f"{looks} in {time.time() - t0:.1f}s")

    # chance 0 = never
    s.js("clearItems()")
    vset(s, CHANCE=0, WAIT=0)
    looks = [village(s, "look")["made"] for _ in range(6)]
    check("with the chance at 0 nothing ever drops", looks == [[]] * 6 and not lying(s, A, 8))

    # the real timer, once a second, every villager every time: the caps must still hold
    vset(s, EVERY=1, CHANCE=1, WAIT=0, MAX_NEAR=3, MAX_VILLAGE=99)
    s.cmd("scriptevent ants:village on Tester")
    s.wait(9)
    na, nb = amount(lying(s, A, 5)), amount(lying(s, B, 5))
    check("the timer drops food by itself, and stops at 3 beside each villager", (na, nb) == (3, 3) and info(s)["on"] is True, (na, nb))
    s.cmd("scriptevent ants:village off Tester")
    s.wait(0.5)
    s.js("clearItems()")
    s.wait(4)
    check("'off' stops the drops", not lying(s, A, 5) and not lying(s, B, 5) and info(s)["on"] is False, f"{lying(s, A, 5)} {lying(s, B, 5)}")
    # the player walks away with the timer on: nothing
    s.cmd("scriptevent ants:village on Tester")
    go(s, FAR)
    s.js("clearItems()")
    s.wait(5)
    check("timer on, player 40 blocks away: nothing drops", not lying(s, A, 8) and not lying(s, B, 8), f"{lying(s, A, 8)} {lying(s, B, 8)}")
    s.cmd("scriptevent ants:village off Tester")


# ---------------------------------------------------------------- slice 3: babies, traders, unknown foods
def slice3(s):
    fresh(s)
    vset(s, CHANCE=1, WAIT=0)
    baby = villager(s, A, "minecraft:entity_born")
    st = s.js(f"vst('{baby}')")
    r = village(s, "now")
    look = village(s, "look")["made"]
    check("a baby villager drops nothing", st and st["baby"] and r == {"ok": False, "why": "baby"} and look == [] and not lying(s, A, 8), f"{st} {r} {look}")
    vset(s, BABIES=True)
    r = village(s, "now")
    check("...unless BABIES is switched on", r and r["ok"], r)
    vset(s, BABIES=False)
    s.js("gone('minecraft:villager_v2')")
    s.js("clearItems()")

    villager(s, A, None, "minecraft:wandering_trader")
    r = village(s, "now")
    look = village(s, "look")["made"]
    check("a wandering trader does not count as a villager", r == {"ok": False, "why": "no_villager"} and look == [] and not lying(s, A, 8), f"{r} {look}")
    s.js("gone('minecraft:wandering_trader')")

    # a food the game does not have (it will exist after another feature is merged): skipped, never an error
    villager(s, A)
    vset(s, MAX_NEAR=999, MAX_VILLAGE=999)
    table = info(s)["drops"]
    village(s, "drop ants:no_such_food 100000")
    made = [village(s, "now") for _ in range(10)]
    d = info(s)
    check("an unknown item in the table is skipped: 10 drops, all real foods",
          all(m and m["ok"] and m["item"] in table for m in made) and d["unknown"] == ["ants:no_such_food"] and d["worth"]["ants:no_such_food"] is None,
          f"{[m.get('item', m.get('why')) for m in made if m]} unknown {d['unknown']}")
    village(s, "drop clear")
    village(s, "drop ants:no_such_food 5")
    village(s, "drop banana 5")
    r = village(s, "now")
    look = village(s, "look")
    check("a table of only unknown items: nothing drops, nothing breaks", r == {"ok": False, "why": "nothing_to_drop"} and look == {"made": []}, f"{r} {look}")
    village(s, "drop reset")
    r = village(s, "now")
    check("back to the normal table: drops again", r and r["ok"] and r["item"] in table, r)
    errors = [e for e in s.ant_errors() if "Scripting" in e]
    check("no script errors or warnings from the unknown items", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:6]))


# ---------------------------------------------------------------- slice 4: a sleeping villager
def slice4(s):
    """A farmer with a real bed (put down by the test player) goes to sleep about 10 seconds after dusk.
    If it never does, that is printed as SKIP / NOT VERIFIED rather than as a failure of the add-on."""
    fresh(s)
    spot = (40, 12)
    pen(s, spot, size=2)
    # (the player stands inside the pen looking along +x and puts a bed down in front of itself)
    s.js(f"P.Tester.teleport({{x: {spot[0] - 0.5}, y: {F}, z: {spot[1] + 0.5}}}, {{facingLocation: {{x: {spot[0] + 6}, y: {F}, z: {spot[1] + 0.5}}}}})")
    s.wait(0.6)
    s.js("hold('Tester', 'minecraft:bed')")
    s.js(f"use('Tester', {spot[0]}, {F - 1}, {spot[1]})")
    s.wait(1)
    beds = s.js(f"cnt('minecraft:bed', {spot[0] - 2}, {F}, {spot[1] - 2}, {spot[0] + 2}, {F}, {spot[1] + 2})")
    go(s, (spot[0] + 0.5, spot[1] - 5.5))
    v = villager(s, (spot[0], spot[1] - 1), "minecraft:spawn_farmer")
    s.cmd("gamerule dodaylightcycle true")
    s.cmd("time set 13000")
    t0 = time.time()
    asleep = False
    while time.time() - t0 < 100 and not asleep:
        s.wait(4)
        asleep = s.js(f"vst('{v}')")["asleep"]
    if asleep:
        r = village(s, "now")
        check("a sleeping villager drops nothing", r == {"ok": False, "why": "asleep"} and not lying(s, spot, 6), r)
        s.cmd("time set noon")
        t0 = time.time()
        while time.time() - t0 < 40 and s.js(f"vst('{v}')")["asleep"]:
            s.wait(2)
        r = village(s, "now")
        check("...and drops again when it is awake", r and r["ok"], f"{r} after {time.time() - t0:.0f}s")
    else:
        state = s.js(f"vst('{v}')")
        print(f"[SKIP] a sleeping villager drops nothing: NOT VERIFIED, the villager never went to sleep (bed blocks: {beds}, {state})", flush=True)
    s.cmd("time set noon")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd(f"fill {spot[0] - 2} {F} {spot[1] - 2} {spot[0] + 2} {F} {spot[1] + 2} air")


# ---------------------------------------------------------------- slice 5: an ant carries a drop home
def slice5(s):
    fresh(s)
    s.js("P.Tester.disconnect()")
    s.wait(1)
    d = s.colony("Tester", "weaver")
    for line in ("ants:wild off", "ants:raid off", "ants:village off", "ants:debug fast 0", "ants:debug set J.EGG_COST 999", "ants:jobs follow"):
        s.cmd(f"scriptevent {line} Tester")
        s.wait(0.3)
    nest = d["colony"]["nest"]
    pile, c, rt = nest["pile"], nest["c"], nest["r"]
    beside = {"x": c["x"] + 4 * rt["x"], "y": c["y"], "z": c["z"] + 4 * rt["z"]}   # the cell at F 0, R 4 (the pile is at R 5)
    start = s.js("v3(P.Tester.location)")
    y = round(start[1])
    spot = (int(start[0]) + 4, int(start[2]) - 3)     # a pen on the hill, behind the nest door
    pen(s, spot, y=y)
    villager(s, spot, y=y)
    worth = info(s)["worth"]
    for item, value in (("minecraft:pumpkin_pie", 8), ("minecraft:cookie", 2)):
        s.js("clearItems()")
        village(s, "drop clear")
        village(s, f"drop {item} 1")
        s.js(f"P.Tester.teleport({{x: {start[0]}, y: {start[1]}, z: {start[2]}}})")
        s.wait(0.6)
        r = village(s, "now")
        s.wait(1)
        items = lying(s, spot, 4, y)
        if not (r and r["ok"] and items):
            check(f"a villager on the hill drops a {item.split(':')[1]}", False, f"{r} {items}")
            continue
        s.js(f"P.Tester.teleport({{x: {items[0][3]}, y: {items[0][4]}, z: {items[0][5]}}})")
        t0 = time.time()
        while time.time() - t0 < 6 and lying(s, spot, 4, y):
            s.wait(0.5)
        bag = s.js("inv(P.Tester)")
        check(f"a weaver ant walks onto the dropped {item.split(':')[1]} and picks it up", item in bag and not lying(s, spot, 4, y), bag)
        # carry it down to the food pile
        s.js(f"P.Tester.teleport({{x: {beside['x'] + 0.5}, y: {beside['y']}, z: {beside['z'] + 0.5}}})")
        s.wait(0.8)
        s.cmd("scriptevent ants:debug set food 10 Tester")
        s.wait(0.4)
        held = s.js(f"carry('Tester', '{item}')")
        s.js(f"use('Tester', {pile['x']}, {pile['y']}, {pile['z']})")
        s.wait(0.8)
        food = s.dump()["colony"]["food"]
        check(f"...and puts it on the colony's food pile: +{value} food", held == 1 and food == 10 + value and worth.get(item) == value
              and item not in s.js("inv(P.Tester)"), f"held {held} food {food} worth {worth.get(item)}")
    village(s, "drop reset")


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("gamerule dodaylightcycle false")
            s.cmd("time set noon")
            s.cmd("tickingarea add circle 32 0 0 4 village")     # (mobs away from a simulated player freeze without one)
            s.js(f"spawn('Tester', {FAR[0]}, {F}, {FAR[1]})")
            s.wait(2)
            s.cmd("scriptevent ants:wild off Tester")
            d = info(s)
            check("villagers drop food is switched on in a new world", d["on"] is True and d["made"] == 0, d)
            V0.update(d["V"])
            print("    numbers:", V0)
            print("    drops:", d["drops"])
            for number, fn in ((1, slice1), (2, slice2), (3, slice3), (4, slice4), (5, slice5)):
                if number in SLICES:
                    print(f"--- slice {number}", flush=True)
                    try:
                        fn(s)
                    except Exception as e:   # keep going: one broken slice should not hide the others
                        check(f"slice {number} ran to the end", False, repr(e)[:400])
            print("tps:", s.js("tps(5)", timeout=30))
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_village_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
