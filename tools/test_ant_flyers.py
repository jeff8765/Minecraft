"""Ant Colony tests: the Bee and the Flies (tools/ants/flyers_gen.py + scripts/bees.js + scripts/flies.js).

A throw-away flat world, the Beta APIs experiment and GameTest simulated players.

Usage: python tools/test_ant_flyers.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 6 (default: all)
      1  the bee itself: its numbers, it flies, it visits flowers, it stays calm until it is hit or crowded, then it
         is angry, calls the bees near it, stings once (damage + a short Poison), rests and is calm again
      2  ants against bees: colony ants leave a calm bee alone and fight an angry one, a sting does them little;
         Ant Points; the honeycomb it sometimes drops
      3  where bees turn up: "now", over flowers and at bee nests, the caps, by day only, Peaceful, mob spawning
         off, the on/off switch, by themselves, not next to your nest, the one-time hint
      4  the fly itself: its numbers, it flies, the swarm pesters a player (bounded, never below 3 hearts), one
         bite swats it, the little prize, colony ants swat flies
      5  where flies turn up: "now", round smelly things (a composter, rotten flesh), swarm sizes, the caps, a
         swarm whose smell is gone flies off, by themselves, Peaceful, mob spawning off, the on/off switch
      6  flies in a nest: they come to a mess, leave when it is mopped up, and nibble the food pile (bounded,
         never below the floor)
A full run takes about 10 minutes. Run tools/make_ants.py first.

Things a server test cannot see (check these in the real game): what the bee and the fly look like, their
see-through wings and the wing blur, the red eyes and the pose of an angry bee, the sting and nibble moves, every
sound (the buzzing is played by script), the hints in chat, and how hard a flying bug is to hit for a real player.

Things learned the hard way:
  - taking a component group away does NOT bring back a family / variant written under "components": the bee was
    left with no family at all after it had calmed down. Being calm is a group of its own now.
  - a damage_sensor filter on the player's own health (actor_health) did not hold a fly's nibble back, so flies
    never hurt a player themselves (damage_sensor, family "fly") and scripts/flies.js does the pestering
  - a hovering mob flies 1 to 2.5 blocks up whatever hover_height says; ants on the ground only get at a bee
    when it dives at one of them (so the "ants fight it" test makes the bee angry with an ANT)
  - a mob farther than 32 blocks from every player may despawn at any moment (the far-away bee of the
    "calls for help" test has to stay within 32 blocks of the test player)
  - an extra "@@=" line from a stray scriptevent puts every later js() answer one step out: never send
    antt:js with s.cmd()
  - an angry bee goes on calling for help as long as it is angry, and the call reaches resting bees too: a bee
    that had stung and rested was called again and stung again (twice in 12 seconds). Now the script decides who
    turns angry (the entity only says "provoked"), and a bee that has stung has had enough for B.ENOUGH seconds
  - the bee is angry a tick or two after the hit (the script has to answer first): wait a moment before looking
  - two bees that sting in the same half second: only the first sting hurts (a player who was just hurt cannot be
    hurt again at once), but both bees have stung and go off to rest
  - keep mob spawning OFF while a test player stands about in Survival (the flat world breeds slimes)
  - a second test player with a nest gets swarms of its own as soon as flies are switched on (its food pile
    smells): count the flies round the place under test, not all the flies in the world
  - a queen lays an egg as soon as the store can pay for it, and a hungry baby helps itself to 2 food, even with
    the colony's clock stopped: a test that counts food sets J.EGG_COST 999 and empties the cradles first
    (12 food became 6, and a store "at the floor" went from 5 to 1)
"""
import json
import math
import sys
import time

from ant_bds import AntServer, FLOOR, ADDON
from ants import flyers_gen as G

args = sys.argv[1:]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19400
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 6] or [1, 2, 3, 4, 5, 6]
BP, RP = ADDON / "behavior_pack", ADDON / "resource_pack"
CALM, ANGRY = [True, False, True, True], [True, True, True, True]
BEE_FAMS = "['big_bee','monster','arthropod','mob']"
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


def dbg(s, text, player="Tester", wait=0.3):
    s.cmd(f"scriptevent ants:debug {text} {player}")
    s.wait(wait)


def info(s, what, player="Tester"):
    return s.dump(player)[what]


def mode(s, m, name="Tester"):
    s.js(f"P.{name}.runCommand('gamemode {m} @s')")
    s.wait(0.3)


def stand(s, x, z, y=FLOOR, name="Tester"):
    s.js(f"P.{name}.teleport({{x: {x + 0.5}, y: {y}, z: {z + 0.5}}})")
    s.wait(0.5)


def heal(s):
    s.js("P.Tester.getComponent('minecraft:health').resetToMaxValue()")
    s.js("setHunger(P.Tester, 10)")       # (no healing by itself: the tests count health)


def become(s, kind):
    s.cmd(f"scriptevent ants:become {kind} Tester")
    s.wait(1.5)


def bees(s):
    return s.js("flyers('ants:bee')")


def flies(s, everywhere=False):
    """The flies round the test player's place (0, 0) - or all of them (a second player's nest gets flies of its own)."""
    return [f for f in s.js("flyers('ants:fly')") if everywhere or math.hypot(f[1], f[3]) < 45]


def clear(s):
    s.js("gone('ants:bee') + gone('ants:fly')")
    s.wait(0.3)


def now(s, what, player="Tester"):
    """/scriptevent ants:bees now  (or flies) -> "made=1 misses={...}" """
    for line in s.script(f"ants:{what}", f"now {player}", timeout=10):
        if line.startswith(what.upper()):
            return line[len(what):].strip()
    return "?"


def made(res):
    try:
        return int(res.split("made=")[1].split()[0])
    except (IndexError, ValueError):
        return -1


def flat(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def poppies(s, spots, y=FLOOR, what="poppy"):
    for x, z in spots:
        s.cmd(f"setblock {x} {y} {z} {what}")
    s.wait(0.5)


def hit(s, bid, by="P.Tester", damage=1):
    s.js(f"E('{bid}').applyDamage({damage}, {{ cause: 'entityAttack', damagingEntity: {by} }})")


def points(s, player="Tester"):
    return s.dump(player)["points"]


# ---------------------------------------------------------------- part 1: the bee itself
FLOWERS = ((22, 20), (21, 23), (19, 21))       # the test bees' flowers; the test player stands at 17, 18


def part1(s):
    # the files
    ent = json.loads((BP / "entities/bee.json").read_text())["minecraft:entity"]
    c, g = ent["components"], ent["component_groups"]
    angry, resting = g["ants:angry"], g["ants:resting"]
    check("bee.json has the numbers from the table (health, sting, speed, size, how long it is angry, how far it calls, its rest)",
          c["minecraft:health"] == {"value": G.BEE_HEALTH, "max": G.BEE_HEALTH} and c["minecraft:attack"]["damage"] == G.BEE_STING
          and c["minecraft:movement"]["value"] == G.BEE_SPEED and c["minecraft:scale"]["value"] == G.BEE_SIZE
          and angry["minecraft:angry"]["duration"] == G.BEE_ANGRY_FOR and angry["minecraft:angry"]["broadcast_range"] == G.BEE_CALLS
          and resting["minecraft:timer"]["time"] == G.BEE_REST,
          f"health {c['minecraft:health']} attack {c['minecraft:attack']} angry {angry['minecraft:angry']}")
    check("a calm bee is no monster, an angry or resting one is (and all of them are arthropods)",
          c["minecraft:type_family"]["family"] == ["big_bee", "arthropod", "mob"] == g["ants:calm"]["minecraft:type_family"]["family"]
          and angry["minecraft:type_family"]["family"] == ["big_bee", "monster", "arthropod", "mob"] == resting["minecraft:type_family"]["family"])
    check("it can fly, stings once and then rests, and wanders off when nobody is near",
          "minecraft:can_fly" in c and "minecraft:navigation.hover" in c and angry["minecraft:behavior.melee_box_attack"]["attack_once"] is True
          and c["minecraft:despawn"]["despawn_from_distance"] == {"min_distance": 32, "max_distance": 64})
    geo = json.loads((RP / "models/entity/bee.geo.json").read_text())["minecraft:geometry"][0]
    names = [b["name"] for b in geo["bones"]]
    check("the model has four wings, a stinger, two feelers and six legs",
          {"wing_r", "wing_l", "wing2_r", "wing2_l", "stinger", "abdomen", "head", "feeler_r", "feeler_l"} <= set(names)
          and sum(n.startswith("leg_") for n in names) == 6, names)
    moves = json.loads((RP / "animations/ants_flyers.animation.json").read_text())["animations"]
    check("it has flying (wing buzz), angry, tired and sting moves",
          {"animation.ants.bee.fly", "animation.ants.bee.angry", "animation.ants.bee.tired", G.STING_MOVE} <= set(moves)
          and "wing_r" in moves["animation.ants.bee.fly"]["bones"], list(moves))
    client = json.loads((RP / "entity/bee.entity.json").read_text())["minecraft:client_entity"]["description"]
    lang = (RP / "texts/en_US.lang").read_text(encoding="utf-8")
    check("it has a spawn egg, two skins (calm and red-eyed), see-through wings and names",
          "spawn_egg" in client and (RP / "textures/ants/bee.png").exists() and (RP / "textures/ants/bee_angry.png").exists()
          and client["materials"]["wings"] == "entity_alphablend"
          and "entity.ants:bee.name=Bee" in lang and "item.spawn_egg.entity.ants:bee.name=Bee Spawn Egg" in lang)
    from PIL import Image
    skin = Image.open(RP / "textures/ants/bee.png").convert("RGBA")
    alphas = {a for *_, a in skin.getdata()}
    check("the skin has see-through pixels (the wings) as well as solid ones", any(0 < a < 255 for a in alphas) and 255 in alphas, sorted(alphas))

    # the living thing
    mode(s, "creative")
    become(s, "human")
    stand(s, 17, 18)
    clear(s)
    bid = s.js(f"summon('ants:bee', 20.5, {FLOOR + 1}, 20.5)")
    s.wait(1.5)
    st = [s.js(f"hp(E('{bid}'))"), s.js(f"fam('{bid}', {BEE_FAMS})"), s.js(f"mood('{bid}')")]
    check("a bee can be summoned: its health, calm, not a monster", st == [G.BEE_HEALTH, CALM, 0], st)
    air = s.js("air('ants:bee', 120)", timeout=30)[0]
    check("it FLIES: never on the ground, on average more than half a block above it", air[3] == 0 and air[2] > 0.5 and air[1] > 1,
          f"lowest {air[0]} highest {air[1]} average {air[2]} blocks up; on the ground {air[3]} of the time")
    poppies(s, FLOWERS)
    seen = []

    def at_flower():
        b = bees(s)[0]
        seen.append((b[1], round(b[2] - FLOOR, 2), b[3]))
        return any(flat((b[1], b[3]), (x + 0.5, z + 0.5)) < 1.6 for x, z in FLOWERS)
    check("with flowers about it visits them (it hangs right over one)", until(s, 25, at_flower, 1), seen[-3:])
    print("   heights at the flowers:", [h for _, h, _ in seen][-6:], flush=True)

    # calm: a player in Survival ten blocks away is left alone
    mode(s, "survival")
    heal(s)
    stand(s, 20, 9)
    s.js("S.fhits.length = 0")
    s.wait(8)
    check("a player in Survival who keeps their distance is left alone: the bee stays calm",
          not s.js("S.fhits.length") and s.js(f"mood('{bid}')") == 0, s.js("S.fhits"))

    # hit it: angry, one sting, a rest, calm again
    stand(s, 17, 18)
    s.js("S.poisoned.length = 0")
    told0 = info(s, "bees")["told"]
    hit(s, bid)
    s.wait(0.4)                  # (the script hears "provoked" and answers "angry": a tick or two)
    fam = s.js(f"fam('{bid}', {BEE_FAMS})")
    m = s.js(f"moods('{bid}', 280)", timeout=40)
    seq = [x[1] for x in m]
    check("hit it and it turns ANGRY (and is a monster now)", seq[0] in (1, 2) and fam == ANGRY, f"moods {m} families {fam}")
    stung = s.js("S.fhits.filter((h) => h[1] === 'minecraft:player' && h[3] === 'ants:bee').map((h) => h[2])")
    check(f"it dives and STINGS: once, for {G.BEE_STING} damage", stung == [G.BEE_STING], stung)
    B = info(s, "bees")["B"]
    fx = s.js("S.poisoned")
    check(f"...with Poison I for {B['POISON']:g} seconds", len(fx) == 1 and fx[0] and fx[0][1] == 0 and B["POISON"] * 20 - 5 <= fx[0][0] <= B["POISON"] * 20, fx)
    t2 = next((t for t, mo in m if mo == 2), None)
    t0 = next((t for t, mo in m if mo == 0 and t2 is not None and t > t2), None)
    check(f"after the sting it RESTS for {G.BEE_REST} seconds and is calm again", t2 is not None and t0 is not None and abs((t0 - t2) - G.BEE_REST * 20) <= 12,
          f"moods {m}")
    after = [s.js(f"hp(E('{bid}'))"), s.js(f"fam('{bid}', {BEE_FAMS})"), s.js(f"E('{bid}').target?.typeId ?? null"), s.js("fxOne('Tester', 'poison')")]
    check("...alive (a sting does not cost it its life), no monster any more, after nobody, and the Poison is over",
          after == [G.BEE_HEALTH - 1, CALM, None, None], after)
    hp = s.js("hp(P.Tester)")
    check(f"the sting and its Poison together took {G.BEE_STING + 1} to {G.BEE_STING + 3} health", 20 - G.BEE_STING - 3 <= hp <= 20 - G.BEE_STING - 1, hp)
    d = info(s, "bees")
    check("the script noted the sting, and the player who hit a bee got the one-time hint",
          d["stings"] and d["stings"][-1]["victim"] == "minecraft:player" and d["stings"][-1]["poison"] == B["POISON"] * 20
          and told0 is False and d["told"] is True, f"{d['stings'][-1:]} told {told0} -> {d['told']}")

    # angry with nobody to sting: it gives up
    mode(s, "creative")
    s.js("S.fhits.length = 0")
    s.js(f"E('{bid}').triggerEvent('ants:angry')")
    t = time.time()
    s.wait(1)
    was = s.js(f"mood('{bid}')")
    calm = until(s, G.BEE_ANGRY_FOR + 8, lambda: s.js(f"mood('{bid}')") == 0, 1)
    took = time.time() - t
    check(f"an angry bee that cannot get at anybody gives up after about {G.BEE_ANGRY_FOR} seconds",
          was == 1 and calm and G.BEE_ANGRY_FOR - 3 <= took <= G.BEE_ANGRY_FOR + 8, f"mood {was}, calm after {took:.0f}s")
    check("...and a player in Creative three blocks away was never stung", not s.js("S.fhits.length"), s.js("S.fhits"))

    # it calls the bees near it
    b2 = s.js(f"summon('ants:bee', 23.5, {FLOOR + 1}, 22.5, undefined, 'b2')")
    poppies(s, ((21, -6),))
    b3 = s.js(f"summon('ants:bee', 20.5, {FLOOR + 1}, -6.5, undefined, 'b3')")
    s.wait(4)
    mode(s, "survival")
    watch = int((G.BEE_REST + 7) * 20)

    def hit_first():
        """Hit the first bee -> (the moods of the three bees while we watch, who stung the player meanwhile)"""
        heal(s)
        s.js("S.fhits.length = 0")
        hit(s, bid)
        m = s.js(f"moodsOf(['{bid}', '{b2}', '{b3}'], {watch})", timeout=40)
        return [[mo for _, mo in one] for one in m], s.js("S.fhits.filter((h) => h[1] === 'minecraft:player').map((h) => h[5])")

    def once(by):
        return by and set(by) <= {bid, b2} and len(by) == len(set(by))
    m, by = hit_first()
    check("hit one of two bees: it turns angry, stings, rests and is calm again", m[0][-1] == 0 and 1 in m[0] and 2 in m[0], m[0])
    # (two stings in the same half second: the second one does not hurt, a player just hurt cannot be hurt again at once)
    check(f"it calls the bees near it (within {G.BEE_CALLS} blocks): the second bee turns angry and stings too, and is calm again",
          1 in m[1] and 2 in m[1] and m[1][-1] == 0, m[1])
    check("...no bee stings the player twice", once(by), f"stung by {by} (the bees: {bid}, {b2})")
    check("...a bee 26 blocks away does not come", m[2] == [0], m[2])
    m, by = hit_first()
    check(f"a bee that has stung has had enough for {B['ENOUGH']} seconds: hit the first bee again and only that one comes back",
          by == [bid] and 2 in m[0] and m[1] == [0], f"stung by {by}; moods {m}")
    dbg(s, "beeset ENOUGH 0")
    m, by = hit_first()
    check("(with ENOUGH 0 the second bee comes every time)", 1 in m[1] and 2 in m[1] and once(by), f"stung by {by}; moods {m}")
    dbg(s, f"beeset ENOUGH {B['ENOUGH']}")
    check("...and the player is still alive", s.js("hp(P.Tester)") > 0 and not s.js("S.deaths.filter((d) => d.type === 'minecraft:player').length"), s.js("hp(P.Tester)"))
    clear(s)

    # crowding (a fresh bee: one that has just stung has had enough of everything)
    bid = s.js(f"summon('ants:bee', 20.5, {FLOOR + 1}, 20.5)")
    s.wait(4)
    heal(s)
    s.js("S.fhits.length = 0")
    s.js("P.Tester.isSneaking = true")
    m = s.js(f"crowd('Tester', '{bid}', {FLOOR}, {int((B['PATIENCE'] + 3) * 20)})", timeout=40)
    s.js("P.Tester.isSneaking = false")
    check(f"creeping (sneaking) right next to a bee for {B['PATIENCE'] + 3:g} seconds does not bother it", m == [[0, 0]] and not info(s, "bees")["cross"], f"{m} {info(s, 'bees')['cross']}")
    m = s.js(f"crowd('Tester', '{bid}', {FLOOR}, {int((B['WARN'] + 1.2) * 20)})", timeout=40)
    cross = info(s, "bees")["cross"]
    check(f"standing next to it: after {B['WARN']:g} seconds it is cross and has buzzed its warning, but it is still calm",
          m == [[0, 0]] and len(cross) == 1 and cross[0][1] >= B["WARN"] and cross[0][2] is True, f"{m} {cross}")
    stand(s, 20, 9)
    s.wait(B["WARN"] + 3.5)
    check("step away and it forgets", not info(s, "bees")["cross"] and s.js(f"mood('{bid}')") == 0, info(s, "bees")["cross"])
    m = s.js(f"crowd('Tester', '{bid}', {FLOOR}, {int((B['PATIENCE'] + 5) * 20)})", timeout=40)
    t1 = next((t for t, mo in m if mo == 1), None)
    check(f"crowd it for {B['PATIENCE']:g} seconds and it turns angry...", t1 is not None and B["PATIENCE"] * 20 - 15 <= t1 <= B["PATIENCE"] * 20 + 30, m)
    check("...and stings whoever crowded it", 2 in [mo for _, mo in m] and s.js("S.fhits.filter((h) => h[1] === 'minecraft:player').length") == 1,
          f"{m} {s.js('S.fhits')}")
    s.wait(G.BEE_REST + 1)
    m = s.js(f"crowd('Tester', '{bid}', {FLOOR}, {int((B['PATIENCE'] + 2) * 20)})", timeout=40)
    check("a bee that has just stung has had enough: crowd it again and it stays calm", m == [[0, 0]], m)
    check("a player who came close to a bee got the one-time hint about bees", info(s, "bees")["seen"] is True)
    mode(s, "creative")
    clear(s)


# ---------------------------------------------------------------- part 2: ants against bees
def part2(s):
    mode(s, "creative")
    become(s, "weaver")
    stand(s, 0, 0)
    clear(s)
    s.js("clearAnts()")
    poppies(s, FLOWERS)
    bid = s.js(f"summon('ants:bee', 20.5, {FLOOR + 1}, 20.5)")
    for i in range(3):
        s.js(f"colonyAnt({18 + i}.5, {FLOOR}, 17.5, 'weaver', P.Tester, 'a{i}')")
    s.js("S.fhits.length = 0")
    s.wait(8)
    check("colony ants leave a calm bee alone (it is no monster)", not s.js("S.fhits.length") and s.js(f"mood('{bid}')") == 0, s.js("S.fhits"))
    before = points(s)["points"]
    t0 = time.time()
    hit(s, bid, "S.a0")
    bit = until(s, 40, lambda: s.js("S.fhits.filter((h) => h[1] === 'ants:bee' && h[3] === 'ants:ant').length") > 1, 1)
    check("a bee that is angry with one of them: the colony's ants fight it", bit, f"after {time.time() - t0:.0f}s {s.js('S.fhits.length')} hits")
    stung = until(s, 30, lambda: s.js("S.fhits.filter((h) => h[1] === 'ants:ant' && h[3] === 'ants:bee').map((h) => h[2])"), 1)
    want = G.BEE_STING * G.BEE_ANTS_TAKE
    check(f"it stings them back, and a worker ant takes only {G.BEE_ANTS_TAKE:g} of the sting ({want:.2f})", stung and all(abs(d - want) < 0.05 for d in stung), stung)
    # (ground ants only reach a bee when it swoops low: measured 60 to 160 s on the merged add-on)
    won = until(s, 240, lambda: not bees(s), 2)
    left = s.js("ow.getEntities({ type: 'ants:ant' }).map((e) => hp(e))")
    check("three weaver worker ants beat a bee, and none of them is lost", won and len(left) == 3, f"after {time.time() - t0:.0f}s; ants left (health): {left}; bee {bees(s)}")
    s.wait(1.5)
    after = points(s)["points"]
    check("...and that pays Ant Points (your ants win a fight)", after > before, f"{before} -> {after}")
    s.js("clearAnts()")
    clear(s)

    # an ant player who beats a bee is paid for a monster - whatever mood the bee was in at that moment
    before = points(s)
    for angry in (True, False):
        bid = s.js(f"summon('ants:bee', 20.5, {FLOOR + 1}, 20.5)")
        s.wait(0.5)
        if angry:
            s.js(f"E('{bid}').triggerEvent('ants:angry')")
            s.wait(0.5)
        hit(s, bid, damage=99)
        s.wait(1.5)
    after = points(s)
    check("beating a bee as an ant pays Ant Points twice over for two bees (beat a monster: 4 each, and the first win)",
          after["points"] - before["points"] in (8, 18) and "win" in after["firsts"], f"{before['points']} -> {after['points']} {after['firsts']}")

    # what it leaves behind: honeycomb, sometimes
    table = json.loads((BP / G.BEE_LOOT).read_text())["pools"][0]["entries"]
    check("the loot table gives honeycomb with the chance from the table",
          table[0] == {"type": "item", "name": G.HONEY_ITEM, "weight": round(G.HONEY_DROP * 100)} and table[1]["weight"] == 100 - round(G.HONEY_DROP * 100), table)
    s.cmd("kill @e[type=item]")
    n = 16
    for i in range(n):
        s.js(f"summon('ants:bee', 20.5, {FLOOR + 1}, 20.5)")
        s.js("S.mob.applyDamage(99, { cause: 'entityAttack' })")
    s.wait(2.5)
    combs = s.js(f"ow.getEntities({{ type: 'minecraft:item', location: {{x: 20.5, y: {FLOOR}, z: 20.5}}, maxDistance: 10 }}).map((e) => e.getComponent('minecraft:item').itemStack).filter((i) => i.typeId === '{G.HONEY_ITEM}').reduce((n, i) => n + i.amount, 0)")
    check(f"{n} beaten bees leave some honeycomb, not none and not {n} pieces", 1 <= combs < n, combs)
    check("honeycomb is food for the colony", "honeycomb" in (BP / "scripts/colony.js").read_text(encoding="utf-8"))
    s.cmd("kill @e[type=item]")
    become(s, "human")


# ---------------------------------------------------------------- part 3: where bees turn up
RING = ((10, 0), (0, 11), (-10, 3), (4, -11), (12, 5), (-8, -8))      # flowers round the test player (who stands at 0, 0)


def part3(s):
    mode(s, "creative")
    become(s, "human")
    stand(s, 0, 0)
    clear(s)
    s.cmd("difficulty normal")
    s.cmd("gamerule doMobSpawning true")
    s.cmd("time set 6000")
    B = info(s, "bees")["B"]

    res = now(s, "bees")
    check('"now" with no flowers about: no bee', made(res) == 0 and "no_flowers" in res and not bees(s), res)
    poppies(s, RING)
    check("(test setup: six flowers round the player)", info(s, "bees")["flowers"] == len(RING), info(s, "bees")["flowers"])
    res = now(s, "bees")
    b = bees(s)
    log = info(s, "bees")["log"]
    ok = made(res) == 1 and len(b) == 1 and log
    at = tuple(log[-1]["at"][::2]) if ok else None
    check('"now" puts one bee over one of the flowers, in the air', ok and at in RING and flat((log[-1]["x"], log[-1]["z"]), (at[0] + 0.5, at[1] + 0.5)) < 1.5
          and log[-1]["y"] > FLOOR, f"{res} {b} {log[-1:]}")
    check(f"...never closer than {B['MIN']} blocks to a player", ok and flat((log[-1]["x"], log[-1]["z"]), (0.5, 0.5)) >= B["MIN"], log[-1:])
    s.wait(3)
    air = s.js("air('ants:bee', 60)", timeout=30)
    check("...and it flies (it hangs in the air over its flower, never on the ground)", air and air[0][3] == 0 and air[0][0] > 0.2, air)

    # the caps
    for _ in range(B["CAP"] - 1):
        now(s, "bees")
    res = now(s, "bees")
    check(f"never more than {B['CAP']} bees round a player", "enough_already" in res and len(bees(s)) == B["CAP"], f"{res} {len(bees(s))}")
    clear(s)
    dbg(s, "beeset MIN 30")
    res = now(s, "bees")
    check("no bee turns up right next to a player (with MIN 30 every flower is too near)", made(res) == 0 and "too_near" in res and not bees(s), res)
    dbg(s, f"beeset MIN {B['MIN']}")

    # a bee nest counts as well
    for x, z in RING:
        s.cmd(f"setblock {x} {FLOOR} {z} air")
    s.cmd(f"setblock 9 {FLOOR} 3 bee_nest")
    s.wait(0.5)
    res = now(s, "bees")
    log = info(s, "bees")["log"]
    check("a bee nest (and no flowers): a bee turns up next to it", made(res) == 1 and log[-1]["at"] == [9, FLOOR, 3]
          and flat((log[-1]["x"], log[-1]["z"]), (9.5, 3.5)) < 1.5, f"{res} {log[-1:]}")
    s.cmd(f"setblock 9 {FLOOR} 3 air")
    clear(s)
    poppies(s, RING)

    # by themselves, by day
    dbg(s, "beeset EVERY 2")
    dbg(s, "beeset CHANCE 0")
    s.cmd("scriptevent ants:bees on Tester")
    s.wait(6)
    check("with CHANCE 0 no bee turns up by itself", not bees(s) and info(s, "bees")["on"] is True, bees(s))
    dbg(s, "beeset CHANCE 1")
    b = until(s, 10, lambda: bees(s), 1)
    check("...with CHANCE 1 one does, by day", b, b)
    most = 0
    for _ in range(10):
        most = max(most, len(bees(s)))
        s.wait(1)
    check(f"...and then more, but never more than {B['CAP']}", most == B["CAP"], most)

    # night: the calm bees go home, none come
    s.cmd("time set 18000")
    gone = until(s, 8, lambda: not bees(s), 1)
    check("at night the calm bees go home", gone and info(s, "bees")["day"] is False, bees(s))
    s.wait(6)
    check("...and none turn up", not bees(s), bees(s))
    dbg(s, "beeset NIGHT 1")
    b = until(s, 8, lambda: bees(s), 1)
    check("(with NIGHT 1 they are about at night too)", b, b)
    dbg(s, "beeset NIGHT 0")
    s.cmd("time set 6000")
    s.wait(1)

    # Peaceful: none come, and the ones that are there go away
    until(s, 8, lambda: bees(s), 1)
    s.cmd("difficulty peaceful")
    s.wait(1)
    res = now(s, "bees")
    check("no bees on Peaceful", "peaceful" in res and made(res) == 0, res)
    gone = until(s, 8, lambda: not bees(s), 1)
    check("...and on Peaceful the bees round you go away", gone, bees(s))

    # mob spawning off: none by themselves
    s.cmd("gamerule doMobSpawning false")
    s.cmd("difficulty normal")
    s.wait(7)
    check("with mob spawning switched off no bee turns up by itself", not bees(s), bees(s))
    s.cmd("gamerule doMobSpawning true")
    b = until(s, 10, lambda: bees(s), 0.5)
    check("with it on they do", b, b)

    # the switch
    s.cmd("scriptevent ants:bees off Tester")
    clear(s)
    s.wait(7)
    check('"bees off" stops them', not bees(s) and info(s, "bees")["on"] is False, bees(s))
    s.cmd("gamerule doMobSpawning false")
    for x, z in RING:
        s.cmd(f"setblock {x} {FLOOR} {z} air")

    # not next to your nest
    hx, hy, hz = s.hill()
    d = s.colony("Queenie", "weaver", (hx, hy, hz))
    s.cmd("scriptevent ants:raid off Queenie")
    s.js("P.Queenie.runCommand('gamemode creative @s')")
    s.js(f"P.Queenie.teleport({{x: {hx + 0.5}, y: {hy + 2}, z: {hz + 11.5}}})")
    poppies(s, ((hx + 8, hz + 11), (hx - 8, hz + 11), (hx, hz + 19)), y=hy)
    s.wait(1.5)
    seen0 = info(s, "bees", "Queenie")["seen"]
    res = [now(s, "bees", "Queenie") for _ in range(3)]
    check(f"flowers over your nest: no bee (they keep {B['NEST']} blocks away from it)",
          all(made(r) == 0 for r in res) and all("near_nest" in r for r in res) and not bees(s) and info(s, "bees", "Queenie")["flowers"] == 3,
          f"{res} colony {str(d.get('colony'))[:60]}")
    dbg(s, "beeset NEST 0", "Queenie")
    res = now(s, "bees", "Queenie")
    check("...(with NEST 0 one does come there, so it was the nest that kept them away)", made(res) == 1 and len(bees(s)) == 1, res)
    check("a bee that turns up near you comes with the one-time hint", seen0 is False and info(s, "bees", "Queenie")["seen"] is True, seen0)
    for key in ("NEST", "EVERY", "CHANCE"):
        dbg(s, f"beeset {key} {B[key]}")
    check("(the test put the numbers back)", info(s, "bees")["B"] == B, info(s, "bees")["B"])
    clear(s)
    s.js("clearAnts()")


# ---------------------------------------------------------------- part 4: the fly itself
def part4(s):
    ent = json.loads((BP / "entities/fly.json").read_text())["minecraft:entity"]
    c = ent["components"]
    check("fly.json has the numbers from the table (health, nibble, time between nibbles, speed, size, hit box)",
          c["minecraft:health"] == {"value": G.FLY_HEALTH, "max": G.FLY_HEALTH} and c["minecraft:attack"]["damage"] == G.FLY_NIBBLE
          and c["minecraft:behavior.melee_box_attack"]["cooldown_time"] == G.FLY_NIBBLE_EVERY and c["minecraft:movement"]["value"] == G.FLY_SPEED
          and c["minecraft:scale"]["value"] == G.FLY_SIZE and c["minecraft:collision_box"] == {"width": G.FLY_BOX[0], "height": G.FLY_BOX[1]},
          f"health {c['minecraft:health']} attack {c['minecraft:attack']} box {c['minecraft:collision_box']}")
    check("its families are fly, pest, monster, arthropod, mob", c["minecraft:type_family"]["family"] == ["fly", "pest", "monster", "arthropod", "mob"])
    smelly = c["minecraft:behavior.move_to_block"]["target_blocks"]
    check("it can fly, goes for smelly blocks (mess, rubbish, food pile, picnic, trays, composter) and wanders off when nobody is near",
          "minecraft:can_fly" in c and {"ants:mess", "ants:rubbish_pile", "ants:food_pile", "ants:picnic", "minecraft:composter", "ants:tray_hamburger"} <= set(smelly)
          and all((BP / f"blocks/{b.split(':')[1]}.json").exists() for b in smelly if b.startswith("ants:"))
          and c["minecraft:despawn"]["despawn_from_distance"] == {"min_distance": 24, "max_distance": 48}, smelly)
    geo = json.loads((RP / "models/entity/fly.geo.json").read_text())["minecraft:geometry"][0]
    names = [b["name"] for b in geo["bones"]]
    eyes = [cube for b in geo["bones"] if b["name"] == "head" for cube in b["cubes"] if cube["size"] == [3, 5, 4]]
    check("the model has two wings, two huge eyes and six legs", {"wing_r", "wing_l", "head", "abdomen"} <= set(names)
          and sum(n.startswith("leg_") for n in names) == 6 and len(eyes) == 2, names)
    moves = json.loads((RP / "animations/ants_flyers.animation.json").read_text())["animations"]
    client = json.loads((RP / "entity/fly.entity.json").read_text())["minecraft:client_entity"]["description"]
    lang = (RP / "texts/en_US.lang").read_text(encoding="utf-8")
    check("it has flying (wing buzz) and nibble moves, a spawn egg, a skin, see-through wings and names",
          {"animation.ants.fly.fly", G.NIBBLE_MOVE} <= set(moves) and "spawn_egg" in client and (RP / "textures/ants/fly.png").exists()
          and client["materials"]["wings"] == "entity_alphablend"
          and "entity.ants:fly.name=Fly" in lang and "item.spawn_egg.entity.ants:fly.name=Fly Spawn Egg" in lang)
    player = json.loads((BP / "entities/player.json").read_text())["minecraft:entity"]
    spared = {"on_damage": {"filters": {"test": "is_family", "subject": "other", "value": "fly"}}, "deals_damage": "no"}
    groups = [player["components"]] + [g for n, g in player["component_groups"].items() if n == "ants:human" or n.startswith("ants:sp_")]
    check("a fly's own nibble never hurts a player (player.json: the plain player, the human and all ten ants)",
          len(groups) == 12 and all(spared in g.get("minecraft:damage_sensor", {}).get("triggers", []) for g in groups), len(groups))

    # the living thing
    mode(s, "creative")
    become(s, "human")
    stand(s, 0, 0)
    clear(s)
    fid = s.js(f"summon('ants:fly', 20.5, {FLOOR + 1}, 20.5)")
    s.wait(1.5)
    st = [s.js(f"hp(E('{fid}'))"), s.js(f"fam('{fid}', ['fly','pest','monster','arthropod','mob'])")]
    check("a fly can be summoned with its health and families", st == [G.FLY_HEALTH, [True] * 5], st)
    air = s.js("air('ants:fly', 120)", timeout=30)[0]
    check("it FLIES: hardly ever on the ground, and it flits about (more than 2 blocks in 6 seconds)", air[3] < 0.1 and air[1] > 0.5 and air[4] > 2,
          f"lowest {air[0]} highest {air[1]} average {air[2]} blocks up; on the ground {air[3]} of the time; got {air[4]} blocks away")
    clear(s)

    # a swarm pesters a player - a little
    F = info(s, "flies")["F"]
    seen0 = info(s, "flies")["seen"]

    def swarm(n=3):
        for i in range(n):
            s.js(f"summon('ants:fly', {1 + i}.5, {FLOOR + 1}, 2.5, undefined, 'f{i}')")
    swarm()
    s.wait(6)
    check("a player in Creative is left alone", not info(s, "flies")["bites"] and s.js("hp(P.Tester)") == 20, info(s, "flies")["bites"])
    clear(s)
    mode(s, "survival")
    heal(s)
    s.js("S.fhits.length = 0")
    swarm()
    watch = 14
    s.wait(watch)
    hp = s.js("hp(P.Tester)")
    bites = info(s, "flies")["bites"]
    gaps = [b["tick"] - a["tick"] for a, b in zip(bites, bites[1:])]
    lost = 20 - hp
    check(f"a swarm of three pesters a player in Survival: nibbles of {F['BITE']} health", 2 <= lost <= watch / F["BITE_EVERY"] + 1 and len(bites) >= 2,
          f"lost {lost} health in {watch} seconds; nibbles {len(bites)}")
    check(f"...the whole swarm together never more often than every {F['BITE_EVERY']:g} seconds", gaps and min(gaps) >= F["BITE_EVERY"] * 20, gaps)
    check("...and it is the script that nibbles: the flies' own bites do not hurt a player",
          not s.js("S.fhits.filter((h) => h[1] === 'minecraft:player').length"), s.js("S.fhits"))
    check("the first nibble comes with the one-time hint about flies", seen0 is False and info(s, "flies")["seen"] is True, seen0)
    s.js(f"setHp(P.Tester, {F['SAFE'] + 1})")
    s.wait(3 * F["BITE_EVERY"] + 3)
    hp = s.js("hp(P.Tester)")
    check(f"flies only pester: they never take a player below {F['SAFE']} health (3 hearts)", hp == F["SAFE"], hp)
    r = s.js("P.Tester.applyDamage(1, { cause: 'entityAttack', damagingEntity: S.f0 })")
    s.wait(0.6)
    check("(a fly's own bite on a human player: no damage)", s.js("hp(P.Tester)") == F["SAFE"], f"{r} {s.js('hp(P.Tester)')}")
    dbg(s, "flyset BITE 0")
    heal(s)
    s.wait(2 * F["BITE_EVERY"] + 2)
    check("the nibble can be tuned (BITE 0: no damage at all)", s.js("hp(P.Tester)") == 20, s.js("hp(P.Tester)"))
    dbg(s, f"flyset BITE {F['BITE']}")
    mode(s, "creative")
    clear(s)

    # as an ant: the same, and one bite swats a fly
    become(s, "ghost")
    mode(s, "survival")
    heal(s)
    hp0 = s.js("hp(P.Tester)")
    swarm(1)
    s.wait(1)
    r = s.js("P.Tester.applyDamage(1, { cause: 'entityAttack', damagingEntity: S.f0 })")
    s.wait(0.6)
    check("(a fly's own bite on an ant player: no damage either)", s.js("hp(P.Tester)") >= hp0 - F["BITE"], f"{r} {hp0} -> {s.js('hp(P.Tester)')}")
    before = points(s)
    s.js("S.fhits.length = 0")
    n = s.js("fight(P.Tester, S.f0, 30)", timeout=40)
    s.wait(1.5)
    hits = s.js("S.fhits.filter((h) => h[1] === 'ants:fly' && h[3] === 'minecraft:player').map((h) => h[2])")
    check("ONE bite from the weakest ant (a ghost ant, bites for 2) swats a fly", not flies(s) and len(hits) == 1, f"bites that landed {hits} (tries {n}) flies left {flies(s)}")
    after = points(s)
    paid = after["points"] - before["points"]
    check('...and pays 1 Ant Point ("Swat a fly"), not a monster\'s 4', paid in (1, 11) and "win" in after["firsts"], f"{before['points']} -> {after['points']} {after['firsts']}")
    mode(s, "creative")

    # colony ants swat flies
    become(s, "weaver")
    stand(s, 0, 0)
    s.js("clearAnts()")
    for i in range(3):
        s.js(f"colonyAnt({18 + i}.5, {FLOOR}, 17.5, 'weaver', P.Tester, 'a{i}')")
    s.wait(2)
    before = points(s)["points"]
    s.js("S.fhits.length = 0")
    for i in range(4):
        s.js(f"summon('ants:fly', {18 + i}.5, {FLOOR + 1}, 19.5, undefined, 'f{i}')")
    t0 = time.time()
    bit = until(s, 40, lambda: s.js("S.fhits.filter((h) => h[1] === 'ants:fly' && h[3] === 'ants:ant').length"), 1)
    check("colony ants attack flies by themselves (a fly is a monster)", bit, f"after {time.time() - t0:.0f}s")
    fewer = until(s, 60, lambda: len(flies(s)) < 4, 2)
    left = s.js("ow.getEntities({ type: 'ants:ant' }).map((e) => hp(e))")
    s.js("clearAnts()")                      # (the fight is over: now count)
    s.wait(1.5)
    after = points(s)["points"]
    swatted = 4 - len(flies(s))
    check("...they swat some, and each fly pays their owner 1 Ant Point", fewer and swatted >= 1 and after - before == swatted,
          f"after {time.time() - t0:.0f}s {swatted} swatted; points {before} -> {after}")
    check("...and no ant is lost to flies", len(left) == 3, left)
    clear(s)
    become(s, "human")


# ---------------------------------------------------------------- part 5: where flies turn up
BIN = (8, 0)            # a composter east of the test player (who stands at 0, 0)


def near_spot(f, spot):
    """How far (sideways, the bigger of x and z) a fly is from the middle of a block."""
    return max(abs(f[1] - spot[0] - 0.5), abs(f[3] - spot[1] - 0.5))


def part5(s):
    mode(s, "creative")
    become(s, "human")
    stand(s, 0, 0)
    clear(s)
    s.cmd("kill @e[type=item]")
    s.cmd("difficulty normal")
    s.cmd("gamerule doMobSpawning true")
    d = info(s, "flies")
    F, SMELL = d["F"], d["SMELL"]

    res = now(s, "flies")
    check('"now" with nothing smelly about: no flies', made(res) == 0 and "nothing_smelly" in res and not flies(s) and d["smells"] == {}, f"{res} {d['smells']}")
    s.cmd(f"setblock {BIN[0]} {FLOOR} {BIN[1]} composter")
    s.wait(0.5)
    check("a composter smells", info(s, "flies")["smells"] == {"composter": 1}, info(s, "flies")["smells"])
    res = now(s, "flies")
    f = flies(s)
    n = made(res)
    log = info(s, "flies")["log"]
    check(f'"now" brings a swarm of {F["SWARM_MIN"]} to {F["SWARM_MAX"]} flies', F["SWARM_MIN"] <= n <= F["SWARM_MAX"] and len(f) == n, f"{res} {len(f)}")
    check(f"...in the air within {F['SPREAD']} blocks of the smell", f and all(near_spot(x, BIN) <= F["SPREAD"] + 1.5 and x[2] >= FLOOR for x in f)
          and log and log[-1]["what"] == "composter" and [log[-1]["x"], log[-1]["z"]] == list(BIN) and log[-1]["flies"] == n,
          f"{[(x[1], x[2], x[3]) for x in f]} {log[-1:]}")
    res = now(s, "flies")
    check("no second swarm where there are still flies", made(res) == 0 and "flies_there_already" in res and len(flies(s)) == n, res)
    s.wait(5)
    air = s.js("air('ants:fly', 100)", timeout=30)
    close = [sum(near_spot(x, BIN) <= 5 for x in flies(s))]
    s.wait(4)
    close.append(sum(near_spot(x, BIN) <= 5 for x in flies(s)))
    check("they FLY (hardly ever on the ground)...", air and all(a[3] < 0.15 and a[1] > 0.4 for a in air), air)
    check("...and stay round the smell (within 5 blocks of the composter after 10 and 14 seconds)", min(close) >= n - 1, f"{close} of {n}")

    # the caps
    more = ((-8, 0), (0, 9))
    for x, z in more:
        s.cmd(f"setblock {x} {FLOOR} {z} composter")
    s.wait(0.5)
    seen, most = [], n
    for _ in range(14):
        res = now(s, "flies")
        seen.append(res)
        most = max(most, len(flies(s)))
        if "enough_already" in res:
            break
    check(f"never more than {F['CAP']} flies round a player", most == F["CAP"] == len(flies(s)) and "enough_already" in seen[-1], f"most {most}; {seen[-3:]}")
    clear(s)
    for x, z in (BIN,) + more:
        s.cmd(f"setblock {x} {FLOOR} {z} air")

    # rotten flesh lying about smells too; when it is gone the swarm flies off
    s.js(f"(ow.spawnItem(new mc.ItemStack('minecraft:rotten_flesh', 1), {{x: 0.5, y: {FLOOR}, z: 8.5}}).clearVelocity(), 1)")
    s.wait(1)
    check("rotten flesh on the ground smells", info(s, "flies")["smells"] == {"rotten": 1}, info(s, "flies")["smells"])
    res = now(s, "flies")
    f = flies(s)
    check("...a swarm comes to it", made(res) >= F["SWARM_MIN"] and all(near_spot(x, (0, 8)) <= F["SPREAD"] + 1.5 for x in f) and info(s, "flies")["log"][-1]["what"] == "rotten",
          f"{res} {[(x[1], x[3]) for x in f]}")
    egg = s.js(f"summon('ants:fly', 2.5, {FLOOR + 1}, 8.5, undefined, 'egg')")
    dbg(s, "flyset EVERY 2")
    dbg(s, "flyset CHANCE 0")
    s.cmd("scriptevent ants:flies on Tester")
    s.wait(5)
    check("while the smell is there the swarm stays", len(flies(s)) == made(res) + 1, len(flies(s)))
    s.cmd("kill @e[type=item]")
    left = until(s, 10, lambda: len(flies(s)) <= 1, 1)
    check("the smell is gone: the swarm flies off...", left, flies(s))
    check("...but a fly from a spawn egg stays where it was put", [x[0] for x in flies(s)] == [egg], flies(s))
    clear(s)

    # by themselves
    s.cmd(f"setblock {BIN[0]} {FLOOR} {BIN[1]} composter")
    s.wait(6)
    check("with CHANCE 0 no swarm turns up by itself", not flies(s) and info(s, "flies")["on"] is True, flies(s))
    dbg(s, "flyset CHANCE 1")
    dbg(s, "flyset composter 1")
    f = until(s, 10, lambda: flies(s), 1)
    check("...with CHANCE 1 (and a composter that smells 1) one does", f and len(f) >= F["SWARM_MIN"], f and len(f))
    most = 0
    for _ in range(8):
        most = max(most, len(flies(s)))
        s.wait(1)
    check(f"...and no second one while those flies are there ({F['SWARM_MAX']} at most)", most <= F["SWARM_MAX"], most)
    clear(s)
    dbg(s, "flyset composter 0")
    s.wait(6)
    check("a thing that smells 0 brings no flies", not flies(s) and info(s, "flies")["smells"] == {}, f"{flies(s)} {info(s, 'flies')['smells']}")
    dbg(s, "flyset composter 1")
    until(s, 10, lambda: flies(s), 1)

    # Peaceful: none come, and the ones that are there go away
    s.cmd("difficulty peaceful")
    s.wait(1)
    res = now(s, "flies")
    check("no flies on Peaceful", "peaceful" in res and made(res) == 0, res)
    gone = until(s, 8, lambda: not flies(s), 1)
    check("...and on Peaceful the flies round you go away", gone, flies(s))

    # mob spawning off: none by themselves
    s.cmd("gamerule doMobSpawning false")
    s.cmd("difficulty normal")
    s.wait(7)
    check("with mob spawning switched off no swarm turns up by itself", not flies(s), flies(s))
    s.cmd("gamerule doMobSpawning true")
    f = until(s, 10, lambda: flies(s), 0.5)
    check("with it on one does", f, f and len(f))

    # the switch
    s.cmd("scriptevent ants:flies off Tester")
    clear(s)
    s.wait(7)
    check('"flies off" stops them', not flies(s) and info(s, "flies")["on"] is False, flies(s))
    s.cmd("gamerule doMobSpawning false")
    s.cmd(f"setblock {BIN[0]} {FLOOR} {BIN[1]} air")
    for key in ("EVERY", "CHANCE"):
        dbg(s, f"flyset {key} {F[key]}")
    dbg(s, f"flyset composter {SMELL['composter']}")
    d = info(s, "flies")
    check("(the test put the numbers back)", d["F"] == F and d["SMELL"] == SMELL, d["F"])


# ---------------------------------------------------------------- part 6: flies in a nest
def food(s):
    return s.dump("Queenie")["colony"]["food"]


def part6(s):
    clear(s)
    if s.js("!!P.Queenie"):
        hx, hy, hz = 100, -47, 84                # (part 3 built the hill and the colony)
    else:
        hx, hy, hz = s.hill()
        s.colony("Queenie", "weaver", (hx, hy, hz))
        s.cmd("scriptevent ants:raid off Queenie")
    s.js("P.Queenie.runCommand('gamemode creative @s')")
    s.cmd("gamerule doMobSpawning true")
    dbg(s, "fast 0", "Queenie")                  # (the colony's clock stands still: no new mess)
    dbg(s, "set J.EGG_COST 999", "Queenie")      # (...and no eggs: an egg costs food, and this part counts the food)
    for i in range(6):
        dbg(s, f"brood {i} none", "Queenie", 0.15)   # (...and no babies: a hungry one helps itself to 2 food)
    s.js("clearAnts()")                          # (no workers: they would swat the flies this part counts)
    nest = s.dump("Queenie")["colony"]["nest"]
    c, pile = nest["c"], nest["pile"]
    s.js(f"P.Queenie.teleport({{x: {c['x'] + 0.5}, y: {c['y']}, z: {c['z'] + 0.5}}})")
    s.wait(1.5)
    dbg(s, "mess 0", "Queenie")
    d = info(s, "flies", "Queenie")
    F, SMELL = d["F"], d["SMELL"]
    check("in a clean nest only the food pile smells (a little); the empty rubbish pile does not", d["smells"] == {"pile": 1} and d["floor"] == 5, d["smells"])
    dbg(s, "set dump 12", "Queenie")
    dbg(s, "tick 1 0", "Queenie", 1)
    full = info(s, "flies", "Queenie")["smells"]
    dbg(s, "set dump 0", "Queenie")
    dbg(s, "tick 1 0", "Queenie", 1)
    check("a full rubbish pile smells too (and an emptied one stops)", full == {"pile": 1, "rubbish": 1} and info(s, "flies", "Queenie")["smells"] == {"pile": 1},
          f"{full} {info(s, 'flies', 'Queenie')['smells']}")
    dbg(s, "mess 3", "Queenie")
    d = info(s, "flies", "Queenie")
    check("three messes: three more smelly things", d["smells"] == {"pile": 1, "mess": 3}, d["smells"])
    messes = s.dump("Queenie")["jobs"]["mess_at"]

    # a swarm comes to a mess, inside the nest
    dbg(s, "flyset pile 0", "Queenie")
    dbg(s, "flyset rubbish 0", "Queenie")
    res = now(s, "flies", "Queenie")
    f = flies(s, True)
    log = info(s, "flies", "Queenie")["log"]
    spot = (log[-1]["x"], log[-1]["z"])
    inside = [c["y"] <= x[2] <= c["y"] + 3 and near_spot(x, spot) <= F["SPREAD"] + 1.5 for x in f]
    check(f"a swarm comes to a mess, down in the nest (within {F['SPREAD']} blocks of the mess, at the height of the rooms)",
          made(res) >= F["SWARM_MIN"] and log[-1]["what"] == "mess" and [log[-1]["x"], log[-1]["y"], log[-1]["z"]] in [[m["x"], m["y"], m["z"]] for m in messes] and all(inside),
          f"{res} {log[-1:]} flies {[(x[1], x[2], x[3]) for x in f]} chamber {c} messes {messes[:3]}")
    s.wait(6)
    f = flies(s, True)
    still = [c["y"] - 0.1 <= x[2] <= c["y"] + 3.1 for x in f]
    check("...they stay down there, round the mess", len(f) == made(res) and all(still), [(x[1], x[2], x[3]) for x in f])

    # mop up: the flies leave
    dbg(s, "flyset EVERY 2", "Queenie")
    dbg(s, "flyset CHANCE 0", "Queenie")
    s.cmd("scriptevent ants:flies on Queenie")
    s.wait(5)
    check("while the mess is there they stay", len(flies(s, True)) == made(res), len(flies(s, True)))
    dbg(s, "mess 0", "Queenie")
    gone = until(s, 10, lambda: not flies(s, True), 1)
    check("mop the mess up and the flies leave (nothing else in this nest smells just now)", gone, flies(s, True))
    dbg(s, f"flyset pile {SMELL['pile']}", "Queenie")
    dbg(s, f"flyset rubbish {SMELL['rubbish']}", "Queenie")

    # nibbling the food pile
    def at_pile(n):
        s.js("gone('ants:fly')")
        for i in range(n):
            s.js(f"summon('ants:fly', {pile['x'] + 0.5}, {pile['y'] + 1}, {pile['z'] + 0.5}, undefined, 'f{i}')")

    def nibble(n, start):
        dbg(s, f"set food {start}", "Queenie")
        at_pile(n)
        dbg(s, "flyset nibble", "Queenie")
        return food(s)
    dbg(s, f"flyset FOOD_EVERY 9999", "Queenie")
    got = {n: nibble(n, 12) for n in (0, 1, 3, 4)}
    one, many = F["FOOD"], min(F["FOOD_MAX"], 2 * F["FOOD"])
    check(f"flies at the food pile nibble the colony's food: 1 to {F['FOOD_FLIES']} flies take {one}, four take {many}, none take nothing",
          got == {0: 12, 1: 12 - one, 3: 12 - one, 4: 12 - many}, got)
    last = info(s, "flies", "Queenie")["nibbles"][-1]
    check("...and the script noted it", last["flies"] == 4 and last["took"] == many and last["left"] == 12 - many, last)
    low = [nibble(4, 6)]
    for _ in range(4):
        dbg(s, "flyset nibble", "Queenie")
        low.append(food(s))
    check("...but never below the last 5 (the floor raiders keep to as well)", low == [5] * 5, low)
    check("...and nothing at all when the store is already below it", nibble(4, 3) == 3)
    dbg(s, "flyset FOOD_MAX 10", "Queenie")
    dbg(s, "flyset FOOD 3", "Queenie")
    check("how much they eat can be tuned (FOOD 3: four flies take 6)", nibble(4, 20) == 14, food(s))
    dbg(s, f"flyset FOOD {F['FOOD']}", "Queenie")
    dbg(s, f"flyset FOOD_MAX {F['FOOD_MAX']}", "Queenie")

    # by itself, and it stops when the flies are swatted
    dbg(s, "set food 20", "Queenie")
    at_pile(4)
    dbg(s, "flyset FOOD_EVERY 2", "Queenie")
    s.wait(7)
    f1 = food(s)
    check("by themselves the flies at the pile nibble away (every FOOD_EVERY seconds)", 5 <= f1 < 20, f"20 -> {f1}")
    s.js("gone('ants:fly')")
    s.wait(0.5)
    f2 = food(s)
    s.wait(6)
    check("swat them and the nibbling stops", food(s) == f2, f"{f2} -> {food(s)}")
    s.cmd("scriptevent ants:flies off Queenie")
    at_pile(4)
    s.wait(6)
    check('with "flies off" the flies that are still there do not nibble either', food(s) == f2, f"{f2} -> {food(s)}")
    for key in ("EVERY", "CHANCE", "FOOD_EVERY"):
        dbg(s, f"flyset {key} {F[key]}", "Queenie")
    d = info(s, "flies", "Queenie")
    check("(the test put the numbers back)", d["F"] == F and d["SMELL"] == SMELL, d["F"])
    s.cmd("gamerule doMobSpawning false")
    clear(s)


with AntServer(SERVER, port=PORT) as s:
    s.cmd("tickingarea add -40 0 -40 40 0 40 flyers")
    s.cmd("gamerule doDaylightCycle false")
    s.cmd("time set 6000")
    s.cmd("gamerule doMobSpawning false")     # (the flat world breeds slimes; parts 3, 5 and 6 switch it on where it matters)
    s.cmd("difficulty normal")
    s.wait(3)
    s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5, 'Creative')")
    s.wait(2)
    d = s.dump()
    check("in a test world bees and flies start switched off (the test pack does it, so they stay out of the other tests)",
          d["bees"]["on"] is False and d["flies"]["on"] is False, f"bees {d['bees']['on']} flies {d['flies']['on']}")
    for feature in ("beetles", "bedbugs", "wild"):
        s.cmd(f"scriptevent ants:{feature} off Tester")
    s.cmd("scriptevent ants:raid off Tester")
    for n in range(1, 7):
        if n in PARTS:
            print(f"---- part {n}", flush=True)
            try:
                {1: part1, 2: part2, 3: part3, 4: part4, 5: part5, 6: part6}[n](s)
            except Exception as e:
                check(f"part {n} ran to the end", False, repr(e)[:500])
    dead = s.js("S.deaths.filter((d) => d.type === 'minecraft:player')")
    check("no test player was ever beaten (bees and flies are for little ants)", not dead, dead)
    print("   other monsters in the world at the end:", s.js("[...new Set(ow.getEntities({ families: ['monster'] }).map((e) => e.typeId))]"), flush=True)
    print("   tps:", s.js("tps(5)", timeout=30), flush=True)
    errors = s.ant_errors()
    check("no script or content errors", not errors, errors[:8])

passed = sum(ok for _, ok in results)
print(f"\n{passed}/{len(results)} passed")
for name, ok in results:
    if not ok:
        print("  FAILED:", name)
sys.exit(0 if passed == len(results) else 1)
