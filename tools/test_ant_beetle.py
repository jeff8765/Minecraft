"""Ant Colony tests: the Beetle (tools/ants/beetles_gen.py + scripts/beetles.js).

A throw-away flat world, the Beta APIs experiment and GameTest simulated players.

Usage: python tools/test_ant_beetle.py [server-folder] [port] [parts]
    parts: any of 1 2 3 (default: all)
      1  the beetle itself: its numbers, it chases and butts a player, the HORN TOSS (up and away, Slow Falling,
         no fall damage, the strength can be tuned), how slow it is next to an ant
      2  ants against it: colony ants attack it, get tossed, take only part of the damage and win three to one;
         beating one pays Ant Points; the Beetle Horn it sometimes drops, and what the horn does
      3  where beetles turn up: "now", next to logs, never under a roof, the caps, Peaceful, mob spawning off,
         the on/off switch, by themselves, not next to your nest, the one-time hint
A full run takes about 6 minutes. Run tools/make_ants.py first.

Things a server test cannot see (check these in the real game): what the beetle looks like, its walk and the
horn-toss move, the sounds and sparkles, the Beetle Horn's picture, what the hint looks like in chat, and how a
toss FEELS for a real player (the test player never steers while it is in the air).

Things learned the hard way:
  - how fast a mob walks is not its "movement" number times anything simple: 0.1 = 0.5 blocks a second,
    0.15 = 1.0, 0.2 = 1.6, 0.25 = 2.7, 0.3 = 3.6 (a player with 0.1 walks 4.3). Measure, don't guess.
  - Slow Falling does not change how high a toss goes, only how long the way down takes
  - a simulated player never walks back after a toss, so a beetle butts it again every 3 seconds: look at a
    toss for less than BITE_EVERY seconds or the next one is in the numbers too
  - a test player that is beaten stays in the world with 0 health and is hit again: keep it healthy
  - the test server plays on Easy unless told otherwise (a player then takes less from a mob): the test sets Normal
  - keep mob spawning OFF while a test player stands about in Survival: the flat test world breeds slimes
    (three within 8 seconds of the start) and one beat the standing test player in about a minute
    (5 hits of 4), after which no beetle butts it any more
  - a beetle now and then (1 look in 20 on open ground, every 20 seconds, for every player) is enough to upset
    OTHER test suites, so the test pack's spawn() switches beetles off in every test world
  - the debug dump shows only the last six tosses, so count tosses by the tick of the newest one, not by the length
  - a beetle strolls off: ask the script's own list (dump: beetles.log) where one turned up, not the beetle a second later
"""
import json
import math
import sys
import time

from ant_bds import AntServer, FLOOR, ADDON
from ants import beetles_gen as G

args = sys.argv[1:]
SERVER = args[0] if args else "server_animals"
PORT = int(args[1]) if len(args) > 1 else 19390
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 3] or [1, 2, 3]
BP, RP = ADDON / "behavior_pack", ADDON / "resource_pack"
WATCH = int(G.BITE_EVERY * 20) - 8        # ticks a toss is watched: less than the time to the next butt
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


def info(s, player="Tester"):
    return s.dump(player)["beetles"]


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


def beetles(s):
    return s.js("beetles()")


def clear(s):
    s.js("gone('ants:beetle')")
    s.wait(0.3)


def now(s, player="Tester"):
    for line in s.script("ants:beetles", f"now {player}", timeout=10):
        if line.startswith("BEETLES"):
            return line[len("BEETLES"):].strip()
    return "?"


def flat(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def toss_once(s, ticks=WATCH, far=4):
    """A fresh beetle `far` blocks from the (survival) Tester at 0, 0 butts it once. -> what tossed() saw, then the beetle is gone."""
    stand(s, 0, 0)
    mode(s, "survival")
    heal(s)
    s.js(f"summon('ants:beetle', 0.5, {FLOOR}, {far}.5)")
    r = s.js(f"tossed(P.Tester, 300, {ticks})", timeout=40)
    clear(s)
    return r


# ---------------------------------------------------------------- part 1: the beetle itself
def part1(s):
    # the files
    ent = json.loads((BP / "entities/beetle.json").read_text())["minecraft:entity"]
    c = ent["components"]
    box = c["minecraft:behavior.melee_box_attack"]
    check("beetle.json has the numbers from the table (health, butt, time between butts, speed, heavy)",
          c["minecraft:health"] == {"value": G.HEALTH, "max": G.HEALTH} and c["minecraft:attack"]["damage"] == G.BITE
          and box["cooldown_time"] == G.BITE_EVERY and c["minecraft:movement"]["value"] == G.SPEED
          and c["minecraft:knockback_resistance"]["value"] == G.HEAVY,
          f"health {c['minecraft:health']} attack {c['minecraft:attack']} box {box}")
    check("its families are beetle, monster, arthropod, mob", c["minecraft:type_family"]["family"] == ["beetle", "monster", "arthropod", "mob"])
    check("it wanders off when nobody is near (despawn 32-64 blocks)",
          c["minecraft:despawn"]["despawn_from_distance"] == {"min_distance": 32, "max_distance": 64})
    geo = json.loads((RP / "models/entity/beetle.geo.json").read_text())["minecraft:geometry"][0]
    names = [b["name"] for b in geo["bones"]]
    check("the model has six legs, a big horn in three parts and a little horn",
          sum(n.startswith("leg_") for n in names) == 6 and {"horn", "horn_mid", "horn_fork", "horn_top", "head", "front"} <= set(names), names)
    moves = json.loads((RP / "animations/ants_beetle.animation.json").read_text())["animations"]
    check("it has walk, idle and horn-toss moves", {"animation.ants.beetle.walk", "animation.ants.beetle.idle", G.TOSS_MOVE} <= set(moves), list(moves))
    client = json.loads((RP / "entity/beetle.entity.json").read_text())["minecraft:client_entity"]["description"]
    lang = (RP / "texts/en_US.lang").read_text(encoding="utf-8")
    check("it has a spawn egg, a skin and names", "spawn_egg" in client and (RP / "textures/ants/beetle.png").exists()
          and "entity.ants:beetle.name=Beetle" in lang and "item.spawn_egg.entity.ants:beetle.name=Beetle Spawn Egg" in lang)

    # the living thing
    mode(s, "creative")
    bid = s.js(f"summon('ants:beetle', 20.5, {FLOOR}, 20.5)")
    s.wait(1)
    hp = s.js(f"hp(E('{bid}'))")
    fam = s.js(f"['beetle','monster','arthropod','mob'].map((f) => E('{bid}').matches({{ families: [f] }}))")
    speed = s.js(f"E('{bid}').getComponent('minecraft:movement').defaultValue")
    check("a beetle can be summoned with its health, families and speed", hp == G.HEALTH and all(fam) and abs(speed - G.SPEED) < 1e-6,
          f"hp {hp} families {fam} speed {speed}")
    clear(s)

    # a player in Creative is left alone
    stand(s, 0, 0)
    s.js("S.bhits.length = 0")
    s.js(f"summon('ants:beetle', 0.5, {FLOOR}, 3.5)")
    s.wait(5)
    check("a player in Creative is left alone", not s.js("S.bhits.length"), s.js("S.bhits"))
    clear(s)

    # it chases and butts a (human) player, and the horn tosses them
    become(s, "human")
    seen0 = info(s)["seen"]
    r = toss_once(s)
    check("a beetle walks up to a player in Survival and butts them", r, r)
    check("the first butt comes with the one-time hint (for a player who has not met a beetle yet)", seen0 is False and info(s)["seen"] is True, f"{seen0} -> {info(s)['seen']}")
    if not r:
        return
    check(f"...for {G.BITE} damage", r["hp0"] - r["hp1"] == G.BITE and r["hits"] == 1, r)
    check("the HORN TOSS: the player flies up (more than 1.5 blocks) and away from the beetle (more than 3)",
          r["up"] > 1.5 and r["away"] > 3, f"up {r['up']} away {r['away']}")
    check("...with Slow Falling for the way down", r["float"], r)
    tosses = info(s)["tosses"]
    check("...and the script's own list of tosses has it", tosses and tosses[-1]["by"] == "ants:beetle" and tosses[-1]["victim"] == "minecraft:player", tosses[-2:])
    s.wait(2.5)
    g = s.js("[P.Tester.isOnGround, hp(P.Tester), !!P.Tester.getEffect('slow_falling')]")
    check("the landing does not hurt (a human player, who has no ant's light feet)", g[0] and g[1] >= r["hp1"], f"on the ground {g[0]}, health {g[1]} (was {r['hp1']} after the butt)")
    check("...and the Slow Falling is over as soon as they are down", g[2] is False, g)
    first = r

    # the strength is a number you can change
    dbg(s, "beetleset UP 0.25")
    dbg(s, "beetleset BACK 0.3")
    r = toss_once(s)
    check("the toss strength can be tuned (UP 0.25, BACK 0.3: a much smaller hop)",
          r and r["up"] < first["up"] * 0.6 and r["away"] < first["away"] * 0.6, f"{r and (r['up'], r['away'])} was {(first['up'], first['away'])}")
    dbg(s, "beetleset UP 1")
    r = toss_once(s)
    check("...and turned up (UP 1: more than twice as high)", r and r["up"] > first["up"] * 2, f"{r and r['up']} was {first['up']}")
    s.wait(4.5)
    g = s.js("[P.Tester.isOnGround, hp(P.Tester), !!P.Tester.getEffect('slow_falling')]")
    check("...and even that landing does not hurt", r and g[0] and g[1] >= r["hp1"] and not g[2], f"on the ground {g[0]}, health {g[1]} (was {r and r['hp1']}), still floating {g[2]}")
    t = info(s)["T"]
    dbg(s, f"beetleset UP {first_T['UP']}")
    dbg(s, f"beetleset BACK {first_T['BACK']}")
    check("(the test put the numbers back)", info(s)["T"] == first_T and t["UP"] == 1, info(s)["T"])

    # butt after butt: never quicker than BITE_EVERY, and a player who just stands there is still alive after two
    stand(s, 0, 0)
    mode(s, "survival")
    heal(s)
    s.js("S.bhits.length = 0")
    s.js(f"summon('ants:beetle', 0.5, {FLOOR}, 3.5)")
    hits = until(s, 25, lambda: (lambda h: h if len(h) >= 3 else None)(s.js("S.bhits.map((h) => h[0])")), 0.5)
    clear(s)
    gaps = [b - a for a, b in zip(hits, hits[1:])] if hits else []
    check(f"it butts again and again, never quicker than every {G.BITE_EVERY:g} seconds", gaps and min(gaps) >= G.BITE_EVERY * 20 - 3, f"ticks between butts {gaps}")
    g = s.js("[P.Tester.isValid, hp(P.Tester)]")
    check("after three tosses in a row a human player is still there and alive", g[0] and 0 < g[1] <= 20, g)
    mode(s, "creative")

    # as an ant (a shrunk player): the same
    for kind in ("weaver", "ghost"):
        become(s, kind)
        r = toss_once(s)
        check(f"a {kind} ant player is butted and tossed just the same", r and r["up"] > 1.5 and r["away"] > 3 and r["hits"] == 1,
              r and f"up {r['up']} away {r['away']} damage {r['hp0'] - r['hp1']}")
        mode(s, "creative")

    # slow: the slowest ant walks away from it
    become(s, "honeypot")
    stand(s, 0, -30)
    s.js("P.Tester.setRotation({x: 0, y: 0})")
    s.js("P.Tester.moveRelative(0, 1, 1)")
    s.wait(1)
    walk = s.js("pace(P.Tester, 40)")
    s.js("P.Tester.stopMoving()")
    stand(s, 0, 0)
    mode(s, "survival")
    heal(s)
    bid = s.js(f"summon('ants:beetle', 0.5, {FLOOR}, 7.5)")
    s.wait(1.0)
    chase = s.js(f"pace(E('{bid}'), 20)")
    clear(s)
    mode(s, "creative")
    check("it is slow: it chases at less than 0.8 of the walking speed of the slowest ant (a honeypot ant)",
          1.0 < chase < walk * 0.8, f"beetle {chase} blocks a second, honeypot ant {walk}")
    become(s, "human")


# ---------------------------------------------------------------- part 2: ants against it
def ants_alive(s):
    return s.js("ow.getEntities({ type: 'ants:ant' }).map((e) => hp(e))")


def part2(s):
    mode(s, "creative")
    become(s, "weaver")
    stand(s, 0, 0)
    clear(s)
    s.js("clearAnts()")
    s.js("S.bhits.length = 0")
    before = s.dump()["points"]["points"]
    s.js(f"summon('ants:beetle', 20.5, {FLOOR}, 20.5)")
    for i in range(3):
        s.js(f"colonyAnt({18 + i}.5, {FLOOR}, 17.5, 'weaver', P.Tester, 'a{i}')")
    t0 = time.time()
    bit = until(s, 25, lambda: s.js("S.bhits.filter((h) => h[1] === 'ants:beetle' && h[3] === 'ants:ant').length"), 1)
    check("colony ants attack a beetle by themselves (it is a monster)", bit, f"after {time.time() - t0:.0f}s")
    butted = until(s, 30, lambda: s.js("S.bhits.filter((h) => h[1] === 'ants:ant' && h[3] === 'ants:beetle').map((h) => h[2])"), 1)
    check(f"the beetle butts them back, and a worker ant takes only {G.ANTS_TAKE:g} of the damage ({G.BITE * G.ANTS_TAKE:g})",
          butted and all(abs(d - G.BITE * G.ANTS_TAKE) < 0.01 for d in butted), butted)
    tossed = until(s, 10, lambda: [t for t in info(s)["tosses"] if t["victim"] == "ants:ant"], 1)
    check("...and tosses them too", tossed, info(s)["tosses"][-2:])
    won = until(s, 100, lambda: not beetles(s), 2)
    left = ants_alive(s)
    check("three weaver worker ants beat a beetle", won and left, f"after {time.time() - t0:.0f}s; ants left (health): {left}")
    check("...without losing more than one of them", len(left) >= 2, left)
    s.wait(1.5)
    after = s.dump()["points"]["points"]
    check("...and that pays Ant Points (your ants win a fight)", after > before, f"{before} -> {after}")
    s.js("clearAnts()")

    # an ant player who stands its ground and bites back wins, and is paid for a monster
    stand(s, 0, 0)
    mode(s, "survival")
    heal(s)
    before = s.dump()["points"]
    s.js(f"summon('ants:beetle', 0.5, {FLOOR}, 5.5)")
    d = s.js("duel(P.Tester, S.mob, 10, 2)", timeout=80)
    mode(s, "creative")
    need = math.ceil(G.HEALTH / 3)
    check("a weaver ant player (bites for 3, twice a second) beats a beetle", d["won"] and d["hp"] > 0, d)
    check(f"...it takes {need} bites or more: a hard shell", d["bites"] >= need, d["bites"])
    s.wait(1.5)
    after = s.dump()["points"]
    check("beating a beetle as an ant pays Ant Points (beat a monster)", after["points"] >= before["points"] + 4 and "win" in after["firsts"],
          f"{before['points']} -> {after['points']} {after['firsts']}")
    clear(s)

    # what it leaves behind: its horn, sometimes
    table = json.loads((BP / G.LOOT).read_text())["pools"][0]["entries"]
    check("the loot table gives the Beetle Horn with the chance from the table",
          table[0] == {"type": "item", "name": "ants:beetle_horn", "weight": round(G.HORN_DROP * 100)} and table[1]["weight"] == 100 - round(G.HORN_DROP * 100), table)
    s.cmd("kill @e[type=item]")
    n = 16
    for i in range(n):
        s.js(f"summon('ants:beetle', 20.5, {FLOOR}, 20.5)")
        s.js("S.mob.applyDamage(99, { cause: 'entityAttack', damagingEntity: P.Tester })")
    s.wait(2.5)
    horns = s.js(f"ow.getEntities({{ type: 'minecraft:item', location: {{x: 20.5, y: {FLOOR}, z: 20.5}}, maxDistance: 8 }}).map((e) => e.getComponent('minecraft:item').itemStack).filter((i) => i.typeId === 'ants:beetle_horn').length")
    check(f"{n} beaten beetles leave some horns, not none and not {n}", 1 <= horns < n, horns)
    s.cmd("kill @e[type=item]")

    # the Beetle Horn tosses what is in front of you, and does not hurt it
    stand(s, 0, 0)
    pid = s.js(f"summon('minecraft:pig', 0.5, {FLOOR}, 2.5, undefined, 'pig')")
    s.wait(0.5)
    s.js(f"useOn('Tester', '{pid}', 'ants:beetle_horn')")
    rise = s.js(f"moves(['{pid}'], 30)")[0]
    last = info(s)["tosses"][-1:]
    check("using the Beetle Horn tosses the animal in front of you", last and last[0] == {**last[0], "by": "minecraft:player", "victim": "minecraft:pig"} and rise[0] > 0.5 and rise[1] > 1,
          f"{last} rose {rise[0]} moved {rise[1]}")
    check("...without hurting it", s.js(f"hp(E('{pid}'))") == 10, s.js(f"hp(E('{pid}'))"))
    cool = s.js("P.Tester.getItemCooldown('ants_beetle_horn')")
    s.js(f"useOn('Tester', '{pid}', 'ants:beetle_horn')")
    s.wait(0.5)
    again = info(s)["tosses"][-1:]
    check(f"...and then it has to rest ({G.HORN_COOLDOWN} seconds): using it again at once does nothing", cool > 0 and again == last, f"cooldown {cool} ticks left; last toss {again}")
    s.js(f"E('{pid}').remove()")
    # never your own ants
    aid = s.js(f"colonyAnt(0.5, {FLOOR}, 2.5, 'weaver', P.Tester, 'friend')")
    s.wait(G.HORN_COOLDOWN + 0.5)
    s.js(f"useOn('Tester', '{aid}', 'ants:beetle_horn')")
    s.wait(0.5)
    check("the Beetle Horn never tosses your own ants (and does not need a rest after trying)",
          info(s)["tosses"][-1:] == last and s.js("P.Tester.getItemCooldown('ants_beetle_horn')") == 0, info(s)["tosses"][-1:])
    s.js("clearAnts()")
    s.js("hold('Tester')")
    become(s, "human")


# ---------------------------------------------------------------- part 3: where beetles turn up
TREE = (14, 0)          # a little tree east of the test player (who stands at 0, 0)


def near_tree(b):
    return max(abs(b[1] - (TREE[0] + 0.5)), abs(b[3] - (TREE[1] + 0.5)))


def part3(s):
    mode(s, "creative")
    become(s, "human")
    stand(s, 0, 0)
    clear(s)
    s.cmd("difficulty normal")
    s.cmd("gamerule doMobSpawning true")
    B = info(s)["B"]

    # "now" on open ground
    res = now(s)
    b = beetles(s)
    far = b and flat((b[0][1], b[0][3]), (0.5, 0.5))
    log = info(s)["log"]
    check('"now" puts one beetle on the ground, 10-20 blocks from you', "made=1" in res and len(b) == 1 and b[0][2] == FLOOR
          and B["MIN"] <= far <= B["MAX"] + 0.8 and s.js(f"blk({math.floor(b[0][1])}, {FLOOR - 1}, {math.floor(b[0][3])})") == "minecraft:grass_block",
          f"{res} {b} distance {far}")
    check("...and the script noted it (no logs about here)", log and log[-1]["wood"] is False and abs(log[-1]["x"] - b[0][1]) < 0.01, log[-1:])

    # the caps
    now(s)
    res = now(s)
    check(f"never more than {B['CAP']} beetles round a player", "enough_already" in res and len(beetles(s)) == B["CAP"], f"{res} {len(beetles(s))}")
    clear(s)

    # by themselves: beetles like wood, so on open ground the chance is much smaller (here: none at all, then certain)
    dbg(s, "beetleset EVERY 2")
    dbg(s, "beetleset CHANCE 1")
    dbg(s, "beetleset OPEN 0")
    s.cmd("scriptevent ants:beetles on Tester")
    s.wait(7)
    check("with no logs about and OPEN 0 no beetle turns up by itself", not beetles(s) and info(s)["logs"] == 0, beetles(s))
    dbg(s, "beetleset OPEN 1")
    b = until(s, 10, lambda: beetles(s), 1)
    check("...with OPEN 1 one does", b, b)
    s.cmd("scriptevent ants:beetles off Tester")
    dbg(s, f"beetleset OPEN {B['OPEN']}")
    clear(s)

    # a tree: beetles turn up next to it, also under its leaves, never inside the trunk
    x, z = TREE
    s.cmd(f"fill {x} {FLOOR} {z} {x} {FLOOR + 3} {z} oak_log")
    s.cmd(f"fill {x - 2} {FLOOR + 3} {z - 2} {x + 2} {FLOOR + 4} {z + 2} oak_leaves [\"persistent_bit\"=true] keep")
    s.wait(1)
    check("(test setup: a tree with 4 logs and leaves)", info(s)["logs"] == 4 and s.js(f"blk({x + 1}, {FLOOR + 4}, {z + 1})") == "minecraft:oak_leaves", info(s)["logs"])
    spots, bad = [], []
    for _ in range(8):
        res = now(s)
        b = beetles(s)
        if len(b) != 1 or "made=1" not in res:
            bad.append((res, b))
        else:
            spots.append(b[0])
            if near_tree(b[0]) > B["BY_LOG"] or near_tree(b[0]) < 0.5 or b[0][2] != FLOOR or flat((b[0][1], b[0][3]), (0.5, 0.5)) < B["MIN"]:
                bad.append(b[0])
        clear(s)
    under = [b for b in spots if near_tree(b) <= 2]
    check(f"with a tree about, every beetle turns up within {B['BY_LOG']} blocks of its logs, on the ground", len(spots) == 8 and not bad,
          f"bad {bad} spots {[(b[1], b[3]) for b in spots]}")
    check("...some of them right under its leaves", under, [(b[1], b[3]) for b in spots])
    check("...and the script noted that one came for the wood", info(s)["log"][-1]["wood"] is True, info(s)["log"][-1:])

    # a roof over the tree (a house): nowhere to turn up
    s.cmd(f"fill {x - 4} {FLOOR + 6} {z - 4} {x + 4} {FLOOR + 6} {z + 4} oak_planks")
    s.wait(0.5)
    res = now(s)
    check("under a roof no beetle turns up (they live outside)", "made=0" in res and "no_good_ground" in res and not beetles(s), f"{res} {beetles(s)}")
    s.cmd(f"fill {x - 4} {FLOOR + 6} {z - 4} {x + 4} {FLOOR + 6} {z + 4} air")
    s.wait(0.5)

    # a pond round the tree: nowhere to turn up either
    s.cmd(f"fill {x - 4} {FLOOR - 1} {z - 4} {x + 4} {FLOOR - 1} {z + 4} water")
    s.wait(0.5)
    res = now(s)
    check("in water no beetle turns up", "made=0" in res and "no_good_ground" in res and not beetles(s),
          f"{res} {beetles(s)} (the block at the pond: {s.js(f'blk({x + 2}, {FLOOR - 1}, {z + 2})')})")
    s.cmd(f"fill {x - 4} {FLOOR - 1} {z - 4} {x + 4} {FLOOR - 1} {z + 4} grass_block")
    s.wait(0.5)

    # Peaceful: none come, and the ones that are there go away
    s.js(f"summon('ants:beetle', 8.5, {FLOOR}, 8.5)")
    s.cmd("scriptevent ants:beetles on Tester")
    s.cmd("difficulty peaceful")
    s.wait(1)
    res = now(s)
    check("no beetles on Peaceful", "peaceful" in res and "made=0" in res, res)
    gone = until(s, 8, lambda: not beetles(s), 1)
    check("...and on Peaceful the beetles round you go away", gone, beetles(s))

    # mob spawning off: none by themselves; on: they come, to the tree, and never more than CAP
    s.cmd("gamerule doMobSpawning false")
    s.cmd("difficulty normal")
    s.wait(7)
    check("with mob spawning switched off no beetle turns up by itself", not beetles(s), beetles(s))
    s.cmd("gamerule doMobSpawning true")
    t0 = time.time()
    b = until(s, 10, lambda: beetles(s), 0.5)
    log = info(s)["log"][-1]
    check("with it on (and a tree about) beetles turn up by themselves, by the tree",
          b and log["wood"] is True and max(abs(log["x"] - x - 0.5), abs(log["z"] - z - 0.5)) <= B["BY_LOG"], f"after {time.time() - t0:.0f}s {b} {log}")
    most = 0
    for _ in range(12):
        most = max(most, len(beetles(s)))
        s.wait(1)
    check(f"...but never more than {B['CAP']}", 1 <= most <= B["CAP"], most)

    # the switch
    s.cmd("scriptevent ants:beetles off Tester")
    clear(s)
    s.wait(7)
    check('"beetles off" stops them', not beetles(s) and info(s)["on"] is False, beetles(s))
    s.cmd(f"fill {x - 2} {FLOOR} {z - 2} {x + 2} {FLOOR + 4} {z + 2} air")

    # not next to your nest
    s.js(f"P.Tester.teleport({{x: 0.5, y: {FLOOR}, z: 0.5}})")
    hx, hy, hz = s.hill()
    d = s.colony("Queenie", "weaver", (hx, hy, hz))
    nest = (hx + 0.5, hz + 11.5)
    s.cmd("scriptevent ants:raid off Queenie")
    s.js("P.Queenie.runCommand('gamemode creative @s')")
    s.js(f"P.Queenie.teleport({{x: {nest[0]}, y: {hy + 2}, z: {nest[1]}}})")
    s.wait(1.5)
    dbg(s, "beetleset MAX 16")          # (so every spot tried is nearer to the nest than NEST)
    seen0 = info(s, "Queenie")["seen"]
    res = [now(s, "Queenie") for _ in range(3)]
    check(f"standing over your nest: no beetle (they keep {B['NEST']} blocks away from it)", all("made=0" in r for r in res) and any("near_nest" in r for r in res) and not beetles(s),
          f"{res} colony {str(d.get('colony'))[:80]}")
    dbg(s, "beetleset NEST 4")
    res = [now(s, "Queenie") for _ in range(3)]
    b = beetles(s)
    check("...(with NEST 4 they do come there, so it was the nest that kept them away)", b and all(flat((q[1], q[3]), nest) >= 4 for q in b), f"{res} {b}")
    check("a beetle that turns up near you comes with the one-time hint", seen0 is False and info(s, "Queenie")["seen"] is True, f"{seen0} -> {info(s, 'Queenie')['seen']}")
    dbg(s, f"beetleset NEST {B['NEST']}")
    dbg(s, f"beetleset MAX {B['MAX']}")
    dbg(s, f"beetleset EVERY {B['EVERY']}")
    dbg(s, f"beetleset CHANCE {B['CHANCE']}")
    check("(the test put the numbers back)", info(s)["B"] == B, info(s)["B"])
    clear(s)


first_T = None

with AntServer(SERVER, port=PORT) as s:
    s.cmd("tickingarea add -40 0 -40 40 0 40 beetles")
    s.cmd("gamerule doDaylightCycle false")
    s.cmd("gamerule doMobSpawning false")     # (the flat world breeds slimes; part 3 switches it on where it matters)
    s.cmd("difficulty normal")
    s.wait(3)
    s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5, 'Creative')")
    s.wait(2)
    check("in a test world beetles start switched off (the test pack does it, so they stay out of the other tests)", info(s)["on"] is False)
    for feature in ("beetles", "bedbugs", "wild"):
        s.cmd(f"scriptevent ants:{feature} off Tester")
    s.cmd("scriptevent ants:raid off Tester")
    first_T = info(s)["T"]
    for n in [1, 2, 3]:
        if n in PARTS:
            print(f"---- part {n}", flush=True)
            try:
                {1: part1, 2: part2, 3: part3}[n](s)
            except Exception as e:
                check(f"part {n} ran to the end", False, repr(e))
    others = [d for d in s.js("S.deaths.filter((d) => d.type === 'minecraft:player')") if d["by"] != "ants:beetle"]
    check("nothing but beetles ever beat the test player (no stray monsters in the test)", not others, others)
    print("   other monsters in the world at the end:", s.js("[...new Set(ow.getEntities({ families: ['monster'] }).map((e) => e.typeId))]"), flush=True)
    errors = s.ant_errors()
    check("no script or content errors", not errors, errors[:8])

passed = sum(ok for _, ok in results)
print(f"\n{passed}/{len(results)} passed")
for name, ok in results:
    if not ok:
        print("  FAILED:", name)
sys.exit(0 if passed == len(results) else 1)
