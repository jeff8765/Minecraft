"""Ant Colony tests: the Cockroach and the Centipede
(tools/ants/roaches_gen.py + scripts/roaches.js, tools/ants/centipedes_gen.py + scripts/centipedes.js).

A throw-away flat world, the Beta APIs experiment and GameTest simulated players.

Usage: python tools/test_ant_crawlers.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 (default: all)
      1  the cockroach itself: its numbers, it chases and nips a player, it SCURRIES AWAY when hurt and comes back,
         ants against it, Ant Points, food thieves (they grab lying food and drop it when beaten)
      2  where roaches turn up: "now", by lying food, by a village bed, in a restaurant kitchen; night and day
         (by day only in the dark), the caps, Peaceful, mob spawning off, the on/off switch, the hint;
         a thief snatches from a restaurant tray; the cook shoos roaches
      3  the centipede itself: its numbers, the bite and its short Poison, how slow it is, climbing a wall,
         ants against it, Ant Points
      4  where centipedes turn up: "now" in a cave, not on the surface, not in the light, the cap, Peaceful,
         mob spawning off, the on/off switch, the hint; in the rubbish room of your nest (never the queen's room),
         "nest off"
A full run takes about 12 minutes (run the parts one or two at a time). Run tools/make_ants.py first.

Things a server test cannot see (check these in the real game): what the two bugs look like, their walks, the
centipede's wiggle and its rearing up, the crumb in a thief's mouth, the sounds, what the hints look like in chat.

Things learned the hard way:
  - a mob's attack "effect_name" (Poison on a hit, as the game's cave spider has it) does nothing with a
    "delayed" attack: the script gives the Poison
  - a mob only finds a target within its follow_range (16 did not let a roach come back from 16.5 blocks)
  - a mob that picks up items needs minecraft:inventory for a script to see what it took (with nothing but
    "shareables" the item just vanishes: a script cannot read a mob's hand, and nothing drops when it is beaten)
  - a test player that was bitten is pushed away and never walks back: put it back before every look
  - a summon with a spawn event still runs minecraft:entity_spawned (the roach's coin toss "thief or not")
  - the test server's simulated player stays a target with 0 health: keep it healthy, or in Creative
  - a roach or centipede more than 32 blocks from every player may wander off for good (despawn) at any moment:
    of 30 roaches summoned 42 blocks away only 3 were left a few seconds later. Keep the test player close.
  - a roach does not run away from a player in Creative
  - worker ants have 9 health (half a player ant's): three of them need 20-30 seconds for a centipede
"""
import json
import math
import sys
import time

from ant_bds import AntServer, FLOOR, ADDON
from ants import roaches_gen as R
from ants import centipedes_gen as C

args = sys.argv[1:]
SERVER = args[0] if args else "server_mountain"
PORT = int(args[1]) if len(args) > 1 else 19420
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 4] or [1, 2, 3, 4]
BP, RP = ADDON / "behavior_pack", ADDON / "resource_pack"
ROACH, CENTI = "ants:cockroach", "ants:centipede"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  {detail}", flush=True)


def until(s, seconds, fn, every=1.0):
    end = time.time() + seconds
    while True:
        v = fn()
        if v:
            return v
        if time.time() >= end:
            return None
        s.wait(every)


def dbg(s, text, wait=0.3):
    s.cmd(f"scriptevent ants:debug {text} Tester")
    s.wait(wait)


def roach_info(s, player="Tester"):
    return s.dump(player)["roaches"]


def centi_info(s, player="Tester"):
    return s.dump(player)["centipedes"]


def mode(s, m, name="Tester"):
    s.js(f"P.{name}.runCommand('gamemode {m} @s')")
    s.wait(0.3)


def stand(s, x, z, y=FLOOR, name="Tester"):
    s.js(f"P.{name}.teleport({{x: {x + 0.5}, y: {y}, z: {z + 0.5}}})")
    s.wait(0.5)


def heal(s):
    s.js("P.Tester.getComponent('minecraft:health').resetToMaxValue()")


def become(s, kind):
    s.cmd(f"scriptevent ants:become {kind} Tester")
    s.wait(1.5)


def mobs(s, kind):
    return s.js(f"crawlers('{kind}')")


def clear(s, kind="cockroach"):
    s.js(f"gone('ants:{kind}')")
    s.wait(0.3)


def now(s, what, extra="", player="Tester"):
    """what: "roaches" or "centipedes" -> the script's own line about it ("made=1 ...")."""
    for line in s.script(f"ants:{what}", f"now {extra} {player}".replace("  ", " "), timeout=10):
        if line.startswith(what.upper()):
            return line[len(what):].strip()
    return "?"


def flat(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def bites(s, by, victim="minecraft:player"):
    """[tick, damage] of every bite that kind of bug gave that kind of victim."""
    return s.js(f"chitsBy('{by}', '{victim}').map((h) => [h[0], h[2]])")


def families_ok(path, want):
    return json.loads(path.read_text())["minecraft:entity"]["components"]["minecraft:type_family"]["family"] == want


# ---------------------------------------------------------------- part 1: the cockroach itself
def part1(s):
    ent = json.loads((BP / "entities/cockroach.json").read_text())["minecraft:entity"]
    c, g = ent["components"], ent["component_groups"]
    box = g["ants:brave"]["minecraft:behavior.melee_box_attack"]
    flee = g["ants:scared"]["minecraft:behavior.avoid_mob_type"]
    check("cockroach.json has the numbers from the table (health, bite, time between bites, speed, how fast and long it flees)",
          c["minecraft:health"] == {"value": R.HEALTH, "max": R.HEALTH} and c["minecraft:attack"]["damage"] == R.BITE
          and box["cooldown_time"] == R.BITE_EVERY and c["minecraft:movement"]["value"] == R.SPEED
          and flee["sprint_speed_multiplier"] == R.FLEE and g["ants:scared"]["minecraft:timer"]["time"] == R.FLEE_TIME,
          f"health {c['minecraft:health']} attack {c['minecraft:attack']} box {box}")
    check("its families are cockroach, monster, arthropod, mob", families_ok(BP / "entities/cockroach.json", ["cockroach", "monster", "arthropod", "mob"]))
    check("it wanders off when nobody is near (despawn 32-64 blocks)",
          c["minecraft:despawn"]["despawn_from_distance"] == {"min_distance": 32, "max_distance": 64})
    geo = json.loads((RP / "models/entity/cockroach.geo.json").read_text())["minecraft:geometry"][0]
    names = [b["name"] for b in geo["bones"]]
    check("the model has six legs, two long feelers in two parts each, two tails and a crumb for its mouth",
          sum(n.startswith("leg_") for n in names) == 6 and {"feeler_r", "feeler_r2", "feeler_l", "feeler_l2", "tail_r", "tail_l", "crumb", "head", "shield"} <= set(names), names)
    moves = json.loads((RP / "animations/ants_cockroach.animation.json").read_text())["animations"]
    check("it has walk, idle, bite and scared moves", {f"animation.ants.cockroach.{m}" for m in ("walk", "idle", "bite", "scared")} <= set(moves), list(moves))
    client = json.loads((RP / "entity/cockroach.entity.json").read_text())["minecraft:client_entity"]["description"]
    lang = (RP / "texts/en_US.lang").read_text(encoding="utf-8")
    check("it has a spawn egg, a skin and names", "spawn_egg" in client and (RP / "textures/ants/cockroach.png").exists()
          and "entity.ants:cockroach.name=Cockroach" in lang and "item.spawn_egg.entity.ants:cockroach.name=Cockroach Spawn Egg" in lang)
    rc = json.loads((RP / "render_controllers/ants_cockroach.render_controllers.json").read_text())["render_controllers"]["controller.render.ants.cockroach"]
    check("the crumb in its mouth only shows while it carries something", {"crumb": "q.property('ants:carry')"} in rc["part_visibility"], rc["part_visibility"])

    # the living thing
    mode(s, "creative")
    become(s, "human")
    rid = s.js(f"summon('{ROACH}', 20.5, {FLOOR}, 20.5)")
    s.wait(1)
    hp = s.js(f"hp(E('{rid}'))")
    fam = s.js(f"fam('{rid}', ['cockroach','monster','arthropod','mob'])")
    speed = s.js(f"E('{rid}').getComponent('minecraft:movement').defaultValue")
    check("a cockroach can be summoned with its health, families and speed", hp == R.HEALTH and all(fam) and abs(speed - R.SPEED) < 1e-6,
          f"hp {hp} families {fam} speed {speed}")
    clear(s)

    # a player in Creative is left alone
    stand(s, 0, 0)
    s.js("S.chits.length = 0")
    s.js(f"roach(3.5, {FLOOR}, 0.5, false)")
    s.wait(5)
    check("a player in Creative is left alone", not s.js("S.chits.length"), s.js("S.chits"))
    clear(s)

    # it runs up to a (human) player in Survival and nips them
    seen0 = roach_info(s)["seen"]
    mode(s, "survival")
    heal(s)
    rid = s.js(f"roach(9.5, {FLOOR}, 0.5, false)")
    s.wait(1.2)
    chase = s.js(f"pace(E('{rid}'), 20)")
    hits = until(s, 15, lambda: (lambda h: h if len(h) >= 3 else None)(bites(s, ROACH)), 0.5)
    check("a cockroach runs up to a player in Survival and nips them", hits, hits)
    check(f"...for {R.BITE} damage a nip", hits and all(h[1] == R.BITE for h in hits), hits)
    gaps = [b[0] - a[0] for a, b in zip(hits, hits[1:])] if hits else []
    check(f"...never quicker than every {R.BITE_EVERY:g} seconds", gaps and min(gaps) >= R.BITE_EVERY * 20 - 3, f"ticks between nips {gaps}")
    check("it is FAST: it comes at you at more than 3 blocks a second (a beetle does 2.7)", chase > 3.0, f"{chase} blocks a second")
    check("the first nip comes with the one-time hint (for a player who has not met a roach yet)", seen0 is False and roach_info(s)["seen"] is True,
          f"{seen0} -> {roach_info(s)['seen']}")

    # hurt it: it SCURRIES AWAY...
    heal(s)
    left = s.js(f"hurt('{rid}', 1, 'Tester')")
    t0 = s.js("mc.system.currentTick")
    s.wait(0.25)
    scared = s.js(f"prop('{rid}', 'ants:scared')")
    watch = int(R.FLEE_TIME * 20)
    track = s.js(f"track('{rid}', 'Tester', {watch}, 5)", timeout=20)
    check("hurt a cockroach and it gets a fright (and is still alive)", scared is True and left == R.HEALTH - 1, f"scared {scared} health {left}")
    check("...and SCURRIES AWAY: more than 6 blocks from you within its fright", track and max(track) > 6, track)
    fled = max(b - a for a, b in zip(track, track[2:])) * 2 if track else 0       # best half second, as blocks a second
    check("...faster than it came (and faster than any ant walks: 6.5)", fled > max(chase, 6.5), f"{fled} blocks a second fleeing, {chase} coming")
    during = [h for h in bites(s, ROACH) if t0 < h[0] <= t0 + watch]
    check("...and does not bite while it is scared", not during, during)
    # ...and then it COMES BACK
    back = until(s, 20, lambda: [h for h in bites(s, ROACH) if h[0] > t0 + watch], 0.5)
    check("then it is brave again and COMES BACK to nip you", back and s.js(f"prop('{rid}', 'ants:scared')") is False, back)
    mode(s, "creative")
    clear(s)

    # as an ant (a shrunk player): the same
    become(s, "weaver")
    stand(s, 0, 0)
    mode(s, "survival")
    heal(s)
    s.js("S.chits.length = 0")
    s.js(f"roach(5.5, {FLOOR}, 0.5, false)")
    hits = until(s, 12, lambda: bites(s, ROACH), 0.5)
    check("a weaver ant player is nipped just the same", hits and hits[0][1] == R.BITE, hits)
    mode(s, "creative")
    clear(s)

    # beating one as an ant pays Ant Points
    before = s.dump()["points"]
    rid = s.js(f"roach(3.5, {FLOOR}, 0.5, false)")
    s.wait(0.6)
    s.js(f"hurt('{rid}', 99, 'Tester')")
    s.wait(1.5)
    after = s.dump()["points"]
    check("beating a cockroach as an ant pays Ant Points (beat a monster)", after["points"] > before["points"], f"{before['points']} -> {after['points']}")

    # colony ants fight it (in a pen, or the chase goes on for ever)
    s.cmd(f"fill 14 {FLOOR} 14 26 {FLOOR + 1} 26 stone")
    s.cmd(f"fill 15 {FLOOR} 15 25 {FLOOR + 1} 25 air")
    stand(s, 20, 12, FLOOR + 2)
    s.js("clearAnts()")
    s.js("S.chits.length = 0")
    before = s.dump()["points"]["points"]
    rid = s.js(f"roach(20.5, {FLOOR}, 22.5, false)")
    for i in range(3):
        s.js(f"colonyAnt({18 + 2 * i}.5, {FLOOR}, 17.5, 'weaver', P.Tester, 'a{i}')")
    t0 = time.time()
    bit = until(s, 30, lambda: s.js(f"S.chits.filter((h) => h[1] === '{ROACH}' && h[3] === 'ants:ant').length"), 1)
    check("colony ants attack a cockroach by themselves (it is a monster)", bit, f"after {time.time() - t0:.0f}s")
    won = until(s, 120, lambda: not mobs(s, "cockroach"), 2)
    left = s.js("ow.getEntities({ type: 'ants:ant' }).map((e) => hp(e))")
    check("three weaver worker ants catch and beat a cockroach, and none of them is lost", won and len(left) == 3, f"after {time.time() - t0:.0f}s; ants left (health): {left}")
    s.wait(1.5)
    after = s.dump()["points"]["points"]
    check("...and that pays Ant Points (your ants win a fight)", after > before, f"{before} -> {after}")
    s.js("clearAnts()")
    clear(s)
    s.cmd(f"fill 14 {FLOOR} 14 26 {FLOOR + 1} 26 air")
    become(s, "human")
    stand(s, 0, 0)

    # ---- food thieves
    thief = ent["component_groups"]["ants:thief"]
    spawned = ent["events"]["minecraft:entity_spawned"]["sequence"][1]["randomize"]
    check("the files: a thief wants food (not sticks), has a pocket for one thing, and the coin toss at birth is THIEVES in 100",
          "minecraft:inventory" in thief and thief["minecraft:inventory"]["inventory_size"] == 1 and thief["minecraft:inventory"]["private"] is False
          and "ants:hamburger" in [i["item"] for i in thief["minecraft:shareables"]["items"]]
          and "minecraft:stick" not in [i["item"] for i in thief["minecraft:shareables"]["items"]]
          and spawned[0]["weight"] == R.THIEVES and spawned[1]["weight"] == 100 - R.THIEVES, spawned)
    s.js("clearItems()")
    n = 30
    for i in range(n):
        s.js(f"summon('{ROACH}', {10 + i % 6}.5, {FLOOR}, {10 + i // 6}.5)")
    s.wait(1)
    kinds = s.js(f"ow.getEntities({{ type: '{ROACH}' }}).map((e) => (e.getProperty('ants:thief') ? 'T' : 'h') + pocket(e.id)).join(' ')").split()
    thieves = kinds.count("Tnull")
    check(f"of {n} cockroaches some are food thieves (they have a pocket) and some are not (about {R.THIEVES} in 100)",
          len(kinds) == n and thieves + kinds.count("hnone") == n and n * R.THIEVES / 100 * 0.4 <= thieves <= n * (1 - (100 - R.THIEVES) / 100 * 0.4), f"{thieves} of {len(kinds)}: {' '.join(kinds)}")
    clear(s)

    # an honest roach leaves food alone
    rid = s.js(f"roach(6.5, {FLOOR}, 0.5, false)")
    s.wait(0.6)
    s.js(f"lay('ants:hamburger', 8.5, {FLOOR}, 0.5, 3)")
    s.wait(5)
    lying = s.js(f"lying(8.5, {FLOOR}, 0.5, 6).map((l) => [l[0], l[1]])")
    check("an honest cockroach leaves food on the ground alone (and has no pocket)", lying == [["ants:hamburger", 3]] and s.js(f"pocket('{rid}')") == "none", f"{lying} {s.js(f'''pocket('{rid}')''')}")
    clear(s)
    s.js("clearItems()")

    # a thief runs to it, takes ONE piece and runs off
    # (the test player is in Survival now, just too far away to be seen: a roach does not run from a player in Creative)
    mode(s, "survival")
    heal(s)
    rid = s.js(f"roach(11.5, {FLOOR}, 0.5, true)")
    s.wait(0.6)
    check("(a thief has an empty pocket to start with)", s.js(f"pocket('{rid}')") is None and s.js(f"prop('{rid}', 'ants:thief')") is True, s.js(f"pocket('{rid}')"))
    s.js(f"lay('minecraft:stick', 12.5, {FLOOR}, 2.5, 1)")
    s.js(f"lay('ants:hamburger', 12.5, {FLOOR}, 0.5, 3)")
    got = until(s, 10, lambda: s.js(f"pocket('{rid}')"), 0.5)
    carry = until(s, 4, lambda: (lambda c: c if c[0] is True else None)(s.js(f"[prop('{rid}', 'ants:carry'), prop('{rid}', 'ants:scared')]")), 0.2) or [None, None]
    track = s.js(f"track('{rid}', 'Tester', 30, 5)", timeout=15)
    mode(s, "creative")
    lying = sorted(s.js(f"lying(12.5, {FLOOR}, 0.5, 8).map((l) => [l[0], l[1]])"))
    check("a food thief runs to food lying on the ground and takes ONE piece", got == "ants:hamburgerx1" and ["ants:hamburger", 2] in lying, f"pocket {got} lying {lying}")
    check("...it does not want things that are not food (a stick)", ["minecraft:stick", 1] in lying, lying)
    info = roach_info(s)
    check("...the script notices: the crumb shows in its mouth, and it is on the list of snatches",
          carry[0] is True and info["snatches"] and info["snatches"][-1]["item"] == "ants:hamburger" and info["snatches"][-1]["from"] == "ground",
          f"carry {carry} {info['snatches'][-1:]}")
    check("...and it runs off with it (away from you)", carry[1] is True and track and max(track) > track[0] + 2, f"scared {carry[1]} distance from you {track}")
    s.js("clearItems()")
    s.wait(0.3)
    pos = s.js(f"v3(E('{rid}').location)")
    s.js(f"hurt('{rid}', 99, 'Tester')")
    s.wait(2)
    lying = s.js(f"lying({pos[0]}, {pos[1]}, {pos[2]}, 6).map((l) => [l[0], l[1]])")
    check("beat the thief and it drops what it took", lying == [["ants:hamburger", 1]], lying)
    s.js("clearItems()")
    mode(s, "creative")


# ---------------------------------------------------------------- part 2: where roaches turn up
FOOD = (12, 0)          # where food lies in these tests (the test player stands at 0, 0)
VILLAGE = (200, 0)      # a bed out on its own


def part2(s):
    mode(s, "creative")
    become(s, "human")
    stand(s, 0, 0)
    clear(s)
    s.js("clearItems()")
    s.cmd("difficulty normal")
    s.cmd("gamerule doMobSpawning true")
    s.cmd("scriptevent ants:village off Tester")       # (villagers must not drop food into this test)
    s.cmd("time set 15000")
    s.wait(1)
    B = roach_info(s)["B"]
    seen0 = roach_info(s)["seen"]

    # nothing a roach likes: none
    res = now(s, "roaches")
    check('"now" with no kitchen, no lying food and no village bed about: no roach', "made=0" in res and "no_kitchen_food_or_village_bed" in res and not mobs(s, "cockroach"), res)

    # food lying about
    fx, fz = FOOD
    s.js(f"lay('ants:hamburger', {fx}.5, {FLOOR}, {fz}.5, 8)")
    s.wait(0.5)
    places = roach_info(s)["places"]
    res = now(s, "roaches")
    b = mobs(s, "cockroach")
    log = roach_info(s)["log"]
    spot = log[-1] if log else {}
    check('food lying on the ground: "now" brings one roach right by it', "made=1" in res and "kind=food" in res and len(b) == 1 and places == {"kitchen": 0, "food": 1, "village": 0}
          and spot.get("kind") == "food" and max(abs(spot["x"] - fx - 0.5), abs(spot["z"] - fz - 0.5)) <= B["NEAR"] and spot["y"] == FLOOR,
          f"{res} places {places} log {log[-1:]}")
    check(f"...never closer than {B['MIN']} blocks to you", spot and flat((spot["x"], spot["z"]), (0.5, 0.5)) >= B["MIN"], spot)
    check("a roach that turns up near you comes with the one-time hint" + (" (this player had it already)" if seen0 else ""), roach_info(s)["seen"] is True, f"{seen0} -> {roach_info(s)['seen']}")
    clear(s)

    # the caps
    dbg(s, "roachset PER_PLACE 1")
    now(s, "roaches")
    res = now(s, "roaches")
    check("never more than PER_PLACE roaches round one place (here: 1)", "place_full" in res and len(mobs(s, "cockroach")) == 1, f"{res} {len(mobs(s, 'cockroach'))}")
    clear(s)
    dbg(s, "roachset PER_PLACE 9")
    for _ in range(B["CAP"]):
        now(s, "roaches")
    res = now(s, "roaches")
    check(f"never more than {B['CAP']} roaches round a player", "enough_already" in res and len(mobs(s, "cockroach")) == B["CAP"], f"{res} {len(mobs(s, 'cockroach'))}")
    clear(s)
    dbg(s, f"roachset PER_PLACE {B['PER_PLACE']}")
    s.js("clearItems()")
    s.js(f"lay('ants:hamburger', {fx}.5, {FLOOR}, {fz}.5, 8)")

    # by themselves: at night yes...
    dbg(s, "roachset EVERY 2")
    dbg(s, "roachset NIGHT 1")
    dbg(s, "roachset DAY 1")
    s.cmd("scriptevent ants:roaches on Tester")
    b = until(s, 10, lambda: mobs(s, "cockroach"), 0.5)
    log = roach_info(s)["log"]
    check("at night roaches come out by themselves, in the open too", b and log[-1]["night"] is True and log[-1]["kind"] == "food", f"{b} {log[-1:]}")
    most = 0
    for _ in range(8):
        most = max(most, len(mobs(s, "cockroach")))
        s.wait(1)
    check(f"...but never more than {B['CAP']}", 1 <= most <= B["CAP"], most)
    # ...by day only in the dark
    s.cmd("scriptevent ants:roaches off Tester")
    clear(s)
    s.cmd("time set 6000")
    s.js("clearItems()")
    s.js(f"lay('ants:hamburger', {fx}.5, {FLOOR}, {fz}.5, 8)")
    s.wait(1)
    s.cmd("scriptevent ants:roaches on Tester")
    s.wait(7)
    check("by day, out in the sunshine, no roach comes out (even with DAY 1)", not mobs(s, "cockroach") and roach_info(s)["night"] is False, mobs(s, "cockroach"))
    res = now(s, "roaches")
    check('...("now" still brings one: it does not mind the time or the light)', "made=1" in res, res)
    clear(s)
    # a dark shed over the food
    s.cmd(f"fill {fx - 4} {FLOOR} {fz - 4} {fx + 4} {FLOOR + 3} {fz + 4} stone hollow")
    s.js("clearItems()")
    s.js(f"lay('ants:hamburger', {fx}.5, {FLOOR}, {fz}.5, 8)")
    b = until(s, 12, lambda: mobs(s, "cockroach"), 0.5)
    log = roach_info(s)["log"]
    check("by day in a DARK place (a shed with no windows) they do come out", b and log[-1]["night"] is False and abs(log[-1]["x"] - fx - 0.5) <= 3 and abs(log[-1]["z"] - fz - 0.5) <= 3, f"{b} {log[-1:]}")
    s.cmd("scriptevent ants:roaches off Tester")
    clear(s)
    dbg(s, "roachset DAY 0")
    s.cmd("scriptevent ants:roaches on Tester")
    s.wait(6)
    check("...and with DAY 0 not even there", not mobs(s, "cockroach"), mobs(s, "cockroach"))
    s.cmd("scriptevent ants:roaches off Tester")
    s.cmd(f"fill {fx - 4} {FLOOR} {fz - 4} {fx + 4} {FLOOR + 3} {fz + 4} air")
    s.cmd("time set 15000")
    s.js("clearItems()")
    s.js(f"lay('ants:hamburger', {fx}.5, {FLOOR}, {fz}.5, 8)")
    s.wait(1)

    # Peaceful: none come, and the ones that are there go away
    s.js(f"roach(8.5, {FLOOR}, 8.5, false)")
    s.cmd("scriptevent ants:roaches on Tester")
    s.cmd("difficulty peaceful")
    s.wait(1)
    res = now(s, "roaches")
    check("no roaches on Peaceful", "peaceful" in res and "made=0" in res, res)
    gone = until(s, 8, lambda: not mobs(s, "cockroach"), 1)
    check("...and on Peaceful the roaches round you go away", gone, mobs(s, "cockroach"))
    # mob spawning off: none by themselves
    s.cmd("gamerule doMobSpawning false")
    s.cmd("difficulty normal")
    s.wait(7)
    check("with mob spawning switched off no roach turns up by itself", not mobs(s, "cockroach"), mobs(s, "cockroach"))
    s.cmd("gamerule doMobSpawning true")
    b = until(s, 10, lambda: mobs(s, "cockroach"), 0.5)
    check("...with it on they do", b, b)
    # the switch
    s.cmd("scriptevent ants:roaches off Tester")
    clear(s)
    s.wait(7)
    check('"roaches off" stops them', not mobs(s, "cockroach") and roach_info(s)["on"] is False, mobs(s, "cockroach"))
    s.cmd("gamerule doMobSpawning false")
    s.js("clearItems()")
    for key in ("EVERY", "NIGHT", "DAY"):
        dbg(s, f"roachset {key} {B[key]}")

    # ---- a village bed
    vx, vz = VILLAGE
    s.cmd(f"tickingarea add {vx - 30} 0 {vz - 30} {vx + 30} 0 {vz + 30} roach_far")
    s.wait(3)
    s.cmd(f"setblock {vx} {FLOOR} {vz} bed [\"direction\"=2,\"head_piece_bit\"=true]")
    s.cmd(f"setblock {vx} {FLOOR} {vz + 1} bed [\"direction\"=2,\"head_piece_bit\"=false]")
    stand(s, vx + 8, vz)
    s.wait(1)
    res = now(s, "roaches")
    check("a bed with no village round it: no roach", "made=0" in res and "no_kitchen_food_or_village_bed" in res, res)
    s.cmd(f"fill {vx + 2} {FLOOR} {vz + 5} {vx + 4} {FLOOR} {vz + 7} oak_fence")
    s.cmd(f"setblock {vx + 3} {FLOOR} {vz + 6} air")
    s.js(f"villager({vx + 3}.5, {FLOOR}, {vz + 6}.5)")
    s.wait(1)
    res = now(s, "roaches")
    log = roach_info(s)["log"]
    spot = log[-1] if log else {}
    check("a village bed (a villager lives near it): a roach comes out by the bed", "made=1" in res and "kind=village" in res and spot.get("kind") == "village"
          and abs(spot["x"] - vx - 0.5) <= B["NEAR"] and -B["NEAR"] <= spot["z"] - vz - 0.5 <= B["NEAR"] + 1, f"{res} {log[-1:]}")
    clear(s)
    s.cmd("kill @e[type=villager_v2]")
    s.cmd(f"fill {vx - 1} {FLOOR} {vz - 1} {vx + 5} {FLOOR} {vz + 8} air")
    s.js("clearItems()")

    # ---- a Burger Bar: the kitchen, the trays, the cook
    stand(s, -20, 20)
    s.js("P.Tester.setRotation({x: 0, y: 0})")
    s.wait(0.4)
    s.cmd("scriptevent ants:restaurant here Tester")
    s.wait(2.5)
    site = s.dump()["restaurants"]["site"]
    check("(test setup: a Burger Bar with a cook)", site and s.dump()["restaurants"]["cook"], str(site)[:120])
    if not site:
        return
    grill = s.js(f"seen('ants:kitchen_grill', {site['x'] + 4}, {site['z'] + 4}, 8, {FLOOR - 1}, {FLOOR + 6})")[0]
    door, turn = site["door"], site["r"]
    out = [(0, 1), (-1, 0), (0, -1), (1, 0)][turn]                       # which way the door looks
    wide, deep = (9, 8) if turn % 2 == 0 else (8, 9)                     # the building's footprint
    s.js(f"P.Tester.teleport({{x: {door['x'] + 5 * out[0]}, y: {FLOOR}, z: {door['z'] + 5 * out[1]}}})")
    s.wait(1)
    places = roach_info(s)["places"]
    spots, bad = [], []
    for _ in range(4):
        res = now(s, "roaches")
        log = roach_info(s)["log"]
        if "made=1" not in res or "kind=kitchen" not in res:
            bad.append(res)
        else:
            spots.append(log[-1])
        clear(s)
    inside = [p for p in spots if site["x"] < p["x"] < site["x"] + wide and site["z"] < p["z"] < site["z"] + deep
              and max(abs(p["x"] - grill[0] - 0.5), abs(p["z"] - grill[2] - 0.5)) <= B["NEAR"]]
    check("a restaurant: roaches come out in the KITCHEN, inside the building, near the grill", places["kitchen"] == 1 and len(spots) == 4 and len(inside) == 4 and not bad,
          f"places {places} bad {bad} spots {[(p['x'], p['y'], p['z']) for p in spots]} grill {grill} site {site['x']},{site['z']}")

    # the cook shoos a roach (by day: the cook is awake at its grill)
    s.cmd("time set 6000")
    s.wait(3)
    post = site["post"]
    n0 = len(roach_info(s)["shoos"])
    along = (1, 0) if turn % 2 == 0 else (0, 1)                          # the way the kitchen runs (from side wall to side wall)
    rid = s.js(f"roach({post['x'] - 2 * along[0]}, {post['y']}, {post['z'] - 2 * along[1]}, false)")
    fright = until(s, 8, lambda: s.js(f"prop('{rid}', 'ants:scared')") is True, 0.2)
    shoo = roach_info(s)["shoos"][n0:]
    health = s.js(f"hp(E('{rid}'))")
    check('the cook shoos a cockroach in its kitchen ("Shoo, cockroach!")', shoo and "cockroach" in shoo[-1]["line"].lower(), shoo)
    check("...and the roach gets a fright (it is not hurt)", fright and health == R.HEALTH, f"scared {fright} health {health}")
    hurt = s.js("S.playerHurt.length")
    clear(s)

    # a thief snatches from a tray (the cook looks away: COOK_SEES 0)
    dbg(s, "roachset COOK_SEES 0")
    dbg(s, "roachset TRAY 1")
    s.cmd("scriptevent ants:restaurant fill Tester")
    s.wait(0.6)
    trays = site["trays"]
    full = [s.js(f"blkState({t['x']}, {t['y']}, {t['z']}, 'ants:food')") for t in trays]
    s.cmd("scriptevent ants:roaches on Tester")
    tray = trays[0]                                                      # (the roach stands on the kitchen floor right behind it)
    at = (tray["x"] + 0.5, post["z"]) if turn % 2 == 0 else (post["x"], tray["z"] + 0.5)
    rid = s.js(f"roach({at[0]}, {post['y']}, {at[1]}, true)")
    # ("none" = no pocket YET: a thief's pocket is added a tick after it appears; wait for a real item)
    got = until(s, 8, lambda: (lambda v: v if v and v != "none" else None)(s.js(f"pocket('{rid}')")), 0.5)
    s.wait(1.2)
    after = [s.js(f"blkState({t['x']}, {t['y']}, {t['z']}, 'ants:food')") for t in trays]
    snatch = roach_info(s)["snatches"][-1:]
    check("a food thief next to a full restaurant tray snatches the meal: one tray is empty now", all(f == 1 for f in full) and sorted(after) == [0] + [1] * (len(trays) - 1) and got,
          f"trays before {full} after {after} pocket {got}")
    check("...it has the meal in its pocket and the script noted where it came from", got and snatch and snatch[0]["from"] == "tray" and got == snatch[0]["item"] + "x1"
          and s.js(f"prop('{rid}', 'ants:carry')") is True, f"{got} {snatch}")
    s.js("clearItems()")
    pos = s.js(f"v3(E('{rid}').location)")
    s.js(f"hurt('{rid}', 99, 'Tester')")
    s.wait(2)
    lying = s.js(f"lying({pos[0]}, {pos[1]}, {pos[2]}, 6).map((l) => l[0] + 'x' + l[1])")
    check("...beat it and the meal drops", lying == [got], f"{lying} wanted {got}")
    s.js("clearItems()")
    s.cmd("scriptevent ants:roaches off Tester")
    dbg(s, f"roachset COOK_SEES {B['COOK_SEES']}")
    dbg(s, f"roachset TRAY {B['TRAY']}")
    check("(the test put the numbers back)", roach_info(s)["B"] == B, roach_info(s)["B"])
    check("nobody was hurt by all the shooing", s.js("S.playerHurt.length") == hurt)
    stand(s, 0, 0)


# ---------------------------------------------------------------- part 3: the centipede itself
def part3(s):
    ent = json.loads((BP / "entities/centipede.json").read_text())["minecraft:entity"]
    c = ent["components"]
    bite = c["minecraft:behavior.delayed_attack"]
    check("centipede.json has the numbers from the table (health, bite, how long a bite takes and when it lands, speed, heavy)",
          c["minecraft:health"] == {"value": C.HEALTH, "max": C.HEALTH} and c["minecraft:attack"]["damage"] == C.BITE
          and bite["attack_duration"] == C.BITE_TAKES and bite["hit_delay_pct"] == C.BITE_AT and c["minecraft:movement"]["value"] == C.SPEED
          and c["minecraft:knockback_resistance"]["value"] == C.HEAVY, f"health {c['minecraft:health']} attack {c['minecraft:attack']} bite {bite}")
    check("its families are centipede, monster, arthropod, mob", families_ok(BP / "entities/centipede.json", ["centipede", "monster", "arthropod", "mob"]))
    check("it climbs (like a spider) and wanders off when nobody is near", "minecraft:navigation.climb" in c and "minecraft:can_climb" in c
          and c["minecraft:despawn"]["despawn_from_distance"] == {"min_distance": 32, "max_distance": 64})
    geo = json.loads((RP / "models/entity/centipede.geo.json").read_text())["minecraft:geometry"][0]
    by_name = {b["name"]: b for b in geo["bones"]}
    segs = [f"seg{i}" for i in range(1, C.SEGMENTS + 1)]
    chained = all(by_name[f"seg{i}"].get("parent") == (f"seg{i + 1}" if i < C.MID else f"seg{i - 1}") for i in range(1, C.SEGMENTS + 1) if i != C.MID)
    check(f"the model is a chain of {C.SEGMENTS} segments (each a bone hanging on the next, from the middle out), a head, feelers and fangs",
          set(segs) <= set(by_name) and chained and by_name[f"seg{C.MID}"].get("parent") == "centipede" and by_name["head"]["parent"] == "seg1"
          and {"feeler_r", "feeler_l", "fang_r", "fang_l", "tail_r", "tail_l"} <= set(by_name), list(by_name)[:12])
    check("...with a pair of legs on every segment", all(by_name.get(f"leg_{side}{i}", {}).get("parent") == f"seg{i}" for i in range(1, C.SEGMENTS + 1) for side in "rl"),
          sum(n.startswith("leg_") for n in by_name))
    moves = json.loads((RP / "animations/ants_centipede.animation.json").read_text())["animations"]
    walk = moves.get("animation.ants.centipede.walk", {}).get("bones", {})
    check("it has walk, idle and rear-up-and-strike moves; the walk bends every segment and swings every leg",
          {"animation.ants.centipede.walk", "animation.ants.centipede.idle", C.STRIKE_MOVE} <= set(moves)
          and all(f"seg{i}" in walk for i in range(1, C.SEGMENTS + 1) if i != C.MID) and sum(k.startswith("leg_") for k in walk) == 2 * C.SEGMENTS, list(moves))
    strike = moves[C.STRIKE_MOVE]
    ctl = json.loads((RP / "animation_controllers/ants_centipede.animation_controllers.json").read_text())["animation_controllers"]["controller.animation.ants.centipede"]
    check("the strike lasts as long as the bite takes, and plays while the game says the bite is on", strike["animation_length"] == C.BITE_TAKES
          and {"strike": "q.is_delayed_attacking"} in ctl["states"]["default"]["transitions"], strike["animation_length"])
    client = json.loads((RP / "entity/centipede.entity.json").read_text())["minecraft:client_entity"]["description"]
    lang = (RP / "texts/en_US.lang").read_text(encoding="utf-8")
    check("it has a spawn egg, a skin and names", "spawn_egg" in client and (RP / "textures/ants/centipede.png").exists()
          and "entity.ants:centipede.name=Centipede" in lang and "item.spawn_egg.entity.ants:centipede.name=Centipede Spawn Egg" in lang)

    # the living thing
    mode(s, "creative")
    become(s, "human")
    cid = s.js(f"summon('{CENTI}', 20.5, {FLOOR}, 20.5)")
    s.wait(1)
    hp = s.js(f"hp(E('{cid}'))")
    fam = s.js(f"fam('{cid}', ['centipede','monster','arthropod','mob'])")
    speed = s.js(f"E('{cid}').getComponent('minecraft:movement').defaultValue")
    check("a centipede can be summoned with its health, families and speed", hp == C.HEALTH and all(fam) and abs(speed - C.SPEED) < 1e-6,
          f"hp {hp} families {fam} speed {speed}")
    clear(s, "centipede")

    # a player in Creative is left alone
    stand(s, 0, 0)
    s.js("S.chits.length = 0")
    s.js(f"summon('{CENTI}', 3.5, {FLOOR}, 0.5)")
    s.wait(5)
    check("a player in Creative is left alone", not s.js("S.chits.length"), s.js("S.chits"))
    clear(s, "centipede")

    # it comes for a (human) player in Survival: the bite, and the Poison
    P = centi_info(s)["B"]["POISON"]
    seen0 = centi_info(s)["seen"]
    mode(s, "survival")
    heal(s)
    s.js("setHunger(P.Tester, 10)")          # (no healing by itself while we count hearts)
    cid = s.js(f"summon('{CENTI}', 8.5, {FLOOR}, 0.5)")
    s.wait(1.5)
    chase = s.js(f"pace(E('{cid}'), 30)")
    hits = until(s, 20, lambda: bites(s, CENTI), 0.25)
    fx = s.js("fxOf('Tester')")
    s.wait(0.2)
    fx = fx or s.js("fxOf('Tester')")
    check("a centipede comes for a player in Survival and bites them", hits, hits)
    check(f"...for {C.BITE} damage", hits and hits[0][1] == C.BITE, hits)
    poison = [f for f in fx if f[0].endswith("poison")]
    check(f"...and the bite is venomous: Poison for {P:g} seconds", poison and poison[0][1] == 0 and P * 20 - 25 <= poison[0][2] <= P * 20, fx)
    note = centi_info(s)["bites"]
    check("...the script noted it, and the first bite comes with the one-time hint", note and note[-1]["victim"] == "Tester" and note[-1]["seconds"] == P
          and seen0 is False and centi_info(s)["seen"] is True, note[-1:])
    check("it is SLOW: it comes at you at under 3 blocks a second (the slowest ant walks 4.1)", 0.8 < chase < 3.0, f"{chase} blocks a second")
    heal(s)
    more = until(s, 20, lambda: (lambda h: h if len(h) >= 3 else None)(bites(s, CENTI)), 0.5)
    clear(s, "centipede")
    gaps = [b[0] - a[0] for a, b in zip(more, more[1:])] if more else []
    check(f"it bites again and again, never quicker than a bite takes ({C.BITE_TAKES:g} seconds)", gaps and min(gaps) >= C.BITE_TAKES * 20 - 2, f"ticks between bites {gaps}")
    s.wait(P + 1.5)
    # one bite and what its Poison takes
    stand(s, 0, 0)
    heal(s)
    s.js("S.chits.length = 0")
    s.js(f"summon('{CENTI}', 4.5, {FLOOR}, 0.5)")
    until(s, 20, lambda: bites(s, CENTI), 0.1)
    clear(s, "centipede")
    s.wait(P + 1.5)
    g = s.js("[hp(P.Tester), fxOf('Tester').length]")
    lost = 20 - g[0]
    n = len(bites(s, CENTI))
    check("the Poison wears off by itself and takes only a little (a heart or so after one bite)", g[1] == 0 and n == 1 and C.BITE < lost <= C.BITE + 3,
          f"{n} bite of {C.BITE}, lost {lost} in all, effects left {g[1]}")
    # POISON 0: a plain bite
    dbg(s, "centiset POISON 0")
    heal(s)
    stand(s, 0, 0)
    s.js("S.chits.length = 0")
    cid = s.js(f"summon('{CENTI}', 4.5, {FLOOR}, 0.5)")
    hits = until(s, 20, lambda: bites(s, CENTI), 0.25)
    s.wait(0.3)
    fx = s.js("fxOf('Tester')")
    check("with POISON 0 the bite is not venomous", hits and not fx, f"{hits} {fx}")
    dbg(s, f"centiset POISON {P}")
    mode(s, "creative")
    clear(s, "centipede")

    # as an ant (a shrunk player): the same
    become(s, "weaver")
    stand(s, 0, 0)
    mode(s, "survival")
    heal(s)
    s.js("S.chits.length = 0")
    s.js(f"summon('{CENTI}', 5.5, {FLOOR}, 0.5)")
    hits = until(s, 20, lambda: bites(s, CENTI), 0.25)
    s.wait(0.3)
    fx = s.js("fxOf('Tester')")
    check("a weaver ant player is bitten and poisoned just the same", hits and hits[0][1] == C.BITE and [f for f in fx if f[0].endswith("poison")], f"{hits} {fx}")
    mode(s, "creative")
    clear(s, "centipede")
    s.js("P.Tester.getEffects().forEach((e) => P.Tester.removeEffect(e.typeId))")

    # it climbs a wall: the player stands on top of a pillar 4 blocks high
    s.cmd(f"fill 30 {FLOOR} 30 30 {FLOOR + 3} 30 stone")
    stand(s, 30, 30, FLOOR + 4)
    heal(s)
    mode(s, "survival")
    s.js("S.chits.length = 0")
    cid = s.js(f"summon('{CENTI}', 34.5, {FLOOR}, 30.5)")
    top = s.js(f"yTop('{cid}', 200)", timeout=40)
    hits = until(s, 15, lambda: bites(s, CENTI), 0.5)
    mode(s, "creative")
    check("it climbs a wall: up a pillar 4 blocks high after a player on top", top >= FLOOR + 3.5, f"got as high as {top} (the floor is {FLOOR}, the top of the pillar {FLOOR + 4})")
    check("...and bites them up there", hits, hits)
    clear(s, "centipede")
    s.cmd(f"fill 30 {FLOOR} 30 30 {FLOOR + 3} 30 air")
    s.js("P.Tester.getEffects().forEach((e) => P.Tester.removeEffect(e.typeId))")
    stand(s, 0, 0)
    heal(s)

    # beating one as an ant pays Ant Points
    before = s.dump()["points"]
    cid = s.js(f"summon('{CENTI}', 6.5, {FLOOR}, 0.5)")
    s.wait(0.6)
    s.js(f"hurt('{cid}', 99, 'Tester')")
    s.wait(1.5)
    after = s.dump()["points"]
    check("beating a centipede as an ant pays Ant Points (beat a monster)", after["points"] > before["points"], f"{before['points']} -> {after['points']}")

    # colony ants against it (the test player watches from close by: 32 blocks away a centipede may wander off for good)
    stand(s, 12, 12)
    s.js("clearAnts()")
    s.js("S.chits.length = 0")
    s.js("S.deaths.length = 0")
    before = s.dump()["points"]["points"]
    s.js(f"summon('{CENTI}', 20.5, {FLOOR}, 20.5)")
    for i in range(3):
        s.js(f"colonyAnt({18 + i}.5, {FLOOR}, 17.5, 'weaver', P.Tester, 'a{i}')")
    t0 = time.time()
    bit = until(s, 25, lambda: s.js(f"S.chits.filter((h) => h[1] === '{CENTI}' && h[3] === 'ants:ant').length"), 1)
    check("colony ants attack a centipede by themselves (it is a monster)", bit, f"after {time.time() - t0:.0f}s")
    got = until(s, 30, lambda: s.js(f"chitsBy('{CENTI}', 'ants:ant').map((h) => h[2])"), 1)
    check(f"the centipede bites them back, and a worker ant takes only {C.ANTS_TAKE:g} of the bite ({C.BITE * C.ANTS_TAKE:g})",
          got and all(abs(d - C.BITE * C.ANTS_TAKE) < 0.01 for d in got), got)
    won = until(s, 120, lambda: not mobs(s, "centipede"), 2)
    left = s.js("ow.getEntities({ type: 'ants:ant' }).map((e) => [hp(e), e.getEffects().length])")
    died = s.js(f"S.deaths.filter((d) => d.type === '{CENTI}').map((d) => d.by)")
    check("three weaver worker ants beat a centipede", won and left and died == ["ants:ant"], f"after {time.time() - t0:.0f}s; beaten by {died}; ants left (health, effects): {left}")
    check("...without losing more than one of them, and no ant is poisoned", len(left) >= 2 and all(a[1] == 0 for a in left), left)
    s.wait(1.5)
    after = s.dump()["points"]["points"]
    check("...and that pays Ant Points (your ants win a fight)", after > before, f"{before} -> {after}")
    s.js("clearAnts()")
    become(s, "human")


# ---------------------------------------------------------------- part 4: where centipedes turn up
CAVE = (40, 70, -15, 15)      # x0, x1, z0, z1 of a block of stone with a cave in it (the test player stands in the middle)


def in_cave(p):
    x0, x1, z0, z1 = CAVE
    return x0 + 2 <= p["x"] <= x1 - 1 and z0 + 2 <= p["z"] <= z1 - 1 and p["y"] == FLOOR


def part4(s):
    mode(s, "creative")
    become(s, "human")
    stand(s, 0, 0)
    clear(s, "centipede")
    s.cmd("difficulty normal")
    s.cmd("gamerule doMobSpawning true")
    s.cmd("time set 6000")
    B = centi_info(s)["B"]
    seen0 = centi_info(s)["seen"]

    # on the surface: nothing
    res = now(s, "centipedes")
    check('"now" on the open surface: no centipede (there is no cave)', "made=0" in res and ("not_underground" in res or "no_cave_floor" in res) and not mobs(s, "centipede"), res)

    # a cave: a slab of stone 9 thick with a hollow 3 high in it
    x0, x1, z0, z1 = CAVE
    s.cmd(f"tickingarea add {x0} 0 {z0} {x1} 0 {z1} cave")
    s.wait(3)
    s.cmd(f"fill {x0} {FLOOR - 1} {z0} {x1} {FLOOR + 8} {z1} stone")
    s.cmd(f"fill {x0 + 2} {FLOOR} {z0 + 2} {x1 - 2} {FLOOR + 2} {z1 - 2} air")
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
    stand(s, cx, cz)
    s.wait(2)
    me = centi_info(s)
    check("(test setup: the test player is in a dark cave, 8 blocks under the top)", me["roof"] == 8 and me["light"] == 0, f"roof {me['roof']} light {me['light']}")
    spots, bad = [], []
    for _ in range(5):
        res = now(s, "centipedes")
        log = centi_info(s)["log"]
        b = mobs(s, "centipede")
        if "made=1" not in res or "where=cave" not in res or len(b) != 1:
            bad.append((res, b))
        else:
            spots.append(log[-1])
        clear(s, "centipede")
    far = [round(flat((p["x"], p["z"]), (cx + 0.5, cz + 0.5)), 1) for p in spots]
    check('in a cave "now" puts one centipede on the cave floor', len(spots) == 5 and not bad and all(in_cave(p) and p["where"] == "cave" and p["light"] == 0 for p in spots),
          f"bad {bad} spots {[(p['x'], p['y'], p['z']) for p in spots]}")
    check(f"...{B['MIN']}-{B['MAX']} blocks from you", far and all(B["MIN"] <= d <= B["MAX"] + 0.8 for d in far), far)
    check("a centipede that turns up near you comes with the one-time hint" + (" (this player had it already)" if seen0 else ""), centi_info(s)["seen"] is True, f"{seen0} -> {centi_info(s)['seen']}")

    # the cap
    now(s, "centipedes")
    res = now(s, "centipedes")
    check(f"never more than {B['CAP']} centipede round a player", "enough_already" in res and len(mobs(s, "centipede")) == B["CAP"], f"{res} {len(mobs(s, 'centipede'))}")
    clear(s, "centipede")

    # by themselves: in the dark cave yes, and never more than the cap
    dbg(s, "centiset EVERY 2")
    dbg(s, "centiset CHANCE 1")
    s.cmd("scriptevent ants:centipedes on Tester")
    b = until(s, 10, lambda: mobs(s, "centipede"), 0.5)
    check("in a dark cave centipedes turn up by themselves", b and centi_info(s)["log"][-1]["where"] == "cave", b)
    most = 0
    for _ in range(8):
        most = max(most, len(mobs(s, "centipede")))
        s.wait(1)
    check(f"...but never more than {B['CAP']}", 1 <= most <= B["CAP"], most)
    s.cmd("scriptevent ants:centipedes off Tester")
    clear(s, "centipede")

    # light keeps them away: lamps in the cave roof
    s.cmd(f"fill {x0 + 2} {FLOOR + 3} {z0 + 2} {x1 - 2} {FLOOR + 3} {z1 - 2} glowstone")
    s.wait(2)
    s.cmd("scriptevent ants:centipedes on Tester")
    s.wait(7)
    me = centi_info(s)
    check("in a LIT cave none turn up by themselves (torches keep centipedes away)", not mobs(s, "centipede") and me["light"] > B["DARK"], f"{mobs(s, 'centipede')} light {me['light']}")
    res = now(s, "centipedes")
    check('...("now" still brings one: it does not mind the light)', "made=1" in res, res)
    s.cmd("scriptevent ants:centipedes off Tester")
    clear(s, "centipede")
    s.cmd(f"fill {x0 + 2} {FLOOR + 3} {z0 + 2} {x1 - 2} {FLOOR + 3} {z1 - 2} stone")
    s.wait(2)

    # you must be underground yourself
    stand(s, x0 - 6, cz)
    s.cmd("scriptevent ants:centipedes on Tester")
    s.wait(7)
    check("standing outside on the surface next to the cave: none turn up by themselves", not mobs(s, "centipede") and centi_info(s)["roof"] < 2, mobs(s, "centipede"))
    s.cmd("scriptevent ants:centipedes off Tester")
    stand(s, cx, cz)

    # Peaceful: none come, and the ones that are there go away
    s.js(f"summon('{CENTI}', {cx + 8}.5, {FLOOR}, {cz}.5)")
    s.cmd("scriptevent ants:centipedes on Tester")
    s.cmd("difficulty peaceful")
    s.wait(1)
    res = now(s, "centipedes")
    check("no centipedes on Peaceful", "peaceful" in res and "made=0" in res, res)
    gone = until(s, 8, lambda: not mobs(s, "centipede"), 1)
    check("...and on Peaceful the centipedes round you go away", gone, mobs(s, "centipede"))
    s.cmd("gamerule doMobSpawning false")
    s.cmd("difficulty normal")
    s.wait(7)
    check("with mob spawning switched off no centipede turns up by itself", not mobs(s, "centipede"), mobs(s, "centipede"))
    s.cmd("gamerule doMobSpawning true")
    b = until(s, 10, lambda: mobs(s, "centipede"), 0.5)
    check("...with it on they do", b, b)
    s.cmd("scriptevent ants:centipedes off Tester")
    clear(s, "centipede")
    s.wait(7)
    check('"centipedes off" stops them', not mobs(s, "centipede") and centi_info(s)["on"] is False, mobs(s, "centipede"))
    s.cmd("gamerule doMobSpawning false")

    # ---- in your own nest: the rubbish room
    stand(s, 0, 0)
    hx, hy, hz = s.hill()
    d = s.colony("Queenie", "weaver", (hx, hy, hz))
    s.cmd("scriptevent ants:raid off Queenie")
    for feature in ("beetles", "bedbugs", "wild", "roaches", "centipedes"):
        s.cmd(f"scriptevent ants:{feature} off Queenie")
    s.js("P.Queenie.runCommand('gamemode creative @s')")
    nest = d["colony"]["nest"] if isinstance(d.get("colony"), dict) and "nest" in d["colony"] else None
    c = {"x": hx, "y": hy - 7, "z": hz + 11}                # the middle of the queen's room (see ant_bds.colony)
    queen = s.js("v3(queen().location)")
    check("(test setup: a colony; the queen sits in the middle of her room)", abs(queen[0] - c["x"] - 0.5) < 1 and abs(queen[2] - c["z"] - 0.5) < 1 and abs(queen[1] - c["y"]) < 1.1,
          f"queen {queen} expected {c} nest {str(nest)[:80]}")
    c["y"] = round(queen[1])
    s.js(f"P.Queenie.teleport({{x: {c['x'] + 0.5}, y: {c['y']}, z: {c['z'] + 1.5}}})")
    s.wait(1.5)
    qhp = s.js("hp(queen())")
    res = now(s, "centipedes", "nest", "Queenie")
    b = mobs(s, "centipede")
    log = centi_info(s, "Queenie")["log"]
    spot = log[-1] if log else {}
    # F = towards the stairs = -z here (the player dug towards +z), so the rubbish room (F -6..-4) is at z + 4..6
    dx, dz = (spot.get("x", 0) - c["x"] - 0.5), (spot.get("z", 0) - c["z"] - 0.5)
    check('"now nest" puts one centipede in the RUBBISH ROOM at the back of your nest', "made=1" in res and "where=nest" in res and len(b) == 1 and spot.get("where") == "nest"
          and abs(dx) <= 1 and 4 <= abs(dz) <= 6 and spot["y"] == c["y"], f"{res} {log[-1:]} from the queen: {dx}, {dz}")
    check("...never in the queen's room (5 x 5 round her)", not (abs(dx) <= 2.5 and abs(dz) <= 2.5), (dx, dz))
    s.wait(0.5)
    young = s.js(f"[hp(E('{b[0][0]}')), r3(E('{b[0][0]}').getComponent('minecraft:scale').value)]") if b else None
    check(f"...and it is a YOUNG one: {C.YOUNG_HEALTH} health instead of {C.HEALTH}, and smaller", young == [C.YOUNG_HEALTH, C.YOUNG_SIZE], young)
    fought = until(s, 40, lambda: s.js(f"S.chits.filter((h) => h[1] === '{CENTI}' && h[3] === 'ants:ant').length"), 1)
    check("your worker ants go for it", fought, fought)
    res = now(s, "centipedes", "nest", "Queenie")
    check("never a second one while one is about", "made=0" in res and ("enough_already" in res), res)
    won = until(s, 120, lambda: not mobs(s, "centipede"), 2)
    workers = s.js("ow.getEntities({ type: 'ants:ant', tags: ['ants_colony'] }).map((e) => hp(e))")
    left = mobs(s, "centipede")
    check("the three workers of a brand-new colony hurt or beat it without your help and lose one of them at most (it only comes to bigger colonies anyway)",
          (won or (left and left[0][4] < C.YOUNG_HEALTH)) and len(workers) >= 2, f"beaten {bool(won)} (health left {left and left[0][4]}); workers left (health): {workers}")
    clear(s, "centipede")
    check("the queen is never hurt by it", s.js("hp(queen())") == qhp, f"{qhp} -> {s.js('hp(queen())')}")

    # by itself: rare, only at home, only with enough ants, and it can be switched off
    dbg(s, "centiset NEST 1")
    dbg(s, "centiset NEST_REST 0")
    dbg(s, "centiset CHANCE 0")
    s.cmd("gamerule doMobSpawning true")
    s.cmd("scriptevent ants:centipedes nest off Queenie")
    s.cmd("scriptevent ants:centipedes on Queenie")
    s.wait(7)
    check('"centipedes nest off": none comes into the nest by itself', not mobs(s, "centipede") and centi_info(s, "Queenie")["nest"] is False, mobs(s, "centipede"))
    s.cmd("scriptevent ants:centipedes nest on Queenie")
    s.wait(5)
    why = centi_info(s, "Queenie")["why"]
    check(f"a colony with fewer than {B['NEST_ANTS']} workers is left alone (a brand-new one has 3)", not mobs(s, "centipede") and why and "colony_too_small" in why, f"{mobs(s, 'centipede')} {why}")
    dbg(s, "centiset NEST_ANTS 0")
    b = until(s, 10, lambda: mobs(s, "centipede"), 0.5)
    log = centi_info(s, "Queenie")["log"]
    check("with NEST 1 one crawls into the rubbish room by itself while you are at home", b and log[-1]["where"] == "nest", f"{b} {log[-1:]}")
    s.cmd("scriptevent ants:centipedes off Queenie")
    clear(s, "centipede")
    dbg(s, "centiset NEST 0")
    dbg(s, "centiset CHANCE 1")
    s.cmd("scriptevent ants:centipedes on Queenie")
    s.wait(7)
    why = centi_info(s, "Queenie")["why"]
    check("the cave rule never puts one in your nest (its floor is not a cave floor, and it is too near the queen)", not mobs(s, "centipede") and why and "chance" not in why,
          f"{mobs(s, 'centipede')} {why}")
    s.cmd("scriptevent ants:centipedes off Queenie")
    s.cmd("gamerule doMobSpawning false")
    # away from home
    s.js(f"P.Queenie.teleport({{x: {hx + 0.5}, y: {hy + 1}, z: {hz - 30.5}}})")
    s.wait(1)
    res = now(s, "centipedes", "nest", "Queenie")
    check('away from home "now nest" says so', "made=0" in res and "not_at_home" in res, res)
    # a roach never turns up next to your nest either
    s.js(f"lay('ants:hamburger', {hx}.5, {hy + 1}, {hz + 7}.5, 4)")
    s.js(f"P.Queenie.teleport({{x: {hx + 0.5}, y: {hy + 1}, z: {hz - 2.5}}})")
    s.wait(1)
    res = [now(s, "roaches", "", "Queenie") for _ in range(3)]
    check("food lying over your nest: no roach comes for it (they keep away from your nest)", all("made=0" in r for r in res) and any("near_nest" in r for r in res), res)
    s.js("clearItems()")
    for key in ("EVERY", "CHANCE", "NEST", "NEST_REST", "NEST_ANTS"):
        dbg(s, f"centiset {key} {B[key]}")
    check("(the test put the numbers back)", centi_info(s)["B"] == B, centi_info(s)["B"])
    clear(s, "centipede")
    clear(s)


with AntServer(SERVER, port=PORT) as s:
    s.cmd("tickingarea add -40 0 -40 40 0 40 crawlers")
    s.cmd("gamerule doDaylightCycle false")
    s.cmd("gamerule doMobSpawning false")     # (the flat world breeds slimes; parts 2 and 4 switch it on where it matters)
    s.cmd("difficulty normal")
    s.wait(3)
    s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5, 'Creative')")
    s.wait(2)
    check("in a test world roaches and centipedes start switched off (the test pack does it, so they stay out of the other tests)",
          roach_info(s)["on"] is False and centi_info(s)["on"] is False)
    for feature in ("beetles", "bedbugs", "wild"):
        s.cmd(f"scriptevent ants:{feature} off Tester")
    s.cmd("scriptevent ants:raid off Tester")
    for n in [1, 2, 3, 4]:
        if n in PARTS:
            print(f"---- part {n}", flush=True)
            try:
                {1: part1, 2: part2, 3: part3, 4: part4}[n](s)
            except Exception as e:
                check(f"part {n} ran to the end", False, repr(e))
    others = [d for d in s.js("S.deaths.filter((d) => d.type === 'minecraft:player')") if d["by"] not in (ROACH, CENTI)]
    check("nothing but roaches and centipedes ever beat the test player (no stray monsters in the test)", not others, others)
    print("   other monsters in the world at the end:", s.js("[...new Set(ow.getEntities({ families: ['monster'] }).map((e) => e.typeId))]"), flush=True)
    errors = s.ant_errors()
    check("no script or content errors", not errors, errors[:8])

passed = sum(ok for _, ok in results)
print(f"\n{passed}/{len(results)} passed")
for name, ok in results:
    if not ok:
        print("  FAILED:", name)
sys.exit(0 if passed == len(results) else 1)
