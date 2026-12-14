"""Ant Colony tests: picnic food (the six meals, eating them, what they are worth to the colony, the
crafting recipes, and the picnic that turns up near the nest door).

Same set-up as tools/test_ant_jobs.py: a throw-away flat world, the Beta APIs experiment, a GameTest
simulated player and one colony dug into a dirt hill.

Usage: python tools/test_ant_meals.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 6 (default: all), e.g.  python tools/test_ant_meals.py server_stone 19370 5 6
A full run takes about 6 minutes.

Things a server test cannot see (check these in the real game): what the pictures and the picnic block
look like, the words on the screen, the arrow above the hotbar, the guide page, and putting things in a
crafting grid (the test only asks the game whether it knows each recipe and has it unlocked).
"""
import math
import sys
import time

from ant_bds import AntServer
from ants.meals import MEALS

args = sys.argv[1:]
SERVER = args[0] if args else "server_stone"
PORT = int(args[1]) if len(args) > 1 else 19370
PARTS = [int(a) for a in args[2:]] or [1, 2, 3, 4, 5, 6]
IDS = ["ants:" + m["key"] for m in MEALS]
HILL = (80, 80, 119, 119)       # x0, z0, x1, z1 of ant_bds.hill()
# the game's colour marks and the arrows, written as codes (the Windows console cannot print them)
GOLD, RESET, UP, LEFT = chr(0xA7) + "6", chr(0xA7) + "r", chr(0x2191), chr(0x2190)
results = []
measured = {}                   # what a thing is worth to the colony, as part 3 measured it


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 90 else ''}", flush=True)


def dbg(s, text, wait=0.4):
    """/scriptevent ants:debug ... for the test player."""
    s.cmd(f"scriptevent ants:debug {text} Tester")
    s.wait(wait)


def picnic_cmd(s, text="", wait=0.6):
    s.cmd(f"scriptevent ants:picnic {text} Tester".replace("  ", " "))
    s.wait(wait)


def meals(s):
    return s.dump()["meals"]


def food(s):
    return s.dump()["colony"]["food"]


def until(s, seconds, fn, every=1.0):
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
        self.c, self.f, self.rt = record["c"], record["f"], record["r"]
        self.exit, self.pile = record["exit"], record["pile"]

    def at(self, ff, rr, up=0):
        return {"x": self.c["x"] + ff * self.f["x"] + rr * self.rt["x"], "y": self.c["y"] + up,
                "z": self.c["z"] + ff * self.f["z"] + rr * self.rt["z"]}


def xyz(p):
    return f"{p['x']}, {p['y']}, {p['z']}"


def block(s, p):
    return s.js(f"blk({xyz(p)})")


def stand(s, p, dx=0.5, dz=0.5):
    s.js(f"P.Tester.teleport({{x: {p['x'] + dx}, y: {p['y']}, z: {p['z'] + dz}}})")
    s.wait(0.6)


def tap(s, p, item="minecraft:stick", amount=1, sneak=False):
    """The test player taps a block holding `item` (a stick stands for empty jaws: a simulated player
    with a really empty hand sends no tap at all)."""
    s.js(f"hold('Tester', {repr(item)}, {amount})")
    s.js(f"P.Tester.isSneaking = {'true' if sneak else 'false'}")
    s.wait(0.2)
    s.js(f"use('Tester', {xyz(p)})")
    s.wait(0.6)
    if sneak:
        s.js("P.Tester.isSneaking = false")


def carried(s):
    """How many of each meal the test player carries."""
    have = s.js("have(P.Tester)")
    return {i: have.get(i, 0) for i in IDS}


def picnics_on_hill(s, e):
    return s.js(f"cnt('ants:picnic', {HILL[0]}, {e['y'] - 4}, {HILL[1]}, {HILL[2]}, {e['y'] + 4}, {HILL[3]})")


def force_picnic(s):
    """Run the picnic timer out. Returns the meals part of the dump."""
    dbg(s, "set picnic_t 1")
    dbg(s, "tick 1 5")
    return meals(s)


# ---------------------------------------------------------------- part 1: the six items
def part1(s, n):
    before = carried(s)
    picnic_cmd(s, "meals")
    after = carried(s)
    check("the picnic meals command gives one of each of the six meals", all(after[i] == before[i] + 1 for i in IDS), after)
    sizes = {m["key"]: s.js(f"stackSize('ants:{m['key']}')") for m in MEALS}
    check("every meal stacks to 64", all(v == 64 for v in sizes.values()), sizes)
    names = {}
    for m in MEALS:
        ok, text = s.cmd(f"give Tester ants:{m['key']} 1")
        names[m["key"]] = text
    wrong = {k: t for k, t in names.items() if t != f"Gave {next(m['name'] for m in MEALS if m['key'] == k)} * 1 to Tester"}
    check("the game knows every meal by its name (Hamburger, Hot Dog, ...)", not wrong, wrong)
    values = meals(s)["values"]
    want = {m["key"]: m["food"] for m in MEALS}
    check("the colony's food table has every meal at the value in meals.py", values == want, values)
    tags = [s.js(f"new mc.ItemStack('ants:{m['key']}', 1).hasTag('minecraft:is_food')") for m in MEALS]
    check("every meal counts as food (the minecraft:is_food tag)", all(tags), tags)


# ---------------------------------------------------------------- part 2: eating
def part2(s, n):
    for m in MEALS:
        item = "ants:" + m["key"]
        s.js("setHunger(P.Tester, 4)")
        s.js("setSat(P.Tester, 0)")
        r = s.js(f"eat('Tester', '{item}', 2, {int(m['seconds'] * 20) + 14})", timeout=30)
        ok = r["left"] == item + "x1" and r["after"] == 4 + m["hunger"] and r["done"] == [item]
        # (the game's rule for the hidden "stay full" number: hunger x filling x 2, never more than the food bar)
        full = min(4 + m["hunger"], m["hunger"] * m["filling"] * 2)
        check(f"a hungry player eats a {m['name']}: one is used up, the food bar goes up by {m['hunger']}",
              ok and abs(r["sat"] - full) < 0.05, f"{r} (stay-full number should be {full})")
    s.js("setHunger(P.Tester, 4)")
    r = s.js("eat('Tester', 'ants:hamburger', 2, 20)", timeout=30)
    check("eating takes time: stop after one second and the hamburger is still whole", r["left"] == "ants:hamburgerx2" and r["after"] == 4 and not r["done"], r)
    # A full tummy: real players cannot eat then (the items say can_always_eat: false). A simulated player
    # is a poor judge of that: measured here, it refuses bread but eats the game's own APPLES when full.
    # So this is only a real check when the game's own food behaves; otherwise it is printed, not judged.
    ate = []
    for item in ("minecraft:bread", "minecraft:apple", "ants:hamburger", "ants:salad", "minecraft:bread"):
        s.js("setHunger(P.Tester, 20)")
        r = s.js(f"eat('Tester', '{item}', 2, 50)", timeout=30)
        ate.append((item, bool(r["done"])))
    if any(done for item, done in ate if item.startswith("minecraft:")):
        print("[INFO] 'you cannot eat when you are full' cannot be checked with a simulated player (it eats some of the game's own food",
              "when full too). Eaten on a full tummy:", ", ".join(f"{i.split(':')[1]} {'yes' if d else 'no'}" for i, d in ate), flush=True)
    else:
        check("a full player cannot eat a meal (the same as bread and apples)", not any(done for item, done in ate), ate)
    s.js("setHunger(P.Tester, 20)")


# ---------------------------------------------------------------- part 3: what the colony gets
def part3(s, n):
    dbg(s, "fast 0")
    dbg(s, "set J.EGG_COST 999")
    s.cmd("scriptevent ants:jobs follow Tester")      # (so no gatherer changes the food store meanwhile)
    s.wait(0.5)
    stand(s, n.at(0, 4))
    for m in MEALS:
        item = "ants:" + m["key"]
        dbg(s, "set food 0", 0.3)
        tap(s, n.pile, item, 2)
        f, hand = food(s), s.js("hand('Tester')")
        measured[m["key"]] = f
        check(f"tap the food pile with a {m['name']}: one goes in, the colony gets {m['food']} food", f == m["food"] and hand == item + "x1", f"{f} {hand}")
    dbg(s, "set food 0", 0.3)
    tap(s, n.pile, "ants:french_fries", 3, sneak=True)
    fries = next(m["food"] for m in MEALS if m["key"] == "french_fries")
    f, hand = food(s), s.js("hand('Tester')")
    check("sneak + tap: a whole stack of French fries goes in", f == 3 * fries and hand == "", f"{f} {hand}")
    # what the things a meal is made from are worth (for the recipe check in part 4)
    for thing in sorted({t for m in MEALS for t in m["made_from"]}):
        dbg(s, "set food 0", 0.3)
        tap(s, n.pile, "minecraft:" + thing, 1)
        measured[thing] = food(s)
    print("   worth to the colony:", {k: v for k, v in measured.items()}, flush=True)
    # the queen takes them too
    dbg(s, "set food 0", 0.3)
    s.js("(() => { const p = P.Tester; hold('Tester', 'ants:hamburger', 2); const q = queen(); p.teleport({x: q.location.x + 1.2, y: q.location.y, z: q.location.z}); return 1 })()")
    s.wait(1)
    s.js("P.Tester.interactWithEntity(queen())")
    s.wait(1)
    burger = next(m["food"] for m in MEALS if m["key"] == "hamburger")
    f, hand = food(s), s.js("hand('Tester')")
    check("tapping the queen with a hamburger feeds the colony too", f == burger and hand == "ants:hamburgerx1", f"{f} {hand}")
    dbg(s, "set food 10")
    s.cmd("scriptevent ants:jobs work Tester")
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})


# ---------------------------------------------------------------- part 4: crafting recipes
def part4(s, n):
    # "recipe take" only works for a recipe the game knows AND the player already has unlocked.
    # A fresh player was never given these: they are unlocked from the start (and taking an
    # always-unlocked recipe away does nothing: the game hands it straight back).
    took = {m["key"]: s.cmd(f"recipe take Tester ants:meal_{m['key']}") for m in MEALS}
    check("the game knows all six recipes and a new player has them unlocked already",
          all(ok and "Removed recipe" in text for ok, text in took.values()), took)
    # (two controls, so the check above means something: a recipe that does not exist, and one of the
    #  game's own that this player has not unlocked yet)
    ok, text = s.cmd("recipe take Tester ants:meal_moon_cheese")      # (spaghetti was the made-up one here until it became a real dinner)
    ok2, text2 = s.cmd("recipe take Tester minecraft:pumpkin_pie")
    check("(a recipe that does not exist is refused, and so is one the player has not unlocked)", not ok and not ok2, f"{text} / {text2}")
    things = sorted({t for m in MEALS for t in m["made_from"]})
    real = {t: s.js(f"(() => {{ try {{ return new mc.ItemStack('minecraft:{t}', 1).typeId; }} catch (e) {{ return 'none'; }} }})()") for t in things}
    check("everything a recipe needs is a real item in this game version", all(v == "minecraft:" + t for t, v in real.items()), real)
    if all(t in measured for t in things):
        lost = {m["key"]: (m["makes"] * m["food"], sum(measured[t] for t in m["made_from"])) for m in MEALS
                if m["makes"] * m["food"] < sum(measured[t] for t in m["made_from"])}
        check("cooking never loses food: what a recipe makes is worth at least what went in", not lost, lost)
    else:
        print("[INFO] part 3 did not run, so 'cooking never loses food' was not checked", flush=True)


# ---------------------------------------------------------------- part 5: the picnic
def flat_dist(a, b):
    return math.hypot(a["x"] - b["x"], a["z"] - b["z"])


def plain(text):
    """Text that the Windows console can print (colour marks and arrows become backslash codes)."""
    return str(text).encode("ascii", "backslashreplace").decode()


def part5(s, n):
    e = n.exit
    dbg(s, "fast 0")
    d = meals(s)
    m_ = d["M"]
    check("a new colony has no picnic yet; the first one is due within 5 minutes",
          d["picnic"] is None and 0 < d["picnic_t"] <= m_["FIRST"] and picnics_on_hill(s, e) == 0, f"{d['picnic']} {d['picnic_t']}")
    d = force_picnic(s)
    spot = d["picnic"]
    count = picnics_on_hill(s, e)
    check("when the timer runs out a picnic is laid out", spot and block(s, spot) == "ants:picnic" and count == 1, f"{spot} count {count}")
    if not spot:
        return
    far = flat_dist(spot, e)
    under = block(s, {"x": spot["x"], "y": spot["y"] - 1, "z": spot["z"]})
    check("...on the grass, 10 to 18 blocks from the nest door (further out than lucky finds)",
          m_["NEAR"] - 0.75 <= far <= m_["FAR"] + 0.75 and under == "minecraft:grass_block", f"{far:.1f} blocks, on {under}")
    check("...and the timer starts again (10 minutes)", d["picnic_t"] == m_["EVERY"] and d["pointing"], f"{d['picnic_t']} pointing {d['pointing']}")
    said = d["said"] or ""
    check("...and chat tells the player: A picnic! ... N blocks away, which way",
          said.startswith(GOLD + "A picnic!") and "blocks away, " in said and "Bite it open" in said, plain(said))
    for _ in range(3):
        d = force_picnic(s)
    check("never a second picnic while one is waiting (the timer just starts again)",
          picnics_on_hill(s, e) == 1 and d["picnic"] == spot and d["picnic_t"] == m_["EVERY"], f"{picnics_on_hill(s, e)} {d['picnic']}")
    check("...the player gets a reminder instead", (d["said"] or "").startswith(GOLD + "The picnic is still waiting"), plain(d["said"]))
    picnic_cmd(s)
    check("the picnic command does not add a second one either", picnics_on_hill(s, e) == 1 and meals(s)["picnic"] == spot)

    # "12 blocks away, to your left": stand 5 blocks north of it and turn round on the spot
    # (north of it when the hill has room there, else south of it)
    north = spot["z"] - 5 >= HILL[1] + 2
    said = {}
    s.js(f"P.Tester.teleport({{x: {spot['x'] + 0.5}, y: {spot['y']}, z: {spot['z'] + (-4.5 if north else 5.5)}}})")
    s.wait(0.6)
    for name, yaw in (("south", 0), ("west", 90), ("north", 180), ("east", -90)):
        s.js(f"P.Tester.setRotation({{x: 0, y: {yaw}}})")
        s.wait(0.4)
        said[name] = meals(s)["where"]
    sides = ["straight ahead", "to your left", "behind you", "to your right"]      # looking south, west, north, east
    if not north:
        sides = sides[2:] + sides[:2]
    want = {name: f"5 blocks away, {side}" for name, side in zip(("south", "west", "north", "east"), sides)}
    check("the hint says how far and which way from where YOU are looking", said == want, said)

    # the arrow above the hotbar: out on the grass yes; standing right at the picnic or down in the nest no
    s.js(f"P.Tester.setRotation({{x: 0, y: {0 if north else 180}}})")
    s.wait(3)
    facing = meals(s)["arrow"]
    s.js(f"P.Tester.setRotation({{x: 0, y: {90 if north else -90}}})")
    s.wait(3)
    sideways = meals(s)["arrow"]
    check("an arrow above the hotbar points to the waiting picnic (ahead of you, then on your left)",
          facing == f"{GOLD}Picnic{RESET} {UP} 5" and sideways == f"{GOLD}Picnic{RESET} {LEFT} 5", f"{plain(facing)} / {plain(sideways)}")
    stand(s, spot)
    s.wait(4)
    close = meals(s)["arrow"]
    stand(s, n.at(1, 1))
    s.wait(4)
    below = meals(s)["arrow"]
    check("no arrow when you stand right at the picnic, or down in the nest", close is None and below is None, f"{plain(close)} / {plain(below)}")

    # bite it open
    had = carried(s)
    stand(s, spot)
    s.js(f"P.Tester.breakBlock({{x: {spot['x']}, y: {spot['y']}, z: {spot['z']}}})")
    gone = until(s, 8, lambda: block(s, spot) == "minecraft:air", 0.5)
    s.wait(0.6)
    got = {i: carried(s)[i] - had[i] for i in IDS}
    d = meals(s)
    total = sum(got.values())
    check("biting a picnic open gives 3 to 5 meals", gone and m_["MEALS_MIN"] <= total <= m_["MEALS_MAX"] and min(got.values()) >= 0, f"{got}")
    names = {"ants:" + m["key"]: m["name"] for m in MEALS}
    bar = d["bar"] or ""
    check("...a friendly line above the hotbar names what you found",
          bar.startswith(f"{GOLD}Picnic time!{RESET} You found ") and all((f"{k} x {names[i]}" if k > 1 else names[i]) in bar for i, k in got.items() if k),
          plain(bar))
    check("...the first picnic also explains in chat what to do with the food", "feast for an ant" in (d["said"] or ""), plain(d["said"]))
    check("...the add-on remembers what was in it, and the picnic is gone",
          d["picnic"] is None and d["opened"] == 1 and d["last"] == {k: v for k, v in got.items() if v} and not d["pointing"], f"{d['last']} {d['picnic']} {d['opened']}")
    lying = s.js(f"drops({spot['x'] + 0.5}, {spot['y']}, {spot['z'] + 0.5}, 4)")
    check("the block itself drops nothing", lying == [], lying)

    # the command lays out a new one; this time tap it, with food in the hand
    picnic_cmd(s)
    d = meals(s)
    spot = d["picnic"]
    check("the picnic command lays a new one out when none is waiting", spot and block(s, spot) == "ants:picnic" and picnics_on_hill(s, e) == 1, spot)
    if spot:
        stand(s, spot)
        s.js("setHunger(P.Tester, 6)")
        tap(s, spot, "ants:salad", 1)
        s.wait(2.5)     # (long enough to eat the salad, if tapping wrongly started a meal)
        hand = s.js("hand('Tester')")
        d = meals(s)
        total = sum(d["last"].values()) if d["last"] else 0
        check("tapping a picnic opens it too", block(s, spot) == "minecraft:air" and d["opened"] == 2 and m_["MEALS_MIN"] <= total <= m_["MEALS_MAX"], f"{d['last']}")
        check("...and the food in your hand is not eaten by the tap", s.js("hungerOf(P.Tester)") == 6 and hand.startswith("ants:salad"), f"{hand} hunger {s.js('hungerOf(P.Tester)')}")
        s.js("setHunger(P.Tester, 20)")

    # no open ground in reach: nothing is laid out, and the colony looks again soon
    dbg(s, "picnic NEAR 60")
    dbg(s, "picnic FAR 62")
    d = force_picnic(s)
    check("with no open ground in reach no picnic appears, and the colony looks again 30 seconds later",
          d["picnic"] is None and d["picnic_t"] == m_["RETRY"] and picnics_on_hill(s, e) == 0, f"{d['picnic']} {d['picnic_t']}")
    dbg(s, f"picnic NEAR {m_['NEAR']}")
    dbg(s, f"picnic FAR {m_['FAR']}")

    # a picnic at your feet, without a colony's help
    here = {"x": 112, "y": e["y"], "z": 112}
    stand(s, here)
    picnic_cmd(s, "here")
    check("'picnic here' puts one at your feet", block(s, here) == "ants:picnic", block(s, here))
    s.cmd(f"setblock {here['x']} {here['y']} {here['z']} air")
    picnic_cmd(s, "info")
    picnic_cmd(s, "menu", 1.0)
    stand(s, {"x": e["x"], "y": e["y"], "z": e["z"] - 2})


# ---------------------------------------------------------------- part 6: twenty picnics
def part6(s, n, rounds=20):
    e = n.exit
    dbg(s, "fast 0")
    m_ = meals(s)["M"]
    spots, hauls, bad = [], [], []
    for i in range(rounds):
        picnic_cmd(s, "", 0.4)
        d = meals(s)
        spot = d["picnic"]
        if not spot:
            bad.append(f"round {i}: no picnic")
            continue
        under = block(s, {"x": spot["x"], "y": spot["y"] - 1, "z": spot["z"]})
        far = flat_dist(spot, e)
        if not (m_["NEAR"] - 0.75 <= far <= m_["FAR"] + 0.75) or under != "minecraft:grass_block" or spot["y"] != e["y"]:
            bad.append(f"round {i}: {spot} {far:.1f} on {under}")
        spots.append((spot["x"], spot["z"]))
        stand(s, spot)
        tap(s, spot)
        d = meals(s)
        if block(s, spot) != "minecraft:air" or d["picnic"] is not None:
            bad.append(f"round {i}: not opened")
            s.cmd(f"setblock {spot['x']} {spot['y']} {spot['z']} air")
            continue
        hauls.append(d["last"])
    dists = sorted(round(math.hypot(x - e["x"], z - e["z"]), 1) for x, z in spots)
    check(f"{rounds} picnics in a row: every one on the hill's grass, 10 to 18 blocks from the door",
          not bad and len(spots) == rounds, bad[:4])
    check("...in many different places", len(set(spots)) >= rounds // 2, f"{len(set(spots))} different spots")
    sizes = [sum(h.values()) for h in hauls]
    check("...each with 3 to 5 meals", sizes and all(m_["MEALS_MIN"] <= k <= m_["MEALS_MAX"] for k in sizes) and len(set(sizes)) > 1, sizes)
    seen = {}
    for h in hauls:
        for item, k in h.items():
            seen[item] = seen.get(item, 0) + k
    check("...and all six meals turn up", set(seen) == set(IDS), seen)
    worth = {m["key"]: m["food"] for m in MEALS}
    feast = [sum(worth[item.split(":")[1]] * k for item, k in h.items()) for h in hauls]
    if feast:
        print(f"   distances {dists[0]} to {dists[-1]} (average {sum(dists) / len(dists):.1f});",
              f"meals per picnic {min(sizes)} to {max(sizes)} (average {sum(sizes) / len(sizes):.1f});",
              f"food per picnic {min(feast)} to {max(feast)} (average {sum(feast) / len(feast):.1f}); meals seen {seen}", flush=True)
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
            s.cmd("scriptevent ants:raid off Tester")   # ...and no surprise raids (these tests wind the colony's clock on)
            n = Nest(d["colony"]["nest"])
            s.wait(1)
            s.cmd("scriptevent ants:debug fast 0 Tester")   # the colony's clock only moves when a test says so
            for number, fn in ((1, part1), (2, part2), (3, part3), (4, part4), (5, part5), (6, part6)):
                if number in PARTS:
                    print(f"--- part {number}", flush=True)
                    try:
                        fn(s, n)
                    except Exception as e:   # keep going: one broken part should not hide the others
                        check(f"part {number} ran to the end", False, repr(e)[:400])
                        s.wait(2)
            print("tps:", s.js("tps(5)", timeout=30))
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_meals_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
