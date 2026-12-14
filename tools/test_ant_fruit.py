"""Ant Colony tests: fruit (every fruit in tools/ants/fruit.py: strawberry ... watermelon).

Same set-up as tools/test_ant_jobs.py (it borrows that file's helpers): a throw-away flat world, a
simulated player who is a weaver ant, one colony dug into a dirt hill.

Usage: python tools/test_ant_fruit.py [server-folder] [port] [slices]
    slices: any of 1 2 3 (default: all)
      1  picking, growing back, eating, planting, biting a plant off, carrying fruit home
      2  wild plants sprouting near the nest, gatherer ants picking fruit
      3  the wild plants (placed by hand with /place feature; a flat world grows none by itself)
"""
import sys
import time

from ant_bds import AntServer
from ants.fruit import FRUITS as TABLE
from test_ant_jobs import SERVER, PORT, results, check, dbg, until, Nest, stand, tap, ant_ids, clear_brood, food, xyz

SLICES = [int(a) for a in sys.argv[3:]] or [1, 2, 3]
# key: (plant, pick from, pick to, food) - straight from the table, so a new fruit is tested too
FRUITS = {f["key"]: (f["plant"], f["pick"][0], f["pick"][1], f["food"]) for f in TABLE}


def have(s, item):
    """How many of an item the test player carries."""
    n = 0
    for e in s.js("inv(P.Tester)"):
        if e == item:
            n += 1
        elif e.startswith(item + "x") and e[len(item) + 1:].isdigit():
            n += int(e[len(item) + 1:])
    return n


def put(s, p, plant, ripe):
    s.cmd(f"setblock {p['x']} {p['y']} {p['z']} ants:{plant} [\"ants:ripe\"={1 if ripe else 0}]")
    s.wait(0.3)


def blk(s, p):
    return s.js(f"blk({xyz(p)})")


def ripe(s, p):
    return s.js(f"blkState({xyz(p)}, 'ants:ripe')")


def fruit(s):
    return s.dump()["fruit"]


# ---------------------------------------------------------------- slice 1: the fruit itself
def slice1(s, n):
    e = n.exit
    # (a quiet colony: no eggs, nobody fetching or feeding, so the food store only moves when the test moves it)
    dbg(s, "fast 0")
    dbg(s, "set J.EGG_COST 999")
    clear_brood(s)
    for a in ant_ids(s):
        dbg(s, f"job guard {a}", 0.2)
    # a spot on the hill for every fruit: rows of five
    row = [{"x": e["x"] - 12 + 3 * (i % 5), "y": e["y"], "z": e["z"] + 24 + 3 * (i // 5)} for i in range(len(FRUITS))]
    stand(s, {"x": e["x"] - 6, "y": e["y"], "z": e["z"] + 22})
    s.js("P.Tester.runCommand('clear @s')")
    picked, after, again = {}, {}, {}
    for (key, (plant, low, high, _)), p in zip(FRUITS.items(), row):
        put(s, p, plant, True)
        stand(s, {**p, "z": p["z"] - 1})
        tap(s, p)
        picked[key] = have(s, f"ants:{key}")
        after[key] = (blk(s, p), ripe(s, p))
        tap(s, p)
        again[key] = have(s, f"ants:{key}")
    check("every fruit has a plant you can set down with fruit on it",
          all(v[0] == f"ants:{FRUITS[k][0]}" for k, v in after.items()), after)
    check("tapping a ripe plant picks the right number of fruit",
          all(FRUITS[k][1] <= picked[k] <= FRUITS[k][2] for k in FRUITS), picked)
    check("...and leaves the plant standing with no fruit on it", all(v[1] == 0 for v in after.values()), after)
    check("tapping a plant with no fruit gives nothing", again == picked, f"{picked} {again}")

    # growing back
    dbg(s, "fset REGROW 1")
    t0 = time.time()
    back = until(s, 45, lambda: all(ripe(s, p) == 1 for p in row), 2)
    check("fruit grows back by itself", back, f"{time.time() - t0:.0f}s {[ripe(s, p) for p in row]}")
    dbg(s, "fset REGROW 100000")
    for p in row:
        put(s, p, blk(s, p).split(":")[1], False)
    s.wait(25)
    check("...and not before its time", all(ripe(s, p) == 0 for p in row), [ripe(s, p) for p in row])

    # eating
    s.js("P.Tester.runCommand('clear @s')")
    s.js("hold('Tester', 'ants:strawberry', 3)")
    s.js("P.Tester.getComponent('minecraft:player.hunger').setCurrentValue(6)")
    s.wait(0.3)
    s.js("P.Tester.useItemInSlot(0)")
    s.wait(2.5)
    s.js("P.Tester.stopUsingItem()")
    hunger = s.js("P.Tester.getComponent('minecraft:player.hunger').currentValue")
    check("a hungry player can eat a strawberry", s.js("hand('Tester')") == "ants:strawberryx2" and hunger > 6,
          f"hand {s.js('hand(' + repr('Tester') + ')')} hunger {hunger}")
    s.js("hold('Tester', 'ants:lemon', 2)")
    s.js("P.Tester.getComponent('minecraft:player.hunger').setCurrentValue(6)")
    s.wait(0.3)
    s.js("P.Tester.useItemInSlot(0)")
    s.wait(3.0)
    s.js("P.Tester.stopUsingItem()")
    speed = s.js("P.Tester.getEffect('speed')?.amplifier ?? -1")
    check("eating a lemon is sour: you zoom for a moment", s.js("hand('Tester')") == "ants:lemonx1" and speed == 1,
          f"hand {s.js('hand(' + repr('Tester') + ')')} speed {speed}")

    # planting
    spot = {"x": e["x"] + 6, "y": e["y"] - 1, "z": e["z"] + 24}      # a grass block of the hill
    above = {**spot, "y": spot["y"] + 1}
    s.cmd(f"setblock {xyz(above).replace(',', '')} air")
    tap(s, spot, "ants:clementine", 3)
    check("holding a fruit and tapping grass plants it (no fruit on it yet)",
          blk(s, above) == "ants:clementine_tree" and ripe(s, above) == 0 and s.js("hand('Tester')") == "ants:clementinex2",
          f"{blk(s, above)} ripe {ripe(s, above)} hand {s.js('hand(' + repr('Tester') + ')')}")
    stone = {"x": e["x"] + 9, "y": e["y"] - 1, "z": e["z"] + 24}
    s.cmd(f"setblock {xyz(stone).replace(',', '')} stone")
    tap(s, stone, "ants:clementine", 3)
    over = blk(s, {**stone, "y": stone["y"] + 1})
    check("...but not on stone", over == "minecraft:air" and s.js("hand('Tester')") == "ants:clementinex3", over)

    # biting a plant off
    put(s, above, "clementine_tree", True)
    s.js("P.Tester.runCommand('clear @s')")
    stand(s, {"x": above["x"] - 1, "y": above["y"], "z": above["z"]})
    s.js(f"P.Tester.breakBlock({{x: {above['x']}, y: {above['y']}, z: {above['z']}}})")
    until(s, 10, lambda: blk(s, above) == "minecraft:air", 0.5)
    s.wait(1.5)
    lying = s.js(f"drops({above['x']}, {above['y']}, {above['z']}, 4)")
    got = have(s, "ants:clementine") + lying.count("ants:clementine")
    check("biting off a plant with fruit drops its fruit", blk(s, above) == "minecraft:air" and got >= 1, f"{blk(s, above)} {lying} {got}")

    # carrying fruit home
    dbg(s, "set food 10")
    stand(s, {"x": n.pile["x"], "y": n.pile["y"], "z": n.pile["z"] - 1})
    worth = {}
    for key, (_, _, _, value) in FRUITS.items():
        dbg(s, "set food 10", 0.3)      # (the food store is full at 50: all the fruit together would reach it)
        before = food(s)
        tap(s, n.pile, f"ants:{key}", 1)
        worth[key] = food(s) - before
    check("each fruit is worth its food at the food pile", worth == {k: v[3] for k, v in FRUITS.items()}, worth)
    stand(s, {"x": e["x"], "y": e["y"], "z": e["z"] - 2})


# ---------------------------------------------------------------- slice 2: near the nest
def slice2(s, n):
    dbg(s, "fast 0")
    e = n.exit
    box = f"{e['x'] - 12} {e['y'] - 3} {e['z'] - 12} {e['x'] + 12} {e['y'] + 3} {e['z'] + 12}"
    for plant, *_ in FRUITS.values():
        s.cmd(f"fill {box} air replace ants:{plant}")
    s.cmd(f"fill {box} air replace ants:food_find")
    dbg(s, "set fruit_t 1")
    dbg(s, "tick 1 5")
    one = fruit(s)["spots"]
    far = [round(((p["x"] - e["x"]) ** 2 + (p["z"] - e["z"]) ** 2) ** 0.5, 1) for p in one]
    check("a wild fruit plant sprouts near the nest door, with fruit on it",
          len(one) == 1 and one[0]["ripe"] and 3 <= far[0] <= 11, f"{one} {far}")
    for _ in range(6):
        dbg(s, "set fruit_t 1")
        dbg(s, "tick 1 5")
    many = fruit(s)["spots"]
    kinds = {p["key"] for p in many}
    check("never more than 4 of them, and all different kinds", len(many) == 4 and len(kinds) == 4, many)
    s.cmd("scriptevent ants:fruit sprout lemon Tester")
    s.wait(0.6)
    forced = fruit(s)["spots"]
    check("the sprout command adds one on top (a lemon tree)", len(forced) == 5 and forced[-1]["key"] == "lemon", forced)

    # a gatherer picks them
    dbg(s, "set J.EGG_COST 999")
    clear_brood(s)
    dbg(s, "set food 10")
    g = ant_ids(s)[0]
    dbg(s, f"job gather {g}")
    t0 = time.time()
    got = until(s, 120, lambda: food(s) >= 15 and food(s), 2)
    spots = fruit(s)["spots"]
    bare = [p["key"] for p in spots if not p["ripe"]]
    check("a gatherer ant picks a ripe plant (5 food) and the plant has to grow back",
          got and bare and len(spots) == 5, f"{time.time() - t0:.0f}s food {food(s)} bare {bare}")
    dbg(s, f"job guard {g}")


# ---------------------------------------------------------------- slice 3: wild patches
def slice3(s, n):
    e = n.exit
    found = {}
    for i, (key, (plant, *_)) in enumerate(FRUITS.items()):
        x, z = e["x"] - 14 + 7 * (i % 5), e["z"] + 30 - 9 * (i // 5)      # rows of five patches
        s.cmd(f"fill {x - 4} {e['y']} {z - 4} {x + 4} {e['y'] + 2} {z + 4} air")
        for dx in (-2, 0, 2):
            s.cmd(f"place feature ants:fruit_{key}_single {x + dx} {e['y']} {z}")
            s.wait(0.3)
        found[key] = s.js(f"cnt('ants:{plant}', {x - 4}, {e['y']}, {z - 4}, {x + 4}, {e['y']}, {z + 4})")
    check("every wild-plant feature places its plant on grass", all(v == 3 for v in found.values()), found)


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
            for number, fn in ((1, slice1), (2, slice2), (3, slice3)):
                if number in SLICES:
                    print(f"--- slice {number}", flush=True)
                    try:
                        fn(s, n)
                    except Exception as e:   # keep going: one broken slice should not hide the others
                        check(f"slice {number} ran to the end", False, repr(e)[:400])
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_fruit_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
