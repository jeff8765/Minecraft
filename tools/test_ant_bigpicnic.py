"""Ant Colony tests: the Big Picnic (the layout, the villagers who never leave, breakfast / lunch / dinner
on the plates, pinching food) and the dinner foods (spaghetti, roast chicken, vegetable soup, mashed
potatoes, apple pie).

A throw-away flat world, the Beta APIs experiment, a GameTest simulated player who is a weaver ant with a
colony on a dirt hill (for the food pile), and Big Picnics laid out with `/scriptevent ants:bigpicnic here`.

Usage: python tools/test_ant_bigpicnic.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 6 (default: all), e.g.  python tools/test_ant_bigpicnic.py server_water 19410 2 5
      1  dinner: the items, eating them, what they are worth at the food pile, the recipes, dinner picnics
      2  the Big Picnic: every block of the plan, the plates, the seats and who sits there
      3  the villagers stay: 30 seconds of watching, carried off and back, at night, cannot be hurt, replaced
      4  the food on the plates: breakfast, lunch and dinner by the time of day
      5  pinching: taking, empty plates, filling up, biting, being caught, sneaking, behind their backs, at night
      6  the basket, the commands, villagers who were there already, a picnic spot laid out by itself, remove
    (parts 3 to 6 need part 2, which is run for them)
A full run takes about 8 minutes.

Things a server test cannot see (check these in the real game): what the plates, the basket and the
pictures look like, whether the sunk villagers look seated (B.SIT_DEEP), the sounds, the words on the
screen, the guide pages, and putting things in a crafting grid.
"""
import math
import sys
import time

from ant_bds import AntServer, FLOOR
from ants import bigpicnic as T
from ants import bigpicnic_gen as G
from ants.meals import MEALS, BREAKFAST, DINNER
import test_ant_meals as TM
from test_ant_meals import check, dbg, picnic_cmd, meals, food, until, Nest, xyz, block, plain

args = sys.argv[1:]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19410
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 6] or [1, 2, 3, 4, 5, 6]
GOLD, GREEN, RED, GREY = (chr(0xA7) + c for c in "6ac7")
SX, SY, SZ = G.plan_size()
TABLES = {"breakfast": BREAKFAST, "lunch": MEALS, "dinner": DINNER}
IDS = {meal: ["ants:" + m["key"] for m in table] for meal, table in TABLES.items()}
DINNER_IDS = IDS["dinner"]
LETTER_BLOCK = {**{ch: (b if isinstance(b, str) else b[0]) for ch, b in T.LEGEND.items()}, ".": "minecraft:air"}
PLATES = G.find("P")
measured = {}                   # what a thing is worth to the colony, as part 1 measured it
HERE = (-40, 20)                # where the test player stands to lay the first picnic out (looking north)
SPOT_CELL = (-1, 0)             # a square whose picnic spot is on the test world's flat ground, away from the hill


def pic(s):
    return s.dump()["bigpicnic"]


def bp_cmd(s, text, wait=1.0):
    s.cmd(f"scriptevent ants:bigpicnic {text} Tester")
    s.wait(wait)


def bset(s, name, value):
    dbg(s, f"bpset {name} {value}", 0.2)


def at(site, place):
    return {"x": site["x"] + place[0], "y": site["y"] + place[1], "z": site["z"] + place[2]}


def stand(s, x, y, z, name="Tester"):
    s.js(f"P.{name}.teleport({{x: {x}, y: {y}, z: {z}}})")
    s.wait(0.5)


def stand_at(s, site, lx, lz, up=0.0):
    """Put the test player in the middle of a square of the plan (on the grass; up=0.1 for a square with a blanket on it:
    a player put down INSIDE the carpet is pushed off it sideways)."""
    stand(s, site["x"] + lx + 0.5, site["y"] + up, site["z"] + lz + 0.5)


def sneak(s, on):
    s.js(f"P.Tester.isSneaking = {'true' if on else 'false'}")
    s.wait(0.2)


def tap(s, p):
    """The test player taps a block (holding a stick: a really empty hand sends no tap at all)."""
    s.js("hold('Tester', 'minecraft:stick', 1)")
    s.js(f"use('Tester', {xyz(p)})")
    s.wait(0.6)


def bag(s):
    """What the test player carries, apart from the stick and the things every ant has."""
    return {k: v for k, v in s.js("have(P.Tester)").items() if k not in ("minecraft:stick", "ants:guide") and not k.startswith("ants:power_")}


def empty_bag(s):
    s.js("P.Tester.runCommand('clear @s')")
    s.wait(0.2)


def kind(box, i):
    ch = box["cells"][i]
    return "?" if ch == "?" else box["pal"][ord(ch) - 97 if ch.islower() else ord(ch) - 65 + 26]


def wrong_blocks(s, site):
    """Every block of the picnic that is not what the plan says: [(plan place, wanted, found), ...]"""
    got = s.js(f"boxOf({site['x']}, {site['y']}, {site['z']}, {site['x'] + SX - 1}, {site['y'] + SY - 1}, {site['z'] + SZ - 1})", timeout=60)
    bad = []
    for ly, layer in enumerate(T.PLAN):
        for lz, row in enumerate(layer):
            for lx, ch in enumerate(row):
                if ch == " ":
                    continue
                want, found = LETTER_BLOCK[ch], kind(got, ly * SX * SZ + lz * SX + lx)
                if want != found:
                    bad.append(((lx, ly, lz), want, found))
    return bad


def left_blocks(s, site):
    """The block types left where a picnic was (after `remove`): everything the plan had put there should be air."""
    got = s.js(f"boxOf({site['x']}, {site['y']}, {site['z']}, {site['x'] + SX - 1}, {site['y'] + SY - 1}, {site['z'] + SZ - 1})", timeout=60)
    return sorted({kind(got, ly * SX * SZ + lz * SX + lx) for ly, layer in enumerate(T.PLAN) for lz, row in enumerate(layer)
                   for lx, ch in enumerate(row) if ch not in " ."})


def yaw_to(frm, to):
    """The way a mob must face to look from one place to another (0 = +z, 90 = -x)."""
    return math.degrees(math.atan2(-(to[0] - frm[0]), to[1] - frm[1]))


def turn_gap(a, b):
    return abs(((a - b) % 360 + 540) % 360 - 180)


def face(s, guests, target, toward=True):
    """Turn every grown-up toward a place (x, z) - or to look the other way."""
    for g in guests:
        if g["baby"]:
            continue
        here = (g["at"][0], g["at"][2])
        yaw = yaw_to(here, target) if toward else yaw_to(target, here)
        s.js(f"turn('{g['id']}', {yaw:.1f})")


def layout(s, x, z, yaw=180):
    """Stand at x, z looking along yaw and ask for a Big Picnic. Returns the script's own account."""
    stand(s, x + 0.5, FLOOR, z + 0.5)
    s.js(f"P.Tester.setRotation({{x: 0, y: {yaw}}})")
    s.wait(0.4)
    bp_cmd(s, "here", 3.0)
    return pic(s)


def quiet(s, on=True):
    """quiet: no villager notices anybody (for tests that are about something else)."""
    bset(s, "SEE", 0 if on else 6)
    bset(s, "SNEAK_SEE", 0 if on else 2.5)


def fill(s):
    bp_cmd(s, "meal", 0.6)


def plate_now(s, i):
    return pic(s)["site"]["plates"][i]


# ---------------------------------------------------------------- part 1: dinner
def part1(s, S):
    n = S["nest"]
    before = bag(s)
    picnic_cmd(s, "dinner")
    after = bag(s)
    check("'picnic dinner' gives one of each dinner food", all(after.get(i, 0) == before.get(i, 0) + 1 for i in DINNER_IDS), after)
    sizes = {m["key"]: s.js(f"stackSize('ants:{m['key']}')") for m in DINNER}
    check("every dinner food stacks to 64", all(v == 64 for v in sizes.values()), sizes)
    wrong = {}
    for m in DINNER:
        ok, text = s.cmd(f"give Tester ants:{m['key']} 1")
        if text != f"Gave {m['name']} * 1 to Tester":
            wrong[m["key"]] = text
    check("the game knows them all by name (Spaghetti, Roast Chicken, Vegetable Soup, Mashed Potatoes, Apple Pie)", not wrong, wrong)
    tags = {m["key"]: s.js(f"new mc.ItemStack('ants:{m['key']}', 1).hasTag('minecraft:is_food')") for m in DINNER}
    check("every dinner food counts as food (the minecraft:is_food tag)", all(tags.values()), tags)
    d = meals(s)
    check("the colony's food table has every dinner food at the value in meals.py", d["dinner"] == {m["key"]: m["food"] for m in DINNER}, d["dinner"])
    check("...and the lunch and breakfast tables are as they were",
          d["values"] == {m["key"]: m["food"] for m in MEALS} and d["breakfast"] == {m["key"]: m["food"] for m in BREAKFAST}, f"{d['values']} {d['breakfast']}")
    empty_bag(s)

    # eating
    for m in DINNER:
        item = "ants:" + m["key"]
        s.js("setHunger(P.Tester, 4)")
        s.js("setSat(P.Tester, 0)")
        r = s.js(f"eat('Tester', '{item}', 2, {int(m['seconds'] * 20) + 14})", timeout=30)
        full = min(4 + m["hunger"], m["hunger"] * m["filling"] * 2)
        ok = r["left"] == item + "x1" and r["after"] == 4 + m["hunger"] and r["done"] == [item] and abs(r["sat"] - full) < 0.05
        check(f"a hungry player eats {m['name']}: one is used up, the food bar goes up by {m['hunger']}", ok, f"{r} (stay-full {full})")
    s.js("setHunger(P.Tester, 20)")
    empty_bag(s)

    # what the colony gets
    dbg(s, "fast 0")
    dbg(s, "set J.EGG_COST 999")
    s.cmd("scriptevent ants:jobs follow Tester")      # (so no gatherer changes the food store meanwhile)
    s.wait(0.5)
    TM.stand(s, n.at(0, 4))
    for m in DINNER:
        item = "ants:" + m["key"]
        dbg(s, "set food 0", 0.3)
        TM.tap(s, n.pile, item, 2)
        f, hand = food(s), s.js("hand('Tester')")
        measured[item] = f
        check(f"tap the food pile with {m['name']}: one goes in, the colony gets {m['food']} food", f == m["food"] and hand == item + "x1", f"{f} {hand}")
    for thing in sorted({t for m in DINNER for t in m["made_from"]}):
        dbg(s, "set food 0", 0.3)
        TM.tap(s, n.pile, "minecraft:" + thing, 1)
        measured[thing] = food(s)
    print("   worth to the colony:", measured, flush=True)
    dbg(s, "set food 10")
    s.cmd("scriptevent ants:jobs work Tester")

    # recipes
    took = {m["key"]: s.cmd(f"recipe take Tester ants:meal_{m['key']}") for m in DINNER}
    check(f"the game knows the recipes ({', '.join(took)}) and a new player has them unlocked",
          all(ok and "Removed recipe" in text for ok, text in took.values()), took)
    lost = {m["key"]: (m["makes"] * m["food"], sum(measured[t] for t in m["made_from"])) for m in DINNER
            if m["makes"] * m["food"] < sum(measured[t] for t in m["made_from"])}
    check("crafting never loses food: what comes out is worth at least what went in", not lost, lost)
    empty_bag(s)

    # a picnic near the nest, laid out in the evening, is a dinner picnic
    e = n.exit
    TM.stand(s, {"x": e["x"], "y": e["y"], "z": e["z"] - 2})
    if meals(s)["picnic"]:
        p = meals(s)["picnic"]
        s.cmd(f"setblock {p['x']} {p['y']} {p['z']} air")
    s.cmd("time set 12000")
    s.wait(0.5)
    d = TM.force_picnic(s)
    spot = d["picnic"]
    check("in the evening a new picnic near the nest is a dinner picnic, and chat says so",
          spot and spot.get("dinner") is True and d["meal"] == "dinner" and (d["said"] or "").startswith(GOLD + "A dinner picnic!"), f"{spot} {plain(d['said'])}")
    if spot:
        TM.stand(s, spot)
        TM.tap(s, spot)
        d = meals(s)
        haul = d["last"] or {}
        check("opening it gives 3 to 5 dinner foods and nothing else",
              d["kind"] == "dinner" and set(haul) <= set(DINNER_IDS) and 3 <= sum(haul.values()) <= 5, f"{d['kind']} {haul}")
        check("...and the line above the hotbar says Dinner time!", (d["bar"] or "").startswith(GOLD + "Dinner time!"), plain(d["bar"]))
    s.cmd("time set 6000")
    s.wait(0.5)
    check("at noon it is lunch time again", meals(s)["meal"] == "lunch", meals(s)["meal"])
    empty_bag(s)


# ---------------------------------------------------------------- part 2: the Big Picnic
def part2(s, S):
    s.cmd("time set 6000")
    quiet(s)
    d = pic(s)
    mine = [G.spot_of_cell(gx, gz) for gx in (-1, 0, 1) for gz in (-1, 0, 1)]
    here = s.js("v3(P.Tester.location)")
    theirs = sorted((p["x"], p["z"]) for p in d["spots"])
    near = sorted((p for p in mine if p), key=lambda p: (p[0] + 0.5 - here[0]) ** 2 + (p[1] + 0.5 - here[2]) ** 2)[:4]
    check("the script and the generator agree where picnic spots are", theirs == sorted(near), f"{theirs} {near}")
    check("no Big Picnic turned up by itself (the test world has them switched off)", d["known"] == 0 and d["on"] is False, f"{d['known']} {d['on']}")

    d = layout(s, *HERE)
    site = d["site"]
    want = {"x": HERE[0] - SX // 2, "y": FLOOR, "z": HERE[1] - 2 - SZ}
    check("`bigpicnic here` lays a Big Picnic out three blocks in front of you, and says so",
          site and {k: site[k] for k in "xyz"} == want and (d["said"] or "").startswith(GOLD + "A Big Picnic!"), f"{site and {k: site[k] for k in 'xyz'}} {want} {plain(d['said'])}")
    if not site:
        return
    S["site"] = site
    bad = wrong_blocks(s, site)
    check(f"every block is as planned ({SX} x {SZ}, {SY} high: blankets, table, benches, parasol, lanterns, basket, plates)", not bad, bad[:6])
    plates = site["plates"]
    check(f"it has {len(PLATES)} plates where the plan says, all full, all with lunch (it is noon)",
          [(p["x"], p["y"], p["z"]) for p in plates] == [tuple(at(site, p).values()) for p in PLATES]
          and all(p["meal"] == "lunch" and p["food"] in IDS["lunch"] for p in plates), plates)
    check("the basket is where the plan says, and the world remembers the picnic",
          block(s, site["basket"]) == "ants:picnic_basket" and site["basket"] == at(site, G.find("K")[0]) and d["known"] == 1, f"{site['basket']} known {d['known']}")
    s.wait(4)
    d = pic(s)
    guests = d["site"]["guests"]
    sitters, kids = [g for g in guests if g["seat"] >= 0], [g for g in guests if g["seat"] < 0]
    check(f"the picnic brought its own villagers: {len(T.SEATS)} grown-ups and {T.CHILDREN} child",
          len(sitters) == len(T.SEATS) and len(kids) == T.CHILDREN and all(g["own"] for g in guests)
          and not any(g["baby"] for g in sitters) and all(g["baby"] for g in kids), guests)
    deep = d["B"]["SIT_DEEP"]
    tops = [seat["top"] for seat in d["site"]["seats"]]
    where = [(T.SEATS[i]["at"][0] + 0.5 + site["x"], site["y"] + T.SEATS[i]["height"], T.SEATS[i]["at"][1] + 0.5 + site["z"]) for i in range(len(T.SEATS))]
    check("the seats are where the table says (on the red blanket, the blue blanket and the front bench)",
          [(t["x"], t["y"], t["z"]) for t in tops] == where, f"{tops} {where}")
    ok = all(g["riding"] and abs(g["at"][0] - where[g["seat"]][0]) < 0.05 and abs(g["at"][2] - where[g["seat"]][2]) < 0.05
             and abs(g["at"][1] - (where[g["seat"]][1] - deep)) < 0.05 for g in sitters)
    check(f"every grown-up sits on its seat (riding it), sunk {deep} into the blanket or bench", ok and d["site"]["seatsThere"] == len(T.SEATS), f"{sitters} seats {d['site']['seatsThere']}")
    looks = [turn_gap(g["yaw"], yaw_to(T.SEATS[g["seat"]]["at"], T.SEATS[g["seat"]]["faces"])) for g in sitters]
    print("   (how far each sitter's eyes are from its plate, in degrees:", [round(v) for v in looks], ")", flush=True)
    play = d["site"]["play"]
    check("the child is on the lawn between the blankets, not sitting", all(not g["riding"] and g["far"] <= d["B"]["LEASH"] for g in kids), f"{kids} play {play}")
    check("they cannot be hurt (Resistance V)", all(g["safe"] == 4 for g in guests), [g["safe"] for g in guests])
    mid = d["site"]["middle"]
    all_v = s.js(f"villagersAt({mid['x']}, {mid['y']}, {mid['z']}, 40)")
    check("...and there are no other villagers about", len(all_v) == len(guests), all_v)


# ---------------------------------------------------------------- part 3: they never leave
def part3(s, S):
    site = S["site"]
    quiet(s)
    s.cmd("time set 6000")
    stand_at(s, site, 6, 13)                 # three blocks in front of the picnic
    d = pic(s)
    guests = d["site"]["guests"]
    sitters, kids = [g for g in guests if g["seat"] >= 0], [g for g in guests if g["seat"] < 0]
    play, leash = d["site"]["play"], d["B"]["LEASH"]
    ids = [g["id"] for g in sitters + kids]
    bset(s, "MUNCH", 1)
    munch0 = d["stats"]["munch"]
    moved = s.js(f"strays({ids}, {play['x']}, {play['z']}, 600)", timeout=60)
    sit_moved, kid_moved = moved[:len(sitters)], moved[len(sitters):]
    check("30 seconds of watching: no sitting villager moved at all", all(m[1] < 0.05 for m in sit_moved), sit_moved)
    check(f"...and the child never got more than {leash} blocks (and a step) from the middle of the lawn", all(m[0] <= leash + 1.5 for m in kid_moved), kid_moved)
    print(f"   (the child roamed up to {max(m[0] for m in kid_moved):.1f} blocks from the middle)", flush=True)
    d = pic(s)
    check("...they munch (a bite to hear every second or so in this test)", d["stats"]["munch"] >= munch0 + 5 and d["stats"]["lastMunch"], d["stats"])
    bset(s, "MUNCH", 8)
    check("...and all of them are still there, the grown-ups still sitting",
          len(d["site"]["guests"]) == len(guests) and all(g["riding"] for g in d["site"]["guests"] if g["seat"] >= 0), d["site"]["guests"])

    # carried off: back at once
    v, k = sitters[0], kids[0]
    s.js(f"(() => {{ const e = E('{v['id']}'); e.teleport({{x: e.location.x + 20, y: e.location.y + 1, z: e.location.z + 14}}); return 1 }})()")
    s.js(f"(() => {{ const e = E('{k['id']}'); e.teleport({{x: e.location.x - 22, y: e.location.y + 1, z: e.location.z + 15}}); return 1 }})()")

    def back():
        g = {x["id"]: x for x in pic(s)["site"]["guests"]}
        a, b = g.get(v["id"]), g.get(k["id"])
        return a and b and a["riding"] and abs(a["at"][0] - v["at"][0]) < 0.05 and abs(a["at"][2] - v["at"][2]) < 0.05 and b["far"] <= leash and (a, b)
    home = until(s, 8, back, 0.5)
    check("a sitting villager that is carried 24 blocks off is back on its seat at once, and the child is fetched back too", home, pic(s)["site"]["guests"])

    # nothing hurts them
    hp0 = {g["id"]: s.js(f"hp(E('{g['id']}'))") for g in guests}
    n0 = len(s.js("S.villagerHurt"))
    for g in guests:
        s.js(f"(() => {{ try {{ return E('{g['id']}').applyDamage(9, {{cause: 'entityAttack', damagingEntity: P.Tester}}) }} catch (e) {{ return 'ERR ' + e }} }})()")
    s.wait(1)
    hp1 = {g["id"]: s.js(f"hp(E('{g['id']}'))") for g in guests}
    hits = s.js("S.villagerHurt")[n0:]
    check("nothing hurts a picnic villager (a hit of 9 takes nothing off)", hp1 == hp0 and all(h[1] == 0 for h in hits), f"{hp0} {hp1} {hits}")

    # monsters keep away (a cow may stay)
    mid = d["site"]["middle"]
    s.js(f"(() => {{ S.z = ow.spawnEntity('minecraft:zombie', {{x: {mid['x'] + 4}, y: {FLOOR}, z: {mid['z'] + 1}}}).id; return 1 }})()")
    s.js(f"(() => {{ S.c = ow.spawnEntity('minecraft:cow', {{x: {mid['x'] + 4}, y: {FLOOR}, z: {mid['z'] - 1}}}).id; return 1 }})()")
    gone = until(s, 6, lambda: s.js("!E(S.z)?.isValid"), 0.5)
    check("a zombie that turns up at the picnic is gone in a moment (a cow may stay), and nobody was bitten",
          gone and s.js("!!E(S.c)?.isValid") and all(h[1] == 0 for h in s.js("S.villagerHurt")), f"{gone} {s.js('S.villagerHurt')[-3:]}")
    s.js("(() => { E(S.c)?.remove(); return 1 })()")

    # at night they doze where they are
    s.cmd("time set 14000")
    s.wait(5)
    spot0 = s.js(f"v3(E('{k['id']}').location)")
    s.wait(8)
    d = pic(s)
    now = d["site"]["guests"]
    spot1 = s.js(f"v3(E('{k['id']}').location)")
    check("at night nobody goes home: everyone is still there, the grown-ups still on their seats",
          d["nap"] and len(now) == len(guests) and all(g["riding"] for g in now if g["seat"] >= 0), now)
    check("...dozing (Z z z over their heads; the child stands still)", all(g["tag"] == GREY + "Z z z" for g in now)
          and math.dist(spot0, spot1) < 0.3, f"{[plain(g['tag']) for g in now]} {spot0} {spot1}")
    s.cmd("time set 6000")
    awake = until(s, 8, lambda: all(g["tag"] == "" for g in pic(s)["site"]["guests"]), 1)
    check("in the morning they wake up (the Z z z goes)", awake, [plain(g["tag"]) for g in pic(s)["site"]["guests"]])

    # one goes missing: the picnic brings a new one
    bset(s, "REPLACE", 3)
    gone = sitters[1]
    s.js(f"(() => {{ E('{gone['id']}').remove(); return 1 }})()")

    def replaced():
        new = [g for g in pic(s)["site"]["guests"] if g["seat"] == gone["seat"]]
        return new and new[0]["id"] != gone["id"] and new[0]["riding"] and new
    new = until(s, 20, replaced, 1)
    check("a villager that goes missing is replaced (here after 3 seconds, in the game after 5 minutes) and the new one sits down", new, pic(s)["site"]["guests"])
    bset(s, "REPLACE", 300)
    s.wait(6)
    mid = d["site"]["middle"]
    all_v = s.js(f"villagersAt({mid['x']}, {mid['y']}, {mid['z']}, 48)")
    check("...and there are still just four villagers", len(all_v) == len(guests), all_v)


# ---------------------------------------------------------------- part 4: breakfast, lunch, dinner
def part4(s, S):
    site = S["site"]
    quiet(s)
    stand_at(s, site, 6, 13)

    def all_on(meal):
        d = pic(s)
        p = d["site"]["plates"]
        return d["meal"] == meal and all(x["meal"] == meal and x["food"] in IDS[meal] for x in p) and p
    for t, meal in ((1000, "breakfast"), (6000, "lunch"), (12000, "dinner"), (18000, "dinner"), (23500, "breakfast"), (4500, "lunch"), (10500, "dinner")):
        s.cmd(f"time set {t}")
        got = until(s, 8, lambda: all_on(meal), 0.5)
        check(f"at time {t} it is {meal} time: every plate holds a {meal} food", got, pic(s)["site"]["plates"])
    # every food of every meal turns up on the plates
    for meal, t in (("breakfast", 1000), ("lunch", 6000), ("dinner", 12000)):
        s.cmd(f"time set {t}")
        s.wait(0.5)
        seen = {}
        for _ in range(14):
            fill(s)
            for p in pic(s)["site"]["plates"]:
                seen[p["food"]] = seen.get(p["food"], 0) + 1
        check(f"the plates filled fourteen times at {meal} time: every {meal} food turns up, and nothing else", set(seen) == set(IDS[meal]), seen)
    s.cmd("time set 6000")
    s.wait(1)


# ---------------------------------------------------------------- part 5: pinching
def points(s):
    return s.dump()["pranks"]["points"]


def part5(s, S):
    site = S["site"]
    s.cmd("time set 6000")
    s.wait(1)
    quiet(s)
    fill(s)
    empty_bag(s)
    sneak(s, False)
    plate0, plate1, far_plate = at(site, PLATES[0]), at(site, PLATES[1]), at(site, PLATES[2])
    front = (2, 5)                           # a square of lawn three blocks in front of the red blanket's plate
    me = (site["x"] + front[0] + 0.5, site["z"] + front[1] + 0.5)
    stand_at(s, site, *front)
    hp0 = s.js("hp(P.Tester)")
    s.js("(S.playerHurt.length = 0, 1)")
    p0 = points(s)
    d0 = pic(s)
    on_it = d0["site"]["plates"][0]["food"]
    tap(s, plate0)
    d = pic(s)
    got = bag(s)
    check("tap a plate when nobody notices: you get the food it shows (1 or 2), and the plate is empty",
          set(got) == {on_it} and 1 <= got[on_it] <= 2 and d["site"]["plates"][0]["food"] is None and d["took"] and d["took"]["item"] == on_it, f"{on_it} {got} {d['took']}")
    check("...the line above the hotbar says what you pinched, and chat explains the plates the first time",
          (d["bar"] or "").startswith(GREEN + "You pinched") and (d["said"] or "").startswith(GOLD + "Yum!") and d["pinched"] == 1, f"{plain(d['bar'])} | {plain(d['said'])}")
    s.wait(1)
    check(f"...and it earns {d['B']['POINTS']} Prankster Points", points(s) == p0 + d["B"]["POINTS"] and d["took"]["points"] == d["B"]["POINTS"], f"{p0} -> {points(s)} {d['took']}")
    tap(s, plate0)
    d = pic(s)
    check("an empty plate gives nothing", bag(s) == got and "empty" in (d["bar"] or ""), f"{bag(s)} {plain(d['bar'])}")
    # a bite does the same as a tap
    empty_bag(s)
    stand_at(s, site, 10, 4)
    on_it = pic(s)["site"]["plates"][1]["food"]
    s.js(f"hitBlock('Tester', {xyz(plate1)})")
    s.wait(0.8)
    s.js("P.Tester.stopBreakingBlock()")
    got = bag(s)
    check("biting a plate takes the food too (and the plate does not break)", set(got) == {on_it} and block(s, plate1) == "ants:picnic_plate"
          and pic(s)["site"]["plates"][1]["food"] is None, f"{on_it} {got} {block(s, plate1)}")
    # filling up again
    bset(s, "REFILL", 3)
    full = until(s, 30, lambda: all(p["food"] for p in pic(s)["site"]["plates"]), 1)
    check("empty plates fill up again after a while (here about 3 seconds, in the game about 4 minutes), with the same meal",
          full and all(p["meal"] == "lunch" for p in pic(s)["site"]["plates"]), pic(s)["site"]["plates"])
    bset(s, "REFILL", 240)
    stand_at(s, site, *front)
    tap(s, plate0)
    was_empty = plate_now(s, 0)["food"] is None
    s.cmd("time set 12000")
    full = until(s, 8, lambda: plate_now(s, 0)["food"] in DINNER_IDS, 0.5)
    check("a new meal fills an empty plate at once", was_empty and full, plate_now(s, 0))
    s.cmd("time set 6000")
    s.wait(2)

    # being caught
    quiet(s, False)
    bset(s, "CALM", 8)                       # (the test is slow: give it time to try again while they are "still watching")
    fill(s)
    empty_bag(s)
    guests = pic(s)["site"]["guests"]
    face(s, guests, me, toward=True)
    d = pic(s)
    watching = [g for g in d["site"]["guests"] if g["notices"]]
    caught0 = d["caughtTimes"]
    p0 = points(s)
    face(s, guests, me, toward=True)
    tap(s, plate0)
    d = pic(s)
    check("(two grown-ups are close enough and looking at the ant; the one on the far blanket is too far away)", len(watching) == 2, d["site"]["guests"])
    check("tap a plate while a villager is looking your way: caught! Nothing taken, the plate stays full",
          d["caughtTimes"] == caught0 + 1 and not bag(s) and d["site"]["plates"][0]["food"] and d["caught"], f"{d['caughtTimes']} {bag(s)} {d['caught']}")
    check("...the villager tells you off, and the screen says how to do better",
          (d["said"] or "").startswith(GOLD + "Villager:") and "our lunch" in d["said"] and (d["bar"] or "").startswith(RED + "Caught!"), f"{plain(d['said'])} | {plain(d['bar'])}")
    hurt = s.js("S.playerHurt")
    check("...nobody is hurt, and no points", not hurt and s.js("hp(P.Tester)") == hp0 and points(s) == p0, f"{hurt} {points(s)}")
    # right after being caught the plates give nothing, even behind their backs
    face(s, guests, me, toward=False)
    tap(s, plate0)
    d = pic(s)
    check("right after being caught the villagers are still watching: nothing yet", not bag(s) and "still watching" in (d["bar"] or ""), f"{bag(s)} {plain(d['bar'])}")
    s.wait(8.5)
    bset(s, "CALM", 3)
    # behind their backs
    face(s, guests, me, toward=False)
    seen = [g["id"] for g in pic(s)["site"]["guests"] if g["notices"]]
    face(s, guests, me, toward=False)
    tap(s, plate0)
    check("behind their backs (they look the other way) a walking ant gets the food", not seen and bag(s), f"noticed by {seen}; {bag(s)}")
    # sneaking
    fill(s)
    empty_bag(s)
    sneak(s, True)
    face(s, guests, me, toward=True)
    seen = [g["id"] for g in pic(s)["site"]["guests"] if g["notices"]]
    face(s, guests, me, toward=True)
    tap(s, plate0)
    check("crouching four blocks away the ant is not noticed, even in full view, and gets the food", not seen and bag(s), f"noticed by {seen}; {bag(s)}")
    fill(s)
    empty_bag(s)
    close = (2, 3)                           # on the red blanket, two blocks in front of its villager
    stand_at(s, site, *close, up=0.1)
    me2 = (site["x"] + close[0] + 0.5, site["z"] + close[1] + 0.5)
    face(s, guests, me2, toward=True)
    d = pic(s)
    caught0 = d["caughtTimes"]
    face(s, guests, me2, toward=True)
    tap(s, plate0)
    check("...but right in front of a villager even a crouching ant is caught", pic(s)["caughtTimes"] == caught0 + 1 and not bag(s),
          f"{pic(s)['caughtTimes']} {bag(s)} at {s.js('v3(P.Tester.location)')} sneaking {s.js('P.Tester.isSneaking')} {d['site']['guests']}")
    sneak(s, False)
    s.wait(3.5)
    # the far blanket: nobody sits near it
    stand_at(s, site, 10, 10)
    seen = [g["id"] for g in pic(s)["site"]["guests"] if g["notices"]]
    tap(s, far_plate)
    check("the green blanket is more than 6 blocks from every seat: a walking ant gets its food", not seen and bag(s), f"noticed by {seen}; {bag(s)}")
    # at night they doze
    stand_at(s, site, *front)
    s.cmd("time set 14000")
    s.wait(4)
    fill(s)
    empty_bag(s)
    face(s, guests, me, toward=True)
    tap(s, plate0)
    got = bag(s)
    check("at night the villagers doze: an ant walking up in full view gets the food (dinner)", got and set(got) <= set(DINNER_IDS), got)
    s.cmd("time set 6000")
    s.wait(4)
    # a builder is left alone
    fill(s)
    empty_bag(s)
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    face(s, guests, me, toward=True)
    caught0 = pic(s)["caughtTimes"]
    tap(s, plate0)
    d = pic(s)
    check("a player in Creative is never caught (and gets no points)", d["caughtTimes"] == caught0 and d["took"] and d["took"]["points"] == 0 and d["site"]["plates"][0]["food"] is None, d["took"])
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    empty_bag(s)
    hurt = s.js("S.playerHurt")
    check("nobody was hurt in the whole pinching test", not hurt and s.js("hp(P.Tester)") == hp0, hurt)
    quiet(s)


# ---------------------------------------------------------------- part 6: the basket, commands, spots
def part6(s, S):
    site = S["site"]
    quiet(s)
    s.cmd("time set 6000")
    s.wait(1)
    stand_at(s, site, 6, 13)
    tap(s, site["basket"])
    d = pic(s)
    check("tap the basket: it says which meal it is and when the next one comes",
          "lunch time" in (d["bar"] or "") and "Dinner comes at 4 in the afternoon" in d["bar"], plain(d["bar"]))
    bp_cmd(s, "find", 0.6)
    d = pic(s)
    check("`find` tells which way the nearest Big Picnic is", "The nearest Big Picnic is" in (d["said"] or ""), plain(d["said"]))
    bp_cmd(s, "meal dinner", 1.0)
    d = pic(s)
    t = s.js("mc.world.getTimeOfDay()")
    check("`meal dinner` makes it dinner time and fills every plate with dinner",
          t >= 12000 and d["meal"] == "dinner" and all(p["food"] in DINNER_IDS for p in d["site"]["plates"]) and "dinner time" in (d["said"] or ""), f"{t} {d['site']['plates']}")
    s.cmd("time set 6000")

    # the smell: coming near a picnic you are told about it once
    stand(s, site["x"] - 30.5, FLOOR, site["z"] + 60.5)
    s.wait(3)
    stand(s, site["x"] - 20.5, FLOOR, site["z"] + 30.5)
    told = until(s, 8, lambda: "You smell a picnic" in (pic(s)["said"] or "") and pic(s)["said"], 1)
    check("coming near a Big Picnic: \"You smell a picnic!\" and which way it is", told and "blocks away" in told, plain(told or pic(s)["said"]))

    # villagers who are there already are asked to sit down; the picnic only brings the rest
    px, pz = -40, -10                        # the second picnic is laid out north of here
    pen = [(px - 2, pz - 14), (px + 2, pz - 14)]        # two villagers on what will be its lawn
    for x, z in pen:
        s.js(f"villager({x + 0.5}, {FLOOR}, {z + 0.5}, 'minecraft:spawn_farmer')")
    s.wait(1)
    d = layout(s, px, pz)
    s.wait(4)
    d = pic(s)
    site2 = d["site"]
    guests = site2["guests"] if site2 else []
    there = [g for g in guests if not g["own"]]
    check("a new picnic asks villagers who are close by to sit down (two were there), and brings only the rest",
          site2 and site2["z"] < site["z"] - 20 and len(there) == 2 and len(guests) == len(T.SEATS) + T.CHILDREN and all(g["riding"] for g in guests if g["seat"] >= 0),
          guests)
    check("...the two of them got the first seats", sorted(g["seat"] for g in there) == [0, 1], there)
    check("the world knows two Big Picnics now", d["known"] == 2, d["known"])
    # remove: the picnic goes, its own villagers go home, the others are free again
    if site2:
        mid = site2["middle"]
        bp_cmd(s, "remove", 2.0)
        left = left_blocks(s, site2)
        all_v = s.js(f"villagersAt({mid['x']}, {mid['y']}, {mid['z']}, 14)")
        d = pic(s)
        check("`remove` packs the picnic up: its blocks, its seats and the villagers it brought are gone",
              left == ["minecraft:air"] and d["known"] == 1 and len(all_v) == 2 and "packed up" in (d["said"] or ""), f"{left} known {d['known']} {all_v}")
        check("...and the two villagers who were there before are free again (still there, not sitting)",
              sorted(v[0] for v in all_v) == sorted(g["id"] for g in there) and not any(v[5] for v in all_v), all_v)
        s.wait(7)
        ids = [g["id"] for g in there]
        still = [v for v in s.js(f"villagersAt({mid['x']}, {mid['y']}, {mid['z']}, 40)") if v[0] in ids]      # (they wander off now)
        check("...and nobody fetches them back", len(still) == 2 and not any(v[5] for v in still), still)
        s.js(f"(() => {{ for (const v of {[v[0] for v in still]}) E(v)?.remove(); return 1 }})()")

    # a picnic spot: nothing while they are switched off, laid out by itself when they are on
    spot = G.spot_of_cell(*SPOT_CELL)
    key = f"{SPOT_CELL[0]},{SPOT_CELL[1]}"
    s.cmd(f"tickingarea add circle {spot[0]} 0 {spot[1]} 3 spot")
    s.wait(2)
    stand(s, spot[0] + 20.5, FLOOR, spot[1] + 0.5)
    s.wait(5)

    def rec():
        return next((p["rec"] for p in pic(s)["spots"] if p["key"] == key), None)
    check("near a picnic spot with Big Picnics switched off: nothing happens", rec() is None, rec())
    bp_cmd(s, "on", 0.5)
    built = until(s, 12, rec, 1)
    d = pic(s)
    site3 = d["site"]
    check("switched on: the spot's Big Picnic lays itself out when a player is near",
          built and isinstance(built, list) and site3 and abs(site3["middle"]["x"] - spot[0] - 0.5) <= 1 and abs(site3["middle"]["z"] - spot[1] - 0.5) <= 1
          and {"key": key, "did": "built"} in d["log"], f"{built} {site3 and site3['middle']} {d['log']}")
    if site3:
        s.wait(4)
        bad = wrong_blocks(s, site3)
        guests = pic(s)["site"]["guests"]
        check("...whole, with its four villagers", not bad and len(guests) == len(T.SEATS) + T.CHILDREN and all(g["riding"] for g in guests if g["seat"] >= 0), f"{bad[:4]} {guests}")
    bp_cmd(s, "off", 0.5)
    check("...and the world remembers it", pic(s)["known"] == 2 and pic(s)["on"] is False, pic(s)["known"])


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("gamerule dodaylightcycle false")
            s.cmd("time set 6000")
            s.cmd("tickingarea add -80 0 -48 -1 0 47 pic")
            d = s.colony("Tester", "weaver")
            s.cmd("scriptevent ants:wild off Tester")
            s.cmd("scriptevent ants:raid off Tester")
            s.cmd("scriptevent ants:village off Tester")      # (no food dropped by the picnic's villagers during the tests)
            S = {"nest": Nest(d["colony"]["nest"])}
            s.wait(1)
            s.cmd("scriptevent ants:debug fast 0 Tester")
            for number, fn in ((1, part1), (2, part2), (3, part3), (4, part4), (5, part5), (6, part6)):
                if number in PARTS or (number == 2 and any(p in PARTS for p in (3, 4, 5, 6))):
                    print(f"--- part {number}", flush=True)
                    try:
                        fn(s, S)
                    except Exception as e:   # keep going: one broken part should not hide the others
                        check(f"part {number} ran to the end", False, repr(e)[:500])
                        s.wait(2)
            print("tps:", s.js("tps(5)", timeout=30))
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_bigpicnic_test.log").write_text("\n".join(s.log), encoding="utf-8")
    results = TM.results
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
