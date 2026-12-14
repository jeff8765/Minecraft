"""Ant Colony tests: "drink drops" - what the Drink Room switches on in the other food features.

    - the soda machine in a Burger Bar pours Cola only for a colony with a Drink Room
    - a picnic has a drink in it only with a Drink Room
    - a villager's dropped food is sometimes a drink only with a Drink Room

Usage: python tools/test_ant_drink_drops.py [server-folder] [port]
(The features themselves have their own suites: test_ant_drinks.py, test_ant_restaurants.py,
test_ant_meals.py, test_ant_village.py.)
"""
import sys

from ant_bds import AntServer
from test_ant_jobs import SERVER, PORT, results, check, dbg, until, Nest, stand, tap
from ants.drinks import DRINKS as DRINK_TABLE

DRINKS = ["ants:" + d["key"] for d in DRINK_TABLE]      # every drink in tools/ants/drinks.py


def carried(s):
    """{item id: how many} for the test player."""
    out = {}
    for e in s.js("inv(P.Tester)"):
        item, _, n = e.rpartition("x")
        if item and n.isdigit():
            out[item] = out.get(item, 0) + int(n)
        else:
            out[e] = out.get(e, 0) + 1
    return out


def drinks(s):
    return sum(n for item, n in carried(s).items() if item in DRINKS)


def empty(s):
    s.js("P.Tester.runCommand('clear @s')")
    s.wait(0.3)


def picnic(s, spot):
    """Lay a picnic out at the player's feet and open it."""
    stand(s, spot)
    s.cmd("scriptevent ants:picnic here Tester")
    s.wait(0.8)
    tap(s, spot)
    s.wait(0.6)


def villager_drops(s, n=6):
    """The nearest villager drops n times; the item ids."""
    got = []
    for _ in range(n):
        s.cmd("kill @e[type=item]")
        s.wait(0.3)
        s.cmd("scriptevent ants:village now Tester")
        s.wait(0.6)
        got.append((s.dump()["village"]["last"] or {}).get("item"))
    s.cmd("kill @e[type=item]")
    return got


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("time set noon")
            d = s.colony("Tester", "weaver")
            for off in ("wild off", "raid off", "debug fset SPROUT_MAX 0", "debug fast 0"):
                s.cmd(f"scriptevent ants:{off} Tester")
            n = Nest(d["colony"]["nest"])
            e = n.exit
            s.js("P.Tester.setGameMode('Creative')")      # (the cook takes no notice of a Creative player)

            # a Burger Bar on the hill, a villager in a little pen, and a spot for picnics
            bar = {"x": e["x"], "y": e["y"], "z": e["z"] + 20}
            stand(s, bar)
            s.cmd("scriptevent ants:restaurant here Tester")
            box = f"{bar['x'] - 16}, {bar['y'] - 1}, {bar['z'] - 16}, {bar['x'] + 16}, {bar['y'] + 4}, {bar['z'] + 16}"
            soda = until(s, 20, lambda: s.js(f"where('ants:soda_machine', {box})"), 2)
            check("a Burger Bar with a soda machine was built", soda, soda)
            soda = {"x": soda[0], "y": soda[1], "z": soda[2]} if soda else None
            green = {"x": e["x"] - 12, "y": e["y"], "z": e["z"] + 8}
            vx, vz = e["x"] + 12, e["z"] + 8
            s.cmd(f"fill {vx - 1} {e['y']} {vz - 1} {vx + 1} {e['y']} {vz + 1} oak_fence")
            s.cmd(f"setblock {vx} {e['y']} {vz} air")
            s.js(f"villager({vx + 0.5}, {e['y']}, {vz + 0.5})")
            near_villager = {"x": vx - 3, "y": e["y"], "z": vz}
            dbg(s, "dset VILLAGER_DRINK 1")

            # ---- no Drink Room yet
            empty(s)
            if soda:
                stand(s, {"x": soda["x"], "y": soda["y"], "z": soda["z"] - 1})
                tap(s, soda)
            check("without a Drink Room the soda machine pours nothing", drinks(s) == 0, carried(s))
            empty(s)
            picnic(s, green)
            got = carried(s)
            check("...a picnic has meals but no drink", drinks(s) == 0 and sum(got.values()) >= 3, got)
            stand(s, near_villager)
            dropped = villager_drops(s)
            check("...and a villager never drops a drink", all(i and i not in DRINKS for i in dropped), dropped)

            # ---- with the Drink Room
            s.cmd("scriptevent ants:drinks unlock Tester")
            s.wait(2)
            check("the Drink Room is unlocked", s.dump()["drinks"].get("unlocked"), str(s.dump()["drinks"])[:200])
            empty(s)
            if soda:
                stand(s, {"x": soda["x"], "y": soda["y"], "z": soda["z"] - 1})
                tap(s, soda)
            check("with a Drink Room the soda machine pours a Cola", carried(s).get("ants:cola") == 1 and drinks(s) == 1, carried(s))
            empty(s)
            picnic(s, green)
            got = carried(s)
            check("...a picnic has one drink in it as well", drinks(s) == 1 and sum(got.values()) >= 4, got)
            stand(s, near_villager)
            dropped = villager_drops(s)
            check("...and a villager's drop can be a drink", all(i in DRINKS for i in dropped), dropped)
            dbg(s, "dset VILLAGER_DRINK 0")
            dropped = villager_drops(s)
            check("...or never, when that number is 0", all(i and i not in DRINKS for i in dropped), dropped)

            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_drink_drops_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
