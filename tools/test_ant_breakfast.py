"""Ant Colony tests: breakfast (toast, fried egg, bacon, sausage, waffle, breakfast croissant) and the newer
drinks (cranberry juice, soy milk, almond milk, clementine juice, strawberry juice, strawberry milk; and
lemonade, which is older but can now be crafted).

Same set-up as tools/test_ant_meals.py (it borrows that file's helpers): a throw-away flat world, the
Beta APIs experiment, a GameTest simulated player and one colony dug into a dirt hill.

Usage: python tools/test_ant_breakfast.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 6 (default: all)
      1  the items: names, stacks, the food tag, the colony's food table, the drinks in the lucky dip
      2  eating breakfast (the food bar goes up) and drinking the new drinks (their boosts)
      3  what each is worth at the colony's food pile
      4  recipes: bacon, sausage, waffle, croissant and the juices are known; toast and fried eggs come out of a
         furnace, a smoker and a campfire; cooking never loses food
      5  breakfast picnics: a picnic laid out in the morning has only breakfast in it
      6  villagers drop breakfast
A full run takes about 5 minutes.

Things a server test cannot see (check these in the real game): what the pictures look like, the
Breakfast page of the Ant Guide, and putting things in a crafting grid.
"""
import json
import sys

from ant_bds import AntServer, FLOOR
from ants.meals import MEALS, BREAKFAST
from ants.drinks import DRINKS
import test_ant_meals as T
from test_ant_meals import check, dbg, picnic_cmd, meals, food, until, Nest, xyz, block, stand, tap, carried, plain

args = sys.argv[1:]
SERVER = args[0] if args else "server_plains"
PORT = int(args[1]) if len(args) > 1 else 19380
PARTS = [int(a) for a in args[2:]] or [1, 2, 3, 4, 5, 6]
IDS = ["ants:" + m["key"] for m in BREAKFAST]
LUNCH = ["ants:" + m["key"] for m in MEALS]
NEW_DRINKS = [d for d in DRINKS if d["key"] in ("cranberry_juice", "soy_milk", "almond_milk", "lemonade",
                                                  "clementine_juice", "strawberry_juice", "strawberry_milk")]
GOLD = chr(0xA7) + "6"
MORNING, NOON = 1000, 6000
measured = {}                   # what a thing is worth to the colony, as part 3 measured it


def have(s):
    return s.js("have(P.Tester)")


def village(s, text):
    """/scriptevent ants:village ... ; the answer line as a dict (None = no answer)."""
    for line in s.script("ants:village", f"{text} Tester", timeout=10):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


# ---------------------------------------------------------------- part 1: the items
def part1(s, n):
    before = have(s)
    picnic_cmd(s, "breakfast")
    after = have(s)
    check("'picnic breakfast' gives one of each breakfast food",
          all(after.get(i, 0) == before.get(i, 0) + 1 for i in IDS), {i: after.get(i, 0) for i in IDS})
    sizes = {m["key"]: s.js(f"stackSize('ants:{m['key']}')") for m in BREAKFAST}
    check("every breakfast food stacks to 64", all(v == 64 for v in sizes.values()), sizes)
    wrong = {}
    for thing in BREAKFAST + NEW_DRINKS:
        ok, text = s.cmd(f"give Tester ants:{thing['key']} 1")
        if text != f"Gave {thing['name']} * 1 to Tester":
            wrong[thing["key"]] = text
    check("the game knows them all by name (Toast ... Breakfast Croissant, Cranberry Juice ... Strawberry Milk)", not wrong, wrong)
    tags = {m["key"]: s.js(f"new mc.ItemStack('ants:{m['key']}', 1).hasTag('minecraft:is_food')") for m in BREAKFAST}
    check("every breakfast food counts as food (the minecraft:is_food tag)", all(tags.values()), tags)
    d = meals(s)
    want = {m["key"]: m["food"] for m in BREAKFAST}
    check("the colony's food table has every breakfast food at the value in meals.py", d["breakfast"] == want, d["breakfast"])
    check("...and the six picnic meals are still the only 'meals' (the picnic and restaurant code is unchanged)",
          set(d["values"]) == {m["key"] for m in MEALS}, list(d["values"]))
    drink_info = {d["key"]: s.js(f"(() => {{ const i = new mc.ItemStack('ants:{d['key']}', 1); "
                                 "return [i.hasTag('ants:drink'), i.hasTag('minecraft:is_food'), i.maxAmount] })()") for d in NEW_DRINKS}
    check("the new drinks carry the ants:drink and food tags and stack to 16", all(v == [True, True, 16] for v in drink_info.values()), drink_info)
    before = have(s)
    s.cmd("scriptevent ants:drinks give Tester")
    s.wait(0.6)
    after = have(s)
    check(f"'drinks give' hands out all {len(DRINKS)} drinks, the new ones too",
          all(after.get("ants:" + d["key"], 0) == before.get("ants:" + d["key"], 0) + 1 for d in DRINKS), {d["key"]: after.get("ants:" + d["key"], 0) for d in DRINKS})
    picks = s.dump()["drinks"]["random"]
    check("the lucky dip (randomDrink: Drink Cooler, picnics, villagers) has the new drinks in it",
          all(picks.get("ants:" + d["key"], 0) > 0 for d in NEW_DRINKS) and len(picks) == len(DRINKS), picks)
    s.js("P.Tester.runCommand('clear @s')")


# ---------------------------------------------------------------- part 2: eating and drinking
def part2(s, n):
    for m in BREAKFAST:
        item = "ants:" + m["key"]
        s.js("setHunger(P.Tester, 4)")
        s.js("setSat(P.Tester, 0)")
        r = s.js(f"eat('Tester', '{item}', 2, {int(m['seconds'] * 20) + 14})", timeout=30)
        full = min(4 + m["hunger"], m["hunger"] * m["filling"] * 2)
        ok = r["left"] == item + "x1" and r["after"] == 4 + m["hunger"] and r["done"] == [item] and abs(r["sat"] - full) < 0.05
        check(f"a hungry player eats a {m['name']}: one is used up, the food bar goes up by {m['hunger']}", ok, f"{r} (stay-full {full})")
    s.js("setHunger(P.Tester, 20)")
    left = -1
    for d in NEW_DRINKS:
        s.js(f"sip('Tester', 'ants:{d['key']}', 2)")
        s.wait(2.4)
        s.js("P.Tester.stopUsingItem()")
        s.wait(0.3)
        hand, amp = s.js("hand('Tester')"), s.js(f"amp('Tester', '{d['effect']}')")
        check(f"{d['name']} can be drunk with a full tummy and gives {d['effect']} {d['level']}",
              hand == f"ants:{d['key']}x1" and amp == d["level"] - 1, f"{hand} {d['effect']} level-1={amp}")
        if d["key"] == "almond_milk":
            left = s.js("P.Tester.getEffect('slow_falling')?.duration ?? -1")
    check("...for a while (almond milk: about 15 seconds)", 200 < left <= 300, left)
    s.js("(() => { for (const e of P.Tester.getEffects()) P.Tester.removeEffect(e.typeId); return 1 })()")
    s.js("P.Tester.runCommand('clear @s')")


# ---------------------------------------------------------------- part 3: what the colony gets
def part3(s, n):
    dbg(s, "fast 0")
    dbg(s, "set J.EGG_COST 999")
    s.cmd("scriptevent ants:jobs follow Tester")      # (so no gatherer changes the food store meanwhile)
    s.wait(0.5)
    stand(s, n.at(0, 4))
    for thing in BREAKFAST + NEW_DRINKS:
        item = "ants:" + thing["key"]
        dbg(s, "set food 0", 0.3)
        tap(s, n.pile, item, 2)
        f, hand = food(s), s.js("hand('Tester')")
        measured[item] = f
        check(f"tap the food pile with a {thing['name']}: one goes in, the colony gets {thing['food']} food",
              f == thing["food"] and hand == item + "x1", f"{f} {hand}")
    # what the things they are made from are worth (for the check in part 4)
    things = {"minecraft:" + t for m in BREAKFAST for t in m.get("made_from", []) + m.get("cook", [])}
    things |= {t for d in NEW_DRINKS for t in d.get("made_from", [])}
    for thing in sorted(things):
        dbg(s, "set food 0", 0.3)
        tap(s, n.pile, thing, 1)
        measured[thing] = food(s)
    print("   worth to the colony:", measured, flush=True)
    check("brown and blue eggs are worth the same as a plain egg (4)",
          measured.get("minecraft:egg") == measured.get("minecraft:brown_egg") == measured.get("minecraft:blue_egg") == 4, measured)
    dbg(s, "set food 10")
    s.cmd("scriptevent ants:jobs work Tester")
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})


# ---------------------------------------------------------------- part 4: recipes and cooking
def fill_cooker(s, p, kind, item):
    s.cmd(f"setblock {p[0]} {p[1]} {p[2]} {kind}")
    s.wait(0.3)
    return s.js(f"(() => {{ try {{ const c = ow.getBlock({{x: {p[0]}, y: {p[1]}, z: {p[2]}}}).getComponent('minecraft:inventory').container; "
                f"c.setItem(0, new mc.ItemStack('{item}', 1)); c.setItem(1, new mc.ItemStack('minecraft:coal', 1)); return c.size; }} "
                f"catch (e) {{ return 'ERR ' + e; }} }})()")


def cooked(s, p):
    return s.js(f"(() => {{ try {{ const it = ow.getBlock({{x: {p[0]}, y: {p[1]}, z: {p[2]}}}).getComponent('minecraft:inventory').container.getItem(2); "
                f"return it ? it.typeId + 'x' + it.amount : ''; }} catch (e) {{ return 'ERR ' + e; }} }})()")


def part4(s, n):
    crafted = [m for m in BREAKFAST if "made_from" in m]
    took = {m["key"]: s.cmd(f"recipe take Tester ants:meal_{m['key']}") for m in crafted}
    for d in NEW_DRINKS:
        if d.get("made_from"):
            took[d["key"]] = s.cmd(f"recipe take Tester ants:drink_{d['key']}")
    check(f"the game knows the recipes ({', '.join(took)}) and a new player has them unlocked",
          all(ok and "Removed recipe" in text for ok, text in took.values()), took)
    ok, text = s.cmd("recipe take Tester ants:meal_pancakes")
    check("(a recipe that does not exist is refused)", not ok, text)

    # furnaces and smokers on the far corner of the hill (inside its tickingarea)
    y = n.exit["y"]
    jobs = [("furnace", "minecraft:bread", "ants:toast"), ("furnace", "minecraft:egg", "ants:fried_egg"),
            ("smoker", "minecraft:bread", "ants:toast"), ("smoker", "minecraft:brown_egg", "ants:fried_egg"),
            ("smoker", "minecraft:blue_egg", "ants:fried_egg"),
            ("furnace", "minecraft:porkchop", "minecraft:cooked_porkchop")]     # (the control: the game's own recipe)
    spots = [(100 + 2 * i, y, 116) for i in range(len(jobs))]
    stand(s, {"x": 105, "y": y, "z": 113})
    sizes = [fill_cooker(s, p, kind, item) for p, (kind, item, _) in zip(spots, jobs)]
    check("(furnaces and smokers can be filled by the test)", all(v == 3 for v in sizes), sizes)
    # a campfire too: the player puts a slice of bread on it
    fire = (104, y, 112)
    s.cmd(f"setblock {fire[0]} {fire[1]} {fire[2]} campfire")
    s.js("clearItems()")
    s.js("hold('Tester', 'minecraft:bread', 1)")
    s.wait(0.3)
    s.js(f"use('Tester', {fire[0]}, {fire[1]}, {fire[2]})")
    s.wait(0.6)
    put_on = s.js("hand('Tester')") == ""
    # step away, or the toast the campfire drops lands in the player's pockets instead of on the ground
    stand(s, {"x": 105, "y": y, "z": 121})
    s.wait(13)
    out = {f"{kind} {item.split(':')[1]}": cooked(s, p) for p, (kind, item, _) in zip(spots, jobs)}
    want = {f"{kind} {item.split(':')[1]}": result + "x1" for kind, item, result in jobs}
    check("toast and fried eggs come out of a furnace and a smoker (bread; plain, brown and blue eggs)", out == want, out)
    # the campfire takes 30 seconds and then drops what it cooked
    got = until(s, 30, lambda: [i for i in s.js(f"lying({fire[0] + 0.5}, {fire[1]}, {fire[2] + 0.5}, 3)") if i[0] == "ants:toast"], 2)
    # (toast lying by the fire proves the bread went on; whether the hand empties depends on the game mode)
    check("a slice of bread on a campfire comes off as toast", got, f"put on: {put_on}, lying: {got}")
    for p in spots + [fire]:
        s.cmd(f"setblock {p[0]} {p[1]} {p[2]} air")
    s.js("clearItems()")

    things = [t for m in BREAKFAST for t in m.get("made_from", []) + m.get("cook", [])]
    if all("minecraft:" + t in measured for t in things):
        lost = {}
        for m in BREAKFAST:
            if "cook" in m:
                for t in m["cook"]:
                    if m["food"] < measured["minecraft:" + t]:
                        lost[f"{m['key']} from {t}"] = (m["food"], measured["minecraft:" + t])
            elif m["makes"] * m["food"] < sum(measured["minecraft:" + t] for t in m["made_from"]):
                lost[m["key"]] = (m["makes"] * m["food"], sum(measured["minecraft:" + t] for t in m["made_from"]))
        for d in NEW_DRINKS:
            if d.get("made_from") and d["food"] < sum(measured[t] for t in d["made_from"]):
                lost[d["key"]] = (d["food"], sum(measured[t] for t in d["made_from"]))
        check("cooking and crafting never lose food: what comes out is worth at least what went in", not lost, lost)
    else:
        print("[INFO] part 3 did not run, so 'cooking never loses food' was not checked", flush=True)
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})


# ---------------------------------------------------------------- part 5: breakfast picnics
def open_here(s, spot):
    stand(s, spot)
    tap(s, spot)
    return meals(s)


def part5(s, n):
    e = n.exit
    dbg(s, "fast 0")
    if meals(s)["picnic"]:
        p = meals(s)["picnic"]
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} air")
    s.cmd(f"time set {MORNING}")
    s.wait(0.5)
    d = T.force_picnic(s)
    spot = d["picnic"]
    check("in the morning the add-on knows it is morning", d["morning"] is True, d["morning"])
    check("a picnic laid out in the morning is a breakfast picnic, and chat says so",
          spot and spot.get("breakfast") is True and block(s, spot) == "ants:picnic" and (d["said"] or "").startswith(GOLD + "A breakfast picnic!"),
          f"{spot} {plain(d['said'])}")
    if not spot:
        return
    d = open_here(s, spot)
    haul = d["last"] or {}
    check("opening it gives 3 to 5 breakfast foods and nothing else",
          d["kind"] == "breakfast" and set(haul) <= set(IDS) and 3 <= sum(haul.values()) <= 5 and block(s, spot) == "minecraft:air", f"{d['kind']} {haul}")
    check("...and the line above the hotbar says Breakfast time!", (d["bar"] or "").startswith(GOLD + "Breakfast time!"), plain(d["bar"]))
    seen = dict(haul)
    for _ in range(7):
        picnic_cmd(s, "", 0.4)
        p = meals(s)["picnic"]
        if not p:
            continue
        d = open_here(s, p)
        if d["kind"] != "breakfast":
            seen["LUNCH?"] = seen.get("LUNCH?", 0) + 1
        for item, k in (d["last"] or {}).items():
            seen[item] = seen.get(item, 0) + k
    check("eight breakfast picnics: every breakfast food turns up, and no lunch", set(seen) == set(IDS), seen)

    # laid out in the morning, opened at noon: still breakfast (the picnic remembers)
    picnic_cmd(s, "", 0.4)
    p = meals(s)["picnic"]
    s.cmd(f"time set {NOON}")
    s.wait(0.5)
    d = open_here(s, p) if p else {"kind": None, "last": None}
    check("a breakfast picnic laid out in the morning is still breakfast when you open it at noon",
          d["kind"] == "breakfast" and set(d["last"] or {"x": 1}) <= set(IDS), f"{d['kind']} {d['last']}")
    # and at noon a new picnic is the normal kind
    d = T.force_picnic(s)
    p = d["picnic"]
    check("at noon a new picnic is a normal picnic", p and "breakfast" not in p and (d["said"] or "").startswith(GOLD + "A picnic!") and d["morning"] is False,
          f"{p} {plain(d['said'])}")
    if p:
        d = open_here(s, p)
        check("...with picnic meals in it, no breakfast", d["kind"] == "lunch" and set(d["last"] or {"x": 1}) <= set(LUNCH), f"{d['kind']} {d['last']}")
    stand(s, {"x": e["x"], "y": e["y"], "z": e["z"] - 2})


# ---------------------------------------------------------------- part 6: villagers drop breakfast
def part6(s, n):
    table = s.dump()["village"]["drops"]
    want = {"ants:" + m["key"]: m["villager"] for m in BREAKFAST if m["villager"] > 0}
    check("the villagers' drop table has the breakfast foods in it (weights from meals.py)",
          all(table.get(i) == w for i, w in want.items()), {i: table.get(i) for i in want})
    pen = (60, 100)
    s.cmd(f"tickingarea add circle {pen[0]} 0 {pen[1]} 2 vpen")
    s.wait(2)
    x, z = pen
    s.cmd(f"fill {x - 1} {FLOOR} {z - 1} {x + 1} {FLOOR} {z + 1} oak_fence")
    s.cmd(f"fill {x} {FLOOR} {z} {x} {FLOOR} {z} air")
    s.js(f"villager({x + 0.5}, {FLOOR}, {z + 0.5}, undefined, 'minecraft:villager_v2')")
    s.js(f"P.Tester.teleport({{x: {x - 5.5}, y: {FLOOR}, z: {z + 0.5}}})")
    s.wait(1.5)
    s.js("clearItems()")
    for name, value in (("MAX_NEAR", 999), ("MAX_VILLAGE", 999)):
        village(s, f"set {name} {value}")
    got = []
    for item in want:
        village(s, "drop clear")
        village(s, f"drop {item} 1")
        r = village(s, "now")
        got.append(r.get("item") if r else None)
    s.wait(4)
    left = {i[0]: i[1] for i in s.js(f"lying({x + 0.5}, {FLOOR}, {z + 0.5}, 6)")}
    check("a villager drops each breakfast food as itself", got == list(want), got)
    check("...and it stays lying there for an ant to carry home", left == {i: 1 for i in want}, left)
    village(s, "drop reset")
    s.js("clearItems()")
    s.js("gone('minecraft:villager_v2')")


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("gamerule dodaylightcycle false")
            s.cmd("time set noon")
            d = s.colony("Tester", "weaver")
            s.cmd("scriptevent ants:wild off Tester")
            s.cmd("scriptevent ants:raid off Tester")
            s.cmd("scriptevent ants:village off Tester")      # (only the test makes villagers drop things)
            n = Nest(d["colony"]["nest"])
            s.wait(1)
            s.cmd("scriptevent ants:debug fast 0 Tester")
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
            (s.dir / "ant_breakfast_test.log").write_text("\n".join(s.log), encoding="utf-8")
    results = T.results
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
