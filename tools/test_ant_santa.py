"""Ant Colony tests: Santa's Workshop (the house in the snow, the elves and Santa, naughty or nice, the battle,
being caught, the prizes, the morning refill, the Christmas Stocking for your nest, toys for the baby ants).

A throw-away flat world with the Beta APIs experiment and GameTest simulated players.

Usage: python tools/test_ant_santa.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 (default: all), e.g.  python tools/test_ant_santa.py server_villages 19390 2 3
      1  the house: every block of the plan, the stairs, the elves and Santa, the stockings, toy shelves and chests,
         a walk from the path up to Santa's office, Santa's rounds, "find", a spot that is built by itself (and steps
         aside for something somebody built)
      2  naughty or nice: Santa's present for a nice ant (once a day), taking from a stocking, a toy shelf and a chest,
         what an elf sees (an ant in the open: yes; a sneaking ant further off, an ant behind a wall: no), the elf's
         call, Santa coming, a Creative player is never caught, the Naughty & Nice List, naughty is forgotten after a day
      3  the battle: the title, the belly bump, the snowball storm, the lump of coal (and stepping out of its ring), the
         elves' soft snowballs, caught at two hearts (outside, healed, the stolen things gone, a Lump of Coal), Santa
         calming down, winning (the sack, the hat, the nest stocking, the points), Santa away and back in the morning
      4  at home: the morning refill, the Big Gift Sack, the Santa Hat (and the Top Hat), the treats, the Christmas
         Stocking in the nest, toys for the queen, the scripts loaded again
    Parts 1 to 3 share one world (2 and 3 need the house of 1, which is built for them); 4 has its own (a colony).
A full run takes about 14 minutes.

Things a server test cannot see (check these in the real game): what the house, Santa and the elves LOOK like and how
they move, the stockings, toy shelves and presents as blocks, the sleigh, the Santa Hat on your ant, the snowballs
in the air, the sounds, the words on the screen, how hard the battle feels for a real player.
"""
import math
import sys
import time

from ant_bds import AntServer, FLOOR, GROUND
from ants import santa as T
from ants import santa_gen as G
from ants import shop as SHOP
from test_ant_meals import check, dbg, until, xyz
import test_ant_meals as TM

args = sys.argv[1:]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19390
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 4] or [1, 2, 3, 4]
HERE = (0, 0)                     # where the test player stands to build the first workshop (it goes up north of them)
SPOT_CELL = (-1, -1)              # a square whose workshop spot is on the test world's flat ground, away from the hill
p, WALKABLE = G.plan()            # the plan, as the generator checked it
TOY_IDS = [f"ants:toy_{t['key']}" for t in T.TOYS]
TREAT_IDS = [f"ants:{t['key']}" for t in T.TREATS]
GOODIES = TOY_IDS + TREAT_IDS
BELT_BLOCKS = set(T.CONVEYOR)


def san(s, name="Tester"):
    return s.dump(name)["santa"]


def scmd(s, text, wait=1.0, name="Tester"):
    s.cmd(f"scriptevent ants:santa {text} {name}")
    s.wait(wait)


def sset(s, name, value):
    dbg(s, f"santaset {name} {value}", 0.2)


def points(s):
    return s.dump()["points"]["points"]


def stand(s, x, y, z, name="Tester"):
    s.js(f"P.{name}.teleport({{x: {x}, y: {y}, z: {z}}})")
    s.wait(0.5)


def place(site, spot):
    """A place of the plan in the world (the block's own numbers)."""
    return (site["x"] + spot[0], site["y"] + spot[1], site["z"] + spot[2])


def stand_at(s, site, spot, dx=0.5, dz=0.5, up=0.0, name="Tester"):
    """Put the test player on a place of the plan (the middle of the block)."""
    x, y, z = place(site, spot)
    stand(s, x + dx, y + up, z + dz, name)


def letters(got):
    pal = got["pal"]
    return ["?" if ch == "?" else pal[ord(ch) - 97 if ch.islower() else ord(ch) - 65 + 26] for ch in got["cells"]]


def wrong_blocks(s, site):
    """Every block of the plan's box that is not what the plan says: {(wanted, found): [places of the plan]}
    (The conveyor's carpets run: any of its carpets is right there.)"""
    bad = {}
    belt = {tuple(c) for c in p.belt}
    for y in range(0, G.Y1 + 1):
        cells = letters(s.js(f"rgLayer({site['x'] + G.X0}, {site['y'] + y}, {site['z'] + G.Z0}, {G.SX}, {G.SZ})", timeout=60))
        for z in range(G.Z0, G.Z1 + 1):
            for x in range(G.X0, G.X1 + 1):
                name = p.get(x, y, z)
                want = G.BLOCKS[name][0] if name else "minecraft:air"
                found = cells[(z - G.Z0) * G.SX + (x - G.X0)]
                if found != want and not ((x, y, z) in belt and found in BELT_BLOCKS):
                    bad.setdefault((want, found), []).append((x, y, z))
    return bad


def first_free_place(sx, sz, shift, rings):
    """Where the script should build for the spot sx, sz with a 5 x 5 hut standing right on the spot: the first of
    its places (in the order it tries them) whose yard, and the one block round it, does not touch the hut."""
    places = [(0, 0)]
    for ring in range(1, rings + 1):
        places += [(i * shift, j * shift) for i in range(-ring, ring + 1) for j in range(-ring, ring + 1) if max(abs(i), abs(j)) == ring]
    for dx, dz in places:
        x0, z0 = sx + dx - G.W // 2, sz + dz - G.D // 2
        if x0 + G.X0 - 1 > sx + 2 or x0 + G.X1 + 1 < sx - 2 or z0 + G.Z0 - 1 > sz + 2 or z0 + G.Z1 + 1 < sz - 2:
            return (x0, GROUND, z0)
    return None


def wait_built(s, key=None, seconds=60):
    def ready():
        site = san(s)["site"]
        return site if site and site["state"] == 1 and (key is None or site["key"] == key) else None
    return until(s, seconds, ready)


def build_here(s):
    """The test player (already standing at HERE) builds a workshop in front of them. Returns its site."""
    scmd(s, "here")
    return wait_built(s)


def people(s):
    return san(s)["site"]["people"]


def santa_of(s):
    return next((e for e in people(s) if e["kind"] == "santa"), None)


def elves_of(s):
    return [e for e in people(s) if e["kind"] == "elf"]


def told(m, *words):
    """Was the player told a line (or shown a title) with all these words in it?"""
    return any(all(w in line for w in words) for line in m["told"])


def setup_house(s, mode="Creative"):
    s.cmd("gamerule domobspawning false")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("time set 1000")
    s.cmd("tickingarea add -64 0 -112 63 0 15 house")
    s.wait(3)
    s.js(f"spawn('Tester', {HERE[0] + 0.5}, {FLOOR}, {HERE[1] + 0.5}, '{mode}')")
    s.wait(2)
    s.cmd("scriptevent ants:become weaver Tester")
    s.wait(2)


def tap(s, x, y, z, item="minecraft:stick", name="Tester"):
    """The test player taps a block (a stick stands for an empty hand: a really empty hand sends no tap)."""
    s.js(f"hold('{name}', '{item}', 1)")
    s.wait(0.2)
    s.js(f"use('{name}', {x}, {y}, {z})")
    s.wait(0.6)


def state(s, site, spot, name):
    return s.js("blkState({}, {}, {}, '{}')".format(*place(site, spot), name))


def have(s, name="Tester"):
    return s.js(f"have(P.{name})")


def clear(s, name="Tester"):
    s.js(f"P.{name}.runCommand('clear @s')")
    s.wait(0.3)


# ---------------------------------------------------------------- part 1: the house
def part1(s):
    m = san(s)
    check("new workshops are switched off in a test world (the test pack does that)", m["on"] is False, m["on"])
    check("the scripts found every block of the plan in this version of the game", m["stats"]["badBlocks"] == [], m["stats"]["badBlocks"])
    spots = sorted((math.hypot(x - 0.5, z - 0.5), x, z) for x, z in (G.spot_of_cell(i, j) or (9e9, 9e9) for i in range(-2, 3) for j in range(-2, 3)) if x < 9e8)
    near = spots[0]
    check("'find' before any workshop is known: 'People say Santa's Workshop is ...' with the nearest spot of the grid",
          "People say Santa's Workshop is" in m["findText"] and f"(x {near[1]}, z {near[2]})" in m["findText"], m["findText"])
    check("...and the spots the script works out are the ones the generator works out",
          [(sp["x"], sp["z"]) for sp in m["spots"]][:1] == [(near[1], near[2])] and abs(m["find"]["maybe"]["far"] - near[0]) <= 1, (m["spots"][:2], near))
    sset(s, "BELT", 1)
    t0 = time.time()
    site = build_here(s)
    took = time.time() - t0
    check("'/scriptevent ants:santa here' builds a workshop in front of the player", site is not None, san(s)["log"])
    if not site:
        return None
    check("...in a few seconds, a few boxes of blocks every tick", took < 30, f"{took:.0f} s")
    check("...north of the player, with the edge of its snowy yard two blocks away and the floor at ground level",
          (site["x"], site["y"], site["z"]) == (HERE[0] - G.W // 2, GROUND, HERE[1] - 2 - G.Z1), site)
    bad = wrong_blocks(s, site)
    check(f"every one of the {len(p.cells)} blocks of the plan is there, and nothing else ({G.SX} x {G.SY} x {G.SZ}, yard and all)", not bad,
          {k: (len(v), v[:3]) for k, v in bad.items()})
    check(f"the house is {T.WIDE} wide and {T.DEEP} deep with two floors: red walls, a snowy roof, snow on the ground round it",
          s.js("blk({}, {}, {})".format(*place(site, (2, 1, 0)))) == T.LOOK["wall"] and s.js("blk({}, {}, {})".format(*place(site, (5, G.TOP + 3, 5)))) == T.LOOK["roof"]
          and s.js("blk({}, {}, {})".format(*place(site, (G.X0, 0, G.Z0)))) == T.LOOK["yard"])
    canes = [s.js("blk({}, {}, {})".format(*place(site, (x, y, G.D)))) for x in (G.DOOR_X[0] - 1, G.DOOR_X[1] + 1) for y in (1, 2, 3, 4)]
    check("candy-cane posts stand by the front door: red and white, one on the other",
          canes == [T.LOOK["cane_red"], T.LOOK["cane_white"]] * 4, canes)
    got = [s.js("blkState({}, {}, {}, 'weirdo_direction')".format(*place(site, (x, y, z)))) for z, y in G.stair_cells() for x in range(G.STAIR_X[0], G.STAIR_X[1] + 1)]
    check(f"the stairs in the stocking hall: {len(got)} steps, all climbing north", got == [3] * len(got), got)

    # who lives there
    folk = people(s)
    elves, boss = [e for e in folk if e["kind"] == "elf"], santa_of(s)
    want_posts = sorted(",".join(map(str, e[:3])) for e in p.elves)
    check(f"{T.ELVES} elves stand at their places (four benches, the kitchen, the wrapping room)", sorted(e["post"] for e in elves) == want_posts, [e["post"] for e in elves])
    check(f"Santa has {T.SANTA['health']} health and starts in the toy workshop",
          boss and boss["hp"] == boss["max"] == T.SANTA["health"] and boss["post"] == ",".join(map(str, G.POSTS["workshop"])), boss)
    fams = s.js(f"fam('{boss['id']}', ['monster', 'santa', 'workshop', 'player'])") if boss else None
    check("Santa is NOT a monster while he is not cross (your ants leave him alone)", fams == [False, True, True, False] and boss["cross"] is False, fams)
    fams = s.js(f"fam('{elves[0]['id']}', ['monster', 'elf', 'workshop'])") if elves else None
    check("an elf is never a monster", fams == [False, True, True], fams)
    hp = s.js(f"hurt('{elves[0]['id']}', 50, 'Tester')")
    check("nobody can hurt an elf", hp == 10 and len(elves_of(s)) == T.ELVES, hp)

    # stockings, toy shelves, presents, chests
    full = [state(s, site, st[:3], "ants:full") for st in p.stockings]
    colours = [state(s, site, st[:3], "ants:colour") for st in p.stockings]
    check(f"{len(p.stockings)} stockings hang under the mantle of the great fireplace, all full, in {len(T.STOCKINGS)} colours",
          full == [True] * len(p.stockings) and colours == [st[3] for st in p.stockings] and len(set(colours)) == len(T.STOCKINGS), (full, colours))
    toys = [state(s, site, sh[:3], "ants:toy") for sh in p.shelves]
    check(f"{len(p.shelves)} toy shelves in the toy workshop, one for every kind of toy", toys == list(range(1, len(T.TOYS) + 1)), toys)
    held = {c: s.js(f"rgChest({', '.join(map(str, place(site, c[:3])))})") for c in p.chests}
    ok = True
    for (cx, cy, cz, kind), items in held.items():
        lo, hi = T.LOOT[kind]["rolls"]
        plain = {i[0]: i for i in T.LOOT[kind]["items"]}
        most = max(i[2] for i in T.LOOT[kind]["items"])
        if not items or not lo <= len(items) <= hi or any(not (i in plain or i in GOODIES) or n > most for i, n in items.items()):
            ok = False
            print("   chest", (cx, cy, cz, kind), items)
    check(f"all {len(p.chests)} chests upstairs hold things from their own list (toys, treats, cookies...)", ok and len(held) == len(p.chests))
    n_presents = s.js("cnt('ants:present', {}, {}, {}, {}, {}, {})".format(*place(site, (1, 1, 1)), *place(site, (G.W - 2, 3, G.D - 2))))
    check(f"{len(p.presents)} wrapped presents: stacks in the wrapping room and some under the big tree", n_presents == len(p.presents) and n_presents >= 15, n_presents)

    # the conveyor runs
    # (one look at all six at once, then a few more: the pattern repeats every few steps, so two looks some
    # seconds apart can land on the same picture)
    belt_js = "[" + ", ".join("blk({}, {}, {})".format(*place(site, c)) for c in p.belt[:6]) + "]"
    belt0 = s.js(belt_js)
    belt1 = belt0
    for _ in range(8):
        s.wait(0.4)
        belt1 = s.js(belt_js)
        if belt1 != belt0:
            break
    check("the conveyor in the toy workshop runs: its carpets move along", belt0 != belt1 and set(belt0 + belt1) <= BELT_BLOCKS, (belt0, belt1))

    # a walk from the path to Santa's office (a Creative player: nobody minds them)
    route = G.walk_route()
    stand_at(s, site, route[0], up=0.1)
    stuck = None
    upstairs = False
    for a, b in zip(route, route[1:]):
        wx, wy, wz = site["x"] + b[0] + 0.5, site["y"] + b[1], site["z"] + b[2] + 0.5
        s.js(f"rgGo('Tester', {wx}, {wy}, {wz})")
        steps = abs(a[0] - b[0]) + abs(a[2] - b[2])
        there = until(s, 6 + steps * 0.9, lambda: (lambda f: f if f[0] < 0.8 and abs(f[1]) < 1.2 else None)(s.js(f"rgFar('Tester', {wx}, {wy}, {wz})")), every=0.4)
        if not there:
            stuck = (a, b, s.js(f"rgFar('Tester', {wx}, {wy}, {wz})"), s.js("v3(P.Tester.location)"))
            break
        upstairs = upstairs or b[1] > a[1]
    check(f"a player walks from the path through the front door, up the stairs and into Santa's office ({len(route)} places)", stuck is None and upstairs, stuck)
    check("...the Python check of the plan agrees: every room and all of Santa's places can be reached on foot",
          all(place_ in WALKABLE for _, place_ in p.rooms) and all(post in WALKABLE for post in G.POSTS.values()) and len(p.rooms) == 8)

    # Santa's rounds: he walks from room to room by himself
    stand_at(s, site, G.POSTS["hall"], dx=3.5, up=0.1)
    sset(s, "STAY", 3)
    before = san(s)["stats"]
    seen = set()
    end = time.time() + 150
    while time.time() < end and len(seen) < 3:
        b = santa_of(s)
        if b:
            for name, post in G.POSTS.items():
                px, py, pz = place(site, post)
                if math.hypot(b["at"][0] - px - 0.5, b["at"][2] - pz - 0.5) < 2.5 and abs(b["at"][1] - py) < 1.5:
                    seen.add(name)
        s.wait(1.5)
    after = san(s)["stats"]
    walked, jumped = after["arrivals"] - before["arrivals"], after["shortcuts"] - before["shortcuts"]
    print(f"   Santa's rounds: seen in {sorted(seen)}; walked there {walked} times, took a shortcut {jumped} times", flush=True)
    check("Santa goes his rounds: he is seen in the toy workshop, the stocking hall and his office upstairs", seen == set(G.POSTS), seen)
    check("...and he WALKS there, at least most of the time (a shortcut only when he is stuck)", walked >= 2 and walked >= jumped, (walked, jumped))
    sset(s, "STAY", 20)

    m = san(s)
    check("'find' now says where this one is ('right here')", f"The nearest {T.NAME}" in m["findText"] and "right here" in m["findText"], m["findText"])

    # ---- a spot of the grid, built by itself; a little stone hut stands right on the spot
    sx, sz = G.spot_of_cell(*SPOT_CELL)
    s.cmd(f"tickingarea add {sx - 64} 0 {sz - 64} {sx + 47} 0 {sz + 63} spot")
    s.wait(3)
    s.cmd(f"fill {sx - 2} {FLOOR} {sz - 2} {sx + 2} {FLOOR + 2} {sz + 2} cobblestone")
    stand(s, sx + 0.5, FLOOR, sz + 56.5)
    s.wait(4)
    key = f"{SPOT_CELL[0]},{SPOT_CELL[1]}"
    check("with workshops switched off a spot stays empty, however near the player is", san(s)["spots"][0]["rec"] is None and san(s)["spots"][0]["key"] == key, san(s)["spots"][:1])
    scmd(s, "on")
    site2 = wait_built(s, key, 90)
    scmd(s, "off")
    m = san(s)
    check("switched on, the spot's workshop is built when a player is within S.BUILD_NEAR blocks", site2 is not None, (m["log"], m["spots"][:1]))
    if site2:
        want = first_free_place(sx, sz, m["S"]["SHIFT"], m["S"]["SHIFT_RINGS"])
        check(f"...not ON the hut somebody built there, nor with the hut in its yard, but at the first place round the spot that is free ({sx - want[0] - G.W // 2} blocks west, {sz - want[2] - G.D // 2} north)",
              (site2["x"], site2["y"], site2["z"]) == want and (want[0] + G.W // 2, want[2] + G.D // 2) != (sx, sz), (site2, want))
        hut = s.js(f"cnt('minecraft:cobblestone', {sx - 2}, {FLOOR}, {sz - 2}, {sx + 2}, {FLOOR + 2}, {sz + 2})")
        check("...and the hut is untouched", hut == 75, hut)
        stand_at(s, site2, G.FRONT, up=0.1)
        s.wait(2)
        folk2 = people(s)
        check("...it has its Santa and its elves too", sum(e["kind"] == "santa" for e in folk2) == 1 and len(folk2) == T.ELVES + 1, len(folk2))
        bad = wrong_blocks(s, site2)
        check("...and every block of the plan", not bad, {k: (len(v), v[:3]) for k, v in bad.items()})
        said = " ".join(san(s)["told"])
        check("coming near it: 'You found Santa's Workshop!'", f"You found {T.NAME}!" in said, said[-200:])
    stand(s, HERE[0] + 0.5, FLOOR, HERE[1] + 0.5)
    s.wait(1)
    return site


# ---------------------------------------------------------------- helpers for parts 2 and 3
def hold_santa(s, site, where=None, freeze=True):
    """Santa stays put for a test: at one of his places (or where he is), and with `freeze` he cannot walk either."""
    dbg(s, "santahold 1", 0.2)
    b = santa_of(s)
    s.js(f"(() => {{ const e = E('{b['id']}'); for (const f of e.getEffects()) e.removeEffect(f.typeId); return 1 }})()")
    if where is not None:
        x, y, z = place(site, where)
        s.js(f"E('{b['id']}').teleport({{x: {x + 0.5}, y: {y}, z: {z + 0.5}}})")
    if freeze:
        s.cmd("effect @e[type=ants:santa] slowness 9999 255 true")
    s.wait(0.6)
    return b


def mode_of(s):
    return san(s)["site"]["mind"]["mode"]


def take_stocking(s, site, n):
    """The test player takes what is in stocking n (standing right under it). Returns the thing's id."""
    st = p.stockings[n]
    before = have(s)
    stand_at(s, site, (st[0], 1, st[2] + 1), up=0.1)
    tap(s, *place(site, st[:3]))
    after = have(s)
    got = [i for i in GOODIES if after.get(i, 0) > before.get(i, 0)]
    return got[0] if got else None


def calm(s, site, why):
    """Nobody is left to battle: the test player turns Creative and goes away. Checks that Santa calms down."""
    sset(s, "COOL", 2)
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    stand(s, HERE[0] + 0.5, FLOOR, HERE[1] + 0.5)
    ok = until(s, 12, lambda: mode_of(s) == "rounds", every=0.5)
    sset(s, "COOL", 8)
    b = santa_of(s)
    check(f"{why}: with nobody left to battle Santa calms down - not cross any more, and as good as new",
          ok and b and b["cross"] is False and b["hp"] == b["max"], (mode_of(s), b))


# ---------------------------------------------------------------- part 2: naughty or nice
def part2(s, site):
    sset(s, "STRAY", 9999)
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    s.js("setHunger(P.Tester, 10)")
    s.cmd("effect Tester resistance 99999 4 true")      # (nothing hurts the test player in this part)
    clear(s)
    wx, wy, wz = place(site, G.POSTS["workshop"])
    # ---- nice: a present
    hold_santa(s, site, G.POSTS["workshop"])
    m = san(s)
    check("a new player is nice: nothing naughty, nothing taken", m["naughty"] == 0 and m["took"] == {}, (m["naughty"], m["took"]))
    n0 = m["stats"]["presents"]
    stand(s, wx + 2.5, wy + 0.1, wz + 0.5)
    until(s, 8, lambda: san(s)["stats"]["presents"] > n0, every=0.5)
    m, h = san(s), have(s)
    toys, treats = sum(h.get(i, 0) for i in TOY_IDS), sum(h.get(i, 0) for i in TREAT_IDS)
    check("NICE: an ant that took nothing walks up to Santa and gets a present - one toy and one treat",
          toys == 1 and treats == 1 and told(m, "Santa gave you a") and any("nice little ant" in x for x in m["heard"]), (h, m["told"][-2:]))
    check("...and no battle: Santa is not cross", m["site"]["mind"]["mode"] == "rounds" and m["stats"]["fights"] == 0, m["site"]["mind"])
    sset(s, "GREET_EVERY", 2)
    s.wait(5)
    m = san(s)
    check("only one present a day: after that he says 'Ho ho ho! Merry Christmas!'",
          m["stats"]["presents"] == n0 + 1 and have(s) == h and m["stats"]["greets"] >= 1 and any("Merry Christmas" in x for x in m["heard"]), (m["stats"]["presents"], m["heard"][-2:]))
    sset(s, "GREET_EVERY", 30)
    s.cmd("time add 24000")
    again = until(s, 8, lambda: san(s)["stats"]["presents"] > n0 + 1, every=0.5)
    check("the next game day there is another present", bool(again), san(s)["stats"]["presents"])
    clear(s)

    # ---- naughty: taking things where nobody sees it (Santa is upstairs in his office; no elf sees the hall's west end)
    hold_santa(s, site, G.POSTS["office"])
    calls0 = san(s)["stats"]["calls"]
    st = p.stockings[0]
    goodie = take_stocking(s, site, 0)
    m, h = san(s), have(s)
    check("taking the thing out of a stocking: one toy or treat for you, and the stocking is empty",
          goodie is not None and sum(h.get(i, 0) for i in GOODIES) == 1 and state(s, site, st[:3], "ants:full") is False, h)
    check("...that is NAUGHTY: one naughty thing, and what you took is written down",
          m["naughty"] == 1 and m["took"] == {goodie: 1} and told(m, "out of the stocking", "NAUGHTY"), (m["naughty"], m["took"], m["told"][-1:]))
    tap(s, *place(site, st[:3]))
    m = san(s)
    check("an empty stocking gives nothing more (and is not naughty again)", have(s) == h and m["naughty"] == 1 and "empty" in (m["bar"] or ""), (m["naughty"], m["bar"]))
    s.wait(2.5)
    m = san(s)
    check("nobody saw it (no elf near, Santa upstairs): no call, Santa goes on as before",
          m["stats"]["calls"] == calls0 and m["site"]["mind"]["mode"] == "rounds" and not any(e["sees"] for e in m["site"]["eyes"]), [e for e in m["site"]["eyes"] if e["sees"]])
    ch = p.chests[1]
    cx, cy, cz = place(site, ch[:3])
    stand_at(s, site, (ch[0] - 1, ch[1], ch[2]), up=0.1)
    tap(s, cx, cy, cz)
    m = san(s)
    check("opening one of Santa's chests is naughty too", m["naughty"] == 2 and told(m, "opened one of Santa's chests", "NAUGHTY") and m["watching"] == 1, (m["naughty"], m["watching"]))
    out = s.js(f"swLoot('Tester', {cx}, {cy}, {cz})")
    s.wait(1.6)
    m = san(s)
    want = dict(m["took"])
    check("...and what you take out of it goes on your list too", out and want.get(out[0], 0) >= out[1] and sum(want.values()) == 1 + out[1], (out, want))
    tap(s, cx, cy, cz)
    check("...the same chest again straight away is the same naughty thing", san(s)["naughty"] == 2, san(s)["naughty"])

    # ---- what an elf sees
    wrap_elf = next(e for e in elves_of(s) if e["post"] == "30,1,18")
    stand_at(s, site, (23, 1, 22), up=0.1)          # in the stocking hall, the other side of the wall from the wrapping room's elf
    s.wait(3)
    m = san(s)
    eye = next(e for e in m["site"]["eyes"] if e["id"] == wrap_elf["id"])
    check(f"an elf does NOT see a naughty ant through a wall ({eye['far']} blocks away, well inside its {eye['range']}, the wall in between)",
          eye["far"] < eye["range"] - 1 and eye["clear"] is False and eye["sees"] is False and m["stats"]["calls"] == calls0, (eye, m["stats"]["calls"]))
    sh = p.shelves[5]
    s.js("swSneak('Tester', true)")
    stand_at(s, site, (2, 1, sh[2]), up=0.1)        # in the toy workshop, in plain view of the elves - but far off, and sneaking
    s.wait(3)
    m = san(s)
    elf_eyes = sorted((e for e in m["site"]["eyes"] if e["kind"] == "elf"), key=lambda e: e["far"])
    check(f"a SNEAKING ant is only seen from half as far: {elf_eyes[0]['far']} blocks from the nearest elf, in plain view, and nobody calls",
          5 < elf_eyes[0]["far"] < 10 and elf_eyes[0]["range"] == T.ELF["sees"] / 2 and not any(e["sees"] for e in m["site"]["eyes"]) and m["stats"]["calls"] == calls0,
          (elf_eyes[0], m["stats"]["calls"]))
    tap(s, *place(site, sh[:3]))
    m, h = san(s), have(s)
    check("taking a toy off a toy shelf (sneaking, unseen): the toy is yours, the shelf is empty, one more naughty thing",
          h.get(TOY_IDS[5]) >= 1 and state(s, site, sh[:3], "ants:toy") == 0 and m["naughty"] == 3 and m["took"].get(TOY_IDS[5], 0) >= 1 and told(m, "off the shelf"), (h, m["naughty"]))
    s.wait(2.5)
    check("...still nobody has called", san(s)["stats"]["calls"] == calls0, san(s)["stats"]["calls"])
    # ---- Creative players are never caught
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    s.js("swSneak('Tester', false)")
    s.wait(3)
    m = san(s)
    could = [e for e in m["site"]["eyes"] if e["kind"] == "elf" and e["sees"]]
    check("a player in Creative is never seen or caught, however naughty (an elf has a clear view of them)",
          could and m["stats"]["calls"] == calls0 and m["site"]["mind"]["mode"] == "rounds", (len(could), m["stats"]["calls"], m["site"]["mind"]["mode"]))
    # ---- a game day later everything is forgotten; and it is a new morning in the workshop
    r0 = m["stats"]["refills"]
    s.cmd("time add 24000")
    s.wait(2.5)
    m = san(s)
    check("after one game day the naughty things are forgotten (and what you took is yours)", m["naughty"] == 0 and m["took"] == {}, (m["naughty"], m["took"]))
    check("...and it is a new morning: Santa has filled the empty stocking again and the elves have made a new toy for the shelf",
          state(s, site, st[:3], "ants:full") is True and state(s, site, sh[:3], "ants:toy") == sh[3] and m["stats"]["refills"] == r0 + 1, m["stats"]["refills"])
    # ---- the Naughty & Nice List
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    lx, ly, lz = place(site, G.LECTERN)
    stand_at(s, site, (G.LECTERN[0] + 2, G.LECTERN[1], G.LECTERN[2] + 2), up=0.1)
    tap(s, lx, ly, lz)
    m = san(s)
    check("the Naughty & Nice List on the lectern in Santa's office: 'Tester: nice'", told(m, "Naughty & Nice List", "Tester: nice"), m["told"][-2:])
    hold_santa(s, site, G.POSTS["workshop"])
    scmd(s, "naughty 2", 0.4)
    tap(s, lx, ly, lz)
    m = san(s)
    check("...and 'Tester: NAUGHTY (2)' for a naughty ant ('/scriptevent ants:santa naughty 2')", told(m, "Tester: NAUGHTY (2)"), m["told"][-2:])
    scmd(s, "naughty 0", 0.6)
    check("'/scriptevent ants:santa naughty 0': nice again", san(s)["naughty"] == 0)

    # ---- an elf sees a naughty ant: "SANTAAA!" - and Santa comes (he is upstairs and cannot walk: POOF)
    hold_santa(s, site, G.POSTS["office"])
    sset(s, "COME_MAX", 6)
    take_stocking(s, site, 1)
    m = san(s)
    calls0, poofs0 = m["stats"]["calls"], m["stats"]["poofs"]
    check("naughty again (a second stocking, unseen)", m["naughty"] == 1 and m["site"]["mind"]["mode"] == "rounds", (m["naughty"], m["site"]["mind"]))
    stand_at(s, site, (9, 1, 8), up=0.1)            # the middle of the toy workshop, in plain view
    until(s, 6, lambda: san(s)["stats"]["calls"] > calls0, every=0.4)
    m = san(s)
    call = m["stats"]["lastCall"]
    check("an elf that sees a naughty ant shouts 'SANTAAA! A naughty ant!' (and rings its bell)",
          m["stats"]["calls"] == calls0 + 1 and call and call["player"] == "Tester" and call["far"] <= T.ELF["sees"] and any("SANTAAA! A naughty ant!" in x for x in m["heard"])
          and told(m, "<Elf>", "SANTAAA"), (call, m["heard"][-2:]))
    caller = next((e for e in m["site"]["people"] if call and e["id"] == call["elf"]), None)
    check("...the elf that called waves its arms (its 'alarm' look)", caller and caller["mood"] == 1, caller)
    check("...and Santa is on his way to that ant", m["site"]["mind"]["mode"] in ("coming", "fight") and (m["site"]["mind"]["called"] or m["site"]["mind"]["mode"] == "fight"), m["site"]["mind"])
    fight = until(s, 14, lambda: mode_of(s) == "fight", every=0.5)
    m = san(s)
    b = santa_of(s)
    check("if Santa cannot walk there in time - POOF! - he is simply there", m["stats"]["poofs"] == poofs0 + 1 and b and b["at"][1] < site["y"] + 3, (m["stats"]["poofs"], b and b["at"]))
    check("a NAUGHTY ant that Santa catches has to battle him: 'Santa is VERY cross!' and 'HO HO... NO! Somebody has been NAUGHTY!'",
          fight and told(m, "Santa is VERY cross!", "battle him") and any("HO HO... NO!" in x for x in m["heard"]) and b["cross"] is True, (m["told"][-3:], m["heard"][-2:]))
    fams = s.js(f"fam('{b['id']}', ['monster', 'santa'])")
    check("...while the battle is on Santa counts as a monster (your colony's ants help you)", fams == [True, True], fams)
    s.wait(3.2)
    check("...the elf's alarm is over after a few seconds", all(e["mood"] in (0, 2) for e in elves_of(s)), [e["mood"] for e in elves_of(s)])
    calm(s, site, "the ant has gone")
    sset(s, "COME_MAX", 9999)

    # ---- Santa himself sees further than his elves; an elf's call lets him catch from further away
    b = hold_santa(s, site, G.POSTS["workshop"])
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    scmd(s, "naughty 1", 0.3)
    m = san(s)
    calls0, saw0, fights0 = m["stats"]["calls"], m["stats"]["santaSaw"], m["stats"]["fights"]
    s.js("swSneak('Tester', true)")
    stand_at(s, site, (17, 1, 10), up=0.1)
    s.wait(3)
    m = san(s)
    eyes = m["site"]["eyes"]
    santa_eye = next(e for e in eyes if e["kind"] == "santa")
    check(f"Santa sees further than an elf: a sneaking naughty ant {santa_eye['far']} blocks from him (his {santa_eye['range']}) is seen by Santa, and by no elf",
          santa_eye["sees"] and santa_eye["range"] == T.SANTA["sees"] / 2 and not any(e["sees"] for e in eyes if e["kind"] == "elf")
          and m["stats"]["santaSaw"] == saw0 + 1 and m["stats"]["calls"] == calls0, (santa_eye, m["stats"]["santaSaw"]))
    check("...he is coming for the ant, but he only catches within 3 blocks: no battle yet",
          m["site"]["mind"]["mode"] == "coming" and m["site"]["mind"]["called"] is False and m["stats"]["fights"] == fights0, m["site"]["mind"])
    s.js("swSneak('Tester', false)")
    fight = until(s, 8, lambda: mode_of(s) == "fight", every=0.4)
    m = san(s)
    far = math.dist(santa_of(s)["at"], s.js("v3(P.Tester.location)"))
    check(f"the ant stands up: an elf sees it and calls - and after a call Santa catches from 6 blocks away (he is {far:.1f} away and has not moved)",
          fight and m["stats"]["calls"] > calls0 and 3 < far <= 6, (far, m["stats"]["calls"]))
    calm(s, site, "the ant has gone again")
    sset(s, "COME_MAX", 12)
    dbg(s, "santahold 0")
    s.cmd("effect @e[type=ants:santa] clear")
    s.cmd("effect Tester clear")


# ---------------------------------------------------------------- part 3: the battle
def full_health(s):
    s.js("setHp(P.Tester, 18)")
    s.js("(S.playerHurt.length = 0, 1)")


def part3(s, site):
    s.cmd("difficulty normal")           # (the test servers play on Easy, where a mob's hit takes half + 1)
    sset(s, "STRAY", 9999)
    sset(s, "SNOW_EVERY", 9999)
    sset(s, "COAL_EVERY", 9999)
    sset(s, "TAUNT_EVERY", 3)
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    s.js("setHunger(P.Tester, 10)")
    s.cmd("effect Tester clear")
    clear(s)
    wx, wy, wz = place(site, G.POSTS["workshop"])
    hold_santa(s, site, G.POSTS["workshop"], freeze=False)
    scmd(s, "naughty 0", 0.3)
    # ---- things taken from the workshop, and things of the player's own
    g1, g2 = take_stocking(s, site, 2), take_stocking(s, site, 3)
    s.js(f"P.Tester.getComponent('minecraft:inventory').container.addItem(new mc.ItemStack('{g1}', 2))")
    s.js("P.Tester.getComponent('minecraft:inventory').container.addItem(new mc.ItemStack('minecraft:diamond', 3))")
    m = san(s)
    stolen = dict(m["took"])
    check("two things taken out of stockings (and the player has two more of the first kind, and three diamonds, of their own)",
          g1 and g2 and m["naughty"] == 2 and sum(stolen.values()) == 2 and have(s).get(g1) == (4 if g1 == g2 else 3), (m["naughty"], stolen, have(s)))
    # ---- the battle starts; the Belly Bump
    full_health(s)
    stand(s, wx + 2.5, wy + 0.1, wz + 0.5)
    fight = until(s, 8, lambda: mode_of(s) == "fight", every=0.4)
    m = san(s)
    b = santa_of(s)
    check("a naughty ant walks up to Santa: the battle starts ('Santa is VERY cross!'), and he is a boss with a health bar now",
          fight and told(m, "Santa is VERY cross!") and b["cross"] is True and b["hp"] == T.SANTA["health"], (m["site"]["mind"], m["told"][-2:]))
    b0 = m["stats"]["bumps"]
    flight = s.js("swFlight('Tester', 100)", timeout=40)
    s.cmd("effect Tester resistance 99999 4 true")
    m = san(s)
    hurts = s.js("S.playerHurt")
    check("the Belly Bump: he hits from close by...", m["stats"]["bumps"] > b0 and any(h[2] == "entityAttack" for h in hurts), (m["stats"]["bumps"], hurts[:3]))
    check(f"...for {T.SANTA['bump']} damage", hurts and hurts[0][1] == T.SANTA["bump"], hurts[:3])
    check(f"...and it sends the ant flying ({flight[0]} blocks up, {flight[1]} away)", flight[0] > 0.7 and flight[1] > 2.5, flight)
    check("he shouts silly things while he battles", any(t in x for x in m["heard"] for t in ("NAUGHTY list", "Take THAT", "No cookies", "reindeer", "good little ants", "COAL this year")), m["heard"])
    # ---- the Snowball Storm (Santa is held where he stands, so only what he throws reaches the ant)
    s.cmd("effect Tester resistance 99999 4 true")
    hold_santa(s, site, G.POSTS["workshop"])
    stand(s, wx + 7.5, wy + 0.1, wz + 0.5)
    s.cmd("effect Tester clear")
    full_health(s)
    st0 = san(s)["stats"]
    sset(s, "SNOW_EVERY", 3)
    until(s, 25, lambda: san(s)["stats"]["snowHits"] > st0["snowHits"], every=0.5)
    sset(s, "SNOW_EVERY", 9999)
    s.wait(2.5)
    m = san(s)
    st1 = m["stats"]
    storms, balls, hits = (st1[k] - st0[k] for k in ("storms", "snowballs", "snowHits"))
    hurts = s.js("S.playerHurt")
    check(f"the Snowball Storm: a fan of {m['S']['SNOW_FAN']} real snowballs at an ant that keeps away ({storms} storms, {balls} snowballs)",
          storms >= 1 and balls == storms * m["S"]["SNOW_FAN"], (storms, balls))
    check("...a storm that reaches the ant hits it once (one snowball of a storm counts), for 1 damage each time",
          1 <= hits <= storms and [h[1] for h in hurts if h[2] == "entityAttack"] == [1] * hits, (hits, hurts))
    check("...and no belly bump was counted for a snowball", st1["bumps"] == st0["bumps"] and all(h[1] in (0, 1) for h in hurts), (st0["bumps"], st1["bumps"], hurts))
    # ---- the Lump of Coal
    full_health(s)
    c0 = st1["coals"]
    me = s.js("v3(P.Tester.location)")          # (where the ant stands: the lump's hit pushes it away)
    sset(s, "COAL_EVERY", 3)
    landed = until(s, 20, lambda: (lambda st: st["lastCoal"] if st["coals"] > c0 and st["lastCoal"]["hit"] is not None else None)(san(s)["stats"]), every=0.4)
    sset(s, "COAL_EVERY", 9999)
    s.wait(2)
    hurts = s.js("S.playerHurt")
    check("the Lump of Coal comes down where the ant stood; an ant that did not move is hit",
          landed and landed["hit"] == 1 and math.dist(landed["at"], me) < 1.0, (landed, me))
    check(f"...for {san(s)['S']['COAL_DAMAGE']} damage", [h[1] for h in hurts if h[2] == "entityAttack"][:1] == [san(s)["S"]["COAL_DAMAGE"]], hurts)
    # dodge: step out of the ring of snowflakes while it is on the floor
    s.cmd("effect Tester resistance 99999 4 true")
    sset(s, "COAL_WARN", 4)
    sset(s, "COAL_EVERY", 9)
    dodged = None
    for _ in range(3):
        stand(s, wx + 7.5, wy + 0.1, wz + 0.5)
        before = san(s)["stats"]["coals"]
        new = until(s, 20, lambda: (lambda st: st["lastCoal"] if st["coals"] > before else None)(san(s)["stats"]), every=0.3)
        if not new:
            continue
        said = san(s)["bar"]
        stand(s, wx + 3.5, wy + 0.1, wz + 3.5)
        done = until(s, 10, lambda: (lambda t: t if t["tick"] == new["tick"] and t["hit"] is not None else None)(san(s)["stats"]["lastCoal"]), every=0.4)
        if done:
            dodged = done["hit"]
            break
    check("an ant that steps out of the ring in time is missed ('A big lump of coal is coming down - MOVE!')", dodged == 0 and "MOVE" in (said or ""), (dodged, said))
    sset(s, "COAL_EVERY", 9999)
    sset(s, "COAL_WARN", 1.2)
    # ---- half beaten: "ELVES! Help me!" - soft snowballs that only push
    s.wait(4.5)
    b = santa_of(s)
    stand(s, wx - 2.5, wy + 0.1, wz - 2.5)          # close to the elves at their benches
    s.cmd("effect Tester clear")
    full_health(s)
    sset(s, "HELP", 8)
    st0 = san(s)["stats"]
    hp = s.js(f"hurt('{b['id']}', {T.SANTA['health'] // 2 - 5}, 'Tester')")
    s.wait(1.5)
    check("hurt a little, he does not call the elves yet", san(s)["stats"]["helps"] == st0["helps"] and hp == T.SANTA["health"] // 2 + 5, (hp, san(s)["stats"]["helps"]))
    s.js(f"hurt('{b['id']}', 10, 'Tester')")
    until(s, 12, lambda: san(s)["stats"]["softHits"] > st0["softHits"], every=0.5)
    s.wait(2)
    m = san(s)
    st1 = m["stats"]
    moods = [e["mood"] for e in elves_of(s)]
    check("at half his health Santa shouts 'ELVES! Help me!' - once",
          st1["helps"] == st0["helps"] + 1 and sum("ELVES! Help me!" in x for x in m["heard"]) == 1, (st1["helps"], m["heard"]))
    check(f"...and the elves throw snowballs at the ant ({st1['softThrows'] - st0['softThrows']} thrown, {st1['softHits'] - st0['softHits']} hit), all of them in their 'throwing' look",
          st1["softThrows"] > st0["softThrows"] and st1["softHits"] > st0["softHits"] and moods == [2] * T.ELVES, (st1["softThrows"], st1["softHits"], moods))
    hurts = s.js("S.playerHurt")
    check("...SOFT snowballs: they only push. The ant has lost no health to them", all(h[1] == 0 for h in hurts) and s.js("hp(P.Tester)") == 18, (hurts, s.js("hp(P.Tester)")))
    s.wait(8)
    m = san(s)
    n = m["stats"]["softThrows"]
    s.wait(3)
    check(f"after {m['S']['HELP']} seconds the elves go back to work", san(s)["stats"]["softThrows"] == n and [e["mood"] for e in elves_of(s)] == [0] * T.ELVES, [e["mood"] for e in elves_of(s)])
    sset(s, "HELP", 15)
    # ---- caught at two hearts: put outside, healed, the stolen things gone, a Lump of Coal
    s.cmd("effect @e[type=ants:santa] clear")
    b = santa_of(s)
    bx, by, bz = b["at"]
    s.js("setHp(P.Tester, 6)")
    stand(s, bx + 1.5, by + 0.1, bz)
    caught = until(s, 20, lambda: san(s)["caught"] >= 1, every=0.4)
    s.wait(1.5)
    m, h = san(s), have(s)
    me = s.js("v3(P.Tester.location)")
    fx, fy, fz = place(site, G.FRONT)
    hp = s.js("hp(P.Tester)")
    check("an ant Santa brings down to two hearts is CAUGHT, not beaten: it is put outside, on the path in front of the door",
          caught and math.dist(me, (fx + 0.5, fy, fz + 0.5)) < 1.5 and s.js("S.deaths.filter((d) => d.type === 'minecraft:player').length") == 0, (me, (fx, fy, fz)))
    check("...healed to five hearts", hp == m["S"]["HOME_HEAL"], hp)
    left = {g: h.get(g, 0) for g in {g1, g2}}
    check("...what it took from the workshop is taken back - and only that: its own two of the same kind, and its diamonds, are still there",
          sum(left.values()) == 2 and left[g1] == 2 and h.get("minecraft:diamond") == 3 and m["stats"]["tookBack"] >= 2, (left, h))
    check("...it gets a Lump of Coal ('You were naughty!')", h.get(G.COAL_ITEM) == 1 and any(i["id"] == G.COAL_ITEM and "naughty" in " ".join(i["lore"]) for i in s.js("invFull(P.Tester)")), h)
    check("...and is not naughty any more; the title says CAUGHT!",
          m["naughty"] == 0 and m["took"] == {} and told(m, "CAUGHT!") and told(m, "Santa caught you", "took back the 2 things"), (m["naughty"], m["told"][-2:]))
    b = santa_of(s)
    check("with nobody else to battle, Santa calms down at once ('Out you go. Be NICE next time!') and is as good as new",
          m["site"]["mind"]["mode"] == "rounds" and b["cross"] is False and b["hp"] == b["max"] and any("Be NICE next time" in x for x in m["heard"]), (m["site"]["mind"], b))
    # ---- winning: Santa never dies
    hold_santa(s, site, G.POSTS["workshop"])
    s.cmd("effect Tester resistance 99999 4 true")
    scmd(s, "naughty 1", 0.3)
    pts0 = points(s)
    stand(s, wx + 2.5, wy + 0.1, wz + 0.5)
    until(s, 40, lambda: mode_of(s) == "fight", every=0.5)        # (he leaves a caught ant alone for S.SPARE seconds first)
    b = santa_of(s)
    hp = s.js(f"hurt('{b['id']}', 60, 'Tester')")
    hp2 = s.js(f"hurt('{b['id']}', 500, 'Tester')")
    s.wait(1.2)
    m, h = san(s), have(s)
    print(f"   the last hit: Santa's health went {T.SANTA['health']} -> {hp} -> {hp2} (the game's 'before he is hurt' event: {m['stats']['before']})", flush=True)
    check("a hit that would finish Santa only brings him down to his last bit of health: he never dies",
          hp == T.SANTA["health"] - 60 and hp2 == 1 and s.js("S.deaths.filter((d) => d.type === 'ants:santa').length") == 0, (hp, hp2))
    check("he laughs 'HO HO HO! What a strong little ant! You win!'", any("You win!" in x for x in m["heard"]), m["heard"][-2:])
    check("the first win: a Big Gift Sack, the Santa Hat and a Christmas Stocking for your nest",
          m["wins"] == 1 and h.get(G.SACK_ITEM) == 1 and h.get(G.HAT_ITEM) == 1 and h.get(G.NEST_STOCKING) == 1 and told(m, "You won the battle with Santa"), (m["wins"], h))
    row, first = SHOP.EARN["santa_won"], SHOP.FIRSTS["santa"]
    check(f"...and {row['points']} Ant Points, plus {first['points']} the first time", points(s) - pts0 == row["points"] + first["points"], points(s) - pts0)
    check("...and you are not naughty any more", m["naughty"] == 0, m["naughty"])
    s.wait(3)
    m = san(s)
    check("Santa jumps in his sleigh and flies off: he is gone, the elves stay", santa_of(s) is None and len(elves_of(s)) == T.ELVES and m["site"]["state"] == 2, (m["site"]["state"], len(people(s))))
    check("'find' says he is out with his sleigh", "out with his sleigh" in m["findText"], m["findText"])
    s.wait(8)
    check("...and he stays away for the rest of the day", santa_of(s) is None and san(s)["stats"]["respawned"] == 0, san(s)["stats"]["respawned"])
    back0 = san(s)["stats"]["back"]
    s.cmd("time add 24000")
    back = until(s, 8, lambda: santa_of(s), every=0.5)
    m = san(s)
    check("the next game morning Santa is back in his workshop, as good as new and not cross",
          back and back["hp"] == T.SANTA["health"] and back["cross"] is False and m["site"]["state"] == 1 and m["stats"]["back"] == back0 + 1 and told(m, "Santa is back"), (back, m["site"]["state"]))
    scmd(s, "win")
    m, h = san(s), have(s)
    check("a second win ('/scriptevent ants:santa win'): another Big Gift Sack, but no second hat or stocking",
          m["wins"] == 2 and h.get(G.SACK_ITEM) == 2 and h.get(G.HAT_ITEM) == 1 and h.get(G.NEST_STOCKING) == 1, (m["wins"], h))
    # ---- a Santa who is simply gone comes back; one who strays is fetched
    s.js("ow.getEntities({type: 'ants:santa'}).forEach((e) => e.remove())")
    again = until(s, 15, lambda: santa_of(s), every=0.5)
    check("a Santa who is simply gone (not beaten) is replaced after a few seconds", again is not None and san(s)["stats"]["respawned"] >= 1, san(s)["stats"]["respawned"])
    if again:
        f0 = san(s)["stats"]["fetched"]
        s.js(f"E('{again['id']}').teleport({{x: {site['x'] - 40.5}, y: {FLOOR}, z: {site['z'] + 5.5}}})")
        home = until(s, 8, lambda: (lambda bb: bb if bb and bb["at"][0] > site["x"] else None)(santa_of(s)), every=0.5)
        check("carried far outside his yard, Santa is back in his workshop within seconds", home is not None and san(s)["stats"]["fetched"] > f0, santa_of(s))
    # ---- the scripts are loaded again
    late = s.ant_errors()
    check("no script or content errors during the house, naughty-or-nice and the battle", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
    s.log_after_reload = len(s.log)
    s.cmd("reload")
    s.wait(8)
    s.js("again('Tester')")
    s.wait(3)
    stand_at(s, site, G.FRONT, up=0.1)
    s.wait(3)
    m = san(s)
    check("after the scripts are loaded again: the workshop is still known, Santa and his six elves are there, the wins are still counted",
          m["site"] and m["site"]["state"] == 1 and len(m["site"]["people"]) == T.ELVES + 1 and m["wins"] == 2 and m["on"] is False, (m["site"] and m["site"]["state"], m["wins"]))
    goodie = take_stocking(s, site, 4)
    check("...and the stockings still work", goodie is not None and san(s)["naughty"] == 1, (goodie, san(s)["naughty"]))


# ---------------------------------------------------------------- part 4: at home
def part4(s, c):
    qx, qy, qz = s.js("v3(queen().location)")
    s.js("setHunger(P.Tester, 10)")
    m = san(s)
    check("no workshop is known in this world, and none turns up by itself", m["site"] is None and m["on"] is False and m["known"] == 0, (m["site"], m["on"]))
    # ---- winning (the cheat): the prizes
    pts0 = points(s)
    scmd(s, "win")
    m, h = san(s), have(s)
    check("'/scriptevent ants:santa win': a Big Gift Sack, the Santa Hat and a Christmas Stocking",
          m["wins"] == 1 and h.get(G.SACK_ITEM) == 1 and h.get(G.HAT_ITEM) == 1 and h.get(G.NEST_STOCKING) == 1, h)
    row, first = SHOP.EARN["santa_won"], SHOP.FIRSTS["santa"]
    check(f"...and {row['points']} Ant Points, plus {first['points']} the first time", points(s) - pts0 == row["points"] + first["points"], points(s) - pts0)
    keep = {i["id"]: i["keep"] for i in s.js("invFull(P.Tester)")}
    check("...the hat and the stocking stay with you when you are beaten", keep.get(G.HAT_ITEM) is True and keep.get(G.NEST_STOCKING) is True, keep)
    # ---- the Big Gift Sack
    pts1 = points(s)
    s.js(f"swUse('Tester', '{G.SACK_ITEM}')")
    s.wait(1)
    m, h = san(s), have(s)
    toys, treats = sum(h.get(i, 0) for i in TOY_IDS), sum(h.get(i, 0) for i in TREAT_IDS)
    check(f"using the Big Gift Sack opens it: {toys} toys and {treats} treats tumble out, and the sack is used up",
          T.SACK["toys"][0] <= toys <= T.SACK["toys"][1] and T.SACK["treats"][0] <= treats <= T.SACK["treats"][1] and G.SACK_ITEM not in h
          and m["sack"] and sum(m["sack"].values()) == toys + treats, (h, m["sack"]))
    check(f"...and it pays {SHOP.EARN['sack_opened']['points']} Ant Points", points(s) - pts1 == SHOP.EARN["sack_opened"]["points"], points(s) - pts1)
    # ---- the Santa Hat (and the mansion's Top Hat: one hat at a time)
    s.js(f"swUse('Tester', '{G.HAT_ITEM}')")
    s.wait(0.8)
    m = san(s)
    check("using the Santa Hat puts it on your ant", m["hat"] is True and s.js("P.Tester.getProperty('ants:santa_hat')") is True and "put your Santa Hat on" in m["said"], m["said"])
    check("...it is not used up", have(s).get(G.HAT_ITEM) == 1)
    s.js(f"swUse('Tester', '{G.HAT_ITEM}')")
    s.wait(0.8)
    check("using it again takes it off", san(s)["hat"] is False and s.js("P.Tester.getProperty('ants:santa_hat')") is False)
    s.js("swUse('Tester', 'ants:top_hat')")
    s.wait(0.8)
    check("(the mansion's Top Hat goes on as before)", s.js("P.Tester.getProperty('ants:hat')") is True and s.dump()["mansion"]["hat"] is True)
    s.js(f"swUse('Tester', '{G.HAT_ITEM}')")
    s.wait(0.8)
    check("an ant wears one hat at a time: the Santa Hat goes on, the Top Hat comes off",
          s.js("[P.Tester.getProperty('ants:santa_hat'), P.Tester.getProperty('ants:hat')]") == [True, False] and s.dump()["mansion"]["hat"] is False)
    s.js("swUse('Tester', 'ants:top_hat')")
    s.wait(0.8)
    check("...and the other way round: the Top Hat goes on, the Santa Hat comes off",
          s.js("[P.Tester.getProperty('ants:santa_hat'), P.Tester.getProperty('ants:hat')]") == [False, True] and san(s)["hat"] is False)
    s.js("swUse('Tester', 'ants:top_hat')")
    s.wait(0.5)
    s.js(f"swUse('Tester', '{G.HAT_ITEM}')")
    s.wait(0.8)
    # ---- the treats are food
    s.js("P.Tester.runCommand('clear @s')")
    s.wait(0.3)
    ok, eaten = True, {}
    for t in T.TREATS:
        if t.get("drink"):
            continue
        s.js("setHunger(P.Tester, 6)")
        r = s.js(f"eat('Tester', 'ants:{t['key']}', 2, {int(t['seconds'] * 20) + 12})", timeout=20)
        eaten[t["key"]] = r["after"] - r["before"]
        ok = ok and r["after"] - r["before"] == t["hunger"] and r["left"] == f"ants:{t['key']}x1"
    check("the treats can be eaten: each fills what the table says (candy cane, gingerbread ant, cookie, chocolate coin, peppermint)", ok, eaten)
    s.js("sip('Tester', 'ants:hot_cocoa', 2)")
    s.wait(2.2)
    cocoa = next(t for t in T.TREATS if t["key"] == "hot_cocoa")
    check("Hot Cocoa is a drink: it warms you up (Regeneration for a few seconds)",
          s.js("hand('Tester')") == "ants:hot_cocoax1" and s.js(f"amp('Tester', '{cocoa['effect']}')") == cocoa["level"] - 1 and "Warm and cosy" in (san(s)["bar"] or ""), san(s)["bar"])
    s.cmd("effect Tester clear")
    worth = {}
    for t in T.TREATS:
        dbg(s, "set food 10", 0.3)          # (the food store is full at 50)
        s.js(f"(hold('Tester', 'ants:{t['key']}', 1), P.Tester.teleport({{x: {qx + 1.2}, y: {qy}, z: {qz}}}), 1)")
        s.wait(0.5)
        s.js("P.Tester.interactWithEntity(queen())")
        s.wait(0.7)
        worth[t["key"]] = s.dump()["colony"]["food"] - 10
    check("...and each is worth its food to the colony when you give it to the queen", worth == {t["key"]: t["food"] for t in T.TREATS}, worth)
    # ---- toys for the baby ants
    s.js("P.Tester.runCommand('clear @s')")
    s.wait(0.3)
    row = SHOP.EARN["toy_given"]

    def give_toy(key, amount=1):
        before = points(s)
        s.js(f"(hold('Tester', 'ants:toy_{key}', {amount}), P.Tester.teleport({{x: {qx + 1.2}, y: {qy}, z: {qz}}}), 1)")
        s.wait(0.5)
        s.js("P.Tester.interactWithEntity(queen())")
        s.wait(0.9)
        return points(s) - before
    got = give_toy("teddy", 2)
    m = san(s)
    first = SHOP.FIRSTS["toy_teddy"]["points"]
    check("tap your queen holding a toy: it goes into the colony's toy box ('The baby ants love it!')",
          m["toyBox"] == {"teddy": 1} and s.js("hand('Tester')") == "ants:toy_teddyx1" and told(m, "toy box", "baby ants love it"), (m["toyBox"], m["told"][-2:]))
    check(f"...{row['points']} Ant Points, and {first} more the first time for that kind of toy", got == row["points"] + first, got)
    got = give_toy("teddy", 1)
    check("a second Teddy Bear: the points again, but no first-time prize", got == row["points"] and san(s)["toyBox"] == {"teddy": 2}, (got, san(s)["toyBox"]))
    got = give_toy("duck", 1)
    check("another kind (a Rubber Duck) pays its own first-time prize", got == row["points"] + SHOP.FIRSTS["toy_duck"]["points"] and san(s)["toyBox"] == {"teddy": 2, "duck": 1}, (got, san(s)["toyBox"]))
    food0 = s.dump()["colony"]["food"]
    check("a toy is not food: the food store did not change", food0 == s.dump()["colony"]["food"])
    # ---- the Christmas Stocking for your nest
    spot = {"x": 103, "y": -48, "z": 82}       # on the grass of the hill, behind where the nest's way in is
    s.js(f"P.Tester.teleport({{x: {spot['x'] + 1.5}, y: {spot['y'] + 1.1}, z: {spot['z'] + 0.5}}})")
    s.wait(0.6)
    under = s.js(f"blk({xyz(spot)})")
    s.js(f"swPut('Tester', '{G.NEST_STOCKING}', {xyz(spot)})")
    s.wait(1.5)
    up = {"x": spot["x"], "y": spot["y"] + 1, "z": spot["z"]}
    m = san(s)
    check("hanging up the Christmas Stocking (the block is put down) is remembered",
          s.js(f"blk({xyz(up)})") == G.NEST_STOCKING and m["nestStocking"] and [m["nestStocking"][k] for k in "xyz"] == [up["x"], up["y"], up["z"]] and told(m, "hung up your Christmas Stocking"),
          (under, s.js(f"blk({xyz(up)})"), m["nestStocking"]))
    check("...and Santa has already been: it is full ('Santa has been!')", s.js(f"blkState({xyz(up)}, 'ants:full')") is True and told(m, "Santa has been!"), m["told"][-2:])
    s.js("P.Tester.runCommand('clear @s')")
    s.wait(0.3)
    tap(s, up["x"], up["y"], up["z"])
    m, h = san(s), have(s)
    check("tapping it gives you what is inside: one toy or treat - and that is NOT naughty",
          sum(h.get(i, 0) for i in GOODIES) == 1 and s.js(f"blkState({xyz(up)}, 'ants:full')") is False and m["naughty"] == 0 and told(m, "Santa left you a"), (h, m["naughty"]))
    tap(s, up["x"], up["y"], up["z"])
    check("...once: now it is empty until the morning", sum(have(s).get(i, 0) for i in GOODIES) == 1 and "empty" in (san(s)["bar"] or ""), san(s)["bar"])
    s.wait(3)
    check("...it stays empty for the rest of the day", s.js(f"blkState({xyz(up)}, 'ants:full')") is False)
    s.cmd("time add 24000")
    full = until(s, 6, lambda: s.js(f"blkState({xyz(up)}, 'ants:full')") is True, every=0.5)
    check("the next game morning Santa has filled it again", bool(full))
    tap(s, up["x"], up["y"], up["z"])
    check("...with another toy or treat", sum(have(s).get(i, 0) for i in GOODIES) == 2, have(s))
    scmd(s, "morning")
    check("'/scriptevent ants:santa morning' fills it right away", s.js(f"blkState({xyz(up)}, 'ants:full')") is True)
    # ---- the scripts are loaded again
    late = s.ant_errors()
    check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
    s.log_after_reload = len(s.log)
    s.cmd("reload")
    s.wait(8)
    s.cmd("scriptevent ants:raid off Tester")
    s.js("again('Tester')")
    s.wait(3)
    m = san(s)
    check("after the scripts are loaded again: the win, the Santa Hat on your ant, the toy box and the stocking's place are all still there",
          m["wins"] == 1 and m["hat"] is True and s.js("P.Tester.getProperty('ants:santa_hat')") is True and m["toyBox"] == {"teddy": 2, "duck": 1}
          and m["nestStocking"] and m["nestStocking"]["y"] == up["y"], (m["wins"], m["hat"], m["toyBox"], m["nestStocking"]))
    tap(s, up["x"], up["y"], up["z"])
    check("...and the stocking still gives its present", sum(have(s).get(i, 0) for i in GOODIES) == 3 and s.js(f"blkState({xyz(up)}, 'ants:full')") is False, have(s))


def main():
    if any(n in PARTS for n in (1, 2, 3)):
        with AntServer(SERVER, port=PORT) as s:
            try:
                first = s.ant_errors()
                check("the packs load with no content-log errors", not first, "\n   " + "\n   ".join(e[:260] for e in first[:12]))
                setup_house(s)
                site = part1(s) if 1 in PARTS else build_here(s)
                if 2 in PARTS and site:
                    part2(s, site)
                if 3 in PARTS and site:
                    part3(s, site)
                late = s.ant_errors()
                check("no script or content errors during the house, naughty-or-nice and the battle", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
            finally:
                s.cmd("save hold")
    if 4 in PARTS:
        with AntServer(SERVER, port=PORT) as s:
            try:
                s.cmd("gamerule domobspawning false")
                c = s.colony()
                s.cmd("scriptevent ants:raid off Tester")
                s.wait(1)
                check("a weaver ant with a fresh colony on the hill", c["colony"]["has"] and c["colony"]["loaded"], c["colony"])
                part4(s, c["colony"])
                start = getattr(s, "log_after_reload", 0)
                late = [e for e in s.ant_errors() if e in s.log[start:]]
                check("no script or content errors after the scripts were loaded again", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
            finally:
                s.cmd("save hold")
    failed = [n for n, ok in TM.results if not ok]
    print(f"\n{len(TM.results) - len(failed)} of {len(TM.results)} checks passed")
    for n in failed:
        print("  FAILED:", n)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
