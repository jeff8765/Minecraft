"""Ant Colony tests, part 2: Ant Points, the Ant Shop and the tools (design/ant_points.md, section 10).

Like tools/test_ants.py this uses a throw-away flat world with the Beta APIs experiment and GameTest
simulated players ("kid" and "dad"). Simulated players can't see screens, so everything is tested
through the commands (/scriptevent ants:points ...), real item use, and the add-on's own state dump.
(The fourth tool level, Reinforced Crystal, has its own suite: tools/test_ant_reinforced.py.)

Usage: python tools/test_ant_shop.py [server-folder] [port]      (default server_stone 19410; about 6 minutes)
"""
import re
import sys
import time

from ant_bds import AntServer, FLOOR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # the checks print ★ and §
SERVER = sys.argv[1] if len(sys.argv) > 1 else "server_stone"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 19410
results = []

# the one line every ants:points command prints
LINE = re.compile(r"\[ants\] points (.+?) ok=(\w+) reason=(\S+) points=(-?\d+) earned=(-?\d+) tools=(\S+) paid=(-?\d+)")


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok else ''}", flush=True)


def pts(s, words, name="kid"):
    """Run /scriptevent ants:points <words> for that player and return its answer line as a dict."""
    start = len(s.log)
    s.send(f"scriptevent ants:points {words} {name}")
    end = time.time() + 10
    while time.time() < end:
        for line in s.log[start:]:
            m = LINE.search(line)
            if m and m.group(1) == name:
                return {"ok": m.group(2) == "true", "reason": m.group(3), "points": int(m.group(4)), "earned": int(m.group(5)),
                        "tools": m.group(6), "paid": int(m.group(7))}
        time.sleep(0.1)
    return {"ok": None, "reason": "no answer", "points": -1, "earned": -1, "tools": "?", "paid": -1}


def console(s, command, wait=1.5):
    """Run a console command and return every line it printed."""
    start = len(s.log)
    s.send(command)
    time.sleep(wait)
    return s.log[start:]


def points(s, name="kid"):
    return s.dump(name)["points"]["points"]


def tool_items(s, key, name="kid"):
    return [i for i in s.js(f"invFull(P.{name})") if i["id"].startswith(f"ants:{key}_")]


def errors(s):
    return [e for e in s.ant_errors() if "[ants] points " not in e]


def put(s, name, x, y, z, face=None):
    look = f", {{facingLocation: {{x: {face[0]}, y: {face[1]}, z: {face[2]}}}}}" if face else ""
    s.js(f"P.{name}.teleport({{x: {x}, y: {y}, z: {z}}}{look})")


# ---------------------------------------------------------------------------------------------
def test_wallet(s):
    s.cmd("scriptevent ants:become bulldog kid")
    s.wait(2)
    r = pts(s, "get")
    check("1. a new bulldog ant has 13 points (welcome 10 + first time as a bulldog 3)", r["points"] == 13 and r["earned"] == 13, r)
    pts(s, "set 25")
    r = pts(s, "buy jaws")
    check("2. 25 points can't buy the 30-point jaws: need_points, nothing taken, no item",
          r["ok"] is False and r["reason"] == "need_points" and r["points"] == 25 and not tool_items(s, "jaws"), r)
    pts(s, "add 5")
    r = pts(s, "buy jaws")
    jaws = tool_items(s, "jaws")
    check("3. 30 points buy the jaws: points 0, one ants:jaws_1 that is kept on death and says what it does",
          r["ok"] and r["points"] == 0 and r["tools"] == "jaws:1" and len(jaws) == 1 and jaws[0]["id"] == "ants:jaws_1"
          and jaws[0]["keep"] is True and len(jaws[0]["lore"]) == 2, f"{r} {jaws}")
    slot = jaws[0]["slot"] if jaws else -1
    pts(s, "set 500")
    r = pts(s, "buy jaws")
    jaws = tool_items(s, "jaws")
    check("4a. upgrade: ants:jaws_2 in the same slot, no jaws_1 left, 90 points paid",
          r["ok"] and r["points"] == 410 and len(jaws) == 1 and jaws[0]["id"] == "ants:jaws_2" and jaws[0]["slot"] == slot, f"{r} {jaws}")
    r = pts(s, "buy jaws")
    jaws = tool_items(s, "jaws")
    check("4b. upgrade again: ants:jaws_3, 220 points paid",
          r["ok"] and r["points"] == 190 and len(jaws) == 1 and jaws[0]["id"] == "ants:jaws_3" and jaws[0]["slot"] == slot, f"{r} {jaws}")
    r = pts(s, "buy jaws")
    check("4c. a level 3 tool can't be upgraded until the Rumble is won: locked, points unchanged", r["ok"] is False and r["reason"] == "locked" and r["points"] == 190, r)
    pts(s, "set 0")
    r = pts(s, "buy mop")
    mops = tool_items(s, "mop")
    check("5. the first mop is free", r["ok"] and r["points"] == 0 and len(mops) == 1 and mops[0]["id"] == "ants:mop_1", f"{r} {mops}")
    r = pts(s, "buy feather")
    check("an unknown tool name is refused politely", r["ok"] is False and r["reason"] == "unknown_tool", r)


def test_get_back(s):
    pts(s, "set 40")
    s.cmd("clear kid")
    s.wait(1.5)
    r = pts(s, "get")
    missing = s.dump("kid")["shop"]["missing"]
    check("6a. emptied pockets: the shop still knows what you own", r["tools"] == "jaws:3,mop:1" and sorted(missing) == ["jaws:3", "mop:1"]
          and not tool_items(s, "jaws"), f"{r} {missing}")
    r = pts(s, "back")
    got = sorted(i["id"] for i in tool_items(s, "jaws") + tool_items(s, "mop"))
    check("6b. 'Get my tools back' gives one of each, free", got == ["ants:jaws_3", "ants:mop_1"] and r["points"] == 40, f"{r} {got}")
    pts(s, "back")
    got = sorted(i["id"] for i in tool_items(s, "jaws") + tool_items(s, "mop"))
    check("6c. asking again gives nothing more", got == ["ants:jaws_3", "ants:mop_1"], got)
    s.cmd("gamerule keepinventory false")
    s.js("P.kid.setItem(new mc.ItemStack('minecraft:bread', 3), 7, false)")
    put(s, "kid", 40.5, FLOOR, 40.5)   # die far from where you wake up, or you just pick your things up again
    s.wait(1)
    s.js("P.kid.kill()")
    s.wait(2)
    s.js("P.kid.respawn()")
    s.wait(3)
    items = s.js("inv(P.kid)")
    r = pts(s, "get")
    check("7. dying (keep-inventory OFF): tools and points stay, ordinary things are lost",
          "ants:jaws_3" in items and "ants:mop_1" in items and not any("bread" in i for i in items) and r["points"] == 40, f"{items} {r}")


def test_award(s):
    before = points(s)
    r = pts(s, "award mess_cleaned 3")
    firsts = s.dump("kid")["points"]["firsts"]
    check("8a. three messes pay 15, plus the first-mop prize of 5", r["paid"] == 15 and r["points"] == before + 20 and "mop" in firsts, f"{before} -> {r}")
    before = r["points"]
    r = pts(s, "award food_delivered 99")
    check("8b. food pays 20 a minute at most, plus the first-feed prize of 10", r["paid"] == 20 and r["points"] == before + 30, f"{before} -> {r}")
    r2 = pts(s, "award food_delivered 5")
    check("8c. more food in the same minute pays nothing (and takes nothing)", r2["paid"] == 0 and r2["points"] == r["points"], r2)
    a, b = pts(s, "award job_done"), pts(s, "award job_done")
    check("8d. 'job done' pays 10, then waits a minute", a["paid"] == 10 and b["paid"] == 0 and b["points"] == a["points"], f"{a} {b}")
    a, b = pts(s, "first climb"), pts(s, "first climb")
    check("9a. a first-time prize pays once", a["paid"] == 5 and b["paid"] == 0 and b["points"] == a["points"], f"{a} {b}")
    r = pts(s, "award nonsense")
    check("an unknown prize name pays nothing", r["ok"] is False and r["paid"] == 0, r)
    a = pts(s, "add -1000")
    check("points never go below 0", a["points"] == 0, a)
    pts(s, "set 40")


def test_two_players(s):
    kid_before = points(s)
    s.js(f"spawn('dad', 10.5, {FLOOR}, 10.5)")
    s.wait(2)
    s.cmd("scriptevent ants:become carpenter dad")
    s.wait(2)
    check("a second player has their own wallet", points(s, "dad") == 13 and points(s) == kid_before, f"dad {points(s, 'dad')} kid {points(s)}")
    # dad really climbs a wall
    s.cmd(f"fill -3 {FLOOR} 22 3 {FLOOR + 4} 22 stone")
    s.js(f"(() => {{ const p = P.dad; p.teleport({{x: 0.5, y: {FLOOR}, z: 21.7}}, {{facingLocation: {{x: 0.5, y: {FLOOR}, z: 25}}}}); p.addTag('ants_test_forward'); p.moveRelative(0, 1, 1); return 1 }})()")
    s.wait(3)
    s.js("(() => { const p = P.dad; p.removeTag('ants_test_forward'); p.stopMoving(); return 1 })()")
    d = s.dump("dad")["points"]
    check("9b. climbing a wall for real pays the climb prize by itself", "climb" in d["firsts"] and d["points"] == 18, d)
    put(s, "dad", 10.5, FLOOR, 10.5)
    kid, dad = points(s), points(s, "dad")
    r = pts(s, "award mess_cleaned")
    check("10a. sharing: kid mops a mess, kid and dad both get 5", r["paid"] == 5 and points(s) == kid + 5 and points(s, "dad") == dad + 5,
          f"kid {kid}->{points(s)} dad {dad}->{points(s, 'dad')}")
    kid, dad = points(s), points(s, "dad")
    r = pts(s, "first dig")
    check("10b. a first-time prize is only for the player who did it", points(s) == kid + 5 and points(s, "dad") == dad, f"{r} dad {points(s, 'dad')}")
    pts(s, "set 100")
    r = pts(s, "buy basket")
    check("10c. kid buying a basket doesn't touch dad's points", r["ok"] and r["points"] == 75 and points(s, "dad") == dad, f"{r} dad {points(s, 'dad')}")
    r = pts(s, "award colony_helps 99")
    check("the colony trickle is capped at 3 a minute", r["paid"] == 3, r)


def bite_to_death(s, type_id, event, x, z, low_health=True):
    s.js(f"summon('{type_id}', {x}, {FLOOR}, {z}, {event})")
    s.wait(0.5)
    if low_health:
        s.js("S.mob.getComponent('minecraft:health').setCurrentValue(2)")
    s.js("fight(P.kid, S.mob)", timeout=40)
    s.wait(1)


def test_fights(s):
    s.cmd("gamerule domobloot false")
    put(s, "dad", 2.5, FLOOR, 13.5)
    put(s, "kid", 8.5, FLOOR, 8.5, face=(11, FLOOR, 8.5))
    s.wait(0.5)
    before = points(s)
    bite_to_death(s, "ants:ant", "'ants:wild_ghost'", 10.0, 8.5, low_health=False)
    d = s.dump("kid")["points"]
    spotted = 8 if "spot_ghost" in d["firsts"] else 0   # (the "spotted it" look-around runs every 2 seconds: a quick win can beat it)
    check("11a. beating a wild ant of another kind: 5, plus 10 for the first win (and 8 if you spotted it first)",
          d["points"] == before + 15 + spotted and "win" in d["firsts"], f"{before} -> {d}")
    before = d["points"]
    bite_to_death(s, "minecraft:husk", "undefined", 10.0, 8.5)
    check("11b. beating a monster: 4 points", points(s) == before + 4, f"{before} -> {points(s)}")
    pts(s, "first spot_bulldog")
    before = points(s)
    bite_to_death(s, "ants:ant", "'ants:wild_bulldog'", 10.0, 8.5)
    check("11c. a wild ant of your own kind is a friend: no points for hurting it", points(s) == before and not s.js("S.mob.isValid"), f"{before} -> {points(s)}")
    s.js("S.mob.isValid && S.mob.remove()")
    before, dad = points(s), points(s, "dad")
    s.js(f"colonyAnt(5.5, {FLOOR}, 8.5, 'bulldog', P.kid)")
    s.wait(1)
    s.js(f"summon('minecraft:husk', 4.0, {FLOOR}, 8.5)")
    s.js("S.mob.getComponent('minecraft:health').setCurrentValue(1)")
    for _ in range(20):
        s.wait(0.5)
        if not s.js("S.mob.isValid"):
            break
    s.wait(1)
    check("11d. one of kid's colony ants beats a monster: kid gets 2 (and so does dad, shared)",
          points(s) == before + 2 and points(s, "dad") == dad + 2, f"kid {before}->{points(s)} dad {dad}->{points(s, 'dad')}")
    s.js("S.pet.remove()")


def test_stinger(s):
    put(s, "kid", 8.5, FLOOR, 8.5, face=(11, FLOOR, 8.5))
    s.js(f"summon('minecraft:camel', 10.0, {FLOOR}, 8.5)")
    s.js("P.kid.selectedSlotIndex = 8")
    s.wait(1)
    lost = [s.js("hit(P.kid, S.mob)")]
    fx = []
    for n in (1, 2, 3):
        s.wait(0.8)
        s.js("S.mob.getComponent('minecraft:health').resetToMaxValue()")
        s.js(f"S.mob.teleport({{x: 10.0, y: {FLOOR}, z: 8.5}})")
        s.js(f"give(P.kid, 'ants:stinger_{n}', 8)")
        if n == 3:
            s.js(f"summon('minecraft:husk', 11.0, {FLOOR}, 9.5, undefined, 'z1')")
            s.js(f"summon('minecraft:husk', 11.0, {FLOOR}, 7.5, undefined, 'z2')")
        s.wait(0.8)
        # (a camel that was bitten runs off, so it is put back at the very moment of the bite)
        lost.append(s.js(f"(S.mob.teleport({{x: 10.0, y: {FLOOR}, z: 8.5}}), hit(P.kid, S.mob))"))
        fx.append(s.js("S.mob.getEffects().map(e => e.typeId.replace('minecraft:', '') + ':' + e.duration)"))
    check("12a. bulldog bite 6; with the Stinger Tip 8 / 10 / 12 (the item's number is added to the bite)", lost == [6, 8, 10, 12], lost)
    weak2 = [int(e.split(":")[1]) for e in fx[1] if e.startswith("weakness")]
    weak3 = [int(e.split(":")[1]) for e in fx[2] if e.startswith("weakness")]
    check("12b. level 1 gives no Weakness, level 2 about 5 seconds, level 3 about 8",
          not fx[0] and weak2 and 60 < weak2[0] <= 100 and weak3 and 120 < weak3[0] <= 160, fx)
    s.wait(0.5)
    husks = s.js("[S.z1, S.z2].map(z => z.isValid ? hp(z) : 0)")
    if husks != [17, 17]:
        # seen twice in full runs: one of the two husks took no zap from the first bite. Bite once more and say so.
        print("    NOTE: first zap gave", husks, "- biting again")
        s.wait(1)
        s.js("S.mob.getComponent('minecraft:health').resetToMaxValue()")
        s.js(f"(S.mob.teleport({{x: 10.0, y: {FLOOR}, z: 8.5}}), hit(P.kid, S.mob))")
        s.wait(0.5)
        husks = s.js("[S.z1, S.z2].map(z => z.isValid ? hp(z) : 0)")
    check("12c. level 3 zaps the other enemies next to the one you bite for 3", all(h in (17, 14) for h in husks), husks)
    held = s.dump("kid")["tools"]["held"]
    s.js("[S.z1, S.z2, S.mob].map(z => z.isValid && z.remove())")
    s.cmd("scriptevent ants:become bullet kid")
    s.wait(2)
    s.js("P.kid.selectedSlotIndex = 8")
    fan = s.dump("kid")["tools"]["held"]
    check("12d. species bonus: a bullet ant's stinger makes enemies weak for twice as long", held["weak"] == 8 and fan["weak"] == 16, f"{held} {fan}")
    s.js("give(P.dad, 'ants:mop_1', 1)")
    mop = s.dump("dad")["tools"]["held"]
    check("12e. species bonus: a carpenter ant's mop takes one more mess per swipe", mop and mop["max"] == 2 and mop["radius"] == 1.5, mop)
    s.cmd("scriptevent ants:become bulldog kid")
    s.wait(2)


def test_jaws(s):
    s.cmd(f"fill 4 {FLOOR} 36 12 {FLOOR} 36 dirt")
    s.cmd(f"fill 4 {FLOOR} 38 12 {FLOOR} 38 stone")
    s.cmd(f"fill 4 {FLOOR} 40 12 {FLOOR} 40 iron_ore")
    took = {}
    runs = (("bare", None, 4, (36, 38)), ("jaws_1", "ants:jaws_1", 5, (36, 38)), ("jaws_2", "ants:jaws_2", 6, (36, 38)),
            ("jaws_3", "ants:jaws_3", 7, (36, 38, 40)))
    s.js("P.kid.selectedSlotIndex = 8")
    s.js("P.kid.setItem(new mc.ItemStack('minecraft:stick', 1), 8, true)")
    for label, item, x, rows in runs:
        if item:
            s.js(f"give(P.kid, '{item}', 8)")
        for z in rows:
            put(s, "kid", x + 0.5, FLOOR, z - 0.5)
            s.wait(0.5)
            took[(label, z)] = s.js(f"timeBreak(P.kid, {x}, {FLOOR}, {z})", timeout=45)
            s.wait(0.5)
    got = s.js("inv(P.kid)") + s.js(f"drops(6, {FLOOR}, 38, 6)")
    print("    dig times in ticks:", {f"{k[0]} {'dirt' if k[1] == 36 else 'stone' if k[1] == 38 else 'iron ore'}": v for k, v in took.items()})
    check("13a. Digging Jaws dig dirt much faster than bare jaws, and faster again at each level",
          0 < took[("jaws_1", 36)] < took[("bare", 36)] / 2 and took[("jaws_3", 36)] <= took[("jaws_2", 36)] <= took[("jaws_1", 36)], took)
    check("13b. level 1 is no good for stone; levels 2 and 3 bite through it, level 3 fastest",
          took[("jaws_1", 38)] > 100 and 0 < took[("jaws_3", 38)] < took[("jaws_2", 38)] < 30, took)
    check("13c. stone dug with level 2+ drops cobblestone, iron ore dug with level 3 drops raw iron",
          any("cobblestone" in i for i in got) and any("raw_iron" in i for i in got), got)
    s.js("P.kid.setItem(new mc.ItemStack('minecraft:stick', 1), 8, true)")


def test_tools(s):
    # --- Food Basket: scoop, cooldown
    put(s, "kid", 20.5, FLOOR, 0.5)
    s.js("give(P.kid, 'ants:basket_1', 3)")
    # (a spawned item pops off in a random direction, so it is stopped at once: 2.5 blocks away, reach is 3)
    s.js(f"ow.spawnItem(new mc.ItemStack('minecraft:wheat_seeds', 1), {{x: 23.0, y: {FLOOR}, z: 0.5}}).clearVelocity()")
    s.wait(1.2)
    used = s.js("P.kid.useItemInSlot(3)")
    s.wait(1)
    items = s.js("inv(P.kid)")
    cool = s.js("['ants_tool_basket', 'minecraft:ants_tool_basket'].map(c => P.kid.getItemCooldown(c))")
    check("14a. using the Food Basket scoops a dropped item from 2.5 blocks away into your pockets", used and "minecraft:wheat_seeds" in items, items)
    check("14b. ...and starts its 3 second cooldown (category ants_tool_basket)", cool[0] > 0 or cool[1] > 0, cool)
    print("    basket cooldown ticks left by category name ['ants_tool_basket', 'minecraft:ants_tool_basket']:", cool)
    s.js(f"ow.spawnItem(new mc.ItemStack('minecraft:beetroot_seeds', 1), {{x: 23.0, y: {FLOOR}, z: 0.5}}).clearVelocity()")
    s.js("P.kid.useItemInSlot(3)")
    s.wait(0.7)
    items = s.js("inv(P.kid)")
    check("14c. using it again during the cooldown moves nothing", "minecraft:beetroot_seeds" not in items and "minecraft:beetroot_seeds" in s.js(f"drops(23, {FLOOR}, 0.5, 1)"), items)
    s.wait(3)
    s.js("P.kid.useItemInSlot(3)")
    s.wait(1)
    check("14d. after the cooldown it works again", "minecraft:beetroot_seeds" in s.js("inv(P.kid)"), s.js("inv(P.kid)"))
    bonus = s.dump("kid")["shop"]["foodBonus"]
    check("carrying a Food Basket makes food count x1.25", bonus == 1.25, bonus)
    # --- Leaf Glider
    tops = {}
    for n in (2, 3):
        s.js(f"give(P.kid, 'ants:leaf_{n}', 4)")
        s.wait(0.5)
        s.js("P.kid.useItemInSlot(4)")
        cool = s.js("P.kid.getItemCooldown('ants_tool_leaf')")
        tops[n] = s.js("peak(P.kid, 70)", timeout=20) - FLOOR
        s.wait(4)
        check(f"14e. Leaf Glider level {n}: a puff throws you up ({tops[n]:.1f} blocks) and starts its cooldown", tops[n] > 2 and cool > 0, f"{tops[n]} {cool}")
        s.wait(4)
    check("level 3 puffs higher than level 2", tops[3] > tops[2] + 2, tops)
    s.js("give(P.kid, 'ants:leaf_1', 4)")
    s.wait(0.5)
    s.js("P.kid.useItemInSlot(4)")
    quiet = s.js("peak(P.kid, 20)", timeout=20) - FLOOR
    check("level 1 has no puff", quiet < 0.5, quiet)
    slow = s.js(f"fallTime(P.kid, 20.5, {FLOOR + 20}, 0.5)", timeout=45)
    s.js("P.kid.selectedSlotIndex = 8")
    s.wait(1.5)
    fast = s.js(f"fallTime(P.kid, 20.5, {FLOOR + 20}, 0.5)", timeout=45)
    check(f"15. holding the leaf, a 20-block fall takes {slow} ticks instead of {fast}", slow > fast * 1.8, f"{slow} vs {fast}")
    # --- tools whose trick belongs to other files (jobs, raids): nothing registered must do nothing
    s.js("give(P.kid, 'ants:mop_2', 5)")
    s.js("P.kid.useItemInSlot(5)")
    r = pts(s, "use mop")
    pts(s, "level scent 1")
    r2 = pts(s, "use scent")
    check("16a. a tool nobody has taught its trick yet (mop, scent) simply does nothing",
          r["ok"] is False and r["reason"] == "nothing_happened" and r2["ok"] is False and not errors(s), f"{r} {r2} {errors(s)[:3]}")
    r = pts(s, "use dropper")
    check("you can't use a tool you are not carrying", r["ok"] is False and r["reason"] == "not_carried", r)
    for key in ("mop", "dropper", "scent"):
        s.cmd(f"scriptevent ants:debug faketool {key} kid")
    s.wait(0.5)
    s.js("P.kid.useItemInSlot(5)")
    s.wait(0.5)
    call = (s.dump("kid")["tools"]["calls"] or [{}])[-1]
    st = call.get("stats", {})
    check("16b. once jobs code registers onToolUse('mop'), using ants:mop_2 calls it with level 2 and its numbers",
          call.get("key") == "mop" and call.get("level") == 2 and call.get("item") == "ants:mop_2"
          and (st.get("radius"), st.get("max"), st.get("wash")) == (2.5, 3, 6), call)
    s.js("give(P.kid, 'ants:dropper_3', 5)")
    s.wait(0.3)
    s.js("P.kid.useItemInSlot(5)")
    s.wait(0.5)
    call = (s.dump("kid")["tools"]["calls"] or [{}])[-1]
    st = call.get("stats", {})
    cool = s.js("P.kid.getItemCooldown('ants_tool_dropper')")
    check("16c. the Honey Dropper hands over radius / max / feed_cost / fast and starts its cooldown",
          call.get("key") == "dropper" and (st.get("radius"), st.get("max"), st.get("feed_cost"), st.get("fast")) == (6, 6, 1, True) and cool > 0, f"{call} {cool}")
    r = pts(s, "use scent")
    call = (s.dump("kid")["tools"]["calls"] or [{}])[-1]
    st = call.get("stats", {})
    check("16d. the Alarm Scent hands over range / seconds / everyone / speed / strength ('use' command, no click)",
          r["ok"] and call.get("key") == "scent" and (st.get("range"), st.get("seconds"), st.get("everyone"), st.get("speed"), st.get("strength")) == (16, 15, False, 0, 0), call)


def test_colony(s):
    r = pts(s, "level home 1", "dad")
    put(s, "dad", 10.5, FLOOR, 10.5)
    r = pts(s, "use home", "dad")
    where = s.js("v3(P.dad.location)")
    check("Home Trail with no nest: nothing happens", r["ok"] is False and abs(where[0] - 10.5) < 1, f"{r} {where}")
    x, y, z = s.hill()
    put(s, "kid", x + 0.5, y, z + 0.5)
    s.wait(2)
    s.js("P.kid.setRotation({x: 0, y: 0})")
    before = points(s)
    s.cmd("scriptevent ants:colony found kid")
    s.wait(3)
    d = s.dump("kid")
    col = d.get("colony", {})
    check("starting a colony pays the nest prize (15)", col.get("loaded") and d["points"]["points"] == before + 15 and "nest" in d["points"]["firsts"],
          f"{before} -> {d['points']}")
    c = col["nest"]["c"]
    # feeding the queen with a basket in your pockets
    s.js("(() => { const p = P.kid; p.setItem(new mc.ItemStack('minecraft:bread', 3), 0, true); const q = ow.getEntities({type: 'ants:queen'})[0]; p.teleport({x: q.location.x + 1.2, y: q.location.y, z: q.location.z}); return 1 })()")
    s.wait(1)
    food, before = s.dump("kid")["colony"]["food"], points(s)
    s.js("P.kid.interactWithEntity(ow.getEntities({type: 'ants:queen'})[0])")
    s.wait(1.5)
    d = s.dump("kid")
    gained = d["points"]["points"] - before
    check("feeding the queen one bread (5 food) with a Food Basket: the store gets 7 (x1.25, rounded up)", d["colony"]["food"] == food + 7, f"{food} -> {d['colony']['food']}")
    check("...and it pays Ant Points for the plain amount", gained in (2, 10), f"gained {gained}")
    # far away
    s.cmd("scriptevent ants:become army kid")
    s.wait(2)
    s.cmd(f"tickingarea add {c['x'] + 150} 0 {c['z'] - 10} {c['x'] + 170} 0 {c['z'] + 10} far")
    s.wait(2)
    put(s, "kid", c["x"] + 160.5, FLOOR, c["z"] + 0.5)
    s.wait(3)
    firsts = s.dump("kid")["points"]["firsts"]
    check("walking 160 blocks from the queen pays far_50 and far_150 (not far_300)",
          "far_50" in firsts and "far_150" in firsts and "far_300" not in firsts, firsts)
    # Home Trail level 2 brings the ants that follow you (here: the army ant's swarm)
    pts(s, "level home 2")
    s.cmd("tickingarea remove hill")
    s.cmd("scriptevent ants:power kid")
    s.wait(4)
    swarm = len([a for a in s.js("ants()") if "ants_swarm" in a["tags"]])
    slot = s.js("slotOf(P.kid, 'ants:home_2')")
    if 0 <= slot <= 8:
        s.js(f"P.kid.useItemInSlot({slot})")
    else:
        pts(s, "use home")
    s.wait(3)
    at = s.js("v3(P.kid.location)")
    # (within 7 blocks: in the 3 seconds since they landed an ant can stroll 4 blocks down the chamber)
    near = [a for a in s.js("ants()") if "ants_swarm" in a["tags"] and abs(a["pos"][0] - at[0]) < 7 and abs(a["pos"][2] - at[2]) < 7 and abs(a["pos"][1] - at[1]) < 2]
    cool = s.js("P.kid.getItemCooldown('ants_tool_home')")
    check("Home Trail: from 160 blocks away you land in the royal chamber, one step from the queen",
          abs(at[0] - (c["x"] + 1.5)) < 0.6 and abs(at[1] - c["y"]) < 0.6 and abs(at[2] - (c["z"] + 1.5)) < 0.6, f"{at} nest {c}")
    check(f"Home Trail level 2: the {swarm} ants following you come too", swarm >= 4 and len(near) == swarm, f"{len(near)} of {swarm}")
    check("Home Trail starts its cooldown when used from the hand", not (0 <= slot <= 8) or cool > 0, f"slot {slot} cooldown {cool}")
    hp = s.js("hp(P.kid)")
    check("you arrive safely (not stuck in a wall)", hp >= 19, hp)
    # the trickle: one point a minute for a small colony
    before = points(s)
    paid = 0
    for _ in range(70):
        s.wait(1)
        paid = points(s) - before
        if paid:
            break
    check("your worker ants earn you 1 point a minute while you do nothing", paid == 1, f"gained {paid}")


def test_upgrades(s):
    """The "For the colony" page (design section 5). kid is an army ant (shell 1) standing next to the queen."""
    fx = "P.kid.getEffects().map(e => e.typeId.replace('minecraft:', '') + ':' + e.amplifier)"
    ups = s.dump("kid")["shop"]["upgrades"]
    check("'For the colony' lists all eight upgrades", sorted(ups) == ["comfy_bed", "drink_room", "jelly", "nest_size", "pantry", "rest_room", "shell", "statue"], list(ups))
    room = ups.get("drink_room", {})
    check("the Drink Room costs 110 and has one level", room.get("cost") == 110 and room.get("top") == 1 and room.get("button") in ("Drink Room\n§8Costs 110", "Drink Room\n§2Buy: 110"), room)
    check("a player without a colony only sees the two that are just for them (Tough Shell, Comfy Beds)", sorted(s.dump("dad")["shop"]["upgrades"]) == ["comfy_bed", "shell"], s.dump("dad")["shop"]["upgrades"])
    pts(s, "set 149")
    r = pts(s, "buy shell")
    before = s.js(fx)
    check("149 points can't buy the 150-point Tough Shell", r["ok"] is False and r["reason"] == "need_points" and r["points"] == 149 and "resistance:0" in before, f"{r} {before}")
    pts(s, "set 150")
    r = pts(s, "buy shell")
    s.wait(1.5)
    after = s.js(fx)
    check("Tough Shell level 1: an army ant's shell goes from Resistance 1 to 2", r["ok"] and r["points"] == 0 and "shell:1" in r["tools"] and "resistance:1" in after, f"{r} {after}")
    pts(s, "set 400")
    r = pts(s, "buy shell")
    s.wait(1.5)
    after = s.js(fx)
    r2 = pts(s, "buy shell")
    check("Tough Shell level 2: Resistance 3, and that is the best", r["ok"] and r["points"] == 0 and "resistance:2" in after and r2["reason"] == "maxed", f"{r} {after} {r2}")
    cap = s.dump("kid")["colony"]["cap"]
    pts(s, "set 80")
    r = pts(s, "buy pantry")
    d = s.dump("kid")
    check("Bigger Pantry level 1: the colony's food store holds 25 more", r["ok"] and r["points"] == 0 and d["colony"]["cap"] == cap + 25
          and d["shop"]["upgrades"]["pantry"]["level"] == 1, f"{r} cap {cap} -> {d['colony']['cap']}")
    pts(s, "set 500", "dad")
    r = pts(s, "buy pantry", "dad")
    check("a colony upgrade needs your own queen nearby (dad has none): nothing is taken", r["ok"] is False and r["reason"] == "no_queen" and r["points"] == 500, r)
    pts(s, "set 220")
    r = pts(s, "buy nest_size")
    r2 = pts(s, "buy jelly")
    j = s.dump("kid")["jobs"]
    check("Bigger Nest and Royal Jelly level 1: room for 20 ants, eggs every 36 seconds instead of 45",
          r["ok"] and r2["ok"] and r2["points"] == 0 and j["max_colony"] == 20 and abs(j["egg_every"] - 36) < 0.01, f"{r} {r2} {j.get('max_colony')} {j.get('egg_every')}")
    r = pts(s, "buy unknown_thing")
    check("an upgrade that does not exist can't be bought", r["ok"] is False and r["reason"] == "unknown_tool", r)


def test_screens(s):
    s.cmd("scriptevent ants:shop kid")
    s.wait(1)
    check("opening the shop for a player who can't see screens is harmless", not errors(s), errors(s)[:3])
    r = pts(s, "reset")
    d = s.dump("kid")
    check("reset: no points, no tools, no first-time prizes, tool items gone",
          r["points"] == 0 and r["tools"] == "-" and not d["points"]["firsts"] and not d["shop"]["carried"], f"{r} {d['points']} {d['shop']['carried']}")
    b = d["shop"]["buttons"]
    check("shop buttons, nothing owned: 'Ant Mop / Free!' and 'Food Basket / Costs 25'", b[0] == "Ant Mop\n§2Free!" and b[1] == "Food Basket\n§8Costs 25", b[:2])
    q = d["shop"]["quotes"]["basket"]
    check("the not-enough tip is the first first-time prize you haven't won", q["missing"] == 25 and q["tip"] == "climb a wall for the first time (+5)", q)
    pts(s, "set 30")
    b = s.dump("kid")["shop"]["buttons"]
    check("with enough points: 'Food Basket / Buy: 25'", b[1] == "Food Basket\n§2Buy: 25", b[1])
    r = pts(s, "claim basket")
    check("'claim' is only for free tools", r["ok"] is False and r["reason"] == "not_free" and r["points"] == 30 and r["tools"] == "-", r)
    r = pts(s, "claim mop")
    pts(s, "claim mop")
    mops = tool_items(s, "mop")
    check("'claim mop' (the Jobs page's \"Get a mop\"): the free mop is yours, and asking twice gives one",
          r["ok"] and r["tools"] == "mop:1" and len(mops) == 1 and mops[0]["id"] == "ants:mop_1", f"{r} {mops}")
    s.js("P.kid.getComponent('minecraft:inventory').container.setItem(slotOf(P.kid, 'ants:mop_1'), undefined)")
    pts(s, "claim mop")
    check("...and 'claim' hands out a new one if it got lost", len(tool_items(s, "mop")) == 1, tool_items(s, "mop"))
    pts(s, "buy basket")
    d = s.dump("kid")["shop"]
    check("owned level 1, can't afford the next: 'Food Basket ★☆☆☆ / Next: 75'", d["buttons"][1] == "Food Basket ★☆☆☆\n§8Next: 75", d["buttons"][1])
    for prize in ("climb", "power", "dig", "nest", "feed", "job", "mop", "baby", "win", "rival", "shrimp", "mansion", "rescue", "santa"):
        pts(s, f"first {prize}")
    pts(s, "set 5")
    q = s.dump("kid")["shop"]["quotes"]["basket"]
    check("when all first-time prizes are won the tip is the tool's own: 35 more food for 70 points", q["missing"] == 70 and q["tip"] == "bring the queen 35 more food", q)
    pts(s, "set 100")
    b = s.dump("kid")["shop"]["buttons"]
    check("owned and affordable: 'Food Basket ★☆☆☆ / Make it better: 75'", b[1] == "Food Basket ★☆☆☆\n§2Make it better: 75", b[1])
    pts(s, "level basket 3")
    d = s.dump("kid")["shop"]
    check("crystal, the best you can buy before the Rumble: 'Crystal Food Basket ★★★☆ / Locked: win the Rumble'",
          d["buttons"][1] == "Crystal Food Basket ★★★☆\n§8Locked: win the Rumble" and d["quotes"]["basket"]["locked"] and not d["quotes"]["basket"]["maxed"], d["buttons"][1])
    check("'How do I get points?' lists the ways to earn", "Mop up a mess  §e+5§r" in d["how"] and "Bring the queen food  §e+2§r" in d["how"], d["how"])
    r = pts(s, "all 2")
    got = sorted(i for i in s.js("inv(P.kid)") if re.match(r"ants:[a-z]+_[1-4]$", i))
    check("'all 2' sets every tool to level 2 (the level 3 basket is swapped for a level 2 one)",
          got == sorted(f"ants:{k}_2" for k in ("mop", "basket", "dropper", "stinger", "scent", "jaws", "leaf", "home")), got)
    r = pts(s, "level jaws 0")
    check("'level jaws 0' takes the jaws away", "jaws" not in r["tools"] and not tool_items(s, "jaws"), r)


def test_sidebar(s):
    pts(s, "set 37")
    out = " ".join(console(s, "scoreboard players list kid"))
    check("17. the scoreboard copy (ants_points, shown as 'Ant Points') equals the wallet", "Ant Points: 37 (ants_points)" in out, out[-200:])
    shown = s.js("mc.world.scoreboard.getObjectiveAtDisplaySlot('Sidebar')?.objective?.id ?? null")
    pts(s, "sidebar off")
    hidden = s.js("mc.world.scoreboard.getObjectiveAtDisplaySlot('Sidebar')?.objective?.id ?? null")
    pts(s, "sidebar on")
    again = s.js("mc.world.scoreboard.getObjectiveAtDisplaySlot('Sidebar')?.objective?.id ?? null")
    check("the sidebar shows by default, and 'sidebar off' / 'sidebar on' hide and show it",
          shown == "ants_points" and hidden is None and again == "ants_points", f"{shown} {hidden} {again}")
    s.js("P.dad.disconnect()")
    s.wait(2)
    out = " ".join(console(s, "scoreboard players list"))
    check("a player who leaves comes off the sidebar", "kid" in out and "dad" not in out, out[-200:])


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            check("packs load with no content-log errors", not errors(s), "\n   " + "\n   ".join(e[:260] for e in errors(s)[:12]))
            s.cmd("gamerule domobspawning false")
            # (test players don't keep the chunks around them awake, so the places the tests use are kept awake)
            s.cmd("tickingarea add -16 0 -16 47 0 63 arena")
            s.wait(2)
            s.js(f"spawn('kid', 0.5, {FLOOR}, 0.5)")
            s.wait(2)
            s.cmd("scriptevent ants:wild off kid")   # no surprise wild ants (they pay "first time you met..." prizes)
            for test in (test_wallet, test_get_back, test_award, test_two_players, test_fights, test_stinger, test_jaws, test_tools,
                         test_colony, test_upgrades, test_screens, test_sidebar):
                try:
                    test(s)
                except Exception as e:  # one broken step must not hide the rest
                    check(f"{test.__name__} ran to the end", False, repr(e)[:400])
            late = errors(s)
            check("no script errors during the tests", not [e for e in late if "Scripting" in e], "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_shop_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
