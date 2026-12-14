"""Ant Colony tests: Rich Guy's Mansion (the five-floor house, its staff, the Rich Guy's fight), the prizes
(the nest's walls turning to gold, diamond, emerald and netherite; the Golden Ant Shop and the Rich Guy's Vault),
being caught and put in the prison cell, and the fifty caged ants who join your colony.

A throw-away flat world with the Beta APIs experiment and GameTest simulated players.

Usage: python tools/test_ant_mansion.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 (default: all), e.g.  python tools/test_ant_mansion.py server_stone 19370 3 4
      1  the house: every block of the plan, the stairs, the staff, the chests, a walk from the front door up
         to the fifth floor, "find", a spot that is built by itself (and steps aside for something somebody built)
      2  the fight: the cane, the bags of coins, the butlers he calls, he never leaves his floor, beating him
         (a win, the Ant Points, his drops, the staff go home), a new Rich Guy moving in, no win without a fight
      3  the nest: gold, diamond, emerald, netherite; chests and the player's own blocks are left alone; digging a
         prize wall gives mud; a room dug later uses the new wall; winning far from home; the scripts loaded again
      4  the Golden Ant Shop: the discount on every tool and upgrade, the Rich Guy's Vault and its four things,
         a sixth win, the scripts loaded again
      5  caught: a butler brings you down to two hearts and you wake up in the prison cell, with everything you had;
         the loose bricks, the tunnel out, the guards standing still afterwards, the bricks falling out by themselves,
         the cheat; the cages: 5 of every kind, where they stand, picking a lock, the ant that comes out (its kind,
         whose it is, that it keeps its kind and follows), coming home, a full colony, no colony, the scripts loaded again
    Parts 1 and 2 share one world (2 needs the house of 1, which is built for it); so do 3 and 4; 5 has its own.
A full run takes about 18 minutes.

Things a server test cannot see (check these in the real game): what the house, the Rich Guy, the butlers and the
guards LOOK like and how they move, the prize walls' pictures, the Top Hat on your ant, the Money Rain's coins,
the sounds, the words on the screen, the shop's screens, how hard the fight feels for a real player.
"""
import math
import sys
import time

from ant_bds import AntServer, FLOOR, GROUND
from ants import mansion as T
from ants import mansion_gen as G
from ants import shop as SHOP
from ants.species import SPECIES
from test_ant_meals import check, dbg, until, Nest, xyz
import test_ant_meals as TM

args = sys.argv[1:]
SERVER = args[0] if args else "server_stone"
PORT = int(args[1]) if len(args) > 1 else 19370
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 5] or [1, 2, 3, 4, 5]
GOLD, GREY = (chr(0xA7) + c for c in "67")
MUD = T.PLAIN_WALL
WALL_IDS = [f"ants:nest_wall_{w['key']}" for w in T.WALLS]
HERE = (0, 0)                     # where the test player stands to build the first house (it goes up north of them)
SPOT_CELL = (-1, -1)              # a square whose mansion spot is on the test world's flat ground, away from the hill
p, WALKABLE = G.plan()            # the plan, as the generator checked it


def vault_pages(d):
    """The shop's extra pages that are the mansion's (the Defenses page is there too for a player with a colony)."""
    return [p for p in d["pages"] if not p.startswith("Defenses")]


def jround(x):
    """Round like the scripts do (Math.round): halves go up."""
    return math.floor(x + 0.5)


def man(s, name="Tester"):
    return s.dump(name)["mansion"]


def mcmd(s, text, wait=1.0, name="Tester"):
    s.cmd(f"scriptevent ants:mansion {text} {name}")
    s.wait(wait)


def mset(s, name, value):
    dbg(s, f"mset {name} {value}", 0.2)


def points(s):
    return s.dump()["points"]["points"]


def stand(s, x, y, z, name="Tester"):
    s.js(f"P.{name}.teleport({{x: {x}, y: {y}, z: {z}}})")
    s.wait(0.5)


def place(site, spot):
    """A place of the plan in the world (the block's own numbers)."""
    return (site["x"] + spot[0], site["y"] + spot[1], site["z"] + spot[2])


def letters(got):
    pal = got["pal"]
    return ["?" if ch == "?" else pal[ord(ch) - 97 if ch.islower() else ord(ch) - 65 + 26] for ch in got["cells"]]


def wrong_blocks(s, site):
    """Every block of the house that is not what the plan says: {(wanted, found): [places of the plan]}
    (Above the ground everything in the plan's box is the plan's; in the cellar only the cell and its tunnel are.)"""
    bad = {}
    for y in range(-G.CELLAR, G.SY):
        cells = letters(s.js(f"rgLayer({site['x']}, {site['y'] + y}, {site['z']}, {G.SX}, {G.SZ})", timeout=60))
        for z in range(G.SZ):
            for x in range(G.SX):
                name = p.get(x, y, z)
                if y < 0 and name is None:
                    continue
                want = G.BLOCKS[name][0] if name else "minecraft:air"
                if cells[z * G.SX + x] != want:
                    bad.setdefault((want, cells[z * G.SX + x]), []).append((x, y, z))
    return bad


def first_free_place(sx, sz, shift, rings):
    """Where the script should build for the spot sx, sz with a 5 x 5 hut standing right on the spot: the first of
    its places (in the order it tries them) whose house, and the one block round it, does not touch the hut."""
    places = [(0, 0)]
    for ring in range(1, rings + 1):
        places += [(i * shift, j * shift) for i in range(-ring, ring + 1) for j in range(-ring, ring + 1) if max(abs(i), abs(j)) == ring]
    for dx, dz in places:
        x0, z0 = sx + dx - G.W // 2, sz + dz - G.D // 2
        if x0 - 1 > sx + 2 or x0 + G.SX < sx - 2 or z0 - 1 > sz + 2 or z0 + G.SZ < sz - 2:
            return (x0, GROUND, z0)
    return None


def wait_built(s, key=None, seconds=60):
    def ready():
        site = man(s)["site"]
        return site if site and site["state"] == 1 and (key is None or site["key"] == key) else None
    return until(s, seconds, ready)


def build_here(s):
    """The test player (already standing at HERE) builds a mansion in front of them. Returns its site."""
    mcmd(s, "here")
    return wait_built(s)


def people(s):
    return man(s)["site"]["people"]


def setup_house(s, mode="Creative"):
    s.cmd("gamerule domobspawning false")
    s.cmd("tickingarea add -64 0 -112 63 0 15 house")
    s.wait(3)
    s.js(f"spawn('Tester', {HERE[0] + 0.5}, {FLOOR}, {HERE[1] + 0.5}, '{mode}')")
    s.wait(2)
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2)


# ---------------------------------------------------------------- part 1: the house
def part1(s):
    m = man(s)
    check("new mansions are switched off in a test world (the test pack does that)", m["on"] is False, m["on"])
    check("the scripts found every block of the plan in this version of the game", m["stats"]["badBlocks"] == [], m["stats"]["badBlocks"])
    spots = sorted((math.hypot(x - 0.5, z - 0.5), x, z) for x, z in (G.spot_of_cell(i, j) or (9e9, 9e9) for i in range(-2, 3) for j in range(-2, 3)) if x < 9e8)
    near = spots[0]
    check("'find' before any mansion is known: 'People say there is a Rich Guy's Mansion ...' with the nearest spot of the grid",
          "People say there is a Rich Guy's Mansion" in m["findText"] and f"(x {near[1]}, z {near[2]})" in m["findText"], m["findText"])
    check("...and the spots the script works out are the ones the generator works out",
          [(sp["x"], sp["z"]) for sp in m["spots"]][:1] == [(near[1], near[2])] and m["find"]["maybe"]["far"] == round(near[0]), (m["spots"][:2], near))

    t0 = time.time()
    site = build_here(s)
    took = time.time() - t0
    check("'/scriptevent ants:mansion here' builds a mansion in front of the player", site is not None, man(s)["log"])
    if not site:
        return None
    check("...in a few seconds, a few boxes of blocks every tick", took < 30, f"{took:.0f} s")
    check("...north of the player, with the front of the terrace three blocks away and the floor at ground level",
          (site["x"], site["y"], site["z"]) == (HERE[0] - G.SX // 2, GROUND, HERE[1] - 3 - G.SZ), site)
    bad = wrong_blocks(s, site)
    check(f"every one of the {len(p.cells)} blocks of the plan is there, and nothing else ({G.SX} x {G.SY} x {G.SZ})", not bad,
          {k: (len(v), v[:3]) for k, v in bad.items()})
    check(f"the house has {T.FLOORS} floors and is {T.WIDE} wide and {T.DEEP} deep: bigger than a woodland mansion's three floors",
          T.FLOORS == 5 and G.TOP == 30 and all(s.js(f"blk({site['x'] + 2}, {site['y'] + k * G.FH}, {site['z'] + G.HALL[1]})") == T.LOOK["floor"] for k in range(6)))
    # the stairs: every step is a stair block that climbs the right way
    for k in range(T.FLOORS - 1):
        steps, rows, toward = G.stair_cells(k)
        want = "ewsn".index(toward)
        got = [s.js(f"blkState({site['x'] + x}, {site['y'] + y}, {site['z'] + z}, 'weirdo_direction')") for x, y in steps for z in rows]
        check(f"the stairs from floor {k + 1} to floor {k + 2}: {len(got)} steps, all climbing {'east' if toward == 'e' else 'west'}", got == [want] * len(got), got)
    x, y = G.stair_cells(0)[0][0]
    tops = s.js(f"rgTop({site['x'] + x}, {site['y'] + y}, {site['z'] + G.HALL[0]})")
    check("...and a step that climbs east really is half a block high on its west side and a whole block on its east side", tops[0] % 1 == 0.5 and tops[1] % 1 == 0, tops)

    # who lives there
    folk = people(s)
    by_floor = {}
    for e in folk:
        by_floor.setdefault(e["floor"], []).append(e["kind"])
    want = {k + 1: sorted(["butler"] * row["butler"] + ["guard"] * row["guard"]) for k, row in enumerate(T.STAFF) if row["butler"] + row["guard"]}
    want[T.FLOORS] = want.get(T.FLOORS, []) + ["rich_guy"]
    check("the staff stand on their floors as the table says (butlers and security guards), the Rich Guy on the fifth",
          {k: sorted(v) for k, v in by_floor.items()} == {k: sorted(v) for k, v in want.items()}, by_floor)
    boss = next((e for e in folk if e["kind"] == "rich_guy"), None)
    check(f"the Rich Guy has {T.RICH_GUY['health']} health and stands in front of his throne",
          boss and boss["hp"] == boss["max"] == T.RICH_GUY["health"] and boss["post"] == ",".join(map(str, G.BOSS_POST)), boss)
    guards = [e for e in folk if e["kind"] == "guard"]
    check(f"a security guard has {T.GUARD['health']} health and a name, a butler {T.BUTLER['health']}",
          all(e["hp"] == T.GUARD["health"] and e["name"] == "Security Guard" for e in guards)
          and all(e["hp"] == T.BUTLER["health"] for e in folk if e["kind"] == "butler"), folk[:3])
    fams = s.js(f"fam('{boss['id']}', ['monster', 'mansion', 'rich_guy', 'player'])") if boss else None
    check("the Rich Guy counts as a monster (your ants fight him, beating his staff pays Ant Points)", fams == [True, True, True, False], fams)

    # the chests
    held = {}
    for cx, cy, cz, kind in p.chests:
        held[(cx, cy, cz, kind)] = s.js(f"rgChest({', '.join(map(str, place(site, (cx, cy, cz))))})")
    ok = True
    for (cx, cy, cz, kind), items in held.items():
        table = {i[0]: i for i in T.LOOT[kind]["items"]}
        lo, hi = T.LOOT[kind]["rolls"]
        if not items or not lo <= len(items) <= hi or any(i not in table or not table[i][1] <= n <= table[i][2] for i, n in items.items()):
            ok = False
            print("   chest", (cx, cy, cz, kind), items)
    check(f"all {len(p.chests)} chests hold treasure from their own list (the vault's: gold, emeralds, diamonds...)", ok and len(held) == len(p.chests))
    gold = sum(1 for n in p.cells.values() if n == "gold")
    check(f"the vault is on the fourth floor, behind bars, with gold blocks in it ({gold} gold blocks in the whole house)",
          T.ROOMS[3]["N"] == "vault" and gold >= 8 and any(k == "vault" for *_, k in p.chests))

    # a walk from the terrace to the Rich Guy (a Creative player: nobody goes for them)
    route = G.walk_route()
    stand(s, site["x"] + route[0][0] + 0.5, site["y"] + route[0][1] + 0.1, site["z"] + route[0][2] + 0.5)
    stuck = None
    floors = []
    for a, b in zip(route, route[1:]):
        wx, wy, wz = site["x"] + b[0] + 0.5, site["y"] + b[1], site["z"] + b[2] + 0.5
        s.js(f"rgGo('Tester', {wx}, {wy}, {wz})")
        steps = abs(a[0] - b[0]) + abs(a[2] - b[2])
        there = until(s, 6 + steps * 0.9, lambda: (lambda f: f if f[0] < 0.8 and abs(f[1]) < 1.2 else None)(s.js(f"rgFar('Tester', {wx}, {wy}, {wz})")), every=0.4)
        if not there:
            stuck = (a, b, s.js(f"rgFar('Tester', {wx}, {wy}, {wz})"), s.js("v3(P.Tester.location)"))
            break
        if b[1] != a[1]:
            floors.append(man(s)["site"]["floor"])
    check(f"a player walks from the terrace through the front door and up all four flights of stairs to the Rich Guy ({len(route)} places)", stuck is None, stuck)
    check("...and was on floors 2, 3, 4 and 5 on the way", floors == [2, 3, 4, 5], floors)
    check("...the Python check of the plan agrees: every room, every floor and the throne can be reached on foot",
          all(place_ in WALKABLE for _, _, place_ in p.rooms) and G.BOSS_POST in WALKABLE and len(p.rooms) == 4 * 6 + 3)

    m = man(s)
    check("'find' now says where this one is ('right here')", f"The nearest {T.NAME}" in m["findText"] and "right here" in m["findText"], m["findText"])

    # ---- a spot of the grid, built by itself; a little stone hut stands right on the spot
    sx, sz = G.spot_of_cell(*SPOT_CELL)
    s.cmd(f"tickingarea add {sx - 64} 0 {sz - 64} {sx + 47} 0 {sz + 63} spot")
    s.wait(3)
    s.cmd(f"fill {sx - 2} {FLOOR} {sz - 2} {sx + 2} {FLOOR + 2} {sz + 2} cobblestone")
    stand(s, sx + 0.5, FLOOR, sz + 56.5)
    s.wait(4)
    key = f"{SPOT_CELL[0]},{SPOT_CELL[1]}"
    check("with mansions switched off a spot stays empty, however near the player is", man(s)["spots"][0]["rec"] is None and man(s)["spots"][0]["key"] == key, man(s)["spots"][:1])
    mcmd(s, "on")
    site2 = wait_built(s, key, 90)
    mcmd(s, "off")
    m = man(s)
    check("switched on, the spot's mansion is built when a player is within M.BUILD_NEAR blocks", site2 is not None, (m["log"], m["spots"][:1]))
    if site2:
        want = first_free_place(sx, sz, m["M"]["SHIFT"], m["M"]["SHIFT_RINGS"])
        check(f"...not ON the hut somebody built there, nor with the hut in its way, but at the first place round the spot that is free ({sx - want[0] - G.W // 2} blocks west, {sz - want[2] - G.D // 2} north)",
              (site2["x"], site2["y"], site2["z"]) == want and (want[0] + G.W // 2, want[2] + G.D // 2) != (sx, sz), (site2, want))
        hut = s.js(f"cnt('minecraft:cobblestone', {sx - 2}, {FLOOR}, {sz - 2}, {sx + 2}, {FLOOR + 2}, {sz + 2})")
        check("...and the hut is untouched", hut == 75, hut)
        stand(s, site2["x"] + G.FRONT[0] + 0.5, site2["y"] + 1.1, site2["z"] + G.FRONT[2] + 0.5)
        s.wait(2)
        folk2 = people(s)
        check("...it has its Rich Guy and its staff too", sum(e["kind"] == "rich_guy" for e in folk2) == 1 and len(folk2) == len(p.staff) + 1, len(folk2))
        bad = wrong_blocks(s, site2)
        check("...and every block of the plan", not bad, {k: (len(v), v[:3]) for k, v in bad.items()})
        said = man(s)["said"] or ""
        check("coming near it: 'You found a Rich Guy's Mansion!'", f"You found a {T.NAME}!" in said, said)
    stand(s, HERE[0] + 0.5, FLOOR, HERE[1] + 0.5)
    s.wait(1)
    return site


# ---------------------------------------------------------------- part 2: the fight
def boss_of(s):
    return next((e for e in people(s) if e["kind"] == "rich_guy"), None)


def part2(s, site):
    tx, ty, tz = place(site, G.BOSS_POST)
    s.js("ow.getEntities({type: 'ants:butler'}).forEach((e) => e.remove())")
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    s.cmd("effect Tester resistance 600 3 true")
    s.cmd("effect Tester regeneration 600 2 true")
    s.js("(S.playerHurt.length = 0, 1)")
    mset(s, "TOSS_EVERY", 3)
    mset(s, "TAUNT_EVERY", 2)
    stand(s, tx - 7.5, ty + 0.1, tz + 0.5)
    boss = boss_of(s)
    # ---- he comes for you
    seen = until(s, 20, lambda: s.js(f"E('{boss['id']}').target?.name ?? null"), every=0.5)
    check("the Rich Guy goes for a Survival player in his throne hall", seen == "Tester", seen)
    tossed = until(s, 25, lambda: (lambda st: st if st["tosses"] >= 1 and st["lastToss"]["hit"] is not None else None)(man(s)["stats"]), every=0.5)
    check("he throws a bag of coins at a player who keeps away...", tossed is not None, man(s)["stats"])
    caned = until(s, 25, lambda: [h for h in s.js("S.playerHurt") if h[2] == "entityAttack"], every=0.5)
    check("...and hits with his cane when he is close", bool(caned), s.js("S.playerHurt")[-5:])
    st = man(s)["stats"]
    check("a bag that lands on a player who did not move hits them", st["tossHits"] >= 1, st)
    # ---- dodge: step aside while the ring of fire is on the floor
    # (he is held where he stands meanwhile: he only throws at a player who is not right in front of him)
    # (...and he waits longer between two bags than a bag takes to land, so the test knows which bag is which)
    mset(s, "TOSS_WARN", 4)
    mset(s, "TOSS_EVERY", 9)
    s.cmd("effect @e[type=ants:rich_guy] slowness 120 255 true")
    dodged = None
    for _ in range(3):
        # (the cane and the bags wear a Survival player down: at two hearts they would be CAUGHT and sent to the cell)
        if man(s)["prisoner"]:
            print("  (the test player had been caught during the fight: let out)", flush=True)
            mcmd(s, "escape", 1.0)
        s.js("P.Tester.getComponent('minecraft:health').resetToMaxValue()")
        stand(s, tx - 9.5, ty + 0.1, tz + 6.5)
        before = man(s)["stats"]["tosses"]
        new = until(s, 20, lambda: (lambda st: st["lastToss"] if st["tosses"] > before else None)(man(s)["stats"]), every=0.3)
        if not new:
            continue
        ax, ay, az = new["at"]
        stand(s, ax + (5 if ax < tx - 5 else -5), ty + 0.1, az - 5)
        done = until(s, 10, lambda: (lambda t: t if t["tick"] == new["tick"] and t["hit"] is not None else None)(man(s)["stats"]["lastToss"]), every=0.4)
        if done:
            dodged = done["hit"]
            break
    check("a bag misses a player who steps out of the ring before it lands", dodged == 0, dodged)
    s.cmd("effect @e[type=ants:rich_guy] clear")
    mset(s, "TOSS_EVERY", 999)
    # ---- he never leaves his floor
    hx, hy, hz = place(site, (G.W // 2, 1, G.MID))
    s.js(f"E('{boss['id']}').teleport({{x: {hx + 0.5}, y: {hy}, z: {hz + 0.5}}})")
    back = until(s, 10, lambda: (lambda b: b if b and b["floor"] == T.FLOORS else None)(boss_of(s)), every=0.5)
    check("carried down to the ground floor, the Rich Guy is back on the fifth within seconds", back is not None, boss_of(s))
    # ---- hurting him: the players who did are remembered; half beaten, he calls two butlers
    stand(s, tx - 6.5, ty + 0.1, tz + 0.5)
    hp = s.js(f"hurt('{boss['id']}', 10, 'Tester')")
    s.wait(1.5)
    m = man(s)
    check("the first time he is hurt he shouts 'Who let a BUG into my mansion?!'", any("BUG into my mansion" in h for h in m["heard"]) and hp == T.RICH_GUY["health"] - 10, (hp, m["heard"]))
    check("...and the player hears it, as a line in the chat", f"<{T.BOSS}>" in (m["said"] or ""), m["said"])
    check("no butlers yet", s.js("rgMobs('ants:butler')") == [])
    s.js(f"hurt('{boss['id']}', {T.RICH_GUY['health'] // 2 - 5}, 'Tester')")
    called = until(s, 8, lambda: (lambda b: b if len(b) == 2 else None)(s.js("rgMobs('ants:butler')")), every=0.5)
    m = man(s)
    check("at half health he calls for help and two butlers turn up", called is not None and m["stats"]["called"] == 2 and any("BUTLERS" in h for h in m["heard"]), (m["stats"], m["heard"]))
    s.js(f"hurt('{boss['id']}', 5, 'Tester')")
    s.wait(3)
    check("...only once", len(s.js("rgMobs('ants:butler')")) == 2 and man(s)["stats"]["called"] == 2)
    check("he shouts silly things while he fights", any(h not in ("Who let a BUG into my mansion?!", "BUTLERS! Throw this bug out of my house!") for h in man(s)["heard"]), man(s)["heard"])
    # ---- beating him
    before = points(s)
    s.js("P.Tester.runCommand('clear @s')")
    s.js(f"hurt('{boss['id']}', 500, 'Tester')")
    s.wait(1.5)
    m = man(s)
    check("beating the Rich Guy counts one win for the player", m["wins"] == 1 and boss_of(s) is None, m["wins"])
    check("...with a big title and a line in the chat: no colony yet, so 'start a colony and its nest will be made of gold'",
          "You beat the Rich Guy!" in (m["title"] or "") and "first Rich Guy" in (m["said"] or "") and "Start a colony" in m["said"] and "gold" in m["said"], (m["title"], m["said"]))
    row, first = SHOP.EARN["mansion_won"], SHOP.FIRSTS["mansion"]
    # (he is a monster too: the player who struck the last blow also gets a monster's few points, and "first fight won")
    extra = SHOP.EARN["enemy_monster"]["points"] + SHOP.FIRSTS["win"]["points"]
    check(f"...and pays {row['points']} Ant Points, plus {first['points']} the first time (and {extra} for a first monster beaten)",
          points(s) - before == row["points"] + first["points"] + extra, points(s) - before)
    check("the mansion is marked 'beaten' and no new Rich Guy walks in", m["site"]["state"] == 2, m["site"]["state"])
    loot = s.js(f"rgItems({tx}, {ty}, {tz}, 16)")
    have = s.js("have(P.Tester)")
    got = {k: loot.get(k, 0) + have.get(k, 0) for k in ("minecraft:gold_ingot", "minecraft:emerald")}
    check("he drops gold and emeralds", all(lo <= got[item] <= hi for item, lo, hi in T.RICH_GUY_DROPS), got)
    s.wait(3)
    m = man(s)
    check("two seconds later his staff give up and go home", s.js("rgMobs('ants:butler')") == [] and "go home" in (m["said"] or ""), m["said"])
    s.wait(8)
    check("...and he does not come back", boss_of(s) is None and man(s)["stats"]["respawned"] == 0)
    # ---- a new Rich Guy moves in (only when M.MOVE_IN_DAYS says so), and a Rich Guy who vanishes is replaced
    mset(s, "MOVE_IN_DAYS", 1)
    s.cmd("time add 24000")
    moved = until(s, 10, lambda: boss_of(s), every=0.5)
    m = man(s)
    check("with M.MOVE_IN_DAYS 1, a day later a new Rich Guy and new staff have moved in",
          moved is not None and m["site"]["state"] == 1 and len(m["site"]["people"]) == len(p.staff) + 1, (m["site"]["state"], len(m["site"]["people"])))
    mset(s, "MOVE_IN_DAYS", 0)
    s.js("ow.getEntities({type: 'ants:rich_guy'}).forEach((e) => e.remove())")
    again = until(s, 15, lambda: boss_of(s), every=0.5)
    check("a Rich Guy who is simply gone (not beaten) is replaced after a few seconds", again is not None and man(s)["stats"]["respawned"] == 1, man(s)["stats"])
    # ---- no fight, no win
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    s.cmd("kill @e[type=ants:rich_guy]")
    s.wait(2)
    m = man(s)
    check("a Rich Guy who falls without a player having hurt him is nobody's win", m["wins"] == 1 and m["site"]["state"] == 2, (m["wins"], m["site"]["state"]))
    # ---- a player who hurt him but is far away when he falls
    mset(s, "MOVE_IN_DAYS", 1)
    s.cmd("time add 24000")
    moved = until(s, 10, lambda: boss_of(s), every=0.5)
    mset(s, "MOVE_IN_DAYS", 0)
    if moved:
        s.js(f"hurt('{moved['id']}', 10, 'Tester')")
        mset(s, "CREDIT", 3)
        s.wait(0.5)
        s.cmd("kill @e[type=ants:rich_guy]")
        s.wait(2)
        check("a player who hurt him but is not there when he falls gets no win", man(s)["wins"] == 1, man(s)["wins"])
        mset(s, "CREDIT", 40)
    else:
        check("a third Rich Guy moved in", False)


# ---------------------------------------------------------------- part 3: the nest
def snapshot(s, box):
    x0, y0, z0, x1, y1, z1 = box
    out = {}
    for y in range(y0, y1 + 1):
        cells = letters(s.js(f"rgLayer({x0}, {y}, {z0}, {x1 - x0 + 1}, {z1 - z0 + 1})", timeout=60))
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                out[(x, y, z)] = cells[(z - z0) * (x1 - x0 + 1) + (x - x0)]
    return out


def swap_errors(before, after, old, new):
    """What changed between two snapshots that should not have: only `old` walls may turn into `new` (and all of them must)."""
    bad = []
    for pos, a in before.items():
        b = after[pos]
        if a == old:
            if b != new:
                bad.append((pos, a, b))
        elif a == b or {a, b} == {"minecraft:grass_block", "minecraft:dirt"}:
            continue
        elif (a.startswith("ants:") and a not in WALL_IDS) or (b.startswith("ants:") and b not in WALL_IDS):
            continue                        # the colony's own things come and go (messes, eggs, the food pile)
        else:
            bad.append((pos, a, b))
    return bad


def told(m, *words):
    """Was the player told a line (or shown a title) with all these words in it?"""
    return any(all(w in line for w in words) for line in m["told"])


def wait_wall(s, wall, seconds=20):
    return until(s, seconds, lambda: s.dump()["colony"].get("wall") == wall, every=1.0)


def count(snap, block):
    return sum(1 for b in snap.values() if b == block)


def part3(s, c):
    n = Nest(c["nest"])
    cx, cy, cz = n.c["x"], n.c["y"], n.c["z"]
    box = (cx - 14, cy - 2, cz - 14, cx + 14, cy + 8, cz + 14)
    m = man(s)
    check("a new colony has beaten no Rich Guy: its nest is packed mud", m["wins"] == 0 and m["wall"] == MUD and m["queenWins"] == 0, (m["wins"], m["wall"]))
    # things of the player's own, in the room and IN the walls
    chest, own_stone, own_gold, wall_chest, hole = n.at(1, 1), n.at(3, 2), n.at(-3, 1), n.at(1, -3), n.at(2, 3, 1)
    s.cmd(f"setblock {xyz(chest).replace(',', '')} chest")
    s.cmd(f"setblock {xyz(own_stone).replace(',', '')} cobblestone")
    s.cmd(f"setblock {xyz(own_gold).replace(',', '')} gold_block")
    s.cmd(f"setblock {xyz(wall_chest).replace(',', '')} chest")
    s.cmd(f"setblock {xyz(hole).replace(',', '')} air")
    s.wait(1)
    for q in (chest, wall_chest):
        s.js(f"ow.getBlock({{x: {q['x']}, y: {q['y']}, z: {q['z']}}}).getComponent('minecraft:inventory').container.setItem(3, new mc.ItemStack('minecraft:diamond', 7))")
    before = snapshot(s, box)
    mud = count(before, MUD)
    check("the nest is dug out of packed mud (several hundred blocks of it)", mud > 300, mud)

    # ---- the first win: GOLD
    pts0 = points(s)
    mcmd(s, "win")
    m = man(s)
    check("win 1: the title 'You beat the Rich Guy! / Your nest turns to GOLD!' and the line 'your ants are turning the walls of your nest into gold'",
          m["wins"] == 1 and told(m, "You beat the Rich Guy! | Your nest turns to GOLD!") and told(m, "first Rich Guy", "turning the walls of your nest into", "gold"), m["told"])
    check("...and the Ant Points", points(s) - pts0 == SHOP.EARN["mansion_won"]["points"] + SHOP.FIRSTS["mansion"]["points"], points(s) - pts0)
    ok = wait_wall(s, WALL_IDS[0])
    after = snapshot(s, box)
    bad = swap_errors(before, after, MUD, WALL_IDS[0])
    m = man(s)
    check(f"a moment later every packed mud block of the nest is a Golden Nest Wall ({mud} blocks), and nothing else changed", ok and not bad and count(after, WALL_IDS[0]) == mud, bad[:6])
    check("...the script swapped exactly that many, and the queen remembers the colony's win", m["stats"]["swaps"][-1] == {"wins": 1, "wall": WALL_IDS[0], "changed": mud} and m["queenWins"] == 1, m["stats"]["swaps"])
    check("...the player is told loudly: 'Your nest is GOLD!'", "Your nest is GOLD!" in m["title"] and "turned the walls of your nest into gold" in m["said"], (m["title"], m["said"]))
    check("the chest in the royal chamber and the chest the player set INTO a wall still hold their diamonds",
          s.js(f"rgChest({xyz(chest)})") == {"minecraft:diamond": 7} and s.js(f"rgChest({xyz(wall_chest)})") == {"minecraft:diamond": 7})
    check("blocks the player put into the walls are left alone (cobblestone, a real gold block), and the hole they dug stays a hole",
          (TM.block(s, own_stone), TM.block(s, own_gold), TM.block(s, hole)) == ("minecraft:cobblestone", "minecraft:gold_block", "minecraft:air"))
    air0, air1 = count(before, "minecraft:air"), count(after, "minecraft:air")
    check("no hole was opened: the nest has as much air in it as before", air0 == air1, (air0, air1))
    # ---- digging a prize wall out gives mud, not a fortune
    spot = n.at(-3, -1, 1)
    stand(s, n.at(-1, -1)["x"] + 0.5, cy, n.at(-1, -1)["z"] + 0.5)
    s.js("P.Tester.runCommand('clear @s')")
    dug = s.js(f"rgDig('Tester', {xyz(spot)})", timeout=40)
    s.wait(1)
    have = s.js("have(P.Tester)")
    drops = {**dug["drops"]}
    for k, v in have.items():
        drops[k] = drops.get(k, 0) + v
    check("a Golden Nest Wall can be dug out like packed mud...", dug["gone"] and dug["ticks"] < 200, dug)
    check("...and gives one packed mud: no gold, and not the wall block itself",
          drops.get(MUD) == 1 and not any("gold" in k or "nest_wall" in k for k in drops), drops)
    s.cmd(f"setblock {xyz(spot).replace(',', '')} {WALL_IDS[0]}")

    # ---- the second win: the win is the player's at once; the nest follows whenever the colony next looks
    # (A Rich Guy is beaten far from home, where the queen is not loaded. A test world keeps her loaded however far
    #  the test player goes, so the test holds the nest back with M.SYNC instead.)
    mset(s, "SYNC", 0)
    mcmd(s, "win")
    s.wait(7)
    m = man(s)
    check("win 2: counted for the player at once, with 'Go home and look!' (diamond next)", m["wins"] == 2 and told(m, "second Rich Guy", "Go home and look", "diamond"), m["told"][-3:])
    check("...the nest is still gold as long as the colony has not looked (the queen still knows of 1 win)", m["wall"] == WALL_IDS[0] and m["queenWins"] == 1 and m["wantWall"] == WALL_IDS[1], (m["wall"], m["queenWins"]))
    mset(s, "SYNC", 1)
    ok = wait_wall(s, WALL_IDS[1], 20)
    check("...and at the colony's next look (every few seconds while the queen is around) the walls turn to diamond", bool(ok) and man(s)["queenWins"] == 2, s.dump()["colony"].get("wall"))
    snap2 = snapshot(s, box)
    check("...every Golden Nest Wall is a Diamond Nest Wall now, none is left", count(snap2, WALL_IDS[1]) == mud and count(snap2, WALL_IDS[0]) == 0 and count(snap2, MUD) == 0,
          (count(snap2, WALL_IDS[1]), count(snap2, WALL_IDS[0]), count(snap2, MUD)))
    check("...'Your nest is DIAMOND!'", "Your nest is DIAMOND!" in man(s)["title"], man(s)["title"])

    # ---- a room dug later is built of the wall the colony has now; and it follows at the next win
    stand(s, cx + 0.5, cy, cz + 0.5)
    s.cmd("scriptevent ants:points level drink_room 1 Tester")
    room = until(s, 15, lambda: s.dump()["drinks"].get("room"), every=1.0)
    check("the Drink Room can still be dug (a prize wall is not 'something of yours in the way')", room is not None, s.dump()["drinks"])
    if room:
        mid = room["mid"]
        rbox = (mid["x"] - 2, mid["y"] - 1, mid["z"] - 2, mid["x"] + 2, mid["y"] + 3, mid["z"] + 2)
        r1 = snapshot(s, rbox)
        walls = count(r1, WALL_IDS[1])
        check("the new Drink Room has diamond walls, not mud", walls > 60 and count(r1, MUD) == 0, {b: count(r1, b) for b in set(r1.values())})
        mcmd(s, "win")
        ok = wait_wall(s, WALL_IDS[2])
        r2 = snapshot(s, rbox)
        bad = swap_errors(r1, r2, WALL_IDS[1], WALL_IDS[2])
        check("win 3: the nest AND the Drink Room turn to emerald; the cooler, the lamp and the floor stay", ok and not bad and count(r2, WALL_IDS[2]) == walls, bad[:5])
    else:
        mcmd(s, "win")
        wait_wall(s, WALL_IDS[2])
    check("...'Your nest is EMERALD!'", man(s)["wins"] == 3 and "Your nest is EMERALD!" in man(s)["title"], man(s)["title"])
    s.cmd("scriptevent ants:points level rest_room 1 Tester")
    rest = until(s, 15, lambda: s.dump()["sleep"].get("room"), every=1.0)
    check("the Resting Room is dug too", rest is not None)
    if rest:
        mid = rest["mid"]
        rbox = (mid["x"] - 2, mid["y"] - 1, mid["z"] - 2, mid["x"] + 2, mid["y"] + 3, mid["z"] + 2)
        r1 = snapshot(s, rbox)
        walls = count(r1, WALL_IDS[2])
        check("the new Resting Room has emerald walls", walls > 60 and count(r1, MUD) == 0, {b: count(r1, b) for b in set(r1.values())})
    # ---- the scripts are loaded again (what a restart does), then the fourth win
    late = s.ant_errors()
    check("no script or content errors so far", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
    s.cmd("reload")
    s.wait(8)
    s.cmd("scriptevent ants:raid off Tester")
    s.js("(P.Tester = mc.world.getAllPlayers().find((p) => p.name === 'Tester'), 1)")
    s.wait(6)
    m = man(s)
    check("after the scripts are loaded again: still 3 wins, still emerald walls, mansions still switched off",
          m["wins"] == 3 and m["queenWins"] == 3 and m["wall"] == WALL_IDS[2] and m["on"] is False, (m["wins"], m["wall"], m["on"]))
    snap3 = snapshot(s, box)
    check("...and nothing in the nest was changed by loading them", count(snap3, MUD) == 0 and count(snap3, WALL_IDS[1]) == 0, (count(snap3, MUD), count(snap3, WALL_IDS[1])))
    mcmd(s, "win")
    ok = wait_wall(s, WALL_IDS[3])
    snap4 = snapshot(s, box)
    check("win 4: NETHERITE, every wall of the nest and of both new rooms", ok and count(snap4, WALL_IDS[2]) == 0 and count(snap4, WALL_IDS[3]) == count(snap3, WALL_IDS[2]) > mud,
          (count(snap4, WALL_IDS[3]), count(snap3, WALL_IDS[2]), mud))
    check("...the player's chests and blocks are still as they were",
          s.js(f"rgChest({xyz(chest)})") == {"minecraft:diamond": 7} and s.js(f"rgChest({xyz(wall_chest)})") == {"minecraft:diamond": 7}
          and (TM.block(s, own_stone), TM.block(s, own_gold), TM.block(s, hole)) == ("minecraft:cobblestone", "minecraft:gold_block", "minecraft:air"))
    check("the Ant Guide page ticks off the four walls and shows the fifth prize",
          sum(chr(0x2714) in line for line in man(s)["prizes"]) == 4 and T.GOLDEN_SHOP_NAME in man(s)["prizes"][-1], man(s)["prizes"])


# ---------------------------------------------------------------- part 4: the Golden Ant Shop
def shop(s):
    return s.dump()["shop"]


def use_item(s, item, amount=1, hold=0.4):
    s.js(f"hold('Tester', '{item}', {amount})")
    s.wait(0.2)
    s.js("(P.Tester.useItemInSlot(0), 1)")
    s.wait(hold)
    s.js("(P.Tester.stopUsingItem(), 1)")
    s.wait(0.4)


def part4(s, c):
    n = Nest(c["nest"])
    cx, cy, cz = n.c["x"], n.c["y"], n.c["z"]
    stand(s, cx + 1.5, cy, cz + 1.5)
    mcmd(s, f"wins {T.GOLDEN_SHOP_WINS - 1}")
    s.cmd("scriptevent ants:points set 5000 Tester")
    s.wait(1)
    d = shop(s)
    check("four wins: still the plain 'Ant Shop', full prices, no extra page", d["title"] == "Ant Shop" and d["discount"] == 0 and vault_pages(d) == []
          and d["guide"][0].startswith("Ant Shop\n") and d["guide"][1].endswith("/shop"), (d["title"], d["pages"], d["guide"]))
    check("...every tool's next level costs what the table says",
          all(d["quotes"][t["key"]]["cost"] == d["quotes"][t["key"]]["full"] == t["levels"][d["quotes"][t["key"]]["level"]]["price"] for t in SHOP.TOOLS if not d["quotes"][t["key"]]["maxed"]))
    mcmd(s, "buy top_hat")
    m = man(s)
    check("the Rich Guy's Vault is closed until the fifth win", m["buy"] == {"ok": False, "reason": "locked"} and "opens when you have beaten 5" in m["said"], (m["buy"], m["said"]))
    wall_before = s.dump()["colony"].get("wall")
    # ---- the fifth win
    mcmd(s, "win")
    s.wait(3)
    m, d = man(s), shop(s)
    off = T.DISCOUNT
    pct = round(off * 100)
    check("win 5: a big title 'GOLDEN ANT SHOP!' and a chat line about the cheaper prices and the Vault",
          m["wins"] == 5 and m["golden"] and T.GOLDEN_SHOP_NAME.upper() in m["title"] and T.GOLDEN_SHOP_NAME in m["said"] and T.VAULT_NAME in m["said"] and f"{pct}%" in m["said"], (m["title"], m["said"]))
    check("the shop's title is golden: 'Golden Ant Shop' in gold, bold letters", T.GOLDEN_SHOP_NAME in d["title"] and d["title"].startswith(GOLD), d["title"])
    check("...and so is its button in the Ant Guide, with a golden picture", d["guide"][0].startswith(GOLD + T.GOLDEN_SHOP_NAME) and d["guide"][1].endswith("/golden_shop"), d["guide"])
    check(f"...its first lines say everything costs {pct}% less", f"everything costs {pct}% less" in d["body"] and d["discount"] == off, d["body"])
    check("...and it has a new page: Rich Guy's Vault", len(vault_pages(d)) == 1 and T.VAULT_NAME in vault_pages(d)[0], d["pages"])
    bad = []
    for t in SHOP.TOOLS:
        q = d["quotes"][t["key"]]
        if q["maxed"] or q["locked"]:
            continue
        price = t["levels"][q["level"]]["price"]
        if q["full"] != price or q["cost"] != (max(1, jround(price * (1 - off))) if price else 0):
            bad.append((t["key"], price, q["cost"]))
    check(f"every tool costs {pct}% less (and the free mop is still free)", not bad and len(d["quotes"]) == len(SHOP.TOOLS), bad)
    bad = []
    for key, q in d["upgrades"].items():
        up = next(u for u in SHOP.UPGRADES if u["key"] == key)
        if q["maxed"]:
            continue
        price = up["levels"][q["level"]]["price"]
        if q["cost"] != max(1, jround(price * (1 - off))):
            bad.append((key, price, q["cost"]))
    check(f"every colony upgrade costs {pct}% less too", not bad and len(d["upgrades"]) >= 6, bad)
    check("the nest keeps its netherite walls", s.dump()["colony"].get("wall") == wall_before == WALL_IDS[3], (wall_before, s.dump()["colony"].get("wall")))
    # buying at the golden price
    tool = next(t for t in SHOP.TOOLS if t["key"] == "jaws")
    level = d["quotes"]["jaws"]["level"]
    p0 = points(s)
    s.cmd("scriptevent ants:points buy jaws Tester")
    s.wait(1)
    want = max(1, jround(tool["levels"][level]["price"] * (1 - off)))
    check(f"buying Digging Jaws takes the golden price ({want}, not {tool['levels'][level]['price']})", p0 - points(s) == want and shop(s)["quotes"]["jaws"]["level"] == level + 1, p0 - points(s))
    up = next(u for u in SHOP.UPGRADES if u["key"] == "shell")
    p0 = points(s)
    s.cmd("scriptevent ants:points buy shell Tester")
    s.wait(1)
    want = max(1, jround(up["levels"][0]["price"] * (1 - off)))
    check(f"buying the Tough Shell takes the golden price ({want}, not {up['levels'][0]['price']})", p0 - points(s) == want, p0 - points(s))
    # ---- the vault
    m = man(s)
    check("the vault's buttons: four fancy things with their prices", [b.split("\n")[0] for b in m["vault"]] == [v["name"] for v in T.VAULT]
          and all(str(v["price"]) in b for v, b in zip(T.VAULT, m["vault"])), m["vault"])
    s.js("P.Tester.runCommand('clear @s')")
    s.wait(0.3)
    for v in T.VAULT:
        p0 = points(s)
        mcmd(s, f"buy {v['key']}", 0.6)
        m = man(s)
        item = next((i for i in s.js("invFull(P.Tester)") if i["id"] == f"ants:{v['key']}"), None)
        check(f"buying the {v['name']} costs {v['price']} Ant Points and puts it in your pockets" + (" (it stays with you when you are beaten)" if v["keep"] else ""),
              m["buy"]["ok"] and p0 - points(s) == v["price"] and item is not None and item["keep"] == v["keep"] and any(v["text"] in line for line in item["lore"]), (m["buy"], item))
    s.cmd("scriptevent ants:points set 10 Tester")
    s.wait(0.5)
    mcmd(s, "buy golden_cane", 0.6)
    m = man(s)
    check("without enough Ant Points the vault sells nothing", m["buy"]["ok"] is False and m["buy"]["reason"] == "need_points" and m["buy"]["missing"] == 110 and points(s) == 10, m["buy"])
    mcmd(s, "buy diamonds", 0.6)
    check("...and it has no such thing as 'diamonds'", man(s)["buy"]["reason"] == "unknown", man(s)["buy"])
    s.cmd("scriptevent ants:points set 1000 Tester")
    # ---- the Top Hat
    use_item(s, "ants:top_hat")
    m = man(s)
    check("the Top Hat: using it puts it on (the player's ants:hat is true, so every game shows the hat)", m["hat"] is True and s.js("P.Tester.getProperty('ants:hat')") is True and "put your Top Hat on" in m["said"], (m["hat"], m["said"]))
    check("...and it is not used up", s.js("hand('Tester')") == "ants:top_hatx1", s.js("hand('Tester')"))
    use_item(s, "ants:top_hat")
    check("...using it again takes it off", man(s)["hat"] is False and s.js("P.Tester.getProperty('ants:hat')") is False)
    # ---- the Money Rain
    use_item(s, "ants:money_rain")
    m = man(s)
    rain = next(v for v in T.VAULT if v["key"] == "money_rain")
    check("the Money Rain: coins rain for a few seconds and the player is in a party mood (Speed and Jump Boost)",
          0 < m["rain"] <= rain["seconds"] * 20 and m["stats"]["rains"] == 1 and s.js("amp('Tester', 'speed')") == 0 and s.js("amp('Tester', 'jump_boost')") == 1, (m["rain"], m["stats"]["rains"]))
    use_item(s, "ants:money_rain")
    check("...it must rest before it rains again", man(s)["stats"]["rains"] == 1 and s.js("P.Tester.getItemCooldown('ants_money_rain')") > 0, man(s)["stats"]["rains"])
    # ---- the Golden Cane: BONK
    ax, ay, az = 100.5, n.exit["y"], 110.5

    def bonk(item):
        stand(s, ax, ay, az)
        s.js(f"summon('minecraft:pig', {ax}, {ay}, {az + 1.2})")
        s.js(f"hold('Tester', '{item}', 1)")
        s.wait(0.6)
        s.js("(S.from = v3(S.mob.location), P.Tester.attackEntity(S.mob), 1)")
        s.wait(1.5)
        far = s.js("S.mob.isValid ? Math.hypot(S.mob.location.x - S.from[0], S.mob.location.z - S.from[2]) : -1")
        s.js("(S.mob.isValid && S.mob.remove(), 1)")
        return far
    plain, golden = bonk("minecraft:stick"), bonk("ants:golden_cane")
    check("the Golden Cane: a pig hit with it flies three times as far as one hit with a stick (BONK!)", golden > 3 and golden > plain * 3 and man(s)["stats"]["bonks"] == 1, (plain, golden))
    # ---- the Royal Banquet
    banquet = next(v for v in T.VAULT if v["key"] == "royal_banquet")
    stand(s, cx + 1.5, cy, cz + 1.5)
    s.cmd("scriptevent ants:colony food -500 Tester")
    s.wait(0.5)
    check("(the food store is empty)", s.dump()["colony"]["food"] == 0)
    stand(s, ax, ay, az)
    use_item(s, "ants:royal_banquet", 2)
    m = man(s)
    check("the Royal Banquet does nothing far from the queen: 'take it home'", "Take the Royal Banquet home" in m["said"] and s.js("hand('Tester')") == "ants:royal_banquetx2" and s.dump()["colony"]["food"] == 0, m["said"])
    stand(s, cx + 1.5, cy, cz + 1.5)
    use_item(s, "ants:royal_banquet", 2)
    col = s.dump()["colony"]
    # (the queen may lay an egg in that second: 5 food)
    check("next to the queen it fills the food store right up, and one banquet is used",
          col["cap"] - 10 <= col["food"] <= col["cap"] and s.js("hand('Tester')") == "ants:royal_banquetx1" and f"+{col['cap']} food" in man(s)["said"], (col["food"], col["cap"], s.js("hand('Tester')")))
    s.cmd("scriptevent ants:colony food 500 Tester")
    s.wait(0.3)
    use_item(s, "ants:royal_banquet", 1)
    said = man(s)["said"]
    # (...or between filling the store by command and using the banquet)
    check("...a full store does not eat a second one", ("full already" in said and s.js("hand('Tester')") == "ants:royal_banquetx1") or "+5 food" in said or "+2 food" in said or "+7 food" in said, said)
    # ---- a human cannot wear the hat
    s.cmd("scriptevent ants:become human Tester")
    s.wait(2)
    use_item(s, "ants:top_hat")
    check("a human cannot put the little hat on", man(s)["hat"] is False and "Only an ant" in man(s)["said"], man(s)["said"])
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2)
    use_item(s, "ants:top_hat")
    check("(the ant puts it on again)", man(s)["hat"] is True)
    # ---- more wins keep counting; nothing goes backwards
    p0 = points(s)
    mcmd(s, "win")
    s.wait(6)
    m = man(s)
    check("a sixth win counts, pays its Ant Points, and the prizes stay: netherite walls, the Golden Ant Shop",
          m["wins"] == 6 and points(s) - p0 == SHOP.EARN["mansion_won"]["points"] and m["golden"] and m["wall"] == WALL_IDS[3] and "6th Rich Guy" in m["said"], (m["wins"], points(s) - p0, m["wall"], m["said"]))
    # ---- the scripts are loaded again
    late = s.ant_errors()
    check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
    s.log_after_reload = len(s.log)
    s.cmd("reload")
    s.wait(8)
    s.cmd("scriptevent ants:raid off Tester")
    s.js("(P.Tester = mc.world.getAllPlayers().find((p) => p.name === 'Tester'), 1)")
    s.wait(6)
    m, d = man(s), shop(s)
    check("after the scripts are loaded again: 6 wins, the Golden Ant Shop with its discount and its Vault, netherite walls, the hat still on",
          m["wins"] == 6 and m["golden"] and T.GOLDEN_SHOP_NAME in d["title"] and d["discount"] == off and len(vault_pages(d)) == 1 and m["wall"] == WALL_IDS[3] and m["hat"] is True,
          (m["wins"], d["title"], d["pages"], m["wall"], m["hat"]))
    s.cmd("scriptevent ants:points set 500 Tester")
    s.wait(0.5)
    mcmd(s, "buy royal_banquet", 0.6)
    check("...and the Vault still sells", man(s)["buy"]["ok"] is True and points(s) == 500 - banquet["price"], man(s)["buy"])
    # ---- the cheat that sets the wins also takes prizes away again (for trying things out)
    mcmd(s, "wins 0", 2)
    ok = wait_wall(s, MUD)
    m = man(s)
    check("'/scriptevent ants:mansion wins 0' starts again: mud walls, the plain Ant Shop", ok and m["wins"] == 0 and not m["golden"] and shop(s)["title"] == "Ant Shop", (m["wins"], m["wall"]))


# ---------------------------------------------------------------- part 5: the prison and the caged ants
KIND = {sp["id"]: sp for sp in SPECIES}


def beside(cage):
    """A place to stand right next to a cage of the plan (x, y, z of the plan)."""
    x, y, z = cage[:3]
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if (x + dx, y, z + dz) in WALKABLE:
            return (x + dx, y, z + dz)
    return None


def stand_by(s, site, cage, name="Tester"):
    q = beside(cage)
    stand(s, site["x"] + q[0] + 0.5, site["y"] + q[1] + 0.1, site["z"] + q[2] + 0.5, name)


def tap_cage(s, site, cage, name="Tester"):
    """Tap a cage holding a stick (a simulated player with a really empty hand sends no tap at all)."""
    s.js(f"hold('{name}', 'minecraft:stick', 1)")
    s.js(f"use('{name}', {', '.join(map(str, place(site, cage[:3])))})")
    s.wait(0.5)


def cage_state(s, site, cage):
    return s.js(f"blkState({', '.join(map(str, place(site, cage[:3])))}, 'ants:kind')")


def free(s, site, cage, wait=None):
    """Stand by a cage, pick its lock and wait it out. Returns the mansion part of the dump afterwards."""
    stand_by(s, site, cage)
    tap_cage(s, site, cage)
    s.wait((wait if wait is not None else man(s)["M"]["PICK"]) + 1.2)
    return man(s)


def part5(s, c):
    n = Nest(c["nest"])
    cx, cy, cz = n.c["x"], n.c["y"], n.c["z"]
    s.cmd("tickingarea add -64 0 -112 63 0 15 house")
    s.wait(3)
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    stand(s, HERE[0] + 0.5, FLOOR, HERE[1] + 0.5)
    site = build_here(s)
    check("a mansion is built for the prison and the cages", site is not None, man(s)["log"])
    if not site:
        return
    bad = wrong_blocks(s, site)
    check("every block of the plan is there, the prison cell in the cellar and its tunnel too", not bad, {k: (len(v), v[:3]) for k, v in bad.items()})
    cell = G.plan_table()["cell"]
    bricks = [place(site, b) for b in cell["bricks"]]
    wall = [s.js(f"blk({site['x'] + x}, {site['y'] + y}, {site['z'] + z})") for x, y, z in
            [(G.CELL_X[0] - 1, G.CELL_Y, G.CELL_Z[0]), (G.CELL_X[1] + 1, G.CELL_Y, G.CELL_Z[1]), (G.CELL_X[0], G.CELL_Y, G.CELL_Z[0] - 1), (G.CELL_X[0], -G.CELLAR, G.CELL_Z[0])]]
    check("the cell is walled and floored with stone bricks, with two Loose Bricks in its south wall",
          wall == [T.PRISON_WALL] * 4 and [s.js(f"blk({x}, {y}, {z})") for x, y, z in bricks] == ["ants:loose_brick"] * 2, wall)
    check("...and the plan's own check agrees: nobody walks into the cell, and with the bricks out a prisoner walks to the terrace",
          G.CELL_STAND not in WALKABLE and G.CELL_OUT in WALKABLE)
    # ---- the cages of the plan, and of the world
    per_kind, per_floor = {}, {}
    for x, y, z, kind in p.cages:
        per_kind[kind] = per_kind.get(kind, 0) + 1
        floor = 0 if y < 0 else y // G.FH + 1
        per_floor[floor] = per_floor.get(floor, 0) + 1
    check(f"the plan has {len(p.cages)} cages: {T.CAGED_EACH} of each of the ten kinds of ant", len(p.cages) == 50 and per_kind == {sp["id"]: T.CAGED_EACH for sp in SPECIES}, per_kind)
    check("...two in the prison cell and more on every floor going up (6, 8, 10, 12, 12)",
          per_floor == {0: T.CAGES_IN_CELL, **{k + 1: v for k, v in enumerate(T.CAGES_ON_FLOOR)}}, per_floor)
    order = {key: i for i, key in enumerate(T.CAGE_ORDER)}
    mean = {f: sum(order[KIND[k]["key"]] for x, y, z, k in p.cages if (0 if y < 0 else y // G.FH + 1) == f) / per_floor[f] for f in per_floor}
    check("...the commoner kinds downstairs, the rarer ones high up", [mean[f] for f in sorted(mean)] == sorted(mean.values()), mean)
    got = [cage_state(s, site, cage) for cage in p.cages]
    check("in the world every cage is an Ant Cage that shows its own kind of ant", got == [k for *_, k in p.cages], got)
    check("...and no ant is running about yet: the real ant only appears when a cage is opened", s.js("ow.getEntities({tags: ['ants_rescued']}).length") == 0)

    # ---- hurt by something else than the mansion's people: not caught
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    stand(s, HERE[0] + 0.5, FLOOR, HERE[1] + 30.5)
    s.js("setHp(P.Tester, 3)")
    s.js("(P.Tester.applyDamage(1), 1)")
    s.wait(1.5)
    check("a player who is hurt by something else is not caught, however few hearts they have left", man(s)["prisoner"] is None and s.js("hp(P.Tester)") <= 3, man(s)["prisoner"])
    # ---- caught by a butler
    mset(s, "HINT_AFTER", 4)
    s.js("P.Tester.runCommand('clear @s')")
    # (the console's `give` does not take an amount in this version of the test server: put the things in by script)
    for item, amount in (("minecraft:diamond", 5), ("minecraft:bread", 3)):
        s.js(f"(P.Tester.getComponent('inventory').container.addItem(new mc.ItemStack('{item}', {amount})), 1)")
    s.wait(0.5)
    s.js("setHunger(P.Tester, 10)")
    before = s.js("have(P.Tester)")
    s.js("setHp(P.Tester, 6)")
    butler = next(e for e in people(s) if e["kind"] == "butler" and e["floor"] == 1)
    bx, by, bz = butler["at"]
    stand(s, bx + 1.2, by + 0.1, bz)
    caught = until(s, 30, lambda: man(s)["prisoner"], every=0.5)
    m = man(s)
    hurt = s.js("S.playerHurt.slice(-3)")
    check("a butler who brings a player down to two hearts CATCHES them", caught == site["key"] and m["caught"] == 1 and m["stats"]["caught"] == 1, (caught, hurt))
    check("...they are in the prison cell under the mansion", m["site"]["inCell"] and abs(s.js("P.Tester.location.y") - (site["y"] + G.CELL_Y)) < 0.6, s.js("v3(P.Tester.location)"))
    check("...healed to five hearts, alive, with everything they had", s.js("hp(P.Tester)") >= m["M"]["PRISON_HEAL"] and s.js("have(P.Tester)") == before, (s.js("hp(P.Tester)"), s.js("have(P.Tester)")))
    check("...and told so: 'CAUGHT!' and 'A butler caught you! ... Nothing is lost'", told(m, "CAUGHT!") and told(m, "A butler caught you!", "Nothing is lost"), m["told"][-3:])
    s.wait(5)
    check("after a while in the cell comes a hint about the cracked bricks", told(man(s), "Psst!", "cracked"), man(s)["told"][-2:])
    # ---- a caged friend in the cell
    cellmate = p.cages[0]
    pts0, size0 = points(s), s.dump()["colony"]["size"]
    stand(s, site["x"] + G.CELL_STAND[0] - 1 + 0.5, site["y"] + G.CELL_Y + 0.1, site["z"] + G.CELL_STAND[2] + 0.5)
    tap_cage(s, site, cellmate)
    m = man(s)
    check("tapping a cage starts picking its lock", m["pick"] is not None and m["pick"]["kind"] == cellmate[3] and 0 < m["pick"]["left"] <= m["M"]["PICK"] * 20, m["pick"])
    s.wait(m["M"]["PICK"] + 1.2)
    m = man(s)
    sp = KIND[cellmate[3]]
    r = m["rescue"]
    check(f"after {m['M']['PICK']} seconds the cage is open and a {sp['name']} is out: 'Thank you! I am coming with you'",
          cage_state(s, site, cellmate) == 0 and r and r["kind"] == sp["key"] and r["joined"] and told(m, f"<{sp['name']}>", "Thank you! I am coming with you"), (r, m["told"][-3:]))
    check("...it tells the prisoner the way out: 'two bricks in this wall are loose'", told(m, "Psst", "loose"), m["told"][-2:])
    ant = s.js(f"antInfo(E('{r['id']}'))")
    check(f"...the ant is a {sp['name']} of the player's colony: tamed to them, tagged as rescued", ant["type"] == sp["id"] and ant["side"] == "ant_colony" and ant["tame"] is True
          and all(t in ant["tags"] for t in ("ants_colony", "ants_rescued", "ants_coming_home")), ant)
    check("...it follows the player ('follow me')", s.js(f"st('{r['id']}')")["job"] == 0, s.js(f"st('{r['id']}')"))
    row, first = SHOP.EARN["ant_rescued"], SHOP.FIRSTS["rescue"]
    check(f"...the rescue pays {row['points']} Ant Points, and {first['points']} more the first time", points(s) - pts0 == row["points"] + first["points"] and m["rescued"] == 1, points(s) - pts0)
    check("...and the colony has one ant more", s.dump()["colony"]["size"] == size0 + 1, (size0, s.dump()["colony"]["size"]))
    # ---- the way out
    stand(s, site["x"] + G.BRICK[0] + 0.5, site["y"] + G.CELL_Y + 0.1, site["z"] + G.BRICK[2] - 1 + 0.5)
    # (what the player carries now: tapping the cage put the test's stick in the first slot, over the diamonds)
    had = s.js("have(P.Tester)")
    dug = [s.js(f"rgDig('Tester', {x}, {y}, {z})", timeout=40) for x, y, z in bricks]
    check("the two Loose Bricks can be dug out by hand in a moment, and give nothing", all(d["gone"] and d["ticks"] < 60 and not d["drops"] for d in dug) and s.js("have(P.Tester)") == had,
          (dug, had, s.js("have(P.Tester)")))
    check("(still a prisoner while still in the cell)", man(s)["prisoner"] == site["key"])
    ox, oy, oz = place(site, G.CELL_OUT)
    s.js(f"rgGo('Tester', {ox + 0.5}, {oy}, {oz + 0.5})")
    out = until(s, 20, lambda: (lambda f: f if f[0] < 0.8 and abs(f[1]) < 0.7 else None)(s.js(f"rgFar('Tester', {ox + 0.5}, {oy}, {oz + 0.5})")), every=0.4)
    check("the player walks through the hole, along the tunnel and up the cellar stairs to the terrace", out is not None, (s.js("v3(P.Tester.location)"), (ox, oy, oz)))
    s.wait(1.5)
    m = man(s)
    check("...and is free: 'You escaped!'", m["prisoner"] is None and told(m, "You escaped!") and m["stats"]["escapes"] == 1, (m["prisoner"], m["told"][-2:]))
    slow = s.js(f"(E('{butler['id']}').getEffect('slowness')?.amplifier ?? -1)")
    weak = s.js(f"(E('{butler['id']}').getEffect('weakness')?.amplifier ?? -1)")
    check("the mansion's people stand still for about 10 seconds after an escape (they cannot move or hurt)",
          0 < m["calm"] <= m["M"]["CALM"] * 20 and slow == 255 and weak == 255 and m["stats"]["calmed"] >= len(p.staff) // 2, (m["calm"], slow, weak, m["stats"]["calmed"]))
    s.js("(S.playerHurt.length = 0, 1)")
    s.wait(4)
    check("...nobody catches the player again straight away", man(s)["prisoner"] is None and s.js("S.playerHurt") == [], s.js("S.playerHurt"))
    # ---- caught again: the bricks are back; after M.PRISON_MAX seconds they fall out by themselves
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    mset(s, "PRISON_MAX", 6)
    mcmd(s, "catch", 1.5)
    m = man(s)
    check("caught again (the cheat): back in the cell, and the Loose Bricks are back in the wall",
          m["prisoner"] == site["key"] and m["site"]["inCell"] and [s.js(f"blk({x}, {y}, {z})") for x, y, z in bricks] == ["ants:loose_brick"] * 2, m["prisoner"])
    s.wait(7)
    m = man(s)
    check("nobody is ever stuck: after M.PRISON_MAX seconds the bricks fall out by themselves ('CRACK!')",
          [s.js(f"blk({x}, {y}, {z})") for x, y, z in bricks] == ["minecraft:air"] * 2 and told(m, "CRACK!") and m["stats"]["fellOut"] == 1, m["told"][-2:])
    # ---- the scripts are loaded again while the player sits in the cell
    late = s.ant_errors()
    check("no script or content errors so far", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
    s.cmd("reload")
    s.wait(8)
    s.cmd("scriptevent ants:raid off Tester")
    s.js("(P.Tester = mc.world.getAllPlayers().find((p) => p.name === 'Tester'), 1)")
    s.wait(3)
    m = man(s)
    check("after the scripts are loaded again the prisoner is still a prisoner, and the rescued ant is still counted", m["prisoner"] == site["key"] and m["rescued"] == 1 and m["site"]["opened"] == 1,
          (m["prisoner"], m["rescued"], m["site"]["opened"]))
    mcmd(s, "escape", 2.5)
    m = man(s)
    check("'/scriptevent ants:mansion escape' puts a prisoner on the terrace, free", m["prisoner"] is None and s.js(f"rgFar('Tester', {ox + 0.5}, {oy}, {oz + 0.5})")[0] < 1.5, (m["prisoner"], s.js("v3(P.Tester.location)")))
    mcmd(s, "escape", 0.6)
    check("...and tells a player who is not in prison so", "not in a mansion's prison" in man(s)["said"], man(s)["said"])

    # ---- a rescued ant is safe until it is home. (The mansion's people go for ants as they go for players, and a
    #      Ghost Ant has only 6 health: without this the cell's ant was gone before the test got it home.)
    aid = r["id"]
    stand(s, HERE[0] + 0.5, FLOOR, HERE[1] + 12.5)
    s.js(f"E('{aid}').teleport({{x: {HERE[0] + 1.5}, y: {FLOOR}, z: {HERE[1] + 13.5}}})")
    s.wait(1)
    full = s.js(f"hp(E('{aid}'))")
    hit = f"(E('{aid}').applyDamage(1, {{cause: mc.EntityDamageCause.entityAttack}}), hp(E('{aid}')))"
    safe = s.js(hit)
    mset(s, "SAFE", 0)
    s.wait(4)
    bare = s.js(hit)
    mset(s, "SAFE", 1)
    s.wait(1.5)
    check("a rescued ant on its way home cannot be hurt (with M.SAFE 0 the same hit takes a health point)", safe == full and bare == full - 1, (full, safe, bare))
    hits0 = man(s)["stats"]["antHits"]
    # (the player comes along, in Creative: an ant on "follow me" that is put down far from its owner hops straight back)
    b2 = next(e for e in people(s) if e["kind"] == "butler" and e["floor"] == 1)
    stand(s, b2["at"][0] + 3.0, b2["at"][1] + 0.1, b2["at"][2])
    s.js(f"E('{aid}').teleport({{x: {b2['at'][0] + 1.0}, y: {b2['at'][1]}, z: {b2['at'][2]}}})")
    hits = until(s, 30, lambda: (lambda n_: n_ if n_ >= hits0 + 3 else None)(man(s)["stats"]["antHits"]), every=1.0)
    m = man(s)
    alive = s.js(f"(E('{aid}')?.isValid ? hp(E('{aid}')) : -1)")
    check("put down next to a butler, the freed ant is hit again and again (three hits would finish a Ghost Ant) and loses no health",
          hits is not None and alive == bare and m["stats"]["lost"] == [], (hits0, m["stats"]["antHits"], alive, m["stats"]["lost"]))

    # ---- the cages. (The Rich Guy falls, so his staff go home and the rescued ants are not drawn into fights.)
    s.cmd("kill @e[type=ants:rich_guy]")
    s.wait(4)
    check("(the house is empty of staff now)", s.js("rgMobs('ants:butler')") == [] and s.js("rgMobs('ants:rich_guy')") == [])
    first_floor = [c_ for c_ in p.cages if c_[1] == 1]
    top_floor = [c_ for c_ in p.cages if c_[1] == (T.FLOORS - 1) * G.FH + 1]
    # a player with no colony
    s.js(f"spawn('Lone', {HERE[0] + 0.5}, {FLOOR}, {HERE[1] + 4.5}, 'Creative')")
    s.wait(2)
    s.cmd("scriptevent ants:become weaver Lone")
    s.wait(2)
    stand_by(s, site, first_floor[0], "Lone")
    tap_cage(s, site, first_floor[0], "Lone")
    s.wait(man(s)["M"]["PICK"] + 1)
    lone = man(s, "Lone")
    check("an ant with no colony cannot open a cage: 'wants to join a colony. Start yours first'",
          cage_state(s, site, first_floor[0]) == first_floor[0][3] and lone["pick"] is None and "wants to join a colony" in (lone["said"] or ""), lone["said"])
    s.js("P.Lone.teleport({x: 0.5, y: -60, z: 40.5})")
    # walking away while the lock is picked
    stand_by(s, site, first_floor[0])
    tap_cage(s, site, first_floor[0])
    picking = man(s)["pick"]
    stand(s, HERE[0] + 0.5, FLOOR, HERE[1] + 0.5)
    s.wait(man(s)["M"]["PICK"] + 1)
    m = man(s)
    check("walking away while the lock is picked lets go of it: the cage stays shut", picking is not None and m["pick"] is None and cage_state(s, site, first_floor[0]) == first_floor[0][3] and m["stats"]["letGo"] >= 1, (picking, m["stats"]["letGo"]))
    # a cage on the first floor, and one of a rare kind from the top floor
    pts0 = points(s)
    m = free(s, site, first_floor[0])
    a1 = m["rescue"]
    info1 = s.js(f"antInfo(E('{a1['id']}'))")
    check(f"staying close opens it: a {KIND[first_floor[0][3]]['name']} joins the colony ({row['points']} Ant Points; the first-time prize is not paid twice)",
          cage_state(s, site, first_floor[0]) == 0 and a1["joined"] and info1["type"] == first_floor[0][3] and points(s) - pts0 == row["points"] and m["rescued"] == 2, (a1, info1, points(s) - pts0))
    tap_cage(s, site, first_floor[0])
    check("tapping an open cage does nothing", man(s)["pick"] is None and man(s)["rescued"] == 2)
    rare = top_floor[-1]
    m = free(s, site, rare)
    a2 = m["rescue"]
    info2 = s.js(f"antInfo(E('{a2['id']}'))")
    check(f"a cage on the fifth floor holds a rarer kind: a {KIND[rare[3]]['name']} comes out, as that kind",
          a2["joined"] and a2["kind"] == KIND[rare[3]]["key"] and info2["type"] == rare[3] and info2["fam"] == KIND[rare[3]]["key"].replace("trapjaw", "trapjaw"), (a2, info2))
    check("the mansion remembers its three opened cages", man(s)["site"]["opened"] == 3, man(s)["site"]["opened"])
    # ---- the rescued ants keep their kind when the player changes theirs
    s.cmd("scriptevent ants:become bullet Tester")
    s.wait(3)
    workers = [a for a in s.js("ants()") if "ants_colony" in a["tags"]]
    kinds = sorted(a["type"] for a in workers if "ants_rescued" in a["tags"])
    others = {a["type"] for a in workers if "ants_rescued" not in a["tags"]}
    bullet = next(sp_ for sp_ in SPECIES if sp_["key"] == "bullet")["id"]
    check("when the player becomes another kind of ant, the hatched workers change with them and the rescued ants stay what they are",
          others == {bullet} and kinds == sorted([cellmate[3], first_floor[0][3], rare[3]]), (others, kinds))
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2)
    # ---- home: they pick a job
    stand(s, cx + 0.5, cy, cz + 1.5)
    for r_ in (r, a1, a2):
        s.js(f"E('{r_['id']}').teleport({{x: {cx + 1.5}, y: {cy}, z: {cz + 1.5}}})")
    home = until(s, 25, lambda: told(man(s), "rescued ants are home") or told(man(s), "is home"), every=1.0)
    s.wait(6)
    jobs = [s.js(f"st('{r_['id']}')") for r_ in (r, a1, a2)]
    tags = [s.js(f"E('{r_['id']}').getTags().join(',')") for r_ in (r, a1, a2)]
    col = s.dump()["colony"]
    check("at home the rescued ants are welcomed ('are home! They are your workers now') and pick themselves jobs",
          home and all(j and j["job"] in (1, 2, 3, 4) for j in jobs) and not any("coming_home" in t for t in tags) and all("ants_rescued" in t for t in tags), (jobs, tags))
    check("the colony counts them: three more ants than it began with", col["size"] == size0 + 3 and man(s)["queenRescued"] == 3, (size0, col["size"], man(s)["queenRescued"]))
    # ---- a full colony: the ant thanks you and runs home to its own
    m = man(s)
    room = m["room"]
    check(f"a colony may grow {m['M']['RESCUE_OVER']} over its usual size ({room['cap'] - m['M']['RESCUE_OVER']}) with rescued ants", room["cap"] == 15 + m["M"]["RESCUE_OVER"] and room["size"] == col["size"], room)
    mset(s, "RESCUE_OVER", col["size"] - 15)
    pts0 = points(s)
    m = free(s, site, first_floor[1])
    a3 = m["rescue"]
    check("when the colony is that full, a freed ant thanks you and runs home to its own colony instead",
          cage_state(s, site, first_floor[1]) == 0 and a3 and a3["joined"] is False and told(m, "Thank you!", "my own colony") and m["rescued"] == 4, (a3, m["told"][-2:]))
    check(f"...the rescue still pays its {row['points']} Ant Points (and the ant is not taken for a wild ant that was 'spotted')", points(s) - pts0 == row["points"], points(s) - pts0)
    s.wait(4)
    check("...a few seconds later it is gone, and the colony is no bigger", s.js(f"(E('{a3['id']}')?.isValid ?? false)") is False and s.dump()["colony"]["size"] == col["size"],
          s.dump()["colony"]["size"])
    mset(s, "RESCUE_OVER", 20)
    # ---- the scripts are loaded again
    late = s.ant_errors()
    check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
    s.log_after_reload = len(s.log)
    s.cmd("reload")
    s.wait(8)
    s.cmd("scriptevent ants:raid off Tester")
    s.js("(P.Tester = mc.world.getAllPlayers().find((p) => p.name === 'Tester'), 1)")
    s.wait(3)
    stand_by(s, site, first_floor[2])
    m = man(s)
    still = [cage_state(s, site, c_) for c_ in (cellmate, first_floor[0], first_floor[1], rare, first_floor[2])]
    check("after the scripts are loaded again: four rescues, four open cages, and the others still shut",
          m["rescued"] == 4 and m["site"]["opened"] == 4 and still == [0, 0, 0, 0, first_floor[2][3]], (m["rescued"], m["site"]["opened"], still))
    m = free(s, site, first_floor[2])
    check("...and the next cage opens like the others", m["rescue"]["joined"] and m["rescued"] == 5 and cage_state(s, site, first_floor[2]) == 0, m["rescue"])
    check("no rescued ant was lost in all of this", m["stats"]["lost"] == [], m["stats"]["lost"])


def main():
    if 1 in PARTS or 2 in PARTS:
        with AntServer(SERVER, port=PORT) as s:
            try:
                first = s.ant_errors()
                check("the packs load with no content-log errors", not first, "\n   " + "\n   ".join(e[:260] for e in first[:12]))
                setup_house(s)
                site = part1(s) if 1 in PARTS else build_here(s)
                if 2 in PARTS and site:
                    part2(s, site)
                late = s.ant_errors()
                check("no script or content errors during the house and the fight", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
            finally:
                s.cmd("save hold")
    if 3 in PARTS or 4 in PARTS:
        with AntServer(SERVER, port=PORT) as s:
            try:
                s.cmd("gamerule domobspawning false")
                c = s.colony()
                s.cmd("scriptevent ants:raid off Tester")
                s.wait(1)
                check("a weaver ant with a fresh colony on the hill", c["colony"]["has"] and c["colony"]["loaded"], c["colony"])
                if 3 in PARTS:
                    part3(s, c["colony"])
                if 4 in PARTS:
                    part4(s, c["colony"])
                start = getattr(s, "log_after_reload", 0)
                late = [e for e in s.ant_errors() if e in s.log[start:]]
                check("no script or content errors after the scripts were loaded again", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
            finally:
                s.cmd("save hold")
    if 5 in PARTS:
        with AntServer(SERVER, port=PORT) as s:
            try:
                s.cmd("gamerule domobspawning false")
                c = s.colony()
                s.cmd("scriptevent ants:raid off Tester")
                s.wait(1)
                check("a weaver ant with a fresh colony on the hill (for the prison and the cages)", c["colony"]["has"] and c["colony"]["loaded"], c["colony"])
                part5(s, c["colony"])
                start = getattr(s, "log_after_reload", 0)
                late = [e for e in s.ant_errors() if e in s.log[start:]]
                check("no script or content errors after the scripts were loaded again (prison and cages)", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
            finally:
                s.cmd("save hold")
    failed = [n for n, ok in TM.results if not ok]
    print(f"\n{len(TM.results) - len(failed)} of {len(TM.results)} checks passed")
    for n in failed:
        print("  FAILED:", n)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
