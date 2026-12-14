"""Ant Colony tests: fast-food restaurants (the building, the trays, the cook and sneaking, the soda
machine, getting in as an ant, and where a restaurant may be built).

A throw-away flat world, the Beta APIs experiment and a GameTest simulated player who is a weaver ant.
Restaurants are built with `/scriptevent ants:restaurant here` and by setting restaurant-spot blocks down.

Usage: python tools/test_ant_restaurants.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 6 (default: all), e.g.  python tools/test_ant_restaurants.py server_stone 19370 3
      1  the building, turned all four ways, and its cook
      2  trays: taking food, empty trays, filling up again, biting
      3  the cook: standing and sneaking, hiding, the shoo (push, lid, no damage), the cook cannot be hurt or moved
      4  the soda machine with and without a Drink Room to pour from
      5  an ant-sized player walks in through the door and through the ant hole, and reaches a tray
      6  restaurant spots: built on flat dry ground only; the find / fill / remove commands; the smell
A full run takes about 6 minutes.

Things a server test cannot see (check these in the real game): what the building, the trays, the soda
machine and the cook look like, the cook's arm waving, the sounds, the words on the screen and the guide page.
"""
import sys
import time

from ant_bds import AntServer, FLOOR, GROUND
from ants import restaurants as T
from ants import restaurants_gen as G

args = sys.argv[1:]
SERVER = args[0] if args else "server_stone"
PORT = int(args[1]) if len(args) > 1 else 19370
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 6] or [1, 2, 3, 4, 5, 6]
GOLD, RESET = chr(0xA7) + "6", chr(0xA7) + "r"
SX, SY, SZ = G.plan_size()
OUT = [(0, 1), (-1, 0), (0, -1), (1, 0)]            # which way the door looks for turn 0, 1, 2, 3
YAW = {(0, 1): 0, (-1, 0): 90, (0, -1): 180, (1, 0): -90}
LETTER_BLOCK = {**{ch: (b if isinstance(b, str) else b[0]) for ch, b in T.LEGEND.items()}, ".": "minecraft:air",
                **{ch: G.TRAY_BLOCK[t["meal"]] for ch, t in G.LETTER_TRAY.items()}}
TRAY_AT = {(x, y, z): G.LETTER_TRAY[ch] for ch in G.LETTER_TRAY for x, y, z in G.find(ch)}   # plan place -> tray row
COOK_AT, GRILL_AT, SODA_AT = G.find("@")[0], G.find("X")[0], G.find("S")[0]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 90 else ''}", flush=True)


def dbg(s, text, wait=0.4):
    s.cmd(f"scriptevent ants:debug {text} Tester")
    s.wait(wait)


def rest_cmd(s, text, wait=1.0):
    s.cmd(f"scriptevent ants:restaurant {text} Tester")
    s.wait(wait)


def info(s):
    return s.dump()["restaurants"]


def until(s, seconds, fn, every=1.0):
    end = time.time() + seconds
    while True:
        v = fn()
        if v:
            return v
        if time.time() >= end:
            return None
        s.wait(every)


# ---- the plan, turned (worked out here again, on purpose, to check the script's sums)
def turn(r, lx, lz):
    return [(lx, lz), (SZ - 1 - lz, lx), (SX - 1 - lx, SZ - 1 - lz), (lz, SX - 1 - lx)][r]


def at(site, place):
    dx, dz = turn(site["r"], place[0], place[2])
    return {"x": site["x"] + dx, "y": site["y"] + place[1], "z": site["z"] + dz}


def span(r):
    return (SZ, SX) if r % 2 else (SX, SZ)


def xyz(p):
    return f"{p['x']}, {p['y']}, {p['z']}"


def mid(p, up=0.0):
    return {"x": p["x"] + 0.5, "y": p["y"] + up, "z": p["z"] + 0.5}


def kind(box, i):
    """The block type of cell i of a boxOf() answer ("?" = not loaded)."""
    ch = box["cells"][i]
    return "?" if ch == "?" else box["pal"][ord(ch) - 97 if ch.islower() else ord(ch) - 65 + 26]


def wrong_blocks(s, site):
    """Every block of the building that is not what the plan says: [(plan place, wanted, found), ...]"""
    w, d = span(site["r"])
    got = s.js(f"boxOf({site['x']}, {site['y']}, {site['z']}, {site['x'] + w - 1}, {site['y'] + SY - 1}, {site['z'] + d - 1})", timeout=60)

    def found(p):
        i = (p["y"] - site["y"]) * w * d + (p["z"] - site["z"]) * w + (p["x"] - site["x"])
        return kind(got, i)
    bad = []
    for ly, layer in enumerate(T.PLAN):
        for lz, row in enumerate(layer):
            for lx, ch in enumerate(row):
                if ch == " ":
                    continue
                want, have_ = LETTER_BLOCK[ch], found(at(site, (lx, ly, lz)))
                if want != have_:
                    bad.append(((lx, ly, lz), want, have_))
    return bad


def stand(s, p, up=0.0, name="Tester"):
    """Put a test player in the middle of a block."""
    s.js(f"P.{name}.teleport({{x: {p['x'] + 0.5}, y: {p['y'] + up}, z: {p['z'] + 0.5}}})")
    s.wait(0.5)


def pos(s, name="Tester"):
    x, y, z = s.js(f"v3(P.{name}.location)")
    return {"x": x, "y": y, "z": z}


def flat(a, b):
    return ((a["x"] - b["x"]) ** 2 + (a["z"] - b["z"]) ** 2) ** 0.5


def sneak(s, on):
    s.js(f"P.Tester.isSneaking = {'true' if on else 'false'}")
    s.wait(0.2)


def tap(s, p):
    """The test player taps a block (holding a stick: a really empty hand sends no tap at all)."""
    s.js("hold('Tester', 'minecraft:stick', 1)")
    s.js(f"use('Tester', {xyz(p)})")
    s.wait(0.6)


def have(s):
    """What the test player carries, apart from the stick and the things every ant has."""
    return {k: v for k, v in s.js("have(P.Tester)").items() if k not in ("minecraft:stick", "ants:guide") and not k.startswith("ants:power_")}


def state(s, p, name):
    return s.js(f"blkState({xyz(p)}, '{name}')")


def blk(s, p):
    return s.js(f"blk({xyz(p)})")


def build_here(s, x, z, d):
    """Stand at x, z looking along d and ask for a restaurant. Returns the script's own account of the site."""
    stand(s, {"x": x, "y": FLOOR, "z": z})
    s.js(f"P.Tester.setRotation({{x: 0, y: {YAW[d]}}})")
    s.wait(0.4)
    rest_cmd(s, "here", 2.0)
    return info(s)


def quiet(s, on=True):
    """quiet: the cook sees nobody (for tests that are about something else)."""
    dbg(s, f"restset SEE {0 if on else 7}", 0.2)
    dbg(s, f"restset SNEAK_SEE {0 if on else 2}", 0.2)


# ---------------------------------------------------------------- part 1: the building
def part1(s, S):
    d = info(s)
    spots = [[p["x"], p["z"]] for p in d["spots"]]
    mine = sorted(([cx * 16 + 8, cz * 16 + 8] for cx, cz in (G.spot_chunk(gx, gz) for gx in (-1, 0, 1) for gz in (-1, 0, 1))),
                  key=lambda p: (p[0] + 0.5 - 0.5) ** 2 + (p[1] + 0.5 - 0.5) ** 2)[:4]
    check("the script and the generator agree where restaurant spots are", sorted(spots) == sorted(mine), f"{spots} {mine}")

    sites = {}
    for (x, z), look in zip(((8, 0), (44, 4), (8, 44), (40, 40)), OUT):
        r = OUT.index((-look[0], -look[1]))               # the door looks back at the player
        d = build_here(s, x, z, look)
        door = turn(r, T.DOOR[0], T.DOOR[2])
        want = {"x": x + 3 * look[0] - door[0], "y": GROUND, "z": z + 3 * look[1] - door[1], "r": r}
        site = d["site"] and {k: d["site"][k] for k in "xyzr"}
        sites[r] = site
        bad = wrong_blocks(s, want)
        cooks = s.js(f"cooks({xyz(mid(at(want, COOK_AT)))}, 12)")
        post = mid(at(want, COOK_AT))
        ok_cook = len(cooks) == 1 and abs(cooks[0][1] - post["x"]) < 0.3 and abs(cooks[0][3] - post["z"]) < 0.3 and abs(cooks[0][2] - post["y"]) < 0.3
        check(f"`here` builds a whole restaurant, door toward the player (turn {r})", site == want and not bad,
              f"site {site} want {want}; {len(bad)} wrong blocks {bad[:6]}; said {d['said']}")
        check(f"...with one cook at the grill (turn {r})", ok_cook and d["cook"] and d["cook"]["home"] == {**at(want, GRILL_AT), "r": r},
              f"{cooks} post {post} home {d['cook'] and d['cook']['home']}")
        ring = s.js(f"liquidIn({want['x'] - 1}, {GROUND}, {want['z'] - 1}, {want['x'] + span(r)[0]}, {FLOOR + 3}, {want['z'] + span(r)[1]})")
        if ring:
            check(f"no water in or round it (turn {r})", False, ring)
    d = info(s)
    check("the world remembers all four", d["known"] == 4, d["known"])
    S["site"] = sites[2]          # the first one: the door looks north, at world spawn
    S["sites"] = sites


# ---------------------------------------------------------------- part 2: trays
def part2(s, S):
    site = S["site"]
    quiet(s)
    dbg(s, "restset REFILL 100000")
    rest_cmd(s, "fill", 0.6)
    s.js("P.Tester.runCommand('clear @s')")
    stand(s, at(site, (4, 1, 5)))
    got, after = {}, {}
    for place, tray in TRAY_AT.items():
        p = at(site, place)
        before = have(s).get("ants:" + tray["meal"], 0)
        tap(s, p)
        got[place] = (tray["meal"], have(s).get("ants:" + tray["meal"], 0) - before)
        after[place] = (blk(s, p), state(s, p, "ants:food"))
    check("there are seven trays, one for every meal (French fries twice)",
          len(TRAY_AT) == 7 and {t["meal"] for t in TRAY_AT.values()} == {m["key"] for m in G.MEALS}, list(TRAY_AT))
    check("tapping a full tray gives its meal",
          all(TRAY_AT[k]["take"][0] <= n <= TRAY_AT[k]["take"][1] for k, (_, n) in got.items()), got)
    check("...and leaves the tray standing, empty", all(b == G.TRAY_BLOCK[TRAY_AT[k]["meal"]] and f == 0 for k, (b, f) in after.items()), after)
    first = next(iter(TRAY_AT))
    carried = have(s)
    tap(s, at(site, first))
    d = info(s)
    check("tapping an empty tray gives nothing and says so", have(s) == carried and "empty" in (d["bar"] or ""), f"{have(s)} {d['bar']}")
    s.wait(10)
    check("an empty tray stays empty until its time", all(state(s, at(site, k), "ants:food") == 0 for k in TRAY_AT))
    dbg(s, "restset REFILL 1")
    t0 = time.time()
    back = until(s, 40, lambda: all(state(s, at(site, k), "ants:food") == 1 for k in TRAY_AT), 2)
    check("trays fill up again by themselves", back, f"{time.time() - t0:.0f}s {[state(s, at(site, k), 'ants:food') for k in TRAY_AT]}")
    dbg(s, "restset REFILL 100000")
    # biting a tray (starting to break it) takes the food as well; the tray never breaks
    p = at(site, (4, 2, 3))
    s.js("P.Tester.runCommand('clear @s')")
    s.js(f"P.Tester.breakBlock({{x: {p['x']}, y: {p['y']}, z: {p['z']}}})")
    s.wait(2.5)
    s.js("P.Tester.stopBreakingBlock()")
    s.wait(0.3)
    check("biting a tray takes the food too, and the tray does not break",
          have(s).get("ants:hot_dog", 0) == 1 and blk(s, p) == "ants:tray_hot_dog" and state(s, p, "ants:food") == 0,
          f"{have(s)} {blk(s, p)} food {state(s, p, 'ants:food')}")
    stand(s, outside(site))
    quiet(s, False)


# ---------------------------------------------------------------- part 3: the cook
SHOO_LINES = ["Shoo, ant!", "Out of my kitchen, little ant!", "No ants on the counter! Shoo!", "Shoo, shoo! Those fries are not for ants!"]


def outside(site, far=3):
    door = at(site, T.DOOR)
    return {"x": door["x"] + far * OUT[site["r"]][0], "y": door["y"], "z": door["z"] + far * OUT[site["r"]][1]}


def part3(s, S):
    site = S["site"]
    quiet(s)
    for name, value in (("WARN", 3), ("CALM", 2), ("COVER", 20), ("REFILL", 100000)):
        dbg(s, f"restset {name} {value}", 0.2)
    rest_cmd(s, "fill", 0.6)
    s.js("P.Tester.runCommand('clear @s')")
    stand(s, outside(site))
    s.wait(2.5)
    s.js("S.playerHurt.length = 0")
    hp0 = s.js("hp(P.Tester)")
    kitchen = at(site, (2, 1, 2))          # in the kitchen aisle, three blocks from the cook, nothing in between
    burger = at(site, (2, 2, 1))           # the hamburger tray on the shelf right beside that spot...
    salad = at(site, (2, 2, 3))            # ...and the salad tray on the counter, just as near on the other side
    door = mid(at(site, T.DOOR))

    # sneaking: not seen from three blocks
    sneak(s, True)
    stand(s, kitchen)
    quiet(s, False)
    shooed0 = info(s)["shooed"]
    s.wait(5)
    d = info(s)
    here = pos(s)
    check("a SNEAKING ant three blocks from the cook is not noticed",
          d["shooed"] == shooed0 and not d["cook"]["sees"] and d["cook"]["inside"] and abs(d["cook"]["far"] - 3) < 0.2 and flat(here, mid(kitchen)) < 0.3,
          f"shooed {d['shooed']} cook {d['cook']} at {here}")
    tap(s, burger)
    check("...and can pinch the hamburger", have(s).get("ants:hamburger", 0) == 1, have(s))
    rest_cmd(s, "fill", 0.4)

    # standing up at the very same spot: looked at, then shooed
    sneak(s, False)
    seen = until(s, 2.5, lambda: (lambda d: d["watched"] and d)(info(s)), 0.2)
    shoo = until(s, 8, lambda: (lambda d: d["shooed"] > shooed0 and d)(info(s)), 0.4)
    line = GOLD + SHOO_LINES[shooed0 % 4] + RESET
    check("a STANDING ant at the same spot is looked at first (a warning to crouch or hide)",
          seen and seen["cook"]["sees"] and abs(seen["cook"]["far"] - 3) < 0.2 and "looking your way" in (seen["bar"] or ""), seen and (seen["bar"], seen["cook"]))
    check("...and then shooed: \"Shoo, ant!\"", shoo and shoo["said"].startswith(line) and shoo["bar"] == line and shoo["shooed"] == shooed0 + 1,
          shoo and (shoo["said"], shoo["bar"], shooed0))
    lidded = shoo and shoo["shoo"]["tray"]
    check("a tray right beside it gets a lid", lidded in (burger, salad) and state(s, lidded, "ants:lid") == 1,
          f"{shoo and shoo['shoo']} lids {state(s, burger, 'ants:lid')} {state(s, salad, 'ants:lid')}")
    lidded = lidded or burger
    hurt = s.js("S.playerHurt")
    check("a shoo never hurts", not hurt and s.js("hp(P.Tester)") == hp0, f"{hurt} hp {s.js('hp(P.Tester)')} was {hp0}")
    # a tray with a lid on gives nothing, and the lid comes off again
    sneak(s, True)
    stand(s, kitchen)
    s.wait(2.2)                              # (the cook has had its say; wait that out)
    carried = have(s)
    tap(s, lidded)
    d = info(s)
    check("a tray with the lid on gives nothing and says so", have(s) == carried and "lid" in (d["bar"] or ""), f"{have(s)} {d['bar']}")
    off = until(s, 35, lambda: state(s, lidded, "ants:lid") == 0, 1)
    check("the lid comes off again after a while, the food still under it", off and state(s, lidded, "ants:food") == 1,
          f"lid {state(s, lidded, 'ants:lid')} food {state(s, lidded, 'ants:food')}")

    # hiding: right under the counter the cook cannot see even a standing ant; farther back it can
    dbg(s, "restset WARN 30")                   # (only looking, no shooing, while this is measured)
    sneak(s, False)
    stand(s, at(site, (5, 1, 4)))
    under = info(s)["cook"]
    stand(s, at(site, (5, 1, 6)))
    back = info(s)["cook"]
    sneak(s, True)
    s.wait(0.3)
    back_sneaking = info(s)["cook"]
    check("the cook cannot see a standing ant right under the counter (2 blocks away)", not under["sees"] and under["far"] < 2.3, under)
    check("...but sees it at the back of the room (4 blocks), unless it sneaks", back["sees"] and not back_sneaking["sees"], f"{back} {back_sneaking}")
    stand(s, at(site, (3, 1, 6)))            # under a table
    sneak(s, False)
    s.wait(0.3)
    table = info(s)["cook"]
    stand(s, at(site, (3, 1, 5)))
    s.wait(0.3)
    table = [table, info(s)["cook"]]
    check("...and not under a table", not table[1]["sees"] and table[1]["far"] < 5, table)
    # very close, sneaking does not help
    sneak(s, True)
    stand(s, at(site, (4, 1, 2)))
    close = info(s)["cook"]
    check("right beside the cook even a sneaking ant is seen", close["sees"] and close["far"] < 1.3, close)
    n0 = info(s)["shooed"]
    dbg(s, "restset WARN 1.5")
    again = until(s, 8, lambda: info(s)["shooed"] > n0, 0.5)
    check("...and shooed", again)

    # reaching for a tray while the cook can see you: shooed at once, nothing taken, the lid goes on that tray
    quiet(s)
    sneak(s, False)
    s.js("P.Tester.runCommand('clear @s')")
    pizza = at(site, (6, 2, 3))
    spot = at(site, (5, 1, 6))             # at the back of the room, in full view
    stand(s, spot)
    s.wait(2.5)
    n0 = info(s)["shooed"]
    dbg(s, "restset WARN 30", 0.2)
    quiet(s, False)
    tap(s, pizza)
    d = info(s)
    s.wait(1.0)
    after = pos(s)
    check("tapping a tray while the cook can see you: shooed at once, nothing taken, lid on that tray",
          d["shooed"] == n0 + 1 and not have(s) and d["shoo"]["tray"] == pizza and state(s, pizza, "ants:lid") == 1 and state(s, pizza, "ants:food") == 1,
          f"shooed {d['shooed']} (was {n0}) have {have(s)} {d['shoo']}")
    check("the shoo pushes the ant toward the door", flat(after, door) < flat(mid(spot), door) - 0.4,
          f"from {mid(spot)} to {after}; door {door}")
    hurt = s.js("S.playerHurt")
    check("...and still nobody is hurt", not hurt and s.js("hp(P.Tester)") == hp0, hurt)
    dbg(s, "restset WARN 1.5")

    # outside the restaurant the cook does not care, and a builder (Creative) is left alone
    stand(s, outside(site))
    s.wait(2.5)
    n0 = info(s)["shooed"]
    s.wait(3)
    d = info(s)
    check("an ant standing outside the door is left alone", d["shooed"] == n0 and not d["cook"]["inside"], d["cook"])
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    stand(s, at(site, (5, 1, 6)))
    s.wait(4)
    check("a player in Creative is left alone", info(s)["shooed"] == n0, info(s)["shooed"])
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    stand(s, outside(site))

    # the cook itself: cannot be hurt, cannot be moved, and comes back if it is lost
    quiet(s)
    post = mid(at(site, COOK_AT))
    cook = s.js(f"cooks({xyz(post)}, 6)")[0]
    stand(s, at(site, (4, 1, 2)))
    s.js(f"(() => {{ try {{ const c = E('{cook[0]}'); P.Tester.lookAtEntity(c); for (let i = 0; i < 3; i++) P.Tester.attackEntity(c); c.applyDamage(8); return 1 }} catch (e) {{ return 'ERR ' + e }} }})()")
    s.wait(1.0)
    now = s.js(f"cooks({xyz(post)}, 6)")
    check("the cook cannot be hurt or knocked away", len(now) == 1 and now[0][4] == cook[4] and abs(now[0][1] - post["x"]) < 0.3 and abs(now[0][3] - post["z"]) < 0.3,
          f"{cook} {now}")
    s.js(f"(() => {{ try {{ const c = E('{cook[0]}'); c.teleport({{x: c.location.x + 6, y: c.location.y + 5, z: c.location.z + 6}}); return 1 }} catch (e) {{ return 'ERR ' + e }} }})()")

    def at_post(radius):
        c = s.js(f"cooks({xyz(post)}, {radius})")
        return len(c) == 1 and abs(c[0][1] - post["x"]) < 0.3 and abs(c[0][3] - post["z"]) < 0.3 and c
    home = until(s, 6, lambda: at_post(24), 0.5)
    check("a cook that is carried off is back at its post at once", home, s.js(f"cooks({xyz(post)}, 24)"))
    s.js(f"(() => {{ try {{ E('{cook[0]}').remove(); return 1 }} catch (e) {{ return 'ERR ' + e }} }})()")
    new = until(s, 12, lambda: (lambda c: c and c[0][0] != cook[0] and c)(at_post(6)), 1)
    check("a cook that is lost comes back (the grill calls a new one)", new, s.js(f"cooks({xyz(post)}, 6)"))
    s.wait(8)
    check("...and only one", len(s.js(f"cooks({xyz(post)}, 12)")) == 1, s.js(f"cooks({xyz(post)}, 12)"))
    hurt = s.js("S.playerHurt")
    check("nobody was hurt in the whole cook test", not hurt and s.js("hp(P.Tester)") == hp0, hurt)
    stand(s, outside(site))
    quiet(s, False)


# ---------------------------------------------------------------- part 4: the soda machine
def part4(s, S):
    site = S["site"]
    quiet(s)
    soda = at(site, SODA_AT)
    rest_cmd(s, "fill", 0.6)
    s.js("P.Tester.runCommand('clear @s')")
    stand(s, at(site, (2, 1, 5)))
    check("the soda machine stands in the dining room, full", blk(s, soda) == "ants:soda_machine" and state(s, soda, "ants:full") == 1, blk(s, soda))
    dbg(s, "soda off")
    tap(s, soda)
    d = info(s)
    check("with no Drink Room connected the machine gives nothing and says why",
          not have(s) and "Drink Room" in (d["said"] or "") and d["soda"] == "off" and state(s, soda, "ants:full") == 1, f"{have(s)} {d['said']}")
    dbg(s, "soda none")
    tap(s, soda)
    d = info(s)
    check("...the same when the player's colony has no Drink Room",
          not have(s) and "Drink Room" in (d["bar"] or "") and d["soda"] == "on" and state(s, soda, "ants:full") == 1, f"{have(s)} {d['bar']}")
    dbg(s, "soda honey")
    tap(s, soda)
    d = info(s)
    check("with a Drink Room the machine pours one drink (the stand-in: a honey bottle)",
          have(s) == {"minecraft:honey_bottle": 1} and state(s, soda, "ants:full") == 0 and "poured" in (d["bar"] or ""), f"{have(s)} {d['bar']}")
    tap(s, soda)
    d = info(s)
    check("...and then has to fizz up again", have(s) == {"minecraft:honey_bottle": 1} and "fizzing" in (d["bar"] or ""), f"{have(s)} {d['bar']}")
    dbg(s, "restset SODA_REFILL 1")
    full = until(s, 20, lambda: state(s, soda, "ants:full") == 1, 1)
    tap(s, soda)
    check("the machine fills up again by itself", full and have(s) == {"minecraft:honey_bottle": 2}, have(s))
    dbg(s, "restset SODA_REFILL 120")
    dbg(s, "soda off")
    stand(s, outside(site))
    quiet(s, False)


# ---------------------------------------------------------------- part 5: getting in as an ant
def part5(s, S):
    site = S["site"]
    quiet(s)
    rest_cmd(s, "fill", 0.6)
    s.js("P.Tester.runCommand('clear @s')")
    r = site["r"]
    door = at(site, T.DOOR)
    start = outside(site)
    goal = mid(at(site, (4, 1, 4)))
    stand(s, start)
    scale = s.js("P.Tester.getComponent('minecraft:scale')?.value ?? 1")
    s.js(f"stroll('Tester', {goal['x']}, {goal['y']}, {goal['z']}, 120)", timeout=30)
    here = pos(s)
    check("an ant walks in through the door", flat(here, goal) < 0.7 and info(s)["cook"]["inside"], f"scale {scale} at {here} goal {goal}")
    tray = at(site, (4, 2, 3))
    head = s.js("v3(P.Tester.getHeadLocation())")
    reach = ((head[0] - tray["x"] - 0.5) ** 2 + (head[1] - tray["y"] - 0.2) ** 2 + (head[2] - tray["z"] - 0.5) ** 2) ** 0.5
    tap(s, tray)
    check("...and reaches a tray on the counter from the floor", have(s).get("ants:hot_dog", 0) == 1 and reach < 3, f"{have(s)} reach {reach:.2f}")
    table = at(site, (6, 2, 5))
    tap(s, table)
    check("...and the tray somebody left on a table", sum(have(s).values()) >= 2, have(s))

    # the ant hole in the back wall: an ant fits, a person does not
    back = OUT[(r + 2) % 4]
    hole = at(site, T.HOLE)
    start = {"x": hole["x"] + 2 * back[0], "y": hole["y"], "z": hole["z"] + 2 * back[1]}
    goal = mid(at(site, (1, 1, 1)))
    stand(s, start)
    s.js(f"stroll('Tester', {goal['x']}, {goal['y']}, {goal['z']}, 120)", timeout=30)
    here = pos(s)
    check("an ant walks in through the ant hole in the back wall", flat(here, goal) < 0.7 and info(s)["cook"]["inside"], f"at {here} goal {goal}")
    s.js(f"spawn('Big', {start['x'] + 0.5}, {start['y']}, {start['z'] + 0.5})")
    s.wait(1.5)
    s.js(f"stroll('Big',{goal['x']}, {goal['y']}, {goal['z']}, 120)", timeout=30)
    big = pos(s, "Big")
    check("...and a person does not fit through it", flat(big, goal) > 1.2, f"at {big} goal {goal}")
    s.js("(() => { try { P.Big.disconnect(); return 1 } catch (e) { return 'ERR ' + e } })()")
    stand(s, outside(site))
    quiet(s, False)


# ---------------------------------------------------------------- part 6: restaurant spots and commands
def seed(s, x, z, y=FLOOR):
    s.cmd(f"setblock {x} {y} {z} ants:restaurant_seed")


def spot_result(s, x, z, seconds=15):
    """Wait for a restaurant spot to wake up; returns what became of it ("built", "water", "bumpy", "blocked", "taken")."""
    def look():
        for row in info(s)["log"]:
            if row["x"] == x and row["z"] == z:
                return row["did"]
    return until(s, seconds, look, 1)


def grills(s, x, z, r=10):
    return s.js(f"seen('ants:kitchen_grill', {x}, {z}, {r}, {GROUND - 2}, {FLOOR + 20})")


def site_of(s, grill):
    """The site of the restaurant a grill belongs to, worked out from the grill's own turn."""
    rot = state(s, {"x": grill[0], "y": grill[1], "z": grill[2]}, "ants:rot")
    gp = turn(rot, GRILL_AT[0], GRILL_AT[2])
    return {"x": grill[0] - gp[0], "y": grill[1] - GRILL_AT[1], "z": grill[2] - gp[1], "r": rot}


def wet(s, site):
    """Blocks of water in the building, under its floor or right beside its walls."""
    w, d = span(site["r"])
    return s.js(f"liquidIn({site['x'] - 1}, {site['y'] - 1}, {site['z'] - 1}, {site['x'] + w}, {site['y'] + 4}, {site['z'] + d})")


def part6(s, S):
    quiet(s)
    stand(s, {"x": 60, "y": FLOOR, "z": 30})
    # 1: flat dry ground with a few dips and a tuft of grass: built, and the dips are filled in under the floor
    x, z = 78, 6
    s.cmd(f"fill {x + 2} {GROUND - 1} {z + 1} {x + 2} {GROUND} {z + 1} air")
    s.cmd(f"setblock {x - 3} {GROUND} {z - 2} air")
    s.cmd(f"setblock {x + 1} {FLOOR} {z - 1} short_grass")
    seed(s, x, z)
    did = spot_result(s, x, z)
    g = grills(s, x, z)
    cooks = s.js(f"cooks({x}, {FLOOR}, {z}, 10)")
    check("a restaurant spot on flat dry ground becomes a restaurant with a cook",
          did == "built" and len(g) == 1 and len(cooks) == 1 and blk(s, {"x": x, "y": FLOOR, "z": z}) != "ants:restaurant_seed", f"{did} grills {g} cooks {cooks}")
    if g:
        site = site_of(s, g[0])
        bad = wrong_blocks(s, site)
        w, d = span(site["r"])
        centred = site["x"] <= x < site["x"] + w and site["z"] <= z < site["z"] + d and site["y"] == GROUND
        check("...complete, its floor level with the ground, standing over the spot", not bad and centred, f"site {site}; {len(bad)} wrong {bad[:5]}")
        under = [blk(s, {"x": x + 2, "y": GROUND - 1, "z": z + 1}), blk(s, {"x": x + 2, "y": GROUND, "z": z + 1})]
        check("...a dip in the ground is filled in under the floor", under[0] == "minecraft:stone_bricks" and under[1] not in ("minecraft:air", "?"), under)
        S["wild_site"] = site
        # a second spot in the same chunk does not make a second restaurant
        seed(s, x + 12, z + 2)
        did = spot_result(s, x + 12, z + 2)
        check("a second spot right next to a restaurant just goes away", did == "taken" and len(grills(s, x + 6, z, 16)) == 1, f"{did} {grills(s, x + 6, z, 16)}")

    # 2: a pond: no restaurant
    x, z = 84, 68
    s.cmd(f"fill {x - 10} {GROUND} {z - 10} {x + 10} {GROUND} {z + 10} water")
    s.cmd(f"fill {x - 1} {GROUND} {z - 1} {x + 1} {GROUND} {z + 1} grass_block")
    seed(s, x, z)
    did = spot_result(s, x, z)
    check("a spot with water all round: no restaurant, and the spot is gone",
          did == "water" and not grills(s, x, z, 14) and blk(s, {"x": x, "y": FLOOR, "z": z}) == "minecraft:air", f"{did} {grills(s, x, z, 14)}")
    # 2b: a little water beside the spot: the restaurant shifts to dry ground
    x, z = -34, 24
    s.cmd(f"fill {x - 3} {GROUND} {z - 2} {x - 2} {GROUND} {z + 2} water")
    seed(s, x, z)
    did = spot_result(s, x, z)
    g = grills(s, x, z, 14)
    damp = wet(s, site_of(s, g[0])) if g else "no restaurant"
    check("a spot beside a puddle: the restaurant shifts over to dry ground (no water in, under or beside it)",
          did == "built" and len(g) == 1 and damp == 0, f"{did} {g} wet {damp}")
    # 3: a hillside (one block up every two blocks along): no restaurant dug into the slope
    x, z = 8, 84
    for k in range(1, 13):
        s.cmd(f"fill {x - 12 + 2 * k} {FLOOR} {z - 12} {x + 12} {FLOOR + k - 1} {z + 12} dirt")
    seed(s, x, z, FLOOR + 6)
    did = spot_result(s, x, z)
    check("a spot on a hillside: no restaurant (never half-buried)", did == "bumpy" and not grills(s, x, z, 14), f"{did} {grills(s, x, z, 14)}")
    # 4: trees everywhere
    x, z = 44, 84
    for tx in range(x - 12, x + 13, 4):
        for tz in range(z - 12, z + 13, 4):
            if (tx, tz) != (x, z):
                s.cmd(f"fill {tx} {FLOOR} {tz} {tx} {FLOOR + 3} {tz} oak_log")
    seed(s, x, z)
    did = spot_result(s, x, z)
    check("a spot in a thick wood: no restaurant", did == "blocked" and not grills(s, x, z, 14), f"{did} {grills(s, x, z, 14)}")
    check("...and the trees are still there", blk(s, {"x": x + 4, "y": FLOOR + 1, "z": z + 4}) == "minecraft:oak_log")

    # the commands
    stand(s, {"x": 84, "y": FLOOR, "z": 55})
    s.js("P.Tester.setRotation({x: 0, y: 0})")
    s.wait(0.6)
    rest_cmd(s, "here", 1.5)
    d = info(s)
    check("`here` on water says why not", "water" in (d["said"] or "") and not grills(s, 84, 68, 14), d["said"])
    known0 = d["known"]
    stand(s, {"x": 60, "y": FLOOR, "z": 12})
    s.wait(4.5)                              # (let "You smell French fries!" come first)
    rest_cmd(s, "find", 0.6)
    d = info(s)
    check("`find` tells which way the nearest restaurant is", "The nearest Burger Bar is" in (d["said"] or "") and "blocks away" in d["said"], d["said"])
    if "wild_site" in S:
        site = S["wild_site"]
        stand(s, at(site, (4, 1, 5)))
        tray = at(site, (4, 2, 3))
        tap(s, tray)
        empty = state(s, tray, "ants:food")
        rest_cmd(s, "fill", 0.6)
        check("`fill` fills the trays of the restaurant you are in", empty == 0 and state(s, tray, "ants:food") == 1, f"{empty} {state(s, tray, 'ants:food')}")
        rest_cmd(s, "remove", 1.5)
        w, dd = span(site["r"])
        left = s.js(f"boxOf({site['x']}, {site['y'] + 1}, {site['z']}, {site['x'] + w - 1}, {site['y'] + SY - 1}, {site['z'] + dd - 1})", timeout=60)
        d = info(s)
        check("`remove` takes the restaurant and its cook away again",
              left["pal"] == ["minecraft:air"] and not s.js(f"cooks({site['x'] + 4}, {FLOOR}, {site['z'] + 4}, 12)") and d["known"] == known0 - 1,
              f"{left['pal']} known {d['known']} was {known0}")

    # the smell: coming near a restaurant you are told about it once
    site = S.get("site")
    if site:
        grill = at(site, GRILL_AT)
        s.cmd("tickingarea add circle 200 0 200 2 far")
        s.wait(1)
        stand(s, {"x": 200, "y": FLOOR, "z": 200})
        s.wait(4)
        stand(s, {"x": grill["x"] - 40, "y": FLOOR, "z": grill["z"] - 30})
        told = until(s, 8, lambda: "You smell French fries" in (info(s)["said"] or "") and info(s)["said"], 1)
        check("coming near a restaurant: \"You smell French fries!\" and which way it is", told and "blocks away" in told, told or info(s)["said"])
        s.cmd("tickingarea remove far")
    quiet(s, False)


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("time set noon")
            s.cmd("tickingarea add -48 0 -32 95 0 111 rest")
            s.wait(3)
            s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
            s.wait(2)
            s.cmd("scriptevent ants:become weaver Tester")
            s.wait(2)
            s.cmd("scriptevent ants:wild off Tester")
            s.cmd("scriptevent ants:raid off Tester")
            dbg(s, "soda off")
            S = {}
            for number, fn in ((1, part1), (2, part2), (3, part3), (4, part4), (5, part5), (6, part6)):
                if number in PARTS or (number == 1 and any(p in PARTS for p in (2, 3, 4, 5))):
                    print(f"--- part {number}", flush=True)
                    try:
                        fn(s, S)
                    except Exception as e:   # keep going: one broken part should not hide the others
                        check(f"part {number} ran to the end", False, repr(e)[:500])
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_restaurants_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
