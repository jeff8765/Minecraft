"""Ant Colony tests: Billy Bob's Normal-Sized Shrimp (the second kind of restaurant: the shack, its signs,
Billy Bob the cook, the trays of shrimp meals, the meals themselves) - and that the Burger Bar next door
still works exactly as before.

A throw-away flat world, the Beta APIs experiment, a GameTest simulated player who is a weaver ant with a
colony on the test hill (for the food pile). Shacks are built with `/scriptevent ants:restaurant here shrimp`
and by setting shack-spot blocks down.

Usage: python tools/test_ant_shrimp.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 6 (default: all), e.g.  python tools/test_ant_shrimp.py server_villages 19390 4
      1  the shack, turned all four ways: every block, Billy Bob, the five signs, beds and ladder; an ant
         walks in over the porch and through the ant hole
      2  the trays: every shrimp meal, the first-time prize, empty trays, filling up, biting
      3  Billy Bob: sneaking and standing, his lines, the lid, the porch is outdoors, bedtime
      4  the eight foods: names, eating them (and the line an ant gets), what the food pile gives, recipes,
         villagers
      5  a Burger Bar next door works as it always did; find / fill / remove; the soda machine in the shack
      6  shack spots: where they are, built on flat dry ground, never right beside another restaurant; the smell
A full run takes about 8 minutes.

Things a server test cannot see (check these in the real game): what the shack, the giant shrimp on the
roof, the trays, the fryer and Billy Bob look like, the pictures of the eight foods, the words on the
signs as a player reads them, the guide page and its menu page.
"""
import math
import sys
import time

from ant_bds import AntServer, FLOOR, GROUND
from ants import restaurants as T
from ants import restaurants_gen as G
from ants import shrimp as SH
import test_ant_restaurants as B          # the Burger Bar's own test: its sums are used for the Burger Bar here

args = sys.argv[1:]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19390
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 6] or [1, 2, 3, 4, 5, 6]
GOLD, RESET, GREEN, GREY, PINK = (chr(0xA7) + c for c in "6ra7d")
K = SH.KIND                                # the shrimp row of restaurants.py KINDS
SX, SY, SZ = G.plan_size(K)
OUT = [(0, 1), (-1, 0), (0, -1), (1, 0)]            # which way the door looks for turn 0, 1, 2, 3
YAW = {(0, 1): 0, (-1, 0): 90, (0, -1): 180, (1, 0): -90}
TRAYS = G.letter_tray(K)
LETTER_BLOCK = {**{ch: G.block_of(K, ch) for ch in K["legend"]}, ".": "minecraft:air",
                **{ch: G.tray_block(t["meal"]) for ch, t in TRAYS.items()}}
TRAY_AT = {(x, y, z): TRAYS[ch] for ch in TRAYS for x, y, z in G.find(ch, K)}        # plan place -> tray row
COOK_AT, GRILL_AT, SODA_AT = G.find("@", K)[0], G.find("X", K)[0], G.find("S", K)[0]
MEAL = {m["key"]: m for m in SH.MEALS}
IDS = ["ants:" + m["key"] for m in SH.MEALS]
# what the script's SAYS block has for this kind (written out again here, on purpose)
SHOO_LINES = ["Shoo, ant! Normal-sized customers only!", "Out of my shack, little ant!", "Shoo! That shrimp is bigger than you are!",
              "No ants on the barrels! Shoo, shoo!"]
WOKEN_LINES = ["Huh?! Who's there? A JUMBO shrimp?!", "Zzz... completely normal... wha-? An ant?!", "Hmm? Is somebody pinching my shrimp?"]
PINCHED = ["It is bigger than you are!", "Normal sized, says Billy Bob. ENORMOUS, says the ant.", "How will you ever carry THAT home?"]
BURGER_SHOO = B.SHOO_LINES
results = []
measured = {}


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {plain(detail) if not ok or detail and len(str(detail)) < 90 else ''}", flush=True)


def plain(text):
    """Text that the Windows console can print (colour marks become backslash codes)."""
    return str(text).encode("ascii", "backslashreplace").decode()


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


# ---- the shack's plan, turned (worked out here again, on purpose, to check the script's sums)
def turn(r, lx, lz):
    return [(lx, lz), (SZ - 1 - lz, lx), (SX - 1 - lx, SZ - 1 - lz), (lz, SX - 1 - lx)][r]


def at(site, place):
    dx, dz = turn(site["r"], place[0], place[2])
    return {"x": site["x"] + dx, "y": site["y"] + place[1], "z": site["z"] + dz}


def at_point(site, p):
    fx, fy, fz = p
    dx, dz = [(fx, fz), (SZ - fz, fx), (SX - fx, SZ - fz), (fz, SX - fx)][site["r"]]
    return {"x": site["x"] + dx, "y": site["y"] + fy, "z": site["z"] + dz}


def span(r):
    return (SZ, SX) if r % 2 else (SX, SZ)


def xyz(p):
    return f"{p['x']}, {p['y']}, {p['z']}"


def mid(p, up=0.0):
    return {"x": p["x"] + 0.5, "y": p["y"] + up, "z": p["z"] + 0.5}


def wrong_blocks(s, site):
    """Every block of the shack that is not what the plan says: [(plan place, wanted, found), ...]"""
    w, d = span(site["r"])
    got = s.js(f"boxOf({site['x']}, {site['y']}, {site['z']}, {site['x'] + w - 1}, {site['y'] + SY - 1}, {site['z'] + d - 1})", timeout=60)

    def found(p):
        i = (p["y"] - site["y"]) * w * d + (p["z"] - site["z"]) * w + (p["x"] - site["x"])
        return B.kind(got, i)
    bad = []
    for ly, layer in enumerate(K["plan"]):
        for lz, row in enumerate(layer):
            for lx, ch in enumerate(row):
                if ch == " ":
                    continue
                want, have_ = LETTER_BLOCK[ch], found(at(site, (lx, ly, lz)))
                if want != have_:
                    bad.append(((lx, ly, lz), want, have_))
    return bad


def stand(s, p, up=0.0, name="Tester"):
    s.js(f"P.{name}.teleport({{x: {p['x'] + 0.5}, y: {p['y'] + up}, z: {p['z'] + 0.5}}})")
    s.wait(0.5)


def pos(s, name="Tester"):
    x, y, z = s.js(f"v3(P.{name}.location)")
    return {"x": x, "y": y, "z": z}


def flat(a, b):
    return math.hypot(a["x"] - b["x"], a["z"] - b["z"])


def sneak(s, on):
    s.js(f"P.Tester.isSneaking = {'true' if on else 'false'}")
    s.wait(0.2)


def tap(s, p, item="minecraft:stick", amount=1, sneaking=None):
    """The test player taps a block (holding a stick: a really empty hand sends no tap at all)."""
    s.js(f"hold('Tester', '{item}', {amount})")
    if sneaking is not None:
        sneak(s, sneaking)
    s.js(f"use('Tester', {xyz(p)})")
    s.wait(0.6)


def have(s):
    """What the test player carries, apart from the stick and the things every ant has."""
    return {k: v for k, v in s.js("have(P.Tester)").items() if k not in ("minecraft:stick", "ants:guide") and not k.startswith("ants:power_")}


def clear(s):
    s.js("P.Tester.runCommand('clear @s')")


def state(s, p, name):
    return s.js(f"blkState({xyz(p)}, '{name}')")


def blk(s, p):
    return s.js(f"blk({xyz(p)})")


def build_here(s, x, z, d, kind="shrimp"):
    """Stand at x, z looking along d and ask for a restaurant. Returns the script's own account of the site."""
    stand(s, {"x": x, "y": FLOOR, "z": z})
    s.js(f"P.Tester.setRotation({{x: 0, y: {YAW[d]}}})")
    s.wait(0.4)
    rest_cmd(s, f"here {kind}".strip(), 2.0)
    return info(s)


def quiet(s, on=True):
    """quiet: the cook sees nobody (for tests that are about something else)."""
    dbg(s, f"restset SEE {0 if on else 7}", 0.2)
    dbg(s, f"restset SNEAK_SEE {0 if on else 2}", 0.2)


def outside(site, far=3):
    door = at(site, K["door"])
    return {"x": door["x"] + far * OUT[site["r"]][0], "y": door["y"], "z": door["z"] + far * OUT[site["r"]][1]}


def points(s):
    return s.dump()["points"]


def food(s):
    return s.dump()["colony"]["food"]


class Nest:
    def __init__(self, record):
        self.c, self.f, self.rt = record["c"], record["f"], record["r"]
        self.exit, self.pile = record["exit"], record["pile"]

    def at(self, ff, rr, up=0):
        return {"x": self.c["x"] + ff * self.f["x"] + rr * self.rt["x"], "y": self.c["y"] + up,
                "z": self.c["z"] + ff * self.f["z"] + rr * self.rt["z"]}


# ---------------------------------------------------------------- part 1: the shack
def part1(s, S):
    sites = {}
    for (x, z), look in zip(((8, 0), (44, 4), (8, 44), (40, 40)), OUT):
        r = OUT.index((-look[0], -look[1]))               # the door looks back at the player
        d = build_here(s, x, z, look)
        door = turn(r, K["door"][0], K["door"][2])
        want = {"x": x + 3 * look[0] - door[0], "y": GROUND, "z": z + 3 * look[1] - door[1], "r": r}
        site = d["site"] and {k: d["site"][k] for k in "xyzr"}
        sites[r] = site
        bad = wrong_blocks(s, want)
        check(f"`here shrimp` builds a whole shrimp shack, porch toward the player (turn {r})",
              site == want and not bad and d["site"]["kind"] == "shrimp",
              f"site {site} want {want}; {len(bad)} wrong blocks {bad[:6]}; said {d['said']}")
        post = mid(at(want, COOK_AT))
        cooks = s.js(f"cooks({xyz(post)}, 12)")
        c = d["cook"]
        ok_cook = len(cooks) == 1 and abs(cooks[0][1] - post["x"]) < 0.3 and abs(cooks[0][3] - post["z"]) < 0.3 and abs(cooks[0][2] - post["y"]) < 0.3
        check(f"...with one cook at the fryer: Billy Bob, in his own clothes (turn {r})",
              ok_cook and c and c["home"] == {**at(want, GRILL_AT), "r": r, "kind": "shrimp"} and c["tag"] == "Billy Bob" and c["look"] == 1,
              f"{cooks} post {post} cook {c}")
        check(f"the five signs say what Billy Bob wants them to (turn {r})", d["site"]["signs"] == SH.SIGNS, d["site"]["signs"])
        face = [3, 4, 2, 5][r]
        signs = [(blk(s, at(want, p)), state(s, at(want, p), "facing_direction")) for p in G.find_signs(K)]
        lad = [(blk(s, at(want, p)), state(s, at(want, p), "facing_direction")) for p in G.find("|", K)]
        check(f"signs and ladder face the door (turn {r})",
              len(signs) == len(SH.SIGNS) == 5 and all(v == ("minecraft:spruce_wall_sign", face) for v in signs) and len(lad) == 4
              and all(v == ("minecraft:ladder", face) for v in lad), f"{signs} {lad}")
        beds = []
        for hx, hy, hz in G.find("H", K):
            head, foot = at(want, (hx, hy, hz)), at(want, (hx, hy, hz + 1))
            beds.append((blk(s, head), state(s, head, "head_piece_bit"), state(s, head, "direction"),
                         blk(s, foot), state(s, foot, "head_piece_bit"), state(s, foot, "direction")))
        want_bed = ("minecraft:bed", True, (2 + r) % 4, "minecraft:bed", False, (2 + r) % 4)
        check(f"two beds upstairs, pillow ends at the back wall; the script knows them (turn {r})",
              len(beds) == 2 and all(b == want_bed for b in beds) and d["site"]["beds"] == [at(want, b) for b in G.find("H", K)]
              and d["site"]["bed"] is True
              and all(abs(d["site"]["sleep"][k] - at_point(want, G.sleep_spot(K)["at"])[k]) < 1e-6 for k in "xyz"), f"{beds} {d['site']['beds']}")
    d = info(s)
    check("the world remembers all four, as shrimp shacks", d["known"] >= 4 and d["kinds"]["shrimp"]["known"] == 4, f"{d['known']} {d['kinds']}")
    # nothing pops off after the world has had time to update the blocks (a sign with no wall, a lone bed half...)
    s.wait(3)
    s.cmd(f"setblock {sites[0]['x'] - 2} {FLOOR} {sites[0]['z']} stone")
    s.wait(1)
    left = [(r, bad[:4]) for r, site in sites.items() if site for bad in [wrong_blocks(s, site)] if bad]
    check("every block is still there a few seconds later", not left, left)
    check("...and the signs still say it", info(s)["site"]["signs"] == SH.SIGNS, info(s)["site"])
    S["site"] = sites[2]          # the first one: its porch looks north, at world spawn
    S["sites"] = sites
    part1_walk(s, S)


def part1_walk(s, S):
    """An ant-sized player walks in over the porch and through the door, and in through the ant hole."""
    site = S["site"]
    quiet(s)
    r = site["r"]
    goal = mid(at(site, (4, 1, 5)))
    stand(s, outside(site))
    s.js(f"stroll('Tester', {goal['x']}, {goal['y']}, {goal['z']}, 140)", timeout=30)
    here = pos(s)
    check("an ant walks over the porch and in through the door", flat(here, goal) < 0.7 and info(s)["cook"]["inside"], f"at {here} goal {goal}")
    back = OUT[(r + 2) % 4]
    hole = at(site, K["hole"])
    start = {"x": hole["x"] + 2 * back[0], "y": hole["y"], "z": hole["z"] + 2 * back[1]}
    goal = mid(at(site, (K["hole"][0], 1, 2)))
    stand(s, start)
    s.js(f"stroll('Tester', {goal['x']}, {goal['y']}, {goal['z']}, 120)", timeout=30)
    here = pos(s)
    check("an ant walks in through the ant hole in the back wall", flat(here, goal) < 0.7 and info(s)["cook"]["inside"], f"at {here} goal {goal}")
    s.js(f"spawn('Big', {start['x'] + 0.5}, {start['y']}, {start['z'] + 0.5})")
    s.wait(1.5)
    s.js(f"stroll('Big',{goal['x']}, {goal['y']}, {goal['z']}, 120)", timeout=30)
    big = pos(s, "Big")
    check("...and a person does not fit through it", flat(big, goal) > 1.2, f"at {big} goal {goal}")
    # up the ladder: the staff room is a real room (air to stand in beside the beds, a floor under it)
    up = at(site, (3, 5, 2))
    room = [blk(s, up), blk(s, {**up, "y": up["y"] + 1}), blk(s, {**up, "y": up["y"] - 1})]
    check("upstairs there is room to stand beside the beds", room == ["minecraft:air", "minecraft:air", "minecraft:spruce_planks"], room)
    s.js("(() => { try { P.Big.disconnect(); return 1 } catch (e) { return 'ERR ' + e } })()")
    stand(s, outside(site))
    quiet(s, False)


# ---------------------------------------------------------------- part 2: the trays
def part2(s, S):
    site = S["site"]
    quiet(s)
    dbg(s, "restset REFILL 100000")
    rest_cmd(s, "fill", 0.6)
    clear(s)
    stand(s, at(site, (4, 1, 5)))
    p0 = points(s)
    got, after, bars = {}, {}, []
    for n, (place, tray) in enumerate(TRAY_AT.items()):
        p = at(site, place)
        before = have(s).get("ants:" + tray["meal"], 0)
        tap(s, p)
        d = info(s)
        got[place] = (tray["meal"], have(s).get("ants:" + tray["meal"], 0) - before)
        after[place] = (blk(s, p), state(s, p, "ants:food"))
        bars.append(d["bar"])
        if n == 0:
            p1, said1 = points(s), d["said"]
    check("there are eight trays, one for every shrimp meal", len(TRAY_AT) == 8 and {t["meal"] for t in TRAY_AT.values()} == set(MEAL), list(TRAY_AT))
    check("tapping a full tray gives its meal",
          all(TRAY_AT[k]["take"][0] <= n <= TRAY_AT[k]["take"][1] for k, (_, n) in got.items()), got)
    check("...and leaves the tray standing, empty", all(b == G.tray_block(TRAY_AT[k]["meal"]) and f == 0 for k, (b, f) in after.items()), after)
    first = next(iter(TRAY_AT.values()))
    name = MEAL[first["meal"]]["name"]
    check("the line above the hotbar says what you pinched - and how big it is",
          bars[0].startswith(GREEN + "You pinched ") and name + "!" in bars[0] and bars[0].endswith(PINCHED[0]) and bars[1].endswith(PINCHED[1])
          and bars[3].endswith(PINCHED[0]), bars[:4])
    check("the first thing pinched at Billy Bob's pays the first-time prize (10 Ant Points), once",
          "shrimp" not in p0["firsts"] and "shrimp" in p1["firsts"] and 10 <= p1["points"] - p0["points"] < 14
          and points(s)["points"] - p1["points"] < 10, f"{p0} {p1} {points(s)}")      # (a point or two may trickle in from the colony)
    check("...and the very first pinch explains the trays", "Yum!" in (said1 or ""), said1)
    first_at = next(iter(TRAY_AT))
    carried = have(s)
    tap(s, at(site, first_at))
    d = info(s)
    check("tapping an empty tray gives nothing and says so", have(s) == carried and "empty" in (d["bar"] or ""), f"{have(s)} {d['bar']}")
    dbg(s, "restset REFILL 1")
    t0 = time.time()
    back = until(s, 40, lambda: all(state(s, at(site, k), "ants:food") == 1 for k in TRAY_AT), 2)
    check("trays fill up again by themselves", back, f"{time.time() - t0:.0f}s {[state(s, at(site, k), 'ants:food') for k in TRAY_AT]}")
    dbg(s, "restset REFILL 100000")
    # biting a tray (starting to break it) takes the food as well; the tray never breaks
    place = G.find("g", K)[0]
    p = at(site, place)
    clear(s)
    s.js(f"P.Tester.breakBlock({{x: {p['x']}, y: {p['y']}, z: {p['z']}}})")
    s.wait(2.5)
    s.js("P.Tester.stopBreakingBlock()")
    s.wait(0.3)
    check("biting a tray takes the food too, and the tray does not break",
          have(s).get("ants:shrimp_burger", 0) == 1 and blk(s, p) == "ants:tray_shrimp_burger" and state(s, p, "ants:food") == 0,
          f"{have(s)} {blk(s, p)} food {state(s, p, 'ants:food')}")
    stand(s, outside(site))
    quiet(s, False)


# ---------------------------------------------------------------- part 3: Billy Bob
def part3(s, S):
    site = S["site"]
    quiet(s)
    for name, value in (("WARN", 3), ("CALM", 2), ("COVER", 20), ("REFILL", 100000)):
        dbg(s, f"restset {name} {value}", 0.2)
    rest_cmd(s, "fill", 0.6)
    clear(s)
    stand(s, outside(site))
    s.wait(2.5)
    s.js("S.playerHurt.length = 0")
    hp0 = s.js("hp(P.Tester)")
    cx = COOK_AT[0]
    kitchen = at(site, (cx + 3, 1, 2))     # in the kitchen aisle, three blocks from the cook, nothing in between
    near = [at(site, p) for p in ((cx + 3, 2, 1), (cx + 2, 2, 1), (cx + 3, 2, 3), (cx + 2, 2, 3))]      # trays right beside that spot

    sneak(s, True)
    stand(s, kitchen)
    quiet(s, False)
    shooed0 = info(s)["shooed"]
    s.wait(5)
    d = info(s)
    check("a SNEAKING ant three blocks from Billy Bob is not noticed",
          d["shooed"] == shooed0 and not d["cook"]["sees"] and d["cook"]["inside"] and abs(d["cook"]["far"] - 3) < 0.2, f"shooed {d['shooed']} cook {d['cook']}")
    sneak(s, False)
    seen = until(s, 2.5, lambda: (lambda d: d["watched"] and d)(info(s)), 0.2)
    shoo = until(s, 8, lambda: (lambda d: d["shooed"] > shooed0 and d)(info(s)), 0.4)
    line = GOLD + SHOO_LINES[shooed0 % 4] + RESET
    check("a STANDING ant at the same spot is looked at first: \"Billy Bob is looking your way!\"",
          seen and seen["cook"]["sees"] and "Billy Bob is looking your way" in (seen["bar"] or ""), seen and (seen["bar"], seen["cook"]))
    check("...and then shooed with one of Billy Bob's own lines", shoo and shoo["said"].startswith(line) and shoo["bar"] == line,
          shoo and (shoo["said"], shoo["bar"], shooed0))
    if shooed0 == 0:
        check("...the first time he says who saw you", shoo and "Billy Bob saw you!" in shoo["said"], shoo and shoo["said"])
    lidded = shoo and shoo["shoo"]["tray"]
    check("a tray right beside it gets a lid", lidded in near and state(s, lidded, "ants:lid") == 1, f"{shoo and shoo['shoo']}")
    hurt = s.js("S.playerHurt")
    check("a shoo never hurts", not hurt and s.js("hp(P.Tester)") == hp0, f"{hurt} hp {s.js('hp(P.Tester)')} was {hp0}")

    # the porch is outdoors: an ant standing on it, in line with the open door, is left alone
    porch = at(site, K["door"])
    stand(s, porch)
    s.wait(2.5)                              # (the cook has had its say; wait that out)
    n0 = info(s)["shooed"]
    s.wait(4)
    d = info(s)
    check("an ant standing on the porch is left alone (the porch is outdoors)",
          d["shooed"] == n0 and not d["cook"]["inside"] and not d["watched"] and d["cook"]["far"] < 7, f"{d['shooed']} {d['cook']}")
    # ...one step inside, on the door mat, Billy Bob sees it
    stand(s, at(site, G.find("m", K)[0]), up=0.1)        # (a little above the mat: a carpet shoves a player who lands right on it aside)
    again = until(s, 10, lambda: info(s)["shooed"] > n0, 0.5)
    check("...but on the door mat inside he sees it and shoos it", again, info(s)["cook"])
    # hiding right under the barrel counter
    dbg(s, "restset WARN 30")
    stand(s, at(site, (5, 1, 4)))
    under = info(s)["cook"]
    check("he cannot see a standing ant right under the barrel counter", not under["sees"] and under["far"] < 3, under)
    dbg(s, "restset WARN 1.5")

    # bedtime: up to bed, "Billy Bob Z z z"; stand up beside the bed and he wakes with a line of his own
    stand(s, outside(site))
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    s.cmd("time set 18000")
    spot = at_point(site, G.sleep_spot(K)["at"])

    def in_bed():
        c = info(s)["cook"]
        return c if c and c["asleep"] and math.dist(c["at"], [spot["x"], spot["y"], spot["z"]]) < 0.35 else None
    c = until(s, 12, in_bed)
    check("at night Billy Bob goes up to his bed and lies down on it", c, f"{info(s)['cook']} spot {spot}")
    check("...and the name over him says Billy Bob Z z z", c and c["tag"] == "Billy Bob " + GREY + "Z z z", c and plain(c["tag"]))
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    dbg(s, "restset GRUMPY 6")
    woke0 = info(s)["woke"]
    sneak(s, True)
    stand(s, at(site, (3, 5, 2)))
    sneak(s, True)
    s.wait(2.5)
    c = info(s)["cook"]
    check("crouching right next to sleeping Billy Bob does not wake him", c and c["asleep"] and info(s)["woke"] == woke0, c)
    sneak(s, False)
    s.wait(1.0)
    d = info(s)
    c = d["cook"]
    post = mid(at(site, COOK_AT))
    check("standing up next to him wakes him: one of his own lines, and back down to the fryer he goes",
          d["woke"] and d["woke"]["line"] in WOKEN_LINES and "You woke Billy Bob!" in (d["said"] or "") and c and not c["asleep"]
          and abs(c["at"][0] - post["x"]) < 0.3 and abs(c["at"][2] - post["z"]) < 0.3, f"woke {d['woke']} said {d['said']} cook {c}")
    check("...and the Z z z is gone but his name stays", c and c["tag"] == "Billy Bob", c and plain(c["tag"]))
    stand(s, outside(site))
    s.js("P.Tester.setGameMode(mc.GameMode.Creative)")
    c = until(s, 14, in_bed)
    check("...then he goes back to bed", c, info(s)["cook"])
    dbg(s, "restset GRUMPY 60")
    s.cmd("time set noon")
    c = until(s, 8, lambda: (lambda c: c if c and not c["asleep"] and abs(c["at"][0] - post["x"]) < 0.3 else None)(info(s)["cook"]))
    check("by day he is up at his fryer again", c and c["tag"] == "Billy Bob", info(s)["cook"])
    s.js("P.Tester.setGameMode(mc.GameMode.Survival)")
    hurt = s.js("S.playerHurt")
    check("nobody was hurt in the whole Billy Bob test", not hurt and s.js("hp(P.Tester)") == hp0, hurt)
    quiet(s, False)


# ---------------------------------------------------------------- part 4: the eight foods
def part4(s, S):
    n = S["nest"]
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})        # (far from every cook)
    clear(s)
    names = {m["key"]: s.cmd(f"give Tester ants:{m['key']} 1")[1] for m in SH.MEALS}
    wrong = {k: t for k, t in names.items() if t != f"Gave {MEAL[k]['name']} * 1 to Tester"}
    check("the game knows every shrimp food by its name (Normal-Sized Shrimp, Fried Shrimp, ...)", not wrong, wrong)
    sizes = {m["key"]: s.js(f"stackSize('ants:{m['key']}')") for m in SH.MEALS}
    tags = [s.js(f"new mc.ItemStack('ants:{m['key']}', 1).hasTag('minecraft:is_food')") for m in SH.MEALS]
    check("every one stacks to 64 and counts as food", all(v == 64 for v in sizes.values()) and all(tags), f"{sizes} {tags}")
    clear(s)
    # eating
    for m in SH.MEALS:
        item = "ants:" + m["key"]
        s.js("setHunger(P.Tester, 4)")
        s.js("setSat(P.Tester, 0)")
        r = s.js(f"eat('Tester', '{item}', 2, {int(m['seconds'] * 20) + 14})", timeout=30)
        d = info(s)
        ok = r["left"] == item + "x1" and r["after"] == 4 + m["hunger"] and r["done"] == [item]
        full = min(4 + m["hunger"], m["hunger"] * m["filling"] * 2)
        check(f"a hungry ant eats a {m['name']}: one is used up, the food bar goes up by {m['hunger']}, and it is told how big that was",
              ok and abs(r["sat"] - full) < 0.05 and d["ate"] == m["say"] and d["bar"] == PINK + m["say"] + RESET, f"{r} ate {d['ate']}")
    s.js("setHunger(P.Tester, 4)")
    r = s.js("eat('Tester', 'ants:shrimp_platter', 2, 20)", timeout=30)
    check("eating takes time: stop after one second and the platter is still whole", r["left"] == "ants:shrimp_platterx2" and r["after"] == 4 and not r["done"], r)
    s.js("setHunger(P.Tester, 20)")
    # what the colony gets
    dbg(s, "fast 0")
    dbg(s, "set J.EGG_COST 999")
    s.cmd("scriptevent ants:jobs follow Tester")      # (so no gatherer changes the food store meanwhile)
    s.wait(0.5)
    stand(s, n.at(0, 4))
    for m in SH.MEALS:
        item = "ants:" + m["key"]
        dbg(s, "set food 0", 0.3)
        tap(s, n.pile, item, 2, sneaking=False)
        f, hand = food(s), s.js("hand('Tester')")
        measured[item] = f
        check(f"tap the food pile with a {m['name']}: one goes in, the colony gets {m['food']} food", f == m["food"] and hand == item + "x1", f"{f} {hand}")
    things = sorted({t for m in SH.MEALS for t in m.get("made_from", []) if ":" not in t})
    for thing in things:
        dbg(s, "set food 0", 0.3)
        tap(s, n.pile, "minecraft:" + thing, 1, sneaking=False)
        measured[thing] = food(s)
    print("   worth to the colony:", measured, flush=True)
    dbg(s, "set food 10")
    s.cmd("scriptevent ants:jobs work Tester")
    # recipes
    crafted = [m for m in SH.MEALS if m.get("made_from")]
    took = {m["key"]: s.cmd(f"recipe take Tester ants:meal_{m['key']}") for m in crafted}
    check("the game knows all seven recipes and a new player has them unlocked already",
          len(crafted) == 7 and all(ok and "Removed recipe" in text for ok, text in took.values()), took)
    ok, text = s.cmd("recipe take Tester ants:meal_shrimp")
    check("(the shrimp itself cannot be crafted: you pinch it at Billy Bob's)", not ok, text)
    real = {t: s.js(f"(() => {{ try {{ return new mc.ItemStack('minecraft:{t}', 1).typeId; }} catch (e) {{ return 'none'; }} }})()") for t in things}
    check("everything a recipe needs is a real item in this game version", all(v == "minecraft:" + t for t, v in real.items()), real)
    lost = {}
    for m in crafted:
        went_in = sum(measured.get(t, 0) for t in m["made_from"])
        if not (went_in <= m["makes"] * m["food"] <= went_in + 4):
            lost[m["key"]] = (m["makes"] * m["food"], went_in)
    check("cooking never loses food (and does not make much out of nothing): what a recipe makes is worth a little more than what went in",
          not lost and measured.get("ants:shrimp") == MEAL["shrimp"]["food"], lost)
    # villagers
    drops = s.dump()["village"]["drops"]
    want = {"ants:" + m["key"]: m["villager"] for m in SH.MEALS if m["villager"] > 0}
    check("villagers drop a shrimp meal now and then (the weights in shrimp.py)",
          want and all(drops.get(k) == v for k, v in want.items()) and not any("ants:" + m["key"] in drops for m in SH.MEALS if not m["villager"]),
          {k: drops.get(k) for k in IDS})
    stand(s, {"x": n.exit["x"], "y": n.exit["y"], "z": n.exit["z"] - 2})


# ---------------------------------------------------------------- part 5: the Burger Bar next door, the commands
def part5(s, S):
    site = S["site"]
    quiet(s)
    known0 = info(s)["known"]
    # a Burger Bar: `here` with no kind still means that one
    x, z, look = 70, 20, (1, 0)
    stand(s, {"x": x, "y": FLOOR, "z": z})
    s.wait(4.5)                              # (let "You smell fried shrimp!" from the shacks come first)
    d = build_here(s, x, z, look, kind="")
    r = OUT.index((-look[0], -look[1]))
    door = B.turn(r, T.DOOR[0], T.DOOR[2])
    want = {"x": x + 3 * look[0] - door[0], "y": GROUND, "z": z + 3 * look[1] - door[1], "r": r}
    burger = d["site"] and {k: d["site"][k] for k in "xyzr"}
    bad = B.wrong_blocks(s, want)
    c = d["cook"]
    check("`here` with no kind still builds a whole Burger Bar",
          burger == want and not bad and d["site"]["kind"] == "burger" and "A Burger Bar!" in (d["said"] or ""), f"{burger} {want} {bad[:5]} {d['said']}")
    check("...its cook has no name, wears the white hat, and is saved the way it always was",
          c and c["home"] == {**B.at(want, B.GRILL_AT), "r": r} and c["tag"] == "" and c["look"] == 0, c)
    d = info(s)
    check("the world knows one more restaurant, and it is not a shrimp shack", d["known"] == known0 + 1 and d["kinds"]["shrimp"]["known"] == known0, d["kinds"])
    dbg(s, "restset REFILL 100000")
    rest_cmd(s, "fill", 0.6)
    clear(s)
    stand(s, B.at(want, (4, 1, 5)))
    p0 = points(s)
    tap(s, B.at(want, (2, 2, 1)))
    d = info(s)
    tail = "Carry it home, or have a bite."
    check("its hamburger tray gives a hamburger, with the Burger Bar's own words", have(s) == {"ants:hamburger": 1}
          and d["bar"] == f"{GREEN}You pinched a Hamburger!{RESET} {tail}", f"{have(s)} {d['bar']}")
    check("...and pinching there pays no shrimp prize", points(s)["points"] - p0["points"] < 10 and points(s)["firsts"] == p0["firsts"], f"{p0} {points(s)}")
    # the Burger Bar's cook still says the Burger Bar's lines
    for name, value in (("WARN", 1.5), ("CALM", 2)):
        dbg(s, f"restset {name} {value}", 0.2)
    sneak(s, False)
    stand(s, B.at(want, (2, 1, 2)))
    quiet(s, False)
    n0 = info(s)["shooed"]
    seen = until(s, 2.5, lambda: (lambda d: d["watched"] and d)(info(s)), 0.2)
    shoo = until(s, 8, lambda: (lambda d: d["shooed"] > n0 and d)(info(s)), 0.4)
    check("the Burger Bar's cook still looks (\"The cook is looking your way!\") and shoos with its own lines",
          seen and "The cook is looking your way!" in (seen["bar"] or "") and shoo and shoo["bar"] == GOLD + BURGER_SHOO[n0 % 4] + RESET,
          f"{seen and seen['bar']} {shoo and shoo['bar']} n0 {n0}")
    quiet(s)
    # find: both kinds in one answer
    stand(s, {"x": 60, "y": FLOOR, "z": 12})
    s.wait(1)
    rest_cmd(s, "find", 0.6)
    said = info(s)["said"] or ""
    check("`find` tells which way the nearest Burger Bar AND the nearest Billy Bob's are",
          "The nearest Burger Bar is" in said and "The nearest Billy Bob's is" in said and said.count("blocks away") == 2, said)
    rest_cmd(s, "here moon_cheese", 1.0)
    check("`here` with a kind that does not exist builds nothing", info(s)["known"] == known0 + 1, info(s)["known"])
    # the soda machine in the shack (the Drink Room's glue is the same for every kind)
    soda = at(site, SODA_AT)
    stand(s, at(site, (6, 1, 5)))
    rest_cmd(s, "fill", 0.6)
    clear(s)
    check("the soda machine stands in the shack, full", blk(s, soda) == "ants:soda_machine" and state(s, soda, "ants:full") == 1, blk(s, soda))
    dbg(s, "soda off")
    tap(s, soda)
    d = info(s)
    check("with no Drink Room it gives nothing and says why", not have(s) and "Drink Room" in (d["said"] or "") and state(s, soda, "ants:full") == 1, f"{have(s)} {d['said']}")
    dbg(s, "soda honey")
    tap(s, soda)
    d = info(s)
    check("with a Drink Room it pours one drink (the stand-in: a honey bottle)",
          have(s) == {"minecraft:honey_bottle": 1} and state(s, soda, "ants:full") == 0 and "poured" in (d["bar"] or ""), f"{have(s)} {d['bar']}")
    dbg(s, "soda off")
    # fill and remove, on another shack
    other = S["sites"][0]
    stand(s, at(other, (4, 1, 5)))
    tray = at(other, G.find("g", K)[0])
    tap(s, tray)
    empty = state(s, tray, "ants:food")
    rest_cmd(s, "fill", 0.6)
    check("`fill` fills the trays of the shack you are in", empty == 0 and state(s, tray, "ants:food") == 1, f"{empty} {state(s, tray, 'ants:food')}")
    known1 = info(s)["known"]
    rest_cmd(s, "remove", 1.5)
    w, dd = span(other["r"])
    left = s.js(f"boxOf({other['x']}, {other['y'] + 1}, {other['z']}, {other['x'] + w - 1}, {other['y'] + SY - 1}, {other['z'] + dd - 1})", timeout=60)
    d = info(s)
    post = mid(at(other, COOK_AT))
    check("`remove` takes the shack, its signs and Billy Bob away again",
          left["pal"] == ["minecraft:air"] and not s.js(f"cooks({xyz(post)}, 10)") and d["known"] == known1 - 1 and "Billy Bob's is gone" in (d["said"] or ""),
          f"{left['pal']} known {d['known']} was {known1} said {d['said']}")
    check("...and the Burger Bar is still standing", not B.wrong_blocks(s, want) and len(s.js(f"cooks({xyz(mid(B.at(want, B.COOK_AT)))}, 8)")) == 1)
    S["burger"] = want
    stand(s, outside(site))
    quiet(s, False)


# ---------------------------------------------------------------- part 6: shack spots
def seed(s, x, z, y=FLOOR):
    s.cmd(f"setblock {x} {y} {z} ants:shrimp_seed")


def spot_result(s, x, z, seconds=15):
    def look():
        for row in info(s)["log"]:
            if row["x"] == x and row["z"] == z:
                return row["did"], row["kind"]
    return until(s, seconds, look, 1)


def fryers(s, x, z, r=10):
    return s.js(f"seen('ants:shrimp_fryer', {x}, {z}, {r}, {GROUND - 2}, {FLOOR + 20})")


def site_of(s, grill):
    rot = state(s, {"x": grill[0], "y": grill[1], "z": grill[2]}, "ants:rot")
    gp = turn(rot, GRILL_AT[0], GRILL_AT[2])
    return {"x": grill[0] - gp[0], "y": grill[1] - GRILL_AT[1], "z": grill[2] - gp[1], "r": rot}


def part6(s, S):
    quiet(s)
    stand(s, {"x": 0, "y": FLOOR, "z": 0})
    s.wait(0.5)
    here = pos(s)
    d = info(s)
    wide = K["cell"] * 16
    gx0, gz0 = math.floor(here["x"] / wide), math.floor(here["z"] / wide)
    mine = []
    for gx in range(gx0 - 1, gx0 + 2):
        for gz in range(gz0 - 1, gz0 + 2):
            cx, cz = G.spot_chunk(gx, gz, K)
            x, z = cx * 16 + 8, cz * 16 + 8
            mine.append((round(math.hypot(x + 0.5 - here["x"], z + 0.5 - here["z"])), x, z))
    mine = [[x, z] for _, x, z in sorted(mine)[:4]]
    spots = [[p["x"], p["z"]] for p in d["kinds"]["shrimp"]["spots"]]
    theirs = sorted(([cx * 16 + 8, cz * 16 + 8] for cx, cz in (G.spot_chunk(gx, gz) for gx in (-1, 0, 1) for gz in (-1, 0, 1))),
                    key=lambda p: p[0] ** 2 + p[1] ** 2)[:4]
    check("the script and the generator agree where shack spots are", sorted(spots) == sorted(mine), f"{spots} {mine}")
    check("...and they are not the Burger Bar's spots (which are where they always were)",
          sorted([p["x"], p["z"]] for p in d["spots"]) == sorted(theirs) and not [p for p in spots if p in theirs], f"{d['spots']} {theirs}")

    # 1: flat dry ground: a shack, complete, standing over the spot
    stand(s, {"x": -20, "y": FLOOR, "z": 60})
    x, z = -30, 80
    s.cmd(f"setblock {x + 2} {GROUND} {z + 1} air")
    seed(s, x, z)
    did = spot_result(s, x, z)
    g = fryers(s, x, z)
    cooks = s.js(f"cooks({x}, {FLOOR}, {z}, 10)")
    check("a shack spot on flat dry ground becomes a shrimp shack with Billy Bob in it",
          did == ("built", "shrimp") and len(g) == 1 and len(cooks) == 1 and blk(s, {"x": x, "y": FLOOR, "z": z}) != "ants:shrimp_seed", f"{did} fryers {g} cooks {cooks}")
    if g:
        site = site_of(s, g[0])
        bad = wrong_blocks(s, site)
        w, dd = span(site["r"])
        centred = site["x"] <= x < site["x"] + w and site["z"] <= z < site["z"] + dd and site["y"] == GROUND
        stand(s, at(site, (4, 1, 5)))
        signs = info(s)["site"]["signs"]
        check("...complete, its floor level with the ground, standing over the spot, its signs written",
              not bad and centred and signs == SH.SIGNS, f"site {site}; {len(bad)} wrong {bad[:5]} signs {signs}")
        under = blk(s, {"x": x + 2, "y": GROUND, "z": z + 1})
        check("...a dip in the ground is filled in under the floor", under not in ("minecraft:air", "?"), under)
        stand(s, {"x": -20, "y": FLOOR, "z": 60})
        seed(s, x + 13, z + 2)
        did = spot_result(s, x + 13, z + 2)
        check("a second spot right next to a shack just goes away", did == ("taken", "shrimp") and len(fryers(s, x + 6, z, 18)) == 1, f"{did} {fryers(s, x + 6, z, 18)}")
    # 2: right beside a Burger Bar: no shack (restaurants keep apart, whatever kind)
    burger = S.get("burger")
    if burger:
        grill = B.at(burger, B.GRILL_AT)
        x, z = grill["x"] + 2, grill["z"] + 22
        stand(s, {"x": x - 4, "y": FLOOR, "z": z + 6})
        seed(s, x, z)
        did = spot_result(s, x, z)
        check("a shack spot close to a Burger Bar goes away too (no two restaurants side by side)",
              did == ("taken", "shrimp") and not fryers(s, x, z, 14), f"{did} {fryers(s, x, z, 14)}")
    # 3: a pond
    x, z = -34, -10
    stand(s, {"x": -20, "y": FLOOR, "z": 8})
    s.cmd(f"fill {x - 10} {GROUND} {z - 10} {x + 10} {GROUND} {z + 10} water")
    s.cmd(f"fill {x - 1} {GROUND} {z - 1} {x + 1} {GROUND} {z + 1} sand")
    seed(s, x, z)
    did = spot_result(s, x, z)
    check("a spot with water all round: no shack, and the spot is gone",
          did == ("water", "shrimp") and not fryers(s, x, z, 14) and blk(s, {"x": x, "y": FLOOR, "z": z}) == "minecraft:air", f"{did} {fryers(s, x, z, 14)}")
    # the smell: coming near a shack you are told about it once, in Billy Bob's words
    site = S.get("site")
    if site:
        grill = at(site, GRILL_AT)
        s.cmd("tickingarea add circle 200 0 -200 2 far")
        s.wait(1)
        stand(s, {"x": 200, "y": FLOOR, "z": -200})
        s.wait(4)
        stand(s, {"x": grill["x"] - 20, "y": FLOOR, "z": grill["z"] - 22})
        told = until(s, 8, lambda: "You smell fried shrimp!" in (info(s)["said"] or "") and info(s)["said"], 1)
        check("coming near a shack: \"You smell fried shrimp!\", which way it is, and to mind Billy Bob",
              told and "There is a Billy Bob's" in told and "blocks away" in told and "mind Billy Bob" in told, told or info(s)["said"])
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
            d = s.colony("Tester", "weaver")
            s.cmd("scriptevent ants:wild off Tester")
            s.cmd("scriptevent ants:raid off Tester")
            s.wait(1)
            s.cmd("scriptevent ants:debug fast 0 Tester")   # the colony's clock only moves when a test says so
            dbg(s, "soda off")
            S = {"nest": Nest(d["colony"]["nest"])}
            for number, fn in ((1, part1), (2, part2), (3, part3), (4, part4), (5, part5), (6, part6)):
                if number in PARTS or (number == 1 and any(p in PARTS for p in (2, 3, 5, 6))):
                    print(f"--- part {number}", flush=True)
                    try:
                        fn(s, S)
                    except Exception as e:   # keep going: one broken part should not hide the others
                        check(f"part {number} ran to the end", False, repr(e)[:500])
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_shrimp_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
